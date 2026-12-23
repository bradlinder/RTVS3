# batch_dialog.pyi — Typing and Interface Stub for batch_dialog
from __future__ import annotations
from __future__ import annotations
import os
import sys
from urllib.parse import unquote
from pathlib import Path
from typing import Optional, List, Dict, Any
from PySide6.QtCore import Qt, Signal, QSettings, QUrl, QEvent
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QAbstractItemView, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QRadioButton, QScrollArea, QSplitter, QVBoxLayout, QWidget
from core_utils import make_dialog_maximizable, extract_dropped_file_paths
from theme_tokens import ThemeTokens
BATCH_SUPPORTED_MEDIA_EXTENSIONS: frozenset[str] = ...

def is_supported_batch_media(path: str | Path) -> bool:
    ...

def collect_batch_media_paths(paths: List[str] | tuple[str, ...], existing_paths: Optional[set[str] | List[str] | tuple[str, ...]]=...) -> tuple[list[str], int]:
    ...

def resolve_batch_save_paths(output_dir: str=..., *, unified_transcripts: bool=..., transcripts_output: str=..., media_file: Optional[str | Path]=..., default_save_dir: Optional[str | Path]=...) -> tuple[Path, Path, Path]:
    ...

class BatchFileListWidget(QListWidget):
    filesDropped = ...

    def __init__(self, parent=...):
        ...

    def dragEnterEvent(self, event):
        ...

    def dragMoveEvent(self, event):
        ...

    def dragLeaveEvent(self, event):
        ...

    def dropEvent(self, event):
        ...

    def paintEvent(self, event):
        ...

class BatchProcessingDialog(QDialog):

    def __init__(self, parent=...):
        ...

    def eventFilter(self, watched, event):
        ...

    def _load_saved_options(self):
        ...

    def save_options_to_settings(self, as_default=..., *, save_paths=...):
        ...

    def reset_options_to_defaults(self):
        ...

    def _on_start_clicked(self):
        ...

    def dragEnterEvent(self, event):
        ...

    def dragMoveEvent(self, event):
        ...

    def dropEvent(self, event):
        ...

    def add_paths(self, paths):
        ...

    def _update_resolved_paths_preview(self, *_args):
        ...

    def add_files(self):
        ...

    def choose_output(self):
        ...

    def choose_transcripts_output(self):
        ...

    def _populate_show_profiles_combo(self):
        ...

    def _open_show_profiles_manager(self):
        ...

    def _on_show_profile_changed(self):
        ...

    def auto_detect_options(self):
        ...
from cache_manager import format_byte_size, cleanup_old_thumbnail_cache, get_cache_disk_usage, purge_caches, ClearCacheDialog
