"""Pruebas del despliegue a n8n (sin red: se usa un cliente simulado)."""
import copy

import pytest

from scripts import deploy_n8n as dep
from scripts.common import FLOWS_DIR, M2_FLOW_NAME, load_json

CFG_COMPLETA = dep.DeployConfig({
    "GOOGLE_SHEETS_ID": "SHEET-REAL", "GOOGLE_CALENDAR_ID": "cal@group.calendar.google.com",
    "N8N_DATA_TABLE_ID": "DT-REAL", "N8N_CRED_GEMINI_ID": "cred-gem", "N8N_CRED_SHEETS_ID": "cred-sheets",
    "N8N_CRED_CALENDAR_ID": "cred-cal", "N8N_CRED_TELEGRAM_ID": "cred-tg",
})


class FakeClient:
    def __init__(self, existentes=()):
        self.existentes, self.llamadas, self.payloads, self._n = list(existentes), [], {}, 0

    def list_workflows(self):
        return self.existentes

    def create(self, payload):
        self._n += 1
        self.llamadas.append(("create", payload["name"]))
        self.payloads[payload["name"]] = payload
        return {"id": f"nuevo-{self._n}"}

    def update(self, wf_id, payload):
        self.llamadas.append(("update", wf_id))
        self.payloads[payload["name"]] = payload
        return {"id": wf_id}

    def activate(self, wf_id):
        self.llamadas.append(("activate", wf_id))


def _nodos(payload, sufijo):
    return [n for n in payload["nodes"] if n["type"].endswith(sufijo)]


# ----------------------------------------------------------------------- utilidades
def test_normalize_base_url():
    assert dep.normalize_base_url("https://x.app.n8n.cloud/") == "https://x.app.n8n.cloud/api/v1"
    assert dep.normalize_base_url("https://x.app.n8n.cloud/api/v1") == "https://x.app.n8n.cloud/api/v1"


def test_sanitize_quita_propiedades_que_la_api_rechaza():
    wf = {"id": "abc", "active": True, "tags": [], "pinData": {}, "name": "F", "nodes": [{}], "connections": {},
          "settings": {"executionOrder": "v1", "propiedad_rara": 1, "availableInMCP": True}}
    limpio = dep.sanitize_workflow(wf)
    assert set(limpio) == {"name", "nodes", "connections", "settings"}
    assert limpio["settings"] == {"executionOrder": "v1"}


def test_cliente_reporta_error_claro_en_401():
    class R:
        ok, status_code, text = False, 401, "unauthorized"

    class S:
        headers = {}

        def request(self, *a, **k):
            return R()

    with pytest.raises(RuntimeError, match="free trial"):
        dep.N8nClient("https://x.app.n8n.cloud", "k", session=S()).list_workflows()


# --------------------------------------------------------------------------- orden
def test_el_subflujo_se_despliega_antes_que_el_chatbot():
    orden = dep.order_flows(dep.load_local_flows(FLOWS_DIR))
    assert orden.index(M2_FLOW_NAME) < orden.index("PC Express - Chatbot")


def test_dependencia_circular_es_un_error():
    def flujo(nombre, llama):
        return {"name": nombre, "nodes": [{"type": "n8n-nodes-base.executeWorkflow", "name": "x",
                "parameters": {"workflowId": {"cachedResultName": llama, "value": "REEMPLAZAR_ID_WORKFLOW"}}}]}

    with pytest.raises(ValueError, match="circular"):
        dep.order_flows({"A": flujo("A", "B"), "B": flujo("B", "A")})


# ------------------------------------------------------------------ sustitución real
def test_sin_configuracion_el_preflight_lista_lo_que_falta():
    flows = dep.load_local_flows(FLOWS_DIR)
    faltas = dep.preflight(flows, dep.order_flows(flows), dep.DeployConfig({}))
    texto = "\n".join(faltas)
    for var in ("GOOGLE_SHEETS_ID", "GOOGLE_CALENDAR_ID", "N8N_DATA_TABLE_ID", "N8N_CRED_GEMINI_ID",
                "N8N_CRED_SHEETS_ID", "N8N_CRED_CALENDAR_ID", "N8N_CRED_TELEGRAM_ID"):
        assert var in texto


def test_con_configuracion_completa_no_falta_nada():
    flows = dep.load_local_flows(FLOWS_DIR)
    assert dep.preflight(flows, dep.order_flows(flows), CFG_COMPLETA) == []


