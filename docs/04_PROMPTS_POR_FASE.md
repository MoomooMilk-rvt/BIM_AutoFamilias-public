# Prompts por fase: Claude (planificador y auditor) y Codex `gpt-6.3-astra` (implementador)

> **Actualización V2.** Este documento conserva el corte de la Fase 1. Para continuar rigen el [plan actualizado](02_PLAN_MEJORA.md) y la [auditoría y pruebas de la V2](07_AUDITORIA_V2.md). D1 a D7 quedaron resueltas. Las pruebas eléctricas anteriores ahora deben comprobar que se omiten esos conectores.

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Cada fase usa tres textos: el **prompt de planificación** (Claude), el **encargo de implementación** (Codex) y el **prompt de auditoría** (Claude).

**Con Deska** (orquestador de agentes que usó el revisor):

1. Abrir una tarea de Claude Code en plan mode y pegar el prompt de planificación de la fase.
2. Con el plan aprobado por el autor, Claude abre la tarea hija de Codex con `task_start` (`provider: codex`, `model: gpt-6.3-astra`) usando el encargo de implementación.
3. Cuando Codex termina, Claude corre el prompt de auditoría.

**Sin Deska:**

1. Abrir Claude Code en la carpeta del repositorio, activar plan mode (Shift+Tab) y pegar el prompt de planificación.
2. Con el plan aprobado, abrir Codex (CLI, extensión de VS Code o web) en la misma carpeta y pegar el encargo completo. Sirve cualquier otro agente de código; el encargo no depende de Codex.
3. Al terminar, volver a Claude Code y pegar el prompt de auditoría junto con el reporte del implementador.

Si sólo se usa un agente, puede hacer los tres pasos en sesiones separadas. Conviene no mezclar planear e implementar en la misma sesión: la auditoría pierde valor si la hace quien escribió el código.

Codex corre una tarea a la vez; los encargos se encadenan. Cada encargo es autocontenido porque Codex no ve la conversación.

Los marcadores `[D1]`…`[D7]` remiten a las decisiones del autor en `02_PLAN_MEJORA.md`. No se lanza un encargo con un marcador sin resolver.

---

**Regla vigente de Git.** Al terminar una modificación, verifica los cambios, haz commit y push de los archivos propios y confirma el SHA remoto. El encargo original de F1 se conserva como registro histórico.

## Prompt de planificación (Claude Code, plan mode). Sirve para cualquier fase

```markdown
Rol: orquestador y arquitecto (ver `docs/03_PROMPT_MAESTRO.md` §1).
Fase: [F2 | F3 | F4 | F5] de `docs/02_PLAN_MEJORA.md`.

1. Lee `AGENTS.md`, `docs/01_INFORME_AUDITORIA.md` y `docs/02_PLAN_MEJORA.md`.
2. Revalida el estado: `git status`, `.venv/Scripts/python -m pytest -q BIM_AutoFamilias/motor_py3/tests`,
   y qué hallazgos H-xx de la fase siguen abiertos (con evidencia `archivo:línea`).
3. Si hay una brecha técnica, revisa primero `../_referencias_BIM_AutoFamilias/repos/`
   y la documentación oficial de la Revit API. Cita URL y SHA.
4. Entrega el plan: archivos, contratos que cambian, riesgos, pruebas automáticas, pruebas manuales en
   Revit y criterio de aceptación. Divide en encargos de Codex que no compartan archivos.
5. Lista las decisiones pendientes del autor, una por una, con recomendación.
No edites código en esta etapa.
```

---

## F1. Estabilizar y hacer verificable (encargo enviado el 2026-12-29)

Texto íntegro del encargo que ejecutó Codex `gpt-6.3-astra`. Sirve como modelo de encargo bien acotado.

