"""Utilidades compartidas por los scripts del pipeline y los tests."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parent.parent
FLOWS_DIR = ROOT / "flows"
DEV_FLOWS_DIR = FLOWS_DIR / "dev"          # flujos de apoyo: NO se despliegan
M2_FLOW = FLOWS_DIR / "pc_express_modulo_2_ia.json"
M2_FLOW_NAME = "PC Express - Modulo 2 IA"
CHATBOT_FLOW = FLOWS_DIR / "pcexpress_chatbot.json"   # lo aporta el Integrante 1
PROMPTS_DIR = ROOT / "prompts"
SCHEMAS_DIR = ROOT / "schemas"
DATA_DIR = ROOT / "data"
SAMPLES_DIR = DATA_DIR / "ejemplos"
EVIDENCIAS_DIR = ROOT / "docs" / "evidencias"
REPORTS_DIR = ROOT / "reports"
INFORME_DIR = ROOT / "docs" / "informe"

REQUIRED_DIRS = ["flows", "prompts", "schemas", "tests", "rpa", "docs", "scripts", "data"]

# Patrones de secretos que jamás deben aparecer en el repositorio.
SECRET_PATTERNS = {
    "Google/Gemini API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "Token de bot de Telegram": re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b"),
    "JWT / API key (n8n u otros)": re.compile(
        r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"
    ),
    "Clave tipo sk-": re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
}

TEXT_EXTENSIONS = {
    ".json", ".md", ".py", ".yml", ".yaml", ".txt", ".csv",
    ".ini", ".toml", ".example", ".xaml",
}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "reports", "node_modules", "local"}
SKIP_FILES = {".env"}  # archivo local, ignorado por git


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_categories() -> list[str]:
    return load_json(SCHEMAS_DIR / "categorias.json")["categorias"]


def strict_mode() -> bool:
    """STRICT_MODE=true activa las exigencias de la versión final del proyecto."""
    return os.getenv("STRICT_MODE", "false").strip().lower() in {"1", "true", "yes", "si"}


def iter_text_files(root: Path = ROOT) -> Iterator[Path]:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.name in SKIP_FILES:
            continue
        if path.suffix.lower() in TEXT_EXTENSIONS:
            yield path


def find_secrets(root: Path = ROOT) -> list[tuple[Path, str]]:
    """Devuelve [(archivo, tipo_de_secreto)] para cada coincidencia."""
    hallazgos: list[tuple[Path, str]] = []
    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for tipo, patron in SECRET_PATTERNS.items():
            if patron.search(text):
                hallazgos.append((path.relative_to(root), tipo))
    return hallazgos


def flow_files(include_dev: bool = False) -> list[Path]:
    """Flujos de producción (flows/*.json). Con include_dev añade flows/dev/*.json."""
    files = sorted(FLOWS_DIR.glob("*.json"))
    if include_dev:
        files += sorted(DEV_FLOWS_DIR.glob("*.json"))
    return files


def gemini_models_in_flow(wf: dict) -> set[str]:
    """Modelos de Gemini usados en las llamadas HTTP de un flujo."""
    modelos: set[str] = set()
    for n in wf.get("nodes", []):
        url = str(n.get("parameters", {}).get("url", ""))
        m = re.search(r"generativelanguage\.googleapis\.com/[^/]+/models/([^:/]+):", url)
        if m:
            modelos.add(m.group(1))
    return modelos


def default_gemini_model() -> str:
    """Modelo por defecto = el que usa el flujo del Módulo 2 (fuente única de verdad)."""
    if M2_FLOW.exists():
        modelos = gemini_models_in_flow(load_json(M2_FLOW))
        if len(modelos) == 1:
            return next(iter(modelos))
    return "gemini-3.5-flash"
