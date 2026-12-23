# Primeros pasos y flujo de trabajo esencial

**Radio & TV Segmenter (RTVS3)** optimiza todo el proceso de producción para emisoras, pódcasts y periodistas audiovisuales: desde la ingesta de archivos multimedia hasta la transcripción con IA, la identificación de locutores, la segmentación de notas y la publicación en WordPress, YouTube o estaciones de trabajo de audio digital (DAW).

---

## 1. Carga de archivos multimedia o proyectos

Puedes comenzar una sesión de cuatro maneras:
1. **Abrir archivo multimedia (`Ctrl+O`)**: Selecciona **Archivo > Abrir > Archivo multimedia...** (o arrastra y suelta un archivo `.mp3`, `.wav`, `.mp4`, `.mkv`, `.mov` o `.m4a` directamente sobre la ventana principal).
2. **Abrir documento (`Ctrl+Alt+O`)**: Selecciona **Archivo > Abrir > Documento...** para importar un guion o transcripción `.docx` o `.txt` existente sin archivo multimedia adjunto.
3. **Abrir episodio remoto (`Archivo > Abrir >`)**:
   - **Importar episodio de YouTube...** (`Ctrl+Alt+Y`): Pega la URL de cualquier video público o no listado de YouTube para descargarlo y almacenarlo localmente con su miniatura, título y metadatos de descripción, e inicia el proyecto listo para transcribir.
   - **Abrir episodio existente de WordPress...**: Con el complemento de WordPress configurado, busca y abre un episodio de pódcast o video ya publicado (incluidos programas con enlaces de YouTube incrustados o adjuntos MP3 de Castos/RSS) para añadir transcripciones o crear notas individuales.
   - Usa **Herramientas > Mantenimiento de medios y caché > Administrar medios remotos en caché...** para inspeccionar, abrir o eliminar archivos remotos descargados y liberar espacio en disco.
4. **Abrir proyecto guardado (`Ctrl+Shift+O`)**: Selecciona **Archivo > Abrir > Proyecto...** para cargar cualquier archivo de proyecto `.rtvs` o archivo empaquetado `.zip` con sus transcripciones, locutores y límites de segmentos intactos.

> **Almacenamiento en caché de medios remotos y recuperación:** Los archivos importados desde YouTube o WordPress se guardan automáticamente en la carpeta de caché local de medios remotos (configurable en **Configuración > Preferencias... > Rutas de almacenamiento**). Si eliminas un archivo en caché más adelante para liberar espacio, el proyecto conserva la URL original para volver a descargarlo mediante **Archivo > Abrir > Volver a descargar medio de origen archivado...**.

---

## 2. Ejecución de la canalización de procesamiento con IA

Una vez cargado el archivo multimedia, ejecuta los módulos de IA individualmente o de forma secuencial desde el menú **Herramientas** (o la barra superior):

- **Transcribir audio (`Ctrl+Shift+T`)**: Genera una transcripción precisa con marcas de tiempo palabra por palabra usando los motores **Parakeet** (ultrarrápido en CPU/GPU) o **Whisper** (soporte multilingüe con detección automática de idioma).
- **Detectar locutores (`Ctrl+Shift+D`)**: Identifica automáticamente los cambios de locutor (*Locutor 1*, *Locutor 2*, etc.) y aplica los perfiles de voz conocidos de tu biblioteca de emisora.
- **Detectar segmentos / notas (`Ctrl+Alt+D`)**: Analiza los cambios temáticos, pausas y estructura de bloques para dividir automáticamente un programa largo en notas o segmentos individuales.
- **Procesamiento multietapa (`Ctrl+Alt+M`)**: Ejecuta **Transcribir -> Detectar locutores -> Detectar segmentos** de manera desatendida en un solo paso.
- **Traducir (`Ctrl+Shift+L`)**: Traduce la transcripción completa entre idiomas (por ejemplo, español <-> inglés) manteniendo la alineación temporal exacta y la vista bilingüe dividida.

