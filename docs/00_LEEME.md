# BIM_AutoFamilias: paquete de mejora

![Propuesta de icono para AutoFamilias](identidad/autofamilias-96.png)

## AutoFamilias 2.0.0-alpha.7

[Reparar el visor de PDF](08_ACTUALIZACION.md) · [Modelo sugerido y clave de API por proveedor](11_INTERFAZ_Y_PROVEEDORES.md)

## AutoFamilias 2.0.0-alpha.6

[Leer fichas sin clave y comprobar bombas en Revit](13_BOMBAS_Y_LECTURA_LOCAL.md)

## AutoFamilias 2.0.0-alpha.5

**[Revisar la oferta y los colores de cada modelo](12_SEGURIDAD_Y_OFERTA.md)**

La pestaña Oferta muestra la fuente y la cita por pieza. Un código de color documentado puede controlar el material de cada tipo.

## AutoFamilias 2.0.0-alpha.4

**[Nuevo editor y configuración de los ocho perfiles de IA](11_INTERFAZ_Y_PROVEEDORES.md)**

Abre un JSON para probar el editor sin conexión. En Ajustes puedes comprobar el perfil de visión sin enviar una ficha. La guía incluye las capturas en Revit y las mediciones de tiempo.

**[Validación en Revit 2024 y 2025 con capturas de las familias](10_VALIDACION_REVIT.md)**

**[Resultados, visor 3D y prueba con tanques de hasta 5.000 L](09_EJECUCION_V2.md)**

**[Actualizar AutoFamilias desde Git o ZIP](08_ACTUALIZACION.md)**

El botón de pyRevit permite revisar cada tipo, consultar su fuente y exportar el tipo activo en IFC. Se generaron y reabrieron 16 familias por versión. Siguen pendientes Revit 2023, 2026 y 2027 y la aceptación en proyecto.

**[Abrir la auditoría de la V2 y la propuesta de logo](07_AUDITORIA_V2.md)** · [Decisiones y avance](02_PLAN_MEJORA.md) · [Icono vectorial](identidad/autofamilias.svg)

## Archivo de la fase 1

El resto de la portada documenta el estado previo a recibir la V2. Las decisiones y pruebas actuales se recogen arriba.

**Léeme primero.** Fecha: 29 de diciembre de 2026. Para el autor del plugin y para quien continúe el desarrollo.

Este paquete reúne la revisión completa del plugin, lo que ya se corrigió, cómo probarlo en Revit y el plan para las siguientes etapas. Se puede leer en 10 minutos empezando por esta página; los demás documentos entran en detalle.

---

## 1. En un minuto

El plugin lee una ficha técnica (PDF o imagen) con IA y crea la familia de Revit con su geometría, materiales, parámetros y conectores. Ya funciona para 7 equipos. La idea es buena y la parte más difícil, que la IA lea fichas reales y salga una familia, ya está resuelta.

Revisamos todo el código, buscamos proyectos parecidos en GitHub y encontramos 4 problemas de fondo:

1. **Datos equivocados sin aviso.** Caso real: con la ficha de tanques INGUSA, el catálogo de 17 tamaños decía que todos eran de 120 L y Ø508 mm. El tanque de 5,000 L quedaba documentado como uno de 120 L.
2. **Medidas supuestas sin aviso.** Cuando la IA no encontraba una cota, el plugin usaba la de un modelo de ejemplo (por ejemplo, un tanque CYTSA de 120 L) y no avisaba. Si la ficha no traía un dato, la familia salía con medidas de otro equipo.
3. **La forma no cambia con el tipo.** Los tamaños del catálogo cambian los números, pero no la geometría: el tanque de 5,000 L se dibuja igual que el de 120 L.
4. **Difícil de crecer y de instalar en otra computadora.** Agregar un equipo exige tocar 3 partes del código, las rutas estaban fijas a `C:\BIM_AutoFamilias` y no había pruebas automáticas.

