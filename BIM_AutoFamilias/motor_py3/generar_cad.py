import math
import json
from pathlib import Path
import cadquery as cq

BASE_DIR = Path(r"C:\BIM_AutoFamilias")
JSON_PATH = BASE_DIR / "salidas" / "ultimo_modelo.json"
STEP_PATH = BASE_DIR / "salidas" / "solido_temp.step"
STL_PATH = BASE_DIR / "salidas" / "solido_temp.stl"


def crear_caja(p: dict) -> cq.Workplane:
    ox, oy, oz = [float(v) for v in p["origen"]]
    lx, ly, lz = [float(v) for v in p["dimensiones"]]
    return cq.Workplane("XY").box(lx, ly, lz).translate((ox, oy, oz))


def crear_cilindro(p: dict) -> cq.Workplane:
    ox, oy, oz = [float(v) for v in p["origen"]]
    r = float(p["radio"])
    l = float(p["longitud"])
    eje = (p.get("eje") or "Z").upper()

    sol = cq.Workplane("XY").circle(r).extrude(l, both=True)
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
    for i in range(1, pasos_tapa + 1):
        ang = (math.pi / 2.0) + (math.pi / 2.0) * (i / float(pasos_tapa))
        x = -half_lr + pc * math.cos(ang)
        y = r * math.sin(ang)
        pts.append((x, max(y, 0.0)))

    # Cerrar perfil sobre el eje X
    sol = (
        cq.Workplane("XY")
        .moveTo(pts[0][0], 0.0)
        .polyline(pts)
        .lineTo(pts[-1][0], 0.0)
        .close()
        .revolve(360, (0, 0, 0), (1, 0, 0))
    )

    if eje == "Y":
        sol = sol.rotate((0, 0, 0), (0, 0, 1), 90)
    elif eje == "Z":
        sol = sol.rotate((0, 0, 0), (0, 1, 0), -90)

    return sol.translate((ox, oy, oz))


def main():
    if not JSON_PATH.exists():
        raise FileNotFoundError(f"No existe el archivo JSON: {JSON_PATH}")

    data = json.loads(JSON_PATH.read_text(encoding="utf-8-sig"))
    geometria = data.get("geometria", [])
    if not geometria:
        raise ValueError("El JSON no contiene piezas en 'geometria'.")

    ensamblaje = cq.Assembly()
    solidos = []

    for p in geometria:
        pid = p.get("id", "pieza")
        tipo = (p.get("tipo") or "caja").lower()
        try:
            if tipo == "caja":
                sol = crear_caja(p)
            elif tipo == "cilindro":
                sol = crear_cilindro(p)
            elif tipo == "tanque_revolucion":
                sol = crear_tanque_revolucion(p)
            else:
                print(f"Aviso: tipo no soportado '{tipo}' en pieza '{pid}', se omite.")
                continue

            ensamblaje.add(sol, name=pid)
            solidos.append(sol.val())
        except Exception as e:
            print(f"Error creando pieza '{pid}' ({tipo}): {e}")

    if not solidos:
        raise RuntimeError("No se pudo generar ningún sólido 3D.")

    STEP_PATH.parent.mkdir(parents=True, exist_ok=True)
    ensamblaje.save(str(STEP_PATH))

    compuesto = cq.Compound.makeCompound(solidos)
    cq.exporters.export(compuesto, str(STL_PATH))

    print(f"OK -> {len(solidos)} pieza(s) exportadas:")
    print(f"  STEP: {STEP_PATH}")
    print(f"  STL : {STL_PATH}")


if __name__ == "__main__":
    main()
