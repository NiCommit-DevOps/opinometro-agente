"""Las pruebas no usan internet ni la llave, y guardan sus datos solo en `opinometro_pruebas`."""

import os
import socket

import pytest

BASE_PRUEBAS = "opinometro_pruebas"

# El entorno tiene prioridad sobre agente/.env, así que va antes de importar la aplicación.
os.environ["DB_NAME"] = BASE_PRUEBAS
os.environ["JWT_SECRETO"] = "secreto-solo-para-pruebas-de-32-caracteres"
os.environ["ANTHROPIC_API_KEY"] = ""

from apoyo import Agente  # noqa: E402

from app.main import app  # noqa: E402
from app.persistencia.base_datos import CrearSesion, motor, obtener_sesion  # noqa: E402


@pytest.fixture(autouse=True)
def sin_internet(monkeypatch):
    """Solo permite conexiones a esta misma computadora."""
    conectar = socket.socket.connect

    def vigilar(self, direccion):
        assert direccion[0] in ("127.0.0.1", "::1"), f"La prueba intentó usar internet: {direccion}"
        return conectar(self, direccion)

    monkeypatch.setattr(socket.socket, "connect", vigilar)


@pytest.fixture
def sesion():
    """Sesión dentro de una transacción que se deshace al terminar la prueba."""
    assert motor.url.database == BASE_PRUEBAS
    with motor.connect() as conexion:
        transaccion = conexion.begin()
        with CrearSesion(bind=conexion, join_transaction_mode="create_savepoint") as s:
            yield s
        transaccion.rollback()


@pytest.fixture
def agente(sesion):
    """Agente listo para conversar; sus peticiones usan la sesión de la prueba."""
    app.dependency_overrides[obtener_sesion] = lambda: sesion
    yield Agente()
    app.dependency_overrides.clear()
