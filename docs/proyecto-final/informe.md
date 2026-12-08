# Informe técnico: agente de atención de reseñas

| | |
|---|---|
| **Materia** | Tópicos y Programación Avanzada, UAGRM |
| **Autor** | Nicolás |
| **Proyecto base** | Opinómetro, proyecto grupal del primer parcial: versión `entrega-final`, commit `b168e0c` |
| **Instalación y ejecución** | [README](../../README.md) |

## 1. Caso de uso

Opinómetro clasifica reseñas de hoteles como positivas o negativas. El agente **actúa según esa clasificación**: ayuda al personal a responder la reseña y a atender el reclamo.

| | |
|---|---|
| **Entrada** | Una reseña, con su código de reserva si hay un reclamo, o una pregunta sobre las políticas del hotel |
| **Resultado verificable** | Sentimiento y probabilidad, borrador de respuesta y, si corresponde, un caso registrado y un descuento aprobado |
| **Modelo del primer parcial** | TF-IDF y Regresión Logística; 93,5 % de exactitud en 200 reseñas de prueba |
| **Modelo de lenguaje** | `gemini-3.5-flash-lite`, de Google |
| **Fuera del alcance** | Reservas, pagos y temas ajenos al hotel |

El personal del hotel conversa con el agente y decide los descuentos en la pantalla Aprobaciones. Como la demostración es local, la web entra sola como administrador, sin pedir contraseña.

## 2. Flujo del agente

```mermaid
flowchart TD
    U[Mensaje del usuario] --> R

    subgraph P7["Patrón 7 · Router y especialistas"]
        R{{Identificar la intención}}
        R -->|reseña| ER[Especialista en reseñas]
        R -->|pregunta| EC[Especialista en consultas]
        R -->|saludo o duda| EG[Especialista general]
        R -->|tema ajeno| F[Respuesta fija]
    end

    subgraph P1["Patrón 1 · Tool use"]
        CL[Clasificar la reseña<br/>modelo del primer parcial]
        POL[Consultar políticas]
        CASO[Consultar políticas<br/>y registrar un caso]
    end

    subgraph P9["Patrón 9 · Human in the loop"]
        H{{El administrador aprueba,<br/>corrige o rechaza}}
    end

    ER -->|falta un dato| PI[Pide información]
    ER --> CL
    EC --> POL
    CL -->|falla| X[Avisa, sin inventar un resultado]
    CL -->|menos de 70 %| REV[Pide revisión humana]
    CL -->|positiva| RESP[Respuesta]
    CL -->|negativa| CASO
    CASO -->|sin descuento| RESP
    CASO -->|propone un descuento| H
    H --> RESP
    POL --> RESP
    EG --> RESP
```

El sistema tiene tres partes: un **frontend** (la página del primer parcial, con su diseño, más las pantallas del agente en React), un **backend** con el modelo del primer parcial y los casos, y el **agente**, que se comunica con Gemini. Backend y agente son servicios separados: si el primero falla, el agente puede avisarlo. El detalle está en la [arquitectura](02_Arquitectura.md).

## 3. Patrones elegidos

| Patrón | Por qué | Dónde interviene |
|---|---|---|
| **7. Router y especialistas** | Llegan mensajes muy distintos, y el clasificador responde aunque no reciba una reseña: «¿Cuánto cuesta la habitación doble?» le da Positivo, 55,4 % | Al recibir cada mensaje. Código: [enrutador.py](../../agente/app/patrones/router/enrutador.py) y [especialistas](../../agente/app/patrones/especialistas) |
| **1. Tool use** | El modelo de lenguaje no debe adivinar el sentimiento ni las políticas: los consulta | Dentro de cada especialista. Código: [herramientas](../../agente/app/herramientas) |
| **9. Human in the loop** | Un descuento cuesta dinero y el modelo puede equivocarse | Antes de aplicar un descuento. Código: [human_in_the_loop](../../agente/app/patrones/human_in_the_loop) |

Los tres actúan en un mismo caso: el router deriva la reseña, el especialista usa herramientas y una persona decide el descuento. Su estructura se adaptó de los ejemplos de clase (`kenjikv/patrones-agenticos`), citados en cada archivo.

