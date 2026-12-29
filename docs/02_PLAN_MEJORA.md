# Plan de mejora: BIM_AutoFamilias

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Fecha: 2026-12-29 · Base: `01_INFORME_AUDITORIA.md` (los IDs H-xx remiten a sus hallazgos)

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
| F0 | Higiene, seguridad y decisiones del autor | H-40 a H-44 | S | D6 resuelta. Pendientes D1–D5 y verificación del entorno del autor |
| F1 | Estabilizar y hacer verificable | H-01 a H-04, H-11 a H-13, H-16, H-17, H-21, H-23, H-31, H-32, H-35, H-42 | M | Implementada (Codex) y auditada (Claude): 74/74 pruebas; en prueba en Revit por el autor (`06_PRUEBA_FASE1_REVIT.md`) |
| F2 | Contrato `FamilySpec v1` y extracción confiable | H-02, H-03, H-05 a H-07, H-30, H-33 | L | Por planear |
| F3 | Familias Revit de calidad (paramétricas, MEP y eléctricas) | H-10 a H-15 | L | Por planear |
| F4 | Interfaz para revisar y no bloquear | H-17, H-20, H-22, H-24, H-34 | M | Por planear |
| F5 | Escalar: nuevos equipos, IFC y distribución | H-30, H-44 | M | Por planear |

Esfuerzo: S ≈ 1 día, M ≈ 2 a 4 días, L ≈ 1 a 2 semanas de trabajo de agente con revisión humana. Son estimaciones gruesas, no compromisos.

---

## F0. Higiene, seguridad y decisiones

Responsable: el autor, con apoyo de Claude Code.

1. Resolver D1 a D5 con el autor, en especial licencias y versiones de Revit.
2. Configurar `GEMINI_API_KEY` como variable de entorno de usuario. Si se compartió una copia con la clave, sustituirla y revocar la anterior.
3. **D6 resuelta.** El historial saneado de `master` excluye archivos generados, preferencias y respaldos. El commit `39ca356c` incorpora las reglas para mantenerlos fuera de Git.
4. Recrear el `venv` del motor en la máquina de cada usuario con `motor_py3/requirements.txt` (lo agrega F1).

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
| Catálogo del tanque reconstruido | 17/17 filas correctas (180 L: 180, Ø609.6, 66 kg) |
| Prompt y llamadas a Gemini | Idénticos al original |
| Contraste "Analizar Ficha" / marcador | 5.48:1 / 7.24:1 |

Ajuste de la auditoría: en `on_generar`, la verificación de doble clic se movió fuera del `try` para que un clic repetido no libere el bloqueo de la generación en curso.

Riesgos que deja abiertos: los JSON ya generados conservan los alias viejos (la corrección aplica al regenerarlos con el motor); el `venv` original sigue ligado a otra máquina (F0); `parametrizar_tanque_basico` sigue desconectada (F3).

Prueba en Revit (autor, unos 30 minutos). La [guía P0 a P6](06_PRUEBA_FASE1_REVIT.md) incluye los pasos y la plantilla de resultados. Registra el commit o el nombre del ZIP, la versión de Revit y la de pyRevit al devolver los resultados.

Siguiente paso acordado (2026-12-29): el autor prueba la Fase 1 en Revit; con sus resultados se planea la Fase 2.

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
7. Una carpeta por corrida: `salidas/<AAAAMMDD-HHMMSS>_<hash-ficha>/` con la ficha, la respuesta cruda, la extracción, el FamilySpec y un log. `ultimo_modelo.json` queda como copia de compatibilidad.
8. Registro de equipos (refactor seguro): `motor_py3/equipos/<tipo>/` con esquema, receta y pruebas. El enum de `tipo_equipo` y el prompt de clasificación se generan desde el registro.
9. Conjunto de evaluación: de 15 a 20 fichas (las que ya usa el autor) con valores verificados a mano en `motor_py3/eval/`, y un script que mida la exactitud por campo. Se corre bajo demanda porque consume API.

Archivos: `motor_py3/**` y `schemas/`. No toca `script.py`, salvo el lector del nuevo contrato.

Riesgos: más llamadas a la API (mitigación: caché por hash de ficha); que el esquema no admita un caso real (mitigación: campo `extras` libre y versión `v1.x`).

Aceptación: golden sin cambios; 100 % de las salidas valida contra el esquema; métrica de exactitud reportada; ningún valor supuesto sin `estado`.

---

## F3. Familias Revit de calidad

Objetivo: que la familia flexione con sus tipos, que se conecte correctamente en MEP y que cargue datos eléctricos.

Entregables:

