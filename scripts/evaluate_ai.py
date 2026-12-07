"""Mide la calidad de la IA con el dataset data/casos_prueba.json (métricas para el informe).

Modos:
  clasificacion  -> compara la categoría devuelta por Gemini con la esperada
  funciones      -> compara la función invocada (function calling) con la esperada

Requiere GEMINI_API_KEY. Modelo: GEMINI_MODEL (por defecto gemini-3.5-flash).
Uso:
  python scripts/evaluate_ai.py --mode clasificacion
  python scripts/evaluate_ai.py --mode funciones --limit 10
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import DATA_DIR, PROMPTS_DIR, REPORTS_DIR, SCHEMAS_DIR, load_categories, load_json  # noqa: E402

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def compute_metrics(results: list[dict]) -> dict:
    """results: [{id, esperado, obtenido, latencia_ms}] -> métricas agregadas."""
    total = len(results)
    aciertos = sum(1 for r in results if r["esperado"] == r["obtenido"])
    lat = [r["latencia_ms"] for r in results if r.get("latencia_ms") is not None]
    por_clase: dict[str, dict] = {}
    for r in results:
        k = str(r["esperado"])
        d = por_clase.setdefault(k, {"total": 0, "aciertos": 0})
        d["total"] += 1
        d["aciertos"] += int(r["esperado"] == r["obtenido"])
    return {
        "total": total,
        "aciertos": aciertos,
        "precision_pct": round(100 * aciertos / total, 1) if total else 0.0,
        "latencia_promedio_ms": round(sum(lat) / len(lat), 1) if lat else None,
        "latencia_max_ms": max(lat) if lat else None,
        "por_clase": por_clase,
        "errores": [r for r in results if r["esperado"] != r["obtenido"]],
    }


def parse_category(text: str, categories: list[str]) -> str:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        cat = json.loads(text).get("categoria", "")
    except (json.JSONDecodeError, AttributeError):
        cat = ""
    return cat if cat in categories else "INVALIDA"



def call_gemini(model: str, key: str, body: dict) -> dict:
    max_intentos = 4

    for intento in range(max_intentos):
        resp = requests.post(
            API.format(model=model),
            headers={"x-goog-api-key": key},
            json=body,
            timeout=60
        )

        if resp.ok:
            return resp.json()

        if resp.status_code == 503 and intento < max_intentos - 1:
            espera = 5 * (2 ** intento)

            print(
                f"Servidor saturado (503). "
                f"Reintentando en {espera} segundos..."
            )

            time.sleep(espera)
            continue

        raise RuntimeError(
            f"Gemini HTTP {resp.status_code}: {resp.text}"
        )



def eval_clasificacion(cases, model, key, categories, pausa):
    prompt = (PROMPTS_DIR / "classifier_prompt.md").read_text(encoding="utf-8")
    out = []
    for c in cases:
        print(f"Evaluando caso {c['id']}/{len(cases)}...", flush=True)
        body = {
            "systemInstruction": {"parts": [{"text": prompt}]},
            "contents": [{"role": "user", "parts": [{"text": c["texto"]}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
        }
        t0 = time.perf_counter()
        data = call_gemini(model, key, body)
        ms = round((time.perf_counter() - t0) * 1000)
        parts = data["candidates"][0]["content"]["parts"]
        obtenido = parse_category("".join(p.get("text", "") for p in parts), categories)
        out.append({"id": c["id"], "texto": c["texto"], "esperado": c["categoria_esperada"],
                    "obtenido": obtenido, "latencia_ms": ms})
        time.sleep(pausa)
    return out


def eval_funciones(cases, model, key, pausa):
    system = (PROMPTS_DIR / "system_prompt.md").read_text(encoding="utf-8").replace(
        "{{BASE_CONOCIMIENTO}}",
        "Horario: lunes a sabado 9:00-18:00. Servicios: diagnostico S/ 30, "
        "limpieza PC S/ 60, limpieza laptop S/ 90, instalacion SSD S/ 40. "
        "Pagos: efectivo, Yape, transferencia. "
        "Garantia: 30 dias para servicios."
    )

    # NUEVO: Contexto tecnico de prueba
    system += (
        "\n\n# CONTEXTO TECNICO DE PRUEBA\n"
        "chat_id: TEST-001\n"
        "Utiliza este identificador en las herramientas que lo requieran. "
        "No solicites el chat_id al cliente ni inventes otro."
    )

    tools = [load_json(SCHEMAS_DIR / "function_declarations.json")]
    out = []

    for c in cases:
        print(f"Evaluando caso {c['id']}/{len(cases)}...", flush=True)

        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": c["texto"]}]}],
            "tools": tools,
            "generationConfig": {
                "temperature": 0,
                "thinkingConfig": {
                    "thinkingLevel": "MINIMAL"
                }
            },
        }

        t0 = time.perf_counter()
        data = call_gemini(model, key, body)
        ms = round((time.perf_counter() - t0) * 1000)

        parts = data["candidates"][0]["content"].get("parts", [])
        llamada = next(
            (p["functionCall"]["name"] for p in parts if "functionCall" in p),
            None
        )

        out.append({
            "id": c["id"],
            "texto": c["texto"],
            "esperado": c["funcion_esperada"],
            "obtenido": llamada,
            "latencia_ms": ms
        })

        time.sleep(pausa)

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["clasificacion", "funciones"], default="clasificacion")
    ap.add_argument("--limit", type=int, default=0, help="Evaluar solo los primeros N casos")
    ap.add_argument("--pausa", type=float, default=1.0, help="Segundos entre llamadas (límites de cuota)")
    ap.add_argument(
    "--holdout",
    action="store_true",
    help="Evaluar el dataset independiente"
)
    args = ap.parse_args()

    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        print("ERROR: falta GEMINI_API_KEY", file=sys.stderr)
        return 1
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    dataset = "casos_holdout.json" if args.holdout else "casos_prueba.json"
    cases = load_json(DATA_DIR / dataset)
    if args.limit:
        cases = cases[: args.limit]

    try:
        if args.mode == "clasificacion":
            results = eval_clasificacion(cases, model, key, load_categories(), args.pausa)
        else:
            results = eval_funciones(cases, model, key, args.pausa)
    except (RuntimeError, requests.RequestException) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    metrics = compute_metrics(results)
    metrics.update({"modo": args.mode, "modelo": model})
    REPORTS_DIR.mkdir(exist_ok=True)
    sufijo = "_holdout" if args.holdout else ""
    (REPORTS_DIR / f"metricas_ia_{args.mode}{sufijo}.json").write_text(
        json.dumps({"metricas": metrics, "detalle": results}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Modo: {args.mode} | Modelo: {model}")
    print(f"Precisión: {metrics['precision_pct']}% ({metrics['aciertos']}/{metrics['total']})")
    print(f"Latencia promedio: {metrics['latencia_promedio_ms']} ms | máx: {metrics['latencia_max_ms']} ms")
    for e in metrics["errores"]:
        print(f"  x caso {e['id']}: esperado={e['esperado']} obtenido={e['obtenido']} | {e['texto'][:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
