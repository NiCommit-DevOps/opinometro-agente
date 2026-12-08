"""A6: Human in the loop. Gemini y el backend son simulados; PostgreSQL es real."""

import json

import pytest
from apoyo import ADMIN, CLASIFICAR, MENSAJE, REGISTRAR, RESENA, ROSA, ruta
from guion import respuesta_herramientas, respuesta_texto

from app.clientes.llm import Bloque
from app.patrones.human_in_the_loop.politica_aprobacion import Nivel, PoliticaAprobacion
from app.patrones.human_in_the_loop.punto_de_control import Llamada, PuntoDeControl

COMPENSAR = ("aplicar_compensacion", {"porcentaje": 20, "motivo": "Limpieza y equipo averiado."})


@pytest.fixture
def pendiente(agente):
    """Respuesta de un mensaje que dejó una propuesta pendiente."""
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(COMPENSAR))
    assert r.json()["estado"] == "PENDIENTE_APROBACION"
    return r.json()


def resultado_para_modelo(agente):
    """Lo que Gemini recibió sobre la decisión."""
    return json.loads(agente.modelo.llamadas[0]["mensajes"][-1]["content"][-1]["content"])


# ---------- Política ----------

@pytest.mark.parametrize("herramienta, nivel", [
    ("clasificar_sentimiento", Nivel.AUTOMATICO), ("consultar_politica", Nivel.AUTOMATICO),
    ("registrar_caso", Nivel.NOTIFICAR), ("aplicar_compensacion", Nivel.APROBAR), ("desconocida", Nivel.APROBAR),
])
def test_nivel_de_cada_herramienta(herramienta, nivel):
    assert PoliticaAprobacion().evaluar(herramienta) is nivel


# ---------- Pausa ----------

def test_el_agente_se_detiene_sin_aplicar_el_descuento(agente, pendiente):
    assert pendiente["caso_id"] == 4
    assert "20 %" in pendiente["respuesta"]
    assert agente.compensaciones == []
    traza = agente.get(f"ejecuciones/{pendiente['ejecucion_id']}").json()
    assert [(p["tipo"], p["nombre"], p["nivel"]) for p in traza["pasos"][1:]] == [
        ("HERRAMIENTA", "clasificar_sentimiento", "AUTOMATICO"), ("HERRAMIENTA", "registrar_caso", "NOTIFICAR"),
        ("PAUSA", "aplicar_compensacion", "APROBAR")]


def test_el_administrador_ve_la_propuesta_con_su_contexto(agente, pendiente):
    [propuesta] = agente.get("aprobaciones", ADMIN).json()
    assert propuesta["accion"] == {"nombre": "aplicar_compensacion", "entrada": COMPENSAR[1]}
    assert propuesta["contexto"] == {"resena": RESENA, "sentimiento": "Negativo", "probabilidad": 0.9765,
                                     "razon": "Limpieza y equipo averiado."}
    assert "punto_de_control" not in propuesta


def test_la_conversacion_no_acepta_mensajes_mientras_espera(agente, pendiente):
    r = agente.enviar("¿Ya está?", conversacion=pendiente["conversacion_id"])
    assert r.status_code == 409
    assert agente.modelo.llamadas == []


@pytest.mark.parametrize("llamada", [
    ("aplicar_compensacion", {"porcentaje": 50, "motivo": "x"}), ("aplicar_compensacion", {"porcentaje": 10})])
def test_una_propuesta_invalida_vuelve_al_modelo_sin_pausar(agente, llamada):
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(llamada),
                      respuesta_texto("Corregido"))
    assert r.json()["estado"] == "RESPONDIDO"
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_no_se_propone_sin_un_caso_registrado(agente):
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, respuesta_herramientas(COMPENSAR), respuesta_texto("Ok"))
    assert "registrar el caso" in agente.traza(r)["pasos"][-1]["resultado"]["error"]


