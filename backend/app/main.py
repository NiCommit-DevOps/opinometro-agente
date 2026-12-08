"""Punto de entrada del backend del proyecto final.

Reutiliza sin cambios la aplicación del primer parcial (`api.main`). Los módulos
nuevos se agregan aquí con `app.include_router(...)`.
"""

import app.config  # noqa: F401  carga backend/.env antes que la API del primer parcial
from api.main import app

__all__ = ["app"]
