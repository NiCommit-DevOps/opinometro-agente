"""Une los patrones: el router elige, el especialista atiende y el código decide el estado.

Adaptado de `07-router-especialistas/mesa_de_ayuda.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambios: maneja estados, errores y pausas, y registra la traza.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from app.clientes.backend import ErrorPrediccion
from app.clientes.llm import ClienteLLM, LimiteAlcanzado
from app.config import UMBRAL_CLASIFICACION
from app.herramientas.contexto import Contexto
from app.herramientas.registro import PideInformacion
from app.patrones.especialistas import consultas, general, resenas
from app.patrones.especialistas.especialista import ErrorAgente, Especialista
from app.patrones.human_in_the_loop.puerta_humana import EsperaAprobacion
from app.patrones.human_in_the_loop.punto_de_control import PuntoDeControl
from app.patrones.router.enrutador import Destino, Enrutador, Ruta
from app.traza import Traza

logger = logging.getLogger(__name__)

RESPUESTA_FUERA_DE_ALCANCE = (
    "Eso está fuera de lo que puedo hacer. Puedo ayudarte a atender reseñas de huéspedes "
    "o a consultar las políticas del hotel."
)
RESPUESTA_ERROR_PREDICCION = (
    "El servicio de predicción no está disponible. No puedo evaluar la reseña; inténtalo más tarde."
)
RESPUESTA_ERROR_AGENTE = "No pude completar la atención. Debe continuarla una persona."


class Estado(StrEnum):
    RESPONDIDO = "RESPONDIDO"
    FALTA_INFORMACION = "FALTA_INFORMACION"
    FUERA_DE_ALCANCE = "FUERA_DE_ALCANCE"
    REVISION_HUMANA = "REVISION_HUMANA"
    PENDIENTE_APROBACION = "PENDIENTE_APROBACION"
    ERROR_PREDICCION = "ERROR_PREDICCION"
    ERROR_AGENTE = "ERROR_AGENTE"


@dataclass(frozen=True)
class Atencion:
    """Resultado de atender un mensaje."""

    estado: Estado
    respuesta: str
    ruta: Ruta | None = None  # lo que eligió el router
    destino: Destino | None = None  # quién atendió: cambia a `general` si hubo poca confianza
    espera: EsperaAprobacion | None = None  # lo que debe decidir el administrador


class MesaDeAyuda:
    """Se crea una por solicitud."""

    def __init__(self, cliente: ClienteLLM, contexto: Contexto, traza: Traza | None = None) -> None:
        self.cliente = cliente
        self.contexto = contexto
        self.traza = traza or Traza()
        self.enrutador = Enrutador(cliente)
        self._ruta: Ruta | None = None
        self._destino: Destino | None = None

    def atender(self, conversacion: list[dict]) -> Atencion:
        """Enruta y atiende el último mensaje."""
        return self._proteger(lambda: self._enrutar_y_responder(conversacion))

    def reanudar(self, punto: PuntoDeControl, resultado: dict) -> Atencion:
        """Continúa una atención detenida, después de la decisión del administrador."""
        especialista = resenas.crear(self.cliente, self.contexto, self.traza)
        return self._proteger(lambda: self._responder(lambda: especialista.reanudar(punto, resultado)))

    def _proteger(self, accion: Callable[[], tuple[Estado, str]]) -> Atencion:
        """Convierte cualquier fallo o pausa en un estado."""
        espera = None
        try:
            estado, respuesta = accion()
        except EsperaAprobacion as pausa:
            espera, propuesta = pausa, pausa.llamada.input
            self.traza.pausa(pausa.llamada.name, propuesta)
            estado = Estado.PENDIENTE_APROBACION
            respuesta = (
                f"Registré el caso {self.contexto.caso_id} y propuse un descuento del {propuesta['porcentaje']} %. "
                "Espera la decisión de un administrador."
            )
        except ErrorPrediccion as error:
            self.traza.error("clasificar_sentimiento", str(error))
            estado, respuesta = Estado.ERROR_PREDICCION, RESPUESTA_ERROR_PREDICCION
        except Exception as error:  # Gemini, un tope o cualquier imprevisto
            logger.exception("Falló la atención")
            # De los errores ajenos solo se guarda el tipo: su texto podría incluir datos privados.
            detalle = str(error) if isinstance(error, ErrorAgente | LimiteAlcanzado) else type(error).__name__
            self.traza.error("agente", detalle)
            estado, respuesta = Estado.ERROR_AGENTE, RESPUESTA_ERROR_AGENTE
        return Atencion(estado, respuesta, self._ruta, self._destino, espera)

    def _enrutar_y_responder(self, conversacion: list[dict]) -> tuple[Estado, str]:
        inicio = time.perf_counter()
        ruta = self._ruta = self.enrutador.clasificar(conversacion)
        destino = self._destino = self.enrutador.destino_final(ruta)
        self.traza.ruta(destino, ruta.model_dump(), round((time.perf_counter() - inicio) * 1000))

        if destino == "fuera_de_alcance":  # respuesta fija: no llama a ningún especialista
            return Estado.FUERA_DE_ALCANCE, RESPUESTA_FUERA_DE_ALCANCE
        estado, respuesta = self._responder(lambda: self._especialista(destino, ruta).atender(conversacion))
        if not self.enrutador.es_confiable(ruta):
            estado = Estado.FALTA_INFORMACION  # `general` pidió una aclaración
        return estado, respuesta

    def _responder(self, accion: Callable[[], str]) -> tuple[Estado, str]:
        anterior = self.contexto.clasificacion
        try:
            estado, respuesta = Estado.RESPONDIDO, accion()
        except PideInformacion as pedido:
            estado, respuesta = Estado.FALTA_INFORMACION, pedido.pregunta
        nueva = self.contexto.clasificacion
        if nueva is not None and nueva is not anterior and nueva.probabilidad < UMBRAL_CLASIFICACION:
            estado = Estado.REVISION_HUMANA
        return estado, respuesta

    def _especialista(self, destino: Destino, ruta: Ruta) -> Especialista:
        if destino == "resenas":
            return resenas.crear(self.cliente, self.contexto, self.traza)
        if destino == "consultas":
            return consultas.crear(self.cliente, self.traza)
        return general.crear(self.cliente, aclarar=not self.enrutador.es_confiable(ruta))
