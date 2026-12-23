"""ID3 Tag Editor module for Radio & TV Segmenter.

Provides full ID3v2 reading, writing, and PySide6 UI dialog for MP3 audio files.
Uses mutagen if available, with a complete pure-Python ID3v2.3 parser and writer fallback.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QTextEdit,
    QComboBox,
    QPushButton,
    QLabel,
    QFileDialog,
    QInputDialog,
    QMessageBox,
    QGroupBox,
    QScrollArea,
    QWidget,
)

from core_utils import make_dialog_maximizable
from id3_tags import (
    HAS_MUTAGEN,
    _decode_synchsafe,
    _encode_synchsafe,
    apply_id3_preset_to_tags,
    build_chapters_from_assembly_project,
    build_chapters_from_stories,
    build_mp3_export_id3_tags,
    delete_id3_preset,
    deserialize_id3_tags_from_project,
    empty_id3_tags,
    get_id3_presets_path,
    get_project_id3_tags,
    has_any_id3_tags,
    is_story_builder_active as _is_story_builder_active,
    load_id3_presets,
    normalize_id3_chapters,
    read_id3_tags,
    save_id3_preset,
    serialize_id3_tags_for_project,
    set_project_id3_tags,
    write_id3_tags,
)


class ID3TagEditorDialog(QDialog):
    """PySide6 GUI Dialog for viewing, editing, auto-filling, and saving ID3 tags for MP3 files and WAV/project exports."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        mp3_path: Optional[str] = None,
        *,
        assembly_project: Any = None,
        suggested_preset_name: str = "",
        preset_mode: bool = False,
        initial_preset_name: str = "",
    ):
        super().__init__(parent)
        self.main_window = parent
        self._assembly_project = assembly_project
        self._suggested_preset_name = str(suggested_preset_name or "").strip()
        self._preset_mode: bool = bool(preset_mode)
        self._initial_preset_name: str = str(initial_preset_name or "").strip()
        self.last_saved_preset_name: str = ""
        self.preset_name_edit: Optional[QLineEdit] = None
        self.mp3_path = mp3_path or ""
        self._project_mode: bool = False
        self._loaded_chapters: list = []
        self.cover_bytes: Optional[bytes] = None
        self.cover_mime: str = "image/jpeg"

        self.setWindowTitle(
            "ID3 Show Preset Editor — Radio & TV Segmenter"
            if self._preset_mode
            else "ID3 Tag Editor — Radio & TV Segmenter"
        )
        self.setMinimumSize(740, 440)
        self.resize(920, 650)
        make_dialog_maximizable(self)

        self._build_ui()
        self._refresh_presets_combo(select_name=self._initial_preset_name if self._preset_mode else "")

        # Auto-load: preset mode -> explicit MP3 path -> Story Builder project -> active MP3 or non-MP3 (e.g. WAV) project
        if self._preset_mode:
            presets = load_id3_presets()
            preset_tags = presets.get(self._initial_preset_name) if self._initial_preset_name else None
            if preset_tags is not None:
                self._apply_tags_to_form(preset_tags)
                if self.preset_name_edit is not None:
                    self.preset_name_edit.setText(self._initial_preset_name)
                self.status_lbl.setText(
                    f"Editing ID3 Show Preset '{self._initial_preset_name}'. Click 'Save Show Preset' to save and link it."
                )
                self.status_lbl.setStyleSheet("font-size: 12px; color: #2e7d32; font-weight: bold;")
            else:
                self.status_lbl.setText(
                    "Fill in recurring show metadata and cover art, then click 'Save Show Preset' to save and link it."
                )
                self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")
        elif self.mp3_path and Path(self.mp3_path).is_file() and self.mp3_path.lower().endswith(".mp3"):
            self._project_mode = False
            self.path_edit.setText(str(Path(self.mp3_path).resolve()))
            self.load_tags_from_file()
        elif self._assembly_project is not None or _is_story_builder_active(self.main_window):
            self._enter_project_export_mode()
        elif self.main_window and hasattr(self.main_window, "audio_file") and self.main_window.audio_file:
            cand = str(self.main_window.audio_file)
            if cand.lower().endswith(".mp3") and Path(cand).is_file():
                self._project_mode = False
                self.mp3_path = cand
                self.path_edit.setText(str(Path(cand).resolve()))
                self.load_tags_from_file()
            else:
                self._enter_project_export_mode()
        elif self.main_window is not None:
            self._enter_project_export_mode()

        self._sync_mode_ui()

        import ui_i18n

        ui_i18n.localize_widget_tree(self, ui_i18n.get_ui_language(parent))

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        # Header Title
        header_lbl = QLabel(
            "ID3 Show Preset Editor"
            if self._preset_mode
            else "MP3 Metadata & ID3 Tag Editor"
        )
        header_lbl.setStyleSheet("font-size: 15px; font-weight: bold;")
        layout.addWidget(header_lbl)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll_body = QWidget(scroll_area)
        body_layout = QVBoxLayout(scroll_body)
        body_layout.setContentsMargins(0, 0, 4, 0)
        body_layout.setSpacing(12)
        scroll_area.setWidget(scroll_body)
        layout.addWidget(scroll_area, 1)

        # File / Project Target Selector Row
        file_box = QGroupBox("Target Audio / Project")
        file_layout = QHBoxLayout(file_box)
        file_layout.setContentsMargins(10, 10, 10, 10)
        file_layout.setSpacing(8)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select an MP3 file or edit tags for project MP3 export...")
        self.path_edit.setReadOnly(True)
        file_layout.addWidget(self.path_edit, 1)

        browse_btn = QPushButton("Browse MP3...")
        browse_btn.clicked.connect(self._browse_mp3)
        file_layout.addWidget(browse_btn)

        if self._assembly_project is not None or self.main_window is not None:
            load_active_btn = QPushButton("Use Active Project")
            load_active_btn.setToolTip("Load active audio file or project MP3 export tags")
            load_active_btn.clicked.connect(self._load_active_audio)
            file_layout.addWidget(load_active_btn)

        self._file_box = file_box
        body_layout.addWidget(file_box)
        self._file_box.setVisible(not self._preset_mode)

        # Reusable Show Presets Row
        preset_box = QGroupBox("Show Preset", self)
        preset_outer_layout = QVBoxLayout(preset_box)
        preset_outer_layout.setContentsMargins(10, 8, 10, 8)
        preset_outer_layout.setSpacing(8)

        if self._preset_mode:
            name_row = QHBoxLayout()
            name_row.setSpacing(8)
            name_row.addWidget(QLabel("Preset Name:", preset_box))
            self.preset_name_edit = QLineEdit(preset_box)
            self.preset_name_edit.setPlaceholderText("e.g., Block by Block")
            self.preset_name_edit.setText(self._initial_preset_name or self._suggested_preset_name)
            name_row.addWidget(self.preset_name_edit, 1)
            preset_outer_layout.addLayout(name_row)

        preset_layout = QHBoxLayout()
        preset_layout.setSpacing(8)

        self.preset_combo = QComboBox(preset_box)
        self.preset_combo.setToolTip("Apply recurring show metadata (artist, album, genre, publisher, composer, comments, and cover art)")
        self.preset_combo.currentIndexChanged.connect(self._on_preset_combo_changed)
        preset_layout.addWidget(self.preset_combo, 1)

        self.apply_preset_btn = QPushButton("Apply", preset_box)
        self.apply_preset_btn.setToolTip("Apply the selected Show Preset while preserving the current episode title, year, and track")
        self.apply_preset_btn.clicked.connect(self._apply_selected_preset)
        preset_layout.addWidget(self.apply_preset_btn)

        self.save_preset_btn = QPushButton("Save Preset...", preset_box)
        self.save_preset_btn.setToolTip("Save current show fields and cover art as a reusable Show Preset")
        self.save_preset_btn.clicked.connect(self._save_current_as_preset)
        preset_layout.addWidget(self.save_preset_btn)
        self.save_preset_btn.setVisible(not self._preset_mode)

        self.delete_preset_btn = QPushButton("Delete", preset_box)
        self.delete_preset_btn.setToolTip("Delete the selected Show Preset")
        self.delete_preset_btn.clicked.connect(self._delete_selected_preset)
        preset_layout.addWidget(self.delete_preset_btn)

        preset_outer_layout.addLayout(preset_layout)
        body_layout.addWidget(preset_box)

        # Tag Form Fields
        form_box = QGroupBox("ID3v2 Metadata Fields")
        form_layout = QFormLayout(form_box)
        form_layout.setContentsMargins(12, 14, 12, 14)
        form_layout.setSpacing(10)

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Track Title / Story Name (TIT2)")
        form_layout.addRow("Title:", self.title_edit)

        self.artist_edit = QLineEdit()
        self.artist_edit.setPlaceholderText("Artist / Speaker / Station Host (TPE1)")
        form_layout.addRow("Artist / Host:", self.artist_edit)

        self.album_edit = QLineEdit()
        self.album_edit.setPlaceholderText("Album / Broadcast / Show Title (TALB)")
        form_layout.addRow("Album / Show:", self.album_edit)

        year_track_row = QHBoxLayout()
        self.year_edit = QLineEdit()
        self.year_edit.setPlaceholderText("2026")
        self.year_edit.setMaximumWidth(120)
        year_track_row.addWidget(self.year_edit)

        year_track_row.addWidget(QLabel("Track / No.:"))
        self.track_edit = QLineEdit()
        self.track_edit.setPlaceholderText("1/1")
        self.track_edit.setMaximumWidth(100)
        year_track_row.addWidget(self.track_edit)
        year_track_row.addStretch()

        form_layout.addRow("Year & Track:", year_track_row)

        genre_pub_row = QHBoxLayout()
        self.genre_combo = QComboBox()
        self.genre_combo.setEditable(True)
        self.genre_combo.addItems([
            "Broadcast",
            "News",
            "Podcast",
            "Speech",
            "Talk Radio",
            "Interview",
            "Journalism",
            "Audiobook",
            "Music",
            "Other",
        ])
        genre_pub_row.addWidget(self.genre_combo, 1)

        genre_pub_row.addWidget(QLabel("Publisher / Call Sign:"))
        self.pub_edit = QLineEdit()
        self.pub_edit.setPlaceholderText("Station / Network (TPUB)")
        genre_pub_row.addWidget(self.pub_edit, 1)

        form_layout.addRow("Genre & Publisher:", genre_pub_row)

        self.composer_edit = QLineEdit()
        self.composer_edit.setPlaceholderText("Producer / Segment Editor (TCOM)")
        form_layout.addRow("Composer / Editor:", self.composer_edit)

        self._form_layout = form_layout
        self._year_track_row = year_track_row

        self._preset_episode_note = QLabel(
            "Note: Episode Title, Year, and Track stay per-episode and are not stored in Show Presets.",
            form_box,
        )
        self._preset_episode_note.setWordWrap(True)
        self._preset_episode_note.setStyleSheet("color: #94a3b8; font-size: 11px;")
        form_layout.addRow(self._preset_episode_note)

        # Two-column layout: Metadata fields on left, Comments & Cover Artwork on right
        columns_row = QHBoxLayout()
        columns_row.setSpacing(12)
        columns_row.addWidget(form_box, 3)

        right_col = QVBoxLayout()
        right_col.setSpacing(10)

        comment_box = QGroupBox("Comments (COMM)")
        comment_layout = QVBoxLayout(comment_box)
        comment_layout.setContentsMargins(10, 10, 10, 10)
        self.comment_edit = QTextEdit()
        self.comment_edit.setPlaceholderText("Description, story summary, or segment comments (COMM)...")
        self.comment_edit.setMinimumHeight(80)
        comment_layout.addWidget(self.comment_edit)
        right_col.addWidget(comment_box, 1)

        # Cover Art Section
        art_box = QGroupBox("Cover Artwork (APIC)")
        art_layout = QHBoxLayout(art_box)
        art_layout.setContentsMargins(12, 10, 12, 10)

        self.art_preview = QLabel("No Cover Art")
        self.art_preview.setWordWrap(True)
        self.art_preview.setFixedSize(96, 96)
        self.art_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.art_preview.setStyleSheet("border: 1px dashed #aaa; border-radius: 4px; color: #777; font-size: 11px;")
        art_layout.addWidget(self.art_preview)

        art_btn_vbox = QVBoxLayout()
        art_btn_vbox.setSpacing(6)

        load_art_btn = QPushButton("Choose Image...")
        load_art_btn.clicked.connect(self._browse_cover_art)
        art_btn_vbox.addWidget(load_art_btn)

        clear_art_btn = QPushButton("Remove Art")
        clear_art_btn.clicked.connect(self._clear_cover_art)
        art_btn_vbox.addWidget(clear_art_btn)

        art_btn_vbox.addStretch()
        art_layout.addLayout(art_btn_vbox, 1)

        right_col.addWidget(art_box)
        columns_row.addLayout(right_col, 2)
        body_layout.addLayout(columns_row)

        # Apply preset-mode row visibility after layout attachment (Zero-Flash Parenting)
        self._form_layout.setRowVisible(self.title_edit, not self._preset_mode)
        self._form_layout.setRowVisible(self._year_track_row, not self._preset_mode)
        self._form_layout.setRowVisible(self._preset_episode_note, self._preset_mode)

        # Status & Action Buttons
        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet("font-size: 12px; color: #555;")
        layout.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        if self.main_window and not self._preset_mode:
            autofill_btn = QPushButton("Auto-Fill from Project")
            autofill_btn.setToolTip("Auto-populate tags using active project name, story titles, and speaker labels")
            autofill_btn.clicked.connect(lambda _checked=False: self._autofill_from_project())
            btn_row.addWidget(autofill_btn)

        btn_row.addStretch()

        self.save_btn = QPushButton("Save ID3 Tags")
        self.save_btn.setStyleSheet("font-weight: bold; padding: 6px 18px;")
        self.save_btn.clicked.connect(self.save_tags)
        btn_row.addWidget(self.save_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)

    def _sync_mode_ui(self):
        if self._preset_mode:
            self.save_btn.setText("Save Show Preset")
            self.save_btn.setToolTip(
                "Save these recurring show fields and cover art as an ID3 Show Preset and link it to the Show Profile"
            )
        elif self._project_mode:
            self.save_btn.setText("Save Project ID3 Tags")
            self.save_btn.setToolTip("Save these ID3 tags to the project so they are applied automatically when exporting the full episode as MP3")
        else:
            self.save_btn.setText("Save ID3 Tags")
            self.save_btn.setToolTip("Write these ID3v2 tags directly to the selected MP3 file")

    def _apply_tags_to_form(self, tags: Dict[str, Any]) -> None:
        self.title_edit.setText(str(tags.get("title", "") or ""))
        self.artist_edit.setText(str(tags.get("artist", "") or ""))
        self.album_edit.setText(str(tags.get("album", "") or ""))
        self.year_edit.setText(str(tags.get("year", "") or ""))
        self.track_edit.setText(str(tags.get("track", "") or ""))

        genre = str(tags.get("genre", "") or "")
        if genre:
            idx = self.genre_combo.findText(genre)
            if idx >= 0:
                self.genre_combo.setCurrentIndex(idx)
            else:
                self.genre_combo.setCurrentText(genre)

        self.pub_edit.setText(str(tags.get("publisher", "") or ""))
        self.composer_edit.setText(str(tags.get("composer", "") or ""))
        self.comment_edit.setPlainText(str(tags.get("comment", "") or ""))

        self.cover_bytes = tags.get("cover_bytes")
        self.cover_mime = tags.get("cover_mime") or "image/jpeg"
        self._update_art_preview()

    def _collect_tags_from_form(self) -> Dict[str, Any]:
        return {
            "title": self.title_edit.text().strip(),
            "artist": self.artist_edit.text().strip(),
            "album": self.album_edit.text().strip(),
            "year": self.year_edit.text().strip(),
            "track": self.track_edit.text().strip(),
            "genre": self.genre_combo.currentText().strip(),
            "publisher": self.pub_edit.text().strip(),
            "composer": self.composer_edit.text().strip(),
            "comment": self.comment_edit.toPlainText().strip(),
            "cover_bytes": self.cover_bytes,
            "cover_mime": self.cover_mime,
        }

    def _enter_project_export_mode(self) -> None:
        """Load project-level ID3 tags for non-MP3 sources (e.g. WAV) or Story Builder exports."""
        self._project_mode = True
        self.mp3_path = ""

        if self._assembly_project is not None:
            proj_label = str(getattr(self._assembly_project, "title", "") or "Story Builder").strip()
            self.path_edit.setText(f"{proj_label} (Project ID3 tags — applied when exporting as MP3)")
            saved = deserialize_id3_tags_from_project(getattr(self._assembly_project, "id3_tags", None))
        elif _is_story_builder_active(self.main_window):
            ws = getattr(self.main_window, "story_builder_workspace", None)
            proj = ws.get_project() if (ws is not None and hasattr(ws, "get_project")) else None
            proj_label = str(getattr(proj, "title", "") or "Story Builder").strip()
            self.path_edit.setText(f"{proj_label} (Project ID3 tags — applied when exporting as MP3)")
            saved = get_project_id3_tags(self.main_window)
        else:
            audio_file = getattr(self.main_window, "audio_file", None) if self.main_window else None
            src_name = Path(audio_file).name if audio_file else "Active Project"
            self.path_edit.setText(f"{src_name} (Project ID3 tags — applied to full-episode MP3 export)")
            saved = get_project_id3_tags(self.main_window)

        if has_any_id3_tags(saved):
            self._apply_tags_to_form(saved)
            self.status_lbl.setText("Loaded saved project ID3 tags (applied automatically on full-episode MP3 export).")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #2e7d32; font-weight: bold;")
        else:
            self._autofill_from_project(silent=True)
            self.status_lbl.setText(
                "Populated for project MP3 export. Click 'Save Project ID3 Tags' to apply on full-episode MP3 export."
            )
            self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")

        self._sync_mode_ui()

    def _browse_mp3(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select MP3 File",
            str(Path.home()),
            "MP3 Audio Files (*.mp3);;All Files (*.*)",
        )
        if file_path:
            self._project_mode = False
            self.mp3_path = file_path
            self.path_edit.setText(str(Path(file_path).resolve()))
            self.load_tags_from_file()
            self._sync_mode_ui()

    def _load_active_audio(self):
        if self._assembly_project is not None or _is_story_builder_active(self.main_window):
            self._enter_project_export_mode()
            return
        if self.main_window and hasattr(self.main_window, "audio_file") and self.main_window.audio_file:
            path_str = str(self.main_window.audio_file)
            if path_str.lower().endswith(".mp3") and Path(path_str).is_file():
                self._project_mode = False
                self.mp3_path = path_str
                self.path_edit.setText(str(Path(path_str).resolve()))
                self.load_tags_from_file()
                self._sync_mode_ui()
                return
        self._enter_project_export_mode()

    def _refresh_presets_combo(self, select_name: str = "") -> None:
        presets = load_id3_presets()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        placeholder = (
            "Select a show preset..."
            if presets
            else "(No ID3 presets saved yet — fill fields below and click Save Preset...)"
        )
        self.preset_combo.addItem(placeholder, "")
        for name in presets.keys():
            self.preset_combo.addItem(name, name)
        if select_name:
            idx = self.preset_combo.findData(select_name)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
        self.preset_combo.blockSignals(False)
        self._sync_preset_buttons()

    def _sync_preset_buttons(self) -> None:
        has_sel = bool(self.preset_combo.currentData())
        self.apply_preset_btn.setEnabled(has_sel)
        self.delete_preset_btn.setEnabled(has_sel)

    def _on_preset_combo_changed(self) -> None:
        self._sync_preset_buttons()
        if str(self.preset_combo.currentData() or "").strip():
            self._apply_selected_preset()

    def _apply_selected_preset(self) -> None:
        preset_name = str(self.preset_combo.currentData() or "").strip()
        if not preset_name:
            return
        presets = load_id3_presets()
        preset_tags = presets.get(preset_name)
        if not preset_tags:
            return
        if self._preset_mode:
            if self.preset_name_edit is not None:
                self.preset_name_edit.setText(preset_name)
            self._apply_tags_to_form(preset_tags)
            self.status_lbl.setText(f"Loaded show preset: {preset_name}")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")
            return
        merged = apply_id3_preset_to_tags(self._collect_tags_from_form(), preset_tags)
        self._apply_tags_to_form(merged)
        self.status_lbl.setText(f"Applied show preset: {preset_name} (episode title, year, and track preserved)")
        self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")

    def _save_current_as_preset(self) -> None:
        default_name = (
            str(self.preset_combo.currentData() or "").strip()
            or self._suggested_preset_name
            or self.album_edit.text().strip()
            or self.pub_edit.text().strip()
        )
        name, ok = QInputDialog.getText(
            self,
            "Save Show Preset",
            "Enter a name for this reusable ID3 Show Preset:",
            text=default_name,
        )
        if not ok:
            return
        clean_name = str(name or "").strip()
        if not clean_name:
            QMessageBox.warning(self, "Invalid Name", "Please enter a non-empty preset name.")
            return
        try:
            save_id3_preset(clean_name, self._collect_tags_from_form())
            self.last_saved_preset_name = clean_name
            self._refresh_presets_combo(select_name=clean_name)
            self.status_lbl.setText(f"Saved show preset: {clean_name}")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #2e7d32; font-weight: bold;")
        except Exception as exc:
            QMessageBox.critical(self, "Preset Error", f"Failed to save show preset:\n{exc}")

    def _delete_selected_preset(self) -> None:
        preset_name = str(self.preset_combo.currentData() or "").strip()
        if not preset_name:
            return
        reply = QMessageBox.question(
            self,
            "Delete Show Preset",
            f"Delete the show preset '{preset_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        if delete_id3_preset(preset_name):
            self._refresh_presets_combo()
            self.status_lbl.setText(f"Deleted show preset: {preset_name}")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #555;")

    def load_tags_from_file(self):
        if not self.mp3_path or not Path(self.mp3_path).is_file():
            return

        tags = read_id3_tags(self.mp3_path)
        self._loaded_chapters = list(tags.get("chapters") or [])
        self._apply_tags_to_form(tags)

        chap_note = f" ({len(self._loaded_chapters)} chapters)" if self._loaded_chapters else ""
        self.status_lbl.setText(f"Loaded tags from: {Path(self.mp3_path).name}{chap_note}")
        self.status_lbl.setStyleSheet("font-size: 12px; color: #2e7d32; font-weight: bold;")

    def _update_art_preview(self):
        if self.cover_bytes:
            pixmap = QPixmap()
            if pixmap.loadFromData(self.cover_bytes):
                scaled = pixmap.scaled(
                    96, 96,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.art_preview.setPixmap(scaled)
                self.art_preview.setText("")
                return
        self.art_preview.setPixmap(QPixmap())
        self.art_preview.setText("No Cover Art")

    def _browse_cover_art(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Cover Image",
            str(Path.home()),
            "Image Files (*.jpg *.jpeg *.png *.webp);;All Files (*.*)",
        )
        if file_path and Path(file_path).is_file():
            try:
                max_cover_bytes = 25 * 1024 * 1024
                if Path(file_path).stat().st_size > max_cover_bytes:
                    QMessageBox.warning(
                        self,
                        "Cover Image Too Large",
                        "Please select a cover image smaller than 25 MB.",
                    )
                    return
                with open(file_path, "rb") as f:
                    self.cover_bytes = f.read(max_cover_bytes + 1)

                suffix = Path(file_path).suffix.lower()
                if suffix in (".png",):
                    self.cover_mime = "image/png"
                elif suffix in (".webp",):
                    self.cover_mime = "image/webp"
                else:
                    self.cover_mime = "image/jpeg"

                self._update_art_preview()
                self.status_lbl.setText("New cover art selected (unsaved)")
            except Exception as exc:
                QMessageBox.warning(self, "Image Error", f"Failed to load image:\n{exc}")

    def _clear_cover_art(self):
        self.cover_bytes = None
        self._update_art_preview()
        self.status_lbl.setText("Cover art removed (unsaved)")

    def _autofill_from_project(self, silent: bool = False):
        now_year = str(datetime.datetime.now().year)
        self.year_edit.setText(now_year)
        self.composer_edit.setText("Radio & TV Segmenter")

        # Story Builder project autofill
        asm_proj = self._assembly_project
        if asm_proj is None and _is_story_builder_active(self.main_window):
            ws = getattr(self.main_window, "story_builder_workspace", None)
            if ws is not None and hasattr(ws, "get_project"):
                asm_proj = ws.get_project()

        if asm_proj is not None:
            proj_title = str(getattr(asm_proj, "title", "") or "").strip()
            if proj_title:
                self.title_edit.setText(proj_title)
                self.album_edit.setText(proj_title)
            speakers = sorted(
                {
                    str(getattr(c, "speaker", "") or "").strip()
                    for c in (getattr(asm_proj, "clips", None) or [])
                    if str(getattr(c, "speaker", "") or "").strip().lower() not in ("", "unknown", "speaker")
                }
            )
            if speakers:
                self.artist_edit.setText(", ".join(speakers))
            if not silent:
                self.status_lbl.setText("Auto-filled metadata from Story Builder project.")
                self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")
            return

        if not self.main_window:
            return

        # Standard project name or media name
        proj_name = ""
        if hasattr(self.main_window, "project_file") and self.main_window.project_file:
            proj_name = Path(self.main_window.project_file).stem
        elif hasattr(self.main_window, "audio_file") and self.main_window.audio_file:
            proj_name = Path(self.main_window.audio_file).stem

        if proj_name:
            self.album_edit.setText(proj_name)

        # Collect story titles and speakers from main window
        stories = getattr(self.main_window, "stories", [])
        if stories:
            first_story = stories[0]
            title_cand = getattr(first_story, "title", "") or getattr(first_story, "suggestion", "")
            if title_cand:
                self.title_edit.setText(title_cand)

            speakers = set()
            for s in stories:
                spk = getattr(s, "speaker", "") or getattr(s, "speaker_label", "")
                if spk and spk.lower() not in ("unknown", "speaker"):
                    speakers.add(spk)

            if speakers:
                self.artist_edit.setText(", ".join(sorted(speakers)))

            self.track_edit.setText(f"1/{len(stories)}")

            # Auto comment with story outline
            summary_lines = [f"Stories in Broadcast ({len(stories)} total):"]
            for idx, st in enumerate(stories[:5], 1):
                st_title = getattr(st, "title", "") or f"Story {idx}"
                summary_lines.append(f"{idx}. {st_title}")
            if len(stories) > 5:
                summary_lines.append(f"... and {len(stories)-5} more stories.")
            self.comment_edit.setPlainText("\n".join(summary_lines))
        elif proj_name:
            self.title_edit.setText(proj_name)

        if not silent:
            self.status_lbl.setText("Auto-filled metadata from active project.")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #1976d2; font-weight: bold;")

    def save_tags(self):
        tags = self._collect_tags_from_form()

        if self._preset_mode:
            clean_name = (
                (self.preset_name_edit.text().strip() if self.preset_name_edit is not None else "")
                or self._suggested_preset_name
                or self.album_edit.text().strip()
            )
            if not clean_name:
                QMessageBox.warning(self, "Invalid Name", "Please enter a non-empty preset name.")
                return
            try:
                save_id3_preset(clean_name, tags)
                self.last_saved_preset_name = clean_name
                self.accept()
            except Exception as exc:
                QMessageBox.critical(self, "Preset Error", f"Failed to save show preset:\n{exc}")
            return

        if self._project_mode:
            set_project_id3_tags(self.main_window, tags, assembly_project=self._assembly_project)
            self.status_lbl.setText("Saved project ID3 tags (will be applied automatically on MP3 export).")
            self.status_lbl.setStyleSheet("font-size: 13px; color: #2e7d32; font-weight: bold;")
            QMessageBox.information(
                self,
                "Project ID3 Tags Saved",
                "ID3v2 tags have been saved to this project and will be applied automatically when you export as MP3.",
            )
            return

        if not self.mp3_path or not Path(self.mp3_path).is_file():
            QMessageBox.warning(self, "Invalid File", "Please select a valid MP3 file or use active project tags before saving.")
            return

        try:
            write_id3_tags(self.mp3_path, tags, chapters=self._loaded_chapters or None)
            # Also sync to project metadata when editing the active project's MP3 file
            active_audio = getattr(self.main_window, "audio_file", None) if self.main_window else None
            if active_audio:
                try:
                    if Path(active_audio).resolve() == Path(self.mp3_path).resolve():
                        set_project_id3_tags(self.main_window, tags)
                except OSError:
                    pass
            self.status_lbl.setText(f"Successfully saved ID3 tags to: {Path(self.mp3_path).name}")
            self.status_lbl.setStyleSheet("font-size: 13px; color: #2e7d32; font-weight: bold;")
            QMessageBox.information(
                self,
                "ID3 Tags Saved",
                f"ID3v2 tags successfully written to:\n{self.mp3_path}",
            )
        except Exception as exc:
            self.status_lbl.setText(f"Error saving ID3 tags: {exc}")
            self.status_lbl.setStyleSheet("font-size: 12px; color: #d32f2f;")
            QMessageBox.critical(self, "Save Error", f"Failed to write ID3 tags to MP3 file:\n{exc}")
