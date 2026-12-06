# Contrato de datos (Google Sheets)

Fuente de verdad: [`data/contrato_sheets.json`](../data/contrato_sheets.json). Ejemplos: `data/ejemplos/*.csv`.
Los tests comprueban que los CSV de ejemplo respetan columnas y valores permitidos.

| Hoja | Quién escribe | Quién lee | Columnas |
|---|---|---|---|
| `catalogo` | Manual | n8n, Power Automate | id_producto, categoria, nombre, precio_pen, stock, stock_minimo, actualizado |
| `servicios` | Manual | n8n | id_servicio, nombre, precio_pen, duracion_min, incluye |
| `faq` | Manual | n8n | id_faq, tema, pregunta, respuesta |
| `negocio` | Manual | n8n | clave, valor |
| `log_consultas` | **n8n** | **Power Automate** | id_consulta, fecha_hora, chat_id, texto_usuario, categoria, respuesta_resumen, derivado_asesor, funcion_invocada, latencia_ms |
| `tickets` | **n8n** (`crear_ticket`) | Power Automate | id_ticket, fecha_hora, chat_id, categoria, prioridad, resumen, estado, id_consulta_origen |
| `citas` | **n8n** (`agendar_cita`) | Power Automate | id_cita, fecha_hora_registro, chat_id, nombre_cliente, servicio, inicio, fin, id_evento_calendar, estado |

## Convenciones
- Fechas y horas: ISO 8601 con zona `America/Lima` (ej. `2026-12-07T09:15:32-05:00`).
- `derivado_asesor`: `TRUE` / `FALSE`.
- `funcion_invocada`: `ninguna`, `crear_ticket`, `agendar_cita`, `consultar_stock`.
- `categoria` (log): una de `schemas/categorias.json`.
- `tickets.estado`: `abierto`, `en_proceso`, `cerrado`. `citas.estado`: `confirmada`, `cancelada`.
