"""Punto de control: todo lo necesario para retomar una conversación detenida.

Adaptado de `09-human-in-the-loop/punto_de_control.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambios: se guarda en una columna JSONB, no en un archivo, e
incluye las instrucciones, porque Claude exige retomar con el mismo contexto.
"""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class Llamada:
    """Una herramienta pedida por el modelo, en forma simple y serializable."""

    id: str
    name: str
    input: dict[str, Any]

    @classmethod
    def de_bloque(cls, bloque: Any) -> "Llamada":
        return cls(id=bloque.id, name=bloque.name, input=dict(bloque.input))


@dataclass
class PuntoDeControl:
    sistema: str
    mensajes: list[dict]
    resultados_listos: list[dict]  # de las herramientas del turno que ya se ejecutaron
    llamadas_pendientes: list[Llamada]  # la primera es la que espera aprobación

    def a_json(self) -> dict:
        return {
            "sistema": self.sistema,
            "mensajes": [{"role": m["role"], "content": _contenido_a_json(m["content"])} for m in self.mensajes],
            "resultados_listos": self.resultados_listos,
            "llamadas_pendientes": [asdict(ll) for ll in self.llamadas_pendientes],
        }

    @classmethod
    def desde_json(cls, datos: dict) -> "PuntoDeControl":
        return cls(**{**datos, "llamadas_pendientes": [Llamada(**ll) for ll in datos["llamadas_pendientes"]]})


def _contenido_a_json(contenido: Any) -> Any:
    """Conserva completos los bloques de Claude, incluido `thinking` con su firma."""
    if isinstance(contenido, str):
        return contenido
    return [_bloque_a_json(b) for b in contenido]


def _bloque_a_json(bloque: Any) -> dict:
    if isinstance(bloque, dict):
        return bloque
    if hasattr(bloque, "model_dump"):
        return bloque.model_dump(mode="json", exclude_none=True)  # bloque real del SDK
    return dict(vars(bloque))  # bloque del doble de prueba
