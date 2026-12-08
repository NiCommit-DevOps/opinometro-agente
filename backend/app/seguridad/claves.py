"""Contraseñas: solo se guarda su hash Argon2, nunca el texto original."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()

# Hash de relleno: si el correo no existe se verifica contra él, para que la
# respuesta tarde lo mismo y no revele qué correos están registrados.
HASH_DE_RELLENO = _hasher.hash("usuario inexistente")


def generar_hash(clave: str) -> str:
    return _hasher.hash(clave)


def verificar_clave(clave: str, clave_hash: str) -> bool:
    try:
        return _hasher.verify(clave_hash, clave)
    except (VerificationError, InvalidHashError):
        return False
