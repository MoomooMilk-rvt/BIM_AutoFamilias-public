# AutoFamilias · Revisión del catálogo y modelos de visión

**2.0.0-alpha.7** · [Actualizar en Revit](08_ACTUALIZACION.md) · [Resultados de la tercera alfa](10_VALIDACION_REVIT.md) · [Índice](00_LEEME.md)

## Abrir el editor sin gastar consultas

En **Herramientas → Familias → GeneradorFamilias**, pulsa **Abrir JSON** y elige `06_dos_tipos_sinteticos.json` en `BIM_AutoFamilias/motor_py3/tests/revit_manual`. Se abre el ejemplo con dos tamaños de tablero. No hace falta iniciar sesión en un servicio de IA.

![Editor de piezas y vista 3D en Revit 2024](identidad/editor-alfa4.png)

1. Selecciona el tipo y revisa **Cotas**. Al seleccionar una medida con origen en una ficha vinculada, el panel derecho muestra el recorte disponible o la hoja. **Ampliar página** permite desplazarte por la copia de pantalla.
2. Pulsa **Avisos** para revisar las advertencias de la familia. Inspecciona los valores supuestos y resuelve las medidas pendientes. Cambia primero las cotas y luego las piezas. Reconstruir desde cotas después de editar piezas requiere recargar el JSON y descartar esas ediciones.
3. Arrastra el divisor o selecciónalo con Tab y usa las flechas. La primera columna de la tabla permanece fija al desplazarte. Las pestañas separan cotas, piezas, conectores y parámetros del tipo.
4. Pulsa **Ver en 3D** y ajusta el giro y el zoom. Cambia de tipo y regresa al primero. La última escena se recupera si coincide la geometría, incluidos sus materiales.
5. Abre **Ajustes de IA opcional, plantilla y archivos** para indicar la plantilla RFT y la carpeta de salida. En una ventana de poca altura, pliega los ajustes para recuperar el nombre y los controles de exportación.
6. **Generar familia RFA** incluye todos los tipos. **Exportar IFC** y **STEP y STL** usan el tipo seleccionado. Copia los sólidos temporales antes de cerrar o cambiar de ficha.

## Configurar un proveedor

**Para abrir y analizar una ficha en tu equipo, deja estos ajustes como están.** Pulsa **Abrir ficha**, indica las páginas y pulsa **Analizar ficha**. El lector local funciona sin clave. Si el formato requiere captura, elige el equipo para completar las medidas.

1. Para usar un proveedor, abre **Ajustes de IA opcional, plantilla y archivos**. Elige el servicio. AutoFamilias muestra un modelo sugerido y permite editarlo. Comprueba que tu cuenta tenga acceso. Solo **Personalizado** requiere la URL y el identificador del modelo.
2. En **Clave de API** pega la credencial emitida por el proveedor para esta sesión. No introduzcas tu contraseña. Al cambiar de proveedor, editar la URL o cerrar la ventana, el complemento borra la clave. Ollama funciona sin clave. Con Gemini puedes dejarla vacía si ya configuraste una en el equipo. Si existe un archivo de configuración de Gemini, **Configuración local** conserva tu elección anterior. Puedes sustituir ese texto por un identificador de modelo.
3. Pulsa **Comprobar sin enviar**. El motor revisa localmente la configuración, el formato de los campos y la instalación. Esta operación no abre la ficha, no transmite la clave y no valida el saldo, la conexión, los permisos ni la disponibilidad del modelo.
4. Pulsa **Abrir ficha** y elige las páginas y el equipo. Comprueba el destino en el aviso de **Usar IA** (desde la alfa 6). Al confirmar se transmiten las imágenes de las páginas elegidas y las instrucciones de extracción. El proveedor puede cobrar la operación. La búsqueda web opcional solo se habilita con Gemini.

