# flows/ - Flujos de n8n

- `pcexpress_chatbot.json` es solo un **flujo base** (Telegram → Preparar datos → responder). El Integrante 1 lo reemplaza por el flujo real.
- Exportar: n8n → menú `…` del flujo → **Download**. Guardar el `.json` aquí.
- El pipeline despliega **todos** los `*.json` de esta carpeta (los crea o actualiza por nombre).
- Las credenciales exportadas solo llevan `id` y `name`, nunca el token. Si ves un token en el JSON, no lo subas.
- Cada flujo debe tener un nodo disparador (Trigger/Webhook) y nombres de nodo únicos.
- `REEMPLAZAR` en `credentials.id` del flujo base es un marcador: se sustituye al exportar el flujo real.
