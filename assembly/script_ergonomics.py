"""assembly/script_ergonomics.py — Headless Script Editor Ergonomics Helpers.

100% headless pure-Python helpers for Story Builder Milestone 4.10:
- Script font-scale presets, clamping, stepping, and point-size conversion.
- Project speaker + Glossary allowlist extraction for offline spellchecking.
- Timing-preserving Find & Replace over `AssemblyClip` lists that updates both
  narration prose and audio clip word tokens while keeping word timestamps,
  clip bounds, silence markers, and soft-cut clips intact.

Zero PySide6/Qt GUI dependencies.
"""
from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import AssemblyClip
from .trim_engine import ensure_clip_words

BASE_SCRIPT_FONT_PT: int = 11
MIN_SCRIPT_FONT_PT: int = 8
MAX_SCRIPT_FONT_PT: int = 28
MIN_FONT_SCALE_PCT: int = 75
MAX_FONT_SCALE_PCT: int = 250
DEFAULT_FONT_SCALE_PCT: int = 100
FONT_SCALE_PRESETS: Tuple[int, ...] = (80, 90, 100, 115, 130, 150, 175, 200)

_GENERIC_SPEAKER_RE = re.compile(
    r"^(?:speaker\s*\d+|speaker_\d+|spk\s*\d+|unknown(?:\s+speaker)?|unassigned|none|silence|narration)$",
    re.IGNORECASE,
)


def clamp_font_scale_pct(scale_pct: Any, default: int = DEFAULT_FONT_SCALE_PCT) -> int:
    """Clamp a script font scale percentage to `[MIN_FONT_SCALE_PCT, MAX_FONT_SCALE_PCT]`."""
    try:
        val = int(round(float(scale_pct)))
    except (TypeError, ValueError):
        val = int(default)
    return max(MIN_FONT_SCALE_PCT, min(MAX_FONT_SCALE_PCT, val))


def font_pt_for_scale(scale_pct: Any, base_pt: int = BASE_SCRIPT_FONT_PT) -> int:
    """Convert a percentage scale (e.g. `130`) into a clamped Qt font point size."""
    pct = clamp_font_scale_pct(scale_pct)
    pt = int(round((float(base_pt) * float(pct)) / 100.0))
    return max(MIN_SCRIPT_FONT_PT, min(MAX_SCRIPT_FONT_PT, pt))


def format_font_scale_label(scale_pct: Any) -> str:
    """Format a scale percentage as a clean UI combobox label (e.g. `'100%'`)."""
    return f"{clamp_font_scale_pct(scale_pct)}%"


def parse_font_scale_label(label: Any, default: int = DEFAULT_FONT_SCALE_PCT) -> int:
    """Parse a combobox label such as `'130%'` or numeric value into a clamped percentage."""
    raw = str(label or "").strip().rstrip("%").strip()
    return clamp_font_scale_pct(raw, default=default)


def step_font_scale_pct(current_pct: Any, delta: int) -> int:
    """Step the script font scale up (`delta > 0`) or down (`delta < 0`) along presets."""
    cur = clamp_font_scale_pct(current_pct)
    step = int(delta or 0)
    if step == 0:
        return cur
    if step > 0:
        for preset in FONT_SCALE_PRESETS:
            if preset > cur:
                return preset
        return clamp_font_scale_pct(cur + 15)
    for preset in reversed(FONT_SCALE_PRESETS):
        if preset < cur:
            return preset
    return clamp_font_scale_pct(cur - 15)


