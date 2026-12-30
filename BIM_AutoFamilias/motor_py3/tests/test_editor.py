from copy import deepcopy
import pytest

from autofamilias_editor import editar, numero
from test_catalogo_variantes import CASOS, ficha, generar
from variantes_cli import recalcular


@pytest.mark.parametrize("tipo", CASOS)
def test_cambiar_cota_solo_en_segunda_fila(tipo):
    modelo = generar(ficha(tipo))
    v = modelo["family_spec"]["extras"]["variantes"][1]
    fila = modelo["tipos"][1]
    previo = deepcopy(modelo)
    k = next(iter(CASOS[tipo]))
    nueva, actual = recalcular(dict(equipo=tipo, variante=v, fila=fila, cambios={k: v["cotas"][k]+10}))
    assert nueva["geometria"] != v["geometria"]
    assert nueva["evidencia"][k]["fuente"] == "manual"
    assert actual["nombre"] == fila["nombre"]
    assert modelo == previo


def test_edicion_independiente():
    v = dict(geometria=[dict(id="P", tipo="caja", origen=[1, 2, 3], dimensiones=[4, 5, 6])],
             conectores=[dict(id="C", origen=[0, 0, 0], diametro_mm=20)])
    p = dict(X="-10,5", Y=1, Z=0, M1=40, M2=20, M3=6, Material="Acero")
    c = dict(X=1, Y=2, Z=3, Diametro="12,7")
    tipo = dict(parametros={"Marca": "a"})
    nuevo, fila = editar(v, tipo, [p], [c], [dict(Parametro="Marca", Valor="b")])
    assert nuevo["geometria"][0]["origen"][0] == -10.5
    assert nuevo["conectores"][0]["diametro_mm"] == 12.7
    assert fila["parametros"]["Marca"] == "b"
    assert v["geometria"][0]["origen"][0] == 1
    with pytest.raises(ValueError):
        editar(v, tipo, [p], [dict(c, Diametro=0)], [])


@pytest.mark.parametrize("valor", ["", "NaN", "1e999", "-1", "0", "1,2,3"])
def test_dimension_invalida(valor):
    with pytest.raises(ValueError):
        numero(valor, "W", True)
