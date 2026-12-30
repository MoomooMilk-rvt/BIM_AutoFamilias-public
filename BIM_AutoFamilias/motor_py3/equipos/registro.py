"""Registro instalado con el motor. La ficha y sus adjuntos nunca son módulos."""
from pathlib import Path
from importlib import import_module
import json
import re


def cargar(raiz):
    equipos = {}
    for ruta in sorted(raiz.glob("*/equipo.json")):
        tipo = ruta.parent.name
        if not re.fullmatch("[a-z][a-z0-9_]*", tipo) or tipo in {"auto", "desconocido"}:
            raise ValueError(f"Identificador de equipo inválido en {ruta}.")
        ficha = json.loads(ruta.read_text(encoding="utf-8-sig"))
        campos = ficha["obligatorias"]
        if not campos or len(set(campos)) != len(campos) or not ficha["nombre"].strip():
            raise ValueError(f"Revisa el nombre y las medidas de {tipo}.")
        if not set(campos) <= ficha["ejemplo_sintetico"].keys():
            raise ValueError(f"Faltan medidas de prueba para {tipo}.")
        equipos[tipo] = ficha
    return equipos


EQUIPOS = cargar(Path(__file__).parent)


def registrar(internas):
    return {k: internas[k] if k in internas else import_module(f"equipos.{k}.receta").construir
            for k in EQUIPOS}
