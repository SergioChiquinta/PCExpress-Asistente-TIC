"""Valida el Excel que genera el bot de Power Automate contra la especificación y la referencia.

Formato exigido: ver rpa/especificacion_reporte.md.
Uso:
  # 1) solo estructura (hojas y etiquetas) - lo ejecuta el pipeline en modo estricto
  python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx
  # 2) estructura + VALORES contra el cálculo de referencia sobre los mismos CSV de entrada
  python rpa/validar_reporte.py rpa/ejemplo_reporte.xlsx --datos local/csv --fecha 2026-12-07
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openpyxl import load_workbook  # noqa: E402

from rpa.referencia_reporte import leer_csv, resumen_diario  # noqa: E402

HOJA_RESUMEN, HOJA_CATEGORIAS, HOJA_STOCK = "Resumen", "Por categoria", "Stock bajo"
ETIQUETAS = ["Fecha", "Total de consultas", "Derivadas a asesor", "% derivadas",
             "Latencia promedio (ms)", "Tickets pendientes"]
ENCABEZADOS = {HOJA_CATEGORIAS: ["Categoria", "Consultas"], HOJA_STOCK: ["Producto", "Stock", "Stock minimo"]}


def _filas(ws) -> list[tuple]:
    return [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]


def validar_estructura(path: Path) -> list[str]:
    errs: list[str] = []
    wb = load_workbook(path, data_only=True)
    for hoja in (HOJA_RESUMEN, HOJA_CATEGORIAS, HOJA_STOCK):
        if hoja not in wb.sheetnames:
            errs.append(f"falta la hoja '{hoja}' (hojas presentes: {wb.sheetnames})")
    if errs:
        return errs
    etiquetas = [r[0] for r in _filas(wb[HOJA_RESUMEN])[1:]]
    for e in ETIQUETAS:
        if e not in etiquetas:
            errs.append(f"hoja '{HOJA_RESUMEN}': falta el indicador '{e}'")
    for hoja, esperado in ENCABEZADOS.items():
        filas = _filas(wb[hoja])
        cab = [c for c in (filas[0] if filas else ())][: len(esperado)]
        if cab != esperado:
            errs.append(f"hoja '{hoja}': encabezados {cab} != esperados {esperado}")
    return errs


def _num(x):
    try:
        return float(str(x).replace("%", "").replace(",", ".").strip())
    except (TypeError, ValueError):
        return None


def validar_valores(path: Path, ref: dict) -> list[str]:
    errs = validar_estructura(path)
    if errs:
        return errs
    wb = load_workbook(path, data_only=True)
    res = {r[0]: r[1] for r in _filas(wb[HOJA_RESUMEN])[1:]}
    esperado = {
        "Total de consultas": ref["total_consultas"], "Derivadas a asesor": ref["derivadas_a_asesor"],
        "% derivadas": ref["pct_derivadas"], "Latencia promedio (ms)": ref["latencia_promedio_ms"],
        "Tickets pendientes": ref["tickets_pendientes"],
    }
    for k, v in esperado.items():
        got = _num(res.get(k))
        if got is None or v is None or abs(got - float(v)) > 0.11:
            errs.append(f"'{k}': Excel={res.get(k)!r} referencia={v}")
    cats = {r[0]: _num(r[1]) for r in _filas(wb[HOJA_CATEGORIAS])[1:]}
    if {k: float(v) for k, v in ref["por_categoria"].items()} != {k: v for k, v in cats.items() if v}:
        errs.append(f"'Por categoria': Excel={cats} referencia={ref['por_categoria']}")
    stock = sorted(str(r[0]) for r in _filas(wb[HOJA_STOCK])[1:])
    if stock != ref["productos_stock_bajo"]:
        errs.append(f"'Stock bajo': Excel={stock} referencia={ref['productos_stock_bajo']}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--datos", help="Carpeta con log_consultas.csv, tickets.csv y catalogo.csv de ENTRADA")
    ap.add_argument("--fecha", help="YYYY-MM-DD")
    a = ap.parse_args()
    if a.datos:
        d = Path(a.datos)
        ref = resumen_diario(leer_csv(d / "log_consultas.csv"), leer_csv(d / "tickets.csv"),
                             leer_csv(d / "catalogo.csv"), a.fecha)
        errs = validar_valores(Path(a.xlsx), ref)
    else:
        errs = validar_estructura(Path(a.xlsx))
    if errs:
        print("EL REPORTE NO CUMPLE:")
        for e in errs:
            print(f"  - {e}")
        return 1
    print("OK: el reporte cumple" + (" (estructura y valores)" if a.datos else " (estructura)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
