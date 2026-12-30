# Leer una ficha y comprobar una bomba en Revit

**AutoFamilias 2.0.0-alpha.6** · [Actualizar](08_ACTUALIZACION.md) · [Plan](02_PLAN_MEJORA.md)

## Prueba sin conexión al proveedor

1. Con el motor instalado, abre **GeneradorFamilias → Abrir ficha** y elige uno de los PDF de la tabla. Mantén **Detectar equipo**. Deja Páginas en blanco para analizar las primeras cinco o indica la página de dimensiones.
2. Pulsa **Analizar ficha**. El botón procesa el documento en el equipo aunque haya un proveedor configurado. El control **Consultar web** solo tiene efecto con **Usar IA**. Esta segunda acción solicita confirmación antes de enviar la ficha y puede generar cargos.
3. Revisa las cotas de cada tipo en mm, los avisos y las conexiones. Elige una plantilla métrica de Mechanical Equipment. Genera el RFA en una carpeta de prueba distinta por ficha. Conserva el catálogo TXT junto a cada familia.
4. Abre de nuevo el RFA, recorre los tipos en **Family Types** y verifica las medidas de la tabla. Comprueba la entrada horizontal y la salida vertical, el sistema de tubería del proyecto y el espacio para los accesorios. Tanto la clase de tubería como los detalles sin cotas requieren revisión.

## Fichas originales de Pedrollo y resultados

| Plano del fabricante | Página | Tipos | Sólidos visibles sumados | Puertos sumados |
|---|---:|---:|---:|---:|
| [PK 60, 50 Hz](https://www.pedrollo.com/wp-content/uploads/schede-tecniche/EN/PKm-60_EN-datasheet_50Hz.pdf#page=2) | 2 | 2 | 50 | 4 |
| [PK 60, 60 Hz](https://www.pedrollo.com/wp-content/uploads/schede-tecniche/EN/PKm-60_EN-datasheet_60Hz.pdf#page=2) | 2 | 2 | 50 | 4 |
| [JSW 1 y 2, 50 Hz](https://www.pedrollo.com/wp-content/uploads/schede-tecniche/EN/JSW-1-2_EN-datasheet_50Hz.pdf#page=3) | 3 | 12 | 324 | 24 |

En Revit 2024 se automatizaron los controles de la ventana, la selección de archivos y la confirmación de guardado. Se tomó el JSON producido por el botón, se cargó en el generador y se volvió a abrir cada RFA. Se verificaron los sólidos y puertos por tipo en orden inverso. Los 16 tipos son el total de las tres familias. Las dos fichas PK comparten dimensiones y denominaciones. Guarda los archivos con nombres distintos según la frecuencia.

- PK tiene una envolvente de 208 × 118 × 145 mm (largo, ancho, alto). El eje de aspiración queda a 56 mm y la cara de descarga a 131 mm. Se conserva el intervalo de montaje n2 con ambos extremos.
- JSW 1 tiene una envolvente de 357 × 158 × 171 mm. JSW 2 mide 389 × 180 × 200 mm. La nota de la ficha eleva la altura a 220 mm en las versiones monofásicas de 110 V de JSW 2. La tabla combina celdas por serie. La lectura comprueba los grupos antes de distribuir las medidas.
- Se leen DN1 y DN2 como diámetros nominales y se convierten a mm. Los dos conectores usan `Global`. El modelo usa volúmenes aproximados para cuerpo, motor, aletas, apoyos y manguitos. En JSW se supone un retranqueo de aspiración del 3,5 % del largo y se mantiene la distancia publicada entre esa cara y el eje de descarga. Comprueba la posición absoluta con el fabricante antes de prefabricar tubería.

## Alcance de la lectura

El lote local produjo modelos en 21 de 26 PDF con las conexiones de red bloqueadas para el motor. Incluye las tres fichas de bombas, 12 gabinetes Hammond, cinco catálogos de cortinas de aire y un catálogo de tanques. Las 17 referencias de desarrollo conservaron las 126 cotas de control. Varios formatos se limitan a las ediciones verificadas por huella del PDF. El resultado mide estas fichas concretas. En gabinetes solo se verificaron las dimensiones del cuerpo. La receta genérica puede añadir accesorios ajenos al plano.

En dos tablas COR-FT y COR-FTW se requiere captura manual. En tres fichas de tanque sin capa de texto, el OCR de Windows sugirió el equipo. Se revisan hasta dos hojas escaneadas seleccionadas. El OCR puede unir números contiguos. Las medidas del escaneo se introducen a mano. Si el formato queda pendiente, elige el equipo y vuelve a pulsar **Analizar ficha**. Los datos obligatorios ausentes se piden antes de generar y quedan registrados como manuales.

La primera instalación puede descargar dependencias. El OCR depende del reconocimiento de texto de Windows y de la disponibilidad de PowerShell. La generación con IA se mantiene separada. Esta versión de las bombas se probó en Revit 2024. Quedan pendientes otras versiones y la validación en un proyecto real.
