# -*- coding: utf-8 -*-
"""Edición transaccional de una fila. No depende de Autodesk."""
import math
import re


def rgb_material(nombre):
    if nombre and re.match(r"^AF_Ficha_[0-9A-F]{6}\Z", nombre):
        return tuple(int(nombre[i:i+2], 16) for i in (9, 11, 13))
    return None



def numero(valor, nombre, positivo=False):
    try:
        n = float(str(valor).strip().replace(",", "."))
        if not math.isnan(n) and not math.isinf(n) and (not positivo or n > 0):
            return n
    except (TypeError, ValueError):
        pass
    raise ValueError("{} · Escribe un número{}.".format(nombre, " positivo" if positivo else ""))


def medidas(p):
    if p["tipo"] == "caja":
        return p["dimensiones"]
    if p["tipo"] == "cilindro":
        return [p["radio"], p["longitud"]]
    return [p["radio"], p["largo_recto"], p["prof_cabeza"]]


def tabla(grid, campos, filas):
    import clr
    clr.AddReference("System.Data")
    from System.Data import DataTable
    from System import String
    datos = DataTable()
    for campo in campos.split():
        datos.Columns.Add(campo, String)
    for valores in filas:
        fila = datos.NewRow()
        for i, valor in enumerate(valores):
            fila[i] = "" if valor is None else u"{}".format(valor)
        datos.Rows.Add(fila)
    grid.ItemsSource = datos.DefaultView


def mostrar(w, i):
    w.indice = i
    v = w.variantes[i]
    w.escena.Content = None
    w.txtResumen.Text = "Tipo {} de {}   ·   Piezas {}   ·   Conectores {}".format(
        i + 1, len(w.variantes), len(v["geometria"]), len(v["conectores"]))
    tabla(w.dgPiezas, "Nombre Forma Eje Material X Y Z M1 M2 M3",
          ([p["id"], p["tipo"], p.get("eje"), p.get("material")] + list(p["origen"]) + list(medidas(p))
           for p in v["geometria"]))
    tabla(w.dgConectores, "Nombre Sistema X Y Z Diametro",
          ([c["id"], c.get("sistema")] + list(c["origen"]) + [c.get("diametro_mm")] for c in v["conectores"]))
    params = w.json_data["tipos"][i]["parametros"]
    tabla(w.dgTipos, "Parametro Valor", ((k, params[k]) for k in sorted(params)
                                       if not k.startswith("AF_Oferta_")))
    oferta = v.get("oferta", [])
    estados = {"ok": "Documentado", "NeedsInput": "Sin dato"}
    tabla(w.dgOferta, "Atributo Valor Pieza Estado Fuente Alcance Evidencia",
          ((e["nombre"], e["valor"], e["pieza"],
            "Aplicado" if e.get("aplicado") else estados.get(e["estado"], e["estado"].capitalize()),
            e["fuente"], e["alcance"], e["evidencia"]) for e in oferta))
    w.txtOferta.Text = ("Selecciona un atributo para ver la cita. Solo se colorean las piezas con RGB o HEX confirmado."
                        if oferta else "Sin características documentadas para este tipo. La paleta 3D es ilustrativa.")
    filas = []
    for k, valor in sorted(v.get("cotas", {}).items()):
        dato = v.get("evidencia", {}).get(k, {})
        filas.append([k, valor, dato.get("unidad"), dato.get("estado", "Por revisar"),
                      dato.get("fuente"), dato.get("evidencia")])
    tabla(w.dgCotas, "Campo Valor Unidad Estado Fuente Evidencia", filas)
    extra = (w.json_data.get("family_spec") or {}).get("extras", {})
    notas = ["Web · Por validar · {} {} {}".format(k, x.get("valor"), x.get("fuente"))
             for k, x in (extra.get("web") or {}).items()] if i == 0 else []
    if v.get("supuestos"):
        notas.append("Supuestos · " + ", ".join(v["supuestos"]))
    w.txtCotas.Text = "    ".join(notas) or "Selecciona una medida para ver su evidencia."


def filas(grid):
    if not grid.CommitEdit() or not grid.CommitEdit():
        raise ValueError("Corrige la celda antes de continuar.")
    return grid.ItemsSource.Table.Rows


