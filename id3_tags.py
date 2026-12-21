"""Headless ID3v2 tag reader, writer, and project-metadata helpers.

100% headless (zero PySide6/Qt dependencies). Used by `id3_editor.py`,
`export_story_pipeline.py`, and `assembly/exporter.py` to read/write ID3v2
tags on MP3 files and persist project-level ID3 metadata for WAV/non-MP3
and Story Builder MP3 exports.
"""

from __future__ import annotations

import base64
import datetime
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Optional mutagen import
try:
    import mutagen
    from mutagen.mp3 import MP3
    from mutagen.id3 import (
        ID3,
        TIT2,
        TPE1,
        TALB,
        TDRC,
        TYER,
        TRCK,
        TCON,
        TPUB,
        TCOM,
        COMM,
        APIC,
        ID3NoHeaderError,
    )
    try:
        from mutagen.id3 import CHAP, CTOC, CTOCFlags
        HAS_MUTAGEN_CHAPTERS = True
    except ImportError:
        HAS_MUTAGEN_CHAPTERS = False
    HAS_MUTAGEN = True
except ImportError:
    HAS_MUTAGEN = False
    HAS_MUTAGEN_CHAPTERS = False


_TEXT_TAG_KEYS = (
    "title",
    "artist",
    "album",
    "year",
    "track",
    "genre",
    "publisher",
    "composer",
    "comment",
)

# Recurring show-level fields stored in reusable ID3 Show Presets
_PRESET_TAG_KEYS = (
    "artist",
    "album",
    "genre",
    "publisher",
    "composer",
    "comment",
)


def _encode_synchsafe(size: int) -> bytes:
    """Encode an integer as a 4-byte ID3v2 synchsafe integer (7 bits per byte)."""
    b1 = (size >> 21) & 0x7F
    b2 = (size >> 14) & 0x7F
    b3 = (size >> 7) & 0x7F
    b4 = size & 0x7F
    return bytes([b1, b2, b3, b4])


def _decode_synchsafe(data: bytes) -> int:
    """Decode a 4-byte synchsafe integer."""
    if len(data) < 4:
        return 0
    return (data[0] << 21) | (data[1] << 14) | (data[2] << 7) | data[3]


def empty_id3_tags() -> Dict[str, Any]:
    """Return a blank ID3 tag dictionary."""
    return {
        "title": "",
        "artist": "",
        "album": "",
        "year": "",
        "track": "",
        "genre": "",
        "publisher": "",
        "composer": "",
        "comment": "",
        "cover_bytes": None,
        "cover_mime": "image/jpeg",
    }


def has_any_id3_tags(tags: Optional[Dict[str, Any]]) -> bool:
    """Return True if any text field or cover art is populated in `tags`."""
    if not isinstance(tags, dict):
        return False
    for k in _TEXT_TAG_KEYS:
        if str(tags.get(k) or "").strip():
            return True
    if tags.get("cover_bytes") or tags.get("cover_b64"):
        return True
    return False


