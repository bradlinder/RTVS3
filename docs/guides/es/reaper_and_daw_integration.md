# Puente en vivo para REAPER y estaciones de audio digital (DAW)

Esta guía explica cómo configurar y utilizar la integración de copiar y pegar en tiempo real entre **Radio & TV Segmenter (RTVS3)** y **Cockos REAPER DAW** (así como otros DAWs y editores de video como Adobe Audition, Premiere Pro y DaVinci Resolve).

---

## 1. Descripción general y guía rápida: ¿Qué flujo de trabajo con REAPER debo usar?

RTVS3 se encarga de la transcripción, el etiquetado de locutores, la edición de guion y montaje preliminar, la traducción y la publicación (MP3, DOCX/PDF, WordPress, YouTube), mientras que **Cockos REAPER** realiza la mezcla multipista, ecualización, compresión, reducción de ruido, ducking musical, ajuste fino de fundidos/silencios y masterización final.

Antes de tu primera sesión, instala una sola vez los scripts complementarios incluidos (ver **Sección 2** más abajo)—toma unos 30 segundos y no requiere complementos de pago ni extensiones.

### Elige el flujo de trabajo adecuado para tu proyecto

#### Flujo A: Limpiar y masterizar un episodio completo en REAPER (Vista estándar <-> REAPER)
Ideal cuando deseas reducir ruido, ecualizar, comprimir o nivelar una grabación completa *sin* reordenar clips ni cambiar la duración total:
1. Abre tu archivo de audio o video en la **Vista estándar**, transcríbelo, identifica a los locutores y marca las notas si lo deseas.
2. Presiona **`Ctrl+Shift+R`** (**Archivo > Enviar a REAPER**) para abrir el episodio en REAPER con regiones, pistas por locutor (opcional) y destino de renderizado WAV de 24 bits preconfigurado (`Media/<stem>_reaper_processed`).
3. Aplica tu cadena de reducción de ruido, EQ, compresión y nivelación en REAPER.
4. Presiona **`Alt+Shift+R`** (**RTVS3: Render & Return Audio to RTVS**) en REAPER.
5. Vuelve a RTVS3. La aplicación detecta automáticamente el archivo WAV procesado y ofrece reemplazarlo en un clic conservando tu transcripción, tiempos por palabra, etiquetas de locutores y límites de notas (en proyectos de video, RTVS3 vuelve a multiplexar automáticamente el audio procesado con el video original).
   - *Ventaja adicional en Constructor de notas:* Si un proyecto del Constructor de notas usa ese archivo `.rtvs` de origen, al cambiar al Constructor de notas detecta automáticamente el audio actualizado y ofrece revincularlo en un clic (deshacible con `Ctrl+Z`) para que todos los clips usen de inmediato el audio limpio.

#### Flujo B: Montaje preliminar en Constructor de notas -> Ajuste fino y mezcla en REAPER -> Publicar (sin volver a transcribir)
Ideal cuando cortas, eliminas o reordenas diálogos en el **Constructor de notas** y luego afinas cortes, silencios, fundidos, EQ, compresión o camas musicales en REAPER antes de segmentar, traducir o publicar en WordPress/YouTube:
1. Abre tus grabaciones de origen en la **Vista estándar**, transcríbelas y etiqueta a los locutores.
2. Abre el **Constructor de notas** (`Ctrl+Alt+E` para editar una transcripción completa, o `Ctrl+Shift+Alt+S` en vista lado a lado para extraer citas de varias entrevistas) y arma tu montaje preliminar (elimina palabras, acorta pausas, reordena clips).
3. Haz clic en **Enviar a REAPER** en la barra superior del Constructor de notas (o presiona **`Ctrl+Shift+R`**). RTVS3 genera un proyecto `.rpp` no destructivo que apunta directamente a tus grabaciones originales, etiqueta cada ítem de diálogo con `[RTVS_CLIP_ID:...]` y preconfigura la ruta de renderizado (`Media/<proyecto>_reaper_processed`).
4. En REAPER, afina los bordes de los clips, fundidos y silencios, añade música o efectos y aplica EQ, compresión, reducción de ruido o nivelación.
5. Cuando termines la mezcla, presiona **`Alt+Shift+R`** (**RTVS3: Render & Return Audio to RTVS**) en REAPER. REAPER renderiza tu mezcla procesada y guarda la posición exacta en la línea de tiempo de cada clip de diálogo de RTVS.
6. Regresa al **Constructor de notas**. RTVS3 detecta la mezcla renderizada y te ofrece **Crear y abrir un proyecto de Vista estándar** respaldado por el audio procesado de REAPER, reasignando automáticamente cada palabra, marca de tiempo y etiqueta de locutor sobre el audio final **sin volver a transcribir**.
7. Desde ese proyecto de **Vista estándar**, divide en notas si es necesario, traduce, edita etiquetas ID3 y exporta a MP3, DOCX/PDF, WordPress o YouTube.

