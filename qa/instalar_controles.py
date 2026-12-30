"""Instala controles en el repositorio local sin reemplazar hooks de terceros."""
from pathlib import Path
import os
import shutil
import subprocess


MARCA = b"# AutoFamilias privacidad v1\n"


def instalar():
    carpeta = Path(subprocess.check_output(["git", "rev-parse", "--git-path", "hooks"],
                                           text=True).strip()).resolve()
    comun = Path(subprocess.check_output(["git", "rev-parse", "--git-common-dir"],
                                         text=True).strip()).resolve()
    if carpeta != comun / "hooks":
        raise RuntimeError("Hay un directorio de hooks personalizado. Se conserva sin cambios.")
    carpeta.mkdir(exist_ok=True)
    acciones = {"pre-commit": "indice", "commit-msg": 'mensaje "$1"', "pre-push": "envio"}
    destino = carpeta / "autofamilias_privacidad.py"
    for ruta in [destino, *(carpeta / nombre for nombre in acciones)]:
        if ruta.is_symlink() or (ruta.exists() and MARCA not in ruta.read_bytes()[:100]):
            raise RuntimeError("Hay controles locales ajenos. Se conservan sin cambios.")
    ejecutor = "py -3.13" if os.name == "nt" else "python3"
    if not shutil.which(ejecutor.split()[0]):
        raise RuntimeError("No se encontró el intérprete necesario para los controles.")
    destino.write_bytes(MARCA + Path(__file__).with_name("privacidad.py").read_bytes())
    for nombre, accion in acciones.items():
        ruta = carpeta / nombre
        comando = f'exec {ejecutor} -I -S "$(dirname "$0")/{destino.name}" {accion}\n'
        ruta.write_bytes(b"#!/bin/sh\n" + MARCA + comando.encode())
        ruta.chmod(0o755)
    print("Controles locales instalados para el indice, mensaje y envio.")


if __name__ == "__main__":
    instalar()
