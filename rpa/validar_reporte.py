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
from unicodedata import normalize

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openpyxl import load_workbook  # noqa: E402

from rpa.referencia_reporte import leer_csv, resumen_diario  # noqa: E402

HOJA_RESUMEN, HOJA_CATEGORIAS, HOJA_STOCK = "Resumen", "PorCategoria", "StockBajo"

# ---------------------------------------------------------------------------
# Alias de encabezados: nombre canónico -> variantes aceptadas
# ---------------------------------------------------------------------------
ALIAS_RESUMEN = {
    "Fecha":                  ["fecha"],
    "Total de consultas":     ["total_consultas", "total de consultas"],
    "Derivadas a asesor":     ["derivadas_asesor", "derivadas a asesor"],
    "% derivadas":            ["pct_derivadas", "% derivadas", "porcentaje_derivadas"],
    "Latencia promedio (ms)": ["latencia_promedio_ms", "latencia promedio (ms)"],
    "Tickets pendientes":     ["tickets_pendientes", "tickets pendientes"],
    "Productos stock bajo":   ["productos_stock_bajo", "productos stock bajo"],
}
ALIAS_CATEGORIAS = {
    "Categoria": ["categoria", "categoría"],
    "Consultas": ["cantidad", "consultas"],
}
ALIAS_STOCK = {
    "Producto":     ["nombre", "producto", "nombre_producto"],
    "Stock":        ["stock", "stock_actual"],
    "Stock minimo": ["stock_minimo", "stock mínimo", "minimo"],
}

# Indicadores que obligatoriamente deben estar en la hoja Resumen
REQUERIDOS_RESUMEN = [
    "Fecha", "Total de consultas", "Derivadas a asesor",
    "% derivadas", "Latencia promedio (ms)", "Tickets pendientes",
]


# ---------------------------------------------------------------------------
# Utilidades de normalización y búsqueda de encabezados
# ---------------------------------------------------------------------------
def _norm(s) -> str:
    """Minúsculas, sin acentos, sin guiones bajos, espacios colapsados."""
    s = normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(s.lower().replace("_", " ").split())


def _alias_norm(mapa):
    return {canon: {_norm(a) for a in variantes} for canon, variantes in mapa.items()}


def _localizar_encabezados(ws, alias_map):
    """
    Recorre toda la hoja y devuelve:
      - ubic: {canónico: (fila, columna)} de la fila con más coincidencias
      - score: número de encabezados encontrados en esa fila
    """
    alias_norm = _alias_norm(alias_map)
    mejor_ubic, mejor_score = {}, 0
    for fila in ws.iter_rows():
        encontrados = {}
        for celda in fila:
            if celda.value is None:
                continue
            v = _norm(celda.value)
            for canon, variantes in alias_norm.items():
                if canon not in encontrados and v in variantes:
                    encontrados[canon] = (celda.row, celda.column)
        if len(encontrados) > mejor_score:
            mejor_ubic, mejor_score = encontrados, len(encontrados)
        if mejor_score == len(alias_norm):
            break
    return mejor_ubic, mejor_score


def _fila_datos(ws, fila_encabezado):
    """Devuelve la primera fila con algún valor no vacío después del encabezado."""
    for fila in ws.iter_rows(min_row=fila_encabezado + 1, values_only=True):
        if any(c is not None for c in fila):
            return fila
    return None


# ---------------------------------------------------------------------------
# Validación de estructura
# ---------------------------------------------------------------------------
def validar_estructura(path: Path) -> list[str]:
    errs: list[str] = []
    wb = load_workbook(path, data_only=True)

    for hoja in (HOJA_RESUMEN, HOJA_CATEGORIAS, HOJA_STOCK):
        if hoja not in wb.sheetnames:
            errs.append(f"falta la hoja '{hoja}' (hojas presentes: {wb.sheetnames})")
    if errs:
        return errs

    # --- Resumen ---
    ubic_res, score_res = _localizar_encabezados(wb[HOJA_RESUMEN], ALIAS_RESUMEN)
    faltan_res = [k for k in REQUERIDOS_RESUMEN if k not in ubic_res]
    if faltan_res:
        errs.append(f"hoja '{HOJA_RESUMEN}': faltan los indicadores {faltan_res}")

    # --- PorCategoria ---
    ubic_cat, score_cat = _localizar_encabezados(wb[HOJA_CATEGORIAS], ALIAS_CATEGORIAS)
    if score_cat < len(ALIAS_CATEGORIAS):
        faltan = sorted(set(ALIAS_CATEGORIAS) - set(ubic_cat))
        errs.append(f"hoja '{HOJA_CATEGORIAS}': faltan encabezados {faltan}")

    # --- StockBajo ---
    ubic_stock, score_stock = _localizar_encabezados(wb[HOJA_STOCK], ALIAS_STOCK)
    if score_stock < len(ALIAS_STOCK):
        faltan = sorted(set(ALIAS_STOCK) - set(ubic_stock))
        errs.append(f"hoja '{HOJA_STOCK}': faltan encabezados {faltan}")

    return errs


