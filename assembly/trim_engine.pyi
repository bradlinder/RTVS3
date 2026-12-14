# trim_engine.pyi — Typing and Interface Stub for trim_engine
from __future__ import annotations
from __future__ import annotations
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from .model import CLIP_TYPE_AUDIO, CLIP_TYPE_NARRATION, CLIP_TYPE_SILENCE, MIN_SILENCE_DURATION, TRACK_ROLE_INTERVIEW, TRACK_ROLE_NARRATION, AssemblyClip

def _new_id() -> str:
    ...

def ensure_clip_words(clip: AssemblyClip) -> List[Dict[str, Any]]:
    ...

def trim_or_split_clip_by_word_indices(clip: AssemblyClip, kept_indices: Sequence[int]) -> List[AssemblyClip]:
    ...

def split_clip_at_word_index(clip: AssemblyClip, split_index: int) -> Tuple[Optional[AssemblyClip], Optional[AssemblyClip]]:
    ...

def reconcile_runs_to_clips(runs: Sequence[Dict[str, Any]], clip_meta_registry: Dict[str, Dict[str, Any]]) -> List[AssemblyClip]:
    ...

def cut_time_range_from_clips(clips: Sequence[AssemblyClip], preview_offsets: Sequence[Dict[str, Any]], cut_start: float, cut_end: float) -> List[AssemblyClip]:
    ...

def extend_or_trim_clip_edge(clip: AssemblyClip, edge_side: str, delta_sec: float, *, base_dir: Optional[Path]=..., min_source_start: Optional[float]=..., max_source_duration: Optional[float]=..., recover_text: bool=...) -> AssemblyClip:
    ...

def apply_trim_padding_to_clip(clip: AssemblyClip, pad_in: float, pad_out: float, *, base_dir: Optional[Path]=..., recover_text: bool=...) -> AssemblyClip:
    ...

def split_clip_at_timeline_time(clips: Sequence[AssemblyClip], preview_offsets: Sequence[Dict[str, Any]], split_time_sec: float) -> List[AssemblyClip]:
    ...

def delete_clip_by_id(clips: Sequence[AssemblyClip], clip_id: str) -> List[AssemblyClip]:
    ...

def _normalized_audio_key(clip: AssemblyClip) -> str:
    ...

def are_contiguous_split_clips(left: Optional[AssemblyClip], right: Optional[AssemblyClip], tol_sec: float=...) -> bool:
    ...

def adjacent_same_source_extend_limit(clips: Sequence[AssemblyClip], preview_offsets: Sequence[Dict[str, Any]], clip_idx: int, edge_side: str) -> Optional[float]:
    ...

def heal_split_between_clips(clips: Sequence[AssemblyClip], left_clip_id: str, right_clip_id: str, *, tol_sec: float=...) -> List[AssemblyClip]:
    ...

def correct_clip_word_span(clip: AssemblyClip, start_word_idx: int, end_word_idx: int, replacement_text: str) -> AssemblyClip:
    ...

def move_clip_in_sequence(clips: Sequence[AssemblyClip], clip_id: str, direction: int) -> Tuple[List[AssemblyClip], bool]:
    ...

def reorder_clip_to_slot(clips: Sequence[AssemblyClip], clip_id: str, target_timeline_slot: int, timeline_clip_ids: Optional[Sequence[str]]=...) -> Tuple[List[AssemblyClip], bool]:
    ...
