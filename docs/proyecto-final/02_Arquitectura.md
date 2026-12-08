# Arquitectura: backend, agente y frontend

Toma como referencia la organización de Plaza Center (módulos por funcionalidad y capas dentro de cada uno), reducida a lo que pide el enunciado.

## 1. Vista general

```mermaid
flowchart LR
    F["Frontend<br/>React · 5173"]
    B["Backend<br/>FastAPI · 8000"]
    G["Agente<br/>FastAPI · 8001"]
    C["API de Gemini"]
    M["Modelo del<br/>primer parcial"]
    subgraph PG["PostgreSQL · base opinometro"]
        DB1[("esquema backend")]
        DB2[("esquema agente")]
    end
    F -->|"login, casos, análisis directo"| B
    F -->|"mensajes, aprobaciones, trazas"| G
    G -->|"clasificar, registrar caso, compensar"| B
    G --> C
    B --> M
    B --> DB1
    G --> DB2
```

| Regla | Motivo |
|---|---|
| El agente no lee el esquema `backend`: usa su API | Cada servicio es dueño de sus datos |
| Solo el agente conoce la llave de Gemini | Nunca llega al navegador |
| El agente reenvía el token del usuario al backend | El agente no tiene más permisos que la persona que lo usa |
| El agente valida el JWT por su cuenta | Sigue respondiendo aunque el backend esté apagado |

### Estructura del monorepo

```text
Proyecto Agente IA/             → Raíz del repositorio
├── backend/                    → Sección 2
├── agente/                     → Sección 3
├── frontend/                   → Sección 4
├── base_datos/                 → Sección 5
│   ├── 00_crear_bases.sql     → Usuario y bases (una sola vez)
│   └── 01_tablas.sql          → Esquemas, tablas y reglas
├── docs/
│   └── proyecto-final/         → Estos documentos e informe.md
├── evidencias/                 → Casos ejecutados y sus trazas
├── iniciar.ps1                 → Inicia backend, agente o frontend
├── .gitignore
└── README.md
```

`backend/` y `agente/` tienen cada uno su `.venv`, su `.env` y su `requirements.txt`. Cada servicio se ejecuta desde su carpeta.

## 2. Backend (`backend/`)

**Estilo:** monolito modular con capas. El código del primer parcial se conserva intacto y lo nuevo va en `app/`.

```text
backend/
├── api/                        → [BASE] API del primer parcial. No se modifica
│   └── main.py                 → /status, /metrics, /ejemplos, /predict, /predict/lote
├── src/                        → [BASE] No mover: ver advertencia
│   ├── nlp/preprocess.py
│   └── models/                 → pipeline_modelo.pkl, metricas.json, train.py
├── data/, notebooks/           → [BASE] Dataset y análisis
│
├── app/                        → [NUEVO]
│   ├── main.py                 → Importa la app base y le agrega los módulos
│   ├── config.py               → Variables de entorno
│   ├── base_datos.py           → Conexión a PostgreSQL y sesión
│   ├── modulo_acceso/          → CU01
│   │   ├── entidad.py          → Usuario
│   │   ├── dto.py              → LoginRequest, LoginResponse, UsuarioResponse
│   │   ├── repositorio.py
│   │   ├── servicio.py         → Verifica la contraseña y emite el JWT
│   │   └── controlador.py      → /auth
│   ├── modulo_casos/           → CU05, CU06
│   │   ├── entidad.py          → Caso, Compensacion
│   │   ├── dto.py              → CasoRequest, CasoResponse, CompensacionRequest
│   │   ├── repositorio.py
│   │   ├── servicio.py         → Reglas: 5 a 20 %, una compensación por caso
│   │   └── controlador.py      → /casos
│   ├── seguridad/dependencias.py → usuario_actual, requiere_rol
│   └── semilla.py              → Crea un administrador y un recepcionista
│
├── pruebas/
├── requirements.txt            → Incluye las versiones de api/requirements.txt
└── .env.example
```

> **Advertencia.** `pipeline_modelo.pkl` guarda una referencia a `src.nlp.preprocess`. La carpeta `src/` puede estar dentro de `backend/`, pero si cambia su ruta interna el modelo no carga. Por eso el backend se inicia siempre desde `backend/`. Tampoco se debe actualizar `scikit-learn==1.9.1`, la versión con la que se entrenó.

### Cómo se agrega lo nuevo sin tocar la base

