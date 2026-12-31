# Plan de mejora: BIM_AutoFamilias

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Fecha: 2026-12-29 · Base: `01_INFORME_AUDITORIA.md` (los IDs H-xx remiten a sus hallazgos)

## Estado de la integración V2 · 29 de diciembre de 2026

El autor autorizó el arranque y resolvió D1–D7. Rigen las respuestas de Hoja1, la confirmación de D7 y la [auditoría de integración](07_AUDITORIA_V2.md). Los documentos de la primera fase describen su fecha de corte. Las metas de cada fase se aceptan por separado de su implementación.

Consulta el [instructivo de actualización](08_ACTUALIZACION.md) para instalar cada revisión. El autor indicó hacer commit y push tras cada modificación verificada. La instalación de cada usuario se actualiza por separado.

### Ejecución de 2.0.0-alpha.7

El autor aprobó corregir el visor y los ajustes de IA, verificar en Revit y publicar en el repositorio público. El motor aísla las rutas de Python heredadas y muestra cómo reparar dependencias ausentes. El visor admite reintentos y distingue una página inexistente. Los [ocho perfiles](11_INTERFAZ_Y_PROVEEDORES.md) tienen ayuda específica y siete sugieren un modelo editable.

En Revit 2024 se reprodujo el error de la alfa 6 al simular un conflicto de Pillow. En la alfa 7 se comprobó la misma página de la bomba PK con el conflicto activo, el aviso al usar un entorno vacío y la recuperación al restaurar el motor. Los cinco PDF del ensayo entregaron 27 tipos. En el lote externo se visualizaron 44 páginas de 26 PDF. El motor reconoció automáticamente 21 fichas y conservó las 126 cotas de control. Pasaron 245 pruebas del motor e interfaz y 5 de privacidad. Quedan por comprobar la instalación de origen, otras versiones de Revit y el acceso real de cada cuenta a los modelos.

### Ejecución de 2.0.0-alpha.6

[Lectura local de fichas y bombas compactas](13_BOMBAS_Y_LECTURA_LOCAL.md). El autor aprobó integrar el análisis sin clave y comprobar volúmenes y puertos. F2 incorpora lectura de tablas y OCR local de apoyo. F3 y F4 añaden dos recetas. F5 separa la acción de IA. F6 comprobó en Revit 2024 tres familias con 16 tipos, 424 sólidos visibles y 32 puertos al sumar los tipos. Pasaron 238 pruebas del motor y la interfaz y 5 de privacidad. Quedan pendientes otros formatos, la revisión de detalles aproximados y las demás versiones de Revit.

### Ejecución de 2.0.0-alpha.5

[Oferta, color por pieza y privacidad](12_SEGURIDAD_Y_OFERTA.md). El autor aprobó los controles locales y la trazabilidad de atributos. F0 y F5 incorporan revisión de commits, envíos y ZIP. F2 conserva citas y el alcance de los datos comerciales. F3 y F4 aplican colores explícitos por tipo de familia y los muestran en el editor.

Pasaron 227 pruebas del motor y la interfaz y 5 de privacidad. En Revit 2024 y 2025 se generó y reabrió una familia sintética con tres tipos por versión. Se comprobaron los atributos de cada tipo, los colores de los materiales y las medidas de nueve sólidos por tipo. La primera reapertura reveló un desplazamiento del gabinete al duplicar sólidos de distinto material. Se corrigió con un parámetro de material por tipo. El ensayo usa datos sintéticos y conserva los constructores y sus referencias geométricas. Falta validar la extracción automática con fichas reales y un proveedor autenticado. Continúan pendientes las demás versiones de Revit, la accesibilidad con usuarios y la aceptación en proyecto.

### Ejecución de 2.0.0-alpha.4

[Interfaz y proveedores de visión](11_INTERFAZ_Y_PROVEEDORES.md). El autor aprobó el rediseño WPF, las mejoras de rendimiento y los ocho perfiles con pruebas locales. Pasaron 213 pruebas. Se verificó el cambio de proveedor y de ficha en Revit 2024. Se mantuvieron los recuentos de las 16 familias durante los ensayos en 2024 y 2025. Quedan pendientes la medición con modelos reales, las pruebas de accesibilidad con usuarios y la aceptación en proyectos.

### Ejecución de 2.0.0-alpha.3

