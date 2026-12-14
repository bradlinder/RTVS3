# diarization_processing.pyi — Typing and Interface Stub for diarization_processing
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from __future__ import annotations
import json
import logging
import os
import sys
from pathlib import Path
from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
from prs_shared import HELPER_PROTOCOL_VERSION, format_time, register_process, unregister_process, get_effective_audio_for_processing

class DiarizationProcessingMixin:

    def on_diarization_process_error(self, error):
        ...

    def start_diarization(self):
        ...

    def _start_diarization_body(self):
        ...

    def on_diarization_output(self, force_flush=...):
        ...

    def on_diarization_stderr(self):
        ...

    def on_diarization_process_finished(self, exit_code, exit_status):
        ...

    def cleanup_diarization_process(self):
        ...

    def diarization_progress(self, message, percent):
        ...

    def diarization_finished(self, result):
        ...

    def _apply_diarization_result(self, result):
        ...

    def diarization_error(self, message):
        ...

    def _diar_segments_cache_key(self):
        ...

    def _ensure_diar_speaker_index(self):
        ...

    def speaker_at_time(self, start, end):
        ...

    def get_effective_speaker_name(self, seg_idx, segment):
        ...
