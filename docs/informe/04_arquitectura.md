# 3. Arquitectura de la solución

## 3.1 Diagrama general
> TODO[I4]: insertar el diagrama (draw.io). Plantilla en `docs/arquitectura.md`. Capturar como imagen y colocarla aquí.

## 3.2 Flujo de datos entre componentes
> TODO[I4]: Telegram -> n8n -> Gemini -> Sheets/Calendar -> Power Automate -> correo; y GitHub Actions -> n8n. Explicar quién escribe y quién lee cada hoja (ver `data/contrato_sheets.json`).

## 3.3 Decisiones técnicas y límites de confianza
> TODO[I2]: el modelo propone, el flujo valida y ejecuta (como en TA2); mensajes del cliente = datos no confiables.

## 3.4 Seguridad y manejo de credenciales
> TODO[I4]: GitHub Secrets (N8N_BASE_URL, N8N_API_KEY, GEMINI_API_KEY), escaneo de secretos en el pipeline, `.env` ignorado, datos ficticios.