```python
# app/main.py
from api.main import app                      # aplicación del primer parcial
from app.modulo_acceso.controlador import router as acceso
from app.modulo_casos.controlador import router as casos

app.include_router(acceso)
app.include_router(casos)
```

Se ejecuta con `uvicorn app.main:app --port 8000`.

### Equivalencias con Spring Boot

| Plaza Center | Aquí |
|---|---|
| `@Entity` | Clase SQLAlchemy en `entidad.py` |
| DTO `request/` y `response/` | Modelos Pydantic en `dto.py` |
| `Repository` | `repositorio.py` |
| `ServiceImpl` | `servicio.py` (sin interfaz: hay una sola implementación) |
| `@RestController` | `APIRouter` en `controlador.py` |
| `@PreAuthorize` | `Depends(requiere_rol("ADMIN"))` |
| `Mapper` | No hace falta: Pydantic convierte la entidad |

### Endpoints

| Método y ruta | Rol | CU | Origen |
|---|---|---|---|
| `GET /status`, `GET /metrics`, `GET /ejemplos` | Público | CU02 | Base |
| `POST /predict`, `POST /predict/lote` | Público | CU02, CU03 | Base |
| `POST /auth/sesion`, `POST /auth/login`, `GET /auth/yo` | Público / público / con sesión | CU01 | Nuevo |
| `POST /casos` | A, RC | CU03 | Nuevo |
| `GET /casos`, `GET /casos/{id}` | A, RC | CU06 | Nuevo |
| `POST /casos/{id}/compensacion` | **Solo A** | CU05 | Nuevo |

## 3. Agente (`agente/`)

**Estilo:** un servicio en el que **cada patrón tiene su carpeta**, para señalarla en la defensa.

```text
agente/
├── app/
│   ├── main.py                      → FastAPI y CORS
│   ├── config.py                    → Llave, modelos, URL del backend y topes
│   ├── orquestador.py               → Enrutar → especialista → pausa o respuesta
│   │
│   ├── patrones/
│   │   ├── router/                  → PATRÓN 7
│   │   │   └── enrutador.py         → Ruta y Enrutador (umbral 0,60)
│   │   ├── especialistas/           → PATRONES 7 y 1
│   │   │   ├── especialista.py      → Bucle de Tool use con topes
│   │   │   ├── resenas.py           → todas las herramientas
│   │   │   ├── consultas.py         → solo lectura de políticas
│   │   │   └── general.py           → Sin herramientas
│   │   └── human_in_the_loop/       → PATRÓN 9
│   │       ├── politica_aprobacion.py → Nivel: automático, notificar o aprobar
│   │       ├── puerta_humana.py     → Llamada, Decision y PuertaDiferida
│   │       └── punto_de_control.py  → Guarda y recupera la pausa
│   │
│   ├── herramientas/                → PATRÓN 1
│   │   ├── registro.py              → Valida argumentos, ejecuta y registra
│   │   ├── contexto.py              → Mensajes y clasificación de la conversación
│   │   ├── clasificar_sentimiento.py → Modelo del primer parcial
│   │   ├── consultar_politica.py
│   │   ├── registrar_caso.py
│   │   ├── aplicar_compensacion.py
│   │   └── pedir_informacion.py     → Pide el dato que falta
│   │
│   ├── clientes/
│   │   ├── llm.py                   → ClienteLLM
│   │   └── backend.py               → Llamadas HTTP con tiempo límite
│   ├── traza.py                     → Registro de ruta, herramientas y errores
│   ├── persistencia/                → Entidades y repositorios (PostgreSQL)
│   ├── seguridad/jwt.py
│   └── controladores/               → mensajes.py, aprobaciones.py, ejecuciones.py
│
├── datos/
│   ├── politicas.md                 → Políticas del hotel, por secciones
│   └── casos_enrutador.json         → 16 mensajes con su ruta esperada
├── evaluar_enrutador.py             → Mide la exactitud del router
├── pruebas/                         → Sin internet: ClienteGuion y backend simulado
├── requirements.txt
└── .env.example
```

### Correspondencia con los ejemplos del ingeniero

Se conservan sus nombres de clase para que reconozca los patrones.

