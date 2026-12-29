"""Pruebas de control de flujo con dobles de Revit y WPF."""

import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, call

import pytest


BASE = Path(__file__).resolve().parents[2]
SCRIPT = (BASE / "mi_extension.extension/Herramientas.tab/Familias.panel"
          / "GeneradorFamilias.pushbutton/script.py")


@pytest.fixture
def boton(monkeypatch):
    for nombre in ("clr", "System", "System.Collections.ObjectModel", "System.ComponentModel",
                   "System.Windows", "System.Windows.Forms", "System.Windows.Media.Imaging",
                   "pyrevit", "Autodesk.Revit.DB", "Autodesk.Revit.DB.Plumbing",
                   "Autodesk.Revit.DB.Electrical", "Autodesk.Revit.DB.Mechanical"):
        monkeypatch.setitem(sys.modules, nombre, MagicMock())
    sys.modules["pyrevit"].forms.WPFWindow = object
    sys.modules["Autodesk.Revit.DB"].IFamilyLoadOptions = object
    sys.modules["System.ComponentModel"].INotifyPropertyChanged = object
    monkeypatch.delenv("BIM_AUTOFAMILIAS_HOME", raising=False)
    spec = importlib.util.spec_from_file_location("generador_prueba", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    modulo.guardar_prefs = Mock()
    modulo.__revit__ = Mock()
    return modulo


def test_ruta_pushbutton(boton):
    assert Path(boton.BASE_DIR) == BASE
    assert Path(boton.SCRIPT_EXTRAER) == BASE / "motor_py3/extraer_ficha.py"


@pytest.mark.parametrize("error", [None, ValueError("prueba")])
def test_liberar_boton(boton, error):
    ventana = object.__new__(boton.GeneradorFamiliasWindow)
    ventana.btnGenerar = Mock()
    ventana._generar_familia = Mock(side_effect=error)
    ventana.on_generar(None, None)
    ventana._generar_familia.assert_called_once()
    assert ventana._generando is False
    assert ventana.btnGenerar.IsEnabled is True
    assert boton.forms.alert.called == bool(error)


def test_salida_lote_y_resumen(boton, tmp_path):
    ventana = object.__new__(boton.GeneradorFamiliasWindow)
    ventana.btnGenerar = Mock()
    ventana.txtRft = Mock(Text=str(tmp_path / "prueba.rft"))
    Path(ventana.txtRft.Text).touch()
    ventana.txtSalida = Mock(Text=str(tmp_path))
    ventana.txtNombre = Mock(Text="Tanques")
    ventana.txtJson = Mock(Text="")
    ventana.txtEstado = Mock()
    ventana.piezas_vm = MagicMock(Count=1)
    ventana.json_data = {"geometria": [{"tipo": "caja", "dimensiones": [1, 2, 3]}],
                         "tipos": [{"nombre": "A"}, {"nombre": "B"}]}
    dialogo = boton.SaveFileDialog.return_value

    def elegir_ruta():
        dialogo.FileName = str(tmp_path / "Tanques.rfa")
        return boton.DialogResult.OK

    dialogo.ShowDialog.side_effect = elegir_ruta
    boton.forms.alert.return_value = True
    boton.inyectar_parametros_tipo = Mock()
    boton.generar_lote = Mock(return_value=(["Tanques_A.rfa"], ["B: fallo"], []))
    ventana.on_generar(None, None)
    boton.generar_lote.assert_called_once()
    mensaje = boton.forms.alert.call_args.args[0]
    assert "Tanques_A.rfa" in mensaje and "B: fallo" in mensaje
    assert ventana.btnGenerar.IsEnabled is True
    assert ventana._generando is False


def test_lote_continua_tras_error(boton, tmp_path):
    app = Mock()
    docs = [Mock() for _ in range(4)]
    app.NewFamilyDocument.side_effect = docs
    transacciones = [Mock() for _ in docs]
    boton.Transaction.side_effect = transacciones
    for tr in transacciones:
        tr.GetStatus.return_value = tr.Commit.return_value = boton.TransactionStatus.Committed
    transacciones[0].GetStatus.return_value = boton.TransactionStatus.Started
    transacciones[1].Commit.return_value = boton.TransactionStatus.RolledBack
    docs[2].SaveAs.side_effect = OSError("archivo ocupado")
    boton.construir_geometria_en_familia = Mock(side_effect=[ValueError("pieza"), {}, {}, {}])
    boton.crear_conectores_mep = Mock()
    boton.inyectar_parametros_tipo = Mock()
    tipos = [{"nombre": n} for n in ("A", "B", "C", "D")]
    creados, fallidos, cierres = boton.generar_lote(
        app, "prueba.rft", str(tmp_path), "familia", tipos, [], [])
    assert creados == [str(tmp_path / "familia_D.rfa")]
    assert [f.split(":")[0] for f in fallidos] == ["A", "B", "C"]
    assert not cierres
    transacciones[0].RollBack.assert_called_once()
    for tr in transacciones[1:]:
        tr.RollBack.assert_not_called()
    for doc in docs:
        doc.Close.assert_called_once_with(False)
    for doc in docs[:2]:
        doc.SaveAs.assert_not_called()


def test_materiales_lote(boton):
    doc = Mock()
    piezas = [{"id": tipo, "tipo": tipo, "material": "Acero"}
              for tipo in ("caja", "cilindro", "tanque_revolucion")]
    boton.crear_extrusion_caja = Mock()
    boton.crear_extrusion_cilindro = Mock()
    boton.crear_revolucion_tanque = Mock()
    boton.asignar_material_seguro = Mock()
    elementos = boton.construir_geometria_en_familia(doc, piezas)
    assert len(elementos) == 3
    assert boton.asignar_material_seguro.call_args_list == [
        call(elem, doc, "Acero") for elem in elementos.values()]


@pytest.mark.parametrize("disciplina", ["Electrical", "HVAC", "Duct"])
def test_enruta_conector(boton, disciplina):
    doc, cara = Mock(), Mock()
    boton.buscar_cara_conector = Mock(return_value=cara)
    boton.crear_conector_multidisciplina = Mock()
    con = {"disciplina": disciplina, "diametro_mm": None}
    assert boton.crear_conectores_mep(doc, {}, [con]) == 1
    boton.crear_conector_multidisciplina.assert_called_once_with(doc, con, cara.Reference)
    boton.ConnectorElement.CreatePipeConnector.assert_not_called()
    boton.buscar_cara_conector.return_value = None
    assert boton.crear_conectores_mep(doc, {}, [con]) == 0


@pytest.mark.parametrize("medidas,perfil", [
    ({"ancho_mm": 300, "alto_mm": 200}, "Rectangular"),
    ({"diametro_mm": 200}, "Round"),
])
def test_perfil_ducto(boton, medidas, perfil):
    doc, cara = Mock(), Mock()
    datos = dict(medidas, disciplina="Duct", sistema="ReturnAir")
    boton.crear_conector_multidisciplina(doc, datos, cara)
    forma = getattr(sys.modules["Autodesk.Revit.DB"].ConnectorProfileType, perfil)
    sistema = sys.modules["Autodesk.Revit.DB.Mechanical"].DuctSystemType.ReturnAir
    boton.ConnectorElement.CreateDuctConnector.assert_called_once_with(doc, sistema, forma, cara)


def test_conector_electrico(boton):
    doc, cara = Mock(), Mock()
    datos = {"disciplina": "Electrical", "sistema": "PowerBalanced"}
    boton.crear_conector_multidisciplina(doc, datos, cara)
    sistema = sys.modules["Autodesk.Revit.DB.Electrical"].ElectricalSystemType.PowerBalanced
    boton.ConnectorElement.CreateElectricalConnector.assert_called_once_with(doc, sistema, cara)
