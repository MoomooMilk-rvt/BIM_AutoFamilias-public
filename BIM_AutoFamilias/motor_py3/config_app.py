import json
import os
from pathlib import Path


BASE_DIR = Path(os.environ.get("BIM_AUTOFAMILIAS_HOME") or Path(__file__).resolve().parent.parent).resolve()
MOTOR_DIR = BASE_DIR / "motor_py3"
CONFIG_PATH = MOTOR_DIR / "config.json"
SCRIPT_CAD = MOTOR_DIR / "generar_cad.py"
PYTHON_EXE = MOTOR_DIR / "venv" / "Scripts" / "python.exe"
SALIDAS = Path(os.environ.get("BIM_AUTOFAMILIAS_RUN") or BASE_DIR / "salidas")
SALIDA_JSON = SALIDAS / "ultimo_modelo.json"
STEP_PATH = SALIDAS / "solido_temp.step"
STL_PATH = SALIDAS / "solido_temp.stl"
PREVIEW_PNG = SALIDAS / "preview_hoja.png"


def cargar_config():
    clave = os.environ.get("GEMINI_API_KEY")
    config = {}
    if CONFIG_PATH.is_file():
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    if clave is not None:
        config["gemini_api_key"] = clave
    return config


def aviso_dependencia(error):
    paquetes = {"PIL": "Pillow", "pypdfium2": "pypdfium2", "pypdfium2_raw": "pypdfium2",
                "pint": "pint", "pydantic": "pydantic", "pydantic_core": "pydantic-core",
                "google": "google-genai", "numpy": "numpy"}
    paquete = paquetes.get((error.name or "").split(".")[0], "una dependencia del motor")
    return f"No se pudo cargar {paquete}. Cierra Revit y ejecuta Preparar-AutoFamilias.ps1 en la raíz de AutoFamilias."
