"""Cliente de Gemini sobre el SDK oficial de Google, sin frameworks.

Adaptado de `comun/cliente.py` del repositorio de clase `kenjikv/patrones-agenticos`, que usa Claude.
Los patrones siguen usando el formato de mensajes de clase (`tool_use`, `tool_result`): este archivo
lo traduce al de Gemini. Por eso, cambiar de proveedor no altera los patrones.

Prueba manual (hace dos llamadas reales):

    python -m app.clientes.llm
"""

import base64
from dataclasses import dataclass
from typing import Any, TypeVar
from uuid import uuid4

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.config import Config, cargar_config

T = TypeVar("T", bound=BaseModel)
Mensajes = str | list[dict[str, Any]]

INTENTOS = 5  # el plan gratuito limita las llamadas y a veces Gemini está saturado

# Precio del plan de pago, en dólares por millón de tokens (entrada, salida). Solo para estimar:
# en el plan gratuito no se cobra.
PRECIOS: dict[str, tuple[float, float]] = {
    "gemini-3.8-flash": (0.75, 3.75),  # hasta el 31/12/2026; después, el doble
    "gemini-3.5-flash-lite": (0.30, 2.50),
}

# Motivos por los que Gemini se niega a responder.
RECHAZOS = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII"}


class RespuestaIncompleta(RuntimeError):
    """La salida estructurada llegó cortada."""


class RespuestaRechazada(RuntimeError):
    """El modelo declinó responder."""


class LimiteAlcanzado(RuntimeError):
    """Se agotaron las llamadas del plan, por minuto o por día."""


@dataclass
class Uso:
    """Contador de llamadas, tokens y costo de una ejecución."""

    llamadas: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    costo_usd: float = 0.0

    def registrar(self, modelo: str, uso: types.GenerateContentResponseUsageMetadata | None) -> None:
        self.llamadas += 1
        if uso is None:
            return
        entrada = uso.prompt_token_count or 0
        salida = (uso.candidates_token_count or 0) + (uso.thoughts_token_count or 0)
        precio_entrada, precio_salida = PRECIOS.get(modelo, (0.0, 0.0))
        self.tokens_entrada += entrada
        self.tokens_salida += salida
        self.costo_usd += (entrada * precio_entrada + salida * precio_salida) / 1_000_000


@dataclass
class Bloque:
    """Una parte de la respuesta: texto (`text`) o una herramienta pedida (`tool_use`)."""

    type: str
    text: str = ""
    id: str = ""
    name: str = ""
    input: dict[str, Any] | None = None
    firma: str | None = None  # del razonamiento: Gemini exige recibirla de vuelta


@dataclass
class Respuesta:
    content: list[Bloque]
    stop_reason: str  # `end_turn`, `tool_use` o el motivo por el que quedó incompleta


