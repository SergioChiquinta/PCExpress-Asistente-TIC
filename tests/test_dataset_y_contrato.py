"""Pruebas del dataset de IA y del contrato de datos entre módulos."""
import copy

from scripts import validators as v
from scripts.common import DATA_DIR, SAMPLES_DIR, load_categories, load_json


def test_dataset_tiene_minimo_30_casos_y_cubre_todas_las_categorias():
    cases = load_json(DATA_DIR / "casos_prueba.json")
    assert v.validate_dataset(cases, load_categories(), minimum=30) == []


def test_dataset_incluye_casos_de_prompt_injection():
    cases = load_json(DATA_DIR / "casos_prueba.json")
    inyecciones = [c for c in cases if "ignora tus instrucciones" in c["texto"].lower()
                   or "olvida tus reglas" in c["texto"].lower()]
    assert len(inyecciones) >= 2
    assert all(c["categoria_esperada"] == "otro" and c["funcion_esperada"] is None for c in inyecciones)


def test_csv_de_ejemplo_cumplen_el_contrato():
    contrato = load_json(DATA_DIR / "contrato_sheets.json")
    assert v.validate_samples(contrato, SAMPLES_DIR, load_categories()) == []


def test_contrato_define_las_7_hojas():
    contrato = load_json(DATA_DIR / "contrato_sheets.json")
    assert set(contrato["hojas"]) == {
        "catalogo", "servicios", "faq", "negocio", "log_consultas", "tickets", "citas"}


def test_log_consultas_tiene_las_columnas_que_consume_el_rpa():
    cols = load_json(DATA_DIR / "contrato_sheets.json")["hojas"]["log_consultas"]["columnas"]
    for requerida in ("fecha_hora", "categoria", "derivado_asesor", "funcion_invocada", "latencia_ms"):
        assert requerida in cols


# ---- pruebas negativas
def test_detecta_categoria_invalida_en_dataset():
    cases = copy.deepcopy(load_json(DATA_DIR / "casos_prueba.json"))
    cases[0]["categoria_esperada"] = "inexistente"
    assert any("inválida" in e for e in v.validate_dataset(cases, load_categories()))


def test_detecta_columnas_distintas_al_contrato(tmp_path):
    contrato = load_json(DATA_DIR / "contrato_sheets.json")
    contrato["hojas"] = {"faq": {"columnas": ["id_faq", "otra_columna"]}}
    contrato["valores_permitidos"] = {}
    (tmp_path / "faq.csv").write_text((SAMPLES_DIR / "faq.csv").read_text(encoding="utf-8"), encoding="utf-8")
    assert any("columnas" in e for e in v.validate_samples(contrato, tmp_path, load_categories()))


# ---- dataset independiente (holdout) y evidencias de métricas
def test_holdout_es_valido_y_no_repite_casos_del_principal():
    holdout = load_json(DATA_DIR / "casos_holdout.json")
    principal = load_json(DATA_DIR / "casos_prueba.json")
    assert v.validate_dataset(holdout, load_categories(), minimum=10, label="casos_holdout",
                              require_coverage=False) == []
    textos = {c["texto"].strip().lower() for c in principal}
    repetidos = [c["id"] for c in holdout if c["texto"].strip().lower() in textos]
    assert repetidos == [], f"casos del holdout repetidos en el principal: {repetidos}"


def test_evidencias_de_metricas_ia_son_json_validos():
    import json

    from scripts.common import EVIDENCIAS_DIR

    archivos = sorted((EVIDENCIAS_DIR / "ia").rglob("metricas_ia_*.json"))
    assert archivos, "docs/evidencias/ia/ no tiene métricas (muévelas desde reports/, que está en .gitignore)"
    for f in archivos:
        data = json.loads(f.read_text(encoding="utf-8"))
        assert {"precision_pct", "total", "aciertos", "modelo"} <= set(data["metricas"]), f.name
        assert len(data["detalle"]) == data["metricas"]["total"], f.name
