# Puente en vivo para REAPER y estaciones de audio digital (DAW)

Esta guía explica cómo configurar y utilizar la integración de copiar y pegar en tiempo real entre **Radio & TV Segmenter (RTVS3)** y **Cockos REAPER DAW** (así como otros DAWs y editores de video como Adobe Audition, Premiere Pro y DaVinci Resolve).

---

## 1. Descripción general

RTVS3 se encarga de la transcripción, el etiquetado de locutores, la búsqueda de citas y el registro de segmentos, mientras que REAPER y otros DAWs realizan el montaje multipista, la nivelación, la reducción de ruido, el ducking musical y la masterización final. En lugar de exportar archivos intermedios e importarlos manualmente, puedes copiar diálogos o selecciones de la línea de tiempo directamente desde RTVS3 y pegarlos en tu DAW.

### Ventajas principales:
1. **No destructivo y sin pérdida en REAPER**: Al pegar un clip en REAPER, este referencia directamente tu archivo de audio maestro original en los códigos de tiempo exactos de inicio y fin, sin recodificación ni pérdida de calidad.
2. **Transcripción literal en Notas del ítem (Item Notes)**: El diálogo completo con atribución de locutores se coloca automáticamente en las **Item Notes** de REAPER, manteniendo la transcripción vinculada al clip dondequiera que lo muevas en la línea de tiempo.
3. **Marcadores de toma (Take Markers)**: Marcadores visuales opcionales directamente sobre la toma multimedia indican los cambios de locutor o breves pistas de oración.
4. **Sincronización automática en vivo al recortar, extender o dividir**: Arrastrar el borde izquierdo o derecho de un clip en REAPER para ampliar o ajustar el contexto —o dividir un clip con `S`— actualiza automáticamente la transcripción de Item Notes, los códigos de tiempo del nombre de toma y los marcadores de toma para coincidir con los nuevos límites.
5. **Portapapeles universal de audio (`Ctrl+Shift+C`)**: Para Adobe Audition, DaVinci Resolve, Premiere Pro y Pro Tools, activa **Habilitar renderizado de clips WAV (Ctrl+Shift+C) para DAWs distintos de REAPER** en **Configuración > Preferencias... > Editores externos de audio y video**, y luego presiona **Ctrl+Shift+C** para pegar fragmentos WAV sin pérdida directamente con **Ctrl+V**.
6. **Enviar a REAPER con un clic (`Ctrl+Shift+R`)**: Envía un episodio completo de la **Vista estándar** o un montaje preliminar del **Constructor de notas** directamente a Cockos REAPER en un solo clic, creando un proyecto complementario `.rpp` y abriéndolo en una nueva pestaña si REAPER ya está en ejecución.

---

## 1a. Enviar a REAPER con un clic (Vista estándar y Constructor de notas)

Cuando estés listo para mezclar, pulir o añadir música y transiciones a un episodio completo o montaje del Constructor de notas:

1. Ve a **Archivo > Enviar a REAPER** (o presiona **Ctrl+Shift+R** / **Cmd+Shift+R** en macOS), o haz clic en **Enviar a REAPER** en la barra superior del Constructor de notas.
2. RTVS3 crea un proyecto complementario `.rpp` junto a tu proyecto o archivo multimedia —conservando tus clips, pistas por locutor, regiones de notas, Item Notes e identificadores de clip— e inicia REAPER automáticamente.
3. Si REAPER ya está abierto, el proyecto se abre directamente en una nueva pestaña de proyecto.

### Ruta personalizada de REAPER (instalaciones portátiles o personalizadas)
RTVS3 detecta automáticamente las instalaciones estándar de REAPER en Windows, macOS y Linux. Si utilizas una instalación portátil o en una carpeta personalizada:
- Abre **Configuración > Preferencias... > Editores externos de audio y video** y configura **Ruta del ejecutable de REAPER (opcional)** mediante **Examinar...**, o haz clic en **Ubicar REAPER...** si se solicita al abrirlo por primera vez. Deja el campo vacío (o haz clic en **Detectar automáticamente**) para volver a la detección automática.

