"""Crea los dos usuarios iniciales con los datos de backend/.env.

    python -m app.semilla

Se puede repetir: si el usuario ya existe, actualiza su contraseña.
"""

from sqlalchemy.orm import Session

from app.base_datos import CrearSesion
from app.config import obligatoria
from app.modulo_acceso import repositorio
from app.modulo_acceso.entidad import Rol, Usuario
from app.seguridad.claves import generar_hash

USUARIOS = [
    ("Administrador", Rol.ADMIN, "ADMIN"),
    ("Recepcionista", Rol.RECEPCIONISTA, "RECEPCION"),
]


def sembrar(sesion: Session) -> list[str]:
    """Crea o actualiza los usuarios y devuelve sus correos."""
    correos = []
    for nombre, rol, prefijo in USUARIOS:
        correo = obligatoria(f"{prefijo}_CORREO").lower()
        clave = obligatoria(f"{prefijo}_CLAVE")
        if len(clave) < 8:
            raise RuntimeError(f"{prefijo}_CLAVE debe tener al menos 8 caracteres.")
        usuario = repositorio.buscar_por_correo(sesion, correo)
        if usuario is None:
            usuario = Usuario(correo=correo)
            sesion.add(usuario)
        usuario.nombre, usuario.rol, usuario.clave_hash = nombre, rol, generar_hash(clave)
        correos.append(correo)
    sesion.commit()
    return correos


if __name__ == "__main__":
    with CrearSesion() as sesion:
        for correo in sembrar(sesion):
            print(f"Usuario listo: {correo}")
