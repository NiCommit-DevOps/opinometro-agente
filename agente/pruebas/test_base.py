"""Base del agente: servicio, configuración, cliente de Gemini y políticas. Sin internet ni llave."""

import json
import re
from types import SimpleNamespace

import httpx2
import pytest
from fastapi.testclient import TestClient
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.clientes.llm import (
    ClienteLLM,
    LimiteAlcanzado,
    RespuestaIncompleta,
    RespuestaRechazada,
    llamadas_de,
    opciones_http,
    texto_de,
)
from app.config import RAIZ, Config, cargar_config
from app.main import app

CONFIG = Config(api_key="llave-de-prueba", modelo="gemini-3.8-flash", modelo_rapido="gemini-3.5-flash-lite")


class Saludo(BaseModel):
    frase: str


TEXTO = {"text": "Hola"}


def cliente_simulado(*partes: dict, motivo: str = "STOP", codigo: int = 200):
    """ClienteLLM con el SDK real, pero con la red simulada. Devuelve también lo que se envió."""
    enviado: list[dict] = []

    def responder(peticion):
        enviado.append({"url": str(peticion.url), **json.loads(peticion.content)})
        if codigo != 200:
            return httpx2.Response(codigo, json={"error": {"code": codigo, "message": "x", "status": "X"}})
        return httpx2.Response(200, json={
            "candidates": [{"content": {"role": "model", "parts": partes or [TEXTO]}, "finishReason": motivo}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 60, "thoughtsTokenCount": 40}})

    cliente = ClienteLLM(CONFIG)
    red = httpx2.Client(transport=httpx2.MockTransport(responder))
    opciones = types.HttpOptions(httpx_client=red, retry_options=types.HttpRetryOptions(attempts=1))
    cliente._sdk = genai.Client(api_key="x", http_options=opciones)
    return cliente, enviado


# ---------- Servicio y configuración ----------

@pytest.mark.parametrize("llave, esperado", [("llave-secreta", True), ("", False)])
def test_salud_informa_si_hay_llave_sin_mostrarla(monkeypatch, llave, esperado):
    monkeypatch.setenv("GEMINI_API_KEY", llave)
    r = TestClient(app).get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "llave_configurada": esperado}


