"""A5: API, memoria y traza. Claude y el backend son simulados; PostgreSQL es real."""

import json
import os
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient
from guion import ClienteGuion, respuesta_herramientas, respuesta_texto

from app.clientes.backend import ClienteBackend
from app.controladores.mensajes import obtener_backend, obtener_cliente
from app.main import app
from app.orquestador import RESPUESTA_ERROR_AGENTE, RESPUESTA_ERROR_PREDICCION
from app.patrones.router.enrutador import Ruta
from app.persistencia.base_datos import obtener_sesion

RESENA = "El baño estaba sucio y nadie nos dio una solución."
MENSAJE = f"Reserva R-102. {RESENA}"
CLASIFICAR = respuesta_herramientas(("clasificar_sentimiento", {"texto_resena": RESENA}))
REGISTRAR = respuesta_herramientas(("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Baño sucio."}))


def pedir(pregunta):
    return ("pedir_informacion", {"pregunta": pregunta})


def ruta(destino, confianza=0.95):
    return Ruta(destino=destino, confianza=confianza, motivo="prueba")


def token(usuario_id, rol, horas=8, secreto=None):
    vence = datetime.now(timezone.utc) + timedelta(hours=horas)
    datos = {"sub": str(usuario_id), "rol": rol, "exp": vence}
    return jwt.encode(datos, secreto or os.environ["JWT_SECRETO"], algorithm="HS256")


ROSA = token(2, "RECEPCIONISTA")
OTRO = token(3, "RECEPCIONISTA")
ADMIN = token(1, "ADMIN")


def cabecera(t):
    return {"Authorization": f"Bearer {t}"}


class Agente:
    """Cliente de la API con Claude y el backend simulados."""

    def __init__(self):
        self.http = TestClient(app)
        self.prediccion = {"sentimiento": "Negativo", "probabilidad": 0.9765, "modo": "real"}
        self.claude = None
        self.compensacion = 201  # estado que responde el backend, o None si está apagado
        self.compensaciones = []  # (token, datos) que recibió el backend
        app.dependency_overrides[obtener_backend] = lambda: ClienteBackend(
            "http://backend", httpx.MockTransport(self._backend))

    def _backend(self, peticion):
        if peticion.url.path == "/predict":
            if self.prediccion is None:
                raise httpx.ConnectError("apagado")
            return httpx.Response(200, json=self.prediccion)
        if peticion.url.path == "/casos/4/compensacion":
            if self.compensacion is None:
                raise httpx.ConnectError("apagado")
            datos = json.loads(peticion.content)
            self.compensaciones.append((peticion.headers["Authorization"], datos))
            return httpx.Response(self.compensacion, json=datos)
        if peticion.url.path == "/casos/4":
            return httpx.Response(200, json={"descuento": 10})
        return httpx.Response(201, json={"id": 4})

    def enviar(self, mensaje, *respuestas, conversacion=None, t=ROSA):
        self.claude = ClienteGuion(*respuestas)
        app.dependency_overrides[obtener_cliente] = lambda: self.claude
        return self.http.post("/agente/mensajes", headers=cabecera(t),
                              json={"conversacion_id": conversacion, "mensaje": mensaje})

    def get(self, ruta_api, t=ROSA):
        return self.http.get(f"/agente/{ruta_api}", headers=cabecera(t))

    def traza(self, respuesta):
        return self.get(f"ejecuciones/{respuesta.json()['ejecucion_id']}").json()


@pytest.fixture
def agente(sesion):
    app.dependency_overrides[obtener_sesion] = lambda: sesion
    yield Agente()
    app.dependency_overrides.clear()


# ---------- Enviar un mensaje ----------

