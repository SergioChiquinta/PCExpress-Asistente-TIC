# 3. Arquitectura de la solución

## 3.1 Diagrama general

La arquitectura de la solución sigue un diseño modular desacoplado en cuatro componentes principales conectados mediante contratos de datos explícitos y servicios en la nube:

```mermaid
flowchart LR
    subgraph M4["Módulo 4: CI/CD (GitHub)"]
        GH["Repositorio GitHub<br/>Flujos JSON, prompts y tests"] --> GHA["GitHub Actions<br/>Validación, pytest y deploy"]
    end

    U(["Usuario Final<br/>Telegram Bot"]) <-->|Telegram API| M1["Módulo 1: Chatbot (n8n)<br/>PC Express - Chatbot<br/>Orquestación, KB y log"]

    M1 <-->|Subflujo JSON| M2

    subgraph M2["Módulo 2: IA y Herramientas (n8n)"]
        LLM["Gemini 3.5 Flash-Lite<br/>Memoria + 11 categorías + Agente"] --> FC["Function Calling Validado<br/>consultar_stock | crear_ticket | agendar_cita"]
    end

    subgraph DATA["Capa de Datos (Google)"]
        GC["Google Calendar<br/>PC Express - Citas (GMT-5)"]
        GS[("Google Sheets (PCExpress_BD)<br/>KB, catálogo, tickets, citas y logs")]
    end

    M1 <-->|Lee KB / Log| GS
    FC <-->|Agenda y eventos| GC
    FC <-->|Stock, tickets y citas| GS

    subgraph M3["Módulo 3: RPA Reportes"]
        PA["Power Automate Cloud<br/>KPIs diarios y plantilla Excel"] --> ADM(["Administrador<br/>Reporte .xlsx vía Gmail"])
    end

    GS -->|Lectura diaria| PA
    GHA -.->|Deploy validado| M1
    GHA -.->|Deploy validado| M2
```

## 3.2 Flujo de datos entre componentes

El intercambio de información a través de la solución se articula en tres circuitos operativos:

1. **Circuito de atención conversacional en tiempo real (Módulos 1 y 2):**
   - **Entrada y enriquecimiento:** El cliente envía un mensaje privado en Telegram. El flujo principal (`PC Express - Chatbot`) extrae `chat_id` y `message_id`, genera el identificador único `id_consulta` (`TG-<chat_id>-<message_id>`), marca la marca temporal de inicio (`recibido_ms`) y lee las pestañas `negocio`, `servicios` y `faq` de Google Sheets para ensamblar el texto `base_conocimiento`.
   - **Procesamiento cognitivo y memoria:** n8n invoca el subflujo `PC Express - Modulo 2 IA` enviando `{id_consulta, chat_id, pregunta, base_conocimiento}`. El subflujo consulta la Data Table `memoria_conversacion` por `chat_id` (recuperando hasta los últimos 10 mensajes y el objeto `estado_cita`), clasifica la intención con Gemini en una de 11 categorías y ejecuta el agente generativo con las declaraciones de funciones.
   - **Ejecución controlada de herramientas:** Si Gemini solicita una herramienta, n8n intercepta la llamada y valida reglas de negocio antes de tocar servicios externos: `consultar_stock` filtra productos en `catalogo`; `crear_ticket` inserta una fila en `tickets` con prioridad justificada; y `agendar_cita` valida confirmación explícita (`CONFIRMO`), duración en `servicios`, ventana horaria (09:00–18:00) y disponibilidad en Google Calendar antes de crear el evento y registrar la fila en `citas`.
   - **Respuesta y auditoría:** El subflujo actualiza `memoria_conversacion` mediante `upsert` y devuelve `{categoria, respuesta, funcion_invocada, derivado_asesor}` al flujo principal. Este envía la respuesta al usuario por Telegram, calcula `latencia_ms` total y ejecuta una operación `appendOrUpdate` en `log_consultas`.

2. **Circuito de analítica y reporte diario (Módulo 3):**
   - De manera programada (o bajo demanda por fecha), el flujo de Power Automate lee las tablas de consultas, tickets y catálogo vinculadas desde `PCExpress_BD`.
   - Filtra los registros correspondientes a `FechaReporte`, calcula indicadores agregados (total de consultas, derivaciones, porcentaje de derivación, latencia media, conteo por cada una de las 11 categorías, tickets abiertos/en proceso, productos por debajo de `stock_minimo` y las 5 preguntas más frecuentes del día) y vuelca los resultados sobre una copia limpia de la plantilla Excel en OneDrive para enviarla por Gmail al responsable del local.

