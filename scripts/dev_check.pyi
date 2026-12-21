# dev_check.pyi — Typing and Interface Stub for dev_check
from __future__ import annotations
from __future__ import annotations
import ast
import os
import py_compile
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Tuple

def check_syntax() -> Tuple[bool, str]:
    ...

def check_typing_stubs() -> Tuple[bool, str]:
    ...

def check_preview_sync() -> Tuple[bool, str]:
    ...

def check_modular_budget() -> Tuple[bool, str]:
    ...

def _ctor_has_explicit_parent(call_node: ast.Call, cname: str) -> bool:
    ...

def _is_literal_false_visibility(call_node: ast.Call, attr: str) -> bool:
    ...

def _iter_direct_nodes(stmts: list[ast.stmt]):
    ...

def check_qt_orphan_widget_flashes(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def _iter_prod_py_files(root_dir: Path) -> List[Path]:
    ...

def check_mainwindow_contracts(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def check_qt_safety_hygiene(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def check_security_and_pipe_hygiene(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def check_windows_and_frozen_hygiene(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def check_shortcut_and_class_hygiene(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_async_and_import_hygiene(root_dir: Path | None=...) -> Tuple[bool, str]:
    ...

def check_live_shortcut_and_handoff_e2e(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_responsive_layout_audit(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_qsettings_parity(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_worker_dialog_signatures(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_reliability_invariants(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_embedded_guides_sync(root_dir: Path=...) -> Tuple[bool, str]:
    ...

def check_regression_tests() -> Tuple[bool, str]:
    ...

def main() -> None:
    ...
