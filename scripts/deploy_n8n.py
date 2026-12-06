"""ETAPA 3 del pipeline: despliega (crea o actualiza) los flujos en n8n por API REST.

Variables de entorno (GitHub Secrets en el pipeline):
  N8N_BASE_URL   ej: https://tu-nombre.app.n8n.cloud   (con o sin /api/v1)
  N8N_API_KEY    API key de n8n (Settings > n8n API)

Uso:
  python scripts/deploy_n8n.py --dry-run          # no llama a n8n, solo muestra qué haría
  python scripts/deploy_n8n.py                    # crea/actualiza flujos
  python scripts/deploy_n8n.py --activate         # además intenta activarlos

NOTA: la API de n8n NO está disponible en el free trial de n8n Cloud.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import FLOWS_DIR, REPORTS_DIR, load_json  # noqa: E402

try:  # opcional: carga .env en local
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

ALLOWED_SETTINGS = {
    "executionOrder", "timezone", "saveManualExecutions", "saveExecutionProgress",
    "saveDataErrorExecution", "saveDataSuccessExecution", "executionTimeout",
    "errorWorkflow", "callerPolicy",
}
TIMEOUT = 30


def normalize_base_url(url: str) -> str:
    url = url.strip().rstrip("/")
    return url if url.endswith("/api/v1") else f"{url}/api/v1"


def sanitize_workflow(wf: dict) -> dict:
    """La API de n8n rechaza propiedades extra (id, active, tags, pinData...).
    Se envían solo: name, nodes, connections y settings permitidos."""
    settings = {k: val for k, val in (wf.get("settings") or {}).items() if k in ALLOWED_SETTINGS}
    settings.setdefault("executionOrder", "v1")
    return {
        "name": wf["name"],
        "nodes": wf["nodes"],
        "connections": wf["connections"],
        "settings": settings,
    }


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


def deploy(client: N8nClient, flows_dir: Path, activate: bool = False) -> list[dict]:
    existing = client.list_workflows()
    results: list[dict] = []
    for path in sorted(flows_dir.glob("*.json")):
        wf = load_json(path)
        payload = sanitize_workflow(wf)
        match = find_by_name(existing, payload["name"])
        if match:
            res = client.update(match["id"], payload)
            action = "actualizado"
        else:
            res = client.create(payload)
            action = "creado"
        entry = {"archivo": path.name, "nombre": payload["name"], "accion": action, "id": res.get("id")}
        if activate:
            try:
                client.activate(entry["id"])
                entry["activado"] = True
            except RuntimeError as e:  # p. ej. credenciales pendientes
                entry["activado"] = False
                entry["aviso_activacion"] = str(e)
        results.append(entry)
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="No llama a n8n")
    ap.add_argument("--activate", action="store_true", help="Intenta activar los flujos tras desplegarlos")
    ap.add_argument("--flows-dir", default=str(FLOWS_DIR))
    ap.add_argument("--output", default=str(REPORTS_DIR / "deploy_result.json"))
    args = ap.parse_args()

    flows_dir = Path(args.flows_dir)
    if args.dry_run:
        for path in sorted(flows_dir.glob("*.json")):
            payload = sanitize_workflow(load_json(path))
            print(f"[dry-run] se desplegaría '{payload['name']}' ({len(payload['nodes'])} nodos) desde {path.name}")
        return 0

    base, key = os.getenv("N8N_BASE_URL", ""), os.getenv("N8N_API_KEY", "")
    if not base or not key:
        print("ERROR: faltan N8N_BASE_URL y/o N8N_API_KEY", file=sys.stderr)
        return 1

    try:
        results = deploy(N8nClient(base, key), flows_dir, activate=args.activate)
    except (RuntimeError, requests.RequestException) as e:
        print(f"ERROR de despliegue: {e}", file=sys.stderr)
        return 1

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in results:
        print(f"  {r['accion']}: {r['nombre']} (id {r['id']})")
    print(f"\nDespliegue completado: {len(results)} flujo(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
