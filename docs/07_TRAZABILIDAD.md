# Trazabilidad de la Fase 1 para el autor del complemento

**Versión revisada** · [`2f1d0cdc`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/commit/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad) · 29 de diciembre de 2026 · [Comparar con la base](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/compare/39ca356c...2f1d0cdc)

Si solo haces una comprobación, prueba el catálogo. Antes, la fila de un tamaño podía heredar las medidas del tipo base. Ahora puedes comprobar el cambio con [dos tipos de prueba](#prueba-publica) sin descargar la ficha comercial. Registra por separado lo que ocurra en Revit.

[Historial](#historial) · [Hallazgos y pruebas](#hallazgos) · [Decisiones](#decisiones) · [Inventario de archivos](#inventario)

<a id="historial"></a>

## Qué recibió el repositorio público

El historial de [MoomooMilk-rvt](https://github.com/MoomooMilk-rvt) identifica la cuenta que publicó la entrega. La autoría del complemento anterior a la primera importación queda por confirmar con su creador. El [plan](02_PLAN_MEJORA.md) atribuye la implementación de la Fase 1 a Codex y la revisión a Claude Code. El autor conserva las decisiones de diseño y la validación en Revit.

| Hito público | Qué permite comprobar |
|---|---|
| [`7c4e4a59`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/tree/7c4e4a59) | Primera base saneada disponible. Ya contiene el extractor y la plantilla de configuración. |
| [`cf3a57b3`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/commit/cf3a57b3) | Se excluyó la configuración local. En el historial saneado el cambio visible se limita a `.gitignore`. |
| [`39ca356c`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/commit/39ca356c) | Última base antes de la Fase 1. Se excluyeron preferencias, respaldos y salidas. |
| [`2f1d0cdc`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/commit/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad) | Integra en una sola publicación las dos entregas de origen que se detallan abajo. |

| Entrega original | Correspondencia en la copia pública |
|---|---|
| «Estabiliza el generador de familias y añade pruebas de la Fase 1» | De los 33 archivos que cambiaron, 32 se publicaron sin alteraciones. El ejemplo 01, derivado de una ficha comercial, queda reservado. |
| «Documenta la instalación, la colaboración en GitHub y el plan de mejora» | Se incluyeron las dos guías para agentes, el README y los siete documentos. Los enlaces apuntan al proyecto público y la guía de Revit distingue los ejemplos disponibles. |

La comparación de contenidos con el proyecto de origen dio **40 archivos idénticos, 4 adaptados y 1 reservado**. Los cuatro cambios afectan a `.gitignore`, `README.md`, `docs/00_LEEME.md` y `docs/06_PRUEBA_FASE1_REVIT.md`. El ZIP de entrega contiene 43 archivos, de los cuales 42 tienen versión pública. El repositorio añade `.gitignore` y `CLAUDE.md`. Estos recuentos corresponden al commit revisado, antes de añadir esta guía.

Para consultar cada entrega por separado desde un clon con Git, ejecuta estos comandos en la raíz.

```powershell
git diff --stat 39ca356c 2f1d0cdc -- BIM_AutoFamilias
git diff --stat 39ca356c 2f1d0cdc -- README.md AGENTS.md CLAUDE.md docs
git diff 39ca356c 2f1d0cdc -- .gitignore
```

<a id="hallazgos"></a>

## De la auditoría a la prueba

Los identificadores corresponden al [informe de auditoría](01_INFORME_AUDITORIA.md). Las referencias de código apuntan a la versión revisada. Los pasos P0 a P6 están en la [guía de Revit](06_PRUEBA_FASE1_REVIT.md).

| Hallazgo | Cambio o pendiente | Evidencia y comprobación |
|---|---|---|
| H-01, H-07 | [Fusión de filas](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/extraer_ficha.py#L1348) y [limpieza de tipos](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/lib/autofamilias_logica.py#L125). La duplicación del tipo base queda para D7. | [`test_catalogo_180_l`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_logica.py#L10), P1 y P2. |
| H-02, H-03 | [Lectura de cotas](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/extraer_ficha.py#L131) y [avisos previos](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/lib/autofamilias_logica.py#L148). Siguen existiendo supuestos y autocorrecciones. | [Cotas ausentes, alternativas y conversiones](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_motor.py#L87), P4. |
| H-04, H-05, H-06 | El [extractor](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/extraer_ficha.py#L1551) rechaza equipos desconocidos. Quedan pendientes el esquema y el origen de cada valor. | [Tipo desconocido](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_motor.py#L71). Contrato previsto en F2. |
| H-10, H-14, H-15, H-16 | Se corrigieron importaciones. Siguen pendientes la parametrización, los accesorios enlazados y los parámetros compartidos. | [Plan F3](02_PLAN_MEJORA.md). Cambiar de tipo dentro de una familia y generar archivos por lote son pruebas diferentes. |
| H-11, H-12 | [Selección del conector](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/script.py#L516) y [perfil del ducto](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/script.py#L380). | [Pruebas de enrutamiento](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_pushbutton.py#L126). Verificar caras, sistemas y perfiles en P5 y P6. |
| H-13 | [Validación de categoría y plantilla](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/lib/autofamilias_logica.py#L148). La selección automática sigue pendiente. | [Plantilla incompatible](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_logica.py#L79), P4. |
| H-17 | [Lote](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/script.py#L304) con materiales y cierre en caso de error. Falta incorporar las ediciones de la tabla al lote. | [Continuidad y materiales](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_pushbutton.py#L82), P2. |
| H-20, H-21, H-22 | [Generar](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/script.py#L999) libera el botón. La espera durante el análisis y la edición de medidas siguen en F4. | [Liberación del botón](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_pushbutton.py#L41), P3. |
| H-23, H-24 | [Contraste y cancelación](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/ui.xaml). Queda trabajo de teclado y visualización. | P0 y P3, incluida la tecla Esc. |
| H-30, H-33, H-34 | Registro de equipos, salidas por ejecución y uso de archivos CAD. | [Plan F2, F4 y F5](02_PLAN_MEJORA.md). Pendientes. |
| H-31, H-40, H-42 | [Rutas y configuración](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/config_app.py). Cada instalación necesita su entorno y su clave local. | [Rutas y prioridad de configuración](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_config.py). |
| H-32, H-35 | Se añadieron pruebas y se retiró código redundante de [`crear_cilindro`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/generar_cad.py#L14). | [Comparaciones de los constructores](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_motor.py#L24). La exportación STEP/STL requiere una prueba aparte. |
| H-41, H-43, H-44 | [Exclusiones](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/.gitignore) y [guía de instalación](../README.md). La distribución sigue sujeta a D1. | Revisar las dependencias y el [inventario](#inventario) antes de distribuir. |

### Qué cubren las 74 pruebas

| Módulo | Casos | Alcance |
|---|---:|---|
| [Configuración](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_config.py) | 3 | Rutas y prioridad de la variable de entorno. |
| [Lógica compartida](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_logica.py) | 11 | Catálogo, alias, codificación y alertas. |
| [Motor](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_motor.py) | 48 | Incluye 14 comparaciones de referencia para siete constructores, cada uno con entrada vacía y de ejemplo. |
| [Botón](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_pushbutton.py) | 12 | Control de flujo con objetos simulados de Revit y WPF. |

El [registro de la Fase 1](02_PLAN_MEJORA.md) también documenta una comparación de 700 casos y la revisión de 17 filas. Son comprobaciones históricas separadas de pytest. Para repetir la suite pública, instala las [dependencias de prueba](../README.md#3-probar-los-cambios) y ejecuta lo siguiente.

```powershell
.\.venv\Scripts\python.exe -m pytest -q BIM_AutoFamilias/motor_py3/tests
```

<a id="prueba-publica"></a>

## Prueba pública del catálogo y el lote

Este ejercicio usa la misma fila que [`test_catalogo_180_l`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_logica.py#L10) y la base de prueba del [constructor](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/extraer_ficha.py#L544). Las medidas son datos de ensayo. Las cotas de la base son supuestos del motor. El ejemplo permite detectar si se repite la fila base al exportar el catálogo, sin compartir una ficha ni llamar a Gemini.

En PowerShell, desde la raíz del clon, genera un JSON en una carpeta temporal nueva. Conserva la ruta que imprime el comando.

```powershell
@'
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("BIM_AutoFamilias/motor_py3").resolve()))
import extraer_ficha as motor

fila = {"capacidad_litros": 180, "tara_kg": 66, "A": 609.6, "B": 997.0,
        "C": 717.6, "D": 558.8, "E": 316.0, "F": 50.8}
info = {"tipo_equipo": "tanque_gas_estacionario", "fabricante": "Prueba",
        "modelo": "Ensayo", "catalogo_filas": [{"nombre": "180 L", "parametros": fila}]}
base = motor.construir_tanque_gas_estacionario(info)
datos = motor.fusionar_catalogo_tipos(base, info)
tipos = [t["parametros"] for t in datos["tipos"]]
assert [(p["Capacidad_Litros"], p["Diametro_A_mm"]) for p in tipos] == [(120, 508), (180, 609.6)]
destino = Path(tempfile.mkdtemp(prefix="bim_prueba_")) / "catalogo_dos_tipos.json"
destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
print(destino)
'@ | .\.venv\Scripts\python.exe -I -B -
```

1. Carga ese JSON con la plantilla `Metric Mechanical Equipment.rft` y guarda la familia en la misma carpeta temporal. Revisa el aviso de cotas supuestas.
2. Para el catálogo, elige **No** al preguntar por el lote. En el TXT comprueba que las dos filas conserven sus valores respectivos, 120 L y Ø508 mm, 180 L y Ø609,6 mm.
3. Repite con **Sí** para el lote. Comprueba que se creen dos familias, compara el tamaño de los cuerpos y revisa los materiales.
4. Registra «ensayo público de dos tipos» en la [plantilla de resultados](06_PRUEBA_FASE1_REVIT.md#3-plantilla-de-resultados-copiar-llenar-y-enviar). Mantén separados los resultados de P1 y P2 con las 17 filas originales. Si no dispones de esa fuente, marca esos dos casos como pendientes.

<a id="decisiones"></a>

## Qué debe resolver el autor

| Decisión | Estado documentado | Evidencia para cerrarla |
|---|---|---|
| D1 · Uso y distribución | Pendiente | Uso previsto y revisión de licencias de las dependencias. |
| D2 · Versiones de Revit | Pendiente | Versiones de Revit, pyRevit y plantillas probadas. |
| D3 · Familias paramétricas o lote | Pendiente | Comportamiento deseado al cambiar de tipo en cada equipo. |
| D4 · Proveedor de IA | Pendiente | Proveedor elegido y condiciones para enviar fichas. |
| D5 · Electric Engine | Pendiente | Alcance del intercambio de datos eléctricos. |
| D6 · Limpieza | Resuelta para el historial público | [Reglas de exclusión](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/.gitignore) y archivos versionados. |
| D7 · Tipo base repetido | Pendiente para F2 | Criterio del autor para identificar y fusionar filas equivalentes. |

Conserva la decisión, fecha y versión probada en el [plan](02_PLAN_MEJORA.md#decisiones-resumen) o en un [Issue](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/issues) asociado. En una incidencia incluye el código H o P, versión del complemento, pasos, resultado esperado y observado. Revisa capturas y registros antes de compartirlos.

<a id="inventario"></a>

## Inventario verificable de la entrega

[Árbol de 44 archivos](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/tree/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad) · `f8052e5a802ce6edb4b23651cbb676061e0520b1`

Cada enlace abre el archivo tal como se publicó en la Fase 1. El identificador abreviado de Git corresponde al contenido del archivo. Para verificar la versión aun cuando cambie `master`, ejecuta lo siguiente.

```powershell
git rev-parse '2f1d0cdc^{tree}'
git ls-tree -r --abbrev=12 2f1d0cdc
git diff --name-status 2f1d0cdc HEAD
```

Quedan fuera las credenciales, preferencias de la máquina, entornos, archivos compilados, respaldos, puntos de guardado locales y salidas de fichas. El generador de ejemplos se conserva para el autor. Su primer caso requiere la salida original indicada en la [guía](06_PRUEBA_FASE1_REVIT.md#1-preparación).

### Documentación y reglas del proyecto (11)

| Archivo | Contenido Git |
|---|---|
| [`.gitignore`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/.gitignore) | `a429cf517a44` |
| [`AGENTS.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/AGENTS.md) | `b08e212b95a2` |
| [`CLAUDE.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/CLAUDE.md) | `43c994c2d361` |
| [`README.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/README.md) | `102d1b89f44b` |
| [`00_LEEME.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/00_LEEME.md) | `c2b57d668543` |
| [`01_INFORME_AUDITORIA.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/01_INFORME_AUDITORIA.md) | `581cf31dfbff` |
| [`02_PLAN_MEJORA.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/02_PLAN_MEJORA.md) | `0921b9068056` |
| [`03_PROMPT_MAESTRO.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/03_PROMPT_MAESTRO.md) | `85321c9ad39e` |
| [`04_PROMPTS_POR_FASE.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/04_PROMPTS_POR_FASE.md) | `0a896d3a3ed2` |
| [`05_REPOSITORIOS_REFERENCIA.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/05_REPOSITORIOS_REFERENCIA.md) | `bf7e0cb3a569` |
| [`06_PRUEBA_FASE1_REVIT.md`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/docs/06_PRUEBA_FASE1_REVIT.md) | `b43c52ebf66b` |

### Extensión pyRevit (3)

| Archivo | Contenido Git |
|---|---|
| [`script.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/script.py) | `9798f49bb94b` |
| [`ui.xaml`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/Herramientas.tab/Familias.panel/GeneradorFamilias.pushbutton/ui.xaml) | `df508146cd2c` |
| [`autofamilias_logica.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/mi_extension.extension/lib/autofamilias_logica.py) | `4a26e5da5b70` |

### Motor y configuración (7)

| Archivo | Contenido Git |
|---|---|
| [`config.example.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/config.example.json) | `cb29b23fe09e` |
| [`config_app.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/config_app.py) | `267f71b8e226` |
| [`extraer_ficha.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/extraer_ficha.py) | `d470548686d2` |
| [`generar_cad.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/generar_cad.py) | `650a843b3447` |
| [`render_preview.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/render_preview.py) | `42893508a3bc` |
| [`requirements-dev.txt`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/requirements-dev.txt) | `3fdf1e14fe96` |
| [`requirements.txt`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/requirements.txt) | `1ac030e30d90` |

### Pruebas automáticas (5)

| Archivo | Contenido Git |
|---|---|
| [`conftest.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/conftest.py) | `40825a5c9379` |
| [`test_config.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_config.py) | `6f6a54c09aa9` |
| [`test_logica.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_logica.py) | `69fb3968ce47` |
| [`test_motor.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_motor.py) | `4c73a9d2b836` |
| [`test_pushbutton.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/test_pushbutton.py) | `d06921331eca` |

### Referencias de geometría, tipos y conectores (14)

| Archivo | Contenido Git |
|---|---|
| [`bomba_duplex_vertical_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_duplex_vertical_ejemplo.json) | `b16f8cf07b07` |
| [`bomba_duplex_vertical_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_duplex_vertical_vacio.json) | `75c135af8cf7` |
| [`bomba_splitcase_diesel_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_splitcase_diesel_ejemplo.json) | `9998a09d0009` |
| [`bomba_splitcase_diesel_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_splitcase_diesel_vacio.json) | `7acc74073e06` |
| [`bomba_splitcase_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_splitcase_ejemplo.json) | `9f0764a2aa90` |
| [`bomba_splitcase_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_splitcase_vacio.json) | `38051ec0fcb0` |
| [`bomba_vertical_multietapa_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_vertical_multietapa_ejemplo.json) | `851fd6625c1a` |
| [`bomba_vertical_multietapa_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/bomba_vertical_multietapa_vacio.json) | `78165a374dc1` |
| [`cortina_aire_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/cortina_aire_ejemplo.json) | `076bc5d83747` |
| [`cortina_aire_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/cortina_aire_vacio.json) | `76cd8f851426` |
| [`tanque_gas_estacionario_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/tanque_gas_estacionario_ejemplo.json) | `ba081e256089` |
| [`tanque_gas_estacionario_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/tanque_gas_estacionario_vacio.json) | `a56267a5d53a` |
| [`valvula_expansion_termostatica_ejemplo.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/valvula_expansion_termostatica_ejemplo.json) | `a19b63c0c4c1` |
| [`valvula_expansion_termostatica_vacio.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/golden/valvula_expansion_termostatica_vacio.json) | `0a8ee7b3b6ac` |

### Pruebas manuales (4)

| Archivo | Contenido Git |
|---|---|
| [`02_valvula_pipe_accessories.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/revit_manual/02_valvula_pipe_accessories.json) | `92ba038b5ad2` |
| [`03_conectores_mep.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/revit_manual/03_conectores_mep.json) | `6933103d9291` |
| [`04_electrico_sin_sistema.json`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/revit_manual/04_electrico_sin_sistema.json) | `591fe683c0ce` |
| [`generar_fixtures.py`](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/blob/2f1d0cdcfaeef661a46f1a2b6b2e8df420939dad/BIM_AutoFamilias/motor_py3/tests/revit_manual/generar_fixtures.py) | `5cd632010639` |
