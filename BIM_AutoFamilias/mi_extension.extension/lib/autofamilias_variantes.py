# -*- coding: utf-8 -*-
"""Preparación de geometría paramétrica de catálogo y QA del documento de familia."""
from __future__ import unicode_literals

import json
import math

from autofamilias_logica import funcionales


def agrupar(variantes):
    """Reutiliza cuerpos idénticos y conserva la pertenencia a cada tipo."""
    grupos = {}
    orden = []
    for i, variante in enumerate(variantes):
        vistos = set()
        for pieza in variante["geometria"]:
            if pieza["id"] in vistos:
                raise ValueError("Pieza repetida en " + variante["nombre"])
            vistos.add(pieza["id"])
            firma = json.dumps(pieza, sort_keys=True, ensure_ascii=False)
            if firma not in grupos:
                grupos[firma] = (pieza, [])
                orden.append(firma)
            grupos[firma][1].append(i)
        if not vistos:
            raise ValueError("Falta geometría en " + variante["nombre"])
    return [grupos[f] for f in orden]


def agrupar_puertos(variantes):
    salida = {}
    for i, variante in enumerate(variantes):
        vistos = set()
        for con in funcionales(variante.get("conectores")):
            clave = con["id"]
            if clave in vistos:
                raise ValueError("Conector repetido en " + variante["nombre"])
            vistos.add(clave)
            grupo = salida.setdefault(clave, [])
            if grupo and any(grupo[0].get(k) != con.get(k) for k in ("disciplina", "sistema", "direccion")):
                raise ValueError("Cambia el dominio, sistema o dirección de " + clave + ". Separa las familias.")
            for campo in ("origen", "direccion"):
                if len(con.get(campo, [])) != 3 or not all(
                        not math.isnan(float(v)) and not math.isinf(float(v)) for v in con[campo]):
                    raise ValueError("Revisa " + campo + " en " + clave)
            if not any(con["direccion"]):
                raise ValueError("Falta dirección en " + clave)
            grupo.append(con)
        if vistos != set(salida) or any(len(g) != i + 1 for g in salida.values()):
            raise ValueError("Los tipos requieren los mismos puertos. Revisa " + variante["nombre"])
    return salida


def condicion(indices):
    terminos = ["AF_Indice = {}".format(i + 1) for i in indices]
    return terminos[0] if len(terminos) == 1 else "or({})".format(", ".join(terminos))


def formula_mm(valores):
    def longitud(valor):
        return "{:.6f} mm".format(valor)
    formula = longitud(valores[-1])
    for i in reversed(range(len(valores) - 1)):
        formula = "if(AF_Indice = {}, {}, {})".format(i + 1, longitud(valores[i]), formula)
    return formula


def alojamiento(conector):
    """Cara plana centrada en el puerto. El soporte es auxiliar e invisible."""
    direccion = conector["direccion"]
    if sorted(abs(x) for x in direccion) != [0, 0, 1]:
        raise ValueError("Se requiere un eje ortogonal para " + conector["id"])
    return {"id": "AF_" + conector["id"], "tipo": "caja", "dimensiones": [4., 4., 4.],
            "origen": [x - 2. * n for x, n in zip(conector["origen"], direccion)]}


def _asociar(fm, parametro, destino):
    if parametro is None or not fm.CanElementParameterBeAssociated(parametro):
        raise ValueError("Revit no permite asociar " + destino.Definition.Name)
    fm.AssociateElementParameterToFamilyParameter(parametro, destino)


def _parametro(fm, nombre, spec, formula):
    from Autodesk.Revit.DB import GroupTypeId
    fp = fm.AddParameter(nombre, GroupTypeId.Geometry, spec, False)
    fm.SetFormula(fp, formula)
    return fp


def _vista_planta(doc):
    from Autodesk.Revit.DB import FilteredElementCollector, View, ViewType
    for vista in FilteredElementCollector(doc).OfClass(View):
        if not vista.IsTemplate and vista.ViewType == ViewType.FloorPlan:
            return vista
    raise ValueError("La plantilla necesita una vista de planta para alinear las piezas.")