[Resultados y capturas en Revit](10_VALIDACION_REVIT.md) · 167 pruebas aprobadas. Se inventariaron las 87 distribuciones de Python del entorno de instalación. Siguen pendientes la licencia del proyecto y su publicación por el autor.

La evaluación local coincidió en 126 de 126 cotas. Se autorizó un máximo de 17 fichas públicas para Gemini. La primera solicitud devolvió HTTP 401. Se suspendió el envío sin reintentos y sin resultados de IA.

Revit 2024 y 2025 completaron 16 casos cada uno. En cada versión se midieron 37 tipos, 691 sólidos visibles y 32 puertos después de reabrir los RFA y recorrer los tipos en orden inverso. Se corrigieron las restricciones de las caras constantes, los perfiles curvos, la asociación de diámetro, la resolución de plantillas y los nombres de parámetros traducidos. Los ejemplos de bomba son sintéticos. Falta repetir el ensayo en 2023, 2026 y 2027. La V2 mantiene el control manual del autor en proyectos reales.

### Ejecución de 2.0.0-alpha.2

[Resultados, evidencia y prueba de aceptación](09_EJECUCION_V2.md). La batería local completa pasó 163 pruebas. El catálogo histórico conserva 16 filas después de fusionar la base. La fila de 1.000 L contiene una inconsistencia y queda bloqueada hasta verificarla con su ficha. La tabla comercial del fabricante se prueba por separado.

- El motor vuelve a construir cada tamaño con sus cotas y puertos. Una medida obligatoria ausente se pide por fila. Prueba de dos tamaños para cada uno de los ocho equipos y cinco tanques del catálogo sintético. Los constructores de referencia se mantienen intactos.

- El escritor de Revit usa parámetros por tipo, planos y alineaciones bloqueadas para las cajas variables, y visibilidad mediante fórmula para las formas curvas y piezas opcionales. El índice de catálogo selecciona el tamaño. No hay interpolación libre entre tamaños. Los puertos móviles tienen soportes auxiliares ocultos. Se valida su posición, dirección y diámetro, y se miden cajas antes de guardar el informe QA. Se añadieron nueve definiciones compartidas. La tercera alfa verificó la regeneración en 2024 y 2025.

## Cómo se trabaja cada fase

```
 Claude Code (plan mode)        Autor del plugin         Codex · gpt-6.3-astra        Claude Code (auditoría)        Autor
 ─────────────────────────      ─────────────────        ──────────────────────       ───────────────────────        ─────────────
 plan con archivos, contratos → aprueba o ajusta     →   implementa + pruebas     →   code-review, agentic-eval, → prueba en Revit
 riesgos y aceptación           (decisiones §Decisiones)  + evidencia (caveman)        security-review                 y confirma
```

- **Claude Code** investiga, decide el diseño dentro de lo aprobado, divide el trabajo, escribe el encargo y audita el resultado. No delega la investigación ni las decisiones.
- **Codex con `gpt-6.3-astra`** implementa en código lo definido, con pruebas y evidencia. Puede usar subagentes propios para subpartes independientes. Si encuentra un problema de diseño, lo reporta como pendiente y no lo cambia.
- **El autor** aprueba los planos de cada fase, toma las decisiones de producto y prueba en Revit, porque nadie más tiene Revit con sus plantillas.
- En Deska, Codex corre una tarea a la vez: los encargos se encadenan.
- Los prompts listos para usar están en `04_PROMPTS_POR_FASE.md`; el prompt maestro, en `03_PROMPT_MAESTRO.md`.

## Resumen de fases

