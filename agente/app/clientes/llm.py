"""Cliente de Claude sobre el SDK oficial de Anthropic, sin frameworks.

Adaptado de `comun/cliente.py` del repositorio de clase `kenjikv/patrones-agenticos`.
Cambios: tiempo límite por intento, un solo reintento y sin versión asíncrona.

Prueba manual (hace una llamada real, de costo mínimo):

    python -m app.clientes.llm
"""

from dataclasses import dataclass
from typing import Any, TypeVar

import anthropic
from pydantic import BaseModel

from app.config import Config, cargar_config

T = TypeVar("T", bound=BaseModel)
Mensajes = str | list[dict[str, Any]]

# Precio en dólares por millón de tokens (entrada, salida). Solo para estimar.
PRECIOS: dict[str, tuple[float, float]] = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-sonnet-5": (2.00, 10.00),  # respaldo de Sonnet 5.5
}

# Si un filtro de seguridad declina la petición, el servidor la reintenta en otro modelo.
MODELOS_CON_FALLBACK = ("claude-sonnet-5-5",)
BETA_FALLBACK = "server-side-fallback-2026-07-01"


class RespuestaIncompleta(RuntimeError):
    """La salida estructurada llegó cortada."""


class RespuestaRechazada(RuntimeError):
    """El modelo declinó responder (stop_reason == "refusal")."""


@dataclass
class Uso:
    """Contador de llamadas, tokens y costo de una ejecución."""

    llamadas: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    costo_usd: float = 0.0

    def registrar(self, modelo: str, usage: Any) -> None:
        precio_entrada, precio_salida = PRECIOS.get(modelo, (0.0, 0.0))
        self.llamadas += 1
        self.tokens_entrada += usage.input_tokens
        self.tokens_salida += usage.output_tokens
        self.costo_usd += (usage.input_tokens * precio_entrada + usage.output_tokens * precio_salida) / 1_000_000


class ClienteLLM:
    """Una sola forma de llamar a Claude. Se crea uno por solicitud, para medir su costo."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.uso = Uso()
        self._sdk = anthropic.Anthropic(api_key=config.api_key, timeout=config.tiempo_limite, max_retries=1)

    def completar(
        self,
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        herramientas: list[dict] | None = None,
        modelo: str | None = None,
        esfuerzo: str | None = None,
        max_tokens: int = 8000,
    ) -> Any:
        """Llama a Claude y devuelve el mensaje completo (`content` y `stop_reason`)."""
        p = self._parametros(mensajes, sistema, herramientas, modelo, esfuerzo, max_tokens)
        return self._revisar(self._sdk.beta.messages.create(**p))

    def estructurado(
        self,
        esquema: type[T],
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        modelo: str | None = None,
        esfuerzo: str | None = None,
        max_tokens: int = 8000,
    ) -> T:
        """Llama a Claude y devuelve la respuesta como objeto `esquema` ya validado."""
        p = self._parametros(mensajes, sistema, None, modelo, esfuerzo, max_tokens)
        objeto = self._revisar(self._sdk.beta.messages.parse(output_format=esquema, **p)).parsed_output
        if objeto is None:
            raise RespuestaIncompleta("Claude no devolvió una respuesta completa.")
        return objeto

    def _parametros(
        self,
        mensajes: Mensajes,
        sistema: str | None,
        herramientas: list[dict] | None,
        modelo: str | None,
        esfuerzo: str | None,
        max_tokens: int,
    ) -> dict[str, Any]:
        """Traduce los argumentos en español al formato de la API."""
        if isinstance(mensajes, str):
            mensajes = [{"role": "user", "content": mensajes}]
        modelo = modelo or self.config.modelo
        parametros: dict[str, Any] = {
            "model": modelo,
            "max_tokens": max_tokens,
            "messages": mensajes,
            "thinking": {"type": "adaptive"},  # el modelo decide cuánto razonar
            "output_config": {"effort": esfuerzo or self.config.esfuerzo},
        }
        if sistema:
            parametros["system"] = sistema
        if herramientas:
            parametros["tools"] = herramientas
        if modelo in MODELOS_CON_FALLBACK:
            parametros["betas"] = [BETA_FALLBACK]
            parametros["fallbacks"] = "default"
        return parametros

    def _revisar(self, respuesta: Any) -> Any:
        """Registra el uso y convierte un rechazo en una excepción clara."""
        self.uso.registrar(respuesta.model, respuesta.usage)
        if respuesta.stop_reason == "refusal":
            raise RespuestaRechazada("El modelo declinó la petición.")
        return respuesta


def texto_de(mensaje: Any) -> str:
    """Une todos los bloques de texto de la respuesta."""
    return "\n".join(b.text for b in mensaje.content if b.type == "text").strip()


def llamadas_de(mensaje: Any) -> list[Any]:
    """Herramientas que el modelo pidió ejecutar."""
    return [b for b in mensaje.content if b.type == "tool_use"]


if __name__ == "__main__":
    cliente = ClienteLLM(cargar_config())
    for modelo in (cliente.config.modelo_rapido, cliente.config.modelo):
        respuesta = cliente.completar("Saluda en una frase corta.", modelo=modelo, esfuerzo="low", max_tokens=1000)
        print(f"{modelo}: {texto_de(respuesta)}")
    print(f"Costo estimado: {cliente.uso.costo_usd:.6f} USD")
