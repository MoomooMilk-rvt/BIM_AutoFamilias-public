"""Acceso a modelos de visión. Las credenciales de sesión se reciben por stdin."""
import base64
import io
import json
import time
from pathlib import Path
from urllib.parse import urlsplit

from contrato import Extraccion

def reintentar(llamada):
    for intento in range(3):
        try:
            return llamada()
        except Exception as exc:
            codigo = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            if codigo not in (429, 503) or intento == 2:
                raise
            time.sleep(2 ** (intento + 1))


PERFILES = {x["id"]: x for x in json.loads(
    (Path(__file__).parent / "perfiles.json").read_text(encoding="utf-8-sig"))}
CLAUDE = PERFILES["claude"]["url"]
OPENAI = PERFILES["openai"]["url"]
OLLAMA = PERFILES["ollama"]["url"]
MISTRAL = PERFILES["mistral"]["url"]


class ErrorProveedor(RuntimeError):
    pass


class ErrorConfiguracion(ValueError):
    """Diagnóstico de campos sin incluir los valores recibidos."""


def perfil_sesion(sesion):
    perfil = sesion.get("proveedor") or ("compatible" if sesion.get("url") else "gemini")
    if perfil not in PERFILES:
        raise ErrorConfiguracion("Selecciona un proveedor de la lista.")
    return perfil


def configurar(config, sesion, web):
    perfil = perfil_sesion(sesion)
    url = str(sesion.get("url") or "").strip()
    modelo = str(sesion.get("modelo") or "").strip()
    clave = (sesion.get("clave") or "").strip()
    if perfil == "compatible":
        try:
            partes = urlsplit(url)
            puerto = partes.port
        except ValueError:
            raise ErrorConfiguracion("Corrige el dominio y puerto HTTPS.") from None
        if (partes.scheme != "https" or not partes.hostname or "@" in partes.netloc or
                partes.query or partes.fragment or partes.path in ("", "/") or
                any(c.isspace() or c == "\\" for c in url) or puerto == 0):
            raise ErrorConfiguracion("Indica una URL HTTPS completa con ruta, sin credenciales ni consultas.")
    else:
        destino = PERFILES[perfil]["url"]
        if url and url != destino:
            raise ErrorConfiguracion("La dirección no corresponde al proveedor seleccionado.")
        url = destino
    if web and perfil != "gemini":
        raise ErrorConfiguracion("La búsqueda web solo está disponible con Gemini.")
    if perfil == "gemini":
        modelo = modelo or str(config.get("modelo") or "gemini-3.5-flash-lite").strip()
        clave = clave or (config.get("gemini_api_key") or "").strip()
    if not modelo or any(c.isspace() for c in modelo):
        raise ErrorConfiguracion("Escribe el identificador del modelo de visión sin espacios.")
    if perfil == "ollama":
        if clave or "cloud" in modelo.lower() or "://" in modelo:
            raise ErrorConfiguracion("Usa un modelo instalado en Ollama local, sin clave ni modelos cloud.")
    elif (not clave or clave.startswith("PEGA_AQUI") or not clave.isascii()
          or not clave.isprintable() or any(c.isspace() for c in clave)):
        raise ErrorConfiguracion("Indica una clave de API de este proveedor, sin espacios.")
    return url, modelo, clave


def mensaje_error(exc):
    codigo = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return "No se pudo conectar. Comprueba la red y que el servicio esté activo."
    mensajes = {
        400: "Comprueba que el modelo admita imágenes y respuesta JSON.",
        401: "El proveedor rechazó la clave. Revisa la credencial de este servicio.",
        403: "Revisa los permisos de la cuenta y el acceso al modelo.",
        404: "Comprueba el identificador del modelo y la dirección del servicio.",
        413: "La ficha excede el tamaño permitido. Selecciona menos páginas.",
        422: "El servicio rechazó el formato. Revisa la compatibilidad del modelo.",
        429: "Revisa la cuota y espera antes de volver a consultar.",
        503: "Servicio temporalmente no disponible. Inténtalo más tarde.",
    }
    if codigo in mensajes:
        return f"HTTP {codigo} · {mensajes[codigo]}"
    if isinstance(exc, RespuestaIncompleta):
        return "El modelo no entregó un JSON completo. Selecciona menos páginas o cambia de modelo."
    return "No se pudo consultar el modelo. Revisa el servicio, la conexión y la configuración."


class RespuestaIncompleta(RuntimeError):
    pass


