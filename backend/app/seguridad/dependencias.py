"""Dependencias de FastAPI que protegen los endpoints.

    usuario: UsuarioActual                              -> cualquier usuario con sesión
    dependencies=[Depends(requiere_rol(Rol.ADMIN))]     -> solo administradores
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.modulo_acceso import repositorio
from app.modulo_acceso.entidad import Rol, Usuario
from app.seguridad.tokens import leer_usuario_id

# auto_error=False: sin token respondemos nosotros, siempre con 401 y en español.
_esquema = HTTPBearer(auto_error=False)


def usuario_actual(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_esquema)],
    sesion: Annotated[Session, Depends(obtener_sesion)],
) -> Usuario:
    """Valida el token y devuelve el usuario. Su rol se lee de la base, no del token."""
    usuario_id = leer_usuario_id(credenciales.credentials) if credenciales else None
    usuario = repositorio.buscar_por_id(sesion, usuario_id) if usuario_id is not None else None
    if usuario is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Tu sesión no es válida o venció. Inicia sesión de nuevo.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return usuario


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]


def requiere_rol(rol: Rol) -> Callable[[Usuario], Usuario]:
    """Crea una dependencia que solo deja pasar a usuarios con ese rol."""

    def verificar(usuario: UsuarioActual) -> Usuario:
        if usuario.rol != rol:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para realizar esta acción.")
        return usuario

    return verificar
