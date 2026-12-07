# Programas de video y publicación en YouTube + WordPress

Esta guía recorre de principio a fin el flujo de trabajo recomendado para emisoras de televisión, videopódcasts y noticieros en línea que graban programas en video, los publican en YouTube y acompañan cada emisión con entradas individuales con transcripción y reproductor 16:9 en WordPress.

---

## 1. Preparación e ingesta del programa de video

1. **Carga tu archivo de video**: Arrastra un archivo `.mp4`, `.mov`, `.mkv` o `.webm` a RTVS3 (o usa **Archivo > Abrir > Archivo multimedia...** / `Ctrl+O`), o importa un video ya subido mediante **Archivo > Abrir > Importar episodio de YouTube...**.
2. **Ventana de vista previa de video y miniaturas en línea de tiempo**:
   - Activa **Ver > Línea de tiempo > Ventana de vista previa de video** para ver el fotograma exacto mientras navegas por el texto o la forma de onda.
   - Activa **Ver > Línea de tiempo > Mostrar miniaturas de video** para ver una tira visual de fotogramas sobre la línea de tiempo (puedes ajustar su densidad haciendo clic derecho sobre la línea de tiempo y eligiendo **Regenerar miniaturas de video**).
3. **Ejecuta el procesamiento con IA (`Ctrl+R`, Herramientas > Procesamiento multietapa...)**: Transcribe el programa, identifica a los locutores y detecta automáticamente los bloques de noticias o entrevistas.
4. **Revisa los límites y títulos**: Ajusta los bordes de cada nota en la línea de tiempo para asegurar cortes limpios y escribe titulares claros (estos títulos se reutilizarán automáticamente como capítulos de YouTube y titulares de entradas de WordPress).

---

## 2. Paso a paso: Publicación coordinada en YouTube y WordPress

### Paso 1: Sube el programa completo a YouTube (o prepáralo en modo No listado / Programado)
- Si aún no subiste el video a YouTube, usa el destino **YouTube Video Publisher** dentro de **Archivo > Exportar y publicar...** (`Ctrl+E`) para generar el archivo `.mp4`, los subtítulos `.srt`/`.vtt` y copiar los **Capítulos de YouTube** al portapapeles.
- Sube el video completo a YouTube Studio (puede estar como **No listado** o **Programado** mientras preparas las entradas en WordPress) y copia su enlace de YouTube.

### Paso 2: Abre el Centro de exportación unificado en destino WordPress
1. Presiona **Ctrl+E** (o ve a **Archivo > Exportar y publicar...**) y elige **WordPress Draft Post**.
2. En **Alcance de exportación**, selecciona **Episodio completo y todos los segmentos** (o **Selección personalizada** si solo publicarás ciertas notas).

### Paso 3: Vincula la URL de YouTube y configura la pestaña Medios
![Pestaña de medios de WordPress](../../images/wordpress_export_media_tab.png)

1. Pega el enlace de YouTube del programa completo en el campo **URL de YouTube**.
2. RTVS3 extrae automáticamente el ID de video de 11 caracteres y calcula los segundos exactos de inicio (`start`) y fin (`end`) para cada segmento.
3. Marca **Detener video al finalizar la nota** si deseas que el reproductor se detenga automáticamente al terminar cada nota individual en lugar de continuar con el siguiente tema.
4. Elige la ubicación del reproductor (**Arriba de la transcripción** o **Abajo de la transcripción**).

### Paso 4: Selecciona imágenes destacadas (fotogramas del video o miniatura de YouTube)
En la misma pestaña **Medios**, asigna una imagen destacada única para cada nota:
- **Fotograma del video en el inicio del segmento** (o elige un segundo específico dentro del segmento): RTVS3 extrae un fotograma limpio en alta resolución del archivo de video local y lo sube a WordPress.
- **Miniatura predeterminada de YouTube**: Descarga y adjunta automáticamente la miniatura principal del video de YouTube.
- **Imagen personalizada**: Selecciona una gráfica o portada de estudio desde tu disco.

### Paso 5: Verifica las insignias en la lista de entradas
![Insignias en la lista de entradas de WordPress](../../images/wordpress_posts_list_badges.png)

En la lista izquierda **Entradas a exportar:**, cada elemento muestra prefijos compactos después del nombre del segmento:
- **`[YT]`**: Enlace incrustado de YouTube activo con desplazamientos de tiempo.
- **`[Pod]`**: Entrada configurada como episodio de pódcast con etiquetas de audio.
- **`[A]`**: Se subirá un corte de audio MP3 a la biblioteca de medios de WordPress.
- **`[Img]`**: Se adjuntará una imagen destacada (miniatura de YouTube, fotograma de video o imagen personalizada).
- **Ejemplo**: `Nota 1 [YT, Img]: Manifestantes solicitan mayor presupuesto...`
- Arrastra el divisor entre la lista de entradas y las pestañas de edición para ampliar la barra lateral según necesites.
- Pasa el cursor sobre cualquier entrada para consultar un resumen emergente con marcas de tiempo exactas, autores, categorías y opciones de incrustación.

### Paso 6: Exporta a WordPress
Haz clic en **Exportar a borradores de WordPress...**. RTVS3 se autentica mediante la API REST de WordPress y crea las entradas en borrador (o programadas) para todos los segmentos seleccionados.

---

## 3. Referencia de compatibilidad de URLs de YouTube

RTVS3 reconoce automáticamente los IDs de video y tiempos en todos los formatos estándar de YouTube:

| Formato de enlace | Ejemplo de entrada | ID de video reconocido |
| :--- | :--- | :--- |
| **Watch estándar** | `https://www.youtube.com/watch?v=dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Enlace corto** | `https://youtu.be/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Enlace incrustado** | `https://www.youtube.com/embed/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Transmisión en vivo** | `https://www.youtube.com/live/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **YouTube Short** | `https://www.youtube.com/shorts/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Edición en Studio** | `https://studio.youtube.com/video/dQw4w9WgXcQ/edit` | `dQw4w9WgXcQ` |
| **Enlace con tiempo previo** | `https://youtu.be/dQw4w9WgXcQ?t=2m5s` | `dQw4w9WgXcQ` *(desplazamiento inicial calculado)* |
| **ID puro de 11 caracteres** | `dQw4w9WgXcQ` | `dQw4w9WgXcQ` |

---

## 4. Reproductores responsivos 16:9 en WordPress

Al exportar a WordPress, RTVS3 inserta un bloque de reproductor responsivo 16:9 directamente en cada entrada:
- **Funciona con videos no listados y programados**: Las incrustaciones automáticas nativas de WordPress suelen fallar y mostrarse como texto plano cuando un video aún está no listado o programado; el reproductor incrustado de RTVS3 se renderiza de forma fiable antes de la publicación pública.
- **Tamaño adaptable a móviles**: Mantiene la relación de aspecto panorámica 16:9 real en teléfonos, tabletas y escritorios sin requerir CSS adicional del tema ni complementos externos.
- **Videos relacionados enfocados en tu canal**: Limita las recomendaciones al finalizar el clip a videos de tu propio canal de YouTube en lugar de canales externos.

---

## 5. Guardar configuración predeterminada de incrustación de YouTube

Para no volver a seleccionar tus opciones favoritas en cada exportación, ve a **Configuración > Preferencias...** (**Ctrl+P** / **Cmd+P** en macOS), abre la pestaña **WordPress** (o la pestaña **YouTube**) y define:
- **Detener video automáticamente al finalizar la nota**
- **Ubicación predeterminada de la incrustación (Arriba o Abajo)**
