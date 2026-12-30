"""Verificación real de geometría e intercambio. Requiere las dependencias CAD."""
import pytest

from test_catalogo_variantes import CASOS, ficha, generar

pytest.importorskip("cadquery")
ifc = pytest.importorskip("ifcopenshell")
from ifcopenshell.validate import validate, json_logger
from generar_cad import mallar, crear_tanque_revolucion
from exportar_ifc import exportar


@pytest.mark.parametrize("equipo", CASOS)
def test_ifc_roundtrip(equipo, tmp_path):
    modelo = generar(ficha(equipo))
    malla = mallar(modelo["geometria"])
    path = tmp_path / "válvula.ifc"
    modelo["conectores"].append({"tipo": "electrico"})
    exportar(modelo, malla, path)
    archivo = ifc.open(str(path))
    log = json_logger()
    validate(archivo, log)
    assert not log.statements
    assert archivo.by_type("IfcElement")[0].Name == modelo["tipos"][0]["nombre"]
    assert len(archivo.by_type("IfcDistributionPort")) == len(modelo["conectores"]) - 1
    assert len(archivo.by_type("IfcTriangulatedFaceSet")) == len(modelo["geometria"])
    assert archivo.by_type("IfcSIUnit")[0].Prefix == "MILLI"


def test_perfil_cerrado_tanque():
    caja = crear_tanque_revolucion(dict(radio=350, largo_recto=950, prof_cabeza=175,
                                       origen=[0, 0, 0])).val().BoundingBox()
    assert (caja.xlen, caja.ylen, caja.zlen) == pytest.approx((1300, 700, 700))
