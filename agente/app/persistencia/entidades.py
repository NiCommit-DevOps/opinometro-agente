"""Entidades del esquema `agente`."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistencia.base_datos import Entidad


class Conversacion(Entidad):
    """Memoria entre turnos: solo el texto, más la clasificación y el caso vigentes."""

    __tablename__ = "conversacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int]
    historial: Mapped[list] = mapped_column(JSONB, default=list)
    clasificacion: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    caso_id: Mapped[int | None]
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Ejecucion(Entidad):
    """La atención de un mensaje."""

    __tablename__ = "ejecucion"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversacion_id: Mapped[int] = mapped_column(ForeignKey(Conversacion.id))
    mensaje: Mapped[str] = mapped_column(Text)
    ruta: Mapped[str | None] = mapped_column(String(30))
    confianza_ruta: Mapped[float | None] = mapped_column(Numeric(4, 3, asdecimal=False))
    estado: Mapped[str] = mapped_column(String(30), default="EN_PROCESO")
    respuesta: Mapped[str | None] = mapped_column(Text)
    tokens_entrada: Mapped[int] = mapped_column(default=0)
    tokens_salida: Mapped[int] = mapped_column(default=0)
    costo_usd: Mapped[float] = mapped_column(Numeric(10, 6, asdecimal=False), default=0)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    conversacion: Mapped[Conversacion] = relationship()
    pasos: Mapped[list["Paso"]] = relationship(order_by="Paso.orden", viewonly=True)


class Aprobacion(Entidad):
    """Un descuento propuesto por el agente, que decide un administrador."""

    __tablename__ = "aprobacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversacion_id: Mapped[int] = mapped_column(ForeignKey(Conversacion.id))
    ejecucion_id: Mapped[int] = mapped_column(ForeignKey(Ejecucion.id))
    caso_id: Mapped[int]
    accion: Mapped[dict] = mapped_column(JSONB)
    contexto: Mapped[dict] = mapped_column(JSONB)
    punto_de_control: Mapped[dict] = mapped_column(JSONB)
    estado: Mapped[str] = mapped_column(String(15), default="PENDIENTE")
    decidido_por: Mapped[int | None]
    motivo: Mapped[str | None] = mapped_column(String(500))
    decidido_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    ejecucion: Mapped[Ejecucion] = relationship()


class Paso(Entidad):
    """Un evento de la traza. Nunca se edita."""

    __tablename__ = "paso"

    id: Mapped[int] = mapped_column(primary_key=True)
    ejecucion_id: Mapped[int] = mapped_column(ForeignKey(Ejecucion.id))
    orden: Mapped[int]
    tipo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(60))
    nivel: Mapped[str | None] = mapped_column(String(15))
    entrada: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    resultado: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    duracion_ms: Mapped[int | None]
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
