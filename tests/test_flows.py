"""Pruebas de los flujos de n8n: estructura, privacidad y versión final."""
import copy

import pytest

from scripts import validators as v
from scripts.anonymize_flow import anonymize, find_leaks
from scripts.common import CHATBOT_FLOW, M2_FLOW, M2_FLOW_NAME, flow_files, load_json, strict_mode

TODOS = flow_files(include_dev=True)
PRODUCCION = flow_files()


def test_hay_flujos_de_produccion():
    assert {p.name for p in PRODUCCION} >= {M2_FLOW.name}


@pytest.mark.parametrize("path", TODOS, ids=lambda p: p.name)
def test_flujo_valido(path):
    assert v.validate_flow(load_json(path), path.name) == []


@pytest.mark.parametrize("path", TODOS, ids=lambda p: p.name)
def test_flujo_sin_datos_de_instancia(path):
    """El repo es público: ids de Sheets/credenciales/workflows deben ser marcadores REEMPLAZAR_*."""
    assert find_leaks(load_json(path)) == []


@pytest.mark.skipif(not strict_mode(), reason="solo con STRICT_MODE=true")
def test_version_final_de_los_flujos():
    cargados = {p.name: (load_json(p), p.read_text(encoding="utf-8")) for p in PRODUCCION}
    assert v.validate_repo_strict(cargados) == []


def test_el_chatbot_invoca_al_subflujo_del_modulo_2_por_nombre():
    if not CHATBOT_FLOW.exists():
        pytest.skip("aún no existe flows/pcexpress_chatbot.json")
    wf = load_json(CHATBOT_FLOW)
    destinos = [n["parameters"]["workflowId"]["cachedResultName"] for n in wf["nodes"]
                if n["type"].endswith("executeWorkflow")]
    assert M2_FLOW_NAME in destinos


# ---- pruebas negativas: demuestran que los validadores detectan errores reales
@pytest.fixture
def flujo_ok():
    return copy.deepcopy(load_json(M2_FLOW))


def test_detecta_conexion_a_nodo_inexistente(flujo_ok):
    destino = next(d for nodo in flujo_ok["connections"].values() for salida in nodo.get("main", []) for d in salida)
    destino["node"] = "NoExiste"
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


def test_detecta_id_real_de_google_sheets(flujo_ok):
    nodo = next(n for n in flujo_ok["nodes"] if n["type"].endswith("googleSheets"))
    nodo["parameters"]["documentId"] = {"__rl": True, "mode": "id", "value": "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"}
    assert any("id real" in e for e in find_leaks(flujo_ok))


def test_anonymize_limpia_un_export_con_datos_de_instancia(flujo_ok):
    flujo_ok["id"], flujo_ok["meta"] = "abc123", {"instanceId": "x" * 64}
    nodo = next(n for n in flujo_ok["nodes"] if n["type"].endswith("googleSheets"))
    nodo["parameters"]["documentId"] = {"__rl": True, "mode": "id", "value": "1AbCdEfGhIjKlMnOp",
                                        "cachedResultUrl": "https://docs.google.com/spreadsheets/d/1AbC"}
    nodo["credentials"] = {"googleSheetsOAuth2Api": {"id": "u9Mgh", "name": "Cuenta personal de Sergio"}}
    assert find_leaks(flujo_ok)
    assert find_leaks(anonymize(flujo_ok)) == []
    assert nodo["credentials"]["googleSheetsOAuth2Api"]["name"] == "googleSheetsOAuth2Api"
