# prompts/ - Prompt engineering

- `system_prompt.md`: prompt de sistema del asistente. Mantener las secciones (IDENTIDAD, OBJETIVOS, REGLAS, HERRAMIENTAS, SEGURIDAD, TONO, FORMATO). `{{BASE_CONOCIMIENTO}}` es donde el flujo inyecta los datos de Sheets.
- `classifier_prompt.md`: clasifica cada consulta en una categoría de `schemas/categorias.json` y responde JSON.
- Los tests (`tests/test_prompts.py`) exigen secciones, reglas anti-invención, derivación a asesor y defensa contra prompt injection.
- Registrar cada versión y su precisión medida en `docs/informe/05_desarrollo.md` (4.2).
