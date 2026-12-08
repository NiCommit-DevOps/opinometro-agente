"""Doble de prueba de `ClienteLLM`: respuestas preparadas, sin red ni llave.

Adaptado de `comun/pruebas.py` del repositorio de clase `kenjikv/patrones-agenticos`.
"""

from types import SimpleNamespace
from typing import Any

from app.clientes.llm import Uso


def respuesta_texto(texto: str, stop_reason: str = "end_turn") -> SimpleNamespace:
    """Respuesta final, solo con texto."""
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=texto)], stop_reason=stop_reason)


def respuesta_herramientas(*llamadas: tuple[str, dict]) -> SimpleNamespace:
    """Respuesta en la que Gemini pide una o más herramientas: (nombre, argumentos)."""
    bloques = [
        SimpleNamespace(type="tool_use", id=f"t{i}", name=nombre, input=entrada)
        for i, (nombre, entrada) in enumerate(llamadas, 1)
    ]
    return SimpleNamespace(content=bloques, stop_reason="tool_use")


class ClienteGuion:
    """Devuelve las respuestas en orden y guarda lo que se le envió."""

    def __init__(self, *respuestas: Any) -> None:
        self._respuestas = list(respuestas)
        self.llamadas: list[dict] = []
        self.uso = Uso(tokens_entrada=1000, tokens_salida=100, costo_usd=0.003)
        self.config = SimpleNamespace(modelo="modelo-principal", modelo_rapido="modelo-rapido")

    def completar(self, mensajes: list[dict], **opciones: Any) -> Any:
        return self._siguiente(list(mensajes), opciones)

    def estructurado(self, esquema: type, mensajes: str, **opciones: Any) -> Any:
        respuesta = self._siguiente(mensajes, opciones)
        assert isinstance(respuesta, esquema), f"Se esperaba un {esquema.__name__}."
        return respuesta

    def _siguiente(self, mensajes: Any, opciones: dict) -> Any:
        self.llamadas.append({"mensajes": mensajes, **opciones})
        assert self._respuestas, "ClienteGuion se quedó sin respuestas."
        return self._respuestas.pop(0)
