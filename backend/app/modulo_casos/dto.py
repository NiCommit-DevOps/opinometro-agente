"""Datos que entran y salen de los endpoints de casos."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# PostgreSQL no admite el carácter nulo en los textos: se rechaza aquí con un 422.
SIN_NULOS = r"^[^\x00]+$"

CodigoReserva = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_upper=True, max_length=20, pattern=r"^[Rr]-[0-9]+$"),
]
Resena = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000, pattern=SIN_NULOS)]
Resumen = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500, pattern=SIN_NULOS)]


class CasoRequest(BaseModel):
    """No incluye quién lo registra: ese dato sale del token."""

    codigo_reserva: CodigoReserva = Field(examples=["R-102"])
    resena: Resena = Field(examples=["El baño estaba sucio y nadie nos dio una solución."])
    sentimiento: Literal["Negativo"]  # solo los reclamos abren un caso
    probabilidad: float = Field(ge=0, le=1, examples=[0.9765])
    resumen: Resumen = Field(examples=["Baño sucio y falta de atención."])


class CasoResponse(BaseModel):
    """Un caso en la lista."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo_reserva: str
    probabilidad: float
    resumen: str
    creado_en: datetime


class CasoDetalleResponse(CasoResponse):
    """Un caso completo."""

    resena: str
    sentimiento: str
    registrado_por: str
