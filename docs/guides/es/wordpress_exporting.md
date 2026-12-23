# Exportación y publicación directa en WordPress

Radio & TV Segmenter (RTVS3) se conecta directamente a tu sitio de WordPress mediante la **API REST oficial de WordPress** para crear o actualizar entradas de episodios completos y notas individuales con transcripciones con formato, reproductores de audio de Gutenberg, etiquetas de podcasting, autores, categorías, imágenes destacadas e incrustaciones responsivas de video de YouTube.

---

## 1. Configuración única: Creación de una contraseña de aplicación en WordPress

RTVS3 utiliza las **Contraseñas de aplicación (Application Passwords)** integradas en WordPress (nativas desde WordPress 5.6+). Nunca almacena la contraseña principal de tu cuenta.

1. Inicia sesión en tu panel de administración de WordPress (`https://tusitio.com/wp-admin`).
2. Ve a **Usuarios > Perfil** en el menú lateral izquierdo.
3. Desplázate hasta la sección **Contraseñas de aplicación** (Application Passwords).
4. En **Nombre de la nueva contraseña de aplicación**, escribe un nombre descriptivo como `RadioTV Segmenter`.
5. Haz clic en **Añadir nueva contraseña de aplicación**.
6. Copia la contraseña de 24 caracteres generada (incluye espacios, por ejemplo `abcd 1234 efgh 5678 ijkl 9012`). **Guárdala en un lugar seguro**: WordPress solo la muestra una vez.

> **¿No ves la sección Contraseñas de aplicación?** Tu sitio de WordPress debe utilizar `HTTPS://`. Si un complemento de seguridad (como Wordfence o iThemes Security) restringe la API REST, autoriza el acceso autenticado a `/wp-json/wp/v2/`.

---

## 2. Ingreso de credenciales en las preferencias de RTVS3

![Preferencias de credenciales de WordPress](../../images/wordpress_preferences_credentials.png)

1. Abre **Configuración > Preferencias...** (`Ctrl+P` / `Cmd+P` en macOS).
2. Selecciona **WordPress** en el panel lateral izquierdo (si no aparece, verifica que el complemento de WordPress esté habilitado en **Herramientas > Administrar complementos y extensiones...**).
3. Completa los campos:
   - **URL del sitio de WordPress**: Tu dominio base (por ejemplo, `https://miemisora.org`).
   - **Nombre de usuario**: Tu usuario de inicio de sesión de WordPress (no tu nombre visible).
   - **Contraseña de aplicación**: Pega la contraseña de 24 caracteres copiada en el paso 1.
4. Haz clic en **Probar conexión** para verificar el acceso a la API REST y cargar tus categorías, etiquetas y autores.
5. Opcionalmente, configura tus valores predeterminados de publicación (estado predeterminado, tipo de entrada para pódcast, ubicación de incrustación de YouTube, parada automática al finalizar la nota y plantilla de nota al pie).
6. Haz clic en **Guardar**.

---

## 3. Dos modos de flujo de trabajo: Nuevo episodio vs. Actualizar episodio existente

Abre el Centro de exportación unificado (**Archivo > Exportar y publicar...** o `Ctrl+E`) y selecciona el destino **WordPress Draft Post** (o **Publicar en WordPress**).

1. **Crear nuevo episodio y notas** (predeterminado):
   - Publica nuevas entradas para el **Episodio completo** y/o cada segmento seleccionado.
   - Si incluyes el Episodio completo junto con notas individuales, RTVS3 genera automáticamente una **Tabla de contenidos (índice)** con enlaces limpios `{site_url}/{slug}/` que apuntan directamente a cada nota publicada.
2. **Actualizar episodio existente y completar notas** (al abrir un episodio existente mediante **Archivo > Abrir > Abrir episodio existente de WordPress...**):
   - Conserva el enlace permanente, el MP3 de **Castos / Seriously Simple Podcasting** y los metadatos RSS del episodio original, mientras añade la transcripción estructurada, actualiza los enlaces del índice y crea las notas individuales faltantes.
   - Usa la **Fecha de publicación** compartida y los selectores de estado independientes por entrada (**Borrador**, **Pendiente**, **Programado**, **Publicado**) para coordinar lanzamientos simultáneos.
3. **Cambio rápido entre programas con Perfiles de programa unificados**:
   - Configura **Perfiles de programa** en **Configuración > Preferencias... > Perfiles de programa** (o haz clic en **Administrar...** junto al selector **Perfil de programa:** en el Centro de exportación). Al elegir un perfil se aplican solo los valores configurados —**Categorías**, **Etiquetas predeterminadas**, **Autores**, opción de **Episodio de pódcast** y **Canal de pódcast**, junto con calidad MP3 y preajuste ID3— dejando sin cambios los campos en blanco para proteger a los presentadores rotativos y metadatos de cada episodio.

---

## 4. Configuración de las 5 pestañas de publicación de WordPress

En la columna izquierda (**Entradas a exportar:**), haz clic en cualquier elemento para editar sus opciones en las cinco pestañas de la derecha. En la barra compacta superior **Modo de flujo de trabajo**, una insignia muestra de un vistazo la entrada vinculada y su alcance (por ejemplo, `Post #2596 · Transcript Only`).

### Pestaña 1: Contenido (Content)
![Pestaña de contenido de WordPress](../../images/wordpress_export_content_tab.png)