def _extremos(piezas, eje, signo):
    return [p["origen"][eje] + signo * p["dimensiones"][eje] / 2.0 for p in piezas]


def _restringir_caja(doc, elemento, piezas, nombre, cara):
    """Acota las caras X/Y desde un plano fijo y asocia los extremos Z al boceto."""
    from Autodesk.Revit.DB import XYZ, ReferenceArray, Line, SpecTypeId, BuiltInParameter
    fm = doc.FamilyManager
    crear = doc.FamilyCreate
    vista = _vista_planta(doc)
    for eje in (0, 1):
        lado = "XY"[eje]

        def punto(mm, transversal):
            x, y = mm / 304.8, transversal
            return XYZ(x, y, 0.) if eje == 0 else XYZ(y, x, 0.)

        def plano(mm, etiqueta):
            ref = crear.NewReferencePlane(punto(mm, -1.), punto(mm, 1.), XYZ.BasisZ, vista)
            ref.Name = nombre + "_" + lado + etiqueta
            return ref

        base = min(_extremos(piezas, eje, -1)) - 25.0
        fijo = None
        for signo in (-1, 1):
            valores = _extremos(piezas, eje, signo)
            etiqueta = "_min" if signo < 0 else "_max"
            constante = len(set(valores)) == 1
            if not constante and fijo is None:
                fijo = plano(base, "_base")
                fijo.Pinned = True
            ref = plano(valores[0], etiqueta)
            if constante:
                ref.Pinned = True
            doc.Regenerate()
            direccion = XYZ(signo, 0, 0) if eje == 0 else XYZ(0, signo, 0)
            superficie = cara({"pieza": elemento}, "", punto(valores[0], 0.), direccion)
            if superficie is None:
                raise ValueError("No se encontró la cara de " + ref.Name)
            crear.NewAlignment(vista, ref.GetReference(), superficie.Reference)
            if constante:
                continue
            refs = ReferenceArray()
            refs.Append(fijo.GetReference())
            refs.Append(ref.GetReference())
            linea = Line.CreateBound(punto(base, signo), punto(valores[0], signo))
            cota = crear.NewLinearDimension(vista, linea, refs)
            cota.FamilyLabel = _parametro(fm, ref.Name + "_mm", SpecTypeId.Length,
                                           formula_mm([v - base for v in valores]))

    inicio = _extremos(piezas, 2, -1)[0]
    for signo, bip, sufijo in ((-1, BuiltInParameter.EXTRUSION_START_PARAM, "inicio"),
                               (1, BuiltInParameter.EXTRUSION_END_PARAM, "fin")):
        valores = [v - inicio for v in _extremos(piezas, 2, signo)]
        if len(set(valores)) > 1:
            destino = _parametro(fm, nombre + "_" + sufijo, SpecTypeId.Length, formula_mm(valores))
            _asociar(fm, elemento.get_Parameter(bip), destino)


def separar_materiales(variantes):
    """Evita duplicar o desplazar un sólido solo porque cambia de color."""
    grupos = {}
    for v in variantes:
        for p in v["geometria"]:
            grupos.setdefault(p["id"], []).append(p)
    materiales = {pid: [p.get("material") for p in grupo] for pid, grupo in grupos.items()
                  if len(grupo) == len(variantes) and any(p.get("rgb_ficha") for p in grupo)
                  and len(set(p.get("material") for p in grupo)) > 1}

    def perfil(p):
        if p["id"] not in materiales:
            return p
        copia = dict(p, material=materiales[p["id"]][0])
        copia.pop("material_base", None)
        copia.pop("rgb_ficha", None)
        return copia

    return [dict(v, geometria=[perfil(p) for p in v["geometria"]]) for v in variantes], materiales


