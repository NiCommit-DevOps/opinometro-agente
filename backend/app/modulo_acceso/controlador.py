"""Endpoints de acceso (CU01). No hay logout: el frontend descarta el token."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.modulo_acceso import repositorio, servicio
from app.modulo_acceso.dto import LoginRequest, LoginResponse, UsuarioResponse
from app.seguridad.dependencias import UsuarioActual
from app.seguridad.tokens import crear_token

router = APIRouter(prefix="/auth", tags=["Acceso"])


@router.post("/login")
def iniciar_sesion(datos: LoginRequest, sesion: Annotated[Session, Depends(obtener_sesion)]) -> LoginResponse:
    """Valida el correo y la contraseña, y devuelve un token válido por 8 horas."""
    usuario = servicio.autenticar(sesion, datos.correo, datos.contrasena)
    if usuario is None:
        # El mismo mensaje en ambos casos: no revela si el correo existe.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos.")
    return LoginResponse(
        token=crear_token(usuario.id, usuario.rol), usuario=UsuarioResponse.model_validate(usuario)
    )


@router.post("/sesion")
def abrir_sesion(sesion: Annotated[Session, Depends(obtener_sesion)]) -> LoginResponse:
    """Entra como administrador sin pedir contraseña. Es lo que usa la web, porque la demostración es local."""
    usuario = repositorio.buscar_administrador(sesion)
    if usuario is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Falta el usuario inicial. Ejecuta: .\\iniciar.ps1 semilla"
        )
    return LoginResponse(
        token=crear_token(usuario.id, usuario.rol), usuario=UsuarioResponse.model_validate(usuario)
    )


@router.get("/yo")
def ver_mi_usuario(usuario: UsuarioActual) -> UsuarioResponse:
    """Datos del usuario dueño del token."""
    return UsuarioResponse.model_validate(usuario)
