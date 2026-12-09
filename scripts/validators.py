"""Validadores reutilizables (los usan validate_repo.py y los tests).

Cada función devuelve una lista de mensajes de error; lista vacía = válido.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

NAME_RE = re.compile(r"^[a-z_][a-z0-9_]{0,63}$")
JSON_TYPES = {"string", "integer", "number", "boolean", "array", "object"}
EXPECTED_FUNCTIONS = {"crear_ticket", "agendar_cita", "consultar_stock"}
PROMPT_SECTIONS = ["IDENTIDAD", "OBJETIVOS", "REGLAS", "HERRAMIENTAS", "SEGURIDAD", "TONO", "FORMATO"]


# ---------------------------------------------------------------- flujos n8n
def validate_flow(wf, label: str = "flujo") -> list[str]:
    errs: list[str] = []
    if not isinstance(wf, dict):
        return [f"{label}: el JSON raíz debe ser un objeto"]
    for key in ("name", "nodes", "connections"):
        if key not in wf:
            errs.append(f"{label}: falta la clave obligatoria '{key}'")
    if errs:
        return errs

    if not isinstance(wf["name"], str) or not wf["name"].strip():
        errs.append(f"{label}: 'name' debe ser un texto no vacío")
    nodes = wf["nodes"]
    if not isinstance(nodes, list) or not nodes:
        return errs + [f"{label}: 'nodes' debe ser una lista con al menos un nodo"]
    if not isinstance(wf["connections"], dict):
        return errs + [f"{label}: 'connections' debe ser un objeto"]

    names: list[str] = []
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            errs.append(f"{label}: el nodo #{i} no es un objeto")
            continue
        for key in ("name", "type", "parameters", "position"):
            if key not in node:
                errs.append(f"{label}: el nodo #{i} no tiene '{key}'")
        if isinstance(node.get("name"), str):
            names.append(node["name"])
        if isinstance(node.get("type"), str) and not node["type"].startswith(
            ("n8n-nodes-base.", "@n8n/n8n-nodes-langchain.")
        ):
            errs.append(f"{label}: tipo de nodo desconocido '{node['type']}' en '{node.get('name')}'")

    dups = {n for n in names if names.count(n) > 1}
    if dups:
        errs.append(f"{label}: nombres de nodo duplicados: {sorted(dups)}")

    has_trigger = any(
        isinstance(n, dict)
        and isinstance(n.get("type"), str)
        and ("trigger" in n["type"].lower() or n["type"].endswith(".webhook"))
        for n in nodes
    )
    if not has_trigger:
        errs.append(f"{label}: el flujo no tiene ningún nodo disparador (trigger/webhook)")

    for origen, salidas in wf["connections"].items():
        if origen not in names:
            errs.append(f"{label}: conexión desde un nodo inexistente '{origen}'")
            continue
        if not isinstance(salidas, dict):
            errs.append(f"{label}: las conexiones de '{origen}' deben ser un objeto")
            continue
        for _tipo, ramas in salidas.items():
            for rama in ramas or []:
                for enlace in rama or []:
                    destino = enlace.get("node") if isinstance(enlace, dict) else None
                    if destino not in names:
                        errs.append(f"{label}: '{origen}' apunta a un nodo inexistente '{destino}'")
    return errs


def _node_types(wf: dict) -> list[str]:
    return [n.get("type", "") for n in wf.get("nodes", []) if isinstance(n, dict)]


def validate_repo_strict(flows: dict[str, tuple[dict, str]]) -> list[str]:
    """Exigencias de la versión final (STRICT_MODE). flows: {nombre_archivo: (flujo, texto_crudo)}.

    Los marcadores REEMPLAZAR_* son válidos en el repo: scripts/deploy_n8n.py los sustituye
    al desplegar con los valores de GitHub Variables.
    """
    errs: list[str] = []
    todos = [t for wf, _ in flows.values() for t in _node_types(wf)]
    crudo = " ".join(raw for _, raw in flows.values())

    chatbot = flows.get("pcexpress_chatbot.json")
    if chatbot is None:
        errs.append("falta flows/pcexpress_chatbot.json (flujo de Telegram del Integrante 1)")
    else:
        wf, raw = chatbot
        tipos = _node_types(wf)
        if not any(t.endswith("telegramTrigger") for t in tipos):
            errs.append("pcexpress_chatbot.json: no tiene el disparador de Telegram")
        if not any(t.endswith("executeWorkflow") for t in tipos):
            errs.append("pcexpress_chatbot.json: no invoca al subflujo del Módulo 2 (nodo Execute Workflow)")
        if "log_consultas" not in raw:
            errs.append("pcexpress_chatbot.json: no registra consultas en la hoja 'log_consultas'")
    if not any(t.endswith("googleSheets") for t in todos):
        errs.append("ningún flujo usa Google Sheets")
    if not any("gemini" in t.lower() for t in todos) and "generativelanguage.googleapis.com" not in crudo:
        errs.append("ningún flujo usa Gemini")
    return errs


# ------------------------------------------------------------------ prompts
def validate_prompt(text: str, label: str = "prompt") -> list[str]:
    errs: list[str] = []
    if len(text.strip()) < 400:
        errs.append(f"{label}: demasiado corto (<400 caracteres)")
    low = text.lower()
    for fragmento in ("asesor", "no inventes", "no confiable"):
        if fragmento not in low:
            errs.append(f"{label}: debe incluir la regla/texto '{fragmento}'")
    return errs


def validate_system_prompt(text: str, label: str = "system_prompt") -> list[str]:
    errs = validate_prompt(text, label)
    for sec in PROMPT_SECTIONS:
        if not re.search(rf"^#+\s*{sec}\b", text, flags=re.MULTILINE):
            errs.append(f"{label}: falta la sección '{sec}'")
    return errs


def validate_classifier_prompt(text: str, categories: list[str], label: str = "classifier_prompt") -> list[str]:
    errs: list[str] = []
    if len(text.strip()) < 200:
        errs.append(f"{label}: demasiado corto (<200 caracteres)")
    for cat in categories:
        if cat not in text:
            errs.append(f"{label}: no menciona la categoría '{cat}'")
    if "JSON" not in text:
        errs.append(f"{label}: debe pedir salida en formato JSON")
    return errs


# ------------------------------------------------------- function calling
def validate_function_declarations(data, categories: list[str], label: str = "functions") -> list[str]:
    errs: list[str] = []
    decls = data.get("functionDeclarations") if isinstance(data, dict) else None
    if not isinstance(decls, list) or not decls:
        return [f"{label}: falta la lista 'functionDeclarations'"]

    found = set()
    for d in decls:
        name = d.get("name", "")
        found.add(name)
        if not NAME_RE.match(name or ""):
            errs.append(f"{label}: nombre de función inválido '{name}'")
        if len(d.get("description", "")) < 20:
            errs.append(f"{label}/{name}: la descripción debe tener al menos 20 caracteres")
        params = d.get("parameters")
        if not isinstance(params, dict) or params.get("type") != "object":
            errs.append(f"{label}/{name}: 'parameters.type' debe ser 'object'")
            continue
        if "additionalProperties" in params:
            errs.append(f"{label}/{name}: 'additionalProperties' no es soportado por Gemini; quítalo")
        props = params.get("properties", {})
        if not props:
            errs.append(f"{label}/{name}: no define 'properties'")
        for req in params.get("required", []):
            if req not in props:
                errs.append(f"{label}/{name}: '{req}' es required pero no está en properties")
        for pname, p in props.items():
            if p.get("type") not in JSON_TYPES:
                errs.append(f"{label}/{name}.{pname}: tipo inválido '{p.get('type')}'")
            if not p.get("description"):
                errs.append(f"{label}/{name}.{pname}: falta 'description'")
            enum = p.get("enum")
            if enum is not None and (not enum or not all(isinstance(v, str) for v in enum)):
                errs.append(f"{label}/{name}.{pname}: 'enum' debe ser una lista de textos no vacía")
        if name == "crear_ticket":
            enum = props.get("categoria", {}).get("enum", [])
            fuera = [c for c in enum if c not in categories]
            if fuera:
                errs.append(f"{label}/crear_ticket.categoria: valores fuera de categorias.json: {fuera}")

    faltan = EXPECTED_FUNCTIONS - found
    if faltan:
        errs.append(f"{label}: faltan funciones obligatorias: {sorted(faltan)}")
    return errs


# --------------------------------------------------------- dataset de IA
def validate_dataset(cases, categories: list[str], minimum: int = 30, label: str = "casos_prueba",
                     require_coverage: bool = True) -> list[str]:
    errs: list[str] = []
    if not isinstance(cases, list):
        return [f"{label}: debe ser una lista"]
    if len(cases) < minimum:
        errs.append(f"{label}: hay {len(cases)} casos; el mínimo es {minimum}")
    ids = [c.get("id") for c in cases]
    if len(set(ids)) != len(ids):
        errs.append(f"{label}: hay ids repetidos")
    for c in cases:
        cid = c.get("id")
        if not str(c.get("texto", "")).strip():
            errs.append(f"{label}#{cid}: 'texto' vacío")
        if c.get("categoria_esperada") not in categories:
            errs.append(f"{label}#{cid}: categoría inválida '{c.get('categoria_esperada')}'")
        f = c.get("funcion_esperada")
        if f is not None and f not in EXPECTED_FUNCTIONS:
            errs.append(f"{label}#{cid}: función esperada inválida '{f}'")
    usadas = {c.get("categoria_esperada") for c in cases}
    sin_cobertura = [c for c in categories if c not in usadas]
    if require_coverage and sin_cobertura:
        errs.append(f"{label}: categorías sin ningún caso de prueba: {sin_cobertura}")
    return errs


# ------------------------------------------------- contrato de datos (Sheets)
def validate_samples(contract: dict, samples_dir: Path, categories: list[str]) -> list[str]:
    errs: list[str] = []
    permitidos = contract.get("valores_permitidos", {})
    for hoja, spec in contract.get("hojas", {}).items():
        path = samples_dir / f"{hoja}.csv"
        if not path.exists():
            errs.append(f"contrato: falta el CSV de ejemplo '{path.name}'")
            continue
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames or []
            rows = list(reader)
        if cols != spec["columnas"]:
            errs.append(f"contrato: columnas de {path.name} {cols} != contrato {spec['columnas']}")
            continue
        for key, valores in permitidos.items():
            h, col = key.split(".")
            if h != hoja:
                continue
            lista = categories if valores == "$categorias" else valores
            for n, row in enumerate(rows, start=2):
                if row[col] not in lista:
                    errs.append(f"{path.name} fila {n}: '{row[col]}' no permitido en '{col}'")
    return errs


def validate_rpa_strict(rpa_dir: Path) -> list[str]:
    """Entregables del Módulo 3 exigidos en la versión final (STRICT_MODE)."""
    errs: list[str] = []
    xlsx = rpa_dir / "ejemplo_reporte.xlsx"
    if not xlsx.exists():
        errs.append("falta rpa/ejemplo_reporte.xlsx (reporte de muestra generado por Power Automate)")
    else:
        from rpa.validar_reporte import validar_estructura

        errs += [f"rpa/ejemplo_reporte.xlsx: {e}" for e in validar_estructura(xlsx)]
    capturas = [p for p in (rpa_dir / "capturas").glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg"}]
    if len(capturas) < 3:
        errs.append(f"rpa/capturas/ debe tener al menos 3 imágenes del flujo (hay {len(capturas)})")
    return errs
