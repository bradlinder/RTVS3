"""reaper_return_mapper.py — Headless REAPER Return Region/Marker Mapping & Cross-Window Handoff.

100% headless engine (zero PySide6/Qt GUI dependencies) responsible for:
1. Parsing REAPER project Regions (`isrgn=true`) and Point Markers (`isrgn=false`)
   from `reaper_processed_audio.json` (schema v2).
2. Mapping REAPER Regions to Standard View story dicts and detecting whether
   REAPER regions differ from existing Standard View stories (so existing stories
   are preserved unless regions were updated).
3. Anchoring named REAPER Point Markers (`M`) to the nearest transcript word and
   segment as Comments Sidebar-compatible editorial comments (with deduplication).
4. Resolving companion `.rtvs-story` files for cross-window `Alt+Shift+R` handoff
   (allowing either Standard View or Story Builder windows to catch a REAPER render)
   and coordinating atomic single-window handoff claims across open RTVS instances.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class ReaperRegion:
    """Normalized REAPER timeline region ready for Standard View segment import."""

    index: int
    name: str
    start: float
    end: float
    color: str = ""


@dataclass(frozen=True)
class ReaperPointMarker:
    """Normalized REAPER point marker (`M`) ready for editorial comment anchoring."""

    index: int
    name: str
    pos: float
    color: str = ""


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v != v or v == float("inf") or v == float("-inf"):
        return default
    return v


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp_time(sec: float, duration: Optional[float]) -> float:
    val = max(0.0, float(sec))
    if duration is not None and duration > 0.0:
        val = min(val, float(duration))
    return val


def _format_marker_timestamp(sec: float) -> str:
    """Format a timestamp cleanly as MM:SS or H:MM:SS for editorial comment prefixes."""
    total = max(0, int(round(max(0.0, float(sec)))))
    hrs = total // 3600
    mins = (total % 3600) // 60
    secs = total % 60
    if hrs > 0:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def parse_reaper_regions(
    raw_regions: Optional[Sequence[Dict[str, Any]]],
    *,
    duration: Optional[float] = None,
) -> List[ReaperRegion]:
    """Parse, clamp, filter, and chronologically sort REAPER regions from IPC JSON."""
    if not raw_regions or not isinstance(raw_regions, (list, tuple)):
        return []
    parsed: List[ReaperRegion] = []
    for i, item in enumerate(raw_regions):
        if not isinstance(item, dict):
            continue
        start = _clamp_time(_safe_float(item.get("start", item.get("pos", 0.0))), duration)
        end = _clamp_time(_safe_float(item.get("end", item.get("rgnend", 0.0))), duration)
        if end <= start + 1e-4:
            continue
        name = str(item.get("name") or "").strip()
        index = _safe_int(item.get("index"), i + 1)
        color = str(item.get("color") or "").strip()
        parsed.append(ReaperRegion(index=index, name=name, start=start, end=end, color=color))
    parsed.sort(key=lambda r: (r.start, r.end, r.index))
    return parsed


def parse_reaper_point_markers(
    raw_markers: Optional[Sequence[Dict[str, Any]]],
    *,
    duration: Optional[float] = None,
    include_unnamed: bool = False,
) -> List[ReaperPointMarker]:
    """Parse, clamp, filter, and chronologically sort REAPER point markers (`M`).

    By default only named markers are returned so accidental unnamed REAPER cue
    markers do not clutter the Comments Sidebar.
    """
    if not raw_markers or not isinstance(raw_markers, (list, tuple)):
        return []
    parsed: List[ReaperPointMarker] = []
    for i, item in enumerate(raw_markers):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name and not include_unnamed:
            continue
        pos = _clamp_time(_safe_float(item.get("pos", item.get("start", 0.0))), duration)
        index = _safe_int(item.get("index"), i + 1)
        color = str(item.get("color") or "").strip()
        parsed.append(ReaperPointMarker(index=index, name=name, pos=pos, color=color))
    parsed.sort(key=lambda m: (m.pos, m.index))
    return parsed


def build_stories_from_reaper_regions(
    raw_regions: Optional[Sequence[Dict[str, Any]]],
    *,
    duration: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Convert REAPER regions into canonical Standard View `.rtvs` story dicts."""
    regions = parse_reaper_regions(raw_regions, duration=duration)
    stories: List[Dict[str, Any]] = []
    for seq_idx, reg in enumerate(regions, start=1):
        title = reg.name if reg.name else f"Segment {seq_idx}"
        meta: Dict[str, Any] = {"reaper_region_index": reg.index}
        if reg.color:
            meta["reaper_color"] = reg.color
        stories.append(
            {
                "start": round(reg.start, 4),
                "end": round(reg.end, 4),
                "title": title,
                "metadata": meta,
            }
        )
    return stories


