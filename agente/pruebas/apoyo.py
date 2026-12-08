"""Ayudas comunes: tokens, mensajes y un agente con Claude y el backend simulados."""

import json
import os
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from fastapi.testclient import TestClient
from guion import ClienteGuion, respuesta_herramientas

from app.clientes.backend import ClienteBackend
from app.controladores.mensajes import obtener_backend, obtener_cliente
from app.main import app
from app.patrones.router.enrutador import Ruta

RESENA = "El baño estaba sucio y nadie nos dio una solución."
MENSAJE = f"Reserva R-102. {RESENA}"
CLASIFICAR = respuesta_herramientas(("clasificar_sentimiento", {"texto_resena": RESENA}))
REGISTRAR = respuesta_herramientas(("registrar_caso", {"codigo_reserva": "R-102", "resumen": "Baño sucio."}))


def pedir(pregunta):
    return ("pedir_informacion", {"pregunta": pregunta})


def ruta(destino, confianza=0.95):
    return Ruta(destino=destino, confianza=confianza, motivo="prueba")


def token(usuario_id, rol, horas=8, secreto=None):
    vence = datetime.now(timezone.utc) + timedelta(hours=horas)
    datos = {"sub": str(usuario_id), "rol": rol, "exp": vence}
    return jwt.encode(datos, secreto or os.environ["JWT_SECRETO"], algorithm="HS256")


ROSA = token(2, "RECEPCIONISTA")
OTRO = token(3, "RECEPCIONISTA")
ADMIN = token(1, "ADMIN")


def cabecera(t):
    return {"Authorization": f"Bearer {t}"}


class Agente:
    """Cliente de la API con Claude y el backend simulados."""

    def __init__(self):
        self.http = TestClient(app)
        self.prediccion = {"sentimiento": "Negativo", "probabilidad": 0.9765, "modo": "real"}
        self.claude = None
        self.compensacion = 201  # estado que responde el backend, o None si está apagado
        self.compensaciones = []  # (token, datos) que recibió el backend
        app.dependency_overrides[obtener_backend] = lambda: ClienteBackend(
            "http://backend", httpx.MockTransport(self._backend))

    def _backend(self, peticion):
        if peticion.url.path == "/predict":
            if self.prediccion is None:
                raise httpx.ConnectError("apagado")
            return httpx.Response(200, json=self.prediccion)
        if peticion.url.path == "/casos/4/compensacion":
            if self.compensacion is None:
                raise httpx.ConnectError("apagado")
            datos = json.loads(peticion.content)
            self.compensaciones.append((peticion.headers["Authorization"], datos))
            return httpx.Response(self.compensacion, json=datos)
        if peticion.url.path == "/casos/4":
            return httpx.Response(200, json={"descuento": 10})
        return httpx.Response(201, json={"id": 4})

    def enviar(self, mensaje, *respuestas, conversacion=None, t=ROSA):
        self._preparar_claude(respuestas)
        return self.http.post("/agente/mensajes", headers=cabecera(t),
                              json={"conversacion_id": conversacion, "mensaje": mensaje})

    def decidir(self, cuerpo, *respuestas, t=ADMIN, aprobacion=None):
        """Decide la propuesta indicada o, si no, la primera pendiente."""
        if aprobacion is None:
            aprobacion = self.get("aprobaciones", ADMIN).json()[0]["id"]
        self._preparar_claude(respuestas)
        return self.http.post(f"/agente/aprobaciones/{aprobacion}/decision", headers=cabecera(t), json=cuerpo)

    def _preparar_claude(self, respuestas):
        self.claude = ClienteGuion(*respuestas)
        app.dependency_overrides[obtener_cliente] = lambda: self.claude

    def get(self, ruta_api, t=ROSA):
        return self.http.get(f"/agente/{ruta_api}", headers=cabecera(t))

    def traza(self, respuesta):
        return self.get(f"ejecuciones/{respuesta.json()['ejecucion_id']}").json()
