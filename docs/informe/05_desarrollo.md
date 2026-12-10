# 4. Desarrollo de componentes

## 4.1 Módulo 1: Chatbot con base de conocimiento (n8n)

| Etapa | Implementación |
| :--- | :--- |
| **Recibir y preparar la consulta** | El disparador de Telegram recibe mensajes privados. n8n conserva el `chat_id`, normaliza el texto y construye `id_consulta` a partir del chat y del identificador del mensaje. |
| **Leer información vigente** | Google Sheets devuelve filas de `negocio`, `servicios` y `faq`. El flujo las convierte en `base_conocimiento`. El Módulo 2 consulta `catalogo` al atender preguntas de stock o precio de productos. |
| **Consultar la IA y recuperar el contexto** | Se envían `id_consulta`, `chat_id`, `pregunta` y `base_conocimiento`. El subflujo utiliza el `chat_id` para recuperar el historial y devuelve `categoria`, `respuesta`, `funcion_invocada` y `derivado_asesor`. |
| **Enviar y registrar** | n8n valida la salida, envía la respuesta al chat de origen y escribe la fila en `log_consultas`. Usa `id_consulta` para insertar o actualizar ese registro. |
| **Manejar excepciones** | Un mensaje sin texto recibe una indicación para escribir la pregunta. Las fallas de lectura o de IA generan un aviso genérico. Si falla el envío, el flujo registra el intento y señala el error en la ejecución. |

La hoja `log_consultas` contiene `id_consulta`, `fecha_hora`, `chat_id`, `texto_usuario`, `categoria`, `respuesta_resumen`, `derivado_asesor`, `funcion_invocada` y `latencia_ms`. El campo de latencia mide desde que n8n procesa el mensaje hasta que termina el intento de envío. El registro alimenta el reporte de Power Automate.

## 4.2 Módulo 2: IA: prompts, clasificación de tickets y function calling

El Módulo 2 se implementó como un subflujo de n8n independiente del chatbot, con 33 nodos y 37 conexiones en la versión de entrega. Recibe del Módulo 1 los campos `id_consulta`, `chat_id`, `pregunta` y `base_conocimiento`, y devuelve `categoria`, `respuesta`, `funcion_invocada` y `derivado_asesor`. El identificador del chat debe provenir de Telegram y no del texto libre del cliente. La estructura permite integrar ambos módulos mediante una interfaz de datos definida.

**Flujo de procesamiento de la IA:**
1. **Recuperación de contexto:** El nodo `Recuperar memoria` consulta la Data Table `memoria_conversacion` por `chat_id`. El nodo `Preparar memoria` incorpora el historial (hasta diez mensajes) y el estado de una posible cita pendiente.
2. **Clasificación:** `Clasificar consulta` realiza una solicitud a Gemini y obtiene un objeto JSON con una de las once categorías: `saludo`, `horario`, `ubicacion`, `precio`, `stock`, `garantia`, `pagos`, `reclamo`, `soporte_tecnico`, `cita` u `otro`. Se considera el mensaje actual y, cuando resulta necesario, el contexto conversacional.
3. **Interpretación y enrutamiento:** `Preparar contexto IA` y `Configurar agente` organizan las instrucciones, la base de conocimiento y las declaraciones de funciones. `Agente Gemini` produce una respuesta directa o una solicitud de herramienta; `Interpretar respuesta` y `Seleccionar herramienta` dirigen la ejecución hacia la rama correspondiente.
4. **Ejecución controlada:** n8n valida los parámetros y ejecuta la operación en Google Sheets o Calendar según la herramienta. `Preparar Function Response` y `Generar respuesta final` permiten informar al cliente a partir del resultado real. La rama de respuesta directa no ejecuta una herramienta de negocio.
5. **Persistencia y salida:** `Guardar memoria` actualiza el registro del chat mediante `upsert`, y `Devolver salida final` entrega al chatbot los cuatro campos establecidos en el contrato.

**Prompt definitivo y clasificación:** El prompt de sistema define el rol del asistente de PC Express, sus fuentes de información, la prohibición de inventar datos, la gestión de memoria y las condiciones de ejecución de cada herramienta. El clasificador utiliza una lista cerrada de categorías y exige una única respuesta JSON con el campo `categoria`. Los archivos `prompts/system_prompt.md` y `prompts/classifier_prompt.md` contienen la versión definitiva; ambos se generan desde el flujo mediante `scripts/sync_prompts.py` para evitar diferencias entre documentación e implementación.

