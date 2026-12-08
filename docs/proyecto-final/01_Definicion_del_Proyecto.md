# Definición del proyecto: agente de atención de reseñas

Este documento define qué se construye y por qué. La estructura del código está en [02_Arquitectura.md](02_Arquitectura.md) y los pasos, en [03_Ruta_de_Desarrollo.md](03_Ruta_de_Desarrollo.md).

## 1. Qué se construye

El primer parcial fue **Opinómetro**, una aplicación que clasifica reseñas de hoteles como positivas o negativas. El proyecto final le agrega un agente que **actúa según esa clasificación**.

> Un recepcionista pega la reseña de un huésped. El agente la clasifica con el modelo del primer parcial, consulta las políticas del hotel y redacta una respuesta. Si la reseña es negativa, abre un caso y puede proponer un descuento. El descuento solo se aplica cuando un administrador lo aprueba.

| Elemento | Definición |
|---|---|
| **Entrada** | Mensaje en español con una reseña (y su código de reserva, si hay un reclamo) o una pregunta sobre políticas del hotel |
| **Resultado verificable** | Sentimiento y probabilidad reales, borrador de respuesta, política citada y, si corresponde, número de caso y estado de la compensación |
| **Modelo reutilizado** | TF-IDF + Regresión Logística, 93,5 % de exactitud en 200 reseñas de prueba |
| **Proyecto base** | Opinómetro (`proyecto_nlp_cascada`), versión `entrega-final`, commit `b168e0c` |
| **Fuera del alcance** | Reservas, pagos, publicar en TripAdvisor o Google, y reseñas de otros rubros |

### Por qué no se implementan los 25 CU de Plaza Center

El enunciado pide **una tarea concreta del mismo dominio del primer parcial**, y la defensa dura dos minutos. Plaza Center queda como hotel de ejemplo para las políticas. Su gestión completa no suma a lo que se evalúa.

## 2. Actores

| Actor | Tipo | Qué hace |
|---|---|---|
| **Recepcionista (RC)** | Principal | Conversa con el agente y consulta los casos |
| **Administrador (A)** | Principal | Hace lo mismo que RC; además, decide las compensaciones y revisa todas las trazas |
| **Servicio de predicción** | Sistema interno | Clasifica la reseña con el modelo del primer parcial |
| **API de Claude** | Sistema externo | Modelo de lenguaje que decide y redacta |

El huésped no es actor: escribió la reseña, pero no usa el sistema.

## 3. Casos de uso

La especificación completa de cada uno está en [04_Casos_de_Uso.md](04_Casos_de_Uso.md).

| ID | Caso de uso | Actor | Prioridad | Carpetas |
|---|---|---|---|---|
| CU01 | Iniciar y cerrar sesión | A, RC | Alta | Backend, Frontend |
| CU02 | Analizar reseña con Opinómetro y enviarla al agente | A, RC | Alta | Backend, Frontend |
| **CU03** | **Atender reseña con el agente** (caso principal) | A, RC | **Alta** | Las tres |
| CU04 | Consultar políticas con el agente | A, RC | Alta | Agente, Frontend |
| CU05 | Decidir compensación | A | Alta | Las tres |
| CU06 | Consultar casos | A, RC | Media | Backend, Frontend |
| CU07 | Consultar traza de ejecución | A, RC (solo las propias) | Alta | Agente, Frontend |

```mermaid
flowchart LR
    RC([Recepcionista])
    A([Administrador])
    subgraph Sistema
        CU01[CU01 Iniciar y cerrar sesión]
        CU02[CU02 Analizar reseña con Opinómetro]
        CU03[CU03 Atender reseña con el agente]
        CU04[CU04 Consultar políticas]
        CU05[CU05 Decidir compensación]
        CU06[CU06 Consultar casos]
        CU07[CU07 Consultar traza]
    end
    RC --- CU01 & CU02 & CU03 & CU04 & CU06 & CU07
    A --- CU01 & CU02 & CU03 & CU04 & CU05 & CU06 & CU07
    CU03 --- P([Servicio de predicción])
    CU03 & CU04 --- C([API de Claude])
```

### CU03: Atender reseña con el agente

**Precondición:** sesión iniciada. **Actor:** RC o A.

1. El actor pega la reseña, o la envía desde Opinómetro (CU02).
2. El enrutador la deriva al especialista de reseñas.
3. El especialista llama a `clasificar_sentimiento`.
4. El camino depende del resultado:

| Resultado del clasificador | Qué hace el agente |
|---|---|
| Positivo, probabilidad ≥ 0,70 | Redacta un agradecimiento |
| Negativo, probabilidad ≥ 0,70 | Consulta la política, registra un caso y redacta una disculpa. Si la política lo permite, propone un descuento (CU05) |
| Menor que 0,70 | No abre casos ni ofrece descuentos. Entrega un borrador neutral y avisa que una persona debe revisarlo |

5. El sistema muestra la respuesta y guarda la traza.

