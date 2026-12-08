"""Patrones Tool use y Especialistas: un agente con su prompt, sus herramientas y su modelo.

Adaptado de `07-router-especialistas/especialista.py` del repositorio de clase
`kenjikv/patrones-agenticos`. Cambios: recibe la conversación completa, también limita la
cantidad de herramientas y, al llegar a un tope, lanza `ErrorAgente` en lugar de responder.
"""

import json
import time
from typing import Any

from app.clientes.llm import ClienteLLM, llamadas_de, texto_de
from app.herramientas.registro import PideInformacion, RegistroHerramientas
from app.traza import Traza

MAX_VUELTAS = 6
MAX_HERRAMIENTAS = 6


class ErrorAgente(RuntimeError):
    """El agente no pudo terminar: debe continuar una persona."""


class Especialista:
    def __init__(
        self,
        nombre: str,
        instrucciones: str,
        registro: RegistroHerramientas,
        cliente: ClienteLLM,
        modelo: str,
        traza: Traza | None = None,
    ) -> None:
        self.nombre = nombre
        self.instrucciones = instrucciones
        self.registro = registro
        self.cliente = cliente
        self.modelo = modelo
        self.traza = traza or Traza()

    def atender(self, conversacion: list[dict]) -> str:
        """Llama a Claude y ejecuta lo que pide, hasta que responda con texto."""
        mensajes: list[dict[str, Any]] = list(conversacion)
        herramientas_usadas = 0

        for _ in range(MAX_VUELTAS):
            respuesta = self.cliente.completar(
                mensajes, sistema=self.instrucciones, herramientas=self.registro.a_api(), modelo=self.modelo
            )
            if respuesta.stop_reason not in ("end_turn", "tool_use"):
                raise ErrorAgente(f"Claude no terminó su respuesta ({respuesta.stop_reason}).")

            llamadas = llamadas_de(respuesta)
            if not llamadas:
                texto = texto_de(respuesta)
                if not texto:
                    raise ErrorAgente("Claude devolvió una respuesta vacía.")
                return texto

            # El tope se revisa antes de ejecutar, para no dejar un turno a medias.
            herramientas_usadas += len(llamadas)
            if herramientas_usadas > MAX_HERRAMIENTAS:
                raise ErrorAgente(f"Se alcanzó el tope de {MAX_HERRAMIENTAS} herramientas.")

            # La pregunta al usuario termina el turno: se deja para el final.
            llamadas.sort(key=lambda ll: ll.name == "pedir_informacion")

            # Todos los resultados del turno vuelven juntos, en un solo mensaje.
            mensajes.append({"role": "assistant", "content": respuesta.content})
            mensajes.append({"role": "user", "content": [self._ejecutar(ll) for ll in llamadas]})

        raise ErrorAgente(f"Se alcanzó el tope de {MAX_VUELTAS} vueltas.")

    def _ejecutar(self, llamada: Any) -> dict:
        """Ejecuta una herramienta y la anota en la traza."""
        inicio = time.perf_counter()

        def anotar(contenido: str, es_error: bool) -> None:
            duracion_ms = round((time.perf_counter() - inicio) * 1000)
            self.traza.herramienta(llamada.name, llamada.input, contenido, es_error, duracion_ms)

        try:
            resultado = self.registro.resolver(llamada)
        except PideInformacion as pedido:
            anotar(json.dumps({"pregunta": pedido.pregunta}), False)
            raise
        anotar(resultado["content"], resultado.get("is_error", False))
        return resultado