**Funciones implementadas:**
- **`consultar_stock`:** Recibe `termino_busqueda` y, opcionalmente, `categoria`. Lee la pestaña `catalogo` de Google Sheets, filtra los productos y devuelve información de precio y disponibilidad. Es una herramienta de solo lectura.
- **`crear_ticket`:** Recibe `categoria`, `prioridad`, `resumen` y `chat_id`, además del identificador de consulta de origen cuando corresponde. Registra la incidencia en la pestaña `tickets` y permite el seguimiento humano. La prioridad se determina según la gravedad del mensaje; el resumen debe ser fiel a la solicitud.
- **`agendar_cita`:** Recibe `servicio`, `inicio_iso` y `nombre_cliente`, además de `chat_id`. Comprueba la existencia del servicio, su duración, el horario de atención y la disponibilidad de Google Calendar. Antes de crear el evento, el nodo `Validar confirmacion cita` verifica que exista una propuesta pendiente y que el usuario confirme explícitamente los mismos datos. Cuando la operación resulta exitosa, se registra la cita en Sheets; ante un conflicto o un horario inválido, se rechaza la solicitud sin confirmar la reserva.

La cancelación de una propuesta pendiente no equivale a cancelar un evento ya creado. Asimismo, `funcion_invocada` identifica la ruta seleccionada, no garantiza que la operación haya concluido exitosamente. La derivación a un asesor es un indicador de salida y no envía por sí misma una notificación.

**Evidencias técnicas:** El flujo exportado del Módulo 2, las declaraciones JSON de las funciones y la documentación técnica del módulo contienen la implementación reproducible, el contrato de entrada y salida y las instrucciones de configuración. Las credenciales y los identificadores reales de instancia se excluyeron de la entrega versionada.

## 4.3 Módulo 3: RPA de reportes diarios (Power Automate)

El módulo de RPA procesa los datos que el chatbot registra en Google Sheets. Para cada fecha de reporte, Power Automate lee las tablas de consultas, tickets y catálogo, filtra los registros correspondientes y calcula los indicadores definidos para el proyecto.

El reporte se genera a partir de una plantilla de Excel en OneDrive. Incluye el resumen diario, el conteo por categoría, los tickets pendientes, los productos con stock bajo y el Top 5 de preguntas frecuentes. El archivo se envía por correo electrónico al finalizar la ejecución.

## 4.4 Módulo 4: Pipeline CI/CD (GitHub Actions)

El cuarto módulo automatiza la verificación continua y el control de calidad del repositorio `PCExpress-Asistente-TIC` mediante un flujo de trabajo definido en `.github/workflows/` bajo el nombre `PC Express CI/CD`.

El pipeline está estructurado en cuatro jobs secuenciales y condicionales:
1. **Validación (JSON, prompts, secretos):** Se ejecuta en cada `push` y `Pull Request`. Verifica que los archivos exportados de n8n (`flows/*.json`) tengan sintaxis JSON válida, comprueba mediante `scripts/sync_prompts.py` que los archivos documentales (`prompts/system_prompt.md` y `prompts/classifier_prompt.md`) coincidan exactamente con los prompts embebidos en el flujo de IA, y escanea el repositorio para descartar la presencia accidental de claves de API o secretos en texto plano.
2. **Pruebas automáticas (`pytest`):** Se ejecuta tras superar la validación inicial. Corre la suite de pruebas automatizadas en Python (`pytest`), verificando la estructura de los nodos críticos, la existencia de las tres declaraciones de funciones (`consultar_stock`, `crear_ticket`, `agendar_cita`), la validez de los datasets de evaluación (`data/casos_prueba.json` y `data/casos_holdout.json`) y la integridad del contrato de datos entre el Módulo 1 y el Módulo 2.
3. **IA - Métricas de precisión y latencia:** Ejecuta `scripts/evaluate_ai.py` contra la API de Gemini para medir exactitud de clasificación, selección de herramientas y latencia promedio. En ejecuciones rutinarias de Pull Request de otros módulos este job puede omitirse (`skipped`) para preservar la cuota de API y evitar latencia innecesaria cuando no se modificó la lógica de IA.
4. **Despliegue de flujos en n8n (API):** Condicionado a la aprobación de los jobs anteriores, a la rama objetivo (`main`) y a la disponibilidad de los secretos de conexión con n8n, sincroniza los flujos validados con la instancia de destino.

## 4.5 Integración entre módulos

La integración extremo a extremo de los cuatro módulos se consolidó mediante interfaces desacopladas y pruebas conjuntas sobre una misma base de datos compartida (`PCExpress_BD`):

- **Integración Módulo 1 ↔ Módulo 2 (n8n Chatbot – Subflujo IA):** Se formalizó mediante el nodo `Execute Sub-workflow` en `PC Express - Chatbot` (entregado en el PR #2). El flujo principal entrega exactamente cuatro parámetros (`id_consulta`, `chat_id`, `pregunta`, `base_conocimiento`) y espera de forma síncrona la respuesta estructurada del subflujo (`categoria`, `respuesta`, `funcion_invocada`, `derivado_asesor`). Durante la integración se eliminó cualquier acoplamiento rígido con nombres internos de nodos de plantillas previas para asegurar compatibilidad tras futuros cambios.