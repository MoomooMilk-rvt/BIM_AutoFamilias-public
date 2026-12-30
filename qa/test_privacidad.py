"""Controles con datos ficticios y repositorios temporales, sin red."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

from qa import privacidad as control


class Privacidad(unittest.TestCase):
    def test_rutas(self):
        for ruta in ("datos/.env.local", "config.json", "prefs.json", "modelo.rvt", "X.PFX",
                     "archivo.xlsx", "copia/salidas/dato", "../origen", "x/.git/HEAD"):
            self.assertIsNotNone(control.clasificar(ruta))
        self.assertIsNone(control.clasificar("motor_py3/config.example.json"))

    def test_patrones(self):
        for valor in ("sk-" + "x" * 35, "AI" + "za" + "b" * 35, "ghp_" + "x" * 35,
                      "Authorization: Bearer " + "s" * 25, "api_key=" + "abc" * 8,
                      "https://test:" + "demo@servidor.invalid/x", "C:" + "/Users/" + "usuario/dato",
                      "-----BEGIN " + "PRIVATE KEY-----", "usuario" + "@prueba.org"):
            self.assertTrue(control.revisar_texto(valor))
        self.assertFalse(control.revisar_texto("os.environ.get('GEMINI_API_KEY')"))

    def test_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            paquete = Path(tmp) / "prueba.zip"
            with zipfile.ZipFile(paquete, "w") as z:
                z.writestr("normal.txt", "sin datos")
                z.writestr("interno/config.json", "{}")
                z.writestr("config.example.json", "sk-" + "a" * 29)
            self.assertEqual(sum(control.revisar_zip(paquete).values()), 2)

    def test_controles_reales_en_copia(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            remoto = repo / "destino.git"
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
            falso = "sk-" + "X" * 30

            def ejecutar(*args, falla=False):
                r = subprocess.run(args, env=env, cwd=repo, capture_output=True)
                salida = r.stderr + r.stdout
                self.assertNotIn(falso.encode(), salida)
                if falla:
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn(b"BLOQUEADO", salida)
                else:
                    self.assertEqual(r.returncode, 0)

            ejecutar("git", "init", "-q", "-b", "prueba")
            ejecutar("git", "init", "--bare", "-q", str(remoto))
            ejecutar("git", "config", "user.name", "Prueba")
            ejecutar("git", "config", "user.email", "prueba" + "@example.invalid")
            instalar = Path(__file__).with_name("instalar_controles.py").resolve()
            ejecutar(sys.executable, str(instalar))
            archivo = repo / "datos.txt"
            archivo.write_text("ejemplo")
            ejecutar("git", "add", "datos.txt")
            ejecutar("git", "commit", "-m", falso, falla=True)
            ejecutar("git", "commit", "-m", "base")
            ejecutar("git", "push", str(remoto), "HEAD:refs/heads/prueba")
            archivo.write_text(falso)
            ejecutar("git", "add", "datos.txt")
            archivo.write_text("el arbol de trabajo difiere del indice")
            ejecutar("git", "commit", "-m", "prueba", falla=True)
            ejecutar("git", "commit", "--no-verify", "-m", "intermedio de prueba")
            ejecutar("git", "add", "datos.txt")
            ejecutar("git", "commit", "-m", "limpio")
            ejecutar("git", "push", str(remoto), "HEAD:refs/heads/prueba", falla=True)
            (repo / "config.json").write_text("{}")
            ejecutar("git", "add", "-f", "config.json")
            ejecutar("git", "commit", "-m", "privado", falla=True)

    def test_no_envia_referencias_internas(self):
        ref = "refs/deska/ejemplo " + "a" * 40 + " refs/heads/x " + "0" * 40
        self.assertTrue(control.revisar_envio([ref]))
