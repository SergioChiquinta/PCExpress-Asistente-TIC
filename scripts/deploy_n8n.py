"""ETAPA 3 del pipeline: despliega (crea o actualiza) los flujos de flows/*.json en n8n por API REST.

Qué hace, en orden:
  1. Carga los flujos de producción (flows/*.json; flows/dev/ NO se despliega).
  2. Los ordena: un subflujo se despliega ANTES que el flujo que lo llama.
  3. Sustituye los marcadores REEMPLAZAR_* con los valores de configuración (variables de
     entorno: .env en local, GitHub Variables en CI) e inyecta las credenciales por tipo de nodo.
  4. Resuelve el id real del subflujo en los nodos Execute Workflow.
  5. PREFLIGHT: si falta cualquier valor, NO despliega nada (evita sobrescribir en n8n flujos ya
     configurados con marcadores vacíos).
  6. Crea el flujo, o lo actualiza si ya existe uno con el mismo nombre.

Variables de entorno (ver .env.example y docs/configuracion.md):
  N8N_BASE_URL, N8N_API_KEY                      -> acceso a la API de n8n   (secrets)
  GOOGLE_SHEETS_ID, GOOGLE_CALENDAR_ID, N8N_DATA_TABLE_ID
  N8N_CRED_GEMINI_ID, N8N_CRED_SHEETS_ID, N8N_CRED_CALENDAR_ID, N8N_CRED_TELEGRAM_ID

Uso:
  python scripts/deploy_n8n.py --dry-run                 # muestra el plan; no llama a n8n
  python scripts/deploy_n8n.py --dry-run --check-config  # además falla si falta configuración
  python scripts/deploy_n8n.py                           # despliega
  python scripts/deploy_n8n.py --activate                # además activa los flujos con disparador

NOTA: la API de n8n NO está disponible en el free trial de n8n Cloud.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path
from typing import Callable

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import FLOWS_DIR, REPORTS_DIR, load_json  # noqa: E402

try:  # opcional: carga .env en local
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # pragma: no cover
    pass

ALLOWED_SETTINGS = {
    "executionOrder", "timezone", "saveManualExecutions", "saveExecutionProgress",
    "saveDataErrorExecution", "saveDataSuccessExecution", "executionTimeout",
    "errorWorkflow", "callerPolicy",
}
TIMEOUT = 30

ENV_SHEETS_ID = "GOOGLE_SHEETS_ID"
ENV_CALENDAR_ID = "GOOGLE_CALENDAR_ID"
ENV_DATA_TABLE_ID = "N8N_DATA_TABLE_ID"

# (env, tipo de credencial de n8n, cómo reconocer el nodo)
CREDENTIAL_RULES: list[tuple[str, str, Callable[[dict], bool]]] = [
    ("N8N_CRED_GEMINI_ID", "httpHeaderAuth",
     lambda n: n.get("type", "").endswith(".httpRequest")
     and "generativelanguage.googleapis.com" in str(n.get("parameters", {}).get("url", ""))),
    ("N8N_CRED_SHEETS_ID", "googleSheetsOAuth2Api", lambda n: n.get("type", "").endswith(".googleSheets")),
    ("N8N_CRED_CALENDAR_ID", "googleCalendarOAuth2Api", lambda n: n.get("type", "").endswith(".googleCalendar")),
    ("N8N_CRED_TELEGRAM_ID", "telegramApi",
     lambda n: n.get("type", "").endswith((".telegram", ".telegramTrigger"))),
]

CONFIG_ENV_KEYS = [ENV_SHEETS_ID, ENV_CALENDAR_ID, ENV_DATA_TABLE_ID] + [
    k for k, _, _ in CREDENTIAL_RULES]

Problem = tuple["str | None", str]   # (variable de entorno que falta, mensaje)


class ConfigError(RuntimeError):
    """Falta configuración: no se despliega nada."""


# ------------------------------------------------------------------ utilidades
def normalize_base_url(url: str) -> str:
    url = url.strip().rstrip("/")
    return url if url.endswith("/api/v1") else f"{url}/api/v1"


def is_placeholder(value) -> bool:
    return isinstance(value, str) and value.startswith("REEMPLAZAR")


def sanitize_workflow(wf: dict) -> dict:
    """La API de n8n rechaza propiedades extra (id, active, tags, pinData, nodeGroups...).
    Se envían solo: name, nodes, connections y settings permitidos."""
    settings = {k: val for k, val in (wf.get("settings") or {}).items() if k in ALLOWED_SETTINGS}
    settings.setdefault("executionOrder", "v1")
    return {"name": wf["name"], "nodes": wf["nodes"], "connections": wf["connections"], "settings": settings}


class DeployConfig:
    def __init__(self, values: dict | None = None):
        self.values = {k: str(v).strip() for k, v in (values or {}).items() if v and str(v).strip()}

    @classmethod
    def from_env(cls, env=None) -> "DeployConfig":
        env = os.environ if env is None else env
        return cls({k: env.get(k) for k in CONFIG_ENV_KEYS})

    def get(self, key: str) -> str | None:
        return self.values.get(key)


# --------------------------------------------------------- preparación de flujos
def _fill_rl(rl, valor, env, nodo, problems: list[Problem]) -> None:
    """Resource locator de n8n: si hay configuración, SIEMPRE manda (una sola fuente de verdad);
    si no hay y el valor es un marcador REEMPLAZAR, es un problema; si es un valor real, se respeta."""
    if not isinstance(rl, dict):
        return
    if valor:
        rl["value"], rl["mode"] = valor, "id"
        rl.pop("cachedResultName", None)
        rl.pop("cachedResultUrl", None)
    elif is_placeholder(rl.get("value")):
        problems.append((env, f"nodo '{nodo}': falta {env}"))


def _fill_sheet_name(rl, nodo, problems: list[Problem]) -> None:
    """La pestaña se selecciona por NOMBRE (cachedResultName): no depende de gids."""
    if isinstance(rl, dict) and is_placeholder(rl.get("value")):
        pestana = rl.get("cachedResultName")
        if pestana:
            rl["value"], rl["mode"] = pestana, "name"
        else:
            problems.append((None, f"nodo '{nodo}': la pestaña no tiene nombre (cachedResultName)"))


def _inject_credentials(node: dict, cfg: DeployConfig, problems: list[Problem]) -> None:
    for env, ctype, matches in CREDENTIAL_RULES:
        if not matches(node):
            continue
        cid = cfg.get(env)
        existing = (node.get("credentials") or {}).get(ctype)
        if cid:
            nombre = cfg.get(env.replace("_ID", "_NAME")) or ctype
            node.setdefault("credentials", {})[ctype] = {"id": cid, "name": nombre}
        elif not existing or is_placeholder(existing.get("id")):
            problems.append((env, f"nodo '{node.get('name')}': falta {env} (credencial {ctype})"))


def prepare_workflow(wf: dict, cfg: DeployConfig, id_map: dict[str, str]) -> tuple[dict, list[Problem]]:
    """Devuelve (flujo con marcadores resueltos, problemas de configuración)."""
    wf = copy.deepcopy(wf)
    problems: list[Problem] = []
    for node in wf.get("nodes", []):
        tipo, params, nombre = node.get("type", ""), node.setdefault("parameters", {}), node.get("name", "?")
        if tipo.endswith(".googleSheets"):
            _fill_rl(params.get("documentId"), cfg.get(ENV_SHEETS_ID), ENV_SHEETS_ID, nombre, problems)
            _fill_sheet_name(params.get("sheetName"), nombre, problems)
        elif tipo.endswith(".googleCalendar"):
            _fill_rl(params.get("calendar"), cfg.get(ENV_CALENDAR_ID), ENV_CALENDAR_ID, nombre, problems)
        elif tipo.endswith(".dataTable"):
            _fill_rl(params.get("dataTableId"), cfg.get(ENV_DATA_TABLE_ID), ENV_DATA_TABLE_ID, nombre, problems)
        elif tipo.endswith(".executeWorkflow"):
            ref = params.get("workflowId")
            if isinstance(ref, dict):
                destino = ref.get("cachedResultName")
                if destino in id_map:        # siempre se reescribe con el id del flujo desplegado
                    ref["value"] = id_map[destino]
                elif is_placeholder(ref.get("value")):
                    problems.append((None, f"nodo '{nombre}': llama a '{destino}', que no está en flows/"))
        _inject_credentials(node, cfg, problems)
    if "REEMPLAZAR" in json.dumps(wf):
        restos = sorted({n.get("name", "?") for n in wf["nodes"] if "REEMPLAZAR" in json.dumps(n)})
        problems.append((None, f"quedan marcadores REEMPLAZAR sin resolver en: {restos}"))
    return wf, problems


def load_local_flows(flows_dir: Path) -> dict[str, dict]:
    flows: dict[str, dict] = {}
    for path in sorted(flows_dir.glob("*.json")):
        wf = load_json(path)
        if wf["name"] in flows:
            raise ValueError(f"Nombre de flujo repetido: '{wf['name']}'")
        flows[wf["name"]] = wf
    return flows


def dependencies(wf: dict, local_names: set[str]) -> set[str]:
    deps = set()
    for n in wf.get("nodes", []):
        if n.get("type", "").endswith(".executeWorkflow"):
            ref = n.get("parameters", {}).get("workflowId")
            if isinstance(ref, dict) and ref.get("cachedResultName") in local_names:
                deps.add(ref["cachedResultName"])
    return deps


def order_flows(flows: dict[str, dict]) -> list[str]:
    """Orden topológico: los subflujos primero."""
    names = set(flows)
    deps = {n: dependencies(wf, names) - {n} for n, wf in flows.items()}
    orden: list[str] = []
    pendientes = dict(deps)
    while pendientes:
        listos = sorted(n for n, d in pendientes.items() if d <= set(orden))
        if not listos:
            raise ValueError(f"Dependencia circular entre flujos: {sorted(pendientes)}")
        for n in listos:
            orden.append(n)
            del pendientes[n]
    return orden


def needs_activation(wf: dict) -> bool:
    """Solo tiene sentido activar flujos con disparador propio (no subflujos ni manuales)."""
    return any("trigger" in n.get("type", "").lower()
               and not n["type"].endswith(("executeWorkflowTrigger", "manualTrigger"))
               for n in wf.get("nodes", []))


def preflight(flows: dict[str, dict], order: list[str], cfg: DeployConfig) -> list[str]:
    """Mensajes de configuración faltante, agrupados por variable (lista vacía = todo listo)."""
    fake = {n: "pendiente" for n in flows}
    por_env: dict[str, set[str]] = {}
    otros: list[str] = []
    for n in order:
        _, problems = prepare_workflow(flows[n], cfg, fake)
        for env, msg in problems:
            if env is None:
                otros.append(f"[{n}] {msg}")
            else:
                nodo = msg.split(":", 1)[0].replace("nodo ", "")
                por_env.setdefault(env, set()).add(f"{n} > {nodo}")
    msgs = [f"falta {env}  <- {'; '.join(sorted(d))}" for env, d in sorted(por_env.items())]
    # si ya falta alguna variable, el aviso genérico de 'marcadores sin resolver' es redundante
    otros = [m for m in otros if not (msgs and "marcadores REEMPLAZAR" in m)]
    return msgs + sorted(set(otros))


def required_env(flows: dict[str, dict]) -> list[str]:
    """Variables que hacen falta para desplegar estos flujos (para check_env.py)."""
    order = order_flows(flows)
    fake = {n: "pendiente" for n in flows}
    keys: set[str] = set()
    for n in order:
        _, problems = prepare_workflow(flows[n], DeployConfig({}), fake)
        keys |= {k for k, _ in problems if k}
    return sorted(keys)


# ----------------------------------------------------------------------- cliente
class N8nClient:
    def __init__(self, base_url: str, api_key: str, session: requests.Session | None = None):
        self.base = normalize_base_url(base_url)
        self.session = session or requests.Session()
        self.session.headers.update({"X-N8N-API-KEY": api_key, "accept": "application/json"})

    def _request(self, method: str, path: str, **kwargs):
        resp = self.session.request(method, f"{self.base}{path}", timeout=TIMEOUT, **kwargs)
        if not resp.ok:
            hint = ""
            if resp.status_code in (401, 403):
                hint = " (revisa N8N_API_KEY y que tu plan de n8n incluya la API; el free trial NO la incluye)"
            elif resp.status_code == 404:
                hint = " (revisa N8N_BASE_URL)"
            raise RuntimeError(f"n8n {method} {path} -> HTTP {resp.status_code}{hint}: {resp.text[:300]}")
        return resp.json() if resp.text else {}

    def list_workflows(self) -> list[dict]:
        items: list[dict] = []
        cursor = None
        while True:
            params = {"limit": 100}
            if cursor:
                params["cursor"] = cursor
            data = self._request("GET", "/workflows", params=params)
            items += data.get("data", [])
            cursor = data.get("nextCursor")
            if not cursor:
                return items

    def create(self, payload: dict) -> dict:
        return self._request("POST", "/workflows", json=payload)

    def update(self, wf_id: str, payload: dict) -> dict:
        return self._request("PUT", f"/workflows/{wf_id}", json=payload)

    def activate(self, wf_id: str) -> dict:
        return self._request("POST", f"/workflows/{wf_id}/activate", json={})


def find_by_name(existing: list[dict], name: str) -> dict | None:
    for wf in existing:
        if wf.get("name") == name:
            return wf
    return None


def deploy(client, flows_dir: Path, cfg: DeployConfig, activate: bool = False) -> list[dict]:
    flows = load_local_flows(flows_dir)
    orden = order_flows(flows)
    faltas = preflight(flows, orden, cfg)
    if faltas:
        raise ConfigError("Configuración incompleta; no se desplegó nada:\n  - " + "\n  - ".join(faltas))

    existing = client.list_workflows()
    id_map: dict[str, str] = {}
    results: list[dict] = []
    for nombre in orden:
        listo, _ = prepare_workflow(flows[nombre], cfg, id_map)
        payload = sanitize_workflow(listo)
        match = find_by_name(existing, nombre)
        if match:
            res, accion = client.update(match["id"], payload), "actualizado"
            wf_id = match["id"]
        else:
            res = client.create(payload)
            wf_id, accion = res.get("id"), "creado"
        id_map[nombre] = wf_id
        entry = {"nombre": nombre, "accion": accion, "id": wf_id,
                 "depende_de": sorted(dependencies(flows[nombre], set(flows)))}
        if activate and needs_activation(flows[nombre]):
            try:
                client.activate(wf_id)
                entry["activado"] = True
            except RuntimeError as e:  # p. ej. credenciales pendientes de autorizar
                entry["activado"] = False
                entry["aviso_activacion"] = str(e)
        results.append(entry)
    return results


# --------------------------------------------------------------------------- CLI
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="No llama a n8n; muestra el plan")
    ap.add_argument("--check-config", action="store_true", help="Con --dry-run: falla si falta configuración")
    ap.add_argument("--activate", action="store_true", help="Activa los flujos con disparador tras desplegarlos")
    ap.add_argument("--flows-dir", default=str(FLOWS_DIR))
    ap.add_argument("--output", default=str(REPORTS_DIR / "deploy_result.json"))
    args = ap.parse_args()

    flows_dir, cfg = Path(args.flows_dir), DeployConfig.from_env()
    try:
        flows = load_local_flows(flows_dir)
        orden = order_flows(flows)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"ERROR en los flujos: {e}", file=sys.stderr)
        return 1

    if args.dry_run:
        print("[dry-run] orden de despliegue:")
        for i, n in enumerate(orden, 1):
            deps = sorted(dependencies(flows[n], set(flows)))
            print(f"  {i}. '{n}' ({len(flows[n]['nodes'])} nodos)" + (f" - depende de {deps}" if deps else ""))
        faltas = preflight(flows, orden, cfg)
        if faltas:
            print("\nCONFIGURACIÓN PENDIENTE (el despliegue real se negaría a continuar):")
            for m in faltas:
                print(f"  - {m}")
        else:
            print("\nConfiguración completa: el despliegue real puede ejecutarse.")
        return 1 if (faltas and args.check_config) else 0

    base, key = os.getenv("N8N_BASE_URL", ""), os.getenv("N8N_API_KEY", "")
    if not base or not key:
        print("ERROR: faltan N8N_BASE_URL y/o N8N_API_KEY", file=sys.stderr)
        return 1
    try:
        results = deploy(N8nClient(base, key), flows_dir, cfg, activate=args.activate)
    except ConfigError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except (RuntimeError, requests.RequestException) as e:
        print(f"ERROR de despliegue: {e}", file=sys.stderr)
        return 1

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in results:
        extra = "" if r.get("activado") is None else (" [activado]" if r["activado"] else " [NO activado]")
        print(f"  {r['accion']}: {r['nombre']} (id {r['id']}){extra}")
    print(f"\nDespliegue completado: {len(results)} flujo(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
