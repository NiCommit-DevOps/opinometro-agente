"""A4: el router dirige cada mensaje a quien corresponde. Gemini es simulado."""

import json
from collections import Counter
from typing import get_args

import httpx
import pytest
from guion import ClienteGuion, respuesta_herramientas, respuesta_texto

from app.clientes.backend import ClienteBackend
from app.config import RAIZ
from app.herramientas.contexto import Contexto
from app.orquestador import RESPUESTA_FUERA_DE_ALCANCE, Estado, MesaDeAyuda
from app.patrones.router.enrutador import Destino, Enrutador, Ruta


def ruta(destino, confianza=0.95):
    return Ruta(destino=destino, confianza=confianza, motivo="prueba")


def usuario(texto):
    return {"role": "user", "content": texto}


def atender(*respuestas, mensaje="Hola"):
    """Atiende un mensaje con un backend que falla si alguien lo usa."""
    def prohibido(peticion):
        raise AssertionError(f"No debía llamar al backend: {peticion.url.path}")

    cliente = ClienteGuion(*respuestas)
    contexto = Contexto(ClienteBackend("http://backend", httpx.MockTransport(prohibido)), "token", [mensaje])
    return MesaDeAyuda(cliente, contexto).atender([usuario(mensaje)]), cliente


def herramientas(llamada):
    return [h["name"] for h in llamada["herramientas"]]


# ---------- A dónde llega cada mensaje ----------

@pytest.mark.parametrize("destino, modelo, disponibles", [
    ("resenas", "modelo-principal", ["clasificar_sentimiento", "consultar_politica", "registrar_caso", "aplicar_compensacion",
                                    "pedir_informacion"]),
    ("consultas", "modelo-principal", ["consultar_politica", "pedir_informacion"]),
    ("general", "modelo-rapido", []),
])
def test_cada_destino_tiene_su_modelo_y_sus_herramientas(destino, modelo, disponibles):
    atencion, cliente = atender(ruta(destino), respuesta_texto("Listo"))
    assert (atencion.destino, atencion.respuesta) == (destino, "Listo")
    assert cliente.llamadas[1]["modelo"] == modelo
    assert herramientas(cliente.llamadas[1]) == disponibles


def test_fuera_de_alcance_responde_sin_llamar_a_un_especialista():
    atencion, cliente = atender(ruta("fuera_de_alcance"))
    assert (atencion.estado, atencion.respuesta) == (Estado.FUERA_DE_ALCANCE, RESPUESTA_FUERA_DE_ALCANCE)
    assert len(cliente.llamadas) == 1


@pytest.mark.parametrize("destino", get_args(Destino))
def test_con_poca_confianza_se_pide_una_aclaracion(destino):
    atencion, cliente = atender(ruta(destino, 0.59), respuesta_texto("¿Qué necesitas?"))
    assert (atencion.ruta.destino, atencion.destino) == (destino, "general")
    assert atencion.estado == Estado.FALTA_INFORMACION
    assert "No adivines" in cliente.llamadas[1]["sistema"]


def test_el_umbral_de_confianza_es_060():
    atencion, cliente = atender(ruta("general", 0.60), respuesta_texto("¡Hola!"))
    assert "No adivines" not in cliente.llamadas[1]["sistema"]


def test_una_pregunta_consulta_la_politica_y_no_usa_el_clasificador():
    atencion, cliente = atender(
        ruta("consultas"), respuesta_herramientas(("consultar_politica", {"seccion": "check_in_out"})),
        respuesta_texto("Hasta las 12:00."), mensaje="¿Hasta qué hora es el check-out?")
    assert atencion.respuesta == "Hasta las 12:00."
    assert "12:00" in cliente.llamadas[2]["mensajes"][-1]["content"][0]["content"]


def test_consultas_no_puede_clasificar_ni_abrir_casos():
    _, cliente = atender(
        ruta("consultas"),
        respuesta_herramientas(("registrar_caso", {}), ("clasificar_sentimiento", {"texto_resena": "Hola"})),
        respuesta_texto("No puedo"))
    assert all("no existe" in r["content"] for r in cliente.llamadas[2]["mensajes"][-1]["content"])


# ---------- Qué lee el router ----------

def test_usa_el_modelo_rapido_y_lee_los_mensajes_anteriores():
    cliente = ClienteGuion(ruta("resenas"))
    Enrutador(cliente).clasificar([
        usuario("El baño estaba sucio"), {"role": "assistant", "content": "¿Código de reserva?"}, usuario("R-102")])
    assert cliente.llamadas[0]["modelo"] == "modelo-rapido"
    assert cliente.llamadas[0]["mensajes"] == (
        "<anteriores>\nEmpleado: El baño estaba sucio\nAsistente: ¿Código de reserva?\n</anteriores>\n\n"
        "<ultimo_mensaje>\nEmpleado: R-102\n</ultimo_mensaje>")


def test_lee_solo_los_ultimos_seis_mensajes():
    cliente = ClienteGuion(ruta("general"))
    Enrutador(cliente).clasificar([usuario(f"mensaje {i}") for i in range(1, 9)])
    enviado = cliente.llamadas[0]["mensajes"]
    assert "mensaje 2" not in enviado and "mensaje 3" in enviado and "mensaje 8" in enviado


@pytest.mark.parametrize("valor, esperado", [(-1, 0), (0.6, 0.6), (95, 1)])
def test_la_confianza_queda_entre_0_y_1(valor, esperado):
    assert ruta("general", valor).confianza == esperado


# ---------- Casos para medir la exactitud ----------

def test_los_casos_de_evaluacion_son_16_y_cubren_todos_los_destinos():
    casos = json.loads((RAIZ / "datos" / "casos_enrutador.json").read_text(encoding="utf-8"))
    assert len(casos) == 16
    assert set(Counter(c["esperada"] for c in casos)) == set(get_args(Destino))
