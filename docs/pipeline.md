# Pipeline CI/CD (GitHub Actions)

Archivo: `.github/workflows/ci-cd.yml`

| Etapa | Job | Qué hace | Si falla |
|---|---|---|---|
| 1 | `validacion` | `validate_repo.py`: carpetas, JSON de flujos, prompts, escaneo de secretos | Detiene todo |
| 2 | `pruebas` | `pytest` + reporte JUnit/Markdown | **Bloquea el despliegue** |
| 3 | `despliegue` | `deploy_n8n.py`: crea/actualiza flujos por API REST de n8n | Marca el run en rojo |
| - | `evaluacion-ia` | Manual (Run workflow → `evaluar_ia`): mide precisión/latencia de Gemini | No bloquea |

## Configuración inicial (una vez)
1. Crear repo en GitHub y subir este proyecto (`git init`, `git add .`, `git commit`, `git remote add origin ...`, `git push -u origin main`).
2. Settings → Secrets and variables → Actions → crear `N8N_BASE_URL`, `N8N_API_KEY` (y `GEMINI_API_KEY` para la evaluación de IA).
3. En n8n: Settings → n8n API → Create an API key (**requiere plan que incluya API**; el free trial no la incluye).
4. Primer despliegue: las credenciales de Telegram/Google deben existir en n8n con el mismo nombre que usa el flujo. El flujo se crea **inactivo**; se activa una vez en la interfaz (o con `--activate` cuando las credenciales ya estén asignadas).

## Cómo demostrarlo en el video (60-90 s)
1. Editar `tests/` o un prompt para romper una regla (ej. quitar la sección `SEGURIDAD` de `prompts/system_prompt.md`).
2. `git commit` + `git push` → en Actions se ve la etapa 1 o 2 en **rojo** y el despliegue **omitido** ("skipped").
3. Corregir, `git push` → las 3 etapas en **verde** y el flujo aparece/actualizado en n8n.
4. Mostrar la pestaña **Summary** del run (reporte de resultados) y el artefacto descargable.

## Modo estricto
En el workflow, `STRICT_MODE: "true"` (Semana 3) exige: flujo con Google Sheets + Gemini + `log_consultas`, sin credenciales `REEMPLAZAR`, prompts sin TODO e informe sin `TODO[Ix]`.

## Solución de problemas
| Síntoma | Causa probable |
|---|---|
| `HTTP 401/403` en despliegue | API key incorrecta o plan sin API (free trial) |
| `HTTP 404` | `N8N_BASE_URL` mal escrita |
| `HTTP 400` al crear | propiedad no permitida en el JSON (el script ya filtra `id`, `active`, `tags`, `pinData`) |
| "POSIBLE SECRETO" en validación | Se pegó un token/clave en un archivo: borrarlo, **regenerar la clave** y rehacer el commit |
| Advertencias de Node 20 en Actions | Subir versión de `actions/checkout`, `setup-python`, `upload-artifact` |
