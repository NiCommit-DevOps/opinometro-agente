"""Consultas al esquema `agente`."""

from collections.abc import Sequence
from dataclasses import asdict

from sqlalchemy import Select, cast, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.clientes.llm import Uso
from app.herramientas.contexto import Contexto
from app.orquestador import Atencion
from app.patrones.human_in_the_loop.puerta_humana import Decision
from app.persistencia.entidades import Aprobacion, Conversacion, Ejecucion
from app.seguridad.jwt import Usuario

MAXIMO_LISTA = 50


# ---------- Conversaciones ----------

def buscar_conversacion(sesion: Session, conversacion_id: int, usuario: Usuario) -> Conversacion | None:
    """Solo las propias, incluso para el administrador."""
    return sesion.scalar(
        select(Conversacion).where(Conversacion.id == conversacion_id, Conversacion.usuario_id == usuario.id)
    )


def espera_decision(sesion: Session, conversacion: Conversacion) -> bool:
    """Dura hasta que el agente retoma y responde, no solo hasta que el administrador decide."""
    consulta = select(Ejecucion.id).where(
        Ejecucion.conversacion_id == conversacion.id, Ejecucion.estado == "PENDIENTE_APROBACION"
    )
    return sesion.scalar(consulta.limit(1)) is not None


def guardar_atencion(
    sesion: Session, ejecucion: Ejecucion, atencion: Atencion, contexto: Contexto, uso: Uso, nuevos: list[dict]
) -> None:
    """Guarda el resultado, la memoria y, si el agente se detuvo, la propuesta pendiente."""
    conversacion = ejecucion.conversacion
    ejecucion.estado = atencion.estado
    ejecucion.respuesta = atencion.respuesta
    if atencion.ruta:  # al retomar no se vuelve a enrutar
        ejecucion.ruta = atencion.destino
        ejecucion.confianza_ruta = atencion.ruta.confianza
    ejecucion.tokens_entrada += uso.tokens_entrada
    ejecucion.tokens_salida += uso.tokens_salida
    ejecucion.costo_usd += uso.costo_usd

    # Lo agrega PostgreSQL al final: dos mensajes simultáneos no se pisan.
    conversacion.historial = Conversacion.historial.op("||")(cast(nuevos, JSONB))
    conversacion.clasificacion = asdict(contexto.clasificacion) if contexto.clasificacion else None
    conversacion.caso_id = contexto.caso_id

    if espera := atencion.espera:
        sesion.add(Aprobacion(
            conversacion_id=conversacion.id,
            ejecucion_id=ejecucion.id,
            caso_id=contexto.caso_id,
            accion={"nombre": espera.llamada.name, "entrada": espera.llamada.input},
            contexto={**conversacion.clasificacion, "razon": espera.razon or espera.llamada.input["motivo"]},
            punto_de_control=espera.punto.a_json(),
        ))
    sesion.commit()


# ---------- Ejecuciones ----------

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


# ---------- Aprobaciones ----------

def listar_pendientes(sesion: Session) -> Sequence[Aprobacion]:
    return sesion.scalars(select(Aprobacion).where(Aprobacion.estado == "PENDIENTE").order_by(Aprobacion.id)).all()


def decision_del_caso(sesion: Session, caso_id: int | None) -> str | None:
    """Qué se decidió sobre el descuento de un caso, o None si nunca se propuso."""
    consulta = select(Aprobacion.estado).where(Aprobacion.caso_id == caso_id)
    return sesion.scalar(consulta.order_by(Aprobacion.id.desc()).limit(1))


def reservar_decision(sesion: Session, aprobacion: Aprobacion, decision: Decision, admin: Usuario) -> bool:
    """Marca la propuesta solo si sigue pendiente: de dos clics simultáneos, gana uno."""
    resultado = sesion.execute(
        update(Aprobacion)
        .where(Aprobacion.id == aprobacion.id, Aprobacion.estado == "PENDIENTE")
        .values(estado=decision.estado, decidido_por=admin.id, motivo=decision.motivo, decidido_en=func.now())
        .execution_options(synchronize_session=False)
    )
    sesion.commit()
    return resultado.rowcount == 1


def devolver_a_pendiente(sesion: Session, aprobacion: Aprobacion) -> None:
    sesion.execute(
        update(Aprobacion)
        .where(Aprobacion.id == aprobacion.id)
        .values(estado="PENDIENTE", decidido_por=None, motivo=None, decidido_en=None)
        .execution_options(synchronize_session=False)
    )
    sesion.commit()
