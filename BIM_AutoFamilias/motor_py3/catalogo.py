"""Reconstrucción independiente de las variantes de una misma familia."""
from copy import deepcopy
from math import isfinite

from contrato import OBLIGATORIAS, Parametro, adaptar
import oferta


identidad = oferta.identidad


def medidas_fila(tipo, parametros):
    alias = {
        "tanque_gas_estacionario": {"Diametro_A_mm": "A", "Longitud_B_mm": "B", "Altura_C_mm": "C"},
        "tablero_control": {"Ancho_mm": "W", "Fondo_mm": "D", "Alto_mm": "H"},
        "cortina_aire": {"Longitud_L_mm": "L", "Altura_mm": "alto", "Profundidad_mm": "profundidad",
                         "Anclaje_A_mm": "A", "Anclaje_B_mm": "B"},
        "valvula_expansion_termostatica": {"Entrada_mm": "succion_mm", "Salida_mm": "descarga_mm",
                                           "L1_mm": "L1", "L3_mm": "L3", "L4_mm": "L4", "D3_mm": "D3"},
        "bomba_duplex_vertical": {"Skid_Largo_mm": "skid_largo", "Skid_Ancho_mm": "skid_ancho",
                                   "Altura_Total_mm": "altura_total"},
        "bomba_vertical_multietapa": {"Brida_a_Brida_mm": "brida_a_brida"},
    }
    mapa = {k.lower(): v for k, v in alias.get(tipo, {}).items()}
    mapa.update({k.lower(): k for k in (*OBLIGATORIAS[tipo], "capacidad_litros", "tara_kg")})
    return {mapa.get(k.lower(), k): v for k, v in parametros.items()
            if isinstance(v, (float, int)) and not isinstance(v, bool)}


def verificar(variantes):
    if not variantes:
        raise ValueError("Falta el tipo base.")
    vistos = set()
    for variante in variantes:
        nombre = identidad(variante["nombre"])
        if not nombre or nombre in vistos:
            raise ValueError("Revisa los nombres de tipo duplicados o vacíos.")
        vistos.add(nombre)
        ids = set()
        for pieza in variante["geometria"]:
            if pieza["id"] in ids:
                raise ValueError(f"{nombre} · Pieza duplicada {pieza['id']}")
            ids.add(pieza["id"])
            if pieza["tipo"] == "caja":
                dims = pieza["dimensiones"]
                if len(dims) != 3:
                    raise ValueError("La caja requiere tres dimensiones.")
            elif pieza["tipo"] == "cilindro":
                dims = [pieza["radio"], pieza["longitud"]]
            elif pieza["tipo"] == "tanque_revolucion":
                dims = [pieza["radio"], pieza["largo_recto"], pieza["prof_cabeza"]]
            else:
                raise ValueError("Geometría de pieza desconocida.")
            if not all(isfinite(v) and v > 0 for v in dims):
                raise ValueError(f"{nombre} · Dimensión inválida de {pieza['id']}")
            if len(pieza["origen"]) != 3 or not all(map(isfinite, pieza["origen"])):
                raise ValueError("Origen inválido.")
        if not ids:
            raise ValueError(f"{nombre} · Faltan piezas.")


def construir_catalogo(info, campos, fuentes, web, construir, alias):
    tipo = info["tipo_equipo"]
    filas = {}
    nombre_base = info.get("modelo") or "Base"
    for fila in info.get("catalogo_filas") or []:
        clave = identidad(fila["nombre"])
        nombre, datos = filas.setdefault(clave, (fila["nombre"], {}))
        datos.update({k: v for k, v in fila["parametros"].items() if v is not None})
    filas.pop(identidad(nombre_base), None)  # preparar ya resolvió la fila homónima y las correcciones.
    entradas = [(nombre_base, info["cotas"], campos)]
    for nombre, datos in filas.values():
        origen = {k: Parametro.model_validate(v) for k, v in fuentes.get(nombre, {}).items()}
        entradas.append((nombre, medidas_fila(tipo, datos), origen))

    variantes, tipos = [], []
    for i, (nombre, cotas, origen) in enumerate(entradas):
        faltan = [k for k in OBLIGATORIAS[tipo] if not cotas.get(k) or cotas[k] <= 0]
        if faltan:
            raise ValueError(f"NeedsInput · {nombre} · Completa {', '.join(faltan)}.")
        local = dict(info, modelo=nombre, cotas=cotas, catalogo_filas=[], _normalizadas=True)
        for k in ("capacidad_litros", "tara_kg", "succion_mm", "descarga_mm"):
            local[k] = cotas.get(k)
        if i == 0:
            local["modelo"] = info.get("modelo")
        else:
            local.update(potencia=None, tamano=None)
        resultado = construir(local)
        if i == 0:
            base = resultado
        fila = resultado["tipos"][0]
        fila["nombre"] = nombre
        params = fila["parametros"]
        nombres = {k.lower(): k for k in params}
        nombres.update(alias.get(tipo, {}))
        for k, v in cotas.items():
            if v is not None:
                params[nombres.get(k.lower(), k)] = v
        tipos.append(fila)
        meta = resultado["metadata"]
        variantes.append(dict(nombre=nombre, geometria=resultado["geometria"],
                              conectores=resultado["conectores"], cotas=cotas,
                              evidencia={k: v.model_dump() for k, v in origen.items()},
                              supuestos=meta.get("cotas_por_defecto", []),
                              avisos=meta.get("advertencias", [])))
        atributos = oferta.seleccionar(info.get("oferta", {}), nombre, i == 0)
        oferta.aplicar(variantes[-1], fila, atributos)
    verificar(variantes)
    comunes = set(variantes[0]["avisos"]).intersection(*(v["avisos"] for v in variantes[1:]))
    for v in variantes[1:]:
        if v["supuestos"]:
            base["metadata"].setdefault("advertencias", []).append(
                f"{v['nombre']} · Cotas supuestas: {', '.join(v['supuestos'])}.")
        base["metadata"].setdefault("advertencias", []).extend(
            f"{v['nombre']} · {a}" for a in v["avisos"] if a not in comunes)
    base["tipos"] = tipos
    spec = adaptar(tipo, base, dict(campos), [], {"web": web, "catalogo": fuentes, "variantes": variantes,
                                                 "montaje": info.get("montaje")})
    base["family_spec"] = spec.model_dump(mode="json")
    return base


