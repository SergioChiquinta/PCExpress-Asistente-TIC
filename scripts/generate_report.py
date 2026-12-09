"""Genera el reporte de resultados del pipeline (Markdown) a partir de reports/*.

Lee (si existen): reports/junit.xml, reports/deploy_result.json, reports/metricas_ia_*.json
Escribe: reports/reporte_pipeline.md y lo añade a $GITHUB_STEP_SUMMARY (pestaña Summary del run).
"""
from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import REPORTS_DIR  # noqa: E402


def parse_junit(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    tot = fail = err = skip = 0
    fallos: list[str] = []
    for s in suites:
        tot += int(s.get("tests", 0))
        fail += int(s.get("failures", 0))
        err += int(s.get("errors", 0))
        skip += int(s.get("skipped", 0))
        for case in s.iter("testcase"):
            if case.find("failure") is not None or case.find("error") is not None:
                fallos.append(f"{case.get('classname', '')}::{case.get('name', '')}")
    return {"total": tot, "fallidas": fail + err, "omitidas": skip,
            "pasaron": tot - fail - err - skip, "fallos": fallos}


def build_report(reports_dir: Path = REPORTS_DIR) -> str:
    lines = ["# Reporte del pipeline CI/CD - PC Express", ""]
    lines.append(f"- Fecha (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}")
    if os.getenv("GITHUB_SHA"):
        lines.append(f"- Commit: `{os.environ['GITHUB_SHA'][:7]}`")
    if os.getenv("GITHUB_RUN_ID"):
        lines.append(f"- Run: {os.environ['GITHUB_RUN_ID']}")
    lines.append("")

    junit = reports_dir / "junit.xml"
    if junit.exists():
        r = parse_junit(junit)
        estado = "APROBADO" if r["fallidas"] == 0 else "FALLÓ"
        lines += ["## Pruebas automáticas", "",
                  f"**{estado}** - {r['pasaron']}/{r['total']} pasaron, {r['fallidas']} fallidas, {r['omitidas']} omitidas", ""]
        if r["fallos"]:
            lines += ["Pruebas fallidas:"] + [f"- `{f}`" for f in r["fallos"]] + [""]

    deploy = reports_dir / "deploy_result.json"
    if deploy.exists():
        items = json.loads(deploy.read_text(encoding="utf-8"))
        lines += ["## Despliegue en n8n", "", "| Flujo | Acción | ID |", "|---|---|---|"]
        lines += [f"| {i['nombre']} | {i['accion']} | {i['id']} |" for i in items]
        lines.append("")

    for m in sorted(reports_dir.glob("metricas_ia_*.json")):
        met = json.loads(m.read_text(encoding="utf-8"))["metricas"]
        lines += [f"## Métricas de IA ({met['modo']}, dataset {met.get('dataset', 'principal')})", "",
                  f"- Modelo: `{met['modelo']}`",
                  f"- Precisión: **{met['precision_pct']}%** ({met['aciertos']}/{met['total']})",
                  f"- Latencia promedio: {met['latencia_promedio_ms']} ms", ""]

    if len(lines) <= 6:
        lines.append("_Sin datos de pruebas ni de despliegue en esta ejecución._")
    return "\n".join(lines) + "\n"


def main() -> int:
    REPORTS_DIR.mkdir(exist_ok=True)
    text = build_report()
    (REPORTS_DIR / "reporte_pipeline.md").write_text(text, encoding="utf-8")
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
