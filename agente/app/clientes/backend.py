"""Llamadas al backend por HTTP."""

from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

TIEMPO_LIMITE = 10  # segundos


class ErrorPrediccion(RuntimeError):
    """El servicio de predicción no está disponible: la atención debe detenerse."""


class ResenaInvalida(ValueError):
    """El servicio funciona, pero rechazó el texto."""


class ErrorBackend(RuntimeError):
    """El backend no pudo completar una operación."""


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

    def registrar_caso(self, token: str, datos: dict) -> int:
        """Abre un caso a nombre del dueño del token y devuelve su número."""
        try:
            respuesta = self._http.post("/casos", json=datos, headers={"Authorization": f"Bearer {token}"})
            respuesta.raise_for_status()
            return int(respuesta.json()["id"])
        except httpx.HTTPStatusError as error:
            raise ErrorBackend(f"El caso no se registró (error {error.response.status_code}).") from error
        except httpx.TimeoutException as error:
            raise ErrorBackend("El backend tardó demasiado: no se sabe si el caso se registró. No reintentes.") from error
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise ErrorBackend("El caso no se registró: el backend no está disponible.") from error

    def compensar(self, token: str, caso_id: int, porcentaje: int, motivo: str) -> int:
        """Aplica un descuento y devuelve el porcentaje que quedó registrado."""
        cabecera = {"Authorization": f"Bearer {token}"}
        datos = {"porcentaje": porcentaje, "motivo": motivo}
        try:
            respuesta = self._http.post(f"/casos/{caso_id}/compensacion", json=datos, headers=cabecera)
            if respuesta.status_code == 409:  # un intento anterior sí lo aplicó: se informa lo que quedó
                respuesta = self._http.get(f"/casos/{caso_id}", headers=cabecera)
                respuesta.raise_for_status()
                return int(respuesta.json()["descuento"])
            respuesta.raise_for_status()
            return int(respuesta.json()["porcentaje"])
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ErrorBackend("El backend no confirmó el descuento.") from error
