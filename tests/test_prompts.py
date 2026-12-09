"""Pruebas de los prompts, su sincronía con el flujo de n8n y las reglas de seguridad."""
import shutil

import pytest

from scripts import sync_prompts
from scripts import validators as v
from scripts.common import FLOWS_DIR, M2_FLOW, PROMPTS_DIR, SCHEMAS_DIR, load_categories, strict_mode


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


def test_system_prompt_delega_la_confirmacion_de_citas_al_sistema():
    low = _leer("system_prompt.md").lower()
    assert "agendar_cita" in low and "confirmaci" in low


def test_classifier_prompt_cubre_todas_las_categorias_y_pide_json():
    assert v.validate_classifier_prompt(_leer("classifier_prompt.md"), load_categories()) == []


@pytest.mark.skipif(not strict_mode(), reason="solo con STRICT_MODE=true")
@pytest.mark.parametrize("nombre", ["system_prompt.md", "classifier_prompt.md"])
def test_prompts_sin_todo_en_version_final(nombre):
    assert "TODO" not in _leer(nombre)


# ---- sincronía: el flujo de n8n es lo que corre; prompts/ y schemas/ deben reflejarlo
def test_prompts_y_funciones_estan_sincronizados_con_el_flujo():
    assert sync_prompts.check() == []


@pytest.fixture
def copia(tmp_path):
    p, s = tmp_path / "prompts", tmp_path / "schemas"
    shutil.copytree(PROMPTS_DIR, p)
    shutil.copytree(SCHEMAS_DIR, s)
    return p, s


def test_detecta_prompt_desactualizado(copia):
    p, s = copia
    (p / "system_prompt.md").write_text(_leer("system_prompt.md") + "\nRegla nueva solo en el repo\n", encoding="utf-8")
    errs = sync_prompts.check(M2_FLOW, p, s)
    assert any("system_prompt.md" in e for e in errs)


def test_detecta_funciones_desactualizadas(copia):
    p, s = copia
    (s / "function_declarations.json").write_text('{"functionDeclarations": []}', encoding="utf-8")
    assert any("function_declarations" in e for e in sync_prompts.check(M2_FLOW, p, s))


def test_write_repara_el_desfase(copia):
    p, s = copia
    (p / "classifier_prompt.md").write_text("obsoleto", encoding="utf-8")
    assert sync_prompts.check(M2_FLOW, p, s)
    sync_prompts.write(M2_FLOW, p, s)
    assert sync_prompts.check(M2_FLOW, p, s) == []


def test_validador_rechaza_prompt_sin_reglas():
    errores = v.validate_system_prompt("# IDENTIDAD\n" + "Eres un bot. " * 60)
    assert any("asesor" in e for e in errores) and any("SEGURIDAD" in e for e in errores)