```markdown
# Encargo Fase 1 — BIM_AutoFamilias (implementación)

## Rol
Ingeniero de software senior Python (CPython 3.11+ e IronPython 2.7/pyRevit) con experiencia en Revit API
y BIM MEP. Eres el IMPLEMENTADOR. Claude Code orquesta y audita; las decisiones de diseño ya están tomadas
abajo. Si detectas un problema con una decisión, NO la cambies: repórtala como pendiente.

## Contexto
Repo `.` (master, checkout compartido). Plugin pyRevit que convierte
fichas técnicas en familias Revit: `motor_py3/extraer_ficha.py` (Gemini → tipo + cotas → 7 constructores →
JSON), `generar_cad.py` (CadQuery), `render_preview.py`, y el pushbutton `script.py` + `ui.xaml`
(IronPython 2.7). Usa como referencia el respaldo previo a F1 o el código de `39ca356c`.
El venv de `motor_py3/venv` no funciona aquí: crea `.venv` en la raíz con pytest.

## Objetivo
Dejar el plugin estable, portable y con pruebas, SIN cambiar la geometría ni el comportamiento de la IA.

## Tareas
0. Golden JSON de los 7 constructores (info vacío y de ejemplo) antes de editar.
1. Rutas portables (`config_app.py`, `BIM_AUTOFAMILIAS_HOME`; clave por `GEMINI_API_KEY` y luego config.json).
2. Bug de catálogo: la fila sobrescribe la clave base equivalente (sin mayúsculas) con alias por constructor
   (tanque: A→Diametro_A_mm, B→Longitud_B_mm, C→Altura_C_mm, capacidad_litros, tara_kg); en script.py la
   deduplicación conserva el ÚLTIMO valor no vacío. Prueba de regresión del caso 180 L.
3. tipo_equipo desconocido → error (código 2) con los tipos soportados.
4. `metadata.cotas_por_defecto` y `metadata.advertencias` (defaults y autocorrecciones de unidades), visibles
   en `validar_modelo_previo`. Sin cambiar valores ni reglas.
5. Lógica pura de script.py → `mi_extension.extension/lib/autofamilias_logica.py` (IronPython 2.7 y CPython 3).
6. script.py: liberar el botón en todas las salidas; lote con RollBack/cierre y materiales; enrutar Electrical
   y Duct a `crear_conector_multidisciplina`; imports de `parametrizar_tanque_basico`; alerta si la categoría
   del JSON no coincide con la plantilla.
7. generar_cad.py: quitar la línea duplicada de `crear_cilindro`.
8. extraer_ficha.py: imports pesados dentro de las funciones. No tocar el prompt ni la llamada al modelo.
9. ui.xaml: #10B981→#047857, #94A3B8→#475569, IsCancel en Cancelar.
10. requirements.txt (versiones del venv actual), requirements-dev.txt, `*.bak` en .gitignore.
11. pytest (golden, invariantes, regresión 180 L, parsear_paginas, tipo desconocido, cotas_por_defecto,
    lógica de lib/) y py_compile de script.py y lib/.

## Límites
Archivos permitidos: motor_py3/ (salvo config.json y venv/), script.py, ui.xaml, lib/, .gitignore, .venv/.
Prohibido: docs/, AGENTS.md, CLAUDE.md, README.md raíz, .bak, prefs.json, salidas/, config.json.
No leer ni imprimir la clave. No llamar a Gemini. Sin commit, push, stash, reset, checkout, git rm ni git add.
Skills: safe-refactor, antislop-code, antislop-human.

## Definición de completado
pytest en verde con conteo real; py_compile sin errores; golden idénticos; lo que depende de Revit
marcado como pendiente de prueba con pasos manuales.

## Formato (caveman)
1. Resultado 2. Cambios `archivo:línea` 3. Verificación real 4. Pendientes y decisiones.
```

---

## F2. Contrato `FamilySpec v1` y extracción confiable

Se divide en 3 encargos encadenados que no comparten archivos.

### F2-a. Contrato y adaptador

