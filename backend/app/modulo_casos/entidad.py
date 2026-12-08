"""Entidades Caso y Compensacion: las tablas backend.caso y backend.compensacion."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base_datos import Entidad
from app.modulo_acceso.entidad import Usuario


class Caso(Entidad):
    __tablename__ = "caso"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo_reserva: Mapped[str] = mapped_column(String(20))
    resena: Mapped[str] = mapped_column(String(2000))
    sentimiento: Mapped[str] = mapped_column(String(10))
    probabilidad: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    resumen: Mapped[str] = mapped_column(String(500))
    creado_por: Mapped[int] = mapped_column(ForeignKey(Usuario.id))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    creador: Mapped[Usuario] = relationship()
    # viewonly: solo se lee desde aquí; se guarda con repositorio.guardar.
    compensacion: Mapped["Compensacion | None"] = relationship(viewonly=True)

    @property
    def registrado_por(self) -> str:
        """Nombre de quien abrió el caso."""
        return self.creador.nombre

    @property
    def descuento(self) -> int | None:
        """Porcentaje aplicado, si tiene compensación."""
        return self.compensacion.porcentaje if self.compensacion else None


class Compensacion(Entidad):
    __tablename__ = "compensacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    caso_id: Mapped[int] = mapped_column(ForeignKey(Caso.id), unique=True)
    porcentaje: Mapped[int]
    motivo: Mapped[str] = mapped_column(String(500))
    aprobado_por: Mapped[int] = mapped_column(ForeignKey(Usuario.id))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    aprobador: Mapped[Usuario] = relationship()

    @property
    def nombre_aprobador(self) -> str:
        return self.aprobador.nombre