def _extract_story_tuple(story_obj: Any) -> Optional[Tuple[float, float, str]]:
    if isinstance(story_obj, dict):
        s = _safe_float(story_obj.get("start"), -1.0)
        e = _safe_float(story_obj.get("end"), -1.0)
        t = str(story_obj.get("title") or "").strip()
    else:
        s = _safe_float(getattr(story_obj, "start", None), -1.0)
        e = _safe_float(getattr(story_obj, "end", None), -1.0)
        t = str(getattr(story_obj, "title", "") or "").strip()
    if s < 0.0 or e <= s:
        return None
    return (s, e, t)


def regions_match_existing_stories(
    raw_regions: Optional[Sequence[Dict[str, Any]]],
    existing_stories: Optional[Sequence[Any]],
    *,
    tolerance_sec: float = 0.35,
    duration: Optional[float] = None,
) -> bool:
    """Return True when parsed REAPER regions match existing Standard View stories.

    Used to preserve existing Standard View stories (including custom metadata/ID3
    tags) unless the editor actually added, removed, renamed, or moved regions in
    REAPER.
    """
    incoming = build_stories_from_reaper_regions(raw_regions, duration=duration)
    if not incoming:
        return True
    existing_norm: List[Tuple[float, float, str]] = []
    for st in existing_stories or []:
        tup = _extract_story_tuple(st)
        if tup is not None:
            existing_norm.append(tup)
    if len(incoming) != len(existing_norm):
        return False
    existing_norm.sort(key=lambda x: (x[0], x[1]))
    for inc, (ex_s, ex_e, ex_t) in zip(incoming, existing_norm):
        if abs(inc["start"] - ex_s) > tolerance_sec:
            return False
        if abs(inc["end"] - ex_e) > tolerance_sec:
            return False
        if str(inc["title"]).strip().lower() != ex_t.strip().lower():
            return False
    return True


def _segment_distance(seg: Dict[str, Any], pos: float) -> Tuple[int, float]:
    """Return `(tier, dist)` where tier=0 means `pos` falls inside `[start, end]`."""
    s = _safe_float(seg.get("start"), 0.0)
    e = max(s, _safe_float(seg.get("end"), s))
    if s <= pos <= e:
        return (0, 0.0)
    if pos < s:
        return (1, s - pos)
    return (1, pos - e)