| Excepción | Respuesta |
|---|---|
| Falta la reseña o el código de reserva | Pide el dato y espera |
| Solicitud ajena al hotel | Explica qué puede hacer; no usa herramientas |
| El predictor no responde o está en modo simulado | Informa el fallo. **Nunca inventa un sentimiento** |

### CU05: Decidir compensación

**Precondición:** hay una propuesta pendiente. **Actor:** A.

1. El administrador ve la reseña, la clasificación, el motivo y el porcentaje propuesto.
2. Elige **aprobar**, **corregir** el porcentaje (5 a 20 %) o **rechazar** con un motivo.
3. El agente se reanuda, aplica la decisión y redacta la respuesta final.

**Excepción:** si la propuesta ya fue decidida, el sistema responde 409 y no la aplica dos veces.

## 4. Análisis de los patrones de diseño

La presentación ordena los patrones según **quién decide el camino**: el código, el modelo o una persona. Su consejo central es empezar por lo más simple, porque más autonomía implica más costo y más riesgo.

| # | Patrón | ¿Se usa? | Razón en este proyecto |
|---|---|---|---|
| 1 | **Tool use** | **Sí, como base** | El agente necesita el clasificador, las políticas y el registro de casos |
| 2 | Planning | No | No hay un plan largo que validar |
| 3 | ReAct | No se declara | El especialista también observa y decide, pero no explora: los caminos son pocos y conocidos |
| 4 | Prompt chaining | No | Los pasos cambian según la reseña. Además, es el ejemplo del enunciado |
| 5 | Plan-and-Execute | No | Cada atención es corta; planificar agregaría llamadas |
| 6 | CodeAct | No | No hay análisis de datos y exigiría un entorno aislado |
| 7 | **Router y especialistas** | **Sí, principal** | Llegan entradas muy distintas: reseñas, preguntas y pedidos ajenos |
| 8 | Paralelización | No | Los pasos dependen entre sí: primero clasificar, después actuar |
| 9 | **Human in the loop** | **Sí, principal** | Un descuento cuesta dinero y compromete al hotel |

El enunciado exige dos patrones. La defensa se centra en **Router** y **Human in the loop**; Tool use es la base de ambos.

### Dónde interviene cada uno

```mermaid
flowchart TD
    U[Mensaje del recepcionista] --> R{{"ROUTER<br/>Claude Haiku"}}
    R -->|fuera de alcance| F[Respuesta fija]
    R -->|saludo o confianza baja| Q[Especialista general<br/>saluda o pide aclaración]
    R -->|consulta| EC[Especialista en consultas]
    R -->|reseña| ER[Especialista en reseñas<br/>Claude Sonnet]
    EC -->|TOOL USE| POL[(Políticas)]
    ER -->|TOOL USE| CLF["clasificar_sentimiento<br/>modelo del primer parcial"]
    CLF -->|falla| X[Aviso claro, sin inventar]
    CLF -->|positivo| BOR[Borrador de respuesta]
    CLF -->|probabilidad < 0,70| REV[Borrador + revisión humana]
    CLF -->|negativo| CASO[Consulta política y registra caso]
    CASO -->|sin descuento| BOR
    CASO -->|intenta aplicar descuento| H{{"HUMAN IN THE LOOP<br/>espera al administrador"}}
    H -->|aprueba o corrige| APL[Aplica y redacta respuesta final]
    H -->|rechaza| BOR
```

### Argumentos para la defensa

**¿Por qué un router?** Porque el clasificador responde siempre, aunque no reciba una reseña. Con el modelo real, «¿Cuánto cuesta la habitación doble?» da **Positivo, 55,4 %**. El router evita ese resultado sin sentido.

**¿Por qué Human in the loop?** Porque el modelo se equivoca y un descuento no se deshace fácilmente. La regla está en el código: el agente no puede saltársela aunque el prompt falle.

**¿Por qué el umbral de 0,70?** Porque el clasificador es binario. «La ubicación era excelente, pero la habitación era pequeña…» da **Positivo, 52,1 %**, casi un empate. No alcanza para decidir una acción. El 0,70 es una decisión de diseño, no un valor calibrado.

**¿Qué limitación tiene?** «El hotel es normal, ni bueno ni malo» da **Negativo, 95,1 %**: no existe la clase neutral y una probabilidad alta también puede fallar. Por eso el dinero siempre pasa por una persona.

### Los cinco errores frecuentes y cómo se evitan

| Error según la presentación | Cómo se evita |
|---|---|
| Un agente donde bastaba un prompt | Se usa porque hay herramientas y caminos distintos |
| Herramientas mal descritas | Cada una declara cuándo usarla y valida sus argumentos |
| Bucles sin tope | Máximo 6 vueltas y 6 herramientas por ejecución |
| Confiar sin verificar | El código comprueba umbrales, porcentajes y permisos |
| Pedir permiso para todo | Solo se aprueba el descuento; leer es automático y abrir un caso solo se notifica |

