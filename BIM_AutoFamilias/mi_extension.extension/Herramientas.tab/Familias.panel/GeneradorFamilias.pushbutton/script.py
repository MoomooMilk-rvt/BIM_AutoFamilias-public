# -*- coding: utf-8 -*-
import os
import json
import subprocess
import codecs

import clr
clr.AddReference("System")
clr.AddReference("System.Windows.Forms")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")

from System import Uri
from System.Collections.ObjectModel import ObservableCollection
from System.ComponentModel import INotifyPropertyChanged, PropertyChangedEventArgs
from System.Windows import Visibility
from System.Windows.Forms import OpenFileDialog, FolderBrowserDialog, SaveFileDialog, DialogResult, Cursor, Cursors
from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption, BitmapCreateOptions

from pyrevit import revit, forms, script

from Autodesk.Revit.DB import (
    XYZ, Line, Plane, SketchPlane, CurveArray, CurveArrArray,
    Transaction, SaveAsOptions, Arc, Ellipse, IFamilyLoadOptions,
    Options, Solid, PlanarFace, ConnectorElement,
    BuiltInParameter, ViewDetailLevel
)
from Autodesk.Revit.DB.Plumbing import PipeSystemType
from Autodesk.Revit.DB import FlowDirectionType

# Rutas base del proyecto
BASE_DIR = r"C:\BIM_AutoFamilias"
PYTHON_EXE = os.path.join(BASE_DIR, "motor_py3", "venv", "Scripts", "python.exe")
SCRIPT_CAD = os.path.join(BASE_DIR, "motor_py3", "generar_cad.py")
SCRIPT_EXTRAER = os.path.join(BASE_DIR, "motor_py3", "extraer_ficha.py")
SCRIPT_PREVIEW = os.path.join(BASE_DIR, "motor_py3", "render_preview.py")
JSON_DEFAULT = os.path.join(BASE_DIR, "salidas", "ultimo_modelo.json")
PREVIEW_PNG = os.path.join(BASE_DIR, "salidas", "preview_hoja.png")
SALIDA_DEFAULT = os.path.join(BASE_DIR, "salidas")

SCRIPT_DIR = os.path.dirname(__file__)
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
            json.dump(data, f, indent=2)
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


def crear_extrusion_cilindro(fam_doc, pieza):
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

    arr_arr = CurveArrArray()
    arr_arr.Append(perfil)

    plano = Plane.CreateByNormalAndOrigin(normal, base)
    sketch = SketchPlane.Create(fam_doc, plano)
    return fam_doc.FamilyCreate.NewExtrusion(True, arr_arr, sketch, longitud)



def parametrizar_tanque_basico(fam_doc, fm, rev_elem):
    """Intenta acotar el tramo recto de la revolución con un plano de referencia y ligarlo a Longitud_B_mm / Diametro_A_mm."""
    try:
        from Autodesk.Revit.DB import ReferenceArray, Line, XYZ
        if rev_elem is None or not hasattr(rev_elem, "Sketch") or rev_elem.Sketch is None:
            return
        fp_largo = None
        for p in fm.Parameters:
            try:
                if p.Definition.Name in ("Longitud_B_mm", "B"):
                    fp_largo = p
                    break
            except Exception:
                pass
        if fp_largo is None:
            return

        # Buscar la vista de alzado frontal/posterior para insertar cotas
        vista = None
        for v in FilteredElementCollector(fam_doc).OfClass(View):
            if v.IsTemplate:
                continue
            if v.ViewType == ViewType.Elevation and abs(v.ViewDirection.Y) > 0.9:
                vista = v
                break
        if vista is None:
            return

        # Buscar la línea superior horizontal del perfil (paralela al eje X y sobre oz)
        curvas = []
        for elem in rev_elem.Sketch.GetAllElements():
            e = fam_doc.GetElement(elem)
            if e is not None and hasattr(e, "GeometryCurve") and isinstance(e.GeometryCurve, Line):
                d = e.GeometryCurve.Direction
                if abs(d.X) > 0.99 and e.GeometryCurve.GetEndPoint(0).Z > 0.05:
                    curvas.append(e.GeometryCurve)
        if not curvas:
            return

        ln = curvas[0]
        p0 = ln.GetEndPoint(0)
        p1 = ln.GetEndPoint(1)
        x_min, x_max = min(p0.X, p1.X), max(p0.X, p1.X)
        z_top = p0.Z

        # Planos de referencia en los extremos del tramo recto
        rp_izq = fam_doc.FamilyCreate.NewReferencePlane(XYZ(x_min, -1.0, z_top), XYZ(x_min, 1.0, z_top), XYZ.BasisZ, vista)
        rp_der = fam_doc.FamilyCreate.NewReferencePlane(XYZ(x_max, -1.0, z_top), XYZ(x_max, 1.0, z_top), XYZ.BasisZ, vista)

        refs = ReferenceArray()
        refs.Append(rp_izq.GetReference())
        refs.Append(rp_der.GetReference())
        dim_line = Line.CreateBound(XYZ(x_min, 0.0, z_top + 1.0), XYZ(x_max, 0.0, z_top + 1.0))
        dim = fam_doc.FamilyCreate.NewDimension(vista, dim_line, refs)
        if dim is not None:
            dim.FamilyLabel = fp_largo
    except Exception:
        pass