#### Flujo C: Copiar y pegar citas en vivo dentro de una sesión existente de REAPER
Ideal cuando ya tienes una plantilla abierta en REAPER y quieres insertar citas o notas una por una:
1. Resalta cualquier fragmento en la transcripción de RTVS3 (o arrastra un rango en la línea de tiempo) y presiona **`Ctrl+C`**.
2. Cambia a REAPER, coloca el cursor de edición en la pista deseada y presiona **`Alt+Shift+V`** (**Paste Latest Clip**).
   - Respeta el modo activo de **Ripple Editing** en REAPER (**Desactivado**, **Por pista** o **Todas las pistas**), dividiendo automáticamente ítems bajo el cursor y desplazando ítems y marcadores posteriores cuando está activado.
3. Como alternativa, presiona **`Alt+Shift+D`** en REAPER (si tienes ReaImGui instalado) para buscar, escuchar e insertar notas directamente desde el panel acoplable de transcripción.

### Tabla rápida de atajos y acciones

| Dónde | Atajo predeterminado | Acción | Cuándo usarla |
| :--- | :--- | :--- | :--- |
| **RTVS3** | `Ctrl+Shift+R` | **Enviar a REAPER** | Exportar Vista estándar o Constructor de notas a `.rpp` y abrir en REAPER |
| **RTVS3** | `Ctrl+C` | **Copiar selección** | Copiar texto limpio + señal de clip sin pérdida para REAPER a la vez |
| **RTVS3** | `Ctrl+Shift+C` | **Copiar como clip WAV** | Pegar fragmento WAV sin pérdida en Audition, Premiere, Resolve o Pro Tools |
| **RTVS3** | `Alt+Shift+A` / `Alt+Shift+O` | **Reemplazar / Revertir audio** | Importar manualmente audio procesado de cualquier DAW o volver al original |
| **REAPER** | `Alt+Shift+R` | **Render & Return Audio to RTVS** | Renderizar la mezcla procesada y volver a Vista estándar (o Constructor de notas -> Vista estándar) |
| **REAPER** | `Alt+Shift+V` | **Paste Latest Clip** | Insertar la última cita copiada con `Ctrl+C` en el cursor (compatible con Ripple Editing) |
| **REAPER** | `Alt+Shift+D` | **Open Transcript Dock** | Panel acoplable de transcripción con seguimiento palabra por palabra en REAPER (ReaImGui) |
| **REAPER** | `Alt+Shift+B` | **Pull Editorial Cut** | Traer recortes, divisiones y reordenamientos de diálogo al Constructor de notas sin renderizar |
| **REAPER** | `Alt+Shift+U` | **Sync Dialogue Update** | Enviar cambios de diálogo del Constructor de notas a REAPER sin tocar música ni FX |
| **REAPER** | `Alt+Shift+L` | **Toggle Live Playhead Sync** | Espejar cabezal y clics de palabras en vivo entre Constructor de notas y REAPER |

