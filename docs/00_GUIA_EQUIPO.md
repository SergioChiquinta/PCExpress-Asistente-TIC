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

## Estado actual y lo que sigue

| Módulo | Estado | Pendiente principal |
|---|---|---|
| 1 Chatbot (Integrante 1) | Flujo hecho: Telegram → Sheets → subflujo IA → respuesta → `log_consultas` | Probar de punta a punta con el subflujo real; sección 4.1/6.1 del informe |
| 2 IA (Integrante 2) | Subflujo hecho (memoria, ticket, cita con confirmación) | Re-medir con prompts finales (antes/después), cerrar pruebas pendientes de `docs/modulo_2_ia.md`, sección 4.2/5.3 |
| 3 RPA (Integrante 3) | En curso | Todo el módulo: ver `rpa/README.md` y `rpa/especificacion_reporte.md` |
| 4 CI/CD (Integrante 4) | Pipeline, despliegue, validaciones y herramientas listos | Configurar secrets/variables, despliegue real, evidencias, informe y video |

### Acuerdos de integración entre módulos 1 y 2 (pendientes de cerrar)
- **`derivado_asesor`**: hoy el subflujo lo devuelve `true` solo cuando crea un ticket. Si el bot responde "consulta con un asesor" (producto sin datos) sale `false`, y el reporte subestima el % derivado. Integrantes 1 y 2 deben fijar la regla y ajustarla en el subflujo.
- En la ruta de error del chatbot (`Preparar aviso de error`) `derivado_asesor` es `false`; decidir si debe ser `TRUE`.

## Cómo exportar un flujo de n8n al repo (todos)
1. n8n → menú `⋯` del flujo → *Download*.
2. Guardar en `flows/` (reemplazando el archivo del mismo nombre).
3. `python scripts/anonymize_flow.py flows/<archivo>.json` (**el repo es público**: quita ids de tu instancia).
4. Si cambiaste el prompt o las funciones de IA: `python scripts/sync_prompts.py --write`.
5. `python scripts/validate_repo.py` y `pytest` → commit → Pull Request.

## 👤 Integrante 1: Chatbot (n8n + Telegram) — `flows/pcexpress_chatbot.json`
Hecho: disparador de Telegram, lectura de `negocio`/`servicios`/`faq`, llamada al subflujo, validación de la salida, envío, registro en `log_consultas` con `latencia_ms`, manejo de errores y de mensajes sin texto.
Pendiente: prueba de punta a punta en la instancia destino, capturas de ≥ 6 conversaciones, secciones 2.2, 4.1, 5.3 (latencia), 5.4 y 6.1 del informe, y cerrar con el Integrante 2 la regla de `derivado_asesor`.

## 👤 Integrante 2: IA (Gemini) — `flows/pc_express_modulo_2_ia.json`, `prompts/`, `schemas/`, `data/`
Hecho: subflujo con clasificación, agente, 3 funciones, memoria en Data Table y confirmación de citas controlada por el flujo.
Pendiente: re-medir con los prompts finales (`python scripts/evaluate_ai.py ...`, también `--holdout`) y guardar en `docs/evidencias/ia/` comparando con `base_m2/`; el holdout ya no discrimina (100 %), conviene añadir casos más difíciles; cerrar lo abierto en `docs/modulo_2_ia.md` (registro final en Sheets, ticket de prueba SEC-005, cancelación); secciones 2.3, 3.3, 4.2, 5.3, 5.4.
Cuando cambie un prompt: editarlo en n8n → exportar → anonimizar → `python scripts/sync_prompts.py --write`.

## 👤 Integrante 3: RPA de reportes diarios (Power Automate) — `rpa/`
Guía completa en `rpa/README.md`; formato exacto del Excel en `rpa/especificacion_reporte.md`.
1. Rama `modulo-3-rpa` desde `main`. Probar la **lectura de datos** (Sheet o CSV) en la Semana 1.
2. Construir el flujo: entrada `log_consultas`, `tickets`, `catalogo`; salida Excel (hojas `Resumen`, `Por categoria`, `Stock bajo`) + correo.
3. Guardar `rpa/ejemplo_reporte.xlsx` y validarlo: `python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx --datos data/ejemplos --fecha 2026-12-07`.
4. ≥ 3 capturas en `rpa/capturas/`; documentar tiempos manual vs automático; secciones 2.4, 4.3, 5.3, 5.4, 6.2, 6.3.
5. `pytest` en verde → Pull Request.

## 👤 Integrante 4 (CI/CD, integración, informe y video)
Hecho: pipeline de 3 etapas, despliegue con orden/sustitución/credenciales, privacidad de flujos, sincronía de prompts, diagnóstico (`check_env.py`), `extract_ids.py`, `anonymize_flow.py`, validador del reporte RPA.
Pendiente: seguir `docs/configuracion.md` y `docs/checklist_final.md`; despliegue real; `STRICT_MODE`; secciones 2.5, 3, 4.4, 4.5, 5.1-5.2, 7, 8 y consolidación; video.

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
