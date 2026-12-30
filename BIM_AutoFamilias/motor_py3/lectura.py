"""Entrada local compartida por vista previa y análisis."""
from math import ceil, isfinite, sqrt

from PIL import Image
import pypdfium2 as pdfium


def escala_pdf(w, h, dpi, paginas):
    """Acota el tamaño de cada plano antes de reservar el mapa de bits."""
    if not all(isfinite(n) and n > 0 for n in (w, h, dpi)) or not 1 <= paginas <= 20:
        raise ValueError("Revisa las dimensiones y la resolución del PDF.")
    limite = min(16_000_000, 80_000_000 // paginas)
    escala = min(dpi / 72, 8192 / max(w, h), sqrt(limite / (w * h)))
    if ceil(w * escala) * ceil(h * escala) > limite:
        escala *= 0.999
    if min(w, h) * escala < 1 or ceil(w * escala) * ceil(h * escala) > limite:
        raise ValueError("Revisa la proporción de la hoja.")
    return escala


def imagenes(ruta, seleccionar, dpi):
    if not ruta.is_file() or not ruta.stat().st_size:
        raise ValueError("El archivo no existe o está vacío.")
    if ruta.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        with Image.open(ruta) as img:
            seleccionar(1)
            return 1, [img.convert("RGB")]
    if ruta.suffix.lower() != ".pdf":
        raise ValueError("Selecciona un PDF, PNG, JPG o WebP.")
    with pdfium.PdfDocument(ruta) as doc:
        indices = seleccionar(len(doc))
        if not indices or len(indices) > 20:
            raise ValueError("Selecciona entre 1 y 20 páginas por análisis.")
        resultado = []
        for indice in indices:
            pagina = doc[indice]
            try:
                w, h = pagina.get_size()
                escala = escala_pdf(w, h, dpi, len(indices))
                bitmap = pagina.render(scale=escala)
                try:
                    resultado.append(bitmap.to_pil().convert("RGB"))
                finally:
                    bitmap.close()
            finally:
                pagina.close()
        return len(doc), resultado
