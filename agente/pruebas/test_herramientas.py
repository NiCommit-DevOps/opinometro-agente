"""A2: el modelo del primer parcial y las políticas como herramientas. Sin red: el backend es simulado."""

import json
from types import SimpleNamespace
from typing import get_args

import httpx
import pytest

from app.clientes.backend import ClienteBackend, ErrorPrediccion
from app.herramientas import clasificar_sentimiento, consultar_politica
from app.herramientas.contexto import Clasificacion, Contexto
from app.herramientas.registro import RegistroHerramientas

RESENA = "El baño estaba sucio y nadie nos dio una solución."
NEGATIVA = {"sentimiento": "Negativo", "probabilidad": 0.9765, "modo": "real"}


def armar(respuesta=NEGATIVA, estado=200, error=None):
    """Registro con el backend simulado. Devuelve (registro, contexto, textos enviados a /predict)."""
    enviados = []

    def responder(peticion):
        enviados.append(json.loads(peticion.content)["texto"])
        if error:
            raise error
        return httpx.Response(estado, json=respuesta)

    contexto = Contexto(
        backend=ClienteBackend("http://backend", httpx.MockTransport(responder)),
        token="token-de-prueba",
        mensajes_usuario=["Hola", f"Reserva R-102. {RESENA}"],
    )
    registro = RegistroHerramientas([clasificar_sentimiento.crear(contexto), consultar_politica.crear()])
    return registro, contexto, enviados


def clasificar(registro, texto=RESENA):
    return registro.ejecutar("clasificar_sentimiento", {"texto_resena": texto})


# ---------- clasificar_sentimiento ----------

def test_clasifica_y_guarda_el_resultado():
    registro, contexto, enviados = armar()
    texto, es_error = clasificar(registro)
    assert not es_error
    assert json.loads(texto) == {
        "sentimiento": "Negativo", "probabilidad": 0.9765, "requiere_revision_humana": False}
    assert contexto.clasificacion == Clasificacion(RESENA, "Negativo", 0.9765)
    assert enviados == [RESENA]


@pytest.mark.parametrize("probabilidad, revision", [(0.6999, True), (0.70, False)])
def test_menos_de_070_requiere_revision_humana(probabilidad, revision):
    registro, *_ = armar({**NEGATIVA, "probabilidad": probabilidad})
    assert json.loads(clasificar(registro)[0])["requiere_revision_humana"] is revision


def test_no_clasifica_un_texto_que_el_usuario_no_escribio():
    registro, contexto, enviados = armar()
    texto, es_error = clasificar(registro, "El hotel es pésimo")
    assert es_error and "no está en los mensajes" in texto
    assert enviados == [] and contexto.clasificacion is None


def test_ignora_diferencias_de_mayusculas_y_espacios():
    assert clasificar(armar()[0], "  el BAÑO estaba\n sucio ")[1] is False


@pytest.mark.parametrize("fallo", [
    {"error": httpx.ConnectError("apagado")},
    {"error": httpx.ReadTimeout("lento")},
    {"estado": 500},
    {"respuesta": {**NEGATIVA, "modo": "simulado"}},
    {"respuesta": {"sentimiento": "Negativo"}},
])
def test_si_falla_el_predictor_se_detiene_la_ejecucion(fallo):
    registro, contexto, _ = armar(**fallo)
    with pytest.raises(ErrorPrediccion):
        clasificar(registro)
    assert contexto.clasificacion is None


def test_un_texto_rechazado_por_el_predictor_vuelve_al_modelo():
    texto, es_error = clasificar(armar(estado=422)[0])
    assert es_error and "rechazó el texto" in texto


def test_el_predictor_tiene_diez_segundos():
    assert ClienteBackend("http://backend")._http.timeout == httpx.Timeout(10)


# ---------- consultar_politica ----------

@pytest.mark.parametrize("seccion", get_args(consultar_politica.Seccion))
def test_lee_cada_seccion(seccion):
    texto, es_error = armar()[0].ejecutar("consultar_politica", {"seccion": seccion})
    assert not es_error
    assert json.loads(texto)["texto"].startswith("- ")


def test_la_seccion_no_incluye_la_siguiente():
    politicas = consultar_politica.leer_politicas()
    assert "12:00" in politicas["check_in_out"]
    assert "##" not in politicas["check_in_out"]


# ---------- RegistroHerramientas ----------

@pytest.mark.parametrize("nombre, entrada", [
    ("consultar_politica", {"seccion": "precios"}),
    ("consultar_politica", {}),
    ("consultar_politica", {"seccion": "ruido", "extra": 1}),
    ("clasificar_sentimiento", {"texto_resena": "   "}),
    ("clasificar_sentimiento", {"texto_resena": "x" * 2001}),
])
def test_los_argumentos_invalidos_no_se_ejecutan(nombre, entrada):
    registro, _, enviados = armar()
    texto, es_error = registro.ejecutar(nombre, entrada)
    assert es_error and "Argumentos inválidos" in texto
    assert enviados == []


def test_una_herramienta_desconocida_es_un_error():
    texto, es_error = armar()[0].ejecutar("borrar_todo", {})
    assert es_error and "no existe" in texto


def test_resolver_arma_el_resultado_para_claude():
    registro, *_ = armar()
    bien = registro.resolver(SimpleNamespace(id="t1", name="consultar_politica", input={"seccion": "ruido"}))
    mal = registro.resolver(SimpleNamespace(id="t2", name="consultar_politica", input={}))
    assert (bien["type"], bien["tool_use_id"], "is_error" in bien) == ("tool_result", "t1", False)
    assert (mal["tool_use_id"], mal["is_error"]) == ("t2", True)


def test_la_definicion_para_claude_cierra_las_opciones():
    definiciones = {d["name"]: d["input_schema"] for d in armar()[0].a_api()}
    assert list(definiciones) == ["clasificar_sentimiento", "consultar_politica"]
    assert all(e["additionalProperties"] is False for e in definiciones.values())
    assert "ruido" in definiciones["consultar_politica"]["properties"]["seccion"]["enum"]