def test_en_un_mismo_turno_primero_se_registra_el_caso(agente):
    r = agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, respuesta_herramientas(
        COMPENSAR, ("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Sucio"})))
    assert r.json()["estado"] == "PENDIENTE_APROBACION"
    agente.decidir({"decision": "aprobar"}, respuesta_texto("Listo"))
    assert len(agente.modelo.llamadas[0]["mensajes"][-1]["content"]) == 2  # ambos resultados, en un mensaje


# ---------- Decidir ----------

def test_aprobar_aplica_el_descuento_y_retoma_la_conversacion(agente, pendiente):
    r = agente.decidir({"decision": "aprobar"}, respuesta_texto("Se aplicó el 20 %."))
    assert r.status_code == 200
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"], r.json()["estado"]) == ("APROBADA", 20, "RESPONDIDO")
    assert agente.compensaciones == [(f"Bearer {ADMIN}", COMPENSAR[1])]  # con el token del administrador
    assert resultado_para_modelo(agente) == {"decision": "APROBADA", "porcentaje_aplicado": 20}

    conversacion = agente.get(f"conversaciones/{pendiente['conversacion_id']}").json()
    assert conversacion["historial"][-1] == {"role": "assistant", "content": "Se aplicó el 20 %."}
    traza = agente.get(f"ejecuciones/{pendiente['ejecucion_id']}").json()
    assert [(p["orden"], p["tipo"]) for p in traza["pasos"][3:]] == [
        (4, "PAUSA"), (5, "DECISION_HUMANA"), (6, "HERRAMIENTA")]
    assert (traza["estado"], traza["ruta"], traza["tokens_entrada"]) == ("RESPONDIDO", "resenas", 2000)
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_corregir_aplica_el_porcentaje_del_administrador(agente, pendiente):
    r = agente.decidir({"decision": "corregir", "porcentaje": 10, "motivo": "Solo limpieza"}, respuesta_texto("10 %"))
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"]) == ("CORREGIDA", 10)
    assert agente.compensaciones[0][1] == {"porcentaje": 10, "motivo": "Solo limpieza"}
    assert resultado_para_modelo(agente)["motivo_del_administrador"] == "Solo limpieza"


def test_rechazar_no_aplica_nada(agente, pendiente):
    r = agente.decidir({"decision": "rechazar", "motivo": "Sin pruebas"}, respuesta_texto("Lamentamos..."))
    assert (r.json()["decision"], r.json()["porcentaje_aplicado"], r.json()["estado"]) == ("RECHAZADA", None, "RESPONDIDO")
    assert agente.compensaciones == []
    assert "NO se aplicó" in resultado_para_modelo(agente)["indicacion"]


@pytest.mark.parametrize("cuerpo, error", [
    ({"decision": "rechazar", "motivo": "No"}, "ya rechazó"), ({"decision": "aprobar"}, "ya tiene una compensación")])
def test_un_caso_decidido_no_admite_otra_propuesta(agente, pendiente, cuerpo, error):
    # Ni al retomar, ni en un mensaje posterior.
    r = agente.decidir(cuerpo, respuesta_herramientas(COMPENSAR), respuesta_texto("Entendido"))
    assert r.json()["estado"] == "RESPONDIDO"
    assert error in agente.modelo.llamadas[1]["mensajes"][-1]["content"][0]["content"]
    otro = agente.enviar("Insisto", ruta("resenas"), respuesta_herramientas(COMPENSAR), respuesta_texto("No"),
                         conversacion=pendiente["conversacion_id"])
    assert otro.json()["estado"] == "RESPONDIDO"
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_al_retomar_el_modelo_recibe_el_mismo_contexto(agente):
    agente.enviar(MENSAJE, ruta("resenas"), CLASIFICAR, REGISTRAR, respuesta_herramientas(COMPENSAR))
    original = agente.modelo.llamadas[-1]
    agente.decidir({"decision": "aprobar"}, respuesta_texto("Listo"))
    retomada = agente.modelo.llamadas[0]
    assert retomada["sistema"] == original["sistema"]
    assert retomada["herramientas"] == original["herramientas"]
    assert [m["role"] for m in retomada["mensajes"]] == ["user", "assistant"] * 3 + ["user"]
    assert retomada["mensajes"][0] == {"role": "user", "content": MENSAJE}


