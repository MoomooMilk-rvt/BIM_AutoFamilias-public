# De la ficha técnica a la familia de Revit

**AutoFamilias 2.0.0-alpha.5** · [Actualizar el complemento](08_ACTUALIZACION.md) · [Volver al índice](00_LEEME.md)

## Revisar la oferta antes de generar

1. Abre la ficha y selecciona las páginas que identifican el modelo, sus acabados y las opciones del catálogo. Un JSON de una versión anterior sigue abriendo. Para extraer atributos que no contiene, vuelve a analizar la ficha original.
2. Selecciona cada modelo y entra en **Oferta**. Comprueba atributo, valor, pieza, estado, fuente y alcance. Selecciona una fila para leer la cita. Si la ficha sigue vinculada, se abre la página indicada.
3. Compara la denominación de fabricante y modelo con la cotización. Confirma que las características opcionales correspondan a lo que se está comprando. Una opción sigue separada hasta que haya evidencia de su inclusión.
4. Revisa **Modelo 3D** y genera el RFA. En **Family Types**, cambia de tipo y compara los textos `AF_Oferta_*` con la página original. En una vista sombreada revisa el color del material asignado. La iluminación y el estilo de vista pueden modificar la apariencia en pantalla.

![Pestaña Oferta en Revit 2024 con tres modelos sintéticos](identidad/oferta-alfa5.png)

## Cómo interpretar los datos

| Estado | Qué conserva la familia |
|---|---|
| Aplicado | Color RGB o HEX asociado a una pieza. En la extracción de un PDF se busca la cita en la capa de texto de la página indicada. |
| Documentado | Texto del fabricante, por ejemplo material, acabado, montaje, protección, nombre comercial o código RAL. No se calcula una equivalencia de color. |
| Opcional | Alternativa ofrecida. Queda en revisión, sin activar el acabado. |
| Por confirmar | Indicio visual, cita incompleta o código sin corroborar en el texto del PDF. Incluye fotografías y escaneos sin texto. |
| Conflicto | Hay valores incompatibles para el mismo campo y alcance. Se mantienen para revisión. |
| Sustituido | El dato más específico de la fila tiene prioridad. Se conserva el antecedente en el JSON. |
| Sin dato | Valor ausente en un atributo declarado. Se conserva `null` y `NeedsInput`. Una característica omitida no se rellena. |

Cada modelo usa su fila del catálogo. Solo los campos declarados comunes se comparten. La ficha base se combina con su fila homónima. El botón de recálculo de medidas mantiene el registro comercial. La paleta de piezas sin código aplicado es ilustrativa.

Se reconoce un código literal `#RRGGBB` o `RGB(r,g,b)` de 0 a 255. El alcance **exterior** cubre el gabinete y la puerta, la carcasa y tapas de la cortina, el cuerpo del tanque o las dos partes del cuerpo de válvula, según el equipo. En bombas se exige el identificador concreto de la pieza. **Equipo** conserva el dato sin extender la pintura a accesorios, motores ni conectores. La comprobación de texto no determina por sí sola si la IA eligió la fila correcta. Revisa el modelo antes de aceptar la familia.

## Rastrear un atributo

- **RFA y catálogo TXT**. Los parámetros de tipo `AF_Oferta_Color`, `CodigoColor`, `Material`, `Acabado`, `Caracteristicas`, `Revision` y `Evidencia` comparten el prefijo `AF_Oferta_`. Se generan según corresponda. El TXT sustituye comas dentro de los campos para mantener las columnas.
- **FamilySpec v1 y control QA**. Revisa `extras.variantes[].oferta` y el bloque `oferta` del archivo `.qa.json`. Cada registro conserva valor, pieza, condición, fuente, página, cita, alcance y estado. La pieza coloreada guarda `material_base` y `rgb_ficha`.
- **Revit**. Se asigna el color gráfico del material. No se crea una textura de renderizado. Si un material existente con el mismo nombre reservado tiene otro RGB, la generación se detiene.

## Controles locales de privacidad

La instalación del plugin y la protección de un clon de Git se hacen por separado. Para desarrollar en un clon nuevo, ejecuta en la raíz del repositorio con Python 3.13 en Windows

```powershell
.venv/Scripts/python qa/instalar_controles.py
py -3.13 -I -S qa/privacidad.py indice
py -3.13 -I -S qa/privacidad.py historial
```

Se revisan los archivos preparados, el mensaje de commit y la historia que se va a enviar. Repite la instalación cuando cambie el verificador. Para comprobar un paquete usa `py -3.13 -I -S qa/privacidad.py zip archivo.zip`. El modo `todas` amplía la revisión a referencias locales, incluidas las de trabajo. Estos controles buscan patrones y rutas conocidas. Revisa también manualmente imágenes y documentos antes de compartirlos.

Mantén fuera del repositorio configuraciones, fichas de clientes, salidas y credenciales. Si una clave válida estuvo en una copia compartida, revócala o rótala en el proveedor. Un error 401 requiere revisar la autenticación antes de repetir un envío. No pegues claves en incidencias, capturas ni registros.

[Hooks locales de Git](https://git-scm.com/docs/githooks) · [Cómo responder a una clave expuesta en GitHub](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/remediating-a-leaked-secret)
