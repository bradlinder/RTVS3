# assembly_model_clipboard_tests.pyi — Typing and Interface Stub for assembly_model_clipboard_tests
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from __future__ import annotations
import tempfile
from pathlib import Path
from diagnostic_helpers import DiagnosticItem

class _MockMimeData:

    def __init__(self):
        ...

    def setText(self, text: str):
        ...

    def text(self) -> str:
        ...

    def hasText(self) -> bool:
        ...

    def setData(self, mime_type: str, data):
        ...

    def hasFormat(self, mime_type: str) -> bool:
        ...

    def data(self, mime_type: str) -> bytes:
        ...

class _MockClipboard:

    def __init__(self):
        ...

    def setMimeData(self, mime):
        ...

    def mimeData(self):
        ...

class _StubStatusBar:

    def __init__(self):
        ...

    def showMessage(self, msg: str, *_args):
        ...

class DiagnosticAssemblyModelClipboardTestsMixin:

    def _test_story_builder_model_dual_format_clipboard_and_rtvs_serialization(self, item: DiagnosticItem):
        ...
