"""Traza que guarda cada paso en PostgreSQL apenas ocurre."""

from typing import Any

from sqlalchemy.orm import Session

from app.persistencia.entidades import Paso
from app.traza import Traza


class TrazaBD(Traza):
    def __init__(self, sesion: Session, ejecucion_id: int) -> None:
        super().__init__()
        self._sesion = sesion
        self._ejecucion_id = ejecucion_id

    def agregar(self, **paso: Any) -> None:
        super().agregar(**paso)
        self._sesion.add(Paso(ejecucion_id=self._ejecucion_id, orden=len(self.pasos), **paso))
        self._sesion.commit()  # si algo falla después, lo ya ocurrido queda registrado
