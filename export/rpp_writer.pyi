# rpp_writer.pyi — Typing and Interface Stub for rpp_writer
from __future__ import annotations
from __future__ import annotations
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

def sanitize_rpp_token(text: str) -> str:
    ...

def sanitize_rpp_note_line(line: str) -> str:
    ...

def reaper_source_type(path_str: str | Path) -> str:
    ...

def build_rpp_item_lines(*, position: float, length: float, source_offset: float, title: str, source_file: str, source_type: Optional[str]=..., fade_in: float=..., fade_out: float=..., fade_in_curve: int=..., fade_out_curve: int=..., is_muted: bool=..., color_val: int=..., take_markers: Optional[Sequence[Dict[str, Any]]]=..., clip_id: str=..., notes_text: str=..., include_notes: bool=...) -> List[str]:
    ...

def build_rpp_track_lines(track_name: str, item_line_blocks: Iterable[List[str]]) -> List[str]:
    ...