### Ventajas principales:
1. **No destructivo y sin pérdida en REAPER**: Al pegar o enviar clips a REAPER, estos referencian directamente tu archivo de audio maestro original en los códigos de tiempo exactos de inicio y fin, sin recodificación intermedia.
2. **Transcripción literal en Notas del ítem (Item Notes)**: El diálogo completo con atribución de locutores se coloca automáticamente en las **Item Notes** de REAPER, manteniendo la transcripción vinculada al clip dondequiera que lo muevas en la línea de tiempo.
3. **Marcadores de toma (Take Markers)**: Marcadores visuales opcionales directamente sobre la toma multimedia indican los cambios de locutor o breves pistas de oración.
4. **Sincronización automática en vivo al recortar, extender o dividir**: Arrastrar el borde izquierdo o derecho de un clip en REAPER para ampliar o ajustar el contexto —o dividir un clip con `S`— actualiza automáticamente la transcripción de Item Notes, los códigos de tiempo del nombre de toma y los marcadores de toma.
5. **Ida y vuelta sin volver a transcribir**: Tanto la masterización de episodios completos (Vista estándar) como las mezclas reordenadas del Constructor de notas regresan desde REAPER con todas las palabras, marcas de tiempo y locutores ya alineados.
6. **Portapapeles universal de audio (`Ctrl+Shift+C`)**: Para Adobe Audition, DaVinci Resolve, Premiere Pro y Pro Tools, activa **Habilitar renderizado de clips WAV (Ctrl+Shift+C) para DAWs distintos de REAPER** en **Configuración > Preferencias... > Editores externos de audio y video**, y luego presiona **Ctrl+Shift+C** para pegar fragmentos WAV sin pérdida directamente con **Ctrl+V**.

---

## 1a. "Enviar a REAPER" unificado (Vista estándar y Constructor de notas)

Cuando estés listo para mezclar, pulir o añadir música y transiciones a un episodio completo o montaje del Constructor de notas:

1. Ve a **Archivo > Enviar a REAPER** (o presiona **Ctrl+Shift+R** / **Cmd+Shift+R** en macOS), o haz clic en **Enviar a REAPER** en la barra superior del Constructor de notas.
2. En el cuadro de opciones **Enviar a REAPER**, elige:
   - **Alcance de exportación** *(Vista estándar)*: **Episodio completo (con cortes)**, **Solo todas las notas** o **Solo notas seleccionadas**.
   - **Audio fuera de notas** *(Vista estándar)*: **Mantener activo (dividido)** o **Silenciar ítems fuera de notas**.
   - **Distribución de pistas**: **Pista única**, **Pista separada por nota / segmento** *(Vista estándar)* o **Pista separada por locutor** (ideal para ecualización y compresión independiente por voz).
   - **Datos y metadatos**: **Incluir texto de transcripción en Item Notes**, **Colorear ítems por locutor** y **Marcadores de toma** (*Solo cambios de locutor*, *Cada oración* o *Ninguno*).
   - **Guardar `.rpp` en**: Muestra la ruta exacta de destino con un botón **Examinar...** para cambiar la carpeta o el nombre del archivo al vuelo.
   - **Guardar estas opciones como predeterminadas** y **No volver a preguntar antes de enviar a REAPER** son casillas independientes (puedes volver a activar o cambiar todos los valores predeterminados —incluyendo regiones en la regla, colores de nota y carpeta `.rpp` predeterminada— en **Configuración > Preferencias... > Editores externos de audio y video**).
3. Si el archivo `.rpp` ya existe (por ejemplo, si ya está abierto en REAPER y deseas reenviar con otras opciones), RTVS3 ofrece **Crear nueva versión...** (con un sufijo editable como `_per_speaker` o `_v2`) para que REAPER lo abra en una nueva pestaña, o **Sobrescribir existente**.

