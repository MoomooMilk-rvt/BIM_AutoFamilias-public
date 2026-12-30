"""El texto OCR orienta la captura. Una cifra sin verificar no se convierte en cota."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from lectura import imagenes


def texto_ocr(imagen):
    if os.name != "nt":
        return ""
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    with tempfile.TemporaryDirectory() as carpeta:
        png = Path(carpeta) / "hoja.png"
        imagen.thumbnail((2400, 2400))
        imagen.save(png)
        r = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-File",
                            str(Path(__file__).with_name("ocr_windows.ps1")), str(png)],
                           capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        return r.stdout.decode("utf8", "replace").strip() if not r.returncode else ""


def sugerencia(ruta, paginas):
    try:
        _, hojas = imagenes(ruta, lambda total: paginas[:2], 160)
        texto = " ".join(texto_ocr(hoja) for hoja in hojas)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        texto = ""
    opciones = [(r"\bJSWm?\s*[12]", "Bomba autocebante JSW"),
                (r"\bPKm?\s*60", "Bomba periférica PK"),
                (r"(?:t?anque\s+estacionario|cap\. nom\. agua.*?longitud total)", "Tanque de gas horizontal"),
                (r"cortina[s]? de aire", "Cortina de aire")]
    for patron, nombre in opciones:
        if re.search(patron, texto, re.I | re.S):
            return f"OCR local sugiere {nombre}. Selecciona el equipo y confirma las medidas del plano."
    estado = "OCR local sin tabla compatible." if texto else "Escaneo sin texto legible. Revisa el OCR de Windows."
    return estado + " Selecciona el equipo para ingresar medidas o usa IA."