def construir_geometria_en_familia(fam_doc, geometria):
    """Construye las piezas 3D en el documento de familia y devuelve {id: elemento}."""
    extrusiones = {}
    for pz in (geometria or []):
        pid = pz.get("id") or "pieza"
        ptipo = str(pz.get("tipo", "")).lower()
        elem = None
        if ptipo == "tanque_revolucion":
            elem = crear_revolucion_tanque(fam_doc, pz)
        elif ptipo == "caja":
            elem = crear_extrusion_caja(fam_doc, pz)
        elif ptipo == "cilindro":
            elem = crear_extrusion_cilindro(fam_doc, pz)
        if elem is not None:
            extrusiones[pid] = elem
    return extrusiones

def _limpiar_params_unicos(params_dict):
    """Elimina duplicados por mayúsculas/minúsculas (ej. Tara_kg vs tara_kg)."""
    out = {}
    if not params_dict:
        return out
    for k, v in params_dict.items():
        if v is None:
            continue
        k_str = str(k).strip()
        if not k_str:
            continue
        existente = next((x for x in out if x.lower() == k_str.lower()), None)
        if existente is not None:
            # Sobrescribir si el nuevo valor es real (no 0/vacío)
            out[existente] = v
        else:
            out[k_str] = v
    return out

def _reescalar_geometria_tipo(geometria_base, nombre_tipo, params):
    """Recalcula las piezas de un tanque horizontal usando A, B/D, C, E, F y tipo de cabeza."""
    import copy
    geo = copy.deepcopy(geometria_base)
    if not geo or not params:
        return geo

    def _f(claves, default=None):
        for c in claves:
            for k, v in params.items():
                if k.lower() == c.lower():
                    try:
                        val = float(v)
                        if val > 0:
                            return val
                    except Exception:
                        pass
        return default

    A = _f(["diametro_mm", "A", "Diametro_A_mm"])
    B = _f(["longitud_mm", "B", "Longitud_B_mm"])
    C = _f(["altura_mm", "C", "Altura_C_mm"])
    D = _f(["distancia_patas_mm", "D"])
    E = _f(["ancho_patas_mm", "E"])
    F = _f(["ancho_de_patas_mm", "F"])

    if A is None:
        return geo

    radio = A / 2.0
    es_esferica = "esf" in str(nombre_tipo).lower()
    prof_cabeza = radio if es_esferica else (radio * 0.55)

    # Largo del tramo recto: en tanques grandes D es la distancia entre patas/cuerpo
    if D is not None and D > A:
        largo_entre_patas = D
        largo_recto = max(200.0, D + 150.0)
    elif B is not None and B > A:
        largo_recto = max(150.0, B - 2.0 * prof_cabeza)
        largo_entre_patas = D if D is not None else (largo_recto * 0.85)
    else:
        largo_recto = max(200.0, A * 0.85)
        largo_entre_patas = D if D is not None else (largo_recto * 0.85)

    sep_y = (E / 2.0) if E is not None else (radio * 0.62)
    ancho_pata = F if F is not None else 38.1

    # Calcular oz del tanque manteniendo la holgura de patas
    alt_capuchon = 100.61
    if C is not None and C > (A + 80.0):
        oz_tanque = C - radio - alt_capuchon
    else:
        oz_tanque = radio + 109.0

    # Altura de patas desde el piso (Z=0) hasta la panza del tanque
    alt_pata = max(80.0, oz_tanque - radio * 0.72)

    for pz in geo:
        pid = str(pz.get("id", "")).lower()
        ptipo = str(pz.get("tipo", "")).lower()

        if ptipo == "tanque_revolucion" or "tanque" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque, 2)]
            pz["radio"] = round(radio, 2)
            pz["largo_recto"] = round(largo_recto, 2)
            pz["prof_cabeza"] = round(prof_cabeza, 2)
        elif pid.startswith("pata_"):
            sx = -1.0 if pz["origen"][0] < 0 else 1.0
            sy = -1.0 if pz["origen"][1] < 0 else 1.0
            pz["origen"] = [round(sx * largo_entre_patas / 2.0, 2), round(sy * sep_y, 2), round(alt_pata / 2.0, 2)]
            dims = list(pz.get("dimensiones", [38.1, 43.81, alt_pata]))
            dims[0] = round(ancho_pata, 2)
            dims[2] = round(alt_pata, 2)
            pz["dimensiones"] = dims
        elif "capuchon_cuerpo" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 24.22, 2)]
        elif "capuchon_tapa" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 74.52, 2)]
        elif "boquilla" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 10.0, 2)]

    return geo

def crear_revolucion_tanque(fam_doc, pieza):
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

    arr_arr = CurveArrArray()
    arr_arr.Append(perfil)

    plano = Plane.CreateByNormalAndOrigin(XYZ.BasisY, XYZ(ox, oy, oz))
    sketch = SketchPlane.Create(fam_doc, plano)
    return fam_doc.FamilyCreate.NewRevolution(True, arr_arr, sketch, linea_eje, 0.0, 2.0 * math.pi)