### Ruta personalizada de REAPER (instalaciones portátiles o personalizadas)
RTVS3 detecta automáticamente las instalaciones estándar de REAPER en Windows, macOS y Linux. Si utilizas una instalación portátil o en una carpeta personalizada:
- Abre **Configuración > Preferencias... > Editores externos de audio y video** y configura **Ruta del ejecutable de REAPER (opcional)** mediante **Examinar...**, o haz clic en **Ubicar REAPER...** si se solicita al abrirlo por primera vez. Deja el campo vacío (o haz clic en **Detectar automáticamente**) para volver a la detección automática.

---

## 1b. Sincronización editorial bidireccional y cabezal en vivo (Constructor de notas)

En el **Constructor de notas** (mediante el menú desplegable **`DAW / NLE`** en la barra superior o **`Herramientas > Sincronización REAPER`** en la barra de menús), dispones tanto de sincronización bidireccional solo de diálogo con REAPER como de accesos directos para exportar líneas de tiempo **FCPXML (DaVinci Resolve / Final Cut Pro)** y **EDL (Premiere Pro / Audition / Pro Tools)**:
- **Enviar actualización de diálogo a REAPER (`Alt+Shift+U`)** (ejecuta `rtvs_reaper_sync_dialogue.lua` / `Alt+Shift+U` en REAPER): Actualiza o añade únicamente ítems de diálogo gestionados por RTVS (`[RTVS_CLIP_ID:...]`) sin alterar camas musicales, efectos, cadenas FX, envíos ni envolventes.
- **Importar corte editorial desde REAPER (`Alt+Shift+B`)** (ejecuta primero `rtvs_reaper_pull_editorial.lua` / `Alt+Shift+B` en REAPER): Importa recortes, divisiones, reordenamientos, eliminaciones y pausas de silencio al Constructor de notas (deshacible con `Ctrl+Z`) **sin** renderizar audio—resincronizando el texto de la transcripción a los códigos de tiempo originales, conservando fundidos y estados silenciados, y marcando de forma segura ítems pegados (*glued*), estirados en tiempo, alterados en tono o invertidos. *(Si ya terminaste la mezcla y deseas traer de vuelta tanto tu audio procesado como los cortes finales juntos, utiliza **`Alt+Shift+R`** en la Sección 1c).*
- **Sincronización de cabezal en vivo (`Alt+Shift+L`)**: Activa **Live Playhead Sync** en el Constructor de notas (o **Herramientas > Sincronización REAPER**) y presiona `Alt+Shift+L` en REAPER para espejar el cursor y los clics en palabras en modo solo lectura (REAPER muestra una etiqueta breve de encendido/apagado).

---

## 1c. Ciclo de ida y vuelta de audio procesado (Vista estándar, Constructor de notas y sincronización automática)

RTVS3 permite traer audio procesado de vuelta desde REAPER sin pérdida de transcripción tanto para la **Vista estándar** como para el **Constructor de notas**, sin requerir extensiones de terceros en REAPER.

### Vista estándar: Masterización de episodio completo y reemplazo de audio
1. **Enviar a REAPER (Destino de renderizado preconfigurado)**: Al usar **Archivo > Enviar a REAPER** desde la Vista estándar, RTVS3 preconfigura el proyecto `.rpp` para renderizar un WAV de 24 bits en la carpeta `Media/` de tu proyecto con el nombre `<stem>_reaper_processed`.
2. **Procesar y devolver a RTVS3**:
   - Aplica ecualización, compresión, reducción de ruido o nivelación en REAPER.
   - Presiona **`Alt+Shift+R`** (**RTVS3: Render & Return Audio to RTVS**), o haz clic en **Render & Return Audio to RTVS** en el panel acoplable. También puedes renderizar manualmente desde **File > Render...** en REAPER usando el destino preconfigurado.