| `patrones-agenticos/` | Aquí, en `agente/app/` | Qué cambia |
|---|---|---|
| `comun/cliente.py` · `ClienteLLM` | `clientes/llm.py` | Tiempo límite de 60 s; uno por solicitud |
| `comun/herramientas.py` · `RegistroHerramientas` | `herramientas/registro.py` | Valida con Pydantic; el fallo del predictor detiene la ejecución |
| `comun/traza.py` · `Traza` y `09/auditoria.py` · `Auditoria` | `persistencia/` | Se guardan en la tabla `paso` |
| `07/enrutador.py` · `Ruta`, `Enrutador` | `patrones/router/` | Recibe los últimos mensajes; suma `fuera_de_alcance` |
| `07/especialista.py` · `Especialista` | `patrones/especialistas/` | Agrega memoria y consulta la política antes de actuar |
| `07/mesa_de_ayuda.py` · `MesaDeAyuda` | `orquestador.py` | Maneja estados y errores |
| `07/evaluar_enrutador.py` | `../evaluar_enrutador.py` | Casos del hotel |
| `09/politica_aprobacion.py` · `Nivel`, `PoliticaAprobacion` | `patrones/human_in_the_loop/` | Reglas del hotel; recuerda rechazos en PostgreSQL |
| `09/puerta_humana.py` · `Decision`, `PuertaDiferida` | `patrones/human_in_the_loop/` | La decisión llega desde la web; se valida lo editado |
| `09/punto_de_control.py` · `PuntoDeControl` | `patrones/human_in_the_loop/` | `JSONB` en lugar de un archivo |
| `comun/pruebas.py` · `ClienteGuion` | `../pruebas/` | Sin cambios |

### Herramientas

| Herramienta | Argumentos | Efecto | Nivel |
|---|---|---|---|
| `clasificar_sentimiento` | `texto_resena` (1 a 2000 caracteres) | `POST /predict` | Automático |
| `consultar_politica` | `seccion` (lista cerrada) | Lee `politicas.md` | Automático |
| `registrar_caso` | `codigo_reserva`, `resumen` | `POST /casos` | **Notificar**: se ejecuta y se avisa en pantalla |
| `aplicar_compensacion` | `porcentaje` (5 a 20), `motivo` | `POST /casos/{id}/compensacion` | **Aprobar**: se detiene |
| `pedir_informacion` | `pregunta` | Termina el turno y espera el dato | Automático |

El especialista en consultas solo recibe `consultar_politica` y `pedir_informacion`: no puede abrir casos ni proponer descuentos.

### Reglas que impone el código

El prompt orienta; estas reglas se cumplen aunque el modelo se equivoque.

1. `registrar_caso` y `aplicar_compensacion` fallan si no hubo antes una clasificación **real, negativa y ≥ 0,70** en esa conversación. La reseña, el sentimiento, la probabilidad y el caso los toma el código, no el modelo.
2. `texto_resena` debe aparecer en los mensajes del usuario. El modelo no puede clasificar un texto inventado.
3. Si `/predict` devuelve `"modo": "simulado"`, **se trata como fallo**. Sin el `.pkl`, la API base responde siempre «Positivo, 90 %».
4. Topes: 8 vueltas, 8 herramientas, 10 s para el predictor y 60 s por llamada a Gemini.
5. Una herramienta desconocida por la política siempre requiere aprobación.
6. Si el administrador rechaza una compensación, ese caso no admite otra propuesta.
7. Una conversación con una aprobación pendiente no acepta mensajes nuevos (409).

**Memoria.** Entre turnos se guarda solo el texto de los mensajes, más la clasificación y el caso vigentes. Los bloques completos de Gemini se guardan únicamente en el punto de control.

### Estados de una ejecución

| Estado | Significado |
|---|---|
| `EN_PROCESO` | Todavía no terminó |
| `RESPONDIDO` | Terminó con una respuesta |
| `FALTA_INFORMACION` | Pidió un dato y espera |
| `FUERA_DE_ALCANCE` | No corresponde al agente |
| `REVISION_HUMANA` | Clasificación menor que 0,70 |
| `PENDIENTE_APROBACION` | Espera al administrador |
| `ERROR_PREDICCION` | Falló el servicio de predicción |
| `ERROR_AGENTE` | Falló Gemini o se alcanzó un tope |

### Endpoints

| Método y ruta | Rol | CU |
|---|---|---|
| `GET /salud` | Público | — |
| `POST /agente/mensajes` | A, RC | CU03, CU04 |
| `GET /agente/conversaciones/{id}` | A, RC (propias) | CU03 |
| `GET /agente/ejecuciones`, `GET /agente/ejecuciones/{id}` | A (todas), RC (propias) | CU07 |
| `GET /agente/aprobaciones` | A | CU05 |
| `POST /agente/aprobaciones/{id}/decision` | A | CU05 |

