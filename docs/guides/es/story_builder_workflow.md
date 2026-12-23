# Constructor de notas (Story Builder) y edición en papel multiventana

**Constructor de notas (Story Builder)** es un espacio de trabajo dedicado dentro de **Radio & TV Segmenter (RTVS3)** para reporteros, productores y editores de pódcasts que arman una nueva pieza, crónica o informe a partir de múltiples entrevistas, grabaciones de campo y fuentes de audio. En lugar de mover clips a ciegas en una línea de tiempo tradicional, editas tu reportaje **editando directamente el texto de la transcripción**.

![Espacio de trabajo del Constructor de notas](../../images/story_builder_workspace.png)

---

## 1. Inicio de un proyecto del Constructor de notas

1. Selecciona **Archivo > Nuevo proyecto > Constructor de notas...** (o **Archivo > Nueva ventana > Constructor de notas...** si deseas mantener abierto tu proyecto de entrevista actual en una ventana paralela), o usa **Herramientas > Editar transcripción completa en Constructor de notas** (`Ctrl+Alt+E`) para enviar un episodio estándar completo predividido por locutores con **Divisores de nota / sección** insertados automáticamente en cada nota existente.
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

- **Corregir palabras vs. salto de párrafo vs. dividir audio**:
  - Selecciona cualquier palabra o frase y pulsa **`Alt+W`** (o clic derecho **Corregir palabra(s)...**) para corregir errores tipográficos sin dividir el clip ni alterar los tiempos del audio.
  - Pulsa **`Enter`** (o **`Shift+Enter`**) para insertar un **salto de párrafo manual** sin dividir el clip de audio subyacente.
  - Pulsa **`Ctrl+Enter`** cuando desees **Dividir clip de audio / Insertar narración** explícitamente para escribir una entradilla o puente entre dos clips.
- **Cortar clip (`Ctrl+X`), Eliminar (`Supr`), Reemplazar con silencio (`Shift+Supr`) y Silenciar clip (`Alt+M`)**:
  - Pulsa **`Ctrl+X`** (o clic derecho **Cortar / Cortar clip**) para copiar el texto con formato (listo para Word o Google Docs) junto con los metadatos de audio del clip mientras aplicas un corte suave o eliminas narración/silencio en un solo paso deshacible.
  - Pulsa **`Supr`** para aplicar un corte suave (no destructivo) en rizo, o **`Shift+Supr`** (`Ctrl+Shift+Supr` a nivel global) para reemplazar la selección por silencio de igual duración. Si activas **Mostrar cortes eliminados (tachado)** (`Ctrl+Alt+D`) en el menú **Visualización**, podrás restaurar cualquier corte individual en cualquier momento.
  - Pulsa **`Alt+M`** (o **`M`** en la línea de tiempo, o clic derecho **Silenciar clip**) para silenciar un clip de forma no destructiva en la vista previa y exportación manteniendo su espacio en la línea de tiempo (`[Muted]`).
- **Dividir en el cabezal (`S` / `Dividir`)**: Divide un clip en dos bloques independientes para reordenarlos o insertar narración entre ellos.
- **Reordenar clips (teclado y arrastre en la línea de tiempo)**:
  - Usa **`Alt+Arriba`** / **`Alt+Abajo`** (o clic derecho **Mover clip antes / después**) para mover el clip activo en la secuencia.
  - En la línea de tiempo, **arrastra la barra superior de etiqueta de cualquier clip** (o mantén **`Alt` y arrastra cualquier parte del clip**) para reordenarlo directamente; una guía vertical azul muestra el punto exacto de inserción (pulsa **`Esc`** para cancelar).
