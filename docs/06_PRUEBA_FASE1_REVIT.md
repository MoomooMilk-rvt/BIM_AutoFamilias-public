# Prueba de la Fase 1 en Revit

> **Actualización V2.** Este documento conserva el corte de la Fase 1. Para continuar rigen el [plan actualizado](02_PLAN_MEJORA.md) y la [auditoría y pruebas de la V2](07_AUDITORIA_V2.md). D1 a D7 quedaron resueltas. Las pruebas eléctricas anteriores ahora deben comprobar que se omiten esos conectores.

> Parte del paquete de mejora de BIM_AutoFamilias. Si llegaste aquí directo, empieza por [00_LEEME.md](00_LEEME.md).

Para: el autor del plugin · Tiempo estimado: 30 minutos · Requisito: Revit con pyRevit (las preferencias indican Revit 2023)

La Fase 1 ya pasó 74 pruebas automáticas, pero esas pruebas no abren Revit. Esta guía verifica lo que sólo se puede comprobar dentro de Revit. Al terminar, llena la plantilla del final y envíala: con ese resultado se planea la Fase 2.

## 1. Preparación

1. **Respaldo.** Copia tu carpeta actual (por ejemplo, `C:\BIM_AutoFamilias`) a `C:\BIM_AutoFamilias_respaldo`.
2. **Copia la versión nueva** sobre tu carpeta:
   - `mi_extension.extension\` completa, **incluida la carpeta nueva `lib\`**. Sin `lib\` el botón no abre. Conserva tu `prefs.json`.
   - En `motor_py3\`: `extraer_ficha.py`, `generar_cad.py`, `render_preview.py`, `config_app.py` (nuevo), `requirements.txt` y la carpeta `tests\`.
   - **No reemplaces** `motor_py3\venv\` ni `motor_py3\config.json`.
3. En Revit: pestaña pyRevit → **Reload**.

Los cuatro JSON de prueba ya están incluidos en `BIM_AutoFamilias/motor_py3/tests/revit_manual/` desde la raíz del repositorio. Ábrelos directamente. El catálogo de tanques es ficticio y se puede regenerar con `generar_fixtures.py` sin una ficha previa.

| Archivo | Para qué |
|---|---|
| `01_tanque_catalogo_corregido.json` | Tanque de prueba con 5 tipos, de 150 a 4 000 L |
| `02_valvula_pipe_accessories.json` | Válvula (categoría Pipe Accessories) con 6 cotas supuestas |
| `03_conectores_mep.json` | Caja con 4 conectores: tubería, eléctrico, ducto redondo y ducto rectangular |
| `04_electrico_sin_sistema.json` | Caja con un conector eléctrico sin sistema indicado |

Para cargar un JSON: campo "Archivo JSON" → **Examinar…** → elegir el archivo (se carga solo; **Cargar JSON** lo recarga).

## 2. Pruebas

### P0. Arranque

1. Abre un proyecto y pulsa el botón **GeneradorFamilias**.
2. Elige una ficha PDF con **Elegir PDF / IMG**.

Esperado: la ventana abre sin error y se ve la vista previa de la hoja. El botón "Analizar Ficha" ahora es verde oscuro.

### P1. Catálogo de tipos corregido

1. Carga `01_tanque_catalogo_corregido.json`. Plantilla: `Metric Mechanical Equipment.rft`.
2. **Generar Familia** → guarda como `Prueba_Tanque.rfa`.
3. Con esta plantilla se esperan **0 alertas** de validación.
4. En "Generación por lote" responde **No**.
5. Abre `Prueba_Tanque.txt` (junto al `.rfa`) con el Bloc de notas.

Esperado:

| Tipo | Capacidad_Litros | Diametro_A_mm | Longitud_B_mm | Tara_kg |
|---|---:|---:|---:|---:|
| 400_L | 400 | 700 | 1300 | 110 |
| 4_000_L | 4000 | 1300 | 3400 | 820 |

Antes de la corrección, todas las filas decían 120 y 508. Si cargaste la familia al proyecto, Revit debe ofrecerte elegir los tipos del catálogo.

### P2. Lote

1. Repite P1, pero en "Generación por lote" responde **Sí**.

Esperado:

- Mensaje "Resultado del lote" con **Creados: 5. Fallidos: 0.**
- Carpeta `Lote_Prueba_Tanque` con 5 archivos `.rfa`.
- Al abrir `Prueba_Tanque_400_L.rfa` y `Prueba_Tanque_4_000_L.rfa`, los tamaños son distintos y las piezas tienen material (`BIM_Acero…`, `BIM_Acero_Estructural…`). Antes, el lote salía sin materiales.
- La ventana sigue abierta y el botón **Generar** vuelve a estar activo.

### P3. Error y cancelación

1. **Generar** → en el cuadro "Guardar como" pulsa **Cancelar**.
   Esperado: el estado dice "Guardado cancelado por el usuario" y **Generar** sigue activo.
2. En la tabla de piezas, cambia la columna "Medidas" de una fila a `abc` y pulsa **Generar** (guarda con cualquier nombre).
   Esperado: aparece "Error al generar la familia…", **Generar** vuelve a estar activo y no queda ningún documento de familia abierto de más (revisa la lista de ventanas de Revit).
3. Pulsa **Esc** con la ventana activa.
   Esperado: la ventana se cierra (Esc equivale a Cancelar).

### P4. Alerta de categoría y cotas supuestas

1. Carga `02_valvula_pipe_accessories.json` con la plantilla `Metric Mechanical Equipment.rft` → **Generar** → guarda.

Esperado: el resumen previo muestra 3 alertas:

- La categoría 'Pipe Accessories' no coincide con la plantilla 'Metric Mechanical Equipment.rft'.
- El JSON indica 'Metric Pipe Accessories.rft'. Se eligió 'Metric Mechanical Equipment.rft'.
- Cotas por defecto: altura_diafragma, altura_bulbo, diametro_bulbo, distancia_bulbo, altura_ecualizador, distancia_ecualizador.

2. Responde **No**. Esperado: no se genera nada y **Generar** sigue activo.
3. Opcional: elige la plantilla `Metric Pipe Accessories.rft` y repite. Esperado: sólo queda la alerta de cotas por defecto.

### P5. Conectores MEP (tubería, eléctrico y ducto)

1. Carga `03_conectores_mep.json` (plantilla de equipo mecánico) y marca **Abrir .rfa al terminar**.
2. **Generar** → guarda como `Prueba_Conectores.rfa`.

Esperado: el mensaje final dice **Conectores MEP creados: 4**. En la familia abierta, selecciona cada conector y revisa sus propiedades:

| Conector | Cara | Esperado |
|---|---|---|
| agua | +Y (lateral) | Tubería, Domestic Cold Water, Ø 50 mm |
| fuerza | Superior | Eléctrico, Power - Balanced, 220 V, 1500 VA |
| inyeccion | +X | Ducto redondo, Supply Air, Ø 200 mm |
| retorno | −X | Ducto rectangular, Return Air, 300 × 200 mm |

Antes de la Fase 1, sólo se creaba el de tubería.

### P6. Conector eléctrico sin sistema

1. Carga `04_electrico_sin_sistema.json` y genera.

Esperado: una de dos cosas. Anota cuál ocurrió y el texto exacto del mensaje:

- (a) Se crea 1 conector eléctrico. Anota qué "System Type" muestra.
- (b) Error al crear el conector. Revit podría no aceptar el tipo `PowerCircuit` en conectores de familia; la documentación de la API no lo aclara. Si pasa esto, se corrige en la Fase 3 con un valor por defecto válido.

## 3. Plantilla de resultados (copiar, llenar y enviar)

```markdown
Versión de Revit: ____   Versión de pyRevit: ____   Fecha: ____
Commit probado o nombre del ZIP: ____   Issue relacionado (si existe): ____

| Prueba | OK / Falla | Notas (mensaje exacto si falló) |
|---|---|---|
| P0 Arranque | | |
| P1 Catálogo (400_L y 4_000_L, 0 alertas) | | |
| P2 Lote (5 creados, materiales, botón activo) | | |
| P3.1 Cancelar guardado | | |
| P3.2 Error con "abc" | | |
| P3.3 Esc cierra | | |
| P4 Alertas de categoría y cotas | | |
| P5 Conectores (4) | | agua: __ fuerza: __ inyeccion: __ retorno: __ |
| P6 Eléctrico sin sistema | (a) / (b) | |

Capturas: (adjuntar las de P4, P5 y cualquier error)
```

## 4. Si algo sale mal

- **El botón no abre o dice `No module named autofamilias_logica`:** falta la carpeta `mi_extension.extension\lib\`. Cópiala y recarga pyRevit.
- **"No se encontró Python 3…":** el plugin busca `motor_py3\venv\Scripts\python.exe` dentro de la carpeta del plugin. Si instalaste en otra ruta, define la variable de entorno `BIM_AUTOFAMILIAS_HOME`.
- **Volver atrás:** cierra Revit, conserva la versión de prueba en otra carpeta y restaura tu respaldo en la ubicación original.