```json
// POST /agente/mensajes
{ "conversacion_id": null, "mensaje": "Reserva R-102. El baño estaba sucio, ..." }

// Respuesta
{
  "conversacion_id": 7,
  "ejecucion_id": 15,
  "estado": "PENDIENTE_APROBACION",
  "ruta": "resenas",
  "respuesta": "Registré el caso 4 y solicité un descuento del 20 %. Espera aprobación.",
  "clasificacion": { "sentimiento": "Negativo", "probabilidad": 0.9765 },
  "caso_id": 4
}
```

### Secuencia del caso principal

```mermaid
sequenceDiagram
    actor RC as Recepcionista
    actor A as Administrador
    participant F as Frontend
    participant G as Agente
    participant C as Gemini
    participant B as Backend
    RC->>F: Pega la reseña
    F->>G: POST /agente/mensajes
    G->>C: Router: ¿qué tipo de mensaje es?
    C-->>G: resenas, confianza 0,95
    G->>C: Especialista con sus herramientas
    C-->>G: pide clasificar_sentimiento
    G->>B: POST /predict
    B-->>G: Negativo, 0,9765
    G->>C: resultado
    C-->>G: pide consultar_politica y registrar_caso
    G->>B: POST /casos
    G->>C: resultados
    C-->>G: pide aplicar_compensacion
    Note over G: La política exige aprobación:<br/>guarda el estado y se detiene
    G-->>F: PENDIENTE_APROBACION
    A->>F: Aprueba
    F->>G: POST /agente/aprobaciones/1/decision
    G->>B: POST /casos/4/compensacion (token del administrador)
    G->>C: resultado de la decisión
    C-->>G: respuesta final
    G-->>F: RESPONDIDO
```

El backend exige el rol ADMIN para compensar. La web usa siempre al administrador (`POST /auth/sesion`), pero aunque el agente fallara, el token de un recepcionista recibiría 403: **la aprobación está protegida en dos servicios**.

## 4. Frontend (`frontend/`)

**Estilo:** SPA por funcionalidad, con las capas de Plaza Center: modelos → servicios → hooks → páginas.

```text
frontend/
├── index.html, vite.config.ts, tsconfig.json
├── .env.example                     → VITE_BACKEND_URL, VITE_AGENTE_URL
└── src/
    ├── main.tsx
    ├── App.tsx                      → Rutas públicas y protegidas
    ├── styles/index.css             → Tailwind y tema
    ├── core/
    │   └── api/
    │       ├── http-client.ts       → Dos clientes Axios: backend y agente, ambos con JWT
    │       └── error-handler.ts     → Errores HTTP a mensajes claros
    ├── modules/
    │   ├── acceso/                  → CU01
    │   │   ├── models/  services/
    │   │   ├── context/AuthContext.tsx
    │   │   └── components/ProtectedRoute.tsx
    │   ├── agente/                  → CU03, CU04, CU05, CU07
    │   │   ├── models/              → mensaje, ejecucion, aprobacion
    │   │   ├── services/            → agente, ejecucion, aprobacion
    │   │   ├── hooks/               → useChat, useEjecuciones, useAprobaciones
    │   │   └── pages/
    │   │       ├── ChatPage/        → BurbujaMensaje, TarjetaClasificacion, EstadoBadge
    │   │       ├── AprobacionesPage/ → PropuestaCard (acción y por qué la propone), DecisionModal
    │   │       └── TrazaPage/       → LineaDeTiempo
    │   └── casos/                   → CU06
    │       ├── models/  services/  hooks/
    │       └── pages/CasosPage/
    └── shared/
        └── components/
            ├── layout/ProtectedLayout.tsx
            └── ui/                  → Button, Card, Badge, Modal, Loader
```

Cada página conserva tu separación en `Pagina.ts` (lógica) y `Pagina.view.tsx` (vista).

Las rutas de React van después de `/agente.html#`; `/` es la página del primer parcial.

| Ruta | Página | Rol |
|---|---|---|
| `/agente` | ChatPage | A, RC |
| `/aprobaciones` | AprobacionesPage | A |
| `/casos` | CasosPage | A, RC |
| `/ejecuciones/:id` | TrazaPage | A, RC |
| `/chat` | ChatEmbebido, dentro de la bolita | A, RC |
| `/` | Opinómetro, sin React | Público |

### Decisiones

