"""Consultas al esquema `agente`."""

from collections.abc import Sequence

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.persistencia.entidades import Conversacion, Ejecucion
from app.seguridad.jwt import Usuario

MAXIMO_LISTA = 50


def buscar_conversacion(sesion: Session, conversacion_id: int, usuario: Usuario) -> Conversacion | None:
    """Solo las propias, incluso para el administrador."""
    return sesion.scalar(
        select(Conversacion).where(Conversacion.id == conversacion_id, Conversacion.usuario_id == usuario.id)
    )


def _ejecuciones_visibles(usuario: Usuario) -> Select[tuple[Ejecucion]]:
    """El administrador ve todas; el recepcionista, solo las suyas."""
    consulta = select(Ejecucion)
    if not usuario.es_admin:
        consulta = consulta.join(Ejecucion.conversacion).where(Conversacion.usuario_id == usuario.id)
    return consulta


def listar_ejecuciones(sesion: Session, usuario: Usuario) -> Sequence[Ejecucion]:
    """Las más recientes primero."""
    return sesion.scalars(_ejecuciones_visibles(usuario).order_by(Ejecucion.id.desc()).limit(MAXIMO_LISTA)).all()


def buscar_ejecucion(sesion: Session, ejecucion_id: int, usuario: Usuario) -> Ejecucion | None:
    return sesion.scalar(_ejecuciones_visibles(usuario).where(Ejecucion.id == ejecucion_id))
