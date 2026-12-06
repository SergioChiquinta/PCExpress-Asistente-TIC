"""Consolida docs/informe/*.md en docs/informe_final.md y mide el avance.

Cada sección pendiente contiene marcadores  TODO[I1] ... TODO[I4]  (I = integrante).
Uso:
  python scripts/build_informe.py            # construye docs/informe_final.md
  python scripts/build_informe.py --check    # solo muestra el avance (con STRICT_MODE falla si quedan TODO)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import INFORME_DIR, ROOT, strict_mode  # noqa: E402

TODO_RE = re.compile(r"TODO\[(I[1-4])\]")


def sections() -> list[Path]:
    return sorted(p for p in INFORME_DIR.glob("[0-9][0-9]_*.md"))


def progress() -> tuple[list[tuple[str, dict[str, int]]], int]:
    rows, total = [], 0
    for p in sections():
        counts: dict[str, int] = {}
        for who in TODO_RE.findall(p.read_text(encoding="utf-8")):
            counts[who] = counts.get(who, 0) + 1
        total += sum(counts.values())
        rows.append((p.name, counts))
    return rows, total


def main() -> int:
    check = "--check" in sys.argv
    rows, pendientes = progress()
    print("=== Avance del informe ===")
    for nombre, counts in rows:
        estado = "completo" if not counts else "pendiente: " + ", ".join(f"{k} x{n}" for k, n in sorted(counts.items()))
        print(f"  {nombre:<32} {estado}")
    print(f"\nTODO pendientes: {pendientes} | secciones: {len(rows)}")

    if not check:
        out = ROOT / "docs" / "informe_final.md"
        out.write_text("\n\n".join(p.read_text(encoding="utf-8").strip() for p in sections()) + "\n", encoding="utf-8")
        print(f"Generado: {out.relative_to(ROOT)}")

    if strict_mode() and pendientes:
        print("STRICT_MODE: el informe aún tiene TODO pendientes", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
