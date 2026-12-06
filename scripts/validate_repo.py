"""ETAPA 1 del pipeline: validación de estructura, JSON, prompts y secretos.

Uso:  python scripts/validate_repo.py
Sale con código 1 si hay algún error (esto detiene el pipeline).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import validators as v  # noqa: E402
from scripts.common import (  # noqa: E402
    DATA_DIR, FLOWS_DIR, PROMPTS_DIR, REQUIRED_DIRS, ROOT, SCHEMAS_DIR,
    find_secrets, load_categories, load_json, strict_mode,
)


def main() -> int:
    errors: list[str] = []
    ok: list[str] = []

    # 1. Estructura
    for d in REQUIRED_DIRS:
        if not (ROOT / d).is_dir():
            errors.append(f"Falta la carpeta obligatoria '{d}/'")
    ok.append("Estructura de carpetas")

    # 2. Todos los JSON del repo deben parsear
    for carpeta in (FLOWS_DIR, SCHEMAS_DIR, DATA_DIR):
        for path in sorted(carpeta.rglob("*.json")):
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                errors.append(f"JSON inválido en {path.relative_to(ROOT)}: {e}")
    ok.append("Sintaxis JSON")

    # 3. Flujos n8n
    flows = sorted(FLOWS_DIR.glob("*.json"))
    if not flows:
        errors.append("No hay ningún flujo en flows/*.json")
    for path in flows:
        try:
            wf = load_json(path)
        except json.JSONDecodeError:
            continue
        label = f"flows/{path.name}"
        errors += v.validate_flow(wf, label)
        if strict_mode():
            errors += v.validate_flow_strict(wf, path.read_text(encoding="utf-8"), label)
    ok.append(f"Flujos n8n ({len(flows)})")

    # 4. Prompts
    sp = PROMPTS_DIR / "system_prompt.md"
    cp = PROMPTS_DIR / "classifier_prompt.md"
    for path in (sp, cp):
        if not path.exists():
            errors.append(f"Falta prompts/{path.name}")
    if sp.exists():
        errors += v.validate_system_prompt(sp.read_text(encoding="utf-8"))
    if cp.exists():
        errors += v.validate_classifier_prompt(cp.read_text(encoding="utf-8"), load_categories())
    ok.append("Prompts")

    # 5. Secretos
    for archivo, tipo in find_secrets():
        errors.append(f"POSIBLE SECRETO ({tipo}) en {archivo}")
    ok.append("Escaneo de secretos")

    print("=== Validación del repositorio ===")
    print(f"Modo estricto: {'SI' if strict_mode() else 'no'}")
    for item in ok:
        print(f"  revisado: {item}")
    if errors:
        print(f"\nFALLÓ: {len(errors)} problema(s)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nOK: el repositorio es válido")
    return 0


if __name__ == "__main__":
    sys.exit(main())
