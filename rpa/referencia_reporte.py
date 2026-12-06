"""Referencia en Python del reporte diario.

NO reemplaza a Power Automate: sirve para VALIDAR que el reporte del bot de
Power Automate (Integrante 3) coincide con el cálculo esperado, y para tener
una prueba automática de las reglas del reporte.

Uso:
  python rpa/referencia_reporte.py --datos data/ejemplos --fecha 2026-12-07
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def leer_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def resumen_diario(log: list[dict], tickets: list[dict], catalogo: list[dict], fecha: str | None = None) -> dict:
    filas = [r for r in log if not fecha or r["fecha_hora"].startswith(fecha)]
    por_categoria = dict(Counter(r["categoria"] for r in filas))
    derivadas = sum(1 for r in filas if r["derivado_asesor"].strip().upper() == "TRUE")
    lat = [int(r["latencia_ms"]) for r in filas if r["latencia_ms"].strip()]
    return {
        "fecha": fecha,
        "total_consultas": len(filas),
        "por_categoria": por_categoria,
        "derivadas_a_asesor": derivadas,
        "pct_derivadas": round(100 * derivadas / len(filas), 1) if filas else 0.0,
        "latencia_promedio_ms": round(sum(lat) / len(lat), 1) if lat else None,
        "tickets_pendientes": sum(1 for t in tickets if t["estado"] != "cerrado"),
        "productos_stock_bajo": sorted(
            p["nombre"] for p in catalogo if int(p["stock"]) <= int(p["stock_minimo"])
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--datos", default="data/ejemplos")
    ap.add_argument("--fecha", default=None, help="YYYY-MM-DD")
    args = ap.parse_args()
    d = Path(args.datos)
    res = resumen_diario(leer_csv(d / "log_consultas.csv"), leer_csv(d / "tickets.csv"),
                         leer_csv(d / "catalogo.csv"), args.fecha)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
