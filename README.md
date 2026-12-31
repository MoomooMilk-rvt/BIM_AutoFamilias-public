# BIM_AutoFamilias

Extensión de pyRevit que lee una ficha técnica (PDF o imagen) en el equipo o con un proveedor de visión opcional y genera una familia de Revit (`.rfa`) con geometría, materiales, parámetros, catálogo de tipos y conectores MEP.

Admite bombas periféricas PK, autocebantes JSW, bombas *split-case* eléctrica y diésel, bomba vertical multietapa, equipo dúplex vertical, tanque estacionario de gas LP, cortina de aire, válvula de expansión termostática y tablero de control de pared o piso.

**[Actualizar una instalación existente desde Git o ZIP](docs/08_ACTUALIZACION.md)**

**2.0.0-alpha.7.** [Lectura local y pruebas con bombas Pedrollo](docs/13_BOMBAS_Y_LECTURA_LOCAL.md) · [Oferta y color de la ficha por tipo](docs/12_SEGURIDAD_Y_OFERTA.md) · [Interfaz, rendimiento y ocho perfiles de visión](docs/11_INTERFAZ_Y_PROVEEDORES.md) · [Pruebas de reapertura en Revit](docs/10_VALIDACION_REVIT.md)

## 1. Descargar desde GitHub

Abre [MoomooMilk-rvt/BIM_AutoFamilias-public](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public) y elige la rama `master`. Para subir una rama al repositorio necesitas permiso de escritura.