def collect_story_builder_allowlist_words(
    clips: Optional[Sequence[AssemblyClip]] = None,
    extra_speakers: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect confirmed non-generic speaker names from Story Builder clips.

    Returns deduplicated display names (preserving insertion order) suitable for
    passing to `OfflineSpellChecker.add_words(...)`.
    """
    names: List[str] = []
    seen: set[str] = set()

    def _consider(raw: Any) -> None:
        cleaned = str(raw or "").strip()
        if not cleaned or _GENERIC_SPEAKER_RE.match(cleaned):
            return
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            names.append(cleaned)

    for clip in (clips or ()):
        if getattr(clip, "is_silence", False):
            continue
        _consider(getattr(clip, "speaker", ""))
        for w in getattr(clip, "words", None) or ():
            if isinstance(w, dict) and w.get("speaker"):
                _consider(w.get("speaker"))

    for spk in (extra_speakers or ()):
        _consider(spk)

    return names


from speaker_name_matcher import preserve_case_replace


def _compile_search_regex(
    query: str,
    *,
    case_sensitive: bool = False,
    whole_word: bool = False,
) -> re.Pattern:
    needle = str(query or "")
    escaped = re.escape(needle)
    if whole_word and needle:
        prefix = r"\b" if (needle[0].isalnum() or needle[0] == "_") else ""
        suffix = r"\b" if (needle[-1].isalnum() or needle[-1] == "_") else ""
        escaped = f"{prefix}{escaped}{suffix}"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(escaped, flags=flags)


def find_matches_in_text(
    text: str,
    query: str,
    *,
    case_sensitive: bool = False,
    whole_word: bool = False,
) -> List[Tuple[int, int]]:
    """Return all non-overlapping `(start, end)` character spans matching `query`."""
    haystack = str(text or "")
    needle = str(query or "")
    if not haystack or not needle:
        return []
    regex = _compile_search_regex(needle, case_sensitive=case_sensitive, whole_word=whole_word)
    return [(m.start(), m.end()) for m in regex.finditer(haystack)]


def _join_words_with_spans(words: Sequence[Dict[str, Any]]) -> Tuple[str, List[Tuple[int, int]]]:
    """Join word dicts with single spaces and return `(joined_text, [(start, end), ...])`."""
    parts: List[str] = []
    spans: List[Tuple[int, int]] = []
    cursor = 0
    for idx, item in enumerate(words):
        token = str(item.get("word") if item.get("word") is not None else item.get("text", "")).strip()
        if not token:
            continue
        if parts:
            parts.append(" ")
            cursor += 1
        start_ch = cursor
        parts.append(token)
        cursor += len(token)
        spans.append((start_ch, cursor))
    return "".join(parts), spans


def _build_timed_tokens(
    tokens: Sequence[str],
    t_start: Optional[float],
    t_end: Optional[float],
    speaker: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Distribute `[t_start, t_end]` proportionally across `tokens` by character length."""
    clean_tokens = [str(tok).strip() for tok in tokens if str(tok).strip()]
    if not clean_tokens:
        return []
    if t_start is None or t_end is None:
        out: List[Dict[str, Any]] = []
        for tok in clean_tokens:
            entry: Dict[str, Any] = {"word": tok}
            if speaker:
                entry["speaker"] = speaker
            out.append(entry)
        return out

    s_val = max(0.0, float(t_start))
    e_val = max(s_val, float(t_end))
    if len(clean_tokens) == 1:
        entry = {"word": clean_tokens[0], "start": round(s_val, 4), "end": round(e_val, 4)}
        if speaker:
            entry["speaker"] = speaker
        return [entry]

    total_chars = sum(max(1, len(tok)) for tok in clean_tokens)
    span = e_val - s_val
    cur = s_val
    result: List[Dict[str, Any]] = []
    for idx, tok in enumerate(clean_tokens):
        if idx == len(clean_tokens) - 1:
            nxt = e_val
        else:
            frac = max(1, len(tok)) / float(total_chars)
            nxt = min(e_val, cur + span * frac)
        entry = {"word": tok, "start": round(cur, 4), "end": round(max(cur, nxt), 4)}
        if speaker:
            entry["speaker"] = speaker
        result.append(entry)
        cur = nxt
    return result


def _apply_span_replacements_to_words(
    words: Sequence[Dict[str, Any]],
    spans_to_replace: Sequence[Tuple[int, int]],
    replacement: str,
    *,
    preserve_case: bool = False,
) -> Tuple[List[Dict[str, Any]], str]:
    """Apply character-range replacements to timed word dicts while preserving timing."""
    if not words:
        return [], ""

    clean_words = [dict(w) for w in words if str(w.get("word") or w.get("text") or "").strip()]
    joined, word_spans = _join_words_with_spans(clean_words)
    if not spans_to_replace or not word_spans:
        return clean_words, joined

    # Group contiguous/overlapping matches that touch overlapping word ranges
    groups: List[Tuple[int, int, List[Tuple[int, int]]]] = []
    for m_s, m_e in sorted(spans_to_replace):
        touched = [
            idx for idx, (ws, we) in enumerate(word_spans)
            if ws < m_e and we > m_s
        ]
        if not touched:
            # Match fell purely on whitespace between two words; attach to neighboring words
            left_idx = max((idx for idx, (_ws, we) in enumerate(word_spans) if we <= m_s), default=0)
            right_idx = min((idx for idx, (ws, _we) in enumerate(word_spans) if ws >= m_e), default=len(word_spans) - 1)
            lo, hi = min(left_idx, right_idx), max(left_idx, right_idx)
        else:
            lo, hi = touched[0], touched[-1]
        if groups and lo <= groups[-1][1]:
            prev_lo, prev_hi, prev_ms = groups[-1]
            prev_ms.append((m_s, m_e))
            groups[-1] = (prev_lo, max(prev_hi, hi), prev_ms)
        else:
            groups.append((lo, hi, [(m_s, m_e)]))

    new_words: List[Dict[str, Any]] = []
    prev_word_idx = 0
    for lo, hi, group_matches in groups:
        if lo > prev_word_idx:
            new_words.extend(clean_words[prev_word_idx:lo])

        seg_start_ch = word_spans[lo][0]
        seg_end_ch = word_spans[hi][1]
        seg_text = joined[seg_start_ch:seg_end_ch]

        # Apply replacements right-to-left within seg_text
        rebuilt = seg_text
        for m_s, m_e in reversed(group_matches):
            rel_s = max(0, m_s - seg_start_ch)
            rel_e = min(len(rebuilt), m_e - seg_start_ch)
            rep_chunk = preserve_case_replace(rebuilt[rel_s:rel_e], replacement) if preserve_case else replacement
            rebuilt = rebuilt[:rel_s] + rep_chunk + rebuilt[rel_e:]

        # Gather aggregate timing & speaker metadata from replaced word slice
        t_starts = [
            float(clean_words[i]["start"])
            for i in range(lo, hi + 1)
            if clean_words[i].get("start") is not None
        ]
        t_ends = [
            float(clean_words[i]["end"])
            for i in range(lo, hi + 1)
            if clean_words[i].get("end") is not None
        ]
        t_s = min(t_starts) if t_starts else None
        t_e = max(t_ends) if t_ends else t_s
        spk = next((str(clean_words[i]["speaker"]) for i in range(lo, hi + 1) if clean_words[i].get("speaker")), None)

        rep_tokens = rebuilt.split()
        new_words.extend(_build_timed_tokens(rep_tokens, t_s, t_e, speaker=spk))
        prev_word_idx = hi + 1

    if prev_word_idx < len(clean_words):
        new_words.extend(clean_words[prev_word_idx:])

    new_text = " ".join(str(w.get("word") or "").strip() for w in new_words if str(w.get("word") or "").strip())
    return new_words, new_text


def replace_clip_text_preserve_timing(
    clip: AssemblyClip,
    query: str,
    replacement: str,
    *,
    match_index: Optional[int] = None,
    case_sensitive: bool = False,
    whole_word: bool = False,
    preserve_case: bool = False,
    include_speakers: bool = False,
) -> Tuple[AssemblyClip, int]:
    """Replace matching text in a single active `AssemblyClip` while preserving audio timing.

    - Silence and soft-cut clips are returned untouched (`replaced_count == 0`).
    - Narration clips update `clip.text` cleanly.
    - Audio clips update both `clip.words` (preserving `start`/`end` timestamps)
      and `clip.text`, without disturbing `start`, `end`, `pad_in`, `pad_out`, or ID.
    """
    needle = str(query or "")
    if not needle or clip.is_silence or clip.is_soft_cut:
        return copy.deepcopy(clip), 0

    cloned = copy.deepcopy(clip)
    rep_str = str(replacement if replacement is not None else "")
    spk_replaced = 0

    if include_speakers and cloned.speaker:
        regex = _compile_search_regex(needle, case_sensitive=case_sensitive, whole_word=whole_word)
        new_spk, n_spk = regex.subn(
            lambda m: preserve_case_replace(m.group(0), rep_str) if preserve_case else rep_str,
            str(cloned.speaker),
        )
        if n_spk > 0:
            cloned.speaker = new_spk
            spk_replaced += n_spk

    if cloned.is_audio:
        words = ensure_clip_words(cloned)
        if include_speakers:
            regex = _compile_search_regex(needle, case_sensitive=case_sensitive, whole_word=whole_word)
            for w in words:
                if w.get("speaker"):
                    w["speaker"] = regex.sub(
                        lambda m: preserve_case_replace(m.group(0), rep_str) if preserve_case else rep_str,
                        str(w["speaker"]),
                    )
        base_text, _spans = _join_words_with_spans(words)
        matches = find_matches_in_text(base_text, needle, case_sensitive=case_sensitive, whole_word=whole_word)
        if not matches:
            return cloned, spk_replaced
        if match_index is not None:
            if not (0 <= match_index < len(matches)):
                return cloned, spk_replaced
            selected = [matches[match_index]]
        else:
            selected = matches
        new_words, new_text = _apply_span_replacements_to_words(
            words,
            selected,
            rep_str,
            preserve_case=preserve_case,
        )
        cloned.words = new_words
        cloned.text = new_text
        return cloned, len(selected) + spk_replaced

    # Narration clip
    base_text = str(cloned.text or "")
    matches = find_matches_in_text(base_text, needle, case_sensitive=case_sensitive, whole_word=whole_word)
    if not matches:
        return cloned, spk_replaced
    if match_index is not None:
        if not (0 <= match_index < len(matches)):
            return cloned, spk_replaced
        selected = [matches[match_index]]
    else:
        selected = matches

    rebuilt = base_text
    for m_s, m_e in reversed(selected):
        rep_chunk = preserve_case_replace(rebuilt[m_s:m_e], rep_str) if preserve_case else rep_str
        rebuilt = rebuilt[:m_s] + rep_chunk + rebuilt[m_e:]
    cloned.text = rebuilt
    return cloned, len(selected) + spk_replaced


def count_matches_in_clips(
    clips: Sequence[AssemblyClip],
    query: str,
    *,
    case_sensitive: bool = False,
    whole_word: bool = False,
) -> int:
    """Count total active-clip matches (excluding silence and soft-cut clips)."""
    needle = str(query or "")
    if not needle:
        return 0
    total = 0
    for clip in clips:
        if clip.is_silence or clip.is_soft_cut:
            continue
        if clip.is_audio:
            words = ensure_clip_words(clip)
            text, _ = _join_words_with_spans(words)
        else:
            text = str(clip.text or "")
        total += len(find_matches_in_text(text, needle, case_sensitive=case_sensitive, whole_word=whole_word))
    return total


def _normalize_speaker_filter(allowed_speakers: Optional[Sequence[str]]) -> Optional[set[str]]:
    """Return lowercase stripped speaker set when filtering, or None when unfiltered."""
    if not allowed_speakers:
        return None
    norm = {str(s or "").strip().lower() for s in allowed_speakers if str(s or "").strip()}
    return norm or None


def clip_matches_speaker_filter(clip: AssemblyClip, allowed_speakers: Optional[Sequence[str]]) -> bool:
    """Return True if `clip` belongs to one of `allowed_speakers` (or when no filter is active)."""
    allowed = _normalize_speaker_filter(allowed_speakers)
    if not allowed:
        return True
    spk = str(getattr(clip, "speaker", "") or "").strip()
    if not spk and getattr(clip, "is_narration_placeholder", False):
        spk = "Narration"
    return spk.lower() in allowed


def replace_occurrence_in_clips(
    clips: Sequence[AssemblyClip],
    query: str,
    replacement: str,
    occurrence_index: int,
    *,
    case_sensitive: bool = False,
    whole_word: bool = False,
    preserve_case: bool = False,
    allowed_speakers: Optional[Sequence[str]] = None,
) -> Tuple[List[AssemblyClip], bool]:
    """Replace the `occurrence_index`-th match (0-based) across active clips."""
    needle = str(query or "")
    if not needle or occurrence_index < 0:
        return [copy.deepcopy(c) for c in clips], False

    remaining = int(occurrence_index)
    out: List[AssemblyClip] = []
    replaced = False
    for clip in clips:
        if replaced or clip.is_silence or clip.is_soft_cut or not clip_matches_speaker_filter(clip, allowed_speakers):
            out.append(copy.deepcopy(clip))
            continue
        if clip.is_audio:
            words = ensure_clip_words(clip)
            text, _ = _join_words_with_spans(words)
        else:
            text = str(clip.text or "")
        matches = find_matches_in_text(text, needle, case_sensitive=case_sensitive, whole_word=whole_word)
        if remaining < len(matches):
            updated, count = replace_clip_text_preserve_timing(
                clip,
                needle,
                replacement,
                match_index=remaining,
                case_sensitive=case_sensitive,
                whole_word=whole_word,
                preserve_case=preserve_case,
            )
            out.append(updated)
            replaced = count > 0
        else:
            remaining -= len(matches)
            out.append(copy.deepcopy(clip))
    return out, replaced


def replace_all_in_clips(
    clips: Sequence[AssemblyClip],
    query: str,
    replacement: str,
    *,
    case_sensitive: bool = False,
    whole_word: bool = False,
    preserve_case: bool = False,
    include_speakers: bool = False,
    allowed_speakers: Optional[Sequence[str]] = None,
) -> Tuple[List[AssemblyClip], int]:
    """Replace every match of `query` across all active clips, returning `(new_clips, count)`."""
    needle = str(query or "")
    if not needle:
        return [copy.deepcopy(c) for c in clips], 0

    out: List[AssemblyClip] = []
    total = 0
    for clip in clips:
        if not clip_matches_speaker_filter(clip, allowed_speakers):
            out.append(copy.deepcopy(clip))
            continue
        updated, count = replace_clip_text_preserve_timing(
            clip,
            needle,
            replacement,
            match_index=None,
            case_sensitive=case_sensitive,
            whole_word=whole_word,
            preserve_case=preserve_case,
            include_speakers=include_speakers,
        )
        out.append(updated)
        total += count
    return out, total


__all__ = [
    "BASE_SCRIPT_FONT_PT",
    "MIN_SCRIPT_FONT_PT",
    "MAX_SCRIPT_FONT_PT",
    "MIN_FONT_SCALE_PCT",
    "MAX_FONT_SCALE_PCT",
    "DEFAULT_FONT_SCALE_PCT",
    "FONT_SCALE_PRESETS",
    "clamp_font_scale_pct",
    "font_pt_for_scale",
    "format_font_scale_label",
    "parse_font_scale_label",
    "step_font_scale_pct",
    "collect_story_builder_allowlist_words",
    "find_matches_in_text",
    "replace_clip_text_preserve_timing",
    "count_matches_in_clips",
    "replace_occurrence_in_clips",
    "replace_all_in_clips",
]
