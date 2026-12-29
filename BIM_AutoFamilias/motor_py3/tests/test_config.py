import runpy
from pathlib import Path

import pytest

import config_app


@pytest.mark.parametrize("override", [True, False])
def test_rutas(monkeypatch, tmp_path, override):
    archivo = Path(config_app.__file__).resolve()
    if override:
        monkeypatch.setenv("BIM_AUTOFAMILIAS_HOME", str(tmp_path))
    else:
        monkeypatch.delenv("BIM_AUTOFAMILIAS_HOME", raising=False)
    base = tmp_path if override else archivo.parent.parent
    config = runpy.run_path(str(archivo))
    assert config["BASE_DIR"] == base
    assert config["CONFIG_PATH"] == base / "motor_py3/config.json"
    for nombre in ("SALIDA_JSON", "STEP_PATH", "STL_PATH", "PREVIEW_PNG"):
        assert config[nombre].parent == base / "salidas"


def test_prioridad_config(monkeypatch, tmp_path):
    archivo = tmp_path / "prueba.json"
    monkeypatch.setattr(config_app, "CONFIG_PATH", archivo)
    monkeypatch.setenv("GEMINI_API_KEY", "entorno")
    assert config_app.cargar_config()["gemini_api_key"] == "entorno"
    archivo.write_text('{"gemini_api_key":"archivo", "modelo":"prueba"}', encoding="utf-8-sig")
    assert config_app.cargar_config() == {"gemini_api_key": "entorno", "modelo": "prueba"}
    monkeypatch.delenv("GEMINI_API_KEY")
    assert config_app.cargar_config()["gemini_api_key"] == "archivo"
