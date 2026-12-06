# Guía del equipo: cómo trabajar en orden

## Reglas de oro
1. **Nadie sube secretos** (API keys, tokens, `.env`). El pipeline escanea y falla si detecta alguno.
2. **Nadie cambia el contrato de datos solo.** Si necesitas una columna nueva, se discute en el grupo y se actualiza `data/contrato_sheets.json` + el CSV de ejemplo (los tests lo verifican).
3. **Cada quien trabaja en su rama** y entrega por Pull Request al `main`. El pipeline corre en cada PR.
4. **Cada módulo se entrega con 4 cosas**: código/flujo + pruebas + sección del informe + evidencias (capturas).
5. Los marcadores `TODO[I1..I4]` en `docs/informe/*.md` indican qué falta y de quién es. Se borran al completar.

## Flujo de Git
```bash
git clone <URL_DEL_REPO>
git checkout -b modulo-1-chatbot        # o modulo-2-ia / modulo-3-rpa
# ... trabajar ...
python scripts/validate_repo.py && pytest   # comprobar antes de subir
git add . && git commit -m "feat(chatbot): lectura de catalogo desde Sheets"
git push -u origin modulo-1-chatbot         # luego abrir Pull Request en GitHub
```

## Cronograma

| Semana | Qué pasa | Entregable |
|---|---|---|
| **1** | Todos: crear Google Sheet con las 7 hojas del contrato, crear bot de Telegram, cada uno prepara sus cuentas. Integrante 4: repo, secrets, pipeline. | Sheet creado, repo con pipeline en verde |
| **2** | Desarrollo individual de cada módulo (abajo). | PR de cada módulo + su sección del informe |
| **3** | Integración end-to-end, medición de métricas, activar `STRICT_MODE`. | Métricas reales, pipeline estricto en verde |
| **4** | Informe final, grabación del video, ensayo de sustentación. | ZIP `PROFINAL_U5_GRUPO_#GRUPO` |

## Semana 1 (todos): Google Sheet compartido
1. Crear un Google Sheet llamado `PCExpress_BD` con **7 hojas** y los nombres/columnas exactos de `data/contrato_sheets.json`.
2. Importar cada CSV de `data/ejemplos/` en su hoja (Archivo → Importar → Insertar hojas nuevas / reemplazar hoja).
3. Compartirlo con los 4 correos. Formato de fecha/hora: ISO 8601 con zona (ej. `2026-12-07T09:15:32-05:00`).
4. Los datos son **ficticios**.

---

## 👤 Integrante 1: Chatbot y base de conocimiento (n8n + Telegram)
**Carpeta:** `flows/` · **Informe:** 2.2, 2.6 (Sheets), 4.1, 5.3 (latencia), 5.4, 6.1

Pasos:
1. Crear el bot en Telegram con BotFather y la credencial en n8n.
2. Reemplazar `flows/pcexpress_chatbot.json` por tu flujo real: *Telegram Trigger → leer hojas `negocio`, `servicios`, `faq`, `catalogo` → armar `BASE_CONOCIMIENTO` → (módulo 2: Gemini) → responder → agregar fila en `log_consultas`*.
3. Agregar memoria de conversación (limitación de TA4).
4. Registrar en `log_consultas` TODAS las columnas del contrato, incluida `latencia_ms` (hora de respuesta − hora de recepción).
5. Manejar errores y mensajes sin texto (fotos, stickers).
6. **Exportar el flujo**: n8n → menú del flujo → *Download* → guardar en `flows/` con nombre descriptivo. Revisar que el JSON **no contenga tokens** (las credenciales exportadas solo tienen id y nombre).
7. Correr `python scripts/validate_repo.py && pytest`.

Definition of Done: el bot responde horario/precio/stock con datos de la hoja, escribe en `log_consultas`, pasa el pipeline.

## 👤 Integrante 2: IA, clasificación y function calling (Gemini)
**Carpeta:** `prompts/`, `schemas/`, `data/casos_prueba.json` · **Informe:** 2.3, 3.3, 4.2, 5.3 (métricas de IA), 5.4

