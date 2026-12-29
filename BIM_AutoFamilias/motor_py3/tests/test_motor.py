import json
import math
from pathlib import Path

import pytest

import extraer_ficha as motor


GOLDEN = Path(__file__).parent / "golden"
COTAS = {
    "bomba_splitcase_diesel": dict(HB=2050, HA=835, EL=1030),
    "bomba_vertical_multietapa": dict(A=520, B=305, brida_a_brida=285),
    "bomba_splitcase": dict(HB=1320, HA=480, CP=640),
    "tanque_gas_estacionario": dict(A=550, B=970, C=765, D=510),
    "cortina_aire": dict(L=1800, A=1680, alto=280),
    "bomba_duplex_vertical": dict(skid_largo=1650, skid_ancho=1550, altura_total=1850),
    "valvula_expansion_termostatica": dict(L1=19, L3=42, D3=66, altura_bulbo=78),
}


@pytest.mark.parametrize("tipo", COTAS)
@pytest.mark.parametrize("caso", ["vacio", "ejemplo"])
def test_golden(tipo, caso):
    info = {} if caso == "vacio" else {"cotas": COTAS[tipo].copy()}
    modelo = motor.CONSTRUCTORES[tipo](info)
    esperado = json.loads((GOLDEN / f"{tipo}_{caso}.json").read_text(encoding="utf8"))
    meta = modelo["metadata"]
    assert meta.pop("cotas_por_defecto")
    assert meta.pop("advertencias") == []
    assert json.dumps(modelo, sort_keys=True) == json.dumps(esperado, sort_keys=True)


@pytest.mark.parametrize("tipo", COTAS)
@pytest.mark.parametrize("caso", ["vacio", "ejemplo"])
def test_geometria_y_conectores(tipo, caso):
    info = {} if caso == "vacio" else {"cotas": COTAS[tipo].copy()}
    modelo = motor.CONSTRUCTORES[tipo](info)
    for elementos in (modelo["geometria"], modelo["conectores"]):
        assert len({e["id"] for e in elementos}) == len(elementos)
    for pieza in modelo["geometria"]:
        if pieza["tipo"] == "caja":
            medidas = pieza["dimensiones"]
            assert len(medidas) == 3
        elif pieza["tipo"] == "cilindro":
            medidas = (pieza["radio"], pieza["longitud"])
        else:
            assert pieza["tipo"] == "tanque_revolucion"
            medidas = (pieza["radio"], pieza["largo_recto"], pieza["prof_cabeza"])
        assert all(d > 0 for d in medidas)
    for conector in modelo["conectores"]:
        assert conector["diametro_mm"] > 0
        assert math.hypot(*conector["direccion"]) == pytest.approx(1)


@pytest.mark.parametrize("texto,total,esperado", [
    ("", 12, [0, 1, 2, 3, 4]), (" ", 2, [0, 1]),
    ("5, 1-3, 2, , 7", 6, [0, 1, 2, 4]), ("0-9", 3, [0, 1, 2]),
])
def test_paginas(texto, total, esperado):
    assert motor.parsear_paginas(texto, total) == esperado


@pytest.mark.parametrize("texto", ["0,10", "3-1", "mal", "2-"])
def test_paginas_invalidas(texto):
    with pytest.raises(ValueError):
        motor.parsear_paginas(texto, 5)


@pytest.mark.parametrize("tipo", ["desconocido", None, " "])
def test_tipo_desconocido(tipo, capsys):
    with pytest.raises(SystemExit) as salida:
        motor.resolver_tipo_equipo({"tipo_equipo": tipo})
    assert salida.value.code == 2
    error = capsys.readouterr().err
    assert all(nombre in error for nombre in COTAS)


@pytest.mark.parametrize("clave", ["EL", "EY", "DSL"])
def test_respaldo_diesel(clave):
    datos = {"tipo_equipo": " BOMBA_SPLITCASE ", "cotas": {clave: 0}}
    assert motor.resolver_tipo_equipo(datos) == "bomba_splitcase_diesel"
    datos["cotas"][clave] = None
    assert motor.resolver_tipo_equipo(datos) == "bomba_splitcase"


def test_cotas_invalidas_y_ausentes():
    modelo = motor.construir_tanque_gas_estacionario({"cotas": {"A": None, "B": "s/d", "C": "717.6"}})
    assert modelo["metadata"]["cotas_por_defecto"] == ["A", "B", "D", "E", "F"]
    assert modelo["geometria"] == motor.construir_tanque_gas_estacionario({})["geometria"]


def test_alternas_sin_falsas_alertas():
    cotas = {"L": 1550, "A": 1300, "B": 650, "profundidad": 320, "D": 240}
    meta = motor.construir_cortina_aire({"cotas": cotas})["metadata"]
    assert meta["cotas_por_defecto"] == []


@pytest.mark.parametrize("tipo,cotas,factor", [
    ("tanque_gas_estacionario", dict(A=50.8, B=70.49, C=71.76, D=44.45, E=31.6, F=3.81), "×10"),
    ("tanque_gas_estacionario", dict(B=7049, C=7176, D=4445, E=3160, F=381), "/10"),
    ("bomba_duplex_vertical", dict(skid_largo=1.4, skid_ancho=1.52, skid_alto=0.1,
                                  altura_total=1.6, altura_cabezales=0.25), "×1000"),
    ("valvula_expansion_termostatica", dict(altura_diafragma=2.79, altura_bulbo=2.95,
                                            diametro_bulbo=0.76, distancia_bulbo=1.62,
                                            altura_ecualizador=1.24, distancia_ecualizador=1.37), "×25.4"),
])
def test_autocorrecciones(tipo, cotas, factor):
    construir = motor.CONSTRUCTORES[tipo]
    modelo = construir({"cotas": cotas})
    avisos = modelo["metadata"]["advertencias"]
    assert len(avisos) == len(cotas)
    for clave in cotas:
        assert any(f"de {clave}:" in aviso and factor in aviso for aviso in avisos)
    escala = float(factor[1:])
    mm = {k: v / escala if factor.startswith("/") else v * escala for k, v in cotas.items()}
    control = construir({"cotas": mm})
    assert control["metadata"]["advertencias"] == []
    for campo in ("geometria", "tipos", "conectores"):
        assert modelo[campo] == control[campo]
