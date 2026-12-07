"""Pruebas de la lógica de los scripts (deploy, métricas, reporte, RPA de referencia)."""
import json

import pytest

from rpa.referencia_reporte import leer_csv, resumen_diario
from scripts import deploy_n8n as dep
from scripts import evaluate_ai as ev
from scripts import generate_report as rep
from scripts.common import ROOT, SAMPLES_DIR, SECRET_PATTERNS, find_secrets, load_categories, load_json


# ------------------------------------------------------------- deploy_n8n
def test_normalize_base_url():
    assert dep.normalize_base_url("https://x.app.n8n.cloud/") == "https://x.app.n8n.cloud/api/v1"
    assert dep.normalize_base_url("https://x.app.n8n.cloud/api/v1") == "https://x.app.n8n.cloud/api/v1"


def test_sanitize_quita_propiedades_que_la_api_rechaza():
    wf = {"id": "abc", "active": True, "tags": [], "pinData": {}, "name": "F", "nodes": [{}],
          "connections": {}, "settings": {"executionOrder": "v1", "propiedad_rara": 1}}
    limpio = dep.sanitize_workflow(wf)
    assert set(limpio) == {"name", "nodes", "connections", "settings"}
    assert limpio["settings"] == {"executionOrder": "v1"}


def test_sanitize_agrega_settings_por_defecto():
    limpio = dep.sanitize_workflow({"name": "F", "nodes": [], "connections": {}})
    assert limpio["settings"]["executionOrder"] == "v1"


class FakeClient:
    """Simula n8n para probar deploy() sin red."""

    def __init__(self, existentes):
        self.existentes, self.llamadas = existentes, []

    def list_workflows(self):
        return self.existentes

    def create(self, payload):
        self.llamadas.append(("create", payload["name"]))
        return {"id": "nuevo-1"}

    def update(self, wf_id, payload):
        self.llamadas.append(("update", wf_id))
        return {"id": wf_id}

    def activate(self, wf_id):
        self.llamadas.append(("activate", wf_id))


def test_deploy_crea_si_no_existe():
    client = FakeClient([])
    res = dep.deploy(client, ROOT / "flows")
    assert res[0]["accion"] == "creado"
    assert client.llamadas[0][0] == "create"


def test_deploy_actualiza_si_ya_existe_por_nombre(tmp_path):
    archivo = sorted((ROOT / "flows").glob("*.json"))[0]
    nombre = load_json(archivo)["name"]

    (tmp_path / archivo.name).write_bytes(archivo.read_bytes())

    client = FakeClient([{"id": "wf-99", "name": nombre}])

    res = dep.deploy(client, tmp_path)

    assert len(res) == 1
    assert res[0]["accion"] == "actualizado"
    assert res[0]["id"] == "wf-99"
    assert client.llamadas == [("update", "wf-99")]


def test_deploy_activa_solo_si_se_pide():
    client = FakeClient([])
    dep.deploy(client, ROOT / "flows", activate=True)
    assert ("activate", "nuevo-1") in client.llamadas


def test_cliente_reporta_error_claro_en_401():
    class R:
        ok, status_code, text = False, 401, "unauthorized"

    class S:
        headers = {}

        def request(self, *a, **k):
            return R()

    cliente = dep.N8nClient("https://x.app.n8n.cloud", "k", session=S())
    with pytest.raises(RuntimeError, match="free trial"):
        cliente.list_workflows()


# ------------------------------------------------------------ evaluate_ai
def test_compute_metrics():
    res = [
        {"id": 1, "esperado": "horario", "obtenido": "horario", "latencia_ms": 100},
        {"id": 2, "esperado": "precio", "obtenido": "stock", "latencia_ms": 300},
        {"id": 3, "esperado": "precio", "obtenido": "precio", "latencia_ms": 200},
        {"id": 4, "esperado": "otro", "obtenido": "otro", "latencia_ms": 400},
    ]
    m = ev.compute_metrics(res)
    assert m["precision_pct"] == 75.0
    assert m["latencia_promedio_ms"] == 250.0
    assert m["latencia_max_ms"] == 400
    assert m["por_clase"]["precio"] == {"total": 2, "aciertos": 1}
    assert [e["id"] for e in m["errores"]] == [2]


def test_parse_category_acepta_json_con_fences_e_invalidos():
    cats = load_categories()
    assert ev.parse_category('{"categoria": "stock"}', cats) == "stock"
    assert ev.parse_category('```json\n{"categoria": "cita"}\n```', cats) == "cita"
    assert ev.parse_category("no es json", cats) == "INVALIDA"
    assert ev.parse_category('{"categoria": "inventada"}', cats) == "INVALIDA"


# ---------------------------------------------------------- generate_report
def test_parse_junit(tmp_path):
    xml = ('<testsuites><testsuite tests="3" failures="1" errors="0" skipped="1">'
           '<testcase classname="t.a" name="ok"/>'
           '<testcase classname="t.a" name="malo"><failure message="x"/></testcase>'
           '<testcase classname="t.a" name="salto"><skipped/></testcase>'
           '</testsuite></testsuites>')
    p = tmp_path / "junit.xml"
    p.write_text(xml, encoding="utf-8")
    r = rep.parse_junit(p)
    assert (r["total"], r["fallidas"], r["omitidas"], r["pasaron"]) == (3, 1, 1, 1)
    assert r["fallos"] == ["t.a::malo"]


def test_build_report_incluye_deploy_y_pruebas(tmp_path):
    (tmp_path / "junit.xml").write_text(
        '<testsuite tests="2" failures="0" errors="0" skipped="0"><testcase classname="a" name="b"/></testsuite>',
        encoding="utf-8")
    (tmp_path / "deploy_result.json").write_text(
        json.dumps([{"nombre": "Flujo X", "accion": "creado", "id": "7"}]), encoding="utf-8")
    texto = rep.build_report(tmp_path)
    assert "APROBADO" in texto and "Flujo X" in texto


# ---------------------------------------------------------- RPA de referencia
def test_resumen_diario_sobre_datos_de_ejemplo():
    log = leer_csv(SAMPLES_DIR / "log_consultas.csv")
    tickets = leer_csv(SAMPLES_DIR / "tickets.csv")
    catalogo = leer_csv(SAMPLES_DIR / "catalogo.csv")
    r = resumen_diario(log, tickets, catalogo, "2026-12-07")
    assert r["total_consultas"] == 8
    assert r["por_categoria"]["stock"] == 2
    assert r["derivadas_a_asesor"] == 2 and r["pct_derivadas"] == 25.0
    assert r["latencia_promedio_ms"] == pytest.approx(1466.25, abs=0.1)
    assert r["tickets_pendientes"] == 2
    assert r["productos_stock_bajo"] == sorted([
        "Memoria RAM DDR4 8GB 3200MHz", "SSD SATA 480GB", "PC de escritorio Core i5 16GB 512GB"])


def test_resumen_diario_de_otra_fecha_es_cero():
    log = leer_csv(SAMPLES_DIR / "log_consultas.csv")
    assert resumen_diario(log, [], [], "2030-01-01")["total_consultas"] == 0


# ------------------------------------------------------------------ secretos
def test_el_repositorio_no_contiene_secretos():
    assert find_secrets() == []


def test_el_detector_de_secretos_funciona(tmp_path):
    falso = "AIza" + "x" * 35  # construido en tiempo de ejecución para no activar el escáner
    (tmp_path / "config.json").write_text(f'{{"key": "{falso}"}}', encoding="utf-8")
    assert find_secrets(tmp_path)
    assert "Google/Gemini API key" in SECRET_PATTERNS
