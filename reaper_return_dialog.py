"""reaper_return_dialog.py — Unified "Returned from REAPER" Confirmation Dialog.

Single-responsibility UI dialog presented when Radio & TV Story Segmenter
receives a processed audio render via REAPER's `Alt+Shift+R` Render & Return
workflow (both Standard View audio swaps and Story Builder direct-to-Standard
View handoffs).

Design invariants:
- No unrequested icons or decorative emojis (AGENTS.md Section 7).
- Zero-flash parenting: every widget receives an explicit parent before
  visibility/layout calls (AGENTS.md Section 9.5).
- Uses `make_dialog_maximizable(self)` for automatic screen-aware sizing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from core_utils import format_time, make_dialog_maximizable


class ReaperReturnDialog(QDialog):
    """Unified confirmation dialog for processed audio returned from REAPER."""

    ACTION_OPEN_STANDARD = "open_standard"
    ACTION_KEEP_STORY_BUILDER = "keep_story_builder"
    ACTION_APPLY_STANDARD = "apply_standard"
    ACTION_CANCEL = "cancel"

    def __init__(
        self,
        parent=None,
        *,
        mode: str = "story_builder",
        rendered_audio: str | Path = "",
        duration_sec: float = 0.0,
        item_count: int = 0,
        region_count: int = 0,
        marker_count: int = 0,
        regions_match_existing: bool = False,
        extra_note: str = "",
        show_keep_story_builder: bool = True,
        language: str = "en",
    ) -> None:
        super().__init__(parent)
        self.mode = str(mode or "story_builder").strip().lower()
        self.selected_action: str = self.ACTION_CANCEL
        self._language = str(language or "en")
        self._region_count = max(0, int(region_count or 0))
        self._marker_count = max(0, int(marker_count or 0))

        self.setWindowTitle("Returned from REAPER")
        self.setModal(True)
        self.setMinimumWidth(480)
        make_dialog_maximizable(self)

        audio_name = Path(str(rendered_audio)).name if rendered_audio else "processed_audio.wav"
        dur_str = format_time(max(0.0, float(duration_sec or 0.0))) if duration_sec and duration_sec > 0.0 else ""

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        heading_text = (
            "Processed REAPER Master Ready for Standard View"
            if self.mode == "story_builder"
            else "Processed REAPER Audio Ready"
        )
        self.heading_label = QLabel(heading_text, self)
        self.heading_label.setWordWrap(True)
        self.heading_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        root.addWidget(self.heading_label)

        if self.mode == "story_builder":
            body_text = (
                "Your REAPER mixdown finished rendering. Open the finished master directly in "
                "Standard View (Ready to Publish) with all transcript text, word timestamps, and "
                "speaker labels automatically aligned — no re-transcription required."
            )
        else:
            body_text = (
                "A processed audio render from REAPER was detected. Apply it in Standard View now? "
                "Your transcript, word timestamps, and segments will be preserved, and you can revert "
                "to the original audio at any time."
            )
        self.body_label = QLabel(body_text, self)
        self.body_label.setWordWrap(True)
        root.addWidget(self.body_label)

        # Summary card
        summary_frame = QFrame(self)
        summary_frame.setFrameShape(QFrame.Shape.StyledPanel)
        summary_layout = QVBoxLayout(summary_frame)
        summary_layout.setContentsMargins(12, 10, 12, 10)
        summary_layout.setSpacing(4)

        file_line = f"Rendered file: {audio_name}"
        if dur_str:
            file_line += f"  ({dur_str})"
        self.file_label = QLabel(file_line, summary_frame)
        self.file_label.setWordWrap(True)
        self.file_label.setStyleSheet("font-weight: bold;")
        summary_layout.addWidget(self.file_label)

        meta_parts = []
        if self.mode == "story_builder" and item_count > 0:
            meta_parts.append(f"{int(item_count)} REAPER clip(s) mapped")
        if region_count > 0:
            meta_parts.append(f"{int(region_count)} REAPER region(s)")
        if marker_count > 0:
            meta_parts.append(f"{int(marker_count)} named point marker(s)")
        self.meta_label = QLabel(" | ".join(meta_parts) if meta_parts else "", summary_frame)
        self.meta_label.setWordWrap(True)
        self.meta_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        summary_layout.addWidget(self.meta_label)

        root.addWidget(summary_frame)

        # Optional warning / tail note
        self.note_label = QLabel(str(extra_note or "").strip(), self)
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet("color: #f59e0b; font-size: 11px;")
        root.addWidget(self.note_label)

        # Optional REAPER Regions & Point Markers import checkboxes
        self.regions_checkbox = QCheckBox(self)
        if region_count > 0:
            if self.mode == "standard" and regions_match_existing:
                self.regions_checkbox.setText(
                    f"Import {int(region_count)} REAPER region(s) as Segments (matches existing segments)"
                )
                self.regions_checkbox.setChecked(False)
            elif self.mode == "standard":
                self.regions_checkbox.setText(
                    f"Import {int(region_count)} updated REAPER region(s) as Segments"
                )
                self.regions_checkbox.setChecked(True)
            else:
                self.regions_checkbox.setText(
                    f"Import {int(region_count)} REAPER region(s) as Segments"
                )
                self.regions_checkbox.setChecked(True)
        else:
            self.regions_checkbox.setText("Import REAPER regions as Segments")
            self.regions_checkbox.setChecked(False)
        root.addWidget(self.regions_checkbox)

        self.markers_checkbox = QCheckBox(self)
        if marker_count > 0:
            self.markers_checkbox.setText(
                f"Import {int(marker_count)} named REAPER point marker(s) as Editorial Comments"
            )
            self.markers_checkbox.setChecked(True)
        else:
            self.markers_checkbox.setText("Import REAPER point markers as Editorial Comments")
            self.markers_checkbox.setChecked(False)
        root.addWidget(self.markers_checkbox)

        # Action button row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.cancel_btn = QPushButton("Cancel", self)
        self.cancel_btn.clicked.connect(self._on_cancel)
        btn_row.addWidget(self.cancel_btn)
        btn_row.addStretch(1)

        self.keep_sb_btn: Optional[QPushButton] = None
        if self.mode == "story_builder" and show_keep_story_builder:
            self.keep_sb_btn = QPushButton("Keep Editing in Story Builder", self)
            self.keep_sb_btn.clicked.connect(self._on_keep_story_builder)
            btn_row.addWidget(self.keep_sb_btn)

        primary_label = (
            "Open Master in Standard View (Ready to Publish)"
            if self.mode == "story_builder"
            else "Apply in Standard View"
        )
        self.primary_btn = QPushButton(primary_label, self)
        self.primary_btn.setDefault(True)
        self.primary_btn.setAutoDefault(True)
        self.primary_btn.clicked.connect(self._on_primary)
        btn_row.addWidget(self.primary_btn)

        root.addLayout(btn_row)

        # Apply visibility only AFTER all widgets are parented and attached to layouts (zero-flash invariant).
        self.meta_label.setVisible(bool(meta_parts))
        self.note_label.setVisible(bool(str(extra_note or "").strip()))
        self.regions_checkbox.setVisible(region_count > 0)
        self.markers_checkbox.setVisible(marker_count > 0)

        self.apply_language(self._language)

    def apply_language(self, lang: str = "en") -> None:
        self._language = str(lang or "en")
        if self._language == "es":
            try:
                from ui_i18n import translate_widget_tree

                translate_widget_tree(self, "es")
            except Exception:
                pass

    @property
    def import_regions(self) -> bool:
        return bool(self._region_count > 0 and self.regions_checkbox.isChecked())

    @property
    def import_markers(self) -> bool:
        return bool(self._marker_count > 0 and self.markers_checkbox.isChecked())

    def _on_primary(self) -> None:
        self.selected_action = (
            self.ACTION_OPEN_STANDARD
            if self.mode == "story_builder"
            else self.ACTION_APPLY_STANDARD
        )
        self.accept()

    def _on_keep_story_builder(self) -> None:
        self.selected_action = self.ACTION_KEEP_STORY_BUILDER
        self.accept()

    def _on_cancel(self) -> None:
        self.selected_action = self.ACTION_CANCEL
        self.reject()


__all__ = ["ReaperReturnDialog"]
