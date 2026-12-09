"""Tests del validador de reportes RPA."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rpa import validar_reporte as vr  # noqa: E402


@pytest.fixture
def ref() -> dict:
    return {
        "fecha": "2026-12-07",
        "total_consultas": 8,
        "derivadas_a_asesor": 2,
        "pct_derivadas": 25.0,
        "latencia_promedio_ms": 1340.0,
        "tickets_pendientes": 2,
        "por_categoria": {"horario": 1, "precio": 1, "stock": 2, "reclamo": 1,
                          "soporte_tecnico": 1, "cita": 1, "otro": 1},
        "productos_stock_bajo": ["Memoria RAM DDR4 8GB 3200MHz",
                                 "SSD SATA 480GB"],
    }


def _excel(path: Path, ref: dict, **overrides) -> Path:
    """Reproduce el layout REAL de Power Automate:
       - Resumen: título fila 2, encabezados fila 3 (B..H), datos fila 4
       - PorCategoria: título fila 4, encabezados fila 5, datos desde fila 6
       - StockBajo: título fila 2, encabezados fila 3, datos desde fila 4
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"

    # --- Resumen ---
    ws["B2"] = "Resumen General"
    headers = ["fecha", "total_consultas", "derivadas_asesor",
               "pct_derivadas", "latencia_promedio_ms",
               "tickets_pendientes", "productos_stock_bajo"]
    for i, h in enumerate(headers, start=2):
        ws.cell(row=3, column=i, value=h)

    fila = {
        "fecha": ref["fecha"],
        "total_consultas": ref["total_consultas"],
        "derivadas_asesor": ref["derivadas_a_asesor"],
        "pct_derivadas": ref["pct_derivadas"],
        "latencia_promedio_ms": ref["latencia_promedio_ms"],
        "tickets_pendientes": ref["tickets_pendientes"],
        "productos_stock_bajo": len(ref["productos_stock_bajo"]),
    }
    fila.update(overrides)          # p.ej. total_consultas=99
    for i, h in enumerate(headers, start=2):
        ws.cell(row=4, column=i, value=fila[h])

    # --- PorCategoria ---
    ws2 = wb.create_sheet("PorCategoria")
    ws2["C4"] = "Filtracion por Categoria"
    ws2["C5"] = "categoria"
    ws2["D5"] = "cantidad"
    for r, (cat, n) in enumerate(ref["por_categoria"].items(), start=6):
        ws2.cell(row=r, column=3, value=cat)
        ws2.cell(row=r, column=4, value=n)

    # --- StockBajo ---
    ws3 = wb.create_sheet("StockBajo")
    ws3["C2"] = "RESUMEN DE PRODUCOS EN BAJO STOCK"
    for col, h in enumerate(
        ["id_producto", "categoria", "nombre", "stock", "stock_minimo"], start=3
    ):
        ws3.cell(row=3, column=col, value=h)
    for r, nombre in enumerate(ref["productos_stock_bajo"], start=4):
        ws3.cell(row=r, column=3, value=f"P{r:03d}")
        ws3.cell(row=r, column=4, value="x")
        ws3.cell(row=r, column=5, value=nombre)
        ws3.cell(row=r, column=6, value=0)
        ws3.cell(row=r, column=7, value=5)

    wb.save(path)
    return path


def test_reporte_correcto_pasa_estructura_y_valores(tmp_path, ref):
    f = _excel(tmp_path / "ok.xlsx", ref)
    assert vr.validar_estructura(f) == []
    assert vr.validar_valores(f, ref) == []


def test_detecta_valor_incorrecto(tmp_path, ref):
    f = _excel(tmp_path / "mal.xlsx", ref, total_consultas=99)
    errores = vr.validar_valores(f, ref)
    assert any("Total de consultas" in e for e in errores), errores


def test_detecta_hoja_faltante(tmp_path, ref):
    f = _excel(tmp_path / "x.xlsx", ref)
    wb = load_workbook(f)
    del wb["StockBajo"]
    wb.save(f)
    errores = vr.validar_estructura(f)
    assert any("StockBajo" in e for e in errores), errores
    