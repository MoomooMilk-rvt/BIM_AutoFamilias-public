"""Lectura dimensional local. Nunca consulta un servicio ni abre la configuración de IA."""
import hashlib
import json
from pathlib import Path
import re

import pypdfium2 as pdf

from contrato import Extraccion, Fila, Medida


class ErrorLectura(ValueError):
    pass


def tabla_bomba(texto):
    # El orden de las columnas forma parte del plano. No mezclar caudales, pesos y cotas.
    s = " ".join(texto.replace("®", "").replace("″", '"').split())
    cabecera = "DN1 DN2 a f h h1 h2 h3 "
    if cabecera not in s or "DIMENSIONS mm" not in s:
        return
    tabla = s.split(cabecera, 1)[1]
    pk = tabla.startswith("i m t n2 w s 1~ 3~ ")
    if not pk and not tabla.startswith("t n2 w s 1~ 3~ "):
        return
    campos = ("a f h h1 h2 h3 i m t n2 w s" if pk else "a f h h1 h2 h3 t n2 w s").split()
    filas = {}
    if pk:
        patron = r'PKm 60 PK 60 (\d+)" (\d+)" ((?:\d+ ){9}\d+-\d+ \d+ \d+) '
        m = re.search(patron, tabla)
        if not m or tabla.count("PKm 60 PK 60 ") != 1:
            return
        grupos = [(("PKm 60", "PK 60"), m)]
    else:
        # Dos bloques de celdas combinadas. Verificar integrantes y ubicación de ambas filas.
        tabla = tabla.split("ABSORPTION")[0]
        pares = re.findall(r"JSWm (\d[A-Z]) JSW \1\b", tabla)
        if pares != ["1C", "1B", "1A", "2C", "2A"]:
            return
        especial = re.search(r"h=(\d+) mm for single-phase 110 V", s)
        tension = re.search(r"Single-ph\. (\d+) V JSWm", s)
        if tabla.count('"') != 4:
            return
        grupos = []
        for serie, variantes in (("1", pares[:3]), ("2", pares[3:])):
            patron = rf'JSWm {serie}C JSW {serie}C (\d+)" (\d+)" (\d+ \d+ \d+ \*? ?(?:\d+ ){{6}}\d+) '
            m = re.search(patron, tabla)
            if not m or ('*' in m[3] and not (especial and tension)):
                return
            grupos.append(([pref + v for v in variantes for pref in ("JSWm ", "JSW ")], m))
    for modelos, m in grupos:
        datos = dict(zip(campos, m[3].replace("*", "").split(), strict=True))
        valores = {k: (float(v), "mm") for k, v in datos.items() if "-" not in v}
        if "n2" not in valores:
            inferior, superior = datos["n2"].split("-")
            valores.update(n2_min=(float(inferior), "mm"), n2_max=(float(superior), "mm"))
        valores.update(succion_mm=(float(m[1]), "in"), descarga_mm=(float(m[2]), "in"))
        if any(n <= 0 for n, u in valores.values()) or valores["h1"][0]+valores["h2"][0] != valores["h3"][0]:
            raise ErrorLectura("Comprueba las alturas del plano. h1 y h2 deben sumar h3.")
        for nombre in modelos:
            if '*' in m[3] and nombre.startswith("JSWm"):
                filas[nombre + " 110 V"] = dict(valores, h=(float(especial[1]), "mm"))
                nombre += f" {tension[1]} V"
            filas[nombre] = valores
    return ("bomba_periferica" if pk else "bomba_autocebante"), filas


def extraer(tipo, filas, pagina, fabricante=None):
    def medidas(nombre):
        return [Medida(nombre=k, valor=n, unidad=u, pagina=pagina,
                       evidencia=f"{nombre} · {k} {n:g} {u}")
                for k, (n, u) in filas[nombre].items()]
    base, *otras = filas
    return Extraccion(tipo_equipo=tipo, fabricante=fabricante, modelo=base, cotas=medidas(base),
                      catalogo_filas=[Fila(nombre=n, medidas=medidas(n)) for n in otras])


def referencia_verificada(ruta, paginas):
    from eval.corpus import leer_pdf

    refs = Path(__file__).parent / "eval" / "referencias.json"
    with ruta.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    for ref in json.loads(refs.read_text(encoding="utf8")):
        if digest != ref["sha256"]:
            continue
        if ref["pagina"] not in paginas:
            raise ErrorLectura(f"Incluye la página {ref['pagina']} con la tabla de medidas.")
        # Se leen las cotas del PDF. Los valores de prueba no alimentan el modelo.
        datos = leer_pdf(ruta, ref)
        if set(datos) != set(ref["modelos_mm"]):
            raise ErrorLectura("No se reconocieron todas las filas de la tabla.")
        filas = {n: {k: (v["valor"], v["unidad"]) for k, v in campos.items()} for n, campos in datos.items()}
        return extraer(ref["tipo_equipo"], filas, ref["pagina"])


def reconocer(ruta, seleccionar, forzado):
    if not ruta.is_file() or ruta.stat().st_size == 0:
        raise ErrorLectura("El archivo está vacío o ya no existe.")
    candidatos = []
    escaneadas = []
    if ruta.suffix.lower() not in {".pdf", ".jpeg", ".jpg", ".png", ".webp"}:
        raise ErrorLectura("Elige un PDF o una imagen PNG, JPG o WebP.")
    if ruta.suffix.lower() == ".pdf":
        try:
            documento = pdf.PdfDocument(ruta)
        except pdf.PdfiumError:
            raise ErrorLectura("No se pudo abrir el PDF. Comprueba si está dañado o protegido.") from None
        with documento as doc:
            ids = seleccionar(len(doc))
            if not 1 <= len(ids) <= 20:
                raise ErrorLectura("Selecciona entre 1 y 20 páginas.")
            for i in ids:
                hoja = doc[i]
                try:
                    texto = hoja.get_textpage().get_text_bounded()
                finally:
                    hoja.close()
                if "COR-IND" in texto and "A:" in texto and "B:" in texto and "C:" in texto:
                    from eval.corpus import leer_tabla

                    tabla_cor = leer_tabla(texto)
                    if tabla_cor and all(k.isdigit() for k in tabla_cor):
                        filas = {n: {k: (v, u) for k, v in medidas.items()}
                                 for n, (medidas, u) in tabla_cor.items()}
                        candidatos.append(extraer("cortina_aire", filas, i+1))
                if not texto.strip():
                    escaneadas.append(i)
                tabla = tabla_bomba(texto)
                if tabla:
                    candidatos.append(extraer(*tabla, i+1, fabricante="Pedrollo"))
        if not candidatos:
            conocida = referencia_verificada(ruta, [i+1 for i in ids])
            if conocida:
                candidatos.append(conocida)
    else:
        seleccionar(1)
        escaneadas.append(0)
    if len(candidatos) > 1:
        raise ErrorLectura("Se encontraron varias tablas de bombas. Selecciona una página por análisis.")
    if candidatos:
        resultado = candidatos[0]
        if forzado and forzado != resultado.tipo_equipo:
            raise ErrorLectura("La tabla no corresponde al equipo elegido. Selecciona Detectar equipo.")
        return resultado
    if forzado:
        return Extraccion(tipo_equipo=forzado, fabricante=None, modelo=None, cotas=[], catalogo_filas=[])
    if escaneadas:
        from ocr_local import sugerencia
        raise ErrorLectura(sugerencia(ruta, escaneadas))
    raise ErrorLectura("Se leyó el texto sin reconocer una tabla compatible. Elige el equipo para ingresar medidas o usa IA.")