```markdown
# Encargo F2-a — FamilySpec v1 (implementación)

## Rol
Implementador Python senior (Pydantic 2, JSON Schema 2020-12). Claude Code orquesta y audita. Si una
decisión no te cuadra, repórtala como pendiente; no la cambies.

## Contexto
Repo `.`. Lee `AGENTS.md`, `docs/01_INFORME_AUDITORIA.md` §5.1 y
`docs/02_PLAN_MEJORA.md` §F2. Referencia de diseño (sólo leer, no copiar):
`../_referencias_BIM_AutoFamilias/repos/ArchSmarterFamFab/ArchSmarterFamFab/EmbeddedContent/family-schema.json`.
El JSON actual (`metadata`, `tipos`, `geometria`, `conectores`) lo producen los 7 constructores de
`motor_py3/extraer_ficha.py` y lo consume `script.py`. Pruebas: `.venv/Scripts/python -m pytest -q`.

## Objetivo
Definir el contrato versionado entre el motor y Revit, con trazabilidad por parámetro, sin cambiar la
geometría.

## Tareas
1. `schemas/familyspec.v1.schema.json` y modelos Pydantic en `motor_py3/contrato/familyspec.py`:
   - `metadata`: nombre_familia, categoria, plantilla_rft, unidades ("mm"), schema_version ("1.0"),
     tipo_equipo, cotas_por_defecto, advertencias.
   - `parametros[]`: nombre, tipo_dato (longitud|numero|texto|si_no), instancia_o_tipo, valor, unidad,
     grupo, fuente (`ficha:pN` | `web:<url>` | `supuesto` | `manual`), estado (ok|supuesto|NeedsInput|conflicto).
   - `planos_referencia[]` (opcional en v1): nombre, direccion (x|y|z), desfase (número o expresión).
   - `geometria[]`: los tipos actuales (caja, cilindro, tanque_revolucion) con medidas numéricas O expresiones
     de texto que referencian parámetros (`"Diametro_A_mm / 2"`).
   - `conectores[]`: discriminados por `dominio` (piping|duct|electrical) con sus campos; electrical: voltaje_v,
     polos, carga_aparente_va, factor_potencia (todos opcionales y con estado).
   - `tipos[]`: nombre y valores por parámetro.
2. `motor_py3/contrato/adaptador.py`: convierte el JSON actual a FamilySpec v1 y viceversa (ida y vuelta
   sin pérdida para los 14 golden).
3. Validar la salida en `main()` de extraer_ficha.py antes de escribirla; si no valida, error con la ruta del
   campo. Escribir `familyspec.json` además de `ultimo_modelo.json` (compatibilidad).
4. Pruebas: los 14 golden validan; ida y vuelta idéntica; casos inválidos rechazados con mensaje útil.

## Límites
Archivos permitidos: `schemas/`, `motor_py3/contrato/`, `motor_py3/extraer_ficha.py` (sólo `main()`),
`motor_py3/tests/`. Prohibido: script.py, ui.xaml, docs/, prompt de la IA, constructores.
Haz commit y push al terminar las pruebas. Sin llamadas a la API. Skills: codebase-design, domain-modeling, safe-refactor, antislop-code.

## Definición de completado
pytest en verde con conteo; golden sin cambios; esquema publicado y probado.

## Formato (caveman)
1. Resultado 2. Cambios `archivo:línea` 3. Verificación real 4. Pendientes.
```

### F2-b. Extracción estructurada y trazable

```markdown
# Encargo F2-b — Extracción estructurada (implementación)

## Rol
Implementador Python senior con experiencia en extracción documental con LLM. Claude Code orquesta y audita.

## Contexto
Repo `.`. Requiere F2-a terminado (`motor_py3/contrato/`).
Hoy `extraer_ficha.py` llama a Gemini con `response_mime_type="application/json"` sin esquema y luego hace
`json.loads`. Proveedor decidido: [D4: Gemini directo con response_json_schema | instructor con max_retries].
Documentación: https://ai.google.dev/gemini-api/docs/structured-output ; https://python.useinstructor.com/integrations/genai/

## Objetivo
Que cada cota extraída traiga valor, unidad original, página y evidencia, y que la conversión de unidades
la haga el código.

## Tareas
1. `motor_py3/extraccion/esquemas.py`: un modelo Pydantic de cotas por tipo de equipo (los 7), donde cada
   campo es `{valor: float|None, unidad: "mm"|"cm"|"in"|"m"|None, pagina: int|None, evidencia: str|None}`.
2. Clasificación en dos pasos: primero `tipo_equipo` (enum de los 7 tipos), después extracción con el esquema
   del tipo. Conserva el texto de las reglas de `PROMPT_TABLA` repartido por tipo, sin perder ninguna nota.
3. Normalización con `pint` en `motor_py3/extraccion/unidades.py`. Las heurísticas ×10/÷10 actuales pasan a
   generar una advertencia de "posible error de escala" en lugar de corregir.
4. Estados: valor de la ficha → ok; default del constructor → supuesto; cota indispensable ausente →
   NeedsInput (lista por tipo en el registro; empieza con las que hoy tienen default de otro modelo).
5. Web: los datos de `enriquecer_con_web` entran como parámetros con `fuente: "web:<url>"` y nunca
   sobrescriben un dato `ok`.
6. Carpeta por corrida `salidas/<AAAAMMDD-HHMMSS>_<sha1-8 de la ficha>/` con: respuesta cruda, extracción,
   familyspec.json, log. Copia de compatibilidad en `salidas/ultimo_modelo.json`.
7. Pruebas con respuestas de Gemini simuladas (fixtures JSON), sin red.

## Límites
Archivos permitidos: `motor_py3/extraccion/`, `motor_py3/extraer_ficha.py`, `motor_py3/requirements*.txt`,
`motor_py3/tests/`. Prohibido: constructores (salvo leer su lista de defaults), script.py, docs/.
No llamar a la API: si necesitas validar contra el modelo real, deja el comando listo y repórtalo como pendiente.
Haz commit y push de los cambios verificados. Skills: safe-refactor, security-review (entradas externas), antislop-code.

## Definición de completado
pytest en verde con conteo; ningún valor supuesto sin estado; golden de geometría sin cambios para entradas
equivalentes.

## Formato (caveman)
1. Resultado 2. Cambios 3. Verificación 4. Pendientes.
```

