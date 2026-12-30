import json
from pathlib import Path
import pytest
from catalogo import recuperar_tanques, variantes_modelo
from test_catalogo_variantes import ficha, generar


def test_alias_base_tanque():
    e = ficha("tanque_gas_estacionario")
    e.modelo = "Tanque_120L"
    e.catalogo_filas[0].nombre = "120_L"
    modelo = generar(e)
    assert len(modelo["tipos"]) == 1
    assert modelo["tipos"][0]["parametros"]["Diametro_A_mm"] == 840


def test_recuperar_sin_alterar_original():
    base = dict(Capacidad_Litros=120, Tara_kg=47, Diametro_A_mm=508, Longitud_B_mm=705,
                Altura_C_mm=718, Modelo="120L")
    orig = dict(tipos=[dict(nombre="Tanque_120L", parametros=base),
                       dict(nombre="120_L", parametros=dict(base, capacidad_litros=120, tara_kg=47,
                                                            A=508, B=705, C=718, F=38)),
                       dict(nombre="1000_L", parametros=dict(base, capacidad_litros=1000, tara_kg=254,
                                                             A=762, B=238.1, C=976))])
    nuevo = recuperar_tanques(orig)
    assert len(nuevo["tipos"]) == 2 and len(orig["tipos"]) == 3
    assert nuevo["tipos"][0]["parametros"]["F"] == 38
    assert nuevo["tipos"][1]["parametros"]["Tara_kg"] == 254
    with pytest.raises(ValueError, match="Conflicto"):
        variantes_modelo(orig)


def test_tabla_horizontal():
    raiz = Path(__file__).parent
    modelo = json.loads((raiz/"revit_manual/07_INGUSA_TCA_horizontal.json").read_text(encoding="utf8"))
    ref = json.loads((raiz.parent/"eval/referencias.json").read_text())[-1]
    variantes = variantes_modelo(modelo)
    assert len(variantes) == 9
    for v in variantes:
        assert not v["conectores"]
        assert {k: v["cotas"][k] for k in "ABCDEF"} == ref["modelos_mm"][v["nombre"]]
    assert variantes[-1]["cotas"]["capacidad_litros"] == 5000
    assert variantes[3]["cotas"]["capacidad_litros"] == 1850