| Perfil | Configuración y protocolo |
|---|---|
| [Gemini](https://ai.google.dev/gemini-api/docs/image-understanding) | SDK de Google y salida con esquema. Permite usar la configuración local existente o una clave de sesión. |
| [OpenAI](https://developers.openai.com/api/docs/guides/images-vision?api-mode=responses) | Responses con `input_image`, JSON y `store=false`. Introduce la clave de la API. |
| [Claude](https://platform.claude.com/docs/en/build-with-claude/vision) | Messages de Anthropic con imágenes PNG en base64 y clave de API. |
| [Mistral](https://docs.mistral.ai/inference/conversations/vision) | Chat Completions con `image_url` como cadena. |
| [Groq](https://console.groq.com/docs/vision) | Servicio de visión mediante [compatibilidad OpenAI](https://console.groq.com/docs/openai). Comprueba los límites de páginas y tamaño del modelo. |
| [OpenRouter](https://www.openrouter.ai/docs/guides/overview/multimodal/image-understanding) | [Chat Completions](https://www.openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion) con identificador `proveedor/modelo`. El intermediario puede enviar los datos a terceros. |
| [Ollama local](https://docs.ollama.com/capabilities/vision) | [API de chat](https://docs.ollama.com/api/chat) en el puerto 11434 de este equipo. Requiere servicio en ejecución y modelo visual instalado, sin clave. El perfil rechaza nombres de modelo que contengan `cloud`. Comprueba también la configuración del servidor. |
| Personalizado | URL HTTPS completa con ruta para Chat Completions, sin credenciales ni parámetros de consulta. Requiere autenticación Bearer, imágenes PNG en base64 y modo `json_object`. |

### Modelos sugeridos en la alfa 7

Los enlaces llevan a las fichas o guías de los proveedores. Las sugerencias son editables. El complemento no consulta el catálogo de tu cuenta ni descarga modelos.

| Servicio | Modelo sugerido | Dónde obtener la clave |
|---|---|---|
| Gemini | [`gemini-3.5-flash-lite`](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) | Google AI Studio |
| OpenAI | [`gpt-5-mini`](https://developers.openai.com/api/docs/models/gpt-5-mini) | OpenAI Platform, en tu proyecto |
| Claude | [`claude-haiku-5-5`](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | Anthropic Console |
| Mistral | [`ministral-14b-latest`](https://docs.mistral.ai/models/ministral-3-14b-25-12) | Mistral Studio |
| Groq | [`meta-models/muse-spark-open`](https://console.groq.com/docs/vision) | Groq Console |
| OpenRouter | [`google/gemini-3.5-flash-lite`](https://openrouter.ai/google/gemini-3.5-flash-lite) | OpenRouter |
| Ollama | [`gemma3:4b`](https://ollama.com/library/gemma3:4b) | Sin clave. Comprueba los modelos instalados con `ollama list`. |
| Personalizado | Según el servicio | Pide al administrador la URL completa, el modelo y la clave. |

Los proveedores de nube distintos de Gemini necesitan su propia clave de sesión. La extensión no guarda esas claves en preferencias ni cambia automáticamente a otro proveedor. La comprobación del contenido con el esquema se ejecuta antes de construir la familia.

### Si falla el análisis

- **HTTP 401 o 403.** Comprueba que la clave corresponde al servicio y que la cuenta puede usar ese modelo.
- **HTTP 400, 404 o 422.** Revisa el identificador, la dirección y el soporte de imágenes y JSON.
- **HTTP 413 o respuesta incompleta.** Prueba con menos páginas. Revisa el resultado antes de actualizar la familia.
- **HTTP 429 o 503.** El motor permite hasta tres intentos en total para estos dos códigos. Comprueba la cuota y la disponibilidad antes de volver a consultar.
- **Ollama sin conexión.** Verifica que el servidor local esté activo y que el modelo esté instalado. El complemento no instala ni descarga modelos.

## Validación y rendimiento

Pasaron **213 pruebas automáticas**. Ocho procesaron una imagen sintética con una respuesta simulada por perfil y comprobaron las medidas y su origen en `FamilySpec`. Las pruebas de transporte incluyen credenciales aisladas, respuestas incompletas y HTTP 401. No se usaron servicios reales ni se midió la precisión de los modelos. Sigue pendiente la evaluación con fichas públicas.

En el transcurso del rediseño, las 16 familias generadas y reabiertas por versión en Revit 2024 y 2025 conservaron los recuentos del [control anterior](10_VALIDACION_REVIT.md). Después de integrar los perfiles, en Revit 2024 se recorrieron los ocho perfiles, se ensayó la comprobación local de Ollama y se verificó el cambio de ficha y tipo. Las capturas muestran el editor WPF con datos sintéticos. La prueba usa controles programáticamente y no sustituye una sesión con teclado y lector de pantalla.

### Qué cambia al repetir una consulta visual

La vista de página se renderiza fuera del hilo de interfaz y se entrega mediante el [Dispatcher de WPF](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/threading-model). El editor conserva hasta ocho vistas o 32 MiB estimados de píxeles por sesión. Los recortes se calculan antes de reducir la copia a un máximo de 2048 píxeles por lado. La lectura para la IA mantiene su resolución independiente. La última escena 3D se reutiliza por separado como [objeto WPF inmutable](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/freezable-objects-overview). El cambio de ficha y el cierre descartan ambas cachés.

| Caso en Revit 2024 | Primera apertura | Mediana de las 5 repeticiones |
|---|---:|---:|
| HJ10125HLP, hoja 1 | 989 ms | 0,38 ms |
| TCA, hoja 1 | 847 ms | 0,37 ms |
| Tablero sintético, nueve piezas | 3 254 ms | 5,85 ms |

La tabla corresponde al ensayo aislado del cambio de rendimiento. Se midió desde la llamada hasta disponer de la imagen o la escena, sin incluir el repintado del monitor. El tiempo de primera apertura varía con la carga del equipo. En la prueba del editor final, con Revit 2025 ejecutando otros ensayos, las medianas de repetición fueron 2,99 ms, 0,74 ms y 9,19 ms, respectivamente. No se midió una mejora de velocidad en la generación del RFA ni en la respuesta de los proveedores.

## Repositorios revisados

Se compararon los proyectos y sus pruebas en las revisiones indicadas. Los tres estaban activos en la fecha de revisión. Se implementaron los adaptadores con el transporte del proyecto, sin instalar paquetes nuevos, copiar código externo ni iniciar servidores.

| Referencia y revisión | Qué aportó a la decisión |
|---|---|
| [openai-python · bf69c6d0](https://github.com/openai/openai-python/tree/bf69c6d0b4cd2891da381c2caff3f16048f998b3) | Apache 2.0. Referencia para el cliente de Responses, respuestas tipadas y pruebas de cliente. El motor CPython interpreta los bloques de salida y rechaza respuestas parciales. |
| [LiteLLM · 24c63107](https://github.com/BerriAI/litellm/tree/24c63107ad2d87a10011f553bc4a6737708a058c) | Comparativa de adaptación entre proveedores y pruebas de enrutamiento. [Licencia MIT con excepciones empresariales](https://github.com/BerriAI/litellm/blob/24c63107ad2d87a10011f553bc4a6737708a058c/LICENSE). Se mantuvo el destino elegido por el usuario para evitar reenvíos automáticos. |
| [Ollama · 213dce95](https://github.com/ollama/ollama/tree/213dce9551b99ccf679f8b31fb5c095c3a46ae50) | MIT. Referencia para visión local y pruebas de integración de imágenes y OCR. El motor se comunica por HTTP con la dirección de bucle local. Los modelos se administran por separado. |

El código de WPF se mantiene compatible con IronPython 2.7. El procesamiento de datos y los servicios de IA se ejecutan en CPython. La ventana modal conserva las operaciones de Revit en el contexto de su API. Para una futura ventana no modal habría que revisar [External Events de Autodesk](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API/files/Revit_API_Developers_Guide/Advanced_Topics/Revit_API_Revit_API_Developers_Guide_Advanced_Topics_External_Events_html.html).