# ---------- Excepciones ----------

def test_solo_decide_el_administrador(agente, pendiente):
    assert agente.get("aprobaciones", ROSA).status_code == 403
    assert agente.decidir({"decision": "aprobar"}, t=ROSA).status_code == 403
    assert agente.compensaciones == []


@pytest.mark.parametrize("cuerpo", [
    {}, {"decision": "otra"}, {"decision": "rechazar"}, {"decision": "rechazar", "motivo": "  "},
    {"decision": "corregir", "porcentaje": 10}, {"decision": "corregir", "motivo": "x"},
    {"decision": "corregir", "porcentaje": 4, "motivo": "x"}, {"decision": "corregir", "porcentaje": 21, "motivo": "x"},
    {"decision": "aprobar", "porcentaje": 10},
])
def test_una_decision_invalida_responde_422_y_sigue_pendiente(agente, pendiente, cuerpo):
    assert agente.decidir(cuerpo).status_code == 422
    assert len(agente.get("aprobaciones", ADMIN).json()) == 1


def test_decidir_dos_veces_responde_409(agente, pendiente):
    a = agente.get("aprobaciones", ADMIN).json()[0]["id"]
    assert agente.decidir({"decision": "aprobar"}, respuesta_texto("Listo"), aprobacion=a).status_code == 200
    assert agente.decidir({"decision": "rechazar", "motivo": "x"}, aprobacion=a).status_code == 409
    assert len(agente.compensaciones) == 1


def test_una_propuesta_inexistente_responde_404(agente):
    assert agente.decidir({"decision": "aprobar"}, aprobacion=2147483647).status_code == 404


@pytest.mark.parametrize("fallo", [None, 500, 403])
def test_si_falla_el_backend_vuelve_a_quedar_pendiente(agente, pendiente, fallo):
    agente.compensacion = fallo
    assert agente.decidir({"decision": "aprobar"}).status_code == 503
    assert agente.modelo.llamadas == []
    agente.compensacion = 201
    assert agente.decidir({"decision": "aprobar"}, respuesta_texto("Listo")).json()["estado"] == "RESPONDIDO"


def test_si_ya_estaba_aplicado_informa_el_porcentaje_real(agente, pendiente):
    agente.compensacion = 409
    r = agente.decidir({"decision": "aprobar"}, respuesta_texto("Listo"))
    assert r.json()["porcentaje_aplicado"] == 10  # el que está en el backend, no el propuesto


def test_si_falla_el_modelo_despues_se_conserva_la_decision(agente, pendiente):
    r = agente.decidir({"decision": "aprobar"})
    assert (r.status_code, r.json()["decision"], r.json()["estado"]) == (200, "APROBADA", "ERROR_AGENTE")
    assert len(agente.compensaciones) == 1
    assert agente.get("aprobaciones", ADMIN).json() == []
    # La conversación vuelve a aceptar mensajes.
    sigue = agente.enviar("Hola", ruta("general"), respuesta_texto("Hola"), conversacion=pendiente["conversacion_id"])
    assert sigue.status_code == 200


# ---------- Punto de control ----------

def test_el_punto_de_control_conserva_el_razonamiento_firmado():
    bloque = Bloque("tool_use", id="t1", name="x", input={"a": 1}, firma="ZmlybWE=")
    punto = PuntoDeControl("sistema", [{"role": "assistant", "content": [bloque]}], [], [Llamada("t1", "x", {"a": 1})])
    recuperado = PuntoDeControl.desde_json(json.loads(json.dumps(punto.a_json())))
    [guardado] = recuperado.mensajes[0]["content"]
    assert (guardado["id"], guardado["input"], guardado["firma"]) == ("t1", {"a": 1}, "ZmlybWE=")
    assert recuperado.llamadas_pendientes == [Llamada("t1", "x", {"a": 1})]
