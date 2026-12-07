# test_runner.pyi — Typing and Interface Stub for test_runner
from __future__ import annotations
from __future__ import annotations
import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from qt_compat import _ensure_pyside6_fallback

class DesktopRuntimeRequired(RuntimeError):
    ...

def _maybe_skip_missing_desktop_dep(item: Any, exc: BaseException) -> bool:
    ...
from diagnostic_helpers import generate_synthetic_wav, DiagnosticItem, _resolve_export_subtitles_module, _resolve_export_daw_module
from diagnostic_core_tests import DiagnosticCoreTestsMixin
from diagnostic_export_tests import DiagnosticExportTestsMixin
from diagnostic_batch_tests import DiagnosticBatchTestsMixin
from diagnostic_cloud_and_system_tests import DiagnosticCloudAndSystemTestsMixin
from diagnostic_loudness_tests import DiagnosticLoudnessTestsMixin
from diagnostic_editor_tests import DiagnosticEditorTestsMixin
from diagnostic_speaker_cleanup_tests import DiagnosticSpeakerCleanupTestsMixin
from diagnostic_wordpress_tests import DiagnosticWordPressTestsMixin
from diagnostics.youtube_import_cache_tests import DiagnosticYouTubeImportCacheTestsMixin
from diagnostics.assembly_model_clipboard_tests import DiagnosticAssemblyModelClipboardTestsMixin
from diagnostics.story_builder_ergonomics_tests import DiagnosticStoryBuilderErgonomicsTestsMixin
from diagnostics.audit_coverage_tests import DiagnosticAuditCoverageTestsMixin
from diagnostics.desktop_runtime_tests import DiagnosticDesktopRuntimeTestsMixin

class DiagnosticEngine(DiagnosticCoreTestsMixin, DiagnosticExportTestsMixin, DiagnosticBatchTestsMixin, DiagnosticCloudAndSystemTestsMixin, DiagnosticLoudnessTestsMixin, DiagnosticEditorTestsMixin, DiagnosticSpeakerCleanupTestsMixin, DiagnosticWordPressTestsMixin, DiagnosticYouTubeImportCacheTestsMixin, DiagnosticAssemblyModelClipboardTestsMixin, DiagnosticStoryBuilderErgonomicsTestsMixin, DiagnosticAuditCoverageTestsMixin, DiagnosticDesktopRuntimeTestsMixin):
    CATEGORIES = ...
    MUSIC_TOKEN_RE = ...

    def __init__(self, on_update_callback: Optional[Callable[[DiagnosticItem], None]]=..., include_dev_tests: Optional[bool]=...):
        ...

    def _init_item_registry(self):
        ...

    def run_all(self, stop_requested_fn: Optional[Callable[[], bool]]=...) -> List[DiagnosticItem]:
        ...
    _TEST_METHOD_ALIASES = ...

    def _normalize_name(self, name: str) -> str:
        ...

    def resolve_test_method_name(self, item_or_name: Any) -> str:
        ...

    def _dispatch_test(self, item: DiagnosticItem):
        ...

def generate_diagnostic_report(engine: DiagnosticEngine) -> str:
    ...
from diagnostic_dialog import create_diagnostic_dialog

def run_cli_diagnostics(verbose: bool=..., quiet: bool=..., include_dev_tests: Optional[bool]=..., filter_expr: str=..., changed_only: bool=...) -> int:
    ...

def main():
    ...
