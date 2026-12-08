"""Decidir compensaciones (CU05). Solo administradores."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.clientes.backend import ClienteBackend, ErrorBackend
from app.clientes.llm import ClienteLLM
from app.controladores.dto import AprobacionResponse, DecisionRequest, DecisionResponse, Id
from app.controladores.mensajes import armar_contexto, obtener_backend, obtener_cliente
from app.orquestador import MesaDeAyuda
from app.patrones.human_in_the_loop.puerta_humana import Decision
from app.patrones.human_in_the_loop.punto_de_control import PuntoDeControl
from app.persistencia import repositorio
from app.persistencia.base_datos import obtener_sesion
from app.persistencia.entidades import Aprobacion
from app.persistencia.traza_bd import TrazaBD
from app.seguridad.jwt import AdminActual, Usuario, requiere_admin

router = APIRouter(prefix="/agente/aprobaciones", tags=["Aprobaciones"], dependencies=[Depends(requiere_admin)])
Sesion = Annotated[Session, Depends(obtener_sesion)]


@router.get("")
def listar_aprobaciones(sesion: Sesion) -> list[AprobacionResponse]:
    """Las propuestas pendientes, de la más antigua a la más reciente."""
    return [AprobacionResponse.model_validate(a) for a in repositorio.listar_pendientes(sesion)]


@router.post("/{aprobacion_id}/decision")
def decidir(
    aprobacion_id: Id,
    datos: DecisionRequest,
    admin: AdminActual,
    sesion: Sesion,
    cliente: Annotated[ClienteLLM, Depends(obtener_cliente)],
    backend: Annotated[ClienteBackend, Depends(obtener_backend)],
) -> DecisionResponse:
    """Aprueba, corrige o rechaza un descuento, y el agente retoma la conversación."""
    aprobacion = sesion.get(Aprobacion, aprobacion_id)
    if aprobacion is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La propuesta no existe.")
    decision = Decision(datos.decision, datos.porcentaje, datos.motivo)
    if not repositorio.reservar_decision(sesion, aprobacion, decision, admin):
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta propuesta ya fue decidida.")

    aplicado = None
    if decision.tipo != "rechazar":
        aplicado = _aplicar_descuento(sesion, aprobacion, decision, admin, backend)

    # Desde aquí la decisión es definitiva, aunque Claude falle.
    ejecucion, conversacion = aprobacion.ejecucion, aprobacion.ejecucion.conversacion
    traza = TrazaBD(sesion, ejecucion.id)
    resultado = decision.para_claude(aplicado)
    traza.decision(decision.tipo, {"decidido_por": admin.id, **resultado})
    if aplicado is not None:
        traza.descuento_aplicado(aprobacion.accion["nombre"], aplicado)

    contexto = armar_contexto(sesion, conversacion, backend, admin)
    punto = PuntoDeControl.desde_json(aprobacion.punto_de_control)
    atencion = MesaDeAyuda(cliente, contexto, traza).reanudar(punto, resultado)
    nuevos = [{"role": "assistant", "content": atencion.respuesta}]
    repositorio.guardar_atencion(sesion, ejecucion, atencion, contexto, cliente.uso, nuevos)
    return DecisionResponse(
        id=aprobacion.id,
        decision=decision.estado,
        porcentaje_aplicado=aplicado,
        ejecucion_id=ejecucion.id,
        estado=atencion.estado,
        respuesta=atencion.respuesta,
    )


def _aplicar_descuento(
    sesion: Session, aprobacion: Aprobacion, decision: Decision, admin: Usuario, backend: ClienteBackend
) -> int:
    """Aplica el descuento con el token del administrador. Si falla, la propuesta vuelve a quedar pendiente."""
    propuesta = aprobacion.accion["entrada"]
    porcentaje, motivo = propuesta["porcentaje"], propuesta["motivo"]
    if decision.tipo == "corregir":
        porcentaje, motivo = decision.porcentaje, decision.motivo
    try:
        return backend.compensar(admin.token, aprobacion.caso_id, porcentaje, motivo)
    except ErrorBackend as error:
        repositorio.devolver_a_pendiente(sesion, aprobacion)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "No se pudo aplicar el descuento. La propuesta sigue pendiente; inténtalo de nuevo.",
        ) from error