**Ya corregido (Fase 1):**

- El problema 1.
- La parte visible del 2: ahora el plugin lista qué cotas supuso antes de generar.
- Rutas que funcionan en cualquier carpeta.
- 74 pruebas automáticas.
- Conectores eléctricos y de ducto, que antes se descartaban.
- El botón Generar, que se quedaba bloqueado después de un error.
- El contraste de colores de la ventana.

La geometría que genera cada equipo es idéntica a la de antes; se comprobó en 714 casos.

**Siguiente paso.** Prueba la versión en Revit (30 minutos) y responde las preguntas D1 a D5. Con tus resultados se planea la Fase 2.

---

## 2. Qué necesito de ti

### 2.1 Probar en Revit

Sigue la guía [06_PRUEBA_FASE1_REVIT.md](06_PRUEBA_FASE1_REVIT.md). Trae 7 pruebas cortas con el resultado esperado y una tabla para devolver los resultados. Las pruebas automáticas no pueden abrir Revit; por eso esta parte depende de ti.

### 2.2 Decisiones del autor

| # | Pregunta | Por qué importa | Recomendación |
|---|---|---|---|
| D1 | ¿El plugin es para uso interno o lo vas a vender o distribuir? | La librería que lee los PDF (PyMuPDF) tiene licencia AGPL. Para uso interno no hay problema; para vender hace falta una licencia comercial o cambiar de librería. | Definirlo antes de la Fase 2 |
| D2 | ¿Qué versiones de Revit quieres soportar? | Cambia qué funciones de Revit se pueden usar y cómo se prueba. | Revit 2023 a 2026 |
| D3 | ¿Familias paramétricas o un archivo `.rfa` por tamaño? | Una familia paramétrica cambia de forma con cada tipo del catálogo; un archivo por tamaño es más simple pero genera muchos archivos. | Paramétrica para tanque, cortina y válvula; un `.rfa` por tamaño para las bombas |
| D4 | ¿Seguir sólo con Gemini o poder usar otros modelos de IA? | Afecta costo, calidad de lectura y dependencia de un proveedor. | Dejarlo abierto a otros modelos, con Gemini por defecto |
| D5 | ¿Quieres conectar las familias con Electric Engine (cuadro de cargas eléctricas)? | Las bombas, la cortina de aire y el tablero del dúplex son cargas eléctricas. | Sí, como exportación opcional |
| D6 | Limpieza del repositorio | Se retiraron los respaldos, la caché, las salidas y las preferencias locales. | Resuelta en `master` |

