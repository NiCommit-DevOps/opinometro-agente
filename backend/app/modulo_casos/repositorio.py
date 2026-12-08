"""Consultas a la tabla backend.caso."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulo_casos.entidad import Caso


def guardar(sesion: Session, caso: Caso) -> None:
    sesion.add(caso)
    sesion.commit()


def listar(sesion: Session) -> Sequence[Caso]:
    """Los más recientes primero."""
    return sesion.scalars(select(Caso).order_by(Caso.id.desc())).all()


def buscar_por_id(sesion: Session, caso_id: int) -> Caso | None:
    return sesion.get(Caso, caso_id)
