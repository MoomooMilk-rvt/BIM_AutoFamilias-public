import json
from unittest.mock import Mock
import pytest
from PIL import Image

from proveedores import CLAUDE, consultar


@pytest.mark.parametrize("url", [CLAUDE, "https://example.invalid/v1/chat/completions"])
def test_transporte_simulado(url, monkeypatch):
    conexion = Mock()
    monkeypatch.setattr("http.client.HTTPSConnection", lambda *args, **kwargs: conexion)
    respuesta = conexion.getresponse.return_value
    respuesta.status = 200
    if url == CLAUDE:
        datos = {"stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}]}
    else:
        datos = {"choices": [{"message": {"content": "{}"}}]}
    respuesta.read.return_value = json.dumps(datos).encode()
    ajustes = url, "modelo-simulado", "credencial-de-prueba"
    assert consultar(ajustes, "prompt", [Image.new("RGB", (16, 16))]) == ("{}", None)
    peticion = conexion.request.call_args.kwargs
    assert b"credencial-de-prueba" not in peticion["body"]
    bloque = json.loads(peticion["body"])["messages"][0]["content"][1]
    if url == CLAUDE:
        assert bloque["source"]["media_type"] == "image/png"
        assert "Authorization" not in peticion["headers"]
        respuesta.read.return_value = b'{"stop_reason":"max_tokens"}'
        with pytest.raises(RuntimeError):
            consultar(ajustes, "prompt", [])
    else:
        assert bloque["image_url"]["url"].startswith("data:image/png;base64,")
        assert "x-api-key" not in peticion["headers"]
    assert conexion.close.called


@pytest.mark.parametrize("perfil", ["openai", "claude", "mistral", "groq", "openrouter", "compatible", "ollama"])
def test_perfiles_de_vision_sin_red(monkeypatch, perfil):
    from proveedores import configurar, PERFILES
    local = perfil == "ollama"
    sesion = dict(proveedor=perfil, modelo="vision-demo", clave="" if local else "prueba")
    if perfil == "compatible":
        sesion["url"] = "https://example.invalid/v1/chat/completions"
    ajustes = configurar({"gemini_api_key": "ajena"}, sesion, False)
    assert ajustes[0] == sesion.get("url", PERFILES[perfil]["url"])
    conexion = Mock()
    constructor = Mock(return_value=conexion)
    monkeypatch.setattr("http.client.HTTPConnection" if local else "http.client.HTTPSConnection", constructor)
    respuesta = conexion.getresponse.return_value
    respuesta.status = 200
    datos = {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
    if perfil == "openai":
        datos = {"status": "completed", "output": [{"type": "reasoning"}, {"type": "message",
                 "content": [{"type": "output_text", "text": "{}"}]}]}
    if perfil == "claude":
        datos = {"stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}]}
    if local:
        datos = {"done": True, "done_reason": "stop", "message": {"content": "{}"}}
    respuesta.read.return_value = json.dumps(datos).encode()
    assert consultar(ajustes, "prompt", [Image.new("RGB", (2, 3))]) == ("{}", None)
    kw = conexion.request.call_args.kwargs
    assert b"ajena" not in kw["body"] and b"prueba" not in kw["body"]
    cuerpo = json.loads(kw["body"])
    assert cuerpo["model"] == "vision-demo"
    if local:
        constructor.assert_called_once_with("127.0.0.1", 11434, timeout=90)
        assert kw["headers"] == {"Content-Type": "application/json"}
        assert cuerpo["messages"][0]["images"][0].startswith("iVBOR")
        assert not cuerpo["stream"] and cuerpo["format"] == "json"
    elif perfil == "claude":
        assert kw["headers"]["x-api-key"] == "prueba"
    elif perfil == "openai":
        assert cuerpo["store"] is False and cuerpo["input"][0]["content"][1]["type"] == "input_image"
        assert cuerpo["text"]["format"]["type"] == "json_object"
    else:
        imagen = cuerpo["messages"][0]["content"][1]["image_url"]
        assert (imagen if perfil == "mistral" else imagen["url"]).startswith("data:image/png;base64,")
        assert kw["headers"]["Authorization"] == "Bearer prueba"
    conexion.close.assert_called_once()


@pytest.mark.parametrize("perfil,otro", [
    ("openai", {"url": "https://example.invalid/v1"}), ("groq", {"clave": ""}),
    ("ollama", {"modelo": "gemma4:cloud", "clave": ""}), ("ollama", {}),
    ("ollama", {"url": "http://example.invalid/api/chat", "clave": ""}),
    ("compatible", {"url": "http://127.0.0.1:11434/api/chat"}),
    ("compatible", {"url": "https://:demo@example.invalid/api"}),
    ("gemini", {"url": "https://example.invalid/v1"}), ("otro", {})])
def test_no_reenvia_credenciales_ni_redirige(perfil, otro):
    from proveedores import configurar
    sesion = {"proveedor": perfil, "modelo": "demo", "clave": "ficticia", **otro}
    with pytest.raises(ValueError):
        configurar({"gemini_api_key": "ajena"}, sesion, False)


@pytest.mark.parametrize("perfil,datos", [
    ("openai", {"status": "incomplete"}),
    ("openai", {"status": "completed", "output": [{"type": "message", "content": [{"type": "refusal"}]}]}),
    ("ollama", {"done": True, "done_reason": "length"}),
    ("groq", {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]}),
    ("openrouter", {"choices": []})])
def test_rechaza_respuestas_parciales(perfil, datos):
    from proveedores import texto_respuesta, PERFILES, RespuestaIncompleta
    with pytest.raises(RespuestaIncompleta):
        texto_respuesta(PERFILES[perfil]["url"], datos)


def test_error_401_no_reintenta_ni_imprime_datos(monkeypatch):
    from proveedores import OPENAI, mensaje_error
    conexion = Mock()
    monkeypatch.setattr("http.client.HTTPSConnection", Mock(return_value=conexion))
    conexion.getresponse.return_value.status = 401
    with pytest.raises(RuntimeError) as fallo:
        consultar((OPENAI, "modelo", "no-imprimir"), "prompt", [])
    assert conexion.request.call_count == 1
    assert "401" in mensaje_error(fallo.value) and "no-imprimir" not in mensaje_error(fallo.value)


def test_comprobar_no_abre_ficha_ni_consulta(monkeypatch, tmp_path, capsys):
    import io
    import sys
    import extraer_ficha as motor
    import proveedores
    consulta = Mock(side_effect=AssertionError)
    monkeypatch.setattr(proveedores, "consultar", consulta)
    monkeypatch.setattr(motor, "cargar_config", Mock(side_effect=AssertionError))
    monkeypatch.setattr(motor, "SALIDA_JSON", tmp_path / "ultimo_modelo.json")
    monkeypatch.setattr(sys, "argv", ["cli", "--sesion", "--comprobar"])
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"proveedor":"openai","clave":"ficticia","modelo":"demo"}'))
    assert motor.main() == 0
    consulta.assert_not_called()
    assert not list(tmp_path.iterdir())
    assert "ficticia" not in capsys.readouterr().out
