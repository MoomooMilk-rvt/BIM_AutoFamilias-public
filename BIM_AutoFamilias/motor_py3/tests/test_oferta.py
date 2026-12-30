"""Oferta sintética para comprobar el aislamiento entre modelos sin invocar IA."""
import pytest

import autofamilias_editor as editor
import extraer_ficha as motor
import oferta
from contrato import Caracteristica, Fila
from test_v2 import ejemplo, medida
from variantes_cli import recalcular


def dato(valor, nombre="color", pieza="gabinete_principal", **kw):
    return Caracteristica(nombre=nombre, valor=valor, pieza=pieza, pagina=2,
                          evidencia=kw.pop("evidencia", f"{nombre} {valor}"), **kw)


def modelos():
    lectura = ejemplo()
    lectura.modelo = "Modelo A"
    lectura.caracteristicas = [dato("Blanco"), dato("IP54", "protección", "equipo")]
    lectura.caracteristicas_comunes = [dato("Mate", "acabado", "exterior")]
    lectura.catalogo_filas = [
        Fila(nombre="Modelo " + letra, medidas=[medida("W", ancho), medida("D", 170), medida("H", 305)],
             caracteristicas=datos)
        for letra, ancho, datos in [
            ("A", 241, [dato("#146B85"), dato("Acero", "material")]),
            ("B", 320, [dato("RGB(202, 91, 32)")]),
            ("C", 380, [dato("#008080", condicion="opcional"), dato("Rojo", condicion="visual")])]]
    info, campos, pendientes, fuentes = motor.preparar(lectura, [1, 2])
    assert not pendientes
    return motor.construir_modelo(info, campos, fuentes, {})


def test_oferta_por_tipo():
    modelo = modelos()
    a, b, c = modelo["family_spec"]["extras"]["variantes"]
    pa, pb, pc = [t["parametros"] for t in modelo["tipos"]]
    assert "IP54" in pa["AF_Oferta_Caracteristicas"]
    assert "Acero" in pa["AF_Oferta_Material"] and "Blanco" not in pa["AF_Oferta_Color"]
    assert "AF_Oferta_Caracteristicas" not in pb and "AF_Oferta_Material" not in pb
    assert "AF_Oferta_Color" not in pc and "opcional" in pc["AF_Oferta_Revision"]
    assert "ficha:p2" in pc["AF_Oferta_Acabado"]
    for v, rgb in ((a, (20, 107, 133)), (b, (202, 91, 32)), (c, None)):
        assert editor.rgb_material(v["geometria"][0]["material"]) == rgb
        assert all("rgb_ficha" not in p for p in v["geometria"][1:])
    nueva, tipo = recalcular(dict(variante=b, fila=modelo["tipos"][1], cambios={"W": 345},
                                  equipo="tablero_control"))
    assert nueva["oferta"] == b["oferta"]
    assert nueva["geometria"][0]["rgb_ficha"] == [202, 91, 32]
    assert tipo["parametros"]["AF_Oferta_Color"] == pb["AF_Oferta_Color"]


@pytest.mark.parametrize("valores", [
    [dato("RAL 7016")], [dato("RGB(0, 999, 0)")], [dato("#112233", condicion="opcional")],
    [dato("#FF0000", evidencia="Color rojo")], [dato("#112233"), dato("#445566")],
    [dato("#111111", pieza="equipo")], [dato("#112233", condicion="visual")], [dato(None)]])
def test_no_pintar(valores):
    lectura = ejemplo()
    lectura.caracteristicas = valores
    registros = oferta.seleccionar(oferta.recopilar(lectura, [2]), "X", True)
    v = dict(geometria=[dict(id="gabinete_principal", material="Acero")])
    oferta.aplicar(v, dict(parametros={}), registros)
    assert v["geometria"][0]["material"] == "Acero"
    assert not any(e.get("aplicado") for e in v["oferta"])


def test_pagina_y_cita(tmp_path):
    lectura = ejemplo()
    lectura.caracteristicas = [dato("#112233")]
    with pytest.raises(ValueError):
        oferta.recopilar(lectura, [1])
    oferta.cotejar_colores(lectura, tmp_path / "foto.png", [2])
    assert lectura.caracteristicas[0].condicion == "visual"


def test_fila_sustituye_codigo_comun_sin_reinterpretar_ral():
    lectura = ejemplo()
    lectura.caracteristicas_comunes = [dato("#112233", "codigo_color")]
    lectura.catalogo_filas = [Fila(nombre="X", medidas=[], caracteristicas=[dato("RAL 7016")])]
    registros = oferta.seleccionar(oferta.recopilar(lectura, [2]), "X", True)
    assert [c["estado"] for c in registros] == ["sustituido", "ok"]


def test_colores_incompatibles_y_exterior():
    lectura = ejemplo()
    lectura.caracteristicas = [dato("#112233", pieza="exterior"), dato("#445566"),
                                dato("#FFFF00", "codigo_color")]
    registros = oferta.seleccionar(oferta.recopilar(lectura, [2]), "X", True)
    v = dict(geometria=[dict(id=n) for n in ("gabinete_principal", "puerta_frontal", "selector_rotativo")])
    oferta.aplicar(v, dict(parametros={}), registros)
    assert [c["estado"] for c in registros] == ["ok", "conflicto", "conflicto"]
    assert [p.get("rgb_ficha") for p in v["geometria"]] == [None, [17, 34, 51], None]


def test_cotejo_con_texto_real_del_pdf(tmp_path):
    # PDF mínimo con una sola cita. El segundo valor no aparece en el documento.
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    stream = b"BT /F1 12 Tf 30 50 Td (Color #146B85) Tj ET"
    for obj in (b"<< /Type /Catalog /Pages 2 0 R >>",
                b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 100] /Contents 4 0 R "
                b"/Resources << /Font << /F1 5 0 R >> >> >>",
                b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (len(offsets), obj)
    inicio = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets:
        pdf += b"%010d 00000 n \n" % offset
    pdf += b"trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n%d\n%%%%EOF\n" % inicio
    ruta = tmp_path / "sintetico.pdf"
    ruta.write_bytes(pdf)
    lectura = ejemplo()
    lectura.caracteristicas = [dato("#146B85"), dato("#222222")]
    for campo in lectura.caracteristicas:
        campo.pagina = 1
    oferta.cotejar_colores(lectura, ruta, [1])
    assert [campo.condicion for campo in lectura.caracteristicas] == ["incluido", "visual"]


def test_parametro_material_independiente_de_la_geometria():
    from autofamilias_variantes import separar_materiales
    variantes = modelos()["family_spec"]["extras"]["variantes"]
    perfiles, colores = separar_materiales(variantes)
    assert colores["gabinete_principal"][:2] == ["AF_Ficha_146B85", "AF_Ficha_CA5B20"]
    assert [v["geometria"][0]["dimensiones"][0] for v in perfiles] == [241, 320, 380]
    assert len({v["geometria"][0]["material"] for v in perfiles}) == 1
    assert variantes[1]["geometria"][0]["material"] == "AF_Ficha_CA5B20"
