import json
from pathlib import Path
import pytest

from equipos.registro import cargar, registrar
from contrato import adaptar


def test_plantilla_documentada(tmp_path, monkeypatch):
    import equipos
    guia = (Path(__file__).parents[1] / "equipos/README.md").read_text(encoding="utf8")
    carpeta = tmp_path / "caja_demo"
    carpeta.mkdir()
    ficha = json.loads(guia.split("```json")[1].split("```")[0])
    (carpeta / "equipo.json").write_text(json.dumps(ficha))
    (carpeta / "receta.py").write_text(guia.split("```python")[1].split("```")[0], encoding="utf8")
    monkeypatch.setattr(equipos, "__path__", [str(tmp_path)])
    monkeypatch.setattr("equipos.registro.EQUIPOS", cargar(tmp_path))
    construir = registrar({})["caja_demo"]
    spec = adaptar("caja_demo", construir({"cotas": ficha["ejemplo_sintetico"]}), {}, [])
    assert spec.geometria[0].dimensiones == [250, 150, 400]
    ficha["obligatorias"].append("A")
    (carpeta / "equipo.json").write_text(json.dumps(ficha))
    with pytest.raises(ValueError, match="Faltan"):
        cargar(tmp_path)
