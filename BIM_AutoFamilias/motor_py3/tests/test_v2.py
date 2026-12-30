"""Pruebas locales con datos sintéticos. No requieren una clave ni conexión."""
import io
import json
import sys
from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import jsonschema
import pytest
from PIL import Image
import autofamilias_logica as logica
import extraer_ficha as motor
import proveedores
from contrato import Extraccion, Fila, FamilySpec, Medida, OBLIGATORIAS, adaptar, convertir, normalizar
from lectura import imagenes

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = json.loads((ROOT / "schemas/familyspec.v1.schema.json").read_text(encoding="utf8"))


def medida(k, valor, unidad="mm"):
    return Medida(nombre=k, valor=valor, unidad=unidad, pagina=1, evidencia="Muestra de prueba")


def ejemplo(tipo="tablero_control"):
    return Extraccion(tipo_equipo=tipo, fabricante=None, modelo="X", catalogo_filas=[],
                      cotas=[medida("W", 241), medida("D", 170), medida("H", 305)])


@pytest.mark.parametrize("tipo", motor.CONSTRUCTORES)
def test_contrato(tipo):
    info = {"cotas": dict(motor.EQUIPOS[tipo]["ejemplo_sintetico"])}
    salida = adaptar(tipo, motor.CONSTRUCTORES[tipo](info), {}, [])
    jsonschema.Draft202012Validator(SCHEMA).validate(salida.model_dump(mode="json"))
    assert tipo in OBLIGATORIAS
    assert all(v.estado == "supuesto" for v in salida.parametros.values())


def test_esquema_y_selector():
    assert {k: v for k, v in SCHEMA.items() if k != "$schema"} == FamilySpec.model_json_schema()
    ui = next((ROOT / "BIM_AutoFamilias/mi_extension.extension").glob("*/*/*.pushbutton/ui.xaml"))
    tags = {item.get("Tag") for item in ET.parse(ui).findall(".//{*}ComboBoxItem") if item.get("Tag")}
    assert tags == {"auto"}
    equipos = ROOT / "BIM_AutoFamilias/motor_py3/equipos"
    assert {f.parent.name for f in equipos.glob("*/equipo.json")} == set(motor.CONSTRUCTORES)
    assert all(k in motor.PROMPT_TABLA for k in motor.CONSTRUCTORES)


@pytest.mark.parametrize("unidad,valor,esperado", [("cm", 20, 200), ("in", 2, 50.8), ("m", 1.5, 1500)])
def test_unidades(unidad, valor, esperado):
    dato = normalizar(medida("L", valor, unidad))
    assert (dato.valor, dato.fuente, dato.estado) == (esperado, "ficha:p1", "ok")


def test_conflicto_evidencia():
    assert convertir([medida("H", 2), medida("H", 4)], [1])["H"].estado == "conflicto"
    with pytest.raises(ValueError):
        convertir([medida("H", 2)], [2])
    campo = medida("H", 1)
    campo.evidencia = None
    assert normalizar(campo).estado == "NeedsInput"


@pytest.mark.parametrize("w,h,n", [(241, 305, 9), (762, 1727, 10)])
def test_tableros(w, h, n):
    info = {"cotas": {"W": w, "D": 170, "H": h}}
    salida = motor.construir_tablero_control(info)
    assert len(salida["geometria"]) == n
    assert not salida["conectores"] and not salida["metadata"]["fabricante"]
    info["cotas"].update(agua_mm=12, drenaje_mm=9)
    cons = motor.construir_tablero_control(info)["conectores"]
    assert [c["diametro_mm"] for c in cons] == ([12] if w == 241 else [12, 9])
    assert all(c["disciplina"] == "Piping" for c in cons)


def test_d7_y_canonicas():
    ficha = ejemplo()
    ficha.catalogo_filas = [Fila(nombre="x", medidas=[medida("W", 302), medida("succion_mm", 12),
                                                      medida("MIN_HP", 2, "hp")])]
    info, campos, pendientes, fuentes = motor.preparar(Extraccion.model_validate(ficha.model_dump()), [1])
    datos = motor.construir_modelo(info, campos, fuentes, {})
    assert not pendientes and len(datos["tipos"]) == 1
    assert datos["geometria"][0]["dimensiones"][0] == 302
    params = datos["tipos"][0]["parametros"]
    assert params["Ancho_mm"] == 302 and params["Min_HP"] == 2
    assert "succion_mm" not in params


def test_duplicado_tanque():
    base = {"tipos": [{"nombre": "Tipo_1", "parametros": {"Diametro_A_mm": 120, "B": 950}}]}
    info = {"tipo_equipo": "tanque_gas_estacionario", "catalogo_filas": [
        {"nombre": "TIPO 1", "parametros": {"A": 500, "tara_kg": 0}}]}
    assert motor.fusionar_catalogo_tipos(base, info)["tipos"] == [
        {"nombre": "Tipo_1", "parametros": {"Diametro_A_mm": 500, "Tara_kg": 0, "B": 950}}]


