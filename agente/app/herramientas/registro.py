"""Patrón Tool use: funciones de Python que el modelo puede pedir ejecutar.

Adaptado de `comun/herramientas.py` del repositorio de clase `kenjikv/patrones-agenticos`.
Cambios: los argumentos se validan con Pydantic antes de ejecutar, y ni
`ErrorPrediccion` ni `PideInformacion` vuelven como texto al modelo, porque terminan el turno.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clientes.backend import ErrorPrediccion


class PideInformacion(Exception):
    """Falta un dato del usuario: el turno termina con una pregunta."""

    def __init__(self, pregunta: str) -> None:
        super().__init__(pregunta)
        self.pregunta = pregunta


class Argumentos(BaseModel):
    """Base de los argumentos de una herramienta: no admite campos de más."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@dataclass
class Herramienta:
    """El modelo lee nombre, descripción y argumentos; la función solo la usa nuestro código."""

    nombre: str
    descripcion: str
    argumentos: type[Argumentos]
    funcion: Callable[[Any], str | dict]
    verificar: Callable[[Any], None] | None = None  # reglas previas a pedir una aprobación

    def a_api(self) -> dict:
        """Definición en el formato de clase; `llm.py` la traduce a Gemini."""
        return {
            "name": self.nombre,
            "description": self.descripcion,
            "input_schema": self.argumentos.model_json_schema(),
        }

    def ejecutar(self, entrada: dict) -> str:
        """Valida los argumentos, llama a la función y devuelve texto."""
        resultado = self.funcion(self.argumentos.model_validate(entrada))
        return resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)


class RegistroHerramientas:
    """Catálogo de herramientas disponibles para un especialista."""

    def __init__(self, herramientas: list[Herramienta]) -> None:
        self._por_nombre = {h.nombre: h for h in herramientas}

    def nombres(self) -> list[str]:
        return list(self._por_nombre)

    def a_api(self) -> list[dict]:
        """Lista de definiciones para el parámetro `tools`."""
        return [h.a_api() for h in self._por_nombre.values()]

    def ejecutar(self, nombre: str, entrada: dict) -> tuple[str, bool]:
        """Ejecuta una herramienta y devuelve (texto, es_error).

        Los errores vuelven al modelo para que los corrija, salvo los que terminan el turno.
        """
        herramienta = self._por_nombre.get(nombre)
        if herramienta is None:
            return f"La herramienta '{nombre}' no existe. Disponibles: {', '.join(self._por_nombre)}.", True
        try:
            return herramienta.ejecutar(entrada), False
        except (ErrorPrediccion, PideInformacion):
            raise
        except ValidationError as error:
            return _explicar(nombre, error), True
        except Exception as error:  # el modelo debe enterarse de cualquier otro fallo
            return f"Error al ejecutar {nombre}: {error}", True

    def verificar(self, nombre: str, entrada: dict) -> str | None:
        """Comprueba una acción sin ejecutarla. Devuelve el error, o None si puede proponerse."""
        herramienta = self._por_nombre.get(nombre)
        if herramienta is None:
            return self.ejecutar(nombre, entrada)[0]
        try:
            datos = herramienta.argumentos.model_validate(entrada)
            if herramienta.verificar:
                herramienta.verificar(datos)
        except ValidationError as error:
            return _explicar(nombre, error)
        except ValueError as error:
            return str(error)
        return None


def _explicar(nombre: str, error: ValidationError) -> str:
    detalles = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())
    return f"Argumentos inválidos para {nombre}. {detalles}"
