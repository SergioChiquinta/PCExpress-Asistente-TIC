"""Diagnóstico de configuración: ¿tengo todo para ejecutar el proyecto? (nunca imprime valores).

Uso:
  python scripts/check_env.py                 # revisa variables locales (.env)
  python scripts/check_env.py --online        # además prueba la conexión real a n8n y a Gemini
  python scripts/check_env.py --for deploy    # exit 1 si falta algo necesario para DESPLEGAR
  python scripts/check_env.py --for eval      # exit 1 si falta algo para MEDIR la IA
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import FLOWS_DIR, ROOT  # noqa: E402
from scripts.deploy_n8n import N8nClient, load_local_flows, required_env  # noqa: E402

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass

# (nombre, tipo en GitHub, uso)
BASE_VARS = [
    ("N8N_BASE_URL", "Secret", "deploy"),
    ("N8N_API_KEY", "Secret", "deploy"),
    ("GEMINI_API_KEY", "Secret", "eval"),
    ("GEMINI_MODEL", "Variable (opcional)", "opcional"),
]


def collect_status(env=None, flows_dir: Path = FLOWS_DIR) -> list[dict]:
    env = os.environ if env is None else env
    flows = load_local_flows(flows_dir)
    deploy_cfg = required_env(flows)
    rows = [{"nombre": n, "tipo": t, "uso": u, "presente": bool((env.get(n) or "").strip())} for n, t, u in BASE_VARS]
    rows += [{"nombre": n, "tipo": "Variable", "uso": "deploy", "presente": bool((env.get(n) or "").strip())}
             for n in deploy_cfg]
    return rows


def faltan(rows: list[dict], uso: str) -> list[str]:
    return [r["nombre"] for r in rows if r["uso"] == uso and not r["presente"]]


def ping_n8n(base: str, key: str) -> str:
    try:
        N8nClient(base, key)._request("GET", "/workflows", params={"limit": 1})
        return "OK: n8n respondió y la API key es válida"
    except (RuntimeError, requests.RequestException) as e:
        return f"FALLO: {e}"


def ping_gemini(model: str, key: str) -> str:
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models/{model}",
                         headers={"x-goog-api-key": key}, timeout=20)
        return f"OK: modelo '{model}' disponible" if r.ok else f"FALLO: HTTP {r.status_code} para el modelo '{model}'"
    except requests.RequestException as e:
        return f"FALLO: {e}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--for", dest="para", choices=["deploy", "eval"], default=None)
    args = ap.parse_args()

    print(f"Archivo .env: {'encontrado' if (ROOT / '.env').exists() else 'NO existe (copia .env.example como .env)'}")
    gi = ROOT / ".gitignore"
    if not gi.exists() or ".env" not in gi.read_text(encoding="utf-8").split():
        print("AVISO: .env no figura en .gitignore: podrías subir secretos por error")

    rows = collect_status()
    print(f"\n{'Variable':<24}{'Dónde (GitHub)':<22}{'Para':<10}Estado")
    for r in rows:
        print(f"{r['nombre']:<24}{r['tipo']:<22}{r['uso']:<10}{'OK' if r['presente'] else 'FALTA'}")

    if args.online:
        print("\nPruebas de conexión:")
        base, key = os.getenv("N8N_BASE_URL", ""), os.getenv("N8N_API_KEY", "")
        print("  n8n   :", ping_n8n(base, key) if base and key else "omitida (faltan N8N_BASE_URL / N8N_API_KEY)")
        from scripts.common import default_gemini_model

        gkey = os.getenv("GEMINI_API_KEY", "")
        print("  Gemini:", ping_gemini(os.getenv("GEMINI_MODEL") or default_gemini_model(), gkey)
              if gkey else "omitida (falta GEMINI_API_KEY)")

    if args.para:
        miss = faltan(rows, args.para)
        if miss:
            print(f"\nFALTAN para '{args.para}': {', '.join(miss)}")
            return 1
        print(f"\nOK: configuración completa para '{args.para}'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