def crear_variantes(doc, variantes, crear, caja, cara, material):
    from Autodesk.Revit.DB import BuiltInParameter, SpecTypeId
    fm = doc.FamilyManager
    variantes, materiales = separar_materiales(variantes)
    por_tipo = {}
    if materiales:
        from Autodesk.Revit.DB import GroupTypeId
        tipos = {t.Name: t for t in fm.Types}
        inicial = fm.CurrentType
        for pid, nombres in sorted(materiales.items()):
            fp = fm.AddParameter("AF_Mat_" + pid, GroupTypeId.Data, SpecTypeId.Reference.Material, False)
            for v, nombre in zip(variantes, nombres):
                fm.CurrentType = tipos[v["nombre"]]
                fm.Set(fp, material(doc, nombre))
            por_tipo[pid] = fp
        fm.CurrentType = inicial
    controles = {}
    elementos = {}
    cajas = {}
    for variante in variantes:
        for pieza in variante["geometria"]:
            if pieza["tipo"] == "caja":
                cajas.setdefault(pieza["id"], []).append(pieza)
    dinamicas = set(k for k, grupo in cajas.items()
                    if len(grupo) == len(variantes) and len(set(p.get("material") for p in grupo)) == 1
                    and len(set(str((p["origen"], p["dimensiones"])) for p in grupo)) > 1)
    # Crea los perfiles antes de introducir referencias móviles. De otro modo Revit
    # puede acotar automáticamente un cilindro a un plano de otra pieza.
    restricciones = []
    for n, (pieza, indices) in enumerate(agrupar(variantes)):
        pid = pieza["id"]
        if pid in dinamicas and 0 not in indices:
            continue
        elemento = crear(doc, [pieza], len(variantes) > 1)[pid]
        if pid in por_tipo:
            _asociar(fm, elemento.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM), por_tipo[pid])
        if 0 in indices:
            elementos[pid] = elemento
        if pid in dinamicas:
            restricciones.append((elemento, cajas[pid], "AF_C{}".format(n)))
        elif len(indices) < len(variantes):
            clave = tuple(indices)
            if clave not in controles:
                controles[clave] = _parametro(fm, "AF_Visible_{}".format(len(controles) + 1),
                                               SpecTypeId.Boolean.YesNo, condicion(indices))
            _asociar(fm, elemento.get_Parameter(BuiltInParameter.IS_VISIBLE_PARAM), controles[clave])

    soportes = {}
    for n, (cid, grupo) in enumerate(sorted(agrupar_puertos(variantes).items())):
        if len(variantes) == 1:
            continue
        piezas = [alojamiento(c) for c in grupo]
        elemento = caja(doc, piezas[0])
        restricciones.append((elemento, piezas, "AF_P{}".format(n)))
        soportes[cid] = elemento
    doc.Regenerate()
    for elemento, piezas, nombre in restricciones:
        _restringir_caja(doc, elemento, piezas, nombre, cara)
    doc.Regenerate()
    return elementos, controles, soportes


def ocultar_soportes(soportes):
    from Autodesk.Revit.DB import BuiltInParameter
    for soporte in soportes.values():
        visible = soporte.get_Parameter(BuiltInParameter.IS_VISIBLE_PARAM)
        if visible is None or visible.IsReadOnly:
            raise ValueError("No se pudo ocultar el soporte de un conector.")
        visible.Set(0)


def nombre_diametro(cid):
    return {"succion": "Succion_mm", "descarga": "Descarga_mm", "succion_cabezal": "Succion_mm",
                 "descarga_cabezal": "Descarga_mm", "entrada": "Entrada_mm", "salida": "Salida_mm",
                 "salida_gas": "salida_gas_mm", "conexion_agua": "agua_mm", "drenaje_tablero": "drenaje_mm"}.get(cid)


