"""Pruebas de check_env.py y extract_ids.py."""
import json

from scripts import check_env, extract_ids
from scripts.common import FLOWS_DIR


def test_check_env_sin_variables_marca_todo_como_faltante():
    rows = check_env.collect_status(env={}, flows_dir=FLOWS_DIR)
    assert {r["nombre"] for r in rows if r["uso"] == "deploy"} >= {"N8N_BASE_URL", "N8N_API_KEY", "GOOGLE_SHEETS_ID"}
    assert check_env.faltan(rows, "eval") == ["GEMINI_API_KEY"]


def test_check_env_con_todo_presente_no_falta_nada():
    base = {"N8N_BASE_URL": "u", "N8N_API_KEY": "k", "GEMINI_API_KEY": "g"}
    rows0 = check_env.collect_status(env={}, flows_dir=FLOWS_DIR)
    env = dict(base, **{r["nombre"]: "x" for r in rows0})
    rows = check_env.collect_status(env=env, flows_dir=FLOWS_DIR)
    assert check_env.faltan(rows, "deploy") == [] and check_env.faltan(rows, "eval") == []


def test_check_env_nunca_expone_valores():
    rows = check_env.collect_status(env={"N8N_API_KEY": "SECRETO-123"}, flows_dir=FLOWS_DIR)
    assert "SECRETO-123" not in json.dumps(rows)


def test_extract_ids_lee_ids_reales_de_un_export():
    wf = {"nodes": [
        {"type": "n8n-nodes-base.googleSheets", "name": "a",
         "parameters": {"documentId": {"value": "SHEET1"}},
         "credentials": {"googleSheetsOAuth2Api": {"id": "c-sheets", "name": "Mi cuenta"}}},
        {"type": "n8n-nodes-base.telegramTrigger", "name": "b", "parameters": {},
         "credentials": {"telegramApi": {"id": "c-tg", "name": "Bot"}}},
        {"type": "n8n-nodes-base.googleSheets", "name": "c",
         "parameters": {"documentId": {"value": "REEMPLAZAR_ID_GOOGLE_SHEETS"}}},
    ]}
    f = extract_ids.extract(wf)
    assert f["GOOGLE_SHEETS_ID"] == {"SHEET1"}
    assert f["N8N_CRED_SHEETS_ID"] == {"c-sheets"} and f["N8N_CRED_TELEGRAM_ID"] == {"c-tg"}
    assert f["N8N_CRED_TELEGRAM_NAME"] == {"Bot"}


def test_extract_ids_ignora_flujos_ya_anonimizados():
    from scripts.common import load_json
    assert extract_ids.extract(load_json(FLOWS_DIR / "pcexpress_chatbot.json")) == {}
