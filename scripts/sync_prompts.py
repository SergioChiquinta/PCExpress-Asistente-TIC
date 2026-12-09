"""Fuente única de verdad: el FLUJO de n8n es lo que corre en producción.

Extrae del flujo del Módulo 2 tres artefactos y los compara (o escribe) en el repo:
  - prompt de sistema   -> prompts/system_prompt.md      (nodo "Configurar agente")
  - prompt clasificador -> prompts/classifier_prompt.md  (nodo "Clasificar consulta")
  - function calling    -> schemas/function_declarations.json (nodo "Configurar agente")

Así los tests y las métricas (evaluate_ai.py) evalúan EXACTAMENTE lo que corre en n8n.

Uso:
  python scripts/sync_prompts.py --check    # falla (exit 1) si hay desfase (lo usa el pipeline)
  python scripts/sync_prompts.py --write    # actualiza prompts/ y schemas/ desde el flujo

Flujo de trabajo: se edita el prompt en n8n -> se exporta el flujo a flows/ -> `--write` -> commit.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.common import FLOWS_DIR, PROMPTS_DIR, SCHEMAS_DIR, load_json  # noqa: E402

FLOW = FLOWS_DIR / "pc_express_modulo_2_ia.json"
AGENT_NODE = "Configurar agente"
CLASSIFIER_NODE = "Clasificar consulta"


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _node(wf: dict, name: str) -> dict:
    for n in wf["nodes"]:
        if n.get("name") == name:
            return n
    raise KeyError(f"El flujo no tiene el nodo '{name}'")


def _no_dynamic(text: str, what: str) -> str:
    if "${" in text:
        raise ValueError(f"{what}: contiene expresiones dinámicas ${{...}}; no se puede sincronizar estáticamente")
    return text


def extract_system_prompt(wf: dict) -> str:
    code = _node(wf, AGENT_NODE)["parameters"]["jsCode"]
    m = re.search(r"const systemPrompt = `(.*?)`;", code, re.S)
    if not m:
        raise ValueError(f"No se encontró 'const systemPrompt = `...`' en el nodo '{AGENT_NODE}'")
    return normalize(_no_dynamic(m.group(1), "system prompt"))


def extract_functions(wf: dict) -> dict:
    code = _node(wf, AGENT_NODE)["parameters"]["jsCode"]
    m = re.search(r"JSON\.parse\(String\.raw`(.*?)`\)", code, re.S)
    if not m:
        raise ValueError(f"No se encontró 'JSON.parse(String.raw`...`)' en el nodo '{AGENT_NODE}'")
    return json.loads(m.group(1))


def extract_classifier_prompt(wf: dict) -> str:
    body = _node(wf, CLASSIFIER_NODE)["parameters"]["jsonBody"]
    m = re.search(r"text: `(Eres un clasificador.*?)`\s*\}\]", body, re.S)
    if not m:
        raise ValueError(f"No se encontró el prompt clasificador en el nodo '{CLASSIFIER_NODE}'")
    return normalize(_no_dynamic(m.group(1), "classifier prompt"))


def _first_diff(a: str, b: str) -> str:
    la, lb = a.split("\n"), b.split("\n")
    for i, (x, y) in enumerate(zip(la, lb), start=1):
        if x != y:
            return f"primera diferencia en la línea {i}: repo='{x[:60]}' | flujo='{y[:60]}'"
    return f"distinta longitud (repo {len(la)} líneas, flujo {len(lb)} líneas)"


def check(flow_path: Path = FLOW, prompts_dir: Path = PROMPTS_DIR, schemas_dir: Path = SCHEMAS_DIR) -> list[str]:
    """Devuelve la lista de desfases entre el flujo y los archivos del repo."""
    wf = load_json(flow_path)
    errs: list[str] = []
    for nombre, extraer in (("system_prompt.md", extract_system_prompt),
                            ("classifier_prompt.md", extract_classifier_prompt)):
        esperado = extraer(wf)
        path = prompts_dir / nombre
        actual = normalize(path.read_text(encoding="utf-8")) if path.exists() else ""
        if actual != esperado:
            errs.append(f"prompts/{nombre} no coincide con el flujo ({_first_diff(actual, esperado)})")
    fpath = schemas_dir / "function_declarations.json"
    if not fpath.exists() or load_json(fpath) != extract_functions(wf):
        errs.append("schemas/function_declarations.json no coincide con las funciones declaradas en el flujo")
    return errs


def write(flow_path: Path = FLOW, prompts_dir: Path = PROMPTS_DIR, schemas_dir: Path = SCHEMAS_DIR) -> None:
    wf = load_json(flow_path)
    (prompts_dir / "system_prompt.md").write_text(extract_system_prompt(wf) + "\n", encoding="utf-8")
    (prompts_dir / "classifier_prompt.md").write_text(extract_classifier_prompt(wf) + "\n", encoding="utf-8")
    (schemas_dir / "function_declarations.json").write_text(
        json.dumps(extract_functions(wf), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if args.write:
        write()
        print("OK: prompts/ y schemas/ actualizados desde el flujo")
        return 0
    errs = check()
    if errs:
        print("DESFASE entre el flujo de n8n y el repo:")
        for e in errs:
            print(f"  - {e}")
        print("\nSolución: python scripts/sync_prompts.py --write  (y hacer commit)")
        return 1
    print("OK: prompts y funciones sincronizados con el flujo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
