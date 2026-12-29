# Repositorios de referencia

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Datos verificados con la API de GitHub el 2026-12-29 (estrellas, licencia, último push). Criterio de selección: utilidad para este plugin, licencia, mantenimiento, pruebas, seguridad y compatibilidad con Revit 2023–2026 y pyRevit.

Regla: un repositorio de referencia se lee para aprender el patrón. Su código no se copia, ni se ejecuta, ni se agrega como dependencia sin aprobación del autor y revisión de licencia.

## 1. Clonados localmente

Estos cinco proyectos se revisaron en clones separados de la carpeta del plugin. Las rutas de los prompts suponen que se guardan en `../_referencias_BIM_AutoFamilias/repos/` desde la raíz del repositorio. Son de sólo lectura y se pueden consultar también desde los enlaces de la tabla.

| Repositorio | SHA local | Licencia | ★ | Último push | Qué aprender | Fase |
|---|---|---|---|---|---|---|
| [kilkellym/ArchSmarterFamFab](https://github.com/kilkellym/ArchSmarterFamFab) | `5b7824d` | MIT | 38 | 2026-10-01 | El más cercano a esta idea. La IA (Claude) genera un JSON de familia que valida un esquema (`EmbeddedContent/family-schema.json`: planos de referencia, parámetros, extrusión, barrido, fundido, restricciones, expresiones) y un ejecutor C# lo construye (`Data/FamilyGenerator.cs`). Incluye un visor HTML del JSON y `validate_family.py`. | F2, F3 |
| [jeremytammik/RevitSdkSamples](https://github.com/jeremytammik/RevitSdkSamples) | `4ca6a3d` | MIT | 178 | 2024-12-12 | `FamilyCreation/CreateAirHandler`: familia MEP con conectores Duct (con `ConnectorProfileType`) y Piping creados por código. `AutoParameter`: parámetros en lote. `TypeRegeneration`: regenerar cada tipo para detectar los que fallan (base del QA). `ValidateParameters`. | F3 |
| [jeremytammik/the_building_coder_samples](https://github.com/jeremytammik/the_building_coder_samples) | `cf37480` | MIT | 436 | 2025-05-04 | Cientos de ejemplos de la Revit API comentados en el blog The Building Coder: familias, conectores, parámetros compartidos, unidades. | F3 |
| [Demolinator/revit-mcp-server](https://github.com/Demolinator/revit-mcp-server) | `1111179` | MIT | 57 | 2026-12-20 | Servidor MCP vía pyRevit para Revit 2024–2027 con 48 herramientas (`load_family`, `place_family`, `list_families`…). Permite que un agente cargue y coloque la familia generada para QA automatizado. Su README documenta el paso de Revit 2027 a .NET 10. | F3 (QA) |
| [blueray32/ai-revit-family-maker](https://github.com/blueray32/ai-revit-family-maker) | `d250bab` | **Sin licencia** | 7 | 2025-11-14 | Arquitectura de agente con Pydantic AI y APS Design Automation (Revit en la nube): "quality gates" de nombres, unidades y prueba de flexión. **Sólo lectura de ideas**: sin licencia no se puede reutilizar código. | F2, F5 |

Actualizar un clon (desde una terminal, sin ejecutar nada del repositorio):

```bash
REF="../_referencias_BIM_AutoFamilias/repos"
git -C "$REF/ArchSmarterFamFab" pull --ff-only --depth 1
```

## 2. Candidatos a dependencia (no clonados)

| Repositorio | Licencia | ★ | Último push | Uso propuesto | Fase | Nota |
|---|---|---|---|---|---|---|
| [567-labs/instructor](https://github.com/567-labs/instructor) | MIT | 14.2k | 2026-12-22 | Extracción estructurada con Pydantic y reintentos guiados por validación (`max_retries`); soporta Gemini vía `google-genai` | F2 | Gemini no admite `Union` en salidas estructuradas, salvo `Optional` |
| [googleapis/python-genai](https://github.com/googleapis/python-genai) | Apache-2.0 | 4.2k | 2026-12-29 | Ya en uso (3.12.0). Usar `response_json_schema` con el esquema Pydantic | F2 | [Docs de structured output](https://ai.google.dev/gemini-api/docs/structured-output) |
| [hgrecco/pint](https://github.com/hgrecco/pint) | BSD-3 (GitHub: NOASSERTION) | 2.9k | 2026-12-13 | Conversión de unidades explícita (mm, cm, in, m) en vez de heurísticas ×10 | F2 | |
| [docling-project/docling](https://github.com/docling-project/docling) | MIT | 72.6k | 2026-12-29 | Tablas de fichas con varios modelos (catálogos); estructura del PDF antes de enviarlo al LLM | F2 | Pesado (modelos de layout); evaluar contra `page.find_tables()` de PyMuPDF |
| [pymupdf/PyMuPDF](https://github.com/pymupdf/PyMuPDF) y [pymupdf4llm](https://github.com/pymupdf/pymupdf4llm) | **AGPL-3.0** | 11.4k / 2.3k | 2026-12-29 | Ya en uso (render y texto) | F0 | Para venta o distribución: licencia comercial de Artifex, o cambiar a `pypdfium2` + `pdfplumber` |
| [javvi51/edocr2](https://github.com/javvi51/edocr2) | MIT | 93 | 2025-01-22 | OCR de cotas en planos mecánicos con verificación por modelo de visión | F2 (opcional) | 138 MB; poco activo. Sólo si las fichas escaneadas fallan con el LLM |
| [CadQuery/cadquery](https://github.com/CadQuery/cadquery) | Apache-2.0 (GitHub: NOASSERTION) | 6.5k | 2026-12-21 | Ya en uso (2.8.0). Vista previa 3D y validación de geometría | F4 | |
| [build123d/build123d](https://github.com/build123d/build123d) | Apache-2.0 | 4.4k | 2026-12-27 | Alternativa moderna a CadQuery sobre el mismo kernel OCCT | — | Sólo si CadQuery limita |
| [mikedh/trimesh](https://github.com/mikedh/trimesh) | MIT | 3.8k | 2026-12-29 | Validar el STL (cerrado, volumen, interferencias entre piezas) y renderizar miniaturas | F2/F4 | |
| [helix-toolkit/helix-toolkit](https://github.com/helix-toolkit/helix-toolkit) | MIT | 2.3k | 2026-12-29 | Visor 3D WPF del STL dentro de la ventana del plugin | F4 | Requiere cargar el ensamblado .NET desde pyRevit |
| [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | LGPL-3.0 | 3.2k | 2026-12-29 | Exportar el mismo FamilySpec a IFC (openBIM) | F5 | |
| [syrupy-project/syrupy](https://github.com/syrupy-project/syrupy) | MIT | 914 | 2026-12-29 | Snapshots de pytest para los golden | F1/F2 | |
| [HypothesisWorks/hypothesis](https://github.com/HypothesisWorks/hypothesis) | MPL-2.0 (GitHub: NOASSERTION) | 9.5k | 2026-12-29 | Pruebas de propiedades: ninguna cota produce dimensiones ≤ 0 | F2 | |

## 3. Herramientas de Revit y del ecosistema

| Repositorio | Licencia | ★ | Último push | Uso | Nota |
|---|---|---|---|---|---|
| [pyrevitlabs/pyRevit](https://github.com/pyrevitlabs/pyRevit) | GPL-3.0 | 2.2k | 2026-12-29 | Plataforma del plugin. v7.2.0 (2026-12-23): IronPython sigue por defecto, CPython "más cerca"; `pyrevit.forms` funciona en ambos motores | Mantener código compatible con IronPython 2.7 y CPython 3 |
| [lookup-foundation/RevitLookup](https://github.com/lookup-foundation/RevitLookup) | MIT | 1.5k | 2026-12-29 | Inspeccionar la familia generada (conectores, parámetros, referencias) al depurar | Herramienta de escritorio, no dependencia |
| [mcp-servers-for-revit/mcp-servers-for-revit](https://github.com/mcp-servers-for-revit/mcp-servers-for-revit) | MIT | 521 | 2026-04-05 | Monorepo sucesor de `revit-mcp` (archivado). Es el que usa el revisor en su equipo (`mcp-server-for-revit`) | QA asistido por agentes |
| [oakplank/RevitMCP](https://github.com/oakplank/RevitMCP) | MIT | 76 | 2026-12-25 | MCP por stdio para Claude Code y Codex, con interfaz web | Alternativa a Demolinator |
| [KennanChan/Revit.Async](https://github.com/KennanChan/Revit.Async) | MIT | 289 | 2025-10-10 | Patrón async/await sobre `ExternalEvent` para ventanas no modales | Referencia del patrón (C#) |
| [geberit/Revit.TestRunner](https://github.com/geberit/Revit.TestRunner) | MIT | 94 | 2026-11-02 | Pruebas NUnit dentro de Revit | Sólo si el escritor se migra a C# |
| [ricaun-io/RevitTest](https://github.com/ricaun-io/RevitTest) | MIT | 56 | 2025-04-04 | Framework NUnit multiversión para la Revit API | Ídem |
| [Nice3point/RevitTemplates](https://github.com/Nice3point/RevitTemplates) | MIT | 471 | 2026-12-23 | Plantillas de add-ins C# multiversión | Si en el futuro se pasa de pyRevit a add-in C# |
| [jeremytammik/AdnRme](https://github.com/jeremytammik/AdnRme) | MIT | 26 | 2023-08-28 | Ejemplos de Revit MEP eléctrico y HVAC (conectores, sistemas) | Antiguo; útil para conceptos |
| [gtalarico/ironpython-stubs](https://github.com/gtalarico/ironpython-stubs) | (GitHub: NOASSERTION) | 264 | 2023-11-29 | Autocompletado de la Revit API en el editor | Sin mantenimiento reciente |

## 4. Descartados

| Repositorio | Motivo |
|---|---|
| [esanzgadea/brief-to-bim](https://github.com/esanzgadea/brief-to-bim) | Genera distribuciones arquitectónicas (muros y cuartos), no familias; sin licencia; 0 ★ |
| [mcp-servers-for-revit/revit-mcp](https://github.com/mcp-servers-for-revit/revit-mcp) | Archivado; reemplazado por el monorepo |
| `s1mboly/LLM-BIM-Replication` | Aparece en búsquedas, pero el repositorio no existe en GitHub |

## 5. Documentación oficial consultada

- Revit API 2026, `ConnectorElement`: sobrecargas de `CreatePipeConnector`, `CreateDuctConnector` (requiere `ConnectorProfileType`) y `CreateElectricalConnector`. https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/cd7d7579-1058-e8ca-d55a-c3a914843667.htm
- Revit API, Family Creation (ejemplo de conectores de tubería sobre caras planas). https://help.autodesk.com/cloudhelp/2016/ENU/Revit-API/files/GUID-81E296BE-A292-4979-B57E-730683178E6C.htm
- Revit API, External Events (ventanas no modales). https://help.autodesk.com/cloudhelp/2018/ENU/Revit-API/Revit_API_Developers_Guide/Advanced_Topics/External_Events.html
- Gemini API, structured output con Pydantic. https://ai.google.dev/gemini-api/docs/structured-output
- Instructor con Google GenAI. https://python.useinstructor.com/integrations/genai/
- The Building Coder, CreatePipeConnector y planos de referencia. https://jeremytammik.github.io/tbc/a/1831_createpipeconnector.html
- pyRevit v7.2.0, notas de la versión. https://github.com/pyrevitlabs/pyRevit/releases
