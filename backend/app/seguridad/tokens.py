"""Tokens JWT: demuestran quién es el usuario sin guardar sesiones en el servidor."""

from datetime import datetime, timedelta, timezone

import jwt

from app.config import jwt_secreto

ALGORITMO = "HS256"
DURACION = timedelta(hours=8)

_SECRETO = jwt_secreto()  # si falta, el backend avisa al iniciar y no en el primer login


def crear_token(usuario_id: int, rol: str) -> str:
    ahora = datetime.now(timezone.utc)
    datos = {"sub": str(usuario_id), "rol": rol, "iat": ahora, "exp": ahora + DURACION}
    return jwt.encode(datos, _SECRETO, algorithm=ALGORITMO)


def leer_usuario_id(token: str) -> int | None:
    """Devuelve el id del usuario, o None si el token es falso, está alterado o venció."""
    try:
        datos = jwt.decode(
            token, _SECRETO, algorithms=[ALGORITMO], options={"require": ["sub", "rol", "exp"]}
        )
        return int(datos["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
