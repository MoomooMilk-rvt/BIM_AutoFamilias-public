"""Genera los JSON de la prueba manual de la Fase 1 en Revit (docs/06_PRUEBA_FASE1_REVIT.md).

No llama a la IA: reconstruye el catálogo del tanque INGUSA con el motor corregido y arma
modelos mínimos para probar conectores y la alerta de categoría.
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

ORIGINAL_TANQUE = BASE / "salidas" / "ultimo_modelo.json"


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
    viejo = json.loads(ORIGINAL_TANQUE.read_text(encoding="utf-8-sig"))
    base = viejo["tipos"][0]
    claves_base = set(base["parametros"])
    filas = [
        {"nombre": t["nombre"],
         "parametros": {k: v for k, v in t["parametros"].items() if k not in claves_base}}
        for t in viejo["tipos"][1:]
    ]
    extraido = {"tipo_equipo": "tanque_gas_estacionario", "catalogo_filas": filas}
    datos = extraer_ficha.fusionar_catalogo_tipos(
        {"tipos": [base]}, extraido)
    return {
        "metadata": viejo["metadata"],
        "tipos": datos["tipos"],
        "geometria": viejo["geometria"],
        "conectores": viejo["conectores"],
    }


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
