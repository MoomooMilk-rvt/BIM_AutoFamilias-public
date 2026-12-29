# Informe de auditoría y propuesta de mejora: BIM_AutoFamilias

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Fecha: 2026-12-29 · Alcance: versión previa a la Fase 1 y revisión de sus correcciones · Autor: Claude Code (auditoría y plan), Codex `gpt-6.3-astra` (implementación de la Fase 1)

Las referencias `archivo:línea` apuntan al respaldo previo a la Fase 1. Para comparar el código en Git, usa `39ca356c`, la base posterior a la limpieza del historial. La columna «Fase» indica el estado de cada hallazgo.

---

## 1. Resumen ejecutivo

BIM_AutoFamilias convierte una ficha técnica (PDF o imagen) en una familia de Revit con geometría, materiales, parámetros de tipo y conectores MEP. La idea es buena y ya funciona de punta a punta para 7 equipos: bombas split-case (eléctrica y diésel), bomba vertical multietapa, equipo dúplex, tanque de gas LP, cortina de aire y válvula de expansión termostática.

Lo que impide escalarla y confiar en sus resultados:

1. **Datos incorrectos sin aviso.** El catálogo de tipos se corrompe: en la salida real del tanque INGUSA, los 17 tipos terminan con `Capacidad_Litros = 120` y `Diametro_A_mm = 508` (sección 4, H-01). Además, cuando la IA no encuentra una cota, el motor usa la de otro modelo (por ejemplo, CYTSA 120 L) y no lo reporta.
2. **Familias no paramétricas.** La geometría es fija. Los tipos del catálogo cambian números, pero no la forma: un tanque de 5,000 L se dibuja igual que uno de 120 L.
3. **Crecimiento manual.** Agregar un equipo exige editar un prompt de 100 líneas, escribir un constructor de 150 a 250 líneas y tocar el despachador. No hay pruebas que avisen si algo se rompe.
4. **Acoplamiento al equipo del autor.** Rutas fijas a `C:\BIM_AutoFamilias`, un `venv` ligado al Python de otra máquina y la clave de Gemini en texto plano.

La propuesta, en 5 fases (detalle en `02_PLAN_MEJORA.md`):

- Estabilizar con pruebas (Fase 1, ya implementada por Codex).
- Definir un contrato de datos versionado (`FamilySpec v1`) con extracción estructurada y trazabilidad por valor.
- Generar familias paramétricas con conectores eléctricos.
- Hacer que la interfaz permita revisar lo que leyó la IA junto a la ficha.
- Convertir cada equipo en un módulo que se agrega sin tocar el núcleo.

---

## 2. Qué hace hoy el plugin

```
 Revit (pyRevit, IronPython 2.7)                    Python 3 (motor_py3, venv)
 ┌──────────────────────────────┐   subprocess   ┌──────────────────────────────────┐
 │ script.py + ui.xaml (WPF)     │ ─────────────▶ │ render_preview.py  PDF → PNG      │
 │  · elegir ficha, páginas      │ ─────────────▶ │ extraer_ficha.py                  │
 │  · tabla editable de piezas   │                │  1. PDF → imágenes (PyMuPDF)      │
 │  · generar .rfa               │                │  2. Gemini: tipo + cotas (JSON)   │
 │  · lote: 1 .rfa por tipo      │                │  3. construir_<tipo>() → piezas   │
 │  · catálogo .txt              │ ◀── JSON ───── │  4. salidas/ultimo_modelo.json    │
 └──────────────────────────────┘                │ generar_cad.py  CadQuery → STEP   │
                                                 └──────────────────────────────────┘
```

