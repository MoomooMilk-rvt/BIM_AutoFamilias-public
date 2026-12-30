# Referencias dimensionales

Desde motor_py3 ejecuta `python -m eval.corpus CARPETA` con los PDF que figuran en [referencias.json](referencias.json). Cada entrada incluye el enlace original, nombre de archivo, SHA-256, página y dimensiones de control en mm. Si cambia una edición hay que volver a cotejar el dibujo. No se redistribuyen los PDF.

Los 12 planos [Hammond HJ](https://www.hammfg.com/electrical/products/industrial/hj) miden el cuerpo nominal en pulgadas, sin puerta ni orejas. Sólo se prueba la envolvente. Los cuatro catálogos de cortinas de aire de [Soler & Palau](https://statics.solerpalau.com/media/import/documentation/ES_COR-NW.pdf) usan las columnas A, B y C para alto, largo y fondo. Se compara la fila dimensional, sin inferir una variante eléctrica.

Para [INGUSA TCA](https://www.grupoingusa.com.mx/files/TCA-TE-DOM-COM-R01__12nov.pdf) usa el nombre local TCA.pdf. La página 2 contiene nueve filas horizontales y una vertical que se excluye. Se verifican seis cotas por fila de la tabla comercial en centímetros.

El lector local reconoce exclusivamente estas tres disposiciones de texto y se evalúa sobre los mismos documentos de desarrollo. No sirve para estimar precisión en documentos nuevos.

Para evaluar extracciones independientes ejecuta `python -m eval.corpus CARPETA --predicciones`. Un archivo por PDF, con el mismo nombre y extensión .json. Cada clave es el identificador de fila de modelos_mm y su valor es el diccionario de parámetros de FamilySpec de esa fila. Ejemplo parcial

    {"1000":{"L":{"valor":1080,"unidad":"mm","estado":"ok"}}}

El informe muestra aciertos y total por campo, y localiza las diferencias. Los archivos ausentes cuentan como fallos. Ninguno de estos comandos solicita inferencia ni necesita claves.
