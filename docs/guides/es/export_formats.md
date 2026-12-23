# Guía de formatos de exportación e integración con DAW

Radio & TV Segmenter ofrece un **Centro de exportación unificado** (`Ctrl+E` o `Archivo > Exportar y publicar...`) compatible con cortes de audio para emisión, informes y guiones en documentos, líneas de tiempo para estaciones de trabajo de audio digital (DAW) y formatos de intercambio para editores de video.

![Cuadro de diálogo de exportación unificado](../../images/unified_export_dialog.png)

---

## 1. Resumen de destinos de exportación

En la parte superior del Centro de exportación unificado, usa la barra compacta de una sola fila **Exportar a:** (con **⇅ Reordenar…** a la derecha) para cambiar de destino, y el selector en línea **Alcance de exportación:** justo debajo:
1. **Archivos locales (Medios y transcripciones)**: Cortes de audio divididos, hojas de guion en Word/PDF, subtítulos y listas de capítulos guardados directamente en disco.
2. **Borrador de WordPress**: Borradores de entradas multisegmento con reproductores de audio Gutenberg, taxonomías/autores, incrustaciones responsivas de video de YouTube y actualización selectiva de entradas existentes (**Publicación completa**, **Actualizar solo la transcripción** o **Actualizar solo el audio**).
3. **Intercambio de línea de tiempo y DAW**: Secuencias multipista no destructivas para estaciones de trabajo de audio digital y editores no lineales (NLE).
4. **Publicador de video de YouTube**: Paquetes de exportación asistida sin autenticación (MP4, miniatura, subtítulos y capítulos copiados al portapapeles para YouTube Studio).

### Alcance de exportación, selección personalizada y perfiles de programa
Usa el selector en línea **Alcance de exportación:** para exportar **Selección personalizada**, **Todos los segmentos**, **Episodio completo** o **Episodio completo y todos los segmentos**. Al elegir **Selección personalizada** aparece la barra lateral **Elementos a exportar:** a la izquierda (**Episodio completo** más cada segmento, con botones **Seleccionar todo** y **Limpiar**) para combinar libremente el episodio completo con cualquier subconjunto de segmentos en los cuatro destinos.

Si produces varios programas, usa el selector en línea **Perfil de programa:** (y el botón **Administrar...**) en la barra superior del Centro de exportación—o configura perfiles en **Configuración > Preferencias... > Perfiles de programa**—para cambiar de programa con un clic. Todos los campos salvo el nombre son opcionales: los campos en blanco (*Dejar sin cambios*) nunca sobrescriben presentadores rotativos ni metadatos propios del episodio.

---

## 2. Cortes de audio divididos con fundidos en tiempo real

En **Archivos locales (Medios y transcripciones)**, exporta cada segmento detectado como un archivo de audio independiente para sindicación, pódcast o archivo:
- **Formatos**: MP3 (tasa de bits configurable), WAV (sin pérdida de 16/24 bits), FLAC, M4A, OGG.
- **Sonoridad y fundidos de audio**: Renderiza automáticamente las curvas de fundido de entrada y salida definidas por el usuario (*Lineal*, *Curva en S*, *Logarítmica* o *Exponencial* — configurables como predeterminadas en **Configuración > Preferencias... > Reproducción y línea de tiempo**) en cada corte, y se combina con **Herramientas > Normalizar sonoridad de audio...** (**Ctrl+Alt+N**) o el ajuste automático EBU R128 en **Preferencias > Configuración de audio**.
- **Metadatos ID3**: Incrusta automáticamente título del episodio, artista, año, número de pista y carátula en los archivos MP3 y FLAC exportados (también editable de forma independiente mediante **Ctrl+Shift+I**).
- **Patrones de nomenclatura**: Nombra archivos automáticamente a partir de los títulos de segmento, números de episodio y fechas (por ejemplo, `2026-11-04_Segment01_EnergyGrid.mp3`).

---

## 3. Exportación de documentos e informes

Comparte transcripciones y escaletas con el equipo editorial y productores:
- **Microsoft Word (.docx)**: Documentos con estilo, encabezados, marcas de tiempo, etiquetas de locutor y bloques de extractos por segmento.
- **Adobe PDF (.pdf)**: Hojas de emisión de alta resolución con alineación exacta de códigos de tiempo y etiquetas de locutor.
- **Texto plano (.txt)**: Transcripciones limpias con encabezados de locutor, marcas de tiempo y notas editoriales opcionales.
- **Lista de pistas / Capítulos de YouTube (.txt)**: Listas de capítulos con marcas de tiempo listas para descripciones de YouTube (también accesibles al instante mediante **Ctrl+Shift+Y**).
- **Subtítulos (.srt, .vtt)**: Archivos de subtítulos SubRip y WebVTT sincronizados con etiquetas de locutor para YouTube, Vimeo y reproductores de video.
- **Hoja CUE Red Book (.cue)**: Archivos de índice para automatización de emisión (disponibles en Intercambio de línea de tiempo y DAW).

---

## 4. Líneas de tiempo para DAW y editores de video

Selecciona **Intercambio de línea de tiempo y DAW** o utiliza los puentes de portapapeles en vivo de RTVS3 para montar y editar en estaciones profesionales y NLE:

