# Opinómetro: agente de atención de reseñas

Proyecto final de Tópicos y Programación Avanzada. Agrega un agente de inteligencia artificial a Opinómetro, el clasificador de reseñas de hoteles del primer parcial.

**Documentos:** [informe técnico](docs/proyecto-final/informe.md) y [evidencias de las pruebas](evidencias/README.md).

## Proyecto base

Este repositorio es individual e independiente. El modelo y su API provienen del proyecto grupal del primer parcial:

| | |
|---|---|
| Proyecto | Opinómetro (`proyecto_nlp_cascada`) |
| Versión | `entrega-final`, commit `b168e0c` |
| Autores | Keny (datos y NLP), Nicolás (modelo), KAO (API) y Angela (frontend) |
| Código reutilizado | `api/`, `src/`, `data/` y `notebooks/` en `backend/`, y la página web en `frontend/opinometro/` |

El primer commit incorpora ese código. La página web conserva su diseño y suma la sección y la bolita del agente, el botón «Enviar al agente» y el aviso de resultado no concluyente. Todo lo demás es del proyecto final.

## Estructura

| Carpeta | Contenido |
|---|---|
| `backend/` | `api/`, `src/`, `data/` y `notebooks/` del primer parcial; `app/` es lo nuevo |
| `agente/` | Servicio del agente de IA |
| `base_datos/` | Scripts SQL de PostgreSQL |
| `frontend/` | `index.html` y `opinometro/`: la página del primer parcial, ampliada; `agente.html` y `src/`: las pantallas del agente, en React |
| `evidencias/` | Casos de prueba ejecutados, con sus trazas |
| `docs/proyecto-final/` | Documentación del proyecto final |

## Instalación en Windows

Requiere Python 3.12, PostgreSQL 18 y Node.js 24. Desde la raíz del repositorio:

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m nltk.downloader -d backend\.venv\nltk_data stopwords
python -m venv agente\.venv
.\agente\.venv\Scripts\python.exe -m pip install -r agente\requirements.txt
npm ci --prefix frontend
```

### Base de datos

```powershell
psql -h 127.0.0.1 -U postgres -f base_datos/00_crear_bases.sql
Copy-Item backend\.env.example backend\.env
```

Si PowerShell no reconoce `psql`, agrega antes su carpeta: `$env:Path += ';C:\Program Files\PostgreSQL\18\bin'`.

El primer comando pide la clave de `postgres` y luego la que tendrá el usuario nuevo `opinometro`. Después, completa `backend\.env`: en `DB_PASSWORD` va esta última, y los comentarios explican los demás valores.

Por último, crea los usuarios iniciales:

```powershell
.\iniciar.ps1 semilla
```

### Agente

El agente usa Gemini, de Google. Crea una llave gratuita en <https://aistudio.google.com/apikey>, copia el archivo de ejemplo, pégala en `GEMINI_API_KEY` y repite los valores `DB_*` y `JWT_SECRETO` de `backend\.env`:

```powershell
Copy-Item agente\.env.example agente\.env
```

Para comprobarla, desde `agente\`: `.\.venv\Scripts\python.exe -m app.clientes.llm`. Hace dos llamadas.

## Ejecución

Cada comando en su propia terminal:

```powershell
.\iniciar.ps1 backend     # http://127.0.0.1:8000/docs
.\iniciar.ps1 agente      # http://127.0.0.1:8001/docs
.\iniciar.ps1 frontend    # http://127.0.0.1:5173
```

Abre <http://127.0.0.1:5173>. Analizar reseñas no requiere cuenta; para hablar con el agente, pulsa la bolita y entra con el correo y la clave de `backend\.env`: `ADMIN_*` para el administrador o `RECEPCION_*` para el recepcionista.

Si PowerShell bloquea el script: `powershell -ExecutionPolicy Bypass -File .\iniciar.ps1 backend`.

## Pruebas

```powershell
.\iniciar.ps1 tests
```

Usan la base `opinometro_pruebas`, para no alterar los datos de la demostración. No usan internet ni la llave de Gemini.
