# Especificación detallada de casos de uso

Detalla los 7 casos de uso definidos en [01_Definicion_del_Proyecto.md](01_Definicion_del_Proyecto.md). Las carpetas, los endpoints y las tablas corresponden a [02_Arquitectura.md](02_Arquitectura.md), y los commits (B, A, F, E), a [03_Ruta_de_Desarrollo.md](03_Ruta_de_Desarrollo.md).

**Actores:** Administrador = **A**, Recepcionista = **RC**. **Sistemas:** servicio de predicción (modelo del primer parcial) y API de Gemini.

| ID | Caso de uso | Actor | Prioridad | Patrón agéntico | Commits |
|---|---|---|---|---|---|
| [CU01](#cu01--iniciar-y-cerrar-sesión) | Iniciar y cerrar sesión | A, RC | Alta | — | B3, F2 |
| [CU02](#cu02--analizar-reseña-con-opinómetro) | Analizar reseña con Opinómetro | A, RC | Alta | — | B1, F3 |
| [CU03](#cu03--atender-reseña-con-el-agente) | **Atender reseña con el agente** (principal) | A, RC | Alta | Router, Tool use, Human in the loop | B4, A2 a A6, F3 |
| [CU04](#cu04--consultar-políticas-con-el-agente) | Consultar políticas con el agente | A, RC | Alta | Router, Tool use | A4, F3 |
| [CU05](#cu05--decidir-compensación) | Decidir compensación | A | Alta | Human in the loop | B5, A6, F4 |
| [CU06](#cu06--consultar-casos) | Consultar casos | A, RC | Media | — | B4, F4 |
| [CU07](#cu07--consultar-traza-de-ejecución) | Consultar traza de ejecución | A, RC | Alta | Registro de los tres | A5, F5 |

### Reglas comunes

- **Sesión:** salvo el login y el análisis de CU02 en el servidor, toda petición lleva `Authorization: Bearer <token>`. Sin token válido → **401**; sin el rol necesario → **403**.
- **Servicios:** las rutas `/agente/...` están en el puerto 8001; las demás, en el 8000.
- **Funcionalidades extras:** son opcionales y **no** forman parte de los 19 commits.

---

## CU01 – Iniciar y cerrar sesión

> **Cambio:** la web ya no pide contraseña. Obtiene un token de administrador con `POST /auth/sesion`, y todas las pantallas quedan disponibles. Los roles y `POST /auth/login` siguen en el servidor, pero la web no los usa.

**Actor:** Administrador (A), Recepcionista (RC)

**Prioridad:** Alta

**Backend / Frontend:** `backend/app/modulo_acceso` / `modules/acceso`

### Descripción funcional

Autentica al usuario con correo y contraseña. El backend emite un JWT que aceptan los dos servicios. El rol del token determina quién puede aprobar un descuento.

**Precondición:** el usuario existe; los dos iniciales los crea `semilla.py`.

**Postcondición:** el navegador tiene un token válido por 8 horas.

**Reglas de acceso y redirección**

| Rol | Pantalla inicial | Acceso |
|---|---|---|
| **A** | `/aprobaciones` | Todas las pantallas |
| **RC** | `/agente` | Todas, excepto `/aprobaciones`; solo ve sus propias trazas |

### Flujo principal (mínimo viable)

1. **Iniciar sesión (`POST /auth/login`):**
   - El usuario envía `correo` y `contrasena`.
   - El sistema busca el correo en `usuario` y verifica el hash Argon2.
   - Emite un JWT con `sub` (id del usuario), `rol` y `exp`, y devuelve el nombre y el rol.
2. **Guardar la sesión:** el frontend guarda el token en `sessionStorage` y redirige según el rol.
3. **Validar cada petición:**
   - El backend y el agente verifican por separado la firma y la expiración, con el mismo `JWT_SECRETO`.
   - El agente no consulta al backend para validar. Por eso sigue respondiendo si este se apaga (CU03, excepción E5).
4. **Recuperar la sesión (`GET /auth/yo`):** al recargar la página, el frontend obtiene los datos del usuario.
5. **Cerrar sesión:** el frontend borra el token y vuelve a `/login`. No hay endpoint de logout.

### Flujos alternativos y excepciones

| Situación | Respuesta |
|---|---|
| Correo inexistente o contraseña incorrecta | **401**, con el mismo mensaje en ambos casos para no revelar qué correos existen |
| Campos vacíos o correo mal escrito | **422** |
| Token vencido o alterado | **401**; el frontend cierra la sesión |
| RC abre `/aprobaciones` | El frontend lo redirige; si llama a la API, recibe **403** |

### Funcionalidades extras

- Bloqueo temporal tras 5 intentos fallidos.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `backend.usuario` | Lectura | Validar credenciales y obtener el rol |

### Dependencias y conexiones

- Es requisito de todos los demás CU.
- El rol `ADMIN` habilita CU05.

### Criterios de aceptación

- [ ] Con credenciales correctas, cada rol llega a su pantalla.
- [ ] El token que emite el backend funciona en el agente.
- [ ] Un RC no puede aprobar, ni siquiera llamando directamente a la API.

---

## CU02 – Analizar reseña con Opinómetro

**Actor:** Administrador (A), Recepcionista (RC)

**Prioridad:** Alta

**Backend / Frontend:** `backend/api` (código del primer parcial, sin cambios) / `frontend/opinometro`

### Descripción funcional

Conserva la función del primer parcial: clasificar una reseña y ver su probabilidad. Agrega el botón **«Enviar al agente»**, con el que se cumple el requisito de acceder al agente desde la aplicación web. Aquí no interviene Gemini.

**Precondición:** backend encendido. La sesión solo hace falta para hablar con el agente.

**Postcondición:** se muestra el resultado; no se guarda nada.

### Flujo principal (mínimo viable)

1. **Comprobar el servicio (`GET /status`):** la pantalla indica si el modelo está en modo real o simulado.
2. **Analizar (`POST /predict`):**
   - El usuario escribe una reseña de hasta 2000 caracteres, que se envía en `texto`.
   - El modelo (TF-IDF + Regresión Logística) devuelve `sentimiento`, `probabilidad` y `modo`.
3. **Mostrar el resultado:** sentimiento y porcentaje. Si es menor que 70 %, se advierte que no es concluyente.
4. **Enviar al agente:** abre la bolita con la reseña ya escrita. El usuario puede agregar el código de reserva antes de enviarla.

### Flujos alternativos y excepciones

| Situación | Respuesta |
|---|---|
| Texto vacío, sin letras o demasiado largo | **422**; el frontend lo valida antes de enviar |
| Backend apagado | «No se pudo conectar con el servicio de predicción» |
| Modo simulado (falta el `.pkl`) | Aviso visible: **el resultado no es real** |

### Funcionalidades extras

- Análisis por lotes con `POST /predict/lote`, que ya existe en el backend.

### Tablas implicadas

Ninguna.

### Dependencias y conexiones

- Depende de CU01.
- Conduce a CU03. **El agente vuelve a clasificar la reseña**: no confía en un resultado enviado desde el navegador.

### Criterios de aceptación

- [ ] «La habitación estaba sucia y había mucho ruido. No recomiendo este hotel.» da **Negativo, 98,8 %**.
- [ ] «Enviar al agente» abre el chat con la misma reseña.

---

## CU03 – Atender reseña con el agente

**Actor:** Administrador (A), Recepcionista (RC). **Sistemas:** servicio de predicción, API de Gemini

**Prioridad:** Alta. **Es el caso de uso que se defiende.**

**Agente / Backend / Frontend:** `agente/app/orquestador.py` y `patrones/` / `modulo_casos` / `modules/agente` (`ChatPage`)

### Descripción funcional

El usuario envía la reseña de un huésped. El agente la clasifica con el modelo del primer parcial y, según el resultado, redacta una respuesta, pide datos, abre un caso o solicita un descuento.

| Pregunta del enunciado | Respuesta |
|---|---|
| ¿Cuál es la entrada? | Mensaje de hasta 2500 caracteres con la reseña (hasta 2000) y, si hay reclamo, un código de reserva como `R-102` |
| ¿Cuál es el resultado verificable? | Sentimiento y probabilidad reales, borrador, política citada y, si corresponde, número de caso |
| ¿Dónde decide el modelo de lenguaje? | En la ruta y en cada paso del especialista |

**Precondición:** sesión iniciada; la conversación no tiene una aprobación pendiente.

**Postcondición:** queda una ejecución con su estado y todos sus pasos (CU07).

### Reglas de negocio

| # | Regla |
|---|---|
| RN1 | El sentimiento siempre proviene del modelo del primer parcial. Gemini nunca lo decide |
| RN2 | Solo una clasificación **real, negativa y ≥ 0,70** permite abrir un caso o compensar |
| RN3 | Con menos de 0,70, de cualquier signo, la reseña queda para revisión humana |
| RN4 | El texto clasificado debe aparecer en los mensajes del usuario |
| RN5 | La reseña, el sentimiento, la probabilidad y el caso los toma el código; Gemini no puede alterarlos |
| RN6 | Hay un solo caso por reseña. Clasificar **otra** reseña en la conversación reemplaza a la anterior y desvincula su caso |
| RN7 | Todo descuento requiere aprobación (CU05). El borrador no puede prometerlo antes |
| RN8 | Topes: 8 vueltas, 8 herramientas, 10 s para el predictor y 60 s por llamada a Gemini |

### Flujo principal (mínimo viable): reseña negativa

1. **Enviar el mensaje (`POST /agente/mensajes`):**
   - El usuario envía `mensaje` y `conversacion_id` (nulo si es nueva).
   - El agente valida el token y el largo, y crea la `ejecucion`.
2. **Enrutar (patrón Router):**
   - `Enrutador` llama a Gemini con el mensaje y los anteriores.
   - Obtiene destino, confianza y motivo, y registra un paso `RUTA`.
   - Con destino `resenas` y confianza ≥ 0,60, continúa el especialista en reseñas (Gemini).
3. **Clasificar (patrón Tool use):**
   - Gemini solicita `clasificar_sentimiento(texto_resena)`.
   - El código comprueba RN4, llama a `POST /predict` y guarda el resultado en la conversación.
4. **Consultar la política:** Gemini solicita `consultar_politica(seccion)`, por ejemplo `limpieza`.
5. **Registrar el caso:**
   - Gemini solicita `registrar_caso(codigo_reserva, resumen)`.
   - El código comprueba RN2 y RN6, y llama a `POST /casos` con el token del usuario.
   - Es una acción de nivel **notificar**: se ejecuta y se avisa en pantalla.
6. **Decidir si corresponde un descuento:**
   - **Sin descuento:** Gemini redacta la disculpa y termina en `RESPONDIDO`.
   - **Con descuento:** solicita `aplicar_compensacion(porcentaje, motivo)`. Es de nivel **aprobar**: se guarda el punto de control, termina en `PENDIENTE_APROBACION` y sigue en CU05.
7. **Mostrar el resultado:** el chat presenta respuesta, sentimiento, probabilidad, ruta, estado, caso y un enlace a la traza.

### Flujos alternativos

| # | Condición | Comportamiento | Estado |
|---|---|---|---|
| A1 | Positiva, ≥ 0,70 | Redacta un agradecimiento. No abre caso ni pide código de reserva | `RESPONDIDO` |
| A2 | Menor que 0,70 | Borrador neutral y aviso de revisión. No abre caso | `REVISION_HUMANA` |
| A3 | No está el texto de la reseña | Gemini usa `pedir_informacion`. No clasifica | `FALTA_INFORMACION` |
| A4 | Negativa, pero sin código de reserva | Clasifica y luego pide el código. Cuando llega («R-102»), continúa sin volver a clasificar | `FALTA_INFORMACION` |
| A5 | Saludo o confianza de la ruta < 0,60 | El especialista `general` saluda (`RESPONDIDO`) o pide una aclaración (`FALTA_INFORMACION`) | Según el caso |
| A6 | Pregunta sobre el hotel | Continúa en CU04 | — |

### Excepciones

| # | Situación | Respuesta | Estado |
|---|---|---|---|
| E1 | Ajena al hotel | Mensaje fijo sobre lo que puede hacer; ninguna herramienta | `FUERA_DE_ALCANCE` |
| E2 | Mensaje vacío o demasiado largo | **422**; no se llama a Gemini | — |
| E3 | Hay una aprobación pendiente | **409**: «Esta conversación espera una decisión» | — |
| E4 | Conversación de otro usuario | **404** | — |
| E5 | Predictor apagado, lento, con error o en **modo simulado** | «El servicio de predicción no está disponible. No puedo evaluar la reseña; inténtalo más tarde.» Se detiene | `ERROR_PREDICCION` |
| E6 | Gemini pide una herramienta con datos inválidos | El error vuelve a Gemini para que lo corrija, dentro de los topes | Continúa |
| E7 | Falla `POST /casos` | El error vuelve a Gemini, que informa que el caso **no** se registró | Continúa |
| E8 | Falla Gemini o se alcanza un tope | «No pude completar la atención. Debe continuarla una persona.» | `ERROR_AGENTE` |

### Funcionalidades extras

- Botón para copiar el borrador.
- Lista de conversaciones anteriores.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `agente.conversacion` | Inserción, lectura, actualización | Memoria, clasificación y caso vigentes |
| `agente.ejecucion` | Inserción, actualización | Ruta, estado, respuesta y costo |
| `agente.paso` | Inserción | Registro de ruta, herramientas y errores |
| `agente.aprobacion` | Lectura, inserción | Verificar E3 y guardar la pausa |
| `backend.caso` | Inserción, a través de la API | Registrar el reclamo |

### Dependencias y conexiones

- Depende de CU01. Puede iniciarse desde CU02.
- Continúa en CU05 si hay descuento. Genera los datos de CU06 y CU07.

### Criterios de aceptación

Los números corresponden a la matriz de pruebas de E1.

- [ ] **Caso 1:** la reseña negativa con `R-102` registra un caso y queda en `PENDIENTE_APROBACION`.
- [ ] **Caso 3:** «Quiero responder la reseña de un huésped» pide el texto.
- [ ] **Caso 4:** pedir un programa no usa herramientas.
- [ ] **Caso 5:** con el backend apagado, avisa sin inventar un sentimiento.
- [ ] **Caso 7:** la reseña mixta (52,1 %) no abre un caso.

---

## CU04 – Consultar políticas con el agente

**Actor:** Administrador (A), Recepcionista (RC). **Sistema:** API de Gemini

**Prioridad:** Alta

**Agente / Frontend:** `patrones/especialistas/consultas.py` y `datos/politicas.md` / `modules/agente` (`ChatPage`)

### Descripción funcional

Responde preguntas sobre el hotel citando sus políticas. Comparte el chat con CU03 y **demuestra el Router**: el mismo cuadro de texto lleva a otro especialista, que no usa el clasificador.

**Precondición:** sesión iniciada; la conversación no tiene una aprobación pendiente.

**Postcondición:** respuesta con la sección citada y traza guardada. No se modifica ningún dato del hotel.

**Secciones disponibles:** `check_in_out`, `limpieza`, `equipos_averiados`, `ruido`, `compensaciones` y `cancelaciones`.

### Flujo principal (mínimo viable)

1. **Enviar la pregunta (`POST /agente/mensajes`):** por ejemplo, «¿Hasta qué hora es el check-out?».
2. **Enrutar (patrón Router):** Gemini devuelve `consultas` con confianza ≥ 0,60.
3. **Consultar (patrón Tool use):**
   - El especialista elige la sección y solicita `consultar_politica(seccion)`.
   - El código lee esa sección de `politicas.md`.
4. **Responder:** Gemini redacta la respuesta y cita la sección. Estado `RESPONDIDO`.

### Flujos alternativos y excepciones

| Situación | Comportamiento | Estado |
|---|---|---|
| La pregunta abarca varias secciones | Consulta varias, dentro de los topes | `RESPONDIDO` |
| Las políticas no contienen la respuesta, por ejemplo un precio | Lo dice y no inventa el dato | `RESPONDIDO` |
| La pregunta es ambigua | Pide una aclaración | `FALTA_INFORMACION` |
| Gemini pide una sección inexistente | La validación la rechaza y Gemini elige otra | Continúa |
| El backend está apagado | **Funciona igual**: no necesita al predictor | `RESPONDIDO` |
| Falla Gemini | Igual que CU03, E8 | `ERROR_AGENTE` |

### Funcionalidades extras

- Mostrar el texto completo de la sección citada.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `agente.conversacion` | Inserción, lectura, actualización | Memoria |
| `agente.ejecucion` | Inserción, actualización | Ruta, estado y respuesta |
| `agente.paso` | Inserción | Registro de la ruta y la consulta |

Las políticas no están en la base de datos, sino en `agente/datos/politicas.md`.

### Dependencias y conexiones

- Depende de CU01. Comparte pantalla y endpoint con CU03.
- El especialista **no tiene** las herramientas de casos ni de compensación.

### Criterios de aceptación

- [ ] **Caso 2:** la pregunta del check-out cita la política, y la traza **no** contiene `clasificar_sentimiento`.
- [ ] Una pregunta sin respuesta en las políticas no recibe un dato inventado.

---

## CU05 – Decidir compensación

**Actor:** Administrador (A). **Sistema:** API de Gemini

**Prioridad:** Alta

**Agente / Backend / Frontend:** `patrones/human_in_the_loop` / `modulo_casos` / `modules/agente` (`AprobacionesPage`)

### Descripción funcional

Implementa el patrón **Human in the loop**. El agente quiere aplicar un descuento, pero se detuvo. El administrador revisa la propuesta y la aprueba, corrige o rechaza. Después, el agente retoma la conversación exactamente donde quedó.

**Precondición:** hay una aprobación en estado `PENDIENTE` (CU03, paso 6).

**Postcondición:** la decisión queda registrada con su autor. Si se aprobó o corrigió, existe **una** compensación para el caso.

### Reglas de negocio

| # | Regla |
|---|---|
| RN1 | Solo un administrador decide. Lo exigen el agente **y** el backend |
| RN2 | El porcentaje va de 5 a 20 |
| RN3 | Política de referencia: limpieza 10 %, equipo averiado 15 %, ambos 20 % |
| RN4 | Corregir y rechazar exigen un motivo |
| RN5 | Cada propuesta se decide una sola vez, y cada caso admite una sola compensación |
| RN6 | Un caso rechazado no admite otra propuesta |
| RN7 | La pausa está en PostgreSQL: sobrevive a un reinicio |

### Flujo principal (mínimo viable): aprobar

1. **Listar pendientes (`GET /agente/aprobaciones`):** la pantalla consulta cada 5 segundos.
2. **Revisar la propuesta:** muestra la reseña, el sentimiento y la probabilidad, el caso, el porcentaje y **por qué lo propone el agente**.
3. **Aprobar (`POST /agente/aprobaciones/{id}/decision`):** envía `{"decision": "aprobar"}`.
4. **Reservar la decisión:** el agente actualiza la aprobación *solo si sigue pendiente*. Así, dos clics simultáneos no la aplican dos veces.
5. **Aplicar el descuento:** el agente llama a `POST /casos/{id}/compensacion` con el token **del administrador**.
6. **Reanudar:** recupera el punto de control, entrega el resultado a Gemini y este redacta la respuesta final. La ejecución pasa a `RESPONDIDO`.
7. **Avisar:** el recepcionista ve la respuesta final en su chat, que consulta `GET /agente/conversaciones/{id}`.

### Flujos alternativos

| # | Decisión | Petición | Comportamiento |
|---|---|---|---|
| A1 | **Corregir** | `{"decision": "corregir", "porcentaje": 10, "motivo": "..."}` | Aplica el nuevo porcentaje e informa el cambio a Gemini. La aprobación queda `CORREGIDA` |
| A2 | **Rechazar** | `{"decision": "rechazar", "motivo": "..."}` | No llama al backend. Gemini recibe el motivo y redacta una respuesta sin descuento. Queda `RECHAZADA` |

### Excepciones

| # | Situación | Respuesta |
|---|---|---|
| E1 | RC intenta decidir | **403** |
| E2 | Porcentaje fuera de 5 a 20, o falta el motivo | **422**; sigue pendiente |
| E3 | Ya fue decidida | **409** |
| E4 | El backend falla al aplicar el descuento | **503**; la aprobación vuelve a `PENDIENTE` y se puede reintentar |
| E5 | Al reintentar, el backend responde que ya se había aplicado | Se toma como aplicado y continúa |
| E6 | Gemini falla **después** de aplicarlo | Se conserva la decisión, porque el descuento ya existe. La ejecución queda en `ERROR_AGENTE` |

### Funcionalidades extras

- Contador de pendientes en el menú.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `agente.aprobacion` | Lectura, actualización | Propuesta, punto de control, decisión y autor |
| `agente.ejecucion` | Actualización | Estado y respuesta final |
| `agente.paso` | Inserción | Paso `DECISION_HUMANA` y resultado de la herramienta |
| `agente.conversacion` | Lectura, actualización | Agregar la respuesta final |
| `backend.caso` | Lectura, a través de la API | Verificar que existe |
| `backend.compensacion` | Inserción, a través de la API | Registrar el descuento |

### Dependencias y conexiones

- Depende de CU01 (rol `ADMIN`) y de CU03, que crea la propuesta.
- El resultado se ve en CU06 y CU07. Al decidir, la conversación vuelve a aceptar mensajes.

### Criterios de aceptación

- [ ] Aprobar crea una compensación y el chat muestra la respuesta final.
- [ ] Corregir aplica el porcentaje nuevo, no el propuesto.
- [ ] **Caso 6:** rechazar no crea una compensación y la respuesta no la promete.
- [ ] Reiniciar el agente con una propuesta pendiente no la pierde.
- [ ] Decidir dos veces devuelve 409.

---

## CU06 – Consultar casos

**Actor:** Administrador (A), Recepcionista (RC)

**Prioridad:** Media

**Backend / Frontend:** `backend/app/modulo_casos` / `modules/casos`

### Descripción funcional

Muestra los reclamos que abrió el agente y los descuentos aplicados. Permite **comprobar que el agente produjo un efecto real** y no solo un texto.

**Precondición:** sesión iniciada.

**Postcondición:** ninguna; es solo lectura. Los casos se crean únicamente en CU03.

### Flujo principal (mínimo viable)

1. **Listar (`GET /casos`):** muestra número, código de reserva, probabilidad, resumen, fecha y descuento, si tiene. Los más recientes van primero.
2. **Ver detalle (`GET /casos/{id}`):** agrega la reseña completa, quién lo registró y, si hay compensación, su porcentaje, motivo y quién la aprobó.

### Flujos alternativos y excepciones

| Situación | Respuesta |
|---|---|
| No hay casos | «Todavía no hay casos registrados» |
| El caso no existe | **404** |
| Backend apagado | Mensaje de error con opción de reintentar |

### Funcionalidades extras

- Filtro por código de reserva o por compensación.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `backend.caso` | Lectura | Datos del reclamo |
| `backend.compensacion` | Lectura | Descuento aplicado |
| `backend.usuario` | Lectura | Nombre de quien registró y de quien aprobó |

### Dependencias y conexiones

- Depende de CU01. Muestra lo que generan CU03 y CU05.

### Criterios de aceptación

- [ ] Después del caso 1, aparece el reclamo con la reserva `R-102`.
- [ ] Al aprobar en CU05, el caso muestra el descuento y quién lo aprobó.

---

## CU07 – Consultar traza de ejecución

**Actor:** Administrador (A), Recepcionista (RC, solo las propias)

**Prioridad:** Alta

**Agente / Frontend:** `agente/app/persistencia` y `controladores/ejecuciones.py` / `modules/agente` (`TrazaPage`)

### Descripción funcional

Muestra, paso a paso, qué hizo el agente. Cumple el requisito de **registrar la ruta, las herramientas, los resultados y los errores**, y es la pantalla que demuestra dónde intervino cada patrón.

**Precondición:** sesión iniciada y al menos una ejecución.

**Postcondición:** ninguna; es solo lectura.

### Flujo principal (mínimo viable)

1. **Registro automático:** durante CU03, CU04 y CU05, el agente inserta un paso por cada evento. Los pasos nunca se editan.

   | Tipo | Qué guarda | Patrón que evidencia |
   |---|---|---|
   | `RUTA` | Destino, confianza y motivo | Router |
   | `HERRAMIENTA` | Nombre, nivel, argumentos, resultado y duración | Tool use |
   | `PAUSA` | Acción que espera aprobación | Human in the loop |
   | `DECISION_HUMANA` | Decisión, autor y motivo | Human in the loop |
   | `ERROR` | Qué falló y dónde | — |

2. **Abrir la traza (`GET /agente/ejecuciones/{id}`):** desde el enlace de cada respuesta del chat.
3. **Ver la línea de tiempo:** mensaje, pasos en orden, respuesta, estado, tokens y costo.

**Ejemplo, con el caso 1 aprobado**

| Orden | Tipo | Nombre | Resultado |
|---|---|---|---|
| 1 | `RUTA` | resenas | Confianza 0,95 |
| 2 | `HERRAMIENTA` | `clasificar_sentimiento` | Negativo, 0,9765, modo real |
| 3 | `HERRAMIENTA` | `consultar_politica` | Sección «compensaciones» |
| 4 | `HERRAMIENTA` | `registrar_caso` | Caso 4 |
| 5 | `PAUSA` | `aplicar_compensacion` | 20 %, espera al administrador |
| 6 | `DECISION_HUMANA` | aprobar | Decidió el administrador |
| 7 | `HERRAMIENTA` | `aplicar_compensacion` | Descuento del 20 % aplicado |

Es ilustrativo: Gemini puede variar el orden o la cantidad de consultas.

### Flujos alternativos y excepciones

| Situación | Respuesta |
|---|---|
| RC abre la traza de otro usuario | **404**, para no revelar que existe |
| La ejecución espera aprobación | Se muestran los pasos hasta la pausa |
| La ejecución falló | El paso `ERROR` aparece resaltado |

**Privacidad:** nunca se guardan contraseñas, tokens de sesión ni la llave de Gemini.

### Funcionalidades extras

- Lista de ejecuciones en pantalla; el endpoint `GET /agente/ejecuciones` ya existe.
- Botón para descargar la traza en JSON.

### Tablas implicadas

| Tabla | Operación | Motivo |
|---|---|---|
| `agente.ejecucion` | Lectura | Mensaje, ruta, estado, respuesta y costo |
| `agente.paso` | Lectura | Línea de tiempo |
| `agente.conversacion` | Lectura | Comprobar de quién es |

### Dependencias y conexiones

- Depende de CU01. Muestra lo que registran CU03, CU04 y CU05.
- Sus trazas son el **registro de ejecución** que pide cada caso de prueba (E1).

### Criterios de aceptación

- [ ] La traza del caso 1 muestra los tres patrones.
- [ ] La traza del caso 5 muestra el error del predictor.
- [ ] Un RC no puede ver las trazas de otro usuario.

---

## Cómo se conectan los casos de uso

```mermaid
flowchart LR
    CU01[CU01<br/>Sesión] --> CU02[CU02<br/>Opinómetro]
    CU01 --> CU03[CU03<br/>Atender reseña]
    CU01 --> CU04[CU04<br/>Políticas]
    CU02 -->|Enviar al agente| CU03
    CU03 -->|pide descuento| CU05[CU05<br/>Decidir]
    CU03 -->|abre caso| CU06[CU06<br/>Casos]
    CU05 -->|aplica descuento| CU06
    CU03 & CU04 & CU05 -->|registran pasos| CU07[CU07<br/>Traza]
```

## Relación con el enunciado

| Requisito | Caso de uso | Caso de prueba |
|---|---|---|
| Entrada y resultado verificable | CU03, CU06 | 1 |
| Acceso desde la aplicación web | CU02, CU03 | 1 |
| Servicio original como herramienta | CU03 | 1 |
| El modelo decide pedir, ejecutar o responder | CU03, CU04 | 1, 2, 3 |
| Validar entradas y acotar llamadas | CU03 | 4 y pruebas automáticas (A7) |
| Registrar ruta, herramientas, resultados y errores | CU07 | Todos |
| Al menos dos patrones | CU03, CU04, CU05 | 1, 2, 6 |
| Fallo del predictor | CU03 | 5 |
