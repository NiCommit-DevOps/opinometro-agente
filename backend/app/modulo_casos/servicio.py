"""Reglas de los casos y sus compensaciones (CU03, CU05 y CU06)."""

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modulo_acceso.entidad import Usuario
from app.modulo_casos import repositorio
from app.modulo_casos.dto import CasoRequest, CompensacionRequest
from app.modulo_casos.entidad import Caso, Compensacion


class CasoYaCompensado(Exception):
    """El caso ya recibió un descuento."""


def registrar(sesion: Session, datos: CasoRequest, usuario: Usuario) -> Caso:
    """Abre un caso a nombre del usuario que inició sesión."""
    caso = Caso(**datos.model_dump(), creador=usuario)
    repositorio.guardar(sesion, caso)
    return caso


def compensar(sesion: Session, caso: Caso, datos: CompensacionRequest, admin: Usuario) -> Compensacion:
    """Aplica el descuento. PostgreSQL impide el segundo, incluso con dos peticiones a la vez."""
    compensacion = Compensacion(caso_id=caso.id, aprobador=admin, **datos.model_dump())
    try:
        repositorio.guardar(sesion, compensacion)
    except IntegrityError as error:
        sesion.rollback()
        if isinstance(error.orig, UniqueViolation):
            raise CasoYaCompensado from error
        raise
    return compensacion
