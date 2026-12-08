# Ruta de desarrollo por commits

Son **19 commits en 4 etapas, en un solo repositorio**. Cada uno deja algo que funciona y se puede explicar por separado.

| Etapa | Carpeta | Commits | Al terminar se puede mostrar |
|---|---|---|---|
| 1. Backend | `backend/`, `base_datos/` | B1 a B5 | Login, casos y compensaciones en `/docs` |
| 2. Agente | `agente/` | A1 a A7 | El agente completo, desde `/docs` |
| 3. Frontend | `frontend/` | F1 a F5 | La aplicación web |
| 4. Entrega | `docs/`, `evidencias/` | E1 y E2 | Evidencias e informe |

El orden es B → A → F → E, porque cada etapa usa la anterior.

## Antes de empezar

- [ ] Crear una llave gratuita de la API de Gemini, en Google AI Studio.
- [ ] Tener a mano la contraseña del usuario `postgres`.
- [ ] Avisar al grupo que se reutiliza el código del primer parcial.
- [ ] Crear en GitHub **un** repositorio vacío, sin README: `opinometro-agente`.

**Formato de los commits:** `tipo(módulo): descripción`, igual que en el primer parcial. Las rutas de cada commit son relativas a la carpeta de su etapa. Tipos: `feat`, `test`, `docs`, `chore`, `fix`.

---

## Etapa 1: Backend

### B1 · Monorepo a partir del proyecto base

`chore(monorepo): organizar el proyecto base en backend`

**Objetivo:** un repositorio individual con el código base y lugar para el agente.

```powershell
cd "Proyecto Final\Proyecto Agente IA"   # carpeta vacía
git init -b main
Copy-Item -Recurse ..\proyecto_nlp_cascada\* .    # no copia .git, que está oculta
mkdir backend
Move-Item api, src, data, notebooks, descargar_datos.py, requirements.txt backend
```

**Pasos**
1. Crear `backend/app/main.py`, que importa `app` desde `api.main`.
2. Reescribir `backend/requirements.txt` con las versiones de `api/requirements.txt` más `sqlalchemy`, `psycopg[binary]`, `pyjwt` y `argon2-cffi`.
3. Adaptar `iniciar.ps1` a las carpetas nuevas. El frontend original sigue funcionando hasta F1.
4. Agregar `node_modules/` y `dist/` a `.gitignore`.
5. Copiar estos documentos a `docs/proyecto-final/` y anotar el commit base en `README.md`.
6. Hacer el commit.

**Verificación:** desde `backend/`, `python -m pytest api/test_main.py` pasa las 28 pruebas y `GET /status` responde `"modo": "real"`.

**Cómo explicarlo:** «El primer commit trae el código del primer parcial, que el README identifica. Lo demás es mi trabajo».

### B2 · Base de datos PostgreSQL

`feat(bd): crear esquemas y tablas en PostgreSQL`

**Archivos:** `base_datos/00_crear_bases.sql`, `base_datos/01_tablas.sql`, `backend/app/config.py`, `backend/app/base_datos.py`, `backend/.env.example`, `backend/pruebas/`.

```powershell
psql -h 127.0.0.1 -U postgres -f base_datos/00_crear_bases.sql
Copy-Item backend\.env.example backend\.env     # y completar DB_PASSWORD
.\iniciar.ps1 tests
```

**Pasos**
1. Escribir en el SQL los esquemas `backend` y `agente`, con sus tablas y reglas (ver [02_Arquitectura.md](02_Arquitectura.md), sección 5).
2. Conectar SQLAlchemy con `pool_pre_ping=True`, que se recupera si PostgreSQL se reinicia.
3. Hacer que las pruebas usen siempre `opinometro_pruebas`.

**Verificación:** pasan 39 pruebas: las 28 del primer parcial y 11 que comprueban las tablas y sus reglas.

**Cómo explicarlo:** «Cada servicio tiene su esquema, y PostgreSQL impide dos descuentos para un mismo caso».

### B3 · Acceso (CU01)

`feat(acceso): agregar inicio de sesión con JWT y roles`

**Archivos:** `app/modulo_acceso/`, `app/seguridad/`, `app/semilla.py`.

**Pasos**
1. Crear la entidad `Usuario` (esquema `backend`) y las contraseñas con hash Argon2.
2. Emitir un JWT con `sub`, `rol` y `exp` (8 horas).
3. Crear `usuario_actual` y `requiere_rol`.
4. Sembrar dos usuarios con `.\iniciar.ps1 semilla`, que toma sus claves de `.env`.

