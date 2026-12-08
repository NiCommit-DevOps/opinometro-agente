"""Las pruebas usan siempre la base `opinometro_pruebas`, nunca la de la demostración."""

import os

import pytest
from fastapi.testclient import TestClient

BASE_PRUEBAS = "opinometro_pruebas"
CLAVE = "clave-de-prueba"

# El entorno tiene prioridad sobre backend/.env, así que va antes de importar la aplicación.
os.environ["DB_NAME"] = BASE_PRUEBAS
os.environ["JWT_SECRETO"] = "secreto-solo-para-pruebas-de-32-caracteres"

from app.base_datos import CrearSesion, motor, obtener_sesion  # noqa: E402
from app.main import app  # noqa: E402
from app.modulo_acceso.entidad import Rol, Usuario  # noqa: E402
from app.seguridad.claves import generar_hash  # noqa: E402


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
def cliente(sesion):
    """Cliente HTTP cuyas peticiones usan la sesión de la prueba."""
    app.dependency_overrides[obtener_sesion] = lambda: sesion
    yield TestClient(app)
    app.dependency_overrides.clear()


def crear_usuario(sesion, nombre: str, rol: Rol) -> Usuario:
    usuario = Usuario(
        nombre=nombre, correo=f"{nombre.lower()}@prueba.bo", clave_hash=generar_hash(CLAVE), rol=rol
    )
    sesion.add(usuario)
    sesion.commit()
    return usuario


@pytest.fixture
def admin(sesion) -> Usuario:
    return crear_usuario(sesion, "Alicia", Rol.ADMIN)


@pytest.fixture
def recepcionista(sesion) -> Usuario:
    return crear_usuario(sesion, "Rosa", Rol.RECEPCIONISTA)
