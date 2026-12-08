"""Configuración del backend, leída de backend/.env o del entorno."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def obligatoria(nombre: str) -> str:
    """Devuelve una variable de entorno o explica cómo definirla."""
    valor = os.getenv(nombre, "").strip()
    if not valor:
        raise RuntimeError(f"Falta {nombre}. Copia backend/.env.example como backend/.env y complétalo.")
    return valor


def url_base_datos() -> URL:
    """Arma la conexión a PostgreSQL. URL.create admite claves con símbolos como @ o /."""
    return URL.create(
        "postgresql+psycopg",
        username=obligatoria("DB_USERNAME"),
        password=obligatoria("DB_PASSWORD"),
        host=obligatoria("DB_HOST"),
        port=int(obligatoria("DB_PORT")),
        database=obligatoria("DB_NAME"),
    )


def jwt_secreto() -> str:
    """Clave que firma los tokens. El agente usa la misma para validarlos."""
    secreto = obligatoria("JWT_SECRETO")
    if len(secreto) < 32:
        raise RuntimeError("JWT_SECRETO debe tener al menos 32 caracteres.")
    return secreto
