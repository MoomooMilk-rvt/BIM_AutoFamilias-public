# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import os
from collections import OrderedDict

try:
    texto = unicode
    tipos_texto = (basestring,)
except NameError:
    texto = str
    tipos_texto = (str,)


def _limpiar_params_unicos(params_dict):
    """Elimina duplicados por mayúsculas/minúsculas (ej. Tara_kg vs tara_kg)."""
    out = OrderedDict()
    claves = {}
    for k, v in (params_dict or {}).items():
        if v is None:
            continue
        k_str = texto(k).strip()
        if not k_str:
            continue
        if isinstance(v, tipos_texto):
            v = v.strip()
            if not v:
                continue
        clave = claves.setdefault(k_str.lower(), k_str)
        out[clave] = v
    return out


def _reescalar_geometria_tipo(geometria_base, nombre_tipo, params):
    """Recalcula las piezas de un tanque horizontal usando A, B/D, C, E, F y tipo de cabeza."""
    import copy
    geo = copy.deepcopy(geometria_base)
    if not geo or not params:
        return geo

    def _f(claves, default=None):
        for c in claves:
            for k, v in params.items():
                if k.lower() == c.lower():
                    try:
                        val = float(v)
                        if val > 0:
                            return val
                    except Exception:
                        pass
        return default

    A = _f(["diametro_mm", "A", "Diametro_A_mm"])
    B = _f(["longitud_mm", "B", "Longitud_B_mm"])
    C = _f(["altura_mm", "C", "Altura_C_mm"])
    D = _f(["distancia_patas_mm", "D"])
    E = _f(["ancho_patas_mm", "E"])
    F = _f(["ancho_de_patas_mm", "F"])

    if A is None:
        return geo

    radio = A / 2.0
    es_esferica = "esf" in texto(nombre_tipo).lower()
    prof_cabeza = radio if es_esferica else (radio * 0.55)

    # Largo del tramo recto: en tanques grandes D es la distancia entre patas/cuerpo
    if D is not None and D > A:
        largo_entre_patas = D
        largo_recto = max(200.0, D + 150.0)
    elif B is not None and B > A:
        largo_recto = max(150.0, B - 2.0 * prof_cabeza)
        largo_entre_patas = D if D is not None else (largo_recto * 0.85)
    else:
        largo_recto = max(200.0, A * 0.85)
        largo_entre_patas = D if D is not None else (largo_recto * 0.85)

    sep_y = (E / 2.0) if E is not None else (radio * 0.62)
    ancho_pata = F if F is not None else 38.1

    # Calcular oz del tanque manteniendo la holgura de patas
    alt_capuchon = 100.61
    if C is not None and C > (A + 80.0):
        oz_tanque = C - radio - alt_capuchon
    else:
        oz_tanque = radio + 109.0

    # Altura de patas desde el piso (Z=0) hasta la panza del tanque
    alt_pata = max(80.0, oz_tanque - radio * 0.72)

    for pz in geo:
        pid = texto(pz.get("id", "")).lower()
        ptipo = texto(pz.get("tipo", "")).lower()

        if ptipo == "tanque_revolucion" or "tanque" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque, 2)]
            pz["radio"] = round(radio, 2)
            pz["largo_recto"] = round(largo_recto, 2)
            pz["prof_cabeza"] = round(prof_cabeza, 2)
        elif pid.startswith("pata_"):
            sx = -1.0 if pz["origen"][0] < 0 else 1.0
            sy = -1.0 if pz["origen"][1] < 0 else 1.0
            pz["origen"] = [round(sx * largo_entre_patas / 2.0, 2), round(sy * sep_y, 2), round(alt_pata / 2.0, 2)]
            dims = list(pz.get("dimensiones", [38.1, 43.81, alt_pata]))
            dims[0] = round(ancho_pata, 2)
            dims[2] = round(alt_pata, 2)
            pz["dimensiones"] = dims
        elif "capuchon_cuerpo" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 24.22, 2)]
        elif "capuchon_tapa" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 74.52, 2)]
        elif "boquilla" in pid:
            pz["origen"] = [0.0, 0.0, round(oz_tanque + radio + 10.0, 2)]

    return geo


def _es_param_longitud(nombre):
    n = texto(nombre or "").strip().lower()
    if n.endswith("_mm"):
        return True
    return n in ("a", "b", "c", "d", "e", "f", "g")


