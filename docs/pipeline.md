# Pipeline CI/CD (GitHub Actions)

Archivo: `.github/workflows/ci-cd.yml` · Variables y secrets: [`configuracion.md`](configuracion.md)

| Etapa | Job | Qué hace | Si falla |
|---|---|---|---|
| 1 | `validacion` | `validate_repo.py`: carpetas, JSON, **privacidad de flujos**, prompts/funciones **sincronizados con el flujo**, escaneo de secretos; avance del informe | Detiene todo |
| 2 | `pruebas` | `pytest` + reporte JUnit/Markdown (pestaña *Summary* y artefacto) | **Bloquea el despliegue** |
| 3 | `despliegue` | `deploy_n8n.py`: orden subflujo→chatbot, sustitución de marcadores, credenciales, create/update por API | Run en rojo |
| - | `evaluacion-ia` | Manual (*Run workflow* → `evaluar_ia`): precisión y latencia de Gemini (principal y holdout) | No bloquea |

## Qué hace exactamente el despliegue
1. Carga `flows/*.json` (**`flows/dev/` no se despliega**) y los ordena: un flujo que llama a otro se despliega después.
2. Sustituye `REEMPLAZAR_*` con la configuración (`GOOGLE_SHEETS_ID`, `GOOGLE_CALENDAR_ID`, `N8N_DATA_TABLE_ID`), inyecta credenciales por tipo de nodo (`N8N_CRED_*`) y escribe el **id real** del subflujo en el nodo *Execute Workflow*.
3. **Preflight:** si falta cualquier valor, no escribe nada en n8n (así un push no puede dejar un flujo configurado con marcadores vacíos).
4. Crea el flujo o lo actualiza si ya existe uno con el mismo nombre. Resultado en `reports/deploy_result.json`.

| Situación | Job de despliegue |
|---|---|
| Sin secrets de n8n | Muestra el plan (dry-run); termina en verde pero **no despliega** |
| Secrets sí, variables incompletas | Falla y lista lo que falta |
| Todo configurado | Despliega |

## Cómo demostrarlo en el video (60-90 s)
1. Rompe una regla a propósito. Por ejemplo, edita `prompts/system_prompt.md` sin tocar el flujo → **falla la etapa 1** (prompt desincronizado); o cambia un test.
2. `git commit` + `git push` → en *Actions*: etapa en **rojo** y despliegue **omitido** (*skipped*).
3. Corrige (`python scripts/sync_prompts.py --write` o revierte), `git push` → las 3 etapas en **verde**.
4. Muestra *Summary* del run (reporte), el artefacto descargable y los flujos actualizados en n8n.

## Modo estricto (Semana 3)
En el workflow cambia `STRICT_MODE: "false"` a `"true"`. Exige: flujo del chatbot completo (Telegram, `log_consultas`, llamada al subflujo), `rpa/ejemplo_reporte.xlsx` válido y ≥ 3 capturas en `rpa/capturas/`, prompts sin TODO e informe sin `TODO[Ix]`.

## Solución de problemas
| Síntoma | Causa probable |
|---|---|
| `HTTP 401/403` | API key incorrecta o plan sin API (free trial) |
| `HTTP 404` | `N8N_BASE_URL` mal escrita |
| `HTTP 400` al crear | Propiedad no permitida en el JSON (el script ya filtra `id`, `active`, `tags`, `pinData`...) |
| "Configuración incompleta; no se desplegó nada" | Faltan variables: `python scripts/check_env.py --for deploy` |
| "datos de instancia sin anonimizar" | Exportaste de n8n y no anonimizaste: `python scripts/anonymize_flow.py flows/<archivo>.json` |
| "prompts/... no coincide con el flujo" | Cambiaste el prompt en n8n o en el repo: `python scripts/sync_prompts.py --write` |
| "POSIBLE SECRETO" | Se pegó una clave/token: bórrala, **regenera la clave** y rehaz el commit |
| Avisos de Node 20 en Actions | Subir versión de `actions/checkout`, `setup-python`, `upload-artifact` |
