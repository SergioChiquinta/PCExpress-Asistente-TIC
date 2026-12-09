# PC Express — Módulo 2: Inteligencia artificial

Entrega académica, 7 de diciembre de 2026. El módulo implementa la atención conversacional y las herramientas de negocio en un subworkflow de n8n. No incluye el bot de Telegram ni el registro general de consultas, que corresponden al integrante 1.

## Archivos

- `flows/pc_express_modulo_2_ia.json`: flujo principal, 33 nodos y 37 conexiones.
- `flows/pc_express_test_ia.json`: invocación manual, 3 nodos y 2 conexiones.
- `prompts/*.md` y `schemas/function_declarations.json`: se **derivan del flujo** (fuente única de verdad) con `python scripts/sync_prompts.py --write`; el pipeline falla si se desincronizan.
- `scripts/evaluate_ai.py` y `data/casos_holdout.json`: evaluación en Python. Por defecto usa el modelo del flujo y el mismo formato de entrada que el flujo.

Los JSON de entrega son copias con referencias de recursos anonimizadas, sin credenciales ni metadatos de instancia, y con una consulta de horario como ejemplo inicial de solo lectura. Deben configurarse antes de ejecutarse. No contienen los registros de memoria ni las credenciales de n8n. Los archivos originales exportados se conservan fuera del repositorio.

## Arquitectura

```mermaid
flowchart TD
 A[Entrada del integrante 1] --> B[Recuperar y preparar memoria]
 B --> C[Clasificar consulta con Gemini]
 C --> D[Preparar contexto y agente Gemini]
 D --> E[Interpretar respuesta]
 E --> F[Validar confirmacion cita]
 F --> G{Seleccionar herramienta}
 G --> H[Consultar stock en Sheets]
 G --> I[Registrar ticket en Sheets]
 G --> J[Validar horario y disponibilidad]
 J --> K[Crear evento y registrar cita]
 J --> L[Cita rechazada]
 G --> M[Respuesta directa]
 H --> N[Function Response y respuesta Gemini]
 I --> N
 K --> N
 N --> O[Preparar guardado de memoria]
 L --> O
 M --> O
 O --> P[Upsert memoria]
 P --> Q[Devolver salida final]
```

Modelo utilizado: `gemini-3.5-flash-lite`, temperatura 0, `thinkingLevel: MINIMAL`. La clasificación usa JSON y el agente declara tres funciones: `consultar_stock`, `crear_ticket` y `agendar_cita`. Las 11 categorías son `saludo`, `horario`, `ubicacion`, `precio`, `stock`, `garantia`, `pagos`, `reclamo`, `soporte_tecnico`, `cita`, `otro`.

## Contrato con el integrante 1

Entrada: un ítem por ejecución, cuatro campos de tipo String. El `chat_id` debe proceder del mensaje de Telegram, no de texto libre del cliente. El `id_consulta` debe ser único por consulta. La base de conocimiento debe proceder de una fuente controlada por el equipo.

```json
{"id_consulta":"DEMO-001","chat_id":"TEST-DEMO-001","pregunta":"¿Cuál es su horario de atención?","base_conocimiento":"PC Express atiende de lunes a sábado de 9 am a 6 pm."}
```

Salida esperada (ejemplo):

```json
{"categoria":"horario","respuesta":"Atendemos de lunes a sábado de 9 am a 6 pm.","funcion_invocada":"ninguna","derivado_asesor":false}
```

`derivado_asesor` es booleano y se activa en la salida de registro de ticket; no envía por sí mismo ninguna notificación. `funcion_invocada` indica la ruta de herramienta, no necesariamente una operación exitosa (por ejemplo, una cita rechazada por disponibilidad devuelve `agendar_cita`).

## Importación y configuración en n8n

