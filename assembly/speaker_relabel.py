"""assembly/speaker_relabel.py — Speaker Picker & Source-Aware Relabel Dialog for Story Builder.

Reuses `ChangeSpeakerDialog` (single-source) and `is_generic_speaker_label` from
core modules, and adds multi-source scope disambiguation so renaming generic labels
like `SPEAKER_01` defaults to clips from the same source recording rather than
accidentally relabeling a different person from another recording.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core_utils import apply_window_titlebar_theme, make_dialog_maximizable
from speaker_dialogs import ChangeSpeakerDialog
from speaker_name_matcher import is_generic_speaker_label
from .model import AssemblyClip


def _clip_source_key(clip: AssemblyClip) -> str:
    raw = str(clip.source_audio_abs or clip.source_audio or "").strip()
    if not raw:
        return ""
    try:
        return str(Path(raw)).lower()
    except Exception:
        return raw.lower()


def _clip_source_name(clip: AssemblyClip) -> str:
    raw = str(clip.source_audio_abs or clip.source_audio or "").strip()
    return Path(raw).name if raw else "this source"


class StoryBuilderSpeakerScopeDialog(QDialog):
    """Multi-source speaker scope dialog offering This Source, All Sources, or This Clip Only."""

    def __init__(
        self,
        current_name: str,
        target_name: str,
        *,
        source_filename: str,
        source_match_count: int,
        total_match_count: int,
        source_count: int,
        prefer_source_scope: bool = True,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Change Speaker")
        self.setMinimumWidth(560)
        make_dialog_maximizable(self)
        apply_window_titlebar_theme(self)
        self.choice: Optional[str] = None  # "source", "all", "single", or None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        prompt_lbl = QLabel(
            f"Change <b>'{html.escape(current_name)}'</b> to <b>'{html.escape(target_name)}'</b> for:",
            self,
        )
        prompt_lbl.setWordWrap(True)
        prompt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(prompt_lbl)

        note_txt = (
            f"Clips labeled '{html.escape(current_name)}' appear across {source_count} different source files. "
            + (
                "Because this is a generic speaker label, scoping to the same source file is recommended."
                if prefer_source_scope
                else "Choose whether to rename across all source files or only this recording."
            )
        )
        note_lbl = QLabel(note_txt, self)
        note_lbl.setWordWrap(True)
        note_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        note_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_source = QPushButton(f"This Source ({source_filename} — {source_match_count})", self)
        self.btn_source.setMinimumHeight(36)
        self.btn_source.setDefault(prefer_source_scope)
        self.btn_source.clicked.connect(lambda: self._pick("source"))
        btn_row.addWidget(self.btn_source, 1)

        self.btn_all = QPushButton(f"All in Story ({total_match_count} clips)", self)
        self.btn_all.setMinimumHeight(36)
        self.btn_all.setDefault(not prefer_source_scope)
        self.btn_all.clicked.connect(lambda: self._pick("all"))
        btn_row.addWidget(self.btn_all, 1)

        self.btn_single = QPushButton("This Clip Only", self)
        self.btn_single.setMinimumHeight(36)
        self.btn_single.clicked.connect(lambda: self._pick("single"))
        btn_row.addWidget(self.btn_single, 1)

        self.btn_cancel = QPushButton("Cancel", self)
        self.btn_cancel.setMinimumHeight(36)
        self.btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_cancel)

        layout.addLayout(btn_row)
        self.adjustSize()

    def _pick(self, choice: str) -> None:
        self.choice = choice
        self.accept()


class SpeakerNamePickerDialog(QDialog):
    """Editable combobox picker listing existing story speakers and saved Station Voice Profiles."""

    def __init__(
        self,
        current_speaker: str,
        suggestions: Sequence[str],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Relabel Speaker")
        self.setMinimumWidth(400)
        make_dialog_maximizable(self)
        apply_window_titlebar_theme(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        lbl = QLabel("Select an existing speaker / voice profile or enter a new name:", self)
        lbl.setWordWrap(True)
        layout.addWidget(lbl)

        self.combo = QComboBox(self)
        self.combo.setEditable(True)
        self.combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        seen = set()
        for name in suggestions:
            clean = str(name or "").strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                self.combo.addItem(clean)
        self.combo.setCurrentText(str(current_speaker or "").strip())
        if self.combo.lineEdit() is not None:
            self.combo.lineEdit().selectAll()
        layout.addWidget(self.combo)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def selected_name(self) -> str:
        return self.combo.currentText().strip()


def apply_speaker_relabel(
    clips: Sequence[AssemblyClip],
    target_clip_id: str,
    new_speaker: str,
    scope: str = "single",
) -> Tuple[List[AssemblyClip], int]:
    """Pure headless helper: return `(updated_clips, changed_count)` for scope in {'single','source','all'}."""
    target_name = str(new_speaker or "").strip()
    if not target_name:
        return (list(clips), 0)

    target_clip = next((c for c in clips if c.id == target_clip_id), None)
    if target_clip is None:
        return (list(clips), 0)

    old_norm = str(target_clip.speaker or "").strip().lower()
    target_src = _clip_source_key(target_clip)

    updated: List[AssemblyClip] = []
    changed = 0
    for c in clips:
        should_change = False
        if c.id == target_clip_id:
            should_change = True
        elif scope == "all" and old_norm and c.is_audio and str(c.speaker or "").strip().lower() == old_norm:
            should_change = True
        elif (
            scope == "source"
            and old_norm
            and c.is_audio
            and str(c.speaker or "").strip().lower() == old_norm
            and _clip_source_key(c) == target_src
        ):
            should_change = True

        if should_change and str(c.speaker or "").strip() != target_name:
            d = c.to_dict()
            d["speaker"] = target_name
            updated.append(AssemblyClip.from_dict(d))
            changed += 1
        else:
            updated.append(AssemblyClip.from_dict(c.to_dict()))
    return (updated, changed)


def prompt_relabel_story_speaker(
    parent: Optional[QWidget],
    clips: Sequence[AssemblyClip],
    target_clip_id: str,
    current_speaker: str,
    *,
    preset_new_speaker: Optional[str] = None,
    voice_profile_names: Sequence[str] = (),
) -> Optional[Tuple[List[AssemblyClip], str]]:
    """Interactive picker + source-aware scope prompt returning `(new_clips, undo_description)` or None."""
    target_clip = next((c for c in clips if c.id == target_clip_id), None)
    if target_clip is None:
        return None

    new_name = str(preset_new_speaker or "").strip()
    if not new_name:
        suggestions: List[str] = []
        for c in clips:
            if c.is_audio and c.speaker.strip():
                suggestions.append(c.speaker.strip())
        suggestions.extend(str(n).strip() for n in voice_profile_names if str(n).strip())
        picker = SpeakerNamePickerDialog(current_speaker, suggestions, parent=parent)
        if not picker.exec():
            return None
        new_name = picker.selected_name()
        if not new_name or new_name == str(current_speaker or "").strip():
            return None

    old_clean = str(current_speaker or "").strip()
    old_norm = old_clean.lower()
    matching = [
        c for c in clips if c.is_audio and old_norm and str(c.speaker or "").strip().lower() == old_norm
    ]

    scope = "single"
    if len(matching) > 1:
        target_src = _clip_source_key(target_clip)
        distinct_sources = {_clip_source_key(c) for c in matching}
        if len(distinct_sources) > 1:
            src_matches = [c for c in matching if _clip_source_key(c) == target_src]
            prefer_src = bool(is_generic_speaker_label(old_clean))
            dlg = StoryBuilderSpeakerScopeDialog(
                old_clean,
                new_name,
                source_filename=_clip_source_name(target_clip),
                source_match_count=len(src_matches),
                total_match_count=len(matching),
                source_count=len(distinct_sources),
                prefer_source_scope=prefer_src,
                parent=parent,
            )
            if not dlg.exec() or not dlg.choice:
                return None
            scope = dlg.choice
        else:
            dlg = ChangeSpeakerDialog(old_clean, new_name, parent=parent)
            apply_window_titlebar_theme(dlg)
            if not dlg.exec() or not dlg.choice:
                return None
            scope = dlg.choice

    updated, count = apply_speaker_relabel(clips, target_clip_id, new_name, scope=scope)
    if count <= 0:
        return None
    desc = f"Relabel speaker to '{new_name}'" if count == 1 else f"Relabel {count} clips to '{new_name}'"
    return (updated, desc)


__all__ = [
    "StoryBuilderSpeakerScopeDialog",
    "SpeakerNamePickerDialog",
    "apply_speaker_relabel",
    "prompt_relabel_story_speaker",
]