def limpiar_parametros_tipos(tipos, tablero=False):
    """Limpia parámetros vacíos, nulos o duplicados (case-insensitive) en cada tipo."""
    tipos_limpios = []
    canon = {"min_hp": "Min_HP", "max_hp": "Max_HP", "voltaje_v": "Voltaje_V"} if tablero else {}
    for t in tipos or []:
        parametros = OrderedDict()
        for k, v in _limpiar_params_unicos(t.get("parametros")).items():
            if tablero and k.lower() in ("descarga_mm", "succion_mm", "tamano", "tamaño"):
                continue
            parametros[canon.setdefault(k.lower(), k)] = v
        tipos_limpios.append({
            "nombre": texto(t.get("nombre") or "Tipo").strip(),
            "parametros": parametros
        })
    return tipos_limpios


def _categoria_plantilla(nombre):
    nombre = os.path.splitext(os.path.basename(nombre))[0].lower().strip()
    for categoria, variantes in (
        ("mechanical equipment", ("mechanical equipment", "equipo mec", "equipos mec")),
        ("electrical equipment", ("electrical equipment", "equipo eléc", "equipos eléc", "equipo elec")),
        ("pipe accessories", ("pipe accessories", "accesorios de tuber")),
        ("generic model", ("generic model", "modelo gen")),
    ):
        if any(v in nombre for v in variantes):
            return categoria
    return nombre


def validar_modelo_previo(datos, rft_path=None):
    """Revisa el JSON antes de crear el .rfa y devuelve (resumen_texto, lista_alertas)."""
    meta = datos.get("metadata") or {}
    nombre = meta.get("nombre_familia") or "(Sin nombre)"
    categoria = meta.get("categoria") or "Mechanical Equipment"
    geometria = datos.get("geometria") or []
    tipos = datos.get("tipos") or []
    conectores = datos.get("conectores") or []

    alertas = []
    if rft_path:
        elegida = os.path.basename(rft_path)
        esperada = meta.get("plantilla_rft")
        if meta.get("categoria") and _categoria_plantilla(categoria) != _categoria_plantilla(elegida):
            alertas.append("La categoría '{}' no coincide con la plantilla '{}'.".format(categoria, elegida))
        if esperada and os.path.basename(esperada).lower() != elegida.lower():
            alertas.append("El JSON indica '{}'. Se eligió '{}'.".format(esperada, elegida))
    defectos = meta.get("cotas_por_defecto") or []
    if defectos:
        alertas.append("Cotas por defecto: {}.".format(", ".join(defectos)))
    alertas.extend(meta.get("advertencias") or [])
    limite = len(alertas) + 8

    if not geometria:
        alertas.append("ERROR: No hay piezas en 'geometria'.")

    # Revisar dimensiones extremas o inválidas en cada pieza
    for p in geometria:
        pid = p.get("id", "pieza")
        tipo = (p.get("tipo") or "caja").lower()
        if tipo == "caja":
            dims = p.get("dimensiones") or []
            if len(dims) < 3 or any(float(v) <= 0 for v in dims[:3]):
                alertas.append("Pieza '{}' (caja): dimensión inválida o <= 0 -> {}".format(pid, dims))
            elif any(float(v) > 6000 for v in dims[:3]):
                alertas.append("Pieza '{}' (caja): dimensión muy grande (> 6 m) -> {} mm".format(pid, dims))
        elif tipo == "tanque_revolucion":
            r = float(p.get("radio") or 0)
            lr = float(p.get("largo_recto") or 0)
            pc = float(p.get("prof_cabeza") or 0)
            if r <= 0 or lr <= 0 or pc <= 0:
                alertas.append("Pieza '{}' (tanque_revolucion): radio/largo/cabeza inválido.".format(pid))
            elif (lr + 2 * pc) > 8000 or r > 2500:
                alertas.append("Pieza '{}' (tanque_revolucion): revisar escala cm/mm (r={}, largo_total={}).".format(pid, r, lr + 2 * pc))
        else:
            r = float(p.get("radio") or 0)
            l = float(p.get("longitud") or 0)
            if r <= 0 or l <= 0:
                alertas.append("Pieza '{}' (cilindro): radio o longitud <= 0.".format(pid))
            elif r > 2500 or l > 6000:
                alertas.append("Pieza '{}' (cilindro): revisar escala cm/mm (r={}, l={}).".format(pid, r, l))

    # Revisar conectores MEP
    for c in conectores:
        cid = c.get("id", "conector")
        disc = (c.get("disciplina") or "Piping").lower()
        if disc == "piping":
            d = float(c.get("diametro_mm") or 0)
            if d <= 0 or d > 1200:
                alertas.append("Conector '{}': diámetro fuera de rango ({} mm).".format(cid, d))

    # Armar resumen legible
    txt_catalogo = "Sí ({} tipos -> archivo .txt)".format(len(tipos)) if len(tipos) >= 2 else "No ({} tipo)".format(len(tipos))
    resumen = (
        "RESUMEN PREVIO A GENERAR (.rfa)\n"
        "----------------------------------\n"
        "Familia    : {}\n"
        "Categoría  : {}\n"
        "Piezas 3D  : {}\n"
        "Conectores : {}\n"
        "Catálogo   : {}\n"
    ).format(nombre, categoria, len(geometria), len(conectores), txt_catalogo)

    if alertas:
        resumen += "\nALERTAS DETECTADAS ({}):\n".format(len(alertas))
        for a in alertas[:limite]:
            resumen += " • {}\n".format(a)
        if len(alertas) > limite:
            resumen += " • ... y {} alerta(s) más.\n".format(len(alertas) - limite)
    else:
        resumen += "\nEstado: OK (sin anomalías de escala o geometría)."

    return resumen, alertas


