# updater_dialog.pyi — Typing and Interface Stub for updater_dialog
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from __future__ import annotations
import os
import re
import threading
import time
from pathlib import Path
from updater_core import APP_DISPLAY_NAME, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, PROJECT_VERSION, _is_trusted_download_url, cleanup_old_installers, format_byte_size, get_app_data_dir, get_github_repo, get_update_channel, is_version_newer, is_version_older, launch_and_install, parse_version_tuple, select_best_asset_for_platform
from updater_workers import CheckUpdateWorker, DownloadUpdateWorker

class CheckUpdateDialog(QDialog):

    def __init__(self, parent: QWidget | None=..., auto_start: bool=...):
        ...

    def _build_ui(self):
        ...

    def _on_channel_changed(self, index: int):
        ...

    def _stop_check_worker(self):
        ...

    def start_check(self):
        ...

    def _on_releases_loaded(self, releases: list):
        ...

    def _on_version_selected(self, index: int):
        ...

    def _display_release(self, release_info: dict):
        ...

    def _on_up_to_date(self, current_ver: str, remote_tag: str):
        ...

    def _on_update_available(self, release_info: dict, asset_info: dict, is_newer: bool):
        ...

    def _on_check_error(self, message: str):
        ...

    def _handle_primary_action(self):
        ...

    def _confirm_downgrade(self, target_version: str) -> bool:
        ...

    def start_download(self):
        ...

    def _on_download_progress(self, percent: int, downloaded: int, total: int, speed_str: str):
        ...

    def _on_download_finished(self, file_path: str):
        ...

    def _on_download_error(self, message: str):
        ...

    def _install_and_restart(self):
        ...

    def _open_github_release(self):
        ...

    def _cleanup_workers(self):
        ...

    def _handle_close(self):
        ...

    def accept(self):
        ...

    def reject(self):
        ...

    def closeEvent(self, event):
        ...
_DETACHED_UPDATE_WORKERS: set = ...

class UpdaterMixin:

    def check_for_updates(self, interactive: bool=...):
        ...

    def trigger_silent_update_check(self):
        ...