def test_required_env_coincide_con_lo_que_usan_los_flujos():
    assert dep.required_env(dep.load_local_flows(FLOWS_DIR)) == sorted([
        "GOOGLE_CALENDAR_ID", "GOOGLE_SHEETS_ID", "N8N_CRED_CALENDAR_ID", "N8N_CRED_GEMINI_ID",
        "N8N_CRED_SHEETS_ID", "N8N_CRED_TELEGRAM_ID", "N8N_DATA_TABLE_ID"])


def test_deploy_resuelve_marcadores_credenciales_y_ids():
    client = FakeClient()
    res = dep.deploy(client, FLOWS_DIR, CFG_COMPLETA)
    assert [r["nombre"] for r in res][0] == M2_FLOW_NAME            # subflujo primero
    assert all(r["accion"] == "creado" for r in res)
    for payload in client.payloads.values():
        assert "REEMPLAZAR" not in str(payload), payload["name"]
        assert set(payload) == {"name", "nodes", "connections", "settings"}

    m2, chatbot = client.payloads[M2_FLOW_NAME], client.payloads["PC Express - Chatbot"]
    id_subflujo = next(r["id"] for r in res if r["nombre"] == M2_FLOW_NAME)
    llamada = _nodos(chatbot, "executeWorkflow")[0]
    assert llamada["parameters"]["workflowId"]["value"] == id_subflujo   # id real del subflujo recién creado

    assert all(n["parameters"]["documentId"]["value"] == "SHEET-REAL" for n in _nodos(m2, "googleSheets"))
    assert all(n["parameters"]["sheetName"]["mode"] == "name" for n in _nodos(m2, "googleSheets"))
    assert all(n["parameters"]["calendar"]["value"] == "cal@group.calendar.google.com"
               for n in _nodos(m2, "googleCalendar"))
    assert all(n["parameters"]["dataTableId"]["value"] == "DT-REAL" for n in _nodos(m2, "dataTable"))
    gem = [n for n in m2["nodes"] if "generativelanguage" in str(n["parameters"].get("url", ""))]
    assert gem and all(n["credentials"]["httpHeaderAuth"]["id"] == "cred-gem" for n in gem)
    assert all(n["credentials"]["telegramApi"]["id"] == "cred-tg"
               for n in chatbot["nodes"] if n["type"].endswith(("telegram", "telegramTrigger")))


def test_deploy_se_niega_a_desplegar_con_configuracion_incompleta():
    """Protege los flujos ya configurados en n8n de ser sobrescritos con marcadores vacíos."""
    client = FakeClient()
    with pytest.raises(dep.ConfigError, match="no se desplegó nada"):
        dep.deploy(client, FLOWS_DIR, dep.DeployConfig({"GOOGLE_SHEETS_ID": "x"}))
    assert client.llamadas == [], "no debe haber ninguna escritura en n8n"


def test_deploy_actualiza_por_nombre_si_ya_existe():
    client = FakeClient([{"id": "wf-99", "name": M2_FLOW_NAME}])
    res = dep.deploy(client, FLOWS_DIR, CFG_COMPLETA)
    m2 = next(r for r in res if r["nombre"] == M2_FLOW_NAME)
    assert (m2["accion"], m2["id"]) == ("actualizado", "wf-99")
    assert ("update", "wf-99") in client.llamadas


def test_activate_solo_activa_flujos_con_disparador_propio():
    client = FakeClient()
    res = dep.deploy(client, FLOWS_DIR, CFG_COMPLETA, activate=True)
    por_nombre = {r["nombre"]: r for r in res}
    assert "activado" not in por_nombre[M2_FLOW_NAME]           # subflujo: no se activa
    assert por_nombre["PC Express - Chatbot"]["activado"] is True


def test_un_valor_real_existente_se_respeta_si_no_hay_configuracion():
    wf = copy.deepcopy(load_json(FLOWS_DIR / "pcexpress_chatbot.json"))
    nodo = next(n for n in wf["nodes"] if n["name"] == "Leer negocio")
    nodo["parameters"]["documentId"]["value"] = "ID-REAL-LOCAL"
    nodo["credentials"]["googleSheetsOAuth2Api"]["id"] = "CRED-REAL"
    listo, problemas = dep.prepare_workflow(wf, dep.DeployConfig({}), {})
    nodo2 = next(n for n in listo["nodes"] if n["name"] == "Leer negocio")
    assert nodo2["parameters"]["documentId"]["value"] == "ID-REAL-LOCAL"
    assert nodo2["credentials"]["googleSheetsOAuth2Api"]["id"] == "CRED-REAL"
    assert not any("Leer negocio" in m for _, m in problemas)