def editar(v, tipo, piezas, conexiones, parametros):
    copia = dict(v, geometria=[dict(p) for p in v["geometria"]], conectores=[dict(c) for c in v["conectores"]])
    resultado = dict(tipo, parametros=dict(tipo["parametros"]))
    for p, fila in zip(copia["geometria"], piezas):
        p["origen"] = [numero(fila[k], p["id"] + " " + k) for k in "XYZ"]
        keys = ["M1", "M2", "M3"][:len(medidas(p))]
        valores = [numero(fila[k], p["id"] + " " + k, True) for k in keys]
        if p["tipo"] == "caja":
            p["dimensiones"] = valores
        elif p["tipo"] == "cilindro":
            if fila["M3"]:
                raise ValueError(p["id"] + " · Deja M3 en blanco para un cilindro.")
            p["radio"], p["longitud"] = valores
        else:
            p["radio"], p["largo_recto"], p["prof_cabeza"] = valores
        if fila["Material"] != (p.get("material") or ""):
            if p.get("rgb_ficha") or rgb_material(fila["Material"].strip()):
                raise ValueError("El color documentado se controla desde la ficha.")
            p["material"] = fila["Material"].strip()
    for c, fila in zip(copia["conectores"], conexiones):
        c["origen"] = [numero(fila[k], c["id"] + " " + k) for k in "XYZ"]
        if c.get("diametro_mm") is not None:
            c["diametro_mm"] = numero(fila["Diametro"], c["id"] + " diámetro", True)
        elif fila["Diametro"]:
            raise ValueError("El conector rectangular no admite diámetro.")
    for fila in parametros:
        k, valor = fila["Parametro"], fila["Valor"]
        previo = tipo["parametros"][k]
        if valor == (u"{}".format(previo) if previo is not None else ""):
            continue
        if isinstance(previo, (int, float, bool)) or k.lower().endswith("_mm"):
            raise ValueError(k + " · Modifica las medidas desde Cotas.")
        resultado["parametros"][k] = valor
    for bloque in ("geometria", "conectores"):
        for dato, original in zip(copia[bloque], v[bloque]):
            for campo in dato:
                if u"{}".format(dato[campo]) == u"{}".format(original.get(campo)):
                    dato[campo] = original.get(campo)
    if copia != v or resultado != tipo:
        copia["edicion_manual"] = True
    return copia, resultado


def aplicar(w):
    i = w.indice
    if i < 0:
        raise ValueError("Carga primero una familia.")
    v, tipo = w.variantes[i], w.json_data["tipos"][i]
    cambios = {}
    for fila in filas(w.dgCotas):
        k = fila["Campo"]
        antes = v["cotas"][k]
        if fila["Valor"] == (u"{}".format(antes) if antes is not None else ""):
            continue
        nuevo = numero(fila["Valor"], k, True)
        if antes != nuevo:
            cambios[k] = nuevo
    nueva, registro = editar(v, tipo, filas(w.dgPiezas), filas(w.dgConectores), filas(w.dgTipos))
    if cambios:
        if nueva.get("edicion_manual"):
            raise ValueError("Aplica las cotas antes de editar piezas, conectores o textos. Recarga el JSON para descartar los cambios.")
        nueva, registro = w.recalcular(v, tipo, cambios)
    w.variantes[i], w.json_data["tipos"][i] = nueva, registro
    w.json_data.update(geometria=w.variantes[0]["geometria"], conectores=w.variantes[0]["conectores"])
    if cambios:
        mostrar(w, i)


def visualizar(w, piezas):
    from System.Windows.Media import Int32Collection, SolidColorBrush, Color
    from System.Windows.Media.Media3D import (Point3DCollection, MeshGeometry3D, GeometryModel3D,
                                           Model3DGroup, DiffuseMaterial)
    grupo = Model3DGroup()
    colores = [(55, 113, 149), (173, 190, 199), (24, 146, 137), (201, 97, 52), (80, 98, 123)]
    materiales = {}
    for p in piezas:
        mesh = MeshGeometry3D()
        mesh.Positions = Point3DCollection.Parse(" ".join("%.7f,%.7f,%.7f" % tuple(x) for x in p["xyz"]))
        mesh.TriangleIndices = Int32Collection.Parse(" ".join("%d %d %d" % tuple(x) for x in p["caras"]))
        indice = materiales.setdefault(p["material"], len(materiales))
        color = Color.FromRgb(*(rgb_material(p["material"]) or colores[indice % len(colores)]))
        material = DiffuseMaterial(SolidColorBrush(color))
        modelo = GeometryModel3D(mesh, material)
        modelo.BackMaterial = material
        grupo.Children.Add(modelo)
    grupo.Freeze()
    w.escena.Content = grupo
    w.tab3d.IsSelected = True
    orbitar(w)


def orbitar(w):
    from System.Windows.Media.Media3D import Point3D, Vector3D
    if w.escena.Content is None:
        return
    b = w.escena.Content.Bounds
    a = math.radians(w.giro.Value)
    radio = math.sqrt(b.SizeX**2 + b.SizeY**2 + b.SizeZ**2)
    dx, dy, dz = 2*radio*math.sin(a), -2*radio*math.cos(a), 1.25*radio
    cam = w.visor.Camera
    cam.Position = Point3D(b.X+b.SizeX/2+dx, b.Y+b.SizeY/2+dy, b.Z+b.SizeZ/2+dz)
    cam.LookDirection = Vector3D(-dx, -dy, -dz)
    ancho, alto = w.visor.ActualWidth, w.visor.ActualHeight
    proporcion = max(1.45, ancho / alto) if alto > 0 else 1.45
    cam.Width = proporcion * radio / w.zoom.Value