def crear_conector_multidisciplina(fam_doc, con_data, cara_ref):
    """Crea conectores Electrical o HVAC/Duct sobre una referencia de cara plana."""
    from Autodesk.Revit.DB import BuiltInParameter, ConnectorElement
    from Autodesk.Revit.DB.Electrical import ElectricalSystemType
    from Autodesk.Revit.DB.Mechanical import DuctSystemType

    disciplina = (con_data.get("disciplina") or "Piping").strip().lower()
    sistema_txt = (con_data.get("sistema") or "").strip().lower()

    if disciplina in ("electrical", "electrico", "eléctrico"):
        if "balanced" in sistema_txt and "un" not in sistema_txt:
            sys_elec = ElectricalSystemType.PowerBalanced
        elif "unbalanced" in sistema_txt:
            sys_elec = ElectricalSystemType.PowerUnBalanced
        else:
            sys_elec = ElectricalSystemType.PowerCircuit

        con = ConnectorElement.CreateElectricalConnector(fam_doc, sys_elec, cara_ref)
        voltaje = con_data.get("voltaje_v")
        potencia = con_data.get("potencia_va")
        if voltaje:
            p_v = con.get_Parameter(BuiltInParameter.RBS_ELEC_VOLTAGE)
            if p_v and not p_v.IsReadOnly:
                # Nota: Revit almacena voltaje en unidades internas; usa UnitUtils si se requiere precisión exacta
                try:
                    from Autodesk.Revit.DB import UnitUtils, UnitTypeId
                    p_v.Set(UnitUtils.ConvertToInternalUnits(float(voltaje), UnitTypeId.Volts))
                except Exception:
                    pass
        if potencia:
            p_p = con.get_Parameter(BuiltInParameter.RBS_ELEC_APPARENT_LOAD)
            if p_p and not p_p.IsReadOnly:
                try:
                    from Autodesk.Revit.DB import UnitUtils, UnitTypeId
                    p_p.Set(UnitUtils.ConvertToInternalUnits(float(potencia), UnitTypeId.VoltAmperes))
                except Exception:
                    pass
        return con

    if disciplina in ("hvac", "duct", "ducto", "mecanico", "mecánico"):
        if "return" in sistema_txt or "retorno" in sistema_txt:
            sys_duct = DuctSystemType.ReturnAir
        elif "exhaust" in sistema_txt or "extraccion" in sistema_txt or "extracción" in sistema_txt:
            sys_duct = DuctSystemType.ExhaustAir
        else:
            sys_duct = DuctSystemType.SupplyAir

        con = ConnectorElement.CreateDuctConnector(fam_doc, sys_duct, cara_ref)
        ancho_mm = con_data.get("ancho_mm")
        alto_mm = con_data.get("alto_mm")
        diam_mm = con_data.get("diametro_mm")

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


def crear_conectores_mep(fam_doc, extrusiones_dict, conectores_json):
    creados = 0
    if not conectores_json:
        return creados

    fam_doc.Regenerate()

    for con in conectores_json:
        if con.get("disciplina", "Piping").lower() != "piping":
            continue

        con_id = con.get("id", "conector")
        orig = con.get("origen", [0, 0, 0])
        direc = con.get("direccion", [1, 0, 0])
        diam_mm = float(con.get("diametro_mm", 100))
        sistema_str = con.get("sistema", "FireProtectionWet")

        origen_xyz = XYZ(mm_to_ft(orig[0]), mm_to_ft(orig[1]), mm_to_ft(orig[2]))
        dir_xyz = XYZ(float(direc[0]), float(direc[1]), float(direc[2]))
        if dir_xyz.GetLength() == 0:
            continue

        cara = buscar_cara_conector(extrusiones_dict, con_id, origen_xyz, dir_xyz)
        if cara is None:
            continue

        pipe_sys = resolver_sistema_tuberia(sistema_str)
        conn_elem = ConnectorElement.CreatePipeConnector(fam_doc, pipe_sys, cara.Reference)
        if conn_elem is None:
            continue

        # Asignar diámetro (en Revit se establece el radio en pies)
        radio_ft = mm_to_ft(diam_mm) / 2.0
        p_rad = conn_elem.get_Parameter(BuiltInParameter.CONNECTOR_RADIUS)
        if p_rad and not p_rad.IsReadOnly:
            p_rad.Set(radio_ft)
        else:
            p_diam = conn_elem.get_Parameter(BuiltInParameter.CONNECTOR_DIAMETER)
            if p_diam and not p_diam.IsReadOnly:
                p_diam.Set(mm_to_ft(diam_mm))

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