def test_escala_normalizada():
    modelo = motor.construir_tanque_gas_estacionario({"_normalizadas": True, "cotas": {"B": 7049}})
    assert modelo["tipos"][0]["parametros"]["Longitud_B_mm"] == 7049
    assert "conservaron" in modelo["metadata"]["advertencias"][0]


@pytest.mark.parametrize("codigo,intentos", [(401, 1), (429, 3), (503, 3)])
def test_reintentos(monkeypatch, codigo, intentos):
    error = RuntimeError()
    error.code = codigo
    llamada = Mock(side_effect=error)
    monkeypatch.setattr("time.sleep", Mock())
    with pytest.raises(RuntimeError):
        proveedores.reintentar(llamada)
    assert llamada.call_count == intentos


def test_aislar_claves():
    config = {"gemini_api_key": "simulada"}
    sesion = {"modelo": "demo", "url": "https://example.invalid/chat/completions"}
    with pytest.raises(ValueError):
        proveedores.configurar(config, sesion, False)
    sesion.update(clave="otra")
    assert proveedores.configurar(config, sesion, False)[2] == "otra"
    with pytest.raises(ValueError):
        proveedores.configurar(config, sesion, True)
    with pytest.raises(ValueError):
        proveedores.configurar(config, dict(sesion, url="http://example.invalid/"), False)


def test_pdf_local(tmp_path):
    pdf = tmp_path / "ficha.pdf"
    img = Image.new("RGB", (72, 72))
    img.save(pdf, save_all=True, append_images=[img])
    total, hojas = imagenes(pdf, lambda n: [1], 72)
    assert total == 2 and hojas[0].size == (72, 72)


def test_purga(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for carpeta in a, b:
        carpeta.mkdir()
        for nombre in ("respuesta.json", "ultimo_modelo.json", "preview_hoja.png", "solido_temp.stl"):
            (carpeta / nombre).touch()
    (a / "elegida.rfa").touch()
    logica.purgar_temporales(str(a))
    assert [x.name for x in a.iterdir()] == ["elegida.rfa"]
    assert len(list(b.iterdir())) == 4


def test_cadena_sin_red(monkeypatch, tmp_path):
    ficha = ejemplo("bomba_splitcase")
    ficha.cotas.pop()
    consultar = Mock(return_value=(ficha.model_dump_json(), None))
    monkeypatch.setattr(proveedores, "consultar", consultar)
    monkeypatch.setattr(motor, "cargar_config", lambda: {})
    monkeypatch.setattr(motor, "SALIDA_JSON", tmp_path / "ultimo_modelo.json")
    ruta = tmp_path / "ejemplo.png"
    Image.new("RGB", (12, 20)).save(ruta)
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", str(ruta), "1", "--arquetipo", "TABLERO_CONTROL"])
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"clave":"clave-simulada"}'))
    assert motor.main() == 3
    assert not motor.SALIDA_JSON.exists()
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", "--completar"])
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"manual":{"H":310}}'))
    assert motor.main() == 0
    assert consultar.call_count == 1
    final = json.loads(motor.SALIDA_JSON.read_text(encoding="utf8"))
    assert final["family_spec"]["parametros"]["H"]["fuente"] == "manual"
    assert final["geometria"][0]["dimensiones"] == [241, 170, 310]
    assert all("clave-simulada" not in p.read_text(encoding="utf8") for p in tmp_path.glob("*.json"))


def test_evaluacion_rechaza_ausencia_y_supuesto():
    from eval.evaluar import evaluar
    real = {"parametros": {"A": {"valor": 4, "estado": "ok", "unidad": "mm"},
                            "B": {"valor": 4, "estado": "supuesto", "unidad": "mm"}}}
    resultado = evaluar({k: {"valor": 4, "unidad": "mm"} for k in "ABC"}, real)
    assert resultado["campos"] == {"A": True, "B": False, "C": False}


def test_ficha_mala_no_consume_ia(monkeypatch, tmp_path):
    consultar = Mock()
    monkeypatch.setattr(proveedores, "consultar", consultar)
    monkeypatch.setattr(motor, "SALIDA_JSON", tmp_path / "ultimo_modelo.json")
    ruta = tmp_path / "vacia.pdf"
    ruta.touch()
    monkeypatch.setattr(sys, "argv", ["cli", str(ruta)])
    with pytest.raises(ValueError, match="vacío"):
        motor.main()
    consultar.assert_not_called()


def test_tablero_faltante_no_usa_medidas_del_ejemplo():
    with pytest.raises(ValueError, match="NeedsInput"):
        motor.construir_tablero_control({})


def test_web_no_sobrescribe():
    info, campos, _, fuentes = motor.preparar(ejemplo(), [1])
    web = {"Ancho_mm": {"valor": 900, "fuente": "web:https://example.invalid"}}
    modelo = motor.construir_modelo(info, campos, fuentes, web)
    assert modelo["tipos"][0]["parametros"]["Ancho_mm"] == 241
    assert modelo["family_spec"]["extras"]["web"] == web


