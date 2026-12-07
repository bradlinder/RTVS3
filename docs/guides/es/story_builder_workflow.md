# Constructor de notas (Story Builder) y edición en papel multiventana

**Constructor de notas (Story Builder)** es un espacio de trabajo dedicado dentro de **Radio & TV Segmenter (RTVS3)** para reporteros, productores y editores de pódcasts que arman una nueva pieza, crónica o informe a partir de múltiples entrevistas, grabaciones de campo y fuentes de audio. En lugar de mover clips a ciegas en una línea de tiempo tradicional, editas tu reportaje **editando directamente el texto de la transcripción**.

![Espacio de trabajo del Constructor de notas](../../images/story_builder_workspace.png)

---

## 1. Inicio de un proyecto del Constructor de notas

1. Selecciona **Archivo > Nuevo proyecto > Constructor de notas...** (o **Archivo > Nueva ventana > Constructor de notas...** si deseas mantener abierto tu proyecto de entrevista actual en una ventana paralela).
2. Guarda el nuevo ensamblaje como un archivo de proyecto `.rtvs` (RTVS3 reconoce automáticamente los proyectos del Constructor de notas y restaura tu bandeja de fuentes, guion, cortes suaves y configuración de pulido de audio al volver a abrirlo).

### Flujo de trabajo multiventana
RTVS3 admite **múltiples ventanas independientes** de forma simultánea:
- Mantén uno o más proyectos **Estándar** (entrevistas completas o programas grabados) abiertos en una ventana mientras armas tu reportaje en una ventana del **Constructor de notas**.
- Usa **Archivo > Nueva ventana** para abrir un segundo proyecto sin cerrar el actual.
- Puedes **copiar y pegar** citas de texto directamente desde cualquier proyecto estándar al guion del Constructor de notas: el audio subyacente y las marcas de tiempo palabra por palabra se transfieren automáticamente.

---

## 2. Uso de la bandeja de fuentes (Source Bin)

El panel izquierdo **Bandeja de fuentes** administra todos los proyectos fuente (`.rtvs`) que alimentan tu reportaje:
- Haz clic en **Añadir proyecto fuente...** para vincular una entrevista o episodio ya transcrito.
- Haz clic derecho sobre cualquier fuente en la bandeja para elegir:
  - **Importar segmentos marcados**: Añade únicamente las notas o fragmentos destacados del proyecto fuente al final de tu guion.
  - **Importar transcripción completa**: Inserta la transcripción completa para seleccionar citas libremente.
  - **Abrir proyecto fuente en nueva ventana**: Abre el proyecto original en paralelo para revisar contexto o volver a escuchar una entrevista.
  - **Quitar de la bandeja de fuentes**: Retira la fuente de la lista si ya no es necesaria.
- **Revinculación de medios (`Revincular medio...`)**: Si los archivos de audio originales se movieron a otra carpeta o disco, usa el botón de revinculación para apuntar al nuevo archivo sin perder ninguno de tus cortes.

---

## 3. Edición de audio desde el texto (cortes suaves, divisiones y pausas)

En el Constructor de notas, cada palabra está vinculada a sus milisegundos exactos en el audio original:

- **Cortar selección (`Supr` / `Cortar selección`)**: Selecciona palabras, muletillas o frases enteras y córtalas. Los cortes son **no destructivos** (cortes suaves): si activas **Mostrar cortes eliminados (tachado)** en el menú **Visualización**, el texto eliminado sigue visible en gris tachado y puedes restaurarlo en cualquier momento.
- **Dividir en el cabezal (`S` / `Dividir`)**: Divide un clip en dos bloques independientes para reordenarlos o insertar narración entre ellos.
- **Reordenar clips (`Subir` / `Bajar` o arrastrar)**: Mueve bloques de declaraciones o intervenciones de locutores hacia arriba o hacia abajo en el guion; el audio previsualizado se actualiza al instante.
- **Recortar audio (`Recortar audio...`)**: Abre el recortador fino de forma de onda del clip seleccionado para ajustar con precisión los bordes de entrada y salida (ideal para respiraciones o inicios bruscos).
- **Insertar silencio / tono de sala**: Haz clic derecho en el guion y selecciona **Insertar silencio aquí** para añadir una pausa natural (`0.3s`, `0.5s`, `1.0s` o personalizada).
- **Indicadores de pausas largas y acortamiento automático**: Activa **Mostrar indicadores de pausas largas** para detectar silencios incómodos dentro de una entrevista, y usa **Acortar todas las pausas largas...** para compactarlos automáticamente en todo el reportaje.

