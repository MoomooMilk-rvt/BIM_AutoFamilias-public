# Añadir un equipo

Las ocho recetas originales conservan sus constructores. Cada carpeta contiene un `equipo.json` con el nombre para pyRevit, instrucciones para el modelo, medidas obligatorias, equivalencias de catálogo y un caso sintético. El motor y el selector consultan el mismo registro.

## Ejemplo de desarrollo

Crea `equipos/caja_demo/equipo.json` en una copia de trabajo. El ejemplo no corresponde a un producto ni tiene conexiones.

```json
{
  "nombre": "Caja de prueba",
  "instrucciones": "W ancho, D fondo y H alto del cuerpo.",
  "obligatorias": ["W", "D", "H"],
  "alias": {"w": "Ancho_mm", "d": "Fondo_mm", "h": "Alto_mm"},
  "ejemplo_sintetico": {"W": 250, "D": 150, "H": 400}
}
```

Añade `equipos/caja_demo/receta.py` con esta función. Sólo se instalan módulos del equipo de desarrollo revisados junto con el complemento. No copies código de adjuntos o fichas en esa carpeta.

```python
def construir(info):
    c = info["cotas"]
    w, d, h = c["W"], c["D"], c["H"]
    return {
        "metadata": {"categoria": "Generic Models", "nombre_familia": "Caja",
                     "advertencias": ["Ejemplo sintético sin conexiones."]},
        "geometria": [{"tipo": "caja", "id": "cuerpo", "origen": [0, 0, h/2],
                       "dimensiones": [w, d, h], "material": None}],
        "tipos": [{"nombre": "Base", "parametros": {}}],
        "conectores": []
    }
```

Ejecuta `python extraer_ficha.py --diagnostico` y `python -m pytest -q tests` desde motor_py3. Agrega pruebas para dos tamaños, un dato ausente, fusión, unidades y puertos. Cada receta trabaja sobre una sola fila con medidas normalizadas. La generación exige resolver primero los datos obligatorios. Identifica los supuestos y usa sólo conexiones funcionales. Verifica la categoría, plantilla y flexión en Revit antes de publicar. Una primitiva, un dominio o una clasificación IFC nueva pueden requerir cambios adicionales.
