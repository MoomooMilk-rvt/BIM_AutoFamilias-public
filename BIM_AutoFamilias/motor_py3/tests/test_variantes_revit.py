from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID
import json

import pytest

from catalogo import variantes_modelo
import autofamilias_variantes as af


def tanques():
    archivo = Path(__file__).parent / "revit_manual/01_tanque_catalogo_corregido.json"
    return variantes_modelo(json.loads(archivo.read_text(encoding="utf8")))


def test_sin_duplicar_formas_ni_prestar_piezas():
    variantes = tanques()
    grupos = af.agrupar(variantes)
    for i, variante in enumerate(variantes):
        activos = {p["id"]: p for p, indices in grupos if i in indices}
        assert activos == {p["id"]: p for p in variante["geometria"]}
    assert af.condicion([0, 2]) == "or(AF_Indice = 1, AF_Indice = 3)"
    assert af.formula_mm([10, 30]) == "if(AF_Indice = 1, 10.000000 mm, 30.000000 mm)"


def test_no_se_admiten_puertos_fantasma():
    variantes = tanques()
    variantes[-1]["conectores"].clear()
    with pytest.raises(ValueError, match="mismos puertos"):
        af.agrupar_puertos(variantes)


@pytest.mark.parametrize("eje", range(3))
@pytest.mark.parametrize("signo", [-1, 1])
def test_soporte_centrado_en_el_puerto(eje, signo):
    con = {"origen": [-100, 0, 230], "direccion": [0, 0, 0], "id": "puerto"}
    con["direccion"][eje] = signo
    caja = af.alojamiento(con)
    assert af._extremos([caja], eje, signo) == [con["origen"][eje]]


def test_qa_interrumpe_si_el_puerto_no_se_mueve():
    doc = Mock()
    variantes = tanques()
    doc.FamilyManager.Types = [SimpleNamespace(Name=v["nombre"]) for v in variantes]
    puerto = Mock()
    puerto.Origin = SimpleNamespace(X=0, Y=0, Z=0)
    with pytest.raises(ValueError, match="desvía"):
        af.revisar_tipos(doc, variantes, {}, {"salida_gas": puerto}, {})


def test_compartidos():
    archivo = Path(__file__).parents[2] / "config/parametros_compartidos.txt"
    lineas = [l.split("\t") for l in archivo.read_text().splitlines() if l.startswith("PARAM\t")]
    assert len({UUID(l[1]) for l in lineas}) == len({l[2] for l in lineas}) == 9
