"""Endpoints de casos (CU06). Requieren sesión, con cualquier rol."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.modulo_casos import repositorio, servicio
from app.modulo_casos.dto import CasoDetalleResponse, CasoRequest, CasoResponse
from app.seguridad.dependencias import UsuarioActual, usuario_actual

router = APIRouter(prefix="/casos", tags=["Casos"], dependencies=[Depends(usuario_actual)])

Sesion = Annotated[Session, Depends(obtener_sesion)]
CasoId = Annotated[int, Path(ge=1, le=2_147_483_647)]  # máximo de INTEGER en PostgreSQL


@router.post("", status_code=status.HTTP_201_CREATED)
def registrar_caso(datos: CasoRequest, usuario: UsuarioActual, sesion: Sesion) -> CasoDetalleResponse:
    """Abre un caso por una reseña negativa. Lo usa el agente."""
    return CasoDetalleResponse.model_validate(servicio.registrar(sesion, datos, usuario))


@router.get("")
def listar_casos(sesion: Sesion) -> list[CasoResponse]:
    """Todos los casos, del más reciente al más antiguo."""
    return [CasoResponse.model_validate(caso) for caso in repositorio.listar(sesion)]


@router.get("/{caso_id}")
def ver_caso(caso_id: CasoId, sesion: Sesion) -> CasoDetalleResponse:
    """Un caso con la reseña completa y quién lo registró."""
    caso = repositorio.buscar_por_id(sesion, caso_id)
    if caso is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El caso no existe.")
    return CasoDetalleResponse.model_validate(caso)
