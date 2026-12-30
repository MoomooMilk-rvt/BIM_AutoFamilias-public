# AutoFamilias para Revit · Segunda alfa

Consulta también la [tercera alfa y sus resultados dentro de Revit](10_VALIDACION_REVIT.md). Este informe conserva el corte anterior.

**2.0.0-alpha.2 · 29 de diciembre de 2026**
[Actualizar desde Git o ZIP](08_ACTUALIZACION.md) · [Auditoría inicial](07_AUDITORIA_V2.md) · [Plan](02_PLAN_MEJORA.md)

La extensión permite revisar un catálogo, construir las variantes y exportar un IFC del tipo seleccionado. Antes de usar una familia en producción, comprueba sus sólidos, materiales y conectores en Revit. La validación local de esta entrega cubre el motor, la interfaz WPF y los archivos de intercambio.

![Editor WPF con la vista del tablero sintético](identidad/editor-3d.png)

## Prueba de diez minutos sin pagar consultas

1. Abre un proyecto vacío y entra en **Herramientas → Familias → GeneradorFamilias**. Usa **Archivo JSON → Examinar**. Los ejemplos se encuentran en `BIM_AutoFamilias/motor_py3/tests/revit_manual`.
2. Carga `06_dos_tipos_sinteticos.json`. En **Modelo B → Cotas**, cambia W de 289,2 a 320 mm. Pulsa **Aplicar cambios** y después **Ver en 3D**. Cambia a **Modelo A**, que debe conservar 241 mm. Vuelve a B y comprueba que mantiene 320 mm.
3. Ajusta primero las cotas. Después puedes mover piezas y puertos o cambiar textos. Si ya modificaste piezas y necesitas reconstruir desde cotas, recarga el JSON original. Se perderán las ediciones de la sesión. Las correcciones directas de piezas pueden diferir de las cotas del catálogo. Comprueba ambas antes de guardar.
4. **Exportar IFC** guarda el tipo activo. **STEP y STL** escribe sólidos temporales. Cópialos fuera de la carpeta temporal antes de cerrar la ventana o cambiar de ficha.
5. Carga `07_INGUSA_TCA_horizontal.json`. Elige una plantilla métrica de Mechanical Equipment. Revisa FT-006, FT-007 y FT-014. Genera la familia en una carpeta vacía y comprueba el RFA, el catálogo TXT y el informe `.qa.json`.
6. Abre **Family Types** y alterna entre FT-006 y FT-014 dos veces. Comprueba la longitud del cuerpo de 1.850 y 5.040 mm, respectivamente. Para FT-014 comprueba también diámetro de 1.160 mm y 5.000 L. Son valores redondeados de la tabla comercial. No esperes puertos de gas en este ejemplo. La tabla carece de diámetros de conexión.
7. Abre `02_valvula_pipe_accessories.json`. Comprueba la categoría Pipe Accessories y el enlace de entrada y salida. Con `04_electrico_sin_sistema.json` verifica que se omiten los conectores eléctricos.

El informe QA registra el cambio de tipo, las cajas medidas y los puertos. Revisa además la visibilidad de cuerpos curvos, la unión de piezas, referencias, materiales y posibles interferencias. Conserva una captura y el informe por versión de Revit. Si una transacción falla, anota el tipo y el mensaje de Revit.

## Datos del catálogo

La base histórica Tanque_120L coincide con la fila 120_L. El importador conserva las cotas de esa fila y mantiene separadas las variantes de igual capacidad con diferente cabeza. Se recuperaron 16 filas de 17 entradas. Hay una discrepancia de escala en la fila de 1.000 L y otra diferencia de revisión en la de 5.000 L. El original permanece intacto.

| Referencia | Archivo histórico | Dibujo del fabricante | Tabla comercial |
|---|---:|---:|---:|
| Longitud de 1.000 L | 238,1 mm | [2.382 mm, FT-007](https://grupoingusa.com.mx/files/Caracteristicas/FT-007-R01%281000%29.pdf) | 2.380 mm |
| Longitud de 5.000 L | 5.048 mm | [5.040 mm, FT-014, p. 3](https://grupoingusa.com.mx/files/FichasTecnicas/FT-014%285000L%29.pdf#page=3) | 5.040 mm |

El ejemplo 07 proviene exclusivamente de la [tabla comercial de INGUSA, p. 2](https://www.grupoingusa.com.mx/files/TCA-TE-DOM-COM-R01__12nov.pdf#page=2). Incluye nueve filas horizontales. FT-009 indica modelo 1900 y capacidad nominal de agua 1.850 L. Se preservó la capacidad publicada. No se usó la variante vertical. La geometría de accesorios y las cabezas aproximadas exige cotejo con el plano específico.

## Qué se verificó

| Prueba | Resultado |
|---|---|
| Python 3.13 y dependencias CAD | 163 pruebas aprobadas con advertencias tratadas como errores. Se mantuvieron las referencias geométricas aprobadas. |
| Lectura local de PDF | 126 de 126 cotas en 33 filas de 17 documentos. Se contrastaron dimensiones de 12 planos [Hammond HJ](https://www.hammfg.com/electrical/products/industrial/hj), cuatro catálogos de [Soler & Palau](https://statics.solerpalau.com/media/import/documentation/ES_COR-NW.pdf) y una tabla INGUSA. |
| CAD e IFC4 | Ocho equipos sintéticos validados con IfcOpenShell. FT-014 se comprobó por separado con ocho piezas y 5.040 mm de largo. |
| Interfaz | Se compiló con CPython e IronPython 2.7. Se cargó el XAML y se probó edición de una coordenada, cambio de tipo y visualización 3D en WPF fuera de Revit. |
| Integración | Se cotejaron 12 firmas o miembros de RevitAPI.xml en 2024 y 2025. La CLI de pyRevit detectó la extensión en el equipo de trabajo. |

## Límites de la entrega

- La evaluación local usa tres formatos conocidos y los documentos de desarrollo. No mide la precisión de la IA. Para repetirla consulta `motor_py3/eval/README.md` y `referencias.json`. Los resultados del proveedor requieren un ensayo independiente.
- Gemini, Chat Completions y [Claude Messages](https://platform.claude.com/docs/en/api/messages/create) reciben únicamente consultas iniciadas por el usuario. Las pruebas de transporte usaron dobles locales. La búsqueda web del complemento sólo está habilitada para Gemini.
- Al seleccionar una cota con evidencia textual única se muestra el fragmento del PDF asociado. Sin coincidencia única se conserva la hoja. Los datos faltantes se solicitan antes de generar.
- El escritor cambia entre tamaños del catálogo. Las cajas variables usan restricciones y las formas curvas se alternan por visibilidad. No se ha probado deformación continua ni certificado ninguna versión de Revit 2023–2027.
- Se mantiene la distribución privada. La publicación general requiere revisar licencias y completar las pruebas en las versiones objetivo.