| Componente | Archivo | Tamaño | Rol |
|---|---|---|---|
| Interfaz y escritor Revit | `mi_extension.extension/.../GeneradorFamilias.pushbutton/script.py` | 1,413 líneas | WPF, Revit API, familias, conectores, catálogo |
| Ventana | `.../ui.xaml` | 189 líneas | Diseño de la interfaz |
| Extracción y constructores | `motor_py3/extraer_ficha.py` | 1,576 líneas | Prompt, 7 constructores, catálogo, web |
| Sólidos CAD | `motor_py3/generar_cad.py` | 125 líneas | STEP/STL con CadQuery (Revit no los usa) |
| Vista previa | `motor_py3/render_preview.py` | 43 líneas | Página del PDF a PNG |

El JSON intermedio (`metadata`, `tipos`, `geometria`, `conectores`) ya es una frontera clara entre el motor y Revit. Es la mejor decisión de diseño del proyecto y la base de la propuesta.

---

## 3. Fortalezas que conviene conservar

- Separar el motor (CPython, librerías modernas) del escritor Revit (IronPython) por medio de un JSON.
- Revisión humana antes de generar: la tabla editable y el resumen de `validar_modelo_previo`.
- Conectores de tubería sobre caras reales, con diámetro, sistema y dirección de flujo.
- Catálogo de tipos `.txt` en UTF-16 con cabeceras `##LENGTH##MILLIMETERS`, el formato que Revit espera.
- Modo lote: un `.rfa` con geometría propia por cada tipo. Hoy es la única forma de que cada tamaño tenga su forma real.
- Constructores con conocimiento de dominio real: pernos de bridas, cabezas semielipsoidales, patas, escapes.

---

## 4. Hallazgos

Severidad: **Crítica** (resultado incorrecto sin aviso o riesgo de seguridad), **Alta** (falla o bloquea el crecimiento), **Media** (calidad o mantenimiento), **Baja** (higiene).
Fase: en qué fase del plan se atiende. "F1 ✔" indica que Codex ya lo implementó; queda pendiente probar en Revit lo que toca la API.

### 4.1 Corrección de datos

| ID | Sev. | Hallazgo | Evidencia | Fase |
|---|---|---|---|---|
| H-01 | Crítica | El catálogo de tipos hereda los valores del modelo base. `fusionar_catalogo_tipos` copia los parámetros del primer tipo y agrega los de cada fila con otro nombre (`capacidad_litros`, `A`). Luego `limpiar_parametros_tipos` deduplica sin distinguir mayúsculas y conserva el primero. | `extraer_ficha.py:1316-1356`, `script.py:765-791`. Reproducido con `salidas/ultimo_modelo.json`: 17/17 tipos quedan con 120 L y Ø508 mm. | F1 ✔ |
| H-02 | Crítica | Si la IA no encuentra una cota, `val()` usa en silencio el valor de un modelo de ejemplo. La familia sale con medidas de otro equipo y nadie lo nota. | `extraer_ficha.py:119-124`; valores por defecto de CYTSA 120 L en `:530-536`, de Danfoss TE 5 en `:1065-1075` | F1 ✔ (visible); F2 (estado `NeedsInput`) |
| H-03 | Alta | Las autocorrecciones de unidades por rango (×10, ÷10, ×25.4, ×1000) pueden alterar un valor correcto, y tampoco se reportan. | `extraer_ficha.py:538-562`, `:868-878`, `:1077-1089` | F1 ✔ (visible); F2 (unidad explícita) |
| H-04 | Alta | Un `tipo_equipo` desconocido construye una bomba split-case. Una ficha de un ventilador produciría una bomba. | `extraer_ficha.py:1552-1553` | F1 ✔ |
| H-05 | Alta | La salida de Gemini no se valida contra un esquema: se usa `response_mime_type` sin `response_schema` y después solo `json.loads`. | `extraer_ficha.py:1509-1530` | F2 |
| H-06 | Media | Los datos de la búsqueda web se mezclan con los de la ficha sin indicar su origen ni su URL. | `extraer_ficha.py:1414-1481`, `:1555-1560` | F2 |
| H-07 | Media | El tipo base y la fila equivalente del catálogo se duplican (`Tanque_120L` y `120_L`). | `salidas/ultimo_modelo.json` | F2 (decisión del autor) |

