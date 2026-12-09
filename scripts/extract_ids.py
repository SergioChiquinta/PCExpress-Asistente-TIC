"""Lee un flujo EXPORTADO de n8n (con tus ids reales) y muestra las líneas para tu .env.

Es la forma más fiable de obtener los ids: no hay que buscarlos en las URLs de n8n/Google.
Imprime solo en pantalla; NO escribe nada. Usa el export ANTES de anonimizarlo
(guárdalo en la carpeta local/, que está en .gitignore).

Uso:
  python scripts/extract_ids.py local/chatbot_export.json local/modulo2_export.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.deploy_n8n import (  # noqa: E402
    CREDENTIAL_RULES, ENV_CALENDAR_ID, ENV_DATA_TABLE_ID, ENV_SHEETS_ID, is_placeholder,
)


def extract(wf: dict) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}

    def add(key: str, value) -> None:
        if isinstance(value, str) and value and not is_placeholder(value):
            found.setdefault(key, set()).add(value)

    for node in wf.get("nodes", []):
        tipo, params = node.get("type", ""), node.get("parameters", {})
        if tipo.endswith(".googleSheets") and isinstance(params.get("documentId"), dict):
            add(ENV_SHEETS_ID, params["documentId"].get("value"))
        elif tipo.endswith(".googleCalendar") and isinstance(params.get("calendar"), dict):
            add(ENV_CALENDAR_ID, params["calendar"].get("value"))
        elif tipo.endswith(".dataTable") and isinstance(params.get("dataTableId"), dict):
            add(ENV_DATA_TABLE_ID, params["dataTableId"].get("value"))
        for env, ctype, matches in CREDENTIAL_RULES:
            ref = (node.get("credentials") or {}).get(ctype)
            if matches(node) and isinstance(ref, dict):
                add(env, ref.get("id"))
                if ref.get("name") != ctype:      # el anonimizador pone el tipo como nombre genérico
                    add(env.replace("_ID", "_NAME"), ref.get("name"))
    return found


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    total: dict[str, set[str]] = {}
    for f in argv:
        for k, vals in extract(json.loads(Path(f).read_text(encoding="utf-8"))).items():
            total.setdefault(k, set()).update(vals)
    if not total:
        print("No se encontraron ids reales (¿el export ya está anonimizado?).")
        return 1
    print("# Copia estas líneas a tu .env (y, las que no son secretos, a GitHub > Variables):")
    for k in sorted(total):
        vals = sorted(total[k])
        print(f"{k}={vals[0]}")
        if len(vals) > 1:
            print(f"#   AVISO: '{k}' tiene {len(vals)} valores distintos en los exports: {vals}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
