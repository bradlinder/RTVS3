# export_wordpress_media.pyi — Typing and Interface Stub for export_wordpress_media
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from __future__ import annotations
import tempfile
from pathlib import Path
from diagnostic_helpers import DiagnosticItem

class DiagnosticExportWordPressMediaMixin:

    def _test_wordpress_featured_image_caption_and_alt_text(self, item: DiagnosticItem):
        ...

    def _test_wordpress_castos_podcast_integration(self, item: DiagnosticItem):
        ...