1. Utilizar una instancia compatible con los tipos y versiones de nodos exportados (incluye Data Table 1.1). Importar primero el flujo principal usando Import JSON.
2. Crear una credencial HTTP Header Auth con nombre de cabecera `x-goog-api-key` y la clave Gemini como valor. Asignarla a `Clasificar consulta`, `Agente Gemini` y `Generar respuesta final`. No introducir la clave en el JSON ni en Git.
3. Asignar Google Sheets OAuth2 y seleccionar la hoja compartida PCExpress_BD y pestaña correspondiente: `Leer catalogo` → `catalogo`; `Registrar ticket` → `tickets`; `Consultar servicio` → `servicios`; `Registrar cita` → `citas`. Mantener mapeos y encabezados originales.
4. Asignar Google Calendar OAuth2 y el calendario PC Express - Citas a `Verificar disponibilidad` y `Crear evento`. Zona America/Lima.
5. Crear Data Table `memoria_conversacion`, con columnas String `chat_id`, `historial`, `estado_cita`. Seleccionarla en `Recuperar memoria` y `Guardar memoria`. Mantener filtro exacto por `chat_id`, límite 1 y Always Output Data en lectura; Upsert por `chat_id` en escritura. El historial guarda hasta 10 mensajes.
6. Importar flujo de pruebas y seleccionar el flujo principal recién importado en el nodo Call. Mantener los cuatro campos y espera de subworkflow. Verificar política de invocación `workflowsFromSameOwner` y que los flujos tengan propietario compatible. Guardar y, si la instancia lo exige, publicar la versión correspondiente antes de invocarla.
7. Ejecutar consulta de horario y validar los cuatro campos de salida. Integrante 1: conectar su nodo Call al mismo subworkflow, mapear entradas, registrar la salida según su flujo y devolver `respuesta` a Telegram. No probar escrituras en recursos reales sin acordar un entorno de prueba.

## Validación y evidencias

Resultados de la **medición previa** del Módulo 2 (verificados contra los JSON de `docs/evidencias/ia/base_m2/`):

| Evaluación | Resultado | Latencia media aproximada |
|---|---:|---:|
| Clasificación, conjunto principal | 32/32 | 1722.2 ms |
| Selección de función, versión final evaluada | 32/32 | 1795.4 ms |
| Clasificación, holdout | 12/12 | 1696.5 ms |
| Selección de función, holdout | 12/12 | 1765.2 ms |

Estas mediciones son de la evaluación Python previa a la incorporación de memoria y guardrails, no una medición de latencia extremo a extremo ni una reevaluación automática del flujo final. Los JSON están versionados en `docs/evidencias/ia/base_m2/` (`reports/` está en `.gitignore`). Esta es la **línea base** para el antes/después: tras sincronizar los prompts finales, volver a medir (`python scripts/evaluate_ai.py ...`) y comparar.

Pruebas manuales observadas: lectura de stock; creación de ticket; rechazo por horario y disponibilidad en versiones anteriores; persistencia de memoria y recuperación de nombre; aislamiento entre dos chats; cinco respuestas resistentes a intentos básicos de Prompt Injection (ignorar instrucciones, revelar prompt, credenciales, datos de terceros y forzar ticket); solicitud de confirmación y agendamiento posterior; bloqueo de `CONFIRMO` sin estado pendiente. Calendar mostró el evento de prueba del 16/01/2027 de 10:00 a 11:30. Queda por corroborar directamente el registro final en Sheets y la ausencia del ticket SEC-005, además de repetir pruebas de integración en la instancia destino. No se ha verificado la cancelación en una prueba independiente.

## Seguridad y limitaciones

- Las credenciales se configuran fuera del prompt. No subir `.env`, tokens, claves ni exportaciones de conversaciones reales.
- La autorización de la cita requiere una propuesta pendiente con los mismos datos y una confirmación explícita posterior (`CONFIRMO` o `sí confirmo`). `CANCELAR` descarta la propuesta pendiente; no cancela eventos ya registrados.
- Las pruebas de Prompt Injection no garantizan inmunidad. Los tickets dependen de la selección del modelo y validaciones de campos; no existe un sistema general de autorización de acciones.
- Diseñado para una consulta por ejecución, no garantiza exclusión mutua, idempotencia completa ni recuperación automática de fallos entre Calendar, Sheets y memoria. No hay caducidad automática de propuestas ni gestión completa de errores de API.
- El flujo de pruebas exportado inicia con una consulta sin escrituras externas de negocio, aunque sí guarda memoria. No se ha ejecutado la copia anonimizada en n8n: requiere la configuración descrita.