3. **Detección automática al volver**: Al regresar a la ventana de RTVS3, la aplicación detecta el audio procesado y ofrece reemplazarlo en un clic conservando tu transcripción, tiempos por palabra, etiquetas de locutores y límites de notas.
   - **Protección de duración**: Las diferencias dentro de `0.15s` se aplican de inmediato; pequeñas colas de reverberación o limitador (`0.15s–2.0s`) muestran una confirmación; los desfases grandes (`> 2.0s`) bloquean el reemplazo automático para proteger la sincronización de la transcripción.
   - **Protección de proyectos de video**: Si el archivo original es un video (`.mp4`, `.mov`, `.mkv`, etc.), RTVS3 vuelve a multiplexar automáticamente el audio procesado con el flujo de video original (`-c:v copy`) en un nuevo archivo hermano para que la vista previa de video, las miniaturas y las exportaciones sigan funcionando.
   - **Reemplazo manual y reversión no destructiva**: Puedes importar audio procesado desde *cualquier* editor externo en cualquier momento con **Herramientas > Reemplazar archivo de audio (conservar transcripción y notas)... (`Alt+Shift+A`)**, y restaurar el archivo original intacto con **Herramientas > Revertir al audio original (`Alt+Shift+O`)** (ambos atajos son personalizables en **Personalizar atajos de teclado**).

### Constructor de notas: Renderizar y devolver a Vista estándar (`Alt+Shift+R`)
1. Al usar **Enviar a REAPER** desde el Constructor de notas, RTVS3 preconfigura el destino de renderizado (`Media/<proyecto>_reaper_processed`) y añade etiquetas `[RTVS_CLIP_ID:...]` en cada ítem de diálogo.
2. Ajusta cortes, silencios o fundidos, añade música o efectos y aplica tu cadena de procesamiento en REAPER.
3. Presiona **`Alt+Shift+R`** en REAPER. El script renderiza tu mezcla final y exporta las posiciones exactas tras la edición de cada ítem de diálogo de RTVS.
4. Regresa al Constructor de notas. RTVS3 detecta el archivo renderizado y ofrece **Crear y abrir un proyecto `.rtvs` de Vista estándar** con el WAV procesado—con toda la transcripción, tiempos por palabra y etiquetas de locutores ya alineados y listos para segmentar, traducir o publicar en WordPress/YouTube.

### Constructor de notas: Sincronización automática de audio de origen
Si limpias una grabación original en REAPER desde la **Vista estándar** después de haber llevado clips de ella al Constructor de notas:
- Al cambiar al Constructor de notas, RTVS3 detecta automáticamente que el audio del proyecto de origen cambió y te ofrece **Revincular al audio actualizado** (totalmente deshacible con `Ctrl+Z`).
- También puedes ejecutarlo en cualquier momento desde la **Bandeja de fuentes**, haciendo clic derecho sobre un proyecto de origen y eligiendo **Sincronizar audio actualizado del proyecto de origen**.

---

## 2. Instalación de los scripts complementarios de REAPER

RTVS3 incluye ocho scripts nativos ReaScript en Lua:
- **`rtvs_reaper_return_audio.lua`**: Acción de un clic (`Alt+Shift+R`) para renderizar audio procesado de vuelta a la carpeta `Media/` de RTVS3 y notificar a RTVS3—compatible tanto con reemplazos 1:1 de Vista estándar como con reasignación de tiempos del Constructor de notas (no requiere extensiones de REAPER).
- **`rtvs_reaper_companion.lua`**: Acción de una sola tecla (`Alt+Shift+V`) para pegar la última selección copiada de RTVS3 en el cursor de edición de REAPER (respetando el modo Ripple Editing activo y manteniendo la sincronización automática en segundo plano).
- **`rtvs_reaper_auto_sync.lua`**: Acción opcional de activación/desactivación para iniciar o detener la sincronización automática en segundo plano (puede colocarse en una barra de herramientas de REAPER).
- **`rtvs_reaper_sync.lua`**: Acción manual puntual para actualizar inmediatamente todos los clips recortados o divididos en la línea de tiempo.
- **`rtvs_reaper_dock.lua`**: Panel acoplable opcional ReaImGui (`Alt+Shift+D`) dentro de REAPER para buscar, explorar, insertar segmentos, seguir el cabezal palabra por palabra y devolver audio procesado.
- **`rtvs_reaper_sync_dialogue.lua`**: Sincronización no destructiva de diálogo desde Constructor de notas hacia REAPER (`Alt+Shift+U`).
- **`rtvs_reaper_pull_editorial.lua`**: Exportación editorial de diálogo desde REAPER hacia Constructor de notas (`Alt+Shift+B`).
- **`rtvs_reaper_live_playhead.lua`**: Script en segundo plano opcional (`Alt+Shift+L`) para espejar el cabezal de reproducción y saltos por palabra.