- **La página del primer parcial se conserva y se amplía** (`index.html` y `opinometro/`). Las pantallas del agente están en React (`agente.html`) y siguen el mismo diseño. Son dos páginas para que sus estilos no choquen; la bolita muestra el chat en un `iframe`.
- **El agente se abre desde la aplicación del primer parcial**, como pide el enunciado: se analiza una reseña y «Enviar al agente» la deja escrita en la bolita.
- **El borrador se muestra como texto**, nunca como HTML: proviene de un modelo.
- **SWR consulta las aprobaciones cada 5 segundos.** No hacen falta WebSockets ni Push.
- **Axios espera hasta 5 minutos al agente**, porque una ejecución encadena varias llamadas a Gemini.
- **El token se guarda en `sessionStorage`**. Es suficiente para una demostración local; en producción convendría una cookie `HttpOnly`.

## 5. Base de datos (PostgreSQL)

Una sola base, `opinometro`, con un esquema por servicio. Las tablas se crean con `base_datos/01_tablas.sql`.

**Esquema `backend`**

| Tabla | Campos |
|---|---|
| `usuario` | id, nombre, correo (único), clave_hash, rol (`ADMIN`, `RECEPCIONISTA`) |
| `caso` | id, codigo_reserva, resena, sentimiento, probabilidad, resumen, creado_por → usuario, creado_en |
| `compensacion` | id, caso_id → caso (**único**), porcentaje, motivo, aprobado_por → usuario, creado_en |

**Esquema `agente`**

| Tabla | Campos |
|---|---|
| `conversacion` | id, usuario_id, historial `JSONB`, clasificacion `JSONB`, caso_id, creada_en |
| `ejecucion` | id, conversacion_id → conversacion, mensaje, ruta, confianza_ruta, estado, respuesta, tokens_entrada, tokens_salida, costo_usd, creada_en |
| `paso` | id, ejecucion_id → ejecucion, orden, tipo (`RUTA`, `HERRAMIENTA`, `PAUSA`, `DECISION_HUMANA`, `ERROR`), nombre, nivel, entrada `JSONB`, resultado `JSONB`, duracion_ms, creado_en |
| `aprobacion` | id, conversacion_id, ejecucion_id → ejecucion, caso_id, accion `JSONB`, contexto `JSONB`, punto_de_control `JSONB`, estado (`PENDIENTE`, `APROBADA`, `CORREGIDA`, `RECHAZADA`), decidido_por, motivo, decidido_en |

La tabla `paso` cumple el requisito de **registro** del enunciado. `usuario_id` y `caso_id` no son claves foráneas en el esquema `agente`, porque pertenecen al otro servicio.

**Reglas que garantiza PostgreSQL**

| Regla | Cómo |
|---|---|
| Un descuento por caso | `UNIQUE (caso_id)` en `compensacion` |
| Porcentaje entre 5 y 20 | `CHECK (porcentaje BETWEEN 5 AND 20)` |
| Probabilidad entre 0 y 1 | `CHECK (probabilidad BETWEEN 0 AND 1)` |
| Una aprobación pendiente por conversación | `CREATE UNIQUE INDEX ... ON agente.aprobacion (conversacion_id) WHERE estado = 'PENDIENTE'` |

Las fechas usan `TIMESTAMPTZ`. Las pruebas automáticas usan otra base, `opinometro_pruebas`, para no borrar los datos de la demostración.

## 6. Variables de entorno

| Variable | Backend | Agente | Frontend | Ejemplo |
|---|---|---|---|---|
| `JWT_SECRETO` | Sí | Sí, **el mismo** | No | 32 caracteres aleatorios o más |
| `DB_HOST`, `DB_PORT`, `DB_NAME` | Sí | Sí | No | `127.0.0.1`, `5432`, `opinometro` |
| `DB_USERNAME`, `DB_PASSWORD` | Sí | Sí | No | `opinometro` y su clave |
| `ORIGENES_PERMITIDOS` | Sí | Sí | No | `http://127.0.0.1:5173` |
| `GEMINI_API_KEY` | No | Sí | **Nunca** | — |
| `MODELO`, `MODELO_RAPIDO` | No | Sí | No | `gemini-3.5-flash-lite` |
| `BACKEND_URL` | No | Sí | No | `http://127.0.0.1:8000` |
| `VITE_BACKEND_URL`, `VITE_AGENTE_URL` | No | No | Sí | `http://127.0.0.1:8000`, `http://127.0.0.1:8001` |

Los `.env` van en `.gitignore`; solo se sube `.env.example`.
