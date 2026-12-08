"""Comprueba que PostgreSQL tiene las tablas y hace cumplir las reglas del negocio."""

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError


@pytest.fixture
def caso_id(sesion) -> int:
    usuario = sesion.execute(text(
        "INSERT INTO backend.usuario (nombre, correo, clave_hash, rol) "
        "VALUES ('Ana', 'ana@prueba.bo', 'x', 'ADMIN') RETURNING id")).scalar_one()
    return sesion.execute(text(
        "INSERT INTO backend.caso (codigo_reserva, resena, sentimiento, probabilidad, resumen, creado_por) "
        "VALUES ('R-102', 'El baño estaba sucio', 'Negativo', 0.9765, 'Limpieza', :u) RETURNING id"),
        {"u": usuario}).scalar_one()


@pytest.fixture
def conversacion_id(sesion) -> int:
    return sesion.execute(text(
        "INSERT INTO agente.conversacion (usuario_id) VALUES (1) RETURNING id")).scalar_one()


def compensar(sesion, caso_id: int, porcentaje: int) -> None:
    sesion.execute(text(
        "INSERT INTO backend.compensacion (caso_id, porcentaje, motivo, aprobado_por) "
        "SELECT id, :p, 'Baño sucio', creado_por FROM backend.caso WHERE id = :c"),
        {"c": caso_id, "p": porcentaje})


def pedir_aprobacion(sesion, conversacion_id: int, estado: str = "PENDIENTE") -> None:
    sesion.execute(text(
        "WITH e AS (INSERT INTO agente.ejecucion (conversacion_id, mensaje) VALUES (:c, 'hola') RETURNING id) "
        "INSERT INTO agente.aprobacion "
        "(conversacion_id, ejecucion_id, caso_id, accion, contexto, punto_de_control, estado) "
        "SELECT :c, id, 1, '{}', '{}', '{}', :e FROM e"), {"c": conversacion_id, "e": estado})


def test_existen_las_tablas_de_cada_esquema(sesion):
    inspector = inspect(sesion.connection())
    assert set(inspector.get_table_names("backend")) == {"usuario", "caso", "compensacion"}
    assert set(inspector.get_table_names("agente")) == {"conversacion", "ejecucion", "paso", "aprobacion"}


def test_un_caso_no_admite_dos_compensaciones(sesion, caso_id):
    compensar(sesion, caso_id, 10)
    with pytest.raises(IntegrityError, match="compensacion_caso_id_key"):
        compensar(sesion, caso_id, 15)


@pytest.mark.parametrize("porcentaje", [5, 20])
def test_acepta_los_porcentajes_limite(sesion, caso_id, porcentaje):
    compensar(sesion, caso_id, porcentaje)


@pytest.mark.parametrize("porcentaje", [4, 21])
def test_rechaza_porcentajes_fuera_de_rango(sesion, caso_id, porcentaje):
    with pytest.raises(IntegrityError, match="porcentaje"):
        compensar(sesion, caso_id, porcentaje)


def test_rechaza_un_codigo_de_reserva_invalido(sesion, caso_id):
    with pytest.raises(IntegrityError, match="codigo_reserva"):
        sesion.execute(text("UPDATE backend.caso SET codigo_reserva = '102' WHERE id = :c"), {"c": caso_id})


def test_rechaza_una_probabilidad_mayor_que_uno(sesion, caso_id):
    with pytest.raises(IntegrityError, match="probabilidad"):
        sesion.execute(text("UPDATE backend.caso SET probabilidad = 1.5 WHERE id = :c"), {"c": caso_id})


def test_una_sola_aprobacion_pendiente_por_conversacion(sesion, conversacion_id):
    pedir_aprobacion(sesion, conversacion_id)
    with pytest.raises(IntegrityError, match="ux_aprobacion_pendiente"):
        pedir_aprobacion(sesion, conversacion_id)


def test_una_decision_exige_saber_quien_y_cuando(sesion, conversacion_id):
    with pytest.raises(IntegrityError, match="aprobacion_check"):
        pedir_aprobacion(sesion, conversacion_id, estado="APROBADA")


def test_guarda_tildes_y_enies(sesion, caso_id):
    resena = sesion.execute(text("SELECT resena FROM backend.caso WHERE id = :c"), {"c": caso_id}).scalar_one()
    assert resena == "El baño estaba sucio"
