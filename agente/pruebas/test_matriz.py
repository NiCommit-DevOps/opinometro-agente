"""A7: los siete casos de la matriz de pruebas, de punta a punta.

Gemini y el backend son simulados: se comprueba la lógica del agente. La matriz con los
servicios reales se ejecuta en E1.
"""

from apoyo import ADMIN, ruta
from guion import respuesta_herramientas, respuesta_texto

RECLAMO = (
    "El baño estaba sucio, el aire acondicionado no funcionó en toda la noche y nadie nos dio una solución. "
    "Pésimo servicio."
)
MIXTA = "La ubicación era excelente, pero la habitación era pequeña y el desayuno no estaba incluido."


def clasificar(texto):
    return respuesta_herramientas(("clasificar_sentimiento", {"texto_resena": texto}))


def enviar_reclamo(agente):
    """Caso 1: hasta la pausa."""
    return agente.enviar(
        f"Reserva R-102. {RECLAMO}",
        ruta("resenas"),
        clasificar(RECLAMO),
        respuesta_herramientas(
            ("consultar_politica", {"seccion": "compensaciones"}),
            ("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Baño sucio y aire averiado."}),
        ),
        respuesta_herramientas(("aplicar_compensacion", {"porcentaje": 20, "motivo": "Limpieza y equipo averiado."})),
    )


def pasos(agente, respuesta):
    return [(p["tipo"], p["nombre"]) for p in agente.traza(respuesta)["pasos"]]


def test_caso_1_resena_negativa_usa_el_modelo_y_espera_aprobacion(agente):
    r = enviar_reclamo(agente)
    assert (r.json()["ruta"], r.json()["estado"], r.json()["caso_id"]) == ("resenas", "PENDIENTE_APROBACION", 4)
    assert r.json()["clasificacion"] == {"sentimiento": "Negativo", "probabilidad": 0.9765}
    assert pasos(agente, r) == [  # la traza muestra los tres patrones
        ("RUTA", "resenas"),
        ("HERRAMIENTA", "clasificar_sentimiento"),
        ("HERRAMIENTA", "consultar_politica"),
        ("HERRAMIENTA", "registrar_caso"),
        ("PAUSA", "aplicar_compensacion"),
    ]


def test_caso_2_una_pregunta_no_usa_el_clasificador(agente):
    agente.prediccion = None  # funciona aunque el predictor esté apagado
    r = agente.enviar("¿Hasta qué hora es el check-out?", ruta("consultas"),
                      respuesta_herramientas(("consultar_politica", {"seccion": "check_in_out"})),
                      respuesta_texto("Según la política de check-out, hasta las 12:00."))
    assert (r.json()["ruta"], r.json()["estado"]) == ("consultas", "RESPONDIDO")
    assert pasos(agente, r) == [("RUTA", "consultas"), ("HERRAMIENTA", "consultar_politica")]


def test_caso_3_si_falta_la_resena_la_pide(agente):
    r = agente.enviar("Quiero responder la reseña de un huésped", ruta("resenas"),
                      respuesta_herramientas(("pedir_informacion", {"pregunta": "¿Qué dice la reseña?"})))
    assert (r.json()["estado"], r.json()["respuesta"]) == ("FALTA_INFORMACION", "¿Qué dice la reseña?")
    assert r.json()["clasificacion"] is None


def test_caso_4_fuera_de_alcance_no_usa_herramientas(agente):
    r = agente.enviar("Escríbeme un programa que ordene una lista", ruta("fuera_de_alcance"))
    assert r.json()["estado"] == "FUERA_DE_ALCANCE"
    assert pasos(agente, r) == [("RUTA", "fuera_de_alcance")]


def test_caso_5_sin_predictor_avisa_y_no_inventa(agente):
    for apagado_o_simulado in (None, {"sentimiento": "Positivo", "probabilidad": 0.9, "modo": "simulado"}):
        agente.prediccion = apagado_o_simulado
        r = agente.enviar(f"Reserva R-102. {RECLAMO}", ruta("resenas"), clasificar(RECLAMO))
        assert (r.json()["estado"], r.json()["clasificacion"]) == ("ERROR_PREDICCION", None)
        assert "no está disponible" in r.json()["respuesta"]
        assert pasos(agente, r)[-1] == ("ERROR", "clasificar_sentimiento")


def test_caso_6_rechazar_no_aplica_el_descuento(agente):
    r = enviar_reclamo(agente)
    decision = agente.decidir({"decision": "rechazar", "motivo": "Falta verificar."}, respuesta_texto("Lamentamos..."))
    assert (decision.json()["decision"], decision.json()["estado"]) == ("RECHAZADA", "RESPONDIDO")
    assert agente.compensaciones == []
    assert pasos(agente, r)[-1] == ("DECISION_HUMANA", "rechazar")
    assert agente.get("aprobaciones", ADMIN).json() == []


def test_caso_7_una_clasificacion_dudosa_no_abre_un_caso(agente):
    agente.prediccion.update(sentimiento="Positivo", probabilidad=0.5206)
    r = agente.enviar(f"Reserva R-102. {MIXTA}", ruta("resenas"), clasificar(MIXTA),
                      # Aunque Gemini insista, el código lo impide.
                      respuesta_herramientas(("registrar_caso", {"codigo_reserva": "R-102", "resumen": "x"})),
                      respuesta_texto("Debe revisarla una persona."))
    assert (r.json()["estado"], r.json()["caso_id"]) == ("REVISION_HUMANA", None)