### F2-c. Registro de equipos y conjunto de evaluación

```markdown
# Encargo F2-c — Registro de equipos + evaluación (implementación)

## Rol
Implementador Python senior (refactor seguro, pruebas). Claude Code orquesta y audita.

## Contexto
Repo `.`. Requiere F2-a y F2-b. Los 7 constructores viven en
`motor_py3/extraer_ficha.py` y se despachan con un if/elif.

## Objetivo
Que agregar un equipo no toque el núcleo, y poder medir la exactitud de la extracción.

## Tareas
1. Mover cada constructor a `motor_py3/equipos/<tipo>/` con `receta.py` (el constructor tal cual),
   `esquema.py` (el modelo de cotas de F2-b), `alias.py` (alias de catálogo), `README.md` (qué cotas usa y
   de qué vista de la ficha salen) y `tests/`.
2. `motor_py3/equipos/__init__.py`: registro que descubre las carpetas; el enum de `tipo_equipo` y la parte
   de clasificación del prompt se generan desde el registro.
3. `extraer_ficha.py` queda como CLI delgada que usa el registro.
4. `motor_py3/eval/`: estructura para fichas de prueba con verdad de campo (`<ficha>.pdf` + `<ficha>.esperado.json`)
   y `evaluar.py` que reporta exactitud por campo y por tipo. No incluye fichas (las aporta el autor).
   El script se ejecuta bajo demanda (consume API) y avisa el número de llamadas antes de correr.
5. Guía `motor_py3/equipos/AGREGAR_EQUIPO.md`.

## Límites
Archivos permitidos: `motor_py3/equipos/`, `motor_py3/eval/`, `motor_py3/extraer_ficha.py`, `motor_py3/tests/`.
Golden idénticos antes y después (safe-refactor). Haz commit y push al terminar las pruebas. Sin llamadas a la API.

## Definición de completado
pytest en verde con conteo; golden idénticos; un equipo de prueba ficticio agregado y retirado en una prueba
sin tocar el núcleo.

## Formato (caveman)
1. Resultado 2. Cambios 3. Verificación 4. Pendientes.
```

---

## F3. Familias Revit de calidad

```markdown
# Encargo F3 — Escritor paramétrico y conectores (implementación)

## Rol
Desarrollador senior de la Revit API con pyRevit (IronPython 2.7, compatible con CPython 3). Claude Code
orquesta y audita.

## Contexto
Repo `.`. Lee `AGENTS.md`, informe §4.2 y §5.3, plan §F3.
Revit objetivo: [D2]. Estrategia: [D3: paramétrica para tanque, cortina y válvula; lote para bombas].
Referencias (sólo leer):
- `...\repos\ArchSmarterFamFab\ArchSmarterFamFab\Data\FamilyGenerator.cs` (planos con nombre, expresiones).
- `...\repos\RevitSdkSamples\SDK\Samples\FamilyCreation\CreateAirHandler\CS\Command.cs` (conectores Duct con
  ConnectorProfileType, Piping).
- `...\RevitSdkSamples\SDK\Samples\FamilyCreation\AutoParameter` y `TypeRegeneration` (parámetros y QA de tipos).
- API: https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/cd7d7579-1058-e8ca-d55a-c3a914843667.htm
Hay un `RevitAPI.xml` local en `C:\Program Files\Autodesk\Revit 2025\` para verificar firmas.

## Objetivo
Que la familia del tanque flexione con su catálogo y que los conectores y datos eléctricos funcionen en un
proyecto MEP.

## Tareas
1. `mi_extension.extension/lib/escritor_familia.py`: a partir de FamilySpec, crear planos de referencia con
   nombre, parámetros (compartidos si existe `config/parametros_compartidos.txt`), cotas etiquetadas y
   geometría alineada y bloqueada. Primer equipo: tanque (A, B, C, D, E). Funciones pequeñas y con
   transacciones explícitas.
2. Asociar el diámetro de cada conector de tubería a un parámetro de la familia.
3. Conectores Duct con `ConnectorProfileType` (Rectangular si hay ancho y alto; Round si hay diámetro).
   Conectores eléctricos con voltaje, polos, carga aparente y factor de potencia desde FamilySpec;
   si un dato es NeedsInput, el conector se crea y el dato queda vacío con advertencia.
4. Selección de plantilla por categoría con confirmación del usuario. Válvula: tipo de pieza en línea y
   conectores enlazados.
5. `qa_familia.py` (pushbutton o función): para un .rfa, regenerar cada tipo, contar conectores por dominio,
   verificar categoría y parámetros con estado; escribir `reporte_qa.json`.
6. Pruebas CPython de todo lo que no use la API (traducción FamilySpec → órdenes de creación) y py_compile.

## Límites
Archivos permitidos: `script.py`, `mi_extension.extension/lib/`, `config/`, pruebas. Prohibido: motor_py3/,
docs/. Sin f-strings ni pathlib en código pyRevit. Haz commit y push de los cambios verificados.
Skills: codebase-design, safe-refactor, antislop-code.

## Definición de completado
Pruebas CPython en verde con conteo; py_compile sin errores; pasos de QA manual en Revit escritos para el autor
(qué abrir, qué cambiar, qué debe pasar).

## Formato (caveman)
1. Resultado 2. Cambios 3. Verificación 4. Pendientes y pruebas manuales en Revit.
```

