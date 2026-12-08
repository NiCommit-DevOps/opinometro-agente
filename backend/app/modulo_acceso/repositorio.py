"""Consultas a la tabla backend.usuario."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulo_acceso.entidad import Rol, Usuario


def buscar_por_id(sesion: Session, usuario_id: int) -> Usuario | None:
    return sesion.get(Usuario, usuario_id)


def buscar_por_correo(sesion: Session, correo: str) -> Usuario | None:
    return sesion.scalar(select(Usuario).where(Usuario.correo == correo))


def buscar_administrador(sesion: Session) -> Usuario | None:
    return sesion.scalar(select(Usuario).where(Usuario.rol == Rol.ADMIN).order_by(Usuario.id).limit(1))
