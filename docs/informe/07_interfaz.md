# 6. Interfaz y experiencia de usuario

## 6.1 Conversaciones en Telegram

- **Cita y seguimiento:** En la prueba conversacional para el 9 de diciembre de 2026, el usuario consultó los servicios disponibles (`Diagnostico de PC: S/ 30 (45 min)`), solicitó agendar un diagnóstico e indicó su nombre (`Anthony`), fecha (`9/12/26`) y hora (`6:00 PM`). El bot generó la propuesta de verificación y, tras recibir `CONFIRMO`, rechazó las `18:00` porque el servicio de 45 minutos excedía el cierre de las 18:00 (`Lunes a sábado de 9 am a 6 pm`). Cuando el usuario respondió únicamente «a las 16:00», el asistente conservó en memoria el servicio y la fecha, presentó la nueva propuesta (`09/12/2026` a las `16:00`) y, tras la confirmación explícita (`CONFIRMO`), registró la cita (`CITA-TG-5323621362-31`) en Google Sheets y en Google Calendar.
- **Consulta de soporte:** En la misma sesión, el usuario reportó que su computadora se reiniciaba sola al jugar y solicitó asistencia técnica. El bot clasificó la intención como `soporte_tecnico`, invocó `crear_ticket` y respondió con el código de seguimiento `TKT-TG-5323621362-33`.

## 6.2 Reporte Excel y correo generado

El flujo de Power Automate genera un archivo Excel diario (`Reporte_PCExpress_YYYY-MM-DD.xlsx`, validado con `Reporte_PCExpress_2026-12-07.xlsx`) a partir de los datos que el chatbot registra en Google Sheets. El libro se almacena en la carpeta de reportes de OneDrive y contiene las pestañas `Resumen` (tabla `TResumen` con `fecha`, `total_consultas`, `derivadas_asesor`, `pct_derivadas`, `latencia_promedio_ms`, `tickets_pendientes` y `productos_stock_bajo`), `PorCategoria`, `Tickets` y `StockBajo`, además del Top 5 de preguntas frecuentes.

Una vez completadas las tablas y tras la espera de sincronización (`Delay`), el flujo recupera el contenido del archivo y lo envía automáticamente como adjunto vía Gmail con el asunto «Reporte diario PC Express» al responsable designado.