---

## F4. Interfaz para revisar y no bloquear

```markdown
# Encargo F4 — Interfaz de revisión (implementación)

## Rol
Desarrollador WPF + pyRevit (IronPython 2.7). Claude Code orquesta y audita.

## Contexto
Repo `.`. Plan §F4. La ventana actual (`ui.xaml`) bloquea Revit durante
el análisis porque `subprocess.Popen().communicate()` corre en el hilo de la interfaz. FamilySpec (F2) trae
fuente, estado y evidencia por cota.

## Tareas
1. Ejecutar el análisis en un hilo de fondo; actualizar estado y progreso con `Dispatcher.Invoke`. La creación
   de la familia sigue en contexto válido de la API (al pulsar Generar en la ventana modal).
2. Pestañas: Cotas (valor, unidad, estado, fuente; recorte de la ficha al seleccionar), Piezas, Conectores,
   Tipos. Los NeedsInput resaltados y bloqueando Generar hasta completarse.
3. Edición por campo validada (adiós a "r, l" en una sola celda); errores junto al campo.
4. Vista previa 3D del STL (imagen renderizada por el motor o visor HelixToolkit, según [D-UI]).
5. El lote usa las ediciones de la tabla.
6. Revisión final con antislop-ui, antislop-human (contraste ≥ 4.5:1, teclado, foco visible, estados) y
   antislop-copywriting (mensajes) en modo `after`: reportar, no rediseñar sin aprobación.

## Límites
Archivos permitidos: `ui.xaml`, `script.py`, `lib/`. Conservar los `x:Name` existentes salvo que se reemplace
la sección completa. Haz commit y push de los cambios verificados.

## Definición de completado
py_compile sin errores; pruebas de lógica en verde; guion de prueba manual (cronometrar: 0 s congelado).

## Formato (caveman)
1. Resultado 2. Cambios 3. Verificación 4. Pendientes.
```

---

## Prompt de auditoría (Claude Code, después de cada encargo)

```markdown
Audita la tarea [T-n] de Codex contra su encargo y `AGENTS.md`.

1. Lee la respuesta de Codex y el diff (`git diff`, `git status`; para archivos nuevos, léelos).
2. Corre tú mismo las pruebas (`.venv/Scripts/python -m pytest -q ...`) y `py_compile`; reporta el conteo real.
3. Verifica cada punto del encargo: hecho / parcial / no hecho, con `archivo:línea`.
4. Revisa con `code-review` (correctitud), `security-review` si tocó entradas externas o dependencias,
   `agentic-eval` si tocó la extracción, y `simplify` para el código cambiado.
5. Revisa compatibilidad IronPython 2.7 en todo lo que corre en pyRevit (f-strings, pathlib, type hints,
   `print` sin paréntesis, `dict` ordenados).
6. Verifica firmas de la Revit API usadas contra la documentación oficial o el `RevitAPI.xml` local.
7. Corrige tú lo menor (1–2 archivos, sin contratos); lo mayor, reábrelo como encargo nuevo a Codex.
8. Actualiza el estado de la fase en `docs/02_PLAN_MEJORA.md` y los hallazgos del informe.
Entrega: resultado, cambios, verificación real, pendientes para el autor (incluidas pruebas en Revit).
```
