"""Configuración del agente, leída de agente/.env o del entorno."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# Con menos, la reseña queda para revisión humana.
UMBRAL_CLASIFICACION = 0.70


def leer(nombre: str, por_defecto: str = "") -> str:
    """Devuelve una variable de entorno; si falta o está vacía, el valor por defecto."""
    return os.getenv(nombre, "").strip() or por_defecto


def obligatoria(nombre: str) -> str:
    valor = leer(nombre)
    if not valor:
        raise RuntimeError(f"Falta {nombre}. Copia agente/.env.example como agente/.env y complétalo.")
    return valor


def url_base_datos() -> URL:
    """Conexión a PostgreSQL. URL.create admite claves con símbolos como @ o /."""
    return URL.create(
        "postgresql+psycopg",
        username=obligatoria("DB_USERNAME"),
        password=obligatoria("DB_PASSWORD"),
        host=obligatoria("DB_HOST"),
        port=int(obligatoria("DB_PORT")),
        database=obligatoria("DB_NAME"),
    )


def jwt_secreto() -> str:
    """La misma clave con la que el backend firma los tokens."""
    secreto = obligatoria("JWT_SECRETO")
    if len(secreto) < 32:
        raise RuntimeError("JWT_SECRETO debe tener al menos 32 caracteres.")
    return secreto


@dataclass(frozen=True)
class Config:
    """Valores que necesita el agente para hablar con Gemini."""

    api_key: str
    modelo: str
    modelo_rapido: str
    esfuerzo: str = "medium"
    tiempo_limite: float = 60  # segundos por intento


def cargar_config() -> Config:
    api_key = leer("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta GEMINI_API_KEY. Copia agente/.env.example como agente/.env y pega tu llave.")
    return Config(
        api_key=api_key,
        modelo=leer("MODELO", "gemini-3.5-flash-lite"),
        modelo_rapido=leer("MODELO_RAPIDO", "gemini-3.5-flash-lite"),
    )


def backend_url() -> str:
    return leer("BACKEND_URL", "http://127.0.0.1:8000")


def origenes_permitidos() -> list[str]:
    texto = leer("ORIGENES_PERMITIDOS", "http://127.0.0.1:5173,http://localhost:5173")
    return [origen.strip() for origen in texto.split(",") if origen.strip()]
