"""Conversar con el agente (CU03 y CU04).

Los endpoints usan `def` y no `async def`: el cliente de Claude es síncrono y, así,
FastAPI atiende cada petición en un hilo sin bloquear a las demás.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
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


def armar_contexto(
    sesion: Session, conversacion: Conversacion, backend: ClienteBackend, usuario: Usuario
) -> Contexto:
    """Recupera la memoria de la conversación."""
    return Contexto(
        backend=backend,
        token=usuario.token,
        mensajes_usuario=[m["content"] for m in conversacion.historial if m["role"] == "user"],
        clasificacion=Clasificacion(**conversacion.clasificacion) if conversacion.clasificacion else None,
        caso_id=conversacion.caso_id,
        consultar_decision=lambda caso_id: repositorio.decision_del_caso(sesion, caso_id),
    )


def recortar(historial: list[dict]) -> list[dict]:
    """Los últimos mensajes, empezando siempre por uno del usuario, como exige Claude."""
    ultimos = historial[-MENSAJES_ANTERIORES:]
    while ultimos and ultimos[0]["role"] != "user":
        ultimos = ultimos[1:]
    return ultimos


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
        if repositorio.espera_decision(sesion, conversacion):
            raise HTTPException(status.HTTP_409_CONFLICT, "Esta conversación espera una decisión.")
    ejecucion = Ejecucion(
        conversacion=conversacion, mensaje=datos.mensaje, tokens_entrada=0, tokens_salida=0, costo_usd=0
    )
    sesion.add(ejecucion)
    sesion.commit()

    nuevo = {"role": "user", "content": datos.mensaje}
    contexto = armar_contexto(sesion, conversacion, backend, usuario)
    contexto.mensajes_usuario.append(datos.mensaje)
    anteriores = recortar(conversacion.historial)
    atencion = MesaDeAyuda(cliente, contexto, TrazaBD(sesion, ejecucion.id)).atender([*anteriores, nuevo])
    turno = [nuevo, {"role": "assistant", "content": atencion.respuesta}]
    repositorio.guardar_atencion(sesion, ejecucion, atencion, contexto, cliente.uso, turno)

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