### 4.2 Familias Revit

| ID | Sev. | Hallazgo | Evidencia | Fase |
|---|---|---|---|---|
| H-10 | Alta | Familias no paramétricas: no hay planos de referencia, cotas etiquetadas ni restricciones. Los tipos del catálogo comparten la misma geometría. | `script.py:166-216`, `:398-432`; `inyectar_parametros_tipo` crea parámetros, pero no los asocia a la geometría | F3 |
| H-11 | Alta | Los conectores eléctricos y de ducto se descartan: `crear_conectores_mep` solo procesa Piping y `crear_conector_multidisciplina` nunca se llama. La cortina de aire queda sin conector eléctrico. | `script.py:571-580`, `:436-501` | F1 ✔ (enrutado); F3 (datos eléctricos) |
| H-12 | Alta | `crear_conector_multidisciplina` llama a `ConnectorElement.CreateDuctConnector(doc, sistema, cara)` con 3 argumentos. Esa sobrecarga no existe en la API actual: requiere `ConnectorProfileType` ([Revit API 2026](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/cd7d7579-1058-e8ca-d55a-c3a914843667.htm)). | `script.py:483` | F1 ✔ (Codex lo detectó y lo corrigió contra el `RevitAPI.xml` local de Revit 2025) |
| H-13 | Alta | Se ignoran la categoría y la plantilla del JSON. Una válvula ("Pipe Accessories") se crea con la plantilla de equipo mecánico si el usuario no la cambia. `resolver_plantilla_rft_inteligente` existe, pero nunca se llama. | `script.py:794-828`, `:1241` | F1 ✔ (alerta); F3 (selección automática) |
| H-14 | Media | La válvula como accesorio de tubería necesita conectores enlazados y un tipo de pieza configurado para comportarse en línea. | Constructor de la válvula, `extraer_ficha.py:1270-1311` | F3 |
| H-15 | Media | Los parámetros se crean como parámetros de familia locales, sin archivo de parámetros compartidos. No se pueden etiquetar ni sacar en tablas entre familias. | `script.py:643-714` | F3 |
| H-16 | Media | `parametrizar_tanque_basico` usa `FilteredElementCollector`, `View` y `ViewType` sin importarlos, y nunca se llama. | `script.py:220-277` | F1 ✔ (imports) |
| H-17 | Media | El modo lote ignora las ediciones de la tabla (usa el JSON original), no asigna materiales y, si falla un tipo, deja documentos abiertos. | `script.py:1339-1367`, `:279-294` | F1 ✔ (materiales y cierre); F4 (ediciones) |

### 4.3 Robustez e interfaz

| ID | Sev. | Hallazgo | Evidencia | Fase |
|---|---|---|---|---|
| H-20 | Alta | La ventana se congela mientras Gemini responde (10 a 60 s): `Popen().communicate()` corre en el hilo de la interfaz y `Cursor.Current` de WinForms no afecta a WPF. | `script.py:1136-1148` | F4 |
| H-21 | Media | El botón Generar queda deshabilitado tras un error o tras generar un lote (`_liberar_generar` no se llama en esas salidas). | `script.py:1339-1367`, `:1401-1406` | F1 ✔ |
| H-22 | Media | La columna "Medidas" es texto libre separado por comas. Un valor mal escrito lanza `ValueError` y se muestra como un error genérico al generar. | `ui.xaml:118`, `script.py:143-163` | F4 |
| H-23 | Media | Contraste insuficiente: el botón "Analizar Ficha" (blanco sobre `#10B981`) tiene 2.5:1 y el texto de marcador (`#94A3B8` sobre `#F8FAFC`), 2.4:1. WCAG AA pide 4.5:1. | `ui.xaml:50`, `:154` | F1 ✔ |
| H-24 | Baja | Sin teclas de acceso ni `IsCancel`/`IsDefault`. Los conectores y los tipos no se ven en la interfaz. | `ui.xaml` | F1 ✔ (`IsCancel`); F4 |

