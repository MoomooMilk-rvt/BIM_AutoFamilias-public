import sys
import json
from pathlib import Path
from config_app import PREVIEW_PNG, aviso_dependencia


def recorte(ruta, pagina, texto, imagen):
    if ruta.suffix.lower() != ".pdf" or len(texto.strip()) < 4:
        return imagen
    import pypdfium2 as pdf
    with pdf.PdfDocument(ruta) as doc:
        hoja = doc[pagina - 1]
        if hoja.get_rotation():
            return imagen
        capa = hoja.get_textpage()
        busqueda = capa.search(texto.strip())
        hit = busqueda.get_next()
        if not hit or busqueda.get_next():
            return imagen
        inicio, n = hit
        cajas = [capa.get_charbox(i) for i in range(inicio, inicio + n)]
        w, h = hoja.get_size()
        x, y = imagen.width/w, imagen.height/h
        a = max(0, int(min(c[0] for c in cajas)*x)-250)
        b = max(0, int((h-max(c[3] for c in cajas))*y)-120)
        c = min(imagen.width, int(max(c[2] for c in cajas)*x)+250)
        e = min(imagen.height, int((h-min(c[1] for c in cajas))*y)+120)
        return imagen.crop((a, b, c, e)) if a < c and b < e else imagen


def vista_pantalla(imagen):
    # El recorte usa las coordenadas de la hoja completa antes de reducir la copia.
    imagen.thumbnail((2048, 2048))
    return imagen


def main():
    from lectura import imagenes
    pagina = int(sys.argv[2]) if len(sys.argv) > 2 else 1

    def seleccionar(total):
        if not 1 <= pagina <= total:
            raise IndexError
        return [pagina - 1]

    total, hojas = imagenes(Path(sys.argv[1]), seleccionar, 120)
    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    evidencia = sys.argv[3] if len(sys.argv) > 3 else ""
    if evidencia == "--evidencia-stdin":
        evidencia = sys.stdin.buffer.read(1024).decode("utf-8")[:240]
    vista = recorte(Path(sys.argv[1]), pagina, evidencia, hojas[0])
    vista_pantalla(vista).save(PREVIEW_PNG, "PNG")
    print(json.dumps({"ok": True, "total": total, "pagina": pagina, "png": str(PREVIEW_PNG)}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if isinstance(error, ImportError):
            mensaje = aviso_dependencia(error)
        elif isinstance(error, IndexError):
            mensaje = "La página indicada no existe. Elige otra página."
        elif isinstance(error, PermissionError):
            mensaje = "Comprueba los permisos de lectura de la ficha y de escritura en la carpeta temporal."
        else:
            mensaje = "No se pudo abrir la ficha. Comprueba si está vacía, dañada o protegida."
        print(json.dumps({"ok": False, "error": mensaje}))
        sys.exit(1)
