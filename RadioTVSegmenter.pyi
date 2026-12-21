# RadioTVSegmenter.pyi — Typing and Interface Stub for RadioTVSegmenter
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
import sys
import multiprocessing
import os
from pathlib import Path
from bootstrap import configure_runtime_environment, ensure_sherpa_onnx_runtime, ensure_keyring_runtime
from prs_shared import *
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QUrl
from PySide6.QtGui import QAction, QShortcut, QKeySequence, QUndoStack
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from runtime_manager import RuntimeManager
from model_management import ModelManagementMixin
from media_batch import MediaBatchMixin
from playback_preferences import PlaybackPreferencesMixin
from ui_layout import UiLayoutMixin
from processing import ProcessingMixin
from translation import TranslationMixin
from transcript_story import TranscriptStoryMixin
from project_export import ProjectExportMixin
from gpu_acceleration import GpuAccelerationMixin
from theme_tokens import ThemeTokens
from theme_qss import TARGETED_QSS

class MainWindow(ModelManagementMixin, MediaBatchMixin, PlaybackPreferencesMixin, UiLayoutMixin, ProcessingMixin, TranslationMixin, TranscriptStoryMixin, ProjectExportMixin, GpuAccelerationMixin, QMainWindow):

    def __init__(self):
        ...

    def _setup_shortcuts_and_actions(self):
        ...

    def handle_external_open_request(self, file_path: str):
        ...

    def load_persistent_settings(self):
        ...

    def toggle_transcript_auto_scroll(self, checked: bool):
        ...

    def _on_external_close_requested(self):
        ...

    def _on_external_raise_requested(self):
        ...

    def close_all_windows(self):
        ...

    def changeEvent(self, event):
        ...

    def dragEnterEvent(self, event):
        ...

    def dragMoveEvent(self, event):
        ...

    def dropEvent(self, event):
        ...

def main():
    ...
