# 10. Anexos

## Anexo A: Artefactos técnicos versionados en el repositorio

La implementación reproducible, los contratos de datos y las evidencias de evaluación se encuentran organizados en el repositorio `SergioChiquinta/PCExpress-Asistente-TIC`:

- **Flujos de automatización (`flows/`):** Exportaciones JSON saneadas de `PC Express - Chatbot` (Módulo 1) y `PC Express - Modulo 2 IA` (Módulo 2, 33 nodos y 37 conexiones).
- **Prompts sincronizados (`prompts/`):** `prompts/system_prompt.md` y `prompts/classifier_prompt.md`, verificados automáticamente contra los nodos de n8n mediante `scripts/sync_prompts.py`.
- **Declaraciones de herramientas y esquemas (`schemas/`):** Definiciones tipadas de `consultar_stock`, `crear_ticket` y `agendar_cita`, junto con el contrato JSON de entrada/salida entre el chatbot y el subflujo de IA.
- **Conjuntos de evaluación y métricas (`data/`, `metrics/`):** Dataset principal de 32 casos (`data/casos_prueba.json`), conjunto independiente de 12 casos (`data/casos_holdout.json`) y reportes JSON de resultados generados por `scripts/evaluate_ai.py`.
- **Pruebas automatizadas y CI/CD (`tests/`, `.github/workflows/`):** Suite de pruebas estructurales y de contratos ejecutada con `pytest` y workflow `PC Express CI/CD`.

## Anexo B: Evidencias funcionales y operativas documentadas

En la memoria técnica del proyecto se documentan las siguientes evidencias verificadas durante la integración extremo a extremo:

1. **Base de datos `PCExpress_BD` (Google Sheets):** Estructura de las 7 pestañas (`negocio`, `servicios`, `faq`, `catalogo`, `tickets`, `citas`, `log_consultas`), incluyendo el registro de auditoría `TG-5323621362-31` (`diagnostico_pc`, `confirmada`) y `TG-5323621362-33` (`soporte_tecnico`, `crear_ticket`).
2. **Agenda técnica (`PC Express - Citas` en Google Calendar):** Confirmación visual del evento `Diagnostico de PC - Anthony` programado el 9 de diciembre de 2026 de 16:00 a 16:45 (GMT-5).
3. **Ejecución en Telegram y n8n Cloud:** Trazas de ejecución exitosa hasta `Verificar entrega`, validación de horario límite (rechazo de cita a las 18:00 y reprogramación con memoria a las 16:00) y generación de ticket de soporte técnico.
4. **Flujo RPA (`PCExpress_Reporte_Diario`) y entrega por correo:** Historial de ejecuciones exitosas en Power Automate (~1 min 04 s – 1 min 07 s), libro generado `Reporte_PCExpress_2026-12-07.xlsx` con pestañas `Resumen`, `PorCategoria`, `Tickets` y `StockBajo`, y recepción del adjunto vía Gmail.
5. **Validación en GitHub Actions:** Ejecución en verde de los jobs `1 - Validación (JSON, prompts, secretos)` y `2 - Pruebas automáticas (pytest)` sobre los Pull Requests integrados.