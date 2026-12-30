"""Entrega de una variante en IFC4, con coordenadas locales en milímetros."""
import ifcopenshell
from ifcopenshell.guid import new as guid

CLASES = {
    "tanque_gas_estacionario": "IfcTank",
    "tablero_control": "IfcElectricDistributionBoard",
    "cortina_aire": "IfcUnitaryEquipment",
    "valvula_expansion_termostatica": "IfcValve",
}


def exportar(modelo, malla, archivo):
    if not malla:
        raise ValueError("Faltan sólidos para exportar.")
    f = ifcopenshell.file(schema="IFC4")
    crear = f.create_entity
    meta = modelo.get("metadata") or {}
    equipo = meta.get("tipo_equipo") or (modelo.get("family_spec") or {}).get("tipo_equipo") or ""
    tipo = modelo["tipos"][0]

    def punto(valores):
        return crear("IfcCartesianPoint", Coordinates=tuple(map(float, valores)))

    def eje(xyz=(0, 0, 0), normal=(0, 0, 1)):
        referencia = (0., 1., 0.) if abs(normal[0]) > 0.99 else (1., 0., 0.)
        return crear("IfcAxis2Placement3D", Location=punto(xyz),
                     Axis=crear("IfcDirection", DirectionRatios=tuple(map(float, normal))),
                     RefDirection=crear("IfcDirection", DirectionRatios=referencia))

    def ubicacion(padre=None, **kwargs):
        return crear("IfcLocalPlacement", PlacementRelTo=padre, RelativePlacement=eje(**kwargs))

    contexto = crear("IfcGeometricRepresentationContext", ContextType="Model",
                     CoordinateSpaceDimension=3, Precision=0.001, WorldCoordinateSystem=eje())
    unidad = crear("IfcSIUnit", UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
    proyecto = crear("IfcProject", GlobalId=guid(), Name="AutoFamilias",
                     RepresentationContexts=[contexto], UnitsInContext=crear("IfcUnitAssignment", Units=[unidad]))
    edificio = crear("IfcBuilding", GlobalId=guid(), Name="Referencia local", ObjectPlacement=ubicacion())
    crear("IfcRelAggregates", GlobalId=guid(), RelatingObject=proyecto, RelatedObjects=[edificio])
    items = []
    for pieza in malla:
        puntos = crear("IfcCartesianPointList3D", CoordList=pieza["xyz"])
        indices = [[int(v) + 1 for v in cara] for cara in pieza["caras"]]
        items.append(crear("IfcTriangulatedFaceSet", Coordinates=puntos, CoordIndex=indices))
    forma = crear("IfcShapeRepresentation", ContextOfItems=contexto, RepresentationIdentifier="Body",
                  RepresentationType="Tessellation", Items=items)
    clase = "IfcPump" if equipo.startswith("bomba_") else CLASES.get(equipo, "IfcBuildingElementProxy")
    producto = crear(clase, GlobalId=guid(), Name=tipo["nombre"], ObjectType=meta.get("nombre_familia"),
                     ObjectPlacement=ubicacion(edificio.ObjectPlacement),
                     Representation=crear("IfcProductDefinitionShape", Representations=[forma]))
    crear("IfcRelContainedInSpatialStructure", GlobalId=guid(), RelatedElements=[producto],
          RelatingStructure=edificio)

    def propiedades(entidad, nombre, valores):
        props = []
        for k, v in valores.items():
            if v is None or v == "":
                continue
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                unidad = "IfcLengthMeasure" if k.lower().endswith("_mm") else "IfcReal"
                dato = crear(unidad, float(v))
            else:
                dato = crear("IfcText", str(v))
            props.append(crear("IfcPropertySingleValue", Name=k, NominalValue=dato))
        if props:
            grupo = crear("IfcPropertySet", GlobalId=guid(), Name=nombre, HasProperties=props)
            crear("IfcRelDefinesByProperties", GlobalId=guid(), RelatedObjects=[entidad],
                  RelatingPropertyDefinition=grupo)

    propiedades(producto, "AutoFamilias_Tipo", tipo["parametros"])
    puertos = []
    for con in modelo.get("conectores", []):
        dominio = (con.get("disciplina") or con.get("tipo") or "").lower()
        if dominio not in ("piping", "pipe", "hvac", "duct", "ducto"):
            continue
        puerto = crear("IfcDistributionPort", GlobalId=guid(), Name=con["id"],
                       PredefinedType="PIPE" if dominio in ("piping", "pipe") else "DUCT",
                       ObjectPlacement=ubicacion(producto.ObjectPlacement, xyz=con["origen"], normal=con["direccion"]))
        propiedades(puerto, "AutoFamilias_Conexion", {k: con.get(k) for k in
                    ("diametro_mm", "ancho_mm", "alto_mm", "sistema")})
        puertos.append(puerto)
    if puertos:
        crear("IfcRelNests", GlobalId=guid(), RelatingObject=producto, RelatedObjects=puertos)
    f.write(str(archivo))
    control = ifcopenshell.open(str(archivo))
    if len(control.by_type("IfcTriangulatedFaceSet")) != len(malla) or len(control.by_type("IfcDistributionPort")) != len(puertos):
        raise ValueError("El archivo IFC no conserva todos los sólidos y puertos.")
