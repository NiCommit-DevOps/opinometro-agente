"""Punto de entrada del backend del proyecto final.

Reutiliza sin cambios la aplicación del primer parcial (`api.main`). Los módulos
nuevos se agregan aquí con `app.include_router(...)`.
"""

from api.main import app

__all__ = ["app"]
