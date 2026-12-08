"""Reglas del inicio de sesión (CU01)."""

from sqlalchemy.orm import Session

from app.modulo_acceso import repositorio
from app.modulo_acceso.entidad import Usuario
from app.seguridad.claves import HASH_DE_RELLENO, verificar_clave


def autenticar(sesion: Session, correo: str, contrasena: str) -> Usuario | None:
    """Devuelve el usuario si el correo y la contraseña coinciden; si no, None."""
    usuario = repositorio.buscar_por_correo(sesion, correo)
    clave_correcta = verificar_clave(contrasena, usuario.clave_hash if usuario else HASH_DE_RELLENO)
    return usuario if usuario and clave_correcta else None
