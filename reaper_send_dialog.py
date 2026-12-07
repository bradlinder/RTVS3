"""reaper_send_dialog.py — Compact "Send to REAPER" Options Dialog.

Allows the user to choose scope, unselected audio handling, take markers,
item notes, and speaker color coding before launching REAPER, with an option
to save choices as defaults and skip the prompt on future sends.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
)

from reaper_launcher import _read_reaper_export_prefs


class SendToReaperDialog(QDialog):
    """Compact options picker shown before exporting & launching a REAPER companion project."""

    def __init__(self, main_win: Any, parent: Optional[Any] = None) -> None:
        super().__init__(parent)
        self._main_win = main_win
        self._is_assembly = str(getattr(main_win, "project_type", "standard") or "standard").strip().lower() == "assembly"
        self._stories = list(getattr(main_win, "stories", None) or [])
        self._selected_indices = [
            int(i)
            for i in (getattr(main_win, "current_selected_story_indices", None) or [])
            if isinstance(i, int) and 0 <= i < len(self._stories)
        ]
        prefs = _read_reaper_export_prefs(main_win)

        self.setWindowTitle("Send to REAPER")
        self.setMinimumWidth(460)
        self.resize(500, 340 if not self._is_assembly else 260)

        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        intro = QLabel(
            "Choose what to include in the companion REAPER project (.rpp):",
            self,
        )
        intro.setWordWrap(True)
        root.addWidget(intro)

        self.scope_combo: Optional[QComboBox] = None
        self.unselected_combo: Optional[QComboBox] = None

        if not self._is_assembly:
            scope_group = QGroupBox("Timeline Scope", self)
            scope_form = QFormLayout(scope_group)
            scope_form.setSpacing(8)

            self.scope_combo = QComboBox(scope_group)
            self.scope_combo.addItem("Full Episode (continuous audio with story splits)", "full")
            if self._stories:
                self.scope_combo.addItem(f"All Stories Only ({len(self._stories)} stories, omit gaps)", "all_stories")
                if self._selected_indices:
                    self.scope_combo.addItem(
                        f"Selected Stories Only ({len(self._selected_indices)} selected)",
                        "selected_stories",
                    )
            cur_scope = str(prefs.get("scope", "full") or "full")
            idx_scope = self.scope_combo.findData(cur_scope)
            if idx_scope >= 0:
                self.scope_combo.setCurrentIndex(idx_scope)
            scope_form.addRow("Export scope:", self.scope_combo)

            self.unselected_combo = QComboBox(scope_group)
            self.unselected_combo.addItem("Keep active (split into separate items)", "split")
            self.unselected_combo.addItem("Mute non-story items", "muted")
            cur_unselected = str(prefs.get("unselected_audio_mode", "split") or "split")
            idx_unsel = self.unselected_combo.findData(cur_unselected)
            if idx_unsel >= 0:
                self.unselected_combo.setCurrentIndex(idx_unsel)
            scope_form.addRow("Non-story audio:", self.unselected_combo)

            self.scope_combo.currentIndexChanged.connect(self._sync_unselected_enabled)
            root.addWidget(scope_group)
            self._sync_unselected_enabled()

        data_group = QGroupBox("Data & Metadata", self)
        data_form = QFormLayout(data_group)
        data_form.setSpacing(8)

        self.include_notes_chk = QCheckBox("Include speaker-attributed transcript text in item notes", data_group)
        self.include_notes_chk.setChecked(bool(prefs.get("include_notes", True)))
        data_form.addRow(self.include_notes_chk)

        self.color_items_chk = QCheckBox("Color items by speaker", data_group)
        self.color_items_chk.setChecked(bool(prefs.get("color_items", True)))
        if self._is_assembly:
            self.color_items_chk.setEnabled(False)
        data_form.addRow(self.color_items_chk)

        self.marker_style_combo = QComboBox(data_group)
        self.marker_style_combo.addItem("Speaker changes only (Clean)", "speakers")
        self.marker_style_combo.addItem("Every sentence (Phrase cues)", "sentences")
        self.marker_style_combo.addItem("None (No take markers)", "none")
        cur_style = str(prefs.get("marker_style", "speakers") or "speakers")
        idx_style = self.marker_style_combo.findData(cur_style)
        if idx_style >= 0:
            self.marker_style_combo.setCurrentIndex(idx_style)
        if self._is_assembly:
            self.marker_style_combo.setEnabled(False)
        data_form.addRow("Take markers:", self.marker_style_combo)

        root.addWidget(data_group)

        self.save_defaults_chk = QCheckBox(
            "Save as defaults and don't ask again (re-enable anytime in Preferences > External Audio & Video Editors)",
            self,
        )
        self.save_defaults_chk.setChecked(False)
        root.addWidget(self.save_defaults_chk)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if ok_btn is not None:
            ok_btn.setText("Send to REAPER")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _sync_unselected_enabled(self) -> None:
        if self.scope_combo is None or self.unselected_combo is None:
            return
        is_full = str(self.scope_combo.currentData() or "full") == "full"
        self.unselected_combo.setEnabled(is_full)

    def get_export_options(self) -> Dict[str, Any]:
        """Return the selected REAPER export options dict."""
        return {
            "scope": str(self.scope_combo.currentData() or "full") if self.scope_combo is not None else "full",
            "unselected_audio_mode": (
                str(self.unselected_combo.currentData() or "split")
                if self.unselected_combo is not None
                else "split"
            ),
            "include_notes": bool(self.include_notes_chk.isChecked()),
            "color_items": bool(self.color_items_chk.isChecked()),
            "marker_style": str(self.marker_style_combo.currentData() or "speakers"),
            "save_as_defaults": bool(self.save_defaults_chk.isChecked()),
        }

    def persist_defaults_if_requested(self) -> None:
        """Persist chosen options as defaults and disable future prompts if checked."""
        opts = self.get_export_options()
        if not opts["save_as_defaults"]:
            return
        settings = getattr(self._main_win, "settings_store", None)
        if settings is None or not hasattr(settings, "setValue"):
            return
        try:
            settings.setValue("reaper_include_notes", "true" if opts["include_notes"] else "false")
            settings.setValue("reaper_color_items", "true" if opts["color_items"] else "false")
            settings.setValue("reaper_marker_style", opts["marker_style"])
            settings.setValue("reaper_default_scope", opts["scope"])
            settings.setValue("reaper_unselected_audio_mode", opts["unselected_audio_mode"])
            settings.setValue("reaper_prompt_before_send", "false")
            if hasattr(settings, "sync"):
                settings.sync()
        except Exception:
            pass
