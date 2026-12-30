from types import SimpleNamespace

import pytest

from autofamilias_vistas import Vistas


@pytest.fixture
def cola():
    tareas, vistas = [], []
    cola = Vistas(lambda solicitud, fin: tareas.append((solicitud, fin)), vistas.append, 16)
    return cola, tareas, vistas


def hoja(n, ancho=2):
    return n, 9, SimpleNamespace(PixelWidth=ancho, PixelHeight=1)


def test_solo_presenta_la_ultima_seleccion(cola):
    c, tareas, vistas = cola
    for n in (1, 1, 2, 3):
        c.pedir("A", n, "", 1)
    assert len(tareas) == 1
    tareas[0][1](hoja(1))
    assert not vistas and tareas[1][0] == ("A", 3, "")
    tareas[1][1](hoja(3))
    assert vistas == [hoja(3)]


def test_cambiar_ficha_con_render_activo(cola):
    c, tareas, vistas = cola
    c.pedir("A", 1, "", 1)
    c.limpiar()
    c.pedir("B", 1, "", 1)
    tareas[0][1](hoja(1))
    assert not vistas and not c.cache and tareas[1][0][0] == "B"
    c.limpiar()
    tareas[1][1](hoja(1))
    assert not vistas and not c.cache and not c.activa


def test_recortes_y_modificacion_del_archivo(cola):
    c, tareas, vistas = cola
    for texto, firma in (("", 1), ("cota", 1), ("cota", 2)):
        c.pedir("A", 1, texto, firma)
        tareas[-1][1](hoja(1))
        c.pedir("A", 1, texto, firma)
    assert len(tareas) == 3 and len(vistas) == 6 and c.bytes == 16


def test_limite_y_prioridad_de_la_hoja_reciente(cola):
    c, tareas, vistas = cola
    for n in (1, 2, 3):
        c.pedir("A", n, "", 1)
        if n == 3:
            c.pedir("A", 1, "", 1)
        tareas[-1][1](hoja(n))
    assert vistas[-1] == hoja(1) and len(vistas) == 3
    assert [k[2] for k in c.cache] == [1, 3]
    c.pedir("A", 4, "", 1)
    tareas[-1][1](hoja(4, 5))
    assert c.bytes == 16 and vistas[-1] == hoja(4, 5)


def test_error_permite_reintentar(cola):
    c, tareas, vistas = cola
    c.pedir("A", 1, "", 1)
    tareas[0][1](None)
    c.pedir("A", 1, "", 1)
    assert vistas == [None] and len(tareas) == 2


@pytest.mark.parametrize("size,esperado", [((4096, 1024), (2048, 512)), ((1024, 4096), (512, 2048)),
                                          ((200, 120), (200, 120))])
def test_limite_de_pantalla_no_amplia_recortes(size, esperado):
    from PIL import Image
    from render_preview import vista_pantalla
    with Image.new("RGB", size) as imagen:
        assert vista_pantalla(imagen).size == esperado
