# benchmark_dialog.pyi — Typing and Interface Stub for benchmark_dialog
from __future__ import annotations
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional
from benchmark_engine import BenchmarkEngine
from benchmark_models import BenchmarkMetric, delete_sample_audio_files, download_sample_audio, find_available_sample_audio, format_duration_estimate
from qt_compat import _ensure_pyside6_fallback
_DETACHED_BENCHMARK_WORKERS: set = ...

def create_benchmark_dialog(parent=...):
    ...
