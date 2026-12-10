# 8. Conclusiones y recomendaciones

## 8.1 Conclusiones

- Se logró diseñar, implementar e integrar satisfactoriamente el asistente de soporte técnico automatizado para PC Express articulando Telegram, n8n Cloud, Google Gemini (`gemini-3.5-flash-lite`), Google Sheets, Google Calendar, Microsoft Power Automate y GitHub Actions en un ecosistema funcional y trazable.
- La arquitectura desacoplada entre el flujo orquestador del chatbot y el subflujo de inteligencia artificial, combinada con la separación entre razonamiento del modelo y validación determinística en n8n, permitió alcanzar 44/44 aciertos (100 %) en clasificación de intenciones y selección de herramientas, además de bloquear reservas fuera de horario o sin confirmación explícita (`CONFIRMO`) y resistir los 5 escenarios evaluados de *prompt injection*.
- La centralización de datos en `PCExpress_BD` y su explotación automatizada mediante Power Automate redujo drásticamente el esfuerzo operativo de reportería diaria (88,14 % de ahorro promedio de tiempo), transformando un procedimiento manual repetitivo en un envío automático de reportes estructurados en Excel por correo electrónico.
- La incorporación de un pipeline CI/CD en GitHub Actions con validación de esquemas JSON, verificación de sincronización de prompts, auditoría de secretos y pruebas automatizadas con `pytest` aportó rigor de ingeniería de software a un desarrollo basado en herramientas *low-code*/nube, previniendo regresiones durante la integración entre los integrantes del equipo.

## 8.2 Recomendaciones

- **Incorporar control de concurrencia e idempotencia completa:** En un despliegue productivo con múltiples clientes simultáneos, se recomienda implementar mecanismos de bloqueo por `chat_id` (por ejemplo, mediante Redis o colas de mensajes) y verificación atómica antes de confirmar bloques en Google Calendar para evitar condiciones de carrera.
- **Completar el ciclo de vida de citas y tickets:** Ampliar las herramientas del módulo de IA para permitir que el cliente consulte el estado de su ticket o reprograme/cancele citas ya confirmadas en Google Calendar, manteniendo la misma exigencia de validación previa.
- **Automatizar notificaciones proactivas de derivación:** Integrar un canal de alerta inmediata (correo o grupo interno de Telegram para técnicos) cuando `derivado_asesor = TRUE` o cuando se cree un ticket de prioridad alta, reduciendo el tiempo de primera respuesta humana.
- **Ampliar la batería de pruebas E2E automatizadas:** Extender los casos de `pytest` y `scripts/evaluate_ai.py` para incluir pruebas conversacionales multi-turno con memoria y pruebas adversariales automatizadas dentro del pipeline de GitHub Actions.