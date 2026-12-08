"""Especialista general: saluda o pide una aclaración. Modelo rápido y sin herramientas."""

from app.clientes.llm import ClienteLLM
from app.herramientas.registro import RegistroHerramientas
from app.patrones.especialistas.especialista import Especialista

INSTRUCCIONES = """\
Eres el asistente de un hotel y hablas con sus empleados. Responde en español, en una o dos frases cordiales.
Puedes ayudar a atender reseñas de huéspedes y a consultar las políticas del hotel. Aquí solo saludas, explicas \
eso o pides aclaraciones: no des datos del hotel ni opines sobre reseñas."""

INDICACION_ACLARAR = """\
No se entendió qué necesita el empleado. No adivines: pregúntale si quiere atender una reseña o consultar una \
política del hotel."""


def crear(cliente: ClienteLLM, aclarar: bool = False) -> Especialista:
    return Especialista(
        nombre="general",
        instrucciones=f"{INSTRUCCIONES}\n\n{INDICACION_ACLARAR}" if aclarar else INSTRUCCIONES,
        registro=RegistroHerramientas([]),
        cliente=cliente,
        modelo=cliente.config.modelo_rapido,
    )
