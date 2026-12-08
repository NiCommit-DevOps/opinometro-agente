"""Consultar la traza (CU07)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.controladores.dto import EjecucionResponse, Id, TrazaResponse
from app.persistencia import repositorio
from app.persistencia.base_datos import obtener_sesion
from app.seguridad.jwt import UsuarioActual

router = APIRouter(prefix="/agente/ejecuciones", tags=["Traza"])
Sesion = Annotated[Session, Depends(obtener_sesion)]


@router.get("")
def listar_ejecuciones(usuario: UsuarioActual, sesion: Sesion) -> list[EjecucionResponse]:
    """Las últimas 50: todas para el administrador, las propias para el recepcionista."""
    return [EjecucionResponse.model_validate(e) for e in repositorio.listar_ejecuciones(sesion, usuario)]


@router.get("/{ejecucion_id}")
def ver_traza(ejecucion_id: Id, usuario: UsuarioActual, sesion: Sesion) -> TrazaResponse:
    """Qué hizo el agente, paso a paso."""
    ejecucion = repositorio.buscar_ejecucion(sesion, ejecucion_id, usuario)
    if ejecucion is None:  # también si es de otro usuario: no se revela que existe
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La ejecución no existe.")
    return TrazaResponse.model_validate(ejecucion)