def imagen_url(img):
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def peticion(ajustes, prompt, imagenes, esquema):
    url, modelo, clave = ajustes
    texto = prompt + "\nResponde solo con JSON válido según este esquema: " + json.dumps(esquema)
    fotos = [imagen_url(img) for img in imagenes]
    headers = {"Content-Type": "application/json"}
    cuerpo = {"model": modelo}
    if url == OLLAMA:
        cuerpo.update(stream=False, format="json", messages=[{
            "role": "user", "content": texto, "images": [f.split(",", 1)[1] for f in fotos]}])
    elif url == CLAUDE:
        headers.update({"x-api-key": clave, "anthropic-version": "2023-06-01"})
        bloques = [{"type": "text", "text": texto}]
        bloques.extend({"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                    "data": f.split(",", 1)[1]}} for f in fotos)
        cuerpo.update(max_tokens=8192, messages=[{"role": "user", "content": bloques}])
    else:
        headers["Authorization"] = "Bearer " + clave
        if url == OPENAI:
            bloques = [{"type": "input_text", "text": texto}]
            bloques.extend({"type": "input_image", "image_url": f} for f in fotos)
            cuerpo.update(store=False, input=[{"role": "user", "content": bloques}],
                          text={"format": {"type": "json_object"}})
        else:
            bloques = [{"type": "text", "text": texto}]
            bloques.extend({"type": "image_url", "image_url": f if url == MISTRAL else {"url": f}}
                           for f in fotos)
            cuerpo.update(messages=[{"role": "user", "content": bloques}],
                          response_format={"type": "json_object"})
    return headers, json.dumps(cuerpo).encode("utf-8")


def texto_respuesta(url, datos):
    if url == OPENAI:
        if datos.get("status") != "completed":
            raise RespuestaIncompleta
        bloques = [b for m in datos.get("output", []) if m.get("type") == "message"
                   for b in m.get("content", [])]
        if any(b.get("type") == "refusal" for b in bloques):
            raise RespuestaIncompleta
        texto = "".join(b["text"] for b in bloques if b.get("type") == "output_text")
    elif url == CLAUDE:
        if datos.get("stop_reason") != "end_turn":
            raise RespuestaIncompleta
        texto = "".join(b["text"] for b in datos["content"] if b["type"] == "text")
    elif url == OLLAMA:
        if not datos.get("done") or datos.get("done_reason") not in (None, "stop"):
            raise RespuestaIncompleta
        texto = datos["message"]["content"]
    else:
        opcion = (datos.get("choices") or [{}])[0]
        if opcion.get("finish_reason") not in (None, "stop") or opcion.get("message", {}).get("refusal"):
            raise RespuestaIncompleta
        texto = opcion.get("message", {}).get("content")
        if isinstance(texto, list):
            texto = "".join(b["text"] for b in texto if b.get("type") == "text")
    if not isinstance(texto, str) or not texto.strip():
        raise RespuestaIncompleta
    return texto


def consultar_http(ajustes, prompt, imagenes, esquema):
    import http.client
    url = ajustes[0]
    partes = urlsplit(url)
    headers, cuerpo = peticion(ajustes, prompt, imagenes, esquema)

    def enviar():
        cliente = http.client.HTTPConnection if url == OLLAMA else http.client.HTTPSConnection
        conexion = cliente(partes.hostname, partes.port, timeout=90)
        try:
            conexion.request("POST", partes.path, body=cuerpo, headers=headers)
            resp = conexion.getresponse()
            if resp.status != 200:
                error = RuntimeError("El proveedor rechazó la solicitud.")
                error.status_code = resp.status
                raise error
            datos = resp.read(8 * 1024 * 1024 + 1)
            if len(datos) > 8 * 1024 * 1024:
                raise RespuestaIncompleta
            return texto_respuesta(url, json.loads(datos))
        finally:
            conexion.close()
    return reintentar(enviar)


def consultar(ajustes, prompt, imagenes):
    url, modelo, clave = ajustes
    from equipos.registro import EQUIPOS
    esquema = Extraccion.model_json_schema()
    esquema["properties"]["tipo_equipo"]["enum"] = [*EQUIPOS, "desconocido"]
    if url:
        return consultar_http(ajustes, prompt, imagenes, esquema), None

    from google import genai
    from google.genai import types
    http = types.HttpOptions(timeout=90000, retry_options=types.HttpRetryOptions(attempts=1))
    cliente = genai.Client(api_key=clave, http_options=http)
    opciones = types.GenerateContentConfig(response_mime_type="application/json",
                                           response_json_schema=esquema, temperature=0)
    try:
        resultado = reintentar(lambda: cliente.models.generate_content(
            model=modelo, contents=[prompt] + imagenes, config=opciones))
        if not resultado.text:
            raise RespuestaIncompleta
        return resultado.text, cliente
    except Exception:
        cliente.close()
        raise
