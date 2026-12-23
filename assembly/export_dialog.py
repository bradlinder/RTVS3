"""assembly/export_dialog.py — Story Builder Export Dialog.

Lets users export a Story Builder project as:
  - Rough-Cut Stitched Audio (WAV or MP3, with optional loudness matching)
  - Multi-Track DAW / NLE Timeline (REAPER .rpp, CMX 3600 .edl, FCPXML .fcpxml)
  - Printable Broadcast Script (.docx or .pdf)
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prs_shared import INTERNAL_APP_ID, ffmpeg_path, safe_filename
from .background_worker import StoryBuilderExportWorker
from .model import STORY_BUILDER_NAME, AssemblyProject

_EXPORT_TARGETS = [
    ("Audio Mixdown (WAV)", "wav", "WAV Audio (*.wav)"),
    ("Audio Mixdown (MP3)", "mp3", "MP3 Audio (*.mp3)"),
    ("Standard Project (.rtvs + Lossless WAV)", "standard_wav", "RTVS Project (*.rtvs)"),
    ("Standard Project (.rtvs + MP3)", "standard_mp3", "RTVS Project (*.rtvs)"),
    ("REAPER Multi-Track Project (.rpp)", "rpp", "REAPER Project (*.rpp)"),
    ("CMX 3600 Edit Decision List (.edl)", "edl", "EDL (*.edl)"),
    ("Final Cut Pro / DaVinci XML (.fcpxml)", "fcpxml", "FCPXML (*.fcpxml)"),
    ("Printable Broadcast Script (.docx)", "docx", "Word Document (*.docx)"),
    ("Printable Broadcast Script (.pdf)", "pdf", "PDF Document (*.pdf)"),
]


class StoryBuilderExportDialog(QDialog):
    """Clean modal dialog for exporting a Story Builder project."""

    def __init__(
        self,
        project: AssemblyProject,
        *,
        base_dir: Optional[Path] = None,
        initial_format: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._project = project
        self._base_dir = base_dir
        self._initial_format = str(initial_format or "").strip().lower()
        self._export_worker: Optional[StoryBuilderExportWorker] = None
        self._active_export_label: str = ""
        self._active_export_ext: str = ""
        self._busy_base_msg: str = ""
        self._export_started_at: float = 0.0
        self._active_show_profile: Optional[dict] = None
        self._profile_export_dir: str = ""
        self._profile_filename_prefix: str = ""
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(1000)
        self._elapsed_timer.timeout.connect(self._update_elapsed_status)
        self.open_standard_project_path: Optional[Path] = None
        if self._initial_format in ("standard_wav", "standard_mp3"):
            self.setWindowTitle("Export to Standard Project")
        else:
            self.setWindowTitle(f"Export {STORY_BUILDER_NAME}")
        self.setMinimumSize(580, 260)
        self.resize(740, 380)
        self._build_ui()
        try:
            from ui_i18n import get_ui_language, localize_widget_tree

            localize_widget_tree(self, get_ui_language(parent))
        except Exception:
            pass

    def _build_ui(self) -> None:
        from PySide6.QtWidgets import QFrame, QGroupBox, QScrollArea

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Compact Show Profile selector bar
        sp_row = QHBoxLayout()
        sp_row.setSpacing(8)
        sp_lbl = QLabel("Show Profile:", self)
        self.show_profile_combo = QComboBox(self)
        self.show_profile_combo.setMinimumWidth(160)
        self.show_profile_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.show_profile_combo.setMinimumContentsLength(14)
        self.show_profile_combo.setToolTip(
            "Optionally apply a saved Show Profile's MP3 quality, chapters, ID3 preset, "
            "default output folder, and filename prefix."
        )
        sp_row.addWidget(sp_lbl)
        sp_row.addWidget(self.show_profile_combo, 1)
        self.manage_show_profiles_btn = QPushButton("Manage...", self)
        self.manage_show_profiles_btn.setToolTip("Create or edit Show Profiles.")
        self.manage_show_profiles_btn.clicked.connect(lambda _checked=False: self._open_show_profiles_manager())
        sp_row.addWidget(self.manage_show_profiles_btn)
        layout.addLayout(sp_row)

        columns = QHBoxLayout()
        columns.setSpacing(12)

        # Left column: Format selection & DAW note
        fmt_box = QGroupBox("Export Format", self)
        fmt_vbox = QVBoxLayout(fmt_box)
        fmt_form = QFormLayout()
        self.format_combo = QComboBox(fmt_box)
        for label, _ext, _filt in _EXPORT_TARGETS:
            self.format_combo.addItem(label)
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        fmt_form.addRow("Format:", self.format_combo)
        fmt_vbox.addLayout(fmt_form)

        self.note_label = QLabel(
            "DAW/NLE exports reference your full original source media with non-destructive handles, grouped by Track Role.",
            fmt_box,
        )
        self.note_label.setWordWrap(True)
        fmt_vbox.addWidget(self.note_label)
        fmt_vbox.addStretch(1)
        columns.addWidget(fmt_box, 1)

        # Right column: Audio polish & MP3 metadata options
        opt_box = QGroupBox("Audio Polish && MP3 Options", self)
        opt_form = QFormLayout(opt_box)
        self.loudnorm_check = QCheckBox("Normalize loudness (LUFS)", opt_box)
        self.loudnorm_check.setToolTip("Normalize loudness to EBU R128 / target LUFS")
        self.loudnorm_check.setChecked(bool(getattr(self._project, "preview_normalize_loudness", False)))
        opt_form.addRow(self.loudnorm_check)

        self.lufs_spin = QDoubleSpinBox(opt_box)
        self.lufs_spin.setRange(-30.0, -8.0)
        self.lufs_spin.setDecimals(1)
        self.lufs_spin.setSingleStep(0.5)
        self.lufs_spin.setValue(float(getattr(self._project, "target_lufs", -16.0) or -16.0))
        self.lufs_spin.setSuffix(" LUFS")
        opt_form.addRow("Target Loudness:", self.lufs_spin)

        from .audio_polish import resolve_room_tone_spec

        rt_spec = resolve_room_tone_spec(getattr(self._project, "room_tone", None), base_dir=self._base_dir)
        self._has_room_tone = rt_spec is not None
        self.room_tone_note = QLabel(
            f"Room tone fill active ({rt_spec['duration']:.2f}s sample will fill silence pauses)."
            if rt_spec is not None
            else "",
            opt_box,
        )
        self.room_tone_note.setWordWrap(True)
        opt_form.addRow(self.room_tone_note)

        from export.mp3_quality import MP3_QUALITY_PRESETS, get_saved_mp3_export_quality

        self.mp3_quality_label = QLabel("MP3 Quality:", opt_box)
        self.mp3_quality_combo = QComboBox(opt_box)
        for preset_id, preset_label, _br, _ch in MP3_QUALITY_PRESETS:
            self.mp3_quality_combo.addItem(preset_label, preset_id)
        saved_mp3_q = get_saved_mp3_export_quality()
        mp3_idx = self.mp3_quality_combo.findData(saved_mp3_q)
        self.mp3_quality_combo.setCurrentIndex(mp3_idx if mp3_idx >= 0 else 2)
        self.mp3_quality_combo.setToolTip(
            "CBR bitrate and channel preset for this MP3 export (defaults to Preferences -> Audio Settings)."
        )
        opt_form.addRow(self.mp3_quality_label, self.mp3_quality_combo)

        self.embed_chapters_check = QCheckBox("Embed MP3 chapter markers (CHAP/CTOC)", opt_box)
        self.embed_chapters_check.setToolTip(
            "Write ID3v2.3 chapter markers for each playable clip into the exported MP3 file"
        )
        try:
            settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
            saved_chap = str(settings.value("story_builder_embed_mp3_chapters", "true")).lower() in {"1", "true", "yes"}
        except Exception:
            saved_chap = True
        self.embed_chapters_check.setChecked(saved_chap)
        opt_form.addRow(self.embed_chapters_check)

        self.open_in_standard_check = QCheckBox("Open in Standard View after export", opt_box)
        self.open_in_standard_check.setToolTip(
            "Immediately open the flattened .rtvs project in Standard View for story segmentation, translation, and WordPress/YouTube export"
        )
        self.open_in_standard_check.setChecked(True)
        self.open_in_standard_check.toggled.connect(lambda _c: self._on_format_changed(self.format_combo.currentIndex()))
        opt_form.addRow(self.open_in_standard_check)
        columns.addWidget(opt_box, 1)
        self._populate_show_profiles_combo()
        self.show_profile_combo.currentIndexChanged.connect(lambda _idx: self._on_show_profile_changed())

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_body = QWidget(scroll_area)
        scroll_body.setLayout(columns)
        scroll_area.setWidget(scroll_body)
        layout.addWidget(scroll_area, 1)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("", self)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        btn_row = QHBoxLayout()
        self.edit_id3_btn = QPushButton("Edit ID3 Tags...", self)
        self.edit_id3_btn.setToolTip("Populate ID3 metadata tags and cover art to embed in the exported MP3")
        self.edit_id3_btn.clicked.connect(self._open_id3_editor)
        btn_row.addWidget(self.edit_id3_btn)
        btn_row.addStretch(1)
        self.cancel_btn = QPushButton("Cancel", self)
        self.cancel_btn.clicked.connect(self.reject)
        self.export_btn = QPushButton("Export...", self)
        self.export_btn.setDefault(True)
        self.export_btn.clicked.connect(self._run_export)
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.export_btn)
        layout.addLayout(btn_row)

        initial_idx = 0
        if self._initial_format:
            for i, (_lbl, ext_code, _flt) in enumerate(_EXPORT_TARGETS):
                if ext_code == self._initial_format:
                    initial_idx = i
                    break
        self.format_combo.setCurrentIndex(initial_idx)
        self._on_format_changed(initial_idx)

    def _on_format_changed(self, idx: int) -> None:
        ext = _EXPORT_TARGETS[idx][1] if 0 <= idx < len(_EXPORT_TARGETS) else "wav"
        is_audio = ext in ("wav", "mp3", "standard_wav", "standard_mp3")
        is_mp3 = ext in ("mp3", "standard_mp3")
        is_standard = ext in ("standard_wav", "standard_mp3")
        self.loudnorm_check.setVisible(is_audio)
        self.lufs_spin.setVisible(is_audio)
        self.room_tone_note.setVisible(is_audio and self._has_room_tone)
        self.mp3_quality_label.setVisible(is_mp3)
        self.mp3_quality_combo.setVisible(is_mp3)
        self.embed_chapters_check.setVisible(is_mp3)
        self.edit_id3_btn.setVisible(is_mp3)
        self.open_in_standard_check.setVisible(is_standard)
        if is_standard:
            self.note_label.setText(
                "Renders a finished audio mixdown and saves a Standard .rtvs project with all word timestamps, "
                "speakers, formatting, comments, and narration placeholders remapped (no re-transcription needed)."
            )
            self.export_btn.setText("Render & Open..." if self.open_in_standard_check.isChecked() else "Export...")
        elif ext in ("wav", "mp3"):
            self.note_label.setText(
                "Renders all Story Builder edits, cuts, crossfades, room tone, and audio polish into a single finished audio file."
            )
            self.export_btn.setText("Export...")
        else:
            self.note_label.setText(
                "DAW/NLE exports reference your full original source media with non-destructive handles, grouped by Track Role."
            )
            self.export_btn.setText("Export...")

    def _open_id3_editor(self) -> None:
        try:
            from id3_editor import ID3TagEditorDialog

            before = dict(getattr(self._project, "id3_tags", {}) or {})
            dlg = ID3TagEditorDialog(parent=self, assembly_project=self._project)
            dlg.exec()
            after = dict(getattr(self._project, "id3_tags", {}) or {})
            if after != before:
                p = self.parent()
                top_win = p.window() if (p is not None and hasattr(p, "window")) else p
                if top_win is not None:
                    if hasattr(top_win, "mark_project_dirty"):
                        top_win.mark_project_dirty("Story Builder ID3 tags updated")
                    elif hasattr(top_win, "mark_dirty"):
                        top_win.mark_dirty()
        except Exception as exc:
            QMessageBox.critical(self, "ID3 Tag Editor Error", f"Failed to open ID3 Tag Editor:\n\n{exc}")

    def _update_elapsed_status(self) -> None:
        if not self._busy_base_msg or self._export_started_at <= 0.0:
            return
        secs = max(0, int(time.monotonic() - self._export_started_at))
        mins, rem = divmod(secs, 60)
        self.status_label.setText(f"{self._busy_base_msg} ({mins}:{rem:02d})")

    def _populate_show_profiles_combo(self) -> None:
        from PySide6.QtCore import Qt
        from show_profiles import format_profile_summary, get_active_show_profile_name, load_show_profiles

        none_lbl = "(None — Custom)"
        try:
            from ui_i18n import get_ui_language, tr_ui

            none_lbl = tr_ui(none_lbl, get_ui_language(self.parent()))
        except Exception:
            pass

        profiles = load_show_profiles()
        p = self.parent()
        top_win = p.window() if (p is not None and hasattr(p, "window")) else p
        active_name = get_active_show_profile_name(main_window=top_win)
        self.show_profile_combo.blockSignals(True)
        self.show_profile_combo.clear()
        self.show_profile_combo.addItem(none_lbl, "")
        for name, prof in profiles.items():
            self.show_profile_combo.addItem(name, name)
            self.show_profile_combo.setItemData(
                self.show_profile_combo.count() - 1,
                format_profile_summary(prof),
                Qt.ItemDataRole.ToolTipRole,
            )
        idx = self.show_profile_combo.findData(active_name) if active_name else 0
        self.show_profile_combo.setCurrentIndex(idx if idx >= 0 else 0)
        if idx > 0 and active_name in profiles:
            self._active_show_profile = dict(profiles[active_name])
            self._profile_export_dir = str(profiles[active_name].get("export_dir") or "").strip()
            self._profile_filename_prefix = str(profiles[active_name].get("filename_prefix") or "").strip()
        self.show_profile_combo.blockSignals(False)

    def _open_show_profiles_manager(self) -> None:
        from show_profile_dialog import ShowProfileEditorDialog
        from show_profiles import get_show_profile, load_show_profiles, save_show_profile

        cur_name = str(self.show_profile_combo.currentData() or "").strip()
        cur_prof = get_show_profile(cur_name) if cur_name else None
        p = self.parent()
        top_win = p.window() if (p is not None and hasattr(p, "window")) else p
        dlg = ShowProfileEditorDialog(
            profile=cur_prof,
            existing_names=list(load_show_profiles().keys()),
            settings_store=getattr(top_win, "settings_store", None),
            parent=self,
        )
        if dlg.exec():
            saved = dlg.get_profile()
            if saved:
                save_show_profile(saved, previous_name=cur_name)
                self._populate_show_profiles_combo()
                idx = self.show_profile_combo.findData(saved["name"])
                if idx >= 0:
                    self.show_profile_combo.setCurrentIndex(idx)
                self._on_show_profile_changed()

    def _on_show_profile_changed(self) -> None:
        name = str(self.show_profile_combo.currentData() or "").strip()
        if not name:
            self._active_show_profile = None
            self._profile_export_dir = ""
            self._profile_filename_prefix = ""
            return
        from show_profiles import apply_show_profile_core, get_show_profile

        profile = get_show_profile(name)
        if not profile:
            return
        self._active_show_profile = dict(profile)
        self._profile_export_dir = str(profile.get("export_dir") or "").strip()
        self._profile_filename_prefix = str(profile.get("filename_prefix") or "").strip()

        p = self.parent()
        top_win = p.window() if (p is not None and hasattr(p, "window")) else p
        apply_show_profile_core(profile, main_window=top_win, only_if_empty=False)

        if profile.get("mp3_quality"):
            mp3_idx = self.mp3_quality_combo.findData(profile["mp3_quality"])
            if mp3_idx >= 0:
                self.mp3_quality_combo.setCurrentIndex(mp3_idx)
        if profile.get("embed_mp3_chapters") is not None:
            self.embed_chapters_check.setChecked(bool(profile["embed_mp3_chapters"]))

        preset_name = str(profile.get("id3_preset_name") or "").strip()
        if preset_name and hasattr(self._project, "id3_tags"):
            try:
                from id3_tags import apply_id3_preset_to_tags, load_id3_presets, serialize_id3_tags_for_project

                presets = load_id3_presets()
                ptags = presets.get(preset_name)
                if ptags is None:
                    cf = preset_name.casefold()
                    for k, v in presets.items():
                        if k.casefold() == cf:
                            ptags = v
                            break
                if ptags is not None:
                    cur = getattr(self._project, "id3_tags", None) or {}
                    merged = apply_id3_preset_to_tags(cur, ptags)
                    self._project.id3_tags = serialize_id3_tags_for_project(merged)
            except Exception:
                pass

    def _set_busy(self, busy: bool, message: str = "") -> None:
        self.show_profile_combo.setEnabled(not busy)
        self.format_combo.setEnabled(not busy)
        self.loudnorm_check.setEnabled(not busy)
        self.lufs_spin.setEnabled(not busy)
        self.mp3_quality_combo.setEnabled(not busy)
        self.embed_chapters_check.setEnabled(not busy)
        self.open_in_standard_check.setEnabled(not busy)
        self.edit_id3_btn.setEnabled(not busy)
        self.export_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.setText("Cancel Export" if busy else "Cancel")
        self.progress_bar.setVisible(bool(busy))
        if busy:
            self._busy_base_msg = message
            self._export_started_at = time.monotonic()
            self.status_label.setText(message)
            self._elapsed_timer.start()
        else:
            self._elapsed_timer.stop()
            self._busy_base_msg = ""
            self._export_started_at = 0.0
            self.status_label.setText(message)

    def done(self, result: int) -> None:
        self._elapsed_timer.stop()
        super().done(result)

    def _suggest_standard_project_stem(self, default_dir: Path) -> str:
        """Build a distinct default `.rtvs` filename stem that never collides with the open Story Builder file."""
        p = self.parent()
        top_win = p.window() if (p is not None and hasattr(p, "window")) else p
        open_proj = getattr(top_win, "project_file", None) if top_win is not None else None
        open_stem = Path(open_proj).stem if open_proj else ""
        raw_base = safe_filename(open_stem or self._project.title or "story_builder")
        base_clean = raw_base
        for suffix in ("_edit", "_edited", "_story", "_cut", "_script", "_assembly", "_standard"):
            if base_clean.lower().endswith(suffix) and len(base_clean) > len(suffix):
                base_clean = base_clean[: -len(suffix)]
                break
        candidate = f"{base_clean}_standard"
        if open_stem and candidate.lower() == open_stem.lower():
            candidate = f"{base_clean}_standard_master"
        # Avoid clobbering an existing .rtvs in the same folder
        if (default_dir / f"{candidate}.rtvs").exists():
            n = 2
            while (default_dir / f"{candidate}_{n}.rtvs").exists():
                n += 1
            candidate = f"{candidate}_{n}"
        return candidate

    def _run_export(self) -> None:
        if self._export_worker is not None and self._export_worker.isRunning():
            return
        idx = self.format_combo.currentIndex()
        label, ext, file_filter = _EXPORT_TARGETS[idx]
        file_ext = "rtvs" if ext in ("standard_wav", "standard_mp3") else ext
        default_dir = Path(self._profile_export_dir) if self._profile_export_dir else Path(self._base_dir or Path.home())
        if ext in ("standard_wav", "standard_mp3"):
            stem = self._suggest_standard_project_stem(default_dir)
        else:
            stem = safe_filename(self._project.title or "story_builder")
        if self._profile_filename_prefix:
            from show_profiles import apply_filename_prefix

            stem = apply_filename_prefix(stem, self._profile_filename_prefix)
        dest, _ = QFileDialog.getSaveFileName(
            self,
            f"Export {label}",
            str(default_dir / f"{stem}.{file_ext}"),
            f"{file_filter};;All Files (*)",
        )
        if not dest:
            return
        out_path = Path(dest)
        if out_path.suffix.lower() != f".{file_ext}":
            out_path = out_path.with_suffix(f".{file_ext}")

        embed_chapters = bool(ext in ("mp3", "standard_mp3") and self.embed_chapters_check.isChecked())
        settings = None
        try:
            settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
            settings.setValue("story_builder_embed_mp3_chapters", self.embed_chapters_check.isChecked())
        except Exception:
            pass
        reaper_prefs = self._load_reaper_export_prefs(settings) if ext == "rpp" else None
        self._active_export_label = label
        self._active_export_ext = ext
        self._set_busy(True, f"Exporting {label}...")
        mp3_quality = str(self.mp3_quality_combo.currentData() or "128k") if ext in ("mp3", "standard_mp3") else None
        worker = StoryBuilderExportWorker(
            self._project,
            out_path,
            ext,
            base_dir=self._base_dir,
            ffmpeg_exe=ffmpeg_path(),
            normalize_loudness=self.loudnorm_check.isChecked(),
            target_lufs=self.lufs_spin.value(),
            embed_chapters=embed_chapters,
            mp3_quality=mp3_quality,
            reaper_prefs=reaper_prefs,
            parent=self,
        )
        worker.export_finished.connect(self._on_export_finished)
        worker.export_failed.connect(self._on_export_failed)
        self._export_worker = worker
        worker.start()

    @staticmethod
    def _load_reaper_export_prefs(settings: Optional[QSettings] = None) -> dict:
        """Read REAPER export preferences from QSettings for Story Builder .rpp exports."""
        prefs = {
            "include_notes": True,
            "color_items": True,
            "include_markers": True,
            "marker_style": "speakers",
            "track_layout": "per_speaker",
        }
        try:
            store = settings if settings is not None else QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
            if store is None or not hasattr(store, "value"):
                return prefs
            prefs["include_notes"] = str(store.value("reaper_include_notes", "true")).strip().lower() in ("1", "true", "yes")
            prefs["color_items"] = str(store.value("reaper_color_items", "true")).strip().lower() in ("1", "true", "yes")
            raw_style = str(store.value("reaper_marker_style", "speakers") or "speakers").strip().lower()
            marker_style = raw_style if raw_style in ("speakers", "sentences", "none") else "speakers"
            prefs["marker_style"] = marker_style
            prefs["include_markers"] = marker_style != "none"
            raw_layout = str(store.value("reaper_track_layout", "per_speaker") or "per_speaker").strip().lower()
            prefs["track_layout"] = "single" if raw_layout == "single" else "per_speaker"
        except Exception:
            pass
        return prefs

    def _on_export_finished(self, out_path_str: str) -> None:
        self._export_worker = None
        self._set_busy(False, "")
        if self._active_export_ext in ("standard_wav", "standard_mp3") and self.open_in_standard_check.isChecked():
            self.open_standard_project_path = Path(out_path_str)
            self.accept()
            return
        QMessageBox.information(self, "Export Complete", f"Exported successfully to:\n{out_path_str}")
        self.accept()

    def _on_export_failed(self, error_msg: str) -> None:
        self._export_worker = None
        self._set_busy(False, "")
        label = self._active_export_label or "project"
        QMessageBox.critical(self, "Export Failed", f"Could not export {label}:\n\n{error_msg}")

    def accept(self) -> None:
        if self._export_worker is not None and self._export_worker.isRunning():
            return
        super().accept()

    def reject(self) -> None:
        worker = self._export_worker
        if worker is not None and worker.isRunning():
            if hasattr(worker, "cancel"):
                worker.cancel()
            self.status_label.setText("Cancelling export...")
            self.cancel_btn.setEnabled(False)
            return
        super().reject()

    def closeEvent(self, event) -> None:
        worker = self._export_worker
        if worker is not None and worker.isRunning():
            if hasattr(worker, "cancel"):
                worker.cancel()
            self.status_label.setText("Cancelling export...")
            self.cancel_btn.setEnabled(False)
            event.ignore()
            return
        super().closeEvent(event)
