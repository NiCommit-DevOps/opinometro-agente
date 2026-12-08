"""CU01: iniciar sesión, validar el token y controlar los roles."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from conftest import CLAVE
from fastapi import HTTPException

from app.modulo_acceso.entidad import Rol, Usuario
from app.seguridad.dependencias import requiere_rol
from app.seguridad.tokens import ALGORITMO, DURACION, _SECRETO, crear_token
from app.semilla import sembrar


def entrar(cliente, correo: str, contrasena: str = CLAVE):
    return cliente.post("/auth/login", json={"correo": correo, "contrasena": contrasena})


def ver_yo(cliente, token: str):
    return cliente.get("/auth/yo", headers={"Authorization": f"Bearer {token}"})


# ---------- POST /auth/login ----------

def test_login_devuelve_un_token_con_el_rol(cliente, admin):
    r = entrar(cliente, admin.correo)
    assert r.status_code == 200
    datos = jwt.decode(r.json()["token"], _SECRETO, algorithms=[ALGORITMO])
    assert (datos["sub"], datos["rol"]) == (str(admin.id), "ADMIN")
    assert datos["exp"] - datos["iat"] == DURACION.total_seconds() == 8 * 3600


def test_login_no_revela_el_hash_de_la_clave(cliente, admin):
    assert entrar(cliente, admin.correo).json()["usuario"] == {
        "id": admin.id, "nombre": "Alicia", "correo": admin.correo, "rol": "ADMIN"}


def test_el_correo_no_distingue_mayusculas(cliente, admin):
    assert entrar(cliente, f"  {admin.correo.upper()} ").status_code == 200


def test_clave_incorrecta_y_correo_inexistente_responden_igual(cliente, admin):
    mala_clave = entrar(cliente, admin.correo, "otra-clave")
    sin_usuario = entrar(cliente, "nadie@prueba.bo")
    assert mala_clave.status_code == sin_usuario.status_code == 401
    assert mala_clave.json() == sin_usuario.json()


@pytest.mark.parametrize("cuerpo", [
    {}, {"correo": "", "contrasena": ""}, {"correo": "sin-arroba", "contrasena": "x"},
    {"correo": "a@b.bo", "contrasena": ""}, {"correo": "a@b.bo", "contrasena": "x" * 129},
])
def test_datos_invalidos_responden_422(cliente, cuerpo):
    assert cliente.post("/auth/login", json=cuerpo).status_code == 422


# ---------- POST /auth/sesion ----------

def test_la_sesion_sin_contrasena_entra_como_administrador(cliente, recepcionista, admin):
    r = cliente.post("/auth/sesion")
    assert r.status_code == 200
    yo = ver_yo(cliente, r.json()["token"])
    assert (yo.status_code, yo.json()["rol"]) == (200, "ADMIN")


def test_sin_administrador_la_sesion_avisa_que_falta_la_semilla(cliente, recepcionista):
    r = cliente.post("/auth/sesion")
    assert r.status_code == 503
    assert "semilla" in r.json()["detail"]


# ---------- GET /auth/yo ----------

def test_yo_devuelve_al_dueno_del_token(cliente, recepcionista):
    r = ver_yo(cliente, entrar(cliente, recepcionista.correo).json()["token"])
    assert r.status_code == 200
    assert r.json()["rol"] == "RECEPCIONISTA"


def test_sin_token_responde_401(cliente):
    assert cliente.get("/auth/yo").status_code == 401


def test_rechaza_un_token_firmado_con_otro_secreto(cliente, admin):
    falso = jwt.encode(
        {"sub": str(admin.id), "rol": "ADMIN", "exp": datetime.now(timezone.utc) + DURACION},
        "otro-secreto-de-al-menos-32-caracteres", algorithm=ALGORITMO)
    assert ver_yo(cliente, falso).status_code == 401


def test_rechaza_un_token_vencido(cliente, admin):
    vencido = jwt.encode(
        {"sub": str(admin.id), "rol": "ADMIN", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        _SECRETO, algorithm=ALGORITMO)
    assert ver_yo(cliente, vencido).status_code == 401


def test_rechaza_un_token_sin_vencimiento(cliente, admin):
    eterno = jwt.encode({"sub": str(admin.id), "rol": "ADMIN"}, _SECRETO, algorithm=ALGORITMO)
    assert ver_yo(cliente, eterno).status_code == 401


def test_rechaza_el_token_de_un_usuario_que_no_existe(cliente):
    assert ver_yo(cliente, crear_token(0, "ADMIN")).status_code == 401


# ---------- Roles ----------

def test_requiere_rol_deja_pasar_solo_a_ese_rol():
    solo_admin = requiere_rol(Rol.ADMIN)
    alicia = Usuario(rol="ADMIN")
    assert solo_admin(alicia) is alicia
    with pytest.raises(HTTPException) as error:
        solo_admin(Usuario(rol="RECEPCIONISTA"))
    assert error.value.status_code == 403


# ---------- Usuarios iniciales ----------

@pytest.fixture
def variables_semilla(monkeypatch):
    for prefijo in ("ADMIN", "RECEPCION"):
        monkeypatch.setenv(f"{prefijo}_CORREO", f"{prefijo}@Semilla.bo")
        monkeypatch.setenv(f"{prefijo}_CLAVE", CLAVE)


def test_semilla_crea_los_usuarios_y_permite_cambiar_su_clave(cliente, sesion, variables_semilla, monkeypatch):
    assert sembrar(sesion) == ["admin@semilla.bo", "recepcion@semilla.bo"]
    assert entrar(cliente, "admin@semilla.bo").json()["usuario"]["rol"] == "ADMIN"
    monkeypatch.setenv("ADMIN_CLAVE", "clave-nueva")
    sembrar(sesion)  # repetir no duplica usuarios
    assert entrar(cliente, "admin@semilla.bo").status_code == 401
    assert entrar(cliente, "admin@semilla.bo", "clave-nueva").status_code == 200


def test_semilla_rechaza_claves_cortas(sesion, variables_semilla, monkeypatch):
    monkeypatch.setenv("RECEPCION_CLAVE", "corta")
    with pytest.raises(RuntimeError, match="8 caracteres"):
        sembrar(sesion)
