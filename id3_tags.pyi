# id3_tags.pyi — Typing and Interface Stub for id3_tags
from __future__ import annotations
from __future__ import annotations
import base64
import datetime
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

def _encode_synchsafe(size: int) -> bytes:
    ...

def _decode_synchsafe(data: bytes) -> int:
    ...

def empty_id3_tags() -> Dict[str, Any]:
    ...

def has_any_id3_tags(tags: Optional[Dict[str, Any]]) -> bool:
    ...

def serialize_id3_tags_for_project(tags: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    ...

def deserialize_id3_tags_from_project(raw: Any) -> Dict[str, Any]:
    ...

def is_story_builder_active(main_window: Any) -> bool:
    ...

def get_project_id3_tags(main_window: Any) -> Dict[str, Any]:
    ...

def set_project_id3_tags(main_window: Any, tags: Dict[str, Any], *, assembly_project: Any=...) -> Dict[str, Any]:
    ...

def build_mp3_export_id3_tags(project_tags: Optional[Dict[str, Any]]=..., *, fallback_title: str=..., fallback_artist: str=..., fallback_album: str=..., fallback_track: str=..., fallback_year: str=..., fallback_composer: str=..., is_story_clip: bool=...) -> Dict[str, Any]:
    ...

def get_id3_presets_path() -> Path:
    ...

def _read_raw_presets_file(path: Path) -> Dict[str, Dict[str, Any]]:
    ...

def _write_raw_presets_file(path: Path, data: Dict[str, Dict[str, Any]]) -> None:
    ...

def load_id3_presets(presets_path: Optional[Path]=...) -> Dict[str, Dict[str, Any]]:
    ...

def save_id3_preset(name: str, tags: Dict[str, Any], presets_path: Optional[Path]=..., *, include_episode_fields: bool=...) -> Dict[str, Any]:
    ...

def delete_id3_preset(name: str, presets_path: Optional[Path]=...) -> bool:
    ...

def apply_id3_preset_to_tags(current_tags: Optional[Dict[str, Any]], preset_tags: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    ...

def normalize_id3_chapters(chapters: Any, total_duration_sec: float=...) -> List[Dict[str, Any]]:
    ...

def build_chapters_from_stories(stories: Any, total_duration_sec: float=...) -> List[Dict[str, Any]]:
    ...

def build_chapters_from_assembly_project(project: Any) -> List[Dict[str, Any]]:
    ...

def _decode_id3_text_payload(frame_payload: bytes) -> str:
    ...

def _parse_pure_python_chap_frame(frame_payload: bytes, version_major: int) -> Optional[Dict[str, Any]]:
    ...

def read_id3_tags(file_path: str) -> Dict[str, Any]:
    ...

def write_id3_tags(file_path: str, tags: Dict[str, Any], *, chapters: Any=...) -> None:
    ...

def apply_mp3_export_id3_tags(media_file: Any, project_or_tags: Any, *, fallback_title: str=..., fallback_artist: str=..., fallback_album: str=..., fallback_track: str=..., fallback_composer: str=..., is_story_clip: bool=..., default_empty_title: str=..., chapters: Any=..., log_cb: Any=...) -> bool:
    ...