| Fase | Objetivo | Hallazgos | Esfuerzo | Estado |
|---|---|---|---|---|
| F0 | Higiene, seguridad y decisiones del autor | H-40 a H-44 | S | D1–D7 resueltas. Instalación local verificada e inventario generado. Pendientes licencia y distribución pública |
| F1 | Estabilizar y hacer verificable | H-01 a H-04, H-11 a H-13, H-16, H-17, H-21, H-23, H-31, H-32, H-35, H-42 | M | Implementada (Codex) y auditada (Claude): 74/74 pruebas; en prueba en Revit por el autor (`06_PRUEBA_FASE1_REVIT.md`) |
| F2 | Contrato `FamilySpec v1` y extracción confiable | H-02, H-03, H-05 a H-07, H-30, H-33 | L | Contrato y extracción integrados. Evaluación local de 17 PDF públicos, 33 filas y 126 cotas. Falta medir proveedores de IA y ampliar a los demás equipos |
| F3 | Familias Revit de calidad (paramétricas y MEP) | H-10 a H-15 | L | 16 familias verificadas en 2024 y 2025. Faltan 2023, 2026 y 2027 |
| F4 | Interfaz para revisar y no bloquear | H-17, H-20, H-22, H-24, H-34 | M | Editor rediseñado. Análisis, CAD y vista de ficha en segundo plano. Se midió la reutilización de vistas en 2024. Falta revisión interactiva de accesibilidad |
| F5 | Escalar: nuevos equipos, IFC y distribución | H-30, H-44 | M | Registro de equipos por carpeta, guía, preparación local y ocho perfiles con pruebas de transporte simulado. IFC4 verificado con ocho ejemplos sintéticos. Falta distribución pública |

Esfuerzo: S ≈ 1 día, M ≈ 2 a 4 días, L ≈ 1 a 2 semanas de trabajo de agente con revisión humana. Son estimaciones gruesas, no compromisos.

---

## F0. Higiene, seguridad y decisiones

Responsable: el autor, con apoyo de Claude Code.

1. Uso público. Revisar las licencias del conjunto antes de distribuirlo. Se sustituyó PyMuPDF por PDFium.
2. Usar clave de sesión o configuración local de Gemini. Revocar toda clave compartida por error.
3. **D6 resuelta.** El historial saneado de `master` excluye archivos generados, preferencias y respaldos. El commit `39ca356c` incorpora las reglas para mantenerlos fuera de Git.
4. Preparar el entorno desde Preparar-AutoFamilias.ps1.

Aceptación: `git ls-files` sin binarios generados ni `.bak`; el motor arranca en una máquina limpia siguiendo el README.

---

## F1. Estabilizar y hacer verificable (implementada)

Encargo enviado a Codex (`gpt-6.3-astra`) el 2026-12-29; el texto íntegro está en `04_PROMPTS_POR_FASE.md §F1`.

| # | Cambio | Archivos |
|---|---|---|
| 0 | Golden JSON de los 7 constructores, antes de editar | `motor_py3/tests/golden/` |
| 1 | Rutas portables (`BIM_AUTOFAMILIAS_HOME`) y clave por `GEMINI_API_KEY` | `motor_py3/config_app.py`, los 4 scripts |
| 2 | Catálogo: la fila sobrescribe al tipo base, con alias por constructor; deduplicación "gana el último" | `extraer_ficha.py`, `lib/autofamilias_logica.py` |
| 3 | `tipo_equipo` desconocido: error con código 2 | `extraer_ficha.py` |
| 4 | `metadata.cotas_por_defecto` y `metadata.advertencias` visibles en la validación previa | `extraer_ficha.py`, `script.py` |
| 5 | Lógica pura de `script.py` movida a `lib/` (IronPython 2.7 y CPython 3) | `mi_extension.extension/lib/autofamilias_logica.py` |
| 6 | Correcciones: botón liberado, lote con try/finally y materiales, conectores Electrical/Duct enrutados, imports, alerta de categoría | `script.py` |
| 7 | Código muerto de `crear_cilindro` | `generar_cad.py` |
| 8 | Imports pesados diferidos para poder probar | `extraer_ficha.py` |
| 9 | Contraste e `IsCancel` | `ui.xaml` |
| 10 | `requirements.txt`, `requirements-dev.txt`, `*.bak` en `.gitignore` | `motor_py3/`, `.gitignore` |
| 11 | Pruebas pytest y `py_compile` | `motor_py3/tests/`, `lib/` |

Aceptación: pytest en verde con conteo real; golden idénticos en `geometria`, `conectores` y `tipos`; lista de pruebas manuales en Revit (ver "Prueba en Revit" abajo).

Resultado (auditado por Claude Code el 2026-12-29):

