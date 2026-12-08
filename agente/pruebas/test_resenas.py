"""A3: el especialista en reseñas. Gemini y el backend son simulados."""

import json

import httpx
import pytest
from guion import ClienteGuion, respuesta_herramientas, respuesta_texto

from app.clientes.backend import ClienteBackend, ErrorPrediccion
from app.herramientas.contexto import Clasificacion, Contexto
from app.patrones.especialistas import resenas
from app.patrones.especialistas.especialista import ErrorAgente

RESENA = "El baño estaba sucio y nadie nos dio una solución."
NEGATIVA = Clasificacion(RESENA, "Negativo", 0.9765)
CLASIFICAR = ("clasificar_sentimiento", {"texto_resena": RESENA})
POLITICA = ("consultar_politica", {"seccion": "limpieza"})
REGISTRAR = ("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Baño sucio."})


class BackendFalso:
    """Simula /predict y /casos, y guarda los casos recibidos."""

    def __init__(self, sentimiento="Negativo", probabilidad=0.9765, estado_caso=201, error_caso=None):
        self.prediccion = {"sentimiento": sentimiento, "probabilidad": probabilidad, "modo": "real"}
        self.estado_caso, self.error_caso = estado_caso, error_caso
        self.casos, self.tokens = [], []

    def __call__(self, peticion):
        if peticion.url.path == "/predict":
            return httpx.Response(200, json=self.prediccion)
        if self.error_caso:
            raise self.error_caso
        self.casos.append(json.loads(peticion.content))
        self.tokens.append(peticion.headers["Authorization"])
        return httpx.Response(self.estado_caso, json={"id": 4})


def atender(*respuestas, backend=None, mensajes=(f"Reserva R-102. {RESENA}",), **estado):
    """Ejecuta el especialista y devuelve (respuesta, cliente, backend, contexto)."""
    backend, cliente = backend or BackendFalso(), ClienteGuion(*respuestas)
    contexto = Contexto(ClienteBackend("http://backend", httpx.MockTransport(backend)), "token-rosa",
                        list(mensajes), **estado)
    conversacion = [{"role": "user", "content": m} for m in mensajes]
    return resenas.crear(cliente, contexto).atender(conversacion), cliente, backend, contexto


def resultados(cliente, vuelta):
    """Resultados de herramientas que Gemini recibió en esa llamada."""
    return cliente.llamadas[vuelta]["mensajes"][-1]["content"]


# ---------- Flujo principal ----------

def test_una_resena_negativa_registra_un_caso():
    texto, cliente, backend, contexto = atender(
        respuesta_herramientas(CLASIFICAR), respuesta_herramientas(POLITICA, REGISTRAR),
        respuesta_texto("Registré el caso 4."))
    assert texto == "Registré el caso 4."
    assert contexto.caso_id == 4
    assert backend.casos == [{"codigo_reserva": "R-102", "resena": RESENA, "sentimiento": "Negativo",
                              "probabilidad": 0.9765, "resumen": "Baño sucio."}]
    assert backend.tokens == ["Bearer token-rosa"]
    assert cliente.llamadas[0]["modelo"] == "modelo-principal"


def test_los_resultados_de_un_turno_vuelven_en_un_solo_mensaje():
    _, cliente, *_ = atender(respuesta_herramientas(CLASIFICAR, POLITICA), respuesta_texto("Listo"))
    mensajes = cliente.llamadas[1]["mensajes"]
    assert [m["role"] for m in mensajes] == ["user", "assistant", "user"]
    assert [(r["type"], r["tool_use_id"]) for r in mensajes[-1]["content"]] == [
        ("tool_result", "t1"), ("tool_result", "t2")]


# ---------- Reglas de registrar_caso: se cumplen aunque Gemini se equivoque ----------

@pytest.mark.parametrize("sentimiento, probabilidad", [("Positivo", 0.95), ("Negativo", 0.6999), ("Positivo", 0.521)])
def test_una_resena_positiva_o_dudosa_no_abre_un_caso(sentimiento, probabilidad):
    _, cliente, backend, _ = atender(
        respuesta_herramientas(CLASIFICAR), respuesta_herramientas(REGISTRAR), respuesta_texto("Sin caso"),
        backend=BackendFalso(sentimiento, probabilidad))
    assert resultados(cliente, 2)[0]["is_error"]
    assert backend.casos == []


def test_no_registra_sin_clasificar_antes():
    _, cliente, backend, _ = atender(respuesta_herramientas(REGISTRAR), respuesta_texto("Falta clasificar"))
    assert "Primero hay que clasificar" in resultados(cliente, 1)[0]["content"]
    assert backend.casos == []


