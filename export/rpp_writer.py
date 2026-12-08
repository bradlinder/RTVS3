"""export/rpp_writer.py — Shared Headless Cockos REAPER (.rpp) Track & Item Writer.

Provides a single canonical implementation for REAPER `.rpp` item and track
serialization used by both Standard View (`export/timeline.py`) and Story Builder
(`assembly/exporter.py`) so take marker source-media offsets, speaker colors,
item notes, `[RTVS_CLIP_ID:...]` tags, and `RTVS3_INCLUDE_NOTES 0` guards stay
100% consistent across all workspace modes.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence


def sanitize_rpp_token(text: str) -> str:
    """Escape double quotes and collapse control characters for REAPER single-line tokens."""
    clean = str(text or "").replace("\r", " ").replace("\n", " ").replace("\t", " ")
    clean = clean.replace('"', "'")
    return " ".join(clean.split())


def sanitize_rpp_path(path_text: str) -> str:
    """Sanitize a media file path for REAPER FILE tokens without collapsing consecutive spaces."""
    clean = str(path_text or "").replace("\\", "/").replace("\r", "").replace("\n", "").replace("\t", " ")
    return clean.replace('"', "'").strip()


def sanitize_rpp_note_line(line: str) -> str:
    """Sanitize a single line inside a REAPER `<NOTES` block against control characters."""
    return "".join(" " if (ord(ch) < 32 and ch != "\t") else ch for ch in str(line or ""))


def reaper_source_type(path_str: str | Path) -> str:
    """Return the REAPER `<SOURCE ...>` type token for an audio/video file extension."""
    ext = Path(str(path_str or "")).suffix.lower()
    if ext == ".mp3":
        return "MP3"
    if ext in (".flac", ".fla"):
        return "FLAC"
    if ext in (".ogg", ".opus"):
        return "VORBIS"
    if ext in (".m4a", ".mp4", ".aac", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".wma"):
        return "VIDEO"
    return "WAVE"


def build_rpp_item_lines(
    *,
    position: float,
    length: float,
    source_offset: float,
    title: str,
    source_file: str,
    source_type: Optional[str] = None,
    fade_in: float = 0.015,
    fade_out: float = 0.015,
    fade_in_curve: int = 0,
    fade_out_curve: int = 0,
    is_muted: bool = False,
    color_val: int = 0,
    take_markers: Optional[Sequence[Dict[str, Any]]] = None,
    clip_id: str = "",
    notes_text: str = "",
    include_notes: bool = True,
) -> List[str]:
    """Serialize a single REAPER `<ITEM ...>` block with unified metadata and safety guards."""
    pos = max(0.0, float(position or 0.0))
    dur = max(0.001, float(length or 0.001))
    soffs = max(0.0, float(source_offset or 0.0))
    clean_title = sanitize_rpp_token(title) or "Clip"
    clean_src = sanitize_rpp_path(str(source_file or "")) or "audio.wav"
    src_kind = source_type or reaper_source_type(source_file)
    item_guid = f"{{{str(uuid.uuid4()).upper()}}}"

    lines: List[str] = [
        "    <ITEM",
        f"      POSITION {pos:.6f}",
        "      SNAPOFFS 0.000000",
        f"      LENGTH {dur:.6f}",
        "      LOOP 0",
        "      ALLTAKES 0",
    ]
    if int(color_val or 0) > 0:
        lines.append(f"      COLOR {int(color_val)} B")
    lines.extend([
        f"      FADEIN {int(fade_in_curve)} {max(0.0, float(fade_in or 0.0)):.6f} 0.000000 1 0 0 0",
        f"      FADEOUT {int(fade_out_curve)} {max(0.0, float(fade_out or 0.0)):.6f} 0.000000 1 0 0 0",
        f"      MUTE {1 if is_muted else 0}",
        "      SEL 0",
        f"      IGUID {item_guid}",
        f'      NAME "{clean_title}"',
        f"      SOFFS {soffs:.6f}",
    ])

    if take_markers:
        for m in take_markers:
            # REAPER .rpp TKM timestamps are always in source-media time (SOFFS + rel_offset_sec).
            m_pos = soffs + max(0.0, float(m.get("rel_offset_sec", 0.0) or 0.0))
            m_name = sanitize_rpp_token(m.get("name", ""))
            m_col = int(m.get("color", 0) or 0)
            lines.append(f'      TKM {m_pos:.6f} "{m_name}" {m_col} 0')

    lines.extend([
        f"      <SOURCE {src_kind}",
        f'        FILE "{clean_src}"',
        "      >",
    ])

    note_lines: List[str] = []
    clean_cid = sanitize_rpp_note_line(clip_id).replace("]", "").strip()
    if clean_cid:
        note_lines.append(f"[RTVS_CLIP_ID:{clean_cid}]")
    if include_notes and notes_text:
        for raw_l in str(notes_text).splitlines():
            san = sanitize_rpp_note_line(raw_l).strip()
            if san:
                note_lines.append(san)
    if note_lines:
        lines.append("      <NOTES")
        for nl in note_lines:
            lines.append(f"        |{nl}")
        lines.append("      >")
    if not include_notes:
        lines.extend([
            "      <EXT",
            "        RTVS3_INCLUDE_NOTES 0",
            "      >",
        ])

    lines.append("    >")
    return lines


def build_rpp_track_lines(track_name: str, item_line_blocks: Iterable[List[str]]) -> List[str]:
    """Wrap one or more serialized `<ITEM>` line blocks inside a REAPER `<TRACK>`."""
    clean_name = sanitize_rpp_token(track_name) or "Track"
    track_guid = f"{{{str(uuid.uuid4()).upper()}}}"
    lines: List[str] = [
        "  <TRACK " + track_guid,
        f'    NAME "{clean_name}"',
        "    VOLPAN 1 0 -1 -1 1",
    ]
    for block in item_line_blocks:
        lines.extend(block)
    lines.append("  >")
    return lines
