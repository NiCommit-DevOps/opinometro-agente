"""Entidad Usuario: la tabla backend.usuario."""

from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.base_datos import Entidad


class Rol(StrEnum):
    ADMIN = "ADMIN"
    RECEPCIONISTA = "RECEPCIONISTA"


class Usuario(Entidad):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    correo: Mapped[str] = mapped_column(String(150), unique=True)
    clave_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(20))
