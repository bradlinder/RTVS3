"""assembly/reaper_sync.py — Headless Scoped Editorial Round-Trip Sync for REAPER.

Provides zero-Qt data modeling, atomic IPC sidecar I/O, and Story Builder
editorial reconciliation for non-destructive dialogue-only round-tripping
between Radio & TV Story Segmenter (RTVS) and REAPER DAW.

Safety boundaries:
- Scoped editorial sync only: RTVS owns spoken dialogue clip boundaries
  (`rtvs_clip_id`, `source_file`, `source_in`, `source_out`, `timeline_pos`).
  REAPER retains full ownership of music beds, SFX tracks, FX chains,
  envelopes, routing, and custom crossfades.
- Graceful divergence handling: items that were glued, rendered, time-stretched,
  pitch-shifted, or reversed inside REAPER are detected and flagged cleanly
  without corrupting word-level transcript alignment.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from core_utils import get_app_data_dir, safe_replace
from reaper_launcher import extract_rtvs_clip_id_from_notes, format_rtvs_clip_id_tag

from .exporter import _build_timeline_entries, _speaker_track_name
from .model import (
    CLIP_TYPE_AUDIO,
    CLIP_TYPE_NARRATION,
    CLIP_TYPE_SILENCE,
    MAX_SILENCE_DURATION,
    MIN_SILENCE_DURATION,
    AssemblyClip,
    AssemblyProject,
    _new_clip_id,
    _normalize_path_key,
)
from .trim_engine import ensure_clip_words

logger = logging.getLogger(__name__)

EDITORIAL_SYNC_SCHEMA_VERSION = 1
DEFAULT_SILENCE_GAP_THRESHOLD_SEC = 0.25
_PLAYRATE_TOLERANCE = 0.005
_PITCH_TOLERANCE_SEMITONES = 0.01
_TIME_CHANGE_TOLERANCE_SEC = 0.02
_GLUED_NAME_RE = re.compile(r"(?:[-_ ]glued\b|[-_ ]render(?:ed)?\b|[-_ ]stem\b|[-_ ]freeze\b)", re.IGNORECASE)
_LOSSLESS_SIBLING_EXTS = {".wav", ".flac"}


def _audio_lossless_stem_key(path_str: str) -> str:
    """Return lowercase filename stem for lossless `.wav`/`.flac` paths (for post-conversion sibling matching)."""
    raw = str(path_str or "").strip()
    if not raw:
        return ""
    p = Path(raw)
    if p.suffix.lower() not in _LOSSLESS_SIBLING_EXTS:
        return ""
    return p.stem.lower()


@dataclass
class DivergenceWarning:
    """Describes a REAPER dialogue item that diverged from raw source alignment."""

    rtvs_clip_id: str
    item_name: str
    track_name: str
    timeline_pos: float
    reasons: List[str] = field(default_factory=list)
    message: str = ""


@dataclass
class EditorialReconcileResult:
    """Structured outcome of reconciling a REAPER editorial pull into Story Builder."""

    clips: List[AssemblyClip] = field(default_factory=list)
    matched_count: int = 0
    trimmed_count: int = 0
    split_count: int = 0
    reordered_count: int = 0
    deleted_count: int = 0
    added_count: int = 0
    silence_gaps_added: int = 0
    divergences: List[DivergenceWarning] = field(default_factory=list)
    summary: str = ""


def get_reaper_editorial_push_paths() -> List[Path]:
    """Return primary AppData and temp fallback IPC paths for RTVS -> REAPER dialogue push."""
    paths: List[Path] = []
    try:
        paths.append(get_app_data_dir() / "reaper_ipc" / "rtvs_dialogue_push.json")
    except Exception:
        pass
    try:
        tmp_path = Path(tempfile.gettempdir()) / "rtvs3_dialogue_push.json"
        if tmp_path not in paths:
            paths.append(tmp_path)
    except Exception:
        pass
    return paths


def get_reaper_editorial_pull_paths() -> List[Path]:
    """Return primary AppData and temp fallback IPC paths for REAPER -> RTVS editorial pull."""
    paths: List[Path] = []
    try:
        paths.append(get_app_data_dir() / "reaper_ipc" / "reaper_editorial_pull.json")
    except Exception:
        pass
    try:
        tmp_path = Path(tempfile.gettempdir()) / "rtvs3_reaper_editorial_pull.json"
        if tmp_path not in paths:
            paths.append(tmp_path)
    except Exception:
        pass
    return paths


def build_dialogue_push_payload(
    project: AssemblyProject,
    *,
    base_dir: Optional[Path] = None,
    project_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build a scoped dialogue-only JSON push payload for REAPER Lua ReaScript sync."""
    entries = _build_timeline_entries(project, base_dir=base_dir)
    dialogue_items: List[Dict[str, Any]] = []
    narration_markers: List[Dict[str, Any]] = []

    for entry in entries:
        clip: AssemblyClip = entry["clip"]
        if clip.is_narration_placeholder:
            narration_markers.append(
                {
                    "rtvs_clip_id": clip.id,
                    "timeline_pos": round(float(entry["timeline_start"]), 4),
                    "label": f"NARRATION: {clip.text[:60]}",
                }
            )
            continue
        if not clip.is_audio:
            continue

        resolved = entry["resolved_audio"] or Path(clip.source_audio_abs or clip.source_audio)
        src_str = str(resolved).replace("\\", "/")
        track_name = _speaker_track_name(clip)
        item_name = (
            f"{clip.speaker}: {clip.text[:45]}"
            if clip.speaker
            else (clip.text[:50] or resolved.name)
        )
        notes_tag = format_rtvs_clip_id_tag(clip.id)
        dialogue_items.append(
            {
                "rtvs_clip_id": clip.id,
                "source_file": src_str,
                "source_in": round(float(entry["source_in"]), 4),
                "source_out": round(float(entry["source_out"]), 4),
                "timeline_pos": round(float(entry["timeline_start"]), 4),
                "duration": round(float(entry["duration"]), 4),
                "speaker": clip.speaker,
                "track_name": track_name,
                "track_role": clip.track_role,
                "text": clip.text,
                "item_name": item_name,
                "notes_tag": notes_tag,
            }
        )

    return {
        "schema_version": EDITORIAL_SYNC_SCHEMA_VERSION,
        "direction": "rtvs_to_reaper",
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_title": str(project.title or ""),
        "project_file": str(project_path) if project_path else "",
        "dialogue_items": dialogue_items,
        "narration_markers": narration_markers,
    }


