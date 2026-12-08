"""CU06: registrar y consultar casos."""

import pytest

from app.modulo_casos.entidad import Caso
from app.seguridad.tokens import crear_token

DATOS = {
    "codigo_reserva": "R-102",
    "resena": "El baño estaba sucio y nadie nos dio una solución.",
    "sentimiento": "Negativo",
    "probabilidad": 0.9765,
    "resumen": "Baño sucio y falta de atención.",
}


@pytest.fixture
def con_sesion(cliente, recepcionista):
    """Cliente con la sesión iniciada como recepcionista."""
    cliente.headers["Authorization"] = f"Bearer {crear_token(recepcionista.id, recepcionista.rol)}"
    return cliente


def test_registrar_devuelve_el_caso_completo(con_sesion):
    r = con_sesion.post("/casos", json=DATOS)
    assert r.status_code == 201
    caso = r.json()
    assert caso.pop("id") > 0
    assert caso.pop("creado_en")
    assert caso == {**DATOS, "registrado_por": "Rosa", "descuento": None, "compensacion": None}


def test_el_caso_queda_en_la_base_y_en_la_lista(con_sesion, sesion):
    caso_id = con_sesion.post("/casos", json=DATOS).json()["id"]
    sesion.expire_all()  # obliga a leer de PostgreSQL
    assert sesion.get(Caso, caso_id).resena == DATOS["resena"]
    assert [c["id"] for c in con_sesion.get("/casos").json()] == [caso_id]


def test_el_autor_sale_del_token_y_no_del_cuerpo(con_sesion, sesion, admin, recepcionista):
    caso_id = con_sesion.post("/casos", json={**DATOS, "creado_por": admin.id}).json()["id"]
    assert sesion.get(Caso, caso_id).creado_por == recepcionista.id


def test_la_lista_muestra_primero_los_recientes_sin_la_resena(con_sesion):
    for codigo in ("R-1", "R-2"):
        con_sesion.post("/casos", json={**DATOS, "codigo_reserva": codigo})
    casos = con_sesion.get("/casos").json()
    assert [c["codigo_reserva"] for c in casos] == ["R-2", "R-1"]
    assert set(casos[0]) == {"id", "codigo_reserva", "probabilidad", "resumen", "creado_en", "descuento"}


def test_sin_casos_la_lista_esta_vacia(con_sesion):
    r = con_sesion.get("/casos")
    assert (r.status_code, r.json()) == (200, [])


def test_ver_el_detalle(con_sesion):
    creado = con_sesion.post("/casos", json=DATOS).json()
    r = con_sesion.get(f"/casos/{creado['id']}")
    assert r.status_code == 200
    assert (r.json()["resena"], r.json()["registrado_por"]) == (DATOS["resena"], "Rosa")


@pytest.mark.parametrize("caso_id, esperado", [("2147483647", 404), ("2147483648", 422), ("0", 422), ("x", 422)])
def test_caso_inexistente_o_invalido(con_sesion, caso_id, esperado):
    assert con_sesion.get(f"/casos/{caso_id}").status_code == esperado


def test_normaliza_el_codigo_de_reserva(con_sesion):
    r = con_sesion.post("/casos", json={**DATOS, "codigo_reserva": " r-102 "})
    assert r.json()["codigo_reserva"] == "R-102"


@pytest.mark.parametrize("probabilidad", [0, 1])
def test_acepta_las_probabilidades_limite(con_sesion, probabilidad):
    assert con_sesion.post("/casos", json={**DATOS, "probabilidad": probabilidad}).status_code == 201


@pytest.mark.parametrize("campo, valor", [
    ("codigo_reserva", "102"), ("codigo_reserva", "R-"), ("codigo_reserva", "R-10A"),
    ("codigo_reserva", "R-" + "1" * 19),
    ("probabilidad", -0.01), ("probabilidad", 1.01),
    ("sentimiento", "Positivo"), ("sentimiento", "Neutro"),
    ("resena", "   "), ("resena", "x" * 2001), ("resena", "a\x00b"),
    ("resumen", ""), ("resumen", "x" * 501), ("resumen", "a\x00b"),
])
def test_datos_invalidos_responden_422(con_sesion, campo, valor):
    assert con_sesion.post("/casos", json={**DATOS, campo: valor}).status_code == 422


@pytest.mark.parametrize("metodo, ruta", [("POST", "/casos"), ("GET", "/casos"), ("GET", "/casos/1")])
def test_sin_token_responde_401(cliente, metodo, ruta):
    assert cliente.request(metodo, ruta, json=DATOS).status_code == 401
