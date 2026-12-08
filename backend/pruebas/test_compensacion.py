"""CU05: solo un administrador compensa, entre 5 y 20 %, una vez por caso."""

import pytest
from sqlalchemy import func, select

from app.modulo_casos.entidad import Caso, Compensacion
from app.seguridad.tokens import crear_token

DATOS = {"porcentaje": 10, "motivo": "Baño sucio."}


def cabecera(usuario) -> dict:
    return {"Authorization": f"Bearer {crear_token(usuario.id, usuario.rol)}"}


def contar(sesion) -> int:
    return sesion.scalar(select(func.count()).select_from(Compensacion))


@pytest.fixture
def caso_id(sesion, recepcionista) -> int:
    caso = Caso(codigo_reserva="R-102", resena="El baño estaba sucio", sentimiento="Negativo",
                probabilidad=0.9765, resumen="Limpieza", creador=recepcionista)
    sesion.add(caso)
    sesion.commit()
    return caso.id


@pytest.fixture
def compensar(cliente, caso_id):
    """Pide una compensación con los datos y el usuario indicados."""
    def pedir(usuario, caso=caso_id, **cambios):
        return cliente.post(f"/casos/{caso}/compensacion", json=DATOS | cambios, headers=cabecera(usuario))
    return pedir


def test_el_administrador_compensa(compensar, admin, caso_id):
    r = compensar(admin)
    assert r.status_code == 201
    cuerpo = r.json()
    assert cuerpo.pop("id") > 0
    assert cuerpo.pop("creado_en")
    assert cuerpo == {**DATOS, "caso_id": caso_id, "aprobado_por": "Alicia"}


def test_el_recepcionista_no_puede(compensar, recepcionista, sesion):
    assert compensar(recepcionista).status_code == 403
    assert contar(sesion) == 0


def test_manda_el_rol_de_la_base_y_no_el_del_token(cliente, recepcionista, caso_id, sesion):
    token = crear_token(recepcionista.id, "ADMIN")
    r = cliente.post(f"/casos/{caso_id}/compensacion", json=DATOS, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
    assert contar(sesion) == 0


def test_sin_token_responde_401(cliente, caso_id):
    assert cliente.post(f"/casos/{caso_id}/compensacion", json=DATOS).status_code == 401


def test_repetir_responde_409_y_conserva_la_primera(compensar, admin, sesion):
    compensar(admin)
    assert compensar(admin, porcentaje=20).status_code == 409
    assert sesion.scalars(select(Compensacion.porcentaje)).all() == [10]


def test_caso_inexistente_responde_404(compensar, admin):
    assert compensar(admin, caso=2147483647).status_code == 404


@pytest.mark.parametrize("porcentaje", [5, 20])
def test_acepta_los_porcentajes_limite(compensar, admin, porcentaje):
    assert compensar(admin, porcentaje=porcentaje).status_code == 201


@pytest.mark.parametrize("cambios", [
    {"porcentaje": 4}, {"porcentaje": 21}, {"porcentaje": 50}, {"porcentaje": 10.5}, {"porcentaje": None},
    {"motivo": "  "}, {"motivo": "x" * 501},
])
def test_datos_invalidos_responden_422(compensar, admin, sesion, cambios):
    assert compensar(admin, **cambios).status_code == 422
    assert contar(sesion) == 0


def test_quien_aprueba_sale_del_token(compensar, admin, recepcionista):
    assert compensar(admin, aprobado_por=recepcionista.id).json()["aprobado_por"] == "Alicia"


def test_el_caso_muestra_el_descuento_y_quien_lo_aprobo(cliente, compensar, admin, recepcionista, caso_id, sesion):
    compensar(admin)
    sesion.expire_all()  # obliga a leer de PostgreSQL
    detalle = cliente.get(f"/casos/{caso_id}", headers=cabecera(recepcionista)).json()
    assert detalle["descuento"] == 10
    assert (detalle["compensacion"]["motivo"], detalle["compensacion"]["aprobado_por"]) == ("Baño sucio.", "Alicia")
    assert cliente.get("/casos", headers=cabecera(recepcionista)).json()[0]["descuento"] == 10
