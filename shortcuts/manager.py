"""shortcuts/manager.py — Core ShortcutsManager coordinator and QSettings integration."""
from __future__ import annotations

from typing import Dict, List, Optional

from PySide6.QtCore import QObject, QSettings, Qt, Signal
from PySide6.QtGui import QKeySequence

from shortcuts.schema import (
    ACTION_ALIASES,
    SHORTCUT_DEFINITIONS,
    ShortcutDef,
    format_sequence_display,
    get_platform_default,
    normalize_sequence_string,
)


class ShortcutsManager(QObject):
    """Central repository and coordinator for all configurable application shortcuts."""

    shortcutsChanged = Signal()

    def __init__(self, settings_store: Optional[QSettings] = None):
        super().__init__()
        if settings_store is None:
            settings_store = QSettings("RadioTVStorySegmenter", "RadioTVStorySegmenter")
        self.settings_store = settings_store
        self._overrides: Dict[str, str] = {}
        self.load()

    def load(self):
        """Read customized shortcut overrides from QSettings."""
        self._overrides.clear()
        try:
            self.settings_store.beginGroup("keyboard_shortcuts")
            for defn in SHORTCUT_DEFINITIONS:
                val = self.settings_store.value(defn.action_id, None)
                if val is not None and str(val).strip() != "":
                    # Migrate legacy F3 / Shift+F3 shortcuts to modern Ctrl+G / Ctrl+Shift+G
                    str_val = str(val).strip()
                    if defn.action_id == "find_next" and str_val in ("F3", "Meta+G"):
                        continue
                    if defn.action_id == "find_prev" and str_val in ("Shift+F3", "Meta+Shift+G"):
                        continue
                    if defn.action_id == "manage_terminology" and str_val in ("Ctrl+Shift+G", "Meta+Shift+G"):
                        continue
                    self._overrides[defn.action_id] = str_val
            self.settings_store.endGroup()
        except Exception as exc:
            print(f"[SHORTCUTS] Error loading shortcut settings: {exc}")

    def get_definitions(self) -> List[ShortcutDef]:
        return SHORTCUT_DEFINITIONS

    def get_definition(self, action_id: str) -> Optional[ShortcutDef]:
        target_id = ACTION_ALIASES.get(action_id, action_id)
        for defn in SHORTCUT_DEFINITIONS:
            if defn.action_id == target_id:
                return defn
        return None

    def get_default_shortcut(self, action_id: str) -> str:
        target_id = ACTION_ALIASES.get(action_id, action_id)
        defn = self.get_definition(target_id)
        if defn:
            return get_platform_default(defn)
        return ""

    def get_current_shortcut(self, action_id: str) -> str:
        target_id = ACTION_ALIASES.get(action_id, action_id)
        if target_id in self._overrides:
            return self._overrides[target_id]
        if action_id in self._overrides:
            return self._overrides[action_id]
        return self.get_default_shortcut(target_id)

    def is_customized(self, action_id: str) -> bool:
        target_id = ACTION_ALIASES.get(action_id, action_id)
        if target_id not in self._overrides and action_id not in self._overrides:
            return False
        default_seq = normalize_sequence_string(self.get_default_shortcut(target_id))
        cur_seq = normalize_sequence_string(self.get_current_shortcut(target_id))
        return cur_seq != default_seq

    def set_shortcut(self, action_id: str, new_seq: str):
        """Set a shortcut override for action_id. Passing empty string or None sets to None."""
        target_id = ACTION_ALIASES.get(action_id, action_id)
        if not new_seq or new_seq.strip() in ("", "None", "<none>"):
            self._overrides[target_id] = "None"
            return

        normalized = normalize_sequence_string(new_seq)
        default_seq = normalize_sequence_string(self.get_default_shortcut(target_id))
        if normalized == default_seq:
            if target_id in self._overrides:
                del self._overrides[target_id]
            if action_id in self._overrides:
                del self._overrides[action_id]
        else:
            self._overrides[target_id] = normalized

    def reset_shortcut(self, action_id: str):
        """Reset a single shortcut back to its platform default."""
        target_id = ACTION_ALIASES.get(action_id, action_id)
        if target_id in self._overrides:
            del self._overrides[target_id]
        if action_id in self._overrides:
            del self._overrides[action_id]

    def reset_all(self):
        """Reset all shortcuts back to application defaults."""
        self._overrides.clear()

    def save(self):
        """Persist all overrides to QSettings and emit notification signal."""
        try:
            self.settings_store.beginGroup("keyboard_shortcuts")
            self.settings_store.remove("")  # remove existing keys in group
            for act_id, seq_str in self._overrides.items():
                self.settings_store.setValue(act_id, seq_str)
            self.settings_store.endGroup()
            self.settings_store.sync()
        except Exception as exc:
            print(f"[SHORTCUTS] Error saving shortcut settings: {exc}")
        self.shortcutsChanged.emit()

    def find_conflict(self, candidate_seq: str, excluding_action_id: str = "") -> Optional[ShortcutDef]:
        """Check if candidate_seq is already bound to another action."""
        if not candidate_seq or candidate_seq.strip() in ("", "None", "<none>"):
            return None
        norm_candidate = normalize_sequence_string(candidate_seq).lower()
        if not norm_candidate:
            return None

        for defn in SHORTCUT_DEFINITIONS:
            if defn.action_id == excluding_action_id:
                continue
            cur = self.get_current_shortcut(defn.action_id)
            if not cur or cur in ("None", "<none>"):
                continue
            if normalize_sequence_string(cur).lower() == norm_candidate:
                return defn
        return None

    def apply_to_window(self, window):
        """Update shortcuts on all QAction and QShortcut objects on MainWindow,
        configuring ApplicationShortcut context so in-focus app shortcuts reliably override other apps."""
        from prs_shared import platform_seq

        _WINDOW_SCOPED_ACTION_IDS = {
            "close_project",
            "toggle_edit_mode",
            "find_text",
            "find_replace",
            "add_comment",
            "fmt_bold",
            "fmt_italic",
            "fmt_underline",
            "fmt_strikethrough",
            "fmt_highlight",
            "fmt_clear",
            "split_speaker",
        }
        for defn in SHORTCUT_DEFINITIONS:
            cur_seq = self.get_current_shortcut(defn.action_id)
            if not cur_seq or cur_seq == "None":
                qt_seq = QKeySequence()
            else:
                # platform_seq handles Mac Ctrl->Meta translation if not already done
                qt_seq = platform_seq(cur_seq)

            if defn.attr_name and hasattr(window, defn.attr_name):
                target = getattr(window, defn.attr_name)
                if target is not None:
                    try:
                        target_ctx = (
                            Qt.ShortcutContext.WidgetShortcut
                            if getattr(defn, "is_custom_event", False)
                            else (
                                Qt.ShortcutContext.WindowShortcut
                                if defn.action_id in _WINDOW_SCOPED_ACTION_IDS
                                else Qt.ShortcutContext.ApplicationShortcut
                            )
                        )
                        if defn.is_qshortcut:
                            if defn.action_id == "transcript_font_up" and cur_seq == "Ctrl++" and hasattr(target, "setKeys"):
                                target.setKeys([qt_seq, platform_seq("Ctrl+=")])
                            else:
                                target.setKey(qt_seq)
                            if hasattr(target, "setContext"):
                                target.setContext(target_ctx)
                        else:
                            if defn.action_id == "redo" and not qt_seq.isEmpty():
                                target.setShortcuts([qt_seq, QKeySequence(QKeySequence.StandardKey.Redo)])
                            else:
                                target.setShortcut(qt_seq)
                            if hasattr(target, "setShortcutContext"):
                                target.setShortcutContext(target_ctx)
                            if hasattr(window, "addAction") and target not in window.actions():
                                window.addAction(target)
                    except Exception as exc:
                        print(f"[SHORTCUTS] Failed to apply shortcut {cur_seq} to {defn.attr_name}: {exc}")

        # Update toolbar buttons and controls to dynamically display current shortcuts in tooltips
        button_tooltips = {
            "toggle_comments": ("comments_toggle_btn", "Toggle Comments Sidebar & Annotations"),
            "toggle_edit_mode": ("transcript_mode_toggle_btn", "Switch to Text Editing Mode"),
            "transcript_font_up": ("transcript_font_up_btn", "Increase Transcript Font Size"),
            "transcript_font_down": ("transcript_font_down_btn", "Decrease Transcript Font Size"),
            "transcript_font_reset": ("transcript_font_reset_btn", "Reset Transcript Font Size"),
            "fmt_bold": ("fmt_bold_btn", "Bold"),
            "fmt_italic": ("fmt_italic_btn", "Italic"),
            "fmt_underline": ("fmt_underline_btn", "Underline"),
            "fmt_strikethrough": ("fmt_strike_btn", "Strikethrough"),
            "fmt_highlight": ("transcript_highlight_btn", "Highlight Selected Text"),
            "fmt_clear": ("fmt_clear_btn", "Clear Formatting"),
            "split_speaker": ("fmt_split_btn", "Split Speaker Block at Cursor"),
            "play_pause": ("play_pause_btn", "Play / Pause playback"),
            "mark_story_start": ("set_story_start_btn", "Set start time of selected segment"),
            "mark_story_end": ("set_story_end_btn", "Set end time of selected segment"),
            "set_story_start": ("set_story_start_btn", "Set start time of selected segment"),
            "set_story_end": ("set_story_end_btn", "Set end time of selected segment"),
            "export_stories": ("export_stories_btn", "Unified Export"),
        }

        for action_id, (attr_name, base_text) in button_tooltips.items():
            if hasattr(window, attr_name):
                btn = getattr(window, attr_name)
                if btn is not None:
                    seq_str = self.get_current_shortcut(action_id)
                    if seq_str and seq_str not in ("None", "<none>"):
                        disp_str = format_sequence_display(seq_str)
                        btn.setToolTip(f"{base_text} ({disp_str})")
                    else:
                        btn.setToolTip(base_text)

        sb_ws = getattr(window, "story_builder_workspace", None)
        if sb_ws is not None and hasattr(sb_ws, "apply_shortcuts"):
            try:
                sb_ws.apply_shortcuts(self)
            except Exception as exc:
                print(f"[SHORTCUTS] Failed to sync Story Builder shortcuts: {exc}")