def generar_catalogo_tipos_txt(rfa_path, tipos):
    """Genera un Type Catalog (.txt) junto al .rfa cuando hay 2 o más tipos."""
    if not tipos or len(tipos) < 2:
        return None

    tipos = limpiar_parametros_tipos(tipos)
    import codecs

    # Recopilar todos los parámetros únicos y detectar si son numéricos o texto
    orden_params = []
    es_numerico = {}
    for t in tipos:
        params = t.get("parametros") or {}
        for k, v in params.items():
            if v is None:
                continue
            nombre_p = texto(k).strip()
            if not nombre_p:
                continue
            clave_norm = nombre_p.lower()
            existente = next((x for x in es_numerico if x.lower() == clave_norm), None)
            if existente is not None:
                nombre_p = existente
            if nombre_p not in es_numerico:
                orden_params.append(nombre_p)
                es_numerico[nombre_p] = isinstance(v, (int, float)) and not isinstance(v, bool)
            else:
                # Si algún tipo trae texto en ese parámetro, tratar la columna como texto
                if not (isinstance(v, (int, float)) and not isinstance(v, bool)):
                    es_numerico[nombre_p] = False

    if not orden_params:
        return None

    def _limpiar(val):
        s = texto(val).replace("\r", " ").replace("\n", " ").strip()
        if "," in s:
            s = s.replace(",", ";")
        return s

    encabezados = [""]
    for p in orden_params:
        if es_numerico.get(p):
            if _es_param_longitud(p):
                encabezados.append("{}##LENGTH##MILLIMETERS".format(p))
            else:
                encabezados.append("{}##NUMBER##GENERAL".format(p))
        else:
            encabezados.append("{}##OTHER##".format(p))

    lineas = [",".join(encabezados)]
    for t in tipos:
        nombre_t = _limpiar(t.get("nombre") or "Tipo")
        params = t.get("parametros") or {}
        fila = [nombre_t]
        for p in orden_params:
            v = params.get(p)
            if v is None or (isinstance(v, tipos_texto) and not v.strip()):
                fila.append("")
            elif es_numerico.get(p) and isinstance(v, (int, float)) and not isinstance(v, bool):
                fila.append(texto(v))
            else:
                fila.append(_limpiar(v))
        lineas.append(",".join(fila))

    txt_path = os.path.splitext(rfa_path)[0] + ".txt"
    contenido = "\r\n".join(lineas) + "\r\n"
    with codecs.open(txt_path, "w", encoding="utf-16") as f:
        f.write(contenido)
    return txt_path

def funcionales(conectores):
    permitidos = ("piping", "pipe", "duct", "ducto", "hvac", "mecanico", "mecánico")
    salida = []
    for dato in conectores or []:
        disciplina = (dato.get("disciplina") or dato.get("tipo") or "Piping").strip().lower()
        if disciplina not in permitidos or (dato.get("tipo") or "").lower().startswith("elec"):
            continue
        if disciplina in ("pipe", "piping"):
            salida.append(dict(dato, disciplina="Piping"))
        elif dato.get("disciplina"):
            salida.append(dato)
        else:
            salida.append(dict(dato, disciplina=disciplina))
    return salida


def purgar_temporales(carpeta):
    """Borra sólo archivos del motor en la carpeta privada de la ventana."""
    for nombre in ("ultimo_modelo.json", "modelo_cad.json", "variantes.json", "revision.json", "malla.json", "propuesta.ifc", "extraccion.json", "respuesta.json", "pendientes.json",
                   "familyspec.json", "preview_hoja.png", "solido_temp.step", "solido_temp.stl"):
        ruta = os.path.join(carpeta, nombre)
        if os.path.isfile(ruta):
            os.remove(ruta)
    if os.path.isdir(carpeta) and not os.listdir(carpeta):
        os.rmdir(carpeta)
