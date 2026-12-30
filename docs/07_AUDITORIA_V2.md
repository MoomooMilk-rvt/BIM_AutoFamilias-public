# AutoFamilias · Integración de la V2

**29 de diciembre de 2026 · 2.0.0-alpha.1 · Prueba local**

> Este informe documenta la primera alfa. Consulta los [cambios y límites de la segunda alfa](09_EJECUCION_V2.md) para conocer el estado actual.

![Logo propuesto para AutoFamilias](identidad/autofamilias-96.png)

La extensión permite elegir entre detección automática y ocho equipos. Incorpora el tablero de control del creador y los criterios del autor. La familia con varios tipos sigue en desarrollo. **Los sólidos mantienen la forma del modelo base al cambiar de tipo.** No usar las variantes en un proyecto de producción hasta comprobar su geometría.

[Plan actualizado](02_PLAN_MEJORA.md) · [Portada](00_LEEME.md)

## Qué se comparó

Se cotejaron los cinco archivos activos de la entrega con 39ca356c, anterior a la estabilización. La integración parte de fbd929a7 para conservar las correcciones de la primera fase. Cambiaron extraer_ficha.py, script.py y ui.xaml. generar_cad.py y render_preview.py eran idénticos a la base al normalizar saltos de línea. El ZIP contenía 23 840 entradas, incluidas 23 814 bajo venv. No se ejecutó ese entorno ni se abrió su configuración privada.

Los criterios del autor proceden de Hoja1, filas 3 a 8, E14 y E21. La confirmación posterior de D7 indica fusionar el modelo base y conservar los datos de su fila. Los archivos de origen quedan identificados por SHA-256.

| Entrada | SHA-256 |
|---|---|
| Peticiones.xlsx | 52d43866aef074168872c56fd785074434d0251fa1ad856693ecce767e1c16b1 |
| BIM_AutoFamilias_v2.zip | 300eec7d4b0b627bec7a5e5edd989397a05ba533f632560572474e760ab1954c |

## Estándares del proyecto

| Evidencia en el código recibido | Riesgo | Corrección en la integración |
|---|---|---|
| extraer_ficha.py, 425–538 | El gabinete heredaba fabricante, medidas y puertos sin evidencia. | Se exigen ancho, fondo y alto. Se avisa sobre montaje y detalles aproximados. Sin diámetro documentado se omite el puerto. |
| script.py, 904–932 | El nombre de una carpeta podía activar reglas de tablero para una bomba. | La limpieza usa el equipo declarado y conserva la misma escritura de parámetros en los tipos. |
| Ambos módulos | Reglas duplicadas, umbrales sin explicación y nombres inconsistentes. | Receta modular de tablero, alias por equipo y limpieza de JSON antiguos en la biblioteca de pyRevit. |

## Peticiones del autor

| Tema | Resultado y límite |
|---|---|
| Identificación | La opción manual dirige la extracción. Mencionar NEMA o un tablero auxiliar ya no obliga a clasificar el conjunto como gabinete. Se retiró la opción genérica sin receta. |
| Costo | La combinación anterior admitía hasta 36 intentos por extracción. Ahora hay hasta tres por operación ante 429 o 503. La búsqueda web opcional es otra operación. No se cambia de modelo automáticamente. |
| Modelo y clave | Gemini y servicios HTTPS compatibles con Chat Completions, imágenes y JSON. El usuario elige el destino. La clave de sesión viaja por entrada estándar. Nunca se envía la clave local de Gemini a otro proveedor. La compatibilidad con cada proveedor requiere prueba real. |
| Catálogo | Una coincidencia por nombre normalizado conserva el valor específico de la fila, incluido cero en campos que lo permitan. No se deduce identidad entre nombres comerciales distintos. |
| Datos | El motor conserva unidad, página y evidencia de las medidas, convierte con Pint y guarda FamilySpec junto al JSON compatible. Los campos requeridos faltantes detienen la generación y admiten captura local. La información web queda aparte, por validar. Falta ampliar la trazabilidad de campos descriptivos y validar cada catálogo de fabricante. |
| Limpieza | Cada análisis de pyRevit usa un directorio temporal propio. Cambiar de documento o cerrar normalmente elimina los archivos de trabajo conocidos. Un cierre abrupto puede dejar residuos aislados. Se preservan originales, RFA y catálogos. |
| Revit | Un RFA con varios tipos, regeneración antes de guardar, parámetros de conexión, planos de extremos del tanque, cota de longitud y fórmula de radio. La flexión de sólidos y la posición de conectores están pendientes. Se excluyen los conectores eléctricos y la exportación a Electric Engine. |
| Distribución | Se migró la lectura a PDFium. Hay preparación local para Python 3.13 y archivos de versión. Pendientes licencias de redistribución, instalación limpia, IFC y distribución pública. |

