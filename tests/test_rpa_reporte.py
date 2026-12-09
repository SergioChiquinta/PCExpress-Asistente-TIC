"""Pruebas del validador del reporte de Power Automate (rpa/validar_reporte.py)."""
import pytest
from openpyxl import Workbook

from rpa import validar_reporte as vr
from rpa.referencia_reporte import leer_csv, resumen_diario
from scripts.common import SAMPLES_DIR


@pytest.fixture
def ref():
    return resumen_diario(leer_csv(SAMPLES_DIR / "log_consultas.csv"), leer_csv(SAMPLES_DIR / "tickets.csv"),
                          leer_csv(SAMPLES_DIR / "catalogo.csv"), "2026-12-07")


def _excel(path, ref, **cambios):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen"
    ws.append(["Indicador", "Valor"])
    datos = {"Fecha": "2026-12-07", "Total de consultas": ref["total_consultas"],
             "Derivadas a asesor": ref["derivadas_a_asesor"], "% derivadas": ref["pct_derivadas"],
             "Latencia promedio (ms)": ref["latencia_promedio_ms"], "Tickets pendientes": ref["tickets_pendientes"]}
    datos.update(cambios)
    for k, v in datos.items():
        ws.append([k, v])
    c = wb.create_sheet("Por categoria")
    c.append(["Categoria", "Consultas"])
    for k, v in ref["por_categoria"].items():
        c.append([k, v])
    s = wb.create_sheet("Stock bajo")
    s.append(["Producto", "Stock", "Stock minimo"])
    for p in ref["productos_stock_bajo"]:
        s.append([p, 0, 1])
    wb.save(path)
    return path


def test_reporte_correcto_pasa_estructura_y_valores(tmp_path, ref):
    f = _excel(tmp_path / "ok.xlsx", ref)
    assert vr.validar_estructura(f) == []
    assert vr.validar_valores(f, ref) == []


def test_detecta_valor_incorrecto(tmp_path, ref):
    f = _excel(tmp_path / "mal.xlsx", ref, **{"Total de consultas": 99})
    assert any("Total de consultas" in e for e in vr.validar_valores(f, ref))


def test_detecta_hoja_faltante(tmp_path, ref):
    f = _excel(tmp_path / "x.xlsx", ref)
    from openpyxl import load_workbook
    wb = load_workbook(f)
    del wb["Stock bajo"]
    wb.save(f)
    assert any("Stock bajo" in e for e in vr.validar_estructura(f))