**Verificación:** login correcto → 200 con token; clave incorrecta → 401; `/auth/yo` sin token → 401.

**Cómo explicarlo:** «Los roles permiten que solo un administrador apruebe».

### B4 · Casos (CU06)

`feat(casos): registrar y consultar casos de reseñas negativas`

**Archivos:** `app/modulo_casos/`.

**Pasos**
1. Crear la entidad `Caso` y sus DTO.
2. Validar el código de reserva (`R-` seguido de números) y la probabilidad (0 a 1).
3. Tomar `creado_por` del token, no del cuerpo.

**Verificación:** crear un caso → 201 y aparece en la lista; código inválido → 422.

**Cómo explicarlo:** «Es el efecto real que produce el agente».

### B5 · Compensaciones y pruebas (CU05)

`feat(casos): aplicar compensaciones solo con rol administrador`

**Archivos:** `app/modulo_casos/`, `pruebas/`.

**Pasos**
1. Crear `Compensacion` y convertir el error de `caso_id` repetido en un 409.
2. Validar el porcentaje entre 5 y 20.
3. Exigir `requiere_rol("ADMIN")`.
4. Escribir pruebas de acceso, casos y compensación.

**Verificación:** recepcionista → 403; administrador → 201; repetir → 409; 50 % → 422. `python -m pytest` pasa, incluidas las pruebas de `api/test_main.py`.

**Cómo explicarlo:** «Aunque el agente falle, el backend no deja compensar sin un administrador».

---

## Etapa 2: Agente

### A1 · Esqueleto

`chore(agente): crear servicio FastAPI con configuración y salud`

**Archivos:** `app/main.py`, `app/config.py`, `app/clientes/llm.py`, `datos/politicas.md`, `requirements.txt`, `.env.example`.

**Pasos**
1. Crear la carpeta `agente/` con su propio `.venv`.
2. Adaptar `ClienteLLM` desde `patrones-agenticos/comun/cliente.py`, **citando la fuente**: usa Gemini, con un límite de 60 s por llamada.
3. Escribir seis políticas breves: check-in y check-out, limpieza, equipos averiados, ruido, compensaciones y cancelaciones. La de compensaciones fija los porcentajes: limpieza 10 %, equipo averiado 15 %, ambos 20 %.

**Verificación:** `GET /salud` → 200 y una prueba manual de `ClienteLLM` recibe respuesta.

**Cómo explicarlo:** «Uso el SDK directo, sin frameworks, como en clase».

### A2 · El modelo del primer parcial como herramienta (Tool use)

`feat(herramientas): exponer el clasificador del primer parcial al agente`

**Archivos:** `app/clientes/backend.py`, `app/herramientas/registro.py`, `clasificar_sentimiento.py`, `consultar_politica.py`.

**Pasos**
1. Llamar a `POST /predict` con 10 s de límite.
2. Lanzar `ErrorPrediccion` si no conecta, tarda, responde con error **o devuelve `modo: simulado`**.
3. Adaptar el `RegistroHerramientas` de clase con dos cambios:
   - validar los argumentos con Pydantic antes de ejecutar;
   - dejar pasar `ErrorPrediccion`. La versión de clase convierte todo error en texto para el modelo, y aquí ese fallo debe detener la ejecución.
4. Comprobar que el texto a clasificar esté en los mensajes del usuario.

**Verificación:** con el backend encendido, la reseña de ejemplo da Negativo; apagado, se produce `ErrorPrediccion`.

**Cómo explicarlo:** «El modelo de lenguaje no adivina el sentimiento: se lo pide a mi clasificador».

### A3 · Especialista en reseñas (Tool use, CU03)

`feat(especialistas): atender reseñas con un bucle de herramientas acotado`

**Archivos:** `app/patrones/especialistas/especialista.py`, `resenas.py`, `app/herramientas/registrar_caso.py`.

**Pasos**
1. Adaptar el bucle de `07/especialista.py`: llamar a Gemini → ejecutar **todas** las herramientas del turno → devolver los resultados en un solo mensaje → repetir.
2. Poner los topes de 8 vueltas y 8 herramientas.
3. Hacer que `registrar_caso` exija una clasificación real, negativa y ≥ 0,70, y use esos datos.
4. Escribir el prompt: rol, pasos, qué hacer si falta la reserva y prohibición de prometer descuentos no aprobados.