### 4.4 Arquitectura y mantenimiento

| ID | Sev. | Hallazgo | Evidencia | Fase |
|---|---|---|---|---|
| H-30 | Alta | `extraer_ficha.py` mezcla prompt, 7 constructores, catálogo, web y CLI en 1,576 líneas. El prompt enumera los 7 tipos a mano. | `extraer_ficha.py:18-116`, `:1540-1553` | F2/F5 |
| H-31 | Alta | Rutas fijas a `C:\BIM_AutoFamilias` en los 4 archivos, aunque el plugin puede instalarse en otra carpeta. | `script.py:32-39`, `extraer_ficha.py:12-16`, `generar_cad.py:6-9`, `render_preview.py:7` | F1 ✔ |
| H-32 | Alta | No había pruebas automáticas. | (n/a) | F1 ✔ |
| H-33 | Media | Una sola salida (`ultimo_modelo.json`) que cada corrida sobrescribe: no queda historial ni forma de reproducir un resultado. | `extraer_ficha.py:1562-1567` | F2 |
| H-34 | Media | Los STEP/STL de CadQuery no se usan en Revit; solo cuestan tiempo en cada análisis. Pueden servir como vista previa 3D. | `extraer_ficha.py:1569-1571` | F4 |
| H-35 | Baja | Línea duplicada (código muerto) en `crear_cilindro`. | `generar_cad.py:24-26` | F1 ✔ |

### 4.5 Seguridad, licencias e higiene del repositorio

