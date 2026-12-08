"""Punto de entrada del backend del proyecto final.

Reutiliza sin cambios la aplicación del primer parcial (`api.main`) y le agrega
los módulos nuevos.
"""

import app.config  # noqa: F401  carga backend/.env antes que la API del primer parcial
from api.main import app as aplicacion
from app.modulo_acceso.controlador import router as acceso
from app.modulo_casos.controlador import router as casos

aplicacion.include_router(acceso)
aplicacion.include_router(casos)

app = aplicacion
