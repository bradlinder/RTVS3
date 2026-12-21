"""Main application menu bar and action assembly for Radio & TV Story Segmenter."""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from prs_shared import (
    APP_DISPLAY_NAME,
    PROJECT_VERSION,
    ffmpeg_path,
    ffprobe_path,
    format_time,
    platform_seq,
    safe_filename,
)
from core_utils import get_story_vocabulary

class PersistentMenu(QMenu):
    """A QMenu subclass that stays open when checkable toggle options are activated,
    allowing users to toggle multiple items without the menu immediately closing."""

    def addMenu(self, *args, **kwargs):
        if len(args) == 1 and isinstance(args[0], str):
            menu = PersistentMenu(args[0], self)
            super().addMenu(menu)
            return menu
        return super().addMenu(*args, **kwargs)

    def mouseReleaseEvent(self, event):
        is_left = True
        if hasattr(event, "button"):
            btn = event.button()
            is_left = (btn == Qt.MouseButton.LeftButton if hasattr(Qt, "MouseButton") else btn == Qt.LeftButton)
        if is_left:
            pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
            action = self.actionAt(pos)
            if action and action.isCheckable() and not action.menu():
                action.trigger()
                self.update()
                return
        super().mouseReleaseEvent(event)




class UiMenusMixin:
    """Mixin providing menu construction, action shortcut wiring, and menu synchronization."""

    def _is_assembly_mode(self) -> bool:
        return (
            getattr(self, "project_type", "standard") == "assembly"
            and getattr(self, "story_builder_workspace", None) is not None
        )

    def _sync_undo_redo_actions(self) -> None:
        if not hasattr(self, "undo_action") or not hasattr(self, "redo_action"):
            return
        try:
            if self._is_assembly_mode():
                sb_stack = getattr(self.story_builder_workspace, "undo_stack", None)
                has_pending = bool(
                    hasattr(self.story_builder_workspace, "has_pending_text_undo")
                    and self.story_builder_workspace.has_pending_text_undo()
                )
                can_u = bool((sb_stack and sb_stack.canUndo()) or has_pending)
                can_r = bool(sb_stack and sb_stack.canRedo())
                self.undo_action.setEnabled(can_u)
                self.redo_action.setEnabled(can_r)
                u_desc = sb_stack.undoText() if (sb_stack and sb_stack.canUndo()) else ("Edit script" if has_pending else "")
                r_desc = sb_stack.redoText() if (sb_stack and can_r) else ""
                self.undo_action.setText(f"&Undo {u_desc}".strip() if can_u else "&Undo")
                self.redo_action.setText(f"&Redo {r_desc}".strip() if can_r else "&Redo")
            else:
                stack = getattr(self, "undo_stack", None)
                can_u = bool(stack and stack.canUndo())
                can_r = bool(stack and stack.canRedo())
                self.undo_action.setEnabled(can_u)
                self.redo_action.setEnabled(can_r)
                if stack is not None:
                    u_desc = stack.undoText()
                    r_desc = stack.redoText()
                    self.undo_action.setText(f"&Undo {u_desc}".strip() if can_u else "&Undo")
                    self.redo_action.setText(f"&Redo {r_desc}".strip() if can_r else "&Redo")
        except RuntimeError:
            pass
        self._sync_view_menu_for_mode()

    def _sync_file_menu_window_actions(self) -> None:
        """Show 'Close Window' and 'Exit (Close All Windows)' only when 2+ RTVS3 windows are open."""
        try:
            import ui_i18n
            import window_ipc

            listener = getattr(self, "_window_close_listener", None)
            exclude_name = getattr(listener, "server_name", None)
            has_others = window_ipc.has_other_open_windows(exclude_server_name=exclude_name)
            lang = ui_i18n.get_ui_language(self)
            if hasattr(self, "close_window_action") and self.close_window_action is not None:
                self.close_window_action.setVisible(bool(has_others))
            if hasattr(self, "exit_action") and self.exit_action is not None:
                label = "E&xit (Close All Windows)" if has_others else "E&xit"
                self.exit_action.setText(ui_i18n.tr_ui(label, lang))
        except Exception:
            pass

    def _restore_close_window_shortcut_visibility(self) -> None:
        """Keep Ctrl+Shift+W active while the File menu is closed even in single-window mode."""
        try:
            if hasattr(self, "close_window_action") and self.close_window_action is not None:
                self.close_window_action.setVisible(True)
        except Exception:
            pass

    def _toggle_view_panel_1(self, checked: bool) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.set_view_panel_visible("timeline", bool(checked), persist=True)
        elif hasattr(self, "timeline"):
            self.timeline.setVisible(bool(checked))

    def _toggle_view_panel_2(self, checked: bool) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.set_view_panel_visible("transport", bool(checked), persist=True)
        elif hasattr(self, "transcript_panel"):
            self.transcript_panel.setVisible(bool(checked))

    def _toggle_view_panel_3(self, checked: bool) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.set_view_panel_visible("inspector", bool(checked), persist=True)
        elif hasattr(self, "stories_panel"):
            self.stories_panel.setVisible(bool(checked))

    def _toggle_view_panel_4(self, checked: bool) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.set_view_panel_visible("source_bin", bool(checked), persist=True)
        elif hasattr(self, "activity_panel"):
            self.activity_panel.setVisible(bool(checked))

    def _sync_view_menu_for_mode(self) -> None:
        if not hasattr(self, "toggle_timeline_action"):
            return
        try:
            is_sb = self._is_assembly_mode()
            if hasattr(self, "edit_full_transcript_sb_action"):
                self.edit_full_transcript_sb_action.setVisible(not is_sb)
            if hasattr(self, "open_as_standard_project_action"):
                self.open_as_standard_project_action.setVisible(is_sb)
                self.open_as_standard_project_action.setEnabled(is_sb)
            if is_sb:
                states = self.story_builder_workspace.get_view_panel_states()
                pairs = (
                    (self.toggle_timeline_action, "&Timeline Panel", states["timeline"]),
                    (self.toggle_transcript_action, "Preview T&ransport Bar", states["transport"]),
                    (self.toggle_stories_action, "&Clip Inspector Bar", states["inspector"]),
                    (self.toggle_activity_action, "&Source Bin Panel", states["source_bin"]),
                )
                for act, label, checked in pairs:
                    act.blockSignals(True)
                    act.setText(label)
                    act.setVisible(True)
                    act.setChecked(bool(checked))
                    act.blockSignals(False)
                if hasattr(self, "toggle_comments_action"):
                    self.toggle_comments_action.blockSignals(True)
                    self.toggle_comments_action.setVisible(True)
                    sb_cmt_vis = (
                        not self.story_builder_workspace.comments_panel.isHidden()
                        if hasattr(self, "story_builder_workspace")
                        and hasattr(self.story_builder_workspace, "comments_panel")
                        else False
                    )
                    self.toggle_comments_action.setChecked(sb_cmt_vis)
                    self.toggle_comments_action.blockSignals(False)
                if hasattr(self, "toggle_sb_silence_markers_action"):
                    self.toggle_sb_silence_markers_action.blockSignals(True)
                    self.toggle_sb_silence_markers_action.setVisible(True)
                    self.toggle_sb_silence_markers_action.setChecked(bool(states.get("silence_markers", True)))
                    self.toggle_sb_silence_markers_action.blockSignals(False)
                if hasattr(self, "toggle_sb_deleted_cuts_action"):
                    self.toggle_sb_deleted_cuts_action.blockSignals(True)
                    self.toggle_sb_deleted_cuts_action.setVisible(True)
                    self.toggle_sb_deleted_cuts_action.setChecked(bool(states.get("deleted_cuts", False)))
                    self.toggle_sb_deleted_cuts_action.blockSignals(False)
                if hasattr(self, "toggle_sb_long_pauses_action"):
                    self.toggle_sb_long_pauses_action.blockSignals(True)
                    self.toggle_sb_long_pauses_action.setVisible(True)
                    self.toggle_sb_long_pauses_action.setChecked(bool(states.get("long_pauses", True)))
                    self.toggle_sb_long_pauses_action.blockSignals(False)
                if hasattr(self, "shorten_sb_long_pauses_action"):
                    self.shorten_sb_long_pauses_action.setVisible(True)
                if hasattr(self, "toggle_sb_follow_playhead_action"):
                    self.toggle_sb_follow_playhead_action.blockSignals(True)
                    self.toggle_sb_follow_playhead_action.setVisible(True)
                    self.toggle_sb_follow_playhead_action.setChecked(bool(states.get("follow_playhead", True)))
                    self.toggle_sb_follow_playhead_action.blockSignals(False)
                if hasattr(self, "show_waveform_action"):
                    self.show_waveform_action.blockSignals(True)
                    self.show_waveform_action.setChecked(bool(states["waveform"]))
                    self.show_waveform_action.blockSignals(False)
                if hasattr(self, "show_thumbnails_action"):
                    self.show_thumbnails_action.setVisible(False)
                if hasattr(self, "video_preview_action"):
                    self.video_preview_action.setVisible(False)
                if hasattr(self, "_transcript_submenu") and self._transcript_submenu is not None:
                    self._transcript_submenu.menuAction().setVisible(False)
            else:
                vocab = get_story_vocabulary(self)
                pairs = (
                    (
                        self.toggle_timeline_action,
                        "&Timeline Panel",
                        not self.timeline.isHidden() if hasattr(self, "timeline") else True,
                    ),
                    (
                        self.toggle_transcript_action,
                        "&Transcript Panel",
                        not self.transcript_panel.isHidden() if hasattr(self, "transcript_panel") else True,
                    ),
                    (
                        self.toggle_stories_action,
                        f"&{vocab.panel_title}",
                        not self.stories_panel.isHidden() if hasattr(self, "stories_panel") else True,
                    ),
                    (
                        self.toggle_activity_action,
                        "&Activity History Panel",
                        not self.activity_panel.isHidden() if hasattr(self, "activity_panel") else True,
                    ),
                )
                for act, label, checked in pairs:
                    act.blockSignals(True)
                    act.setText(label)
                    act.setVisible(True)
                    act.setChecked(bool(checked))
                    act.blockSignals(False)
                if hasattr(self, "toggle_comments_action"):
                    self.toggle_comments_action.setVisible(True)
                if hasattr(self, "toggle_sb_silence_markers_action"):
                    self.toggle_sb_silence_markers_action.setVisible(False)
                if hasattr(self, "toggle_sb_deleted_cuts_action"):
                    self.toggle_sb_deleted_cuts_action.setVisible(False)
                if hasattr(self, "toggle_sb_long_pauses_action"):
                    self.toggle_sb_long_pauses_action.setVisible(False)
                if hasattr(self, "shorten_sb_long_pauses_action"):
                    self.shorten_sb_long_pauses_action.setVisible(False)
                if hasattr(self, "toggle_sb_follow_playhead_action"):
                    self.toggle_sb_follow_playhead_action.setVisible(False)
                if hasattr(self, "show_waveform_action"):
                    self.show_waveform_action.blockSignals(True)
                    self.show_waveform_action.setChecked(bool(getattr(self, "timeline_show_waveform", True)))
                    self.show_waveform_action.blockSignals(False)
                if hasattr(self, "show_thumbnails_action"):
                    self.show_thumbnails_action.setVisible(True)
                if hasattr(self, "video_preview_action"):
                    self.video_preview_action.setVisible(True)
                if hasattr(self, "_transcript_submenu") and self._transcript_submenu is not None:
                    self._transcript_submenu.menuAction().setVisible(True)
            if hasattr(self, "schedule_word_count_update"):
                self.schedule_word_count_update(0)
        except RuntimeError:
            pass

    def _delegate_to_focused_widget(self, method_name: str, *, allow_main_editors: bool = False) -> bool:
        """If focus is inside a floating dialog or inline text/spinbox field, delegate undo/redo/copy there."""
        from PySide6.QtWidgets import QApplication, QLineEdit, QAbstractSpinBox, QTextEdit, QPlainTextEdit
        focused = QApplication.focusWidget()
        if focused is None:
            return False
        main_editors = (
            getattr(self, "transcript_view", None),
            getattr(getattr(self, "story_builder_workspace", None), "script_editor", None),
        )
        in_other_window = hasattr(focused, "window") and focused.window() is not self
        is_inline_input = isinstance(focused, (QLineEdit, QAbstractSpinBox)) or (
            isinstance(focused, (QTextEdit, QPlainTextEdit)) and focused not in main_editors
        )
        if in_other_window or (is_inline_input and not allow_main_editors):
            fn = getattr(focused, method_name, None)
            if callable(fn):
                fn()
                return True
        return False

    def _trigger_undo(self) -> None:
        if self._delegate_to_focused_widget("undo"):
            return
        if self._is_assembly_mode():
            self.story_builder_workspace.undo()
            self._sync_undo_redo_actions()
        elif getattr(self, "undo_stack", None) is not None:
            if hasattr(self, "flush_pending_transcript_undo"):
                self.flush_pending_transcript_undo()
            if hasattr(self, "_flush_story_excerpt_undo"):
                self._flush_story_excerpt_undo()
            self.undo_stack.undo()

    def _trigger_redo(self) -> None:
        if self._delegate_to_focused_widget("redo"):
            return
        if self._is_assembly_mode():
            self.story_builder_workspace.redo()
            self._sync_undo_redo_actions()
        elif getattr(self, "undo_stack", None) is not None:
            if hasattr(self, "flush_pending_transcript_undo"):
                self.flush_pending_transcript_undo()
            if hasattr(self, "_flush_story_excerpt_undo"):
                self._flush_story_excerpt_undo()
            self.undo_stack.redo()

    def _trigger_copy(self) -> None:
        if self._delegate_to_focused_widget("copy"):
            return
        if self._is_assembly_mode():
            self.story_builder_workspace.handle_copy_action()
        else:
            getattr(self, "trigger_smart_copy", lambda: None)()

    def _trigger_add_comment(self) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.add_comment_from_selection()
        else:
            getattr(self, "add_comment_from_selection", lambda: None)()

    def _trigger_deselect_all(self) -> None:
        if self._is_assembly_mode():
            self.story_builder_workspace.handle_escape_action()
        else:
            getattr(self, "trigger_deselect_all", lambda: None)()

    def _trigger_find(self) -> None:
        self.open_find_dialog()

    def _trigger_replace(self) -> None:
        self.open_find_dialog()

    def _trigger_find_next(self) -> None:
        find_dialog = getattr(self, "find_dialog", None)
        if find_dialog and find_dialog.isVisible():
            find_dialog.find_next()
            return
        if self._is_assembly_mode():
            self.story_builder_workspace.find_in_script(True)
        else:
            getattr(self, "trigger_find_next", lambda: None)()

    def _trigger_find_prev(self) -> None:
        find_dialog = getattr(self, "find_dialog", None)
        if find_dialog and find_dialog.isVisible():
            find_dialog.find_prev()
            return
        if self._is_assembly_mode():
            self.story_builder_workspace.find_in_script(False)
        else:
            getattr(self, "trigger_find_prev", lambda: None)()

    def build_menus(self):
        """Construct the main application menu bar and associated keyboard shortcuts."""
        menubar = self.menuBar()
        menubar.clear()

        # ==========================================
        # File Menu
        # NOTE FOR FUTURE MENU ADDITIONS: Every action added to any menu MUST have an explicit
        # keyboard shortcut assigned via platform_seq(...) or QKeySequence, and MUST be documented
        # in show_shortcuts_dialog() and the README.
        # ==========================================
        file_menu = menubar.addMenu("&File")
        self.file_menu = file_menu
        self.plugin_file_open_actions = []
        self.plugin_export_actions = []
        self._open_remote_sep = None
        self._open_redownload_sep = None
        self._more_export_plugin_sep = None

        # 1. Project Creation & Opening
        from assembly.model import STORY_BUILDER_NAME

        new_proj_menu = file_menu.addMenu("&New Project")
        self.new_project_menu = new_proj_menu

        new_proj_act = QAction("&Standard Project", self)
        new_proj_act.setShortcut(QKeySequence.New)
        new_proj_act.setToolTip("Start a new standard single-source media project in the current window")
        new_proj_act.setStatusTip("Start a new standard single-source media project in the current window")
        new_proj_act.triggered.connect(self.new_project)
        self.new_proj_action = new_proj_act
        new_proj_menu.addAction(new_proj_act)

        new_sb_act = QAction(f"{STORY_BUILDER_NAME}", self)
        new_sb_act.setShortcut(platform_seq("Ctrl+Alt+A"))
        new_sb_act.setToolTip(f"Start a new {STORY_BUILDER_NAME} project in the current window")
        new_sb_act.setStatusTip(f"Start a new {STORY_BUILDER_NAME} project in the current window")
        new_sb_act.triggered.connect(
            lambda _checked=False: getattr(self, "new_story_builder_project", lambda: None)()
        )
        self.new_story_builder_action = new_sb_act
        new_proj_menu.addAction(new_sb_act)

        edit_full_sb_act = QAction(f"Edit Full Transcript in {STORY_BUILDER_NAME}", self)
        edit_full_sb_act.setShortcut(platform_seq("Ctrl+Alt+E"))
        edit_full_sb_act.setToolTip(
            f"Send the entire active transcript into {STORY_BUILDER_NAME} split by speaker turns"
        )
        edit_full_sb_act.setStatusTip(
            f"Send the entire active transcript into {STORY_BUILDER_NAME} split by speaker turns"
        )
        edit_full_sb_act.triggered.connect(
            lambda _checked=False: getattr(self, "edit_full_transcript_in_story_builder", lambda: None)()
        )
        self.edit_full_transcript_sb_action = edit_full_sb_act

        new_window_menu = file_menu.addMenu("New &Window")
        self.new_window_menu = new_window_menu

        new_window_act = QAction("&Standard Project", self)
        new_window_act.setShortcut(platform_seq("Ctrl+Shift+N"))
        new_window_act.setToolTip("Open a new independent application window")
        new_window_act.setStatusTip("Open a new independent application window")
        new_window_act.triggered.connect(
            lambda _checked=False: getattr(self, "open_new_window", lambda **_kw: None)(story_builder=False)
        )
        self.new_window_action = new_window_act
        new_window_menu.addAction(new_window_act)

        new_window_sb_act = QAction(f"{STORY_BUILDER_NAME}", self)
        new_window_sb_act.setShortcut(platform_seq("Ctrl+Shift+Alt+N"))
        new_window_sb_act.setToolTip(f"Open a new {STORY_BUILDER_NAME} workspace in an independent window")
        new_window_sb_act.setStatusTip(f"Open a new {STORY_BUILDER_NAME} workspace in an independent window")
        new_window_sb_act.triggered.connect(
            lambda _checked=False: getattr(self, "open_new_window", lambda **_kw: None)(story_builder=True)
        )
        self.new_window_story_builder_action = new_window_sb_act
        new_window_menu.addAction(new_window_sb_act)

        new_window_sbs_act = QAction(f"{STORY_BUILDER_NAME} (Side-by-Side)", self)
        new_window_sbs_act.setShortcut(platform_seq("Ctrl+Shift+Alt+S"))
        new_window_sbs_act.setToolTip(
            f"Snap this window to the left half and open {STORY_BUILDER_NAME} on the right half"
        )
        new_window_sbs_act.setStatusTip(
            f"Snap this window to the left half and open {STORY_BUILDER_NAME} on the right half"
        )
        new_window_sbs_act.triggered.connect(
            lambda _checked=False: getattr(self, "open_story_builder_side_by_side", lambda: None)()
        )
        self.new_window_side_by_side_action = new_window_sbs_act
        new_window_menu.addAction(new_window_sbs_act)

        open_menu = file_menu.addMenu("&Open")
        self.open_menu = open_menu
        self.open_remote_episode_menu = open_menu

        open_media_act = QAction("&Media File...", self)
        open_media_act.setShortcut(QKeySequence.Open)
        open_media_act.setToolTip("Open an audio or video file (WAV, MP3, MP4, MOV, MKV, FLAC, AIFF, etc.).")
        open_media_act.setStatusTip("Open an audio or video file (WAV, MP3, MP4, MOV, MKV, FLAC, AIFF, etc.).")
        open_media_act.triggered.connect(self.open_media)
        self.open_media_action = open_media_act
        open_menu.addAction(open_media_act)

        open_media_sb_act = QAction(f"Media in &{STORY_BUILDER_NAME}...", self)
        open_media_sb_act.setToolTip(
            f"Open a raw audio or video file, transcribe it, and jump straight into {STORY_BUILDER_NAME} for rough-cut editing."
        )
        open_media_sb_act.setStatusTip(
            f"Open a raw audio or video file, transcribe it, and jump straight into {STORY_BUILDER_NAME} for rough-cut editing."
        )
        open_media_sb_act.triggered.connect(
            lambda _checked=False: getattr(self, "open_media_in_story_builder", lambda: None)()
        )
        self.open_media_story_builder_action = open_media_sb_act
        open_menu.addAction(open_media_sb_act)

        open_proj_act = QAction("&Project...", self)
        open_proj_act.setShortcut(platform_seq("Ctrl+Shift+O"))
        open_proj_act.triggered.connect(self.open_project_dialog)
        self.open_proj_action = open_proj_act
        open_menu.addAction(open_proj_act)

        open_doc_act = QAction("&Document...", self)
        open_doc_act.setShortcut(platform_seq("Ctrl+Alt+O"))
        open_doc_act.setToolTip("Import an external text document (.txt, .docx, .pdf, .html, .md) directly into the transcript workspace.")
        open_doc_act.setStatusTip("Import an external text document (.txt, .docx, .pdf, .html, .md) directly into the transcript workspace.")
        open_doc_act.triggered.connect(self.open_document)
        self.open_doc_action = open_doc_act
        open_menu.addAction(open_doc_act)

        self.open_remote_youtube_action = None
        self.open_remote_wordpress_action = None
        self.redownload_remote_media_action = QAction("Re-download Archived Source Media...", self)
        self.redownload_remote_media_action.setToolTip("Re-download the cleared YouTube or WordPress source media for the current project.")
        self.redownload_remote_media_action.setEnabled(False)
        self.redownload_remote_media_action.triggered.connect(self.redownload_current_project_remote_media)

        self.recent_menu = file_menu.addMenu("Recent Projects")
        self._refresh_recent_projects_menu()

        close_proj_act = QAction("&Close Project", self)
        close_proj_act.setShortcut(QKeySequence.Close)
        close_proj_act.triggered.connect(lambda _checked=False: self.close_project(prompt=True))
        self.close_proj_action = close_proj_act
        file_menu.addAction(close_proj_act)

        file_menu.addSeparator()

        # 2. Project Persistence
        self.save_action = QAction("&Save Project", self)
        self.save_action.setShortcut(QKeySequence.Save)
        self.save_action.triggered.connect(lambda _checked=False: self.save_project(force=True))
        file_menu.addAction(self.save_action)

        self.save_as_action = QAction("Save Project &As...", self)
        self.save_as_action.setShortcut(QKeySequence.SaveAs)
        self.save_as_action.triggered.connect(self.save_project_as)
        file_menu.addAction(self.save_as_action)

        file_menu.addSeparator()

        # 3. Export & Publishing
        export_act = QAction("&Export && Publish...", self)
        export_act.setShortcut(platform_seq("Ctrl+E"))
        export_act.triggered.connect(
            lambda: (
                self.story_builder_workspace.open_export_dialog()
                if getattr(self, "project_type", "standard") == "assembly"
                and getattr(self, "story_builder_workspace", None) is not None
                else self.open_unified_export_dialog()
            )
        )
        self.export_action = export_act
        file_menu.addAction(export_act)

        send_reaper_act = QAction("Send to &REAPER", self)
        send_reaper_act.setShortcut(platform_seq("Ctrl+Shift+R"))
        send_reaper_act.setToolTip(
            "Export a companion REAPER project (.rpp) and open it in REAPER (press Alt+Shift+R in REAPER when finished to return)"
        )
        send_reaper_act.triggered.connect(lambda: self.open_in_reaper() if hasattr(self, "open_in_reaper") else None)
        self.open_in_reaper_action = send_reaper_act
        self.send_to_reaper_action = send_reaper_act
        file_menu.addAction(send_reaper_act)

        more_export_menu = file_menu.addMenu("More Export && Share")
        self.more_export_menu = more_export_menu
        self.plugins_export_menu = more_export_menu

        self.export_zip_action = QAction("Export &Project Archive (.zip)...", self)
        self.export_zip_action.setShortcut(platform_seq("Ctrl+Shift+E"))
        self.export_zip_action.triggered.connect(lambda _checked=False: self.export_project_archive())
        more_export_menu.addAction(self.export_zip_action)

        copy_yt_act = QAction("Copy &YouTube Chapters to Clipboard", self)
        copy_yt_act.setShortcut(platform_seq("Ctrl+Shift+Y"))
        copy_yt_act.triggered.connect(lambda: self.copy_youtube_chapters_to_clipboard() if hasattr(self, "copy_youtube_chapters_to_clipboard") else None)
        self.copy_yt_chapters_action = copy_yt_act
        more_export_menu.addAction(copy_yt_act)

        file_menu.addSeparator()

        # 4. Application Exit (context-dependent for single vs. multi-window)
        self.close_window_action = QAction("Close &Window", self)
        self.close_window_action.setShortcut(platform_seq("Ctrl+Shift+W"))
        self.close_window_action.setToolTip("Close only this RTVS3 window (prompting to save any unsaved changes).")
        self.close_window_action.triggered.connect(lambda _checked=False: self.close())
        file_menu.addAction(self.close_window_action)

        exit_act = QAction("E&xit", self)
        exit_act.setShortcut(QKeySequence.Quit)
        exit_act.setToolTip("Gracefully close all open RTVS3 windows (prompting to save any unsaved changes).")
        exit_act.triggered.connect(
            lambda _checked=False: getattr(self, "close_all_windows", self.close)()
        )
        self.exit_action = exit_act
        self.close_all_windows_action = exit_act
        file_menu.addAction(exit_act)

        file_menu.aboutToShow.connect(self._sync_file_menu_window_actions)
        file_menu.aboutToHide.connect(self._restore_close_window_shortcut_visibility)

        # ==========================================
        # Edit Menu
        # ==========================================
        edit_menu = menubar.addMenu("&Edit")

        self.undo_action = QAction("&Undo", self)
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.undo_action.triggered.connect(self._trigger_undo)
        self.undo_action.setEnabled(False)
        edit_menu.addAction(self.undo_action)

        self.redo_action = QAction("&Redo", self)
        self.redo_action.setShortcuts([platform_seq("Ctrl+Shift+Z"), QKeySequence.Redo])
        self.redo_action.triggered.connect(self._trigger_redo)
        self.redo_action.setEnabled(False)
        edit_menu.addAction(self.redo_action)

        if hasattr(self, "undo_stack") and self.undo_stack is not None:
            self.undo_stack.canUndoChanged.connect(lambda _c: self._sync_undo_redo_actions())
            self.undo_stack.canRedoChanged.connect(lambda _c: self._sync_undo_redo_actions())

        self.copy_action = QAction("&Copy", self)
        self.copy_action.setShortcut(QKeySequence.Copy)
        self.copy_action.triggered.connect(self._trigger_copy)
        edit_menu.addAction(self.copy_action)

        self.deselect_action = QAction("&Deselect All", self)
        self.deselect_action.setShortcut(QKeySequence("Esc"))
        self.deselect_action.triggered.connect(self._trigger_deselect_all)
        edit_menu.addAction(self.deselect_action)

        edit_menu.addSeparator()

        add_comment_act = QAction("Add / Edit &Comment...", self)
        add_comment_act.setShortcut(platform_seq("Ctrl+M"))
        add_comment_act.triggered.connect(self._trigger_add_comment)
        self.add_comment_action = add_comment_act
        edit_menu.addAction(add_comment_act)

        edit_menu.addSeparator()

        find_act = QAction("&Find...", self)
        find_act.setShortcut(QKeySequence.Find)
        find_act.triggered.connect(self._trigger_find)
        self.find_action = find_act
        edit_menu.addAction(find_act)

        replace_act = QAction("&Replace...", self)
        replace_act.setShortcut(platform_seq("Ctrl+H"))
        replace_act.triggered.connect(self._trigger_replace)
        self.replace_action = replace_act
        edit_menu.addAction(replace_act)

        find_next_act = QAction("Find &Next", self)
        find_next_act.setShortcut(platform_seq("Ctrl+G"))
        find_next_act.triggered.connect(self._trigger_find_next)
        self.find_next_action = find_next_act
        edit_menu.addAction(find_next_act)

        find_prev_act = QAction("Find &Previous", self)
        find_prev_act.setShortcut(platform_seq("Ctrl+Shift+G"))
        find_prev_act.triggered.connect(self._trigger_find_prev)
        self.find_prev_action = find_prev_act
        edit_menu.addAction(find_prev_act)

        edit_menu.addSeparator()

        configure_fades_act = QAction("Configure Audio &Fades...", self)
        configure_fades_act.setShortcut(platform_seq("Ctrl+Shift+F"))
        configure_fades_act.triggered.connect(lambda: getattr(self, "open_story_fades_dialog", lambda: None)())
        self.configure_fades_action = configure_fades_act
        edit_menu.addAction(configure_fades_act)

        edit_menu.addSeparator()

        purge_data_act = QAction("Clear / &Purge Project Data...", self)
        purge_data_act.setToolTip("Selectively wipe transcript, translations, speakers, stories, or media")
        purge_data_act.triggered.connect(lambda: getattr(self, "open_purge_project_data_dialog", lambda: None)())
        self.purge_data_action = purge_data_act
        edit_menu.addAction(purge_data_act)

        # ==========================================
        # View Menu
        # ==========================================
        view_menu = PersistentMenu("&View", self)
        self._view_menu = view_menu
        view_menu.aboutToShow.connect(self._sync_view_menu_for_mode)
        menubar.addMenu(view_menu)

        # Main Panel Visibility Toggles (Alt+1-4 on Win/Linux, Ctrl+Alt+1-4 on Mac)
        panel_mod = "Ctrl+Alt" if sys.platform == "darwin" else "Alt"

        self.toggle_timeline_action = QAction("&Timeline Panel", self, checkable=True)
        self.toggle_timeline_action.setShortcut(QKeySequence(f"{panel_mod}+1"))
        self.toggle_timeline_action.setChecked(True)
        self.toggle_timeline_action.toggled.connect(self._toggle_view_panel_1)
        view_menu.addAction(self.toggle_timeline_action)

        self.toggle_transcript_action = QAction("&Transcript Panel", self, checkable=True)
        self.toggle_transcript_action.setShortcut(QKeySequence(f"{panel_mod}+2"))
        self.toggle_transcript_action.setChecked(True)
        self.toggle_transcript_action.toggled.connect(self._toggle_view_panel_2)
        view_menu.addAction(self.toggle_transcript_action)

        vocab = get_story_vocabulary(self)

        self.toggle_stories_action = QAction(f"&{vocab.panel_title}", self, checkable=True)
        self.toggle_stories_action.setShortcut(QKeySequence(f"{panel_mod}+3"))
        self.toggle_stories_action.setChecked(True)
        self.toggle_stories_action.toggled.connect(self._toggle_view_panel_3)
        view_menu.addAction(self.toggle_stories_action)

        self.toggle_activity_action = QAction("&Activity History Panel", self, checkable=True)
        self.toggle_activity_action.setShortcut(QKeySequence(f"{panel_mod}+4"))
        self.toggle_activity_action.setChecked(True)
        self.toggle_activity_action.toggled.connect(self._toggle_view_panel_4)
        view_menu.addAction(self.toggle_activity_action)

        self.toggle_comments_action = QAction("&Comments Sidebar Panel", self, checkable=True)
        self.toggle_comments_action.setShortcut(platform_seq("Ctrl+Alt+C"))
        self.toggle_comments_action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        self.toggle_comments_action.setChecked(str(getattr(self, "show_comments", False)).lower() in {"1", "true", "yes"})
        self.toggle_comments_action.toggled.connect(
            lambda checked: (
                self.story_builder_workspace.set_comments_panel_visible(bool(checked))
                if self._is_assembly_mode() and hasattr(self.story_builder_workspace, "set_comments_panel_visible")
                else getattr(self, "toggle_show_comments", getattr(self, "toggle_show_notes", lambda c: None))(checked)
            )
        )
        view_menu.addAction(self.toggle_comments_action)
        self.toggle_notes_action = self.toggle_comments_action

        self.toggle_sb_silence_markers_action = QAction("Show Silence &Markers", self, checkable=True)
        self.toggle_sb_silence_markers_action.setChecked(True)
        self.toggle_sb_silence_markers_action.setVisible(False)
        self.toggle_sb_silence_markers_action.setToolTip(
            "Show or hide [0.5s silence] markers in the Story Builder script editor (hide for clean text copy/paste)"
        )
        self.toggle_sb_silence_markers_action.toggled.connect(
            lambda checked: (
                self.story_builder_workspace.set_view_panel_visible("silence_markers", bool(checked), persist=True)
                if self._is_assembly_mode()
                else None
            )
        )
        view_menu.addAction(self.toggle_sb_silence_markers_action)

        self.toggle_sb_deleted_cuts_action = QAction("Show &Deleted Cuts (Strikethrough)", self, checkable=True)
        self.toggle_sb_deleted_cuts_action.setShortcut(platform_seq("Ctrl+Alt+D"))
        self.toggle_sb_deleted_cuts_action.setChecked(False)
        self.toggle_sb_deleted_cuts_action.setVisible(False)
        self.toggle_sb_deleted_cuts_action.setToolTip(
            "Reveal non-destructive deleted cuts as dimmed strikethrough text so you can right-click to Restore or Permanently Remove"
        )
        self.toggle_sb_deleted_cuts_action.toggled.connect(
            lambda checked: (
                self.story_builder_workspace.set_view_panel_visible("deleted_cuts", bool(checked), persist=True)
                if self._is_assembly_mode()
                else None
            )
        )
        view_menu.addAction(self.toggle_sb_deleted_cuts_action)

        self.toggle_sb_long_pauses_action = QAction("Show Long-&Pause Indicators", self, checkable=True)
        self.toggle_sb_long_pauses_action.setShortcut(platform_seq("Ctrl+Shift+P"))
        self.toggle_sb_long_pauses_action.setChecked(True)
        self.toggle_sb_long_pauses_action.setVisible(False)
        self.toggle_sb_long_pauses_action.setToolTip(
            "Show subtle inline badges (e.g. [1.8s]) for long inter-word pauses with one-click trimming"
        )
        self.toggle_sb_long_pauses_action.toggled.connect(
            lambda checked: (
                self.story_builder_workspace.set_view_panel_visible("long_pauses", bool(checked), persist=True)
                if self._is_assembly_mode()
                else None
            )
        )
        view_menu.addAction(self.toggle_sb_long_pauses_action)

        self.shorten_sb_long_pauses_action = QAction("Shorten All Long Pauses...", self)
        self.shorten_sb_long_pauses_action.setShortcut(platform_seq("Ctrl+Alt+P"))
        self.shorten_sb_long_pauses_action.setVisible(False)
        self.shorten_sb_long_pauses_action.setToolTip(
            "Batch-shorten all long inter-word pauses across the Story Builder timeline (Ctrl+Z undoes)"
        )
        self.shorten_sb_long_pauses_action.triggered.connect(
            lambda _chk=False: (
                self.story_builder_workspace.shorten_all_long_pauses()
                if self._is_assembly_mode()
                else None
            )
        )
        view_menu.addAction(self.shorten_sb_long_pauses_action)

        self.toggle_sb_follow_playhead_action = QAction("Follow Play&head (Auto-Scroll)", self, checkable=True)
        self.toggle_sb_follow_playhead_action.setChecked(True)
        self.toggle_sb_follow_playhead_action.setVisible(False)
        self.toggle_sb_follow_playhead_action.setToolTip(
            "Automatically scroll the Story Builder script editor to follow playback"
        )
        self.toggle_sb_follow_playhead_action.toggled.connect(
            lambda checked: (
                self.story_builder_workspace.set_view_panel_visible("follow_playhead", bool(checked), persist=True)
                if self._is_assembly_mode()
                else None
            )
        )
        view_menu.addAction(self.toggle_sb_follow_playhead_action)

        view_menu.addSeparator()

        # 1. Timeline Submenu
        timeline_menu = view_menu.addMenu("&Timeline")
        self._timeline_submenu = timeline_menu

        self.show_waveform_action = QAction("Show &Waveform", self, checkable=True)
        self.show_waveform_action.setShortcut(platform_seq("Ctrl+Alt+W"))
        self.show_waveform_action.setChecked(getattr(self, "timeline_show_waveform", True))
        self.show_waveform_action.toggled.connect(self.toggle_waveform_view)
        timeline_menu.addAction(self.show_waveform_action)

        self.show_thumbnails_action = QAction("Show Video &Thumbnails", self, checkable=True)
        self.show_thumbnails_action.setShortcut(platform_seq("Ctrl+Alt+T"))
        self.show_thumbnails_action.setChecked(getattr(self, "timeline_show_thumbnails", True))
        self.show_thumbnails_action.toggled.connect(self.toggle_thumbnail_view)
        timeline_menu.addAction(self.show_thumbnails_action)

        timeline_menu.addSeparator()

        self.video_preview_action = QAction("&Video Preview Window", self, checkable=True)
        self.video_preview_action.setShortcut(platform_seq("Ctrl+Shift+V"))
        self.video_preview_action.setEnabled(False)
        self.video_preview_action.toggled.connect(self.toggle_video_preview)
        timeline_menu.addAction(self.video_preview_action)

        # 2. Transcript Submenu
        transcript_menu = view_menu.addMenu("T&ranscript")
        self._transcript_submenu = transcript_menu

        self.show_speaker_labels_action = QAction("Show &Speaker Labels", self, checkable=True)
        self.show_speaker_labels_action.setShortcut(platform_seq("Ctrl+Alt+S"))
        self.show_speaker_labels_action.setChecked(getattr(self, "show_speaker_labels", True))
        self.show_speaker_labels_action.toggled.connect(self.toggle_speaker_labels)
        transcript_menu.addAction(self.show_speaker_labels_action)

        self.colorize_speaker_labels_action = QAction("Colorize Speaker &Labels", self, checkable=True)
        self.colorize_speaker_labels_action.setChecked(getattr(self, "colorize_speaker_labels", True))
        self.colorize_speaker_labels_action.setEnabled(getattr(self, "show_speaker_labels", True))
        self.colorize_speaker_labels_action.toggled.connect(getattr(self, "toggle_colorize_speaker_labels", lambda c: None))
        transcript_menu.addAction(self.colorize_speaker_labels_action)

        self.show_timestamps_action = QAction("Show T&imestamps", self, checkable=True)
        self.show_timestamps_action.setShortcut(platform_seq("Ctrl+Alt+I"))
        self.show_timestamps_action.setChecked(getattr(self, "show_timestamps", True))
        self.show_timestamps_action.toggled.connect(self.toggle_timestamps)
        transcript_menu.addAction(self.show_timestamps_action)

        self.show_milliseconds_action = QAction("Show &Milliseconds in Timestamps", self, checkable=True)
        self.show_milliseconds_action.setChecked(getattr(self, "show_milliseconds", False))
        self.show_milliseconds_action.toggled.connect(getattr(self, "toggle_milliseconds", lambda c: None))
        transcript_menu.addAction(self.show_milliseconds_action)

        self.transcript_auto_scroll_action = QAction("&Auto-Scroll During Playback", self, checkable=True)
        self.transcript_auto_scroll_action.setChecked(getattr(self, "transcript_auto_scroll", True))
        self.transcript_auto_scroll_action.toggled.connect(getattr(self, "toggle_transcript_auto_scroll", lambda c: None))
        transcript_menu.addAction(self.transcript_auto_scroll_action)

        transcript_menu.addSeparator()

        self.transcript_show_comments_action = self.toggle_comments_action

        self.toggle_comment_highlights_action = QAction("Show &Comment Highlights", self, checkable=True)
        self.toggle_comment_highlights_action.setShortcut(platform_seq("Ctrl+Alt+H"))
        self.toggle_comment_highlights_action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        self.toggle_comment_highlights_action.setChecked(str(getattr(self, "show_comment_highlights", True)).lower() in {"1", "true", "yes"})
        self.toggle_comment_highlights_action.toggled.connect(lambda checked: getattr(self, "toggle_comment_highlights", lambda c: None)(checked))
        self.addAction(self.toggle_comment_highlights_action)
        self.transcript_show_highlights_action = self.toggle_comment_highlights_action
        transcript_menu.addAction(self.toggle_comment_highlights_action)

        self.transcript_edit_mode_action = QAction("&Edit Transcript Mode", self, checkable=True)
        self.transcript_edit_mode_action.setShortcut(platform_seq("F2"))
        self.transcript_edit_mode_action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        self.transcript_edit_mode_action.setChecked(getattr(self.transcript_view, "is_editing_mode", False) if hasattr(self, "transcript_view") else False)
        self.transcript_edit_mode_action.triggered.connect(lambda checked: getattr(self, "toggle_transcript_editing_mode", lambda: None)(checked))
        self.addAction(self.transcript_edit_mode_action)
        transcript_menu.addAction(self.transcript_edit_mode_action)

        transcript_menu.addSeparator()

        # Language Display Submenu
        self.language_display_menu = transcript_menu.addMenu("&Language Display")
        self.lang_action_group = QActionGroup(self)
        self.lang_action_group.setExclusive(True)

        self.lang_en_action = QAction("English (Original)", self, checkable=True)
        self.lang_en_action.setChecked(True)
        self.lang_en_action.triggered.connect(lambda: getattr(self, "change_translation_display", lambda m: None)("en"))
        self.lang_action_group.addAction(self.lang_en_action)
        self.language_display_menu.addAction(self.lang_en_action)

        self.lang_es_action = QAction("Español (Translation)", self, checkable=True)
        self.lang_es_action.setEnabled(False)
        self.lang_es_action.triggered.connect(lambda: getattr(self, "change_translation_display", lambda m: None)("es"))
        self.lang_action_group.addAction(self.lang_es_action)
        self.language_display_menu.addAction(self.lang_es_action)

        self.lang_split_action = QAction("Bilingual (Split View)", self, checkable=True)
        self.lang_split_action.setEnabled(False)
        self.lang_split_action.triggered.connect(lambda: getattr(self, "change_translation_display", lambda m: None)("split"))
        self.lang_action_group.addAction(self.lang_split_action)
        self.language_display_menu.addAction(self.lang_split_action)

        self.show_word_count_action = QAction("Show &Word Count", self, checkable=True)
        self.show_word_count_action.setChecked(getattr(self, "show_word_count", True))
        self.show_word_count_action.setToolTip("Show live word count and selection duration in the bottom status bar")
        self.show_word_count_action.toggled.connect(
            lambda checked: getattr(self, "toggle_word_count", lambda _c: None)(checked)
        )
        view_menu.addAction(self.show_word_count_action)

        view_menu.addSeparator()

        theme_menu = view_menu.addMenu("&Theme")
        settings_store = getattr(self, "settings_store", None)
        current_theme = settings_store.value("theme_mode", "dark") if settings_store is not None else "dark"
        if current_theme not in ("dark", "light", "high_contrast"):
            current_theme = "dark"
        self.theme_action_group = QActionGroup(self)
        self.theme_action_group.setExclusive(True)

        self.theme_dark_action = QAction("&Dark", self, checkable=True)
        self.theme_dark_action.setChecked(current_theme == "dark")
        self.theme_dark_action.triggered.connect(lambda: self.set_theme("dark"))
        self.theme_action_group.addAction(self.theme_dark_action)
        theme_menu.addAction(self.theme_dark_action)

        self.theme_light_action = QAction("&Light", self, checkable=True)
        self.theme_light_action.setChecked(current_theme == "light")
        self.theme_light_action.triggered.connect(lambda: self.set_theme("light"))
        self.theme_action_group.addAction(self.theme_light_action)
        theme_menu.addAction(self.theme_light_action)

        self.theme_high_contrast_action = QAction("&High Contrast", self, checkable=True)
        self.theme_high_contrast_action.setChecked(current_theme == "high_contrast")
        self.theme_high_contrast_action.triggered.connect(lambda: self.set_theme("high_contrast"))
        self.theme_action_group.addAction(self.theme_high_contrast_action)
        theme_menu.addAction(self.theme_high_contrast_action)

        # ==========================================
        # Tools Menu (AI Pipeline)
        # ==========================================
        tools_menu = menubar.addMenu("&Tools")
        self.tools_menu = tools_menu
        self.plugin_tools_actions = []

        self.transcribe_action = QAction("&Transcribe Audio...", self)
        self.transcribe_action.setShortcut(platform_seq("Ctrl+T"))
        self.transcribe_action.setEnabled(False)
        self.transcribe_action.triggered.connect(self.start_transcription)
        tools_menu.addAction(self.transcribe_action)

        self.diarize_action = QAction("&Detect Speakers...", self)
        self.diarize_action.setShortcut(platform_seq("Ctrl+D"))
        self.diarize_action.setEnabled(False)
        self.diarize_action.triggered.connect(self.start_diarization)
        tools_menu.addAction(self.diarize_action)

        self.auto_detect_action = QAction(f"&{vocab.detect_action}...", self)
        self.auto_detect_action.setShortcut(platform_seq("Ctrl+Shift+A"))
        self.auto_detect_action.setEnabled(False)
        self.auto_detect_action.triggered.connect(lambda _checked=False: self.start_auto_detect_stories())
        tools_menu.addAction(self.auto_detect_action)

        self.translate_action = QAction("&Translate...", self)
        self.translate_action.setShortcut(platform_seq("Ctrl+Shift+L"))
        self.translate_action.setEnabled(False)
        self.translate_action.triggered.connect(lambda: self.start_translation("en", "es"))
        self.tools_translate_action = self.translate_action
        self.translate_action.setVisible(False)
        tools_menu.addAction(self.translate_action)

        # Retained as an instance attribute so set_tools_actions_enabled() calls do not fail
        self.transcribe_diarize_action = QAction("Transcribe && Detect &Speakers...", self)
        self.transcribe_diarize_action.setEnabled(False)
        self.transcribe_diarize_action.triggered.connect(self.start_transcribe_and_diarize)

        self.transcribe_diarize_detect_action = QAction("&Multi-Stage Processing...", self)
        self.transcribe_diarize_detect_action.setShortcut(platform_seq("Ctrl+R"))
        self.transcribe_diarize_detect_action.setEnabled(False)
        self.transcribe_diarize_detect_action.triggered.connect(self.start_full_auto_pipeline)
        tools_menu.addAction(self.transcribe_diarize_detect_action)

        batch_act = QAction("&Batch Processing...", self)
        batch_act.setShortcut(platform_seq("Ctrl+Shift+B"))
        batch_act.triggered.connect(self.open_batch_processing_dialog)
        self.batch_file_action = batch_act
        self.batch_process_action = batch_act
        self.batch_processing_action = batch_act
        tools_menu.addAction(batch_act)

        tools_menu.addSeparator()

        # ==========================================
        # Workspace Handoff (Story Builder <-> Standard View)
        # ==========================================
        tools_menu.addAction(self.edit_full_transcript_sb_action)

        open_std_act = QAction("Export to &Standard Project...", self)
        open_std_act.setToolTip(
            "Render stitched master audio and create a Standard .rtvs project with remapped transcript & speakers"
        )
        open_std_act.setStatusTip(
            "Render the Story Builder timeline to a new Standard .rtvs project (no re-transcription needed)"
        )
        open_std_act.triggered.connect(
            lambda _checked=False: (
                self.story_builder_workspace.open_as_standard_project_dialog()
                if self._is_assembly_mode()
                and hasattr(self.story_builder_workspace, "open_as_standard_project_dialog")
                else None
            )
        )
        open_std_act.setVisible(False)
        open_std_act.setEnabled(False)
        self.open_as_standard_project_action = open_std_act
        tools_menu.addAction(open_std_act)

        tools_menu.addSeparator()

        # ==========================================
        # Speakers, Audio & Metadata Tools
        # ==========================================
        self.voice_tools_menu = tools_menu.addMenu("&Voice Profile Tools")

        self.teach_voice_action = QAction("&Teach / Match Voice Across Project...", self)
        self.teach_voice_action.setToolTip("Use active speaker turn as a reference voice profile to find and reassign matching turns across the timeline")
        self.teach_voice_action.setEnabled(False)
        self.teach_voice_action.triggered.connect(lambda: getattr(self, "teach_voice_profile_dialog", lambda *a, **k: None)(-1))
        self.voice_tools_menu.addAction(self.teach_voice_action)

        self.ref_profile_new_spk_action = QAction("&Set as Reference Profile for New Speaker...", self)
        self.ref_profile_new_spk_action.setToolTip("Prompt for a new speaker name and immediately match similar turns using active acoustic profile")
        self.ref_profile_new_spk_action.setEnabled(False)
        self.ref_profile_new_spk_action.triggered.connect(lambda: getattr(self, "teach_voice_profile_dialog", lambda *a, **k: None)(-1, prompt_new_speaker=True))
        self.voice_tools_menu.addAction(self.ref_profile_new_spk_action)

        self.refine_dialog_action = QAction("&Refine Rapid Dialog Turns (A/B Classifier)...", self)
        self.refine_dialog_action.setToolTip("Competitively classify turns in a conversational range between two confirmed speakers")
        self.refine_dialog_action.setEnabled(False)
        self.refine_dialog_action.triggered.connect(lambda: getattr(self, "prompt_refine_speaker_run", lambda *a, **k: None)())
        self.voice_tools_menu.addAction(self.refine_dialog_action)

        self.voice_tools_menu.addSeparator()

        self.manage_speakers_action = QAction("&Manage Speakers && Detection Clusters...", self)
        self.manage_speakers_action.setToolTip("Inspect speaker durations, rename or assign aliases, and merge duplicate acoustic clusters")
        self.manage_speakers_action.setEnabled(False)
        self.manage_speakers_action.triggered.connect(lambda: getattr(self, "open_speaker_manager_dialog", lambda: None)())
        self.voice_tools_menu.addAction(self.manage_speakers_action)

        self.manage_voice_profiles_action = QAction("&Manage Voice Profiles...", self)
        self.manage_voice_profiles_action.setToolTip("Inspect, edit, import, or delete persistent station voice profiles across recordings")
        self.manage_voice_profiles_action.setEnabled(True)
        self.manage_voice_profiles_action.triggered.connect(lambda: getattr(self, "open_manage_voice_profiles_dialog", lambda: None)())
        self.voice_tools_menu.addAction(self.manage_voice_profiles_action)

        self.normalize_loudness_action = QAction("&Normalize Audio Loudness...", self)
        self.normalize_loudness_action.setShortcut(platform_seq("Ctrl+Alt+N"))
        self.normalize_loudness_action.setToolTip("Inspect and normalize audio loudness metrics (LUFS, LRA, True Peak) with live gain preview.")
        self.normalize_loudness_action.setStatusTip("Inspect and normalize audio loudness metrics (LUFS, LRA, True Peak) with live gain preview.")
        self.normalize_loudness_action.setEnabled(False)
        self.normalize_loudness_action.triggered.connect(self.open_loudness_normalization_dialog)
        tools_menu.addAction(self.normalize_loudness_action)

        self.replace_audio_action = QAction("Replace &Audio File (Keep Transcript && Stories)...", self)
        self.replace_audio_action.setShortcut(platform_seq("Alt+Shift+A"))
        self.replace_audio_action.setToolTip("Swap the project audio with a processed render while preserving transcript, speakers, comments, and stories.")
        self.replace_audio_action.setStatusTip("Swap the project audio with a processed render while preserving transcript, speakers, comments, and stories.")
        self.replace_audio_action.setEnabled(False)
        self.replace_audio_action.triggered.connect(
            lambda _checked=False: getattr(self, "replace_project_audio_file", lambda: None)()
        )
        tools_menu.addAction(self.replace_audio_action)

        self.revert_original_audio_action = QAction("Revert to &Original Audio", self)
        self.revert_original_audio_action.setShortcut(platform_seq("Alt+Shift+O"))
        self.revert_original_audio_action.setToolTip("Restore the original pre-replacement media file while preserving transcript and stories.")
        self.revert_original_audio_action.setStatusTip("Restore the original pre-replacement media file while preserving transcript and stories.")
        self.revert_original_audio_action.setEnabled(False)
        self.revert_original_audio_action.triggered.connect(
            lambda _checked=False: getattr(self, "revert_to_original_audio_file", lambda: None)()
        )
        tools_menu.addAction(self.revert_original_audio_action)

        self.reaper_sync_tools_menu = tools_menu.addMenu("REAPER &Sync")

        self.tools_finish_in_reaper_action = QAction("Send to &REAPER", self)
        self.tools_finish_in_reaper_action.setStatusTip(
            "Send the active project to REAPER (uses your prompt preference in Settings > Preferences; press Alt+Shift+R in REAPER to return)."
        )
        self.tools_finish_in_reaper_action.triggered.connect(
            lambda _checked=False: self.open_in_reaper() if hasattr(self, "open_in_reaper") else None
        )
        self.reaper_sync_tools_menu.addAction(self.tools_finish_in_reaper_action)

        self.tools_reaper_live_sync_action = QAction("Toggle REAPER &Live Sync", self)
        self.tools_reaper_live_sync_action.setCheckable(True)
        self.tools_reaper_live_sync_action.setEnabled(False)
        self.tools_reaper_live_sync_action.triggered.connect(
            lambda checked=False: self._invoke_sb_reaper_sync_action("toggle_reaper_live_sync", bool(checked))
        )
        self.reaper_sync_tools_menu.addAction(self.tools_reaper_live_sync_action)

        self.reaper_advanced_sync_tools_menu = self.reaper_sync_tools_menu.addMenu("&Advanced REAPER Sync")

        self.tools_reaper_push_action = QAction("&Push Dialogue Update to REAPER", self)
        self.tools_reaper_push_action.setEnabled(False)
        self.tools_reaper_push_action.triggered.connect(
            lambda _checked=False: self._invoke_sb_reaper_sync_action("push_dialogue_to_reaper")
        )
        self.reaper_advanced_sync_tools_menu.addAction(self.tools_reaper_push_action)

        self.tools_reaper_pull_action = QAction("Return Clip Edits Only from REAPER (No Audio Render)", self)
        self.tools_reaper_pull_action.setEnabled(False)
        self.tools_reaper_pull_action.setStatusTip(
            "Optional mid-edit editorial sync (Alt+Shift+B). Alt+Shift+R already returns both processed audio and edited dialogue timings in one step."
        )
        self.tools_reaper_pull_action.triggered.connect(
            lambda _checked=False: self._invoke_sb_reaper_sync_action("pull_editorial_from_reaper")
        )
        self.reaper_advanced_sync_tools_menu.addAction(self.tools_reaper_pull_action)

        self.reaper_sync_tools_menu.addSeparator()

        self.tools_reaper_install_scripts_action = QAction("&Install REAPER Lua Scripts...", self)
        self.tools_reaper_install_scripts_action.triggered.connect(
            lambda _checked=False: self._install_reaper_scripts_from_tools_menu()
        )
        self.reaper_sync_tools_menu.addAction(self.tools_reaper_install_scripts_action)

        self.id3_editor_action = QAction("ID3 &Tag Editor...", self)
        self.id3_editor_action.setShortcut(platform_seq("Ctrl+Shift+I"))
        self.id3_editor_action.triggered.connect(lambda: self.open_id3_tag_editor())
        tools_menu.addAction(self.id3_editor_action)

        self.word_count_action = QAction("&Word Count && Timing...", self)
        self.word_count_action.setShortcut(platform_seq("Ctrl+Shift+M"))
        self.word_count_action.setToolTip("Inspect word count, selection duration, script breakdown, and per-speaker totals")
        self.word_count_action.setStatusTip("Inspect word count, selection duration, script breakdown, and per-speaker totals")
        self.word_count_action.triggered.connect(
            lambda _chk=False: getattr(self, "open_word_count_dialog", lambda: None)()
        )
        tools_menu.addAction(self.word_count_action)

        tools_menu.addSeparator()

        # ==========================================
        # Maintenance & Extensions
        # ==========================================
        maintenance_menu = tools_menu.addMenu("Media && Cache Maintenance")
        self.media_maintenance_menu = maintenance_menu

        self.regen_waveform_action = QAction("&Regenerate Waveform", self)
        self.regen_waveform_action.setShortcut(platform_seq("Ctrl+Alt+Shift+W"))
        self.regen_waveform_action.setEnabled(False)
        self.regen_waveform_action.triggered.connect(self.regenerate_waveform)
        maintenance_menu.addAction(self.regen_waveform_action)

        self.regen_thumbnails_action = QAction("Regenerate Video &Thumbnails", self)
        self.regen_thumbnails_action.setShortcut(platform_seq("Ctrl+Shift+T"))
        self.regen_thumbnails_action.setEnabled(False)
        self.regen_thumbnails_action.triggered.connect(lambda _checked=False: self.regenerate_video_thumbnails())
        maintenance_menu.addAction(self.regen_thumbnails_action)

        maintenance_menu.addSeparator()

        self.clear_cache_action = QAction("&Clear Temporary Cache...", self)
        self.clear_cache_action.triggered.connect(self.open_clear_cache_dialog)
        maintenance_menu.addAction(self.clear_cache_action)

        self.manage_cached_media_action = QAction("Manage Cached Remote &Media...", self)
        self.manage_cached_media_action.setToolTip("Inspect, cap, and clear cached YouTube and WordPress remote downloads.")
        self.manage_cached_media_action.setStatusTip("Inspect, cap, and clear cached YouTube and WordPress remote downloads.")
        self.manage_cached_media_action.triggered.connect(self.open_manage_cached_media_dialog)
        maintenance_menu.addAction(self.manage_cached_media_action)

        self.reclaim_wav_space_action = QAction("Clean Up && Archive Project &Media...", self)
        self.reclaim_wav_space_action.setToolTip(
            "Clean up unreferenced WAVs and REAPER sidecars, convert master WAVs to lossless FLAC (~50% smaller), or archive a finished episode."
        )
        self.reclaim_wav_space_action.setStatusTip(
            "Clean up unreferenced WAVs and REAPER sidecars, convert master WAVs to lossless FLAC (~50% smaller), or archive a finished episode."
        )
        self.reclaim_wav_space_action.triggered.connect(
            lambda _checked=False: getattr(self, "open_reclaim_wav_space_dialog", lambda: None)()
        )
        maintenance_menu.addAction(self.reclaim_wav_space_action)

        self.manage_plugins_action = QAction("&Manage Plugins && Add-ons...", self)
        self.manage_plugins_action.setShortcut(platform_seq("Ctrl+Shift+X"))
        self.manage_plugins_action.triggered.connect(self.open_plugins_manager)
        tools_menu.addAction(self.manage_plugins_action)

        # ==========================================
        # Settings Menu
        # ==========================================
        settings_menu = menubar.addMenu("&Settings")

        pref_act = QAction("&Preferences...", self)
        # Ctrl+P on Windows/Linux, Cmd+P on macOS (platform_seq automatically adapts Meta/Ctrl)
        pref_act.setShortcut(platform_seq("Ctrl+P"))
        pref_act.triggered.connect(lambda _checked=False: self.open_preferences_dialog())
        self.pref_action = pref_act
        settings_menu.addAction(pref_act)

        shortcuts_pref_act = QAction("Customize &Keyboard Shortcuts...", self)
        shortcuts_pref_act.setShortcut(platform_seq("F8"))
        shortcuts_pref_act.triggered.connect(lambda: self.open_preferences_dialog(initial_category="Keyboard Shortcuts"))
        self.shortcuts_pref_action = shortcuts_pref_act
        settings_menu.addAction(shortcuts_pref_act)

        self.manage_models_action = QAction("&Manage AI Models...", self)
        self.manage_models_action.setShortcut(platform_seq("Ctrl+Alt+M"))
        self.manage_models_action.triggered.connect(self.open_model_cleanup_dialog)
        self.translation_model_action = self.manage_models_action
        settings_menu.addAction(self.manage_models_action)

        gpu_act = QAction("&GPU Acceleration Settings...", self)
        gpu_act.setShortcut(platform_seq("Ctrl+Alt+G"))
        gpu_act.triggered.connect(self.open_gpu_acceleration_settings)
        self.gpu_action = gpu_act
        settings_menu.addAction(gpu_act)

        glossary_act = QAction("&Glossary && Custom Vocabulary...", self)
        glossary_act.setShortcut(platform_seq("Ctrl+Alt+V"))
        glossary_act.triggered.connect(self.open_glossary_dialog)
        self.glossary_action = glossary_act
        settings_menu.addAction(glossary_act)

        backup_settings_act = QAction("&Backup && Restore Settings...", self)
        backup_settings_act.triggered.connect(getattr(self, "open_backup_restore_dialog", lambda: None))
        self.backup_settings_action = backup_settings_act
        self.backup_restore_action = backup_settings_act
        settings_menu.addAction(backup_settings_act)

        restore_defaults_act = QAction("&Restore System Defaults...", self)
        restore_defaults_act.triggered.connect(getattr(self, "open_restore_system_defaults_dialog", lambda: None))
        self.restore_defaults_action = restore_defaults_act
        settings_menu.addAction(restore_defaults_act)

        # Language submenu in Settings menu
        self.language_menu = settings_menu.addMenu("&Language / Idioma")
        self.ui_lang_action_group = QActionGroup(self)
        self.ui_lang_action_group.setExclusive(True)

        self.ui_lang_en_action = QAction("English", self, checkable=True)
        self.ui_lang_en_action.setChecked(getattr(self, "language", "en") != "es")
        self.ui_lang_en_action.triggered.connect(lambda: self.set_language("en"))
        self.ui_lang_action_group.addAction(self.ui_lang_en_action)
        self.language_menu.addAction(self.ui_lang_en_action)

        self.ui_lang_es_action = QAction("Español (Spanish)", self, checkable=True)
        self.ui_lang_es_action.setChecked(getattr(self, "language", "en") == "es")
        self.ui_lang_es_action.triggered.connect(lambda: self.set_language("es"))
        self.ui_lang_action_group.addAction(self.ui_lang_es_action)
        self.language_menu.addAction(self.ui_lang_es_action)

        # ==========================================
        # Help Menu
        # ==========================================
        help_menu = menubar.addMenu("&Help")

        shortcuts_act = QAction("&Keyboard Shortcuts", self)
        # HelpContents maps to F1 on Windows/Linux, and Cmd+? on macOS (avoiding brightness key conflict)
        shortcuts_act.setShortcut(QKeySequence.HelpContents)
        shortcuts_act.triggered.connect(self.show_shortcuts_dialog)
        self.shortcuts_help_action = shortcuts_act
        help_menu.addAction(shortcuts_act)

        guide_act = QAction("&User Guides && Documentation...", self)
        guide_act.setShortcut(platform_seq("Shift+F2"))
        guide_act.triggered.connect(lambda _checked=False: self.open_user_documentation())
        self.user_guide_action = guide_act
        help_menu.addAction(guide_act)

        help_menu.addSeparator()

        self.diagnostics_menu = help_menu.addMenu("&Diagnostics && Logs")

        log_act = QAction("Open &Diagnostic Log Folder", self)
        log_act.setShortcut(platform_seq("Ctrl+Shift+K"))
        log_act.triggered.connect(self.open_diagnostic_log_folder)
        self.log_action = log_act
        self.diagnostics_menu.addAction(log_act)

        test_bench_act = QAction("&Run Diagnostic Test Bench...", self)
        test_bench_act.setShortcut(platform_seq("Ctrl+Shift+D"))
        test_bench_act.triggered.connect(self.show_diagnostic_test_bench)
        self.test_bench_action = test_bench_act
        self.diagnostics_menu.addAction(test_bench_act)

        benchmark_act = QAction("Run &Feature && Performance Benchmark...", self)
        benchmark_act.setShortcut(platform_seq("Ctrl+Alt+B"))
        benchmark_act.triggered.connect(self.show_performance_benchmark)
        self.benchmark_action = benchmark_act
        self.diagnostics_menu.addAction(benchmark_act)

        help_menu.addSeparator()

        update_act = QAction("Check for &Updates...", self)
        update_act.setShortcut(platform_seq("Ctrl+Alt+U"))
        update_act.triggered.connect(lambda _checked=False: self.check_for_updates(interactive=True))
        self.update_action = update_act
        help_menu.addAction(update_act)

        licenses_act = QAction("&Third-Party Licenses", self)
        licenses_act.setShortcut(platform_seq("Ctrl+Shift+F1"))
        licenses_act.triggered.connect(self.show_licenses_dialog)
        self.licenses_action = licenses_act
        help_menu.addAction(licenses_act)

        about_act = QAction("&About Radio && TV Segmenter", self)
        about_act.setShortcut(platform_seq("Shift+F1"))
        about_act.triggered.connect(self.show_about_dialog)
        self.about_action = about_act
        help_menu.addAction(about_act)

        # Apply any saved user custom keyboard shortcut mappings
        self.apply_user_shortcuts()
        self._sync_reaper_integration_visibility()

    def apply_user_shortcuts(self):
        """Rebind all menu actions and application shortcuts according to user preferences."""
        if not hasattr(self, "shortcuts_manager") or not self.shortcuts_manager:
            from shortcuts_manager import ShortcutsManager
            self.shortcuts_manager = ShortcutsManager(getattr(self, "settings_store", None))
        self.shortcuts_manager.apply_to_window(self)

    def _refresh_recent_projects_menu(self):
        """Update recent projects submenu items based on user settings store."""
        if not hasattr(self, "recent_menu") or self.recent_menu is None:
            return
        self.recent_menu.clear()
        recent_paths = self.settings_store.value("recent_projects", [])
        if isinstance(recent_paths, str):
            try:
                recent_paths = json.loads(recent_paths)
            except Exception:
                recent_paths = []

        if not isinstance(recent_paths, list) or not recent_paths:
            empty_act = QAction("No Recent Projects", self)
            empty_act.setEnabled(False)
            self.recent_menu.addAction(empty_act)
            return

        for p_str in recent_paths:
            path = Path(p_str)
            label = path.name if path.name else str(path)
            act = QAction(label, self)
            act.setData(str(path))
            act.triggered.connect(
                lambda checked=False, target=str(path): self.load_project_file(
                    target, prompt=True, preserve_media=False
                )
            )
            self.recent_menu.addAction(act)

    def _check_external_dependencies(self):
        """Check bundled media tools and record actionable diagnostics."""
        missing = []
        if ffmpeg_path() is None:
            missing.append("ffmpeg")
        if ffprobe_path() is None:
            missing.append("ffprobe")
        if missing:
            self.log_activity(
                "[DEPENDENCIES] Missing bundled media tool(s): " + ", ".join(missing) +
                ". Install media runtime components or place them in the application's runtime/bin folder.",
                mark_dirty=False,
            )
        else:
            self.log_activity("[DEPENDENCIES] FFmpeg and ffprobe detected.", mark_dirty=False)

    def _remember_directory(self, path):
        """Persist directory of chosen file to improve user file dialog experience."""
        if not path:
            return
        try:
            p = Path(path)
            folder = p if p.is_dir() else p.parent
            if folder.exists():
                self.settings_store.setValue("last_directory", str(folder))
        except Exception:
            pass


    def update_processing_menu_status(self):
        """Update label annotations on Tools actions reflecting pipeline stage completion."""
        status = getattr(self, "processing_status", {})
        has_transcription = bool(status.get("transcription"))
        has_diarization = bool(status.get("diarization"))
        has_stories = bool(status.get("stories"))

        if hasattr(self, "transcribe_action"):
            self.transcribe_action.setText("Transcribe Audio (Complete)" if has_transcription else "Transcribe Audio...")
        if hasattr(self, "diarize_action"):
            self.diarize_action.setText("Detect Speakers (Complete)" if has_diarization else "Detect Speakers...")
        if hasattr(self, "auto_detect_action"):
            vocab = get_story_vocabulary(self)
            if vocab.is_es:
                self.auto_detect_action.setText(f"&{vocab.detect_action} (Completado)" if has_stories else f"&{vocab.detect_action}...")
            else:
                self.auto_detect_action.setText(f"{vocab.detect_action} (Complete)" if has_stories else f"&{vocab.detect_action}...")


    def refresh_plugin_menus(self):
        """Dynamically populate plugin export actions, tools menu actions, and core UI controls."""
        if not hasattr(self, "plugin_manager"):
            return

        # 0. Refresh File -> Open remote source actions (YouTube, WordPress, etc.)
        open_target = getattr(self, "open_menu", None) or getattr(self, "open_remote_episode_menu", None)
        if open_target is not None:
            for old_act in list(getattr(self, "plugin_file_open_actions", []) or []):
                open_target.removeAction(old_act)
            if getattr(self, "_open_remote_sep", None) is not None:
                open_target.removeAction(self._open_remote_sep)
                self._open_remote_sep = None
            if getattr(self, "_open_redownload_sep", None) is not None:
                open_target.removeAction(self._open_redownload_sep)
                self._open_redownload_sep = None
            if hasattr(self, "redownload_remote_media_action") and self.redownload_remote_media_action is not None:
                open_target.removeAction(self.redownload_remote_media_action)

            self.plugin_file_open_actions = []
            self.open_remote_youtube_action = None
            self.open_remote_wordpress_action = None
            collected = []
            for p in self.plugin_manager.plugins.values():
                is_p_enabled = getattr(p, "is_enabled", True)
                if callable(is_p_enabled):
                    is_p_enabled = is_p_enabled()
                if is_p_enabled and self.plugin_manager.is_plugin_enabled(p.id):
                    get_remote = getattr(p, "get_remote_open_actions", None)
                    entries = get_remote() if callable(get_remote) else []
                    if not entries:
                        get_open = getattr(p, "get_file_open_actions", None)
                        entries = get_open() if callable(get_open) else []
                    for label, callback in entries:
                        collected.append((p.id, label, callback))

            if collected:
                self._open_remote_sep = open_target.addSeparator()
                for pid, label, callback in collected:
                    act = QAction(label, self)
                    act.triggered.connect(callback)
                    open_target.addAction(act)
                    self.plugin_file_open_actions.append(act)
                    if pid == "youtube" and self.open_remote_youtube_action is None:
                        self.open_remote_youtube_action = act
                    elif pid == "wordpress" and self.open_remote_wordpress_action is None:
                        self.open_remote_wordpress_action = act

                if hasattr(self, "redownload_remote_media_action") and self.redownload_remote_media_action is not None:
                    self._open_redownload_sep = open_target.addSeparator()
                    open_target.addAction(self.redownload_remote_media_action)

            has_remote_src = bool(
                isinstance(getattr(self, "project_metadata", None), dict)
                and self.project_metadata.get("remote_media_source")
            )
            if hasattr(self, "redownload_remote_media_action") and self.redownload_remote_media_action is not None:
                self.redownload_remote_media_action.setEnabled(has_remote_src)
            if hasattr(self, "apply_user_shortcuts"):
                try:
                    self.apply_user_shortcuts()
                except Exception:
                    pass

        # 1. Refresh File -> More Export & Share dynamic plugin actions
        export_target = getattr(self, "more_export_menu", None) or getattr(self, "plugins_export_menu", None)
        if export_target is not None:
            for old_act in list(getattr(self, "plugin_export_actions", []) or []):
                export_target.removeAction(old_act)
            if getattr(self, "_more_export_plugin_sep", None) is not None:
                export_target.removeAction(self._more_export_plugin_sep)
                self._more_export_plugin_sep = None
            self.plugin_export_actions = []

            plugin_exp_entries = []
            for p in self.plugin_manager.plugins.values():
                is_p_enabled = getattr(p, "is_enabled", True)
                if callable(is_p_enabled):
                    is_p_enabled = is_p_enabled()
                if is_p_enabled and self.plugin_manager.is_plugin_enabled(p.id):
                    for label, callback in p.get_export_actions():
                        plugin_exp_entries.append((label, callback))
            if plugin_exp_entries:
                self._more_export_plugin_sep = export_target.addSeparator()
                for label, callback in plugin_exp_entries:
                    act = export_target.addAction(label)
                    act.triggered.connect(callback)
                    self.plugin_export_actions.append(act)

        # 2. Refresh Tools menu dynamic actions
        if hasattr(self, "plugin_tools_actions") and hasattr(self, "tools_menu"):
            for act in self.plugin_tools_actions:
                self.tools_menu.removeAction(act)
            self.plugin_tools_actions.clear()

            for p in self.plugin_manager.plugins.values():
                is_p_enabled = getattr(p, "is_enabled", True)
                if callable(is_p_enabled):
                    is_p_enabled = is_p_enabled()
                if is_p_enabled and self.plugin_manager.is_plugin_enabled(p.id):
                    for label, callback in p.get_tools_actions():
                        act = QAction(label, self)
                        act.triggered.connect(callback)
                        self.tools_menu.addAction(act)
                        self.plugin_tools_actions.append(act)

        # 3. Synchronize core UI elements according to plugin enabled state
        is_translation_enabled = self.plugin_manager.is_plugin_enabled("translation")
        has_translations = getattr(self, "has_spanish_translation", lambda: False)() or bool(getattr(self, "translations", {})) or getattr(self, "translation_display_mode", "en") != "en"
        if hasattr(self, "translate_button"):
            self.translate_button.setVisible(is_translation_enabled)
        if hasattr(self, "transcript_language_selector"):
            self.transcript_language_selector.setVisible(is_translation_enabled or has_translations)
        if hasattr(self, "translate_action"):
            self.translate_action.setVisible(is_translation_enabled)
        if hasattr(self, "tools_translate_action"):
            self.tools_translate_action.setVisible(is_translation_enabled)

        # 4. Populate plugin-provided story extensions (e.g. WordPress Post Settings widget)
        if hasattr(self, "setup_plugin_story_extensions"):
            self.setup_plugin_story_extensions()

    def trigger_smart_copy(self):
        """Smart copy routing: active text cursor selection -> focused widget -> highlighted story transcript."""
        focus_w = QApplication.focusWidget()
        if focus_w:
            if hasattr(focus_w, 'textCursor') and callable(focus_w.textCursor):
                c = focus_w.textCursor()
                if c and c.hasSelection():
                    focus_w.copy()
                    return
            if hasattr(focus_w, 'hasSelectedText') and callable(focus_w.hasSelectedText):
                if focus_w.hasSelectedText():
                    focus_w.copy()
                    return

        if hasattr(self, 'transcript_view') and self.transcript_view:
            if self.transcript_view.textCursor().hasSelection():
                self.transcript_view.copy()
                return
            elif hasattr(self.transcript_view, 'copy_highlighted_selection'):
                if self.transcript_view.copy_highlighted_selection():
                    return

    def trigger_deselect_all(self):
        """Clear all active selections across stories, timeline range, and transcript."""
        if hasattr(self, "apply_story_selection_indices"):
            self.apply_story_selection_indices([])
        if hasattr(self, "timeline") and self.timeline:
            if hasattr(self.timeline, "clear_selection_range"):
                self.timeline.clear_selection_range()
            elif hasattr(getattr(self.timeline, "canvas", None), "clear_selection_range"):
                self.timeline.canvas.clear_selection_range()
            else:
                self.timeline.selection_start = None
                self.timeline.selection_end = None
                if hasattr(self.timeline, "selectionRangeChanged"):
                    self.timeline.selectionRangeChanged.emit(None, None)
                self.timeline.update()
        if hasattr(self, "transcript_view") and self.transcript_view:
            self.transcript_view.clear_all_selections()

    def _invoke_sb_reaper_sync_action(self, method_name: str, *args) -> None:
        """Delegate a Tools > REAPER Sync action to the active Story Builder workspace."""
        ws = getattr(self, "story_builder_workspace", None)
        if ws is None or not hasattr(ws, method_name):
            return
        getattr(ws, method_name)(*args)

    def _install_reaper_scripts_from_tools_menu(self) -> None:
        """Install or refresh the bundled REAPER Companion Lua scripts from Tools > REAPER Sync."""
        from reaper_bridge import install_reaper_scripts_to_resource_path

        install_reaper_scripts_to_resource_path(parent_widget=self)

    def _sync_reaper_integration_visibility(self) -> None:
        """Show or hide REAPER-specific menu items based on the 'show_reaper_integration' preference."""
        show_reaper = True
        store = getattr(self, "settings_store", None)
        if store is not None:
            try:
                raw = store.value("show_reaper_integration", "true")
                show_reaper = str(raw).strip().lower() in ("1", "true", "yes")
            except Exception:
                show_reaper = True
        if hasattr(self, "open_in_reaper_action") and self.open_in_reaper_action is not None:
            self.open_in_reaper_action.setVisible(bool(show_reaper))
        if hasattr(self, "reaper_sync_tools_menu") and self.reaper_sync_tools_menu is not None:
            try:
                self.reaper_sync_tools_menu.menuAction().setVisible(bool(show_reaper))
            except Exception:
                pass
        ws = getattr(self, "story_builder_workspace", None)
        if ws is not None and hasattr(ws, "_apply_reaper_integration_visibility"):
            ws._apply_reaper_integration_visibility()

