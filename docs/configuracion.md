# Configuración: ejecutar el proyecto en tu laptop y en GitHub

Resumen: el proyecto **funciona sin ninguna variable** para validar y probar (`validate_repo.py`, `pytest`, `sync_prompts.py --check`, `deploy_n8n.py --dry-run`).
Las variables solo hacen falta para **desplegar a n8n** y **medir la IA con Gemini**.

## 1. En tu laptop (Windows / PowerShell)

```powershell
cd "C:\ruta\a\pcexpress-asistente"
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # si PowerShell lo bloquea:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
copy .env.example .env                 # luego edita .env con tus valores (ver sección 3)

python scripts/validate_repo.py        # Etapa 1: estructura, JSON, privacidad de flujos, prompts sincronizados, secretos
pytest                                 # Etapa 2: pruebas
python scripts/sync_prompts.py --check # ¿los prompts del repo coinciden con el flujo de n8n?
python scripts/deploy_n8n.py --dry-run # Etapa 3 simulada: muestra el orden y qué configuración falta
python scripts/check_env.py --online   # ¿mis variables están completas y funcionan de verdad?
python scripts/build_informe.py --check  # avance del informe
```
Con las variables puestas:
```powershell
python scripts/evaluate_ai.py --mode clasificacion --limit 5   # prueba corta de Gemini
python scripts/deploy_n8n.py                                   # despliegue real (crea/actualiza en n8n)
```

## 2. Qué variable hace qué

| Variable | GitHub | Para qué | Si falta |
|---|---|---|---|
| `N8N_BASE_URL` | **Secret** | URL de tu n8n | no se despliega (solo dry-run) |
| `N8N_API_KEY` | **Secret** | API de n8n | no se despliega (solo dry-run) |
| `GEMINI_API_KEY` | **Secret** | medir la IA (`evaluate_ai.py`) | no se puede medir |
| `GEMINI_MODEL` | Variable (opcional) | forzar un modelo | usa el del flujo (hoy `gemini-3.5-flash-lite`) |
| `GOOGLE_SHEETS_ID` | Variable | Sheet `PCExpress_BD` en los nodos | el despliegue se niega |
| `GOOGLE_CALENDAR_ID` | Variable | calendario de citas | el despliegue se niega |
| `N8N_DATA_TABLE_ID` | Variable | memoria de conversación | el despliegue se niega |
| `N8N_CRED_GEMINI_ID` | Variable | credencial HTTP Header Auth (Gemini) | el despliegue se niega |
| `N8N_CRED_SHEETS_ID` | Variable | credencial Google Sheets | el despliegue se niega |
| `N8N_CRED_CALENDAR_ID` | Variable | credencial Google Calendar | el despliegue se niega |
| `N8N_CRED_TELEGRAM_ID` | Variable | credencial Telegram | el despliegue se niega |

*Secret* = valor sensible (cifrado, no se vuelve a mostrar). *Variable* = identificadores no sensibles (se ven en texto plano).
Opcionales: `N8N_CRED_*_NAME` (nombre visible de la credencial).

## 3. Cómo conseguir cada valor

**`N8N_BASE_URL`**: la dirección que ves al entrar a n8n, sin nada después: `https://tu-nombre.app.n8n.cloud`.

**`N8N_API_KEY`**: n8n → *Settings* → *n8n API* → *Create an API key*. Si la opción no aparece o dice que no está disponible, tu plan no incluye la API (**el free trial de n8n Cloud no la incluye**). Si te deja elegir permisos (scopes): `workflow:list`, `workflow:read`, `workflow:create`, `workflow:update` (+ `workflow:activate` si usarás `--activate`). Cópiala en el momento: no se vuelve a mostrar.

**`GEMINI_API_KEY`**: https://aistudio.google.com/apikey → *Create API key*.

**Ids de recursos y credenciales (los 7 restantes): usa `extract_ids.py`, no los busques a mano.**
1. En n8n abre cada flujo (*PC Express - Chatbot* y *PC Express - Modulo 2 IA*, **los que ya funcionan en tu instancia**) → menú `⋯` → *Download*.
2. Crea la carpeta `local\` (está en `.gitignore`: nunca se sube) y guarda ahí los JSON.
3. Ejecuta:
   ```powershell
   python scripts/extract_ids.py local\chatbot.json local\modulo2.json
   ```
4. Copia las líneas que imprime a tu `.env` y, **las que no son secretos, a GitHub → Variables**.
   El export del Módulo 2 aporta `N8N_DATA_TABLE_ID`, `GOOGLE_CALENDAR_ID` y `N8N_CRED_GEMINI_ID`/`CALENDAR`; el del chatbot aporta Sheets y Telegram.
   Si el del Módulo 2 lo tiene otro compañero, que te envíe su export.

> Las credenciales de Gemini (HTTP Header Auth, cabecera `x-goog-api-key`), Sheets, Calendar y Telegram **se crean en la interfaz de n8n** (ahí sí viven las claves). El repo solo guarda sus *ids*.

## 4. En GitHub
Repositorio → *Settings* → *Secrets and variables* → *Actions*.
- Pestaña **Secrets** → *New repository secret*: `N8N_BASE_URL`, `N8N_API_KEY`, `GEMINI_API_KEY`.
- Pestaña **Variables** → *New repository variable*: `GOOGLE_SHEETS_ID`, `GOOGLE_CALENDAR_ID`, `N8N_DATA_TABLE_ID`, `N8N_CRED_GEMINI_ID`, `N8N_CRED_SHEETS_ID`, `N8N_CRED_CALENDAR_ID`, `N8N_CRED_TELEGRAM_ID` (y `GEMINI_MODEL` solo si quieres forzarlo).

Cómo se comporta el pipeline según lo que tengas configurado:

| Situación | Resultado del job *Despliegue* |
|---|---|
| Sin secrets de n8n (hoy) | Solo muestra el plan (dry-run) y termina en **verde**: **no se desplegó nada** |
| Secrets sí, variables incompletas | **Falla** listando lo que falta y **no escribe nada en n8n** |
| Todo configurado | Despliega: subflujo primero, luego el chatbot |

Probar sin esperar un push: *Actions* → *PC Express CI/CD* → *Run workflow* (marca `evaluar_ia` para medir Gemini). El despliegue solo corre en **push a `main`**.

## 5. Después del primer despliegue
- Los flujos quedan **inactivos**. Abre *PC Express - Chatbot* en n8n y actívalo (el bot de Telegram solo responde con el flujo activo). El subflujo no se activa.
- Si el despliegue falla con `401/403`: la API key es incorrecta o el plan no incluye API. `404`: `N8N_BASE_URL` mal escrita.
- Cada vez que el despliegue actualiza un flujo, **reemplaza sus nodos**; por eso las credenciales se inyectan desde la configuración (no se pierden).
- Verifica en n8n una ejecución real de punta a punta (mensaje de Telegram → fila en `log_consultas`).

## 6. Regla de oro al exportar flujos de n8n al repo
`n8n → Download` → guardar en `flows/` → `python scripts/anonymize_flow.py flows/<archivo>.json` → commit.
El repo es **público**: el anonimizador quita ids de tu hoja, de credenciales y de workflows, `instanceId`, etc. El pipeline falla si detecta datos sin anonimizar.