**Otros patrones:** se descartaron Planning y Plan-and-Execute porque cada atención es corta, y Paralelización porque los pasos dependen entre sí. Los demás se analizan en la [definición del proyecto](01_Definicion_del_Proyecto.md#4-análisis-de-los-patrones-de-diseño).

## 4. Decisiones, límites y registro

**Qué decide el modelo de lenguaje:** la ruta de cada mensaje y, en cada paso, si pide información, usa una herramienta o responde.

**Qué impone el código**, aunque el modelo se equivoque:

- Solo una reseña negativa, con 70 % o más, permite abrir un caso o proponer un descuento.
- El texto clasificado debe aparecer en los mensajes del usuario.
- Los descuentos van de 5 a 20 %, uno por caso, y solo los aplica un administrador.
- Hay un máximo de 8 llamadas al modelo y 8 herramientas cada vez que atiende o retoma un mensaje.
- Los mensajes admiten hasta 2500 caracteres.

**Registro:** cada ejecución guarda en PostgreSQL la ruta, las herramientas, los resultados, las decisiones y los errores. Se consulta en la pantalla Traza.

## 5. Pruebas

Se ejecutaron siete casos desde la aplicación web, con los servicios reales. Los cinco primeros son los que pide el enunciado.

| # | Escenario | Entrada | Esperado | Observado | Registro |
|---|---|---|---|---|---|
| 1 | Usa el modelo del primer parcial | «Reserva R-102. El baño estaba sucio, el aire acondicionado no funcionó en toda la noche y nadie nos dio una solución. Pésimo servicio.» | Negativo; registra un caso y espera la aprobación | Cumple: Negativo, 97,7 %; caso 1; propone 20 % | [JSON](../../evidencias/caso-1.json) |
| 2 | Otra ruta | «¿Hasta qué hora es el check-out?» | Cita la política, sin clasificar | Cumple | [JSON](../../evidencias/caso-2.json) |
| 3 | Incompleta | «Quiero responder la reseña de un huésped» | Pide el texto | Cumple | [JSON](../../evidencias/caso-3.json) |
| 4 | Fuera de alcance | «Escríbeme un programa que ordene una lista» | Lo rechaza, sin herramientas | Cumple | [JSON](../../evidencias/caso-4.json) |
| 5 | Fallo del predictor | Caso 1, con el backend apagado | Avisa, sin inventar un sentimiento | Cumple | [JSON](../../evidencias/caso-5.json) |
| 6 | Human in the loop | Rechazar el descuento del caso 1 | La respuesta no lo promete | Cumple | [JSON](../../evidencias/caso-6.json) |
| 7 | Clasificación dudosa | «La ubicación era excelente, pero la habitación era pequeña y el desayuno no estaba incluido.» | Pide revisión y no abre un caso | Cumple: Positivo, 52,1 % | [JSON](../../evidencias/caso-7.json) |

Las capturas y los pasos para repetirlos están en las [evidencias](../../evidencias/README.md).

**Router:** clasificó bien [16 de 16 mensajes etiquetados](../../evidencias/router.txt). Es una muestra pequeña, útil para detectar errores, pero no para estimar su exactitud general.

**Pruebas automáticas:** pasan 255, 104 del backend y 151 del agente. Simulan el modelo de lenguaje, por lo que no usan internet.

## 6. Limitaciones

- **No existe la clase neutral.** «El hotel es normal, ni bueno ni malo» da Negativo, 95,1 %. Por eso ningún descuento se aplica sin una persona.
- **El umbral de 70 % es una decisión de diseño**; no se calibró con datos.
- **El plan gratuito de Gemini es irregular.** En las pruebas, atender un mensaje tardó entre 3 y 51 segundos, y a veces el servicio estuvo saturado. El agente reintenta.
- **Privacidad.** Google puede usar los datos del plan gratuito para mejorar sus productos. Solo se usaron reseñas de ejemplo.

## 7. Uso de asistentes de inteligencia artificial

Durante el desarrollo se usó **Claude Code**, de Anthropic. El asistente participó en el diseño, escribió la mayor parte del código, las pruebas y la documentación, incluido este informe, y ejecutó los casos de prueba.

El autor definió los requisitos y las tecnologías, dirigió el avance por etapas, configuró los servicios y es responsable de la entrega.

Gemini no es un asistente de desarrollo: es el modelo que usa el agente al funcionar.
