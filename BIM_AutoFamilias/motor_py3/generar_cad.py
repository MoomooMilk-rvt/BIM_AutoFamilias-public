import sys
import math
import json
import cadquery as cq

from config_app import SALIDA_JSON as JSON_PATH, STEP_PATH, STL_PATH


def crear_caja(p: dict) -> cq.Workplane:
    ox, oy, oz = [float(v) for v in p["origen"]]
    lx, ly, lz = [float(v) for v in p["dimensiones"]]
    return cq.Workplane("XY").box(lx, ly, lz).translate((ox, oy, oz))


def crear_cilindro(p: dict) -> cq.Workplane:
    ox, oy, oz = [float(v) for v in p["origen"]]
    r = float(p["radio"])
    l = float(p["longitud"])
    eje = (p.get("eje") or "Z").upper()

    # extrude(l, both=True) crea longitud 2*l; usamos l/2.0
    sol = cq.Workplane("XY").circle(r).extrude(l / 2.0, both=True)

    if eje == "X":
        sol = sol.rotate((0, 0, 0), (0, 1, 0), 90)
    elif eje == "Y":
        sol = sol.rotate((0, 0, 0), (1, 0, 0), 90)

    return sol.translate((ox, oy, oz))


def crear_tanque_revolucion(p: dict, pasos_tapa: int = 24) -> cq.Workplane:
    ox, oy, oz = [float(v) for v in p["origen"]]
    r = float(p["radio"])
    lr = float(p["largo_recto"])
    pc = float(p["prof_cabeza"])
    eje = (p.get("eje") or "X").upper()
    half_lr = lr / 2.0

    # Perfil 2D en plano XY (eje de revolución = eje X)
    # Tapa derecha (de +half_lr+pc hasta +half_lr)
    pts = []
    for i in range(pasos_tapa + 1):
        ang = (math.pi / 2.0) * (i / float(pasos_tapa))
        x = half_lr + pc * math.cos(ang)
        y = r * math.sin(ang)
        pts.append((x, y))

    # Tapa izquierda (de -half_lr hasta -half_lr-pc)
    for i in range(pasos_tapa + 1):
        ang = (math.pi / 2.0) + (math.pi / 2.0) * (i / float(pasos_tapa))
        x = -half_lr + pc * math.cos(ang)
        y = r * math.sin(ang)
        pts.append((x, 0.0 if i == pasos_tapa else y))

    # Cerrar perfil sobre el eje X
    sol = (
        cq.Workplane("XY")
        .polyline(pts)
        .close()
        .revolve(360, (0, 0, 0), (1, 0, 0))
    )

    if eje == "Y":
        sol = sol.rotate((0, 0, 0), (0, 0, 1), 90)
    elif eje == "Z":
        sol = sol.rotate((0, 0, 0), (0, 1, 0), -90)

    return sol.translate((ox, oy, oz))


def piezas_solidas(geometria):
    fabricas = {"caja": crear_caja, "cilindro": crear_cilindro, "tanque_revolucion": crear_tanque_revolucion}
    for pieza in geometria:
        try:
            sol = fabricas[pieza["tipo"]](pieza)
            if not sol.val().isValid() or sol.val().Volume() <= 0:
                raise ValueError("Volumen no válido")
        except Exception as exc:
            raise ValueError(f"No se pudo construir {pieza['id']}. Revisa las medidas.") from exc
        yield pieza, sol


def mallar(geometria):
    piezas = []
    for pieza, sol in piezas_solidas(geometria):
        puntos, caras = sol.val().tessellate(0.15, 0.16)
        if not caras:
            raise ValueError(f"Sin triángulos en {pieza['id']}")
        piezas.append({"id": pieza["id"], "material": pieza.get("material"),
                       "xyz": [p.toTuple() for p in puntos], "caras": caras})
    return piezas


def main():
    ruta = JSON_PATH.with_name("modelo_cad.json") if "--edicion" in sys.argv else JSON_PATH
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo JSON: {ruta}")
    data = json.loads(ruta.read_text(encoding="utf-8-sig"))
    geometria = data.get("geometria", [])
    if not geometria:
        raise ValueError("El JSON no contiene piezas en 'geometria'.")
    if "--vista" in sys.argv or "--ifc" in sys.argv:
        malla = mallar(geometria)
        if "--ifc" in sys.argv:
            from exportar_ifc import exportar
            exportar(data, malla, ruta.with_name("propuesta.ifc"))
        else:
            ruta.with_name("malla.json").write_text(json.dumps(malla, allow_nan=False), encoding="utf-8")
        return
    ensamblaje = cq.Assembly()
    solidos = []
    for pieza, sol in piezas_solidas(geometria):
        ensamblaje.add(sol, name=pieza["id"])
        solidos.append(sol.val())

    if len(solidos) != len(geometria):
        raise RuntimeError("Hay piezas sin construir. Revisa las medidas antes de exportar.")

    STEP_PATH.parent.mkdir(parents=True, exist_ok=True)
    ensamblaje.export(str(STEP_PATH))

    compuesto = cq.Compound.makeCompound(solidos)
    cq.exporters.export(compuesto, str(STL_PATH))

    print(f"OK -> {len(solidos)} pieza(s) exportadas:")
    print(f"  STEP: {STEP_PATH}")
    print(f"  STL : {STL_PATH}")


if __name__ == "__main__":
    main()
