"""Anonimiza flujos exportados de n8n antes de subirlos al repositorio (que es PÚBLICO).

Un export de n8n trae datos de TU instancia: id del Google Sheet, ids de credenciales y de
workflows, instanceId, ids de webhook, etc. Este script los reemplaza por marcadores
REEMPLAZAR_* que scripts/deploy_n8n.py vuelve a rellenar al desplegar (con .env / GitHub Variables).

Uso:
  python scripts/anonymize_flow.py flows/mi_flujo.json            # anonimiza en el sitio
  python scripts/anonymize_flow.py --check                        # revisa flows/*.json (sin modificar)
  python scripts/anonymize_flow.py --check flows/dev/*.json

Flujo de trabajo del equipo:  n8n > Download  ->  guardar en flows/  ->  este script  ->  commit.
Antes de anonimizar, `python scripts/extract_ids.py <export>` te muestra los valores para tu .env.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import flow_files  # noqa: E402

TOP_LEVEL_DROP = ("id", "versionId", "meta", "pinData", "tags", "nodeGroups", "staticData", "shared")
TOKENS = {
    "sheets": "REEMPLAZAR_ID_GOOGLE_SHEETS",
    "sheet_tab": "REEMPLAZAR_HOJA",
    "calendar": "REEMPLAZAR_ID_CALENDARIO",
    "data_table": "REEMPLAZAR_ID_DATA_TABLE",
    "workflow": "REEMPLAZAR_ID_WORKFLOW",
    "credential": "REEMPLAZAR_ID_CREDENCIAL",
}


def _is_token(v) -> bool:
    return isinstance(v, str) and v.startswith("REEMPLAZAR")


def _scrub_rl(rl, token: str, keep_name: bool = True) -> None:
    if not isinstance(rl, dict):
        return
    if not _is_token(rl.get("value")):
        rl["value"] = token
    rl.pop("cachedResultUrl", None)
    if not keep_name:
        rl.pop("cachedResultName", None)


def anonymize(wf: dict) -> dict:
    for key in TOP_LEVEL_DROP:
        wf.pop(key, None)
    wf["active"] = False
    for node in wf.get("nodes", []):
        node.pop("webhookId", None)
        tipo, params = node.get("type", ""), node.get("parameters", {})
        if tipo.endswith(".googleSheets"):
            _scrub_rl(params.get("documentId"), TOKENS["sheets"], keep_name=False)
            tab = params.get("sheetName")
            if isinstance(tab, dict):
                if tab.get("mode") == "name":      # el nombre de la pestaña no es sensible
                    tab.pop("cachedResultUrl", None)
                else:                              # modo lista: el valor es un gid; se pasa a marcador
                    if tab.get("cachedResultName") and not _is_token(tab.get("value")):
                        tab["value"] = TOKENS["sheet_tab"]
                    tab.pop("cachedResultUrl", None)
        elif tipo.endswith(".googleCalendar"):
            _scrub_rl(params.get("calendar"), TOKENS["calendar"], keep_name=False)
        elif tipo.endswith(".dataTable"):
            _scrub_rl(params.get("dataTableId"), TOKENS["data_table"])
        elif tipo.endswith(".executeWorkflow"):
            _scrub_rl(params.get("workflowId"), TOKENS["workflow"])
        creds = node.get("credentials")
        if isinstance(creds, dict):
            for ctype, ref in creds.items():
                if isinstance(ref, dict):
                    ref["id"] = TOKENS["credential"]
                    ref["name"] = ctype
    return wf


def find_leaks(wf: dict) -> list[str]:
    """Datos de instancia que NO deberían estar en un flujo versionado."""
    leaks: list[str] = []
    for key in ("id", "versionId", "meta"):
        if key in wf:
            leaks.append(f"clave de nivel superior '{key}' (identifica tu instancia)")
    if wf.get("pinData"):
        leaks.append("'pinData' con datos fijados (puede contener mensajes reales)")
    for node in wf.get("nodes", []):
        nm, tipo, params = node.get("name", "?"), node.get("type", ""), node.get("parameters", {})
        if node.get("webhookId"):
            leaks.append(f"nodo '{nm}': webhookId")
        checks = []
        if tipo.endswith(".googleSheets"):
            checks.append(("documentId", params.get("documentId")))
        elif tipo.endswith(".googleCalendar"):
            checks.append(("calendar", params.get("calendar")))
        elif tipo.endswith(".dataTable"):
            checks.append(("dataTableId", params.get("dataTableId")))
        elif tipo.endswith(".executeWorkflow"):
            checks.append(("workflowId", params.get("workflowId")))
        for campo, rl in checks:
            if isinstance(rl, dict) and not _is_token(rl.get("value")):
                leaks.append(f"nodo '{nm}': '{campo}' tiene un id real (debe ser REEMPLAZAR_*)")
            if isinstance(rl, dict) and rl.get("cachedResultUrl"):
                leaks.append(f"nodo '{nm}': '{campo}' conserva cachedResultUrl")
        for ctype, ref in (node.get("credentials") or {}).items():
            if isinstance(ref, dict) and not _is_token(ref.get("id")):
                leaks.append(f"nodo '{nm}': credencial '{ctype}' con id real")
    return leaks


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="JSON a procesar (por defecto: flows/*.json y flows/dev/*.json)")
    ap.add_argument("--check", action="store_true", help="Solo revisar (exit 1 si hay datos de instancia)")
    args = ap.parse_args()
    files = [Path(f) for f in args.files] or flow_files(include_dev=True)
    if not files:
        print("No hay archivos que procesar")
        return 1
    bad = 0
    for path in files:
        wf = json.loads(path.read_text(encoding="utf-8"))
        if args.check:
            leaks = find_leaks(wf)
            bad += bool(leaks)
            print(f"{'LIMPIO ' if not leaks else 'FUGAS  '} {path}")
            for lk in leaks:
                print(f"    - {lk}")
        else:
            antes = len(find_leaks(wf))
            path.write_text(json.dumps(anonymize(wf), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"anonimizado {path} ({antes} fuga(s) corregida(s))")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
