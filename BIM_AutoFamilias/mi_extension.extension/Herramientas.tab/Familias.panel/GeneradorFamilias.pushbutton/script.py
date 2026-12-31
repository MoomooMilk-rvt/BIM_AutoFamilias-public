# -*- coding: utf-8 -*-
import os
import tempfile
import math
import json
import subprocess
import codecs
from collections import OrderedDict

import clr
clr.AddReference("System")
clr.AddReference("System.Windows.Forms")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")

from System.Collections.ObjectModel import ObservableCollection
from System.ComponentModel import INotifyPropertyChanged, PropertyChangedEventArgs
from System.Windows import Visibility
from System.Windows.Forms import OpenFileDialog, FolderBrowserDialog, SaveFileDialog, DialogResult

from pyrevit import revit, forms, script
import autofamilias_variantes as af
import autofamilias_editor as editor
import autofamilias_vistas as vistas
from autofamilias_logica import (
    texto, funcionales, purgar_temporales, _es_param_longitud, _limpiar_params_unicos, _reescalar_geometria_tipo,
    generar_catalogo_tipos_txt, limpiar_parametros_tipos, validar_modelo_previo,
)

from Autodesk.Revit.DB import (
    XYZ, Line, Plane, SketchPlane, CurveArray, CurveArrArray,
    Transaction, TransactionStatus, SaveAsOptions, Arc, Ellipse, IFamilyLoadOptions,
    Options, Solid, PlanarFace, ConnectorElement,
    BuiltInParameter, ViewDetailLevel
)
from Autodesk.Revit.DB.Plumbing import PipeSystemType
from Autodesk.Revit.DB import FlowDirectionType

# Rutas base del proyecto
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.abspath(os.environ.get("BIM_AUTOFAMILIAS_HOME") or
                           os.path.join(SCRIPT_DIR, "..", "..", "..", ".."))
PYTHON_EXE = os.path.join(BASE_DIR, "motor_py3", "venv", "Scripts", "python.exe")
PYTHON_LOCAL = os.path.join(os.path.dirname(BASE_DIR), ".venv", "Scripts", "python.exe")
if os.path.isfile(PYTHON_LOCAL):
    PYTHON_EXE = PYTHON_LOCAL
SCRIPT_CAD = os.path.join(BASE_DIR, "motor_py3", "generar_cad.py")
SCRIPT_EXTRAER = os.path.join(BASE_DIR, "motor_py3", "extraer_ficha.py")
SCRIPT_PREVIEW = os.path.join(BASE_DIR, "motor_py3", "render_preview.py")
MODELO_CONFIGURADO = "Configuración local"
SALIDA_DEFAULT = os.path.join(BASE_DIR, "salidas")

PREFS_PATH = os.path.join(SCRIPT_DIR, "prefs.json")

MM_TO_FT = 1.0 / 304.8


def mm_to_ft(val):
    return float(val) * MM_TO_FT


