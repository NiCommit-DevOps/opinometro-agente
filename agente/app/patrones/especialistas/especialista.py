"""Patrones Tool use y Especialistas: un agente con su prompt, sus herramientas y su modelo.

Adaptado de `07-router-especialistas/especialista.py` y `09-human-in-the-loop/agente_reembolsos.py`
del repositorio de clase `kenjikv/patrones-agenticos`. Cambios: recibe la conversación completa,
también limita la cantidad de herramientas y, al llegar a un tope, lanza `ErrorAgente`.
"""

import json
import time
from typing import Any

from app.clientes.llm import ClienteLLM, llamadas_de, texto_de
from app.herramientas.registro import PideInformacion, RegistroHerramientas
from app.patrones.human_in_the_loop.politica_aprobacion import Nivel, PoliticaAprobacion
from app.patrones.human_in_the_loop.puerta_humana import PuertaDiferida
from app.patrones.human_in_the_loop.punto_de_control import Llamada, PuntoDeControl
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
        self.politica = PoliticaAprobacion()
        self.puerta = PuertaDiferida()

    def atender(self, conversacion: list[dict]) -> str:
        """Atiende el último mensaje de la conversación."""
        return self._bucle(list(conversacion))

    def reanudar(self, punto: PuntoDeControl, resultado: dict) -> str:
        """Retoma donde se detuvo, con el resultado de la decisión del administrador."""
        self.instrucciones = punto.sistema
        decidida, *resto = punto.llamadas_pendientes
        resultados = [*punto.resultados_listos, _resultado(decidida, json.dumps(resultado, ensure_ascii=False))]
        mensajes = list(punto.mensajes)
        self._ejecutar_turno(mensajes, resto, resultados, razon="")
        return self._bucle(mensajes)

    def _bucle(self, mensajes: list[dict[str, Any]]) -> str:
        """Llama a Claude y ejecuta lo que pide, hasta que responda con texto."""
        herramientas_usadas = 0
        for _ in range(MAX_VUELTAS):
            respuesta = self.cliente.completar(
                mensajes, sistema=self.instrucciones, herramientas=self.registro.a_api(), modelo=self.modelo
            )
            if respuesta.stop_reason not in ("end_turn", "tool_use"):
                raise ErrorAgente(f"Claude no terminó su respuesta ({respuesta.stop_reason}).")

            llamadas = [Llamada.de_bloque(b) for b in llamadas_de(respuesta)]
            if not llamadas:
                texto = texto_de(respuesta)
                if not texto:
                    raise ErrorAgente("Claude devolvió una respuesta vacía.")
                return texto

            # El tope se revisa antes de ejecutar, para no dejar un turno a medias.
            herramientas_usadas += len(llamadas)
            if herramientas_usadas > MAX_HERRAMIENTAS:
                raise ErrorAgente(f"Se alcanzó el tope de {MAX_HERRAMIENTAS} herramientas.")

            mensajes.append({"role": "assistant", "content": respuesta.content})
            llamadas.sort(key=self._prioridad)
            self._ejecutar_turno(mensajes, llamadas, [], razon=texto_de(respuesta))

        raise ErrorAgente(f"Se alcanzó el tope de {MAX_VUELTAS} vueltas.")

    def _prioridad(self, llamada: Llamada) -> int:
        """Primero lo que se ejecuta solo; después, lo que detiene al agente o termina el turno."""
        if llamada.name == "pedir_informacion":
            return 2
        return 1 if self.politica.evaluar(llamada.name) is Nivel.APROBAR else 0

    def _ejecutar_turno(
        self, mensajes: list[dict], llamadas: list[Llamada], resultados: list[dict], razon: str
    ) -> None:
        """Pasa cada herramienta por la política. Todos los resultados vuelven en un solo mensaje."""
        for i, llamada in enumerate(llamadas):
            nivel = self.politica.evaluar(llamada.name)
            if nivel is Nivel.APROBAR:
                # Si la propuesta no es válida, el error vuelve a Claude sin molestar al administrador.
                error = self.registro.verificar(llamada.name, llamada.input)
                if error is None:
                    punto = PuntoDeControl(self.instrucciones, mensajes, resultados, llamadas[i:])
                    self.puerta.pedir(punto, razon)
                self.traza.herramienta(llamada.name, llamada.input, error, True, 0, nivel)
                resultados.append(_resultado(llamada, error, es_error=True))
            else:
                resultados.append(self._ejecutar(llamada, nivel))
        mensajes.append({"role": "user", "content": resultados})

    def _ejecutar(self, llamada: Llamada, nivel: Nivel) -> dict:
        """Ejecuta una herramienta y la anota en la traza."""
        inicio = time.perf_counter()

        def anotar(contenido: str, es_error: bool) -> None:
            duracion_ms = round((time.perf_counter() - inicio) * 1000)
            self.traza.herramienta(llamada.name, llamada.input, contenido, es_error, duracion_ms, nivel)

        try:
            contenido, es_error = self.registro.ejecutar(llamada.name, llamada.input)
        except PideInformacion as pedido:
            anotar(json.dumps({"pregunta": pedido.pregunta}), False)
            raise
        anotar(contenido, es_error)
        return _resultado(llamada, contenido, es_error)


def _resultado(llamada: Llamada, contenido: str, es_error: bool = False) -> dict:
    """Bloque `tool_result` que responde a un `tool_use`."""
    bloque = {"type": "tool_result", "tool_use_id": llamada.id, "content": contenido}
    return {**bloque, "is_error": True} if es_error else bloque