---

## 2. Instalación de los scripts complementarios de REAPER

RTVS3 incluye cuatro scripts nativos ReaScript en Lua:
- **`rtvs_reaper_companion.lua`**: Acción de una sola tecla para pegar la última selección copiada de RTVS3 en el cursor de edición de REAPER (y mantener activa la sincronización automática en segundo plano).
- **`rtvs_reaper_auto_sync.lua`**: Acción opcional de activación/desactivación para iniciar o detener la sincronización automática en segundo plano (puede colocarse en una barra de herramientas de REAPER).
- **`rtvs_reaper_sync.lua`**: Acción manual puntual para actualizar inmediatamente todos los clips recortados o divididos en la línea de tiempo.
- **`rtvs_reaper_dock.lua`**: Panel acoplable opcional ReaImGui dentro de REAPER para buscar, explorar e insertar segmentos directamente.

### Paso 1: Instalar los scripts desde las preferencias de RTVS3
1. En RTVS3, ve a **Configuración > Preferencias...** (o presiona **Ctrl+P** / **Cmd+P** en macOS).
2. Haz clic en la categoría **Editores externos de audio y video** en la barra lateral izquierda.
3. Revisa las opciones de **REAPER DAW Companion Bridge**.
4. Haz clic en **Instalar scripts complementarios de REAPER...**.
5. RTVS3 detecta automáticamente el directorio de recursos de REAPER:
   - **Windows**: `%APPDATA%\REAPER\Scripts\RTVS3`
   - **macOS**: `~/Library/Application Support/REAPER/Scripts/RTVS3`
   - **Linux**: `~/.config/REAPER/Scripts/RTVS3`
   *(Si utilizas una instalación portátil de REAPER, puedes examinar para seleccionar su directorio).*
6. Haz clic en **Instalar scripts** para copiar los cuatro archivos `.lua` a tu carpeta de scripts de REAPER.

### Paso 2: Registrar los scripts en la Lista de acciones de REAPER
1. Abre **Cockos REAPER**.
2. Presiona `?` (o ve a **Actions > Show action list...**).
3. En la esquina inferior derecha, haz clic en **New action... > Load ReaScript...**.
4. Navega a tu directorio `Scripts/RTVS3` y selecciona los 4 scripts:
   - `rtvs_reaper_companion.lua`
   - `rtvs_reaper_auto_sync.lua`
   - `rtvs_reaper_sync.lua`
   - `rtvs_reaper_dock.lua`
5. Haz clic en **Abrir**. Los 4 scripts quedarán registrados en la lista de acciones de REAPER.

### Paso 3: Asignar un atajo de teclado en REAPER (Recomendado)
1. En la Lista de acciones de REAPER, busca `RTVS3` en el cuadro de filtro.
2. Selecciona **`Script: rtvs_reaper_companion.lua`**.
3. En la sección inferior izquierda **Shortcuts for selected action**, haz clic en **Add...**.
4. Presiona el atajo deseado (por ejemplo: **Alt+V** o **Ctrl+Shift+V**).
5. Haz clic en **OK** y cierra la Lista de acciones.

---

## 3. Cómo copiar desde RTVS3 y pegar en REAPER

### Copiar en RTVS3:
Puedes copiar selecciones desde la vista de **Transcripción** o desde la **Línea de tiempo**:
- **Desde la transcripción**:
  - Arrastra para resaltar cualquier fragmento de diálogo o haz clic en el encabezado de una nota.
  - Presiona **Ctrl+C** (o haz clic derecho y elige **Copiar (Ctrl+C)**).
- **Desde la línea de tiempo**:
  - Haz clic derecho y arrastra sobre la forma de onda para seleccionar un rango, o haz clic en un bloque de segmento existente.
  - Presiona **Ctrl+C** (o haz clic derecho y elige **Copiar selección (Ctrl+C)**).

