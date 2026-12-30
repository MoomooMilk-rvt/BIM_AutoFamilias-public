"""Compara medidas con verdad de campo local. Nunca solicita inferencia."""
from pathlib import Path
from math import isclose
import json
import sys


def evaluar(esperados, spec):
    if not esperados:
        raise ValueError("Faltan valores verificados manualmente.")
    resultados = {}
    for nombre, esperado in esperados.items():
        real = spec["parametros"].get(nombre) or {}
        correcto = real.get("estado") == "ok" and real.get("unidad") == esperado["unidad"]
        correcto = correcto and real.get("valor") is not None and isclose(
            real["valor"], esperado["valor"], abs_tol=esperado.get("tolerancia", 0), rel_tol=0)
        resultados[nombre] = correcto
    return {"aciertos": sum(resultados.values()), "total": len(resultados), "campos": resultados}


if __name__ == "__main__":
    archivos = [json.loads(Path(ruta).read_text(encoding="utf-8-sig")) for ruta in sys.argv[1:]]
    print(json.dumps(evaluar(*archivos), ensure_ascii=False, indent=2))