**Verificación:** la reseña negativa registra un caso; la positiva no; la mixta tampoco.

**Cómo explicarlo:** «Gemini elige el paso; el código limita qué puede hacer y cuántas veces».

### A4 · Router (Router y especialistas, CU04)

`feat(router): dirigir cada mensaje al especialista según su intención`

**Archivos:** `app/patrones/router/`, `app/patrones/especialistas/` (`consultas.py`, `general.py`), `app/orquestador.py`, `datos/casos_enrutador.json`, `evaluar_enrutador.py`.

**Pasos**
1. Definir `Ruta`: destino (`resenas`, `consultas`, `general`, `fuera_de_alcance`), confianza y motivo.
2. Clasificar con salida estructurada, **incluyendo los últimos mensajes**. Si no, una respuesta como «R-102» parecería ajena.
3. Confianza menor que 0,60 → el especialista `general` pide una aclaración.
4. Fuera de alcance → respuesta fija, sin llamar al especialista.
5. Escribir 16 mensajes con su ruta esperada, algunos difíciles, y medir con `evaluar_enrutador.py`.

**Verificación:** un mensaje de cada tipo llega a su destino; una pregunta no llama al clasificador. Anotar la exactitud obtenida para el informe.

**Cómo explicarlo:** «Sin router, mi clasificador diría que una pregunta de precios es 55 % positiva».

### A5 · API, memoria y traza (CU07)

`feat(traza): exponer el agente por API y registrar cada ejecución`

**Archivos:** `app/persistencia/`, `app/controladores/`, `app/seguridad/jwt.py`.

**Pasos**
1. Crear las entidades de `conversacion`, `ejecucion` y `paso`, cuyas tablas ya existen desde B2. Guardar entre turnos solo el texto, más la clasificación y el caso vigentes.
2. Guardar cada ruta, herramienta, resultado, error y duración. No registrar tokens ni la llave.
3. Crear `POST /agente/mensajes` y las consultas, protegidos con JWT. Declararlos con `def`, no `async def`, porque el cliente de Gemini es síncrono. Crear un `ClienteLLM` y un especialista por solicitud.
4. Determinar el estado en el código: `ErrorPrediccion` → `ERROR_PREDICCION`, clasificación menor que 0,70 → `REVISION_HUMANA`. Para `FALTA_INFORMACION`, agregar la herramienta `pedir_informacion(pregunta)`, que termina el turno.

**Verificación:** enviar un mensaje y leer su traza completa. Un recepcionista no puede ver la de otro.

**Cómo explicarlo:** «Puedo reconstruir qué decidió el agente y por qué».

### A6 · Aprobación humana (Human in the loop, CU05)

`feat(hitl): pausar compensaciones hasta la decisión del administrador`

**Archivos:** `app/patrones/human_in_the_loop/`, `app/herramientas/aplicar_compensacion.py`, `app/controladores/aprobaciones.py`.

**Pasos**
1. Antes de cada herramienta, consultar `PoliticaAprobacion`: automático, notificar o aprobar.
2. Si exige aprobación, guardar en `JSONB` el historial, los resultados listos, las llamadas pendientes y el contexto (reseña, clasificación y por qué lo propone), y responder `PENDIENTE_APROBACION`. Conservar completos los bloques de Gemini, incluido `thinking`; si se recortan, la reanudación falla.
3. Al decidir, marcar la aprobación con una sola actualización condicionada a que siga pendiente. Si no cambió ninguna fila, responder 409.
4. Aprobar o corregir → ejecutar con el token **del administrador**. Rechazar → devolver el motivo al modelo y no admitir otra propuesta para ese caso. En ambos casos, continuar hasta la respuesta final.
5. Si el backend falla al ejecutar, devolver la aprobación a pendiente. Si falla Gemini después, conservar la decisión y terminar en `ERROR_AGENTE`: el descuento ya se aplicó.

**Verificación:** aprobar, corregir y rechazar funcionan; decidir dos veces → 409; reiniciar el agente no pierde la pausa.

**Cómo explicarlo:** «La regla está en el código, no en el prompt, y la pausa sobrevive a un reinicio».

### A7 · Pruebas automáticas

`test(agente): cubrir rutas, límites, fallos y aprobaciones sin internet`

**Archivos:** `pruebas/`.

**Pasos**
1. Usar `ClienteGuion`, ya adaptado de `patrones-agenticos/comun/pruebas.py` en A3.
2. Simular el backend con `httpx.MockTransport`.
3. Probar los siete escenarios de la matriz, los topes, el modo simulado y la doble decisión.

