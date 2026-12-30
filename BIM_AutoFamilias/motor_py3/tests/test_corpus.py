import json
from pathlib import Path
import pytest
from eval.corpus import leer_tabla, medir, leer_pdf


def test_corpus_no_cuenta_ausentes(tmp_path):
    resultado = medir(tmp_path, True)
    assert (resultado["documentos"], resultado["filas"], resultado["aciertos"], resultado["total"]) == (17, 33, 0, 126)
    (tmp_path / "ES_COR-NW.json").write_text(json.dumps({"1000": {
        "L": {"valor": 1080, "unidad": "mm", "estado": "ok"},
        "alto": {"valor": 210, "unidad": "mm", "estado": "supuesto"}}}))
    assert medir(tmp_path, True)["aciertos"] == 1


def test_dibujo_incompleto():
    assert leer_tabla("Part # : HJ12126HLP 12.00 1.00 6.00") == {}
    with pytest.raises(ValueError, match="edición"):
        leer_pdf(Path(__file__), {"sha256": "incorrecto"})
