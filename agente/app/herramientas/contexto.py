"""Datos de la conversación que comparten las herramientas. El modelo no puede alterarlos."""

from dataclasses import dataclass, field

from app.clientes.backend import ClienteBackend


@dataclass(frozen=True)
class Clasificacion:
    """Resultado real del modelo del primer parcial para una reseña."""

    resena: str
    sentimiento: str
    probabilidad: float


@dataclass
class Contexto:
    backend: ClienteBackend
    mensajes_usuario: list[str] = field(default_factory=list)
    clasificacion: Clasificacion | None = None
