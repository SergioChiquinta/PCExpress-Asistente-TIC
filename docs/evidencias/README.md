# docs/evidencias/

Evidencias **versionadas** del proyecto (la carpeta `reports/` está en `.gitignore` porque se regenera en cada ejecución).

| Carpeta | Contenido | Cómo se usa |
|---|---|---|
| `ia/base_m2/` y `ia/` | JSON de métricas de `scripts/evaluate_ai.py` (clasificación y funciones, dataset principal y holdout) | Fuente de las cifras de la sección 5.3 del informe. Nombre: `metricas_ia_<modo>[_holdout].json` |

**Medir y guardar una medición nueva**
```bash
python scripts/evaluate_ai.py --mode clasificacion            # escribe en reports/
python scripts/evaluate_ai.py --mode funciones --holdout
copy reports\metricas_ia_*.json docs\evidencias\ia\            # Windows (cp en Linux/Mac)
```
Antes de sobrescribir la línea base del Módulo 2, copia los JSON actuales a una subcarpeta (`ia/base_m2/`) para poder mostrar el **antes/después**.

> `funcion_esperada` de los casos de cita (25-27) mide si el **modelo** pide `agendar_cita`; la confirmación real del cliente la exige el flujo de n8n (guardrail), que esta evaluación no ejecuta.