def test_una_resena_negativa_deja_la_traza_completa(agente):
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_texto("Registré el caso 4."))
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo == {
        "conversacion_id": cuerpo["conversacion_id"], "ejecucion_id": cuerpo["ejecucion_id"],
        "estado": "RESPONDIDO", "ruta": "resenas", "respuesta": "Registré el caso 4.",
        "clasificacion": {"sentimiento": "Negativo", "probabilidad": 0.9765}, "caso_id": 4}

    traza = agente.traza(r)
    assert [(p["orden"], p["tipo"], p["nombre"]) for p in traza["pasos"]] == [
        (1, "RUTA", "resenas"), (2, "HERRAMIENTA", "clasificar_sentimiento"), (3, "HERRAMIENTA", "registrar_caso")]
    assert traza["pasos"][0]["resultado"]["confianza"] == 0.95
    assert traza["pasos"][1]["entrada"] == {"texto_resena": RESENA}
    assert traza["pasos"][1]["resultado"]["probabilidad"] == 0.9765
    assert all(p["duracion_ms"] >= 0 for p in traza["pasos"])
    assert (traza["mensaje"], traza["estado"], traza["confianza_ruta"]) == (MENSAJE, "RESPONDIDO", 0.95)
    assert (traza["tokens_entrada"], traza["tokens_salida"], traza["costo_usd"]) == (1000, 100, 0.003)


def test_la_traza_no_guarda_el_token(agente):
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_texto("Listo"))
    assert ROSA not in json.dumps(agente.traza(r))


def test_un_error_de_herramienta_queda_en_la_traza(agente):
    r = agente.enviar("Hola", ruta("consultas"),
                      respuesta_herramientas(("consultar_politica", {"seccion": "precios"})), respuesta_texto("No sé"))
    assert "Argumentos inválidos" in agente.traza(r)["pasos"][1]["resultado"]["error"]


# ---------- Estados ----------

def test_fuera_de_alcance(agente):
    assert agente.enviar("Haz un programa", ruta("fuera_de_alcance")).json()["estado"] == "FUERA_DE_ALCANCE"


def test_si_falta_la_resena_la_pide_y_termina_el_turno(agente):
    r = agente.enviar("Quiero responder una reseña", ruta("resenas"), respuesta_herramientas(pedir("¿Cuál es?")))
    assert (r.json()["estado"], r.json()["respuesta"]) == ("FALTA_INFORMACION", "¿Cuál es?")
    assert agente.traza(r)["pasos"][1]["resultado"] == {"pregunta": "¿Cuál es?"}


def test_la_pregunta_se_hace_despues_de_las_demas_herramientas(agente):
    r = agente.enviar(RESENA, ruta("resenas"), respuesta_herramientas(
        pedir("¿Código?"), ("clasificar_sentimiento", {"texto_resena": RESENA})))
    assert r.json()["estado"] == "FALTA_INFORMACION"
    assert r.json()["clasificacion"]["sentimiento"] == "Negativo"


def test_poca_confianza_pide_una_aclaracion(agente):
    r = agente.enviar("Ayuda", ruta("resenas", 0.3), respuesta_texto("¿Qué necesitas?")).json()
    assert (r["estado"], r["ruta"]) == ("FALTA_INFORMACION", "general")


def test_una_clasificacion_dudosa_queda_para_revision_humana(agente):
    agente.prediccion.update(sentimiento="Positivo", probabilidad=0.5206)
    r = agente.enviar(RESENA, ruta("resenas"), CLASIFICAR, respuesta_texto("Borrador")).json()
    assert (r["estado"], r["caso_id"]) == ("REVISION_HUMANA", None)
    # Solo el turno que clasificó: lo que siga en la conversación es normal.
    sigue = agente.enviar("Gracias", ruta("general"), respuesta_texto("De nada"), conversacion=r["conversacion_id"])
    assert sigue.json()["estado"] == "RESPONDIDO"


def test_el_fallo_del_predictor_no_inventa_un_sentimiento(agente):
    agente.prediccion = None
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR)
    assert (r.status_code, r.json()["estado"]) == (200, "ERROR_PREDICCION")
    assert r.json()["respuesta"] == RESPUESTA_ERROR_PREDICCION
    assert r.json()["clasificacion"] is None
    ultimo = agente.traza(r)["pasos"][-1]
    assert (ultimo["tipo"], ultimo["nombre"]) == ("ERROR", "clasificar_sentimiento")