> **Pegado limpio de texto:** El atajo estándar `Ctrl+C` copia a la vez texto limpio de la transcripción (para pegar en documentos, chats o correos) y la señal de clip de REAPER; nunca adjunta archivos de audio al portapapeles de texto.

### Pegar en REAPER:
1. Cambia a REAPER.
2. Haz clic en la pista donde deseas colocar el clip y ubica tu cursor de edición.
   *(Si no hay ninguna pista seleccionada, el script complementario crea o dirige automáticamente el clip a una pista llamada `"RTVS3 Assemble"`).*
3. Presiona el atajo asignado a `rtvs_reaper_companion.lua` (por ejemplo, `Alt+V`).
4. El ítem multimedia aparece de inmediato en la línea de tiempo:
   - Alineado al rango exacto copiado desde RTVS3.
   - Codificado con el color asignado al locutor (si está habilitado).
   - Con fundidos no destructivos aplicados si están configurados en RTVS3.
   - El cursor de edición avanza al final del clip pegado, listo para el montaje secuencial.

---

## 4. Visualización de la transcripción en REAPER (Item Notes y nombres de toma)

### Item Notes:
La transcripción literal completa se almacena en las **Media Item Notes** de REAPER con los mismos encabezados de locutor y saltos de párrafo mostrados en RTVS3:

```text
[00:10.0] Alcalde Bradley:
El alcalde anunció hoy la nueva propuesta de presupuesto de transporte.

[00:40.0] Miembro del Concejo:
La financiación amplía las operaciones del tren ligero en todo el condado.
```

- **Cómo verlo en REAPER**:
  - Haz clic derecho sobre el ítem multimedia en la línea de tiempo y elige **Item notes** (o haz clic en el pequeño icono de nota en la esquina superior izquierda del ítem).

### Nombre de toma (Take Name):
El nombre de toma de cada clip muestra el título del segmento (o los primeros 45 caracteres del diálogo) seguido de su rango exacto de código de tiempo:
```text
Alcalde Bradley: Anuncio de fondos de transporte [00:10.0 - 01:10.0]
```

---

## 5. Preferencias detalladas de REAPER (Item Notes, colores, sincronización y marcadores)

En **Configuración > Preferencias... > Editores externos de audio y video > Puente complementario REAPER DAW**, puedes controlar por separado cada tipo de metadato que RTVS3 envía a REAPER:

- **Emitir automáticamente señales de clip de REAPER DAW al copiar texto o notas**: Interruptor principal del puente complementario de REAPER.
- **Incluir transcripción literal en las notas del ítem de REAPER**: Rellena las **Item Notes** (`P_NOTES`) de REAPER con el diálogo atribuido por locutor al pegar y sincronizar. Desmárcalo si prefieres dejar las Item Notes vacías.
- **Aplicar codificación de color por locutor a los clips pegados en DAW**: Aplica el color asignado al locutor principal en RTVS3 a los ítems, tomas y marcadores. Desmárcalo para mantener los colores predeterminados de tus pistas y tema de REAPER.
- **Sincronizar automáticamente transcripción y marcadores al recortar o dividir clips en REAPER**: Mantiene un monitor ligero en segundo plano tras pegar para que recortar o dividir un clip actualice sus metadatos automáticamente. Desmárcalo para un pegado puntual (siempre puedes sincronizar manualmente con `rtvs_reaper_sync.lua`).

### Personalización de estilos de marcadores de toma:
Los marcadores de toma aparecen directamente sobre los ítems multimedia en REAPER como referencias visuales. Configúralos en **Estilo de marcadores de toma de REAPER**:

1. **Solo cambios de locutor (Predeterminado y recomendado)**:
   - Coloca un único marcador con color al comienzo de cada cambio de locutor (por ejemplo, `[Alcalde Bradley]`), manteniendo la línea de tiempo limpia mientras marca los relevos de voz.