---

## 4. Formato de guion, destacados y comentarios de producción

Prepara guiones listos para locución en cabina o revisión editorial directamente sobre tu ensamblaje:

![Formato y comentarios del Constructor de notas](../../images/story_builder_formatting_and_comments.png)

- **Formato enriquecido**: Aplica **Negrita (`Ctrl+B`)**, *Cursiva (`Ctrl+I`)*, Subrayado (`Ctrl+U`) y **Resaltado en colores** (paleta rápida desde el menú **Resaltar**) para distinguir locuciones en off, entradillas, cortes de voz y énfasis de lectura.
- **Panel lateral de comentarios (`Ctrl+Alt+C`)**: Selecciona cualquier frase para añadir **Notas de producción** (por ejemplo, indicaciones de música, verificación de datos o peticiones de edición). Los comentarios aparecen anclados al texto y se exportan intactos a Word y PDF.
- **Visualización personalizable (`Visualización`)**: Activa o desactiva **Mostrar marcadores de silencio**, **Mostrar cortes eliminados (tachado)**, **Mostrar tiempos de origen** y **Seguir cabezal de reproducción (`Ctrl+F12`)**.

---

## 5. Previsualización de audio y pulido automático (Audio Polish)

Escucha el montaje completo de tu reportaje en tiempo real sin esperar una renderización externa:
- **Reproducir vista previa / Detener / Audicionar edición**: Escucha transiciones exactas alrededor de un corte (*Audicionar edición* reproduce unos segundos antes y después de la unión para comprobar que el empalme suena natural).
- **Menú Pulido de audio (`Audio Polish`)**:
  - **Capturar muestra de tono de sala aquí**: Toma un breve fragmento de ambiente silencioso de tu grabación y activa **Usar relleno de tono de sala para pausas** para que los silencios insertados suenen naturales en lugar de un vacío digital artificial.
  - **Previsualizar nivelación LUFS objetivo**: Aplica nivelación automática **EBU R128** por clip en tiempo real para que entrevistas grabadas a distinto volumen suenen equilibradas (elige tu objetivo en **Sonoridad objetivo**, por ejemplo `-16 LUFS` para pódcast o `-23/-24 LUFS` para radio/TV).
  - **Volver a medir sonoridad de clips (EBU R128)**: Recalcula la medición de sonoridad de todos los clips si modificaste un archivo fuente.

---

## 6. Exportación desde el Constructor de notas

Haz clic en **Exportar...** (`Ctrl+E`) dentro del Constructor de notas para generar:
1. **Corte preliminar de audio (WAV / MP3)**: Mezcla continua con tus fundidos, **relleno de tono de sala** y **nivelación EBU R128 por clip** aplicados, con opción de **incrustar marcadores de capítulo MP3 (`CHAP`/`CTOC`)** alineados con los clips reproducibles.
2. **Intercambio multipista para DAW / NLE**: Exporta sesiones **Cockos REAPER (`.rpp`)** (agrupadas por locutor o en pista única, con colores de locutor, marcadores de toma, Item Notes y etiquetas `[RTVS_CLIP_ID:...]`), **EDL** o **FCPXML** conservando las referencias a los archivos originales y márgenes (handles) para mezcla final en estudio.
   - Usa **Enviar a REAPER** (`Ctrl+Shift+R`) en el encabezado del Constructor de notas para elegir distribución de pistas, colores, marcadores y ruta del `.rpp`, o abre el menú **REAPER Sync** para **Push Dialogue Update to REAPER**, **Pull Editorial Cut from REAPER** (deshacible con `Ctrl+Z`) y **Live Playhead Sync (REAPER Companion)**.
   - En ventanas estrechas (pantallas 720p/768p o 150% DPI en modo lado a lado), las barras se ajustan automáticamente y el panel de fuentes se contrae por debajo de `900 px` para mantener legible el guion.
3. **Guiones listos para estudio (DOCX / PDF)**:
   - **Word (`.docx`)**: Conserva **negrita**, *cursiva*, subrayado, resaltados de color y **comentarios nativos de Word (OpenXML)**.
   - **PDF (`.pdf`)**: Incluye formato tipográfico completo y recuadros destacados de notas de producción en color ámbar.
