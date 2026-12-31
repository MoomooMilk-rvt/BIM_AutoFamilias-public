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


def test_tipos_en_una_familia(boton):
    doc = Mock()
    fm = doc.FamilyManager
    fm.Types, fm.Parameters = [], []
    fm.AddParameter.return_value.IsReadOnly = False
    fm.NewType.side_effect = ["A", "B"]
    tipos = [{"nombre": nombre, "parametros": {"Ancho_mm": valor}}
             for nombre, valor in (("A", 150), ("B", 250))]
    assert boton.cargar_tipos_familia(doc, tipos) == 2
    assert fm.NewType.call_args_list == [call("A"), call("B")]
    assert fm.CurrentType == "A" and doc.Regenerate.call_count == 3
    assert [c.args[1] for c in fm.Set.call_args_list] == pytest.approx([150 / 304.8, 250 / 304.8], abs=1e-12)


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


@pytest.mark.parametrize("disciplina", ["HVAC", "Duct"])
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


@pytest.mark.parametrize("datos", [{"disciplina": "Electrical"}, {"disciplina": "Eléctrico"},
                                    {"tipo": "electrical"}, {"disciplina": "electrico"}])
def test_sin_conector_electrico(boton, datos):
    doc, cara = Mock(), Mock()
    assert boton.crear_conector_multidisciplina(doc, datos, cara) is None
    assert boton.crear_conectores_mep(doc, {}, [datos]) == 0
    boton.ConnectorElement.CreateElectricalConnector.assert_not_called()
    boton.ConnectorElement.CreatePipeConnector.assert_not_called()

def test_cota_tanque(boton):
    db = sys.modules["Autodesk.Revit.DB"]
    vista = Mock(IsTemplate=False, ViewType=db.ViewType.Elevation)
    vista.ViewDirection.Y = 1
    db.FilteredElementCollector.return_value.OfClass.return_value = [vista]
    doc = Mock()
    param = Mock()
    param.Definition.Name = "Longitud_B_mm"
    doc.FamilyManager.Parameters = [param]
    boton.referencias_tanque(doc, [{"parametros": {"Longitud_B_mm": 1300}}])
    assert doc.FamilyCreate.NewReferencePlane.call_count == 2
    doc.FamilyManager.SetFormula.assert_called_once_with(doc.FamilyManager.AddParameter.return_value, "Diametro_A_mm / 2")
    assert doc.FamilyCreate.NewLinearDimension.return_value.FamilyLabel == param


def test_un_parametro_omitido_detiene_guardado(boton):
    doc = Mock()
    doc.FamilyManager.Types = []
    boton.inyectar_parametros_tipo = Mock(return_value=0)
    with pytest.raises(ValueError, match="asignar"):
        boton.cargar_tipos_familia(doc, [{"nombre": "A", "parametros": {"A": 100}}])
    doc.SaveAs.assert_not_called()


def test_medidas_mal_formadas(boton):
    pieza = boton.PiezaVM({"id": "prueba", "tipo": "caja", "dimensiones": [1, 2, 3]})
    for valor in ("-1,2,3", "nan,2,3", "1,2", "1,2,3,4"):
        pieza.Medidas = valor
        with pytest.raises(ValueError):
            pieza.to_dict()


def test_plantilla_metrica_sin_hospedaje(boton, tmp_path):
    app = Mock()
    app.FamilyTemplatePath = str(tmp_path / "Spanish")
    for ruta in ("Spanish/Modelo genérico métrico Adaptativo.rft",
                 "English/Mechanical Equipment.rft", "English/Metric Mechanical Equipment.rft",
                 "English/Metric Generic Model.rft", "English/Metric Generic Model wall based.rft"):
        archivo = tmp_path / ruta
        archivo.parent.mkdir(exist_ok=True)
        archivo.touch()
    assert Path(boton.resolver_plantilla_rft_inteligente(app, "Mechanical Equipment")).name == "Metric Mechanical Equipment.rft"
    assert Path(boton.resolver_plantilla_rft_inteligente(app, "Pipe Accessories")).name == "Metric Generic Model.rft"


def test_asociacion_diametro_antes_que_radio(boton):
    fm, elemento, diametro = Mock(), Mock(), Mock()
    diametro.IsReadOnly = False
    elemento.get_Parameter.return_value = diametro
    boton.af.vincular_diametro(fm, elemento, "entrada", 22, True)
    elemento.get_Parameter.assert_called_once_with(boton.BuiltInParameter.CONNECTOR_DIAMETER)
    diametro.Set.assert_called_once_with(pytest.approx(22 / 304.8))
    fm.AssociateElementParameterToFamilyParameter.assert_called_once_with(diametro, fm.get_Parameter.return_value)


