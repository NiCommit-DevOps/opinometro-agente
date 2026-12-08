"""Herramienta `registrar_caso`: abre un reclamo en el backend."""

import re

from pydantic import Field

from app.herramientas.contexto import Contexto
from app.herramientas.registro import Argumentos, Herramienta


class ArgumentosCaso(Argumentos):
    codigo_reserva: str = Field(
        max_length=20, pattern=r"^[Rr]-[0-9]+$", description="Código que dio el usuario, por ejemplo R-102."
    )
    resumen: str = Field(min_length=1, max_length=500, description="Resumen del reclamo en una o dos frases.")


def crear(contexto: Contexto) -> Herramienta:
    def registrar(datos: ArgumentosCaso) -> dict:
        clasificacion = contexto.clasificacion
        if clasificacion is None:
            raise ValueError("Primero hay que clasificar la reseña.")
        if not clasificacion.permite_caso:
            raise ValueError("Solo se abre un caso si la reseña es negativa, con probabilidad de 0,70 o más.")
        if contexto.caso_id is not None:
            raise ValueError(f"Esta reseña ya tiene el caso {contexto.caso_id}.")
        # El código exacto: R-10 no vale si el usuario escribió R-102.
        patron = rf"(?<!\w){re.escape(datos.codigo_reserva)}(?!\w)"
        if not any(re.search(patron, m, re.IGNORECASE) for m in contexto.mensajes_usuario):
            raise ValueError("El usuario no dio ese código de reserva. Pídeselo.")

        # La reseña y su clasificación las pone el código, no el modelo.
        contexto.caso_id = contexto.backend.registrar_caso(contexto.token, {
            "codigo_reserva": datos.codigo_reserva,
            "resena": clasificacion.resena,
            "sentimiento": clasificacion.sentimiento,
            "probabilidad": clasificacion.probabilidad,
            "resumen": datos.resumen,
        })
        return {"caso_id": contexto.caso_id, "estado": "registrado"}

    return Herramienta(
        nombre="registrar_caso",
        descripcion=(
            "Registra un reclamo por la reseña ya clasificada. Úsala solo si resultó Negativo, no requiere revisión "
            "humana y el usuario dio el código de reserva. Se registra un solo caso por reseña."
        ),
        argumentos=ArgumentosCaso,
        funcion=registrar,
    )
