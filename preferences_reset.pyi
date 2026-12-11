# preferences_reset.pyi — Typing and Interface Stub for preferences_reset
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
import logging
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QCheckBox, QMessageBox
from prs_shared import INTERNAL_APP_ID, DEFAULT_GITHUB_REPO
from core_utils import make_dialog_maximizable

class RestoreSelectedSettingsDialog(QDialog):
    CATEGORIES = ...

    def __init__(self, parent=..., on_restore_selected=...):
        ...

    def _select_all(self):
        ...

    def _deselect_all(self):
        ...

    def _handle_reset(self):
        ...

class PreferencesResetMixin:

    def apply_settings_reset(self, selected_ids, live_widgets=...):
        ...

    def open_restore_system_defaults_dialog(self):
        ...