| ID | Sev. | Hallazgo | Evidencia | Fase |
|---|---|---|---|---|
| H-40 | Crítica | La configuración local podía incluir la clave en texto plano. Git excluye `config.json`. Si una copia con la clave salió del equipo, el titular debe sustituirla y revocar la anterior. | `.gitignore`, `motor_py3/config_app.py` | F0 (confirmar con el titular) · F1 ✔ (variable `GEMINI_API_KEY`) |
| H-41 | Alta | PyMuPDF y pymupdf4llm tienen licencia AGPL-3.0. Para uso interno no hay problema; para vender o distribuir el plugin se necesita una licencia comercial de Artifex o cambiar a `pypdfium2` (render) y `pdfplumber` (texto). pyRevit es GPL-3.0. | [PyMuPDF](https://github.com/pymupdf/PyMuPDF), [pyRevit](https://github.com/pyrevitlabs/pyRevit) | F0 (decisión) |
| H-42 | Media | El `venv` apunta al Python 3.11 instalado en el perfil de usuario de la máquina del autor: no funciona en otra máquina y no había `requirements.txt`. | `motor_py3/venv/pyvenv.cfg` | F1 ✔ (`requirements.txt`) |
| H-43 | Baja | Git rastreaba `.bak`, `__pycache__/*.pyc`, salidas generadas (PNG de 1.5 MB, STEP, STL) y `prefs.json` con una ruta personal del autor. | `git ls-files` | F0 ✔ |
| H-44 | Baja | Faltaban instrucciones de instalación y seguimiento de cambios. El README ya documenta la instalación, la colaboración y el historial de Git. | `README.md` | F0 ✔ · F5 (versiones de distribución) |

---

## 5. Propuesta: arquitectura objetivo

```
 Ficha PDF/IMG
   │
   ├─▶ 1 Ingesta ........ páginas → imágenes + capa de texto + tablas (PyMuPDF/pypdfium2; Docling opcional)
   ├─▶ 2 Clasificación .. tipo_equipo con enum cerrado, generado desde el registro de equipos
   ├─▶ 3 Extracción ..... LLM con esquema por tipo (Pydantic): valor + unidad + página + evidencia
   ├─▶ 4 Normalización .. unidades (pint), rangos, reglas cruzadas → ok | supuesto | NeedsInput | conflicto
   ├─▶ 5 Revisión ....... interfaz: cada cota junto al recorte de la ficha; vista previa 3D
   ├─▶ 6 Receta ......... equipos/<tipo>/receta → FamilySpec v1 (parámetros, planos, geometría, conectores, tipos)
   ├─▶ 7 Escritor Revit . familia paramétrica + conectores Piping/Duct/Electrical + catálogo + parámetros compartidos
   └─▶ 8 QA ............. regenerar cada tipo, contar conectores, revisar categoría → reporte JSON
                          salidas/<fecha>_<hash>/  (ficha, extracción, FamilySpec, .rfa, .txt, reporte)
```

### 5.1 Contrato `FamilySpec v1`

Es un JSON Schema versionado entre el motor y Revit. Se valida en el motor con Pydantic y en Revit con una validación mínima (IronPython no tiene Pydantic). Toma ideas del esquema de [ArchSmarterFamFab](https://github.com/kilkellym/ArchSmarterFamFab/blob/main/ArchSmarterFamFab/EmbeddedContent/family-schema.json): planos de referencia con nombre, parámetros con valor por defecto, geometría cuyas medidas son expresiones (`"Diametro_A / 2"`) y restricciones. Añade lo que este dominio necesita:

- Conectores MEP por dominio. Piping: sistema, diámetro asociado a un parámetro, flujo. Duct: perfil y tamaño. Electrical: tensión, polos, carga aparente y factor de potencia.
- Trazabilidad por parámetro: `fuente` (`ficha:p3`, `web:<url>`, `supuesto`, `manual`) y `estado` (`ok`, `supuesto`, `NeedsInput`, `conflicto`).
- Categoría, plantilla y tipo de pieza.

### 5.2 Registro de equipos

Cada equipo vive en su carpeta (`motor_py3/equipos/<tipo>/`) con su esquema de cotas, su receta, los valores por defecto marcados como supuestos, una ficha de ejemplo y sus pruebas. El prompt de clasificación y el enum de tipos se generan desde ese registro. Agregar un equipo ya no toca el núcleo y se puede documentar como una skill para agentes ("agregar-equipo").

### 5.3 Familias paramétricas

Se empieza por el tanque, el caso más simple (una revolución y 4 patas). Planos de referencia para A, B, C, D y E, cotas etiquetadas y geometría alineada y bloqueada. Así el catálogo de tipos cambia la geometría real y el modo lote queda solo para formas que no se pueden parametrizar. El patrón de referencia está en `FamilyGenerator.cs` de ArchSmarterFamFab (planos con nombre y expresiones evaluadas) y en las muestras `AutoParameter` y `TypeRegeneration` del SDK de Revit.

### 5.4 Conexión con Electric Engine

Las bombas, la cortina de aire y el tablero del dúplex son cargas eléctricas. Con conectores eléctricos (tensión, polos, VA, factor de potencia), la familia entra a circuitos y a cuadros de carga de Revit. Además, se puede exportar un JSON de "carga" para el cuadro de cargas de Electric Engine.

Regla heredada de EE: los datos eléctricos salen de la ficha o quedan `NeedsInput`. El plugin nunca calcula corrientes ni protecciones; eso lo resuelve Electric Engine con la NOM-001-SEDE-2012.

### 5.5 Calidad medible

| Métrica | Cómo se mide | Meta inicial |
|---|---|---|
| Exactitud de extracción por campo | Conjunto de 15 a 20 fichas con valores verificados a mano (`agentic-eval`) | ≥ 95 % en cotas principales |
| Valores supuestos sin aviso | Pruebas sobre `metadata.cotas_por_defecto` | 0 |
| Regresión de geometría | Golden JSON de cada constructor | 0 diferencias no aprobadas |
| Tipos que regeneran en Revit | QA tipo `TypeRegeneration` | 100 % |
| Tiempo con la interfaz congelada | Prueba manual cronometrada | 0 s (proceso en segundo plano) |

---

## 6. Repositorios de referencia

La tabla completa, con licencia, SHA y uso recomendado, está en `05_REPOSITORIOS_REFERENCIA.md`. Los más útiles:

| Repositorio | Para qué |
|---|---|
| [kilkellym/ArchSmarterFamFab](https://github.com/kilkellym/ArchSmarterFamFab) (MIT) | Esquema JSON de familias paramétricas generado por IA y su ejecutor en C# |
| [jeremytammik/RevitSdkSamples](https://github.com/jeremytammik/RevitSdkSamples) (MIT) | `CreateAirHandler` (conectores MEP en familias), `AutoParameter`, `TypeRegeneration`, `ValidateParameters` |
| [Demolinator/revit-mcp-server](https://github.com/Demolinator/revit-mcp-server) (MIT) | QA automatizado: cargar y colocar familias desde un agente |
| [567-labs/instructor](https://github.com/567-labs/instructor) (MIT) | Extracción estructurada con reintentos guiados por validación (soporta Gemini) |
| [docling-project/docling](https://github.com/docling-project/docling) (MIT) | Tablas de fichas con varios modelos |

---

## 7. Decisiones que le corresponden al autor

1. **Distribución y licencias.** ¿Uso interno o venta? Esto define el camino para PyMuPDF (AGPL) (H-41).
2. **Versiones de Revit objetivo.** Las preferencias apuntan a Revit 2023. pyRevit 7.2 (23 dic 2026) mantiene IronPython 2.7 por defecto y avanza a CPython. Recomendación: código compatible con ambos.
3. **Familia paramétrica única o lote.** Recomendación: paramétrica para tanque, cortina y válvula; lote para equipos complejos (bombas con motor diésel).
4. **Proveedor de IA.** ¿Seguir con Gemini o abrir un adaptador para otros modelos? Recomendación: un adaptador con Gemini por defecto.
5. **Integración con Electric Engine.** ¿Se quiere el JSON de cargas eléctricas?
6. **Limpieza del repositorio (resuelta).** La rama `master` ya excluye `.bak`, `.pyc`, `salidas/` y `prefs.json`.

---

## 8. Glosario breve / Short glossary

| Término (ES) | Term (EN) | Significado en este proyecto |
|---|---|---|
| Familia | Family | Archivo `.rfa` con geometría, parámetros y tipos de un equipo |
| Tipo | Type | Variante de una familia con sus propios valores (por ejemplo, Tanque 300 L) |
| Catálogo de tipos | Type catalog | `.txt` UTF-16 junto al `.rfa` que lista los tipos para cargarlos a elección |
| Plantilla de familia | Family template (`.rft`) | Archivo base que fija la categoría (equipo mecánico, accesorio de tubería…) |
| Plano de referencia | Reference plane | Plano con nombre al que se alinea y acota la geometría paramétrica |
| Etiqueta de cota | Dimension label | Cota ligada a un parámetro; al cambiar el valor cambia la geometría |
| Conector MEP | MEP connector | Punto de conexión de tubería, ducto o electricidad con sistema y tamaño |
| Parámetro compartido | Shared parameter | Parámetro con GUID común, etiquetable y usable en tablas entre familias |
| Ficha técnica | Datasheet / submittal | PDF del fabricante con cotas, conexiones y datos eléctricos |
| Cota supuesta | Assumed value | Valor que no salió de la ficha; debe marcarse y revisarse |
| `NeedsInput` | `NeedsInput` | Estado de un dato indispensable ausente: se deja `null` y se pide al usuario |
| FamilySpec | FamilySpec | Contrato JSON propuesto entre el motor de IA y el escritor Revit |