def _es_param_longitud(nombre):
    n = str(nombre or "").strip().lower()
    if n.endswith("_mm"):
        return True
    return n in ("a", "b", "c", "d", "e", "f", "g")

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
        texto_val = str(v).strip()
        if texto_val == "":
            continue

        nombre_param = str(k).strip()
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

    for m in FilteredElementCollector(fam_doc).OfClass(Material):
        if m.Name == nombre_revit or m.Name == nombre:
            return m.Id

    mat_id = Material.Create(fam_doc, nombre_revit)
    mat = fam_doc.GetElement(mat_id)
    rgb = PALETA_MATERIALES_RGB.get(nombre.lower(), (150, 155, 160))
    mat.Color = Color(int(rgb[0]), int(rgb[1]), int(rgb[2]))
    return mat_id


def asignar_material_seguro(ext, fam_doc, nombre_mat):
    """Asigna material a una extrusión/revolución sin fallar si el parámetro es solo lectura."""
    from Autodesk.Revit.DB import BuiltInParameter, ElementId
    try:
        mat_id = obtener_o_crear_material_auto(fam_doc, nombre_mat)
        if mat_id is None or mat_id == ElementId.InvalidElementId:
            return
        p = ext.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM)
        if p and not p.IsReadOnly:
            p.Set(mat_id)
    except Exception:
        pass


def limpiar_parametros_tipos(tipos):
    """Limpia parámetros vacíos, nulos o duplicados (case-insensitive) en cada tipo."""
    if not tipos:
        return []
    tipos_limpios = []
    for t in tipos:
        params = t.get("parametros") or {}
        vistos = set()
        params_ok = {}
        for k, v in params.items():
            if v is None:
                continue
            clave = str(k).strip()
            if not clave:
                continue
            if isinstance(v, str) and not v.strip():
                continue
            clave_l = clave.lower()
            if clave_l in vistos:
                continue
            vistos.add(clave_l)
            params_ok[clave] = v.strip() if isinstance(v, str) else v
        tipos_limpios.append({
            "nombre": str(t.get("nombre") or "Tipo").strip(),
            "parametros": params_ok
        })
    return tipos_limpios


def resolver_plantilla_rft_inteligente(app, categoria):
    """Busca la plantilla .rft adecuada en todas las versiones de Revit instaladas."""
    import glob
    import os
    from pyrevit import forms

    cat_l = (categoria or "Mechanical Equipment").lower()
    rutas_base = [app.FamilyTemplatePath] + sorted(glob.glob(r"C:\ProgramData\Autodesk\RVT *\Family Templates"))
    encontradas = []
    for base in rutas_base:
        if not base or not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for f in files:
                if f.lower().endswith(".rft"):
                    encontradas.append(os.path.join(root, f))

    if "pipe accessor" in cat_l or "accesorio" in cat_l:
        prioridades = [("pipe accessor", "accesorios de tuber"), ("mechanical equipment", "equipo mec"), ("generic model", "modelo gen")]
    else:
        prioridades = [("mechanical equipment", "equipo mec"), ("generic model", "modelo gen")]

    for claves in prioridades:
        for ruta in encontradas:
            nombre = os.path.basename(ruta).lower()
            if any(k in nombre for k in claves):
                return ruta

    if encontradas:
        return encontradas[0]

    elegida = forms.pick_file(file_ext="rft", title="Selecciona la plantilla de familia (.rft)")
    if elegida:
        return elegida
    raise Exception("No se encontró ninguna plantilla .rft para la categoría: {}".format(categoria))


def validar_modelo_previo(datos):
    """Revisa el JSON antes de crear el .rfa y devuelve (resumen_texto, lista_alertas)."""
    meta = datos.get("metadata") or {}
    nombre = meta.get("nombre_familia") or "(Sin nombre)"
    categoria = meta.get("categoria") or "Mechanical Equipment"
    geometria = datos.get("geometria") or []
    tipos = datos.get("tipos") or []
    conectores = datos.get("conectores") or []

    alertas = []

    if not geometria:
        alertas.append("ERROR: No hay piezas en 'geometria'.")

    # Revisar dimensiones extremas o inválidas en cada pieza
    for p in geometria:
        pid = p.get("id", "pieza")
        tipo = (p.get("tipo") or "caja").lower()
        if tipo == "caja":
            dims = p.get("dimensiones") or []
            if len(dims) < 3 or any(float(v) <= 0 for v in dims[:3]):
                alertas.append("Pieza '{}' (caja): dimensión inválida o <= 0 -> {}".format(pid, dims))
            elif any(float(v) > 6000 for v in dims[:3]):
                alertas.append("Pieza '{}' (caja): dimensión muy grande (> 6 m) -> {} mm".format(pid, dims))
        elif tipo == "tanque_revolucion":
            r = float(p.get("radio") or 0)
            lr = float(p.get("largo_recto") or 0)
            pc = float(p.get("prof_cabeza") or 0)
            if r <= 0 or lr <= 0 or pc <= 0:
                alertas.append("Pieza '{}' (tanque_revolucion): radio/largo/cabeza inválido.".format(pid))
            elif (lr + 2 * pc) > 8000 or r > 2500:
                alertas.append("Pieza '{}' (tanque_revolucion): revisar escala cm/mm (r={}, largo_total={}).".format(pid, r, lr + 2 * pc))
        else:
            r = float(p.get("radio") or 0)
            l = float(p.get("longitud") or 0)
            if r <= 0 or l <= 0:
                alertas.append("Pieza '{}' (cilindro): radio o longitud <= 0.".format(pid))
            elif r > 2500 or l > 6000:
                alertas.append("Pieza '{}' (cilindro): revisar escala cm/mm (r={}, l={}).".format(pid, r, l))

    # Revisar conectores MEP
    for c in conectores:
        cid = c.get("id", "conector")
        disc = (c.get("disciplina") or "Piping").lower()
        if disc == "piping":
            d = float(c.get("diametro_mm") or 0)
            if d <= 0 or d > 1200:
                alertas.append("Conector '{}': diámetro fuera de rango ({} mm).".format(cid, d))

    # Armar resumen legible
    txt_catalogo = "Sí ({} tipos -> archivo .txt)".format(len(tipos)) if len(tipos) >= 2 else "No ({} tipo)".format(len(tipos))
    resumen = (
        "RESUMEN PREVIO A GENERAR (.rfa)\n"
        "----------------------------------\n"
        "Familia    : {}\n"
        "Categoría  : {}\n"
        "Piezas 3D  : {}\n"
        "Conectores : {}\n"
        "Catálogo   : {}\n"
    ).format(nombre, categoria, len(geometria), len(conectores), txt_catalogo)

    if alertas:
        resumen += "\nALERTAS DETECTADAS ({}):\n".format(len(alertas))
        for a in alertas[:8]:
            resumen += " • {}\n".format(a)
        if len(alertas) > 8:
            resumen += " • ... y {} alerta(s) más.\n".format(len(alertas) - 8)
    else:
        resumen += "\nEstado: OK (sin anomalías de escala o geometría)."

    return resumen, alertas