def test_una_resena_tiene_un_solo_caso():
    _, cliente, backend, _ = atender(
        respuesta_herramientas(REGISTRAR, REGISTRAR), respuesta_texto("Listo"), clasificacion=NEGATIVA)
    assert len(backend.casos) == 1
    assert "ya tiene el caso 4" in resultados(cliente, 1)[1]["content"]


@pytest.mark.parametrize("mensaje", [RESENA, f"Reserva R-1023. {RESENA}", f"Reserva XR-102. {RESENA}"])
def test_no_acepta_un_codigo_que_el_usuario_no_dio(mensaje):
    _, cliente, backend, _ = atender(
        respuesta_herramientas(REGISTRAR), respuesta_texto("Falta el código"), mensajes=[mensaje],
        clasificacion=NEGATIVA)
    assert "no dio ese código" in resultados(cliente, 1)[0]["content"]
    assert backend.casos == []


@pytest.mark.parametrize("codigo", ["102", "R-", "R-1; DROP"])
def test_no_acepta_un_codigo_mal_escrito(codigo):
    _, cliente, backend, _ = atender(
        respuesta_herramientas(("registrar_caso", {**REGISTRAR[1], "codigo_reserva": codigo})),
        respuesta_texto("Corregir"), clasificacion=NEGATIVA)
    assert "Argumentos inválidos" in resultados(cliente, 1)[0]["content"]
    assert backend.casos == []


def test_si_falla_el_backend_el_modelo_se_entera_de_que_no_hay_caso():
    for backend, aviso in [(BackendFalso(estado_caso=500), "no se registró"),
                           (BackendFalso(error_caso=httpx.ConnectError("x")), "no se registró"),
                           (BackendFalso(error_caso=httpx.ReadTimeout("x")), "no se sabe")]:
        _, cliente, _, contexto = atender(
            respuesta_herramientas(REGISTRAR), respuesta_texto("Falló"), backend=backend, clasificacion=NEGATIVA)
        assert aviso in resultados(cliente, 1)[0]["content"]
        assert contexto.caso_id is None


# ---------- Memoria entre turnos ----------

def test_al_llegar_el_codigo_continua_sin_clasificar_de_nuevo():
    _, cliente, backend, contexto = atender(
        respuesta_herramientas(REGISTRAR), respuesta_texto("Listo"), mensajes=[RESENA, "r-102"],
        clasificacion=NEGATIVA)
    assert "ya está clasificada (Negativo, probabilidad 0.9765), sin caso" in cliente.llamadas[0]["sistema"]
    assert contexto.caso_id == 4


@pytest.mark.parametrize("anterior, caso_esperado", [("Otra reseña", None), (RESENA.upper(), 4)])
def test_otra_resena_desvincula_el_caso_anterior(anterior, caso_esperado):
    *_, contexto = atender(respuesta_herramientas(CLASIFICAR), respuesta_texto("Listo"),
                           clasificacion=Clasificacion(anterior, "Negativo", 0.9), caso_id=4)
    assert contexto.caso_id == caso_esperado
    assert contexto.clasificacion == NEGATIVA


# ---------- Topes y fallos ----------

def test_se_detiene_a_las_ocho_vueltas():
    with pytest.raises(ErrorAgente, match="8 vueltas"):
        atender(*[respuesta_herramientas(POLITICA)] * 8)


def test_ocho_herramientas_se_permiten():
    assert atender(respuesta_herramientas(*[POLITICA] * 8), respuesta_texto("Listo"))[0] == "Listo"


def test_si_un_turno_supera_el_tope_no_ejecuta_ninguna_herramienta():
    backend = BackendFalso()
    with pytest.raises(ErrorAgente, match="8 herramientas"):
        atender(respuesta_herramientas(REGISTRAR, *[POLITICA] * 8), backend=backend, clasificacion=NEGATIVA)
    assert backend.casos == []


@pytest.mark.parametrize("respuesta", [respuesta_texto("a medias", "max_tokens"), respuesta_texto("")])
def test_una_respuesta_cortada_o_vacia_es_un_error(respuesta):
    with pytest.raises(ErrorAgente):
        atender(respuesta)


def test_el_fallo_del_predictor_detiene_al_especialista():
    backend = BackendFalso()
    backend.prediccion["modo"] = "simulado"
    with pytest.raises(ErrorPrediccion):
        atender(respuesta_herramientas(CLASIFICAR), backend=backend)