| Verificación | Resultado |
|---|---|
| `.venv/Scripts/python -m pytest -q BIM_AutoFamilias/motor_py3/tests` | 74/74 aprobadas (repetido por Claude tras su ajuste) |
| `py_compile` de los 6 módulos | Correcto |
| Compilación con IronPython 2.7.12 de pyRevit (Codex) | Correcta para `script.py` y `lib/autofamilias_logica.py` |
| Golden de los 7 constructores | 14/14 idénticos |
| Comparación diferencial contra el respaldo (Codex) | 700/700 casos idénticos en geometría |
| Catálogo del tanque reconstruido | 17/17 filas correctas: cada tipo conserva su capacidad, diámetro y tara |
| Prompt y llamadas a Gemini | Idénticos al original |
| Contraste "Analizar Ficha" / marcador | 5.48:1 / 7.24:1 |

Ajuste de la auditoría: en `on_generar`, la verificación de doble clic se movió fuera del `try` para que un clic repetido no libere el bloqueo de la generación en curso.

Riesgos que deja abiertos: los JSON ya generados conservan los alias viejos (la corrección aplica al regenerarlos con el motor); el `venv` original sigue ligado a otra máquina (F0); `parametrizar_tanque_basico` sigue desconectada (F3).

Prueba en Revit (autor, unos 30 minutos). La [guía P0 a P6](06_PRUEBA_FASE1_REVIT.md) incluye los pasos y la plantilla de resultados. Registra el commit o el nombre del ZIP, la versión de Revit y la de pyRevit al devolver los resultados.

Prueba de F1 en Revit pendiente de evidencia. Para la V2 rige la nueva prueba del documento 07.

---

## F2. Contrato `FamilySpec v1` y extracción confiable

Objetivo: que cada valor de la familia tenga origen, unidad y estado, y que la salida de la IA cumpla un esquema.

Entregables:

1. `schemas/familyspec.v1.schema.json` (JSON Schema 2020-12) y modelos Pydantic equivalentes en `motor_py3/contrato/`. Incluye parámetros con `fuente` y `estado`, planos de referencia, geometría con expresiones, conectores por dominio, tipos, categoría y plantilla (informe §5.1).
2. Adaptador del JSON actual al nuevo: los 7 constructores siguen funcionando y sus golden siguen pasando.
3. Extracción estructurada: un esquema Pydantic de cotas por tipo, con `valor`, `unidad`, `pagina` y `evidencia` por campo; llamada con `response_json_schema` (o `instructor` con `max_retries`), según lo que decida el autor.
4. Normalización con `pint`: la IA reporta la unidad tal como aparece y el código convierte. Las heurísticas ×10/÷10 quedan como advertencia, no como corrección automática.
5. Estados `ok | supuesto | NeedsInput | conflicto`. Un dato indispensable ausente bloquea la generación hasta que el usuario lo complete.
6. Origen web separado: `fuente: "web:<url>"` y nunca sobrescribe un dato de la ficha.
7. Crear un directorio temporal por corrida de pyRevit. Purgar la respuesta, la extracción, FamilySpec, JSON, imágenes y sólidos al cambiar de ficha o cerrar. No duplicar la ficha original ni borrar archivos del usuario.
8. Registro de equipos (refactor seguro): `motor_py3/equipos/<tipo>/` con esquema, receta y pruebas. El enum de `tipo_equipo` y el prompt de clasificación se generan desde el registro.
9. Conjunto de evaluación: de 15 a 20 fichas (las que ya usa el autor) con valores verificados a mano en `motor_py3/eval/`, y un script que mida la exactitud por campo. Se corre bajo demanda porque consume API.

Archivos: `motor_py3/**` y `schemas/`. No toca `script.py`, salvo el lector del nuevo contrato.

Riesgos: más llamadas a la API (mitigación: caché por hash de ficha); que el esquema no admita un caso real (mitigación: campo `extras` libre y versión `v1.x`).

Aceptación: golden sin cambios; 100 % de las salidas valida contra el esquema; métrica de exactitud reportada; ningún valor supuesto sin `estado`.

---

## F3. Familias Revit de calidad

Objetivo: que la familia flexione con sus tipos, que use únicamente los conectores de su función principal.

Entregables:

