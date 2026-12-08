# yt_import_dialog.pyi — Typing and Interface Stub for yt_import_dialog
from __future__ import annotations
from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget
from prs_shared import INTERNAL_APP_ID, CollapsibleSection, ProjectMetadataDict, Story, format_time
from remote_media_cache import RemoteMediaCacheManager, build_remote_media_source_record, format_bytes_human, make_cache_key
from remote_media_cache_dialog import get_configured_cache_cap_gb
from plugins.youtube.yt_dlp_runner import ALLOWED_COOKIE_BROWSERS, DEFAULT_YOUTUBE_QUALITY, YOUTUBE_QUALITY_PRESETS, build_youtube_project_stem, extract_youtube_id_strict, find_yt_dlp_binary, get_yt_dlp_version, normalize_cookie_browser, normalize_quality_preset
from plugins.youtube.yt_import_workers import YouTubeDownloadWorker, YouTubeProbeWorker, YtDlpInstallWorker

def _trim_youtube_description_for_excerpt(description: str, max_chars: int=...) -> str:
    ...

def populate_project_from_youtube_import(main_window: Any, video_meta: Dict[str, Any], file_path: Path | str, quality_preset: str, cache_key: str, import_chapters: bool=..., existing_wp_url: str=...) -> None:
    ...

class LoadYouTubeEpisodeDialog(QDialog):

    def __init__(self, main_window: Any=..., parent: Optional[QWidget]=..., initial_url: str=..., initial_quality: str=..., redownload_mode: bool=...):
        ...

    def _build_ui(self, initial_url: str=..., initial_quality: str=...) -> None:
        ...

    def _refresh_yt_dlp_status(self) -> None:
        ...

    def _set_busy(self, busy: bool) -> None:
        ...

    def _refresh_quality_estimate_and_cache(self) -> None:
        ...

    def _render_meta_summary(self) -> None:
        ...

    def _start_probe(self) -> None:
        ...

    def _on_probe_finished(self, meta: Dict[str, Any]) -> None:
        ...

    def _start_download(self) -> None:
        ...

    def _on_download_finished(self, result: Dict[str, Any]) -> None:
        ...

    def _on_worker_progress(self, pct: int, msg: str) -> None:
        ...

    def _on_worker_failed(self, msg: str, err_meta: Dict[str, Any]) -> None:
        ...

    def _start_yt_dlp_update(self, retry_after: bool=...) -> None:
        ...

    def _on_retry_with_cookies(self) -> None:
        ...

    def _cancel_active_workers(self, detach: bool=...) -> None:
        ...

    def _on_cancel_clicked(self) -> None:
        ...

    def accept(self) -> None:
        ...

    def reject(self) -> None:
        ...

    def closeEvent(self, event) -> None:
        ...
_DETACHED_YT_WORKERS: set = ...

def _detach_or_wait_yt_worker(worker: Any, wait_ms: int=...) -> None:
    ...

def open_yt_dlp_updater_dialog(parent: Optional[QWidget]=...) -> None:
    ...

def prompt_load_youtube_episode_dialog(main_window: Any, parent: Optional[QWidget]=...) -> bool:
    ...

def redownload_youtube_source_dialog(main_window: Any, source_meta: Dict[str, Any], parent: Optional[QWidget]=...) -> Optional[Path]:
    ...