2. **Cambios de locutor + pistas reales de oración**:
   - Coloca breves marcadores de vista previa de 6 palabras en pausas gramaticales (puntos, signos de interrogación, exclamación o pausas >= 1.5 segundos) además de los cambios de locutor, funcionando con precisión tanto en transcripciones de Parakeet como de Whisper.
3. **Ninguno (Sin marcadores de toma)**:
   - Omite por completo los marcadores de toma, permitiéndote mostrar u ocultar **Item Notes** de forma independiente.

---

## 6. Sincronización automática en vivo al recortar, extender y dividir (conservando ediciones manuales)

Como los clips pegados en REAPER referencian tu archivo de audio maestro original en lugar de una copia recortada, puedes ajustar ediciones libremente dentro de REAPER:
1. Arrastra el **borde izquierdo** hacia atrás para recuperar contexto anterior o una introducción.
2. Arrastra el **borde derecho** hacia adelante para extender la cita o reacción.
3. Ubica el cursor de edición y presiona `S` para **dividir** un clip en dos clips independientes.

Cada vez que cambian los límites de un clip (y la sincronización automática está activada), el script complementario de RTVS3 actualiza la transcripción en **Item Notes**, el rango temporal del **Take Name** y los **Take Markers**.

### Conservación inteligente de ediciones manuales en REAPER:
El script complementario recuerda exactamente lo que RTVS3 escribió en cada clip para respetar tus cambios manuales en REAPER al recortar, extender o dividir:
- **Marcadores de toma eliminados o editados**: Si eliminas todos los marcadores de toma de un clip en REAPER, RTVS3 recuerda esa decisión para ese clip y **no** volverán a aparecer al alargarlo o acortarlo. Si agregas, renombras o eliminas marcadores individuales, tus marcadores personalizados se conservan intactos.
- **Colores personalizados del ítem**: Si cambias el color de un clip en REAPER, la sincronización automática deja tu color personalizado sin cambios.
- **Nombres de toma personalizados**: Si renombras un clip en REAPER, la sincronización conserva tu título personalizado (actualizando solo el sufijo `[inicio - fin]` si lo mantuviste).
- **Item Notes editadas**: Si editas manualmente las Item Notes de un clip en REAPER, la sincronización automática no sobrescribirá tus cambios.

> **Actualización de instalaciones existentes de REAPER:** Tras actualizar RTVS3, abre **Configuración > Preferencias... > Editores externos de audio y video** y haz clic en **Instalar scripts complementarios de REAPER...** una vez para que REAPER use la versión más reciente de los scripts `.lua`.

### Formas de ejecutar la sincronización automática:
1. **Automática al pegar (`rtvs_reaper_companion.lua`)**:
   - Cuando **Sincronizar automáticamente transcripción y marcadores al recortar o dividir clips en REAPER** está activada, pegar un clip inicia automáticamente un monitor ligero en segundo plano en REAPER que actualiza clips recortados o divididos en ~0.35 segundos, sin necesidad de otro script.
2. **Interruptor dedicado en segundo plano (`rtvs_reaper_auto_sync.lua`)**:
   - Ejecuta **`Script: rtvs_reaper_auto_sync.lua`** (o asígnalo a un botón de barra de herramientas) para activar o desactivar la sincronización en vivo cuando quieras.
3. **Sincronización manual puntual (`rtvs_reaper_sync.lua`)**:
   - Asigna un atajo (como `F5` o `Alt+S`) a **`Script: rtvs_reaper_sync.lua`** para actualizar todos los clips de RTVS3 bajo demanda.
4. **Panel ReaImGui (`rtvs_reaper_dock.lua`)**:
   - Sincroniza clips automáticamente cada 0.5 segundos mientras el panel acoplable está abierto, o haz clic en **Sync Trimmed Clips** en su barra superior.

---

## 7. Uso del explorador acoplable ReaImGui (`rtvs_reaper_dock.lua`)

