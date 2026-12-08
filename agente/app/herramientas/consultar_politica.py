"""Herramienta `consultar_politica`: lee una sección de datos/politicas.md."""

import re
from typing import Literal

from pydantic import Field

from app.config import RAIZ
from app.herramientas.registro import Argumentos, Herramienta

Seccion = Literal["check_in_out", "limpieza", "equipos_averiados", "ruido", "compensaciones", "cancelaciones"]


class ArgumentosPolitica(Argumentos):
    seccion: Seccion = Field(description="Sección que se quiere leer.")


def leer_politicas() -> dict[str, str]:
    """Devuelve el texto de cada sección, identificada por su título."""
    texto = (RAIZ / "datos" / "politicas.md").read_text(encoding="utf-8")
    partes = re.split(r"^## (\w+)\s*$", texto, flags=re.MULTILINE)  # [inicio, título, texto, título, texto...]
    return {titulo: cuerpo.strip() for titulo, cuerpo in zip(partes[1::2], partes[2::2])}


def consultar(datos: ArgumentosPolitica) -> dict:
    return {"seccion": datos.seccion, "texto": leer_politicas()[datos.seccion]}


def crear() -> Herramienta:
    return Herramienta(
        nombre="consultar_politica",
        descripcion=(
            "Lee una sección de las políticas oficiales del hotel. Úsala antes de afirmar cualquier horario, "
            "regla o compensación. Si el dato no aparece en las políticas, dilo: no lo inventes."
        ),
        argumentos=ArgumentosPolitica,
        funcion=consultar,
    )