def generar_catalogo_tipos_txt(rfa_path, tipos):
    """Genera un Type Catalog (.txt) junto al .rfa cuando hay 2 o más tipos."""
    if not tipos or len(tipos) < 2:
        return None

    import codecs

    # Recopilar todos los parámetros únicos y detectar si son numéricos o texto
    orden_params = []
    es_numerico = {}
    for t in tipos:
        params = t.get("parametros") or {}
        for k, v in params.items():
            if v is None:
                continue
            nombre_p = str(k).strip()
            if not nombre_p:
                continue
            clave_norm = nombre_p.lower()
            existente = next((x for x in es_numerico if x.lower() == clave_norm), None)
            if existente is not None:
                nombre_p = existente
            if nombre_p not in es_numerico:
                orden_params.append(nombre_p)
                es_numerico[nombre_p] = isinstance(v, (int, float)) and not isinstance(v, bool)
            else:
                # Si algún tipo trae texto en ese parámetro, tratar la columna como texto
                if not (isinstance(v, (int, float)) and not isinstance(v, bool)):
                    es_numerico[nombre_p] = False

    if not orden_params:
        return None

    def _limpiar(val):
        s = str(val).replace("\r", " ").replace("\n", " ").strip()
        if "," in s:
            s = s.replace(",", ";")
        return s

    encabezados = [""]
    for p in orden_params:
        if es_numerico.get(p):
            if _es_param_longitud(p):
                encabezados.append("{}##LENGTH##MILLIMETERS".format(p))
            else:
                encabezados.append("{}##NUMBER##GENERAL".format(p))
        else:
            encabezados.append("{}##OTHER##".format(p))

    lineas = [",".join(encabezados)]
    for t in tipos:
        nombre_t = _limpiar(t.get("nombre") or "Tipo")
        params = t.get("parametros") or {}
        fila = [nombre_t]
        for p in orden_params:
            v = params.get(p)
            if v is None or (isinstance(v, str) and not v.strip()):
                fila.append("0" if es_numerico.get(p) else "")
            elif es_numerico.get(p) and isinstance(v, (int, float)) and not isinstance(v, bool):
                fila.append(str(v))
            else:
                fila.append(_limpiar(v))
        lineas.append(",".join(fila))

    txt_path = os.path.splitext(rfa_path)[0] + ".txt"
    contenido = "\r\n".join(lineas) + "\r\n"
    with codecs.open(txt_path, "w", encoding="utf-16") as f:
        f.write(contenido)
    return txt_path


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
        self.piezas_vm = ObservableCollection[object]()
        self.dgPiezas.ItemsSource = self.piezas_vm
        self.json_data = {}
        self.ficha_actual = ""
        self.pagina_actual = 1
        self.total_paginas = 0

        prefs = cargar_prefs()
        self.txtJson.Text = prefs.get("json_path", JSON_DEFAULT)
        self.txtRft.Text = prefs.get("rft_path", buscar_plantilla_rft_por_defecto())
        self.txtSalida.Text = prefs.get("salida_dir", SALIDA_DEFAULT)

        self.btnElegirFicha.Click += self.on_elegir_ficha
        self.btnVerPagina.Click += self.on_ver_pagina
        self.btnPagAnt.Click += self.on_pag_ant
        self.btnPagSig.Click += self.on_pag_sig
        self.btnLeerFicha.Click += self.on_leer_ficha
        self.btnBuscarJson.Click += self.on_buscar_json
        self.btnBuscarRft.Click += self.on_buscar_rft
        self.btnBuscarSalida.Click += self.on_buscar_salida
        self.btnRecargarJson.Click += self.on_recargar_json
        self.btnRegenerarCad.Click += self.on_regenerar_cad
        self.btnCancelar.Click += self.on_cancelar
        self.btnGenerar.Click += self.on_generar

        self.limpiar_datos()

    def limpiar_datos(self):
        self.json_data = {}
        self.piezas_vm.Clear()
        self.txtNombre.Text = ""
        self.txtEstado.Text = "Listo. Selecciona una ficha técnica para comenzar."

    def _primer_numero_pagina(self, texto):
        texto = (texto or "").strip()
        if not texto:
            return 1
        parte = texto.split(",")[0].split("-")[0].strip()
        return int(parte) if parte.isdigit() else 1

    def mostrar_preview(self, num_pagina):
        if not self.ficha_actual or not os.path.exists(self.ficha_actual):
            return
        if not os.path.exists(PYTHON_EXE) or not os.path.exists(SCRIPT_PREVIEW):
            forms.alert("No se encontró render_preview.py en:\n{}".format(SCRIPT_PREVIEW), exitscript=False)
            return

        Cursor.Current = Cursors.WaitCursor
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            p = subprocess.Popen(
                [PYTHON_EXE, SCRIPT_PREVIEW, self.ficha_actual, str(num_pagina)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                startupinfo=startupinfo
            )
            out, err = p.communicate()
            salida = (out or b"").decode("utf-8", "ignore").strip() if hasattr(out, "decode") else (out or "").strip()
            lineas = [l for l in salida.splitlines() if l.strip().startswith("{")]
            if not lineas:
                self.txtEstado.Text = "No se pudo renderizar la vista previa."
                return

            info = json.loads(lineas[-1])
            if not info.get("ok"):
                self.txtEstado.Text = info.get("error", "Error en vista previa.")
                return

            self.total_paginas = int(info.get("total", 1))
            self.pagina_actual = int(info.get("pagina", 1))
            self.txtPagInfo.Text = "{} / {}".format(self.pagina_actual, self.total_paginas)
            self.txtPaginas.Text = str(self.pagina_actual)

            if os.path.exists(PREVIEW_PNG):
                bi = BitmapImage()
                bi.BeginInit()
                bi.CacheOption = BitmapCacheOption.OnLoad
                bi.CreateOptions = BitmapCreateOptions.IgnoreImageCache
                bi.UriSource = Uri(PREVIEW_PNG)
                bi.EndInit()
                self.imgPreview.Source = bi
                self.txtSinPreview.Visibility = Visibility.Collapsed
                self.txtEstado.Text = "Vista previa: hoja {} de {}.".format(self.pagina_actual, self.total_paginas)
        except Exception as ex:
            self.txtEstado.Text = "Error de vista previa: {}".format(ex)
        finally:
            Cursor.Current = Cursors.Default

    def on_elegir_ficha(self, sender, e):
        dlg = OpenFileDialog()
        dlg.Title = "Selecciona la ficha técnica (PDF o imagen)"
        dlg.Filter = "Fichas técnicas (*.pdf;*.png;*.jpg;*.jpeg;*.webp)|*.pdf;*.png;*.jpg;*.jpeg;*.webp"
        if dlg.ShowDialog() != DialogResult.OK:
            return
        self.ficha_actual = dlg.FileName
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
        if not os.path.exists(PYTHON_EXE) or not os.path.exists(SCRIPT_EXTRAER):
            forms.alert("No se encontró Python 3 o extraer_ficha.py en:\n{}".format(BASE_DIR), exitscript=False)
            return

        if not self.ficha_actual or not os.path.exists(self.ficha_actual):
            self.on_elegir_ficha(sender, e)
            if not self.ficha_actual:
                return

        ruta_ficha = self.ficha_actual
        paginas_txt = self.txtPaginas.Text.strip()
        self.limpiar_datos()
        if os.path.exists(JSON_DEFAULT):
            try:
                os.remove(JSON_DEFAULT)
            except Exception:
                pass

        usar_web = bool(hasattr(self, "chkBuscarWeb") and self.chkBuscarWeb.IsChecked)
        self.txtEstado.Text = "Analizando hoja(s) '{}' con IA{}... espera unos segundos.".format(paginas_txt or "1-5", " + búsqueda web" if usar_web else "")
        Cursor.Current = Cursors.WaitCursor

        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            p = subprocess.Popen(
                ([PYTHON_EXE, SCRIPT_EXTRAER, ruta_ficha, paginas_txt, "--web"] if (hasattr(self, "chkBuscarWeb") and self.chkBuscarWeb.IsChecked) else [PYTHON_EXE, SCRIPT_EXTRAER, ruta_ficha, paginas_txt]),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                startupinfo=startupinfo
            )
            out, err = p.communicate()

            if p.returncode == 0 and os.path.exists(JSON_DEFAULT):
                self.txtJson.Text = JSON_DEFAULT
                self.cargar_json(JSON_DEFAULT)
                self.txtEstado.Text = "Ficha leída: {} piezas cargadas.".format(self.piezas_vm.Count)
                forms.alert("Ficha técnica procesada correctamente.\nRevisa las cotas en la tabla antes de generar el .rfa.", exitscript=False)
            else:
                detalle = (err or out or "Error desconocido")
                if hasattr(detalle, "decode"):
                    detalle = detalle.decode("utf-8", "ignore")
                self.txtEstado.Text = "Error al analizar la ficha."
                forms.alert("No se pudo procesar la ficha:\n\n{}".format(detalle), exitscript=False)
        except Exception as ex:
            self.txtEstado.Text = "Error al ejecutar el lector."
            forms.alert("Error ejecutando extraer_ficha.py:\n{}".format(ex), exitscript=False)
        finally:
            Cursor.Current = Cursors.Default

    def on_buscar_json(self, sender, e):
        dlg = OpenFileDialog()
        dlg.Filter = "JSON (*.json)|*.json"
        if dlg.ShowDialog() == DialogResult.OK:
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
        self.cargar_json(self.txtJson.Text)

    def cargar_json(self, ruta):
        if not os.path.exists(ruta):
            self.txtEstado.Text = "No se encontró el archivo JSON."
            return
        try:
            with codecs.open(ruta, "r", "utf-8-sig") as f:
                self.json_data = json.load(f)
            meta = self.json_data.get("metadata", {})
            self.txtNombre.Text = meta.get("nombre_familia", "Familia_Generada")
            self.piezas_vm.Clear()
            for p in self.json_data.get("geometria", []):
                self.piezas_vm.Add(PiezaVM(p))
            n_con = len(self.json_data.get("conectores", []))
            self.txtEstado.Text = "JSON cargado: {} piezas | {} conectores MEP.".format(self.piezas_vm.Count, n_con)
        except Exception as ex:
            forms.alert("Error al leer JSON:\n{}".format(ex), exitscript=False)

    def on_regenerar_cad(self, sender, e):
        if not os.path.exists(PYTHON_EXE) or not os.path.exists(SCRIPT_CAD):
            forms.alert("No se encontró Python 3 o generar_cad.py en:\n{}".format(BASE_DIR), exitscript=False)
            return
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            p = subprocess.Popen([PYTHON_EXE, SCRIPT_CAD], stdout=subprocess.PIPE, stderr=subprocess.PIPE, startupinfo=startupinfo)
            out, err = p.communicate()
            if p.returncode == 0:
                self.txtEstado.Text = "STEP/STL regenerados correctamente."
                forms.alert("Sólidos 3D regenerados en:\n{}".format(SALIDA_DEFAULT), exitscript=False)
            else:
                forms.alert("Error en CadQuery:\n{}".format(err), exitscript=False)
        except Exception as ex:
            forms.alert("No se pudo ejecutar CadQuery:\n{}".format(ex), exitscript=False)

    def on_cancelar(self, sender, e):
        self.Close()

    def _liberar_generar(self):
        self._generando = False
        try:
            self.btnGenerar.IsEnabled = True
        except Exception:
            pass

    def on_generar(self, sender, e):
        if getattr(self, '_generando', False):
            self._liberar_generar()
            return
        self._generando = True
        try:
            self.btnGenerar.IsEnabled = False
        except Exception:
            pass
        rft_path = self.txtRft.Text.strip()
        salida_dir = self.txtSalida.Text.strip()
        nombre = self.txtNombre.Text.strip() or "Familia_Generada"

        if not os.path.exists(rft_path):
            forms.alert("Selecciona una plantilla .rft válida.", exitscript=False)
            self._liberar_generar()
            return
        if self.piezas_vm.Count == 0:
            forms.alert("No hay piezas geométricas para generar.", exitscript=False)
            self._liberar_generar()
            return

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
            self._liberar_generar()
            return

        rfa_path_elegido = save_dlg.FileName
        salida_dir = os.path.dirname(rfa_path_elegido)
        nombre = os.path.splitext(os.path.basename(rfa_path_elegido))[0]
        self.txtSalida.Text = salida_dir
        self.txtNombre.Text = nombre

        guardar_prefs({
            "json_path": self.txtJson.Text.strip(),
            "rft_path": rft_path,
            "salida_dir": salida_dir
        })

        app = __revit__.Application
        doc_activo = __revit__.ActiveUIDocument.Document if __revit__.ActiveUIDocument else None
        # Limpieza de tipos y validación previa
        self.json_data["tipos"] = limpiar_parametros_tipos(self.json_data.get("tipos") or [])
        _resumen_val, _alertas_val = validar_modelo_previo(self.json_data)
        if _alertas_val:
            msg_val = _resumen_val + chr(10) + chr(10) + "¿Deseas continuar de todos modos?"
            if not forms.alert(msg_val, yes=True, no=True):
                self._liberar_generar()
                return
        fam_doc = app.NewFamilyDocument(rft_path)

        try:
            t = Transaction(fam_doc, "Generar geometría y conectores MEP")
            t.Start()

            extrusiones_dict = {}
            for vm in self.piezas_vm:
                pieza = vm.to_dict()
                ext = None
                if pieza["tipo"] == "caja":
                    ext = crear_extrusion_caja(fam_doc, pieza)
                    asignar_material_seguro(ext, fam_doc, pieza.get("material"))
                elif pieza["tipo"] == "cilindro":
                    ext = crear_extrusion_cilindro(fam_doc, pieza)
                    asignar_material_seguro(ext, fam_doc, pieza.get("material"))
                elif pieza["tipo"] == "tanque_revolucion":
                    ext = crear_revolucion_tanque(fam_doc, pieza)
                    asignar_material_seguro(ext, fam_doc, pieza.get("material"))
                if ext is not None:
                    extrusiones_dict[pieza["id"]] = ext

            # Crear conectores MEP de tubería desde el JSON
            conectores_json = self.json_data.get("conectores", [])
            n_conectores = crear_conectores_mep(fam_doc, extrusiones_dict, conectores_json)

            tipos = self.json_data.get("tipos", [])
            n_params = 0
            if tipos:
                fm = fam_doc.FamilyManager
                nombre_tipo = tipos[0].get("nombre", "Tipo_Base")
                params_dict = {}
                for _t in tipos:
                    for _k, _v in (_t.get("parametros") or {}).items():
                        if _k not in params_dict and _v is not None:
                            params_dict[_k] = 0 if (isinstance(_v, (int, float)) and not isinstance(_v, bool)) else ""
                params_dict.update(tipos[0].get("parametros") or {})
                n_params = inyectar_parametros_tipo(fm, nombre_tipo, params_dict)

            t.Commit()

            # GENERAR_LOTE_RFA: opción de crear 1 .rfa exacto por cada capacidad en 'tipos'
            generar_lote = False
            if tipos and len(tipos) > 1:
                generar_lote = forms.alert(
                    "Esta ficha contiene {} capacidades.\n\n¿Deseas generar un archivo .rfa con su GEOMETRÍA REAL EXACTA para cada tipo en una subcarpeta?\n\nSí = Generar los {} .rfa exactos\nNo = Solo guardar el .rfa actual con catálogo .txt".format(len(tipos), len(tipos)),
                    title="Generación por lote",
                    yes=True, no=True
                )
            if generar_lote:
                fam_doc.Close(False)
                carpeta_base = os.path.dirname(rfa_path_elegido)
                nombre_base = os.path.splitext(os.path.basename(rfa_path_elegido))[0]
                carpeta_lote = os.path.join(carpeta_base, "Lote_" + nombre_base)
                if not os.path.exists(carpeta_lote):
                    os.makedirs(carpeta_lote)
                geo_base = self.json_data.get("geometria", [])
                creados = []
                for idx_t, t_item in enumerate(tipos):
                    nt = str(t_item.get("nombre") or "Tipo_{}".format(idx_t+1)).replace(" ", "_").replace("(", "").replace(")", "").replace("/", "-")
                    p_limpios = _limpiar_params_unicos(t_item.get("parametros") or {})
                    geo_t = _reescalar_geometria_tipo(geo_base, nt, p_limpios)
                    doc_t = __revit__.Application.NewFamilyDocument(rft_path)
                    tr_t = Transaction(doc_t, "Generar " + nt)
                    tr_t.Start()
                    ext_t = construir_geometria_en_familia(doc_t, geo_t)
                    crear_conectores_mep(doc_t, ext_t, conectores_json)
                    inyectar_parametros_tipo(doc_t.FamilyManager, nt, p_limpios)
                    tr_t.Commit()
                    ruta_t = os.path.join(carpeta_lote, "{}_{}.rfa".format(nombre_base, nt))
                    so_t = SaveAsOptions()
                    so_t.OverwriteExistingFile = True
                    doc_t.SaveAs(ruta_t, so_t)
                    doc_t.Close(False)
                    creados.append(ruta_t)
                self.txtEstado.Text = "Lote creado: {} archivos .rfa en {}".format(len(creados), carpeta_lote)
                forms.alert("Se generaron {} familias .rfa con geometría exacta en:\n{}".format(len(creados), carpeta_lote), title="Lote completado")
                return
            rfa_path = rfa_path_elegido
            save_opts = SaveAsOptions()
            save_opts.OverwriteExistingFile = True
            fam_doc.SaveAs(rfa_path, save_opts)
            catalogo_txt = generar_catalogo_tipos_txt(rfa_path, tipos)

            abrir = bool(self.chkAbrirFamilia.IsChecked)
            fam_doc.Close(False)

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
            self._liberar_generar()
            self.Close()

        except Exception as ex:
            forms.alert("Error al generar la familia:\n{}".format(ex), exitscript=False)
            try:
                fam_doc.Close(False)
            except Exception:
                pass


if __name__ == "__main__":
    xaml_path = os.path.join(SCRIPT_DIR, "ui.xaml")
    win = GeneradorFamiliasWindow(xaml_path)
    win.ShowDialog()
