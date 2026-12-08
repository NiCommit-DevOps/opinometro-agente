"""Une los patrones: el router elige, el especialista atiende y el código decide el estado.

Adaptado de `07-router-especialistas/mesa_de_ayuda.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambios: maneja estados y errores, y registra la traza.
"""

import logging
import time
from dataclasses import dataclass
from enum import StrEnum

from app.clientes.backend import ErrorPrediccion
from app.clientes.llm import ClienteLLM
from app.config import UMBRAL_CLASIFICACION
from app.herramientas.contexto import Contexto
from app.herramientas.registro import PideInformacion
from app.patrones.especialistas import consultas, general, resenas
from app.patrones.especialistas.especialista import ErrorAgente, Especialista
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
    ERROR_PREDICCION = "ERROR_PREDICCION"
    ERROR_AGENTE = "ERROR_AGENTE"


@dataclass(frozen=True)
class Atencion:
    """Resultado de atender un mensaje."""

    estado: Estado
    respuesta: str
    ruta: Ruta | None = None  # lo que eligió el router
    destino: Destino | None = None  # quién atendió: cambia a `general` si hubo poca confianza


class MesaDeAyuda:
    """Se crea una por solicitud."""

    def __init__(self, cliente: ClienteLLM, contexto: Contexto, traza: Traza | None = None) -> None:
        self.cliente = cliente
        self.contexto = contexto
        self.traza = traza or Traza()
        self.enrutador = Enrutador(cliente)

    def atender(self, conversacion: list[dict]) -> Atencion:
        """Enruta y atiende el último mensaje. Ante un fallo, devuelve un estado de error."""
        ruta = destino = None
        try:
            ruta, destino = self._enrutar(conversacion)
            estado, respuesta = self._responder(conversacion, ruta, destino)
        except ErrorPrediccion as error:
            self.traza.error("clasificar_sentimiento", str(error))
            estado, respuesta = Estado.ERROR_PREDICCION, RESPUESTA_ERROR_PREDICCION
        except Exception as error:  # Claude, un tope o cualquier imprevisto
            logger.exception("Falló la atención")
            # De los errores ajenos solo se guarda el tipo: su texto podría incluir datos privados.
            detalle = str(error) if isinstance(error, ErrorAgente) else type(error).__name__
            self.traza.error("agente", detalle)
            estado, respuesta = Estado.ERROR_AGENTE, RESPUESTA_ERROR_AGENTE
        return Atencion(estado, respuesta, ruta, destino)

    def _enrutar(self, conversacion: list[dict]) -> tuple[Ruta, Destino]:
        inicio = time.perf_counter()
        ruta = self.enrutador.clasificar(conversacion)
        destino = self.enrutador.destino_final(ruta)
        self.traza.ruta(destino, ruta.model_dump(), round((time.perf_counter() - inicio) * 1000))
        return ruta, destino

    def _responder(self, conversacion: list[dict], ruta: Ruta, destino: Destino) -> tuple[Estado, str]:
        if destino == "fuera_de_alcance":  # respuesta fija: no llama a ningún especialista
            return Estado.FUERA_DE_ALCANCE, RESPUESTA_FUERA_DE_ALCANCE

        anterior = self.contexto.clasificacion
        estado = Estado.RESPONDIDO if self.enrutador.es_confiable(ruta) else Estado.FALTA_INFORMACION
        try:
            respuesta = self._especialista(destino, ruta).atender(conversacion)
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
