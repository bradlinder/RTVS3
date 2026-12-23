"""Radio & TV Story Segmenter — Batch Processing Dialog & Droppable File List.

Extracted from prs_shared.py as part of Phase 2 Modularization.

Provides:
- BatchFileListWidget: Drag-and-drop QListWidget supporting direct audio/video media and folder drops.
- BatchProcessingDialog: Multi-file batch transcription, diarization, and story segmentation dialog.
"""

from __future__ import annotations

import os
import sys
from urllib.parse import unquote
from pathlib import Path
from typing import Optional, List, Dict, Any

from PySide6.QtCore import Qt, Signal, QSettings, QUrl, QEvent
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core_utils import make_dialog_maximizable, extract_dropped_file_paths
from theme_tokens import ThemeTokens


BATCH_SUPPORTED_MEDIA_EXTENSIONS: frozenset[str] = frozenset({
    ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".oga", ".opus", ".wma",
    ".aiff", ".aif", ".caf", ".amr", ".ac3", ".dts", ".ra", ".rm",
    ".mp4", ".m4v", ".mov", ".mkv", ".avi", ".webm", ".wmv", ".mpg", ".mpeg",
    ".3gp", ".3g2", ".ts", ".mts", ".m2ts", ".asf", ".flv",
})


def is_supported_batch_media(path: str | Path) -> bool:
    """Return True if *path* has a supported audio/video media extension."""
    return Path(path).suffix.lower() in BATCH_SUPPORTED_MEDIA_EXTENSIONS


def collect_batch_media_paths(
    paths: List[str] | tuple[str, ...],
    existing_paths: Optional[set[str] | List[str] | tuple[str, ...]] = None,
) -> tuple[list[str], int]:
    """Expand files/folders into deduplicated media paths and count skipped non-media files."""
    seen: set[str] = set(existing_paths or ())
    added: list[str] = []
    skipped_count = 0

    def _consider_file(candidate: Path) -> None:
        nonlocal skipped_count
        key = str(candidate)
        if not is_supported_batch_media(candidate):
            skipped_count += 1
            return
        if key not in seen:
            seen.add(key)
            added.append(key)

    for raw in paths or ():
        if not raw:
            continue
        cleaned_str = str(raw).strip().strip('"').strip("'")
        if not cleaned_str:
            continue
        p = Path(cleaned_str)
        if p.is_file():
            _consider_file(p)
        elif p.is_dir():
            for sub in sorted(p.rglob("*")):
                if sub.is_file():
                    _consider_file(sub)
    return added, skipped_count


def resolve_batch_save_paths(
    output_dir: str = "",
    *,
    unified_transcripts: bool = False,
    transcripts_output: str = "",
    media_file: Optional[str | Path] = None,
    default_save_dir: Optional[str | Path] = None,
) -> tuple[Path, Path, Path]:
    """Resolve ``(base_dir, projects_dir, exports_dir)`` consistently for batch processing.

    Rules:
    - Explicit ``output_dir`` always wins as ``base_dir``.
    - Otherwise, when ``unified_transcripts`` is enabled and ``transcripts_output`` is set:
      only strip a literal trailing ``Transcripts`` directory name; never climb ``.parent``
      out of an arbitrary custom folder.
    - Otherwise fall back to ``Path(media_file).parent`` if a media file is given,
      then ``default_save_dir``, then ``Path.home()``.
    """
    raw_out = str(output_dir or "").strip()
    raw_trans = str(transcripts_output or "").strip()

    base_path: Optional[Path] = None
    if raw_out:
        base_path = Path(raw_out)
    elif unified_transcripts and raw_trans:
        p = Path(raw_trans)
        base_path = p.parent if p.name.lower() == "transcripts" else p
    elif media_file:
        base_path = Path(media_file).parent
    elif default_save_dir:
        base_path = Path(default_save_dir)
    else:
        base_path = Path.home()

    if unified_transcripts:
        projects_dir = base_path / "Projects"
        exports_dir = Path(raw_trans) if raw_trans else (base_path / "Transcripts")
    else:
        projects_dir = base_path
        exports_dir = base_path

    return base_path, projects_dir, exports_dir


