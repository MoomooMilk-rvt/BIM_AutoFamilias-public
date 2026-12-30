"""Ensayo aislado de AutoFamilias con pyRevit CLI. Usa sólo los ejemplos del paquete."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "BIM_AutoFamilias"
MOTOR = BASE / "motor_py3"
CASOS_MANUALES = MOTOR / "tests/revit_manual"


def preparar(carpeta):
    sys.path[:0] = [str(MOTOR), str(MOTOR / "tests")]
    from test_catalogo_variantes import CASOS, ficha, generar

    ejemplos = carpeta / "ejemplos"
    ejemplos.mkdir()
    for equipo in CASOS:
        destino = ejemplos / (equipo + ".json")
        destino.write_text(json.dumps(generar(ficha(equipo)), ensure_ascii=False), encoding="utf8")
    return sorted([f.stem for f in CASOS_MANUALES.glob("*.json")] + list(CASOS))


def resumen(carpeta, esperados):
    log = (carpeta / "estado.txt").read_text(encoding="utf-8-sig").splitlines()
    if not log or log[-1] != "FIN" or "Edición W verificada" not in log:
        raise ValueError("Ejecución incompleta. Revisa estado.txt y el diario de Revit.")
    filas = []
    for caso in esperados:
        control = carpeta / (caso + ".rfa.control.json")
        if not control.exists() or not (carpeta / (caso + ".rfa")).is_file():
            raise ValueError(f"Sin archivo y control de reapertura para {caso}.")
        tipos = json.loads(control.read_text(encoding="utf-8-sig"))
        previo = json.loads((carpeta / (caso + ".qa.json")).read_text(encoding="utf-8-sig"))
        if not tipos or f"OK {caso} {len(tipos)}" not in log:
            raise ValueError(f"Inconsistencia en el número de tipos de {caso}.")
        antes = [(t["nombre"], t["piezas_esperadas"], len(t["puertos"])) for t in previo["tipos"]]
        despues = [(t["nombre"], t["solidos"], t["puertos"]) for t in reversed(tipos)]
        if antes != despues:
            raise ValueError(f"El control anterior y posterior al guardado difiere en {caso}.")
        filas.append(dict(caso=caso, tipos=len(tipos), solidos=sum(x[1] for x in despues),
                          puertos=sum(x[2] for x in despues)))
    return dict(revit=log[0], familias=len(filas), casos=filas,
                **{k: sum(fila[k] for fila in filas) for k in ("tipos", "solidos", "puertos")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=[str(y) for y in range(2023, 2028)])
    args = parser.parse_args()
    carpeta = Path(tempfile.mkdtemp(prefix="QA_", dir=crear_salidas()))
    print(f"Resultados en {carpeta}", flush=True)
    esperados = preparar(carpeta)
    modelos = carpeta / "lista_vacia.txt"
    modelos.touch()
    entorno = dict(os.environ, AF_QA_ROOT=str(BASE), AF_QA_OUT=str(carpeta))
    subprocess.run(["pyrevit", "run", str(RAIZ / "qa/validar_en_revit.py"),
                    f"--models={modelos}", f"--revit={args.version}"], env=entorno, check=True)
    resultados = list(carpeta.glob(f"AutoFamilias_{args.version}_*"))
    if len(resultados) != 1:
        raise RuntimeError("Revit no completó la ejecución. Comprueba pyrevit attached.")
    informe = resumen(resultados[0], esperados)
    (carpeta / "resumen.json").write_text(json.dumps(informe, indent=2), encoding="utf8")
    print(informe)


def crear_salidas():
    ruta = BASE / "salidas"
    ruta.mkdir(exist_ok=True)
    return ruta


if __name__ == "__main__":
    main()
