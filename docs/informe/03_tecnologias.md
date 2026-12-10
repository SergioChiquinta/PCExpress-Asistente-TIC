# 2. Tecnologías seleccionadas y justificación

## 2.1 Tabla de ejes temáticos de la rúbrica vs. tecnología usada

| Eje temático del curso | Tecnología / herramienta seleccionada | Rol dentro de la solución PC Express | Justificación técnica |
| :--- | :--- | :--- | :--- |
| **Chatbots y atención automatizada** | Telegram Bot API + n8n Cloud (`PC Express - Chatbot`) | Canal de mensajería con el cliente y orquestador principal de recepción, validación de entrada, consulta a base de conocimiento y registro de logs. | Permite interacción inmediata en lenguaje natural sin instalar aplicaciones adicionales y desacopla la mensajería de la lógica de IA mediante subflujos. |
| **Inteligencia artificial generativa y prompt engineering** | Google Gemini API (`gemini-3.5-flash-lite`) (`PC Express - Modulo 2 IA`) | Clasificación de intenciones en 11 categorías, gestión de memoria conversacional y generación de respuestas fundamentadas mediante *function calling*. | Ofrece baja latencia con razonamiento `MINIMAL` y `temperature: 0`, salida estructurada en JSON y declaración tipada de herramientas sin acceso directo a datos externos. |
| **Automatización robótica de procesos (RPA)** | Microsoft Power Automate (Cloud) + Excel Online / OneDrive + Gmail | Extracción diaria de registros, cálculo de indicadores operativos (KPI), llenado de plantilla Excel y envío automático por correo electrónico. | Elimina la consolidación manual repetitiva de métricas diarias y estandariza la entrega ejecutiva mediante plantillas limpias y control de errores. |
| **Persistencia ligera y servicios en la nube** | Google Sheets (`PCExpress_BD`) + Google Calendar (`PC Express - Citas`) | Repositorio estructurado de 7 pestañas (conocimiento, catálogo, tickets, citas y logs) y agenda técnica en tiempo real (GMT-5). | Facilita la actualización de precios, stock y políticas por personal no técnico sin modificar el código de los flujos, manteniendo trazabilidad mediante IDs únicos. |
| **Control de versiones, calidad e integración continua (CI/CD)** | GitHub + GitHub Actions + Python (`pytest`) | Repositorio colaborativo (`PCExpress-Asistente-TIC`), validación de esquemas/prompts/secretos, pruebas automatizadas y despliegue controlado hacia n8n. | Evita regresiones al integrar módulos desarrollados en paralelo, protege credenciales mediante Secrets y asegura contratos de datos entre flujos. |

## 2.2 n8n + Telegram (chatbot y orquestación)

Telegram es el canal donde el usuario envía la consulta y recibe la respuesta. n8n Cloud coordina la recepción del mensaje, la lectura de Google Sheets, la llamada al subflujo de IA (Módulo 2), el envío de la respuesta y el registro de la consulta. El nodo `Execute Sub-workflow` espera la salida del módulo de IA antes de continuar.

Separar la recepción de mensajes del procesamiento con IA permitió que ambos integrantes trabajaran con un contrato común. Las credenciales se configuraron en n8n y el flujo exportado se entregó al equipo mediante el PR #2.

## 2.3 IA generativa y prompt engineering (Gemini)

Se seleccionó la API de Google Gemini como motor de inteligencia artificial generativa. El modelo utilizado en la implementación y las evaluaciones versionadas es `gemini-3.5-flash-lite`, configurado con temperatura `0` y nivel de razonamiento `MINIMAL`. Esta configuración prioriza la consistencia de las clasificaciones y una menor latencia en tareas de atención estructurada. Su API permite enviar instrucciones de sistema, solicitar respuestas JSON y declarar funciones con parámetros tipados, lo que facilita su integración con n8n mediante solicitudes HTTP.

El *prompt engineering* se aplicó mediante dos instrucciones diferenciadas: un prompt de clasificación, que transforma la consulta en una categoría predefinida mediante un objeto JSON, y un prompt de sistema, que establece la identidad del asistente, objetivos, fuentes autorizadas, reglas de respuesta, memoria conversacional, herramientas, seguridad y tono. Se incorporaron ejemplos de uso de herramientas (*few-shot*) para distinguir consultas de garantía, reclamos explícitos y fallas técnicas que requieren seguimiento.

La respuesta se fundamenta exclusivamente en la base de conocimiento proporcionada y los resultados de las herramientas. El modelo no debe inventar precios, stock, políticas ni confirmar compras o pagos. El mensaje del cliente, el historial y el estado de la cita se consideran datos no confiables, separados de las instrucciones del sistema. Cuando falta información, se solicita aclaración o se deriva la atención a un asesor.

La técnica de *function calling* permite que Gemini proponga una función y sus argumentos en lugar de acceder directamente a servicios externos. n8n interpreta la solicitud, aplica las validaciones correspondientes, ejecuta la operación autorizada en Google Sheets o Google Calendar y devuelve el resultado al modelo para construir la respuesta final. Esta separación entre razonamiento y ejecución facilita la trazabilidad y limita el alcance de las acciones.

