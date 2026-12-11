"""assembly/cut_pause_ops.py — Headless Soft-Cut & Long-Pause Pacing Operations.

Provides strictly headless (zero Qt GUI imports) data-model helpers for Milestone 4.8:
1. Non-destructive Strikethrough Soft-Cuts (`is_soft_cut=True`):
   - Marking clips or word ranges as muted soft-cuts without discarding source words/timestamps
   - Restoring individual soft-cuts (with automatic split healing when contiguous)
   - Permanently removing individual or all soft-cuts
   - Preserving hidden soft-cuts across script edits via anchor capture/re-interleaving
2. Deterministic Inline Long-Pause Detection & Trimming:
   - Scanning inter-word gaps above a configurable threshold (e.g. >= 1.0s)
   - One-click trimming of an individual pause down to a natural target duration (e.g. 0.35s)
   - Batch shortening of all long pauses across a story in one undoable pass
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import AssemblyClip
from .trim_engine import ensure_clip_words, heal_split_between_clips
from sentence_boundaries import is_sentence_end

DEFAULT_LONG_PAUSE_THRESHOLD_SEC: float = 1.0
DEFAULT_LONG_PAUSE_TARGET_SEC: float = 0.35
MIN_LONG_PAUSE_THRESHOLD_SEC: float = 0.3
MAX_LONG_PAUSE_THRESHOLD_SEC: float = 10.0
MIN_LONG_PAUSE_TARGET_SEC: float = 0.1
MAX_LONG_PAUSE_TARGET_SEC: float = 2.0


def _clone_clip(clip: AssemblyClip, **overrides: Any) -> AssemblyClip:
    data = clip.to_dict()
    data.update(overrides)
    return AssemblyClip.from_dict(data)


# ---------------------------------------------------------------------------
# 1. Strikethrough Soft-Cut Operations
# ---------------------------------------------------------------------------
def count_soft_cuts(clips: Sequence[AssemblyClip]) -> int:
    """Return the number of non-destructive soft-cut clips in the story."""
    return sum(1 for c in (clips or []) if bool(getattr(c, "is_soft_cut", False)))


def capture_hidden_soft_cut_anchors(clips: Sequence[AssemblyClip]) -> List[Dict[str, Any]]:
    """Capture soft-cut clips anchored to their preceding visible clip ID.

    Used when 'Show Deleted Cuts (Strikethrough)' is OFF so text edits in the
    script editor preserve hidden soft-cuts at their exact positions.
    """
    anchors: List[Dict[str, Any]] = []
    last_visible_id: Optional[str] = None
    for idx, clip in enumerate(clips or []):
        if bool(getattr(clip, "is_soft_cut", False)):
            anchors.append(
                {
                    "after_clip_id": last_visible_id,
                    "original_index": idx,
                    "clip": _clone_clip(clip, is_soft_cut=True),
                }
            )
        else:
            last_visible_id = clip.id
    return anchors


def reinterleave_hidden_soft_cuts(
    visible_clips: Sequence[AssemblyClip],
    anchors: Sequence[Dict[str, Any]],
) -> List[AssemblyClip]:
    """Re-insert previously captured hidden soft-cut clips into reconciled visible clips."""
    if not anchors:
        return list(visible_clips or [])

    leading: List[AssemblyClip] = []
    by_anchor: Dict[str, List[AssemblyClip]] = {}
    for entry in anchors:
        sc = entry.get("clip")
        if not isinstance(sc, AssemblyClip):
            continue
        aid = entry.get("after_clip_id")
        if aid is None:
            leading.append(_clone_clip(sc, is_soft_cut=True))
        else:
            by_anchor.setdefault(str(aid), []).append(_clone_clip(sc, is_soft_cut=True))

    out: List[AssemblyClip] = list(leading)
    placed_ids = set()
    for clip in visible_clips or []:
        out.append(clip)
        attached = by_anchor.get(clip.id)
        if attached:
            out.extend(attached)
            placed_ids.add(clip.id)

    # Any soft-cuts whose anchor clip was itself deleted remain appended safely so nothing is lost
    for aid, sc_list in by_anchor.items():
        if aid not in placed_ids:
            out.extend(sc_list)
    return out


def soft_cut_clip_by_id(
    clips: Sequence[AssemblyClip],
    clip_id: str,
) -> List[AssemblyClip]:
    """Mark the clip matching `clip_id` as a non-destructive soft-cut (`is_soft_cut=True`)."""
    target = str(clip_id or "")
    if not target:
        return list(clips or [])
    out: List[AssemblyClip] = []
    for clip in clips or []:
        if clip.id == target and not clip.is_silence and not getattr(clip, "is_soft_cut", False):
            out.append(_clone_clip(clip, is_soft_cut=True))
        else:
            out.append(clip)
    return out


def restore_soft_cut_clip(
    clips: Sequence[AssemblyClip],
    clip_id: str,
    *,
    auto_heal: bool = True,
) -> List[AssemblyClip]:
    """Restore a soft-cut clip back into active playback and optionally heal adjacent splits."""
    target = str(clip_id or "")
    if not target:
        return list(clips or [])
    out: List[AssemblyClip] = []
    restored_idx: Optional[int] = None
    for idx, clip in enumerate(clips or []):
        if clip.id == target and bool(getattr(clip, "is_soft_cut", False)):
            out.append(_clone_clip(clip, is_soft_cut=False))
            restored_idx = idx
        else:
            out.append(clip)

    if restored_idx is None or not auto_heal:
        return out

    # Heal right neighbor first, then left neighbor if contiguous same-source splits
    if restored_idx + 1 < len(out):
        cur_c = out[restored_idx]
        nxt_c = out[restored_idx + 1]
        if not getattr(nxt_c, "is_soft_cut", False):
            healed = heal_split_between_clips(out, cur_c.id, nxt_c.id)
            if len(healed) < len(out):
                out = healed
    if restored_idx - 1 >= 0 and restored_idx < len(out):
        prev_c = out[restored_idx - 1]
        cur_c = out[restored_idx]
        if not getattr(prev_c, "is_soft_cut", False):
            healed = heal_split_between_clips(out, prev_c.id, cur_c.id)
            if len(healed) < len(out):
                out = healed
    return out


def permanently_remove_soft_cut_clip(
    clips: Sequence[AssemblyClip],
    clip_id: str,
) -> List[AssemblyClip]:
    """Permanently remove a single soft-cut clip from the project."""
    target = str(clip_id or "")
    return [c for c in (clips or []) if c.id != target]


def purge_all_soft_cuts(clips: Sequence[AssemblyClip]) -> List[AssemblyClip]:
    """Permanently remove all soft-cut clips from the project."""
    return [c for c in (clips or []) if not bool(getattr(c, "is_soft_cut", False))]


# ---------------------------------------------------------------------------
# 2. Inline Long-Pause Detection & Trimming
# ---------------------------------------------------------------------------
def format_pause_badge(duration_sec: float) -> str:
    """Format an inline long-pause indicator pill label, e.g. '[1.8s]'."""
    dur = max(0.05, float(duration_sec or 0.0))
    return f"[{dur:.1f}s]"


def detect_long_pauses_in_clip(
    clip: AssemblyClip,
    threshold_sec: float = DEFAULT_LONG_PAUSE_THRESHOLD_SEC,
) -> List[Dict[str, Any]]:
    """Deterministically detect inter-word pauses >= `threshold_sec` inside an audio clip."""
    if not clip.is_audio or clip.is_silence or bool(getattr(clip, "is_soft_cut", False)):
        return []
    thresh = max(MIN_LONG_PAUSE_THRESHOLD_SEC, float(threshold_sec or DEFAULT_LONG_PAUSE_THRESHOLD_SEC))
    words = ensure_clip_words(clip)
    if len(words) < 2:
        return []

    pauses: List[Dict[str, Any]] = []
    for idx in range(len(words) - 1):
        w0 = words[idx]
        w1 = words[idx + 1]
        g_start = float(w0.get("end", 0.0) or 0.0)
        g_end = float(w1.get("start", 0.0) or 0.0)
        gap = g_end - g_start
        if gap >= thresh - 1e-4:
            pauses.append(
                {
                    "clip_id": clip.id,
                    "after_word_idx": idx,
                    "gap_start": round(g_start, 4),
                    "gap_end": round(g_end, 4),
                    "duration_sec": round(gap, 3),
                    "label": format_pause_badge(gap),
                }
            )
    return pauses


def detect_all_long_pauses(
    clips: Sequence[AssemblyClip],
    threshold_sec: float = DEFAULT_LONG_PAUSE_THRESHOLD_SEC,
) -> List[Dict[str, Any]]:
    """Detect all long pauses across all active audio clips in the story."""
    out: List[Dict[str, Any]] = []
    for clip in clips or []:
        out.extend(detect_long_pauses_in_clip(clip, threshold_sec=threshold_sec))
    return out


def trim_single_pause_in_clips(
    clips: Sequence[AssemblyClip],
    clip_id: str,
    gap_start: float,
    gap_end: float,
    target_sec: float = DEFAULT_LONG_PAUSE_TARGET_SEC,
) -> Tuple[List[AssemblyClip], float]:
    """Shorten a single inter-word pause `[gap_start, gap_end]` down to `target_sec`.

    Splits the target clip cleanly across the middle of the silent gap, keeping
    `target_sec / 2` of breath room on each side so word boundaries are never clipped.

    Returns `(new_clips, seconds_saved)`.
    """
    target_dur = max(MIN_LONG_PAUSE_TARGET_SEC, min(MAX_LONG_PAUSE_TARGET_SEC, float(target_sec or DEFAULT_LONG_PAUSE_TARGET_SEC)))
    gs = float(gap_start)
    ge = float(gap_end)
    gap_dur = ge - gs
    if gap_dur <= target_dur + 0.02:
        return (list(clips or []), 0.0)

    half_keep = target_dur / 2.0
    cut_start = round(gs + half_keep, 4)
    cut_end = round(ge - half_keep, 4)
    if cut_end <= cut_start + 0.02:
        return (list(clips or []), 0.0)

    out: List[AssemblyClip] = []
    saved = 0.0
    for clip in clips or []:
        if clip.id != clip_id or not clip.is_audio or clip.is_silence or bool(getattr(clip, "is_soft_cut", False)):
            out.append(clip)
            continue
        if cut_start <= clip.start + 0.01 or cut_end >= clip.end - 0.01:
            out.append(clip)
            continue

        words = ensure_clip_words(clip)
        left_words = [dict(w) for w in words if float(w.get("end", 0.0)) <= cut_start + 0.02]
        right_words = [dict(w) for w in words if float(w.get("start", 0.0)) >= cut_end - 0.02]
        if not left_words or not right_words:
            out.append(clip)
            continue

        left_text = " ".join(str(w.get("word", "")).strip() for w in left_words if str(w.get("word", "")).strip())
        right_text = " ".join(str(w.get("word", "")).strip() for w in right_words if str(w.get("word", "")).strip())

        from .script_formatting import preserve_clip_annotations
        left_comments, left_fmt = preserve_clip_annotations(clip, left_text, keep_unanchored_comments=True)
        right_comments, right_fmt = preserve_clip_annotations(clip, right_text, keep_unanchored_comments=False)

        left_clip = _clone_clip(
            clip,
            end=cut_start,
            pad_out=0.0,
            words=left_words,
            text=left_text,
            comments=left_comments,
            formatting=left_fmt,
        )
        right_clip = _clone_clip(
            clip,
            id=uuid.uuid4().hex[:12],
            start=cut_end,
            pad_in=0.0,
            words=right_words,
            text=right_text,
            comments=right_comments,
            formatting=right_fmt,
            inline_continuation=True,
        )
        out.append(left_clip)
        out.append(right_clip)
        saved = round(cut_end - cut_start, 3)

    return (out, saved)


def shorten_all_long_pauses_in_clips(
    clips: Sequence[AssemblyClip],
    threshold_sec: float = DEFAULT_LONG_PAUSE_THRESHOLD_SEC,
    target_sec: float = DEFAULT_LONG_PAUSE_TARGET_SEC,
) -> Tuple[List[AssemblyClip], int, float]:
    """Batch-shorten all detected long pauses >= `threshold_sec` down to `target_sec`.

    Returns `(new_clips, shortened_count, total_seconds_saved)`.
    """
    thresh = max(MIN_LONG_PAUSE_THRESHOLD_SEC, float(threshold_sec or DEFAULT_LONG_PAUSE_THRESHOLD_SEC))
    target = max(MIN_LONG_PAUSE_TARGET_SEC, min(thresh - 0.05, float(target_sec or DEFAULT_LONG_PAUSE_TARGET_SEC)))

    current = list(clips or [])
    total_count = 0
    total_saved = 0.0

    # Iterate clip-by-clip; trim pauses from right-to-left within each clip so earlier indices stay valid
    result: List[AssemblyClip] = []
    for clip in current:
        pauses = detect_long_pauses_in_clip(clip, threshold_sec=thresh)
        if not pauses:
            result.append(clip)
            continue
        sub_clips: List[AssemblyClip] = [clip]
        for p in reversed(pauses):
            # The pause is always in sub_clips[0] when trimming right-to-left
            trimmed_head, saved = trim_single_pause_in_clips(
                [sub_clips[0]],
                sub_clips[0].id,
                p["gap_start"],
                p["gap_end"],
                target_sec=target,
            )
            if saved > 0.0:
                sub_clips = trimmed_head + sub_clips[1:]
                total_count += 1
                total_saved += saved
        result.extend(sub_clips)

    return (result, total_count, round(total_saved, 3))


# ---------------------------------------------------------------------------
# 3. Standard-Window Paragraph Breaking Rules for Story Builder
# ---------------------------------------------------------------------------
def compute_auto_paragraph_break_indices(
    words: Sequence[Dict[str, Any]],
    *,
    min_words: int = 65,
    silence_threshold: float = 3.0,
    initial_word_count: int = 0,
    language: Optional[str] = None,
    trailing_same_speaker_words: int = 0,
    prev_word: Optional[Dict[str, Any]] = None,
) -> set[int]:
    """Return word indices where a new visual paragraph should begin within a same-speaker turn.

    Mirrors Standard Window's exact paragraph-breaking rules (`transcript_story.py`):
    - Honors explicit `manual_paragraph_break` flags on words
    - Breaks only at natural sentence boundaries (`is_sentence_end(..., language=language)`)
    - Breaks on major silence (`time_gap >= max(2.5, silence_threshold)`) at sentence end
    - Breaks when `word_count >= min_words` at sentence end, unless breaking would leave an
      orphan fragment (`< 25` remaining words in the speaker turn while `word_count < min_words * 2`)
    - Evaluates clip seams (`i == 0`) when `prev_word` is supplied for inline-continuation clips
    """
    n = len(words)
    if n == 0:
        return set()
    min_w = max(10, int(min_words or 65))
    major_sil_sec = max(2.5, float(silence_threshold or 3.0))
    trailing = max(0, int(trailing_same_speaker_words or 0))

    breaks: set[int] = set()
    curr_count = max(0, int(initial_word_count or 0))
    for i in range(n):
        cur_w = words[i]
        if i == 0:
            if prev_word is None:
                if curr_count > 0 and bool(cur_w.get("manual_paragraph_break")):
                    breaks.add(0)
                    curr_count = 1
                else:
                    curr_count += 1
                continue
            prev_w = prev_word
        else:
            prev_w = words[i - 1]

        prev_tok = str(prev_w.get("word") or "")
        cur_tok = str(cur_w.get("word") or "")
        prev_ended = bool(prev_tok) and is_sentence_end(prev_tok, next_word=cur_tok, language=language)
        time_gap = float(cur_w.get("start", 0.0) or 0.0) - float(prev_w.get("end", 0.0) or 0.0)
        major_silence = time_gap >= major_sil_sec
        manual_break = bool(cur_w.get("manual_paragraph_break"))

        rem_words = (n - i) + trailing
        leave_orphan = False
        if curr_count >= min_w and prev_ended:
            if 0 < rem_words < 25 and curr_count < (min_w * 2):
                leave_orphan = True

        should_break = (
            manual_break
            or (major_silence and prev_ended)
            or (curr_count >= min_w and prev_ended and not leave_orphan)
        )
        if should_break and curr_count > 0:
            breaks.add(i)
            curr_count = 1
        else:
            curr_count += 1
    return breaks


__all__ = [
    "DEFAULT_LONG_PAUSE_THRESHOLD_SEC",
    "DEFAULT_LONG_PAUSE_TARGET_SEC",
    "MIN_LONG_PAUSE_THRESHOLD_SEC",
    "MAX_LONG_PAUSE_THRESHOLD_SEC",
    "MIN_LONG_PAUSE_TARGET_SEC",
    "MAX_LONG_PAUSE_TARGET_SEC",
    "count_soft_cuts",
    "capture_hidden_soft_cut_anchors",
    "reinterleave_hidden_soft_cuts",
    "soft_cut_clip_by_id",
    "restore_soft_cut_clip",
    "permanently_remove_soft_cut_clip",
    "purge_all_soft_cuts",
    "format_pause_badge",
    "detect_long_pauses_in_clip",
    "detect_all_long_pauses",
    "trim_single_pause_in_clips",
    "shorten_all_long_pauses_in_clips",
    "compute_auto_paragraph_break_indices",
]