### Paso 1: Instalar los scripts y atajos seguros desde RTVS3
1. **Cierra REAPER primero** (para que RTVS3 pueda registrar de forma segura las acciones y atajos predeterminados en `reaper-kb.ini`).
2. En RTVS3, ve a **Configuración > Preferencias...** (o presiona **Ctrl+P** / **Cmd+P** en macOS), o elige **REAPER Sync > Install REAPER Lua Scripts...** en el Constructor de notas.
3. Haz clic en **Editores externos de audio y video** en la barra lateral izquierda y luego en **Instalar scripts complementarios de REAPER...**.
4. RTVS3 copia los scripts al directorio de recursos de REAPER (`%APPDATA%\REAPER\Scripts\RTVS3` en Windows, `~/Library/Application Support/REAPER/Scripts/RTVS3` en macOS, `~/.config/REAPER/Scripts/RTVS3` en Linux), guarda una copia de respaldo (`reaper-kb.ini.rtvs3.bak`), registra las acciones en la Lista de acciones y asigna estos atajos predeterminados sin conflictos:
   - **`Alt+Shift+R`**: Render & Return Audio to RTVS (`rtvs_reaper_return_audio.lua`)
   - **`Alt+Shift+D`**: Open Transcript Dock (`rtvs_reaper_dock.lua`)
   - **`Alt+Shift+V`**: Paste Latest Clip (`rtvs_reaper_companion.lua`)
   - **`Alt+Shift+B`**: Pull Editorial Cut (`rtvs_reaper_pull_editorial.lua`)
   - **`Alt+Shift+U`**: Sync Dialogue Update (`rtvs_reaper_sync_dialogue.lua`)
   - **`Alt+Shift+L`**: Toggle Live Playhead Sync (`rtvs_reaper_live_playhead.lua`)
   *(RTVS3 nunca sobrescribe ningún atajo existente de REAPER ni asignaciones personalizadas. Si un atajo entra en conflicto, se deja sin asignar y se muestra en el resumen de instalación para que puedas asignarlo manualmente en REAPER).*

### Paso 2: Personalizar atajos o cargar scripts manualmente (Opcional)
Si REAPER estaba abierto durante la instalación o deseas cambiar algún atajo:
1. Abre **Cockos REAPER** y presiona `?` (**Actions > Show action list...**).
2. Busca `RTVS3` en el filtro (o haz clic en **New action... > Load ReaScript...** para cargar scripts manualmente desde `Scripts/RTVS3`).
3. Selecciona una acción, haz clic en **Add...** en **Shortcuts for selected action**, presiona la combinación deseada y haz clic en **OK**.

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

### Pegar en REAPER (compatible con Ripple Editing):
1. Cambia a REAPER.
2. Haz clic en la pista donde deseas colocar el clip y ubica tu cursor de edición.
   *(Si no hay ninguna pista seleccionada, el script complementario crea o dirige automáticamente el clip a una pista llamada `"RTVS3 Assemble"`).*
3. Presiona **`Alt+Shift+V`** (o tu atajo personalizado para `rtvs_reaper_companion.lua`).
4. El ítem multimedia aparece de inmediato en la línea de tiempo:
   - Alineado al rango exacto copiado desde RTVS3.
   - Respeta el modo activo de **Ripple Editing** en REAPER (**Desactivado** pega en el cursor; **Por pista** divide cualquier ítem bajo el cursor y desplaza los ítems posteriores de esa pista; **Todas las pistas** desplaza ítems y marcadores del proyecto en todas las pistas).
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