## Propuesta de icono

Una F ocupa la cara izquierda de un cubo. La cara superior representa la entrada de una ficha y el destello derecho indica la generación automática. El contorno azul oscuro da contraste sobre la cinta clara. El blanco y el turquesa conservan la silueta sobre una cinta oscura. El icono queda como propuesta separada del botón instalado.

![Icono de 16 píxeles](identidad/autofamilias-16.png)  ![Icono de 32 píxeles](identidad/autofamilias-32.png)  ![Icono de 96 píxeles](identidad/autofamilias-96.png)

[Vector SVG](identidad/autofamilias.svg) · [PNG 16](identidad/autofamilias-16.png) · [PNG 32](identidad/autofamilias-32.png) · [PNG 96](identidad/autofamilias-96.png) · [PNG 256](identidad/autofamilias-256.png)

## Ventana de revisión

![Ventana cargada con WPF fuera de Revit](identidad/ventana-v2.png)

WPF cargó esta ventana fuera de Revit. La tabla permite editar las piezas. Las pestañas de cotas, tipos y conectores son de consulta. Las medidas obligatorias faltantes se piden en diálogos. Quedan pendientes edición completa por campo, recorte de evidencia y visor 3D.

## Evidencia local

- Suite inicial de 74 pruebas. Suite integrada de 111 pruebas aprobadas con advertencias tratadas como errores. Los 14 golden históricos siguen intactos.
- Los ocho constructores se adaptaron al esquema FamilySpec en pruebas. Se probaron PDF local, lectura simulada, captura manual sin repetir consulta, alias, fallos transitorios y limpieza de sesiones.
- Los dos módulos de pyRevit compilaron en CPython 3.13 y en IronPython 2.7 de pyRevit. Se comprobaron las firmas de la API utilizadas contra RevitAPI.xml de Revit 2025. Esto no acredita la compatibilidad de ninguna versión en ejecución.
- Se exportaron los dos tableros sintéticos en STEP y STL. Se reabrieron los STEP y se comprobó validez y volumen positivo en 9 sólidos de pared y 10 de piso.
- Cero llamadas reales a proveedores de IA. No se recibieron fichas técnicas con medidas verificadas para evaluar precisión. El evaluador local compara parámetros con valores de referencia. Falta el conjunto de 15 a 20 fichas del plan.

## Prueba manual en Revit

1. Usar un proyecto vacío y la plantilla de la versión activa. Registrar versiones de Revit, pyRevit e idioma. La matriz objetivo va de 2023 a [Revit 2027](https://help.autodesk.com/cloudhelp/2027/ENU/Revit-WhatsNew/files/GUID-C81929D7-02CB-4BF7-A637-9B98EC9EB38B.htm).
2. Abrir los ejemplos de motor_py3/tests/revit_manual desde Examinar, sin pulsar Analizar. Cargar 05_tablero_pared y después 05_tablero_piso. Esperar 9 y 10 piezas, sin conectores eléctricos ni restos del ejemplo anterior.
3. Cargar 03_conectores_mep. Verificar una conexión de tubería y dos de ducto. Cargar 04_electrico_sin_sistema. Esperar cero conexiones. Comprobar que no se creó una tubería en lugar del conector excluido.
4. Abrir 01_tanque_catalogo_corregido. Guardar una sola familia de prueba. Revisar los tipos, la cota Longitud_B_mm, la fórmula de AF_Radio_mm y las medidas físicas al alternar tipos. Registrar las diferencias aunque Revit regenere sin errores.
5. Cambiar de ficha y cerrar. Comprobar que la carpeta temporal anterior ya no contiene los datos de trabajo y que se conservan los archivos elegidos. La prueba con IA se realiza por separado y puede tener costo.