> **Nota sobre idioma de la interfaz vs. idioma de transcripción y traducción:** Cambiar el idioma de la interfaz en **Configuración > Idioma / Language** (o en **Preferencias > General**) traduce únicamente los menús, cuadros de diálogo y guías de usuario. Nunca modifica ni sobreescribe el idioma de origen de tu transcripción ni el idioma de traducción predeterminado: quienes usan la interfaz en español pueden seguir transcribiendo programas en inglés, y viceversa.

---

## 3. Revisión de la línea de tiempo y reproducción

La línea de tiempo interactiva superior sincroniza tu forma de onda de audio, miniaturas de video y marcadores de segmentos con el texto de la transcripción:

- **Reproducir / Pausar**: Presiona **Barra espaciadora** (fuera del modo de edición de texto) o **Ctrl+Espacio** (global, incluso mientras editas texto).
- **Retroceder / Avanzar rápido**: Usa **Ctrl+Izquierda** / **Ctrl+Derecha** (saltos cortos) o **Ctrl+Shift+Izquierda** / **Ctrl+Shift+Derecha** (saltos largos).
- **Velocidad de reproducción**: Ajusta entre `0.5x` y `2.5x` desde el selector de velocidad o con **Ctrl+[** y **Ctrl+]** manteniendo el tono natural de la voz.
- **Navegación por clic en palabras**: Haz clic en cualquier palabra de la transcripción para mover instantáneamente el cabezal de reproducción a ese segundo exacto.
- **Zoom de forma de onda**: Usa **Ctrl + rueda del ratón** (**Cmd + rueda** en macOS) o **Ctrl+=** / **Ctrl+-** para acercar hasta 300x y ajustar cortes con precisión de milisegundos.
- **Desplazamiento automático (`Ctrl+F12`)**: Activa o desactiva el seguimiento automático del texto durante la reproducción.
- **Menú contextual en la línea de tiempo**: Haz clic derecho sobre la forma de onda para acceder a las acciones del segmento o a **Regenerar forma de onda** y **Regenerar miniaturas de video** con opciones de densidad.

---

## 4. Edición de transcripciones, locutores y perfiles de voz

### Edición del texto y corrección ortográfica
- Activa el **Modo de edición de transcripción (`F2`)** para corregir palabras mal transcritas, puntuación o párrafos directamente en el editor sin perder las marcas de tiempo subyacentes.
- **Corrección ortográfica sin conexión**: Las palabras desconocidas se subrayan automáticamente; haz clic derecho para ver sugerencias, ignorar una palabra o añadir términos locales y nombres propios a tu diccionario personalizado (**Configuración > Glosario y vocabulario personalizado...**).
- **Buscar y reemplazar (`Ctrl+F` / `Ctrl+H`)**: Busca y sustituye términos en toda la transcripción con soporte para coincidencias exactas y sensibilidad a mayúsculas/minúsculas.
- **Anotaciones y comentarios (`Ctrl+Alt+M` / `Ctrl+Alt+C`)**: Selecciona texto y añade notas de producción o recordatorios editoriales visibles en el panel lateral de **Comentarios**.

### Gestión de locutores y perfiles de voz
- **Renombrar locutor**: Haz clic derecho sobre cualquier encabezado de locutor (por ejemplo, `SPEAKER_01`) para asignarle su nombre real (por ejemplo, `Presentador` o `María López`) en todo el episodio o solo en ese turno.
- **Herramientas de perfil de voz (`Herramientas > Herramientas de perfil de voz`)**:
  - **Enseñar / Coincidir voz en el proyecto...**: Usa un fragmento limpio de un locutor para reasignar automáticamente todas sus intervenciones en el episodio actual.
  - **Establecer como perfil de referencia para nuevo locutor...**: Guarda la huella vocal en tu biblioteca persistente de emisora para que futuros programas reconozcan automáticamente al presentador o reportero. La coincidencia se realiza a nivel de grupo de locutor para que las frases finales cortas dentro de un turno continuo conserven siempre el nombre correcto.
  - **Refinar turnos de diálogo rápido (Clasificador A/B)...**: Mejora la precisión en entrevistas rápidas o debates con superposición de voces.
  - **Administrar locutores y grupos de detección (`Ctrl+Alt+S`)** y **Administrar perfiles de voz...**: Fusiona locutores duplicados, personaliza colores de identificación o elimina perfiles obsoletos.

---