def vincular_diametro(fm, elemento, cid, diametro, asociar):
    from Autodesk.Revit.DB import BuiltInParameter, GroupTypeId, SpecTypeId
    nombre = nombre_diametro(cid)
    destino = fm.get_Parameter(nombre) if asociar and nombre else None
    opciones = ((BuiltInParameter.CONNECTOR_DIAMETER, 1.), (BuiltInParameter.CONNECTOR_RADIUS, 2.))
    for clave, factor in opciones:
        campo = elemento.get_Parameter(clave)
        if campo is None or campo.IsReadOnly:
            continue
        if destino is not None and not fm.CanElementParameterBeAssociated(campo):
            continue
        campo.Set(diametro / (304.8 * factor))
        if destino is not None:
            if factor == 2.:
                destino = fm.AddParameter("AF_Radio_" + cid, GroupTypeId.Geometry, SpecTypeId.Length, False)
                fm.SetFormula(destino, nombre + " / 2")
            fm.AssociateElementParameterToFamilyParameter(campo, destino)
        return
    raise ValueError("Revisa el parámetro de diámetro del conector " + cid)


def preparar_puertos(tipos, variantes):
    for cid, grupo in agrupar_puertos(variantes).items():
        clave = nombre_diametro(cid)
        if clave:
            for tipo, puerto in zip(tipos, grupo):
                d = puerto.get("diametro_mm")
                if not d or d <= 0:
                    raise ValueError("Falta diámetro en " + cid)
                tipo["parametros"][clave] = d


def limites_caja(elemento):
    """Las aristas del sólido excluyen el plano del boceto y los controles de edición."""
    from Autodesk.Revit.DB import Options, Solid
    puntos = []
    for solido in elemento.get_Geometry(Options()):
        if isinstance(solido, Solid) and solido.Volume > 0:
            for arista in solido.Edges:
                curva = arista.AsCurve()
                for extremo in (0, 1):
                    p = curva.GetEndPoint(extremo)
                    puntos.append((p.X, p.Y, p.Z))
    if not puntos:
        raise ValueError("No se pudo medir el sólido de la caja.")
    medidas, centro = [], []
    for valores in zip(*puntos):
        medidas.append((max(valores) - min(valores)) * 304.8)
        centro.append((max(valores) + min(valores)) * 152.4)
    return medidas, centro


def revisar_tipos(doc, variantes, controles, puertos, elementos):
    """Comprueba el resultado regenerado antes de confirmar la transacción."""
    fm = doc.FamilyManager
    inicial = fm.CurrentType
    tipos = {t.Name: t for t in fm.Types}
    variantes, _ = separar_materiales(variantes)
    resultado = []
    for i, variante in enumerate(variantes):
        nombre = variante["nombre"]
        actual = tipos[nombre]
        fm.CurrentType = actual
        doc.Regenerate()
        for indices, fp in controles.items():
            if actual.AsInteger(fp) != int(i in indices):
                raise ValueError("La visibilidad no corresponde al tipo " + nombre)
        cajas = []
        for pieza in variante["geometria"]:
            if pieza["tipo"] != "caja" or pieza["id"] not in elementos:
                continue
            if not all(any(p["id"] == pieza["id"] and p["tipo"] == "caja"
                           and p.get("material") == pieza.get("material") for p in v["geometria"])
                       for v in variantes):
                continue
            medidas, centro = limites_caja(elementos[pieza["id"]])
            for eje, x, y in zip(("Lx", "Ly", "Lz", "X", "Y", "Z"), medidas + centro,
                                 pieza["dimensiones"] + pieza["origen"]):
                if abs(x - y) > 0.5:
                    raise ValueError("{} en {} · {} medido {:.2f} mm, esperado {:.2f} mm.".format(
                        pieza["id"], nombre, eje, x, y))
            cajas.append({"id": pieza["id"], "dimensiones_mm": medidas, "centro_mm": centro})
        datos = []
        for con in funcionales(variante.get("conectores")):
            puerto = puertos[con["id"]]
            pos = puerto.Origin
            xyz = [v * 304.8 for v in (pos.X, pos.Y, pos.Z)]
            error = max(abs(a - b) for a, b in zip(xyz, con["origen"]))
            if error > 0.5:
                raise ValueError("El puerto {} de {} se desvía {:.2f} mm.".format(con["id"], nombre, error))
            eje = puerto.CoordinateSystem.BasisZ
            if any(abs(x - y) > 0.001 for x, y in zip((eje.X, eje.Y, eje.Z), con["direccion"])):
                raise ValueError("Revisa la dirección del puerto " + con["id"])
            dato = {"id": con["id"], "dominio": str(puerto.Domain), "origen_mm": xyz}
            if con.get("diametro_mm"):
                from Autodesk.Revit.DB import BuiltInParameter
                radio = puerto.get_Parameter(BuiltInParameter.CONNECTOR_RADIUS)
                diametro = (radio.AsDouble() * 2 if radio else
                            puerto.get_Parameter(BuiltInParameter.CONNECTOR_DIAMETER).AsDouble()) * 304.8
                if abs(diametro - con["diametro_mm"]) > 0.1:
                    raise ValueError("Revisa el diámetro del puerto " + con["id"])
                dato["diametro_mm"] = diametro
            datos.append(dato)
        resultado.append({"nombre": nombre, "piezas_esperadas": len(variante["geometria"]), "puertos": datos, "cajas_medidas": cajas})
    fm.CurrentType = inicial
    doc.Regenerate()
    return {"categoria": doc.OwnerFamily.FamilyCategory.Name, "tipos": resultado}


