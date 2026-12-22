# backup_manager.pyi — Typing and Interface Stub for backup_manager
from __future__ import annotations
from __future__ import annotations
import datetime
import hashlib
import json
import logging
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
USER_DATA_STORES: Tuple[Dict[str, str], ...] = ...
EPHEMERAL_APP_DATA_JSON_FILES: frozenset[str] = ...
_MACHINE_SPECIFIC_PATH_PREF_KEYS: frozenset[str] = ...

def _resolve_app_data_dir(app_data_dir: Optional[Path]=...) -> Path:
    ...

def _write_json_atomic(path: Path, payload: Any) -> None:
    ...

def _count_store_entries(store_key: str, raw_obj: Any) -> int:
    ...

def serialize_user_data_stores(app_data_dir: Optional[Path]=...) -> Dict[str, Any]:
    ...

def compute_data_checksum(data: Dict[str, Any]) -> str:
    ...

def serialize_preferences(settings_store=...) -> Dict[str, Any]:
    ...

def serialize_keyboard_shortcuts(settings_store=..., shortcuts_mgr=...) -> Dict[str, str]:
    ...

def serialize_glossary(settings_store=...) -> List[Dict[str, Any]]:
    ...

def serialize_models_inventory(models_dir_override: str | Path | None=...) -> List[Dict[str, Any]]:
    ...

def serialize_plugin_states(settings_store=...) -> Dict[str, Any]:
    ...

def create_backup_payload(settings_store=..., shortcuts_mgr=..., main_window=..., app_data_dir: Optional[Path]=...) -> Dict[str, Any]:
    ...

def verify_backup_payload(payload_raw: Any) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    ...

def apply_backup_payload(payload: Dict[str, Any], main_window=..., settings_store=..., shortcuts_mgr=..., app_data_dir: Optional[Path]=...) -> Tuple[bool, List[str]]:
    ...

def export_local_backup(target_path: str | Path, settings_store=..., shortcuts_mgr=..., main_window=...) -> Tuple[bool, str]:
    ...

def restore_local_backup(source_path: str | Path, main_window=..., settings_store=..., shortcuts_mgr=...) -> Tuple[bool, str, List[str]]:
    ...
