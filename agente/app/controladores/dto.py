"""Datos que entran y salen de la API del agente."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import Path
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAXIMO_ENTERO = 2_147_483_647  # de INTEGER en PostgreSQL
Id = Annotated[int, Path(ge=1, le=MAXIMO_ENTERO)]


class MensajeRequest(BaseModel):
    conversacion_id: int | None = Field(None, ge=1, le=MAXIMO_ENTERO, description="Nulo si es nueva.")
    # PostgreSQL no admite el carácter nulo en los textos.
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2500, pattern=r"^[^\x00]+$")]


class ClasificacionResponse(BaseModel):
    sentimiento: str
    probabilidad: float


class MensajeResponse(BaseModel):
    conversacion_id: int
    ejecucion_id: int
    estado: str
    ruta: str | None
    respuesta: str
    clasificacion: ClasificacionResponse | None
    caso_id: int | None


class DesdeEntidad(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ConversacionResponse(DesdeEntidad):
    id: int
    historial: list[dict[str, str]]
    clasificacion: ClasificacionResponse | None
    caso_id: int | None


class EjecucionResponse(DesdeEntidad):
    """Una ejecución en la lista."""

    id: int
    conversacion_id: int
    mensaje: str
    ruta: str | None
    estado: str
    creada_en: datetime


class PasoResponse(DesdeEntidad):
    orden: int
    tipo: str
    nombre: str
    nivel: str | None
    entrada: dict[str, Any] | None
    resultado: dict[str, Any] | None
    duracion_ms: int | None
    creado_en: datetime


class TrazaResponse(EjecucionResponse):
    """Una ejecución con todos sus pasos."""

    confianza_ruta: float | None
    respuesta: str | None
    tokens_entrada: int
    tokens_salida: int
    costo_usd: float
    pasos: list[PasoResponse]
