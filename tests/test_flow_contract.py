"""El contrato de datos y de integración se cumple DENTRO de los flujos de n8n."""
import pytest

from scripts.common import CHATBOT_FLOW, DATA_DIR, M2_FLOW, flow_files, gemini_models_in_flow, load_categories, load_json

M2 = load_json(M2_FLOW)
CONTRATO = load_json(DATA_DIR / "contrato_sheets.json")
ENTRADAS_M2 = ["id_consulta", "chat_id", "pregunta", "base_conocimiento"]
SALIDAS_M2 = ["categoria", "respuesta", "funcion_invocada", "derivado_asesor"]


def _nodo(wf, nombre):
    return next(n for n in wf["nodes"] if n["name"] == nombre)


def _escrituras_sheets(wf):
    """{hoja: [columnas del schema]} para nodos Google Sheets que escriben."""
    out = {}
    for n in wf["nodes"]:
        p = n["parameters"]
        if n["type"].endswith("googleSheets") and p.get("operation") in {"append", "appendOrUpdate", "update"}:
            hoja = p["sheetName"].get("cachedResultName") or p["sheetName"]["value"]
            out[hoja] = [c["id"] for c in p.get("columns", {}).get("schema", [])]
    return out


def test_subflujo_m2_declara_las_entradas_del_contrato():
    trig = next(n for n in M2["nodes"] if n["type"].endswith("executeWorkflowTrigger"))
    declaradas = [c["name"] for c in trig["parameters"]["workflowInputs"]["values"]]
    assert declaradas == ENTRADAS_M2


def test_m2_escribe_tickets_y_citas_con_las_columnas_del_contrato():
    escrituras = _escrituras_sheets(M2)
    for hoja in ("tickets", "citas"):
        assert hoja in escrituras, f"M2 no escribe la hoja '{hoja}'"
        assert escrituras[hoja] == CONTRATO["hojas"][hoja]["columnas"]


def test_m2_modelos_de_gemini_son_coherentes():
    assert len(gemini_models_in_flow(M2)) == 1, "los nodos de Gemini del M2 usan modelos distintos"


@pytest.mark.skipif(not CHATBOT_FLOW.exists(), reason="aún no existe el flujo del chatbot")
def test_chatbot_escribe_log_consultas_con_las_columnas_del_contrato():
    chatbot = load_json(CHATBOT_FLOW)
    assert _escrituras_sheets(chatbot)["log_consultas"] == CONTRATO["hojas"]["log_consultas"]["columnas"]


@pytest.mark.skipif(not CHATBOT_FLOW.exists(), reason="aún no existe el flujo del chatbot")
def test_chatbot_pasa_al_subflujo_exactamente_las_entradas_que_este_declara():
    chatbot = load_json(CHATBOT_FLOW)
    llamada = next(n for n in chatbot["nodes"] if n["type"].endswith("executeWorkflow"))
    pasadas = list(llamada["parameters"]["workflowInputs"]["value"].keys())
    assert pasadas == ENTRADAS_M2


@pytest.mark.skipif(not CHATBOT_FLOW.exists(), reason="aún no existe el flujo del chatbot")
def test_chatbot_valida_la_salida_del_subflujo_con_las_categorias_vigentes():
    chatbot = load_json(CHATBOT_FLOW)
    codigo = _nodo(chatbot, "Validar respuesta IA")["parameters"]["jsCode"]
    for cat in load_categories():
        assert f'"{cat}"' in codigo, f"el chatbot no acepta la categoría '{cat}'"
    for campo in SALIDAS_M2:
        assert campo in codigo
