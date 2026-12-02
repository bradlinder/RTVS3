"""assembly/silence_ops.py — Headless Story Builder Silence Insert, Replace & Resize Engine.

100% headless engine module (zero Qt GUI dependencies) implementing:
- Compact silence duration & script marker formatting
- Inserting silence at any timeline timestamp (auto-splitting clips when inside a clip)
- Replacing a highlighted timeline range or clip with exact-duration silence
- Edge-drag resizing of silence blocks on the timeline
- Anchor-preserving re-interleaving of hidden silence clips when silence markers are toggled off
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import (
    DEFAULT_NARRATION_WPM,
    DEFAULT_SILENCE_DURATION,
    MAX_SILENCE_DURATION,
    MIN_SILENCE_DURATION,
    AssemblyClip,
)
from .trim_engine import cut_time_range_from_clips, split_clip_at_timeline_time


def format_silence_duration(seconds: float) -> str:
    """Format a silence duration compactly (e.g. '0.25s', '0.5s', '1s', '1.35s')."""
    val = round(max(MIN_SILENCE_DURATION, float(seconds or DEFAULT_SILENCE_DURATION)), 2)
    text = f"{val:.2f}".rstrip("0").rstrip(".")
    return f"{text}s"


def format_silence_marker(seconds: float) -> str:
    """Return the inline Script Editor marker string for a silence block."""
    return f"[{format_silence_duration(seconds)} silence]"


def insert_silence_at_timeline_time(
    clips: Sequence[AssemblyClip],
    preview_offsets: Sequence[Dict[str, Any]],
    insert_time_sec: float,
    duration_sec: float = DEFAULT_SILENCE_DURATION,
) -> List[AssemblyClip]:
    """Insert a silence clip of `duration_sec` at `insert_time_sec` on the preview timeline.

    - If `insert_time_sec` lands strictly inside an audio clip, splits that clip
      and places the silence directly between the left and right halves.
    - If `insert_time_sec` lands at/before the first playable clip, prepends it.
    - If `insert_time_sec` lands at/after the last playable clip, appends it.
    - Otherwise inserts at the nearest clip boundary.
    """
    dur = round(max(MIN_SILENCE_DURATION, min(MAX_SILENCE_DURATION, float(duration_sec or DEFAULT_SILENCE_DURATION))), 3)
    silence_clip = AssemblyClip.make_silence(dur)
    t_ins = max(0.0, float(insert_time_sec or 0.0))

    if not clips or not preview_offsets:
        return list(clips) + [silence_clip]

    offset_map: Dict[str, Tuple[float, float]] = {
        str(o["clip_id"]): (float(o["timeline_start"]), float(o["timeline_end"]))
        for o in preview_offsets
        if isinstance(o, dict) and o.get("clip_id")
    }

    # Case 1: strictly inside an audio clip -> split and insert between the two halves
    for idx, cl in enumerate(clips):
        if cl.id not in offset_map:
            continue
        tl_s, tl_e = offset_map[cl.id]
        if cl.is_audio and (tl_s + 0.05 <= t_ins <= tl_e - 0.05):
            split_list = split_clip_at_timeline_time(clips, preview_offsets, t_ins)
            if len(split_list) == len(clips) + 1:
                return split_list[: idx + 1] + [silence_clip] + split_list[idx + 1 :]
        elif cl.is_silence and (tl_s + 0.05 <= t_ins <= tl_e - 0.05):
            left_d = round(max(MIN_SILENCE_DURATION, t_ins - tl_s), 3)
            right_d = round(max(MIN_SILENCE_DURATION, tl_e - t_ins), 3)
            return (
                list(clips[:idx])
                + [AssemblyClip.make_silence(left_d), silence_clip, AssemblyClip.make_silence(right_d)]
                + list(clips[idx + 1 :])
            )

    # Case 2: boundary insertion — place before the first playable clip whose start >= t_ins - 0.06
    for idx, cl in enumerate(clips):
        if cl.id not in offset_map:
            continue
        tl_s, tl_e = offset_map[cl.id]
        if t_ins <= tl_s + 0.06:
            return list(clips[:idx]) + [silence_clip] + list(clips[idx:])
        if t_ins < tl_e - 0.06:
            return list(clips[: idx + 1]) + [silence_clip] + list(clips[idx + 1 :])

    return list(clips) + [silence_clip]


def replace_time_range_with_silence(
    clips: Sequence[AssemblyClip],
    preview_offsets: Sequence[Dict[str, Any]],
    sel_start: float,
    sel_end: float,
) -> List[AssemblyClip]:
    """Replace `[sel_start, sel_end]` on the preview timeline with an exact-duration silence clip."""
    c_start = max(0.0, float(sel_start or 0.0))
    c_end = max(c_start, float(sel_end or c_start))
    span = round(c_end - c_start, 3)
    if span < MIN_SILENCE_DURATION or not preview_offsets:
        return list(clips)

    offset_map: Dict[str, Tuple[float, float]] = {
        str(o["clip_id"]): (float(o["timeline_start"]), float(o["timeline_end"]))
        for o in preview_offsets
        if isinstance(o, dict) and o.get("clip_id")
    }

    silence_clip = AssemblyClip.make_silence(span)
    out: List[AssemblyClip] = []
    inserted = False

    for clip in clips:
        if clip.id not in offset_map:
            out.append(clip)
            continue
        tl_s, tl_e = offset_map[clip.id]
        if c_end <= tl_s + 0.01:
            if not inserted:
                out.append(silence_clip)
                inserted = True
            out.append(clip)
            continue
        if c_start >= tl_e - 0.01:
            out.append(clip)
            continue

        # Overlapping clip: trim this single clip via cut_time_range_from_clips
        pieces = cut_time_range_from_clips([clip], [{"clip_id": clip.id, "timeline_start": tl_s, "timeline_end": tl_e}], c_start, c_end)
        if not pieces:
            # Fully covered by selection
            if not inserted:
                out.append(silence_clip)
                inserted = True
            continue

        if len(pieces) == 2:
            # Split cleanly in the middle -> place silence between the two halves
            out.append(pieces[0])
            if not inserted:
                out.append(silence_clip)
                inserted = True
            out.append(pieces[1])
            continue

        # Single remaining piece: determine whether it belongs before or after the cut
        if c_start <= tl_s + 0.15:
            # Head was cut -> silence goes before the remaining piece
            if not inserted:
                out.append(silence_clip)
                inserted = True
            out.append(pieces[0])
        else:
            # Tail was cut -> remaining piece first, then silence
            out.append(pieces[0])
            if not inserted:
                out.append(silence_clip)
                inserted = True

    if not inserted:
        out.append(silence_clip)
    return out


def replace_clip_with_silence(
    clips: Sequence[AssemblyClip],
    clip_id: str,
    *,
    narration_wpm: float = DEFAULT_NARRATION_WPM,
) -> List[AssemblyClip]:
    """Replace the clip matching `clip_id` with an exact-duration silence clip."""
    cid = str(clip_id or "")
    if not cid:
        return list(clips)
    out: List[AssemblyClip] = []
    for cl in clips:
        if cl.id == cid and not cl.is_silence:
            dur = max(MIN_SILENCE_DURATION, cl.duration(narration_wpm=narration_wpm))
            out.append(AssemblyClip.make_silence(dur))
        else:
            out.append(cl)
    return out


def resize_silence_clip(
    clip: AssemblyClip,
    edge_side: str,
    delta_sec: float,
) -> AssemblyClip:
    """Resize a silence clip by dragging either its `'start'` or `'end'` edge."""
    if not clip.is_silence:
        return clip
    old_dur = clip.duration()
    d = float(delta_sec or 0.0)
    new_dur = (old_dur - d) if str(edge_side) == "start" else (old_dur + d)
    new_dur = round(max(MIN_SILENCE_DURATION, min(MAX_SILENCE_DURATION, new_dur)), 3)
    return AssemblyClip.make_silence(new_dur, clip_id=clip.id)


def capture_hidden_silence_anchors(clips: Sequence[AssemblyClip]) -> List[Dict[str, Any]]:
    """Record positional anchors for every silence clip so they survive script edits while hidden."""
    anchors: List[Dict[str, Any]] = []
    non_silence_before: Optional[str] = None
    for idx, cl in enumerate(clips):
        if cl.is_silence:
            next_id: Optional[str] = None
            for nxt in clips[idx + 1 :]:
                if not nxt.is_silence:
                    next_id = nxt.id
                    break
            anchors.append(
                {
                    "clip": cl,
                    "prev_id": non_silence_before,
                    "next_id": next_id,
                    "orig_index": idx,
                }
            )
        else:
            non_silence_before = cl.id
    return anchors


def reinterleave_hidden_silences(
    visible_clips: Sequence[AssemblyClip],
    hidden_anchors: Sequence[Dict[str, Any]],
) -> List[AssemblyClip]:
    """Re-insert preserved hidden silence clips into reconciled visible clips in exact order."""
    if not hidden_anchors:
        return list(visible_clips)
    result = list(visible_clips)
    for anchor in hidden_anchors:
        sil = anchor.get("clip")
        if sil is None or not getattr(sil, "is_silence", False):
            continue
        if any(c.id == sil.id for c in result):
            continue
        prev_id = anchor.get("prev_id")
        next_id = anchor.get("next_id")

        inserted = False
        if next_id:
            for i, c in enumerate(result):
                if c.id == next_id:
                    result.insert(i, sil)
                    inserted = True
                    break
        if not inserted and prev_id:
            for i in range(len(result) - 1, -1, -1):
                if result[i].id == prev_id:
                    result.insert(i + 1, sil)
                    inserted = True
                    break
        if not inserted:
            orig_i = max(0, min(len(result), int(anchor.get("orig_index", len(result)))))
            result.insert(orig_i, sil)
    return result
