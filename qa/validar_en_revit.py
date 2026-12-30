# -*- coding: utf-8 -*-
"""Run with pyrevit run, no active project required."""
import sys
import traceback
import os
import json
import codecs
import tempfile
import glob

base = os.environ["AF_QA_ROOT"]
destino = tempfile.mkdtemp(prefix="AutoFamilias_" + __revit__.Application.VersionNumber + "_",
                           dir=os.environ["AF_QA_OUT"])


def registrar(mensaje):
    with codecs.open(os.path.join(destino, "estado.txt"), "a", "utf-8") as f:
        f.write(u"{}\n".format(mensaje))



def volumen(p):
    import math
    if p["tipo"] == "caja":
        x, y, z = p["dimensiones"]
        return x * y * z
    if p["tipo"] == "cilindro":
        return math.pi * p["radio"] ** 2 * p["longitud"]
    return math.pi * p["radio"] ** 2 * (p["largo_recto"] + 4. * p["prof_cabeza"] / 3.)


def medir_guardado(doc, variantes):
    from Autodesk.Revit.DB import (Transaction, FilteredElementCollector, Extrusion, Revolution, FreeFormElement, Arc,
                                   Options, BuiltInParameter, Solid, ConnectorElement)
    fm = doc.FamilyManager
    formas = [item for clase in (Extrusion, Revolution, FreeFormElement)
              for item in FilteredElementCollector(doc).OfClass(clase)]
    puertos = list(FilteredElementCollector(doc).OfClass(ConnectorElement))
    salida = []
    control = Transaction(doc, "Medir tipos sin guardar")
    control.Start()
    try:
        por_nombre = {t.Name: t for t in fm.Types}
        for v in reversed(variantes):
            fm.CurrentType = por_nombre[v["nombre"]]
            doc.Regenerate()
            pendientes = list(v["geometria"])
            errores = []
            for forma in formas:
                visible = forma.get_Parameter(BuiltInParameter.IS_VISIBLE_PARAM)
                if visible is not None and not visible.AsInteger():
                    continue
                mat = forma.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM)
                material = doc.GetElement(mat.AsElementId()) if mat else None
                for sol in forma.get_Geometry(Options()):
                    if not isinstance(sol, Solid) or sol.Volume <= 0:
                        continue
                    c = sol.ComputeCentroid()
                    xyz = [n * 304.8 for n in (c.X, c.Y, c.Z)]
                    centros = []
                    for arista in sol.Edges:
                        curva = arista.AsCurve()
                        if isinstance(curva, Arc):
                            centros.append(curva.Center)
                    if centros:
                        # En los tirantes esbeltos el centroide de la triangulación es impreciso.
                        xyz = [(min(valores) + max(valores)) * 152.4 for valores in
                               zip(*[(p.X, p.Y, p.Z) for p in centros])]
                    limites = None
                    if isinstance(forma, (Revolution, FreeFormElement)) and any(
                            p["tipo"] == "tanque_revolucion" and abs(sol.Volume * 304.8 ** 3 / volumen(p) - 1) < 0.001
                            for p in pendientes):
                        xs = [q.X * 304.8 for cara in sol.Faces for q in cara.Triangulate(1.).Vertices]
                        limites = max(xs) - min(xs)
                        xyz[0] = (max(xs) + min(xs)) / 2.
                    vol = sol.Volume * 304.8 ** 3
                    for p in pendientes:
                        if max(abs(a-b) for a,b in zip(xyz, p["origen"])) > 0.5:
                            continue
                        if limites is not None and (p["tipo"] != "tanque_revolucion" or
                                abs(limites - p["largo_recto"] - 2 * p["prof_cabeza"]) > 0.5):
                            continue
                        if abs(vol / volumen(p) - 1.) > 0.001:
                            continue
                        nombre = p.get("material")
                        if nombre and (not material or material.Name not in (nombre, "BIM_" + nombre.replace(" ", "_"))):
                            continue
                        if p.get("rgb_ficha"):
                            rgb = material.Color
                            if [rgb.Red, rgb.Green, rgb.Blue] != p["rgb_ficha"]:
                                raise ValueError("Color de ficha incorrecto en " + p["id"])
                        pendientes.remove(p)
                        break
                    else:
                        errores.append([xyz, vol, material.Name if material else None])
            if pendientes or errores:
                raise ValueError(u"{} · Sólidos sin correspondencia {} · {}".format(
                    v["nombre"], [p["id"] for p in pendientes], errores[:2]))
            if len(v["conectores"]) != len(puertos):
                raise ValueError("Número incorrecto de puertos en " + v["nombre"])
            disponibles = list(puertos)
            for con in v["conectores"]:
                for port in disponibles:
                    pos = port.Origin
                    direccion = port.CoordinateSystem.BasisZ
                    if any(abs(a * 304.8 - b) > .5 for a, b in zip((pos.X, pos.Y, pos.Z), con["origen"])):
                        continue
                    if any(abs(a - b) > .001 for a, b in zip((direccion.X, direccion.Y, direccion.Z), con["direccion"])):
                        continue
                    dominio = "DomainPiping" if con["disciplina"].lower() == "piping" else "DomainHvac"
                    if str(port.Domain) != dominio:
                        continue
                    if con.get("diametro_mm"):
                        radio = port.get_Parameter(BuiltInParameter.CONNECTOR_RADIUS)
                        valor = radio.AsDouble() * 2 if radio else port.get_Parameter(BuiltInParameter.CONNECTOR_DIAMETER).AsDouble()
                        if abs(valor * 304.8 - con["diametro_mm"]) > .1:
                            continue
                    elif con.get("ancho_mm") and con.get("alto_mm"):
                        ancho = port.get_Parameter(BuiltInParameter.CONNECTOR_WIDTH).AsDouble()
                        alto = port.get_Parameter(BuiltInParameter.CONNECTOR_HEIGHT).AsDouble()
                        if abs(ancho * 304.8 - con["ancho_mm"]) > .1 or abs(alto * 304.8 - con["alto_mm"]) > .1:
                            continue
                    disponibles.remove(port)
                    break
                else:
                    raise ValueError("Conector fuera de posición o medida " + con["id"])
            salida.append(dict(nombre=v["nombre"], solidos=len(v["geometria"]), puertos=len(puertos)))
    finally:
        control.RollBack(control.GetFailureHandlingOptions().SetClearAfterRollback(True))
    return salida