- **Título de la entrada y Slug**: Edita el titular y el enlace permanente amigable para SEO.
- **Extracto (Excerpt)**: Añade o genera un resumen breve para la portada del sitio y las tarjetas de redes sociales. Al actualizar episodios con notas de programa existentes, la opción de promoción de extracto conserva el resumen editorial sin sobrescribirlo accidentalmente.
- **Bloques de contenido**: Elige si incluir la transcripción completa con formato de locutores y marcas de tiempo, la tabla de contenidos con saltos por segmento y/o notas editoriales personalizadas.
- **Vista previa del contenido**: Revisa el HTML limpio de bloques Gutenberg antes de enviarlo a WordPress.

### Pestaña 2: Taxonomía y autores (Taxonomy & Authors)
![Pestaña de taxonomía de WordPress](../../images/wordpress_export_taxonomy_tab.png)

- **Categorías y etiquetas predeterminadas**: Marca las categorías existentes de tu sitio. Las **Etiquetas predeterminadas** definidas en un **Perfil de programa** se buscan automáticamente en `/wp/v2/tags` (creando las etiquetas que falten si tu cuenta tiene permisos) y se adjuntan al crear o actualizar entradas completas.
- **Autores estándar y PublishPress Authors / Autores invitados**: Selecciona uno o varios autores de WordPress o autores invitados de **PublishPress Authors** por cada nota individual (útil para programas con múltiples reporteros).
- **Aplicar a todas las entradas**: Copia rápidamente categorías, etiquetas o autores seleccionados a todas las notas de la lista.

### Pestaña 3: Medios e incrustaciones (Media & Embeds)
![Pestaña de medios de WordPress](../../images/wordpress_export_media_tab.png)

- **Subida de audio MP3 y reproductor Gutenberg**: Activa la subida automática del corte MP3 de cada segmento a tu Biblioteca de medios de WordPress con un bloque de reproductor de audio limpio.
- **Campos de pódcast (Enclosure / Castos / PowerPress)**: Adjunta el audio como episodio de pódcast con duración y tamaño de archivo correctos para alimentar tu feed RSS.
- **Incrustación de video de YouTube con marcas de tiempo**: Si el programa tiene una URL de YouTube asociada, RTVS3 calcula automáticamente el segundo de inicio (`start`) y, opcionalmente, el segundo de finalización (`end`) de cada nota para insertar un reproductor responsivo 16:9.
- **Imagen destacada (Featured Image)**: Elige entre la miniatura predeterminada de YouTube, un fotograma extraído directamente del video en el punto de inicio del segmento (o en cualquier segundo elegido), o un archivo de imagen personalizado desde tu equipo.

### Pestaña 4: Publicación y programación (Publishing)
![Pestaña de publicación de WordPress](../../images/wordpress_export_publishing_tab.png)

- **Estado de entrada**: Elige **Borrador (Draft)** (recomendado para revisión editorial previa), **Pendiente de revisión**, **Privado**, **Programado (Future)** o **Publicado**.
- **Fecha y hora de publicación**: Programa el episodio completo y todas sus notas para que se publiquen coordinadamente a la misma hora (respetando la zona horaria configurada en tu sitio de WordPress).
- **Tipo de entrada**: Publica como entrada estándar (`post`) o tipo de entrada personalizado de pódcast (por ejemplo, `podcast`).

### Pestaña 5: Actualizar y programar (Update & Schedule)
![Pestaña de actualización y programación de WordPress](../../images/wordpress_export_update_schedule_tab.png)

- **URL de entrada existente**: Pega la URL o el ID de una entrada existente y haz clic en **Obtener información** (o **Descargar y cargar MP3 del episodio**).
- **Alcance de actualización**:
  - **Publicación completa (contenido, título y metadatos)**: Comportamiento estándar de actualización completa.
  - **Actualizar solo la transcripción (conservar título, audio y metadatos)**: Omite la subida de imagen y audio, reemplaza únicamente el cuerpo de la transcripción y conserva automáticamente los bloques superiores (reproductor de audio, incrustaciones e introducción) y los bloques finales (**Stories in this Episode**, enlace al episodio completo y aviso de transcripción automática), sin tocar título, extracto, autores, categorías, imagen destacada, fecha ni slug.
  - **Actualizar solo el audio (conservar título, transcripción y metadatos)**: Sube un archivo de audio de reemplazo, actualiza la URL del reproductor en la entrada existente (y los metadatos de pódcast si corresponde) y deja intactos el título, la transcripción y el resto de metadatos.
- **Fecha de publicación y estado**: Configura la fecha/hora compartida y el estado independiente de **Episodio completo** y **Notas**. Las tarjetas de pie de página (**Stories in this Episode** y enlace **Listen to Full Episode →**) usan un diseño neutro adaptable a temas claros y oscuros.

---

## 5. Indicadores de prefijo en la lista de entradas y envío

![Insignias en la lista de entradas de WordPress](../../images/wordpress_posts_list_badges.png)

En la lista izquierda **Entradas a exportar:**, cada elemento muestra insignias compactas junto al nombre del segmento:
- **`[YT]`**: Incrustación activa de YouTube con desplazamiento de marcas de tiempo.
- **`[Pod]`**: Configurado como episodio de pódcast con metadatos de recinto de audio.
- **`[A]`**: Se subirá un corte de audio MP3 a la biblioteca de medios de WordPress.
- **`[Img]`**: Se adjuntará una imagen destacada (miniatura de YouTube, fotograma de video o imagen personalizada).

Pasa el ratón sobre cualquier entrada de la lista para ver una tarjeta informativa con sus marcas de tiempo exactas, autores, categorías y configuración de medios. Cuando estés listo, haz clic en **Exportar a WordPress...** para subir los medios y crear o actualizar todas las entradas seleccionadas con informe de progreso en vivo y enlaces directos de edición.
