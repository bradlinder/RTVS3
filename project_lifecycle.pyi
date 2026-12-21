# project_lifecycle.pyi — Typing and Interface Stub for project_lifecycle
from __future__ import annotations
from __future__ import annotations
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from core_utils import safe_replace
from utils.constants import MEDIA_INGEST_MODE_ASK, MEDIA_INGEST_MODE_COPY, MEDIA_INGEST_MODE_REFERENCE
from PySide6.QtCore import QCoreApplication, QDir, QTime, QTimer, QUrl, Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QFileDialog, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout
from prs_shared import PROJECT_VERSION, cleanup_old_thumbnail_cache, format_time, read_rtvs_project_file, safe_filename, write_rtvs_project_file, write_waveform_peak_cache, make_dialog_maximizable, ProjectMetadataDict
from transcript_story import Story
from assembly.model import PROJECT_TYPE_ASSEMBLY, PROJECT_TYPE_STANDARD, STORY_BUILDER_NAME, VALID_PROJECT_TYPES, AssemblyProject, validate_assembly_payload
from project_data_purge_dialog import ProjectDataPurgeDialog

class ProjectLifecycleMixin:

    def close_project(self, prompt=..., confirm_if_open=...):
        ...

    def new_project(self):
        ...

    def _schedule_new_story_builder_save_prompt(self, delay_ms: int=...) -> None:
        ...

    def new_story_builder_project(self, prompt: bool=..., prompt_save: bool=...) -> bool:
        ...

    def edit_full_transcript_in_story_builder(self, prompt: bool=..., open_in_new_window: Optional[bool]=..., preserve_non_speech: Optional[bool]=...) -> bool:
        ...

    def on_assembly_project_loaded(self, project_path: Path) -> None:
        ...

    def _on_story_builder_modified(self, reason: str=...) -> None:
        ...

    def open_source_at_timestamp(self, target_path: str, start_seconds: float=...) -> bool:
        ...

    def open_story_builder_side_by_side(self) -> bool:
        ...

    def load_story_builder_handoff(self, handoff_path: str) -> bool:
        ...

    def open_new_window(self, story_builder: bool=..., open_file: Optional[str]=..., seek_seconds: Optional[float]=..., window_geometry: Optional[Tuple[int, int, int, int]]=..., story_builder_handoff: Optional[str]=...):
        ...

    def project_audio_reference(self):
        ...

    def project_original_audio_reference(self) -> Optional[str]:
        ...

    def project_data(self) -> Dict[str, Any]:
        ...

    def _write_project_file(self, file_path: str):
        ...

    def prepare_export_directories(self, target_base_dir=..., default_name=..., prompt_user=...):
        ...

    def get_default_save_directory(self) -> str:
        ...

    def validate_project_data(self, data: Dict[str, Any]) -> List[str]:
        ...

    def save_project_as(self, *, dialog_title: str=..., prefer_unique_name: bool=...) -> bool:
        ...

    def schedule_project_save(self, delay_ms: int=...):
        ...

    def _run_debounced_save(self):
        ...

    def cancel_pending_project_save(self):
        ...

    def _wait_for_bg_project_save(self, timeout_sec: float=...) -> None:
        ...

    def flush_pending_project_save(self) -> bool:
        ...

    def _on_bg_project_save_done(self, proj_file: Path, backup_name: Optional[str], proj_key: Optional[str], backup_ts: float, err_msg: Optional[str], save_gen: Optional[int]=...) -> None:
        ...

    def save_project(self, force=..., *, prompt_ingest=...):
        ...

    def open_backup_restore_dialog(self):
        ...

    def load_project_file(self, filename, prompt=..., preserve_media=..., preloaded_data=...):
        ...

    def load_project(self, filename=...):
        ...

    def open_purge_project_data_dialog(self):
        ...

    def purge_project_data(self, purge_transcript: bool=..., purge_translations: bool=..., purge_speakers: bool=..., purge_stories: bool=..., purge_media: bool=...) -> bool:
        ...

    def _swap_project_media_file(self, new_media_path: Path, *, new_duration: Optional[float]=..., reason: str=...) -> None:
        ...

    def replace_project_audio_file(self, candidate_path: Optional[str | Path]=..., *, interactive: bool=..., allow_drift_override: bool=..., skip_confirm: bool=...) -> bool:
        ...

    def revert_to_original_audio_file(self, *, interactive: bool=...) -> bool:
        ...

    def open_reclaim_wav_space_dialog(self) -> None:
        ...

    def _sync_window_ipc_metadata(self) -> None:
        ...

    def _auto_refresh_reaper_lua_scripts_on_startup(self) -> None:
        ...

    def _poll_reaper_handoff_ipc(self) -> None:
        ...

    def _poll_reaper_editorial_pull_ipc(self) -> None:
        ...

    def schedule_reaper_processed_audio_check(self, *, from_ipc_poll: bool=...) -> None:
        ...

    def _apply_reaper_regions_and_markers(self, raw_regions: Any, raw_markers: Any, *, import_regions: bool=..., import_markers: bool=...) -> tuple[int, int]:
        ...

    def _check_for_reaper_processed_audio(self) -> None:
        ...

    def _on_reaper_processed_scan_done(self, expected_audio: Any, found_payload: Any, *, cross_sb_payload: Any=..., from_ipc_poll: bool=...) -> None:
        ...

    def _handle_cross_window_story_builder_return(self, cand_path: Path, mtime_ns: int, raw_ipc: Dict[str, Any], story_proj_path: Optional[Path], probed_dur: float, *, from_ipc_poll: bool=...) -> None:
        ...

    def _check_for_story_builder_reaper_updates(self, *, from_ipc_poll: bool=...) -> None:
        ...

    def _on_story_builder_reaper_scan_done(self, sb_render_payload: Any, src_updates: list[dict[str, Any]], *, from_ipc_poll: bool=...) -> None:
        ...
