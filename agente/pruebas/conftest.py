"""Las pruebas usan siempre la base `opinometro_pruebas`, nunca la de la demostración."""

import os

import pytest

BASE_PRUEBAS = "opinometro_pruebas"

# El entorno tiene prioridad sobre agente/.env, así que va antes de importar la aplicación.
os.environ["DB_NAME"] = BASE_PRUEBAS
os.environ["JWT_SECRETO"] = "secreto-solo-para-pruebas-de-32-caracteres"

from app.persistencia.base_datos import CrearSesion, motor  # noqa: E402


@pytest.fixture
def sesion():
    """Sesión dentro de una transacción que se deshace al terminar la prueba."""
    assert motor.url.database == BASE_PRUEBAS
    with motor.connect() as conexion:
        transaccion = conexion.begin()
        with CrearSesion(bind=conexion, join_transaction_mode="create_savepoint") as s:
            yield s
        transaccion.rollback()