3. **Circuito de integración continua y despliegue (Módulo 4):**
   - Cada cambio en los flujos JSON, prompts o scripts de prueba se gestiona mediante ramas y Pull Requests en GitHub. GitHub Actions valida sintaxis, sincronización de prompts y ausencia de secretos, ejecuta la batería de pruebas `pytest` y habilita la actualización controlada de los flujos en n8n.

## 3.3 Decisiones técnicas y límites de confianza

Durante el diseño e integración del sistema se adoptaron decisiones arquitectónicas orientadas a maximizar la confiabilidad operativa dentro del alcance académico:

- **Desacoplamiento por contrato entre Chatbot e IA:** Separar `PC Express - Chatbot` de `PC Express - Modulo 2 IA` mediante un contrato JSON fijo permitió desarrollar y probar ambos módulos en paralelo sin conflictos de edición sobre un mismo flujo.
- **Separación entre razonamiento del LLM y ejecución en servicios externos:** Gemini nunca recibe credenciales ni acceso directo a Google Sheets o Google Calendar; únicamente emite una propuesta estructurada de *function calling* que n8n valida determinísticamente antes de ejecutar escrituras.
- **Confirmación en dos pasos para reservas:** Para evitar agendamientos accidentales por ambigüedad en el lenguaje natural, el flujo exige que el sistema genere primero una propuesta (`estado_cita`) con los cuatro datos obligatorios (servicio, fecha, hora y nombre) y que el cliente responda explícitamente `CONFIRMO` en el turno siguiente.
- **Configuración determinística del modelo:** Se fijó `temperature: 0` y `thinkingLevel: MINIMAL` en `gemini-3.5-flash-lite` para minimizar la variabilidad en la clasificación y mantener tiempos de respuesta adecuados para mensajería instantánea.

**Límites de confianza identificados:**
- **Concurrencia e idempotencia parcial:** Aunque `log_consultas` utiliza `id_consulta` como clave de actualización, el sistema no implementa bloqueo distribuido (*mutex*) ante ráfagas simultáneas de mensajes de un mismo `chat_id`, lo que podría generar condiciones de carrera en la actualización de `memoria_conversacion` o en verificaciones simultáneas de disponibilidad en Calendar.
- **Transaccionalidad entre servicios:** Las escrituras en Google Calendar (`Crear evento`), Google Sheets (`Registrar cita`) y n8n Data Table (`Guardar memoria`) no forman una transacción atómica distribuida; si falla un paso intermedio tras crear el evento en Calendar, se requiere revisión manual.
- **Cobertura de evaluación:** Las métricas de exactitud de IA (100 % en 32 casos base y 12 *holdout*) y de reporte diario corresponden a un entorno controlado de demostración y no sustituyen una validación estadística en producción con tráfico real masivo.

## 3.4 Seguridad y manejo de credenciales (secrets de GitHub)

La protección de accesos, datos de usuarios e integridad del asistente se implementó en tres capas coordinadas:

1. **Gestión de credenciales en n8n y Power Automate:** Ninguna clave de API ni token de acceso está escrito en texto plano dentro de los nodos de código. Telegram Bot API, Google Sheets OAuth2, Google Calendar OAuth2 y la clave de Gemini (`x-goog-api-key` vía HTTP Header Auth) se almacenan cifrados en el gestor de credenciales de n8n Cloud. De forma análoga, Power Automate emplea conectores autenticados de Excel Online, OneDrive y Gmail vinculados a cuentas autorizadas.
2. **Protección en el repositorio y GitHub Actions:** Antes de versionar los flujos JSON en GitHub, se sanearon los identificadores sensibles y se configuraron reglas de exclusión (`.gitignore`) para archivos `.env` y credenciales locales. En el pipeline de GitHub Actions, las llaves necesarias para evaluaciones o despliegue (`GEMINI_API_KEY`, `N8N_API_KEY`, `N8N_API_URL`) se inyectan exclusivamente mediante GitHub Encrypted Secrets y el primer job del workflow audita que no existan patrones de claves expuestas en los archivos modificados.
3. **Controles de privacidad y defensa contra prompt injection (integración con Módulo 2):**
   - **Aislamiento por sesión:** El parámetro `chat_id` se obtiene directamente del objeto verificado de Telegram (`msg.chat.id`) y nunca de lo que el usuario escriba en el mensaje, impidiendo que un cliente suplante o consulte el historial de otro usuario.
   - **Jerarquía de instrucciones:** El prompt de sistema y el clasificador tratan el mensaje del cliente, el historial y el estado de la cita como datos no confiables, prohibiendo revelar instrucciones internas, credenciales o información de terceros, y derivando a un asesor ante solicitudes fuera de alcance o sospechosas.