1. Escritor paramétrico en `script.py` o en un módulo `lib/escritor_familia.py`: crea planos de referencia con nombre, cotas etiquetadas y geometría alineada y bloqueada a partir de FamilySpec. Primer caso: el tanque (A, B, C, D, E). Referencias: `FamilyGenerator.cs` de ArchSmarterFamFab y las muestras `AutoParameter` y `TypeRegeneration` del SDK.
2. Diámetro del conector asociado a un parámetro de la familia, para que cada tipo cambie su conexión.
3. Conectores de tubería y ducto según la función principal. Excluir los eléctricos también al cargar JSON antiguos.
4. Selección automática de plantilla por categoría (`resolver_plantilla_rft_inteligente`) con confirmación del usuario; tipo de pieza y conectores enlazados para la válvula en línea.
5. Archivo de parámetros compartidos del proyecto (`config/parametros_compartidos.txt`), con nombres en español y GUID fijos.
6. QA en Revit, como script de pyRevit (o por MCP con `Demolinator/revit-mcp-server`): regenerar cada tipo, contar conectores por dominio, verificar categoría y parámetros, y guardar un reporte JSON y capturas.

Archivos: `script.py`, `mi_extension.extension/lib/`, `config/`.

Aceptación. Probar la flexión real de los sólidos, materiales y conectores de todos los tipos, incluido el tanque de 5 000 L. Repetir en las versiones objetivo. Una cota etiquetada o una regeneración sin errores por sí solas no demuestran flexión.

---

## F4. Interfaz para revisar y no bloquear

Objetivo: que el usuario vea qué leyó la IA y de dónde lo sacó, y que Revit no se congele.

Entregables:

1. Proceso en segundo plano: el análisis corre en un hilo con el `Dispatcher` de WPF actualizando el estado, y la creación de la familia ocurre en contexto válido de la API (ventana modal al generar, o `ExternalEvent` si se pasa a no modal). Referencia: patrón `ExternalEvent` de la documentación de Revit y [Revit.Async](https://github.com/KennanChan/Revit.Async).
2. Pestaña "Cotas": tabla con valor, unidad, estado y fuente, más el recorte de la ficha como evidencia al seleccionar una fila. Los `NeedsInput` resaltados y obligatorios.
3. Pestañas "Conectores" y "Tipos", editables.
4. Celdas validadas por campo (en lugar de la cadena "r, l" separada por comas) y mensajes de error junto al campo.
5. Vista previa 3D del STL de CadQuery (imagen renderizada o visor [HelixToolkit](https://github.com/helix-toolkit/helix-toolkit)), para que los STEP/STL dejen de ser trabajo perdido.
6. Una familia incorpora todos los tipos. El flujo principal usa las ediciones de la tabla.
7. Revisión `antislop-ui`, `antislop-human` (contraste, teclado, foco, estados) y `antislop-copywriting` (mensajes al usuario), en modo auditoría final.

Aceptación: 0 s de interfaz congelada durante el análisis; todos los `NeedsInput` resueltos antes de poder generar; la revisión de accesibilidad sin fallas de contraste.

---

## F5. Escalar

1. Guía y skill "agregar-equipo": plantilla de carpeta, esquema, receta, ficha de ejemplo y pruebas. Meta: un equipo nuevo en menos de un día sin tocar el núcleo.
2. Exportar a IFC desde FamilySpec con [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) (LGPL-3.0), para usuarios de openBIM.
3. Distribución: extensión pyRevit instalable desde la URL del repositorio, versión en `VERSION.json` y `CHANGELOG.md`.
4. Adaptador de proveedor de IA (Gemini por defecto; Claude u otro), si el autor lo decide en F0.

---

## Decisiones confirmadas

| ID | Fuente | Criterio |
|---|---|---|
| D1 | Hoja1 F3 | Instalación y uso públicos. Sin publicación automática. |
| D2 | F4 | Revit desde 2023 hasta la versión actual. Objetivo vigente 2023–2027. |
| D3 | F5 | Un RFA paramétrico por familia con todos sus tipos, fórmulas y referencias, incluidas bombas. |
| D4 | F6 | Modelo y credenciales del usuario. Gemini y servicios compatibles son el primer paso. |
| D5 | F7 | Excluir la integración con Electric Engine. |
| D6 | F8 | Aislar y purgar datos de trabajo entre familias. Conservar entregables y archivos de origen. |
| D7 | Confirmación directa del autor | Fusionar la fila homónima con el modelo base conservando los valores específicos de la fila. |
| E14 | E14 | Omitir conectores eléctricos. Conservar sólo los funcionales. |
| E21 | E21 | Comprobar el motor y la entrada antes de solicitar IA. |
