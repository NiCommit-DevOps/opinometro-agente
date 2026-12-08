"""Datos de la conversación que comparten las herramientas. El modelo no puede alterarlos."""

from dataclasses import dataclass, field

from app.clientes.backend import ClienteBackend
from app.config import UMBRAL_CLASIFICACION


@dataclass(frozen=True)
class Clasificacion:
    """Resultado real del modelo del primer parcial para una reseña."""

    resena: str
    sentimiento: str
    probabilidad: float

    @property
    def permite_caso(self) -> bool:
        return self.sentimiento == "Negativo" and self.probabilidad >= UMBRAL_CLASIFICACION


@dataclass
class Contexto:
    backend: ClienteBackend
    token: str  # del usuario que inició sesión
    mensajes_usuario: list[str] = field(default_factory=list)
    clasificacion: Clasificacion | None = None
    caso_id: int | None = None
