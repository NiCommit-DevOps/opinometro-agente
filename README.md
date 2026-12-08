# Opinómetro: agente de atención de reseñas

Proyecto final de Tópicos y Programación Avanzada. Agrega un agente de inteligencia artificial a Opinómetro, el clasificador de reseñas de hoteles del primer parcial.

**Estado:** en desarrollo. Por ahora funcionan el backend y el frontend del primer parcial.

## Proyecto base

Este repositorio es individual e independiente. El modelo y su API provienen del proyecto grupal del primer parcial:

| | |
|---|---|
| Proyecto | Opinómetro (`proyecto_nlp_cascada`) |
| Versión | `entrega-final`, commit `b168e0c` |
| Autores | Keny (datos y NLP), Nicolás (modelo), KAO (API) y Angela (frontend) |
| Código reutilizado | `frontend/` y, dentro de `backend/`, las carpetas `api/`, `src/`, `data/` y `notebooks/` |

El primer commit incorpora ese código; todo lo demás es del proyecto final.

## Estructura

| Carpeta | Contenido |
|---|---|
| `backend/` | `api/`, `src/`, `data/` y `notebooks/` del primer parcial; `app/` es lo nuevo |
| `base_datos/` | Scripts SQL de PostgreSQL |
| `frontend/` | Interfaz del primer parcial |
| `docs/proyecto-final/` | Documentación del proyecto final |

## Instalación en Windows

Requiere Python 3.12 y PostgreSQL 18. Desde la raíz del repositorio:

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m nltk.downloader -d backend\.venv\nltk_data stopwords
```

### Base de datos

```powershell
psql -h 127.0.0.1 -U postgres -f base_datos/00_crear_bases.sql
Copy-Item backend\.env.example backend\.env
```

El primer comando pide la clave de `postgres` y luego la que tendrá el usuario nuevo `opinometro`. Después, escribe esta última en `DB_PASSWORD`, dentro de `backend\.env`.

## Ejecución

Cada comando en su propia terminal:

```powershell
.\iniciar.ps1 backend     # http://127.0.0.1:8000/docs
.\iniciar.ps1 frontend    # http://127.0.0.1:5173
```

Si PowerShell bloquea el script: `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 backend`.

## Pruebas

```powershell
.\iniciar.ps1 tests
```

Usan la base `opinometro_pruebas`, para no alterar los datos de la demostración.