Si tienes instalada la extensión gratuita **ReaImGui** en REAPER (disponible mediante ReaPack):

1. En REAPER, ejecuta **`Script: rtvs_reaper_dock.lua`**.
2. Acopla el panel flotante en cualquier zona de tu espacio de trabajo de REAPER (por ejemplo, junto al mezclador o debajo del panel de pistas).
3. **Funciones del panel acoplable**:
   - **Explorador de segmentos en tiempo real**: Lista todos los segmentos de tu proyecto activo de RTVS3 con sus duraciones. Haz clic en **Insert** para colocar cualquier segmento en el cursor de edición de REAPER.
   - **Búsqueda en la transcripción**: Escribe cualquier palabra o frase para filtrar las líneas habladas del episodio y haz clic en **Insert** para colocar esa cita exacta en la línea de tiempo.
   - **Pegar clip copiado**: Botón de un clic para pegar la última selección copiada.
   - **Sincronizar clips recortados**: Actualiza inmediatamente todos los clips recortados o divididos en la línea de tiempo.

---

## 8. Portapapeles universal de audio para otros DAWs (Audition, Premiere, Resolve)

Si editas en un DAW o editor de video distinto de REAPER:

1. **`Ctrl+C` estándar**: Copia texto limpio de la transcripción (más la señal en segundo plano para REAPER) sin adjuntar archivos, de modo que pegar en navegadores, documentos o correo siempre funciona normalmente.
2. **Copiar selección como clip de audio (`Ctrl+Shift+C`)**:
   - Activa **Habilitar renderizado de clips WAV (Ctrl+Shift+C) para DAWs distintos de REAPER** en **Configuración > Preferencias... > Editores externos de audio y video**.
   - Presiona **Ctrl+Shift+C** (o haz clic derecho y elige **Copiar como clip de audio** / **Copiar segmento como clip de audio**) para renderizar un fragmento temporal WAV de 16 bits sin pérdida (incluidos los fundidos configurados) directamente al portapapeles de archivos del sistema operativo.
3. Cambia a **Adobe Audition**, **Adobe Premiere Pro**, **DaVinci Resolve** o **Pro Tools** y presiona **Ctrl+V** en cualquier pista de audio para soltar el clip directamente en tu línea de tiempo.

---

## 9. Solución de problemas y preguntas frecuentes

### P: REAPER muestra "No RTVS3 clip cue sidecar file found" al ejecutar el script complementario.
- **Causa**: Aún no se ha copiado texto ni segmento en RTVS3, o la emisión de señales para REAPER está desactivada.
- **Solución**: Abre RTVS3, resalta un diálogo o selecciona un segmento y presiona **Ctrl+C**. En **Configuración > Preferencias... > Editores externos de audio y video**, verifica que la emisión de señales de clip para REAPER esté activada.

### P: ¿Cómo veo las Item Notes en REAPER?
- Haz clic derecho sobre cualquier ítem multimedia en REAPER y elige **Item notes**, o activa **Media item buttons: Notes** en **Options > Preferences > Appearance > Media** de REAPER.

### P: ¿Por qué el panel acoplable dice "ReaImGui extension is not installed"?
- `rtvs_reaper_dock.lua` requiere la extensión gratuita ReaImGui. En REAPER, ve a **Extensions > ReaPack > Browse packages**, busca `ReaImGui`, instálalo y reinicia REAPER.
- Nota: El script principal de pegado (`rtvs_reaper_companion.lua`) **no** requiere extensiones adicionales y funciona de inmediato en cualquier instalación estándar de REAPER.

### P: ¿Puedo usar a la vez la integración con REAPER y el portapapeles universal WAV?
- Sí. Usa **Ctrl+C** para REAPER (y copiado normal de texto) y **Ctrl+Shift+C** cuando quieras un archivo WAV independiente para Audition, Premiere, Resolve o el Explorador de archivos.