def _nearest_word_context(
    seg: Dict[str, Any],
    pos: float,
) -> Tuple[str, float, float, Optional[int], Optional[int]]:
    """Find nearest word/phrase in `seg` to `pos` and return quote + time/char span."""
    seg_start = _safe_float(seg.get("start"), pos)
    seg_end = max(seg_start, _safe_float(seg.get("end"), seg_start))
    seg_text = str(seg.get("text") or "").strip()
    words = seg.get("words") if isinstance(seg.get("words"), list) else []

    if words:
        best_idx = 0
        best_key = (2, float("inf"))
        for idx, w in enumerate(words):
            if not isinstance(w, dict):
                continue
            ws = _safe_float(w.get("start"), seg_start)
            we = max(ws, _safe_float(w.get("end"), ws))
            if ws <= pos <= we:
                key = (0, abs(((ws + we) * 0.5) - pos))
            elif pos < ws:
                key = (1, ws - pos)
            else:
                key = (1, pos - we)
            if key < best_key:
                best_key = key
                best_idx = idx

        lo = max(0, best_idx - 1)
        hi = min(len(words), best_idx + 3)
        snippet_tokens: List[str] = []
        for w in words[lo:hi]:
            if isinstance(w, dict):
                tok = str(w.get("word") or w.get("text") or "").strip()
                if tok:
                    snippet_tokens.append(tok)
        quote = " ".join(snippet_tokens).strip()
        anchor_word = words[best_idx] if isinstance(words[best_idx], dict) else {}
        w_start = _safe_float(anchor_word.get("start"), pos)
        w_end = max(w_start, _safe_float(anchor_word.get("end"), w_start))

        char_start: Optional[int] = None
        char_end: Optional[int] = None
        if quote and seg_text:
            found_idx = seg_text.lower().find(quote.lower())
            if found_idx >= 0:
                char_start = found_idx
                char_end = found_idx + len(quote)
        return (quote or seg_text[:80], w_start, w_end, char_start, char_end)

    return (seg_text[:80], pos, max(pos, seg_end if seg_end > pos else pos), None, None)


def anchor_reaper_markers_to_segments(
    raw_markers: Optional[Sequence[Dict[str, Any]]],
    segments: Optional[List[Dict[str, Any]]],
    *,
    duration: Optional[float] = None,
) -> Dict[str, Any]:
    """Anchor named REAPER point markers onto the nearest transcript segments in-place.

    Writes Comments Sidebar-compatible keys (`comments`, `notes`,
    `comment_selected_text`, `comment_start_time`, `comment_end_time`, and
    optional `comment_char_start`/`comment_char_end`) without duplicating lines
    when the same marker is re-imported.
    """
    markers = parse_reaper_point_markers(raw_markers, duration=duration, include_unnamed=False)
    if not markers or not segments:
        return {
            "markers_imported": 0,
            "markers_skipped_duplicate": 0,
            "anchored_segment_indices": [],
        }

    imported = 0
    skipped_dup = 0
    anchored_indices: List[int] = []

    for marker in markers:
        best_seg_idx: Optional[int] = None
        best_dist = (2, float("inf"))
        for idx, seg in enumerate(segments):
            if not isinstance(seg, dict):
                continue
            d = _segment_distance(seg, marker.pos)
            if d < best_dist:
                best_dist = d
                best_seg_idx = idx
        if best_seg_idx is None:
            continue

        seg = segments[best_seg_idx]
        ts_lbl = _format_marker_timestamp(marker.pos)
        entry_line = f"[REAPER Marker {ts_lbl}] {marker.name}"
        existing_txt = str(seg.get("comments") or seg.get("notes") or "").strip()
        existing_lines = [ln.strip() for ln in existing_txt.splitlines() if ln.strip()]
        if entry_line in existing_lines:
            skipped_dup += 1
            continue

        new_txt = f"{existing_txt}\n{entry_line}" if existing_txt else entry_line
        seg["comments"] = new_txt
        seg["notes"] = new_txt

        quote, w_start, w_end, c_start, c_end = _nearest_word_context(seg, marker.pos)
        if not str(seg.get("comment_selected_text") or "").strip() and quote:
            seg["comment_selected_text"] = quote
        if seg.get("comment_start_time") is None:
            seg["comment_start_time"] = round(w_start, 4)
        if seg.get("comment_end_time") is None:
            seg["comment_end_time"] = round(max(w_end, w_start), 4)
        if seg.get("comment_char_start") is None and c_start is not None and c_end is not None:
            seg["comment_char_start"] = c_start
            seg["comment_char_end"] = c_end

        imported += 1
        if best_seg_idx not in anchored_indices:
            anchored_indices.append(best_seg_idx)

    return {
        "markers_imported": imported,
        "markers_skipped_duplicate": skipped_dup,
        "anchored_segment_indices": anchored_indices,
    }


