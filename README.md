# PC Express - Asistente de Soporte Técnico Automatizado

Proyecto Final - Herramientas de Desarrollo Profesional TIC (UTP, Ciclo X).
Solución que integra **chatbot (n8n + Telegram)**, **IA generativa (Gemini)**, **RPA (Power Automate)** y **CI/CD (GitHub Actions)**.

> PC Express es un negocio **ficticio**; los datos son de demostración.

## Arquitectura

```
Cliente (Telegram)
     │
     ▼
 n8n Cloud ──► Gemini (clasifica, responde con reglas, function calling)
     │             ├──► Google Sheets  (catálogo, FAQ, log_consultas, tickets, citas)
     │             └──► Google Calendar (citas)
     ▼
 Power Automate ──► lee Sheets ──► Excel diario ──► correo
 GitHub Actions ──► valida ──► prueba ──► despliega flujos a n8n por API
```

## Estructura del repositorio

| Carpeta | Contenido | Dueño |
|---|---|---|
| `flows/` | Flujos de n8n anonimizados (`pcexpress_chatbot.json`, `pc_express_modulo_2_ia.json`; `dev/` no se despliega) | Integrantes 1 y 2 |
| `prompts/`, `schemas/` | Prompts y funciones de la IA. **Se derivan del flujo** (`scripts/sync_prompts.py`) | Integrante 2 |
| `rpa/` | Power Automate: especificación del reporte, validador, capturas, referencia en Python | Integrante 3 |
| `data/` | Contrato de datos, CSV de ejemplo, datasets de IA (principal y holdout) | Todos |
| `tests/` | Pruebas automáticas (pytest) | Integrante 4 |
| `scripts/` | Validación, despliegue a n8n, diagnóstico, anonimizador, métricas de IA, informe | Integrante 4 |
| `docs/` | Guías, configuración, **informe por secciones**, evidencias de métricas | Todos |
| `.github/workflows/` | Pipeline CI/CD | Integrante 4 |

## Inicio rápido (local)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/validate_repo.py          # Etapa 1: validación
pytest                                   # Etapa 2: pruebas
python scripts/deploy_n8n.py --dry-run   # Etapa 3 simulada: orden de despliegue y configuración pendiente
```
Para desplegar a n8n o medir la IA hacen falta variables: **[`docs/configuracion.md`](docs/configuracion.md)** (cómo obtenerlas, `.env`, GitHub Secrets/Variables).

## Pipeline CI/CD (`.github/workflows/ci-cd.yml`)

1. **Validación**: estructura, JSON de flujos, **privacidad** (sin ids reales de tu instancia), prompts **sincronizados con el flujo**, sin secretos.
2. **Pruebas**: `pytest` (flujos, contrato de datos, prompts, esquemas, dataset, despliegue, herramientas, reporte RPA).
3. **Despliegue**: crea/actualiza en n8n por API REST — subflujo primero, sustituye marcadores, inyecta credenciales. **Solo en push a `main` y solo si las pruebas pasan.** Si falta configuración, **se niega a desplegar** (no sobrescribe n8n).
- *(manual)* **Evaluación de IA**: mide precisión y latencia de Gemini.

Detalle y cómo demostrarlo en el video: [`docs/pipeline.md`](docs/pipeline.md).

> ⚠️ **La API de n8n no está disponible en el free trial de n8n Cloud** (sí en planes de pago y self-hosted).

## Equipo y guía de trabajo
[`docs/00_GUIA_EQUIPO.md`](docs/00_GUIA_EQUIPO.md)