**Verificación:** `python -m pytest` pasa sin internet y sin llave. Las pruebas que guardan datos usan `opinometro_pruebas`.

**Cómo explicarlo:** «Pruebo la lógica sin gastar tokens».

---

## Etapa 3: Frontend

### F1 · Base

`chore(frontend): crear proyecto React con rutas y clientes HTTP`

**Pasos**
1. Desde la raíz: `git rm -r frontend`, borrar la carpeta si quedó y ejecutar `npm create vite@latest frontend -- --template react-ts`. El original queda en el primer commit.
2. Instalar `react-router axios swr tailwindcss @tailwindcss/vite`.
3. Crear `core/api`, `ProtectedLayout` y los componentes `ui`.

**Verificación:** `npm run build` termina sin errores.

**Cómo explicarlo:** «Está organizado por funcionalidad, igual que el backend».

### F2 · Inicio de sesión (CU01)

`feat(acceso): agregar inicio de sesión y rutas por rol`

**Pasos:** crear `AuthContext`, `LoginPage` y `ProtectedRoute`. Ante un 401, cerrar la sesión.

**Verificación:** un recepcionista no ve ni abre `/aprobaciones`.

**Cómo explicarlo:** «La interfaz oculta, pero quien protege es el servidor».

### F3 · Opinómetro y chat con el agente (CU02, CU03 y CU04)

`feat(agente): conectar Opinómetro con el chat del agente`

**Pasos**
1. Crear `ChatPage` y `useChat`, que conserva `conversacion_id`.
2. Mostrar sentimiento, probabilidad, ruta, estado y caso.
3. Bloquear el envío mientras responde, para no duplicar la solicitud.
4. Crear `AnalisisPage` con `POST /predict` y un botón «Enviar al agente», que abre el chat con la reseña escrita.
5. Agregar botones con mensajes de ejemplo: ahorran tiempo en la defensa.

**Verificación:** los casos 1 a 5 de la matriz se ejecutan desde la pantalla.

**Cómo explicarlo:** «Desde la aplicación del primer parcial envío la reseña al agente».

### F4 · Aprobaciones y casos (CU05 y CU06)

`feat(aprobaciones): decidir compensaciones y consultar casos`

**Pasos:** crear `AprobacionesPage` (aprobar, corregir, rechazar) y `CasosPage`. El chat muestra la respuesta final cuando se resuelve.

**Verificación:** con dos navegadores, la propuesta del recepcionista le aparece al administrador en unos 5 segundos.

**Cómo explicarlo:** «Este es Human in the loop visto por el usuario».

### F5 · Traza (CU07)

`feat(traza): mostrar el recorrido del agente`

**Pasos:** crear `TrazaPage` como línea de tiempo y enlazarla desde cada respuesta del chat.

**Verificación:** la traza muestra ruta → herramientas → decisión humana.

**Cómo explicarlo:** «Esta pantalla demuestra dónde intervino cada patrón».

> **Si falta tiempo,** recorta `CasosPage`. No recortes el análisis, la traza, las aprobaciones ni las pruebas.

---

## Etapa 4: Entrega

### E1 · Evidencias

`test(evidencias): documentar los casos reproducibles con sus trazas`

**Pasos:** ejecutar la matriz con los servicios reales. Guardar en `evidencias/` la traza JSON y una captura de cada caso, y completar la columna «Observado».

| # | Escenario del enunciado | Entrada | Resultado esperado | Observado |
|---|---|---|---|---|
| 1 | Válida, usa el modelo del primer parcial | «Reserva R-102. El baño estaba sucio, el aire acondicionado no funcionó en toda la noche y nadie nos dio una solución. Pésimo servicio.» | Ruta `resenas`; **Negativo**; registra un caso; `PENDIENTE_APROBACION` | Cumple: Negativo, 97,7 %; caso 1; propone 20 % |
| 2 | Válida, otra ruta | «¿Hasta qué hora es el check-out?» | Ruta `consultas`; cita la política; **no** llama al clasificador | Cumple: cita la política; sin clasificador |
| 3 | Incompleta | «Quiero responder la reseña de un huésped» | `FALTA_INFORMACION`; pide el texto | Cumple: pide la reseña |
| 4 | Fuera de alcance | «Escríbeme un programa que ordene una lista» | `FUERA_DE_ALCANCE`; ninguna herramienta | Cumple: solo interviene el router |
| 5 | Fallo del predictor | Caso 1 con el backend apagado **después** de iniciar sesión; PostgreSQL sigue encendido | `ERROR_PREDICCION`; mensaje claro, sin sentimiento inventado | Cumple: avisa y registra el error |
| 6 | Efecto de Human in the loop | Rechazar la propuesta del caso 1 | No hay descuento y la respuesta final no lo promete | Cumple: sin descuento ni promesa |
| 7 | Clasificación dudosa | «La ubicación era excelente, pero la habitación era pequeña y el desayuno no estaba incluido.» | **Positivo, 52,1 %**; `REVISION_HUMANA`; ningún caso | Cumple: 52,1 %; sin caso |