def categoria_y_parametros(doc, categoria, tipos, archivo):
    from Autodesk.Revit.DB import ElementId, BuiltInCategory, GroupTypeId, BuiltInParameter, PartType
    categorias = {"Mechanical Equipment": "OST_MechanicalEquipment", "Pipe Accessories": "OST_PipeAccessory",
                  "Electrical Equipment": "OST_ElectricalEquipment", "Generic Models": "OST_GenericModel",
                  "Generic Model": "OST_GenericModel"}
    if categoria in categorias:
        destino = ElementId(getattr(BuiltInCategory, categorias[categoria]))
        if not doc.OwnerFamily.FamilyCategoryId.Equals(destino):
            doc.OwnerFamily.FamilyCategoryId = destino
        if not doc.OwnerFamily.FamilyCategoryId.Equals(destino):
            raise ValueError("Revisa la categoría de la plantilla para " + categoria)
    if categoria == "Pipe Accessories":
        parte = doc.OwnerFamily.get_Parameter(BuiltInParameter.FAMILY_CONTENT_PART_TYPE)
        if parte and not parte.IsReadOnly:
            parte.Set(int(PartType.ValveNormal))
    compartidos = ("Fabricante", "Modelo", "Capacidad_Litros", "Tara_kg",
                   "Diametro_A_mm", "Longitud_B_mm", "Altura_C_mm", "Succion_mm", "Descarga_mm")
    necesarios = set(k for t in tipos for k in t["parametros"] if k in compartidos)
    if not necesarios:
        return
    app = doc.Application
    previo = app.SharedParametersFilename
    try:
        app.SharedParametersFilename = archivo
        definiciones = app.OpenSharedParameterFile().Groups.get_Item("AutoFamilias").Definitions
        fm = doc.FamilyManager
        for nombre in sorted(necesarios):
            definicion = definiciones.get_Item(nombre)
            existente = fm.get_Parameter(nombre)
            if existente is not None:
                nativos = {"Fabricante": BuiltInParameter.ALL_MODEL_MANUFACTURER,
                           "Modelo": BuiltInParameter.ALL_MODEL_MODEL}
                if nombre in nativos and existente.Id.Equals(ElementId(nativos[nombre])):
                    continue
                if not existente.IsShared or existente.GUID != definicion.GUID:
                    raise ValueError("Parámetro incompatible en la plantilla. Revisa " + nombre)
            else:
                grupo = GroupTypeId.Geometry if nombre.endswith("_mm") else GroupTypeId.Data
                fm.AddParameter(definicion, grupo, False)
    finally:
        app.SharedParametersFilename = previo
