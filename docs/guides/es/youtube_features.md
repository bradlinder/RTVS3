# Funciones de YouTube, capítulos y publicación asistida

Radio & TV Segmenter (RTVS3) incluye un flujo de trabajo completo para **YouTube sin necesidad de OAuth ni claves API complejas (Zero-Auth)**: genera capítulos con marcas de tiempo en un clic, prepara paquetes listos para subir a YouTube Studio, importa videos remotos de YouTube para transcribir e incrusta fragmentos precisos de YouTube en tus entradas de WordPress.

---

## 1. Generación instantánea de capítulos de YouTube

YouTube requiere que la lista de capítulos comience en `00:00` y tenga al menos tres marcas de tiempo en orden ascendente. RTVS3 los formatea automáticamente a partir de tus segmentos detectados o editados:

1. Carga y segmenta tu programa en notas (o ajusta manualmente los límites de segmentos en la línea de tiempo).
2. Presiona **Ctrl+Shift+Y** (o selecciona **Archivo > Más opciones de exportación y envío > Copiar capítulos de YouTube al portapapeles** — también disponible en el Centro de exportación unificado mediante **Copiar capítulos**).
3. RTVS3 ajusta automáticamente el formato (`MM:SS` para videos menores de 1 hora, `H:MM:SS` para programas más largos), garantiza un punto de inicio en `00:00` si falta y copia la lista limpia al portapapeles.
4. Pega la lista directamente en el cuadro de descripción de tu video en **YouTube Studio**.

Ejemplo de salida:
```text
00:00 Introducción y titulares del día
02:18 Presupuesto municipal de transporte público
14:45 Entrevista con la directora de salud pública
29:10 Agenda cultural y cierre
```

---

## 2. Importación directa de videos de YouTube para transcripción

Si tu programa ya está subido a YouTube (público o no listado):
1. Selecciona **Archivo > Abrir > Importar episodio de YouTube...**.
2. Pega cualquier formato de enlace de YouTube (`youtube.com/watch?v=...`, `youtu.be/...`, `/live/...`, `/shorts/...`, `/embed/...` o el ID de 11 caracteres).
3. RTVS3 descarga el archivo multimedia a tu caché local de medios remotos, guarda automáticamente la URL del video, el título, la descripción y la miniatura en el proyecto y deja el episodio listo para transcribir y segmentar.
4. Cuando exportes después a WordPress, la URL de YouTube ya estará vinculada automáticamente con los códigos de tiempo exactos de cada segmento.

---

## 3. Publicación asistida en YouTube Studio (Zero-Auth)

El complemento **YouTube Video Publisher** prepara paquetes de publicación completos listos para arrastrar y soltar en **YouTube Studio**, sin requerir cuotas de API ni credenciales de Google Cloud:

1. Abre el Centro de exportación unificado (`Ctrl+E`) y selecciona el destino **YouTube Video Publisher**.
2. Elige tu **Alcance de exportación** (**Episodio completo**, **Todos los segmentos** o **Selección personalizada**).
3. Configura para cada video:
   - **Formato de video (`.mp4`)**: Renderiza cortes limpios con códec H.264/AAC (o copia directa sin recodificar cuando el archivo maestro es MP4 compatible).
   - **Título, descripción y etiquetas**: Genera automáticamente descripciones con créditos y capítulos integrados.
   - **Miniatura personalizada**: Extrae un fotograma de alta resolución del video o selecciona una imagen personalizada.
   - **Subtítulos (`.srt` / `.vtt`)**: Exporta subtítulos sincronizados listos para cargar en YouTube Studio para mejorar accesibilidad y SEO.
4. Haz clic en **Exportar paquete de YouTube...**: RTVS3 guarda todos los archivos ordenados en una carpeta dedicada, copia automáticamente los capítulos/metadatos al portapapeles y ofrece abrir la carpeta de salida y **YouTube Studio** en tu navegador predeterminado.

---

## 4. Incrustaciones de YouTube en WordPress y formatos de URL compatibles

RTVS3 reconoce automáticamente los identificadores de video y marcas de tiempo de cualquier enlace estándar de YouTube:

| Formato de enlace | Ejemplo | ID reconocido |
| :--- | :--- | :--- |
| **Estándar (`watch`)** | `https://www.youtube.com/watch?v=dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Enlace corto** | `https://youtu.be/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Enlace incrustado** | `https://www.youtube.com/embed/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Transmisión en vivo** | `https://www.youtube.com/live/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **YouTube Short** | `https://www.youtube.com/shorts/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **YouTube Studio** | `https://studio.youtube.com/video/dQw4w9WgXcQ/edit` | `dQw4w9WgXcQ` |
| **Enlace con tiempo** | `https://youtu.be/dQw4w9WgXcQ?t=2m5s` | `dQw4w9WgXcQ` *(desplazamiento calculado)* |
| **ID puro de 11 caracteres** | `dQw4w9WgXcQ` | `dQw4w9WgXcQ` |

Para guardar tus preferencias predeterminadas de incrustación (**Detener video al finalizar la nota** y **Ubicación de la incrustación: Arriba o Abajo**), ve a **Configuración > Preferencias...** (`Ctrl+P`) y abre la pestaña **YouTube** o **WordPress**.