- **Espejo en vivo entre texto y forma de onda y navegación bidireccional**: Al seleccionar palabras en el guion se sombrea automáticamente el tramo exacto en la línea de tiempo, y al arrastrar una selección en la forma de onda se resaltan al instante las palabras correspondientes en el guion. Hacer clic en una **insignia de divisor de sección**, en un **clip** o en cualquier **punto de la forma de onda** salta y centra verticalmente la sección o palabra correspondiente en el editor de guion; a la inversa, hacer clic en un **encabezado de divisor de sección** en el guion sitúa el cabezal de la línea de tiempo en el inicio de esa sección.
- **Divisores de nota / sección**: Haz clic en **Añadir sección...** en la barra del Constructor de notas (o clic derecho **Insertar divisor de nota / sección...** en el guion) para insertar encabezados que agrupan los clips en notas distintas. Cada divisor aparece en la forma de onda como una línea vertical cian discontinua con su insignia clicable en la parte superior, y se transfiere automáticamente a **Regiones de REAPER**, **Capítulos MP3** y **Notas de Vista estándar** al aplanar o regresar desde REAPER (y se conserva al traer cambios con `Alt+Shift+B`).
- **Recortar bordes en la línea de tiempo (`Recortar audio...`)**: Arrastra los bordes de cualquier clip hacia adentro para recortar o hacia afuera para recuperar audio y texto circundante, o abre el recortador fino de forma de onda.
- **Insertar silencio / tono de sala**: Haz clic derecho en el guion y selecciona **Insertar silencio aquí** para añadir una pausa natural (`0.3s`, `0.5s`, `1.0s` o personalizada).
- **Indicadores de pausas largas y acortamiento automático**: Activa **Mostrar indicadores de pausas largas** (`Ctrl+Shift+P`) para detectar silencios incómodos dentro de una entrevista, y usa **Acortar todas las pausas largas...** (`Ctrl+Alt+P`) para compactarlos automáticamente en todo el reportaje.

---

## 4. Formato de guion, destacados y comentarios de producción

Prepara guiones listos para locución en cabina o revisión editorial directamente sobre tu ensamblaje:

![Formato y comentarios del Constructor de notas](../../images/story_builder_formatting_and_comments.png)

- **Formato enriquecido**: Aplica **Negrita (`Ctrl+B`)**, *Cursiva (`Ctrl+I`)*, Subrayado (`Ctrl+U`) y **Resaltado en colores** (paleta rápida desde el menú **Resaltar**) para distinguir locuciones en off, entradillas, cortes de voz y énfasis de lectura.
- **Panel lateral de comentarios (`Ctrl+Alt+C`)**: Selecciona cualquier frase para añadir **Notas de producción** (por ejemplo, indicaciones de música, verificación de datos o peticiones de edición). Los comentarios aparecen anclados al texto y se exportan intactos a Word y PDF.
- **Visualización personalizable (`Visualización`)**: Activa o desactiva **Mostrar marcadores de silencio**, **Mostrar cortes eliminados (tachado)**, **Mostrar tiempos de origen**, **Mostrar nombres de archivos fuente** (activado automáticamente en piezas con múltiples fuentes) y **Seguir cabezal de reproducción (`Ctrl+F12`)**.
- **Conteo de palabras y tiempos (`Ctrl+Shift+M`)**: Abre **Herramientas > Conteo de palabras y tiempos...** (o haz clic en el contador de la barra de estado mediante **Ver > Mostrar conteo de palabras**) para ver palabras habladas, narración escrita, tiempo estimado de lectura y duración exacta de la selección.

---

## 5. Previsualización de audio y pulido automático (Audio Polish)

