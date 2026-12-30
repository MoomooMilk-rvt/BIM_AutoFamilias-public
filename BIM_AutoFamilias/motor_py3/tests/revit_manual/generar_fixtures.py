"""Genera los JSON de la prueba manual de la Fase 1 en Revit (docs/06_PRUEBA_FASE1_REVIT.md).

Los valores del catálogo de tanques son ficticios, elegidos para esta prueba y no
corresponden a ningún fabricante. El script no llama a la IA.
Uso: python generar_fixtures.py
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MOTOR = AQUI.parents[1]
BASE = MOTOR.parent
sys.path[:0] = [str(MOTOR), str(BASE / "mi_extension.extension" / "lib")]

import extraer_ficha  # noqa: E402
from autofamilias_logica import validar_modelo_previo  # noqa: E402


def guardar(nombre, datos):
    ruta = AQUI / nombre
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    resumen, alertas = validar_modelo_previo(datos)
    print("{}: {} tipos, {} piezas, {} conectores, {} alertas".format(
        nombre, len(datos.get("tipos") or []), len(datos["geometria"]),
        len(datos.get("conectores") or []), len(alertas)))
    for alerta in alertas:
        print("   -", alerta)


def tanque_catalogo():
    claves = ("capacidad_litros", "tara_kg", "A", "B", "C", "D", "E", "F")
    filas = [
        {"nombre": nombre, "parametros": dict(zip(claves, valores, strict=True))}
        for nombre, *valores in [
            ("150 L", 150, 55, 550, 850, 760, 480, 300, 40),
            ("400 L", 400, 110, 700, 1300, 910, 620, 380, 50),
            ("1 200 L", 1200, 260, 950, 2000, 1170, 850, 500, 60),
            ("2 500 L (Esférica)", 2500, 480, 1700, 1700, 1950, 1100, 1100, 80),
            ("4 000 L", 4000, 820, 1300, 3400, 1550, 1150, 700, 80),
        ]
    ]
    base = filas[0]["parametros"]
    extraido = {
        "tipo_equipo": "tanque_gas_estacionario",
        "fabricante": "Ficticio",
        "modelo": "Ejemplo",
        "capacidad_litros": base["capacidad_litros"],
        "tara_kg": base["tara_kg"],
        "cotas": {k: base[k] for k in "ABCDEF"},
        "catalogo_filas": filas,
    }
    modelo = extraer_ficha.construir_tanque_gas_estacionario(extraido)
    datos = extraer_ficha.fusionar_catalogo_tipos(modelo, extraido)
    # La fila 150_L ya incluye las cotas D, E y F que faltan en el tipo base Tanque_150L.
    datos["tipos"] = datos["tipos"][1:]
    return datos


def caja_con_conectores(nombre, conectores):
    return {
        "metadata": {
            "nombre_familia": nombre,
            "categoria": "Mechanical Equipment",
            "plantilla_rft": "Metric Mechanical Equipment.rft",
            "unidades": "mm",
            "cotas_por_defecto": [],
            "advertencias": [],
        },
        "tipos": [{"nombre": "Prueba", "parametros": {"Fabricante": "Prueba", "Modelo": nombre}}],
        "geometria": [
            {"id": "gabinete", "tipo": "caja", "origen": [0, 0, 250],
             "dimensiones": [600, 400, 500], "material": "Acero"},
        ],
        "conectores": conectores,
    }


def main():
    guardar("01_tanque_catalogo_corregido.json", tanque_catalogo())
    # Sólo 4 cotas: las demás caen en el valor por defecto y deben aparecer como alerta.
    guardar("02_valvula_pipe_accessories.json", extraer_ficha.construir_valvula_expansion_termostatica({
        "fabricante": "Danfoss", "modelo": "TE 5", "succion_mm": 22, "descarga_mm": 28,
        "cotas": {"L1": 17, "L3": 39, "L4": 52, "D3": 60},
    }))
    guardar("03_conectores_mep.json", caja_con_conectores("Prueba_Conectores_MEP", [
        {"id": "agua", "disciplina": "Piping", "sistema": "DomesticColdWater",
         "origen": [0, 200, 250], "direccion": [0, 1, 0], "diametro_mm": 50},
        {"id": "fuerza", "disciplina": "Electrical", "sistema": "PowerBalanced",
         "origen": [0, 0, 500], "direccion": [0, 0, 1], "voltaje_v": 220, "potencia_va": 1500},
        {"id": "inyeccion", "disciplina": "HVAC", "sistema": "SupplyAir",
         "origen": [300, 0, 250], "direccion": [1, 0, 0], "diametro_mm": 200},
        {"id": "retorno", "disciplina": "HVAC", "sistema": "ReturnAir",
         "origen": [-300, 0, 250], "direccion": [-1, 0, 0], "ancho_mm": 300, "alto_mm": 200},
    ]))
    guardar("04_electrico_sin_sistema.json", caja_con_conectores("Prueba_Electrico_Sin_Sistema", [
        {"id": "fuerza", "disciplina": "Electrical",
         "origen": [0, 0, 500], "direccion": [0, 0, 1], "voltaje_v": 127, "potencia_va": 600},
    ]))


if __name__ == "__main__":
    main()