def test_canonicas_json_antiguo():
    tipos = [{"nombre": "A", "parametros": {"min_hp": 10, "tamano": 9}},
             {"nombre": "B", "parametros": {"Min_HP": 12, "SUCCION_MM": 75}}]
    assert [t["parametros"] for t in logica.limpiar_parametros_tipos(tipos, True)] == [
        {"Min_HP": 10}, {"Min_HP": 12}]
    assert "SUCCION_MM" in logica.limpiar_parametros_tipos(tipos)[1]["parametros"]


def test_alias_de_tablero_sin_datos_de_bomba():
    ficha = ejemplo()
    ficha.cotas = [medida("ANCHO", 241), medida("FONDO_MM", 170), medida("ALTO", 305),
                   medida("descarga_mm", 10)]
    info, campos, pendientes, _ = motor.preparar(ficha, [1])
    assert not pendientes and set(campos) == {"W", "D", "H"}
    assert info["descarga_mm"] is None


def test_d7_correccion_de_fila_no_positiva():
    ficha = ejemplo()
    ficha.catalogo_filas = [Fila(nombre="X", medidas=[medida("W", 0)])]
    assert motor.preparar(ficha, [1])[2] == ["W"]
    info, campos, pendientes, fuentes = motor.preparar(ficha, [1], manual={"W": 260})
    modelo = motor.construir_modelo(info, campos, fuentes, {})
    assert not pendientes
    assert modelo["tipos"][0]["parametros"]["Ancho_mm"] == 260
    assert modelo["geometria"][0]["dimensiones"][0] == 260


def test_plano_grande_con_presupuesto_de_memoria(tmp_path):
    from lectura import escala_pdf
    from math import ceil
    for n in (1, 2, 10, 20):
        factor = escala_pdf(3456, 2592, 250, n)
        assert ceil(3456 * factor) * ceil(2592 * factor) * n <= 80_000_000
    assert escala_pdf(612, 792, 250, 1) == 250 / 72
    with pytest.raises(ValueError):
        escala_pdf(0, 792, 250, 1)
    plano = tmp_path / "plano.pdf"
    Image.new("RGB", (480, 360)).save(plano, resolution=10)
    _, hojas = imagenes(plano, lambda n: [0], 250)
    w, h = hojas[0].size
    assert w * h <= 16_000_000 and w/h == pytest.approx(4/3, abs=0.001)


@pytest.mark.parametrize("perfil", list(proveedores.PERFILES))
def test_ficha_a_familyspec_por_perfil(perfil, tmp_path, monkeypatch):
    """Se sustituye el transporte y se conserva el contrato, la receta y la validación."""
    from google import genai

    texto = ejemplo().model_dump_json()
    cliente = Mock()
    cliente.models.generate_content.return_value.text = texto
    monkeypatch.setattr(genai, "Client", Mock(return_value=cliente))
    conexion = Mock()
    respuesta = conexion.getresponse.return_value
    respuesta.status = 200
    paquetes = {
        "openai": {"status": "completed", "output": [{"type": "message",
                   "content": [{"type": "output_text", "text": texto}]}]},
        "ollama": {"done": True, "message": {"content": texto}},
        "claude": {"stop_reason": "end_turn", "content": [{"type": "text", "text": texto}]},
    }
    respuesta.read.return_value = json.dumps(paquetes.get(perfil, {
        "choices": [{"message": {"content": texto}, "finish_reason": "stop"}]})).encode()
    monkeypatch.setattr("http.client.HTTPConnection", Mock(return_value=conexion))
    monkeypatch.setattr("http.client.HTTPSConnection", Mock(return_value=conexion))
    monkeypatch.setattr(motor, "cargar_config", lambda: {})
    monkeypatch.setattr(motor, "SALIDA_JSON", tmp_path / "ultimo_modelo.json")
    ruta = tmp_path / "prueba.png"
    Image.new("RGB", (24, 16)).save(ruta)
    sesion = dict(proveedor=perfil, modelo="modelo-demo", clave="" if perfil == "ollama" else "clave-simulada")
    if perfil == "compatible":
        sesion["url"] = "https://example.invalid/v1/chat/completions"
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", str(ruta), "1"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(sesion)))
    assert motor.main() == 0
    final = json.loads(motor.SALIDA_JSON.read_text(encoding="utf8"))
    assert final["family_spec"]["parametros"]["W"]["fuente"] == "ficha:p1"
    assert final["geometria"][0]["dimensiones"] == [241, 170, 305]
    assert all("clave-simulada" not in p.read_text(encoding="utf8") for p in tmp_path.glob("*.json"))
    if perfil == "gemini":
        cliente.close.assert_called_once()
    else:
        conexion.close.assert_called_once()