def serialize_id3_tags_for_project(tags: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Convert an ID3 tag dict (with optional `cover_bytes`) to JSON-safe `.rtvs` metadata."""
    out: Dict[str, Any] = {}
    if not isinstance(tags, dict):
        return out
    for k in _TEXT_TAG_KEYS:
        val = str(tags.get(k) or "").strip()
        if val:
            out[k] = val
    cover_bytes = tags.get("cover_bytes")
    if isinstance(cover_bytes, (bytes, bytearray)) and cover_bytes:
        out["cover_b64"] = base64.b64encode(bytes(cover_bytes)).decode("ascii")
        out["cover_mime"] = str(tags.get("cover_mime") or "image/jpeg").strip() or "image/jpeg"
    elif isinstance(tags.get("cover_b64"), str) and tags.get("cover_b64", "").strip():
        out["cover_b64"] = tags["cover_b64"].strip()
        out["cover_mime"] = str(tags.get("cover_mime") or "image/jpeg").strip() or "image/jpeg"
    return out


def deserialize_id3_tags_from_project(raw: Any) -> Dict[str, Any]:
    """Restore an ID3 tag dict (decoding `cover_b64` -> `cover_bytes`) from `.rtvs` metadata."""
    tags = empty_id3_tags()
    if not isinstance(raw, dict):
        return tags
    for k in _TEXT_TAG_KEYS:
        if raw.get(k) is not None:
            tags[k] = str(raw.get(k) or "").strip()
    if raw.get("cover_mime"):
        tags["cover_mime"] = str(raw.get("cover_mime") or "image/jpeg").strip() or "image/jpeg"
    cover_bytes = raw.get("cover_bytes")
    if isinstance(cover_bytes, (bytes, bytearray)) and cover_bytes:
        tags["cover_bytes"] = bytes(cover_bytes)
    elif isinstance(raw.get("cover_b64"), str) and raw.get("cover_b64", "").strip():
        try:
            tags["cover_bytes"] = base64.b64decode(raw["cover_b64"].encode("ascii"))
        except Exception:
            tags["cover_bytes"] = None
    return tags


def is_story_builder_active(main_window: Any) -> bool:
    """Return True if `main_window` is currently in Story Builder (assembly) mode."""
    if main_window is None:
        return False
    return str(getattr(main_window, "project_type", "standard") or "standard").lower() == "assembly"


def get_project_id3_tags(main_window: Any) -> Dict[str, Any]:
    """Read stored project-level ID3 tags from the active workspace (Standard or Story Builder)."""
    if main_window is None:
        return empty_id3_tags()
    if is_story_builder_active(main_window):
        ws = getattr(main_window, "story_builder_workspace", None)
        proj = (
            ws.get_project()
            if (ws is not None and hasattr(ws, "get_project"))
            else getattr(main_window, "assembly_project", None)
        )
        if proj is not None and isinstance(getattr(proj, "id3_tags", None), dict) and proj.id3_tags:
            return deserialize_id3_tags_from_project(proj.id3_tags)
    proj_meta = getattr(main_window, "project_metadata", None)
    if isinstance(proj_meta, dict) and isinstance(proj_meta.get("id3_tags"), dict):
        return deserialize_id3_tags_from_project(proj_meta["id3_tags"])
    return empty_id3_tags()


def set_project_id3_tags(
    main_window: Any,
    tags: Dict[str, Any],
    *,
    assembly_project: Any = None,
) -> Dict[str, Any]:
    """Persist JSON-safe ID3 tags onto the active project (Standard and/or Story Builder)."""
    serialized = serialize_id3_tags_for_project(tags)
    if assembly_project is not None and hasattr(assembly_project, "id3_tags"):
        assembly_project.id3_tags = dict(serialized)
    if main_window is not None:
        if is_story_builder_active(main_window):
            ws = getattr(main_window, "story_builder_workspace", None)
            proj = (
                ws.get_project()
                if (ws is not None and hasattr(ws, "get_project"))
                else getattr(main_window, "assembly_project", None)
            )
            if proj is not None and hasattr(proj, "id3_tags"):
                proj.id3_tags = dict(serialized)
        proj_meta = getattr(main_window, "project_metadata", None)
        if isinstance(proj_meta, dict):
            if serialized:
                proj_meta["id3_tags"] = dict(serialized)
            else:
                proj_meta.pop("id3_tags", None)
        if hasattr(main_window, "mark_project_dirty"):
            try:
                main_window.mark_project_dirty("ID3 tags updated")
            except Exception:
                pass
        elif hasattr(main_window, "project_dirty"):
            try:
                main_window.project_dirty = True
            except Exception:
                pass
        elif hasattr(main_window, "is_dirty"):
            try:
                main_window.is_dirty = True
            except Exception:
                pass
    return serialized


def build_mp3_export_id3_tags(
    project_tags: Optional[Dict[str, Any]] = None,
    *,
    fallback_title: str = "",
    fallback_artist: str = "",
    fallback_album: str = "",
    fallback_track: str = "",
    fallback_year: str = "",
    fallback_composer: str = "Radio & TV Segmenter",
    is_story_clip: bool = False,
) -> Dict[str, Any]:
    """Merge saved project ID3 tags with export fallbacks for MP3 tagging.

    For full-episode and Story Builder MP3 exports (`is_story_clip=False`), every
    populated field in `project_tags` takes precedence. For individual story clip
    exports (`is_story_clip=True`), per-story `fallback_title` and `fallback_track`
    identify each clip while inheriting artist, album, year, genre, publisher,
    composer, comment, and cover artwork from `project_tags`.
    """
    base = deserialize_id3_tags_from_project(project_tags) if isinstance(project_tags, dict) else empty_id3_tags()
    year_fallback = str(fallback_year or datetime.datetime.now().year)

    if is_story_clip:
        title = str(fallback_title or "").strip() or base["title"]
        track = str(fallback_track or "").strip() or base["track"]
    else:
        title = base["title"] or str(fallback_title or "").strip()
        track = base["track"] or str(fallback_track or "").strip()

    return {
        "title": title,
        "artist": base["artist"] or str(fallback_artist or "").strip(),
        "album": base["album"] or str(fallback_album or "").strip(),
        "year": base["year"] or year_fallback,
        "track": track,
        "genre": base["genre"],
        "publisher": base["publisher"],
        "composer": base["composer"] or str(fallback_composer or "").strip(),
        "comment": base["comment"],
        "cover_bytes": base["cover_bytes"],
        "cover_mime": base["cover_mime"] or "image/jpeg",
    }


# ---------------------------------------------------------------------------
# Reusable ID3 Show Presets (Milestone 4.12)
# ---------------------------------------------------------------------------
def get_id3_presets_path() -> Path:
    """Return the canonical path to the user's `id3_presets.json` file."""
    try:
        from core_utils import get_app_data_dir

        return Path(get_app_data_dir()) / "id3_presets.json"
    except Exception:
        return Path.home() / ".radiotvsegmenter" / "id3_presets.json"


def _read_raw_presets_file(path: Path) -> Dict[str, Dict[str, Any]]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for k, v in raw.items():
        name = str(k or "").strip()
        if name and isinstance(v, dict):
            out[name] = dict(v)
    return out


def _write_raw_presets_file(path: Path, data: Dict[str, Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        payload = json.dumps(data, indent=2, ensure_ascii=False)
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        try:
            from core_utils import safe_replace

            safe_replace(tmp_path, path)
        except Exception:
            os.replace(str(tmp_path), str(path))
    finally:
        tmp_path.unlink(missing_ok=True)


def load_id3_presets(presets_path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Load saved ID3 Show Presets as `{preset_name: deserialized_tags}` sorted by name."""
    path = Path(presets_path) if presets_path is not None else get_id3_presets_path()
    raw = _read_raw_presets_file(path)
    out: Dict[str, Dict[str, Any]] = {}
    for name in sorted(raw.keys(), key=lambda s: s.casefold()):
        out[name] = deserialize_id3_tags_from_project(raw[name])
    return out


def save_id3_preset(
    name: str,
    tags: Dict[str, Any],
    presets_path: Optional[Path] = None,
    *,
    include_episode_fields: bool = False,
) -> Dict[str, Any]:
    """Save recurring show-level ID3 metadata + cover artwork as a named Show Preset."""
    clean_name = str(name or "").strip()
    if not clean_name:
        raise ValueError("Preset name cannot be empty.")
    path = Path(presets_path) if presets_path is not None else get_id3_presets_path()
    filtered: Dict[str, Any] = {}
    if isinstance(tags, dict):
        keys = _TEXT_TAG_KEYS if include_episode_fields else _PRESET_TAG_KEYS
        for k in keys:
            val = str(tags.get(k) or "").strip()
            if val:
                filtered[k] = val
        if tags.get("cover_bytes"):
            filtered["cover_bytes"] = tags["cover_bytes"]
            filtered["cover_mime"] = tags.get("cover_mime") or "image/jpeg"
        elif tags.get("cover_b64"):
            filtered["cover_b64"] = tags["cover_b64"]
            filtered["cover_mime"] = tags.get("cover_mime") or "image/jpeg"

    serialized = serialize_id3_tags_for_project(filtered)
    raw = _read_raw_presets_file(path)
    raw[clean_name] = serialized
    _write_raw_presets_file(path, raw)
    return deserialize_id3_tags_from_project(serialized)


def delete_id3_preset(name: str, presets_path: Optional[Path] = None) -> bool:
    """Delete a saved ID3 Show Preset by name. Returns True if removed."""
    clean_name = str(name or "").strip()
    if not clean_name:
        return False
    path = Path(presets_path) if presets_path is not None else get_id3_presets_path()
    raw = _read_raw_presets_file(path)
    if clean_name not in raw:
        return False
    del raw[clean_name]
    _write_raw_presets_file(path, raw)
    return True


def apply_id3_preset_to_tags(
    current_tags: Optional[Dict[str, Any]],
    preset_tags: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Apply a Show Preset onto `current_tags` while preserving episode-specific title/year/track."""
    merged = deserialize_id3_tags_from_project(current_tags) if isinstance(current_tags, dict) else empty_id3_tags()
    if not isinstance(preset_tags, dict):
        return merged
    preset = deserialize_id3_tags_from_project(preset_tags)
    for k in _PRESET_TAG_KEYS:
        if preset.get(k):
            merged[k] = preset[k]
    if preset.get("cover_bytes"):
        merged["cover_bytes"] = preset["cover_bytes"]
        merged["cover_mime"] = preset.get("cover_mime") or "image/jpeg"
    return merged


# ---------------------------------------------------------------------------
# Embedded MP3 Chapter Markers (ID3v2.3 CHAP / CTOC)
# ---------------------------------------------------------------------------
def normalize_id3_chapters(
    chapters: Any,
    total_duration_sec: float = 0.0,
) -> List[Dict[str, Any]]:
    """Normalize chapter descriptors to sorted `[{title, start_ms, end_ms}]` dicts."""
    if not chapters:
        return []
    raw_items: List[Tuple[int, Optional[int], str]] = []
    for idx, item in enumerate(chapters, 1):
        if isinstance(item, dict):
            title = str(item.get("title") or item.get("label") or item.get("name") or f"Chapter {idx}").strip()
            if item.get("start_ms") is not None:
                start_ms = max(0, int(round(float(item["start_ms"]))))
            else:
                s_sec = item.get("start_sec", item.get("start", item.get("start_time", 0.0)))
                start_ms = max(0, int(round(float(s_sec or 0.0) * 1000.0)))
            if item.get("end_ms") is not None:
                end_ms: Optional[int] = max(0, int(round(float(item["end_ms"]))))
            elif item.get("end_sec") is not None or item.get("end") is not None or item.get("end_time") is not None:
                e_sec = item.get("end_sec", item.get("end", item.get("end_time", 0.0)))
                end_ms = max(0, int(round(float(e_sec or 0.0) * 1000.0)))
            else:
                end_ms = None
        else:
            title = str(
                getattr(item, "title", "")
                or getattr(item, "suggestion", "")
                or getattr(item, "label", "")
                or f"Chapter {idx}"
            ).strip()
            s_sec = getattr(item, "start_time", getattr(item, "start", 0.0))
            e_sec = getattr(item, "end_time", getattr(item, "end", None))
            start_ms = max(0, int(round(float(s_sec or 0.0) * 1000.0)))
            end_ms = max(0, int(round(float(e_sec) * 1000.0))) if e_sec is not None else None
        raw_items.append((start_ms, end_ms, title or f"Chapter {idx}"))

    raw_items.sort(key=lambda t: t[0])
    total_ms = max(0, int(round(float(total_duration_sec or 0.0) * 1000.0)))
    out: List[Dict[str, Any]] = []
    for i, (start_ms, end_ms, title) in enumerate(raw_items):
        next_start = raw_items[i + 1][0] if i + 1 < len(raw_items) else 0
        if end_ms is None or end_ms <= start_ms:
            if next_start > start_ms:
                end_ms = next_start
            elif total_ms > start_ms:
                end_ms = total_ms
            else:
                end_ms = start_ms + 1000
        out.append({"title": title, "start_ms": int(start_ms), "end_ms": int(end_ms)})
    return out


def build_chapters_from_stories(
    stories: Any,
    total_duration_sec: float = 0.0,
) -> List[Dict[str, Any]]:
    """Build normalized MP3 chapter markers from Standard View `stories`."""
    if not stories:
        return []
    entries: List[Dict[str, Any]] = []
    for idx, st in enumerate(stories, 1):
        if isinstance(st, dict):
            title = str(st.get("title") or st.get("suggestion") or f"Story {idx}").strip()
            start_sec = float(st.get("start_time", st.get("start", 0.0)) or 0.0)
            end_sec = float(st.get("end_time", st.get("end", 0.0)) or 0.0)
        else:
            title = str(getattr(st, "title", "") or getattr(st, "suggestion", "") or f"Story {idx}").strip()
            start_sec = float(getattr(st, "start_time", getattr(st, "start", 0.0)) or 0.0)
            end_sec = float(getattr(st, "end_time", getattr(st, "end", 0.0)) or 0.0)
        entries.append(
            {
                "title": title or f"Story {idx}",
                "start_ms": max(0, int(round(start_sec * 1000.0))),
                "end_ms": max(0, int(round(end_sec * 1000.0))),
            }
        )
    return normalize_id3_chapters(entries, total_duration_sec=total_duration_sec)


def build_chapters_from_assembly_project(project: Any) -> List[Dict[str, Any]]:
    """Build normalized MP3 chapter markers aligned to a Story Builder mixdown export.

    When Story Builder Section / Story Dividers are present, emits one clean chapter per
    section span; otherwise falls back to per-clip chapter markers.
    """
    clips = getattr(project, "clips", None) or []
    has_sections = any(getattr(c, "is_section_divider", False) for c in clips)
    if has_sections:
        from assembly.model import extract_section_spans

        spans = extract_section_spans(project)
        if spans:
            entries_sec = [
                {
                    "title": sp["title"],
                    "start_ms": max(0, int(round(float(sp["start"]) * 1000.0))),
                    "end_ms": max(1, int(round(float(sp["end"]) * 1000.0))),
                }
                for sp in spans
            ]
            total_s = max(float(sp["end"]) for sp in spans)
            return normalize_id3_chapters(entries_sec, total_duration_sec=total_s)

    entries: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    clip_num = 0
    for clip in clips:
        if getattr(clip, "is_soft_cut", False) or getattr(clip, "is_section_divider", False):
            continue
        if getattr(clip, "is_silence", False):
            dur_fn = getattr(clip, "duration", None)
            dur_s = float(dur_fn() if callable(dur_fn) else 0.0)
            if dur_s >= 0.02:
                cursor_sec += dur_s
            continue
        if not getattr(clip, "is_audio", False):
            continue
        eff_start = float(getattr(clip, "effective_start", 0.0) or 0.0)
        eff_end = float(getattr(clip, "effective_end", 0.0) or 0.0)
        dur_s = eff_end - eff_start
        if dur_s < 0.02:
            continue
        clip_num += 1
        speaker = str(getattr(clip, "speaker", "") or "").strip()
        text = " ".join(str(getattr(clip, "text", "") or "").split())
        excerpt = (text[:48].rstrip() + "...") if len(text) > 48 else text
        if speaker and speaker.lower() not in ("unknown", "speaker") and excerpt:
            title = f"{speaker}: {excerpt}"
        elif excerpt:
            title = excerpt
        elif speaker:
            title = speaker
        else:
            title = f"Clip {clip_num}"
        start_ms = int(round(cursor_sec * 1000.0))
        end_ms = int(round((cursor_sec + dur_s) * 1000.0))
        entries.append({"title": title, "start_ms": start_ms, "end_ms": max(start_ms + 1, end_ms)})
        cursor_sec += dur_s
    return normalize_id3_chapters(entries, total_duration_sec=cursor_sec)


def _decode_id3_text_payload(frame_payload: bytes) -> str:
    if len(frame_payload) <= 1:
        return ""
    enc = frame_payload[0]
    payload_bytes = frame_payload[1:]
    if enc == 0:
        return payload_bytes.decode("latin1", errors="ignore").rstrip("\x00")
    if enc == 1:
        return payload_bytes.decode("utf-16", errors="ignore").rstrip("\x00")
    if enc == 2:
        return payload_bytes.decode("utf-16-be", errors="ignore").rstrip("\x00")
    return payload_bytes.decode("utf-8", errors="ignore").rstrip("\x00")


def _parse_pure_python_chap_frame(frame_payload: bytes, version_major: int) -> Optional[Dict[str, Any]]:
    null_idx = frame_payload.find(b"\x00")
    if null_idx < 0 or null_idx + 17 > len(frame_payload):
        return None
    element_id = frame_payload[:null_idx].decode("latin1", errors="ignore")
    pos = null_idx + 1
    start_ms = int.from_bytes(frame_payload[pos : pos + 4], "big")
    end_ms = int.from_bytes(frame_payload[pos + 4 : pos + 8], "big")
    sub_offset = pos + 16
    title = ""
    while sub_offset + 10 <= len(frame_payload):
        sub_id = frame_payload[sub_offset : sub_offset + 4].decode("latin1", errors="ignore")
        if not sub_id.strip("\x00"):
            break
        if version_major == 4:
            sub_size = _decode_synchsafe(frame_payload[sub_offset + 4 : sub_offset + 8])
        else:
            sub_size = int.from_bytes(frame_payload[sub_offset + 4 : sub_offset + 8], "big")
        if sub_size <= 0 or sub_offset + 10 + sub_size > len(frame_payload):
            break
        sub_payload = frame_payload[sub_offset + 10 : sub_offset + 10 + sub_size]
        sub_offset += 10 + sub_size
        if sub_id == "TIT2":
            title = _decode_id3_text_payload(sub_payload)
            break
    return {
        "title": title or element_id or "Chapter",
        "start_ms": start_ms,
        "end_ms": max(start_ms + 1, end_ms),
    }


def read_id3_tags(file_path: str) -> Dict[str, Any]:
    """Reads ID3 tag metadata from an MP3 file.

    Returns a dictionary with keys:
    - title, artist, album, year, track, genre, publisher, composer, comment
    - cover_bytes (bytes | None), cover_mime (str)
    """
    path = Path(file_path)
    tags = empty_id3_tags()
    tags["chapters"] = []

    if not path.is_file():
        return tags

    if HAS_MUTAGEN:
        try:
            audio = ID3(str(path))
            tags["title"] = str(audio.get("TIT2", ""))
            tags["artist"] = str(audio.get("TPE1", ""))
            tags["album"] = str(audio.get("TALB", ""))

            year_frame = audio.get("TDRC") or audio.get("TYER")
            tags["year"] = str(year_frame) if year_frame else ""

            tags["track"] = str(audio.get("TRCK", ""))
            tags["genre"] = str(audio.get("TCON", ""))
            tags["publisher"] = str(audio.get("TPUB", ""))
            tags["composer"] = str(audio.get("TCOM", ""))

            comm_frames = audio.getall("COMM")
            if comm_frames:
                tags["comment"] = str(comm_frames[0].text[0]) if comm_frames[0].text else ""

            apic_frames = audio.getall("APIC")
            if apic_frames:
                tags["cover_bytes"] = apic_frames[0].data
                tags["cover_mime"] = apic_frames[0].mime

            chap_list: List[Dict[str, Any]] = []
            for chap in audio.getall("CHAP"):
                sub_title = ""
                sub_frames = getattr(chap, "sub_frames", None)
                if sub_frames is not None and "TIT2" in sub_frames:
                    sub_title = str(sub_frames["TIT2"])
                chap_list.append(
                    {
                        "title": sub_title or str(getattr(chap, "element_id", "") or "Chapter"),
                        "start_ms": int(getattr(chap, "start_time", 0) or 0),
                        "end_ms": int(getattr(chap, "end_time", 0) or 0),
                    }
                )
            tags["chapters"] = sorted(chap_list, key=lambda c: c["start_ms"])
            return tags
        except Exception:
            pass  # Fall through to pure-Python parser if mutagen fails

    # Pure-Python ID3v2 Parser Fallback
    try:
        with open(path, "rb") as f:
            header = f.read(10)
            if len(header) < 10 or not header.startswith(b"ID3"):
                return tags

            version_major = header[3]
            tag_size = _decode_synchsafe(header[6:10])
            tag_data = f.read(tag_size)

            offset = 0
            while offset + 10 <= len(tag_data):
                frame_id = tag_data[offset : offset + 4].decode("latin1", errors="ignore")
                if not frame_id.strip("\x00"):
                    break

                if version_major == 4:
                    frame_size = _decode_synchsafe(tag_data[offset + 4 : offset + 8])
                else:
                    frame_size = int.from_bytes(tag_data[offset + 4 : offset + 8], "big")

                if frame_size <= 0 or offset + 10 + frame_size > len(tag_data):
                    break

                frame_payload = tag_data[offset + 10 : offset + 10 + frame_size]
                offset += 10 + frame_size

                if frame_id in ("TIT2", "TPE1", "TALB", "TYER", "TDRC", "TRCK", "TCON", "TPUB", "TCOM"):
                    if len(frame_payload) > 1:
                        enc = frame_payload[0]
                        payload_bytes = frame_payload[1:]
                        if enc == 0:
                            val = payload_bytes.decode("latin1", errors="ignore").rstrip("\x00")
                        elif enc == 1:
                            val = payload_bytes.decode("utf-16", errors="ignore").rstrip("\x00")
                        elif enc == 2:
                            val = payload_bytes.decode("utf-16-be", errors="ignore").rstrip("\x00")
                        else:
                            val = payload_bytes.decode("utf-8", errors="ignore").rstrip("\x00")

                        field_map = {
                            "TIT2": "title",
                            "TPE1": "artist",
                            "TALB": "album",
                            "TYER": "year",
                            "TDRC": "year",
                            "TRCK": "track",
                            "TCON": "genre",
                            "TPUB": "publisher",
                            "TCOM": "composer",
                        }
                        if field_map.get(frame_id):
                            tags[field_map[frame_id]] = val

                elif frame_id == "COMM":
                    if len(frame_payload) > 4:
                        enc = frame_payload[0]
                        comm_data = frame_payload[4:]
                        if enc in (1, 2):
                            desc_null = -1
                            for j in range(0, len(comm_data) - 1, 2):
                                if comm_data[j : j + 2] == b"\x00\x00":
                                    desc_null = j
                                    break
                            comm_text_bytes = comm_data[desc_null + 2 :] if desc_null >= 0 else comm_data
                        else:
                            parts = comm_data.split(b"\x00", 1)
                            comm_text_bytes = parts[-1] if len(parts) > 1 else comm_data
                        if enc == 0:
                            tags["comment"] = comm_text_bytes.decode("latin1", errors="ignore").rstrip("\x00")
                        elif enc == 1:
                            tags["comment"] = comm_text_bytes.decode("utf-16", errors="ignore").rstrip("\x00")
                        elif enc == 2:
                            tags["comment"] = comm_text_bytes.decode("utf-16-be", errors="ignore").rstrip("\x00")
                        else:
                            tags["comment"] = comm_text_bytes.decode("utf-8", errors="ignore").rstrip("\x00")

                elif frame_id == "APIC":
                    if len(frame_payload) > 2:
                        apic_enc = frame_payload[0]
                        apic_sub = frame_payload[1:]
                        null_idx = apic_sub.find(b"\x00")
                        if null_idx > 0:
                            mime = apic_sub[:null_idx].decode("latin1", errors="ignore")
                            rest = apic_sub[null_idx + 1 :]
                            if len(rest) > 1:
                                rest_sub = rest[1:]
                                if apic_enc in (1, 2):
                                    # UTF-16 description is terminated by a 2-byte aligned double null (\x00\x00)
                                    desc_null = -1
                                    for j in range(0, len(rest_sub) - 1, 2):
                                        if rest_sub[j : j + 2] == b"\x00\x00":
                                            desc_null = j
                                            break
                                    if desc_null >= 0:
                                        img_data = rest_sub[desc_null + 2 :]
                                        tags["cover_bytes"] = img_data
                                        tags["cover_mime"] = mime or "image/jpeg"
                                else:
                                    desc_null = rest_sub.find(b"\x00")
                                    if desc_null >= 0:
                                        img_data = rest_sub[desc_null + 1 :]
                                        tags["cover_bytes"] = img_data
                                        tags["cover_mime"] = mime or "image/jpeg"

                elif frame_id == "CHAP":
                    parsed_chap = _parse_pure_python_chap_frame(frame_payload, version_major)
                    if parsed_chap is not None:
                        tags["chapters"].append(parsed_chap)
    except Exception:
        pass

    if tags.get("chapters"):
        tags["chapters"].sort(key=lambda c: c["start_ms"])
    return tags


def write_id3_tags(
    file_path: str,
    tags: Dict[str, Any],
    *,
    chapters: Any = None,
) -> None:
    """Writes or updates ID3v2.3 tags (and optional CHAP/CTOC chapter markers) in an MP3 file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    raw_chapters = chapters if chapters is not None else tags.get("chapters")
    norm_chapters = normalize_id3_chapters(raw_chapters) if raw_chapters else []

    opt_cover_bytes: Optional[bytes] = None
    opt_cover_mime = str(tags.get("cover_mime") or "image/jpeg")
    if tags.get("cover_bytes"):
        from id3_artwork import optimize_id3_cover_art

        opt_cover_bytes, opt_cover_mime = optimize_id3_cover_art(
            bytes(tags["cover_bytes"]),
            opt_cover_mime,
        )

    if HAS_MUTAGEN and (not norm_chapters or HAS_MUTAGEN_CHAPTERS):
        try:
            try:
                audio = ID3(str(path))
            except ID3NoHeaderError:
                audio = ID3()

            audio.delete(str(path))

            if tags.get("title"):
                audio.add(TIT2(encoding=3, text=str(tags["title"])))
            if tags.get("artist"):
                audio.add(TPE1(encoding=3, text=str(tags["artist"])))
            if tags.get("album"):
                audio.add(TALB(encoding=3, text=str(tags["album"])))
            if tags.get("year"):
                audio.add(TDRC(encoding=3, text=str(tags["year"])))
            if tags.get("track"):
                audio.add(TRCK(encoding=3, text=str(tags["track"])))
            if tags.get("genre"):
                audio.add(TCON(encoding=3, text=str(tags["genre"])))
            if tags.get("publisher"):
                audio.add(TPUB(encoding=3, text=str(tags["publisher"])))
            if tags.get("composer"):
                audio.add(TCOM(encoding=3, text=str(tags["composer"])))
            if tags.get("comment"):
                audio.add(COMM(encoding=3, lang="eng", desc="", text=str(tags["comment"])))

            if opt_cover_bytes:
                audio.add(
                    APIC(
                        encoding=0,
                        mime=opt_cover_mime,
                        type=3,
                        desc="Cover",
                        data=opt_cover_bytes,
                    )
                )

            if norm_chapters and HAS_MUTAGEN_CHAPTERS:
                child_ids: List[str] = []
                for idx, ch in enumerate(norm_chapters):
                    eid = f"chp{idx}"
                    child_ids.append(eid)
                    audio.add(
                        CHAP(
                            element_id=eid,
                            start_time=int(ch["start_ms"]),
                            end_time=int(ch["end_ms"]),
                            start_offset=0xFFFFFFFF,
                            end_offset=0xFFFFFFFF,
                            sub_frames=[TIT2(encoding=3, text=str(ch["title"]))],
                        )
                    )
                audio.add(
                    CTOC(
                        element_id="toc",
                        flags=CTOCFlags.TOP_LEVEL | CTOCFlags.ORDERED,
                        child_element_ids=child_ids[:255],
                        sub_frames=[TIT2(encoding=3, text="Chapters")],
                    )
                )

            audio.save(str(path), v2_version=3)
            return
        except Exception as exc:
            print(f"[ID3] mutagen write warning: {exc}, using pure-Python writer")

    # Pure-Python ID3v2.3 Writer Fallback (streaming + atomic replace + valid UTF-16 BOM)
    audio_offset = 0
    with open(path, "rb") as f:
        hdr = f.read(10)
        if hdr.startswith(b"ID3") and len(hdr) >= 10:
            tag_size = _decode_synchsafe(hdr[6:10])
            footer_len = 10 if (hdr[3] == 4 and (hdr[5] & 0x10)) else 0
            audio_offset = 10 + tag_size + footer_len

    frame_blocks = []

    def _build_text_frame(frame_id: str, text_val: str) -> bytes:
        if not text_val:
            return b""
        payload = b"\x01" + text_val.encode("utf-16")
        fid = frame_id.encode("latin1")
        fsize = len(payload).to_bytes(4, "big")
        flags = b"\x00\x00"
        return fid + fsize + flags + payload

    for fid, key in [
        ("TIT2", "title"),
        ("TPE1", "artist"),
        ("TALB", "album"),
        ("TYER", "year"),
        ("TRCK", "track"),
        ("TCON", "genre"),
        ("TPUB", "publisher"),
        ("TCOM", "composer"),
    ]:
        val = str(tags.get(key, "")).strip()
        if val:
            frame_blocks.append(_build_text_frame(fid, val))

    if tags.get("comment"):
        comm_val = str(tags["comment"]).strip()
        if comm_val:
            payload = b"\x01eng\x00\x00" + comm_val.encode("utf-16")
            fsize = len(payload).to_bytes(4, "big")
            frame_blocks.append(b"COMM" + fsize + b"\x00\x00" + payload)

    if opt_cover_bytes:
        img_bytes = opt_cover_bytes
        mime = (opt_cover_mime or "image/jpeg").encode("latin1") + b"\x00"
        payload = b"\x00" + mime + b"\x03\x00" + img_bytes
        fsize = len(payload).to_bytes(4, "big")
        frame_blocks.append(b"APIC" + fsize + b"\x00\x00" + payload)

    if norm_chapters:
        child_eids: List[bytes] = []
        for idx, ch in enumerate(norm_chapters):
            eid_bytes = f"chp{idx}".encode("latin1") + b"\x00"
            child_eids.append(eid_bytes)
            times = (
                int(ch["start_ms"]).to_bytes(4, "big")
                + int(ch["end_ms"]).to_bytes(4, "big")
                + b"\xff\xff\xff\xff\xff\xff\xff\xff"
            )
            sub_tit2 = _build_text_frame("TIT2", str(ch["title"]))
            chap_payload = eid_bytes + times + sub_tit2
            frame_blocks.append(b"CHAP" + len(chap_payload).to_bytes(4, "big") + b"\x00\x00" + chap_payload)

        toc_children = child_eids[:255]
        ctoc_sub_tit2 = _build_text_frame("TIT2", "Chapters")
        ctoc_payload = b"toc\x00\x03" + bytes([len(toc_children)]) + b"".join(toc_children) + ctoc_sub_tit2
        frame_blocks.append(b"CTOC" + len(ctoc_payload).to_bytes(4, "big") + b"\x00\x00" + ctoc_payload)

    frames_data = b"".join(frame_blocks)
    synch_size = _encode_synchsafe(len(frames_data))
    header = b"ID3\x03\x00\x00" + synch_size

    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(path, "rb") as src_f, open(tmp_path, "wb") as dst_f:
            dst_f.write(header)
            dst_f.write(frames_data)
            src_f.seek(audio_offset)
            while True:
                chunk = src_f.read(1024 * 1024)
                if not chunk:
                    break
                dst_f.write(chunk)
            dst_f.flush()
            try:
                os.fsync(dst_f.fileno())
            except OSError:
                pass
        from core_utils import safe_replace
        safe_replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


def apply_mp3_export_id3_tags(
    media_file: Any,
    project_or_tags: Any,
    *,
    fallback_title: str = "",
    fallback_artist: str = "",
    fallback_album: str = "",
    fallback_track: str = "",
    fallback_composer: str = "Radio & TV Segmenter",
    is_story_clip: bool = False,
    default_empty_title: str = "",
    chapters: Any = None,
    log_cb: Any = None,
) -> bool:
    """Merge project ID3 tags with export fallbacks (and optional MP3 chapters) when ``media_file`` is an MP3."""
    path = Path(media_file)
    if path.suffix.lower() != ".mp3" or not path.is_file():
        return False
    try:
        raw_tags = (
            project_or_tags
            if isinstance(project_or_tags, dict)
            else get_project_id3_tags(project_or_tags)
        )
        merged = build_mp3_export_id3_tags(
            raw_tags,
            fallback_title=fallback_title,
            fallback_artist=fallback_artist,
            fallback_album=fallback_album,
            fallback_track=fallback_track,
            fallback_year=str(datetime.datetime.now().year),
            fallback_composer=fallback_composer,
            is_story_clip=is_story_clip,
        )
        if default_empty_title and not merged.get("title"):
            merged["title"] = default_empty_title
        write_id3_tags(str(path), merged, chapters=chapters)
        return True
    except Exception as exc:
        if callable(log_cb):
            try:
                log_cb(f"[WARNING] ID3 tagging skipped for '{path.name}': {exc}", mark_dirty=False)
            except TypeError:
                log_cb(f"[WARNING] ID3 tagging skipped for '{path.name}': {exc}")
        return False

