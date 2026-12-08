# updater_core.pyi — Typing and Interface Stub for updater_core
from __future__ import annotations
from __future__ import annotations
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

def _show_install_error(parent: Any, title: str, message: str) -> None:
    ...

def parse_version_tuple(version_str: str) -> tuple[tuple[int, ...], tuple[int, int]]:
    ...

def is_version_newer(remote_version_str: str, current_version_str: str=...) -> bool:
    ...

def is_version_older(remote_version_str: str, current_version_str: str=...) -> bool:
    ...

def format_byte_size(num_bytes: int) -> str:
    ...

def _is_trusted_download_url(url: str) -> bool:
    ...

def _find_release_checksum(release_info: dict, asset_name: str) -> str | None:
    ...

def select_best_asset_for_platform(assets: list[dict], target_version: str=..., repo: str=...) -> dict:
    ...

def fetch_releases(repo: str, max_releases: int=..., channel: str | None=...) -> list[dict]:
    ...

def fetch_latest_release(repo: str) -> dict:
    ...

def _write_update_log(msg: str, log_dir_override: Path | str | None=...):
    ...

def _is_windows_store_python_stub(exe_path: str | Path | None) -> bool:
    ...

def _find_usable_python_executable() -> str | None:
    ...

def _spawn_detached_windows_helper(cmd: list[str], cwd: str, creationflags: int, label: str=...) -> subprocess.Popen:
    ...

def launch_and_install(file_path: str, parent: Any=...) -> bool:
    ...

def cleanup_old_installers(max_to_keep: int=..., force_all: bool=...) -> int:
    ...
