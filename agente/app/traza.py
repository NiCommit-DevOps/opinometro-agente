"""Registro de lo que hace el agente: ruta, herramientas y errores (CU07).

Equivale a `comun/traza.py` del repositorio de clase `kenjikv/patrones-agenticos`, que
escribe en la consola. Esta versión guarda los pasos en memoria; `TrazaBD`, en PostgreSQL.
"""

import json
from typing import Any


class Traza:
    def __init__(self) -> None:
        self.pasos: list[dict[str, Any]] = []

    def agregar(self, **paso: Any) -> None:
        self.pasos.append(paso)

    def ruta(self, nombre: str, resultado: dict, duracion_ms: int) -> None:
        self.agregar(tipo="RUTA", nombre=nombre, resultado=resultado, duracion_ms=duracion_ms)

    def herramienta(
        self, nombre: str, entrada: dict, contenido: str, es_error: bool, duracion_ms: int, nivel: str
    ) -> None:
        resultado = {"error": contenido} if es_error else json.loads(contenido)
        # El nombre lo elige el modelo: se recorta al largo de la columna.
        self.agregar(
            tipo="HERRAMIENTA",
            nombre=nombre[:60],
            nivel=nivel,
            entrada=entrada,
            resultado=resultado,
            duracion_ms=duracion_ms,
        )

    def pausa(self, herramienta: str, entrada: dict) -> None:
        self.agregar(tipo="PAUSA", nombre=herramienta[:60], nivel="APROBAR", entrada=entrada)

    def decision(self, tipo: str, resultado: dict) -> None:
        self.agregar(tipo="DECISION_HUMANA", nombre=tipo, resultado=resultado)

    def descuento_aplicado(self, herramienta: str, porcentaje: int) -> None:
        self.agregar(tipo="HERRAMIENTA", nombre=herramienta, nivel="APROBAR", resultado={"porcentaje_aplicado": porcentaje})

    def error(self, donde: str, detalle: str) -> None:
        self.agregar(tipo="ERROR", nombre=donde, resultado={"error": detalle})
