"""Une los patrones: el router elige y el especialista atiende.

Adaptado de `07-router-especialistas/mesa_de_ayuda.py` del repositorio de clase
`kenjikv/patrones-agenticos`.
"""

from dataclasses import dataclass

from app.clientes.llm import ClienteLLM
from app.herramientas.contexto import Contexto
from app.patrones.especialistas import consultas, general, resenas
from app.patrones.especialistas.especialista import Especialista
from app.patrones.router.enrutador import Destino, Enrutador, Ruta

RESPUESTA_FUERA_DE_ALCANCE = (
    "Eso está fuera de lo que puedo hacer. Puedo ayudarte a atender reseñas de huéspedes "
    "o a consultar las políticas del hotel."
)


@dataclass(frozen=True)
class Atencion:
    """Resultado de atender un mensaje."""

    ruta: Ruta  # lo que eligió el router
    destino: Destino  # quién atendió: cambia a `general` si hubo poca confianza
    respuesta: str


class MesaDeAyuda:
    """Se crea una por solicitud."""

    def __init__(self, cliente: ClienteLLM, contexto: Contexto) -> None:
        self.cliente = cliente
        self.contexto = contexto
        self.enrutador = Enrutador(cliente)

    def atender(self, conversacion: list[dict]) -> Atencion:
        """Enruta el último mensaje y devuelve la respuesta de quien corresponda."""
        ruta = self.enrutador.clasificar(conversacion)
        destino = self.enrutador.destino_final(ruta)
        if destino == "fuera_de_alcance":
            respuesta = RESPUESTA_FUERA_DE_ALCANCE  # fija: no llama a ningún especialista
        else:
            respuesta = self._especialista(destino, ruta).atender(conversacion)
        return Atencion(ruta, destino, respuesta)

    def _especialista(self, destino: Destino, ruta: Ruta) -> Especialista:
        if destino == "resenas":
            return resenas.crear(self.cliente, self.contexto)
        if destino == "consultas":
            return consultas.crear(self.cliente)
        return general.crear(self.cliente, aclarar=not self.enrutador.es_confiable(ruta))
