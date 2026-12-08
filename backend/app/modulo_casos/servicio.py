"""Reglas de los casos (CU03 los registra, CU06 los consulta)."""

from sqlalchemy.orm import Session

from app.modulo_acceso.entidad import Usuario
from app.modulo_casos import repositorio
from app.modulo_casos.dto import CasoRequest
from app.modulo_casos.entidad import Caso


def registrar(sesion: Session, datos: CasoRequest, usuario: Usuario) -> Caso:
    """Abre un caso a nombre del usuario que inició sesión."""
    caso = Caso(**datos.model_dump(), creador=usuario)
    repositorio.guardar(sesion, caso)
    return caso
