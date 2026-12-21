# layout_audit_dialogs.pyi — Typing and Interface Stub for layout_audit_dialogs
from __future__ import annotations
from __future__ import annotations
import ast
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

class DialogProbeSpec(NamedTuple):
    label: str
    module: str
    symbol: str
    is_plugin: bool = ...
    multi_page: str = ...
DIALOG_PROBE_SPECS: Tuple[DialogProbeSpec, ...] = ...
EXEMPT_INTERNAL_DIALOGS: Dict[Tuple[str, str], str] = ...

def _resolve_module_path(root_dir: Path, module_name: str) -> Optional[Path]:
    ...

def _find_unregistered_dialogs(root_dir: Path, specs: Sequence[DialogProbeSpec], exempt: Dict[Tuple[str, str], str]=...) -> List[Dict[str, Any]]:
    ...

def verify_dialog_probe_registry(root_dir: Path=..., specs: Sequence[DialogProbeSpec]=...) -> Tuple[bool, str, List[Dict[str, Any]]]:
    ...

def evaluate_dialog_geometry_issues(label: str, viewport: str, *, init_size: Tuple[int, int], shown_size: Tuple[int, int], size_hint: Tuple[int, int], min_size_hint: Tuple[int, int], has_explicit_init_size: bool, has_scroll_area: bool, tall_threshold: int=..., tolerance: int=...) -> List[Dict[str, Any]]:
    ...

def _instantiate_dialog(spec: DialogProbeSpec, win: Any, lang: str) -> Any:
    ...

def run_live_offscreen_probe() -> None:
    ...
