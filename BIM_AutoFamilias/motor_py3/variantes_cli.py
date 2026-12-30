"""Adapta un catálogo legado sin modificar el archivo de entrada."""
import json
import sys
from pathlib import Path
from catalogo import recuperar_tanques, variantes_modelo
from config_app import SALIDAS
from extraer_ficha import guardar

def recalcular(entrada):
    from contrato import Parametro
    from extraer_ficha import construir_modelo
    v, fila = entrada["variante"], entrada["fila"]
    cotas = dict(v["cotas"])
    evidencia = {k: Parametro.model_validate(x) for k, x in v["evidencia"].items()}
    for k, valor in entrada["cambios"].items():
        if k not in evidencia or k not in cotas or valor <= 0:
            raise ValueError(f"Revisa la cota {k}. Los catálogos anteriores requieren una nueva lectura.")
        cotas[k] = valor
        evidencia[k] = Parametro(valor=valor, unidad=evidencia[k].unidad, estado="ok", fuente="manual")
    info = dict(tipo_equipo=entrada["equipo"], modelo=fila["nombre"], cotas=cotas,
                montaje=entrada.get("montaje"), fabricante=fila["parametros"].get("Fabricante"))
    resultado = construir_modelo(info, evidencia, {}, {})
    nueva = resultado["family_spec"]["extras"]["variantes"][0]
    actual = resultado["tipos"][0]
    if v.get("oferta"):
        import oferta
        oferta.aplicar(nueva, actual, v["oferta"])
    for k, valor in fila["parametros"].items():
        if k.startswith("AF_Oferta_") and v.get("oferta"):
            continue
        if k not in actual["parametros"] or isinstance(valor, str):
            actual["parametros"][k] = valor
    return nueva, actual


if __name__ == "__main__":
    try:
        entrada = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
        if "--recalcular" in sys.argv:
            salida = recalcular(entrada)
        else:
            entrada = recuperar_tanques(entrada)
            salida = variantes_modelo(entrada)
            if "--catalogo" in sys.argv:
                salida = dict(tipos=entrada["tipos"], variantes=salida)
        guardar(SALIDAS / "variantes.json", salida)
    except ValueError as error:
        sys.exit(str(error))
