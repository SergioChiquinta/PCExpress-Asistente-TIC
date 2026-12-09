# flows/ - Flujos de n8n

| Archivo | Qué es | Dueño | Se despliega |
|---|---|---|---|
| `pc_express_modulo_2_ia.json` | Subflujo de IA (clasificar, agente, ticket, cita, memoria) | Integrante 2 | Sí (primero) |
| `pcexpress_chatbot.json` | Flujo de Telegram: lee Sheets, llama al subflujo, responde, registra `log_consultas` | Integrante 1 | Sí (después) |
| `dev/pc_express_test_ia.json` | Flujo manual de pruebas del Módulo 2 | Integrante 2 | **No** |

## Reglas
- **El repo es público.** Los JSON llevan marcadores `REEMPLAZAR_*` en lugar de ids reales. Tras exportar de n8n: `python scripts/anonymize_flow.py flows/<archivo>.json`.
- `scripts/deploy_n8n.py` rellena los marcadores con tu configuración (`.env` / GitHub Variables), inyecta credenciales y resuelve el id del subflujo. Si falta algo, **no despliega**.
- Un flujo que llama a otro lo referencia por **nombre** (`cachedResultName`); no cambies el nombre del subflujo sin actualizar al que lo llama (el pipeline despliega en el orden correcto automáticamente).
- Cada flujo necesita un disparador (Trigger/Webhook) y nombres de nodo únicos.
- **Prompts y funciones**: lo que corre es lo que está en el flujo. Si cambias el prompt en n8n → exporta → `python scripts/sync_prompts.py --write` → commit.
