"""Centralized bidirectional English / Spanish UI localization for Radio & TV Segmenter.

This module strictly translates desktop UI chrome (menus, toolbars, buttons, tabs,
labels, group boxes, placeholders, and dialog titles). It is intentionally decoupled
from transcription source language and default translation direction preferences.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

# Strictly 1-to-1 collision-free EN -> ES UI string catalog so EN <-> ES switching
# round-trips losslessly across live windows and dialogs.
EN_TO_ES: Dict[str, str] = {
    # --- Top-Level Menus & Submenus (ui_menus.py) ---
    "&File": "&Archivo",
    "&Edit": "&Editar",
    "&View": "&Ver",
    "&Tools": "&Herramientas",
    "&Settings": "&Configuración",
    "&Help": "&Ayuda",
    "&New Project": "&Nuevo proyecto",
    "New &Window": "Nueva &ventana",
    "&Open": "&Abrir",
    "Open &Remote Episode": "Abrir episodio &remoto",
    "Recent Projects": "Proyectos recientes",
    "More Export && Share": "Más opciones de exportación y envío",
    "Publishing && Plugins": "Publicación y complementos",
    "&Timeline": "&Línea de tiempo",
    "T&ranscript": "T&ranscripción",
    "&Theme": "&Tema",
    "&Language Display": "Idioma de &visualización",
    "&Voice Profile Tools": "Herramientas de perfil de &voz",
    "Media && Cache Maintenance": "Mantenimiento de medios y caché",
    "&Diagnostics && Logs": "&Diagnóstico y registros",
    "&Language / Idioma": "&Idioma / Language",
    "Insert Silence Here": "Insertar silencio aquí",
    "Target Loudness": "Sonoridad objetivo",

    # --- File Menu Actions ---
    "&Standard Project": "Proyecto &estándar",
    "&Media File...": "Archivo &multimedia...",
    "Media in &Story Builder...": "Medio en &Story Builder...",
    "Start Rough Cut in Story Builder when done": "Iniciar corte preliminar en Story Builder al finalizar",
    "&Project...": "&Proyecto...",
    "&Document...": "&Documento...",
    "&Open Media...": "&Abrir medio...",
    "Open &Document...": "Abrir &documento...",
    "Open &Project...": "Abrir &proyecto...",
    "&Load Project...": "&Cargar proyecto...",
    "&Save Project": "&Guardar proyecto",
    "Save Project &As...": "Guardar proyecto &como...",
    "Save &As...": "Guardar &como...",
    "&Close Project": "&Cerrar proyecto",
    "Export &Project Archive (.zip)...": "Exportar archivo de &proyecto (.zip)...",
    "&Export...": "&Exportar...",
    "&Export && Publish...": "&Exportar y publicar...",
    "Copy &YouTube Chapters to Clipboard": "Copiar capítulos de &YouTube al portapapeles",
    "Re-download Archived Source Media...": "Volver a descargar medio de origen archivado...",
    "No Recent Projects": "Sin proyectos recientes",
    "E&xit": "&Salir",
    "E&xit (Close All Windows)": "&Salir (cerrar todas las ventanas)",
    "Exit (Close All Windows)": "Salir (cerrar todas las ventanas)",
    "Close &Window": "Cerrar &ventana",
    "Close Window": "Cerrar ventana",
    "Close All &Windows": "Cerrar todas las &ventanas",
    "Narration reading pace (WPM):": "Ritmo de lectura de narración (PPM):",
    "Unrecorded Narration (Plain Text)": "Narración sin grabar (texto plano)",
    "Insert Story / Section Divider...": "Insertar separador de nota / sección...",
    "Insert Story / Section Divider": "Insertar separador de nota / sección",
    "Add Section...": "Agregar sección...",
    "Section or story heading (carries into REAPER Regions, MP3 Chapters, and Standard View Stories):": "Encabezado de nota o sección (se conserva en regiones de REAPER, capítulos MP3 y notas de Vista estándar):",
    "DAW / NLE": "DAW / NLE",
    "DAW / NLE (Live)": "DAW / NLE (En vivo)",
    "Send to REAPER (Ctrl+Shift+R)": "Enviar a REAPER (Ctrl+Mayús+R)",
    "Send to REAPER with Options...": "Enviar a REAPER con opciones...",
    "Return Clip Edits Only from REAPER — No Audio Render (Alt+Shift+B)": "Devolver solo ediciones de clips desde REAPER — sin renderizar audio (Alt+Mayús+B)",
    "Return Clip Edits Only from REAPER (No Audio Render) (Alt+Shift+B)": "Devolver solo ediciones de clips desde REAPER (sin renderizar audio) (Alt+Mayús+B)",
    "Return Clip Edits Only from REAPER (No Audio Render)": "Devolver solo ediciones de clips desde REAPER (sin renderizar audio)",
    "Return Clip Edits Only from REAPER": "Devolver solo ediciones de clips desde REAPER",
    "Story Builder: Return Clip Edits Only from REAPER (No Audio Render)": "Constructor de notas: Devolver solo ediciones de clips desde REAPER (sin renderizar audio)",
    "Show REAPER integration in menus and toolbars": "Mostrar integración de REAPER en menús y barras de herramientas",
    "Export FCPXML (DaVinci Resolve / Final Cut)...": "Exportar FCPXML (DaVinci Resolve / Final Cut)...",
    "Export EDL (Premiere / Audition / Pro Tools)...": "Exportar EDL (Premiere / Audition / Pro Tools)...",
    "Speaker:": "Locutor:",
    "All Speakers": "Todos los locutores",
    "Story-Scoped Speakers:": "Locutores por nota:",
    "Scope speaker detection to individual stories when stories exist": "Limitar la detección de locutores a cada nota cuando existan notas",
    "Save local MP3 copy:": "Guardar copia local MP3:",
    "None (upload only)": "Ninguna (solo subir)",
    "Full Episode only": "Solo episodio completo",
    "Individual Stories only": "Solo notas individuales",
    "Full Episode & Stories": "Episodio completo y notas",
    "Open Exports Folder": "Abrir carpeta de exportaciones",
    "Jump to Start": "Ir al inicio",
    "Move the main timeline playhead to this story's start time": "Mover el cabezal de la línea de tiempo principal al inicio de esta nota",
    "Double-click a story to jump the main timeline playhead to its start time.": "Haga doble clic en una nota para mover el cabezal de la línea de tiempo principal a su inicio.",
    "Double-click an item to jump the main timeline playhead to its start time.": "Haga doble clic en un elemento para mover el cabezal de la línea de tiempo principal a su inicio.",
    "Type to search transcript (Enter = next, Shift+Enter = prev, Esc = exit to timeline)": "Escriba para buscar en la transcripción (Intro = siguiente, Mayús+Intro = anterior, Esc = salir a la línea de tiempo)",
    "Open Exports Folder": "Abrir carpeta de exportaciones",
    "Jump to Start": "Ir al inicio",
    "Move the main timeline playhead to this story's start time": "Mover el cabezal de la línea de tiempo principal al inicio de esta nota",
    "Double-click a story to jump the main timeline playhead to its start time.": "Haga doble clic en una nota para mover el cabezal de la línea de tiempo principal a su inicio.",
    "Double-click an item to jump the main timeline playhead to its start time.": "Haga doble clic en un elemento para mover el cabezal de la línea de tiempo principal a su inicio.",
    "Search transcript text (Enter / Ctrl+G: Find Next, Shift+Enter / Ctrl+Shift+G: Find Previous, Esc: Return to transcript/timeline)": "Buscar en la transcripción (Intro / Ctrl+G: Siguiente, Mayús+Intro / Ctrl+Mayús+G: Anterior, Esc: Volver a la transcripción/línea de tiempo)",
    "Export Audio Quality": "Calidad de audio de exportación",
    "Default MP3 Export Quality:": "Calidad predeterminada de exportación MP3:",
    "MP3 Quality:": "Calidad MP3:",
    "Audio Mixdown (WAV)": "Mezcla de audio (WAV)",
    "Audio Mixdown (MP3)": "Mezcla de audio (MP3)",
    "64 kbps CBR (Mono - Voice)": "64 kbps CBR (Mono - Voz)",
    "96 kbps CBR (Mono - News / Talk)": "96 kbps CBR (Mono - Noticias / Entrevistas)",
    "128 kbps CBR (Recommended)": "128 kbps CBR (Recomendado)",
    "192 kbps CBR (High / Music)": "192 kbps CBR (Alta / Música)",
    "256 kbps CBR (Broadcast Master)": "256 kbps CBR (Máster de transmisión)",
    "Default CBR bitrate and channel preset used when exporting MP3 files (Local Files, WordPress, and Story Builder). Unmodified Full Episode MP3 uploads to WordPress skip re-encoding.": "Tasa de bits CBR y canales predeterminados al exportar archivos MP3 (Archivos locales, WordPress y Story Builder). Las subidas de episodios completos en MP3 sin modificaciones a WordPress omiten la recodificación.",
    "CBR bitrate and channel preset for this MP3 export (defaults to Preferences -> Audio Settings).": "Tasa de bits CBR y canales para esta exportación MP3 (usa por defecto Preferencias -> Configuración de audio).",
    "MP3 Filename:": "Nombre de archivo MP3:",
    "Automatic (from post title, e.g. my-episode.mp3)": "Automático (según el título, p. ej. mi-episodio.mp3)",
    "Optional custom MP3 filename for this post (used for both the WordPress Media Library upload and the local Exports/ copy). Leave blank to generate automatically from the post title.": "Nombre de archivo MP3 personalizado opcional para esta entrada (usado tanto en la subida a WordPress como en la copia local en Exports/). Déjelo vacío para generarlo automáticamente a partir del título.",
    "Show pre-flight checklist before WordPress export": "Mostrar lista de verificación previa antes de exportar a WordPress",
    "WordPress Pre-Flight Checklist": "Verificación previa de WordPress",
    "A few optional or commonly missed items were spotted before uploading to WordPress. You can fix any of them right here or continue publishing as-is.": "Se detectaron algunos elementos opcionales o que suelen pasarse por alto antes de subir a WordPress. Puede corregirlos aquí mismo o continuar publicando tal cual.",
    "Don't show pre-flight checks again": "No volver a mostrar la verificación previa",
    "You can re-enable WordPress pre-flight checks anytime in WordPress Settings.": "Puede volver a activar la verificación previa de WordPress en cualquier momento en Configuración de WordPress.",
    "Back to Export": "Volver a exportar",
    "Publish Anyway": "Publicar de todos modos",
    "Continue Export": "Continuar exportación",
    "All pre-flight checks passed. Ready to upload to WordPress.": "Todas las comprobaciones previas pasaron. Listo para subir a WordPress.",
    "MP3 ID3 Metadata / Show Preset": "Metadatos ID3 / Preajuste del programa",
    "MP3 ID3 Cover Art": "Portada ID3 del MP3",
    "Edit ID3 Tags...": "Editar etiquetas ID3...",
    "Featured Image (Optional)": "Imagen destacada (opcional)",
    "Go to Media Tab": "Ir a la pestaña Medios",
    "Generic Speaker Labels": "Etiquetas genéricas de locutores",
    "Rename Speakers...": "Renombrar locutores...",
    "Local MP3 Archive Copy": "Copia local de archivo MP3",
    "Save Local Copy": "Guardar copia local",
    "Immediate Publish Status": "Estado de publicación inmediata",
    "Switch to Draft": "Cambiar a borrador",
    "Individual Stories": "Notas individuales",

    # --- Edit Menu Actions ---
    "&Undo": "&Deshacer",
    "&Redo": "&Rehacer",
    "&Copy": "&Copiar",
    "&Find...": "&Buscar...",
    "&Find and Replace...": "&Buscar y reemplazar...",
    "Find and Replace...": "Buscar y reemplazar...",
    "Find &Next": "Buscar &siguiente",
    "Find &Previous": "Buscar &anterior",
    "&Replace...": "&Reemplazar...",
    "&Deselect All": "&Deseleccionar todo",
    "Add / Edit &Comment...": "Añadir / editar &comentario...",
    "Clear / &Purge Project Data...": "Limpiar / &purgar datos del proyecto...",

    # --- View Menu Actions ---
    "&Timeline Panel": "Panel de &línea de tiempo",
    "&Transcript Panel": "Panel de &transcripción",
    "&Activity History Panel": "Panel de &historial de actividad",
    "&Comments Sidebar Panel": "Panel lateral de &comentarios",
    "&Video Preview Window": "Ventana de &vista previa de video",
    "Show &Waveform": "Mostrar forma de &onda",
    "Show Video &Thumbnails": "Mostrar &miniaturas de video",
    "Configure Audio &Fades...": "Configurar &fundidos de audio...",
    "&Edit Transcript Mode": "Modo de &edición de transcripción",
    "Show &Speaker Labels": "Mostrar etiquetas de &locutores",
    "Show T&imestamps": "Mostrar &marcas de tiempo",
    "Show &Milliseconds in Timestamps": "Mostrar &milisegundos en marcas de tiempo",
    "Colorize Speaker &Labels": "Colorear &etiquetas de locutores",
    "Show &Comment Highlights": "Mostrar resaltados de &comentarios",
    "&Auto-Scroll During Playback": "&Desplazamiento automático durante reproducción",
    "Follow Play&head (Auto-Scroll)": "Seguir &cabezal (desplazamiento automático)",
    "Show Silence &Markers": "Mostrar &marcadores de silencio",
    "Show Long-&Pause Indicators": "Mostrar indicadores de &pausas largas",
    "Show &Deleted Cuts (Strikethrough)": "Mostrar cortes &eliminados (tachado)",
    "Show &Word Count": "Mostrar &conteo de palabras",
    "&Dark": "&Oscuro",
    "&Light": "&Claro",
    "&High Contrast": "&Alto contraste",
    "English (Original)": "Inglés (Original)",
    "Español (Translation)": "Español (Traducción)",
    "Bilingual (Split View)": "Bilingüe (Vista dividida)",

    # --- Tools Menu Actions ---
    "&Transcribe Audio...": "&Transcribir audio...",
    "&Transcribe": "&Transcribir",
    "&Detect Speakers...": "&Detectar locutores...",
    "&Detect Speakers": "&Detectar locutores",
    "&Detect Stories": "&Detectar historias",
    "&Translate...": "&Traducir...",
    "&Translate Transcript...": "&Traducir transcripción...",
    "Transcribe && Detect &Speakers...": "Transcribir y detectar &locutores...",
    "&Multi-Stage Processing...": "Procesamiento &multietapa...",
    "&Teach / Match Voice Across Project...": "&Enseñar / coincidir voz en el proyecto...",
    "&Set as Reference Profile for New Speaker...": "&Establecer como perfil de referencia para nuevo locutor...",
    "&Refine Rapid Dialog Turns (A/B Classifier)...": "&Refinar turnos de diálogo rápido (Clasificador A/B)...",
    "&Manage Speakers && Detection Clusters...": "&Administrar locutores y grupos de detección...",
    "&Manage Voice Profiles...": "Administrar perfiles de &voz...",
    "&Batch Processing...": "Procesamiento por &lotes...",
    "Batch Processing...": "Procesamiento por lotes...",
    "&Regenerate Waveform": "&Regenerar forma de onda",
    "Regenerate Video &Thumbnails": "Regenerar minia&turas de video",
    "&Clear Temporary Cache...": "&Limpiar caché temporal...",
    "Clear &Temporary Cache...": "Limpiar caché &temporal...",
    "Manage Cached Remote &Media...": "Administrar &medios remotos en caché...",
    "Clean Up && Archive Project &Media...": "Limpiar y archivar &medios del proyecto...",
    "Clean Up & Archive Project Media": "Limpiar y archivar medios del proyecto",
    "All linked project audio is already compressed (FLAC/MP3) — nothing left to convert.": "Todo el audio vinculado del proyecto ya está comprimido (FLAC/MP3); no queda nada por convertir.",
    "No uncompressed master WAVs left to convert.": "No quedan archivos WAV maestros sin comprimir por convertir.",
    "Reclaim Project &WAV Space...": "Recuperar espacio &WAV del proyecto...",
    "Reclaim Project WAV Space": "Recuperar espacio WAV del proyecto",
    "Default REAPER Render Target:": "Formato predeterminado de renderizado de REAPER:",
    "24-bit WAV (Uncompressed)": "WAV de 24 bits (sin comprimir)",
    "24-bit FLAC (Lossless, ~50% smaller)": "FLAC de 24 bits (sin pérdida, ~50% más pequeño)",
    "Delete Selected Intermediates": "Eliminar intermedios seleccionados",
    "Delete Selected WAVs": "Eliminar WAV seleccionados",
    "Unreferenced && Superseded WAVs (Safe to Delete)": "WAV sin referencia ni vigencia (seguro eliminar)",
    "REAPER Sidecars && Backups (.reapeaks, .rpp-bak, .rpp-undo)": "Archivos auxiliares y copias de REAPER (.reapeaks, .rpp-bak, .rpp-undo)",
    "Select All Sidecars": "Seleccionar todos los auxiliares",
    "Delete Selected Sidecars": "Eliminar auxiliares seleccionados",
    "Referenced Master WAVs (Convert to Lossless FLAC && Relink)": "WAV maestros referenciados (convertir a FLAC sin pérdida y revincular)",
    "Convert Selected to FLAC && Relink": "Convertir seleccionados a FLAC y revincular",
    "Archive Finished Episode...": "Archivar episodio terminado...",
    "Archive Finished Episode": "Archivar episodio terminado",
    "Choose Folder...": "Elegir carpeta...",
    "&Normalize Audio Loudness...": "&Normalizar sonoridad de audio...",
    "Replace &Audio File (Keep Transcript && Stories)...": "Reemplazar &archivo de audio (conservar transcripción y notas)...",
    "Revert to &Original Audio": "Revertir al audio &original",
    "Processed REAPER Audio Detected": "Audio procesado de REAPER detectado",
    "Processed REAPER Audio Duration Drift": "Desfase de duración en audio procesado de REAPER",
    "REAPER Scripts Installed": "Scripts de REAPER instalados",
    "Open Scripts Folder": "Abrir carpeta de scripts",
    "REAPER &Sync": "&Sincronización REAPER",
    "Toggle REAPER &Live Sync": "Alternar sincronización en &vivo con REAPER",
    "&Push Dialogue Update to REAPER": "&Enviar actualización de diálogo a REAPER",
    "P&ull Editorial Cut from REAPER": "&Importar corte editorial desde REAPER",
    "&Install REAPER Lua Scripts...": "&Instalar scripts Lua de REAPER...",
    "REAPER Live Sync Finished": "Sincronización en vivo con REAPER finalizada",
    "Export Story... (Ctrl+E)": "Exportar nota... (Ctrl+E)",
    "Send to REAPER (Ctrl+Shift+R)": "Enviar a REAPER (Ctrl+Shift+R)",
    "&Manage Plugins && Add-ons...": "Administrar &complementos y extensiones...",
    "ID3 &Tag Editor...": "Editor de &etiquetas ID3...",
    "&Word Count && Timing...": "&Conteo de palabras y tiempos...",

    # --- Settings Menu Actions ---
    "&Preferences...": "&Preferencias...",
    "Customize &Keyboard Shortcuts...": "Personalizar &atajos de teclado...",
    "&Manage AI Models...": "Administrar &modelos de IA...",
    "Manage Models...": "Administrar modelos...",
    "&GPU Acceleration Settings...": "Configuración de aceleración &GPU...",
    "&Glossary && Custom Vocabulary...": "&Glosario y vocabulario personalizado...",
    "Custom Vocabulary / Glossary...": "Vocabulario personalizado / glosario...",
    "&Backup && Restore Settings...": "&Respaldar y restaurar configuración...",
    "Active System State Summary": "Resumen del estado actual del sistema",
    "Backup && Restore Actions": "Acciones de respaldo y restauración",
    "Backup Settings...": "Respaldar configuración...",
    "Restore from Backup...": "Restaurar desde copia...",
    "Restore System Defaults...": "Restaurar valores predeterminados...",
    "<b>Operation Log & Verification:</b>": "<b>Registro de operaciones y verificación:</b>",
    "&Restore System Defaults...": "&Restaurar valores predeterminados del sistema...",

    # --- Help Menu Actions ---
    "&Keyboard Shortcuts": "&Atajos de teclado",
    "&User Guides && Documentation...": "&Guías de usuario y documentación...",
    "Check for &Updates...": "Buscar &actualizaciones...",
    "&About Radio && TV Segmenter": "&Acerca de Radio && TV Segmenter",
    "Open &Diagnostic Log Folder": "Abrir carpeta de &registros de diagnóstico",
    "&Run Diagnostic Test Bench...": "Ejecutar banco de &pruebas de diagnóstico...",
    "Run &Feature && Performance Benchmark...": "Ejecutar prueba de &rendimiento y funciones...",
    "&Third-Party Licenses": "&Licencias de terceros",

    # --- Main Workspace Panels, Buttons, Labels & Formatting ---
    "Video Preview": "Vista previa de video",
    "Timeline": "Línea de tiempo",
    "Transcript": "Transcripción",
    "Stories": "Historias",
    "Activity Log": "Registro de actividad",
    "Run Processing…": "Ejecutar procesamiento…",
    "Speaker Labels": "Etiquetas de locutores",
    "Timestamps": "Marcas de tiempo",
    "Language": "Idioma",
    "English": "Inglés",
    "Spanish": "Español",
    "English (Translated)": "Inglés (Traducido)",
    "Spanish (Translated)": "Español (Traducido)",
    "Search:": "Buscar:",
    "View:": "Vista:",
    "Translate…": "Traducir…",
    "Edit Transcript": "Editar transcripción",
    "Export Transcript": "Exportar transcripción",
    "Start:": "Inicio:",
    "End:": "Fin:",
    "Title:": "Título:",
    "Range:": "Rango:",
    "Set Story Start": "Fijar inicio de historia",
    "Set Story End": "Fijar fin de historia",
    "Add Story": "Agregar historia",
    "Split Story": "Dividir historia",
    "Merge Stories": "Combinar historias",
    "Delete Story": "Eliminar historia",
    "Update Selected Story": "Actualizar historia seleccionada",
    "Delete Selected Story": "Eliminar historia seleccionada",
    "Cancel Process": "Cancelar proceso",
    "Export Activity Log": "Exportar registro de actividad",
    "Clear Log": "Borrar registro",
    "Speaker Sensitivity": "Sensibilidad de locutores",
    "▶ Play": "▶ Reproducir",
    "❚❚ Pause": "❚❚ Pausa",
    "■ Stop": "■ Detener",
    "Bold Text": "Texto en negrita",
    "Italic Text": "Texto en cursiva",
    "Underline Text": "Texto subrayado",
    "Strikethrough Text": "Texto tachado",
    "Highlight Text": "Resaltar texto",
    "Clear Text Formatting": "Quitar formato de texto",
    "Split Speaker Block": "Dividir bloque de locutor",

    # --- Story Builder Workspace Controls (assembly/canvas_widget.py) ---
    "Source Bin": "Bandeja de fuentes",
    "Add Source Project...": "Añadir proyecto fuente...",
    "Import Marked Segments": "Importar segmentos marcados",
    "Import Full Transcript": "Importar transcripción completa",
    "Open Source Project in New Window": "Abrir proyecto fuente en nueva ventana",
    "Sync Updated Audio from Source Project": "Sincronizar audio actualizado del proyecto fuente",
    "Source Audio Up to Date": "Audio fuente actualizado",
    "Source Audio Updated": "Audio fuente sincronizado",
    "Processed REAPER Render Detected": "Render procesado de REAPER detectado",
    "Updated Source Audio Detected": "Audio fuente actualizado detectado",
    "REAPER Return Error": "Error al devolver desde REAPER",
    "Remove from Source Bin": "Quitar de la bandeja de fuentes",
    "Open Source": "Abrir fuente",
    "Relink Media...": "Revincular medio...",
    "Paste Clip": "Pegar clip",
    "Play Preview": "Reproducir vista previa",
    "Play Clip": "Reproducir clip",
    "Stop": "Detener",
    "Audition Edit": "Audicionar edición",
    "Audio Polish": "Pulido de audio",
    "Cut Selection": "Cortar selección",
    "Delete Clip": "Eliminar clip",
    "Split": "Dividir",
    "Trim Audio...": "Recortar audio...",
    "Display": "Visualización",
    "Highlight": "Resaltar",
    "Clear Highlight": "Quitar resaltado",
    "Undo": "Deshacer",
    "Redo": "Rehacer",
    "Rename...": "Renombrar...",
    "Export...": "Exportar...",
    "Show Silence Markers": "Mostrar marcadores de silencio",
    "Show Long-Pause Indicators": "Mostrar indicadores de pausas largas",
    "Show Deleted Cuts (Strikethrough)": "Mostrar cortes eliminados (tachado)",
    "Show Source Times": "Mostrar tiempos de origen",
    "Show Source File Names": "Mostrar nombres de archivo de origen",
    "Apply automatic short crossfades at cuts (recommended)": "Aplicar fundidos cruzados cortos automáticos en cortes (recomendado)",
    "Cut crossfade duration:": "Duración del fundido cruzado en cortes:",
    "Mute Clip": "Silenciar clip",
    "Unmute Clip": "Quitar silencio del clip",
    "Cut Clip": "Cortar clip",
    "Move Clip Earlier": "Mover clip antes",
    "Move Clip Later": "Mover clip después",
    "Move Clip Earlier\tAlt+Up": "Mover clip antes\tAlt+Up",
    "Move Clip Later\tAlt+Down": "Mover clip después\tAlt+Down",
    "Replace with Silence": "Reemplazar con silencio",
    "Correct Word(s)": "Corregir palabra(s)",
    "Correct Word(s)... (Alt+W)": "Corregir palabra(s)... (Alt+W)",
    "Edit displayed transcript text (audio timing is preserved):": "Editar texto mostrado de la transcripción (se conserva el tiempo de audio):",
    "Follow Playhead (Ctrl+F12)": "Seguir cabezal (Ctrl+F12)",
    "Comments Sidebar (Ctrl+Alt+C)": "Panel de comentarios (Ctrl+Alt+C)",
    "Shorten All Long Pauses...": "Acortar todas las pausas largas...",
    "Heal Split with Previous Clip": "Unir división con clip anterior",
    "Heal Split with Next Clip": "Unir división con clip siguiente",
    "Capture Room Tone Sample Here": "Capturar muestra de tono de sala aquí",
    "Use Room Tone Fill for Pauses": "Usar relleno de tono de sala para pausas",
    "Clear Room Tone Sample": "Limpiar muestra de tono de sala",
    "Preview Target LUFS Leveling": "Previsualizar nivelación LUFS objetivo",
    "Re-Measure Clip Loudness (EBU R128)": "Volver a medir sonoridad de clips (EBU R128)",
    "Custom...": "Personalizado...",
    "Copy, Paste & Source Attribution": "Copiado, pegado y atribución de fuentes",
    "Copy, Paste && Source Attribution": "Copiado, pegado && atribución de fuentes",
    "When copying deleted text:": "Al copiar texto eliminado:",
    "Omit deleted text (Default)": "Omitir texto eliminado (Predeterminado)",
    "Follow 'Show Deleted Cuts' view": "Seguir la vista 'Mostrar cortes eliminados'",
    "Always include as strikethrough": "Incluir siempre como tachado",
    "Time markers in copied text:": "Marcadores de tiempo en texto copiado:",
    "Follow current view (Default)": "Seguir la vista actual (Predeterminado)",
    "Always use assembled story time": "Usar siempre el tiempo de la nota armada",
    "Always use original source time": "Usar siempre el tiempo de la grabación original",
    "Include both assembled and source time": "Incluir tiempo armado y de origen",
    "Source file indicators:": "Indicadores de archivo de origen:",
    "Auto — only when multiple source files are used (Default)": "Automático — solo con múltiples archivos de origen (Predeterminado)",
    "Always show source file names": "Mostrar siempre los nombres de archivo de origen",
    "Never show source file names": "Nunca mostrar los nombres de archivo de origen",

    # --- Preferences Dialog Categories & Buttons ---
    "General": "General",
    "Show Profiles": "Perfiles de programa",
    "Show Profile:": "Perfil de programa:",
    "<b>Show Profile:</b>": "<b>Perfil de programa:</b>",
    "Default Show Profile": "Perfil de programa predeterminado",
    "Saved Show Profiles": "Perfiles de programa guardados",
    "New Show Profile": "Nuevo perfil de programa",
    "New Profile...": "Nuevo perfil...",
    "Edit...": "Editar...",
    "Duplicate...": "Duplicar...",
    "Manage...": "Administrar...",
    "Apply to Current Project": "Aplicar al proyecto actual",
    "Profile Name:": "Nombre del perfil:",
    "MP3 Export Defaults (Optional)": "Opciones de exportación MP3 (opcional)",
    "MP3 Quality Preset:": "Preajuste de calidad MP3:",
    "MP3 Chapters:": "Capítulos MP3:",
    "ID3 Metadata & Cover Art (Optional)": "Metadatos ID3 y portada (opcional)",
    "ID3 Metadata && Cover Art (Optional)": "Metadatos ID3 && portada (opcional)",
    "ID3 Show Preset:": "Preajuste ID3 del programa:",
    "Edit ID3 Presets...": "Editar preajustes ID3...",
    "New / Edit ID3 Preset...": "Nuevo / Editar preajuste ID3...",
    "New ID3 Preset...": "Nuevo preajuste ID3...",
    "Edit ID3 Preset...": "Editar preajuste ID3...",
    "Note: Episode Title, Year, and Track stay per-episode and are not stored in Show Presets.": "Nota: el título, año y pista permanecen por episodio y no se guardan en los preajustes.",
    "Export Location && Naming (Optional)": "Ubicación y nombres de exportación (opcional)",
    "Default Output Folder:": "Carpeta de salida predeterminada:",
    "Filename Prefix:": "Prefijo de nombre de archivo:",
    "WordPress Publishing Defaults (Optional)": "Valores predeterminados de WordPress (opcional)",
    "Show per-post Tags field in WordPress Export": "Mostrar campo de etiquetas por entrada en exportación a WordPress",
    "Tags:": "Etiquetas:",
    "Default Tags:": "Etiquetas predeterminadas:",
    "Podcast Episode:": "Episodio de podcast:",
    "Podcast Series / Feed:": "Serie / Feed de podcast:",
    "(Leave unchanged)": "(Dejar sin cambios)",
    "(None — Custom)": "(Ninguno — Personalizado)",
    "(None — Use Last Settings)": "(Ninguno — Usar últimos ajustes)",
    "Keyboard Shortcuts": "Atajos de teclado",
    "Audio Settings": "Configuración de audio",
    "Updates & GitHub": "Actualizaciones y GitHub",
    "AI Models": "Modelos de IA",
    "GPU Acceleration": "Aceleración GPU",
    "Playback & Timeline": "Reproducción y línea de tiempo",
    "Story Builder": "Constructor de notas",
    "External Audio & Video Editors": "Editores externos de audio y video",
    "Detection": "Detección",
    "Batch Processing": "Procesamiento por lotes",
    "Cleanup Data": "Limpieza de datos",
    "Pin on Top": "Fijar arriba",
    "Restore Category Defaults": "Restaurar valores de categoría",
    "Restore System Defaults…": "Restaurar valores del sistema…",
    "Save as Custom Defaults": "Guardar como valores personalizados",
    "Save Preferences": "Guardar preferencias",
    "REAPER DAW Companion Bridge": "Puente complementario REAPER DAW",
    "Automatically emit REAPER DAW clip cues when copying transcript text or stories": "Emitir automáticamente señales de clip de REAPER DAW al copiar texto o notas",
    "Include verbatim transcript in REAPER Item Notes": "Incluir transcripción literal en las notas del ítem de REAPER",
    "Apply speaker color coding to pasted DAW clips": "Aplicar codificación de color por locutor a los clips pegados en DAW",
    "Auto-sync transcript and markers when trimming or splitting clips in REAPER": "Sincronizar automáticamente transcripción y marcadores al recortar o dividir clips en REAPER",
    "REAPER Take Marker Style:": "Estilo de marcadores de toma de REAPER:",
    "Speaker Changes Only (Default)": "Solo cambios de locutor (Predeterminado)",
    "Speaker Changes + True Sentence Cues": "Cambios de locutor + pistas reales de oración",
    "None (No Take Markers)": "Ninguno (Sin marcadores de toma)",
    "Install REAPER Companion Scripts...": "Instalar scripts complementarios de REAPER...",
    "View DAW && Video Integration Guide...": "Ver guía de integración DAW y video...",
    "Send to &REAPER": "Enviar a &REAPER",
    "Send to REAPER": "Enviar a REAPER",
    "REAPER Executable Path (Optional):": "Ruta del ejecutable de REAPER (opcional):",
    "Auto-Detect": "Detectar automáticamente",
    "Locate REAPER...": "Ubicar REAPER...",
    "REAPER Not Found": "No se encontró REAPER",
    "Select REAPER Executable": "Seleccionar ejecutable de REAPER",
    "Non-REAPER DAWs && Video Editors (Audition, Premiere Pro, DaVinci Resolve)": "DAWs distintos de REAPER y editores de video (Audition, Premiere Pro, DaVinci Resolve)",
    "Enable WAV audio clip rendering (Ctrl+Shift+C) for non-REAPER DAWs": "Habilitar renderizado de clips WAV (Ctrl+Shift+C) para DAWs distintos de REAPER",

    # --- Unified Export Dialog ---
    "Export": "Exportar",
    "Export Destination": "Destino de exportación",
    "Export Scope": "Alcance de exportación",
    "Items to Export:": "Elementos a exportar:",
    "Select All": "Seleccionar todo",
    "Clear": "Limpiar",
    "Browse...": "Examinar...",
    "Cancel": "Cancelar",
    "Close": "Cerrar",
    "Apply": "Aplicar",
    "Delete": "Eliminar",
    "Remove": "Quitar",
    "Save": "Guardar",
    "Copy Chapters": "Copiar capítulos",
    "Edit ID3 Tags": "Editar etiquetas ID3",
    "Export Files...": "Exportar archivos...",
    "Save Options as Default": "Guardar opciones por defecto",
    "Save as Default": "Guardar por defecto",
    "Sync Transcript": "Sincronizar transcripción",
    "⇅ Reorder…": "⇅ Reordenar…",
    "▾ Collapse All": "▾ Contraer todo",
    "Local Files (Media & Transcripts)": "Archivos locales (Medios y transcripciones)",
    "WordPress Draft Post": "Borrador de WordPress",
    "Timeline & DAW Interchange": "Intercambio de línea de tiempo y DAW",
    "YouTube Video Publisher": "Publicador de video de YouTube",
    "Text transcript (.txt)": "Transcripción de texto (.txt)",
    "Word document (.docx)": "Documento de Word (.docx)",
    "PDF document (.pdf)": "Documento PDF (.pdf)",
    "SubRip subtitles (.srt)": "Subtítulos SubRip (.srt)",
    "WebVTT subtitles (.vtt)": "Subtítulos WebVTT (.vtt)",
    "Tracklist / YouTube Chapters (.txt)": "Lista de pistas / Capítulos de YouTube (.txt)",
    "Include Speaker Labels": "Incluir etiquetas de locutores",
    "Include Timestamps": "Incluir marcas de tiempo",
    "Show Milliseconds in Timestamps": "Mostrar milisegundos en marcas de tiempo",
    "Colorize Speaker Labels": "Colorear etiquetas de locutores",
    "Include Comments": "Incluir comentarios",
    "Include Comment Highlights": "Incluir resaltados de comentarios",
    "Embed MP3 Chapters": "Incrustar capítulos MP3",
    "Apply audio fade-in && fade-out": "Aplicar fundidos de entrada y salida",
    "Apply audio fade-in && fade-out to timeline clips": "Aplicar fundidos a los clips de la línea de tiempo",
    "Apply speaker color coding to items and markers": "Aplicar color de locutor a ítems y marcadores",
    "Include Take Markers on timeline clips": "Incluir marcadores de toma en los clips",
    "Include formatted transcript as Item Notes": "Incluir transcripción formateada en notas del ítem",
    "Cockos REAPER project (.rpp)": "Proyecto de Cockos REAPER (.rpp)",
    "Adobe Audition / FCP XML (.xml)": "Adobe Audition / FCP XML (.xml)",
    "Final Cut Pro 7 XML (.xml) / Adobe Premiere && Audition": "Final Cut Pro 7 XML (.xml) / Adobe Premiere y Audition",
    "Final Cut Pro X XML (.fcpxml) / DaVinci Resolve": "Final Cut Pro X XML (.fcpxml) / DaVinci Resolve",
    "Universal AAF Interchange (.aaf) / Avid Media Composer": "Intercambio AAF universal (.aaf) / Avid Media Composer",
    "Magix Samplitude EDL v1.5 (.edl)": "Magix Samplitude EDL v1.5 (.edl)",
    "Samplitude EDL v1.5 (.edl)": "Samplitude EDL v1.5 (.edl)",
    "Hindenburg Broadcast Session (.nhx)": "Sesión de emisión Hindenburg (.nhx)",
    "Audacity label track (.txt)": "Pista de etiquetas de Audacity (.txt)",
    "CUE sheet (.cue)": "Hoja CUE (.cue)",
    "Red Book Audio CD CUE sheet (.cue)": "Hoja CUE Red Book Audio CD (.cue)",
    "Universal DAW marker list (.csv)": "Lista universal de marcadores DAW (.csv)",

    # --- ID3 Tag Editor, Model Manager & Common Dialogs ---
    "ID3 Tag Editor — Radio & TV Segmenter": "Editor de etiquetas ID3 — Radio & TV Segmenter",
    "ID3 Show Preset Editor — Radio & TV Segmenter": "Editor de preajustes ID3 — Radio & TV Segmenter",
    "ID3 Show Preset Editor": "Editor de preajustes ID3 del programa",
    "Preset Name:": "Nombre del preajuste:",
    "Target Audio / Project": "Audio / proyecto de destino",
    "Show Preset": "Preajuste de programa",
    "ID3v2 Metadata Fields": "Campos de metadatos ID3v2",
    "Cover Artwork (APIC)": "Carátula (APIC)",
    "Browse MP3...": "Examinar MP3...",
    "Use Active Project": "Usar proyecto activo",
    "Auto-Fill from Project": "Autocompletar",
    "Choose Image...": "Elegir imagen...",
    "Remove Art": "Quitar carátula",
    "Save ID3 Tags": "Guardar etiquetas ID3",
    "Save Project ID3 Tags": "Guardar ID3",
    "Save Show Preset": "Guardar preajuste",
    "Save Preset...": "Guardar preajuste...",
    "Manage Models": "Administrar modelos",
    "Cancel Download": "Cancelar descarga",
    "Change Storage Folder in Preferences…": "Cambiar carpeta de almacenamiento en Preferencias…",
    "Purge All Models && Cache Data…": "Purgar todos los modelos y caché…",
    "Remove Selected": "Quitar seleccionados",
    "Repair / Reinstall": "Reparar / reinstalar",
    "Keyboard Shortcuts Reference": "Referencia de atajos de teclado",
    "Customize Shortcuts...": "Personalizar atajos...",
    "Search shortcuts by action name, key, or category...": "Buscar atajos por acción, tecla o categoría...",
    "Find in transcript...": "Buscar en la transcripción...",
    "Search script...": "Buscar en el guion...",

    # --- Word Count & Timing Dialog ---
    "Word Count & Timing": "Conteo de palabras y tiempos",
    "Selection": "Selección",
    "Full Transcript": "Transcripción completa",
    "Selected Segment": "Segmento seleccionado",
    "Story Builder Script": "Guion del Constructor de notas",
    "Words:": "Palabras:",
    "Characters:": "Caracteres:",
    "Paragraphs:": "Párrafos:",
    "Duration:": "Duración:",
    "Total Duration:": "Duración total:",
    "Active Words:": "Palabras activas:",
    "Audio Clips:": "Clips de audio:",
    "Written Narration:": "Narración escrita:",
    "Inserted Silence:": "Silencio insertado:",
    "Muted Clips (Excluded):": "Clips silenciados (excluidos):",
    "Deleted Cuts (Excluded):": "Cortes eliminados (excluidos):",
    "Total Runtime:": "Duración total del guion:",
    "By Speaker": "Por locutor",
    "Speaker": "Locutor",
    "Words": "Palabras",
    "Time": "Tiempo",
    "Share": "Proporción",
    "Copy Summary": "Copiar resumen",
    "Copied": "Copiado",
    # --- REAPER Render & Return Dialog (reaper_return_dialog.py) ---
    "Returned from REAPER": "Devuelto desde REAPER",
    "Processed REAPER Master Ready for Standard View": "Máster procesado de REAPER listo para Vista estándar",
    "Processed REAPER Audio Ready": "Audio procesado de REAPER listo",
    "Your REAPER mixdown finished rendering. Open the finished master directly in Standard View (Ready to Publish) with all transcript text, word timestamps, and speaker labels automatically aligned — no re-transcription required.": "La mezcla de REAPER terminó de renderizarse. Abra el máster terminado directamente en Vista estándar (listo para publicar) con todo el texto, las marcas de tiempo por palabra y las etiquetas de locutor alineadas automáticamente, sin volver a transcribir.",
    "A processed audio render from REAPER was detected. Apply it in Standard View now? Your transcript, word timestamps, and segments will be preserved, and you can revert to the original audio at any time.": "Se detectó un audio procesado desde REAPER. ¿Aplicarlo ahora en Vista estándar? Se conservarán su transcripción, marcas de tiempo y segmentos, y podrá volver al audio original en cualquier momento.",
    "Import REAPER regions as Segments": "Importar regiones de REAPER como segmentos",
    "Import REAPER point markers as Editorial Comments": "Importar marcadores de punto de REAPER como comentarios editoriales",
    "Open Master in Standard View (Ready to Publish)": "Abrir máster en Vista estándar (listo para publicar)",
    "Keep Editing in Story Builder": "Seguir editando en Story Builder",
    "Apply in Standard View": "Aplicar en Vista estándar",
    # --- One-Click Finish in REAPER & Advanced Sync Menus (3.2 & 3.3) ---
    "Finish in REAPER": "Finalizar en REAPER",
    "Finish in REAPER (One-Click)": "Finalizar en REAPER (un clic)",
    "Finish in &REAPER (One-Click)": "Finalizar en &REAPER (un clic)",
    "Send to REAPER with Options... (Ctrl+Shift+R)": "Enviar a REAPER con opciones... (Ctrl+Shift+R)",
    "Advanced REAPER Sync": "Sincronización avanzada de REAPER",
    "&Advanced REAPER Sync": "Sincronización &avanzada de REAPER",
    # --- WordPress Update Scope ---
    "Update Scope:": "Alcance de actualización:",
    "Full Post (Content, Title & Metadata)": "Publicación completa (contenido, título y metadatos)",
    "Update Transcript Only (Keep Title, Audio & Metadata)": "Actualizar solo la transcripción (conservar título, audio y metadatos)",
    "Update Audio Only (Keep Title, Transcript & Metadata)": "Actualizar solo el audio (conservar título, transcripción y metadatos)",
    # --- Compact Export Center & Update Tab ---
    "Export To:": "Exportar a:",
    "Export Scope:": "Alcance de exportación:",
    "Update && Schedule": "Actualizar y programar",
}

# Build strict reverse mapping for collision-free ES -> EN switching.
ES_TO_EN: Dict[str, str] = {es: en for en, es in EN_TO_ES.items()}

# Window title prefixes that carry dynamic suffixes (e.g. app name or project name).
_TITLE_PREFIX_EN_TO_ES: Dict[str, str] = {
    "Preferences — ": "Preferencias — ",
    "User Guides & Documentation — ": "Guías de usuario y documentación — ",
    "ID3 Tag Editor — ": "Editor de etiquetas ID3 — ",
    "Find and Replace — ": "Buscar y reemplazar — ",
}
_TITLE_PREFIX_ES_TO_EN: Dict[str, str] = {v: k for k, v in _TITLE_PREFIX_EN_TO_ES.items()}


def normalize_ui_language(lang: Optional[str]) -> str:
    """Normalize any UI language code to 'en' or 'es'."""
    val = str(lang or "en").strip().lower()
    return "es" if val.startswith("es") else "en"


def get_ui_language(obj: Any = None) -> str:
    """Resolve active UI language ('en' or 'es') from widget ancestry or QSettings."""
    cur = obj
    seen = set()
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        lang = getattr(cur, "language", None)
        if isinstance(lang, str) and lang.strip():
            return normalize_ui_language(lang)
        parent_fn = getattr(cur, "parent", None)
        cur = parent_fn() if callable(parent_fn) else None
    try:
        from PySide6.QtCore import QSettings
        from core_utils import INTERNAL_APP_ID
        saved = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID).value("language", "en")
        return normalize_ui_language(str(saved))
    except Exception:
        return "en"


def tr_ui(text: str, lang: str = "en") -> str:
    """Translate a known UI string into the target UI language ('en' or 'es')."""
    if not text:
        return text
    target = normalize_ui_language(lang)
    table = EN_TO_ES if target == "es" else ES_TO_EN
    if text in table:
        return table[text]
    prefixes = _TITLE_PREFIX_EN_TO_ES if target == "es" else _TITLE_PREFIX_ES_TO_EN
    for src_prefix, dst_prefix in prefixes.items():
        if text.startswith(src_prefix):
            return dst_prefix + text[len(src_prefix):]
    return text


def localize_widget_tree(root: Any, lang: Optional[str] = None) -> None:
    """Idempotently translate all matching UI widgets under `root` to `lang` ('en' or 'es').

    Safe to call repeatedly when switching EN -> ES -> EN at runtime, and safe in
    headless mock environments. Never modifies transcription or translation language state.
    """
    if root is None:
        return
    target = normalize_ui_language(lang if lang is not None else get_ui_language(root))

    try:
        from PySide6.QtGui import QAction
        from PySide6.QtWidgets import (
            QCheckBox,
            QDialogButtonBox,
            QGroupBox,
            QLabel,
            QLineEdit,
            QMenu,
            QPushButton,
            QRadioButton,
            QTabWidget,
            QToolButton,
        )
    except Exception:
        return

    # Window title
    if hasattr(root, "windowTitle") and hasattr(root, "setWindowTitle"):
        try:
            wt = root.windowTitle()
            new_wt = tr_ui(wt, target)
            if new_wt != wt:
                root.setWindowTitle(new_wt)
        except Exception:
            pass

    find_children = getattr(root, "findChildren", None)
    if not callable(find_children):
        return

    # Menus (top-level menubar menus and submenus)
    for menu in find_children(QMenu):
        try:
            t = menu.title()
            nt = tr_ui(t, target)
            if nt != t:
                menu.setTitle(nt)
        except Exception:
            pass

    # Actions
    for act in find_children(QAction):
        try:
            t = act.text()
            nt = tr_ui(t, target)
            if nt != t:
                act.setText(nt)
        except Exception:
            pass

    # Text-bearing widgets (Labels, PushButtons, ToolButtons, CheckBoxes, RadioButtons)
    for cls in (QLabel, QPushButton, QToolButton, QCheckBox, QRadioButton):
        for w in find_children(cls):
            try:
                t = w.text()
                nt = tr_ui(t, target)
                if nt != t:
                    w.setText(nt)
            except Exception:
                pass

    # GroupBoxes
    for gb in find_children(QGroupBox):
        try:
            t = gb.title()
            nt = tr_ui(t, target)
            if nt != t:
                gb.setTitle(nt)
        except Exception:
            pass

    # TabWidget tab labels
    for tw in find_children(QTabWidget):
        try:
            for idx in range(tw.count()):
                t = tw.tabText(idx)
                nt = tr_ui(t, target)
                if nt != t:
                    tw.setTabText(idx, nt)
        except Exception:
            pass

    # LineEdit placeholder texts
    for le in find_children(QLineEdit):
        try:
            ph = le.placeholderText()
            nph = tr_ui(ph, target)
            if nph != ph:
                le.setPlaceholderText(nph)
        except Exception:
            pass

    # Standard buttons inside QDialogButtonBox
    for bb in find_children(QDialogButtonBox):
        try:
            for btn in bb.buttons():
                t = btn.text()
                clean = t.replace("&", "")
                nt = tr_ui(t, target)
                if nt == t and clean != t:
                    nt = tr_ui(clean, target)
                if nt != t and nt != clean:
                    btn.setText(nt)
        except Exception:
            pass
