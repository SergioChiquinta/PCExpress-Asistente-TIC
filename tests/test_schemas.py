"""Pruebas de los esquemas de function calling (schemas/*.json)."""
import copy

from scripts import validators as v
from scripts.common import SCHEMAS_DIR, load_categories, load_json


def _decls():
    return load_json(SCHEMAS_DIR / "function_declarations.json")


def test_declaraciones_validas():
    assert v.validate_function_declarations(_decls(), load_categories()) == []


def test_estan_las_tres_funciones_del_contrato():
    nombres = {d["name"] for d in _decls()["functionDeclarations"]}
    assert nombres == {"crear_ticket", "agendar_cita", "consultar_stock"}


def test_categorias_json_no_tiene_duplicados():
    cats = load_categories()
    assert len(cats) == len(set(cats))
    assert {"otro", "saludo", "cita", "stock"} <= set(cats)


def test_agendar_cita_exige_nombre_y_fecha():
    d = next(x for x in _decls()["functionDeclarations"] if x["name"] == "agendar_cita")
    assert {"servicio", "inicio_iso", "nombre_cliente", "chat_id"} <= set(d["parameters"]["required"])


def test_consultar_stock_es_de_solo_lectura_y_requiere_termino():
    d = next(x for x in _decls()["functionDeclarations"] if x["name"] == "consultar_stock")
    assert d["parameters"]["required"] == ["termino_busqueda"]


# ---- pruebas negativas
def test_rechaza_required_inexistente():
    data = copy.deepcopy(_decls())
    data["functionDeclarations"][0]["parameters"]["required"].append("campo_fantasma")
    assert any("campo_fantasma" in e for e in v.validate_function_declarations(data, load_categories()))


def test_rechaza_additional_properties():
    data = copy.deepcopy(_decls())
    data["functionDeclarations"][1]["parameters"]["additionalProperties"] = False
    assert any("additionalProperties" in e for e in v.validate_function_declarations(data, load_categories()))


def test_rechaza_categoria_de_ticket_fuera_del_contrato():
    data = copy.deepcopy(_decls())
    data["functionDeclarations"][0]["parameters"]["properties"]["categoria"]["enum"].append("inventada")
    assert any("inventada" in e for e in v.validate_function_declarations(data, load_categories()))
