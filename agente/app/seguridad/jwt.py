"""Valida los tokens que emite el backend. Ambos servicios comparten JWT_SECRETO."""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import jwt_secreto

_SECRETO = jwt_secreto()  # si falta, el agente avisa al iniciar
_esquema = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Usuario:
    id: int
    rol: str
    token: str  # para llamar al backend en su nombre

    @property
    def es_admin(self) -> bool:
        return self.rol == "ADMIN"


def usuario_actual(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_esquema)],
) -> Usuario:
    try:
        token = credenciales.credentials if credenciales else ""
        datos = jwt.decode(token, _SECRETO, algorithms=["HS256"], options={"require": ["sub", "rol", "exp"]})
        return Usuario(id=int(datos["sub"]), rol=datos["rol"], token=token)
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Tu sesión no es válida o venció. Inicia sesión de nuevo.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]


def requiere_admin(usuario: UsuarioActual) -> Usuario:
    if not usuario.es_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para realizar esta acción.")
    return usuario


AdminActual = Annotated[Usuario, Depends(requiere_admin)]