## 5. Creación, ajuste y perfeccionamiento de segmentos / notas

- **Marcar inicio y fin de segmento**: En la línea de tiempo o desde la selección en la transcripción, crea nuevos bloques de notas, arrastra los bordes izquierdo/derecho en la línea de tiempo para ajustar los puntos de entrada/salida con precisión y edita el título de cada segmento.
- **Fundidos de entrada y salida de audio (`Configurar fundidos de audio...`)**: Aplica curvas de fundido no destructivas (*Lineal*, *Curva en S*, *Logarítmica* o *Exponencial*) a cada segmento o define valores predeterminados en **Configuración > Preferencias... > Reproducción y línea de tiempo**.
- **Normalización de sonoridad (`Ctrl+Alt+N`)**: Abre **Herramientas > Normalizar sonoridad de audio...** para medir el nivel integrado (LUFS) y el pico real (dBTP) y normalizar tu audio conforme a estándares de emisión (**EBU R128 -23 LUFS**, **ATSC A/85 -24 LUFS** o **Pódcast -16 LUFS**).

---

## 6. Guardado, procesamiento por lotes y exportación

- **Guardar proyecto (`Ctrl+S`)**: Guarda el archivo `.rtvs` de forma atómica y segura, con copias de respaldo periódicas configurables.
- **Procesamiento por lotes (`Ctrl+Shift+B`)**: Selecciona **Herramientas > Procesamiento por lotes...** para poner en cola múltiples programas completos y procesarlos automáticamente durante la noche.
- **Centro de exportación unificado y Perfiles de programa (`Ctrl+E`)**: Abre **Archivo > Exportar y publicar...** para exportar cortes de audio individuales, documentos Word/PDF, subtítulos `.srt`/`.vtt`, capítulos de YouTube, borradores de WordPress o líneas de tiempo para DAWs (REAPER, Premiere Pro, Audition, DaVinci Resolve). Si produces varios programas, configura **Configuración > Preferencias... > Perfiles de programa** (o usa el selector **Perfil de programa:** en el Centro de exportación) para aplicar valores predeterminados opcionales de MP3, ID3 y WordPress en un clic sin sobrescribir presentadores rotativos ni metadatos del episodio.
- **Constructor de notas (Story Builder)**: Selecciona **Archivo > Nuevo proyecto > Constructor de notas...** para combinar fragmentos de múltiples proyectos fuente en una nueva pieza informativa o reportaje editado desde el texto.
- **Conteo de palabras y tiempos (`Ctrl+Shift+M`)**: Abre **Herramientas > Conteo de palabras y tiempos...** (o haz clic en el contador de la barra de estado mediante **Ver > Mostrar conteo de palabras**) para ver el total de palabras, el tiempo estimado de lectura y la duración exacta de cualquier selección tanto en la vista estándar como en el Constructor de notas.
- **Respaldo de configuración, restablecimiento y mantenimiento**:
  - **Respaldar configuración... (`Configuración > Respaldar y restaurar configuración...`)**: Exporta o restaura un archivo `.rtvs-settings` que incluye **Preferencias**, **Atajos de teclado**, **Reglas de glosario**, **Estado de complementos**, **Perfiles de voz de la emisora**, **Preajustes ID3 por programa** (con carátula incrustada) y **Perfiles de programa** —ideal para migrar a otro equipo (las rutas locales inexistentes se omiten automáticamente al restaurar).
  - **Restaurar valores predeterminados (`Configuración > Preferencias... > Restaurar valores predeterminados...`)**: Restablece categorías concretas (incluido el tema/idioma de interfaz, los canales de pódcast en caché de WordPress o la selección de perfil de programa predeterminado) sin borrar tus perfiles o preajustes guardados.
  - **Caché, atajos y diagnóstico**: Libera formas de onda, audio normalizado temporal y cachés en **Herramientas > Mantenimiento de medios y caché > Limpiar caché temporal...**, gestiona descargas remotas en **Herramientas > Mantenimiento de medios y caché > Administrar medios remotos en caché...**, personaliza atajos en **Configuración > Personalizar atajos de teclado...** (**`F8`**), o abre registros y herramientas de diagnóstico en **Ayuda > Diagnóstico y registros**.
