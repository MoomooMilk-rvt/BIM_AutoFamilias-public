# -*- coding: utf-8 -*-
"""Vistas de una sola ventana. La cola y su memoria se actualizan en el Dispatcher."""
import json
import os
import subprocess
import tempfile
from collections import OrderedDict


class ErrorVista(object):
    def __init__(self, mensaje):
        self.mensaje = mensaje


ERROR_MOTOR = "No se pudo iniciar el visor. Cierra Revit y ejecuta Preparar-AutoFamilias.ps1."


class Vistas(object):
    def __init__(self, lanzar, presentar, limite=32 * 1024 * 1024):
        self.lanzar = lanzar
        self.presentar = presentar
        self.limite = limite
        self.activa = None
        self.sesion = 0
        self.limpiar()

    def limpiar(self):
        self.sesion += 1
        self.deseada = None
        self.cache = OrderedDict()
        self.bytes = 0

    def pedir(self, ruta, pagina, evidencia, firma):
        clave = (self.sesion, ruta, pagina, evidencia[:240], firma)
        self.deseada = clave
        if clave in self.cache:
            valor, peso = self.cache.pop(clave)
            self.cache[clave] = (valor, peso)
            self.deseada = None
            self.presentar(valor)
        elif self.activa is None:
            self._iniciar()

    def _iniciar(self):
        clave = self.activa = self.deseada
        self.lanzar(clave[1:4], lambda valor: self._fin(clave, valor))

    def _fin(self, clave, valor):
        self.activa = None
        if valor is not None and not isinstance(valor, ErrorVista) and self.sesion == clave[0]:
            imagen = valor[2]
            peso = imagen.PixelHeight * imagen.PixelWidth * 4
            if peso <= self.limite:
                while self.bytes + peso > self.limite or len(self.cache) >= 8:
                    self.bytes -= self.cache.popitem(last=False)[1][1]
                self.cache[clave] = (valor, peso)
                self.bytes += peso
        if self.deseada == clave:
            self.deseada = None
            self.presentar(valor)
        elif self.deseada is not None:
            self._iniciar()


def renderizar(python, script, solicitud, entorno):
    from System import Uri
    from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption, BitmapCreateOptions
    ruta, pagina, evidencia = solicitud
    carpeta = tempfile.mkdtemp(prefix="AutoFamilias-vista-")
    archivo = os.path.join(carpeta, "preview_hoja.png")
    try:
        proceso = subprocess.Popen(
            [python, script, ruta, str(pagina), "--evidencia-stdin"],
            env=dict(entorno, BIM_AUTOFAMILIAS_RUN=carpeta),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=0x08000000)
        salida, _ = proceso.communicate(evidencia.encode("utf-8"))
        try:
            info = json.loads(salida.decode("utf-8").strip().splitlines()[-1])
        except (ValueError, IndexError):
            return ErrorVista(ERROR_MOTOR)
        if proceso.returncode or not info.get("ok"):
            return ErrorVista(info.get("error") or ERROR_MOTOR)
        imagen = BitmapImage()
        imagen.BeginInit()
        imagen.CacheOption = BitmapCacheOption.OnLoad
        imagen.CreateOptions = BitmapCreateOptions.IgnoreImageCache
        imagen.UriSource = Uri(archivo)
        imagen.EndInit()
        imagen.Freeze()
        return int(info["pagina"]), int(info["total"]), imagen
    finally:
        if os.path.isfile(archivo):
            os.remove(archivo)
        os.rmdir(carpeta)


def iniciar(dispatcher, trabajo, terminar):
    from System import Action
    from System.Threading import Thread, ThreadStart

    def ejecutar():
        try:
            resultado = trabajo()
        except Exception:
            resultado = None
        if not dispatcher.HasShutdownStarted:
            dispatcher.BeginInvoke(Action(lambda: terminar(resultado)))

    try:
        hilo = Thread(ThreadStart(ejecutar))
        hilo.IsBackground = True
        hilo.Start()
    except Exception:
        terminar(None)
