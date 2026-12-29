import sys
import json
from pathlib import Path
import fitz  # pymupdf
from PIL import Image

BASE_DIR = Path(r"C:\BIM_AutoFamilias")
PREVIEW_PNG = BASE_DIR / "salidas" / "preview_hoja.png"

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "Falta ruta de archivo"}))
        sys.exit(1)

    ruta = Path(sys.argv[1])
    pagina = int(sys.argv[2]) if len(sys.argv) >= 3 and sys.argv[2].isdigit() else 1

    if not ruta.exists():
        print(json.dumps({"ok": False, "error": "Archivo no encontrado"}))
        sys.exit(1)

    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    ext = ruta.suffix.lower()

    if ext == ".pdf":
        doc = fitz.open(str(ruta))
        total = len(doc)
        pagina = max(1, min(pagina, total))
        pix = doc[pagina - 1].get_pixmap(dpi=120)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img.save(str(PREVIEW_PNG), "PNG")
        doc.close()
        print(json.dumps({"ok": True, "total": total, "pagina": pagina, "png": str(PREVIEW_PNG)}))
    elif ext in (".png", ".jpg", ".jpeg", ".webp"):
        img = Image.open(str(ruta)).convert("RGB")
        img.save(str(PREVIEW_PNG), "PNG")
        print(json.dumps({"ok": True, "total": 1, "pagina": 1, "png": str(PREVIEW_PNG)}))
    else:
        print(json.dumps({"ok": False, "error": f"Formato no soportado: {ext}"}))
        sys.exit(1)

if __name__ == "__main__":
    main()