# ---------------------------------------------------------------------------
# Validación de valores
# ---------------------------------------------------------------------------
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

    # ---------- Resumen ----------
    ws_res = wb[HOJA_RESUMEN]
    ubic_res, _ = _localizar_encabezados(ws_res, ALIAS_RESUMEN)
    fila_res = _fila_datos(ws_res, min(r for r, _ in ubic_res.values()))

    if fila_res is None:
        errs.append("hoja 'Resumen': no hay fila de datos")
    else:
        def valor_res(canon):
            _, col = ubic_res[canon]
            return fila_res[col - 1]  # openpyxl es 1-based en celdas, pero iter_rows devuelve 0-based

        esperado = {
            "Total de consultas":     ref["total_consultas"],
            "Derivadas a asesor":     ref["derivadas_a_asesor"],
            "% derivadas":            ref["pct_derivadas"],
            "Latencia promedio (ms)": ref["latencia_promedio_ms"],
            "Tickets pendientes":     ref["tickets_pendientes"],
        }
        for k, v in esperado.items():
            got = _num(valor_res(k))
            if got is None or v is None or abs(got - float(v)) > 0.11:
                errs.append(f"'{k}': Excel={valor_res(k)!r} referencia={v}")

    # ---------- PorCategoria ----------
    ws_cat = wb[HOJA_CATEGORIAS]
    ubic_cat, _ = _localizar_encabezados(ws_cat, ALIAS_CATEGORIAS)
    fila_cab_cat = min(r for r, _ in ubic_cat.values())
    cats = {}
    for fila in ws_cat.iter_rows(min_row=fila_cab_cat + 1, values_only=True):
        if not any(c is not None for c in fila):
            continue
        cat = fila[ubic_cat["Categoria"][1] - 1]
        cant = _num(fila[ubic_cat["Consultas"][1] - 1])
        if cat is not None and cant is not None and cant != 0:
            cats[str(cat)] = cant
    ref_cats = {str(k): float(v) for k, v in ref["por_categoria"].items() if float(v) != 0}
    if cats != ref_cats:
        errs.append(f"'PorCategoria': Excel={cats} referencia={ref_cats}")

    # ---------- StockBajo ----------
    ws_stock = wb[HOJA_STOCK]
    ubic_stock, _ = _localizar_encabezados(ws_stock, ALIAS_STOCK)
    fila_cab_stock = min(r for r, _ in ubic_stock.values())
    productos = []
    for fila in ws_stock.iter_rows(min_row=fila_cab_stock + 1, values_only=True):
        if not any(c is not None for c in fila):
            continue
        nombre = fila[ubic_stock["Producto"][1] - 1]
        if nombre is not None:
            productos.append(str(nombre))
    if sorted(productos) != sorted(ref["productos_stock_bajo"]):
        errs.append(f"'StockBajo': Excel={sorted(productos)} referencia={sorted(ref['productos_stock_bajo'])}")

    return errs


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("xlsx")
    ap.add_argument("--datos", help="Carpeta con log_consultas.csv, tickets.csv y catalogo.csv de ENTRADA")
    ap.add_argument("--fecha", help="YYYY-MM-DD")
    a = ap.parse_args()

    if a.datos:
        d = Path(a.datos)
        ref = resumen_diario(
            leer_csv(d / "log_consultas.csv"),
            leer_csv(d / "tickets.csv"),
            leer_csv(d / "catalogo.csv"),
            a.fecha,
        )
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