D7 trata los tipos repetidos del catálogo y se resolverá en la Fase 2. Consulta el [resumen de decisiones](02_PLAN_MEJORA.md#decisiones-resumen).

### 2.3 Seguridad de la clave de Gemini

Usa la variable de entorno de Windows `GEMINI_API_KEY`. El repositorio excluye `config.json`. Si compartiste una copia con la clave, sustitúyela y revoca la anterior.

---

## 3. Cómo instalar la versión nueva

Para descargar, instalar desde cero o colaborar, consulta el [README de GitHub](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public#readme). Si ya tienes el plugin instalado y recibiste un ZIP, sigue la [guía de actualización](06_PRUEBA_FASE1_REVIT.md#1-preparación).

1. Respalda tu carpeta actual del plugin.
2. Copia `mi_extension.extension\` completa, **incluida la carpeta nueva `lib\`**. Sin ella, el botón no abre.
3. Copia los archivos nuevos de `motor_py3\`. No reemplaces tu `venv\` ni tu `config.json`.
4. En Revit: pestaña pyRevit, **Reload**.

Si cambias de equipo, crea el entorno de Python en la computadora de destino siguiendo el README.

---

## 4. Qué cambió, en simple

| Archivo | Qué cambió | Para qué |
|---|---|---|
| `script.py` (el botón en Revit) | Conectores eléctricos y de ducto; el lote asigna materiales y cierra bien los archivos si algo falla; el botón Generar ya no se queda bloqueado; alerta si la plantilla no corresponde a la categoría; muestra las cotas supuestas | Familias más completas y menos errores silenciosos |
| `lib/autofamilias_logica.py` (nuevo) | Las funciones que no usan Revit se movieron aquí | Poder probarlas automáticamente sin abrir Revit |
| `ui.xaml` (la ventana) | Colores con mejor contraste; la tecla Esc cierra la ventana | Lectura más cómoda y accesible |
| `extraer_ficha.py` (lectura con IA) | Catálogo corregido; registra qué cotas se supusieron y qué unidades se corrigieron; un equipo desconocido da error en lugar de dibujar una bomba | Datos confiables y trazables |
| `config_app.py` (nuevo) | Rutas relativas a la carpeta del plugin y clave por variable de entorno | Instalar en cualquier carpeta o computadora |
| `generar_cad.py`, `render_preview.py` | Rutas portables y una línea repetida eliminada | Limpieza |
| `requirements.txt` (nuevo) | Lista exacta de librerías y versiones | Recrear el entorno de Python en otra computadora |
| `tests/` (nuevo) | 74 pruebas automáticas y los JSON para la prueba en Revit | Saber al instante si un cambio rompe algo |

Nada de lo anterior cambia el texto que se le envía a Gemini ni la forma en que llama al modelo.

---

## 5. Qué sigue

| Fase | En una frase | Estado |
|---|---|---|
| F0 | Limpieza del repositorio, seguridad y tus decisiones | Esperando tus decisiones |
| F1 | Corregir errores y agregar pruebas automáticas | Hecha; falta tu prueba en Revit |
| F2 | Que cada dato diga de dónde salió (página de la ficha, web o supuesto) y que la IA responda con un formato fijo y validado | Se planea con tus resultados |
| F3 | Familias paramétricas que cambian de forma con cada tipo, conectores completos y datos eléctricos | Después de F2 |
| F4 | Ventana que no se congela mientras la IA lee, revisión de cada cota junto a la ficha y vista previa 3D | Después de F3 |
| F5 | Agregar equipos nuevos sin tocar el núcleo, exportar a IFC e instalación sencilla | Al final |

---

## 6. Mapa de documentos

| Documento | Para quién | Qué contiene |
|---|---|---|
| **00_LEEME.md** (este) | Todos | Resumen, qué se necesita de ti y cómo leer lo demás |
| [06_PRUEBA_FASE1_REVIT.md](06_PRUEBA_FASE1_REVIT.md) | Autor | Instalación de la versión nueva, 7 pruebas en Revit y plantilla de resultados |
| [01_INFORME_AUDITORIA.md](01_INFORME_AUDITORIA.md) | Autor y desarrolladores | Los 31 hallazgos con evidencia (archivo y línea), la arquitectura propuesta y un glosario español-inglés |
| [02_PLAN_MEJORA.md](02_PLAN_MEJORA.md) | Autor y desarrolladores | Las 6 fases con entregables, riesgos, criterios de aceptación y decisiones |
| [03_PROMPT_MAESTRO.md](03_PROMPT_MAESTRO.md) | Quien siga con agentes de IA | El prompt para avanzar cada fase con Claude Code y una plantilla reutilizable para otros proyectos |
| [04_PROMPTS_POR_FASE.md](04_PROMPTS_POR_FASE.md) | Quien siga con agentes de IA | Los encargos listos para Codex en cada fase y el prompt para revisar lo que entregue |
| [05_REPOSITORIOS_REFERENCIA.md](05_REPOSITORIOS_REFERENCIA.md) | Desarrolladores | 31 proyectos de GitHub revisados, con licencia, actividad y para qué sirve cada uno |

En la raíz del repositorio también están el `README.md` (instalación y pruebas) y el `AGENTS.md` (reglas que siguen los agentes de IA en este proyecto).

---

## 7. Cómo se hizo

- **Revisión, investigación y plan:** Claude Code (Anthropic).
- **Implementación de la Fase 1:** Codex con el modelo `gpt-6.3-astra` (OpenAI), siguiendo un encargo cerrado: qué cambiar, qué no tocar y cómo demostrar que funciona.
- **Revisión del trabajo de Codex:** Claude Code volvió a correr las pruebas, leyó cada cambio y corrigió un detalle.
- **Cuidados:**
  - Se hizo un respaldo completo antes de tocar nada.
  - Se guardó la salida de cada equipo antes del cambio ("golden") y se comparó después: idéntica en los 14 casos, más 700 combinaciones de cotas al azar.
  - No se llamó a Gemini, así que no hubo costo en tu cuenta. No se leyó tu clave.
  - Al reportar una prueba, anota el identificador del commit que probaste (`git rev-parse --short HEAD`) o el nombre del ZIP recibido. Así se puede repetir la prueba con la misma versión.
- **Reglas de trabajo:** salen del proyecto Electric Engine y están adaptadas en `AGENTS.md`. La principal: nunca inventar un dato; si falta, se marca y se pregunta.

---

## 8. Preguntas frecuentes

**¿Pierdo algo de lo que ya tenía?**
No. Las familias salen con la misma geometría; lo nuevo son avisos, correcciones y conectores. Además, haces un respaldo antes de copiar.

**¿Funciona en mi Revit 2023?**
Debería: el código se compiló con IronPython 2.7.12, el mismo motor que usa pyRevit. La prueba en Revit es justo para confirmarlo.

**¿Necesito Claude, Codex o Deska para usar el plugin?**
No. El plugin funciona igual que antes. Esas herramientas sólo hacen falta si quieres seguir mejorándolo con agentes de IA. Los documentos 03 y 04 explican cómo, con Deska o sin ella.

**¿Por qué ahora aparecen alertas que antes no salían?**
Porque antes el plugin suponía medidas en silencio. Una alerta de "cotas por defecto" significa que esa medida no salió de la ficha: revísala antes de generar.

**Abrí un JSON viejo y el catálogo todavía tiene valores raros.**
La corrección del catálogo actúa al leer la ficha de nuevo. Vuelve a analizar la ficha con el botón "Analizar Ficha" para regenerar el JSON.

**¿Cómo comparto una mejora o reporto un error?**
Abre un [Issue](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/issues) con la versión, los pasos y el resultado esperado y observado. Para una corrección, enlaza el Pull Request con el Issue. Omite claves, rutas personales y fichas confidenciales.

---

## 9. Palabras que aparecen en los documentos

| Término | Qué significa aquí |
|---|---|
| H-01, H-02… | Número de hallazgo del informe (01) |
| F0 a F5 | Fases del plan (02) |
| D1 a D7 | Decisiones que te corresponden |
| Golden | Copia guardada de lo que genera cada equipo; sirve para detectar si un cambio altera la geometría |
| Pruebas automáticas (pytest) | Programas que revisan el código en segundos sin abrir Revit |
| Cota supuesta | Medida que no salió de la ficha; ahora se avisa |
| `NeedsInput` | Dato indispensable que falta: se deja vacío y se pide, nunca se inventa |
| FamilySpec | Formato de datos propuesto para la Fase 2 entre la lectura con IA y Revit |
| Encargo | Instrucciones cerradas que recibe Codex: qué hacer, qué no tocar y cómo demostrarlo |
| Modo plan (plan mode) | Modo de Claude Code en el que sólo propone un plan y no cambia archivos |

Más términos de Revit (familia, tipo, catálogo, plano de referencia, conector MEP) en el [glosario del informe](01_INFORME_AUDITORIA.md#8-glosario-breve--short-glossary).