def cargar_prefs():
    if os.path.exists(PREFS_PATH):
        try:
            with codecs.open(PREFS_PATH, "r", "utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def guardar_prefs(data):
    try:
        with codecs.open(PREFS_PATH, "w", "utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


class OpcionesCarga(IFamilyLoadOptions):
    def OnFamilyFound(self, familyInUse, overwriteParameterValues):
        overwriteParameterValues.Value = True
        return True

    def OnSharedFamilyFound(self, sharedFamily, familyInUse, source, overwriteParameterValues):
        overwriteParameterValues.Value = True
        return True


class PiezaVM(INotifyPropertyChanged):
    def __init__(self, pieza):
        self._id = pieza.get("id", "pieza")
        self._tipo = pieza.get("tipo", "caja").lower()
        self._eje = pieza.get("eje", "Z").upper()
        orig = pieza.get("origen", [0, 0, 0])
        self._origen = "{}, {}, {}".format(orig[0], orig[1], orig[2])
        if self._tipo == "caja":
            dims = pieza.get("dimensiones", [100, 100, 100])
            self._medidas = "{}, {}, {}".format(dims[0], dims[1], dims[2])
        elif self._tipo == "tanque_revolucion":
            r = pieza.get("radio", 250)
            lr = pieza.get("largo_recto", 450)
            pc = pieza.get("prof_cabeza", 125)
            self._medidas = "{}, {}, {}".format(r, lr, pc)
        else:
            r = pieza.get("radio", 50)
            l = pieza.get("longitud", 100)
            self._medidas = "{}, {}".format(r, l)
        self._material = pieza.get("material", "")
        self._handlers = []

    def add_PropertyChanged(self, handler):
        self._handlers.append(handler)

    def remove_PropertyChanged(self, handler):
        if handler in self._handlers:
            self._handlers.remove(handler)

    def _notify(self, name):
        args = PropertyChangedEventArgs(name)
        for h in self._handlers:
            h(self, args)

    @property
    def Id(self): return self._id
    @Id.setter
    def Id(self, val): self._id = val; self._notify("Id")

    @property
    def Tipo(self): return self._tipo
    @Tipo.setter
    def Tipo(self, val): self._tipo = val; self._notify("Tipo")

    @property
    def Eje(self): return self._eje
    @Eje.setter
    def Eje(self, val): self._eje = val; self._notify("Eje")

    @property
    def Origen(self): return self._origen
    @Origen.setter
    def Origen(self, val): self._origen = val; self._notify("Origen")

    @property
    def Medidas(self): return self._medidas
    @Medidas.setter
    def Medidas(self, val): self._medidas = val; self._notify("Medidas")

    @property
    def Material(self): return self._material
    @Material.setter
    def Material(self, val): self._material = val; self._notify("Material")

    def to_dict(self):
        orig = [float(x.strip()) for x in self._origen.split(",")]
        meds = [float(x.strip()) for x in self._medidas.split(",")]
        if len(orig) != 3 or any(math.isnan(x) or math.isinf(x) for x in orig):
            raise ValueError("Revisa las tres coordenadas de " + self._id)
        if self._tipo not in ("cilindro", "caja", "tanque_revolucion"):
            raise ValueError("Tipo de pieza desconocido en " + self._id)
        if len(meds) != (2 if self._tipo == "cilindro" else 3) or any(
                x <= 0 or math.isnan(x) or math.isinf(x) for x in meds):
            raise ValueError("Revisa las medidas positivas de " + self._id)
        d = {
            "id": self._id.strip(),
            "tipo": self._tipo.strip().lower(),
            "origen": orig,
            "material": self._material.strip()
        }
        if d["tipo"] == "caja":
            d["dimensiones"] = meds[:3]
        elif d["tipo"] == "tanque_revolucion":
            d["eje"] = (self._eje or "X").strip().upper()
            d["radio"] = meds[0]
            d["largo_recto"] = meds[1]
            d["prof_cabeza"] = meds[2]
        else:
            d["eje"] = (self._eje or "Z").strip().upper()
            d["radio"] = meds[0]
            d["longitud"] = meds[1]
        return d


def crear_extrusion_caja(fam_doc, pieza):
    ox, oy, oz = [mm_to_ft(v) for v in pieza["origen"]]
    lx, ly, lz = [mm_to_ft(v) for v in pieza["dimensiones"]]
    hx, hy, hz = lx / 2.0, ly / 2.0, lz / 2.0

    p1 = XYZ(ox - hx, oy - hy, oz - hz)
    p2 = XYZ(ox + hx, oy - hy, oz - hz)
    p3 = XYZ(ox + hx, oy + hy, oz - hz)
    p4 = XYZ(ox - hx, oy + hy, oz - hz)

    perfil = CurveArray()
    perfil.Append(Line.CreateBound(p1, p2))
    perfil.Append(Line.CreateBound(p2, p3))
    perfil.Append(Line.CreateBound(p3, p4))
    perfil.Append(Line.CreateBound(p4, p1))

    arr_arr = CurveArrArray()
    arr_arr.Append(perfil)

    plano = Plane.CreateByNormalAndOrigin(XYZ.BasisZ, XYZ(ox, oy, oz - hz))
    sketch = SketchPlane.Create(fam_doc, plano)
    return fam_doc.FamilyCreate.NewExtrusion(True, arr_arr, sketch, lz)


def perfiles_cerrados(curvas):
    from System.Collections.Generic import List
    from Autodesk.Revit.DB import CurveLoop
    perfil = CurveLoop()
    for curva in curvas:
        perfil.Append(curva)
    perfiles = List[CurveLoop]()
    perfiles.Add(perfil)
    return perfiles


def crear_extrusion_cilindro(fam_doc, pieza, aislado=False):
    ox, oy, oz = [mm_to_ft(v) for v in pieza["origen"]]
    r = mm_to_ft(pieza["radio"])
    longitud = mm_to_ft(pieza["longitud"])
    eje = pieza.get("eje", "Z").upper()
    half_l = longitud / 2.0

    if eje == "X":
        normal, base, x_dir, y_dir = XYZ.BasisX, XYZ(ox - half_l, oy, oz), XYZ.BasisY, XYZ.BasisZ
    elif eje == "Y":
        normal, base, x_dir, y_dir = XYZ.BasisY, XYZ(ox, oy - half_l, oz), XYZ.BasisX, XYZ.BasisZ
    else:
        normal, base, x_dir, y_dir = XYZ.BasisZ, XYZ(ox, oy, oz - half_l), XYZ.BasisX, XYZ.BasisY

    arc1 = Arc.Create(base, r, 0.0, 3.141592653589793, x_dir, y_dir)
    arc2 = Arc.Create(base, r, 3.141592653589793, 6.283185307179586, x_dir, y_dir)

    perfil = CurveArray()
    perfil.Append(arc1)
    perfil.Append(arc2)
    if aislado:
        from Autodesk.Revit.DB import FreeFormElement, GeometryCreationUtilities
        solido = GeometryCreationUtilities.CreateExtrusionGeometry(perfiles_cerrados(perfil), normal, longitud)
        return FreeFormElement.Create(fam_doc, solido)

    arr_arr = CurveArrArray()
    arr_arr.Append(perfil)

    plano = Plane.CreateByNormalAndOrigin(normal, base)
    sketch = SketchPlane.Create(fam_doc, plano)
    return fam_doc.FamilyCreate.NewExtrusion(True, arr_arr, sketch, longitud)



def cargar_tipos_familia(doc, tipos):
    """Crea los tipos en la misma familia y regenera cada uno antes de guardar."""
    fm = doc.FamilyManager
    inicial = None
    previos = list(fm.Types)
    if len(previos) == 1 and previos[0].Name not in [t["nombre"] for t in tipos] and tipos:
        fm.CurrentType = previos[0]
        fm.RenameCurrentType(tipos[0]["nombre"])
    total = 0
    oferta = {k for t in tipos for k in (t.get("parametros") or {}) if k.startswith("AF_Oferta_")}
    for tipo in tipos:
        parametros = tipo.get("parametros") or {}
        escritos = inyectar_parametros_tipo(fm, tipo["nombre"], parametros)
        if escritos != len(parametros):
            raise ValueError("No se pudieron asignar todos los parámetros de " + tipo["nombre"])
        # NewType hereda los textos del tipo anterior, incluso si la fila carece de oferta.
        if oferta:
            for fp in fm.Parameters:
                nombre_campo = fp.Definition.Name
                if nombre_campo in oferta:
                    esperado = parametros.get(nombre_campo, "")
                    if not esperado:
                        fm.Set(fp, "")
                    if (fm.CurrentType.AsString(fp) or "") != esperado:
                        raise ValueError("Revisa el atributo " + nombre_campo + " de " + tipo["nombre"])
        total += escritos
        if inicial is None:
            inicial = fm.CurrentType
        doc.Regenerate()
    if inicial is not None:
        fm.CurrentType = inicial
        doc.Regenerate()
    return total


def referencias_tanque(doc, tipos):
    from Autodesk.Revit.DB import FilteredElementCollector, View, ViewType, ReferenceArray, SpecTypeId, GroupTypeId
    fm = doc.FamilyManager
    vista = next((v for v in FilteredElementCollector(doc).OfClass(View)
                  if not v.IsTemplate and v.ViewType == ViewType.Elevation
                  and abs(v.ViewDirection.Y) > 0.99), None)
    if vista is None:
        raise ValueError("El tanque requiere una vista de alzado frontal en la plantilla.")
    parametros = {p.Definition.Name: p for p in fm.Parameters}
    radio = fm.AddParameter("AF_Radio_mm", GroupTypeId.Geometry, SpecTypeId.Length, False)
    fm.SetFormula(radio, "Diametro_A_mm / 2")
    largo = mm_to_ft(tipos[0]["parametros"]["Longitud_B_mm"])
    refs = ReferenceArray()
    for signo, nombre in ((-1, "AF Extremo izquierdo"), (1, "AF Extremo derecho")):
        x = signo * largo / 2.0
        plano = doc.FamilyCreate.NewReferencePlane(XYZ(x, 0, -1), XYZ(x, 0, 2), XYZ.BasisY, vista)
        plano.Name = nombre
        refs.Append(plano.GetReference())
    doc.Regenerate()
    linea = Line.CreateBound(XYZ(-largo / 2, 0, -0.5), XYZ(largo / 2, 0, -0.5))
    cota = doc.FamilyCreate.NewLinearDimension(vista, linea, refs)
    cota.FamilyLabel = parametros["Longitud_B_mm"]
    doc.Regenerate()


def construir_geometria_en_familia(fam_doc, geometria, aislar_curvas=False):
    """Construye las piezas 3D en el documento de familia y devuelve {id: elemento}."""
    extrusiones = {}
    for pz in (geometria or []):
        pid = pz.get("id") or "pieza"
        ptipo = str(pz.get("tipo", "")).lower()
        elem = None
        if ptipo == "tanque_revolucion":
            elem = crear_revolucion_tanque(fam_doc, pz, aislar_curvas)
        elif ptipo == "caja":
            elem = crear_extrusion_caja(fam_doc, pz)
        elif ptipo == "cilindro":
            elem = crear_extrusion_cilindro(fam_doc, pz, aislar_curvas)
        if elem is not None:
            asignar_material_seguro(elem, fam_doc, pz.get("material"))
            extrusiones[pid] = elem
    return extrusiones


def generar_lote(app, rft_path, carpeta, nombre_base, tipos, geo_base, conectores):
    creados, fallidos, errores_cierre = [], [], []
    for indice, tipo in enumerate(tipos, 1):
        nombre = tipo.get("nombre") or "Tipo_{}".format(indice)
        doc_t = None
        try:
            nt = nombre.replace(" ", "_").replace("(", "").replace(")", "").replace("/", "-")
            params = _limpiar_params_unicos(tipo.get("parametros"))
            geometria = _reescalar_geometria_tipo(geo_base, nt, params)
            doc_t = app.NewFamilyDocument(rft_path)
            tr_t = Transaction(doc_t, "Generar " + nt)
            try:
                tr_t.Start()
                piezas = construir_geometria_en_familia(doc_t, geometria)
                crear_conectores_mep(doc_t, piezas, conectores)
                inyectar_parametros_tipo(doc_t.FamilyManager, nt, params)
                if tr_t.Commit() != TransactionStatus.Committed:
                    raise RuntimeError("Revit no confirmó la transacción.")
            finally:
                if tr_t.GetStatus() == TransactionStatus.Started:
                    tr_t.RollBack()
            ruta = os.path.join(carpeta, "{}_{}.rfa".format(nombre_base, nt))
            opciones = SaveAsOptions()
            opciones.OverwriteExistingFile = True
            doc_t.SaveAs(ruta, opciones)
            creados.append(ruta)
        except Exception as error:
            fallidos.append("{}: {}".format(nombre, error))
        finally:
            if doc_t is not None:
                try:
                    if not doc_t.Close(False):
                        errores_cierre.append(nombre)
                except Exception as error:
                    errores_cierre.append("{}: {}".format(nombre, error))
    return creados, fallidos, errores_cierre


def crear_revolucion_tanque(fam_doc, pieza, aislado=False):
    """Crea un tanque horizontal continuo con cabezas semielipsoidales mediante NewRevolution."""
    import math
    ox, oy, oz = [mm_to_ft(v) for v in pieza["origen"]]
    r = mm_to_ft(pieza["radio"])
    lr = mm_to_ft(pieza["largo_recto"])
    pc = mm_to_ft(pieza["prof_cabeza"])
    half_lr = lr / 2.0

    # Puntos del perfil superior en el plano XZ (eje de revolución = eje X)
    p_tip_der = XYZ(ox + half_lr + pc, oy, oz)
    p_top_der = XYZ(ox + half_lr, oy, oz + r)
    p_top_izq = XYZ(ox - half_lr, oy, oz + r)
    p_tip_izq = XYZ(ox - half_lr - pc, oy, oz)

    c_der = XYZ(ox + half_lr, oy, oz)
    c_izq = XYZ(ox - half_lr, oy, oz)

    elipse_der = Ellipse.CreateCurve(c_der, pc, r, XYZ.BasisX, XYZ.BasisZ, 0.0, math.pi / 2.0)
    linea_sup = Line.CreateBound(p_top_der, p_top_izq)
    elipse_izq = Ellipse.CreateCurve(c_izq, pc, r, XYZ.BasisX, XYZ.BasisZ, math.pi / 2.0, math.pi)
    linea_eje = Line.CreateBound(p_tip_izq, p_tip_der)

    perfil = CurveArray()
    perfil.Append(elipse_der)
    perfil.Append(linea_sup)
    perfil.Append(elipse_izq)
    perfil.Append(linea_eje)
    if aislado:
        from Autodesk.Revit.DB import Frame, FreeFormElement, GeometryCreationUtilities
        marco = Frame(XYZ(ox, oy, oz), XYZ.BasisZ, XYZ.BasisY.Negate(), XYZ.BasisX)
        solido = GeometryCreationUtilities.CreateRevolvedGeometry(
            marco, perfiles_cerrados(perfil), 0., 2. * math.pi)
        return FreeFormElement.Create(fam_doc, solido)

    arr_arr = CurveArrArray()
    arr_arr.Append(perfil)

    plano = Plane.CreateByNormalAndOrigin(XYZ.BasisY, XYZ(ox, oy, oz))
    sketch = SketchPlane.Create(fam_doc, plano)
    return fam_doc.FamilyCreate.NewRevolution(True, arr_arr, sketch, linea_eje, 0.0, 2.0 * math.pi)



def crear_conector_multidisciplina(fam_doc, con_data, cara_ref):
    """Crea conectores HVAC/Duct sobre una referencia de cara plana."""
    from Autodesk.Revit.DB import BuiltInParameter, ConnectorElement, ConnectorProfileType
    from Autodesk.Revit.DB.Mechanical import DuctSystemType

    disciplina = (con_data.get("disciplina") or "Piping").strip().lower()
    sistema_txt = (con_data.get("sistema") or "").strip().lower()

    if disciplina in ("hvac", "duct", "ducto", "mecanico", "mecánico"):
        if "return" in sistema_txt or "retorno" in sistema_txt:
            sys_duct = DuctSystemType.ReturnAir
        elif "exhaust" in sistema_txt or "extraccion" in sistema_txt or "extracción" in sistema_txt:
            sys_duct = DuctSystemType.ExhaustAir
        else:
            sys_duct = DuctSystemType.SupplyAir

        ancho_mm = con_data.get("ancho_mm")
        alto_mm = con_data.get("alto_mm")
        diam_mm = con_data.get("diametro_mm")
        perfil = ConnectorProfileType.Rectangular if ancho_mm and alto_mm else ConnectorProfileType.Round
        con = ConnectorElement.CreateDuctConnector(fam_doc, sys_duct, perfil, cara_ref)

        if ancho_mm and alto_mm:
            p_w = con.get_Parameter(BuiltInParameter.CONNECTOR_WIDTH)
            p_h = con.get_Parameter(BuiltInParameter.CONNECTOR_HEIGHT)
            if p_w and not p_w.IsReadOnly:
                p_w.Set(mm_to_ft(ancho_mm))
            if p_h and not p_h.IsReadOnly:
                p_h.Set(mm_to_ft(alto_mm))
        elif diam_mm:
            p_d = con.get_Parameter(BuiltInParameter.CONNECTOR_DIAMETER)
            if p_d and not p_d.IsReadOnly:
                p_d.Set(mm_to_ft(diam_mm))
        return con

    return None


def resolver_sistema_tuberia(nombre_sistema):
    mapa = {
        "FireProtectionWet": PipeSystemType.FireProtectWet,
        "FireProtectWet": PipeSystemType.FireProtectWet,
        "FireProtectionDry": PipeSystemType.FireProtectDry,
        "FireProtectDry": PipeSystemType.FireProtectDry,
        "FireProtectionPreaction": PipeSystemType.FireProtectPreaction,
        "FireProtectPreaction": PipeSystemType.FireProtectPreaction,
        "FireProtectionOther": PipeSystemType.FireProtectOther,
        "SupplyHydronic": PipeSystemType.SupplyHydronic,
        "ReturnHydronic": PipeSystemType.ReturnHydronic,
        "DomesticColdWater": PipeSystemType.DomesticColdWater,
        "DomesticHotWater": PipeSystemType.DomesticHotWater,
        "Sanitary": PipeSystemType.Sanitary,
        "OtherPipe": PipeSystemType.OtherPipe,
        "Global": PipeSystemType.Global
    }
    return mapa.get(nombre_sistema, PipeSystemType.FireProtectWet)


def buscar_cara_conector(extrusiones_dict, con_id, origen_xyz, dir_xyz):
    opt = Options()
    opt.ComputeReferences = True
    opt.IncludeNonVisibleObjects = False
    opt.DetailLevel = ViewDetailLevel.Fine

    dir_norm = dir_xyz.Normalize()

    # Priorizar la brida cuyo id coincida con el conector (ej. brida_succion / brida_descarga)
    candidatos_id = []
    if "suc" in con_id.lower() and "brida_succion" in extrusiones_dict:
        candidatos_id.append("brida_succion")
    elif "des" in con_id.lower() and "brida_descarga" in extrusiones_dict:
        candidatos_id.append("brida_descarga")

    orden_busqueda = candidatos_id + [k for k in extrusiones_dict.keys() if k not in candidatos_id]

    mejor_face = None
    mejor_dist = float("inf")

    for eid in orden_busqueda:
        ext = extrusiones_dict[eid]
        geom = ext.get_Geometry(opt)
        if not geom:
            continue
        for g_obj in geom:
            if not isinstance(g_obj, Solid) or g_obj.Volume <= 0:
                continue
            for face in g_obj.Faces:
                if not isinstance(face, PlanarFace):
                    continue
                if face.Reference is None:
                    continue
                normal = face.FaceNormal.Normalize()
                if normal.DotProduct(dir_norm) < 0.90:
                    continue
                dist = origen_xyz.DistanceTo(face.Origin)
                if dist < mejor_dist:
                    mejor_dist = dist
                    mejor_face = face
        # Si ya encontramos la cara alineada en la brida prioritaria, la usamos directo
        if eid in candidatos_id and mejor_face is not None:
            return mejor_face

    return mejor_face


def crear_conectores_mep(fam_doc, extrusiones_dict, conectores_json, asociar=False, soportes=None, puertos=None):
    creados = 0
    if not conectores_json:
        return creados

    fam_doc.Regenerate()

    for con in funcionales(conectores_json):
        con_id = con.get("id", "conector")
        orig = con.get("origen", [0, 0, 0])
        direc = con.get("direccion", [1, 0, 0])

        origen_xyz = XYZ(mm_to_ft(orig[0]), mm_to_ft(orig[1]), mm_to_ft(orig[2]))
        dir_xyz = XYZ(float(direc[0]), float(direc[1]), float(direc[2]))
        if dir_xyz.GetLength() == 0:
            continue

        candidatos = {con_id: soportes[con_id]} if soportes and con_id in soportes else extrusiones_dict
        cara = buscar_cara_conector(candidatos, con_id, origen_xyz, dir_xyz)
        if cara is None:
            continue

        if (con.get("disciplina") or "Piping").strip().lower() != "piping":
            ducto = crear_conector_multidisciplina(fam_doc, con, cara.Reference)
            if ducto is not None:
                if puertos is not None:
                    puertos[con_id] = ducto
                creados += 1
            continue

        diam_mm = float(con.get("diametro_mm") or 0)
        if diam_mm <= 0:
            continue
        pipe_sys = resolver_sistema_tuberia(con.get("sistema", "FireProtectionWet"))
        conn_elem = ConnectorElement.CreatePipeConnector(fam_doc, pipe_sys, cara.Reference)
        if conn_elem is None:
            continue

        if puertos is not None:
            puertos[con_id] = conn_elem

        fam_doc.Regenerate()
        af.vincular_diametro(fam_doc.FamilyManager, conn_elem, con_id, diam_mm, asociar)

        # Asignar dirección de flujo (In = succión, Out = descarga)
        try:
            p_flow = conn_elem.get_Parameter(BuiltInParameter.RBS_PIPE_FLOW_DIRECTION_PARAM)
            if p_flow and not p_flow.IsReadOnly:
                if "suc" in con_id.lower():
                    p_flow.Set(int(FlowDirectionType.In))
                elif "des" in con_id.lower():
                    p_flow.Set(int(FlowDirectionType.Out))
        except Exception:
            pass

        # Descripción opcional
        try:
            p_desc = conn_elem.get_Parameter(BuiltInParameter.RBS_CONNECTOR_DESCRIPTION)
            if p_desc and not p_desc.IsReadOnly:
                p_desc.Set(con_id.upper())
        except Exception:
            pass

        creados += 1

    return creados



def inyectar_parametros_tipo(fm, nombre_tipo, params_dict):
    from Autodesk.Revit.DB import GroupTypeId, SpecTypeId

    tipo_obj = None
    for t in fm.Types:
        if t.Name == nombre_tipo:
            tipo_obj = t
            break
    if tipo_obj is None:
        tipo_obj = fm.NewType(nombre_tipo)
    fm.CurrentType = tipo_obj

    if not params_dict:
        return 0

    existentes = {}
    for p in fm.Parameters:
        try:
            existentes[p.Definition.Name] = p
        except Exception:
            pass

    agregados = 0
    for k, v in params_dict.items():
        if v is None:
            continue
        texto_val = texto(v).strip()
        if texto_val == "":
            continue

        nombre_param = texto(k).strip()
        es_numero = isinstance(v, (int, float)) and not isinstance(v, bool)

        fp = existentes.get(nombre_param)
        if fp is None:
            try:
                es_long = es_numero and _es_param_longitud(nombre_param)
                if es_long:
                    spec = SpecTypeId.Length
                    grp = GroupTypeId.Geometry
                elif es_numero:
                    spec = SpecTypeId.Number
                    grp = GroupTypeId.Data
                else:
                    spec = SpecTypeId.String.Text
                    grp = GroupTypeId.Data
                fp = fm.AddParameter(nombre_param, grp, spec, False)
                existentes[nombre_param] = fp
            except Exception:
                try:
                    fp = fm.AddParameter(nombre_param, GroupTypeId.Data, SpecTypeId.String.Text, False)
                    existentes[nombre_param] = fp
                    es_numero = False
                except Exception:
                    continue

        if fp.IsReadOnly:
            continue

        try:
            if es_numero and _es_param_longitud(nombre_param):
                fm.Set(fp, mm_to_ft(float(v)))
            else:
                fm.Set(fp, float(v) if es_numero else texto_val)
            agregados += 1
        except Exception:
            try:
                fm.Set(fp, texto_val)
                agregados += 1
            except Exception:
                pass
    return agregados





PALETA_MATERIALES_RGB = {
    "acero": (150, 155, 160),
    "acero estructural": (105, 115, 125),
    "acero inoxidable": (195, 200, 205),
    "acero galvanizado": (175, 182, 188),
    "hierro fundido": (75, 80, 86),
    "bronce": (196, 152, 58),
    "cobre": (184, 115, 76),
    "rojo pci": (190, 35, 35),
}


def obtener_o_crear_material_auto(fam_doc, nombre_mat):
    """Devuelve el ElementId del material por nombre o lo crea con color RGB válido."""
    from Autodesk.Revit.DB import FilteredElementCollector, Material, Color
    nombre = (nombre_mat or "Acero").strip()
    if not nombre:
        nombre = "Acero"
    nombre_revit = "BIM_" + nombre.replace(" ", "_")

    declarado = editor.rgb_material(nombre)
    for m in FilteredElementCollector(fam_doc).OfClass(Material):
        if m.Name == nombre_revit or m.Name == nombre:
            if declarado and (m.Color.Red, m.Color.Green, m.Color.Blue) != declarado:
                raise ValueError("Ya existe un material con otro color para " + nombre)
            return m.Id

    mat_id = Material.Create(fam_doc, nombre_revit)
    mat = fam_doc.GetElement(mat_id)
    rgb = declarado or PALETA_MATERIALES_RGB.get(nombre.lower(), (150, 155, 160))
    mat.Color = Color(int(rgb[0]), int(rgb[1]), int(rgb[2]))
    return mat_id


def asignar_material_seguro(ext, fam_doc, nombre_mat):
    """Asigna material a una extrusión/revolución sin fallar si el parámetro es solo lectura."""
    from Autodesk.Revit.DB import BuiltInParameter, ElementId
    try:
        mat_id = obtener_o_crear_material_auto(fam_doc, nombre_mat)
        p = ext.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM)
        if mat_id is not None and mat_id != ElementId.InvalidElementId and p and not p.IsReadOnly:
            if p.Set(mat_id):
                return
        if editor.rgb_material(nombre_mat):
            raise ValueError("No se pudo asignar el color de la ficha.")
    except Exception:
        if editor.rgb_material(nombre_mat):
            raise


def resolver_plantilla_rft_inteligente(app, categoria):
    """Busca una plantilla en la versión activa de Revit."""

    cat_l = (categoria or "Mechanical Equipment").lower()
    raiz = app.FamilyTemplatePath
    rutas_base = [raiz]
    if raiz:
        hermana = os.path.join(os.path.dirname(os.path.normpath(raiz)), "English")
        if os.path.isdir(hermana) and os.path.normcase(hermana) != os.path.normcase(os.path.normpath(raiz)):
            rutas_base.append(hermana)
    encontradas = []
    for base in rutas_base:
        if not base or not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for f in files:
                if f.lower().endswith(".rft") and not any(
                        marca in f.lower() for marca in ("adaptativ", "adaptive", "based", "basado", "basada")):
                    encontradas.append(os.path.join(root, f))

    if "electrical equipment" in cat_l:
        prioridades = [("electrical equipment", "equipo eléc", "equipos eléc")]
    elif "pipe accessor" in cat_l or "accesorio" in cat_l:
        prioridades = [("pipe accessor", "accesorios de tuber"), ("generic model", "modelo gen"), ("mechanical equipment", "equipo mec", "equipos mec")]
    else:
        prioridades = [("mechanical equipment", "equipo mec", "equipos mec"), ("generic model", "modelo gen")]

    def prioridad(ruta):
        nombre = os.path.basename(ruta).lower()
        return ("metric" not in nombre and "métric" not in nombre, len(nombre), ruta)
    encontradas.sort(key=prioridad)
    for claves in prioridades:
        for ruta in encontradas:
            nombre = os.path.basename(ruta).lower()
            if any(k in nombre for k in claves):
                return ruta


    return None


def buscar_plantilla_rft_por_defecto():
    app = __revit__.Application
    rutas_prueba = [
        app.FamilyTemplatePath,
        r"C:\ProgramData\Autodesk\RVT {}\Family Templates\Spanish_INTL".format(app.VersionNumber),
        r"C:\ProgramData\Autodesk\RVT {}\Family Templates\English".format(app.VersionNumber),
    ]
    nombres = [
        "Metric Mechanical Equipment.rft",
        "Equipos mecánicos métricos.rft",
        "Metric Generic Model.rft",
        "Modelo genérico métrico.rft"
    ]
    for carpeta in rutas_prueba:
        if carpeta and os.path.isdir(carpeta):
            for n in nombres:
                cand = os.path.join(carpeta, n)
                if os.path.exists(cand):
                    return cand
    return ""


class GeneradorFamiliasWindow(forms.WPFWindow):
    def __init__(self, xaml_file):
        forms.WPFWindow.__init__(self, xaml_file)
        from System.Windows.Controls import ComboBoxItem
        from System.Windows.Media.Imaging import BitmapImage
        from System import Uri
        logo = os.path.join(SCRIPT_DIR, "icon.png")
        if os.path.isfile(logo):
            self.marca.Source = BitmapImage(Uri(logo))
        raiz = os.path.join(BASE_DIR, "motor_py3", "equipos")
        for clave in sorted(os.listdir(raiz)):
            ruta = os.path.join(raiz, clave, "equipo.json")
            if os.path.isfile(ruta):
                with codecs.open(ruta, "r", "utf-8-sig") as ficha:
                    item = ComboBoxItem()
                    item.Content, item.Tag = json.load(ficha)["nombre"], clave
                    self.cmbTipoEquipo.Items.Add(item)
        self.indice = -1
        self.cmbVariante.SelectionChanged += self.cambiar_variante
        self.btnAplicar.Click += self.aplicar_cambios
        self.btnAvisos.Click += self.ver_avisos
        self.raizVentana.SizeChanged += self.ajustar_espacio
        self.ajustes.Expanded += self.ajustar_espacio
        self.ajustes.Collapsed += self.ajustar_espacio
        self.visor.SizeChanged += self.orbitar
        self.btnVista.Click += self.on_regenerar_cad
        self.btnIfc.Click += self.on_regenerar_cad
        self.giro.ValueChanged += self.orbitar
        self.zoom.ValueChanged += self.orbitar
        self.dgCotas.SelectionChanged += self.evidencia
        self.dgOferta.SelectionChanged += self.evidencia
        for grid in (self.dgCotas, self.dgPiezas, self.dgTipos, self.dgConectores):
            grid.BeginningEdit += self.invalidar_vista
        self.json_data = {}
        self.ficha_actual = ""
        self.vistas = vistas.Vistas(self.lanzar_hoja, self.presentar_hoja)
        self.pagina_actual = 1
        self.total_paginas = 0

        prefs = cargar_prefs()
        self.carpeta = tempfile.mkdtemp(prefix="AutoFamilias-")
        self._activo = False
        self.txtJson.Text = ""
        with codecs.open(os.path.join(BASE_DIR, "motor_py3", "perfiles.json"), "r", "utf-8-sig") as archivo:
            self.perfiles = json.load(archivo)
        for perfil in self.perfiles:
            item = ComboBoxItem()
            item.Content, item.Tag = perfil["nombre"], perfil["id"]
            self.cmbProveedor.Items.Add(item)
        self.cmbProveedor.SelectionChanged += self.cambiar_proveedor
        self.btnComprobar.Click += self.comprobar_ajustes
        self.cmbProveedor.SelectedIndex = 0
        self.txtUrl.TextChanged += self.borrar_clave
        self.txtModelo.TextChanged += self.editar_configuracion
        self.pwdClave.PasswordChanged += self.editar_configuracion
        self.Closing += self.al_cerrar
        self.txtRft.Text = prefs.get("rft_path", buscar_plantilla_rft_por_defecto())
        self.txtSalida.Text = prefs.get("salida_dir", SALIDA_DEFAULT)

        self.btnElegirFicha.Click += self.on_elegir_ficha
        self.btnVerPagina.Click += self.on_ver_pagina
        self.btnPagAnt.Click += self.on_pag_ant
        self.btnPagSig.Click += self.on_pag_sig
        self.btnLeerFicha.Click += self.on_leer_ficha
        self.btnAnalisisIA.Click += self.on_analisis_ia
        self.btnBuscarJson.Click += self.on_buscar_json
        self.btnBuscarRft.Click += self.on_buscar_rft
        self.btnBuscarSalida.Click += self.on_buscar_salida
        self.btnRecargarJson.Click += self.on_recargar_json
        self.btnRegenerarCad.Click += self.on_regenerar_cad
        self.btnCancelar.Click += self.on_cancelar
        self.btnGenerar.Click += self.on_generar

        self.limpiar_datos()

    def ajustar_espacio(self, sender, e):
        compacto = self.raizVentana.ActualHeight < 665 and self.ajustes.IsExpanded
        estado = Visibility.Collapsed if compacto else Visibility.Visible
        self.salidaFamilia.Visibility = estado
        self.ayudaPiezas.Visibility = estado

    def ver_avisos(self, sender, e):
        forms.alert(u"\n".join(self.avisos), title="Avisos de la familia", exitscript=False)

    def cambiar_proveedor(self, sender, e):
        perfil = self.perfiles[self.cmbProveedor.SelectedIndex]
        self.txtProveedor.Text = perfil["nombre"]
        self.editar_configuracion(sender, e)
        self.txtAyudaProveedor.Text = perfil["ayuda"]
        if perfil["id"] != "gemini":
            self.chkBuscarWeb.IsChecked = False
        self.pwdClave.Clear()
        self.txtUrl.Text = perfil["url"]
        self.txtUrl.Visibility = self.lblUrl.Visibility = (
            Visibility.Visible if perfil["id"] == "compatible" else Visibility.Collapsed)
        self.pwdClave.Visibility = self.lblClave.Visibility = (
            Visibility.Collapsed if perfil["id"] == "ollama" else Visibility.Visible)
        self.txtModelo.Width = 160 if perfil["id"] == "compatible" else 224
        configurado = perfil["id"] == "gemini" and os.path.isfile(
            os.path.join(BASE_DIR, "motor_py3", "config.json"))
        self.txtModelo.Text = MODELO_CONFIGURADO if configurado else perfil["modelo"]
        self.actualizar_acciones()

    def sesion_ia(self):
        proveedor = self.cmbProveedor.SelectedItem.Tag
        modelo = self.txtModelo.Text.strip()
        if proveedor == "gemini" and modelo == MODELO_CONFIGURADO:
            modelo = ""
        return {"proveedor": proveedor, "url": self.txtUrl.Text.strip(),
                "modelo": modelo, "clave": self.pwdClave.Password}

    def comprobar_ajustes(self, sender, e):
        if self._activo:
            return
        if not os.path.isfile(PYTHON_EXE):
            self.txtEstado.Text = "Ejecuta Preparar-AutoFamilias.ps1 para instalar el motor."
            return
        self.ejecutar_analisis(["--comprobar"], self.sesion_ia())

    def fin_comprobacion(self, codigo, detalle):
        self.restaurar_controles()
        self.txtEstado.Text = detalle.strip() or "No se pudo comprobar la configuración."
        if codigo:
            self.ajustes.IsExpanded = True
            self.txtModelo.Focus()

    def actualizar_acciones(self):
        disponible = not self._activo
        modelo = disponible and self.indice >= 0
        for boton in (self.btnGenerar, self.btnRegenerarCad, self.btnVista, self.btnAplicar,
                      self.btnIfc, self.cmbVariante, self.revision):
            boton.IsEnabled = modelo
        self.txtUrl.IsEnabled = disponible and self.cmbProveedor.SelectedItem.Tag == "compatible"
        self.pwdClave.IsEnabled = disponible and self.cmbProveedor.SelectedItem.Tag != "ollama"
        self.btnComprobar.IsEnabled = disponible
        self.chkBuscarWeb.IsEnabled = disponible and self.cmbProveedor.SelectedItem.Tag == "gemini"
        self.btnPagAnt.IsEnabled = disponible and self.pagina_actual > 1
        self.btnPagSig.IsEnabled = disponible and self.pagina_actual < self.total_paginas
        self.btnCancelar.IsEnabled = disponible
        self.progreso.IsIndeterminate = self._activo
        self.progreso.Visibility = Visibility.Collapsed if disponible else Visibility.Visible

    def editar_configuracion(self, sender, e):
        if not self._activo:
            self.txtEstado.Text = "Configuración de {} sin comprobar.".format(self.txtProveedor.Text)

    def borrar_clave(self, sender, e):
        self.pwdClave.Clear()
        self.editar_configuracion(sender, e)

    def al_cerrar(self, sender, e):
        if self._activo:
            e.Cancel = True
            self.txtEstado.Text = "Espera a que finalice el análisis para cerrar."
            return
        self.pwdClave.Clear()
        self.vistas.limpiar()
        self._vista3d = None
        try:
            purgar_temporales(self.carpeta)
        except OSError:
            forms.alert("Quedaron archivos temporales en " + self.carpeta)

    def entorno(self):
        # Las rutas del intérprete de Revit pueden ocultar las bibliotecas de .venv.
        entorno = dict((k, v) for k, v in os.environ.items() if not k.upper().startswith("PYTHON"))
        entorno.update(BIM_AUTOFAMILIAS_RUN=self.carpeta, PYTHONIOENCODING="utf-8",
                       PYTHONUTF8="1", PYTHONNOUSERSITE="1")
        return entorno

    def nueva_corrida(self):
        self.vistas.limpiar()
        self.txtSinPreview.Text = "Abre una ficha para consultar sus páginas."
        self.limpiar_datos()
        self.txtJson.Text = ""
        self.imgPreview.Source = None
        self.txtSinPreview.Visibility = Visibility.Visible
        self.txtPagInfo.Text = "0 / 0"
        self.pagina_actual, self.total_paginas = 1, 0
        self.ampliarHoja.IsChecked = False
        self.actualizar_acciones()
        purgar_temporales(self.carpeta)
        self.carpeta = tempfile.mkdtemp(prefix="AutoFamilias-")

    def limpiar_datos(self):
        self._vista3d = None
        self.indice = -1
        self.vinculada = False
        self.variantes = []
        self.cmbVariante.Items.Clear()
        self.txtCotas.Text = ""
        self.txtOferta.Text = ""
        self.escena.Content = None
        self.tabHoja.IsSelected = True
        for grid in (self.dgPiezas, self.dgTipos, self.dgConectores, self.dgCotas, self.dgOferta):
            grid.ItemsSource = None
        self.json_data = {}
        self.txtNombre.Text = ""
        self.avisos = []
        self.btnAvisos.Visibility = Visibility.Collapsed
        self.txtResumen.Text = "Sin modelo cargado"
        self.txtEstado.Text = "Abre la ficha y pulsa Analizar ficha para trabajar sin conexión ni clave."
        self.actualizar_acciones()

    def _primer_numero_pagina(self, texto):
        texto = (texto or "").strip()
        if not texto:
            return 1
        parte = texto.split(",")[0].split("-")[0].strip()
        return int(parte) if parte.isdigit() else 1

    def mostrar_preview(self, num_pagina, evidencia=""):
        if not self.ficha_actual:
            return
        self.tabHoja.IsSelected = True
        self.imgPreview.Source = None
        self.txtSinPreview.Visibility = Visibility.Visible
        self.txtPagInfo.Text = "…"
        self.txtSinPreview.Text = "Cargando la hoja {}…".format(num_pagina)
        try:
            archivo = os.stat(self.ficha_actual)
            self.pagina_actual = num_pagina
            self.vistas.pedir(self.ficha_actual, num_pagina, evidencia,
                              (archivo.st_mtime, archivo.st_size))
        except OSError:
            self.vistas.limpiar()
            self.presentar_hoja(None)

    def lanzar_hoja(self, solicitud, terminar):
        if not os.path.isfile(PYTHON_EXE) or not os.path.isfile(SCRIPT_PREVIEW):
            terminar(vistas.ErrorVista(vistas.ERROR_MOTOR))
            return
        entorno = self.entorno()
        vistas.iniciar(self.Dispatcher, lambda: vistas.renderizar(
            PYTHON_EXE, SCRIPT_PREVIEW, solicitud, entorno), terminar)

    def presentar_hoja(self, resultado):
        if resultado is None or isinstance(resultado, vistas.ErrorVista):
            self.txtSinPreview.Text = (resultado.mensaje if resultado is not None else
                                       "No se pudo mostrar la hoja. Comprueba que el archivo siga disponible.")
            self.txtPagInfo.Text = "—"
            self.total_paginas = 0
            self.pagina_actual = 1
            self.actualizar_acciones()
            return
        self.pagina_actual, self.total_paginas, imagen = resultado
        self.txtPagInfo.Text = "{} / {}".format(self.pagina_actual, self.total_paginas)
        self.imgPreview.Source = imagen
        self.scrollHoja.ScrollToHome()
        self.actualizar_acciones()
        self.txtSinPreview.Visibility = Visibility.Collapsed

    def on_elegir_ficha(self, sender, e):
        dlg = OpenFileDialog()
        dlg.Title = "Selecciona la ficha técnica (PDF o imagen)"
        dlg.Filter = "Fichas técnicas (*.pdf;*.png;*.jpg;*.jpeg;*.webp)|*.pdf;*.png;*.jpg;*.jpeg;*.webp"
        if dlg.ShowDialog() != DialogResult.OK:
            return
        self.nueva_corrida()
        self.txtPaginas.Text = ""
        self.ficha_actual = dlg.FileName
        self.txtEstado.Text = "Revisa las páginas y el equipo antes de analizar."
        self.txtArchivoFicha.Text = os.path.basename(self.ficha_actual)
        pag = self._primer_numero_pagina(self.txtPaginas.Text)
        self.mostrar_preview(pag)

    def on_ver_pagina(self, sender, e):
        if not self.ficha_actual:
            self.on_elegir_ficha(sender, e)
            return
        self.mostrar_preview(self._primer_numero_pagina(self.txtPaginas.Text))

    def on_pag_ant(self, sender, e):
        if self.ficha_actual and self.pagina_actual > 1:
            self.mostrar_preview(self.pagina_actual - 1)

    def on_pag_sig(self, sender, e):
        if self.ficha_actual and self.pagina_actual < self.total_paginas:
            self.mostrar_preview(self.pagina_actual + 1)

    def on_leer_ficha(self, sender, e):
        self.iniciar_lectura(sender, e, True)

    def on_analisis_ia(self, sender, e):
        self.iniciar_lectura(sender, e, False)

    def iniciar_lectura(self, sender, e, local):
        if not os.path.exists(PYTHON_EXE) or not os.path.exists(SCRIPT_EXTRAER):
            forms.alert("Falta el motor. Cierra Revit y ejecuta Preparar-AutoFamilias.ps1 en la raíz de AutoFamilias.", exitscript=False)
            return

        if not self.ficha_actual or not os.path.exists(self.ficha_actual):
            self.on_elegir_ficha(sender, e)
            if not self.ficha_actual:
                return

        if local:
            self.nueva_corrida()
            paginas = self.txtPaginas.Text.strip()
            self.mostrar_preview(self._primer_numero_pagina(paginas))
            self.ejecutar_analisis(["--local", self.ficha_actual, paginas, "--arquetipo",
                                    str(self.cmbTipoEquipo.SelectedItem.Tag)], {})
            return
        sesion = self.sesion_ia()
        perfil = sesion["proveedor"]
        if perfil != "gemini" and not sesion["modelo"]:
            self.ajustes.IsExpanded = True
            self.txtEstado.Text = "Indica el modelo de visión en Ajustes."
            self.txtModelo.Focus()
            return
        if perfil not in ("gemini", "ollama") and not sesion["clave"]:
            self.ajustes.IsExpanded = True
            self.txtEstado.Text = "Pega la clave de API de {} en Ajustes.".format(self.txtProveedor.Text)
            self.pwdClave.Focus()
            return
        destino = sesion["url"] or "Gemini"
        if perfil == "compatible":
            import re
            if not re.match(r"^https://[a-zA-Z0-9.-]+(?::[0-9]+)?/[^?#@\\\s]+$", destino):
                self.ajustes.IsExpanded = True
                self.txtEstado.Text = "Indica una URL HTTPS con ruta, sin credenciales ni consultas."
                self.txtUrl.Focus()
                return
            destino = destino.split("/", 3)[2]
        aviso = "La consulta puede tener costo."
        if perfil == "ollama":
            aviso = "Verifica que el modelo esté instalado localmente."
        elif perfil == "openrouter":
            aviso += " OpenRouter puede transmitir la ficha a otros proveedores."
        if not forms.alert("Se enviarán las páginas seleccionadas a {}. Modelo elegido · {}. {} ¿Continuar?".format(
                destino, sesion["modelo"] or MODELO_CONFIGURADO, aviso), yes=True, no=True):
            return
        self.nueva_corrida()
        paginas = self.txtPaginas.Text.strip()
        self.mostrar_preview(self._primer_numero_pagina(paginas))
        args = ["--ia", self.ficha_actual, paginas, "--arquetipo", str(self.cmbTipoEquipo.SelectedItem.Tag)]
        if self.chkBuscarWeb.IsChecked:
            args.append("--web")
        self.ejecutar_analisis(args, sesion)

    def ejecutar_analisis(self, argumentos, sesion, cad=None):
        from System import Action
        from System.Threading import Thread, ThreadStart

        self._activo = True
        comprobando = "--comprobar" in argumentos
        if not comprobando:
            self.ajustes.IsExpanded = False
        self.actualizar_acciones()
        for control in self.controles_analisis():
            control.IsEnabled = False
        self.txtEstado.Text = "Comprobando la ficha y preparando la familia…"
        comando = [PYTHON_EXE, SCRIPT_EXTRAER, "--sesion"] + argumentos
        if "--completar" not in argumentos:
            self._lectura_local = "--local" in argumentos
        if self._lectura_local:
            self.txtEstado.Text = "Leyendo medidas en este equipo…"
        fin = self.fin_analisis
        if comprobando:
            fin = self.fin_comprobacion
            self.txtEstado.Text = "Comprobando los campos sin enviar la ficha…"
        if cad:
            comando = [PYTHON_EXE, SCRIPT_CAD, "--edicion"] + argumentos
            fin = lambda codigo, detalle: self.fin_cad(cad, codigo, detalle)
            self.txtEstado.Text = "Construyendo los sólidos del tipo seleccionado…"
        entorno = self.entorno()
        entrada = json.dumps(sesion, ensure_ascii=False).encode("utf-8")
        dispatcher = self.Dispatcher

        def trabajo():
            codigo, detalle = 1, "No se pudo iniciar el motor local."
            try:
                proceso = subprocess.Popen(comando,
                                           stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, env=entorno, creationflags=0x08000000)
                out, err = proceso.communicate(entrada)
                codigo = proceso.returncode
                if cad:
                    detalle = "Revisa el modelo y las dependencias CAD."
                elif codigo == 0:
                    detalle = "Configuración local completa. No se probó la conexión ni la validez de la clave."
                else:
                    lineas = (err or b"").decode("utf-8", "replace").strip().splitlines()
                    detalle = lineas[-1][:260] if lineas else "No se pudo completar el análisis."
                    if (len(lineas) != 1 or detalle.startswith("No Python at") or
                            (sesion.get("clave") and sesion["clave"] in detalle)):
                        detalle = "No se pudo ejecutar el motor. Cierra Revit y ejecuta Preparar-AutoFamilias.ps1."
            except Exception:
                codigo = 1
            finally:
                dispatcher.BeginInvoke(Action(lambda: fin(codigo, detalle)))
        try:
            hilo = Thread(ThreadStart(trabajo))
            hilo.IsBackground = True
            hilo.Start()
        except Exception:
            fin(1, "No se pudo iniciar el proceso en segundo plano.")

    def controles_analisis(self):
        return (self.btnLeerFicha, self.btnAnalisisIA, self.btnElegirFicha, self.btnBuscarJson, self.btnRecargarJson,
                self.btnGenerar, self.btnRegenerarCad, self.cmbTipoEquipo, self.txtPaginas,
                self.cmbProveedor, self.pwdClave, self.txtModelo, self.chkBuscarWeb, self.txtJson,
                self.btnVerPagina, self.btnPagAnt, self.btnPagSig, self.btnVista, self.btnIfc,
                self.cmbVariante, self.revision, self.btnAplicar)

    def restaurar_controles(self):
        self._activo = False
        for control in self.controles_analisis():
            control.IsEnabled = True
        self.actualizar_acciones()

    def fin_analisis(self, codigo, detalle):
        self.restaurar_controles()
        ruta = os.path.join(self.carpeta, "ultimo_modelo.json")
        if codigo == 3:
            with codecs.open(os.path.join(self.carpeta, "pendientes.json"), "r", "utf-8") as archivo:
                faltan = json.load(archivo)
            manual = {}
            for nombre, campo in faltan.items():
                while True:
                    valor = forms.ask_for_string(prompt="Completa {} en {}.".format(nombre, campo["unidad"]),
                                                 title="Medida pendiente")
                    if valor is None:
                        self.txtEstado.Text = "No se generó la familia. Faltan medidas."
                        return
                    try:
                        numero = float(valor.replace(",", "."))
                        if numero > 0 and not math.isinf(numero):
                            manual[nombre] = numero
                            break
                    except ValueError:
                        pass
                    forms.alert("Escribe una medida positiva.")
            self.ejecutar_analisis(["--completar"], {"manual": manual})
        elif codigo == 0 and os.path.isfile(ruta):
            self.txtJson.Text = ruta
            self.cargar_json(ruta)
            self.vinculada = True
            if getattr(self, "_lectura_local", False) and self.variantes:
                cantidad = "1 tipo" if len(self.variantes) == 1 else "{} tipos".format(len(self.variantes))
                self.txtEstado.Text = "Lectura local · {}. Revisa medidas y supuestos.".format(cantidad)
        else:
            self.ajustes.IsExpanded = not getattr(self, "_lectura_local", False)
            self.txtEstado.Text = detalle or "No se pudo procesar la ficha."
            forms.alert(detalle or self.txtEstado.Text, exitscript=False)

    def on_buscar_json(self, sender, e):
        dlg = OpenFileDialog()
        dlg.Filter = "JSON (*.json)|*.json"
        if dlg.ShowDialog() == DialogResult.OK:
            self.nueva_corrida()
            self.ficha_actual = ""
            self.txtArchivoFicha.Text = os.path.basename(dlg.FileName)
            self.txtJson.Text = dlg.FileName
            self.cargar_json(dlg.FileName)

    def on_buscar_rft(self, sender, e):
        dlg = OpenFileDialog()
        dlg.Filter = "Plantilla de Familia (*.rft)|*.rft"
        if dlg.ShowDialog() == DialogResult.OK:
            self.txtRft.Text = dlg.FileName

    def on_buscar_salida(self, sender, e):
        dlg = FolderBrowserDialog()
        if dlg.ShowDialog() == DialogResult.OK:
            self.txtSalida.Text = dlg.SelectedPath

    def on_recargar_json(self, sender, e):
        ruta = self.txtJson.Text.strip()
        if not os.path.isfile(ruta):
            self.txtEstado.Text = "Selecciona un archivo JSON existente."
            self.txtJson.Focus()
            return
        if os.path.normcase(os.path.abspath(ruta)) != os.path.normcase(os.path.join(self.carpeta, "ultimo_modelo.json")):
            self.nueva_corrida()
            self.ficha_actual = ""
            self.txtJson.Text = ruta
            self.txtArchivoFicha.Text = os.path.basename(ruta)
        self.cargar_json(ruta)
        self.vinculada = bool(self.ficha_actual and self.variantes)

    def obtener_variantes(self, ruta):
        spec = self.json_data.get("family_spec") or {}
        variantes = (spec.get("extras") or {}).get("variantes")
        tipos = self.json_data.get("tipos") or [{"nombre": "Base", "parametros": {}}]
        self.json_data["tipos"] = tipos
        if not variantes and len(tipos) > 1:
            herramienta = os.path.join(BASE_DIR, "motor_py3", "variantes_cli.py")
            proceso = subprocess.Popen([PYTHON_EXE, herramienta, ruta, "--catalogo"], stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, env=self.entorno(), creationflags=0x08000000)
            _, err = proceso.communicate()
            if proceso.returncode:
                raise ValueError("No se pudo reconstruir el catálogo. Revisa las medidas de cada tipo.")
            with codecs.open(os.path.join(self.carpeta, "variantes.json"), "r", "utf-8") as archivo:
                resultado = json.load(archivo)
            variantes = resultado["variantes"]
            tipos = limpiar_parametros_tipos(resultado["tipos"])
            self.json_data["tipos"] = tipos
        if not variantes:
            variantes = [dict(nombre=tipos[0]["nombre"], geometria=self.json_data["geometria"],
                              conectores=self.json_data["conectores"], cotas={})]
        if [v["nombre"] for v in variantes] != [t["nombre"] for t in tipos]:
            raise ValueError("Revisa la correspondencia entre las variantes y los tipos.")
        for variante in variantes:
            variante["conectores"] = funcionales(variante.get("conectores"))
        af.agrupar(variantes)
        self.variantes = variantes
        self.json_data.update(geometria=variantes[0]["geometria"], conectores=variantes[0]["conectores"])

    def cargar_json(self, ruta):
        self.limpiar_datos()
        if not os.path.isfile(ruta):
            self.txtEstado.Text = "No se encontró el archivo JSON."
            return
        try:
            with codecs.open(ruta, "r", "utf-8-sig") as f:
                self.json_data = json.load(f, object_pairs_hook=OrderedDict)
            meta = self.json_data.get("metadata", {})
            spec = self.json_data.get("family_spec") or {}
            if spec and (spec.get("version") != "1.0" or spec.get("pendientes")):
                raise ValueError("La versión no es compatible o hay medidas pendientes.")
            cons = funcionales(self.json_data.get("conectores"))
            self.json_data["conectores"] = cons
            tablero = (meta.get("arquetipo") or "").lower() == "tablero_control"
            tipos = limpiar_parametros_tipos(self.json_data.get("tipos"), tablero)
            self.json_data["tipos"] = tipos
            self.obtener_variantes(ruta)
            self.txtNombre.Text = meta.get("nombre_familia", "Familia_Generada")
            if meta.get("categoria") and hasattr(self, "txtRft"):
                actual = self.txtRft.Text.strip()
                candidata = resolver_plantilla_rft_inteligente(__revit__.Application, meta["categoria"])
                if candidata and candidata != actual and forms.alert(
                        "¿Usar {} para {}?".format(os.path.basename(candidata), meta["categoria"]), yes=True, no=True):
                    self.txtRft.Text = candidata
            for v in self.variantes:
                self.cmbVariante.Items.Add(v["nombre"])
            editor.mostrar(self, 0)
            self.cmbVariante.SelectedIndex = 0
            self.avisos = [u"• {}".format(x) for x in (meta.get("advertencias") or [])]
            if self.avisos:
                self.btnAvisos.Content = "Avisos ({})".format(len(self.avisos))
                self.btnAvisos.Visibility = Visibility.Visible
            self.ajustes.IsExpanded = False
            self.actualizar_acciones()
            self.revision.SelectedItem = self.tabCotas if self.variantes[0].get("cotas") else self.tabPiezas
            self.txtEstado.Text = "Revisa las medidas y la plantilla antes de generar el RFA."
        except Exception as ex:
            self.limpiar_datos()
            forms.alert("Error al leer JSON:\n{}".format(ex), exitscript=False)

    def cambiar_variante(self, sender, e):
        i = self.cmbVariante.SelectedIndex
        if i < 0 or self.indice < 0 or self.indice == i:
            return
        if self.aplicar_cambios():
            editor.mostrar(self, i)
            self.txtEstado.Text = "Revisando " + self.variantes[i]["nombre"]
        else:
            self.cmbVariante.SelectedIndex = self.indice

    def aplicar_cambios(self, sender=None, e=None):
        try:
            editor.aplicar(self)
            self.txtEstado.Text = "Cambios aplicados al tipo " + self.variantes[self.indice]["nombre"]
            return True
        except Exception as exc:
            self.txtEstado.Text = u"{}".format(exc)
            forms.alert(self.txtEstado.Text, exitscript=False)
            return False

    def recalcular(self, variante, fila, cambios):
        spec = self.json_data.get("family_spec") or {}
        if not variante.get("evidencia"):
            raise ValueError("Vuelve a leer la ficha para editar cotas de un JSON anterior.")
        ruta = os.path.join(self.carpeta, "revision.json")
        with codecs.open(ruta, "w", "utf-8") as archivo:
            json.dump(dict(variante=variante, fila=fila, cambios=cambios, equipo=spec["tipo_equipo"],
                           montaje=spec["extras"].get("montaje")), archivo, ensure_ascii=False)
        herramienta = os.path.join(BASE_DIR, "motor_py3", "variantes_cli.py")
        proc = subprocess.Popen([PYTHON_EXE, herramienta, ruta, "--recalcular"], env=self.entorno(),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=0x08000000)
        _, err = proc.communicate()
        if proc.returncode:
            raise ValueError("No se pudo reconstruir el catálogo. Revisa las medidas de cada tipo.")
        with codecs.open(os.path.join(self.carpeta, "variantes.json"), "r", "utf-8") as archivo:
            nueva, registro = json.load(archivo)
        nueva["conectores"] = funcionales(nueva["conectores"])
        return nueva, registro

    def evidencia(self, sender, e):
        fila = sender.SelectedItem
        if fila is None or self.indice < 0:
            return
        fuente = fila["Fuente"]
        destino = self.txtOferta if sender == self.dgOferta else self.txtCotas
        destino.Text = fila["Evidencia"] or "Sin fragmento de texto."
        if self.vinculada and fuente.startswith("ficha:p") and fuente[7:].isdigit():
            self.tabHoja.IsSelected = True
            self.mostrar_preview(int(fuente[7:]), fila["Evidencia"])

    def invalidar_vista(self, sender, e):
        self.escena.Content = None

    def orbitar(self, sender, e):
        editor.orbitar(self)

    def on_regenerar_cad(self, sender, e):
        if self._activo or not self.aplicar_cambios():
            return
        destino, modo = None, []
        if sender == self.btnIfc:
            dlg = SaveFileDialog()
            dlg.Filter = "IFC4 (*.ifc)|*.ifc"
            dlg.DefaultExt = "ifc"
            dlg.OverwritePrompt = True
            if dlg.ShowDialog() != DialogResult.OK:
                return
            destino, modo = dlg.FileName, ["--ifc"]
        elif sender == self.btnVista:
            modo = ["--vista"]
        v = self.variantes[self.indice]
        modelo = dict(metadata=self.json_data.get("metadata"), tipos=[self.json_data["tipos"][self.indice]],
                      geometria=v["geometria"], conectores=v["conectores"])
        try:
            firma = None
            if modo == ["--vista"]:
                firma = json.dumps(v["geometria"], sort_keys=True, allow_nan=False)
                if self._vista3d and self._vista3d[0] == firma:
                    self.escena.Content = self._vista3d[1]
                    self.tab3d.IsSelected = True
                    editor.orbitar(self)
                    self.txtEstado.Text = "Vista del tipo " + v["nombre"]
                    return
            with codecs.open(os.path.join(self.carpeta, "modelo_cad.json"), "w", "utf-8") as archivo:
                json.dump(modelo, archivo, allow_nan=False, ensure_ascii=False)
            self.ejecutar_analisis(modo, {}, (modo, destino, firma))
        except Exception as exc:
            forms.alert(u"{}".format(exc), exitscript=False)

    def fin_cad(self, cad, codigo, detalle):
        self.restaurar_controles()
        modo, destino, firma = cad
        try:
            if codigo:
                raise ValueError(detalle)
            if destino:
                import shutil
                shutil.copyfile(os.path.join(self.carpeta, "propuesta.ifc"), destino)
                self.txtEstado.Text = "IFC guardado en " + destino
            elif modo:
                with codecs.open(os.path.join(self.carpeta, "malla.json"), "r", "utf-8") as archivo:
                    editor.visualizar(self, json.load(archivo))
                self._vista3d = (firma, self.escena.Content)
                self.txtEstado.Text = "Vista del tipo " + self.variantes[self.indice]["nombre"]
            else:
                self.txtEstado.Text = "STEP y STL temporales en " + self.carpeta
                forms.alert("Copia los sólidos antes de cambiar de ficha o cerrar.\\n" + self.carpeta)
        except Exception as exc:
            self.txtEstado.Text = "No se completó la operación CAD."
            forms.alert(u"{}".format(exc), exitscript=False)

    def on_cancelar(self, sender, e):
        self.Close()

    def _liberar_generar(self):
        self._generando = False
        try:
            self.btnGenerar.IsEnabled = True
        except Exception:
            pass

    def on_generar(self, sender, e):
        # Un clic repetido no debe liberar el bloqueo de la generación en curso.
        if getattr(self, '_generando', False):
            return
        self._generando = True
        try:
            self.btnGenerar.IsEnabled = False
            self._generar_familia()
        except Exception as ex:
            forms.alert("Error al generar la familia:\n{}".format(ex), exitscript=False)
        finally:
            self._liberar_generar()

    def _generar_familia(self):
        rft_path = self.txtRft.Text.strip()
        salida_dir = self.txtSalida.Text.strip()
        nombre = self.txtNombre.Text.strip() or "Familia_Generada"

        if not os.path.isfile(rft_path) or not rft_path.lower().endswith(".rft"):
            self.ajustes.IsExpanded = True
            self.txtRft.Focus()
            self.txtEstado.Text = "Selecciona una plantilla RFT válida en Ajustes."
            return
        if not self.aplicar_cambios():
            return
        af.agrupar(self.variantes)
        af.agrupar_puertos(self.variantes)
        save_dlg = SaveFileDialog()
        save_dlg.Title = "Guardar familia Revit como..."
        save_dlg.Filter = "Familia de Revit (*.rfa)|*.rfa"
        save_dlg.DefaultExt = "rfa"
        save_dlg.AddExtension = True
        save_dlg.FileName = nombre + ".rfa"
        if salida_dir and os.path.isdir(salida_dir):
            save_dlg.InitialDirectory = salida_dir

        if save_dlg.ShowDialog() != DialogResult.OK:
            self.txtEstado.Text = "Guardado cancelado por el usuario."
            return

        rfa_path_elegido = save_dlg.FileName
        salida_dir = os.path.dirname(rfa_path_elegido)
        nombre = os.path.splitext(os.path.basename(rfa_path_elegido))[0]
        self.txtSalida.Text = salida_dir
        self.txtNombre.Text = nombre

        guardar_prefs({
            "rft_path": rft_path,
            "salida_dir": salida_dir
        })

        app = __revit__.Application
        doc_activo = __revit__.ActiveUIDocument.Document if __revit__.ActiveUIDocument else None
        # Limpieza de tipos y validación previa
        self.json_data["tipos"] = limpiar_parametros_tipos(self.json_data.get("tipos") or [])
        _resumen_val, _alertas_val = validar_modelo_previo(self.json_data, rft_path)
        if _alertas_val:
            msg_val = _resumen_val + chr(10) + chr(10) + "¿Deseas continuar de todos modos?"
            if not forms.alert(msg_val, yes=True, no=True):
                return
        fam_doc = app.NewFamilyDocument(rft_path)
        t = None
        try:
            t = Transaction(fam_doc, "Generar geometría y conectores MEP")
            t.Start()

            tipos = self.json_data["tipos"]
            categoria = self.json_data.get("metadata", {}).get("categoria")
            af.categoria_y_parametros(fam_doc, categoria, tipos,
                                      os.path.join(BASE_DIR, "config", "parametros_compartidos.txt"))
            if len(tipos) > 1:
                af.preparar_puertos(tipos, self.variantes)
                for indice, fila in enumerate(tipos, 1):
                    fila["parametros"]["AF_Indice"] = float(indice)
            n_params = cargar_tipos_familia(fam_doc, tipos)
            elementos, controles, soportes = af.crear_variantes(
                fam_doc, self.variantes, construir_geometria_en_familia, crear_extrusion_caja, buscar_cara_conector,
                obtener_o_crear_material_auto)
            # Un plano de extremo previo puede convertirse en referencia implícita del perfil.
            if tipos and all({"Longitud_B_mm", "Diametro_A_mm"}.issubset(tipo["parametros"]) for tipo in tipos):
                referencias_tanque(fam_doc, tipos)
            conectores_json = self.variantes[0]["conectores"]
            puertos = {}
            n_conectores = crear_conectores_mep(fam_doc, elementos, conectores_json, True, soportes, puertos)
            if n_conectores != len(conectores_json):
                raise ValueError("Faltan conexiones. Revisa las caras de las piezas y la plantilla.")
            af.ocultar_soportes(soportes)
            if categoria == "Pipe Accessories" and set(puertos) == {"entrada", "salida"}:
                puertos["entrada"].SetLinkedConnectorElement(puertos["salida"])
            reporte = af.revisar_tipos(fam_doc, self.variantes, controles, puertos, elementos)
            if any(v.get("oferta") for v in self.variantes):
                reporte["oferta"] = {v["nombre"]: v.get("oferta", []) for v in self.variantes}
            if t.Commit() != TransactionStatus.Committed:
                raise ValueError("Revit no confirmó la creación de la familia.")

            rfa_path = rfa_path_elegido
            save_opts = SaveAsOptions()
            save_opts.OverwriteExistingFile = True
            fam_doc.SaveAs(rfa_path, save_opts)
            catalogo_txt = generar_catalogo_tipos_txt(rfa_path, tipos)
            with codecs.open(os.path.splitext(rfa_path)[0] + ".qa.json", "w", "utf-8") as archivo:
                json.dump(reporte, archivo, indent=2, ensure_ascii=False)

            abrir = bool(self.chkAbrirFamilia.IsChecked)
            fam_doc.Close(False)
            fam_doc = None

            if self.chkCargarProyecto.IsChecked and doc_activo and not doc_activo.IsFamilyDocument:
                t_load = Transaction(doc_activo, "Cargar familia generada")
                t_load.Start()
                try:
                    doc_activo.LoadFamily(rfa_path, OpcionesCarga())
                    t_load.Commit()
                except Exception as ex_load:
                    t_load.RollBack()
                    forms.alert("La familia se guardó en:\n{}\n\nPero no se pudo cargar al proyecto:\n{}".format(rfa_path, ex_load), exitscript=False)

            if abrir:
                __revit__.OpenAndActivateDocument(rfa_path)

            self.txtEstado.Text = "Familia creada: {} ({} conectores MEP).".format(rfa_path, n_conectores)
            forms.alert(
                "Familia generada con éxito:\n{}\n\nConectores MEP creados: {}\nParámetros de tipo cargados: {}{}".format(
                    rfa_path, n_conectores, n_params,
                    "\nCatálogo de tipos (.txt): {}".format(catalogo_txt) if catalogo_txt else ""
                ),
                exitscript=False
            )
            self.Close()

        finally:
            if fam_doc is not None:
                try:
                    if t is not None and t.GetStatus() == TransactionStatus.Started:
                        t.RollBack()
                finally:
                    fam_doc.Close(False)


if __name__ == "__main__":
    xaml_path = os.path.join(SCRIPT_DIR, "ui.xaml")
    win = GeneradorFamiliasWindow(xaml_path)
    win.ShowDialog()
