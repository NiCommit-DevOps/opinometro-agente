"""Herramienta `pedir_informacion`: termina el turno y espera un dato del usuario."""

from typing import NoReturn

from pydantic import Field

from app.herramientas.registro import Argumentos, Herramienta, PideInformacion


class ArgumentosPregunta(Argumentos):
    pregunta: str = Field(min_length=1, max_length=1000, description="Lo que verá el usuario, con la pregunta.")


def pedir(datos: ArgumentosPregunta) -> NoReturn:
    raise PideInformacion(datos.pregunta)


def crear() -> Herramienta:
    return Herramienta(
        nombre="pedir_informacion",
        descripcion=(
            "Pide al usuario un dato imprescindible para continuar y termina el turno. Úsala siempre que falte "
            "algo, en lugar de preguntar en la respuesta final."
        ),
        argumentos=ArgumentosPregunta,
        funcion=pedir,
    )