Fuentes técnicas del proyecto: `prompts/classifier_prompt.md` y `prompts/system_prompt.md`.

## 2.4 Automatización del reporte diario

Se implementó un flujo recurrente en Microsoft Power Automate que lee de Google Sheets las tablas de consultas, tickets y catálogo conectadas al chatbot. El flujo filtra los registros según `FechaReporte` y calcula el total de consultas, la cantidad de consultas por categoría, las derivaciones a asesor y su porcentaje, la latencia promedio, los tickets pendientes, los productos con stock bajo y las cinco preguntas más frecuentes.

Luego, Power Automate crea una copia de la plantilla de Excel almacenada en OneDrive, escribe los resultados en sus tablas (`TResumen`, `TCategorias`, `Tsaludo`, `TUbicacion`, `TPrecio`, `TStock`, `TGarantia`, `TPagos`, `TCita`, `TOtro`), espera a que el archivo esté listo y lo envía como adjunto por Gmail. De esta manera, los datos del reporte provienen de los registros del chatbot y OneDrive se utiliza para la plantilla y el archivo de salida.

## 2.5 GitHub Actions (CI/CD)

Para garantizar la calidad del código, la consistencia entre los flujos exportados y la seguridad de las credenciales durante el desarrollo colaborativo, se implementó un pipeline de integración y entrega continua mediante GitHub Actions en el repositorio `SergioChiquinta/PCExpress-Asistente-TIC`.

A diferencia de un desarrollo manual basado en ediciones directas sobre instancias en la nube, GitHub Actions permite versionar los archivos JSON de n8n, los prompts del asistente, las declaraciones de funciones, los conjuntos de prueba y los scripts de verificación en Python. Cada apertura o actualización de un Pull Request activa automáticamente las etapas de validación estructural y pruebas con `pytest`, bloqueando la integración de cambios que rompan el contrato de entrada/salida entre el chatbot y el subflujo de IA o que introduzcan credenciales expuestas en el código. Asimismo, el pipeline contempla la evaluación de precisión/latencia del modelo y el despliegue automatizado de flujos hacia n8n vía API REST, condicionado al cumplimiento previo de todas las validaciones y a la disponibilidad de los Secrets configurados en el repositorio.

## 2.6 Google Sheets / Calendar (datos y servicios)

La capa de datos y agendamiento de PC Express se apoya en servicios gestionados de Google Workspace integrados directamente con n8n:

- **Google Sheets (`PCExpress_BD`):** Centraliza tanto la base de conocimiento dinámica del negocio como los registros transaccionales en siete pestañas estructuradas:
  - `negocio`, `servicios` y `faq`: almacenan horarios, ubicación, medios de pago, políticas de garantía, catálogo de servicios técnicos (con precio y duración en minutos) y preguntas frecuentes. Son leídas en tiempo real por el Módulo 1 para construir el contexto actualizado de cada consulta sin editar el flujo.
  - `catalogo`: contiene el inventario de productos (`id_producto`, `categoria`, `nombre`, `precio_pen`, `stock`, `stock_minimo`, `actualizado`), consultado en modo de solo lectura por la herramienta `consultar_stock` y analizado por Power Automate para detectar alertas de reposición.
  - `tickets`: registra las incidencias y reclamos generados mediante `crear_ticket` (`id_ticket`, `fecha_hora`, `chat_id`, `id_consulta_origen`, `categoria`, `prioridad`, `resumen`, `estado`) para su seguimiento por un asesor humano.
  - `citas`: almacena el respaldo tabular de las reservas confirmadas (`id_cita`, `fecha_hora_registro`, `chat_id`, `nombre_cliente`, `servicio`, `inicio`, `fin`, `id_evento_calendar`, `estado`).
  - `log_consultas`: consolida la auditoría de cada interacción (`id_consulta`, `fecha_hora`, `chat_id`, `texto_usuario`, `categoria`, `respuesta_resumen`, `derivado_asesor`, `funcion_invocada`, `latencia_ms`), sirviendo como fuente principal para el reporte diario en Power Automate.
- **Google Calendar (`PC Express - Citas`):** Opera como calendario dedicado del taller técnico en la zona horaria `America/Lima` (GMT-5). Su integración con el Módulo 2 sigue un protocolo estricto de validación antes de escribir cualquier evento: primero, n8n retiene la propuesta de cita en la memoria conversacional y exige confirmación explícita (`CONFIRMO`) por parte del cliente; segundo, consulta la duración oficial del servicio en la pestaña `servicios` y verifica que el bloque completo (inicio y fin) se ubique en una fecha futura dentro del horario laboral (lunes a sábado, de 09:00 a 18:00); tercero, consulta la disponibilidad real del calendario para evitar cruces de horario; y finalmente, crea el evento con formato `<Servicio> - <Cliente>` y guarda su identificador único (`id_evento_calendar`) en la pestaña `citas` de Google Sheets para asegurar trazabilidad bidireccional.