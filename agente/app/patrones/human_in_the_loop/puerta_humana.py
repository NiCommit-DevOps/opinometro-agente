"""La puerta humana: aquí una persona aprueba, corrige o rechaza una acción.

Adaptado de `09-human-in-the-loop/puerta_humana.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambio: la decisión llega desde la web, en otra petición.
"""

from dataclasses import dataclass
from typing import Literal, NoReturn

from app.patrones.human_in_the_loop.punto_de_control import Llamada, PuntoDeControl


class EsperaAprobacion(Exception):
    """El agente se detiene: la acción necesita a un administrador."""

    def __init__(self, punto: PuntoDeControl, razon: str) -> None:
        super().__init__(razon)
        self.punto = punto
        self.razon = razon

    @property
    def llamada(self) -> Llamada:
        return self.punto.llamadas_pendientes[0]


class PuertaDiferida:
    """Nadie puede decidir ahora: se guarda el estado y se termina. La decisión llegará después."""

    def pedir(self, punto: PuntoDeControl, razon: str) -> NoReturn:
        raise EsperaAprobacion(punto, razon)


@dataclass(frozen=True)
class Decision:
    """Lo que decidió el administrador."""

    tipo: Literal["aprobar", "corregir", "rechazar"]
    porcentaje: int | None = None  # solo al corregir
    motivo: str | None = None

    @property
    def estado(self) -> str:
        return {"aprobar": "APROBADA", "corregir": "CORREGIDA", "rechazar": "RECHAZADA"}[self.tipo]

    def para_claude(self, porcentaje_aplicado: int | None) -> dict:
        """Resultado de la herramienta que recibe Claude al retomar."""
        resultado = {"decision": self.estado}
        if self.motivo:
            resultado["motivo_del_administrador"] = self.motivo
        if self.tipo == "rechazar":
            return {**resultado, "indicacion": "El descuento NO se aplicó. No lo propongas de nuevo ni lo prometas."}
        return {**resultado, "porcentaje_aplicado": porcentaje_aplicado}
