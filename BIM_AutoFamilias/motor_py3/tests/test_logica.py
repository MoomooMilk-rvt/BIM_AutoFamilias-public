import codecs
from pathlib import Path

import pytest

import autofamilias_logica as logica
import extraer_ficha as motor


def test_catalogo_180_l(tmp_path):
    fila = {"capacidad_litros": 180, "tara_kg": 66, "A": 609.6, "B": 997.0,
            "C": 717.6, "D": 558.8, "E": 316.0, "F": 50.8}
    info = {"tipo_equipo": "tanque_gas_estacionario", "fabricante": "INGUSA",
            "catalogo_filas": [{"nombre": "180 L", "parametros": fila}]}
    modelo = motor.fusionar_catalogo_tipos(motor.construir_tanque_gas_estacionario(info), info)
    tipos = logica.limpiar_parametros_tipos(modelo["tipos"])
    base, variante = tipos
    assert base["parametros"]["Capacidad_Litros"] == 120
    assert base["parametros"]["Diametro_A_mm"] == 508
    assert variante["nombre"] == "180_L"
    params = variante["parametros"]
    assert params == dict(base["parametros"], Capacidad_Litros=180, Tara_kg=66,
                          Diametro_A_mm=609.6, Longitud_B_mm=997, Altura_C_mm=717.6,
                          D=558.8, E=316, F=50.8)
    geo = logica._reescalar_geometria_tipo(modelo["geometria"], variante["nombre"], params)
    assert geo[0]["radio"] == 304.8
    assert modelo["geometria"][0]["radio"] == 254
    pata = next(p for p in geo if p["id"].startswith("pata_"))
    assert list(map(abs, pata["origen"][:2])) == [279.4, 158]
    assert pata["dimensiones"][0] == 50.8
    ruta = logica.generar_catalogo_tipos_txt(str(tmp_path / "tanque.rfa"), tipos)
    encabezado, _, fila_180 = Path(ruta).read_text(encoding="utf-16").splitlines()
    columnas = dict(zip(encabezado.split(","), fila_180.split(","), strict=True))
    assert columnas["Capacidad_Litros##NUMBER##GENERAL"] == "180"
    assert columnas["Diametro_A_mm##LENGTH##MILLIMETERS"] == "609.6"


def test_alias_aislados_por_constructor():
    info = {"tipo_equipo": "cortina_aire", "catalogo_filas": [
        {"nombre": "otro", "parametros": {"A": 1510, "G": 20, "LONGITUD_L_MM": "1590,5"}}]}
    modelo = motor.fusionar_catalogo_tipos(motor.construir_cortina_aire(info), info)
    params = modelo["tipos"][1]["parametros"]
    assert params["A"] == 1510 and params["G"] == 20
    assert params["Longitud_L_mm"] == 1590.5
    assert "LONGITUD_L_MM" not in params and "Diametro_A_mm" not in params


@pytest.mark.parametrize("valor", [180, 0, False, "Válvula"])
def test_ultimo_no_vacio(valor):
    params = {"Dato": 120, "dato": valor, "DATO": "  ", "DaTo": None, " ": 8}
    assert logica._limpiar_params_unicos(params) == {"Dato": valor}
    tipos = logica.limpiar_parametros_tipos([{"parametros": params}])
    assert tipos[0]["parametros"] == {"Dato": valor}


def test_catalogo_utf16(tmp_path):
    rfa = str(tmp_path / "ejemplo.rfa")
    tipos = [{"nombre": n, "parametros": {"A": 1, "Alto_mm": 2, "Tara_kg": 3,
                                          "Marca": "México, S.A."}} for n in ("Uno", "Dos")]
    assert logica.generar_catalogo_tipos_txt(rfa, tipos[:1]) is None
    ruta = Path(logica.generar_catalogo_tipos_txt(rfa, tipos))
    contenido = ruta.read_bytes()
    assert contenido.startswith(codecs.BOM_UTF16)
    assert contenido.decode("utf-16").splitlines() == [
        ",A##LENGTH##MILLIMETERS,Alto_mm##LENGTH##MILLIMETERS,Tara_kg##NUMBER##GENERAL,Marca##OTHER##",
        "Uno,1,2,3,México; S.A.", "Dos,1,2,3,México; S.A.",
    ]


def test_alertas_de_trazabilidad():
    modelo = motor.construir_tanque_gas_estacionario({"cotas": {"A": 50.8}})
    resumen, avisos = logica.validar_modelo_previo(modelo)
    assert "Cotas por defecto: B, C, D, E, F" in resumen
    assert modelo["metadata"]["advertencias"][0] in avisos
    assert "×10" in resumen


@pytest.mark.parametrize("campo", ["categoria", "plantilla_rft"])
def test_alerta_plantilla_sin_modificar_datos(campo):
    modelo = motor.construir_valvula_expansion_termostatica({})
    meta = {campo: modelo["metadata"][campo]}
    modelo["metadata"] = meta.copy()
    assert not logica.validar_modelo_previo(modelo, "Metric Pipe Accessories.rft")[1]
    plantilla = "Metric Mechanical Equipment.rft"
    resumen, alertas = logica.validar_modelo_previo(modelo, plantilla)
    assert len(alertas) == 1 and plantilla in resumen
    assert modelo["metadata"] == meta


def test_validacion_dimensiones_y_diametro():
    modelo = {"geometria": [{"tipo": "caja", "dimensiones": [2, 0, 1]}],
              "conectores": [{"disciplina": "Piping", "diametro_mm": 0}]}
    _, alertas = logica.validar_modelo_previo(modelo)
    assert len(alertas) == 2
