"""Word Count & Timing dialog for Standard View and Story Builder."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from word_count_stats import (
    WordCountSummary,
    format_short_duration,
)


def build_plain_text_stats_report(summary: WordCountSummary) -> str:
    """Build a clean plain-text summary suitable for copying to the clipboard."""
    lines = []
    if summary.mode == "story_builder":
        lines.append("Story Builder — Word Count & Timing")
        lines.append(
            f"Active Script: {summary.total_words:,} words ({summary.total_characters:,} characters) · "
            f"{format_short_duration(summary.total_duration_sec, include_tenths=True)}"
        )
        lines.append(
            f"Audio Clips: {summary.audio_words:,} words · "
            f"{format_short_duration(summary.audio_duration_sec, include_tenths=True)}"
        )
        lines.append(
            f"Written Narration: {summary.narration_words:,} words · "
            f"~{format_short_duration(summary.narration_duration_sec, include_tenths=True)} "
            f"(at {int(round(summary.narration_wpm))} WPM)"
        )
        if summary.silence_duration_sec > 0:
            lines.append(
                f"Inserted Silence: {format_short_duration(summary.silence_duration_sec, include_tenths=True)}"
            )
        if summary.muted_words > 0 or summary.muted_duration_sec > 0:
            lines.append(
                f"Muted Clips (Excluded): {summary.muted_words:,} words · "
                f"{format_short_duration(summary.muted_duration_sec, include_tenths=True)}"
            )
        if summary.soft_cut_words > 0 or summary.soft_cut_duration_sec > 0:
            lines.append(
                f"Deleted Cuts (Excluded): {summary.soft_cut_words:,} words · "
                f"{format_short_duration(summary.soft_cut_duration_sec, include_tenths=True)} cut"
            )
    else:
        lines.append("Transcript — Word Count & Timing")
        lines.append(
            f"Full Transcript: {summary.total_words:,} words ({summary.total_characters:,} characters, "
            f"{summary.total_paragraphs:,} paragraphs) · "
            f"{format_short_duration(summary.total_duration_sec, include_tenths=False)}"
        )
        if summary.active_segment_words > 0 or summary.active_segment_duration_sec > 0:
            seg_label = summary.active_segment_title or "Selected Segment"
            lines.append(
                f"{seg_label}: {summary.active_segment_words:,} words · "
                f"{format_short_duration(summary.active_segment_duration_sec, include_tenths=True)}"
            )

    if summary.selection is not None and summary.selection.words > 0:
        sel = summary.selection
        prefix = "~" if sel.is_estimated else ""
        lines.append(
            f"Selection: {sel.words:,} words ({sel.characters:,} characters) · "
            f"{prefix}{format_short_duration(sel.duration_sec, include_tenths=True)}"
        )

    if summary.speaker_breakdown:
        lines.append("")
        lines.append("By Speaker:")
        total_w = max(1, summary.total_words)
        for spk in summary.speaker_breakdown:
            pct = (spk.words / total_w) * 100.0
            lines.append(
                f"  {spk.speaker}: {spk.words:,} words ({pct:.0f}%) · "
                f"{format_short_duration(spk.duration_sec, include_tenths=False)}"
            )
    return "\n".join(lines)


class WordCountDialog(QDialog):
    """Modal dialog displaying word counts, selection timing, and speaker breakdown."""

    def __init__(self, summary: WordCountSummary, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._summary = summary
        self.setWindowTitle("Word Count & Timing")
        self.setMinimumWidth(430)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # 1. Selection section (only shown when text is highlighted)
        if summary.selection is not None and summary.selection.words > 0:
            sel = summary.selection
            sel_group = QGroupBox("Selection", self)
            sel_form = QFormLayout(sel_group)
            sel_form.setContentsMargins(10, 10, 10, 10)
            sel_form.setSpacing(6)
            sel_form.addRow("Words:", QLabel(f"{sel.words:,}", sel_group))
            sel_form.addRow("Characters:", QLabel(f"{sel.characters:,}", sel_group))
            dur_txt = format_short_duration(sel.duration_sec, include_tenths=True)
            if sel.is_estimated:
                dur_txt = f"~{dur_txt} ({int(round(summary.narration_wpm))} WPM)"
            sel_form.addRow("Duration:", QLabel(dur_txt, sel_group))
            root.addWidget(sel_group)

        # 2. Main Overview section
        if summary.mode == "story_builder":
            ov_group = QGroupBox("Story Builder Script", self)
            ov_form = QFormLayout(ov_group)
            ov_form.setContentsMargins(10, 10, 10, 10)
            ov_form.setSpacing(6)
            ov_form.addRow(
                "Active Words:",
                QLabel(f"{summary.total_words:,} ({summary.total_characters:,} chars)", ov_group),
            )
            ov_form.addRow(
                "Audio Clips:",
                QLabel(
                    f"{summary.audio_words:,} words · {format_short_duration(summary.audio_duration_sec, include_tenths=True)}",
                    ov_group,
                ),
            )
            ov_form.addRow(
                "Written Narration:",
                QLabel(
                    f"{summary.narration_words:,} words · ~{format_short_duration(summary.narration_duration_sec, include_tenths=True)} "
                    f"({int(round(summary.narration_wpm))} WPM)",
                    ov_group,
                ),
            )
            if summary.silence_duration_sec > 0:
                ov_form.addRow(
                    "Inserted Silence:",
                    QLabel(format_short_duration(summary.silence_duration_sec, include_tenths=True), ov_group),
                )
            if summary.muted_words > 0 or summary.muted_duration_sec > 0:
                ov_form.addRow(
                    "Muted Clips (Excluded):",
                    QLabel(
                        f"{summary.muted_words:,} words · {format_short_duration(summary.muted_duration_sec, include_tenths=True)}",
                        ov_group,
                    ),
                )
            if summary.soft_cut_words > 0 or summary.soft_cut_duration_sec > 0:
                ov_form.addRow(
                    "Deleted Cuts (Excluded):",
                    QLabel(
                        f"{summary.soft_cut_words:,} words · {format_short_duration(summary.soft_cut_duration_sec, include_tenths=True)} cut",
                        ov_group,
                    ),
                )
            ov_form.addRow(
                "Total Runtime:",
                QLabel(format_short_duration(summary.total_duration_sec, include_tenths=True), ov_group),
            )
            root.addWidget(ov_group)
        else:
            ov_group = QGroupBox("Full Transcript", self)
            ov_form = QFormLayout(ov_group)
            ov_form.setContentsMargins(10, 10, 10, 10)
            ov_form.setSpacing(6)
            ov_form.addRow("Words:", QLabel(f"{summary.total_words:,}", ov_group))
            ov_form.addRow("Characters:", QLabel(f"{summary.total_characters:,}", ov_group))
            ov_form.addRow("Paragraphs:", QLabel(f"{summary.total_paragraphs:,}", ov_group))
            ov_form.addRow(
                "Total Duration:",
                QLabel(format_short_duration(summary.total_duration_sec, include_tenths=False), ov_group),
            )
            root.addWidget(ov_group)

            if summary.active_segment_words > 0 or summary.active_segment_duration_sec > 0:
                seg_group = QGroupBox("Selected Segment", self)
                seg_form = QFormLayout(seg_group)
                seg_form.setContentsMargins(10, 10, 10, 10)
                seg_form.setSpacing(6)
                if summary.active_segment_title:
                    seg_form.addRow("Title:", QLabel(summary.active_segment_title, seg_group))
                seg_form.addRow("Words:", QLabel(f"{summary.active_segment_words:,}", seg_group))
                seg_form.addRow(
                    "Duration:",
                    QLabel(format_short_duration(summary.active_segment_duration_sec, include_tenths=True), seg_group),
                )
                root.addWidget(seg_group)

        # 3. Speaker Breakdown table
        if summary.speaker_breakdown:
            spk_group = QGroupBox("By Speaker", self)
            spk_layout = QVBoxLayout(spk_group)
            spk_layout.setContentsMargins(8, 10, 8, 8)
            table = QTableWidget(len(summary.speaker_breakdown), 4, spk_group)
            try:
                from ui_i18n import get_ui_language, tr_ui
                _lang = get_ui_language(parent)
                _headers = [tr_ui(h, _lang) for h in ("Speaker", "Words", "Time", "Share")]
            except Exception:
                _headers = ["Speaker", "Words", "Time", "Share"]
            table.setHorizontalHeaderLabels(_headers)
            table.verticalHeader().setVisible(False)
            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
            table.setAlternatingRowColors(True)
            total_w = max(1, summary.total_words)
            for r, spk in enumerate(summary.speaker_breakdown):
                pct = (spk.words / total_w) * 100.0
                it_name = QTableWidgetItem(spk.speaker)
                it_words = QTableWidgetItem(f"{spk.words:,}")
                it_words.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                it_time = QTableWidgetItem(format_short_duration(spk.duration_sec, include_tenths=False))
                it_time.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                it_pct = QTableWidgetItem(f"{pct:.0f}%")
                it_pct.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(r, 0, it_name)
                table.setItem(r, 1, it_words)
                table.setItem(r, 2, it_time)
                table.setItem(r, 3, it_pct)
            hdr = table.horizontalHeader()
            hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for col in (1, 2, 3):
                hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
            row_h = 26
            visible_rows = min(6, max(1, len(summary.speaker_breakdown)))
            table.setFixedHeight(min(210, 32 + visible_rows * row_h))
            spk_layout.addWidget(table)
            root.addWidget(spk_group)

        # 4. Action buttons
        btn_row = QHBoxLayout()
        self.copy_summary_btn = QPushButton("Copy Summary", self)
        self.copy_summary_btn.clicked.connect(self._copy_summary)
        self.close_btn = QPushButton("Close", self)
        self.close_btn.setDefault(True)
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.copy_summary_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

    def _copy_summary(self) -> None:
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(build_plain_text_stats_report(self._summary))
            try:
                from ui_i18n import get_ui_language, tr_ui
                copied_label = tr_ui("Copied", get_ui_language(self.parent()))
            except Exception:
                copied_label = "Copied"
            self.copy_summary_btn.setText(copied_label)