- **Para probar una copia**, elige **Code → Download ZIP**, descomprime el archivo y abre la carpeta que contiene este README. El ZIP no incluye historial. Para actualizar, descarga otra copia.
- **Para colaborar**, instala [Git para Windows](https://git-scm.com/download/win). Abre PowerShell donde quieras guardar el proyecto y ejecuta lo siguiente una sola vez. El clon incluye el historial y permite sincronizar cambios.

```powershell
git clone https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public.git
Set-Location .\BIM_AutoFamilias-public
```

**Ubica las dos carpetas.** La raíz contiene `README.md`, `docs` y otra carpeta llamada `BIM_AutoFamilias`. Esa carpeta interior contiene `motor_py3` y `mi_extension.extension`. Cada bloque de PowerShell que sigue empieza en la **raíz**. Si usaste el ZIP, abre PowerShell allí.

**Si ya tenías un clon anterior a la limpieza del historial**, consérvalo como respaldo y clona el proyecto en una carpeta nueva. Revisa y copia únicamente tus cambios pendientes. Evita mezclar el historial antiguo con `master` para mantener fuera de Git las preferencias personales y los archivos generados.

## 2. Instalar el complemento

Para la alfa 7 necesitas Windows, Python 3.13 de 64 bits, Revit y pyRevit. El instalador prepara el entorno local, comprueba las dependencias y ejecuta las pruebas sin consultar a un proveedor de IA. La primera instalación descarga paquetes de Python. Abre PowerShell en la raíz del paquete.

```powershell
.\Preparar-AutoFamilias.ps1
```

1. Para trabajar sin clave, abre el PDF y pulsa **Analizar ficha**. Solo si deseas usar IA, en **Ajustes de IA opcional, plantilla y archivos** elige Gemini, OpenAI, Claude, Mistral, Groq, OpenRouter, Ollama local o Personalizado. Consulta los [requisitos por perfil](docs/11_INTERFAZ_Y_PROVEEDORES.md). **Comprobar sin enviar** valida los campos sin consultas. **Usar IA** requiere confirmar el envío y puede tener costo.
2. En pyRevit, abre **Settings → Custom Extension Directories** y agrega la **carpeta interior** que contiene `mi_extension.extension`. Si el motor está en otra ubicación, define `BIM_AUTOFAMILIAS_HOME` con la ruta de la carpeta que contiene `motor_py3`.
3. Reinicia Revit si cambiaste variables de entorno. Pulsa **pyRevit → Reload** y abre **Herramientas → Familias → GeneradorFamilias**.

## 3. Probar los cambios

**Pruebas automáticas.** El instalador ya las ejecuta en `.venv` sin abrir Revit ni consultar a la IA. Para repetirlas por separado, ejecuta estos comandos desde la raíz.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\BIM_AutoFamilias\motor_py3\requirements.txt -r .\BIM_AutoFamilias\motor_py3\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q .\BIM_AutoFamilias\motor_py3\tests
```

**Pruebas de la séptima alfa.** Revit 2024 abrió y analizó cinco PDF con 27 tipos en total. Se comprobaron los ocho perfiles sin enviar fichas a proveedores. [Cómo reparar la instalación y comprobar la página seleccionada](docs/08_ACTUALIZACION.md).

**Pruebas de la sexta alfa.** Pasaron 238 pruebas del motor y la interfaz y 5 de privacidad. En Revit 2024 se reabrieron tres familias de bombas con 16 tipos en total.

**Pruebas de la quinta alfa.** Pasaron 227 pruebas del motor y la interfaz y 5 de privacidad. En Revit 2024 y 2025 se generó y reabrió una familia sintética con tres tipos por versión. Se comprobaron los atributos de cada tipo, los colores de los materiales y las medidas de nueve sólidos por tipo.

**Pruebas de la cuarta alfa.** Pasaron 213 pruebas automáticas. Se generaron y reabrieron 16 familias en cada una de las dos versiones verificadas. Sigue la [guía de actualización](docs/08_ACTUALIZACION.md) para repetir el ensayo. Pendientes Revit 2023, 2026 y 2027 y la validación en proyecto.

## 4. Colaborar sin perder el historial

El **Issue** conserva el motivo del cambio. La **rama** permite probarlo mientras otros siguen usando `master`. Cada **commit** registra qué cambió y quién lo hizo. El **Pull Request** reúne el cambio, las pruebas y la decisión del autor. Así, quien retome el proyecto puede entender por qué se corrigió una familia y repetir la prueba.

1. **Abre un [Issue](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/issues)** para describir el problema o la mejora. Anota cómo reproducirlo, qué esperabas y qué ocurrió. Si afecta a tres o más archivos, al contrato de datos, a la geometría o a la interfaz, acuerda el plan con el autor antes de editar.
2. **Crea una rama** en tu clon para trabajar por separado. Comprueba con `git status` que no haya cambios pendientes. Sustituye `23` en todos los ejemplos por el número de tu Issue.

   ```powershell
   git switch master
   git pull --ff-only origin master
   git switch -c docs/23-instalacion
   ```

3. **Edita y revisa.** Por ejemplo, aclara en el README qué carpeta registrar en pyRevit. Si cambias código, ejecuta las pruebas. Selecciona cada archivo con `git add` y revisa `git diff --cached` antes de guardar la versión local con `git commit`.

   ```powershell
   git status
   git diff -- README.md
   git add -- README.md
   git diff --cached
   git commit -m "Aclara qué carpeta registrar en pyRevit (#23)"
   ```

4. **Sube tu rama** a GitHub.

   ```powershell
   git push -u origin docs/23-instalacion
   ```

5. **Abre un Pull Request** con **Compare & pull request**. Elige `master` como destino (*base*) y tu rama como origen (*compare*). Incluye `Closes #23`, un resumen, las pruebas realizadas y lo que siga pendiente en Revit. Pide revisión al autor. Si solicita ajustes, haz otro commit en la misma rama y ejecuta `git push`. El Pull Request se actualiza.
6. **Sincroniza tu copia** cuando el autor integre el Pull Request y tengas la carpeta de trabajo limpia.

   ```powershell
   git switch master
   git pull --ff-only origin master
   ```

Si solo tienes permiso de lectura, puedes aportar los resultados de P0 a P6 en el Issue. Para proponer código, solicita acceso de escritura o, si el repositorio lo permite, crea un **fork** en GitHub, clona tu copia y abre el Pull Request hacia `MoomooMilk-rvt/BIM_AutoFamilias-public` en `master`. En ese caso, usa **Sync fork** antes de actualizar tu copia local.

Mantén fuera de Git las claves, `config.json`, `prefs.json`, los entornos y `salidas/`. Revisa también las capturas y los mensajes de error antes de compartirlos.

## 5. Consultar la trayectoria del proyecto

En GitHub, **Commits** muestra la trayectoria del proyecto y **History** los cambios de un archivo. En PowerShell, consulta los últimos cambios, el historial del extractor, el resumen de un commit y el identificador de tu versión.

```powershell
git log --oneline -10
git log --oneline -- BIM_AutoFamilias/motor_py3/extraer_ficha.py
git show --stat 39ca356c
git rev-parse --short HEAD
```

| Hito | Qué quedó registrado |
| --- | --- |
| `7c4e4a59` | Primera versión del historial actual, con la plantilla `config.example.json`. |
| `cf3a57b3` y `39ca356c` | Reglas de Git para excluir la configuración local, preferencias, salidas y respaldos. |
| [Fase 1](docs/07_TRAZABILIDAD.md) | Corrección del catálogo, avisos de cotas supuestas, rutas portables, 74 pruebas y tres ejemplos públicos para Revit. |

**Ejemplo del catálogo de tanques.** La alfa 5 incluye [cinco tipos ficticios](docs/06_PRUEBA_FASE1_REVIT.md) para comprobar las medidas de cada fila. Al probar el tipo de 4,000 L, anota en el Issue el identificador de `HEAD`, la versión de Revit y el resultado de P1. Si el error reaparece, el autor podrá comparar la última versión correcta con la que falló.

## Mapa del proyecto

| Ruta | Contenido |
| --- | --- |
| `BIM_AutoFamilias/mi_extension.extension/` | Botón de pyRevit (`script.py` y `ui.xaml`), IronPython 2.7 y lógica independiente de Revit en `lib/`. |
| `BIM_AutoFamilias/motor_py3/` | Motor CPython 3. `extraer_ficha.py` produce el JSON, `generar_cad.py` exporta STEP/STL con CadQuery, `render_preview.py` genera la vista previa y `config_app.py` resuelve las rutas. |
| `BIM_AutoFamilias/motor_py3/tests/` | Pruebas, resultados de referencia de los siete constructores y ejemplos para Revit. |
| `BIM_AutoFamilias/salidas/` | Resultados locales, incluido `ultimo_modelo.json`. |

Consulta la [guía inicial](docs/00_LEEME.md), la [auditoría](docs/01_INFORME_AUDITORIA.md), el [plan por fases](docs/02_PLAN_MEJORA.md) y las [reglas para agentes](AGENTS.md). También hay un [prompt maestro](docs/03_PROMPT_MAESTRO.md), [prompts por fase](docs/04_PROMPTS_POR_FASE.md) y [repositorios de referencia](docs/05_REPOSITORIOS_REFERENCIA.md).

**Distribución.** PDFium sustituyó a PyMuPDF. Consulta el [inventario y las comprobaciones pendientes](docs/10_VALIDACION_REVIT.md#dependencias).
