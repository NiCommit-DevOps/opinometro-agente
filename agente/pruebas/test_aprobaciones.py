"""A6: Human in the loop. Claude y el backend son simulados; PostgreSQL es real."""

import json

import pytest
from anthropic.types.beta import BetaThinkingBlock
from guion import ClienteGuion, respuesta_herramientas, respuesta_texto
from test_api import ADMIN, CLASIFICAR, MENSAJE, REGISTRAR, RESENA, ROSA, agente, cabecera, ruta  # noqa: F401

from app.controladores.mensajes import obtener_cliente
from app.main import app
from app.patrones.human_in_the_loop.politica_aprobacion import Nivel, PoliticaAprobacion
from app.patrones.human_in_the_loop.punto_de_control import Llamada, PuntoDeControl

COMPENSAR = ("aplicar_compensacion", {"porcentaje": 20, "motivo": "Limpieza y equipo averiado."})


@pytest.fixture
def pendiente(agente):  # noqa: F811
    """Respuesta de un mensaje que dejó una propuesta pendiente."""
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(COMPENSAR))
    assert r.json()["estado"] == "PENDIENTE_APROBACION"
    return r.json()


def decidir(agente, cuerpo, *respuestas, t=ADMIN, aprobacion=None):  # noqa: F811
    if aprobacion is None:
        aprobacion = agente.get("aprobaciones", ADMIN).json()[0]["id"]
    agente.claude = ClienteGuion(*respuestas)
    app.dependency_overrides[obtener_cliente] = lambda: agente.claude
    return agente.http.post(f"/agente/aprobaciones/{aprobacion}/decision", headers=cabecera(t), json=cuerpo)


def resultado_para_claude(agente):  # noqa: F811
    """Lo que Claude recibió sobre la decisión."""
    return json.loads(agente.claude.llamadas[0]["mensajes"][-1]["content"][-1]["content"])


# ---------- Política ----------

@pytest.mark.parametrize("herramienta, nivel", [
    ("clasificar_sentimiento", Nivel.AUTOMATICO), ("consultar_politica", Nivel.AUTOMATICO),
    ("registrar_caso", Nivel.NOTIFICAR), ("aplicar_compensacion", Nivel.APROBAR), ("desconocida", Nivel.APROBAR),
])
def test_nivel_de_cada_herramienta(herramienta, nivel):
    assert PoliticaAprobacion().evaluar(herramienta) is nivel


# ---------- Pausa ----------

def test_el_agente_se_detiene_sin_aplicar_el_descuento(agente, pendiente):  # noqa: F811
    assert pendiente["caso_id"] == 4
    assert "20 %" in pendiente["respuesta"]
    assert agente.compensaciones == []
    traza = agente.get(f"ejecuciones/{pendiente['ejecucion_id']}").json()
    assert [(p["tipo"], p["nombre"], p["nivel"]) for p in traza["pasos"][1:]] == [
        ("HERRAMIENTA", "clasificar_sentimiento", "AUTOMATICO"), ("HERRAMIENTA", "registrar_caso", "NOTIFICAR"),
        ("PAUSA", "aplicar_compensacion", "APROBAR")]


def test_el_administrador_ve_la_propuesta_con_su_contexto(agente, pendiente):  # noqa: F811
    [propuesta] = agente.get("aprobaciones", ADMIN).json()
    assert propuesta["accion"] == {"nombre": "aplicar_compensacion", "entrada": COMPENSAR[1]}
    assert propuesta["contexto"] == {"resena": RESENA, "sentimiento": "Negativo", "probabilidad": 0.9765,
                                     "razon": "Limpieza y equipo averiado."}
    assert "punto_de_control" not in propuesta


def test_la_conversacion_no_acepta_mensajes_mientras_espera(agente, pendiente):  # noqa: F811
    r = agente.enviar("¿Ya está?", conversacion=pendiente["conversacion_id"])
    assert r.status_code == 409
    assert agente.claude.llamadas == []


@pytest.mark.parametrize("llamada", [
    ("aplicar_compensacion", {"porcentaje": 50, "motivo": "x"}), ("aplicar_compensacion", {"porcentaje": 10})])
