# clipboard.pyi — Typing and Interface Stub for clipboard
from __future__ import annotations
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from .model import CLIP_TYPE_AUDIO, CLIP_TYPE_NARRATION, DEFAULT_NARRATION_WPM, TRACK_ROLE_INTERVIEW, TRACK_ROLE_NARRATION, TRACK_ROLE_NAT_SOUND, AssemblyClip, make_portable_path

def _format_timestamp_short(seconds: float) -> str:
    ...

def build_clip_from_transcript_selection(*, source_audio: str | Path, start: float, end: float, text: str, speaker: str=..., words: Optional[List[Dict[str, Any]]]=..., source_project: Optional[str | Path]=..., track_role: str=..., pad_in: float=..., pad_out: float=...) -> AssemblyClip:
    ...

def _norm_tok(tok: str) -> str:
    ...

def _align_words_to_plain_text(candidate_words: List[Dict[str, Any]], plain_text: str, st: float, en: float) -> List[Dict[str, Any]]:
    ...

def _resolve_segment_speaker(main_win: Any, seg_idx: Optional[int], seg: Optional[Dict[str, Any]], start_sec: float, end_sec: float) -> str:
    ...

def _group_speaker_turns_into_clips(turns: Sequence[Dict[str, Any]], *, source_audio: str | Path, source_project: Optional[str | Path]=..., track_role: str=...) -> List[AssemblyClip]:
    ...

def extract_clips_from_main_window(main_win: Any, start_sec: float, end_sec: float, plain_text: str) -> List[AssemblyClip]:
    ...

def extract_clip_from_main_window(main_win: Any, start_sec: float, end_sec: float, plain_text: str) -> Optional[AssemblyClip]:
    ...

def _make_non_speech_audio_clip(source_audio: Any, source_project: Any, start_sec: float, end_sec: float, label: str) -> AssemblyClip:
    ...

def extract_full_transcript_clips(main_win: Any, *, preserve_non_speech: bool=...) -> List[AssemblyClip]:
    ...

def _format_clipboard_ts(seconds: float, *, include_millis: bool=...) -> str:
    ...

def _render_formatted_clip_text_html(text: str, formatting: Optional[Sequence[Dict[str, Any]]]=...) -> str:
    ...

def _format_narration_est_short(seconds: float) -> str:
    ...

def format_clips_for_clipboard(clips: Sequence[AssemblyClip], *, show_timestamps: bool=..., show_millis: bool=..., show_speakers: bool=..., colorize_speakers: bool=..., show_source_times: bool=..., show_source_file_names: bool=..., show_deleted_cuts: bool=..., copy_deleted_cuts_mode: str=..., copy_timestamp_mode: str=..., preview_offset_map: Optional[Dict[str, tuple[float, float]]]=..., narration_wpm: float=...) -> tuple[str, str]:
    ...

def format_clips_as_plain_text(clips: Sequence[AssemblyClip]) -> str:
    ...

def serialize_clips_payload(clips: Sequence[AssemblyClip]) -> bytes:
    ...

def deserialize_clips_payload(raw: bytes | bytearray | str | None) -> List[AssemblyClip]:
    ...

def parse_clipboard_content(mime_bytes: Optional[bytes | bytearray | str]=..., plain_text: Optional[str]=..., default_wpm: float=...) -> Tuple[List[AssemblyClip], str]:
    ...

def copy_clips_to_clipboard(clips: Sequence[AssemblyClip], clipboard: Any=...) -> bool:
    ...

def paste_clips_from_clipboard(clipboard: Any=..., default_wpm: float=...) -> Tuple[List[AssemblyClip], str]:
    ...
