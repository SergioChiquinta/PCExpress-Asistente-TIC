# 1. Introducción y planteamiento del problema

## 1.1 Contexto del sector

PC Express es una tienda ficticia de computación en Lima que vende equipos y componentes y ofrece servicios como diagnóstico, limpieza e instalación de discos. La atención combina consultas previas a la compra, como la disponibilidad de un producto, con solicitudes de servicio, como reservar una cita o pedir ayuda por una falla.

En Lima Metropolitana y Callao, las altas de empresas de comercio al por menor aumentaron 15,4 % en el segundo trimestre de 2026 respecto del mismo trimestre de 2025. Este dato describe el comercio minorista en conjunto y sitúa el caso en su contexto regional (INEI, *Demografía Empresarial en el Perú*, segundo trimestre de 2026).

## 1.2 Problema identificado (consultas repetitivas, reportes manuales)

En el caso planteado, el personal responde repetidamente preguntas sobre horarios, precios y disponibilidad. Si las respuestas se mantienen como texto fijo en el chatbot, cada cambio obliga a editar el flujo y puede dejar información desactualizada. También se dificulta el seguimiento cuando una pregunta inicial deriva en otra, como una solicitud para cambiar la hora de una cita.

Sin un registro común, el equipo tendría que revisar los chats para reconstruir qué se consultó, qué respondió el bot y qué casos se derivaron. El proyecto centraliza la información del negocio en Google Sheets y registra cada interacción procesada para que el módulo de reportes pueda consumirla.

## 1.3 Objetivo general y objetivos específicos (medibles)

**Objetivo general:** Desarrollar e integrar un asistente de soporte técnico automatizado para PC Express, negocio ficticio de una tienda de cómputo de Lima, mediante n8n, Telegram, inteligencia artificial generativa, Power Automate y GitHub Actions, con el fin de agilizar la atención de consultas, gestionar incidencias y citas técnicas, reducir el tiempo de elaboración de reportes y asegurar la calidad de los componentes mediante pruebas automatizadas.

**Objetivos específicos:**
1. Implementar un chatbot en Telegram mediante n8n que consulte la base de conocimiento y registre las consultas atendidas en Google Sheets, verificando mediante casos de prueba que al menos el 90 % de las consultas evaluadas obtengan una respuesta pertinente y un registro asociado.
2. Integrar Gemini para clasificar las consultas en 11 categorías y seleccionar las funciones de consulta de stock, creación de tickets y agendamiento de citas, alcanzando como mínimo un 90 % de aciertos en clasificación y selección de herramientas sobre el conjunto de 32 casos, y comprobar la generalización con 12 casos independientes.
3. Automatizar la generación y envío del reporte diario de atención mediante Power Automate, buscando reducir al menos un 50 % del tiempo promedio del procedimiento manual, mediante diez mediciones por modalidad.
4. Configurar un pipeline de integración y entrega continua con GitHub Actions que valide los archivos, ejecute las pruebas automatizadas y condicione el despliegue de los flujos al resultado satisfactorio de las validaciones y a la disponibilidad de la configuración requerida.

## 1.4 Alcance y limitaciones

El módulo de automatización de reportes obtiene los registros generados por el chatbot desde las tablas de Google Sheets a las que este está conectado. El flujo procesa consultas, tickets y productos del catálogo para la fecha configurada. Calcula los indicadores diarios, incluye las cinco preguntas más frecuentes, crea un archivo Excel y lo envía por correo electrónico.

OneDrive se utiliza para almacenar la plantilla y los reportes generados; no es el origen de los datos del chatbot. El flujo depende de que el chatbot registre correctamente la información en las tablas y de que las conexiones a Google Sheets, OneDrive, Excel Online y Gmail estén disponibles.

## 1.5 Justificación e impacto esperado

La propuesta responde a la necesidad de disminuir la carga operativa generada por preguntas frecuentes, solicitudes de soporte y elaboración manual de reportes. Un asistente capaz de interpretar el lenguaje natural permite atender consultas de manera uniforme sin exigir que el cliente conozca comandos específicos, mientras que la integración con fuentes de datos estructuradas reduce la dependencia de respuestas improvisadas.

La incorporación de Gemini y *function calling* permite que el asistente no se limite a generar texto: puede consultar productos, registrar incidencias y solicitar citas a través de herramientas delimitadas. Las reglas de confirmación, el uso de una base de conocimiento y la derivación a un asesor buscan reducir respuestas sin respaldo y acciones no autorizadas. La automatización de reportes facilita el seguimiento de consultas, tickets y disponibilidad de productos para apoyar decisiones operativas.

El impacto esperado comprende una mayor disponibilidad de atención, reducción de tareas repetitivas, trazabilidad de solicitudes y ahorro de tiempo. En la integración del chatbot (Módulo 1), las pruebas extremo a extremo verificaron el procesamiento y registro del 100 % de las consultas evaluadas en la pestaña `log_consultas` de Google Sheets, con lectura dinámica de la base de conocimiento, trazabilidad por identificador único (`id_consulta`) y medición de latencia, superando el umbral mínimo del 90 % planteado. Por su parte, la evaluación de la IA (Módulo 2) obtuvo 32/32 aciertos en clasificación y selección de funciones en la línea base, y 12/12 en cada modalidad sobre el conjunto independiente. En el componente de reportes (Módulo 3), las mediciones documentadas en la sección 5.3 muestran un ahorro promedio de 88,14 %, mientras que el pipeline CI/CD (Módulo 4) validó el 100 % de las pruebas estructurales y unitarias antes de integrar cambios. Estos resultados corresponden a un prototipo académico con datos de demostración; no representan todavía una medición de productividad ni satisfacción de clientes reales.