def test_una_propuesta_invalida_vuelve_a_claude_sin_pausar(agente, llamada):  # noqa: F811
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(llamada),
                      respuesta_texto("Corregido"))
    assert r.json()["estado"] == "RESPONDIDO"
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_no_se_propone_sin_un_caso_registrado(agente):  # noqa: F811
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, respuesta_herramientas(COMPENSAR), respuesta_texto("Ok"))
    assert "registrar el caso" in agente.traza(r)["pasos"][-1]["resultado"]["error"]


def test_en_un_mismo_turno_primero_se_registra_el_caso(agente):  # noqa: F811
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, respuesta_herramientas(
        COMPENSAR, ("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Sucio"})))
    assert r.json()["estado"] == "PENDIENTE_APROBACION"
    decidir(agente, {"decision": "aprobar"}, respuesta_texto("Listo"))
    assert len(agente.claude.llamadas[0]["mensajes"][-1]["content"]) == 2  # ambos resultados, en un mensaje


# ---------- Decidir ----------

def test_aprobar_aplica_el_descuento_y_retoma_la_conversacion(agente, pendiente):  # noqa: F811
    r = decidir(agente, {"decision": "aprobar"}, respuesta_texto("Se aplicó el 20 %."))
    assert r.status_code == 200
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"], r.json()["estado"]) == ("APROBADA", 20, "RESPONDIDO")
    assert agente.compensaciones == [(f"Bearer {ADMIN}", COMPENSAR[1])]  # con el token del administrador
    assert resultado_para_claude(agente) == {"decision": "APROBADA", "porcentaje_aplicado": 20}

    conversacion = agente.get(f"conversaciones/{pendiente['conversacion_id']}").json()
    assert conversacion["historial"][-1] == {"role": "assistant", "content": "Se aplicó el 20 %."}
    traza = agente.get(f"ejecuciones/{pendiente['ejecucion_id']}").json()
    assert [(p["orden"], p["tipo"]) for p in traza["pasos"][3:]] == [
        (4, "PAUSA"), (5, "DECISION_HUMANA"), (6, "HERRAMIENTA")]
    assert (traza["estado"], traza["ruta"], traza["tokens_entrada"]) == ("RESPONDIDO", "resenas", 2000)
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_corregir_aplica_el_porcentaje_del_administrador(agente, pendiente):  # noqa: F811
    r = decidir(agente, {"decision": "corregir", "porcentaje": 10, "motivo": "Solo limpieza"}, respuesta_texto("10 %"))
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"]) == ("CORREGIDA", 10)
    assert agente.compensaciones[0][1] == {"porcentaje": 10, "motivo": "Solo limpieza"}
    assert resultado_para_claude(agente)["motivo_del_administrador"] == "Solo limpieza"


def test_rechazar_no_aplica_nada(agente, pendiente):  # noqa: F811
    r = decidir(agente, {"decision": "rechazar", "motivo": "Sin pruebas"}, respuesta_texto("Lamentamos..."))
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"], r.json()["estado"]) == ("RECHAZADA", None, "RESPONDIDO")
    assert agente.compensaciones == []
    assert "NO se aplicó" in resultado_para_claude(agente)["indicacion"]


@pytest.mark.parametrize("cuerpo, error", [
    ({"decision": "rechazar", "motivo": "No"}, "ya rechazó"), ({"decision": "aprobar"}, "ya tiene una compensación")])
def test_un_caso_decidido_no_admite_otra_propuesta(agente, pendiente, cuerpo, error):  # noqa: F811
    # Ni al retomar, ni en un mensaje posterior.
    r = decidir(agente, cuerpo, respuesta_herramientas(COMPENSAR), respuesta_texto("Entendido"))
    assert r.json()["estado"] == "RESPONDIDO"
    assert error in agente.claude.llamadas[1]["mensajes"][-1]["content"][0]["content"]
    otro = agente.enviar("Insisto", ruta("resenas"), respuesta_herramientas(COMPENSAR), respuesta_texto("No"),
                         conversacion=pendiente["conversacion_id"])
    assert otro.json()["estado"] == "RESPONDIDO"
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_al_retomar_claude_recibe_el_mismo_contexto(agente):  # noqa: F811
    agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(COMPENSAR))
    original = agente.claude.llamadas[-1]
    decidir(agente, {"decision": "aprobar"}, respuesta_texto("Listo"))
    retomada = agente.claude.llamadas[0]
    assert retomada["sistema"] == original["sistema"]
    assert retomada["herramientas"] == original["herramientas"]
    assert [m["role"] for m in retomada["mensajes"]] == ["user", "assistant"] * 3 + ["user"]
    assert retomada["mensajes"][0] == {"role": "user", "content": MENSAJE}


