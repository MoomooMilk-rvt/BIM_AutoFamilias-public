"""Evalúa PDF locales o salidas de extracción por serie, fila y campo. Sin red."""
import hashlib
import json
from pathlib import Path
import re
import sys

import pypdfium2 as pdf

from .evaluar import evaluar
from contrato import Medida, normalizar


def leer_tabla(texto):
    """Tres formatos específicos. Abstenerse si cambia el patrón del dibujo."""
    if "FT-007" in texto and "FT-014" in texto:
        filas = {}
        for linea in texto.splitlines():
            if " H " not in linea or " FT-" not in linea:
                continue
            datos = linea.split(" H ", 1)[1].split()
            if len(datos) >= 15 and datos[-1].startswith("FT-"):
                filas[datos[-1]] = (dict(zip("ABCDEF", map(float, datos[:12:2]))), "cm")
        return filas
    gabinete = re.search(r"Part\s*#\s*:\s*(HJ\d+HLP)", texto)
    if gabinete:
        enteros = re.findall(r"\b\d+\.00\b", texto)
        if len(enteros) != 5 or enteros[3] != "1.00":
            return {}
        w, h, _, _, d = map(float, enteros)
        return {gabinete[1]: ({"W": w, "H": h, "D": d}, "in")}
    filas = {}
    patron = r"(\d{4})\s+A:\s*(\d+)\s+B:\s*(\d\.\d{3})\s+C:\s*(\d+)"
    for fila, a, b, c in re.findall(patron, texto):
        if fila in filas:
            raise ValueError("Fila duplicada en el PDF.")
        filas[fila] = ({"alto": int(a), "L": int(b.replace(".", "")), "profundidad": int(c)}, "mm")
    return filas


def leer_pdf(ruta, referencia):
    if hashlib.sha256(ruta.read_bytes()).hexdigest() != referencia["sha256"]:
        raise ValueError(f"Cambió la edición de {ruta.name}. Verifica las cotas.")
    pagina = referencia["pagina"]
    with pdf.PdfDocument(ruta) as doc:
        texto = doc[pagina - 1].get_textpage().get_text_bounded()
    salida = {}
    for modelo, (valores, unidad) in leer_tabla(texto).items():
        salida[modelo] = {k: normalizar(Medida(nombre=k, valor=v, unidad=unidad, pagina=pagina,
                                              evidencia=f"{modelo} · {k} {v} {unidad}")).model_dump()
                          for k, v in valores.items()}
    return salida


def medir(carpeta, predicciones=False):
    refs = json.loads(Path(__file__).with_name("referencias.json").read_text())
    datos = {"modo": "predicciones" if predicciones else "texto PDF local",
             "documentos": len(refs), "filas": 0, "aciertos": 0, "total": 0, "campos": {}, "fallos": []}
    for ref in refs:
        ruta = carpeta / ref["archivo"]
        if predicciones:
            archivo = ruta.with_suffix(".json")
            real = json.loads(archivo.read_text(encoding="utf-8-sig")) if archivo.exists() else {}
        else:
            real = leer_pdf(ruta, ref)
        for nombre, valores in ref["modelos_mm"].items():
            datos["filas"] += 1
            esperados = {k: dict(valor=v, unidad="mm") for k, v in valores.items()}
            resultado = evaluar(esperados, {"parametros": real.get(nombre, {})})
            for k, ok in resultado["campos"].items():
                contador = datos["campos"].setdefault(k, [0, 0])
                contador[0] += int(ok)
                contador[1] += 1
                if not ok:
                    datos["fallos"].append([ruta.name, nombre, k])
            for k in ("aciertos", "total"):
                datos[k] += resultado[k]
    return datos


if __name__ == "__main__":
    print(json.dumps(medir(Path(sys.argv[1]), "--predicciones" in sys.argv), indent=2))