def recuperar_tanques(modelo):
    """Recupera las columnas originales del formato legado con dos juegos de alias."""
    tipos = modelo.get("tipos") or []
    if len(tipos) < 2 or modelo.get("family_spec"):
        return modelo
    base = tipos[0]["parametros"]
    alias = {"A": "Diametro_A_mm", "B": "Longitud_B_mm", "C": "Altura_C_mm",
             "capacidad_litros": "Capacidad_Litros", "tara_kg": "Tara_kg"}
    if not set(alias.values()) <= base.keys() or not any(
            set(alias) <= t["parametros"].keys() for t in tipos[1:]):
        return modelo
    copia = deepcopy(modelo)
    filas = copia["tipos"]
    candidatas = []
    for fila in filas[1:]:
        params = fila["parametros"]
        if not set(alias) <= params.keys():
            raise ValueError(f"NeedsInput · Revisa los datos originales de {fila['nombre']}.")
        for k, canon in alias.items():
            if params[k] is None:
                raise ValueError(f"NeedsInput · {fila['nombre']} · {k}")
            params[canon] = params.pop(k)
        if all(params[k] == base[k] for k in alias.values()):
            candidatas.append(fila)
        elif params.get("Modelo") == base.get("Modelo"):
            params.pop("Modelo", None)
        if "esférica" in fila["nombre"].lower():
            params["Tipo_Cabeza"] = "Esférica"
    cap = base["Capacidad_Litros"]
    if len(candidatas) == 1 and identidad(filas[0]["nombre"]) == f"tanque_{cap:g}l" and (
            identidad(candidatas[0]["nombre"]) == f"{cap:g}_l"):
        filas.pop(0)
    return copia


def variantes_modelo(modelo):
    modelo = recuperar_tanques(modelo)
    spec = modelo.get("family_spec") or {}
    extra = spec.get("extras") or {}
    if extra.get("variantes"):
        variantes = deepcopy(extra["variantes"])
        if [v["nombre"] for v in variantes] != [t["nombre"] for t in modelo["tipos"]]:
            raise ValueError("El catálogo y las variantes no coinciden.")
    elif len(modelo.get("tipos", [])) > 1:
        # Los JSON antiguos con catálogo sólo conservaban la geometría del primer tanque.
        from extraer_ficha import construir_tanque_gas_estacionario
        variantes = []
        for fila in modelo["tipos"]:
            cotas = medidas_fila("tanque_gas_estacionario", fila["parametros"])
            if not all(k in fila["parametros"] for k in ("Diametro_A_mm", "Longitud_B_mm", "Altura_C_mm")):
                raise ValueError("Este catálogo antiguo requiere volver a extraer la ficha con sus cotas por tipo.")
            if any(cotas[k] <= 0 for k in ("A", "B", "C")):
                raise ValueError("Revisa A, B y C en el catálogo.")
            if cotas["B"] < cotas["A"]:
                raise ValueError(f"Conflicto · {fila['nombre']} · Longitud B menor que diámetro A. "
                                 "Comprueba la escala en la ficha sin sustituir la fila.")
            nuevo = construir_tanque_gas_estacionario(dict(cotas=cotas, _normalizadas=True))
            puertos = []
            for puerto in modelo.get("conectores", []):
                if puerto["id"] != "salida_gas":
                    raise ValueError("Revisa el conector de tanque del archivo anterior.")
                puertos.append(dict(puerto, origen=nuevo["conectores"][0]["origen"]))
            variantes.append(dict(nombre=fila["nombre"], cotas=cotas, geometria=nuevo["geometria"],
                                  conectores=puertos, supuestos=nuevo["metadata"]["cotas_por_defecto"]))
    else:
        fila = (modelo.get("tipos") or [{"nombre": "Base"}])[0]
        variantes = [dict(nombre=fila["nombre"], geometria=modelo["geometria"],
                          conectores=modelo.get("conectores", []), cotas={})]
    verificar(variantes)
    return variantes
