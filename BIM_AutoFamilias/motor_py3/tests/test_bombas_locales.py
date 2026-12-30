"""Tablas abreviadas y casos de control sin red ni archivos del fabricante."""
import io
import json
import sys
from unittest.mock import Mock

import pytest

import extraer_ficha as motor
import proveedores
from reconocer_local import ErrorLectura, extraer, tabla_bomba

CABECERA = "TYPE PORTS DIMENSIONS mm kg DN1 DN2 a f h h1 h2 h3 "
PK = CABECERA + """i m t n2 w s 1~ 3~
PKm 60® PK 60® 1" 1" 38 208 145 56 75 131 20 55 118 94-100 53 7 5.0 5.0"""
JSW = CABECERA + """t n2 w s 1~ 3~
JSWm 1C JSW 1C
1" 1" 94 357 171 127 35 162 158 124 24 10
9.7 9.7 JSWm 1B JSW 1B 9.8 9.8 JSWm 1A JSW 1A 10.7 10.0
JSWm 2C JSW 2C 1" 1" 96 389 200 * 147 33 180 180 142 22 10
14.0 14.0 JSWm 2A JSW 2A 15.0 14.0
ABSORPTION Single-ph. 230 V JSWm 1C 2.6 A
(*) h=220 mm for single-phase 110 V versions"""


def extremos(pieza, eje):
    if pieza["tipo"] == "caja":
        longitud = pieza["dimensiones"][eje]
    elif pieza["eje"] == "XYZ"[eje]:
        longitud = pieza["longitud"]
    else:
        longitud = pieza["radio"] * 2
    centro = pieza["origen"][eje]
    return centro-longitud/2, centro+longitud/2


@pytest.mark.parametrize("texto,total", [(PK, 2), (JSW, 12)])
def test_volumen_y_puertos(texto, total):
    lectura = extraer(*tabla_bomba(texto), 3, "Pedrollo")
    info, campos, pendientes, fuentes = motor.preparar(lectura, [3])
    assert not pendientes
    modelo = motor.construir_modelo(info, campos, fuentes, {})
    variantes = modelo["family_spec"]["extras"]["variantes"]
    assert len(variantes) == total
    for v in variantes:
        c = v["cotas"]
        assert all(x["fuente"] == "ficha:p3" for x in v["evidencia"].values())
        for eje, limites in enumerate(((0, c["f"]), (-c["t"]/2, c["t"]/2), (0, c["h"]))):
            intervalos = [extremos(p, eje) for p in v["geometria"]]
            assert (min(x for x, _ in intervalos), max(y for _, y in intervalos)) == pytest.approx(limites)
        entrada, salida = v["conectores"]
        assert entrada["diametro_mm"] == salida["diametro_mm"] == 25.4
        assert entrada["direccion"] == [-1, 0, 0] and salida["direccion"] == [0, 0, 1]
        assert salida["origen"][0]-entrada["origen"][0] == pytest.approx(c["a"])
        assert entrada["origen"][2] == c["h1"] and salida["origen"][2] == c["h3"]
        if texto == PK:
            assert (c["n2_min"], c["n2_max"]) == (94, 100)
        elif "2" in v["nombre"]:
            assert c["h"] == (220 if "110 V" in v["nombre"] else 200)
        else:
            assert c["f"] == 357


def test_medidas_cambiadas_e_incompletas():
    assert tabla_bomba(PK.replace("208", "216"))[1]["PK 60"]["f"] == (216, "mm")
    assert tabla_bomba(JSW.replace("JSW 1C", "JSW 3C")) is None
    assert tabla_bomba(JSW.replace("h=220", "ilegible")) is None
    assert tabla_bomba(PK.replace("DN1 DN2", "DN2 DN1")) is None
    with pytest.raises(ErrorLectura):
        tabla_bomba(PK.replace("131", "140"))


def test_lectura_sin_proveedor_y_captura(tmp_path, monkeypatch):
    from PIL import Image

    ruta = tmp_path / "plano.png"
    Image.new("RGB", (100, 100)).save(ruta)
    consulta = Mock(side_effect=AssertionError)
    monkeypatch.setattr(proveedores, "consultar", consulta)
    monkeypatch.setattr(motor, "cargar_config", consulta)
    salida = tmp_path / "ultimo_modelo.json"
    monkeypatch.setattr(motor, "SALIDA_JSON", salida)
    tipo = "bomba_periferica"
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", "--local", str(ruta), "", "--arquetipo", tipo])
    monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
    assert motor.main() == 3
    pendientes = json.loads((tmp_path / "pendientes.json").read_text())
    assert len(pendientes) == 8
    assert all(v["valor"] is None and v["estado"] == "NeedsInput" for v in pendientes.values())
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", "--completar"])
    manual = motor.EQUIPOS[tipo]["ejemplo_sintetico"]
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"manual": manual})))
    assert motor.main() == 0
    assert json.loads(salida.read_text())["family_spec"]["parametros"]["h"]["fuente"] == "manual"
    consulta.assert_not_called()


def test_ocr_no_inventa_medidas(monkeypatch):
    import ocr_local

    monkeypatch.setattr(ocr_local, "imagenes", lambda *args: (1, [None]))
    monkeypatch.setattr(ocr_local, "texto_ocr", lambda img: "PKm 60 208145")
    assert "PK" in ocr_local.sugerencia(None, [0])



def test_pdf_danado(tmp_path):
    from reconocer_local import reconocer

    p = tmp_path / "danado.pdf"
    p.write_bytes(b"%PDF-")
    with pytest.raises(ErrorLectura, match="PDF"):
        reconocer(p, lambda total: [0], "")


def test_fila_de_bomba_incompleta():
    lectura = extraer(*tabla_bomba(PK), 2)
    lectura.catalogo_filas[0].medidas = [c for c in lectura.catalogo_filas[0].medidas if c.nombre != "h"]
    _, campos, pendientes, _ = motor.preparar(lectura, [2])
    assert pendientes == ["PK 60 · h"]
    assert campos[pendientes[0]].valor is None


def test_sesion_vacia_usa_lector_local(tmp_path, monkeypatch):
    import reconocer_local

    leer = Mock(return_value=extraer(*tabla_bomba(PK), 2, "Pedrollo"))

    def abrir(ruta, seleccionar, equipo):
        assert seleccionar(2) == [0, 1]
        return leer()

    monkeypatch.setattr(reconocer_local, "reconocer", abrir)
    monkeypatch.setattr(motor, "cargar_config", Mock(side_effect=AssertionError))
    monkeypatch.setattr(motor, "SALIDA_JSON", tmp_path / "ultimo_modelo.json")
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", "bomba.pdf"])
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"proveedor":"gemini","clave":""}'))
    assert motor.main() == 0
    leer.assert_called_once()
    modelo = json.loads(motor.SALIDA_JSON.read_text())
    assert len(modelo["tipos"]) == 2
    assert len(modelo["metadata"]["advertencias"]) == 1