# ---------- Excepciones ----------

def test_solo_decide_el_administrador(agente, pendiente):  # noqa: F811
    assert agente.get("aprobaciones", ROSA).status_code == 403
    assert decidir(agente, {"decision": "aprobar"}, t=ROSA).status_code == 403
    assert agente.compensaciones == []


@pytest.mark.parametrize("cuerpo", [
    {}, {"decision": "otra"}, {"decision": "rechazar"}, {"decision": "rechazar", "motivo": "  "},
    {"decision": "corregir", "porcentaje": 10}, {"decision": "corregir", "motivo": "x"},
    {"decision": "corregir", "porcentaje": 4, "motivo": "x"}, {"decision": "corregir", "porcentaje": 21, "motivo": "x"},
    {"decision": "aprobar", "porcentaje": 10},
])
def test_una_decision_invalida_responde_422_y_sigue_pendiente(agente, pendiente, cuerpo):  # noqa: F811
    assert decidir(agente, cuerpo).status_code == 422
    assert len(agente.get("aprobaciones", ADMIN).json()) == 1


def test_decidir_dos_veces_responde_409(agente, pendiente):  # noqa: F811
    a = agente.get("aprobaciones", ADMIN).json()[0]["id"]
    assert decidir(agente, {"decision": "aprobar"}, respuesta_texto("Listo"), aprobacion=a).status_code == 200
    assert decidir(agente, {"decision": "rechazar", "motivo": "x"}, aprobacion=a).status_code == 409
    assert len(agente.compensaciones) == 1


def test_una_propuesta_inexistente_responde_404(agente):  # noqa: F811
    assert decidir(agente, {"decision": "aprobar"}, aprobacion=2147483647).status_code == 404


@pytest.mark.parametrize("fallo", [None, 500, 403])
def test_si_falla_el_backend_vuelve_a_quedar_pendiente(agente, pendiente, fallo):  # noqa: F811
    agente.compensacion = fallo
    assert decidir(agente, {"decision": "aprobar"}).status_code == 503
    assert agente.claude.llamadas == []
    agente.compensacion = 201
    assert decidir(agente, {"decision": "aprobar"}, respuesta_texto("Listo")).json()["estado"] == "RESPONDIDO"


def test_si_ya_estaba_aplicado_informa_el_porcentaje_real(agente, pendiente):  # noqa: F811
    agente.compensacion = 409
    r = decidir(agente, {"decision": "aprobar"}, respuesta_texto("Listo"))
    assert r.json()["porcentaje_aplicado"] == 10  # el que está en el backend, no el propuesto


def test_si_falla_claude_despues_se_conserva_la_decision(agente, pendiente):  # noqa: F811
    r = decidir(agente, {"decision": "aprobar"})
    assert (r.status_code, r.json()["decision"], r.json()["estado"]) == (200, "APROBADA", "ERROR_AGENTE")
    assert len(agente.compensaciones) == 1
    assert agente.get("aprobaciones", ADMIN).json() == []
    # La conversación vuelve a aceptar mensajes.
    sigue = agente.enviar("Hola", ruta("general"), respuesta_texto("Hola"), conversacion=pendiente["conversacion_id"])
    assert sigue.status_code == 200


# ---------- Punto de control ----------

def test_el_punto_de_control_conserva_el_razonamiento_firmado():
    bloque = BetaThinkingBlock(type="thinking", thinking="", signature="firma")
    punto = PuntoDeControl("sistema", [{"role": "assistant", "content": [bloque]}], [], [Llamada("t1", "x", {"a": 1})])
    recuperado = PuntoDeControl.desde_json(json.loads(json.dumps(punto.a_json())))
    assert recuperado.mensajes[0]["content"] == [{"type": "thinking", "thinking": "", "signature": "firma"}]
    assert recuperado.llamadas_pendientes == [Llamada("t1", "x", {"a": 1})]
