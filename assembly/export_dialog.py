"""assembly/export_dialog.py — Story Builder Export Dialog.

Lets users export a Story Builder project as:
  - Rough-Cut Stitched Audio (WAV or MP3, with optional loudness matching)
  - Multi-Track DAW / NLE Timeline (REAPER .rpp, CMX 3600 .edl, FCPXML .fcpxml)
  - Printable Broadcast Script (.docx or .pdf)
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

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
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prs_shared import ffmpeg_path, safe_filename
from .exporter import (
    export_assembly_edl,
    export_assembly_fcpxml,
    export_assembly_reaper_rpp,
    export_assembly_rough_cut_audio,
    export_assembly_script_docx,
    export_assembly_script_pdf,
)
from .model import STORY_BUILDER_NAME, AssemblyProject

_EXPORT_TARGETS = [
    ("Rough-Cut Audio (WAV)", "wav", "WAV Audio (*.wav)"),
    ("Rough-Cut Audio (MP3)", "mp3", "MP3 Audio (*.mp3)"),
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
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._project = project
        self._base_dir = base_dir
        self.setWindowTitle(f"Export {STORY_BUILDER_NAME}")
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        self.format_combo = QComboBox(self)
        for label, _ext, _filt in _EXPORT_TARGETS:
            self.format_combo.addItem(label)
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        form.addRow("Export Format:", self.format_combo)

        self.loudnorm_check = QCheckBox("Normalize loudness (EBU R128 / LUFS)", self)
        form.addRow("", self.loudnorm_check)

        self.lufs_spin = QDoubleSpinBox(self)
        self.lufs_spin.setRange(-24.0, -10.0)
        self.lufs_spin.setSingleStep(1.0)
        self.lufs_spin.setValue(-16.0)
        self.lufs_spin.setSuffix(" LUFS")
        form.addRow("Target Loudness:", self.lufs_spin)
        layout.addLayout(form)

        self.note_label = QLabel(
            "DAW/NLE exports reference your full original source media with non-destructive handles, grouped by Track Role.",
            self,
        )
        self.note_label.setWordWrap(True)
        layout.addWidget(self.note_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton("Cancel", self)
        cancel_btn.clicked.connect(self.reject)
        export_btn = QPushButton("Export...", self)
        export_btn.setDefault(True)
        export_btn.clicked.connect(self._run_export)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(export_btn)
        layout.addLayout(btn_row)

        self._on_format_changed(0)

    def _on_format_changed(self, idx: int) -> None:
        is_audio = idx in (0, 1)
        self.loudnorm_check.setVisible(is_audio)
        self.lufs_spin.setVisible(is_audio)

    def _run_export(self) -> None:
        idx = self.format_combo.currentIndex()
        label, ext, file_filter = _EXPORT_TARGETS[idx]
        stem = safe_filename(self._project.title or "story_builder")
        default_dir = str(self._base_dir or Path.home())
        dest, _ = QFileDialog.getSaveFileName(
            self,
            f"Export {label}",
            str(Path(default_dir) / f"{stem}.{ext}"),
            f"{file_filter};;All Files (*)",
        )
        if not dest:
            return
        out_path = Path(dest)
        if out_path.suffix.lower() != f".{ext}":
            out_path = out_path.with_suffix(f".{ext}")

        try:
            if ext in ("wav", "mp3"):
                export_assembly_rough_cut_audio(
                    self._project,
                    out_path,
                    base_dir=self._base_dir,
                    ffmpeg_exe=ffmpeg_path(),
                    audio_format=ext,
                    normalize_loudness=self.loudnorm_check.isChecked(),
                    target_lufs=self.lufs_spin.value(),
                )
            elif ext == "rpp":
                export_assembly_reaper_rpp(self._project, out_path, base_dir=self._base_dir)
            elif ext == "edl":
                export_assembly_edl(self._project, out_path, base_dir=self._base_dir)
            elif ext == "fcpxml":
                export_assembly_fcpxml(self._project, out_path, base_dir=self._base_dir)
            elif ext == "docx":
                export_assembly_script_docx(self._project, out_path, base_dir=self._base_dir)
            elif ext == "pdf":
                export_assembly_script_pdf(self._project, out_path, base_dir=self._base_dir)
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", f"Could not export {label}:\n\n{exc}")
            return

        QMessageBox.information(self, "Export Complete", f"Exported successfully to:\n{out_path}")
        self.accept()