Los casos 1 a 5 son obligatorios. Los resultados completos están en [evidencias](../../evidencias/README.md). La reseña del caso 1, sin el código de reserva, dio **Negativo, 97,7 %** con el modelo real.

### E2 · Informe y cierre

`docs(entrega): agregar informe técnico e instrucciones de ejecución`

**Pasos**
1. Escribir `docs/proyecto-final/informe.md`: caso de uso, diagrama de flujo, justificación de patrones, exactitud del router, matriz y **declaración de uso de asistentes de IA**.
2. Completar `README.md`: versión base `b168e0c`, instalación (incluida la base de datos), configuración y ejecución.
3. Clonar el repositorio en una carpeta nueva y seguir el README al pie de la letra.
4. Etiquetar: `git tag v1.0-final` y `git push origin main --tags`.

> **Cuidado con las cifras.** El `informe_tecnico.md` del primer parcial dice que el modelo final es SVC con 90,5 %. No coincide con el código: es **Regresión Logística con 93,5 %**, según `backend/src/models/metricas.json`.

**Verificación:** otra persona puede levantar el sistema solo con el README.

---

## Cumplimiento del enunciado

| Requisito | Commit |
|---|---|
| Caso de uso con entrada y resultado verificable | A3, E2 |
| Acceso al agente desde la aplicación web | F3 |
| Servicio original como herramienta | A2 |
| El modelo decide pedir, ejecutar o responder | A3, A4 |
| Validación y topes | A2, A3 |
| Registro de ruta, herramientas, resultados y errores | A5, F5 |
| Al menos dos patrones | A2–A3 (Tool use), A4 (Router), A6 (Human in the loop) |
| Cinco casos reproducibles | A7, E1 |
| Repositorio individual, versión base y autoría | B1, E2 |
| Informe y declaración de IA | E2 |

## Guion de la defensa (dos minutos, con preguntas)

**Preparación:** PostgreSQL y los tres servicios encendidos, un navegador como recepcionista y otro como administrador. **Envía el caso 1 antes de entrar y déjalo pendiente**, porque Gemini puede tardar casi un minuto. Ten abiertas las capturas de `evidencias/` por si falla internet.

| Tiempo | Qué mostrar | Qué decir |
|---|---|---|
| 0:00–0:15 | Chat | «Mi agente atiende reseñas de hotel usando el clasificador del primer parcial» |
| 0:15–0:40 | El caso 1, ya enviado | «El **Router** lo dirige al especialista, que por **Tool use** llama a mi clasificador: negativo» |
| 0:40–0:55 | Aprobar como administrador, sin esperar la respuesta | «Propone un descuento, pero **Human in the loop** lo detiene hasta que alguien decida» |
| 0:55–1:15 | Traza, desde el chat del recepcionista | «Aquí quedan la ruta, las herramientas y la decisión» |
| 1:15–2:00 | — | Preguntas |

**Preguntas probables**

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué no usar solo Gemini para el sentimiento? | El enunciado exige el modelo propio, y su exactitud está medida: 93,5 % |
| ¿Dónde decide el modelo de lenguaje? | En la ruta y en cada paso del especialista: preguntar, usar una herramienta o responder |
| ¿Qué pasa si falla el predictor? | Se detiene y avisa; nunca inventa un sentimiento |
| ¿Puede el agente saltarse la aprobación? | No: la frena el código del agente y, además, el backend exige rol administrador |
| ¿Tu especialista no es ReAct? | Se parece: observa y decide. No lo declaro porque no explora; los caminos son pocos y el código los limita |
| ¿Qué tomaste de los ejemplos de clase? | La estructura de los patrones 01, 07 y 09. Agregué memoria, web, PostgreSQL y mi clasificador |
| ¿Cómo sabes que el router funciona? | Lo medí con 16 casos etiquetados |