class BatchFileListWidget(QListWidget):
    filesDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        if self.viewport():
            self.viewport().setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self._is_drag_active = False

    def dragEnterEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths or event.mimeData().hasUrls() or event.mimeData().hasText():
            self._is_drag_active = True
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
            self.viewport().update()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths or event.mimeData().hasUrls() or event.mimeData().hasText():
            self._is_drag_active = True
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._is_drag_active = False
        self.viewport().update()
        event.accept()

    def dropEvent(self, event):
        self._is_drag_active = False
        paths = extract_dropped_file_paths(event.mimeData())
        if paths:
            self.filesDropped.emit(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
        else:
            event.ignore()
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        tokens = ThemeTokens()
        accent_color = QColor(getattr(tokens, "accent_primary", "#38bdf8"))
        
        # Display an empty-state drag & drop guide when list is empty
        if self.count() == 0:
            painter = QPainter(self.viewport())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = self.viewport().rect().adjusted(16, 16, -16, -16)

            if self._is_drag_active:
                pen = QPen(accent_color)
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setWidth(2)
                painter.setPen(pen)
                painter.setBrush(QColor(56, 189, 248, 25))
                painter.drawRoundedRect(rect, 8, 8)

                painter.setPen(QColor(getattr(tokens, "text_primary", "#ffffff")))
                font = painter.font()
                font.setPointSize(11)
                font.setBold(True)
                painter.setFont(font)
                wrap_flags = int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap)
                painter.drawText(rect, wrap_flags, "Drop files or folders here to add to batch queue")
            else:
                pen = QPen(QColor(getattr(tokens, "border_subtle", "#282c35")))
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setWidth(1)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect, 8, 8)

                painter.setPen(QColor(getattr(tokens, "text_muted", "#888888")))
                font = painter.font()
                font.setPointSize(10)
                painter.setFont(font)
                wrap_flags = int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap)
                painter.drawText(
                    rect,
                    wrap_flags,
                    "Drag & drop audio/video files or folders here\nor click 'Add Files…' below"
                )
            painter.end()
        elif self._is_drag_active:
            # Active drag overlay border when items already exist in the list
            painter = QPainter(self.viewport())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = self.viewport().rect().adjusted(4, 4, -4, -4)
            pen = QPen(accent_color)
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setWidth(2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, 6, 6)
            painter.end()

class BatchProcessingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Batch Processing")
        self.setMinimumSize(780, 480)
        self.resize(960, 600)
        make_dialog_maximizable(self)
        self.setAcceptDrops(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # Compact Show Profile selector bar
        self.selected_show_profile_name = ""
        self.selected_show_profile = None
        sp_row = QHBoxLayout()
        sp_row.setSpacing(8)
        sp_lbl = QLabel("Show Profile:", self)
        self.show_profile_combo = QComboBox(self)
        self.show_profile_combo.setMinimumWidth(180)
        self.show_profile_combo.setToolTip(
            "Optionally apply a saved Show Profile's MP3 quality, chapters, ID3 preset, "
            "and default output folder for this batch run."
        )
        sp_row.addWidget(sp_lbl)
        sp_row.addWidget(self.show_profile_combo, 1)
        self.manage_show_profiles_btn = QPushButton("Manage...", self)
        self.manage_show_profiles_btn.setToolTip("Create or edit Show Profiles.")
        self.manage_show_profiles_btn.clicked.connect(lambda _checked=False: self._open_show_profiles_manager())
        sp_row.addWidget(self.manage_show_profiles_btn)
        layout.addLayout(sp_row)

        columns_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        columns_splitter.setChildrenCollapsible(False)

        # Left Column: File Queue + Target Save Location
        left_pane = QWidget(columns_splitter)
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 6, 0)
        left_layout.setSpacing(8)

        intro_lbl = QLabel("Add audio or video media files. Drag and drop media files or folders directly into the list below.", left_pane)
        intro_lbl.setWordWrap(True)
        left_layout.addWidget(intro_lbl)

        # File List View
        self.files = BatchFileListWidget(left_pane)
        self.files.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        left_layout.addWidget(self.files, 1)

        row = QHBoxLayout()
        add = QPushButton("Add Files…")
        rem = QPushButton("Remove Selected")
        row.addWidget(add)
        row.addWidget(rem)
        row.addStretch()
        left_layout.addLayout(row)

        self.skipped_notice_label = QLabel("", left_pane)
        self.skipped_notice_label.setWordWrap(True)
        self.skipped_notice_label.setStyleSheet("color: #888888; font-size: 11px;")
        left_layout.addWidget(self.skipped_notice_label)

        # Output / Project Directory Selector
        dir_group = QGroupBox("Target Save Location", left_pane)
        dir_vbox = QVBoxLayout(dir_group)
        dir_layout = QHBoxLayout()
        self.output = QLineEdit()
        self.output.setClearButtonEnabled(True)
        self.output.setPlaceholderText("Default (media file folder, or default project folder if empty)")
        browse = QPushButton("Browse Folder…")
        dir_layout.addWidget(self.output, 1)
        dir_layout.addWidget(browse)
        dir_vbox.addLayout(dir_layout)

        # Dedicated Transcripts Directory option (Option 1)
        self.unified_transcripts_check = QCheckBox("Save all transcripts to a single directory")
        self.unified_transcripts_check.setToolTip(
            "Consolidate transcripts, documents, and subtitle files for all batch items into a single folder\n"
            "instead of separate per-project subdirectories. Project sessions (.rtvs) will be saved in Projects/."
        )
        dir_vbox.addWidget(self.unified_transcripts_check)

        self.transcripts_dir_widget = QWidget()
        transcripts_dir_layout = QHBoxLayout(self.transcripts_dir_widget)
        transcripts_dir_layout.setContentsMargins(20, 0, 0, 0)
        self.transcripts_output = QLineEdit()
        self.transcripts_output.setClearButtonEnabled(True)
        self.transcripts_output.setPlaceholderText("Default (<Target Save Location>/Transcripts)")
        browse_transcripts = QPushButton("Browse Transcripts Folder…")
        transcripts_dir_layout.addWidget(self.transcripts_output, 1)
        transcripts_dir_layout.addWidget(browse_transcripts)
        dir_vbox.addWidget(self.transcripts_dir_widget)
        self.transcripts_dir_widget.setEnabled(False)

        self.resolved_paths_preview_label = QLabel("", dir_group)
        self.resolved_paths_preview_label.setWordWrap(True)
        self.resolved_paths_preview_label.setStyleSheet("color: #9ca3af; font-size: 11px;")
        dir_vbox.addWidget(self.resolved_paths_preview_label)

        left_layout.addWidget(dir_group)

        # Right Column: Scrollable Processing & Export Options
        options_scroll = QScrollArea(columns_splitter)
        options_scroll.setWidgetResizable(True)
        options_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        options_body = QWidget(options_scroll)
        options_layout = QVBoxLayout(options_body)
        options_layout.setContentsMargins(6, 0, 4, 0)
        options_layout.setSpacing(8)
        options_scroll.setWidget(options_body)

        columns_splitter.addWidget(left_pane)
        columns_splitter.addWidget(options_scroll)
        columns_splitter.setStretchFactor(0, 1)
        columns_splitter.setStretchFactor(1, 1)
        columns_splitter.setSizes([450, 480])
        layout.addWidget(columns_splitter, 1)

        # --- Section 1: Pipeline & Process Selection ---
        proc_group = QGroupBox("1. Processing Pipeline Selection")
        proc_layout = QVBoxLayout(proc_group)

        self.pipeline_full_radio = QRadioButton("Run Full Processing Pipeline (Transcribe + Diarize + Detect Stories)")
        self.pipeline_full_radio.setChecked(True)
        self.pipeline_custom_radio = QRadioButton("Select Specific Processes to Run:")
        
        proc_layout.addWidget(self.pipeline_full_radio)
        proc_layout.addWidget(self.pipeline_custom_radio)

        # Custom process checkboxes
        self.custom_proc_widget = QWidget()
        custom_proc_layout = QVBoxLayout(self.custom_proc_widget)
        custom_proc_layout.setContentsMargins(20, 0, 0, 0)

        self.proc_transcribe = QCheckBox("Transcription")
        self.proc_transcribe.setChecked(True)
        custom_proc_layout.addWidget(self.proc_transcribe)

        # -- Speaker Detection (formerly "Diarize Speakers") --
        speaker_row = QHBoxLayout()
        self.proc_diarize = QCheckBox("Speaker Detection")
        self.proc_diarize.setChecked(True)
        speaker_row.addWidget(self.proc_diarize)
        speaker_row.addWidget(QLabel("Expected Speakers:"))
        self.batch_expected_speakers_combo = QComboBox()
        self.batch_expected_speakers_combo.addItem("Auto-Detect", "auto")
        self.batch_expected_speakers_combo.addItem("1 Speaker (Solo Fast-Path)", "1")
        self.batch_expected_speakers_combo.addItem("2 Speakers (Interview)", "2")
        self.batch_expected_speakers_combo.addItem("3+ Speakers (Panel / Group)", "3+")
        default_expected = str(getattr(parent, "expected_speakers", "auto") or "auto")
        default_idx = self.batch_expected_speakers_combo.findData(default_expected)
        self.batch_expected_speakers_combo.setCurrentIndex(default_idx if default_idx >= 0 else 0)
        speaker_row.addWidget(self.batch_expected_speakers_combo, 1)
        custom_proc_layout.addLayout(speaker_row)
        self.proc_diarize.toggled.connect(self.batch_expected_speakers_combo.setEnabled)
        self.batch_expected_speakers_combo.setEnabled(self.proc_diarize.isChecked())

        # -- Story Detection --
        stories_row = QHBoxLayout()
        self.proc_stories = QCheckBox("Story Detection")
        self.proc_stories.setChecked(True)
        stories_row.addWidget(self.proc_stories)
        stories_row.addWidget(QLabel("Silence Gap:"))
        self.batch_gap_spin = QDoubleSpinBox()
        self.batch_gap_spin.setRange(0.5, 30.0)
        self.batch_gap_spin.setSingleStep(0.5)
        self.batch_gap_spin.setSuffix(" sec")
        self.batch_gap_spin.setValue(3.0)
        stories_row.addWidget(self.batch_gap_spin)
        stories_row.addWidget(QLabel("Lead-in:"))
        self.batch_pad_spin = QDoubleSpinBox()
        self.batch_pad_spin.setRange(0.0, 5.0)
        self.batch_pad_spin.setSingleStep(0.1)
        self.batch_pad_spin.setSuffix(" sec")
        self.batch_pad_spin.setValue(0.2)
        stories_row.addWidget(self.batch_pad_spin)
        custom_proc_layout.addLayout(stories_row)
        self.proc_stories.toggled.connect(self.batch_gap_spin.setEnabled)
        self.proc_stories.toggled.connect(self.batch_pad_spin.setEnabled)
        self.batch_gap_spin.setEnabled(self.proc_stories.isChecked())
        self.batch_pad_spin.setEnabled(self.proc_stories.isChecked())

        # -- Translation (formerly "Spanish Translation") --
        translate_row = QHBoxLayout()
        self.proc_translate = QCheckBox("Translation")
        self.proc_translate.setChecked(False)
        translate_row.addWidget(self.proc_translate)
        translate_row.addWidget(QLabel("Direction:"))
        self.batch_translate_direction_combo = QComboBox()
        self.batch_translate_direction_combo.addItem("Auto-Detect (Flip EN \u2194 ES)", "auto")
        self.batch_translate_direction_combo.addItem("English to Spanish", "en-es")
        self.batch_translate_direction_combo.addItem("Spanish to English", "es-en")
        translate_row.addWidget(self.batch_translate_direction_combo, 1)
        custom_proc_layout.addLayout(translate_row)
        self.proc_translate.toggled.connect(self.batch_translate_direction_combo.setEnabled)
        self.batch_translate_direction_combo.setEnabled(self.proc_translate.isChecked())
        proc_layout.addWidget(self.custom_proc_widget)
        self.custom_proc_widget.setEnabled(False)

        self.pipeline_custom_radio.toggled.connect(self.custom_proc_widget.setEnabled)
        options_layout.addWidget(proc_group)

        # --- Section 2: Project & Save Options ---
        opts_group = QGroupBox("2. Project && Save Options")
        opts_layout = QVBoxLayout(opts_group)

        self.save_project_check = QCheckBox("Auto-save project (.rtvs) files")
        self.save_project_check.setToolTip("Auto-save updated project (.rtvs) files to specified directory (or default)")
        self.save_project_check.setChecked(True)
        opts_layout.addWidget(self.save_project_check)

        self.skip_existing_check = QCheckBox("Skip existing outputs")
        self.skip_existing_check.setToolTip("Skip re-processing if requested output files already exist")
        self.skip_existing_check.setChecked(True)
        opts_layout.addWidget(self.skip_existing_check)

        layout.addWidget(opts_group)

        # --- Section 3: Output Formats & Scope (for standard exports) ---
        self.export_group = QGroupBox("3. Output Formats && Scope")
        export_layout = QVBoxLayout(self.export_group)

        self.save_project_only_check = QCheckBox("Save projects only (do not export text or media files)")
        self.save_project_only_check.setChecked(False)
        self.save_project_only_check.setToolTip("Run the selected processing and save the resulting project files without creating transcript, subtitle, document, or media exports.")
        export_layout.addWidget(self.save_project_only_check)

        scope_row = QHBoxLayout()
        scope_row.addWidget(QLabel("Export Scope:"))
        self.scope_combo = QComboBox()
        self.scope_combo.addItem("Full Transcripts Only", "full")
        self.scope_combo.addItem("Individual Stories Only", "stories")
        self.scope_combo.addItem("Full Transcripts + Individual Stories", "both")
        scope_row.addWidget(self.scope_combo, 1)
        export_layout.addLayout(scope_row)

        fmt_row = QHBoxLayout()
        self.fmt_txt = QCheckBox("TXT (.txt)")
        self.fmt_docx = QCheckBox("DOCX (.docx)")
        self.fmt_srt = QCheckBox("SRT (.srt)")
        self.fmt_vtt = QCheckBox("VTT (.vtt)")
        self.fmt_txt.setChecked(True)
        self.fmt_docx.setChecked(True)
        fmt_row.addWidget(self.fmt_txt)
        fmt_row.addWidget(self.fmt_docx)
        fmt_row.addWidget(self.fmt_srt)
        fmt_row.addWidget(self.fmt_vtt)
        export_layout.addLayout(fmt_row)

        details_row = QHBoxLayout()
        self.include_speakers = QCheckBox("Include speaker labels")
        self.include_speakers.setChecked(True)
        self.color_speakers = QCheckBox("Colorize speaker labels")
        self.color_speakers.setChecked(False)
        self.color_speakers.setEnabled(self.include_speakers.isChecked())
        self.include_speakers.toggled.connect(lambda checked: self.color_speakers.setEnabled(checked))
        self.include_times = QCheckBox("Include timestamps")
        self.include_times.setChecked(False)
        self.translate_check = QCheckBox("Translate")
        details_row.addWidget(self.include_speakers)
        details_row.addWidget(self.color_speakers)
        details_row.addWidget(self.include_times)
        details_row.addWidget(self.translate_check)
        export_layout.addLayout(details_row)

        self.batch_export_translate_direction_combo = QComboBox()
        self.batch_export_translate_direction_combo.addItem("Auto-Detect", "auto")
        self.batch_export_translate_direction_combo.addItem("English → Spanish", "en-es")
        self.batch_export_translate_direction_combo.addItem("Spanish → English", "es-en")
        export_translate_row = QHBoxLayout()
        export_translate_row.addWidget(QLabel("Translation Direction:"))
        export_translate_row.addWidget(self.batch_export_translate_direction_combo, 1)
        export_layout.addLayout(export_translate_row)

        options_layout.addWidget(self.export_group)
        options_layout.addStretch(1)

        def _on_save_project_only_toggled(checked):
            # Keep the group accessible but disable the file format & scope pickers
            self.scope_combo.setEnabled(not checked)
            self.fmt_txt.setEnabled(not checked)
            self.fmt_docx.setEnabled(not checked)
            self.fmt_srt.setEnabled(not checked)
            self.fmt_vtt.setEnabled(not checked)
            self.include_speakers.setEnabled(not checked)
            self.color_speakers.setEnabled((not checked) and self.include_speakers.isChecked())
            self.include_times.setEnabled(not checked)
            self.translate_check.setEnabled(not checked)
            self.batch_export_translate_direction_combo.setEnabled((not checked) and self.translate_check.isChecked())
            self.unified_transcripts_check.setEnabled(not checked)
            self.transcripts_dir_widget.setEnabled((not checked) and self.unified_transcripts_check.isChecked())

        self.save_project_only_check.toggled.connect(_on_save_project_only_toggled)
        self.unified_transcripts_check.toggled.connect(
            lambda checked: self.transcripts_dir_widget.setEnabled(checked and not self.save_project_only_check.isChecked())
        )
        self.output.textChanged.connect(self._update_resolved_paths_preview)
        self.transcripts_output.textChanged.connect(self._update_resolved_paths_preview)
        self.unified_transcripts_check.toggled.connect(self._update_resolved_paths_preview)
        self.save_project_only_check.toggled.connect(self._update_resolved_paths_preview)
        self.save_project_check.toggled.connect(self._update_resolved_paths_preview)
        self.translate_check.toggled.connect(self.batch_export_translate_direction_combo.setEnabled)
        self.batch_export_translate_direction_combo.setEnabled(self.translate_check.isChecked())
        self.batch_translate_direction_combo.currentIndexChanged.connect(
            lambda idx: self.batch_export_translate_direction_combo.setCurrentIndex(idx)
            if 0 <= idx < self.batch_export_translate_direction_combo.count() else None
        )
        self.batch_export_translate_direction_combo.currentIndexChanged.connect(
            lambda idx: self.batch_translate_direction_combo.setCurrentIndex(idx)
            if 0 <= idx < self.batch_translate_direction_combo.count() else None
        )

        # Dialog Action Buttons and Default Management
        btns = QHBoxLayout()
        self.save_defaults_btn = QPushButton("Save as Default")
        self.save_defaults_btn.setToolTip("Save current batch options as default")
        self.reset_defaults_btn = QPushButton("Reset to Defaults")
        self.start = QPushButton("Start Batch")
        self.start.setDefault(True)
        cancel = QPushButton("Cancel")
        btns.addWidget(self.save_defaults_btn)
        btns.addWidget(self.reset_defaults_btn)
        btns.addStretch()
        btns.addWidget(self.start)
        btns.addWidget(cancel)
        layout.addLayout(btns)

        # Load remembered preferences or defaults
        self._load_saved_options()
        self._populate_show_profiles_combo()
        self.show_profile_combo.currentIndexChanged.connect(lambda _idx: self._on_show_profile_changed())
        self._update_resolved_paths_preview()

        # Signal Connections
        add.clicked.connect(self.add_files)
        rem.clicked.connect(lambda: [self.files.takeItem(self.files.row(i)) for i in self.files.selectedItems()])
        browse.clicked.connect(self.choose_output)
        browse_transcripts.clicked.connect(self.choose_transcripts_output)
        self.save_defaults_btn.clicked.connect(lambda: self.save_options_to_settings(as_default=True))
        self.reset_defaults_btn.clicked.connect(self.reset_options_to_defaults)
        cancel.clicked.connect(self.reject)
        self.start.clicked.connect(self._on_start_clicked)
        
        self.files.filesDropped.connect(self.add_paths)
        self.files.model().rowsInserted.connect(self.auto_detect_options)
        self.files.model().rowsRemoved.connect(self.auto_detect_options)
        self.files.model().rowsInserted.connect(self._update_resolved_paths_preview)
        self.files.model().rowsRemoved.connect(self._update_resolved_paths_preview)

        # Install drag and drop event filter on dialog child widgets
        for child in self.findChildren(QWidget):
            if child is not self.files and child is not self.files.viewport() and not isinstance(child, QLineEdit):
                child.setAcceptDrops(True)
                child.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            paths = extract_dropped_file_paths(event.mimeData())
            if paths or event.mimeData().hasUrls() or event.mimeData().hasText():
                event.setDropAction(Qt.DropAction.CopyAction)
                event.acceptProposedAction()
                event.accept()
                return True
        elif event.type() == QEvent.Type.Drop:
            paths = extract_dropped_file_paths(event.mimeData())
            if paths:
                self.add_paths(paths)
                event.setDropAction(Qt.DropAction.CopyAction)
                event.acceptProposedAction()
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def _load_saved_options(self):
        parent = self.parent()
        settings = getattr(parent, "settings_store", None)
        if not settings:
            return
        pipe_mode = str(settings.value("batch_opt_pipeline_mode", "full"))
        if pipe_mode == "custom":
            self.pipeline_custom_radio.setChecked(True)
        else:
            self.pipeline_full_radio.setChecked(True)

        def _to_bool(val, default):
            if val is None:
                return default
            return str(val).lower() in ("true", "1", "yes")

        self.proc_transcribe.setChecked(_to_bool(settings.value("batch_opt_proc_transcribe"), True))
        self.proc_diarize.setChecked(_to_bool(settings.value("batch_opt_proc_diarize"), True))
        self.proc_stories.setChecked(_to_bool(settings.value("batch_opt_proc_stories"), True))
        self.proc_translate.setChecked(_to_bool(settings.value("batch_opt_proc_translate"), False))

        expected = str(settings.value("batch_opt_expected_speakers", getattr(parent, "expected_speakers", "auto") or "auto"))
        idx_exp = self.batch_expected_speakers_combo.findData(expected)
        if idx_exp >= 0:
            self.batch_expected_speakers_combo.setCurrentIndex(idx_exp)
        try:
            self.batch_gap_spin.setValue(float(settings.value("batch_opt_story_gap", 3.0) or 3.0))
            self.batch_pad_spin.setValue(float(settings.value("batch_opt_story_pad", 0.2) or 0.2))
        except (TypeError, ValueError):
            pass
        translate_dir = str(settings.value("batch_opt_translate_direction", "auto"))
        idx_dir = self.batch_translate_direction_combo.findData(translate_dir)
        if idx_dir >= 0:
            self.batch_translate_direction_combo.setCurrentIndex(idx_dir)
            self.batch_export_translate_direction_combo.setCurrentIndex(idx_dir)

        self.save_project_check.setChecked(_to_bool(settings.value("batch_opt_save_project"), True))
        self.skip_existing_check.setChecked(_to_bool(settings.value("batch_opt_skip_existing"), True))
        self.save_project_only_check.setChecked(_to_bool(settings.value("batch_opt_save_project_only"), False))

        scope = str(settings.value("batch_opt_scope", "full"))
        idx = self.scope_combo.findData(scope)
        if idx >= 0:
            self.scope_combo.setCurrentIndex(idx)

        self.fmt_txt.setChecked(_to_bool(settings.value("batch_opt_fmt_txt"), True))
        self.fmt_docx.setChecked(_to_bool(settings.value("batch_opt_fmt_docx"), True))
        self.fmt_srt.setChecked(_to_bool(settings.value("batch_opt_fmt_srt"), False))
        self.fmt_vtt.setChecked(_to_bool(settings.value("batch_opt_fmt_vtt"), False))

        self.include_speakers.setChecked(_to_bool(settings.value("batch_opt_include_speakers"), True))
        self.color_speakers.setChecked(_to_bool(settings.value("batch_opt_color_speakers"), False))
        self.color_speakers.setEnabled(self.include_speakers.isChecked())
        self.include_times.setChecked(_to_bool(settings.value("batch_opt_include_times"), False))
        self.translate_check.setChecked(_to_bool(settings.value("batch_opt_translate_check"), False))

        self.output.setText(
            str(settings.value("batch_opt_output", "") or settings.value("batch_custom_output_dir", "") or "")
        )
        self.unified_transcripts_check.setChecked(_to_bool(settings.value("batch_opt_unified_transcripts"), False))
        self.transcripts_output.setText(str(settings.value("batch_opt_transcripts_output", "") or ""))
        self.transcripts_dir_widget.setEnabled(
            self.unified_transcripts_check.isChecked() and not self.save_project_only_check.isChecked()
        )
        self._update_resolved_paths_preview()

    def save_options_to_settings(self, as_default=False, *, save_paths=None):
        parent = self.parent()
        settings = getattr(parent, "settings_store", None)
        if not settings:
            return
        pipe_mode = "custom" if self.pipeline_custom_radio.isChecked() else "full"
        settings.setValue("batch_opt_pipeline_mode", pipe_mode)
        settings.setValue("batch_opt_proc_transcribe", self.proc_transcribe.isChecked())
        settings.setValue("batch_opt_proc_diarize", self.proc_diarize.isChecked())
        settings.setValue("batch_opt_proc_stories", self.proc_stories.isChecked())
        settings.setValue("batch_opt_proc_translate", self.proc_translate.isChecked())
        settings.setValue("batch_opt_expected_speakers", self.batch_expected_speakers_combo.currentData())
        settings.setValue("batch_opt_story_gap", self.batch_gap_spin.value())
        settings.setValue("batch_opt_story_pad", self.batch_pad_spin.value())
        settings.setValue("batch_opt_translate_direction", self.batch_export_translate_direction_combo.currentData())

        settings.setValue("batch_opt_save_project", self.save_project_check.isChecked())
        settings.setValue("batch_opt_skip_existing", self.skip_existing_check.isChecked())
        settings.setValue("batch_opt_save_project_only", self.save_project_only_check.isChecked())

        settings.setValue("batch_opt_scope", self.scope_combo.currentData())
        settings.setValue("batch_opt_fmt_txt", self.fmt_txt.isChecked())
        settings.setValue("batch_opt_fmt_docx", self.fmt_docx.isChecked())
        settings.setValue("batch_opt_fmt_srt", self.fmt_srt.isChecked())
        settings.setValue("batch_opt_fmt_vtt", self.fmt_vtt.isChecked())

        settings.setValue("batch_opt_include_speakers", self.include_speakers.isChecked())
        settings.setValue("batch_opt_color_speakers", self.color_speakers.isChecked())
        settings.setValue("batch_opt_include_times", self.include_times.isChecked())
        settings.setValue("batch_opt_translate_check", self.translate_check.isChecked())

        settings.setValue("batch_opt_unified_transcripts", self.unified_transcripts_check.isChecked())
        persist_paths = as_default if save_paths is None else bool(save_paths)
        if persist_paths:
            settings.setValue("batch_opt_output", self.output.text().strip())
            settings.setValue("batch_custom_output_dir", self.output.text().strip())
            settings.setValue("batch_opt_transcripts_output", self.transcripts_output.text().strip())
        if as_default:
            QMessageBox.information(self, "Batch Options", "Current batch export options saved as defaults.")

    def reset_options_to_defaults(self):
        self.pipeline_full_radio.setChecked(True)
        self.proc_transcribe.setChecked(True)
        self.proc_diarize.setChecked(True)
        self.proc_stories.setChecked(True)
        self.proc_translate.setChecked(False)
        idx_exp = self.batch_expected_speakers_combo.findData("auto")
        if idx_exp >= 0:
            self.batch_expected_speakers_combo.setCurrentIndex(idx_exp)
        self.batch_gap_spin.setValue(3.0)
        self.batch_pad_spin.setValue(0.2)
        idx_dir = self.batch_translate_direction_combo.findData("auto")
        if idx_dir >= 0:
            self.batch_translate_direction_combo.setCurrentIndex(idx_dir)
            self.batch_export_translate_direction_combo.setCurrentIndex(idx_dir)

        self.save_project_check.setChecked(True)
        self.skip_existing_check.setChecked(True)
        self.save_project_only_check.setChecked(False)

        idx = self.scope_combo.findData("full")
        if idx >= 0:
            self.scope_combo.setCurrentIndex(idx)

        self.fmt_txt.setChecked(True)
        self.fmt_docx.setChecked(True)
        self.fmt_srt.setChecked(False)
        self.fmt_vtt.setChecked(False)

        self.include_speakers.setChecked(True)
        self.color_speakers.setChecked(False)
        self.color_speakers.setEnabled(True)
        self.include_times.setChecked(False)
        self.translate_check.setChecked(False)

        self.output.clear()
        self.unified_transcripts_check.setChecked(False)
        self.transcripts_output.clear()
        self.transcripts_dir_widget.setEnabled(False)
        self._update_resolved_paths_preview()
       
        self.save_options_to_settings(as_default=False, save_paths=True)
        QMessageBox.information(self, "Batch Options", "Batch export options reset to factory defaults.")

    def _on_start_clicked(self):
        self.save_options_to_settings(as_default=False)
        self.accept()

    def dragEnterEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths or event.mimeData().hasUrls() or event.mimeData().hasText():
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths or event.mimeData().hasUrls() or event.mimeData().hasText():
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths:
            self.add_paths(paths)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
        else:
            event.ignore()

    def add_paths(self, paths):
        existing = {self.files.item(i).text() for i in range(self.files.count())}
        added, skipped = collect_batch_media_paths(paths, existing_paths=existing)
        for p in added:
            self.files.addItem(p)
        if skipped > 0:
            self.skipped_notice_label.setText(
                f"Skipped {skipped} non-media file(s) — only audio and video files are supported in batch processing."
            )
        elif added:
            self.skipped_notice_label.setText("")
        self.auto_detect_options()
        self._update_resolved_paths_preview()

    def _update_resolved_paths_preview(self, *_args):
        """Show a live preview of where projects (.rtvs) and exports/transcripts will be saved."""
        lbl = getattr(self, "resolved_paths_preview_label", None)
        if lbl is None:
            return
        parent = self.parent()
        default_dir = ""
        if parent is not None and hasattr(parent, "get_default_save_directory"):
            try:
                default_dir = str(parent.get_default_save_directory() or "")
            except Exception:
                default_dir = ""
        sample_media = self.files.item(0).text() if self.files.count() > 0 else None
        unified = self.unified_transcripts_check.isChecked() and not self.save_project_only_check.isChecked()
        base_dir, proj_dir, exp_dir = resolve_batch_save_paths(
            self.output.text().strip(),
            unified_transcripts=unified,
            transcripts_output=self.transcripts_output.text().strip(),
            media_file=sample_media,
            default_save_dir=default_dir or None,
        )
        if not self.output.text().strip() and not (unified and self.transcripts_output.text().strip()) and not sample_media:
            proj_txt = f"{base_dir / 'Projects'}" if unified else f"{base_dir / '<item>'}"
            exp_txt = f"{exp_dir}" if unified else f"{base_dir / '<item>'}"
            note = " (or each media file's folder once files are added)"
        else:
            proj_txt = str(proj_dir) if unified else str(proj_dir / "<item>")
            exp_txt = str(exp_dir) if unified else str(exp_dir / "<item>")
            note = ""

        if self.save_project_only_check.isChecked():
            lbl.setText(f"Projects (.rtvs): {proj_txt}{note}\nExports: Skipped (Save projects only)")
        else:
            proj_line = f"Projects (.rtvs): {proj_txt}{note}" if self.save_project_check.isChecked() else "Projects (.rtvs): Not saved"
            lbl.setText(f"{proj_line}\nExports / Transcripts: {exp_txt}{note}")

    def add_files(self):
        media_globs = " ".join(f"*{ext}" for ext in sorted(BATCH_SUPPORTED_MEDIA_EXTENSIONS))
        filters = f"Audio & Video Media ({media_globs});;All Files (*.*)"
        parent = self.parent()
        settings = getattr(parent, "settings_store", None)
        default_dir = ""
        if settings is not None:
            default_dir = str(settings.value("batch_add_files_directory", "") or "")
        if not default_dir:
            default_dir = getattr(parent, "_dialog_directory", lambda: "")()
        files, _ = QFileDialog.getOpenFileNames(self, "Add Media Files", default_dir, filters)
        if files and settings is not None:
            settings.setValue("batch_add_files_directory", str(Path(files[0]).resolve().parent))
        self.add_paths(files)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, "Choose Output Folder", getattr(self.parent(), "_dialog_directory", lambda: "")()
        )
        if d:
            self.output.setText(d)

    def choose_transcripts_output(self):
        curr = self.transcripts_output.text().strip()
        if not curr or not os.path.exists(curr):
            base = self.output.text().strip()
            if base and os.path.exists(base):
                curr = base
            else:
                curr = getattr(self.parent(), "_dialog_directory", lambda: "")()
        d = QFileDialog.getExistingDirectory(self, "Choose Transcripts Folder", curr)
        if d:
            self.transcripts_output.setText(d)

    def _populate_show_profiles_combo(self):
        from show_profiles import format_profile_summary, get_active_show_profile_name, load_show_profiles

        none_lbl = "(None — Custom)"
        try:
            from ui_i18n import get_ui_language, tr_ui

            none_lbl = tr_ui(none_lbl, get_ui_language(self.parent()))
        except Exception:
            pass
        profiles = load_show_profiles()
        active_name = get_active_show_profile_name(main_window=self.parent())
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
            self.selected_show_profile_name = active_name
            self.selected_show_profile = dict(profiles[active_name])
        self.show_profile_combo.blockSignals(False)

    def _open_show_profiles_manager(self):
        from show_profile_dialog import ShowProfileEditorDialog
        from show_profiles import get_show_profile, load_show_profiles, save_show_profile

        cur_name = str(self.show_profile_combo.currentData() or "").strip()
        cur_prof = get_show_profile(cur_name) if cur_name else None
        dlg = ShowProfileEditorDialog(
            profile=cur_prof,
            existing_names=list(load_show_profiles().keys()),
            settings_store=getattr(self.parent(), "settings_store", None),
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

    def _on_show_profile_changed(self):
        name = str(self.show_profile_combo.currentData() or "").strip()
        if not name:
            self.selected_show_profile_name = ""
            self.selected_show_profile = None
            return
        from show_profiles import apply_show_profile_core, get_show_profile

        profile = get_show_profile(name)
        if not profile:
            return
        self.selected_show_profile_name = profile["name"]
        self.selected_show_profile = dict(profile)
        apply_show_profile_core(
            profile,
            main_window=None,
            settings_store=getattr(self.parent(), "settings_store", None),
            only_if_empty=False,
        )
        if profile.get("export_dir"):
            self.output.setText(profile["export_dir"])
            self._update_resolved_paths_preview()

    def auto_detect_options(self):
        """Ensure media batch export options remain enabled for supported media queues."""
        self.include_speakers.setEnabled(True)
        self.color_speakers.setEnabled(self.include_speakers.isChecked())
        self.include_times.setEnabled(True)
        self.fmt_srt.setEnabled(True)
        self.fmt_vtt.setEnabled(True)
        self.scope_combo.setEnabled(True)


# ============================================================
# Cache Inspection, Purging, & ClearCacheDialog (Extracted to cache_manager.py)
# ============================================================
from cache_manager import (
    format_byte_size,
    cleanup_old_thumbnail_cache,
    get_cache_disk_usage,
    purge_caches,
    ClearCacheDialog,
)
