"""Traza que guarda cada paso en PostgreSQL apenas ocurre."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.persistencia.entidades import Paso
from app.traza import Traza


class TrazaBD(Traza):
    def __init__(self, sesion: Session, ejecucion_id: int) -> None:
        super().__init__()
        self._sesion = sesion
        self._ejecucion_id = ejecucion_id
        # Al retomar una ejecución, continúa la numeración.
        self._ya_guardados = sesion.scalar(
            select(func.count()).select_from(Paso).where(Paso.ejecucion_id == ejecucion_id)
        )
        sesion.commit()  # libera la conexión mientras responde Claude

    def agregar(self, **paso: Any) -> None:
        super().agregar(**paso)
        self._sesion.add(Paso(ejecucion_id=self._ejecucion_id, orden=self._ya_guardados + len(self.pasos), **paso))
        self._sesion.commit()  # si algo falla después, lo ya ocurrido queda registrado