Escucha el montaje completo de tu reportaje en tiempo real sin esperar una renderización externa:
- **Reproducir vista previa, bucle y navegación DAW**: Pulsa **`Ctrl+Espacio`** (o **`Espacio`** en la línea de tiempo) para reproducir/pausar, **`Shift+Espacio`** para **Audicionar edición** alrededor de un corte, y **`Ctrl+L`** para activar o desactivar la **Reproducción en bucle**. Salta entre puntos de edición con **`Alt+Izquierda`** / **`Alt+Derecha`**, ve al inicio o final del reportaje con **`Ctrl+Inicio`** / **`Ctrl+Fin`** (`Inicio` / `Fin` en la línea de tiempo), y ajusta el zoom al reportaje completo con **`Ctrl+Shift+0`** (`0` en la línea de tiempo). Todos los atajos pueden personalizarse en **Configuración > Personalizar atajos de teclado...** (**`F8`**).
- **Fundidos cruzados automáticos en cortes**: Activados de forma predeterminada (`15 ms` con curva suave de potencia constante) para evitar clics audibles en cada empalme; configurables en **Configuración > Preferencias... > Constructor de notas**.
- **Menú Pulido de audio (`Audio Polish`)**:
  - **Capturar muestra de tono de sala aquí**: Toma un breve fragmento de ambiente silencioso de tu grabación y activa **Usar relleno de tono de sala para pausas** para que los silencios insertados suenen naturales en lugar de un vacío digital artificial.
  - **Previsualizar nivelación LUFS objetivo**: Aplica nivelación automática **EBU R128** por clip en tiempo real para que entrevistas grabadas a distinto volumen suenen equilibradas (elige tu objetivo en **Sonoridad objetivo**, por ejemplo `-16 LUFS` para pódcast o `-23/-24 LUFS` para radio/TV).
  - **Volver a medir sonoridad de clips (EBU R128)**: Recalcula la medición de sonoridad de todos los clips si modificaste un archivo fuente.

---

## 6. Exportación desde el Constructor de notas

Haz clic en **Exportar...** (`Ctrl+E`) dentro del Constructor de notas para generar:
1. **Mezcla de audio (WAV / MP3)**: Mezcla continua con tus fundidos, **relleno de tono de sala** y **nivelación EBU R128 por clip** aplicados, con opción de **incrustar marcadores de capítulo MP3 (`CHAP`/`CTOC`)** generados a partir de tus Divisores de nota / sección (o clips reproducibles).
2. **Intercambio multipista para DAW / NLE**: Exporta sesiones **Cockos REAPER (`.rpp`)** (agrupadas por locutor o en pista única, con colores de locutor, marcadores de toma, Item Notes, etiquetas `[RTVS_CLIP_ID:...]` y destino de renderizado **FLAC de 24 bits sin pérdida** preconfigurado), **EDL** o **FCPXML** conservando las referencias a los archivos originales y márgenes (handles) para mezcla final en estudio.
   - Haz clic en **Enviar a REAPER** (`Ctrl+Shift+R`) en el encabezado del Constructor de notas (o abre el menú **`DAW / NLE`** para **Enviar a REAPER con opciones...**, **Sincronización avanzada de REAPER** — **Enviar actualización de diálogo a REAPER**, **Return Clip Edits Only to Story Builder (No Audio Render)** (`Alt+Shift+B`, deshacible con `Ctrl+Z`) y **Live Playhead Sync** — además de exportar directamente a **FCPXML** y **EDL**). Al terminar en REAPER, presiona **`Alt+Shift+R`** (**Render Processed Audio & Return to RTVS**) para volver a RTVS3 en primer plano con el cuadro **Devuelto desde REAPER** listo para abrir tu maestro en Vista estándar sin volver a transcribir. Si no usas REAPER, puedes desmarcar **Mostrar integración de REAPER en menús y barras de herramientas** en **Configuración > Preferencias... > Editores externos de audio y video**.
   - Los bloques de **Narración (sin grabar)** muestran su duración estimada y conteo de palabras en tiempo real (según el **Ritmo de lectura de narración (PPM)** de `60–300` en Preferencias) con tarjeta verde y barra lateral izquierda que también se conservan al copiar y pegar en Google Docs/Word o exportar a `.docx`.
   - En ventanas estrechas (pantallas 720p/768p o 150% DPI en modo lado a lado), las barras se ajustan automáticamente y el panel de fuentes se contrae por debajo de `900 px` para mantener legible el guion.
3. **Guiones listos para estudio (DOCX / PDF)**:
   - **Word (`.docx`)**: Conserva **negrita**, *cursiva*, subrayado, resaltados de color y **comentarios nativos de Word (OpenXML)**.
   - **PDF (`.pdf`)**: Incluye formato tipográfico completo y recuadros destacados de notas de producción en color ámbar.
