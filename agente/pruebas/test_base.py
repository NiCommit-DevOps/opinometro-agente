"""Base del agente: servicio, configuración, cliente de Claude y políticas. Sin internet ni llave."""

import json
import re
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.clientes.llm import ClienteLLM, RespuestaRechazada, llamadas_de, texto_de
from app.config import RAIZ, Config, cargar_config
from app.main import app

CONFIG = Config(api_key="llave-de-prueba", modelo="claude-sonnet-5-5", modelo_rapido="claude-haiku-5-5")


class Saludo(BaseModel):
    frase: str


def cliente_simulado(texto: str = "Hola", stop_reason: str = "end_turn"):
    """ClienteLLM con el SDK real, pero con la red simulada. Devuelve también lo que se envió."""
    enviado: list[dict] = []

    def responder(peticion):
        cuerpo = json.loads(peticion.content)
        enviado.append(cuerpo)
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": cuerpo["model"],
            "content": [{"type": "text", "text": texto}], "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 1000, "output_tokens": 100}})

    cliente = ClienteLLM(CONFIG)
    cliente._sdk = anthropic.Anthropic(
        api_key="x", http_client=httpx2.Client(transport=httpx2.MockTransport(responder)))
    return cliente, enviado


# ---------- Servicio y configuración ----------

@pytest.mark.parametrize("llave, esperado", [("sk-secreta", True), ("", False)])
def test_salud_informa_si_hay_llave_sin_mostrarla(monkeypatch, llave, esperado):
    monkeypatch.setenv("ANTHROPIC_API_KEY", llave)
    r = TestClient(app).get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "llave_configurada": esperado}


def test_sin_llave_explica_que_hacer(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", " ")
    with pytest.raises(RuntimeError, match="Falta ANTHROPIC_API_KEY"):
        cargar_config()


# ---------- ClienteLLM ----------

def test_el_cliente_tiene_tiempo_limite_y_un_reintento():
    sdk = ClienteLLM(CONFIG)._sdk
    assert (sdk.timeout, sdk.max_retries) == (60, 1)


def test_completar_usa_el_modelo_principal_y_mide_el_costo():
    cliente, enviado = cliente_simulado()
    assert texto_de(cliente.completar("Saluda", sistema="Eres amable")) == "Hola"
    assert enviado[0]["model"] == "claude-sonnet-5-5"
    assert enviado[0]["messages"] == [{"role": "user", "content": "Saluda"}]
    assert enviado[0]["system"] == "Eres amable"
    assert cliente.uso.llamadas == 1
    assert cliente.uso.costo_usd == pytest.approx(0.003)  # 1000 x 2 USD + 100 x 10 USD, por millón


def test_el_respaldo_solo_se_pide_para_sonnet():
    cliente, enviado = cliente_simulado()
    cliente.completar("Hola")
    cliente.completar("Hola", modelo=CONFIG.modelo_rapido)
    assert ["fallbacks" in cuerpo for cuerpo in enviado] == [True, False]


def test_estructurado_devuelve_un_objeto_validado():
    cliente, enviado = cliente_simulado('{"frase": "Buenas"}')
    assert cliente.estructurado(Saludo, "Saluda", modelo=CONFIG.modelo_rapido) == Saludo(frase="Buenas")
    assert enviado[0]["output_config"]["format"]["type"] == "json_schema"
    assert enviado[0]["output_config"]["effort"] == "medium"


def test_un_rechazo_se_convierte_en_excepcion():
    cliente, _ = cliente_simulado(stop_reason="refusal")
    with pytest.raises(RespuestaRechazada):
        cliente.completar("Hola")


def test_llamadas_de_devuelve_solo_las_herramientas():
    texto, herramienta = SimpleNamespace(type="text", text="Voy"), SimpleNamespace(type="tool_use")
    assert llamadas_de(SimpleNamespace(content=[texto, herramienta])) == [herramienta]


# ---------- Políticas ----------

def test_las_politicas_tienen_las_seis_secciones():
    texto = (RAIZ / "datos" / "politicas.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (.+)$", texto, re.MULTILINE) == [
        "check_in_out", "limpieza", "equipos_averiados", "ruido", "compensaciones", "cancelaciones"]
