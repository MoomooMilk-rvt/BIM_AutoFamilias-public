"""Extracción y contrato de intercambio. La longitud canónica es el milímetro."""
from typing import Literal
from functools import lru_cache
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

from equipos.registro import EQUIPOS

OBLIGATORIAS = {k: tuple(v["obligatorias"]) for k, v in EQUIPOS.items()}


class Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Medida(Estricto):
    nombre: str = Field(min_length=1)
    valor: float | None
    unidad: str | None
    pagina: PositiveInt | None
    evidencia: str | None


class Caracteristica(Estricto):
    nombre: str = Field(min_length=1, max_length=64)
    valor: str | None = Field(max_length=180)
    pieza: str = Field(default="equipo", min_length=1, max_length=90)
    condicion: Literal["incluido", "opcional", "visual"] = "incluido"
    pagina: PositiveInt
    evidencia: str = Field(min_length=1, max_length=240)


class Fila(Estricto):
    nombre: str = Field(min_length=1)
    medidas: list[Medida]
    caracteristicas: list[Caracteristica] = []


class Extraccion(Estricto):
    tipo_equipo: str
    fabricante: str | None
    modelo: str | None
    montaje: str | None = None
    tipo_cabeza: str | None = None
    tamano: str | None = None
    potencia: str | None = None
    cotas: list[Medida]
    catalogo_filas: list[Fila]
    caracteristicas: list[Caracteristica] = []
    caracteristicas_comunes: list[Caracteristica] = []


class Parametro(Estricto):
    valor: float | str | None
    unidad: str | None
    fuente: str | None = Field(pattern=r"^(manual|supuesto|ficha:p[1-9][0-9]*|web:https?://.+)$")
    estado: Literal["ok", "supuesto", "NeedsInput", "conflicto"]
    evidencia: str | None = None

    @model_validator(mode="after")
    def coherente(self):
        if self.estado == "ok" and (self.valor is None or not self.fuente or self.fuente == "supuesto"):
            raise ValueError("Falta el dato o la fuente.")
        if self.estado == "NeedsInput" and self.valor is not None:
            raise ValueError("NeedsInput requiere un valor nulo.")
        if (self.estado == "supuesto") != (self.fuente == "supuesto"):
            raise ValueError("Revisa el supuesto.")
        return self


Vector = tuple[float, float, float]


class Pieza(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    id: str
    tipo: Literal["caja", "cilindro", "tanque_revolucion"]
    origen: Vector
    expresiones: dict[str, str] = {}


class Puerto(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    id: str
    disciplina: Literal["Piping", "Duct", "HVAC"]
    origen: Vector
    direccion: Vector


class Tipo(Estricto):
    nombre: str
    parametros: dict


class FamilySpec(Estricto):
    version: Literal["1.0"] = "1.0"
    tipo_equipo: str
    categoria: str
    plantilla: str | None
    parametros: dict[str, Parametro]
    planos: list[dict] = []
    geometria: list[Pieza]
    conectores: list[Puerto]
    tipos: list[Tipo]
    pendientes: list[str]
    extras: dict = {}


@lru_cache
def unidades():
    import pint
    return pint.UnitRegistry()


def normalizar(campo):
    nombre = campo.nombre.lower()
    destino = {"capacidad_litros": "L", "tara_kg": "kg", "voltaje_v": "V",
               "min_hp": "hp", "max_hp": "hp"}.get(nombre, "mm")
    if campo.valor is None or not campo.unidad or not campo.pagina or not campo.evidencia:
        return Parametro(valor=None, fuente=None, unidad=destino, estado="NeedsInput")
    origen = {"pulg": "inch", '"': "inch", "in": "inch", "pulgadas": "inch",
              "litros": "L", "HP": "hp"}.get(campo.unidad, campo.unidad)
    if origen not in ("mm", "cm", "m", "inch", "ft", "L", "l", "kg", "g", "lb", "V", "hp"):
        raise ValueError(f"Revisa la unidad de {campo.nombre}.")
    valor = unidades().Quantity(campo.valor, origen).to(destino).magnitude
    return Parametro(valor=round(valor, 6), fuente=f"ficha:p{campo.pagina}", unidad=destino,
                     evidencia=campo.evidencia, estado="ok")


def convertir(campos, paginas):
    salida = {}
    for campo in campos:
        if campo.pagina and campo.pagina not in paginas:
            raise ValueError(f"La página de {campo.nombre} no se envió al análisis.")
        dato = normalizar(campo)
        previo = salida.get(campo.nombre)
        if previo and previo.estado == "conflicto":
            continue
        if previo and previo.valor is not None:
            if dato.valor is None:
                continue
            if previo.valor != dato.valor:
                dato = Parametro(valor=None, unidad=dato.unidad, fuente=None, estado="conflicto")
        salida[campo.nombre] = dato
    return salida


def adaptar(tipo, modelo, parametros, pendientes, extras=None):
    meta = modelo["metadata"]
    for clave in meta.get("cotas_por_defecto", []):
        parametros.setdefault(clave, Parametro(valor=None, unidad="mm", fuente="supuesto", estado="supuesto"))
    return FamilySpec(tipo_equipo=tipo, categoria=meta["categoria"], plantilla=meta.get("plantilla_rft"),
                      parametros=parametros, pendientes=pendientes, geometria=modelo["geometria"],
                      tipos=modelo["tipos"], conectores=modelo.get("conectores", []), extras=extras or {})
