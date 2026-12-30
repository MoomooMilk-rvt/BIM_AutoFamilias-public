import json
from pathlib import Path
import pytest
import jsonschema

import extraer_ficha as motor
from contrato import Medida, Fila, Extraccion
from catalogo import variantes_modelo

CASOS = {
    "bomba_splitcase": dict(HB=1300, HA=480, succion_mm=100, descarga_mm=80),
    "bomba_splitcase_diesel": dict(HB=2100, HA=830, EL=990, succion_mm=120, descarga_mm=100),
    "bomba_vertical_multietapa": dict(A=440, B=300, brida_a_brida=255, succion_mm=32, descarga_mm=32),
    "bomba_duplex_vertical": dict(skid_largo=1400, skid_ancho=1500, altura_total=1600, succion_mm=62, descarga_mm=51),
    "cortina_aire": dict(L=1500, profundidad=300, alto=250),
    "valvula_expansion_termostatica": dict(L3=39, L4=52, D3=62, succion_mm=22, descarga_mm=28),
    "tanque_gas_estacionario": dict(A=700, B=1300, C=910, D=620, E=380, F=50, salida_gas_mm=20),
    "tablero_control": dict(W=241, D=170, H=305),
}


def ficha(tipo):
    def lista(escala):
        return [Medida(nombre=k, valor=v * escala, unidad="mm", pagina=1, evidencia="ejemplo sintético")
                for k, v in CASOS[tipo].items()]
    return Extraccion(tipo_equipo=tipo, fabricante=None, modelo="Modelo A", cotas=lista(1),
                      catalogo_filas=[Fila(nombre="Modelo B", medidas=lista(1.2))])


def generar(lectura, manual=None):
    info, campos, pendientes, fuentes = motor.preparar(lectura, [1], manual=manual)
    assert not pendientes
    return motor.construir_modelo(info, campos, fuentes, {})


@pytest.mark.parametrize("tipo", CASOS)
def test_dos_tamanos_independientes(tipo):
    modelo = generar(ficha(tipo))
    a, b = variantes_modelo(modelo)
    assert a["geometria"] != b["geometria"]
    assert modelo["geometria"] == a["geometria"]
    assert a["cotas"] == CASOS[tipo]
    assert b["cotas"] == pytest.approx({k: v*1.2 for k, v in CASOS[tipo].items()})
    if a["conectores"]:
        assert a["conectores"][0]["diametro_mm"] != b["conectores"][0]["diametro_mm"]
    esquema = Path(__file__).resolve().parents[3] / "schemas/familyspec.v1.schema.json"
    jsonschema.validate(modelo["family_spec"], json.loads(esquema.read_text(encoding="utf8")))


def test_no_prestar_medidas_de_otra_fila():
    lectura = ficha("tablero_control")
    lectura.catalogo_filas[0].medidas.pop()
    assert motor.preparar(lectura, [1])[2] == ["Modelo B · H"]
    a, b = variantes_modelo(generar(lectura, {"Modelo B · H": 398}))
    assert b["evidencia"]["H"]["fuente"] == "manual"
    assert [v["geometria"][0]["dimensiones"][2] for v in (a, b)] == [305, 398]


def test_catalogo_anterior_cinco_tanques():
    archivo = Path(__file__).parent / "revit_manual/01_tanque_catalogo_corregido.json"
    modelo = json.loads(archivo.read_text(encoding="utf8"))
    variantes = variantes_modelo(modelo)
    assert len(variantes) == 5
    assert len({v["conectores"][0]["origen"][2] for v in variantes}) == 5
    for tipo, v in zip(modelo["tipos"], variantes):
        tanque = v["geometria"][0]
        assert 2*tanque["radio"] == tipo["parametros"]["Diametro_A_mm"]
        assert tanque["largo_recto"] + 2*tanque["prof_cabeza"] == pytest.approx(
            tipo["parametros"]["Longitud_B_mm"], abs=0.02)
