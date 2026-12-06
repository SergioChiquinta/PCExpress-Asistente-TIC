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
| `flows/` | Flujos de n8n exportados (`.json`) | Integrante 1 |
| `prompts/` | Prompt de sistema y de clasificación | Integrante 2 |
| `schemas/` | Declaración de funciones (function calling) y categorías | Integrante 2 |
| `rpa/` | Flujo de Power Automate + evidencias + referencia en Python | Integrante 3 |
| `data/` | Contrato de datos, CSV de ejemplo, dataset de 32 casos de IA | Todos |
| `tests/` | Pruebas automáticas (pytest) | Integrante 4 |
| `scripts/` | Validación, despliegue a n8n, métricas de IA, reporte, informe | Integrante 4 |
| `docs/` | Guía del equipo, arquitectura, **informe por secciones** | Todos |
| `.github/workflows/` | Pipeline CI/CD | Integrante 4 |

## Inicio rápido (local)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell)  |  source .venv/bin/activate (Linux/Mac)
pip install -r requirements.txt
python scripts/validate_repo.py   # Etapa 1: validación
pytest                            # Etapa 2: pruebas
python scripts/deploy_n8n.py --dry-run   # Etapa 3 simulada (sin llamar a n8n)
python scripts/build_informe.py   # avance del informe + docs/informe_final.md
```

## Pipeline CI/CD (`.github/workflows/ci-cd.yml`)

1. **Validación**: estructura, JSON de flujos, prompts, ausencia de secretos.
2. **Pruebas**: `pytest` (flujos, prompts, esquemas, dataset, contrato de datos, scripts).
3. **Despliegue**: crea/actualiza los flujos en n8n por su API REST. **Solo corre si las pruebas pasan** y el push es a `main`.

Más detalle y cómo demostrarlo en el video: [`docs/pipeline.md`](docs/pipeline.md).

### GitHub Secrets / Variables necesarios
(Repo → Settings → Secrets and variables → Actions)

| Nombre | Tipo | Uso |
|---|---|---|
| `N8N_BASE_URL` | Secret | `https://TU-INSTANCIA.app.n8n.cloud` |
| `N8N_API_KEY` | Secret | n8n → Settings → n8n API |
| `GEMINI_API_KEY` | Secret | Evaluación de IA (opcional, manual) |
| `GEMINI_MODEL` | Variable (opcional) | Por defecto `gemini-3.5-flash` |

> ⚠️ **La API de n8n no está disponible en el free trial de n8n Cloud** (sí en Starter/Pro/Enterprise y en self-hosted). Verificar antes de comprometerse con el despliegue real.

## Equipo y guía de trabajo

Ver [`docs/00_GUIA_EQUIPO.md`](docs/00_GUIA_EQUIPO.md).