def _strip_reaper_suffix(stem: str) -> str:
    low = stem.lower()
    if low.endswith("_reaper"):
        return stem[:-7]
    if low.endswith("_reaper_processed"):
        return stem[:-17]
    return stem


def resolve_companion_story_project_for_payload(payload: Dict[str, Any]) -> Optional[Path]:
    """Locate the companion `.rtvs-story` file for a Story Builder REAPER IPC payload."""
    if not isinstance(payload, dict):
        return None

    explicit = str(payload.get("story_project_path") or "").strip()
    if explicit:
        try:
            p = Path(explicit).expanduser().resolve()
            if p.is_file() and p.suffix.lower() == ".rtvs-story":
                return p
        except OSError:
            pass

    rpp_raw = str(payload.get("rpp_path") or "").strip()
    rendered_raw = str(payload.get("rendered_audio") or "").strip()
    search_dirs: List[Path] = []
    candidate_stems: List[str] = []

    for raw in (rpp_raw, rendered_raw):
        if not raw:
            continue
        try:
            p = Path(raw).expanduser().resolve()
        except OSError:
            continue
        stem = p.stem
        stripped = _strip_reaper_suffix(stem)
        for st in (stripped, stem):
            if st and st not in candidate_stems:
                candidate_stems.append(st)
        parent = p.parent
        if parent not in search_dirs and parent.is_dir():
            search_dirs.append(parent)
        if parent.name.lower() in ("reaper", "media", "exports") and parent.parent.is_dir():
            if parent.parent not in search_dirs:
                search_dirs.append(parent.parent)

    # 1. Exact stem match in likely project directories
    for d in search_dirs:
        for st in candidate_stems:
            cand = d / f"{st}.rtvs-story"
            if cand.is_file():
                return cand.resolve()

    # 2. Case-insensitive stem match or single unambiguous .rtvs-story in the project directory
    lower_stems = {s.lower() for s in candidate_stems if s}
    for d in search_dirs:
        try:
            story_files = sorted(d.glob("*.rtvs-story"))
        except OSError:
            continue
        for sf in story_files:
            if sf.stem.lower() in lower_stems:
                return sf.resolve()
        if len(story_files) == 1:
            return story_files[0].resolve()

    return None


def find_cross_window_story_builder_handoff(
    *,
    seen_signatures: Optional[Iterable[Tuple[str, int]]] = None,
    max_age_sec: float = 900.0,
    ipc_path: Optional[Path] = None,
) -> Optional[Tuple[Path, int, Dict[str, Any], Optional[Path]]]:
    """Check `reaper_processed_audio.json` for a fresh Story Builder render from any RTVS window.

    Allows an open Standard View window to catch an `Alt+Shift+R` Story Builder
    render directly (Milestone 3.1) without requiring the user to switch back
    through Story Builder first.
    """
    from audio_replacement import get_reaper_processed_ipc_path

    seen = set(seen_signatures or ())
    now = time.time()
    target_ipc = ipc_path if ipc_path is not None else get_reaper_processed_ipc_path()
    try:
        if not target_ipc.is_file():
            return None
        ipc_stat = target_ipc.stat()
        if max_age_sec > 0 and (now - ipc_stat.st_mtime) > max_age_sec:
            return None
        raw = json.loads(target_ipc.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, ValueError, TypeError):
        return None

    if not isinstance(raw, dict):
        return None

    mode = str(raw.get("project_mode") or "").strip().lower()
    items = raw.get("items")
    is_sb = (mode == "story_builder") or (isinstance(items, list) and len(items) > 0)
    if not is_sb:
        return None

    rendered_raw = str(raw.get("rendered_audio") or "").strip()
    if not rendered_raw:
        return None
    try:
        rendered_p = Path(rendered_raw).expanduser().resolve()
        if not rendered_p.is_file():
            return None
        rstat = rendered_p.stat()
        if rstat.st_size <= 0:
            return None
    except OSError:
        return None

    sig = (str(rendered_p), int(rstat.st_mtime_ns))
    if sig in seen:
        return None

    story_proj = resolve_companion_story_project_for_payload(raw)
    if story_proj is None:
        return None

    return (rendered_p, int(rstat.st_mtime_ns), raw, story_proj)


