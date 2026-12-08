"""Patrón Human in the loop: decide, con código y sin modelo, qué acciones requieren a una persona.

Adaptado de `09-human-in-the-loop/politica_aprobacion.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambio: los rechazos se recuerdan en PostgreSQL.
"""

from enum import StrEnum


class Nivel(StrEnum):
    AUTOMATICO = "AUTOMATICO"  # se ejecuta sin avisar
    NOTIFICAR = "NOTIFICAR"  # se ejecuta y se avisa en pantalla
    APROBAR = "APROBAR"  # el agente se detiene hasta que un administrador decida


class PoliticaAprobacion:
    """El agente no puede saltársela ni convencerla: no hay prompt de por medio."""

    _NIVELES = {
        "clasificar_sentimiento": Nivel.AUTOMATICO,
        "consultar_politica": Nivel.AUTOMATICO,
        "pedir_informacion": Nivel.AUTOMATICO,
        "registrar_caso": Nivel.NOTIFICAR,
        "aplicar_compensacion": Nivel.APROBAR,
    }

    def evaluar(self, herramienta: str) -> Nivel:
        """Lo que la política no conoce siempre requiere aprobación."""
        return self._NIVELES.get(herramienta, Nivel.APROBAR)
