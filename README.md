# BIM_AutoFamilias

Extensión de pyRevit que lee una ficha técnica (PDF o imagen) con Gemini y genera una familia de Revit (`.rfa`) con geometría, materiales, parámetros, catálogo de tipos y conectores MEP.

Admite bombas *split-case* eléctrica y diésel, bomba vertical multietapa, equipo dúplex vertical, tanque estacionario de gas LP, cortina de aire y válvula de expansión termostática.

**Para el creador del complemento** · [Trazabilidad de la Fase 1](docs/07_TRAZABILIDAD.md) reúne el historial, los 31 hallazgos de la auditoría, sus pruebas y las decisiones pendientes. Incluye un [ensayo de catálogo y lote con dos tipos](docs/07_TRAZABILIDAD.md#prueba-publica) y el [inventario verificable de la entrega](docs/07_TRAZABILIDAD.md#inventario).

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

Necesitas Windows, Python 3.11, Revit y pyRevit. Estos comandos crean el entorno del motor en la carpeta interior y te devuelven a la raíz.

```powershell
Set-Location .\BIM_AutoFamilias
py -3.11 -m venv .\motor_py3\venv
.\motor_py3\venv\Scripts\python.exe -m pip install -r .\motor_py3\requirements.txt
Set-Location ..
```

1. Para analizar fichas, configura `GEMINI_API_KEY` en las variables de entorno de usuario de Windows. También puedes copiar `motor_py3\config.example.json` como `config.json` en la misma carpeta y completar la copia local. **Analizar una ficha con Gemini puede generar cargos.**
2. En pyRevit, abre **Settings → Custom Extension Directories** y agrega la **carpeta interior** que contiene `mi_extension.extension`. Si el motor está en otra ubicación, define `BIM_AUTOFAMILIAS_HOME` con la ruta de la carpeta que contiene `motor_py3`.
3. Reinicia Revit si cambiaste variables de entorno. Pulsa **pyRevit → Reload** y abre **Herramientas → Familias → GeneradorFamilias**.

## 3. Probar los cambios

**Pruebas automáticas.** Se ejecutan en un entorno independiente (`.venv`), sin Revit ni llamadas a Gemini. La Fase 1 se verificó con Python 3.13.5. Esta prueba es independiente del entorno del motor en Python 3.11.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\BIM_AutoFamilias\motor_py3\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q .\BIM_AutoFamilias\motor_py3\tests
```

**Pruebas en Revit pendientes.** El [plan de mejora](docs/02_PLAN_MEJORA.md) registra 74 de 74 pruebas automáticas aprobadas en la Fase 1. El autor aún debe verificar el complemento en Revit con la [guía P0 a P6](docs/06_PRUEBA_FASE1_REVIT.md), que incluye ejemplos y una tabla de resultados.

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
| Fase 1 | Corrección del catálogo, avisos de cotas supuestas, rutas portables, 74 pruebas y tres ejemplos públicos para Revit. |

**Ejemplo del catálogo de tanques.** Las pruebas P1 y P2 completas requieren el catálogo original del autor. El [ensayo público](docs/07_TRAZABILIDAD.md#prueba-publica) permite comprobar dos tipos sin esa ficha. Antes, los 17 tipos repetían los datos de 120 L. La Fase 1 corrigió la lectura de cada fila. Al probar el tipo de 5,000 L, anota en el Issue el identificador de `HEAD`, la versión de Revit y el resultado de P1. Si el error reaparece, el autor podrá comparar la última versión correcta con la que falló.

## Mapa del proyecto

| Ruta | Contenido |
| --- | --- |
| `BIM_AutoFamilias/mi_extension.extension/` | Botón de pyRevit (`script.py` y `ui.xaml`), IronPython 2.7 y lógica independiente de Revit en `lib/`. |
| `BIM_AutoFamilias/motor_py3/` | Motor CPython 3. `extraer_ficha.py` produce el JSON, `generar_cad.py` exporta STEP/STL con CadQuery, `render_preview.py` genera la vista previa y `config_app.py` resuelve las rutas. |
| `BIM_AutoFamilias/motor_py3/tests/` | Pruebas, resultados de referencia de los siete constructores y ejemplos para Revit. |
| `BIM_AutoFamilias/salidas/` | Resultados locales, incluido `ultimo_modelo.json`. |

Consulta la [guía inicial](docs/00_LEEME.md), la [auditoría](docs/01_INFORME_AUDITORIA.md), el [plan por fases](docs/02_PLAN_MEJORA.md) y las [reglas para agentes](AGENTS.md). También hay un [prompt maestro](docs/03_PROMPT_MAESTRO.md), [prompts por fase](docs/04_PROMPTS_POR_FASE.md) y [repositorios de referencia](docs/05_REPOSITORIOS_REFERENCIA.md).

**Licencias de dependencias.** Antes de distribuir o vender el complemento, revisa el hallazgo H-41 de la [auditoría](docs/01_INFORME_AUDITORIA.md) sobre PyMuPDF (AGPL-3.0) y pyRevit (GPL-3.0).
