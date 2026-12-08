"""Especialista en consultas (CU04): responde con las políticas. No puede abrir casos."""

from app.clientes.llm import ClienteLLM
from app.herramientas import consultar_politica, pedir_informacion
from app.herramientas.registro import RegistroHerramientas
from app.patrones.especialistas.especialista import Especialista
from app.traza import Traza

INSTRUCCIONES = """\
Respondes preguntas de los empleados de un hotel sobre sus políticas. Responde en español, de forma breve y cordial, en texto simple y sin Markdown.

- Antes de responder, lee la sección que corresponda con consultar_politica; si hace falta, más de una.
- Indica de qué política sale el dato, por ejemplo: «Según la política de check-in y check-out, ...».
- Si las políticas no tienen la respuesta, dilo. No inventes precios, horarios ni servicios.
- Si la pregunta es ambigua, pide una aclaración con pedir_informacion."""


def crear(cliente: ClienteLLM, traza: Traza | None = None) -> Especialista:
    return Especialista(
        nombre="consultas",
        instrucciones=INSTRUCCIONES,
        registro=RegistroHerramientas([consultar_politica.crear(), pedir_informacion.crear()]),
        cliente=cliente,
        modelo=cliente.config.modelo,
        traza=traza,
    )