def test_respaldo_radio_asociable(boton):
    fm, elemento, diametro, radio = Mock(), Mock(), Mock(), Mock()
    diametro.IsReadOnly = radio.IsReadOnly = False
    fm.CanElementParameterBeAssociated.side_effect = [False, True]
    elemento.get_Parameter.side_effect = [diametro, radio]
    boton.af.vincular_diametro(fm, elemento, "salida", 28, True)
    diametro.Set.assert_not_called()
    radio.Set.assert_called_once_with(pytest.approx(14 / 304.8))
    fm.SetFormula.assert_called_once_with(fm.AddParameter.return_value, "Salida_mm / 2")


def test_reutiliza_solo_la_vista_de_geometria_identica(boton, tmp_path):
    w = object.__new__(boton.GeneradorFamiliasWindow)
    w._activo = False
    w._vista3d = None
    w.aplicar_cambios = Mock(return_value=True)
    w.ejecutar_analisis = Mock()
    w.indice = 0
    w.carpeta = str(tmp_path)
    w.variantes = [dict(nombre="Tipo A", geometria=[dict(id="A", radio=10)], conectores=[])]
    w.json_data = dict(tipos=[{}])
    w.btnVista, w.btnIfc, w.escena, w.tab3d, w.txtEstado = (Mock() for _ in range(5))
    w.on_regenerar_cad(w.btnVista, None)
    firma = w.ejecutar_analisis.call_args.args[2][2]
    w._vista3d = (firma, None)
    w.on_regenerar_cad(w.btnVista, None)
    assert w.tab3d.IsSelected and w.ejecutar_analisis.call_count == 1
    w.on_regenerar_cad(Mock(), None)
    assert w.ejecutar_analisis.call_args.args[0] == []
    w.variantes[0]["geometria"][0]["radio"] = 12
    w.on_regenerar_cad(w.btnVista, None)
    assert w.ejecutar_analisis.call_count == 3


@pytest.mark.parametrize("ocupado,indice,proveedor", [(True, 1, 0), (False, -1, 0),
                                                        (False, 1, 1), (False, 0, 2)])
def test_disponibilidad_segun_modelo_y_proveedor(boton, ocupado, indice, proveedor):
    w = Mock(_activo=ocupado, indice=indice, pagina_actual=1, total_paginas=2)
    w.cmbProveedor.SelectedItem.Tag = ["gemini", "compatible", "claude"][proveedor]
    boton.GeneradorFamiliasWindow.actualizar_acciones(w)
    assert w.progreso.IsIndeterminate == ocupado
    assert w.btnGenerar.IsEnabled == w.btnVista.IsEnabled == (not ocupado and indice >= 0)
    assert w.chkBuscarWeb.IsEnabled == (not ocupado and proveedor == 0)
    assert w.txtUrl.IsEnabled == (not ocupado and proveedor == 1)
    assert not w.btnPagAnt.IsEnabled
    assert w.btnPagSig.IsEnabled == (not ocupado)


def test_aviso_de_plantilla_lleva_al_campo(boton):
    w = Mock()
    w.txtRft.Text = ""
    boton.GeneradorFamiliasWindow._generar_familia(w)
    assert w.ajustes.IsExpanded
    w.txtRft.Focus.assert_called_once()
    w.aplicar_cambios.assert_not_called()


def test_nombre_y_encabezados_del_editor():
    import xml.etree.ElementTree as ET
    raiz = ET.parse(SCRIPT.with_name("ui.xaml"))
    elementos = {e.get("{http://schemas.microsoft.com/winfx/2006/xaml}Name"): e for e in raiz.iter()}
    for nombre in ("dgPiezas", "dgCotas", "dgTipos", "dgConectores"):
        assert elementos[nombre].get("AutomationProperties.Name")
        columnas = elementos[nombre].findall(".//{*}DataGridTextColumn")
        assert columnas and all(int(c.get("MinWidth")) >= 40 for c in columnas)
    assert elementos["btnPagAnt"].get("AutomationProperties.Name") == "Página anterior"
    assert elementos["btnPagSig"].get("AutomationProperties.Name") == "Página siguiente"


def test_analisis_local_no_pide_sesion(boton, tmp_path):
    w = Mock()
    w.ficha_actual = str(tmp_path / "bomba.pdf")
    Path(w.ficha_actual).touch()
    w.txtPaginas.Text = "3"
    w.cmbTipoEquipo.SelectedItem.Tag = "auto"
    boton.PYTHON_EXE = sys.executable
    boton.GeneradorFamiliasWindow.iniciar_lectura(w, None, None, True)
    w.sesion_ia.assert_not_called()
    w.ejecutar_analisis.assert_called_once_with(
        ["--local", w.ficha_actual, "3", "--arquetipo", "auto"], {})


