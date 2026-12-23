# modular_audit.pyi — Typing and Interface Stub for modular_audit
from __future__ import annotations
from __future__ import annotations
import argparse
import ast
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

def _is_grandfathered_legacy(structure: 'ModuleStructure') -> bool:
    ...

def _is_test_or_diagnostic_module(structure: 'ModuleStructure') -> bool:
    ...

class ModuleStructure:

    def __init__(self, file_path: Path):
        ...

    def _analyze(self):
        ...

    def _extract_class_info(self, node: ast.ClassDef, lines: List[str]) -> Dict[str, Any]:
        ...

    def _extract_func_info(self, node: ast.FunctionDef | ast.AsyncFunctionDef, lines: List[str]) -> Dict[str, Any]:
        ...

    @staticmethod
    def _classify_domain(name: str, bases: List[str], method_names: List[str]) -> str:
        ...

class DecompositionPlan:

    def __init__(self, structure: ModuleStructure):
        ...

    @staticmethod
    def _classify_method_domain(m_name: str) -> str:
        ...

    def _build_plan(self):
        ...

    def render_markdown_blueprint(self) -> str:
        ...

def scan_repository(root_dir: Path) -> List[ModuleStructure]:
    ...

def print_audit_report(structures: List[ModuleStructure], warn_threshold: int=..., hard_ceiling: int=..., sort_by: str=...):
    ...

def check_budget_guard(structures: List[ModuleStructure], hard_ceiling: int=..., warn_threshold: int=..., exempt_paths: Optional[Set[str]]=..., strict: bool=..., cohesive_ceiling: int=...) -> Dict[str, Any]:
    ...

def check_single_responsibility(structure: ModuleStructure, strict: bool=...) -> Dict[str, Any]:
    ...

def print_srp_report(results: List[Dict[str, Any]], strict: bool=...) -> bool:
    ...

def main():
    ...
