"""Consultas a las tablas backend.caso y backend.compensacion."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modulo_casos.entidad import Caso, Compensacion


def guardar(sesion: Session, entidad: Caso | Compensacion) -> None:
    sesion.add(entidad)
    sesion.commit()


def listar(sesion: Session) -> Sequence[Caso]:
    """Los más recientes primero."""
    # joinedload: trae los descuentos en la misma consulta.
    consulta = select(Caso).options(joinedload(Caso.compensacion)).order_by(Caso.id.desc())
    return sesion.scalars(consulta).all()


def buscar_por_id(sesion: Session, caso_id: int) -> Caso | None:
    return sesion.get(Caso, caso_id)
