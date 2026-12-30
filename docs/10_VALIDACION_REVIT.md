# AutoFamilias · Validación en Revit

**2.0.0-alpha.3 · 29 de diciembre de 2026**

[Actualizar el complemento](08_ACTUALIZACION.md) · [Probar el catálogo y el visor](09_EJECUCION_V2.md) · [Volver al índice](00_LEEME.md)

## Qué se comprobó

La prueba abrió el editor WPF, generó familias, las guardó y volvió a abrir los RFA en cada versión de Revit. Después recorrió los tipos en orden inverso para comprobar que la geometría se conservaba al cambiar de tamaño. Los conteos de sólidos y puertos suman las observaciones de todos los tipos.

| Versión | Familias aprobadas | Tipos | Sólidos visibles | Puertos |
|---|---:|---:|---:|---:|
| Revit 2024 | 16 de 16 | 37 | 691 | 32 |
| Revit 2025 | 16 de 16 | 37 | 691 | 32 |

Se usaron ocho casos de la carpeta `revit_manual` y ocho ejemplos sintéticos, uno por receta. Los resúmenes por caso están en `qa/resultados/2024.json` y `qa/resultados/2025.json`. Las 167 pruebas del motor y de integración se ejecutaron por separado.

- **Catálogo.** En la ventana se editó W del modelo B a 320 mm. A conservó 241 mm. El catálogo histórico combina la base con su fila de 120 L y conserva los datos propios de cada variante. Las 17 entradas originales dan 16 filas distintas. Sigue bloqueada la fila histórica de 1.000 L por una discrepancia de escala.
- **Geometría.** Se contrastaron posición, volumen y material declarado. Para los tanques se comprobó también la longitud exterior. El control admite 0,5 mm de diferencia de posición y 0,1 % en volumen.
- **Conexiones.** Se verificaron cantidad, posición, dirección, dominio y dimensiones de los puertos previstos. Cuando el ejemplo carece de datos de conexión se comprueba la omisión. Queda por probar la conexión a redes de un proyecto real.

## Ejemplos reabiertos

![Bomba diésel sintética en el editor de familias de Revit 2024](identidad/revit-2024-bomba.png)

**Revit 2024 · Bomba de carcasa partida con motor diésel.** Los símbolos de colores corresponden a los conectores del editor. El ejemplo se construyó con datos sintéticos para probar la receta.

![Tanque horizontal de la tabla INGUSA en Revit 2025](identidad/revit-2025-tanque.png)

**Revit 2025 · Tanque horizontal.** La familia usa nueve tamaños de la tabla comercial INGUSA, separada del catálogo histórico. No se asignó diámetro a la salida de gas porque falta ese valor en la tabla.

## Qué cambió desde la segunda alfa

Se corrigieron los desplazamientos de caras al cambiar de tipo, los perfiles curvos, la asociación de diámetros y la lectura de parámetros en plantillas de distintos idiomas. Los cuerpos curvos de varias tallas usan geometría por tipo y visibilidad controlada. El cambio entre tallas de catálogo está probado. La interpolación libre entre dimensiones queda fuera de este ensayo.

El lector de PDF ajusta la resolución de planos grandes al límite de memoria. La prueba local de **17 PDF públicos, 33 filas y 126 cotas** coincidió en 126 valores con las referencias del proyecto. Gemini devolvió HTTP 401 en la primera solicitud. Se detuvo el lote sin reintentos y sin enviar las otras 16 fichas. La precisión de la IA sigue sin medir.

## Repetir el ensayo

Sigue el [instructivo de actualización](08_ACTUALIZACION.md). Ejecuta `qa/ejecutar.py` con la versión instalada y vinculada a pyRevit. El proceso crea una carpeta nueva dentro de `BIM_AutoFamilias/salidas`. Usa los ejemplos incluidos y sustituye los diálogos de confirmación y guardado durante la prueba. No requiere un proyecto del usuario ni una consulta de IA.

En la entrega local, `AutoFamilias-QA-Revit-2024-2025.zip` contiene una carpeta por año. Extrae la carpeta completa para conservar cada RFA junto a su catálogo TXT cuando corresponda, su informe previo y el control de reapertura. Abre el RFA con la versión indicada. Usa una copia para pruebas de carga y conexión.

## Límites de esta entrega

Faltan ensayos en Revit 2023, 2026 y 2027, la revisión interactiva de accesibilidad y la aceptación del autor en proyecto. Antes de distribuir, revisa el inventario de dependencias y define la licencia del complemento. El repositorio conserva su visibilidad privada.

### Dependencias

El archivo `docs/dependencias-python.json` registra las 87 distribuciones del entorno de prueba, incluidas las herramientas de instalación y pruebas. Los datos proceden de los metadatos instalados. El ZIP del complemento contiene código y documentación. El preparador instala las dependencias por separado.

El lector actual usa [pypdfium2 y PDFium](https://pypi.org/project/pypdfium2/) con avisos de terceros. La revisión de distribución debe incluir [pyRevit](https://github.com/pyrevitlabs/pyRevit/blob/develop/LICENSE.txt), [CadQuery](https://github.com/CadQuery/cadquery/blob/master/LICENSE) e [IfcOpenShell](https://docs.ifcopenshell.org/introduction). El inventario deja constancia de las versiones probadas y no concede permisos de redistribución.