class ClienteLLM:
    """Una sola forma de llamar al modelo. Se crea uno por solicitud, para medir su costo."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.uso = Uso()
        self._sdk = genai.Client(api_key=config.api_key, http_options=opciones_http(config))

    def completar(
        self,
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        herramientas: list[dict] | None = None,
        modelo: str | None = None,
        esfuerzo: str | None = None,
        max_tokens: int = 8000,
    ) -> Respuesta:
        """Llama al modelo y devuelve el mensaje completo (`content` y `stop_reason`)."""
        extra: dict[str, Any] = {}
        if herramientas:
            extra["tools"] = [types.Tool(function_declarations=[_declarar(h) for h in herramientas])]
        return _leer(self._llamar(mensajes, sistema, modelo, esfuerzo, max_tokens, extra))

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
        """Llama al modelo y devuelve la respuesta como objeto `esquema` ya validado."""
        extra = {"response_mime_type": "application/json", "response_json_schema": esquema.model_json_schema()}
        respuesta = _leer(self._llamar(mensajes, sistema, modelo, esfuerzo, max_tokens, extra))
        try:
            return esquema.model_validate_json(texto_de(respuesta))
        except ValidationError as error:
            raise RespuestaIncompleta("El modelo no devolvió una respuesta completa.") from error

    def _llamar(
        self,
        mensajes: Mensajes,
        sistema: str | None,
        modelo: str | None,
        esfuerzo: str | None,
        max_tokens: int,
        extra: dict[str, Any],
    ) -> types.GenerateContentResponse:
        modelo = modelo or self.config.modelo
        nivel = types.ThinkingLevel((esfuerzo or self.config.esfuerzo).upper())  # cuánto razona
        try:
            respuesta = self._sdk.models.generate_content(
                model=modelo,
                contents=_traducir(mensajes),
                config=types.GenerateContentConfig(
                    system_instruction=sistema,
                    max_output_tokens=max_tokens,
                    thinking_config=types.ThinkingConfig(thinking_level=nivel),
                    **extra,
                ),
            )
        except errors.APIError as error:
            if error.code == 429:
                raise LimiteAlcanzado("Se alcanzó el límite de uso de Gemini.") from error
            raise
        self.uso.registrar(modelo, respuesta.usage_metadata)
        return respuesta


def opciones_http(config: Config) -> types.HttpOptions:
    return types.HttpOptions(
        timeout=round(config.tiempo_limite * 1000),  # en milisegundos
        retry_options=types.HttpRetryOptions(attempts=INTENTOS, initial_delay=2, max_delay=20),
    )


def texto_de(mensaje: Any) -> str:
    """Une todos los bloques de texto de la respuesta."""
    return "\n".join(b.text for b in mensaje.content if b.type == "text").strip()


def llamadas_de(mensaje: Any) -> list[Any]:
    """Herramientas que el modelo pidió ejecutar."""
    return [b for b in mensaje.content if b.type == "tool_use"]


# ---------- Traducción: formato de clase → Gemini ----------

def _declarar(herramienta: dict) -> types.FunctionDeclaration:
    return types.FunctionDeclaration(
        name=herramienta["name"],
        description=herramienta["description"],
        parameters_json_schema=herramienta["input_schema"],
    )


def _traducir(mensajes: Mensajes) -> list[types.Content]:
    if isinstance(mensajes, str):
        mensajes = [{"role": "user", "content": mensajes}]
    nombres: dict[str, str] = {}  # id → herramienta: el resultado de clase no incluye el nombre
    contenidos: list[types.Content] = []
    for mensaje in mensajes:
        rol = "model" if mensaje["role"] == "assistant" else "user"
        contenido = mensaje["content"]
        bloques = [{"type": "text", "text": contenido}] if isinstance(contenido, str) else contenido
        partes = [_a_parte(b if isinstance(b, dict) else vars(b), nombres) for b in bloques]
        if contenidos and contenidos[-1].role == rol:  # dos mensajes seguidos del mismo autor
            contenidos[-1].parts.extend(partes)
        else:
            contenidos.append(types.Content(role=rol, parts=partes))
    return contenidos


def _a_parte(bloque: dict, nombres: dict[str, str]) -> types.Part:
    if bloque["type"] == "tool_result":
        clave = "error" if bloque.get("is_error") else "resultado"
        return types.Part(function_response=types.FunctionResponse(
            id=bloque["tool_use_id"], name=nombres[bloque["tool_use_id"]], response={clave: bloque["content"]}
        ))
    firma = base64.b64decode(bloque["firma"]) if bloque.get("firma") else None
    if bloque["type"] == "tool_use":
        nombres[bloque["id"]] = bloque["name"]
        llamada = types.FunctionCall(id=bloque["id"], name=bloque["name"], args=bloque["input"])
        return types.Part(function_call=llamada, thought_signature=firma)
    return types.Part(text=bloque["text"], thought_signature=firma)


# ---------- Traducción: Gemini → formato de clase ----------

def _leer(respuesta: types.GenerateContentResponse) -> Respuesta:
    if not respuesta.candidates:  # bloqueó la pregunta
        raise RespuestaRechazada("El modelo declinó la petición.")
    candidato = respuesta.candidates[0]
    motivo = candidato.finish_reason.name if candidato.finish_reason else "DESCONOCIDO"
    if motivo in RECHAZOS:
        raise RespuestaRechazada("El modelo declinó la petición.")
    partes = (candidato.content and candidato.content.parts) or []
    bloques = [b for b in map(_a_bloque, partes) if b is not None]
    if motivo == "STOP":
        motivo = "tool_use" if any(b.type == "tool_use" for b in bloques) else "end_turn"
    return Respuesta(bloques, motivo)


def _a_bloque(parte: types.Part) -> Bloque | None:
    firma = base64.b64encode(parte.thought_signature).decode() if parte.thought_signature else None
    if parte.function_call:
        llamada = parte.function_call
        return Bloque(
            "tool_use", id=llamada.id or uuid4().hex, name=llamada.name or "", input=llamada.args or {}, firma=firma
        )
    if parte.text is not None and not parte.thought:
        return Bloque("text", text=parte.text, firma=firma)
    return None


if __name__ == "__main__":
    cliente = ClienteLLM(cargar_config())
    for modelo in (cliente.config.modelo_rapido, cliente.config.modelo):
        respuesta = cliente.completar("Saluda en una frase corta.", modelo=modelo, esfuerzo="low", max_tokens=1000)
        print(f"{modelo}: {texto_de(respuesta)}")
    print(f"Costo en el plan de pago: {cliente.uso.costo_usd:.6f} USD (gratis en el plan gratuito)")
