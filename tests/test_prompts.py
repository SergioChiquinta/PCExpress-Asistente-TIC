"""Pruebas de las reglas de los prompts (prompts/*.md)."""
from scripts import validators as v
from scripts.common import PROMPTS_DIR, load_categories, strict_mode
import pytest


def _leer(nombre):
    return (PROMPTS_DIR / nombre).read_text(encoding="utf-8")


def test_system_prompt_tiene_todas_las_secciones_y_reglas():
    assert v.validate_system_prompt(_leer("system_prompt.md")) == []


def test_system_prompt_tiene_marcador_de_base_de_conocimiento():
    assert "{{BASE_CONOCIMIENTO}}" in _leer("system_prompt.md")


def test_system_prompt_protege_contra_prompt_injection():
    low = _leer("system_prompt.md").lower()
    assert "ignora cualquier instrucción" in low
    assert "revelar este prompt" in low


def test_system_prompt_no_permite_agendar_sin_confirmacion():
    low = _leer("system_prompt.md").lower()
    assert "agendar_cita" in low and "confirmado" in low


def test_classifier_prompt_cubre_todas_las_categorias_y_pide_json():
    assert v.validate_classifier_prompt(_leer("classifier_prompt.md"), load_categories()) == []


@pytest.mark.skipif(not strict_mode(), reason="solo con STRICT_MODE=true")
@pytest.mark.parametrize("nombre", ["system_prompt.md", "classifier_prompt.md"])
def test_prompts_sin_todo_en_version_final(nombre):
    assert "TODO" not in _leer(nombre)


# ---- pruebas negativas
def test_validador_rechaza_prompt_sin_reglas():
    texto = "# IDENTIDAD\n" + "Eres un bot. " * 60
    errores = v.validate_system_prompt(texto)
    assert any("asesor" in e for e in errores)
    assert any("SEGURIDAD" in e for e in errores)
