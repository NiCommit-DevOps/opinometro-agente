"""Conversar con el agente (CU03 y CU04).

Los endpoints usan `def` y no `async def`: el cliente de Claude es síncrono y, así,
FastAPI atiende cada petición en un hilo sin bloquear a las demás.
"""

from dataclasses import asdict
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import cast
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.clientes.backend import ClienteBackend
from app.clientes.llm import ClienteLLM
from app.config import backend_url, cargar_config
from app.controladores.dto import ConversacionResponse, Id, MensajeRequest, MensajeResponse
from app.herramientas.contexto import Clasificacion, Contexto
from app.orquestador import MesaDeAyuda
from app.persistencia import repositorio
from app.persistencia.base_datos import obtener_sesion
from app.persistencia.entidades import Conversacion, Ejecucion
from app.persistencia.traza_bd import TrazaBD
from app.seguridad.jwt import Usuario, UsuarioActual

router = APIRouter(prefix="/agente", tags=["Agente"])
Sesion = Annotated[Session, Depends(obtener_sesion)]

MENSAJES_ANTERIORES = 20  # los más antiguos siguen guardados, pero ya no se envían a Claude


def obtener_cliente() -> ClienteLLM:
    """Uno por solicitud, para medir su costo."""
    try:
        return ClienteLLM(cargar_config())
    except RuntimeError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "El agente no tiene configurada la llave de Claude."
        ) from None


@lru_cache
def obtener_backend() -> ClienteBackend:
    return ClienteBackend(backend_url())


def conversacion_o_404(sesion: Session, conversacion_id: int, usuario: Usuario) -> Conversacion:
    conversacion = repositorio.buscar_conversacion(sesion, conversacion_id, usuario)
    if conversacion is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La conversación no existe.")
    return conversacion


@router.post("/mensajes")
def enviar_mensaje(
    datos: MensajeRequest,
    usuario: UsuarioActual,
    sesion: Sesion,
    cliente: Annotated[ClienteLLM, Depends(obtener_cliente)],
    backend: Annotated[ClienteBackend, Depends(obtener_backend)],
) -> MensajeResponse:
    """Atiende un mensaje y guarda la conversación y la traza."""
    if datos.conversacion_id is None:
        conversacion = Conversacion(usuario_id=usuario.id, historial=[])
        sesion.add(conversacion)
    else:
        conversacion = conversacion_o_404(sesion, datos.conversacion_id, usuario)
    ejecucion = Ejecucion(conversacion=conversacion, mensaje=datos.mensaje)
    sesion.add(ejecucion)
    sesion.commit()  # libera la conexión mientras responde Claude

    mensajes = [*conversacion.historial, {"role": "user", "content": datos.mensaje}]
    contexto = Contexto(
        backend=backend,
        token=usuario.token,
        mensajes_usuario=[m["content"] for m in mensajes if m["role"] == "user"],
        clasificacion=Clasificacion(**conversacion.clasificacion) if conversacion.clasificacion else None,
        caso_id=conversacion.caso_id,
    )
    # El historial va en pares usuario-asistente: el corte empieza siempre en un usuario.
    atencion = MesaDeAyuda(cliente, contexto, TrazaBD(sesion, ejecucion.id)).atender(
        mensajes[-(MENSAJES_ANTERIORES + 1):]
    )

    ejecucion.estado = atencion.estado
    ejecucion.respuesta = atencion.respuesta
    ejecucion.ruta = atencion.destino
    ejecucion.confianza_ruta = atencion.ruta.confianza if atencion.ruta else None
    ejecucion.tokens_entrada = cliente.uso.tokens_entrada
    ejecucion.tokens_salida = cliente.uso.tokens_salida
    ejecucion.costo_usd = cliente.uso.costo_usd
    # Lo agrega PostgreSQL al final: dos mensajes simultáneos no se pisan.
    turno = [mensajes[-1], {"role": "assistant", "content": atencion.respuesta}]
    conversacion.historial = Conversacion.historial.op("||")(cast(turno, JSONB))
    conversacion.clasificacion = asdict(contexto.clasificacion) if contexto.clasificacion else None
    conversacion.caso_id = contexto.caso_id
    sesion.commit()

    return MensajeResponse(
        conversacion_id=conversacion.id,
        ejecucion_id=ejecucion.id,
        estado=atencion.estado,
        ruta=atencion.destino,
        respuesta=atencion.respuesta,
        clasificacion=conversacion.clasificacion,
        caso_id=conversacion.caso_id,
    )


@router.get("/conversaciones/{conversacion_id}")
def ver_conversacion(conversacion_id: Id, usuario: UsuarioActual, sesion: Sesion) -> ConversacionResponse:
    """Los mensajes de una conversación propia."""
    return ConversacionResponse.model_validate(conversacion_o_404(sesion, conversacion_id, usuario))
