"""Herramienta `aplicar_compensacion`: propone un descuento. Siempre espera a un administrador."""

from typing import NoReturn

from pydantic import Field

from app.herramientas.contexto import Contexto
from app.herramientas.registro import Argumentos, Herramienta


class ArgumentosCompensacion(Argumentos):
    porcentaje: int = Field(ge=5, le=20, description="Descuento según la política de compensaciones.")
    motivo: str = Field(min_length=1, max_length=500, description="Por qué corresponde, citando la política.")


def crear(contexto: Contexto) -> Herramienta:
    def verificar(_: ArgumentosCompensacion) -> None:
        """Se comprueba antes de molestar al administrador."""
        if contexto.clasificacion is None or not contexto.clasificacion.permite_caso:
            raise ValueError("Solo se compensa una reseña negativa, con probabilidad de 0,70 o más.")
        if contexto.caso_id is None:
            raise ValueError("Primero hay que registrar el caso.")
        decision = contexto.decision_del_caso()
        if decision == "RECHAZADA":
            raise ValueError("Un administrador ya rechazó el descuento de este caso. No lo propongas de nuevo.")
        if decision is not None:
            raise ValueError("Este caso ya tiene una compensación.")

    def aplicar(_: ArgumentosCompensacion) -> NoReturn:
        # La ejecuta el controlador de aprobaciones, con el token del administrador.
        raise PermissionError("Un descuento solo se aplica con la aprobación de un administrador.")

    return Herramienta(
        nombre="aplicar_compensacion",
        descripcion=(
            "Aplica un descuento por el caso registrado. Antes consulta la política de compensaciones. "
            "Un administrador lo revisa y puede aprobarlo, corregirlo o rechazarlo; el resultado lo indica."
        ),
        argumentos=ArgumentosCompensacion,
        funcion=aplicar,
        verificar=verificar,
    )