def write_dialogue_push_payload(
    project: AssemblyProject,
    *,
    base_dir: Optional[Path] = None,
    project_path: Optional[Path] = None,
    custom_paths: Optional[Sequence[Path]] = None,
) -> Tuple[Dict[str, Any], List[Path]]:
    """Atomically write the scoped dialogue push payload to the REAPER IPC folder."""
    payload = build_dialogue_push_payload(project, base_dir=base_dir, project_path=project_path)
    targets = list(custom_paths) if custom_paths is not None else get_reaper_editorial_push_paths()
    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    written: List[Path] = []
    for target in targets:
        try:
            target = Path(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = target.with_suffix(target.suffix + ".tmp")
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(serialized)
                fh.flush()
                os.fsync(fh.fileno())
            safe_replace(tmp_path, target)
            written.append(target)
        except Exception as exc:
            logger.debug("Failed to write REAPER dialogue push payload to %s: %s", target, exc)
    return payload, written


def load_editorial_pull_payload(
    custom_paths: Optional[Sequence[Path]] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[Path], str]:
    """Load the newest valid REAPER -> RTVS editorial pull JSON payload from disk."""
    candidates = list(custom_paths) if custom_paths is not None else get_reaper_editorial_pull_paths()
    existing: List[Tuple[float, Path]] = []
    for cand in candidates:
        p = Path(cand)
        try:
            if p.is_file():
                existing.append((p.stat().st_mtime, p))
        except OSError:
            continue

    if not existing:
        return (
            None,
            None,
            "No REAPER editorial pull file was found. Run 'rtvs_reaper_pull_editorial.lua' in REAPER first.",
        )

    existing.sort(key=lambda pair: pair[0], reverse=True)
    last_err = "Invalid REAPER editorial pull payload."
    for _mtime, path in existing:
        try:
            raw = path.read_text(encoding="utf-8-sig")
            data = json.loads(raw)
            if isinstance(data, dict) and isinstance(data.get("dialogue_items"), list):
                return data, path, ""
            last_err = f"Pull file {path.name} is missing a valid 'dialogue_items' list."
        except Exception as exc:
            last_err = f"Could not parse {path.name}: {exc}"
    return None, None, last_err


def _detect_item_divergences(
    raw_item: Dict[str, Any],
    orig_clip: Optional[AssemblyClip],
    base_dir: Optional[Path],
) -> List[str]:
    """Detect REAPER edits that break 1:1 raw source timestamp alignment."""
    reasons: List[str] = []

    try:
        playrate = float(raw_item.get("playrate", 1.0) or 1.0)
    except (TypeError, ValueError):
        playrate = 1.0
    if abs(playrate - 1.0) > _PLAYRATE_TOLERANCE:
        reasons.append("time_stretched")

    try:
        stretch_count = int(raw_item.get("stretch_marker_count", 0) or 0)
    except (TypeError, ValueError):
        stretch_count = 0
    if stretch_count > 0 and "time_stretched" not in reasons:
        reasons.append("time_stretched")

    try:
        pitch = float(raw_item.get("pitch_semitones", 0.0) or 0.0)
    except (TypeError, ValueError):
        pitch = 0.0
    if abs(pitch) > _PITCH_TOLERANCE_SEMITONES:
        reasons.append("pitch_shifted")

    if bool(raw_item.get("is_reversed", False)):
        reasons.append("reversed")

    src_file = str(raw_item.get("source_file") or "").strip()
    is_glued = bool(raw_item.get("is_glued", False))
    if not is_glued and src_file and _GLUED_NAME_RE.search(Path(src_file).name):
        is_glued = True

    if not is_glued and orig_clip is not None and src_file:
        orig_resolved = orig_clip.resolve_audio_path(base_dir=base_dir)
        orig_candidates = {
            _normalize_path_key(str(orig_resolved)) if orig_resolved else "",
            _normalize_path_key(orig_clip.source_audio_abs),
            _normalize_path_key(orig_clip.source_audio),
        }
        orig_candidates.discard("")
        pulled_key = _normalize_path_key(src_file)
        if orig_candidates and pulled_key and pulled_key not in orig_candidates:
            # Also allow same basename in a relocated folder or lossless WAV<->FLAC sibling without flagging glue
            orig_names = {Path(p).name.lower() for p in orig_candidates if p}
            pulled_stem = _audio_lossless_stem_key(src_file)
            orig_stems = {_audio_lossless_stem_key(p) for p in orig_candidates if p}
            orig_stems.discard("")
            if Path(src_file).name.lower() not in orig_names and not (pulled_stem and pulled_stem in orig_stems):
                is_glued = True

    if is_glued:
        reasons.append("glued_or_rendered")

    if not src_file and orig_clip is None:
        reasons.append("missing_source")

    return reasons


def _recover_transcript_for_range(
    orig_clip: Optional[AssemblyClip],
    source_project_path: Optional[Path],
    new_start: float,
    new_end: float,
    *,
    project_cache: Dict[str, Optional[Dict[str, Any]]],
) -> Tuple[str, List[Dict[str, Any]], str]:
    """Re-sync spoken text, word timestamps, and speaker label to `[new_start, new_end]` in source time."""
    base_words: List[Dict[str, Any]] = []
    base_text = ""
    base_speaker = ""
    if orig_clip is not None:
        base_words = list(orig_clip.words) if orig_clip.words else ensure_clip_words(orig_clip)
        base_text = orig_clip.text
        base_speaker = str(orig_clip.speaker or "").strip()

    needs_project_lookup = not base_words
    if base_words:
        first_w = float(base_words[0].get("start", 0.0) or 0.0)
        last_w = float(base_words[-1].get("end", 0.0) or 0.0)
        if new_start < first_w - _TIME_CHANGE_TOLERANCE_SEC or new_end > last_w + _TIME_CHANGE_TOLERANCE_SEC:
            needs_project_lookup = True

    if needs_project_lookup and source_project_path is not None and source_project_path.exists():
        cache_key = _normalize_path_key(str(source_project_path))
        if cache_key not in project_cache:
            try:
                from prs_shared import read_rtvs_project_file

                data = read_rtvs_project_file(source_project_path)
                if isinstance(data, dict):
                    project_cache[cache_key] = data
            except Exception:
                pass
        proj_data = project_cache.get(cache_key)
        if isinstance(proj_data, dict) and proj_data.get("transcript"):
            try:
                from .source_bin import extract_transcript_snippet

                snippet, rec_spk, rec_words = extract_transcript_snippet(
                    proj_data["transcript"], new_start, new_end
                )
                if rec_words:
                    return (
                        snippet or " ".join(w["word"] for w in rec_words),
                        rec_words,
                        str(rec_spk or "").strip(),
                    )
            except Exception:
                pass

    if base_words:
        kept = [
            dict(w)
            for w in base_words
            if new_start
            <= 0.5 * (float(w.get("start", 0.0) or 0.0) + float(w.get("end", 0.0) or 0.0))
            <= new_end
        ]
        if kept:
            return (" ".join(w["word"] for w in kept), kept, base_speaker)

    return base_text, base_words, base_speaker


def _find_best_overlapping_clip(
    candidates: Sequence[AssemblyClip],
    start_sec: float,
    end_sec: float,
) -> Tuple[Optional[AssemblyClip], bool]:
    """Return `(best_clip, has_time_overlap)` for candidates sharing a source audio file."""
    if not candidates:
        return None, False
    best_overlap = 0.0
    best_clip: Optional[AssemblyClip] = None
    for cand in candidates:
        ov = min(end_sec, cand.effective_end) - max(start_sec, cand.effective_start)
        if ov > best_overlap:
            best_overlap = ov
            best_clip = cand
    if best_clip is not None and best_overlap > 0.0:
        return best_clip, True
    return candidates[0], False


def _count_reordered_ids(original_order: Sequence[str], new_order: Sequence[str]) -> int:
    """Count surviving clip IDs whose relative sequence changed vs. original_order."""
    new_set = set(new_order)
    orig_filtered = [cid for cid in original_order if cid in new_set]
    orig_index = {cid: idx for idx, cid in enumerate(orig_filtered)}
    seen: set[str] = set()
    dedup_new: List[str] = []
    for cid in new_order:
        if cid in orig_index and cid not in seen:
            seen.add(cid)
            dedup_new.append(cid)
    if len(dedup_new) != len(orig_filtered):
        return 0
    return sum(1 for idx, cid in enumerate(dedup_new) if orig_index[cid] != idx)


def _format_divergence_note(reasons: Sequence[str]) -> str:
    labels = {
        "glued_or_rendered": "glued/rendered in REAPER",
        "time_stretched": "time-stretched in REAPER",
        "pitch_shifted": "pitch-shifted in REAPER",
        "reversed": "reversed in REAPER",
        "missing_source": "missing source audio path",
    }
    return ", ".join(labels.get(r, r) for r in reasons)


def reconcile_reaper_editorial_pull(
    project: AssemblyProject,
    pull_payload: Dict[str, Any],
    *,
    base_dir: Optional[Path] = None,
    silence_gap_threshold_sec: float = DEFAULT_SILENCE_GAP_THRESHOLD_SEC,
    project_cache: Optional[Dict[str, Optional[Dict[str, Any]]]] = None,
) -> EditorialReconcileResult:
    """Reconcile a scoped REAPER editorial pull into a new Story Builder clip list.

    - Only processes RTVS-managed dialogue items (by `rtvs_clip_id` or known project source audio).
    - Imports trims, splits, reorders, deletions, and silence gaps.
    - Re-syncs transcript text/words to original source timestamps.
    - Flags glued, time-stretched, pitch-shifted, or reversed items gracefully without
      corrupting existing word-level alignment.
    - Preserves Story Builder narration placeholder cards.
    """
    raw_items = pull_payload.get("dialogue_items")
    if not isinstance(raw_items, list):
        return EditorialReconcileResult(
            clips=list(project.clips),
            summary="Pull payload contained no dialogue items.",
        )

    orig_audio_by_id: Dict[str, AssemblyClip] = {}
    orig_audio_order: List[str] = []
    known_audio_keys: Dict[str, AssemblyClip] = {}
    known_audio_clips_by_key: Dict[str, List[AssemblyClip]] = {}
    known_audio_clips_by_stem: Dict[str, List[AssemblyClip]] = {}
    source_project_by_audio: Dict[str, Path] = {}
    source_project_by_stem: Dict[str, Path] = {}

    for src in project.sources:
        audio_p = src.resolve_audio_path(base_dir=base_dir)
        proj_p = src.resolve_project_path(base_dir=base_dir)
        if audio_p and proj_p:
            source_project_by_audio[_normalize_path_key(str(audio_p))] = proj_p
            st = _audio_lossless_stem_key(str(audio_p))
            if st:
                source_project_by_stem.setdefault(st, proj_p)

    # Record narration placeholders, section dividers & soft-cut clips anchored to the audio clip immediately following them
    narration_before_anchor: Dict[Optional[str], List[AssemblyClip]] = {}
    pending_narrations: List[AssemblyClip] = []
    for clip in project.clips:
        if clip.is_narration_placeholder or getattr(clip, "is_soft_cut", False) or getattr(clip, "is_section_divider", False):
            pending_narrations.append(clip)
        elif clip.is_audio:
            orig_audio_by_id[clip.id] = clip
            orig_audio_order.append(clip.id)
            if pending_narrations:
                narration_before_anchor.setdefault(clip.id, []).extend(pending_narrations)
                pending_narrations = []
            resolved_a = clip.resolve_audio_path(base_dir=base_dir)
            for candidate in (str(resolved_a) if resolved_a else "", clip.source_audio_abs, clip.source_audio):
                key = _normalize_path_key(candidate)
                if key:
                    known_audio_keys.setdefault(key, clip)
                    known_audio_clips_by_key.setdefault(key, []).append(clip)
                    proj_p = clip.resolve_project_path(base_dir=base_dir)
                    if proj_p is not None:
                        source_project_by_audio.setdefault(key, proj_p)
                stem_key = _audio_lossless_stem_key(candidate)
                if stem_key:
                    known_audio_clips_by_stem.setdefault(stem_key, []).append(clip)
                    proj_p = clip.resolve_project_path(base_dir=base_dir)
                    if proj_p is not None:
                        source_project_by_stem.setdefault(stem_key, proj_p)
    if pending_narrations:
        narration_before_anchor.setdefault(None, []).extend(pending_narrations)

    # Filter strictly to scoped dialogue items (tagged with rtvs_clip_id or matching known source audio)
    scoped_items: List[Dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        clip_id = str(item.get("rtvs_clip_id") or "").strip()
        if not clip_id and item.get("notes"):
            clip_id = extract_rtvs_clip_id_from_notes(str(item.get("notes") or ""))
        src_file = str(item.get("source_file") or "").strip()
        src_key = _normalize_path_key(src_file)
        src_stem = _audio_lossless_stem_key(src_file)
        if not clip_id and src_key not in known_audio_keys and src_stem not in known_audio_clips_by_stem:
            continue
        normalized = dict(item)
        normalized["_resolved_clip_id"] = clip_id
        scoped_items.append(normalized)

    scoped_items.sort(
        key=lambda it: (
            float(it.get("timeline_pos", 0.0) or 0.0),
            int(it.get("track_index", 0) or 0),
            float(it.get("source_in", 0.0) or 0.0),
        )
    )

    reconciled: List[AssemblyClip] = []
    divergences: List[DivergenceWarning] = []
    project_cache = project_cache if project_cache is not None else {}
    seen_clip_ids: Dict[str, int] = {}
    pulled_orig_order: List[str] = []
    emitted_narrations: set[str] = set()

    matched_count = 0
    trimmed_count = 0
    split_count = 0
    added_count = 0
    silence_gaps_added = 0
    prev_timeline_end: Optional[float] = None

    for item in scoped_items:
        clip_id = str(item.get("_resolved_clip_id") or "").strip()
        src_file = str(item.get("source_file") or "").strip()
        src_key = _normalize_path_key(src_file)
        src_stem = _audio_lossless_stem_key(src_file)
        timeline_pos = max(0.0, float(item.get("timeline_pos", 0.0) or 0.0))
        duration = max(0.05, float(item.get("duration", 0.0) or 0.0))
        source_in = max(0.0, float(item.get("source_in", 0.0) or 0.0))
        raw_source_out = item.get("source_out")
        if raw_source_out is not None:
            source_out = max(source_in + 0.05, float(raw_source_out))
        else:
            source_out = source_in + duration

        exact_orig_clip = orig_audio_by_id.get(clip_id) if clip_id else None
        source_template_clip: Optional[AssemblyClip] = None
        has_time_overlap = False
        if exact_orig_clip is None:
            key_candidates = known_audio_clips_by_key.get(src_key) if src_key else None
            if key_candidates:
                source_template_clip, has_time_overlap = _find_best_overlapping_clip(
                    key_candidates, source_in, source_out
                )
            elif src_stem:
                stem_candidates = known_audio_clips_by_stem.get(src_stem) or []
                if stem_candidates:
                    source_template_clip, has_time_overlap = _find_best_overlapping_clip(
                        stem_candidates, source_in, source_out
                    )
        orig_clip = exact_orig_clip or source_template_clip

        # Preserve anchored narration cards right before their original audio clip
        narr_dur_before = 0.0
        if clip_id and clip_id in narration_before_anchor and clip_id not in emitted_narrations:
            narr_list = narration_before_anchor[clip_id]
            reconciled.extend(narr_list)
            emitted_narrations.add(clip_id)
            narr_dur_before = sum(
                max(0.0, float(n.duration(narration_wpm=getattr(project, "narration_wpm", 150))))
                for n in narr_list
            )

        # Insert silence gap(s) when REAPER editorial cut leaves intentional space.
        # When the gap in REAPER is large enough to include the exported narration
        # placeholder duration, subtract it so editorial pull does not duplicate
        # narration placeholder gaps as Silence clips.
        if prev_timeline_end is not None:
            raw_gap = timeline_pos - prev_timeline_end
            gap = (raw_gap - narr_dur_before) if (narr_dur_before > 0.0 and raw_gap >= narr_dur_before - 0.15) else raw_gap
            min_gap = max(MIN_SILENCE_DURATION, float(silence_gap_threshold_sec))
            if gap >= min_gap:
                remaining_gap = round(gap, 3)
                while remaining_gap >= MIN_SILENCE_DURATION:
                    chunk = min(float(MAX_SILENCE_DURATION), remaining_gap)
                    reconciled.append(AssemblyClip.make_silence(round(chunk, 3)))
                    silence_gaps_added += 1
                    remaining_gap = round(remaining_gap - chunk, 3)

        occurrence = seen_clip_ids.get(clip_id, 0) if clip_id else 0
        if clip_id:
            seen_clip_ids[clip_id] = occurrence + 1

        is_split_child = bool(clip_id and orig_clip is not None and clip_id in orig_audio_by_id and occurrence > 0)
        if clip_id and clip_id in orig_audio_by_id:
            if occurrence == 0:
                matched_count += 1
                pulled_orig_order.append(clip_id)
            else:
                split_count += 1
        else:
            added_count += 1

        reasons = _detect_item_divergences(item, orig_clip, base_dir)
        item_name = str(item.get("item_name") or (orig_clip.speaker if orig_clip else "") or "Dialogue Item")
        track_name = str(item.get("track_name") or (orig_clip.speaker if orig_clip else ""))

        if reasons:
            reason_text = _format_divergence_note(reasons)
            divergences.append(
                DivergenceWarning(
                    rtvs_clip_id=clip_id or "(untagged)",
                    item_name=item_name,
                    track_name=track_name,
                    timeline_pos=round(timeline_pos, 3),
                    reasons=reasons,
                    message=f"{item_name} @ {timeline_pos:.2f}s: {reason_text} (kept original transcript alignment).",
                )
            )
            if orig_clip is not None:
                preserved_notes = orig_clip.notes if exact_orig_clip is not None else ""
                flag_tag = f"[REAPER sync note: {reason_text}]"
                if flag_tag not in preserved_notes:
                    preserved_notes = f"{preserved_notes}\n{flag_tag}".strip()
                keep_start = orig_clip.effective_start
                keep_end = orig_clip.effective_end
                reconciled.append(
                    AssemblyClip(
                        id=_new_clip_id() if is_split_child else orig_clip.id,
                        clip_type=CLIP_TYPE_AUDIO,
                        source_audio=orig_clip.source_audio,
                        source_audio_abs=orig_clip.source_audio_abs,
                        source_project=orig_clip.source_project,
                        source_project_abs=orig_clip.source_project_abs,
                        start=keep_start,
                        end=keep_end,
                        speaker=orig_clip.speaker,
                        text=orig_clip.text,
                        words=list(orig_clip.words),
                        track_role=orig_clip.track_role,
                        pad_in=0.0,
                        pad_out=0.0,
                        fade_in=float(getattr(orig_clip, "fade_in", 0.0) or 0.0) if not is_split_child else 0.0,
                        fade_out=float(getattr(orig_clip, "fade_out", 0.0) or 0.0),
                        fade_curve=str(getattr(orig_clip, "fade_curve", "linear") or "linear"),
                        is_muted=bool(getattr(orig_clip, "is_muted", False)),
                        notes=preserved_notes,
                        comments=list(orig_clip.comments) if (exact_orig_clip is not None and not is_split_child) else [],
                        formatting=list(orig_clip.formatting) if (exact_orig_clip is not None and not is_split_child) else [],
                    )
                )
            prev_timeline_end = max(prev_timeline_end or 0.0, timeline_pos + duration)
            continue

        # Standard non-diverged dialogue item: apply trims & re-sync transcript text
        if orig_clip is not None and not is_split_child:
            if (
                abs(source_in - orig_clip.effective_start) > _TIME_CHANGE_TOLERANCE_SEC
                or abs(source_out - orig_clip.effective_end) > _TIME_CHANGE_TOLERANCE_SEC
            ):
                trimmed_count += 1

        src_proj_path = (
            orig_clip.resolve_project_path(base_dir=base_dir)
            if orig_clip is not None
            else (source_project_by_audio.get(src_key) or source_project_by_stem.get(src_stem))
        )
        new_text, new_words, rec_speaker = _recover_transcript_for_range(
            orig_clip if (exact_orig_clip is not None or has_time_overlap) else None,
            src_proj_path,
            source_in,
            source_out,
            project_cache=project_cache,
        )

        new_clip_id = (
            _new_clip_id()
            if (is_split_child or not clip_id or clip_id not in orig_audio_by_id)
            else clip_id
        )
        raw_item_spk = str(item.get("speaker") or "").strip()
        raw_track_spk = str(track_name or "").strip()
        is_non_story_track = raw_track_spk.lower() in {"non-story audio", "audio / music", "nat sound"}
        if exact_orig_clip is not None:
            speaker_name = exact_orig_clip.speaker
            clip_track_role = exact_orig_clip.track_role
        elif has_time_overlap and orig_clip is not None:
            speaker_name = orig_clip.speaker or raw_item_spk or rec_speaker or (
                "Audio / Music" if is_non_story_track else raw_track_spk
            )
            clip_track_role = orig_clip.track_role
        else:
            speaker_name = raw_item_spk or rec_speaker or (
                "Audio / Music" if is_non_story_track else raw_track_spk
            )
            clip_track_role = "Nat Sound" if is_non_story_track else str(item.get("track_role") or "Interview")
        prev_reconciled = reconciled[-1] if reconciled else None
        is_inline_split = bool(
            is_split_child
            and prev_reconciled is not None
            and getattr(prev_reconciled, "clip_type", "") == CLIP_TYPE_AUDIO
            and str(getattr(prev_reconciled, "speaker", "") or "").strip() == speaker_name
        )
        reconciled.append(
            AssemblyClip(
                id=new_clip_id,
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=orig_clip.source_audio if orig_clip is not None else src_file,
                source_audio_abs=orig_clip.source_audio_abs if orig_clip is not None else src_file,
                source_project=orig_clip.source_project if orig_clip is not None else (str(src_proj_path) if src_proj_path else ""),
                source_project_abs=orig_clip.source_project_abs if orig_clip is not None else (str(src_proj_path) if src_proj_path else ""),
                start=round(source_in, 4),
                end=round(source_out, 4),
                speaker=speaker_name,
                text=new_text,
                words=new_words,
                track_role=clip_track_role,
                pad_in=0.0,
                pad_out=0.0,
                fade_in=float(getattr(orig_clip, "fade_in", 0.0) or 0.0) if (orig_clip is not None and not is_split_child) else 0.0,
                fade_out=float(getattr(orig_clip, "fade_out", 0.0) or 0.0) if orig_clip is not None else 0.0,
                fade_curve=str(getattr(orig_clip, "fade_curve", "linear") or "linear") if orig_clip is not None else "linear",
                is_muted=bool(getattr(orig_clip, "is_muted", False)) if orig_clip is not None else False,
                inline_continuation=is_inline_split,
                notes=exact_orig_clip.notes if exact_orig_clip is not None else "",
                comments=list(exact_orig_clip.comments) if (exact_orig_clip is not None and not is_split_child) else [],
                formatting=list(exact_orig_clip.formatting) if (exact_orig_clip is not None and not is_split_child) else [],
            )
        )
        prev_timeline_end = max(prev_timeline_end or 0.0, timeline_pos + duration)

    # Preserve any narration cards whose anchor clip was deleted, plus trailing narrations
    for anchor_id, cards in narration_before_anchor.items():
        if anchor_id is None or anchor_id not in emitted_narrations:
            reconciled.extend(cards)

    surviving_ids = set(pulled_orig_order)
    deleted_count = sum(1 for cid in orig_audio_order if cid not in surviving_ids)
    reordered_count = _count_reordered_ids(orig_audio_order, pulled_orig_order)

    parts: List[str] = [
        f"Matched {matched_count} clip(s)",
        f"{trimmed_count} trimmed",
        f"{split_count} split",
        f"{reordered_count} reordered",
        f"{deleted_count} removed",
    ]
    if added_count:
        parts.append(f"{added_count} added")
    if silence_gaps_added:
        parts.append(f"{silence_gaps_added} silence gap(s)")
    if divergences:
        parts.append(f"{len(divergences)} divergence warning(s)")

    return EditorialReconcileResult(
        clips=reconciled,
        matched_count=matched_count,
        trimmed_count=trimmed_count,
        split_count=split_count,
        reordered_count=reordered_count,
        deleted_count=deleted_count,
        added_count=added_count,
        silence_gaps_added=silence_gaps_added,
        divergences=divergences,
        summary=", ".join(parts) + ".",
    )


# ---------------------------------------------------------------------------
# Live Playhead & Script Companion Sync (Read-Only Cursor Mirroring)
# ---------------------------------------------------------------------------

def get_reaper_live_playhead_paths() -> List[Path]:
    """Return IPC paths for REAPER -> RTVS live playhead/selection snapshots."""
    paths: List[Path] = []
    try:
        paths.append(get_app_data_dir() / "reaper_ipc" / "reaper_live_playhead.json")
    except Exception:
        pass
    try:
        tmp_path = Path(tempfile.gettempdir()) / "rtvs3_reaper_live_playhead.json"
        if tmp_path not in paths:
            paths.append(tmp_path)
    except Exception:
        pass
    return paths


def get_reaper_seek_command_paths() -> List[Path]:
    """Return IPC paths for RTVS -> REAPER edit-cursor seek commands."""
    paths: List[Path] = []
    try:
        paths.append(get_app_data_dir() / "reaper_ipc" / "rtvs_reaper_seek_cmd.json")
    except Exception:
        pass
    try:
        tmp_path = Path(tempfile.gettempdir()) / "rtvs3_reaper_seek_cmd.json"
        if tmp_path not in paths:
            paths.append(tmp_path)
    except Exception:
        pass
    return paths


def write_reaper_seek_command(
    timeline_pos: float,
    *,
    clip_id: str = "",
    source_sec: Optional[float] = None,
    seq: Optional[int] = None,
    custom_paths: Optional[Sequence[Path]] = None,
) -> Tuple[Dict[str, Any], List[Path]]:
    """Atomically emit a read-only cursor seek command from RTVS to REAPER."""
    cmd_seq = int(seq) if seq is not None else int(time.time() * 1000)
    payload: Dict[str, Any] = {
        "schema_version": EDITORIAL_SYNC_SCHEMA_VERSION,
        "seq": cmd_seq,
        "timeline_pos": round(max(0.0, float(timeline_pos or 0.0)), 4),
        "rtvs_clip_id": str(clip_id or "").strip(),
    }
    if source_sec is not None:
        payload["source_sec"] = round(max(0.0, float(source_sec)), 4)

    targets = list(custom_paths) if custom_paths is not None else get_reaper_seek_command_paths()
    serialized = json.dumps(payload, ensure_ascii=False)
    written: List[Path] = []
    for target in targets:
        try:
            target = Path(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = target.with_suffix(target.suffix + ".tmp")
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(serialized)
                fh.flush()
                os.fsync(fh.fileno())
            safe_replace(tmp_path, target)
            written.append(target)
        except Exception as exc:
            logger.debug("Failed to write REAPER seek command to %s: %s", target, exc)
    return payload, written


def load_reaper_live_playhead(
    custom_paths: Optional[Sequence[Path]] = None,
    *,
    max_age_sec: Optional[float] = None,
    since_mtime: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Load the newest REAPER live playhead snapshot, or None if unavailable/stale/unchanged."""
    candidates = list(custom_paths) if custom_paths is not None else get_reaper_live_playhead_paths()
    existing: List[Tuple[float, Path]] = []
    now = time.time()
    for cand in candidates:
        p = Path(cand)
        try:
            if p.is_file():
                mtime = p.stat().st_mtime
                if max_age_sec is not None and (now - mtime) > float(max_age_sec):
                    continue
                existing.append((mtime, p))
        except OSError:
            continue

    if not existing:
        return None

    existing.sort(key=lambda pair: pair[0], reverse=True)
    if since_mtime is not None and existing[0][0] <= float(since_mtime):
        return None
    for mtime, path in existing:
        try:
            raw = path.read_text(encoding="utf-8-sig")
            data = json.loads(raw)
            if isinstance(data, dict) and ("play_position" in data or "edit_cursor" in data):
                data["_mtime"] = mtime
                return data
        except Exception:
            continue
    return None


def resolve_live_playhead_target(
    project: AssemblyProject,
    playhead_payload: Dict[str, Any],
    preview_offsets: Optional[Sequence[Dict[str, Any]]] = None,
) -> Optional[Tuple[str, float, float]]:
    """Map a REAPER live playhead payload to `(clip_id, source_sec, timeline_sec)` without mutating state."""
    if not isinstance(playhead_payload, dict):
        return None

    is_playing = bool(playhead_payload.get("is_playing", False))
    try:
        play_pos = float(playhead_payload.get("play_position", 0.0) or 0.0)
    except (TypeError, ValueError):
        play_pos = 0.0
    try:
        edit_pos = float(playhead_payload.get("edit_cursor", 0.0) or 0.0)
    except (TypeError, ValueError):
        edit_pos = 0.0
    active_timeline_pos = max(0.0, play_pos if is_playing else edit_pos)

    clips_by_id = {c.id: c for c in project.clips if c.is_audio}
    offsets_by_id: Dict[str, Dict[str, Any]] = {}
    if preview_offsets:
        for off in preview_offsets:
            cid = str(off.get("clip_id") or "")
            if cid:
                offsets_by_id[cid] = off

    # 1. Exact RTVS clip ID + source time from REAPER (most accurate even if item moved in REAPER)
    active_cid = str(playhead_payload.get("active_clip_id") or "").strip()
    if active_cid and active_cid in clips_by_id:
        clip = clips_by_id[active_cid]
        raw_src = playhead_payload.get("active_source_sec")
        if raw_src is not None:
            try:
                src_sec = max(clip.effective_start, min(clip.effective_end, float(raw_src)))
                mapped_tl = active_timeline_pos
                off = offsets_by_id.get(active_cid)
                if off is not None:
                    off_start = float(off.get("timeline_start", off.get("preview_start", 0.0)) or 0.0)
                    mapped_tl = off_start + max(0.0, src_sec - clip.effective_start)
                return (active_cid, round(src_sec, 4), round(mapped_tl, 4))
            except (TypeError, ValueError):
                pass

    # 2. Fallback: map REAPER timeline position against Story Builder preview offsets
    if preview_offsets:
        for off in preview_offsets:
            cid = str(off.get("clip_id") or "")
            if not cid or cid not in clips_by_id:
                continue
            ps = float(off.get("timeline_start", off.get("preview_start", 0.0)) or 0.0)
            pe = float(off.get("timeline_end", off.get("preview_end", ps)) or ps)
            if ps - 0.05 <= active_timeline_pos <= pe + 0.05:
                clip = clips_by_id[cid]
                rel = max(0.0, min(pe - ps, active_timeline_pos - ps))
                src_sec = min(clip.effective_end, clip.effective_start + rel)
                return (cid, round(src_sec, 4), round(active_timeline_pos, 4))

    # 3. Fallback when preview hasn't rendered yet: pure in-memory logical timeline (zero filesystem stat)
    cursor_sec = 0.0
    for clip in project.clips:
        if getattr(clip, "is_soft_cut", False):
            continue
        dur = max(0.0, float(clip.duration(project.narration_wpm)))
        ts = cursor_sec
        te = ts + dur
        cursor_sec = te
        if not clip.is_audio or dur <= 0.0:
            continue
        if ts - 0.05 <= active_timeline_pos <= te + 0.05:
            rel = max(0.0, min(dur, active_timeline_pos - ts))
            src_sec = min(clip.effective_end, clip.effective_start + rel)
            return (clip.id, round(src_sec, 4), round(active_timeline_pos, 4))

    return None


_VERSION_SUFFIX_RE = re.compile(r"^(.*?)_v(\d+)$", re.IGNORECASE)


def build_next_version_project_path(project_file: str | Path) -> Path:
    """Return the next non-existing versioned `.rtvs` path (`_v2`, `_v3`, ...) next to `project_file`."""
    p = Path(project_file).expanduser().resolve()
    suffix = p.suffix or ".rtvs"
    stem = p.stem
    m = _VERSION_SUFFIX_RE.match(stem)
    if m:
        base_stem = m.group(1)
        next_num = int(m.group(2)) + 1
    else:
        base_stem = stem
        next_num = 2

    candidate = p.with_name(f"{base_stem}_v{next_num}{suffix}")
    while candidate.exists() or candidate == p:
        next_num += 1
        candidate = p.with_name(f"{base_stem}_v{next_num}{suffix}")
    return candidate


def has_matching_reaper_clip_ids(
    project: AssemblyProject,
    pull_payload: Dict[str, Any],
    *,
    base_dir: Optional[Path] = None,
) -> bool:
    """Return True if `pull_payload` matches `project` by RTVS clip ID or shared source audio (including WAV<->FLAC siblings)."""
    if project is None or not isinstance(pull_payload, dict):
        return False
    audio_clips = [
        c
        for c in (project.clips or [])
        if getattr(c, "is_audio", False) or getattr(c, "clip_type", "") == CLIP_TYPE_AUDIO
    ]
    if not audio_clips:
        return False
    proj_ids = {str(c.id).strip() for c in audio_clips if c.id}
    proj_audio_keys: set[str] = set()
    proj_audio_stems: set[str] = set()
    for c in audio_clips:
        resolved_a = c.resolve_audio_path(base_dir=base_dir)
        for cand in (str(resolved_a) if resolved_a else "", c.source_audio_abs, c.source_audio):
            k = _normalize_path_key(cand)
            if k:
                proj_audio_keys.add(k)
            st = _audio_lossless_stem_key(cand)
            if st:
                proj_audio_stems.add(st)

    for item in pull_payload.get("dialogue_items") or []:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("rtvs_clip_id") or "").strip()
        if cid and cid in proj_ids:
            return True
        src_file = str(item.get("source_file") or "").strip()
        if src_file:
            if _normalize_path_key(src_file) in proj_audio_keys:
                return True
            st = _audio_lossless_stem_key(src_file)
            if st and st in proj_audio_stems:
                return True
    return False


def get_newest_editorial_pull_mtime() -> float:
    """Return the newest mtime across candidate `reaper_editorial_pull.json` files, or 0.0."""
    best = 0.0
    for p in get_reaper_editorial_pull_paths():
        try:
            if p.is_file():
                mt = float(p.stat().st_mtime)
                if mt > best:
                    best = mt
        except OSError:
            continue
    return best