### Verificación con los ejemplos del ingeniero

Comparé el diseño con `patrones-agenticos` (commit `6c2a02f`). La elección de patrones se mantiene, pero varios detalles se apartaban de sus ejemplos:

| Patrón | Qué hace el ejemplo del ingeniero | Qué tenía el diseño | Corrección |
|---|---|---|---|
| **Tool use** (01) | Pausa y resultados operan sobre la acción real | La herramienta `proponer_compensacion` en realidad aplicaba el descuento | Se llama `aplicar_compensacion` y toma el caso de la conversación |
| **Tool use** (01) | Todo `tool_use` recibe su `tool_result` | Cortar el turno al pedir información dejaba uno sin responder, y la API rechaza ese historial | Entre turnos solo se guarda texto; los bloques completos, solo durante una pausa |
| **Router** (07) | Hay un especialista `general` para saludos y aclaraciones | No existía | Se agrega, con Haiku y sin herramientas |
| **Router** (07) | Mide el enrutador con 16 casos etiquetados | No se medía, y la presentación lo señala como error | Se agregan `casos_enrutador.json` y `evaluar_enrutador.py` |
| **Human in the loop** (09) | Tres niveles: automático, notificar y aprobar | Solo dos | `registrar_caso` pasa a *notificar* |
| **Human in the loop** (09) | La persona ve por qué el agente propone la acción | Faltaba ese contexto | Se guarda y se muestra al aprobar |
| **Human in the loop** (09) | El agente no puede esquivar un rechazo | No estaba previsto | Un caso rechazado no admite otra propuesta |

**Diferencias que se mantienen a propósito**, porque los ejemplos son programas de consola y esto es un servicio web:

| Ejemplo | Este proyecto | Motivo |
|---|---|---|
| Un mensaje por ejecución | Conversación con memoria | Pedir información exige recordar lo anterior |
| El agente guarda estado en `self` | Un agente nuevo por solicitud | Dos usuarios a la vez mezclarían sus mensajes y costos |
| Traza en consola y archivos JSON | PostgreSQL | El enunciado pide registro y la web debe mostrarlo |
| Todo error vuelve al modelo como texto | El fallo del predictor detiene la ejecución | Así el modelo no puede inventar un sentimiento |
| `ClienteLLM` sin tiempo límite propio | 60 s por llamada | La web no debe quedar colgada |

## 5. Monorepo

El docente pide **un solo repositorio**. Se usa la carpeta `Proyecto Agente IA/`, como repositorio individual e independiente del proyecto grupal.

| Carpeta | Contiene | Puerto |
|---|---|---|
| `backend/` | Código del primer parcial, acceso y casos | 8000 |
| `agente/` | Agente y sus patrones | 8001 |
| `frontend/` | Interfaz web | 5173 |
| `base_datos/` | Scripts SQL de PostgreSQL | 5432 |
| `docs/`, `evidencias/` | Informe y casos de prueba | — |

- **Autoría:** el primer commit incorpora el código del primer parcial, y el `README.md` identifica su versión y sus autores. El historial posterior es individual.
- **Un repositorio, dos servicios Python:** backend y agente siguen siendo procesos separados. Al apagar el backend, el agente sigue vivo y explica el fallo, que es el quinto escenario obligatorio.
- **`patrones-agenticos/` y `proyecto_nlp_cascada/` quedan afuera:** son material de consulta y origen, cada uno con su propio Git. Lo que se adapte se cita en el código.

## 6. Tecnologías

| Parte | Tecnologías | Por qué |
|---|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, psycopg 3, PyJWT, argon2-cffi, scikit-learn | Es el stack del primer parcial. En Spring Boot, el modelo necesitaría igual un servicio Python |
| **Agente** | Python 3.12, FastAPI, SDK `anthropic`, Pydantic, httpx, SQLAlchemy, psycopg 3, PyJWT | Igual que los ejemplos de clase: sin frameworks, el patrón queda visible |
| **Base de datos** | PostgreSQL 18 | Ya la tienes instalada y la usas en Plaza Center. `JSONB` guarda bien las trazas y las pausas del agente |
| **Modelos** | `claude-sonnet-5-5` (especialistas), `claude-haiku-5-5` (router) | Los mismos de clase; lo simple va al modelo barato |
| **Frontend** | React, TypeScript, Vite, React Router, Tailwind CSS 4, Axios, SWR | Las que ya usas en Plaza Center |
| **Pruebas** | pytest, `TestClient` de FastAPI | El agente se prueba sin internet ni gasto |

**No hacen falta:** Java, Docker, LangChain, base vectorial, Zustand ni Web Push. Las políticas caben en un archivo, por lo que tampoco se necesita RAG.

**Ya instalado en tu equipo:** Python 3.12.10, Node 24, PostgreSQL 18 (en ejecución), Git y GitHub CLI. **Falta:** una llave de la API de Anthropic con saldo. Las nueve demostraciones de clase costaron unos 0,47 USD en total.