- **Mostrar integración de REAPER en menús y barras de herramientas**: Controla si se muestran las opciones específicas de REAPER (**Archivo > Enviar a REAPER**, **Herramientas > Sincronización REAPER** y las acciones de REAPER dentro del menú **DAW / NLE** del Constructor de notas). Desmárcalo si trabajas con otro DAW/NLE y prefieres ocultar los comandos de REAPER conservando las exportaciones `.fcpxml` y `.edl`.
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

1. En REAPER, presiona **`Alt+Shift+D`** (o ejecuta **`Script: RTVS3: Open Transcript Dock`**).
2. Acopla el panel flotante en cualquier zona de tu espacio de trabajo de REAPER (por ejemplo, junto al mezclador o debajo del panel de pistas).
3. **Funciones del panel acoplable**:
   - **Resaltado palabra por palabra en tiempo real y Follow Playhead**: Mientras REAPER reproduce o mueve el cabezal, el segmento activo se resalta en azul cielo y la palabra exacta que suena en ámbar. Mantén marcado **Follow Playhead** para desplazar automáticamente la línea activa a la vista.
   - **Jump con salto inmediato de reproducción**: Haz clic en **Jump** junto a cualquier nota o segmento para mover el cursor de edición de REAPER directamente a ese momento (funciona tanto en episodios completos como en montajes reordenados del Constructor de notas). Si REAPER está reproduciendo, la reproducción salta de inmediato a la nueva sección.
   - **Barra espaciadora para reproducir/pausar**: Presiona **Espacio** cuando el panel esté enfocado (fuera del cuadro de búsqueda) para iniciar o detener la reproducción en REAPER.
   - **Explorador de segmentos y búsqueda**: Filtra notas y líneas habladas en **Filter Stories & Transcript**, y haz clic en **Insert** para colocar cualquier cita en el cursor de edición de REAPER.
   - **Paste Copied Clip at Edit Cursor**: Botón de un clic para pegar tu última selección copiada con `Ctrl+C` desde RTVS3.
   - **Sync Trimmed Clips**: Actualiza manualmente las Item Notes, nombres de toma y marcadores de todos los clips RTVS3 en la línea de tiempo (ya se ejecuta automáticamente cada 0.5 segundos mientras el panel está abierto).
   - **Refresh Sidecar**: Recarga inmediatamente desde disco el índice de transcripción y el último clip copiado de RTVS3.
   - **Render & Return Audio to RTVS**: Botón de un clic para renderizar el audio procesado de vuelta a la carpeta `Media/` de tu proyecto y notificar a RTVS3.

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

### P: ¿Por qué el panel acoplable dice "ReaImGui extension is not installed" (o por qué no veo el menú Extensions en REAPER)?
- REAPER solo muestra el menú superior **Extensions** después de instalar una extensión nativa (como **ReaPack** o **ReaImGui**). Para usar el panel acoplable (`rtvs_reaper_dock.lua`), instala ReaPack, reinicia REAPER, ve a **Extensions > ReaPack > Browse packages**, instala `ReaImGui` y reinicia REAPER.
- Nota: Todos los demás scripts de RTVS3 —incluyendo **Render & Return Audio to RTVS (`Alt+Shift+R`)**, **Paste Latest Clip (`Alt+Shift+V`)**, **Pull Editorial Cut (`Alt+Shift+B`)**, **Sync Dialogue Update (`Alt+Shift+U`)** y **Live Playhead Sync (`Alt+Shift+L`)**— **no** requieren extensiones adicionales y funcionan de inmediato en cualquier instalación estándar de REAPER.

### P: ¿Puedo usar a la vez la integración con REAPER y el portapapeles universal WAV?
- Sí. Usa **Ctrl+C** para REAPER (y copiado normal de texto) y **Ctrl+Shift+C** cuando quieras un archivo WAV independiente para Audition, Premiere, Resolve o el Explorador de archivos.