def test_sin_llave_explica_que_hacer(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", " ")
    with pytest.raises(RuntimeError, match="Falta GEMINI_API_KEY"):
        cargar_config()


# ---------- ClienteLLM ----------

def test_el_cliente_tiene_tiempo_limite_y_reintentos():
    opciones = opciones_http(CONFIG)
    assert (opciones.timeout, opciones.retry_options.attempts) == (60_000, 3)


def test_completar_usa_el_modelo_principal_y_mide_el_costo():
    cliente, enviado = cliente_simulado()
    respuesta = cliente.completar("Saluda", sistema="Eres amable")
    assert (texto_de(respuesta), respuesta.stop_reason) == ("Hola", "end_turn")
    assert "gemini-3.8-flash:generateContent" in enviado[0]["url"]
    assert enviado[0]["contents"] == [{"role": "user", "parts": [{"text": "Saluda"}]}]
    assert enviado[0]["systemInstruction"]["parts"] == [{"text": "Eres amable"}]
    assert enviado[0]["generationConfig"]["thinkingConfig"] == {"thinking_level": "MEDIUM"}
    assert (cliente.uso.llamadas, cliente.uso.tokens_entrada, cliente.uso.tokens_salida) == (1, 1000, 100)
    assert cliente.uso.costo_usd == pytest.approx(0.001125)  # 1000 x 0,75 USD + 100 x 3,75 USD, por millón


def test_estructurado_devuelve_un_objeto_validado():
    cliente, enviado = cliente_simulado({"text": '{"frase": "Buenas"}'})
    assert cliente.estructurado(Saludo, "Saluda", modelo=CONFIG.modelo_rapido) == Saludo(frase="Buenas")
    assert "gemini-3.5-flash-lite" in enviado[0]["url"]
    assert enviado[0]["generationConfig"]["responseMimeType"] == "application/json"
    assert enviado[0]["generationConfig"]["responseJsonSchema"]["required"] == ["frase"]


def test_una_salida_estructurada_cortada_se_detecta():
    cliente, _ = cliente_simulado({"text": '{"frase": "Bue'}, motivo="MAX_TOKENS")
    with pytest.raises(RespuestaIncompleta):
        cliente.estructurado(Saludo, "Saluda")


def test_un_rechazo_se_convierte_en_excepcion():
    cliente, _ = cliente_simulado(motivo="SAFETY")
    with pytest.raises(RespuestaRechazada):
        cliente.completar("Hola")


def test_al_superar_el_limite_gratuito_avisa():
    cliente, _ = cliente_simulado(codigo=429)
    with pytest.raises(LimiteAlcanzado):
        cliente.completar("Hola")


def test_una_respuesta_cortada_no_se_toma_como_terminada():
    cliente, _ = cliente_simulado(motivo="MAX_TOKENS")
    assert cliente.completar("Hola").stop_reason == "MAX_TOKENS"


def test_las_herramientas_van_y_vuelven_en_el_formato_de_gemini():
    pensamiento = {"text": "Razono", "thought": True}
    llamada = {"functionCall": {"id": "f1", "name": "sumar", "args": {"a": 1}}, "thoughtSignature": "ZmlybWE="}
    cliente, enviado = cliente_simulado(pensamiento, {"text": "Voy"}, llamada)
    esquema = {"type": "object", "properties": {"a": {"type": "integer"}}}
    sumar = {"name": "sumar", "description": "Suma", "input_schema": esquema}

    respuesta = cliente.completar("Suma", herramientas=[sumar])
    assert respuesta.stop_reason == "tool_use"
    assert texto_de(respuesta) == "Voy"  # sin el razonamiento
    [pedido] = llamadas_de(respuesta)
    assert (pedido.id, pedido.name, pedido.input) == ("f1", "sumar", {"a": 1})
    [declaracion] = enviado[0]["tools"][0]["functionDeclarations"]
    assert (declaracion["name"], declaracion["parameters_json_schema"]) == ("sumar", esquema)

    # El turno siguiente devuelve la llamada con su firma y el resultado con su nombre.
    resultado = {"type": "tool_result", "tool_use_id": "f1", "content": "2", "is_error": True}
    cliente.completar([{"role": "user", "content": "Suma"}, {"role": "assistant", "content": respuesta.content},
                       {"role": "user", "content": [resultado]}])
    _, modelo, usuario = enviado[1]["contents"]
    assert modelo["role"] == "model"
    assert modelo["parts"] == [{"text": "Voy"}, llamada]
    assert usuario["parts"] == [{"functionResponse": {"id": "f1", "name": "sumar", "response": {"error": "2"}}}]


def test_dos_mensajes_seguidos_del_mismo_autor_se_unen():
    cliente, enviado = cliente_simulado()
    cliente.completar([{"role": r, "content": c} for r, c in [("user", "a"), ("assistant", "b"), ("assistant", "c"),
                                                              ("user", "d")]])
    assert [c["role"] for c in enviado[0]["contents"]] == ["user", "model", "user"]


def test_llamadas_de_devuelve_solo_las_herramientas():
    texto, herramienta = SimpleNamespace(type="text", text="Voy"), SimpleNamespace(type="tool_use")
    assert llamadas_de(SimpleNamespace(content=[texto, herramienta])) == [herramienta]


# ---------- Políticas ----------

def test_las_politicas_tienen_las_seis_secciones():
    texto = (RAIZ / "datos" / "politicas.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (.+)$", texto, re.MULTILINE) == [
        "check_in_out", "limpieza", "equipos_averiados", "ruido", "compensaciones", "cancelaciones"]
