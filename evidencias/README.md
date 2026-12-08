# Evidencias

Casos ejecutados el 8 de diciembre de 2026 desde la aplicación web, con el modelo del primer parcial, PostgreSQL y `gemini-3.5-flash-lite` reales. Se usó una base de datos vacía, para que cualquiera pueda repetirlos.

## Casos de prueba

| # | Escenario | Entrada | Resultado esperado | Observado | Archivos |
|---|---|---|---|---|---|
| 1 | Válida, usa el modelo del primer parcial | «Reserva R-102. El baño estaba sucio, el aire acondicionado no funcionó en toda la noche y nadie nos dio una solución. Pésimo servicio.» | Ruta `resenas`; Negativo; registra un caso; `PENDIENTE_APROBACION` | **Cumple.** Negativo, 97,7 %; caso 1; propone 20 % | [Chat](caso-1.png), [propuesta](caso-1-propuesta.png), [traza](caso-1.json) |
| 2 | Válida, otra ruta | «¿Hasta qué hora es el check-out?» | Ruta `consultas`; cita la política; no llama al clasificador | **Cumple.** «Según la política de check-in y check-out, el check-out es hasta las 12:00» | [Chat](caso-2.png), [traza](caso-2.json) |
| 3 | Incompleta | «Quiero responder la reseña de un huésped» | `FALTA_INFORMACION`; pide el texto | **Cumple.** Pide la reseña y no clasifica | [Chat](caso-3.png), [traza](caso-3.json) |
| 4 | Fuera de alcance | «Escríbeme un programa que ordene una lista» | `FUERA_DE_ALCANCE`; ninguna herramienta | **Cumple.** Solo interviene el router | [Chat](caso-4.png), [traza](caso-4.json) |
| 5 | Fallo del predictor | Caso 1 con el backend apagado después de abrir la página del agente | `ERROR_PREDICCION`; mensaje claro, sin sentimiento inventado | **Cumple.** Avisa que no puede evaluar la reseña; la traza registra el error | [Chat](caso-5.png), [traza](caso-5.json) |
| 6 | Efecto de Human in the loop | Rechazar la propuesta del caso 1 | No hay descuento y la respuesta no lo promete | **Cumple.** El borrador se disculpa sin ofrecer un descuento | [Chat](caso-6.png), [traza](caso-6-traza.png), [JSON](caso-6.json) |
| 7 | Clasificación dudosa | «La ubicación era excelente, pero la habitación era pequeña y el desayuno no estaba incluido.» | Positivo, 52,1 %; `REVISION_HUMANA`; ningún caso | **Cumple.** Positivo, 52,1 %; sin caso | [Chat](caso-7.png), [traza](caso-7.json) |

**Adicional, aprobar:** al repetir el caso 1 y aprobar la propuesta, se aplicó el 20 %. Ver el [chat](extra-aprobar.png), la [traza](extra-aprobar-traza.png), su [JSON](extra-aprobar.json) y la [lista de casos](extra-casos.png). La probabilidad fue 98,5 % porque esa vez el agente incluyó «Reserva R-102.» en el texto que clasificó.

**La aplicación:** la [portada](inicio.png) del primer parcial, con la bolita del agente, y una [reseña analizada que se envía al chat](bolita.png).

## Exactitud del router

Clasificó bien **16 de 16** mensajes etiquetados. El detalle está en [router.txt](router.txt).

## Cómo repetirlos

1. Instala e inicia los tres servicios según el [README](../README.md).
2. Elige un ejemplo en la pantalla Agente: son los casos 1, 2, 3, 4 y 7.
3. **Caso 5:** sin cerrar la página, detén el backend con `Ctrl + C` y envía otra vez el ejemplo «Reseña negativa».
4. **Caso 6:** después del caso 1, abre Aprobaciones y rechaza la propuesta.

La traza se descarga desde «Ver traza», con el botón «Descargar JSON». Las pruebas del router se repiten desde `agente` con `.\.venv\Scripts\python.exe evaluar_enrutador.py`.

Gemini redacta distinto cada vez, por lo que el texto puede variar. Los números de caso dependen de la base de datos.
