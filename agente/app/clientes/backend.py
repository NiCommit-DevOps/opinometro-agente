"""Llamadas al backend por HTTP."""

from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

TIEMPO_LIMITE = 10  # segundos


class ErrorPrediccion(RuntimeError):
    """El servicio de predicción no está disponible: la atención debe detenerse."""


class ResenaInvalida(ValueError):
    """El servicio funciona, pero rechazó el texto."""


class Prediccion(BaseModel):
    """Lo que el agente usa de la respuesta de /predict."""

    sentimiento: Literal["Positivo", "Negativo"]
    probabilidad: float = Field(ge=0, le=1)
    # Sin el .pkl, la API responde "simulado" y siempre «Positivo, 90 %»: se trata como un fallo.
    modo: Literal["real"]


class ClienteBackend:
    """`transporte` permite simular la red en las pruebas."""

    def __init__(self, url: str, transporte: httpx.BaseTransport | None = None) -> None:
        # trust_env=False: es un servicio local, no debe pasar por un proxy.
        self._http = httpx.Client(base_url=url, timeout=TIEMPO_LIMITE, transport=transporte, trust_env=False)

    def predecir(self, texto: str) -> Prediccion:
        """Clasifica una reseña con el modelo del primer parcial."""
        try:
            respuesta = self._http.post("/predict", json={"texto": texto})
            if respuesta.status_code == 422:
                raise ResenaInvalida("El clasificador rechazó el texto: debe ser una reseña escrita con palabras.")
            respuesta.raise_for_status()
            return Prediccion.model_validate_json(respuesta.content)
        except httpx.HTTPError as error:
            raise ErrorPrediccion(f"Falló /predict ({type(error).__name__}).") from error
        except ValidationError as error:
            raise ErrorPrediccion("/predict no devolvió una predicción real.") from error
