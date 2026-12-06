# Propuesta de proyecto inicial (Entregable 1)

**Título:** Asistente de soporte técnico automatizado para PC Express: chatbot con IA, RPA de reportes y pipeline CI/CD

**Grupo / integrantes:** TODO[I4]: número de grupo y los 4 integrantes con código.

## 1. Problema
Una tienda de computadoras responde manualmente las mismas consultas (horarios, precios, stock, garantía) y arma a mano los reportes diarios, lo que consume tiempo del personal y genera demoras y errores. (Problema simulado en el sector servicios.)

## 2. Solución propuesta
Un asistente en Telegram, orquestado con n8n y respaldado por Gemini, que responde con una base de conocimiento en Google Sheets, clasifica cada consulta, crea tickets y agenda citas en Google Calendar. Un bot de Power Automate genera cada día un reporte en Excel y lo envía por correo. Un pipeline de GitHub Actions valida, prueba y despliega los flujos en n8n.

## 3. Ejes temáticos de la rúbrica (mínimo 3)
1. Automatización de procesos (RPA): Power Automate.
2. CI/CD: GitHub Actions (validación, pruebas, despliegue por API).
3. IA generativa y prompt engineering: Gemini (clasificación, reglas, function calling).
4. Chatbot / orquestación: n8n + Telegram.

## 4. Objetivos medibles
- Clasificar correctamente ≥ 90 % de un dataset de 32 consultas.
- Responder consultas con latencia promedio medida y registrada en `log_consultas`.
- Generar el reporte diario sin intervención manual, medir el ahorro frente al proceso manual.
- Desplegar flujos automáticamente solo si todas las pruebas pasan.

## 5. Roles
| Integrante | Módulo |
|---|---|
| 1 | Chatbot y base de conocimiento (n8n + Telegram) |
| 2 | IA: prompts, clasificación y function calling (Gemini) |
| 3 | RPA de reportes diarios (Power Automate) |
| 4 | CI/CD, integración, informe y video |

## 6. Cronograma
Semana 1: contrato de datos y cuentas. Semana 2: desarrollo por módulo. Semana 3: integración y métricas. Semana 4: informe, video y sustentación.
