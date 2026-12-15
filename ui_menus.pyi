# ui_menus.pyi — Typing and Interface Stub for ui_menus
from __future__ import annotations
from __future__ import annotations
import json
import logging
import sys
from pathlib import Path
from typing import Optional
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont, QIcon, QKeySequence
from PySide6.QtWidgets import QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QScrollArea, QSlider, QSplitter, QStatusBar, QTableWidget, QTableWidgetItem, QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget
from prs_shared import APP_DISPLAY_NAME, PROJECT_VERSION, ffmpeg_path, ffprobe_path, format_time, platform_seq, safe_filename
from core_utils import get_story_vocabulary

class PersistentMenu(QMenu):

    def addMenu(self, *args, **kwargs):
        ...

    def mouseReleaseEvent(self, event):
        ...

class UiMenusMixin:

    def _is_assembly_mode(self) -> bool:
        ...

    def _sync_undo_redo_actions(self) -> None:
        ...

    def _sync_file_menu_window_actions(self) -> None:
        ...

    def _restore_close_window_shortcut_visibility(self) -> None:
        ...

    def _toggle_view_panel_1(self, checked: bool) -> None:
        ...

    def _toggle_view_panel_2(self, checked: bool) -> None:
        ...

    def _toggle_view_panel_3(self, checked: bool) -> None:
        ...

    def _toggle_view_panel_4(self, checked: bool) -> None:
        ...

    def _sync_view_menu_for_mode(self) -> None:
        ...

    def _delegate_to_focused_widget(self, method_name: str, *, allow_main_editors: bool=...) -> bool:
        ...

    def _trigger_undo(self) -> None:
        ...

    def _trigger_redo(self) -> None:
        ...

    def _trigger_copy(self) -> None:
        ...

    def _trigger_add_comment(self) -> None:
        ...

    def _trigger_deselect_all(self) -> None:
        ...

    def _trigger_find(self) -> None:
        ...

    def _trigger_replace(self) -> None:
        ...

    def _trigger_find_next(self) -> None:
        ...

    def _trigger_find_prev(self) -> None:
        ...

    def build_menus(self):
        ...

    def apply_user_shortcuts(self):
        ...

    def _refresh_recent_projects_menu(self):
        ...

    def _check_external_dependencies(self):
        ...

    def _remember_directory(self, path):
        ...

    def update_processing_menu_status(self):
        ...

    def refresh_plugin_menus(self):
        ...

    def trigger_smart_copy(self):
        ...

    def trigger_deselect_all(self):
        ...

    def _invoke_sb_reaper_sync_action(self, method_name: str, *args) -> None:
        ...

    def _install_reaper_scripts_from_tools_menu(self) -> None:
        ...

    def _sync_reaper_integration_visibility(self) -> None:
        ...