def test_motor_aislado_de_python_heredado(boton, tmp_path, monkeypatch):
    import subprocess
    conflicto = tmp_path / "externo"
    conflicto.mkdir()
    (conflicto / "PIL.py").write_text("raise ModuleNotFoundError('PIL')")
    monkeypatch.setenv("PYTHONPATH", str(conflicto))
    monkeypatch.setenv("PYTHONHOME", str(conflicto))
    monkeypatch.setenv("PYTHONSAFEPATH", "1")
    env = boton.GeneradorFamiliasWindow.entorno(Mock(carpeta=str(tmp_path)))
    assert not {"PYTHONHOME", "PYTHONPATH", "PYTHONSAFEPATH"}.intersection(env.keys())
    assert env["PYTHONNOUSERSITE"] == "1"
    assert env["PYTHONIOENCODING"] == "utf-8"
    from PIL import Image
    ficha = tmp_path / "válvula técnica.pdf"
    Image.new("RGB", (40, 40)).save(ficha)
    subprocess.run([sys.executable, boton.SCRIPT_PREVIEW, ficha, "1"], check=True, env=env)
    assert (tmp_path / "preview_hoja.png").is_file()
    r = subprocess.run([sys.executable, boton.SCRIPT_EXTRAER, "--local", ficha, "1",
                        "--arquetipo", "bomba_periferica"], capture_output=True, env=env)
    assert r.returncode == 3 and b"NeedsInput" in r.stderr


def test_cambio_de_perfil_sugiere_modelo_y_solo_pide_lo_necesario(boton, monkeypatch):
    from proveedores import PERFILES, configurar
    monkeypatch.setattr(boton.os.path, "isfile", lambda p: False)
    w = Mock(perfiles=list(PERFILES.values()))
    for i, perfil in enumerate(w.perfiles):
        tipo = perfil["id"]
        w.cmbProveedor.SelectedIndex = i
        w.cmbProveedor.SelectedItem.Tag = tipo
        w.pwdClave.Clear.reset_mock()
        boton.GeneradorFamiliasWindow.cambiar_proveedor(w, None, None)
        w.pwdClave.Clear.assert_called_once()
        assert bool(w.txtModelo.Text) == (tipo != "compatible")
        assert w.txtUrl.Text == perfil["url"]
        assert w.txtUrl.Visibility == (boton.Visibility.Visible if tipo == "compatible"
                                       else boton.Visibility.Collapsed)
        assert w.pwdClave.Visibility == (boton.Visibility.Collapsed if tipo == "ollama"
                                         else boton.Visibility.Visible)
        if tipo == "compatible":
            w.txtModelo.Text = "vision"
            w.txtUrl.Text = "https://example.invalid/v1/chat/completions"
        w.pwdClave.Password = "" if tipo == "ollama" else "prueba"
        sesion = boton.GeneradorFamiliasWindow.sesion_ia(w)
        assert configurar({}, sesion, False)[1] == w.txtModelo.Text


def test_gemini_conserva_modelo_configurado_y_admite_edicion(boton, monkeypatch):
    from proveedores import PERFILES, configurar
    monkeypatch.setattr(boton.os.path, "isfile", lambda p: True)
    w = Mock(perfiles=[PERFILES["gemini"]])
    w.cmbProveedor.SelectedIndex = 0
    w.cmbProveedor.SelectedItem.Tag = "gemini"
    w.pwdClave.Password = "prueba"
    boton.GeneradorFamiliasWindow.cambiar_proveedor(w, None, None)
    for esperado in ("previo", "escrito"):
        if esperado == "escrito":
            w.txtModelo.Text = esperado
        sesion = boton.GeneradorFamiliasWindow.sesion_ia(w)
        assert configurar({"modelo": "previo"}, sesion, False)[1] == esperado


def test_reintento_descarta_el_indicador_de_error(boton, tmp_path):
    w = Mock(ficha_actual=str(tmp_path / "ficha.pdf"))
    Path(w.ficha_actual).touch()
    ventana = boton.GeneradorFamiliasWindow
    ventana.presentar_hoja(w, boton.vistas.ErrorVista("Falta Pillow"))
    assert w.txtPagInfo.Text == "—" and "Pillow" in w.txtSinPreview.Text
    ventana.mostrar_preview(w, 2)
    assert w.txtPagInfo.Text == "…" and w.imgPreview.Source is None
    ventana.presentar_hoja(w, (2, 3, "imagen"))
    assert w.txtPagInfo.Text == "2 / 3" and w.imgPreview.Source == "imagen"