def verificar():
    ext = os.path.join(base, "mi_extension.extension")
    sys.path.insert(0, os.path.join(ext, "lib"))
    sys.path.append(os.environ.get("AF_QA_PYREVIT", os.path.join(os.environ["APPDATA"], "pyRevit-Master", "pyrevitlib")))
    ruta = glob.glob(os.path.join(ext, "*.tab", "*.panel", "*.pushbutton", "script.py"))[0]
    import imp
    plugin = imp.load_source("af_prueba", ruta)
    plugin.__revit__ = __revit__
    app = __revit__.Application
    registrar("Plantillas " + app.FamilyTemplatePath)
    carpeta = os.path.join(base, "motor_py3", "tests", "revit_manual")
    archivos = sorted(glob.glob(os.path.join(carpeta, "*.json")), reverse=True)
    if os.path.isdir(os.path.join(os.environ["AF_QA_OUT"], "ejemplos")):
        archivos += sorted(glob.glob(os.path.join(os.environ["AF_QA_OUT"], "ejemplos", "*.json")))

    class Dialogo(object):
        def ShowDialog(self):
            self.FileName = salida
            return plugin.DialogResult.OK

    class Mensajes(object):
        @staticmethod
        def alert(mensaje, **opciones):
            registrar(mensaje)
            return True

    plugin.guardar_prefs = lambda *args: None
    plugin.SaveFileDialog = Dialogo
    Mensajes.WPFWindow = plugin.forms.WPFWindow
    plugin.forms = Mensajes
    for archivo in archivos:
        nombre = os.path.splitext(os.path.basename(archivo))[0]
        salida = os.path.join(destino, nombre + ".rfa")
        registrar("INICIO " + nombre)
        try:
            w = plugin.GeneradorFamiliasWindow(os.path.join(os.path.dirname(ruta), "ui.xaml"))
            w.cargar_json(archivo)
            if not w.variantes:
                raise ValueError("La ventana no ha cargado variantes.")
            if nombre == "06_dos_tipos_sinteticos":
                w.cmbVariante.SelectedIndex = 1
                for fila in w.dgCotas.ItemsSource.Table.Rows:
                    if fila["Campo"] == "W":
                        fila["Valor"] = "320"
                plugin.editor.aplicar(w)
                w.cmbVariante.SelectedIndex = 0
                if [v["cotas"]["W"] for v in w.variantes] != [241, 320]:
                    raise ValueError("Se alteró la fila incorrecta.")
                registrar("Edición W verificada")
            registrar(w.txtRft.Text)
            w._generar_familia()
            if not os.path.isfile(salida):
                raise ValueError("Falta el archivo RFA")
            doc = app.OpenDocumentFile(salida)
            try:
                tipos = sorted(t.Name for t in doc.FamilyManager.Types)
                if not set(t["nombre"] for t in w.json_data["tipos"]).issubset(tipos):
                    raise ValueError("Faltan tipos guardados.")
                for t in doc.FamilyManager.Types:
                    esperado = next((x["parametros"] for x in w.json_data["tipos"] if x["nombre"] == t.Name), {})
                    textos = {fp.Definition.Name: t.AsString(fp) or "" for fp in doc.FamilyManager.Parameters
                              if fp.Definition.Name.startswith("AF_Oferta_")}
                    if {k: v for k, v in textos.items() if v} != {k: v for k, v in esperado.items()
                                                                 if k.startswith("AF_Oferta_") and v}:
                        raise ValueError("Atributos distintos de la ficha en " + t.Name)
                control = medir_guardado(doc, w.variantes)
                with codecs.open(salida + ".control.json", "w", "utf-8") as fd:
                    json.dump(control, fd, indent=2, ensure_ascii=False)
                registrar("OK {} {}".format(nombre, len(tipos)))
            finally:
                doc.Close(False)
        except Exception:
            registrar(traceback.format_exc())
    registrar("FIN")


try:
    registrar("Revit " + __revit__.Application.VersionNumber)
    verificar()
except Exception:
    registrar(traceback.format_exc())
