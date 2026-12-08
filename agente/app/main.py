"""Punto de entrada del agente (puerto 8001)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import leer, origenes_permitidos

app = FastAPI(title="Opinómetro: agente", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes_permitidos(),
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/salud", tags=["Salud"])
def ver_salud() -> dict[str, str | bool]:
    """Indica que el servicio está en marcha y si ya tiene una llave, sin mostrarla."""
    return {"estado": "ok", "llave_configurada": bool(leer("ANTHROPIC_API_KEY"))}