Pasos:
1. Obtener `GEMINI_API_KEY` en Google AI Studio (guardarla en `.env` local, nunca en el repo).
2. Mejorar `prompts/system_prompt.md` y `prompts/classifier_prompt.md` (ya tienen una base; los tests exigen las secciones y reglas).
3. Implementar en n8n las 3 funciones de `schemas/function_declarations.json` (AI Agent con herramientas o nodos HTTP/Sheets/Calendar): `consultar_stock` (lee `catalogo`), `crear_ticket` (escribe `tickets`), `agendar_cita` (crea evento en Google Calendar y escribe `citas`). **Coordinarse con el Integrante 1** para que viva en el mismo flujo.
4. Ampliar `data/casos_prueba.json` si hace falta (mínimo 30; ya hay 32).
5. Medir: `python scripts/evaluate_ai.py --mode clasificacion` y `--mode funciones`. Guardar los resultados en `reports/` y copiar las cifras a la sección 5.3.
6. Iterar el prompt hasta alcanzar la meta (sugerida: ≥ 90 % de precisión) y **documentar qué cambió y cuánto mejoró** (antes/después): es oro para la rúbrica de prompt engineering.
7. Probar prompt injection (casos 30 y 31 del dataset).

Definition of Done: precisión medida y documentada, las 3 funciones funcionan de punta a punta, `agendar_cita` NO se ejecuta sin confirmación.

## 👤 Integrante 3: RPA de reportes diarios (Power Automate)
**Carpeta:** `rpa/` · **Informe:** 2.4, 4.3, 5.3 (ahorro de tiempo), 5.4, 6.2, 6.3

Pasos (ver `rpa/README.md` para el detalle):
1. Construir el flujo en Power Automate (Desktop recomendado; verificar qué opción les resulta accesible).
2. Entrada: `log_consultas`, `tickets`, `catalogo` (datos del Sheet). Salida: Excel diario + correo.
3. El reporte debe incluir lo que calcula `rpa/referencia_reporte.py`: consultas por categoría, % derivadas a asesor, latencia promedio, tickets pendientes, productos con stock bajo, + "Top 5 preguntas frecuentes".
4. **Validar** tu resultado contra la referencia: `python rpa/referencia_reporte.py --datos data/ejemplos --fecha 2026-12-07`.
5. Manejo de errores (archivo no encontrado, sin datos) y limpieza del archivo de salida, como lo identificaron en TA4.
6. Medir **tiempo manual vs. automático** (cronometrar 10 corridas de cada uno).
7. Exportar/documentar el flujo en `rpa/` (capturas de cada acción + export si la herramienta lo permite).

Definition of Done: el flujo corre sin intervención manual y el correo llega con el reporte correcto.

## 👤 Integrante 4 (tú): CI/CD, integración, informe y video
**Carpeta:** `.github/`, `scripts/`, `tests/`, `docs/` · **Informe:** 2.5, 3, 4.4, 4.5, 5.1, 5.2, 7, 8 y consolidación

Pasos: ver `docs/pipeline.md` y `docs/checklist_final.md`.

---

## Cómo se va llenando el informe final

1. Cada sección del índice es un archivo en `docs/informe/` (`00_caratula.md` … `11_anexos.md`).
2. Cada quien edita **solo sus bloques** `TODO[Ix]`, borrando el marcador al completarlo.
3. Ver el avance en cualquier momento: `python scripts/build_informe.py --check` (el pipeline también lo muestra).
4. Para ensamblar: `python scripts/build_informe.py` genera `docs/informe_final.md` (todo en un solo archivo, en orden).
5. El Integrante 4 pasa ese contenido a Word/PDF con formato UTP (carátula, índice, numeración, referencias APA) y agrega las capturas.
6. Con `STRICT_MODE: "true"` en el workflow, el pipeline **falla si quedan TODO** → es la señal de que el informe está completo.

| Sección del índice | Archivo | Responsables |
|---|---|---|
| Carátula / Resumen | `00_`, `01_` | I4 (al final) |
| 1. Introducción | `02_introduccion.md` | I4 |
| 2. Tecnologías | `03_tecnologias.md` | I1, I2, I3, I4 |
| 3. Arquitectura | `04_arquitectura.md` | I4 (+ I2 en 3.3) |
| 4. Desarrollo | `05_desarrollo.md` | I1 (4.1), I2 (4.2), I3 (4.3), I4 (4.4, 4.5) |
| 5. Pruebas y resultados | `06_pruebas_resultados.md` | Todos |
| 6. Interfaz | `07_interfaz.md` | I1, I3 |
| 7. Impacto e innovación | `08_impacto.md` | I4 |
| 8. Conclusiones | `09_conclusiones.md` | Todos |
| 9. Referencias / Anexos | `10_`, `11_` | I4 |
