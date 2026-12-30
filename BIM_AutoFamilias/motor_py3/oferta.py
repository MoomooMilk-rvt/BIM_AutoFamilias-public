"""Atributos comerciales de la ficha, independientes de las medidas geométricas."""
import re
from collections import defaultdict

from contrato import Caracteristica


def identidad(texto):
    return texto.strip().replace(" ", "_").replace(",", "_").casefold()


def recopilar(lectura, paginas):
    salida = defaultdict(list)
    grupos = [("", lectura.caracteristicas_comunes), ("base", lectura.caracteristicas)]
    grupos.extend(("fila:" + identidad(f.nombre), f.caracteristicas) for f in lectura.catalogo_filas)
    for grupo, registros in grupos:
        for dato in registros:
            if dato.pagina not in paginas:
                raise ValueError("La página de la característica no se envió al análisis.")
            salida[grupo].append(dato.model_dump())
    return dict(salida)


def rgb_literal(valor):
    if re.fullmatch(r"#[0-9a-fA-F]{6}", valor):
        return tuple(bytes.fromhex(valor[1:]))
    partes = re.fullmatch(r"RGB\s*\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", valor, re.I)
    if partes:
        rgb = tuple(map(int, partes.groups()))
        if max(rgb) <= 255:
            return rgb
    return None


def seleccionar(datos, nombre, base):
    entradas = []
    for grupo, alcance in [("", "común"), ("base", "base"), ("fila:" + identidad(nombre), "fila")]:
        if grupo == "base" and not base:
            continue
        for registro in datos.get(grupo, []):
            dato = Caracteristica.model_validate(registro)
            valor = dato.valor
            estado = {"incluido": "ok", "opcional": "opcional", "visual": "por confirmar"}[dato.condicion]
            if not valor:
                estado = "NeedsInput"
            elif estado == "ok" and valor.casefold() not in dato.evidencia.casefold():
                estado = "por confirmar"
            entrada = dict(dato.model_dump(), fuente=f"ficha:p{dato.pagina}", estado=estado, alcance=alcance)
            if entrada not in entradas:
                entradas.append(entrada)
    # Una especificación de fila sustituye la de la base. Las opciones no son selecciones.
    prioridad = {"común": 0, "base": 1, "fila": 2}
    campos = defaultdict(list)
    for e in entradas:
        if e["condicion"] == "incluido":
            campos[identidad(e["pieza"]), identidad(e["nombre"])].append(e)
    for grupo in campos.values():
        rango = max(prioridad[e["alcance"]] for e in grupo)
        vigentes = [e for e in grupo if prioridad[e["alcance"]] == rango]
        conflicto = len({str(e["valor"]).casefold() for e in vigentes}) > 1
        for e in grupo:
            if prioridad[e["alcance"]] < rango:
                e["estado"] = "sustituido"
            elif conflicto:
                e["estado"] = "conflicto"
    # Un color de fila invalida también el código de serie de la misma pieza.
    por_pieza = defaultdict(list)
    for e in entradas:
        if (identidad(e["nombre"]) in ("color", "codigo_color") and
                e["condicion"] == "incluido" and e["estado"] != "sustituido"):
            por_pieza[e["pieza"]].append(e)
    for grupo in por_pieza.values():
        rango = max(prioridad[e["alcance"]] for e in grupo)
        codigos = {rgb_literal(e["valor"]) for e in grupo
                   if prioridad[e["alcance"]] == rango and e["valor"]}
        for e in grupo:
            if prioridad[e["alcance"]] < rango:
                e["estado"] = "sustituido"
            elif len(codigos - {None}) > 1:
                e["estado"] = "conflicto"
    return entradas


def aplicar(variante, fila, registros):
    if not registros:
        return
    registros = [{k: v for k, v in e.items() if k != "aplicado"} for e in registros]
    variante["oferta"] = registros
    parametros = fila["parametros"]
    colores = defaultdict(list)
    textos = defaultdict(list)
    for e in registros:
        if e["estado"] == "sustituido":
            continue
        pieza = e["pieza"]
        valor = e["valor"] or "Sin dato"
        etiqueta = "" if pieza == "equipo" else pieza + " · "
        contenido = f"{etiqueta}{e['nombre']} = {valor} ({e['fuente']})"
        if e["estado"] != "ok":
            textos["Revision"].append(f"{e['estado']} · {contenido}")
        else:
            campo = {"color": "Color", "codigo_color": "CodigoColor", "acabado": "Acabado",
                     "material": "Material"}.get(identidad(e["nombre"]), "Caracteristicas")
            textos[campo].append(contenido)
        textos["Evidencia"].append(f"{e['fuente']} · {e['evidencia']}")
        if identidad(e["nombre"]) in ("color", "codigo_color"):
            colores[pieza].append(e)
    for campo, valores in textos.items():
        parametros["AF_Oferta_" + campo] = " | ".join(dict.fromkeys(valores))
    for p in variante["geometria"]:
        datos = [e for e in colores.get(p["id"], []) if e["condicion"] == "incluido"]
        if not datos and p["id"] in {"gabinete_principal", "puerta_frontal", "tanque_cuerpo_revolucion",
                                     "cortina_carcasa", "cortina_tapa_izq", "cortina_tapa_der",
                                     "cuerpo_sup", "cuerpo_inf"}:
            datos = colores.get("exterior", [])
        validos = {rgb_literal(e["valor"]) for e in datos if e["estado"] == "ok"}
        validos.discard(None)
        if len(validos) != 1 or any(e["estado"] in ("conflicto", "por confirmar", "NeedsInput")
                                    and e["condicion"] == "incluido" for e in datos):
            continue
        rgb = validos.pop()
        p["material_base"] = p.get("material")
        p["material"] = "AF_Ficha_%02X%02X%02X" % rgb
        p["rgb_ficha"] = list(rgb)
        for e in datos:
            if e["estado"] == "ok" and rgb_literal(e["valor"]) == rgb:
                e["aplicado"] = True


def cotejar_colores(lectura, ruta, paginas):
    """Un código sugerido por el modelo requiere una cita localizable en el PDF."""
    campos = lectura.caracteristicas + lectura.caracteristicas_comunes
    campos += [c for f in lectura.catalogo_filas for c in f.caracteristicas]
    colores = [c for c in campos if c.condicion == "incluido" and c.valor and rgb_literal(c.valor)
               and identidad(c.nombre) in ("color", "codigo_color")]
    if not colores:
        return
    textos = {}
    if ruta.suffix.lower() == ".pdf":
        import pypdfium2 as pdf
        with pdf.PdfDocument(ruta) as doc:
            for n in {c.pagina for c in colores if c.pagina in paginas}:
                hoja = doc[n-1]
                try:
                    capa = hoja.get_textpage()
                    textos[n] = " ".join(capa.get_text_bounded().casefold().split())
                finally:
                    hoja.close()
    for c in colores:
        cita = " ".join(c.evidencia.casefold().split())
        if not cita or cita not in textos.get(c.pagina, ""):
            c.condicion = "visual"
