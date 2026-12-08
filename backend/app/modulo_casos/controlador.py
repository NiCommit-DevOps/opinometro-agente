"""Endpoints de casos (CU05 y CU06). Requieren sesión; compensar, además, ser administrador."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.modulo_acceso.entidad import Rol, Usuario
from app.modulo_casos import repositorio, servicio
from app.modulo_casos.dto import (
    CasoDetalleResponse,
    CasoRequest,
    CasoResponse,
    CompensacionRequest,
    CompensacionResponse,
)
from app.modulo_casos.entidad import Caso
from app.seguridad.dependencias import UsuarioActual, requiere_rol, usuario_actual

router = APIRouter(prefix="/casos", tags=["Casos"], dependencies=[Depends(usuario_actual)])

Sesion = Annotated[Session, Depends(obtener_sesion)]
CasoId = Annotated[int, Path(ge=1, le=2_147_483_647)]  # máximo de INTEGER en PostgreSQL
Administrador = Annotated[Usuario, Depends(requiere_rol(Rol.ADMIN))]


def caso_o_404(sesion: Session, caso_id: int) -> Caso:
    caso = repositorio.buscar_por_id(sesion, caso_id)
    if caso is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El caso no existe.")
    return caso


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
    return CasoDetalleResponse.model_validate(caso_o_404(sesion, caso_id))


@router.post("/{caso_id}/compensacion", status_code=status.HTTP_201_CREATED)
def aplicar_compensacion(
    caso_id: CasoId, datos: CompensacionRequest, admin: Administrador, sesion: Sesion
) -> CompensacionResponse:
    """Aplica un descuento de 5 a 20 %, una sola vez por caso. Solo administradores."""
    caso = caso_o_404(sesion, caso_id)
    try:
        return CompensacionResponse.model_validate(servicio.compensar(sesion, caso, datos, admin))
    except servicio.CasoYaCompensado:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este caso ya tiene una compensación.") from None