1. Escritor paramétrico en `script.py` o en un módulo `lib/escritor_familia.py`: crea planos de referencia con nombre, cotas etiquetadas y geometría alineada y bloqueada a partir de FamilySpec. Primer caso: el tanque (A, B, C, D, E). Referencias: `FamilyGenerator.cs` de ArchSmarterFamFab y las muestras `AutoParameter` y `TypeRegeneration` del SDK.
2. Diámetro del conector asociado a un parámetro de la familia, para que cada tipo cambie su conexión.
3. Conectores Duct con `ConnectorProfileType` (corrige H-12) y conectores eléctricos con tensión, polos, carga aparente y factor de potencia tomados de la ficha. Si faltan, quedan `NeedsInput`.
4. Selección automática de plantilla por categoría (`resolver_plantilla_rft_inteligente`) con confirmación del usuario; tipo de pieza y conectores enlazados para la válvula en línea.
5. Archivo de parámetros compartidos del proyecto (`config/parametros_compartidos.txt`), con nombres en español y GUID fijos.
6. QA en Revit, como script de pyRevit (o por MCP con `Demolinator/revit-mcp-server`): regenerar cada tipo, contar conectores por dominio, verificar categoría y parámetros, y guardar un reporte JSON y capturas.
7. Exportar el JSON de carga eléctrica para Electric Engine, si el autor lo aprueba en F0.

Archivos: `script.py`, `mi_extension.extension/lib/`, `config/`.

Riesgos: las restricciones de Revit fallan con geometrías complejas (mitigación: paramétrico primero en el tanque, la cortina y la válvula; lote para el resto). Codex no puede probar en Revit (mitigación: QA por script que el autor ejecuta y cuyo reporte se adjunta).

Aceptación: el tanque de 5,000 L del catálogo regenera con su geometría real; QA en verde en Revit 2023 (y en la versión que el autor elija en F0); la cortina de aire con conector eléctrico funcional en un circuito de prueba.

---

## F4. Interfaz para revisar y no bloquear

Objetivo: que el usuario vea qué leyó la IA y de dónde lo sacó, y que Revit no se congele.

Entregables:

1. Proceso en segundo plano: el análisis corre en un hilo con el `Dispatcher` de WPF actualizando el estado, y la creación de la familia ocurre en contexto válido de la API (ventana modal al generar, o `ExternalEvent` si se pasa a no modal). Referencia: patrón `ExternalEvent` de la documentación de Revit y [Revit.Async](https://github.com/KennanChan/Revit.Async).
2. Pestaña "Cotas": tabla con valor, unidad, estado y fuente, más el recorte de la ficha como evidencia al seleccionar una fila. Los `NeedsInput` resaltados y obligatorios.
3. Pestañas "Conectores" y "Tipos", editables.
4. Celdas validadas por campo (en lugar de la cadena "r, l" separada por comas) y mensajes de error junto al campo.
5. Vista previa 3D del STL de CadQuery (imagen renderizada o visor [HelixToolkit](https://github.com/helix-toolkit/helix-toolkit)), para que los STEP/STL dejen de ser trabajo perdido.
6. El lote respeta las ediciones de la tabla.
7. Revisión `antislop-ui`, `antislop-human` (contraste, teclado, foco, estados) y `antislop-copywriting` (mensajes al usuario), en modo auditoría final.

Aceptación: 0 s de interfaz congelada durante el análisis; todos los `NeedsInput` resueltos antes de poder generar; la revisión de accesibilidad sin fallas de contraste.

---

## F5. Escalar

1. Guía y skill "agregar-equipo": plantilla de carpeta, esquema, receta, ficha de ejemplo y pruebas. Meta: un equipo nuevo en menos de un día sin tocar el núcleo.
2. Exportar a IFC desde FamilySpec con [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) (LGPL-3.0), para usuarios de openBIM.
3. Distribución: extensión pyRevit instalable desde la URL del repositorio, versión en `VERSION.json` y `CHANGELOG.md`.
4. Adaptador de proveedor de IA (Gemini por defecto; Claude u otro), si el autor lo decide en F0.

---

## Decisiones (resumen)

| # | Decisión | Recomendación | Bloquea |
|---|---|---|---|
| D1 | Uso interno o venta | Definir antes de F2 | Licencia PyMuPDF |
| D2 | Versiones de Revit | 2023 a 2026, compatible con IronPython 2.7 y CPython | F3 |
| D3 | Paramétrica o lote | Paramétrica en tanque, cortina y válvula; lote en bombas | F3 |
| D4 | Proveedor de IA | Adaptador, Gemini por defecto | F2 |
| D5 | Integración con Electric Engine | Sí, como exportación JSON opcional | F3.7 |
| D6 | Limpieza del repositorio | Resuelta en `master` | F0 completada para D6 |
| D7 | Tipo base duplicado en el catálogo (H-07) | Cuando hay catálogo, el tipo base se fusiona con su fila | F2 |