def build_handoff_claim_key(
    payload: Optional[Dict[str, Any]],
    cand_path: Path,
    mtime_ns: int,
) -> str:
    """Build a stable dedup key for a REAPER `Alt+Shift+R` handoff event."""
    if isinstance(payload, dict):
        hid = str(payload.get("handoff_id") or "").strip()
        if hid:
            return f"hid:{hid}"
        epoch = payload.get("epoch")
        if epoch:
            return f"ep:{epoch}:{str(cand_path)}:{int(mtime_ns)}"
    return f"file:{str(cand_path)}:{int(mtime_ns)}"


def try_claim_reaper_handoff(
    claim_key: str,
    *,
    window_id: str = "",
    claim_dir: Optional[Path] = None,
    stale_sec: float = 3600.0,
) -> bool:
    """Atomically claim a REAPER handoff across open RTVS windows.

    Returns True for the single winning window and False for sibling windows that
    race on the same `Alt+Shift+R` handoff event.
    """
    if not claim_key:
        return True
    if claim_dir is None:
        from audio_replacement import get_reaper_processed_ipc_path

        claim_dir = get_reaper_processed_ipc_path().parent / "claims"
    try:
        claim_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return True

    # Opportunistic cleanup of old claim files
    now = time.time()
    try:
        for old in claim_dir.glob("*.claim"):
            try:
                if (now - old.stat().st_mtime) > stale_sec:
                    old.unlink(missing_ok=True)
            except OSError:
                pass
    except OSError:
        pass

    digest = hashlib.sha256(claim_key.encode("utf-8", errors="ignore")).hexdigest()[:24]
    claim_file = claim_dir / f"{digest}.claim"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    try:
        fd = os.open(str(claim_file), flags, 0o600)
        try:
            meta = json.dumps(
                {
                    "claim_key": claim_key,
                    "pid": os.getpid(),
                    "window_id": str(window_id or ""),
                    "claimed_at": now,
                }
            )
            os.write(fd, meta.encode("utf-8"))
        finally:
            os.close(fd)
        return True
    except FileExistsError:
        return False
    except OSError:
        return True


