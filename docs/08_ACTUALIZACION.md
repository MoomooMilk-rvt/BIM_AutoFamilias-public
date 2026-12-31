# Cómo actualizar AutoFamilias en Revit

**Guía para Windows · Versión de referencia 2.0.0-alpha.7**

Pulsa **Analizar ficha** para leer un PDF en el equipo. **Usar IA** abre el flujo opcional con proveedor. [Prueba con bombas](13_BOMBAS_Y_LECTURA_LOCAL.md).

La alfa 5 añade [Oferta, color por pieza y controles de privacidad](12_SEGURIDAD_Y_OFERTA.md). Tras actualizar, abre una ficha de prueba y revisa Oferta en dos tipos distintos. Los archivos JSON anteriores no contienen las nuevas citas. Para obtenerlas se requiere otra extracción. Conserva el respaldo de los RFA anteriores y guarda la primera prueba con otro nombre.

Cuando el equipo sube una revisión a GitHub, tu instalación de pyRevit sigue usando los archivos de tu computadora. Para actualizarla, descarga la revisión, ejecuta el preparador y comprueba el botón en Revit.

| Si instalaste el complemento de esta forma | Sigue estos pasos |
|---|---|
| Clonaste el repositorio con Git | [A. Actualizar el clon](#a-actualizar-el-clon) y después los pasos 2 a 4 |
| Descargaste un ZIP o recibiste una carpeta | [B. Usar una copia nueva](#b-usar-una-copia-nueva) y después los pasos 2 a 4 |

## 1. Preparar la actualización

1. Guarda tu trabajo y cierra Revit. Conserva las familias RFA, catálogos TXT y fichas originales en una carpeta de proyecto aparte.
2. Localiza la raíz de AutoFamilias. Es la carpeta que contiene `README.md` y la subcarpeta `BIM_AutoFamilias`. En la V2 también contiene `Preparar-AutoFamilias.ps1`. Abre PowerShell en esa raíz.
3. Conserva la copia anterior hasta verificar la nueva. Si usas `GEMINI_API_KEY` como variable de usuario, la actualización no exige volver a introducirla. Si usas `motor_py3/config.json`, protégelo como archivo privado. No lo adjuntes a incidencias ni lo subas a GitHub.

### A. Actualizar el clon

Comprueba primero la rama y el estado del repositorio.

```powershell
git status --short --branch
git rev-parse HEAD
```

Guarda el identificador anterior para poder recuperar esa versión. Si la primera línea indica `master` y no hay archivos modificados, nuevos ni commits locales pendientes, ejecuta lo siguiente.

```powershell
git pull --ff-only origin master
git rev-parse HEAD
git rev-parse origin/master
```

Los dos últimos identificadores deben coincidir. Si Git indica que ya estás al día, sigue con el paso 2. Si tienes trabajo local pendiente, otra rama, un historial antiguo o un error de avance rápido, conserva la carpeta y utiliza la opción B. Así puedes probar la revisión sin sobrescribir tu trabajo.

### B. Usar una copia nueva

1. Abre [AutoFamilias en GitHub](https://github.com/MoomooMilk-rvt/BIM_AutoFamilias-public/tree/master). Elige **Code → Download ZIP** en la rama `master`. También puedes usar el ZIP entregado por el autor.
2. Descomprime el paquete en una carpeta nueva. Evita mezclar versiones o trasladar `venv`, `.venv`, `prefs.json` o `salidas` desde la anterior.
3. Abre PowerShell en la carpeta que contiene `Preparar-AutoFamilias.ps1`. Si necesitas recuperar tu propia configuración privada, usa la variable de usuario o la clave de sesión. Un ZIP de otra persona puede contener credenciales ajenas.

## 2. Preparar el motor y ejecutar las pruebas

Verifica que tienes Python 3.13 de 64 bits y comprueba la versión descargada.

```powershell
py -3.13 -c "import sys, struct; print(sys.version, struct.calcsize('P') * 8)"
Get-Content -Raw .\BIM_AutoFamilias\VERSION.json | ConvertFrom-Json | Select-Object version, familySpec
.\Preparar-AutoFamilias.ps1
```

El preparador crea o reutiliza `.venv` en la raíz, instala dependencias, ejecuta `pip check`, comprueba el motor y corre las pruebas. Puede descargar paquetes de Python. Estas comprobaciones no envían fichas a la IA.

En la alfa 2.0.0-alpha.7 se verificaron **10 recetas y 245 pruebas aprobadas**. El conteo puede cambiar en versiones posteriores. Comprueba que no haya errores y que el preparador muestre la ruta para pyRevit al terminar. Si falla, corrige la causa antes de sustituir la instalación anterior.

### Si la vista previa falla o aparece ModuleNotFoundError

1. Cierra Revit. Desde la raíz de la copia que usa pyRevit, ejecuta `.\Preparar-AutoFamilias.ps1`. El preparador comprueba Python 3.13 de 64 bits e instala las dependencias. Si el entorno se trasladó de otra computadora o falla la comprobación, usa una carpeta nueva según la opción B. Conserva la anterior.
2. Comprueba la ruta de la extensión según el paso 3. Si ves una sola acción de análisis o sigues viendo el campo URL con Gemini, verifica que Revit esté cargando la copia actualizada.
3. Abre la [ficha PK 60](13_BOMBAS_Y_LECTURA_LOCAL.md) en Revit. Indica `2`, pulsa **Ver** y comprueba que aparezca **2 / 2**. Pulsa **Analizar ficha**. Deben aparecer dos tipos sin pedir clave. Prueba la página 9 y vuelve a la 2 para comprobar el reintento.

## 3. Activar la versión en pyRevit

Si usas la CLI de pyRevit, comprueba `pyrevit attached` y `pyrevit extensions paths`. La versión de Revit que vas a abrir debe aparecer vinculada. Si la carpeta interior ya figura en la lista, basta con recargar pyRevit. Si es una instalación nueva, puedes ejecutar `pyrevit extensions paths add (Resolve-Path .\BIM_AutoFamilias).Path` y verificar con `pyrevit extensions`. También puedes usar el menú de configuración.


1. Si configuraste `BIM_AUTOFAMILIAS_HOME`, comprueba que apunta a la carpeta **interior** de la versión elegida. Si se cambió esta variable, reinicia Revit para que tome el cambio.
2. Abre Revit y entra en **pyRevit → Settings → Custom Extension Directories**. Si actualizaste en la misma ruta, conserva el registro actual. Si cambiaste de carpeta, sustituye sólo la entrada de AutoFamilias por la ruta que mostró el preparador. Evita registrar ambas versiones.
3. Pulsa **pyRevit → Reload**. Abre **Herramientas → Familias → GeneradorFamilias**.

```text
Raíz de la descarga
├── Preparar-AutoFamilias.ps1
├── .venv
└── BIM_AutoFamilias          ← Registra esta carpeta en pyRevit
    ├── VERSION.json
    ├── mi_extension.extension
    └── motor_py3
```

## 4. Confirmar la actualización sin gastar consultas de IA

En la cabecera aparecen **Abrir ficha** y **Abrir JSON**. Despliega **Ajustes de IA opcional, plantilla y archivos**. El selector debe contener ocho perfiles. Usa **Comprobar sin enviar** para revisar los campos locales. [Consulta la guía de proveedores y capturas del editor](11_INTERFAZ_Y_PROVEEDORES.md).

Abre un proyecto vacío. En **Abrir JSON** selecciona estos ejemplos de `BIM_AutoFamilias\motor_py3\tests\revit_manual`. El botón **Usar IA** consulta a un proveedor y puede generar cargos. Para esta comprobación basta cargar los JSON.

| Ejemplo | Qué comprobar |
|---|---|
| `05_tablero_pared.json` | Aparecen 9 piezas. |
| `05_tablero_piso.json` | Aparecen 10 piezas en lugar de las 9 anteriores. |
| `04_electrico_sin_sistema.json` | La pestaña de conectores queda vacía. |
| `06_dos_tipos_sinteticos.json` | Cambia W del modelo B a 320 mm y aplica. El modelo A conserva 241 mm. |
| `07_INGUSA_TCA_horizontal.json` | Se muestran nueve tipos. FT-014 corresponde a 5.000 L. |

Revisa la [prueba de cambio de tipo en Revit](09_EJECUCION_V2.md). Guarda en una carpeta nueva para evitar sobrescribir el catálogo TXT o el informe QA de una prueba anterior. Las familias ya guardadas no se modifican al actualizar el complemento.

## 5. Repetir la validación automática en Revit

Guarda tu trabajo y cierra Revit. Comprueba que tienes las plantillas métricas y que el año elegido aparece en `pyrevit attached`. Con pyRevit CLI y el motor IronPython 2.7 disponibles, abre PowerShell en la raíz del paquete y ejecuta el ensayo del año instalado.

```powershell
pyrevit attached
.\.venv\Scripts\python.exe .\qa\ejecutar.py 2024
```

Para Revit 2025 sustituye `2024` por `2025` si aparece vinculado. Si usas otro clon de pyRevit, indica su carpeta `pyrevitlib` en la variable de sesión `AF_QA_PYREVIT`. El ensayo abre Revit con ejemplos locales. La primera línea de salida muestra la carpeta nueva `BIM_AutoFamilias/salidas/QA_…`.

Comprueba que `resumen.json` indica 16 familias, 37 tipos, 691 sólidos y 32 puertos. Si no aparece, consulta `estado.txt` en la subcarpeta de la ejecución y el diario de Revit. Revisa el primer caso fallido antes de usar las familias. [Ver capturas, criterios y límites](10_VALIDACION_REVIT.md).

**Si Gemini devuelve HTTP 401**, revisa la credencial en tu configuración privada o en `GEMINI_API_KEY` y reinicia Revit. Mantén la clave fuera de Git, capturas y mensajes de soporte. El ensayo con JSON funciona sin credenciales.

## Si necesitas volver a la versión anterior

Cierra Revit. Si conservaste la instalación anterior, vuelve a registrar su carpeta interior y restablece `BIM_AUTOFAMILIAS_HOME` si la usabas. Si actualizaste el clon en la misma ruta, puedes descargar una copia independiente desde GitHub abriendo el commit anterior y eligiendo **Browse files → Code → Download ZIP**. Sigue las instrucciones de esa versión y registra únicamente la copia elegida. Después reinicia Revit.

Al reportar un problema anota la versión de Revit y pyRevit, el SHA de Git o el nombre del ZIP, el paso que falló y el mensaje de error sin credenciales.