### Puente en vivo en tiempo real para REAPER y DAW (Recomendado)
En lugar de exportar archivos manualmente, puedes copiar selecciones directamente desde RTVS3 hacia tu DAW:
- **Puente complementario en vivo para Cockos REAPER**:
  - Presiona el atajo estándar **Ctrl+C** sobre cualquier selección de transcripción o línea de tiempo en RTVS3.
  - En REAPER, ejecuta `Script: rtvs_reaper_companion.lua` (asignable a un atajo de teclado) para pegar el clip inmediatamente en el cursor de edición.
  - Ofrece referencia sin pérdida con precisión de muestra al archivo maestro, transcripción literal en **Notas del ítem (Item Notes)**, codificación de color por locutor, fundidos no destructivos, marcadores de toma configurables y sincronización automática de la transcripción cuando recortas o divides clips en REAPER.
  - Incluye un panel acoplable opcional ReaImGui (`rtvs_reaper_dock.lua`) para buscar e insertar citas en vivo dentro de REAPER.
  - Consulta la **[Guía del puente en vivo para REAPER y DAW](reaper_and_daw_integration.md)** para instrucciones detalladas paso a paso.
- **Portapapeles universal de audio para otros DAW (Audition, Premiere, DaVinci Resolve)**:
  - Activa **Habilitar renderizado de clips WAV (Ctrl+Shift+C) para DAWs distintos de REAPER** en **Configuración > Preferencias... > Editores externos de audio y video**.
  - Presiona **Ctrl+Shift+C** (o haz clic derecho y elige **Copiar como clip de audio**) para colocar un fragmento WAV sin compresión en el portapapeles de archivos del sistema operativo, permitiendo pegarlo directamente con **Ctrl+V** en Adobe Audition, Premiere Pro, DaVinci Resolve y Pro Tools.

### Exportación de archivos de línea de tiempo:
- **Proyecto de Cockos REAPER (.rpp)**:
  - Genera archivos completos de proyecto REAPER con cada segmento organizado en pistas o regiones codificadas por color, con marcadores de toma y controles nativos de fundido de REAPER.
- **Final Cut Pro 7 XML (.xml) y Final Cut Pro X (.fcpxml)**:
  - Exporta secuencias de línea de tiempo compatibles con Final Cut Pro y Adobe Premiere Pro con marcadores, clips divididos y canales de audio sincronizados.
- **AAF universal (.aaf)**:
  - Intercambio profesional para NLE/DAW compatible con Avid Media Composer, Pro Tools y DaVinci Resolve.
- **Magix Samplitude EDL (.edl v1.5) y Hindenburg (.nhx)**:
  - Formatos de intercambio multipista y de periodismo radiofónico profesional.
- **Etiquetas de Audacity (.txt), Red Book CUE (.cue) y CSV de códigos de tiempo (.csv)**:
  - Etiquetas de región, índices de CD/emisión y tablas de automatización con archivos opcionales de subtítulos **SubRip (.srt)** / **WebVTT (.vtt)**.

---

## 5. Perfiles de programa unificados, metadatos de emisión, capítulos MP3 y Constructor de notas

- **Perfiles de programa unificados (`show_profiles.json`)**: En **Configuración > Preferencias... > Perfiles de programa** (o mediante **Perfil de programa > Administrar...** en el Centro de exportación), agrupa valores predeterminados opcionales por programa —**Calidad MP3**, **Incrustar capítulos MP3**, un **Preajuste ID3 por programa** (con carátula) y valores predeterminados de **WordPress** (categorías, etiquetas predeterminadas, autores, modo episodio de pódcast y canal de pódcast)— bajo un único perfil seleccionable. También puedes definir un perfil predeterminado al inicio que completa suavemente los campos vacíos sin sobrescribir cambios manuales.
- **Preajustes reutilizables de ID3 por programa**: En el **Editor de etiquetas ID3** (`Ctrl+Shift+I`), guarda metadatos recurrentes de tu emisora o programa (*Artista/Presentador*, *Álbum/Programa*, *Género*, *Emisora/Indicativo*, *Compositor*, *Comentarios* y *Carátula*, optimizada automáticamente) como preajustes reutilizables (`id3_presets.json`). Al aplicar un preajuste se rellenan los campos del programa conservando *Título*, *Año* y *Pista* de cada episodio.
- **Marcadores de capítulo MP3 incrustados (`CHAP` / `CTOC`)**: Activa **Incrustar capítulos MP3** al exportar el episodio completo en MP3 desde la Vista estándar (a partir de los límites de notas detectadas) o cortes preliminares MP3 del Constructor de notas (a partir de los divisores de sección o clips reproducibles) para que los reproductores de pódcast muestren navegación clicable por capítulos.
- **Guiones con formato y cortes preliminares del Constructor de notas**: El Constructor de notas exporta **WAV/MP3** con **Relleno de tono de sala** y **nivelación EBU R128 por clip**, multipista **REAPER (`.rpp`) / EDL / FCPXML**, y documentos listos para estudio en **DOCX** (con **Negrita**, *Cursiva*, Subrayado, **Resaltado** de color y comentarios nativos OpenXML de Word) y **PDF** (con formato de énfasis y recuadros ámbar de Notas de producción).