@pytest.mark.parametrize("respuestas", [
    [],  # falla el router
    [ruta("resenas")],  # falla el especialista
    [ruta("consultas"), *[respuesta_herramientas(("consultar_politica", {"seccion": "ruido"}))] * 6],  # tope
])
def test_si_falla_claude_termina_en_error_del_agente(agente, respuestas):
    r = agente.enviar("Hola", *respuestas)
    assert (r.json()["estado"], r.json()["respuesta"]) == ("ERROR_AGENTE", RESPUESTA_ERROR_AGENTE)
    assert agente.traza(r)["pasos"][-1]["tipo"] == "ERROR"


# ---------- Memoria ----------

def test_la_conversacion_recuerda_la_resena_y_su_clasificacion(agente):
    primero = agente.enviar(RESENA, ruta("resenas"), CLASIFICAR,
                            respuesta_herramientas(pedir("¿Cuál es el código?"))).json()
    segundo = agente.enviar("R-102", ruta("resenas"), REGISTRAR, respuesta_texto("Caso 4."),
                            conversacion=primero["conversacion_id"]).json()
    assert (segundo["caso_id"], segundo["estado"]) == (4, "RESPONDIDO")
    assert "ya está clasificada (Negativo" in agente.claude.llamadas[1]["sistema"]

    conversacion = agente.get(f"conversaciones/{primero['conversacion_id']}").json()
    assert [m["content"] for m in conversacion["historial"]] == [RESENA, "¿Cuál es el código?", "R-102", "Caso 4."]
    assert conversacion["caso_id"] == 4


def test_a_claude_llegan_solo_los_ultimos_mensajes(agente):
    conversacion = None
    for i in range(12):
        conversacion = agente.enviar(f"m{i}", ruta("general"), respuesta_texto("ok"),
                                     conversacion=conversacion).json()["conversacion_id"]
    enviados = agente.claude.llamadas[1]["mensajes"]
    assert len(enviados) == 21
    assert enviados[0] == {"role": "user", "content": "m1"}


# ---------- Permisos ----------

def test_cada_uno_ve_solo_sus_conversaciones(agente):
    c = agente.enviar("Hola", ruta("general"), respuesta_texto("¡Hola!")).json()["conversacion_id"]
    for t in (OTRO, ADMIN):
        assert agente.get(f"conversaciones/{c}", t).status_code == 404
        assert agente.enviar("Hola", conversacion=c, t=t).status_code == 404


def test_la_traza_ajena_solo_la_ve_el_administrador(agente):
    e = agente.enviar("Hola", ruta("general"), respuesta_texto("¡Hola!")).json()["ejecucion_id"]
    assert [agente.get(f"ejecuciones/{e}", t).status_code for t in (ROSA, OTRO, ADMIN)] == [200, 404, 200]
    assert [[x["id"] for x in agente.get("ejecuciones", t).json()] for t in (ROSA, OTRO, ADMIN)] == [[e], [], [e]]


@pytest.mark.parametrize("t", ["", "x", token(1, "ADMIN", horas=-1), token(1, "ADMIN", secreto="z" * 32)])
def test_sin_un_token_valido_responde_401(agente, t):
    assert agente.get("ejecuciones", t).status_code == 401
    assert agente.get("conversaciones/1", t).status_code == 401
    assert agente.enviar("Hola", t=t).status_code == 401


# ---------- Validación ----------

@pytest.mark.parametrize("mensaje", ["", "   ", "x" * 2501, "a\x00b"])
def test_un_mensaje_invalido_responde_422_sin_llamar_a_claude(agente, mensaje):
    assert agente.enviar(mensaje).status_code == 422
    assert agente.claude.llamadas == []


@pytest.mark.parametrize("identificador, esperado", [("2147483647", 404), ("2147483648", 422), ("0", 422)])
def test_identificadores_inexistentes_o_invalidos(agente, identificador, esperado):
    assert agente.get(f"ejecuciones/{identificador}").status_code == esperado
    assert agente.get(f"conversaciones/{identificador}").status_code == esperado


def test_sin_llave_responde_503(agente, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    r = agente.http.post("/agente/mensajes", headers=cabecera(ROSA), json={"mensaje": "Hola"})
    assert r.status_code == 503
