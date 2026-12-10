"""reaper_send_dialog.py — Compact "Send to REAPER" Options Dialog.

Allows the user to choose scope, unselected audio handling, take markers,
item notes, and speaker color coding before launching REAPER, with an option
to save choices as defaults and skip the prompt on future sends.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

from reaper_launcher import (
    _read_reaper_export_prefs,
    infer_assembly_fallback_dir,
    resolve_companion_rpp_path,
)


class SendToReaperDialog(QDialog):
    """Compact options picker shown before exporting & launching a REAPER companion project."""

    def __init__(self, main_win: Any, parent: Optional[Any] = None, default_rpp_path: Optional[Path] = None) -> None:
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
        if default_rpp_path is not None:
            self._initial_rpp_path = Path(default_rpp_path)
        else:
            ws = getattr(main_win, "story_builder_workspace", None)
            proj = getattr(ws, "project", None) or getattr(ws, "_project", None)
            audio_file = getattr(main_win, "audio_file", None)
            title = (getattr(proj, "title", "") or "Story_Builder") if self._is_assembly else (Path(str(audio_file)).stem if audio_file else "Episode")
            sb_fallback_dir = (
                infer_assembly_fallback_dir(proj, base_dir=getattr(ws, "_project_base_dir", None))
                if self._is_assembly
                else None
            )
            self._initial_rpp_path = resolve_companion_rpp_path(
                project_file=getattr(main_win, "project_file", None),
                media_file=None if self._is_assembly else audio_file,
                project_title=title,
                fallback_dir=sb_fallback_dir,
                location_mode=str(prefs.get("rpp_location_mode", "project_dir")),
                custom_dir=prefs.get("rpp_custom_dir", ""),
            )

        self.setWindowTitle("Send to REAPER")
        self.setMinimumWidth(580)
        self.resize(620, 480 if not self._is_assembly else 400)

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

        scope_group = QGroupBox("Timeline && Track Layout" if not self._is_assembly else "Track Layout", self)
        scope_form = QFormLayout(scope_group)
        scope_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        scope_form.setSpacing(8)

        if not self._is_assembly:
            self.scope_combo = QComboBox(scope_group)
            self.scope_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.scope_combo.addItem("Full Episode (with splits)", "full")
            if self._stories:
                self.scope_combo.addItem(f"All Stories Only ({len(self._stories)} stories)", "all_stories")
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
            self.unselected_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.unselected_combo.addItem("Keep active (split)", "split")
            self.unselected_combo.addItem("Mute non-story items", "muted")
            cur_unselected = str(prefs.get("unselected_audio_mode", "split") or "split")
            idx_unsel = self.unselected_combo.findData(cur_unselected)
            if idx_unsel >= 0:
                self.unselected_combo.setCurrentIndex(idx_unsel)
            scope_form.addRow("Non-story audio:", self.unselected_combo)
            self.scope_combo.currentIndexChanged.connect(self._sync_unselected_enabled)

        self.track_layout_combo = QComboBox(scope_group)
        self.track_layout_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.track_layout_combo.addItem("Single track", "single")
        if not self._is_assembly:
            self.track_layout_combo.addItem("Separate track per story / segment", "per_story")
        self.track_layout_combo.addItem("Separate track per speaker", "per_speaker")
        default_layout = "per_speaker" if self._is_assembly else str(prefs.get("track_layout", "single") or "single")
        cur_layout = str(prefs.get("track_layout", default_layout) or default_layout)
        if self._is_assembly and cur_layout == "per_story":
            cur_layout = "per_speaker"
        idx_lay = self.track_layout_combo.findData(cur_layout)
        if idx_lay >= 0:
            self.track_layout_combo.setCurrentIndex(idx_lay)
        scope_form.addRow("Track layout:", self.track_layout_combo)

        root.addWidget(scope_group)
        if not self._is_assembly:
            self._sync_unselected_enabled()

        data_group = QGroupBox("Data && Metadata", self)
        data_form = QFormLayout(data_group)
        data_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        data_form.setSpacing(8)

        self.include_notes_chk = QCheckBox("Include transcript text in item notes", data_group)
        self.include_notes_chk.setChecked(bool(prefs.get("include_notes", True)))
        data_form.addRow(self.include_notes_chk)

        self.color_items_chk = QCheckBox("Color items by speaker", data_group)
        self.color_items_chk.setChecked(bool(prefs.get("color_items", True)))
        data_form.addRow(self.color_items_chk)

        self.marker_style_combo = QComboBox(data_group)
        self.marker_style_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.marker_style_combo.addItem("Speaker changes only (Clean)", "speakers")
        self.marker_style_combo.addItem("Every sentence (Phrase cues)", "sentences")
        self.marker_style_combo.addItem("None (No take markers)", "none")
        cur_style = str(prefs.get("marker_style", "speakers") or "speakers")
        idx_style = self.marker_style_combo.findData(cur_style)
        if idx_style >= 0:
            self.marker_style_combo.setCurrentIndex(idx_style)
        data_form.addRow("Take markers:", self.marker_style_combo)

        root.addWidget(data_group)

        loc_row = QHBoxLayout()
        loc_row.setSpacing(6)
        loc_lbl = QLabel("Save .rpp to:", self)
        self.output_path_edit = QLineEdit(str(self._initial_rpp_path), self)
        self.output_path_edit.setToolTip("Destination path for the companion REAPER project file (.rpp)")
        browse_rpp_btn = QPushButton("Browse...", self)
        browse_rpp_btn.clicked.connect(self._on_browse_output_path)
        loc_row.addWidget(loc_lbl)
        loc_row.addWidget(self.output_path_edit, 1)
        loc_row.addWidget(browse_rpp_btn)
        root.addLayout(loc_row)

        self.save_defaults_chk = QCheckBox("Save these choices as defaults", self)
        self.save_defaults_chk.setChecked(False)
        root.addWidget(self.save_defaults_chk)

        self.dont_ask_again_chk = QCheckBox("Don't ask again before sending to REAPER", self)
        self.dont_ask_again_chk.setChecked(False)
        root.addWidget(self.dont_ask_again_chk)

        hint_lbl = QLabel(
            "All REAPER defaults (including ruler regions, story colors, and executable path) can be changed anytime in Preferences > External Audio & Video Editors.",
            self,
        )
        hint_lbl.setWordWrap(True)
        hint_lbl.setStyleSheet("color: #888888; font-size: 11px;")
        root.addWidget(hint_lbl)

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

    def _on_browse_output_path(self) -> None:
        current = self.output_path_edit.text().strip() or str(self._initial_rpp_path)
        chosen, _ = QFileDialog.getSaveFileName(
            self,
            "Save Companion REAPER Project",
            current,
            "REAPER Project (*.rpp);;All Files (*)",
        )
        if chosen:
            if not chosen.lower().endswith(".rpp"):
                chosen += ".rpp"
            self.output_path_edit.setText(chosen)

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
            "track_layout": (
                str(self.track_layout_combo.currentData() or "single")
                if getattr(self, "track_layout_combo", None) is not None
                else "single"
            ),
            "output_path": self.output_path_edit.text().strip(),
            "save_as_defaults": bool(self.save_defaults_chk.isChecked()),
            "dont_ask_again": bool(self.dont_ask_again_chk.isChecked()),
        }

    def persist_defaults_if_requested(self) -> None:
        """Persist chosen options as defaults and/or disable future prompts as checked."""
        opts = self.get_export_options()
        save_defs = bool(opts["save_as_defaults"])
        dont_ask = bool(opts["dont_ask_again"])
        if not save_defs and not dont_ask:
            return
        settings = getattr(self._main_win, "settings_store", None)
        if settings is None or not hasattr(settings, "setValue"):
            return
        try:
            if save_defs or dont_ask:
                settings.setValue("reaper_include_notes", "true" if opts["include_notes"] else "false")
                settings.setValue("reaper_color_items", "true" if opts["color_items"] else "false")
                settings.setValue("reaper_marker_style", opts["marker_style"])
                if self.scope_combo is not None:
                    settings.setValue("reaper_default_scope", opts["scope"])
                if self.unselected_combo is not None:
                    settings.setValue("reaper_unselected_audio_mode", opts["unselected_audio_mode"])
                settings.setValue("reaper_track_layout", opts["track_layout"])
                chosen_out = str(opts.get("output_path") or "").strip()
                if chosen_out:
                    chosen_parent = Path(chosen_out).parent
                    if chosen_parent != self._initial_rpp_path.parent:
                        settings.setValue("reaper_rpp_location_mode", "custom_dir")
                        settings.setValue("reaper_rpp_custom_dir", str(chosen_parent))
            if dont_ask:
                settings.setValue("reaper_prompt_before_send", "false")
            if hasattr(settings, "sync"):
                settings.sync()
        except Exception:
            pass
