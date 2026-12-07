"""Pruebas de los flujos de n8n (flows/*.json)."""
import copy

import pytest

from scripts import validators as v
from scripts.common import FLOWS_DIR, load_json, strict_mode

FLOW_FILES = sorted(FLOWS_DIR.glob("*.json"))


def test_existe_al_menos_un_flujo():
    assert FLOW_FILES, "flows/ no contiene ningún .json"


@pytest.mark.parametrize("path", FLOW_FILES, ids=lambda p: p.name)
def test_flujo_valido(path):
    assert v.validate_flow(load_json(path), path.name) == []


@pytest.mark.skipif(not strict_mode(), reason="solo con STRICT_MODE=true")
@pytest.mark.parametrize("path", FLOW_FILES, ids=lambda p: p.name)
def test_flujo_cumple_version_final(path):
    wf = load_json(path)
    assert v.validate_flow_strict(wf, path.read_text(encoding="utf-8"), path.name) == []


# ---- pruebas negativas: demuestran que el validador detecta errores reales
@pytest.fixture
def flujo_ok():
    return copy.deepcopy(load_json(FLOW_FILES[0]))


def test_detecta_conexion_a_nodo_inexistente(flujo_ok):
    conexion = next(
        destino
        for nodo in flujo_ok["connections"].values()
        for salida in nodo.get("main", [])
        for destino in salida
    )

    conexion["node"] = "NoExiste"

    assert any("inexistente" in e for e in v.validate_flow(flujo_ok))


def test_detecta_nombres_duplicados(flujo_ok):
    flujo_ok["nodes"][1]["name"] = flujo_ok["nodes"][0]["name"]
    assert any("duplicados" in e for e in v.validate_flow(flujo_ok))


def test_detecta_flujo_sin_trigger(flujo_ok):
    flujo_ok["nodes"] = [n for n in flujo_ok["nodes"] if "trigger" not in n["type"].lower()]
    flujo_ok["connections"] = {}
    assert any("disparador" in e for e in v.validate_flow(flujo_ok))


def test_detecta_clave_faltante(flujo_ok):
    del flujo_ok["connections"]
    assert any("connections" in e for e in v.validate_flow(flujo_ok))
