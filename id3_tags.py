"""Headless ID3v2 tag reader, writer, and project-metadata helpers.

100% headless (zero PySide6/Qt dependencies). Used by `id3_editor.py`,
`export_story_pipeline.py`, and `assembly/exporter.py` to read/write ID3v2
tags on MP3 files and persist project-level ID3 metadata for WAV/non-MP3
and Story Builder MP3 exports.
"""

from __future__ import annotations

import base64
import datetime
import os
from pathlib import Path
from typing import Any, Dict, Optional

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
    HAS_MUTAGEN = True
except ImportError:
    HAS_MUTAGEN = False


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
    checker = getattr(main_window, "is_story_builder_mode", None)
    if callable(checker):
        try:
            return bool(checker())
        except Exception:
            pass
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
        if hasattr(main_window, "mark_dirty"):
            try:
                main_window.mark_dirty()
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


def read_id3_tags(file_path: str) -> Dict[str, Any]:
    """Reads ID3 tag metadata from an MP3 file.

    Returns a dictionary with keys:
    - title, artist, album, year, track, genre, publisher, composer, comment
    - cover_bytes (bytes | None), cover_mime (str)
    """
    path = Path(file_path)
    tags = empty_id3_tags()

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
                        parts = comm_data.split(b"\x00", 1)
                        comm_text_bytes = parts[-1] if len(parts) > 1 else comm_data
                        if enc == 0:
                            tags["comment"] = comm_text_bytes.decode("latin1", errors="ignore").rstrip("\x00")
                        elif enc == 1:
                            tags["comment"] = comm_text_bytes.decode("utf-16", errors="ignore").rstrip("\x00")
                        else:
                            tags["comment"] = comm_text_bytes.decode("utf-8", errors="ignore").rstrip("\x00")

                elif frame_id == "APIC":
                    if len(frame_payload) > 2:
                        apic_sub = frame_payload[1:]
                        null_idx = apic_sub.find(b"\x00")
                        if null_idx > 0:
                            mime = apic_sub[:null_idx].decode("latin1", errors="ignore")
                            rest = apic_sub[null_idx + 1 :]
                            if len(rest) > 1:
                                rest_sub = rest[1:]
                                desc_null = rest_sub.find(b"\x00")
                                if desc_null >= 0:
                                    img_data = rest_sub[desc_null + 1 :]
                                    tags["cover_bytes"] = img_data
                                    tags["cover_mime"] = mime or "image/jpeg"
    except Exception:
        pass

    return tags


def write_id3_tags(file_path: str, tags: Dict[str, Any]) -> None:
    """Writes or updates ID3v2 tags in an MP3 file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    if HAS_MUTAGEN:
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

            if tags.get("cover_bytes"):
                audio.add(
                    APIC(
                        encoding=0,
                        mime=tags.get("cover_mime", "image/jpeg"),
                        type=3,
                        desc="Cover",
                        data=tags["cover_bytes"],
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
            audio_offset = 10 + tag_size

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

    if tags.get("cover_bytes"):
        img_bytes = tags["cover_bytes"]
        mime = (tags.get("cover_mime") or "image/jpeg").encode("latin1") + b"\x00"
        payload = b"\x00" + mime + b"\x03\x00" + img_bytes
        fsize = len(payload).to_bytes(4, "big")
        frame_blocks.append(b"APIC" + fsize + b"\x00\x00" + payload)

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
    log_cb: Any = None,
) -> bool:
    """Merge project ID3 tags with export fallbacks and write them when ``media_file`` is an MP3."""
    path = Path(media_file)
    if path.suffix.lower() != ".mp3" or not path.is_file():
        return False
    try:
        import datetime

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
        write_id3_tags(str(path), merged)
        return True
    except Exception as exc:
        if callable(log_cb):
            try:
                log_cb(f"[WARNING] ID3 tagging skipped for '{path.name}': {exc}", mark_dirty=False)
            except TypeError:
                log_cb(f"[WARNING] ID3 tagging skipped for '{path.name}': {exc}")
        return False