def read_reaper_ipc_payload_if_matches(
    cand_path: Path,
    *,
    ipc_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Return the parsed `reaper_processed_audio.json` dict if it refers to `cand_path`."""
    from audio_replacement import get_reaper_processed_ipc_path

    target_ipc = ipc_path if ipc_path is not None else get_reaper_processed_ipc_path()
    try:
        if not target_ipc.is_file():
            return None
        raw = json.loads(target_ipc.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(raw, dict):
        return None
    rendered_raw = str(raw.get("rendered_audio") or "").strip()
    if not rendered_raw:
        return None
    try:
        rp = Path(rendered_raw).expanduser().resolve()
        cp = Path(cand_path).expanduser().resolve()
        if str(rp).lower() == str(cp).lower():
            return raw
    except OSError:
        return None
    return None


def compute_reaper_return_drift_note(
    asm_project: Any,
    probed_dur: float,
    reaper_items: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    language: str = "en",
) -> str:
    """Return a concise user-facing warning if a returned REAPER render may have shifted word timestamps.

    Flags two real-world drift sources:
    1. Glued, rendered, time-stretched, or reversed dialogue items in the REAPER session.
    2. Rendered audio duration differing from the expected dialogue timeline by > 3.0s
       without matching REAPER item timings (e.g. an added intro bed or manual splice).
    """
    is_es = str(language or "en").strip().lower().startswith("es")
    active_items = [
        it for it in (reaper_items or [])
        if isinstance(it, dict) and not it.get("muted")
    ]

    glued_or_stretched = 0
    for it in active_items:
        playrate = _safe_float(it.get("playrate"), 1.0)
        if abs(playrate - 1.0) > 0.005 or bool(it.get("is_reversed")) or bool(it.get("is_glued")):
            glued_or_stretched += 1
            continue
        src = str(it.get("source_file") or it.get("file") or "").lower()
        if any(tok in src for tok in ("-glued", "_glued", " glued", "-render", "_render", "-stem", "_stem")):
            glued_or_stretched += 1

    dur_val = _safe_float(probed_dur, 0.0)
    expected_dur = 0.0
    if active_items:
        for it in active_items:
            pos = _safe_float(it.get("timeline_pos", it.get("pos", it.get("position"))), 0.0)
            length = _safe_float(it.get("duration", it.get("length")), 0.0)
            expected_dur = max(expected_dur, pos + max(0.0, length))
    elif asm_project is not None:
        tot_fn = getattr(asm_project, "total_duration", None)
        if callable(tot_fn):
            try:
                expected_dur = _safe_float(tot_fn(), 0.0)
            except Exception:
                expected_dur = 0.0

    delta = (dur_val - expected_dur) if (dur_val > 0.0 and expected_dur > 0.0) else 0.0
    big_shift = abs(delta) > 3.0 and (not active_items or delta > 3.0)

    if glued_or_stretched > 0 and big_shift:
        if is_es:
            return (
                f"Aviso: la duración del render difiere en {delta:+.1f} s y se detectaron {glued_or_stretched} "
                "clip(s) pegados o estirados en REAPER. Si el resaltado de palabras se desfasó, ejecuta "
                "Herramientas > Transcribir audio para realinear conservando tus locutores."
            )
        return (
            f"Note: Rendered duration differs by {delta:+.1f}s and {glued_or_stretched} glued/time-stretched "
            "REAPER item(s) were detected. If word highlights drift, run Tools > Transcribe Audio to re-align "
            "while keeping your speaker labels."
        )
    if glued_or_stretched > 0:
        if is_es:
            return (
                f"Aviso: se detectaron {glued_or_stretched} clip(s) pegados, estirados o invertidos en REAPER. "
                "Si el resaltado de palabras se desfasó, ejecuta Herramientas > Transcribir audio para realinear."
            )
        return (
            f"Note: {glued_or_stretched} glued, time-stretched, or reversed REAPER item(s) were detected. "
            "If word highlights drift, run Tools > Transcribe Audio to re-align."
        )
    if big_shift:
        if is_es:
            return (
                f"Aviso: la duración del audio renderizado difiere de la línea de tiempo en {delta:+.1f} s "
                "(por ejemplo, por una cortinilla o recorte manual en REAPER). Si las marcas de tiempo se "
                "desfasaron, ejecuta Herramientas > Transcribir audio para realinear."
            )
        return (
            f"Note: Rendered audio duration differs from the expected timeline by {delta:+.1f}s "
            "(for example, from an added intro bed or manual splice in REAPER). If word timestamps drift, "
            "run Tools > Transcribe Audio to re-align."
        )
    return ""


__all__ = [
    "ReaperRegion",
    "ReaperPointMarker",
    "parse_reaper_regions",
    "parse_reaper_point_markers",
    "build_stories_from_reaper_regions",
    "regions_match_existing_stories",
    "anchor_reaper_markers_to_segments",
    "resolve_companion_story_project_for_payload",
    "find_cross_window_story_builder_handoff",
    "build_handoff_claim_key",
    "try_claim_reaper_handoff",
    "read_reaper_ipc_payload_if_matches",
    "compute_reaper_return_drift_note",
]
