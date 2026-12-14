"""Headless Word Count & Timing statistics engine for Standard View and Story Builder.

Pure Python (zero PySide6/Qt dependencies) so counting, duration estimation,
selection filtering, and status-bar formatting are deterministic and unit-testable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


DEFAULT_WPM = 150.0
_NON_SPEECH_PLACEHOLDERS = frozenset({"[non-speech audio]", "(audio)", "(deleted)"})
_LEADING_META_RE = re.compile(
    r"^\s*(?:\[?\d{1,2}:\d{2}(?::\d{2})?(?:\.\d{1,3})?\]?\s*)+"
)
_PAUSE_BADGE_RE = re.compile(r"\[\d+(?:\.\d+)?s\]")
_SILENCE_MARKER_RE = re.compile(r"\[(?:Silence|Silencio)[^\]]*\]", re.IGNORECASE)


@dataclass
class SpeakerWordStat:
    speaker: str
    words: int
    duration_sec: float


@dataclass
class SelectionStats:
    words: int
    characters: int
    duration_sec: float
    is_estimated: bool = False
    audio_words: int = 0
    narration_words: int = 0


@dataclass
class WordCountSummary:
    mode: str = "standard"  # "standard" | "story_builder"
    total_words: int = 0
    total_characters: int = 0
    total_paragraphs: int = 0
    total_duration_sec: float = 0.0
    narration_wpm: float = DEFAULT_WPM
    selection: Optional[SelectionStats] = None
    # Standard View fields
    active_segment_title: str = ""
    active_segment_words: int = 0
    active_segment_duration_sec: float = 0.0
    speaker_breakdown: List[SpeakerWordStat] = field(default_factory=list)
    # Story Builder fields
    audio_words: int = 0
    audio_duration_sec: float = 0.0
    narration_words: int = 0
    narration_duration_sec: float = 0.0
    silence_duration_sec: float = 0.0
    muted_words: int = 0
    muted_duration_sec: float = 0.0
    soft_cut_words: int = 0
    soft_cut_duration_sec: float = 0.0


def count_words_in_text(text: str) -> int:
    """Count spoken/written words, ignoring pure punctuation and timing markers."""
    if not text:
        return 0
    cleaned = _SILENCE_MARKER_RE.sub(" ", str(text))
    cleaned = _PAUSE_BADGE_RE.sub(" ", cleaned)
    count = 0
    for tok in cleaned.split():
        if any(ch.isalnum() for ch in tok):
            count += 1
    return count


def count_characters_in_text(text: str) -> int:
    """Count visible non-newline characters in cleaned text."""
    if not text:
        return 0
    cleaned = _SILENCE_MARKER_RE.sub("", str(text))
    cleaned = _PAUSE_BADGE_RE.sub("", cleaned)
    return len(" ".join(cleaned.split()))


def estimate_read_seconds(word_count: int, wpm: float = DEFAULT_WPM) -> float:
    """Estimate broadcast narration reading duration in seconds."""
    if word_count <= 0:
        return 0.0
    rate = max(30.0, float(wpm or DEFAULT_WPM))
    return round((float(word_count) / rate) * 60.0, 2)


def format_short_duration(seconds: float, *, include_tenths: bool = True) -> str:
    """Format duration compactly as M:SS.d (or H:MM:SS) for readouts and dialogs."""
    total = max(0.0, float(seconds or 0.0))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    if hours > 0:
        secs = int(round(total % 60.0))
        if secs >= 60:
            minutes += 1
            secs = 0
        if minutes >= 60:
            hours += 1
            minutes = 0
        return f"{hours}:{minutes:02d}:{secs:02d}"
    if include_tenths:
        secs_f = round(total % 60.0, 1)
        if secs_f >= 60.0:
            minutes += 1
            secs_f = 0.0
        return f"{minutes}:{secs_f:04.1f}"
    secs_i = int(round(total % 60.0))
    if secs_i >= 60:
        minutes += 1
        secs_i = 0
    return f"{minutes}:{secs_i:02d}"


def _clean_plain_selection_text(raw_text: str) -> str:
    """Strip optional leading timestamps from plain selected transcript lines."""
    if not raw_text:
        return ""
    lines = str(raw_text).replace("\u2029", "\n").splitlines()
    cleaned_lines = []
    for ln in lines:
        stripped = _LEADING_META_RE.sub("", ln).strip()
        if stripped:
            cleaned_lines.append(stripped)
    return "\n".join(cleaned_lines)


def _is_non_speech_placeholder(text: str) -> bool:
    return str(text or "").strip().lower() in _NON_SPEECH_PLACEHOLDERS


def compute_standard_word_stats(
    transcript: Optional[Dict[str, Any]],
    *,
    speaker_resolver: Optional[Callable[[int, Dict[str, Any]], str]] = None,
    char_timestamp_map: Optional[Sequence[Tuple[int, int, float, float, int, int]]] = None,
    selection_bounds: Optional[Tuple[int, int]] = None,
    selected_plain_text: str = "",
    active_story: Any = None,
    narration_wpm: float = DEFAULT_WPM,
    fallback_duration: float = 0.0,
) -> WordCountSummary:
    """Compute word count, duration, active segment, selection, and speaker stats for Standard View."""
    wpm = max(30.0, float(narration_wpm or DEFAULT_WPM))
    summary = WordCountSummary(mode="standard", narration_wpm=wpm)

    segments = (transcript or {}).get("segments") if isinstance(transcript, dict) else None
    if not isinstance(segments, list) or not segments:
        summary.total_duration_sec = max(0.0, float(fallback_duration or 0.0))
        cleaned_sel = _clean_plain_selection_text(selected_plain_text)
        sel_words = count_words_in_text(cleaned_sel)
        if sel_words > 0:
            summary.selection = SelectionStats(
                words=sel_words,
                characters=count_characters_in_text(cleaned_sel),
                duration_sec=estimate_read_seconds(sel_words, wpm),
                is_estimated=True,
            )
        return summary

    total_words = 0
    total_chars = 0
    paragraphs = 0
    max_end = 0.0
    last_speaker_key: Optional[str] = None
    last_end_time: Optional[float] = None
    speaker_words: Dict[str, int] = {}
    speaker_dur: Dict[str, float] = {}

    story_start: Optional[float] = None
    story_end: Optional[float] = None
    if active_story is not None:
        try:
            if isinstance(active_story, dict):
                story_start = float(active_story.get("start", 0.0) or 0.0)
                story_end = float(active_story.get("end", 0.0) or 0.0)
                story_title = str(active_story.get("title", "") or "").strip()
            else:
                story_start = float(getattr(active_story, "start", 0.0) or 0.0)
                story_end = float(getattr(active_story, "end", 0.0) or 0.0)
                story_title = str(getattr(active_story, "title", "") or "").strip()
            if story_end > story_start:
                summary.active_segment_title = story_title
                summary.active_segment_duration_sec = round(story_end - story_start, 3)
            else:
                story_start = None
                story_end = None
        except Exception:
            story_start = None
            story_end = None

    seg_active_words = 0

    for seg_idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        seg_start = float(seg.get("start", 0.0) or 0.0)
        seg_end = float(seg.get("end", seg_start) or seg_start)
        if seg_end > max_end:
            max_end = seg_end

        if speaker_resolver is not None:
            try:
                spk = str(speaker_resolver(seg_idx, seg) or "").strip()
            except Exception:
                spk = str(seg.get("speaker") or "").strip()
        else:
            spk = str(seg.get("speaker") or "").strip()

        raw_words = seg.get("words") if isinstance(seg.get("words"), list) else []
        seg_word_entries: List[Tuple[str, float, float]] = []
        if raw_words:
            for w in raw_words:
                if not isinstance(w, dict):
                    continue
                w_txt = str(w.get("word") or "").strip()
                if not w_txt:
                    continue
                ws = float(w.get("start", seg_start) or seg_start)
                we = float(w.get("end", ws) or ws)
                seg_word_entries.append((w_txt, ws, max(ws, we)))
        else:
            txt = str(seg.get("text") or "").strip()
            toks = [t for t in txt.split() if t]
            if toks:
                seg_span = max(0.0, seg_end - seg_start)
                step = seg_span / len(toks) if len(toks) > 0 else 0.0
                for t_i, tok in enumerate(toks):
                    ws = seg_start + t_i * step
                    we = ws + step
                    seg_word_entries.append((tok, ws, we))

        if not seg_word_entries:
            continue

        # Count paragraph starts (first segment, speaker change, manual break, or >=3s pause)
        spk_key = spk.lower() if spk else (last_speaker_key or "")
        is_new_para = (
            paragraphs == 0
            or bool(seg.get("manual_paragraph_break"))
            or (spk_key and last_speaker_key is not None and spk_key != last_speaker_key)
            or (last_end_time is not None and (seg_start - last_end_time) >= 3.0)
        )
        if is_new_para:
            paragraphs += 1
        if spk_key:
            last_speaker_key = spk_key
        last_end_time = seg_end

        seg_wc = 0
        seg_chars = 0
        for w_txt, ws, we in seg_word_entries:
            if any(ch.isalnum() for ch in w_txt):
                seg_wc += 1
                if story_start is not None and story_end is not None:
                    mid = 0.5 * (ws + we)
                    if story_start - 0.05 <= mid <= story_end + 0.05:
                        seg_active_words += 1
            seg_chars += len(w_txt)

        total_words += seg_wc
        total_chars += seg_chars + max(0, len(seg_word_entries) - 1)

        eff_spk = spk or "Unassigned"
        speaker_words[eff_spk] = speaker_words.get(eff_spk, 0) + seg_wc
        speaker_dur[eff_spk] = speaker_dur.get(eff_spk, 0.0) + max(0.0, seg_end - seg_start)

    summary.total_words = total_words
    summary.total_characters = total_chars
    summary.total_paragraphs = paragraphs
    summary.total_duration_sec = max(max_end, float(fallback_duration or 0.0))
    summary.active_segment_words = seg_active_words

    # Build speaker breakdown (omit sole "Unassigned" placeholder if no speakers exist at all)
    if not (len(speaker_words) == 1 and "Unassigned" in speaker_words):
        summary.speaker_breakdown = [
            SpeakerWordStat(speaker=spk, words=wc, duration_sec=round(speaker_dur.get(spk, 0.0), 2))
            for spk, wc in sorted(speaker_words.items(), key=lambda kv: (-kv[1], kv[0].lower()))
            if wc > 0
        ]

    # Selection statistics (prefer char_timestamp_map to exclude speaker/timestamp prefixes and compute exact audio span)
    if selection_bounds is not None:
        sel_s, sel_e = int(selection_bounds[0]), int(selection_bounds[1])
        if sel_e > sel_s:
            matched_words = 0
            matched_chars = 0
            min_t: Optional[float] = None
            max_t: Optional[float] = None
            if char_timestamp_map:
                for entry in char_timestamp_map:
                    if not entry or len(entry) < 4:
                        continue
                    c_s, c_e, w_s, w_e = int(entry[0]), int(entry[1]), float(entry[2]), float(entry[3])
                    if c_e > sel_s and c_s < sel_e:
                        matched_words += 1
                        ov_s = max(c_s, sel_s)
                        ov_e = min(c_e, sel_e)
                        matched_chars += max(0, ov_e - ov_s)
                        if min_t is None or w_s < min_t:
                            min_t = w_s
                        if max_t is None or w_e > max_t:
                            max_t = w_e
            if matched_words > 0 and min_t is not None and max_t is not None:
                dur = max(0.0, max_t - min_t)
                summary.selection = SelectionStats(
                    words=matched_words,
                    characters=matched_chars + max(0, matched_words - 1),
                    duration_sec=round(dur, 2),
                    is_estimated=False,
                    audio_words=matched_words,
                )
            else:
                cleaned_sel = _clean_plain_selection_text(selected_plain_text)
                sel_wc = count_words_in_text(cleaned_sel)
                if sel_wc > 0:
                    summary.selection = SelectionStats(
                        words=sel_wc,
                        characters=count_characters_in_text(cleaned_sel),
                        duration_sec=estimate_read_seconds(sel_wc, wpm),
                        is_estimated=True,
                    )
    elif selected_plain_text:
        cleaned_sel = _clean_plain_selection_text(selected_plain_text)
        sel_wc = count_words_in_text(cleaned_sel)
        if sel_wc > 0:
            summary.selection = SelectionStats(
                words=sel_wc,
                characters=count_characters_in_text(cleaned_sel),
                duration_sec=estimate_read_seconds(sel_wc, wpm),
                is_estimated=True,
            )

    return summary


def compute_story_builder_word_stats(
    clips: Sequence[Any],
    *,
    narration_wpm: float = DEFAULT_WPM,
    selection_runs: Optional[Sequence[Dict[str, Any]]] = None,
    selection_timeline_range: Optional[Tuple[float, float]] = None,
) -> WordCountSummary:
    """Compute Story Builder active word counts, timing breakdown, soft-cut savings, and selection stats."""
    wpm = max(30.0, float(narration_wpm or DEFAULT_WPM))
    summary = WordCountSummary(mode="story_builder", narration_wpm=wpm)

    speaker_words: Dict[str, int] = {}
    speaker_dur: Dict[str, float] = {}
    total_chars = 0
    paragraphs = 0
    last_spk_key: Optional[str] = None

    for clip in clips or []:
        if clip is None:
            continue
        is_soft = bool(getattr(clip, "is_soft_cut", False))
        is_sil = bool(getattr(clip, "is_silence", False))
        is_muted = bool(getattr(clip, "is_muted", False))
        is_audio = bool(getattr(clip, "is_audio", False))
        is_narr = bool(getattr(clip, "is_narration_placeholder", False))
        text = str(getattr(clip, "text", "") or "")
        speaker = str(getattr(clip, "speaker", "") or "").strip()

        if is_soft:
            raw_dur = max(0.0, float(getattr(clip, "effective_end", 0.0)) - float(getattr(clip, "effective_start", 0.0)))
            wc = 0 if _is_non_speech_placeholder(text) else count_words_in_text(text)
            summary.soft_cut_words += wc
            summary.soft_cut_duration_sec += raw_dur
            continue

        if is_sil:
            try:
                dur = float(clip.duration(narration_wpm=wpm))
            except Exception:
                dur = max(0.0, float(getattr(clip, "silence_duration", 0.0) or 0.0))
            summary.silence_duration_sec += max(0.0, dur)
            continue

        if is_audio:
            try:
                dur = float(clip.duration(narration_wpm=wpm))
            except Exception:
                dur = max(0.0, float(getattr(clip, "effective_end", 0.0)) - float(getattr(clip, "effective_start", 0.0)))
            is_placeholder = _is_non_speech_placeholder(text)
            wc = 0 if is_placeholder else count_words_in_text(text)
            if is_muted:
                summary.muted_words += wc
                summary.muted_duration_sec += max(0.0, dur)
                continue
            summary.audio_words += wc
            summary.audio_duration_sec += max(0.0, dur)
            if not is_placeholder:
                total_chars += count_characters_in_text(text)
                spk_key = speaker.lower()
                if paragraphs == 0 or (spk_key and spk_key != last_spk_key) or not bool(getattr(clip, "inline_continuation", False)):
                    paragraphs += 1
                if spk_key:
                    last_spk_key = spk_key
                eff_spk = speaker or "Speaker"
                speaker_words[eff_spk] = speaker_words.get(eff_spk, 0) + wc
                speaker_dur[eff_spk] = speaker_dur.get(eff_spk, 0.0) + max(0.0, dur)
            continue

        if is_narr:
            wc = count_words_in_text(text)
            dur = estimate_read_seconds(wc, wpm)
            if is_muted:
                summary.muted_words += wc
                summary.muted_duration_sec += dur
                continue
            summary.narration_words += wc
            summary.narration_duration_sec += dur
            if wc > 0:
                total_chars += count_characters_in_text(text)
                paragraphs += 1
                last_spk_key = None
                eff_spk = speaker or "Narration"
                speaker_words[eff_spk] = speaker_words.get(eff_spk, 0) + wc
                speaker_dur[eff_spk] = speaker_dur.get(eff_spk, 0.0) + dur

    summary.total_words = summary.audio_words + summary.narration_words
    summary.total_characters = total_chars
    summary.total_paragraphs = paragraphs
    summary.audio_duration_sec = round(summary.audio_duration_sec, 2)
    summary.narration_duration_sec = round(summary.narration_duration_sec, 2)
    summary.silence_duration_sec = round(summary.silence_duration_sec, 2)
    summary.muted_duration_sec = round(summary.muted_duration_sec, 2)
    summary.soft_cut_duration_sec = round(summary.soft_cut_duration_sec, 2)
    summary.total_duration_sec = round(
        summary.audio_duration_sec
        + summary.narration_duration_sec
        + summary.silence_duration_sec
        + summary.muted_duration_sec,
        2,
    )

    summary.speaker_breakdown = [
        SpeakerWordStat(speaker=spk, words=wc, duration_sec=round(speaker_dur.get(spk, 0.0), 2))
        for spk, wc in sorted(speaker_words.items(), key=lambda kv: (-kv[1], kv[0].lower()))
        if wc > 0
    ]

    # Selection statistics from StoryScriptDocumentEdit runs (automatically excludes soft-cuts/silence/badges)
    if selection_runs:
        sel_audio_words = 0
        sel_narr_words = 0
        sel_chars = 0
        sel_audio_dur = 0.0
        clip_spans: Dict[str, List[float]] = {}
        for run in selection_runs:
            if not isinstance(run, dict):
                continue
            if bool(run.get("is_soft_cut")) or bool(run.get("is_silence")):
                continue
            if bool(run.get("is_audio")):
                words = run.get("words") if isinstance(run.get("words"), list) else []
                run_text = str(run.get("text") or "")
                if _is_non_speech_placeholder(run_text):
                    continue
                if words:
                    w_starts = []
                    w_ends = []
                    for w in words:
                        if not isinstance(w, dict):
                            continue
                        wt = str(w.get("word") or "")
                        if any(ch.isalnum() for ch in wt):
                            sel_audio_words += 1
                            sel_chars += len(wt)
                        ws = float(w.get("start", 0.0) or 0.0)
                        we = float(w.get("end", ws) or ws)
                        w_starts.append(ws)
                        w_ends.append(max(ws, we))
                    if w_starts and w_ends:
                        sel_audio_dur += max(0.0, max(w_ends) - min(w_starts))
                else:
                    wc = count_words_in_text(run_text)
                    if wc > 0:
                        sel_audio_words += wc
                        sel_chars += count_characters_in_text(run_text)
                    ws_val = run.get("word_start")
                    we_val = run.get("word_end")
                    if ws_val is not None and we_val is not None:
                        try:
                            ws = float(ws_val)
                            we = max(ws, float(we_val))
                            if we > ws:
                                cid = str(run.get("clip_id") or "_anon")
                                span = clip_spans.get(cid)
                                if span is None:
                                    clip_spans[cid] = [ws, we]
                                else:
                                    if ws < span[0]:
                                        span[0] = ws
                                    if we > span[1]:
                                        span[1] = we
                        except (TypeError, ValueError):
                            pass
            else:
                run_text = str(run.get("text") or "")
                wc = count_words_in_text(run_text)
                if wc > 0:
                    sel_narr_words += wc
                    sel_chars += count_characters_in_text(run_text)

        for span in clip_spans.values():
            sel_audio_dur += max(0.0, span[1] - span[0])

        total_sel_words = sel_audio_words + sel_narr_words
        if total_sel_words > 0:
            if selection_timeline_range is not None and sel_audio_words > 0:
                tl_s, tl_e = float(selection_timeline_range[0]), float(selection_timeline_range[1])
                if tl_e > tl_s:
                    sel_audio_dur = tl_e - tl_s
            narr_dur = estimate_read_seconds(sel_narr_words, wpm)
            sel_total_dur = round(sel_audio_dur + narr_dur, 2)
            summary.selection = SelectionStats(
                words=total_sel_words,
                characters=sel_chars + max(0, total_sel_words - 1),
                duration_sec=sel_total_dur,
                is_estimated=(sel_narr_words > 0),
                audio_words=sel_audio_words,
                narration_words=sel_narr_words,
            )

    return summary


def format_status_bar_word_count(summary: Optional[WordCountSummary], *, lang: str = "en") -> str:
    """Format compact, non-redundant status bar text (words at rest; words + duration when selected)."""
    if summary is None:
        return ""
    is_es = str(lang or "en").strip().lower().startswith("es")
    w_sing = "palabra" if is_es else "word"
    w_plur = "palabras" if is_es else "words"

    sel = summary.selection
    if sel is not None and sel.words > 0:
        unit = w_sing if sel.words == 1 else w_plur
        dur_str = format_short_duration(sel.duration_sec, include_tenths=True)
        if sel.is_estimated:
            dur_str = f"~{dur_str}"
        if sel.audio_words == 0 and sel.narration_words > 0:
            suffix = "lectura" if is_es else "read"
            return f"{sel.words:,} {unit} · {dur_str} {suffix}"
        suffix = "seleccionadas" if is_es else "selected"
        return f"{sel.words:,} {unit} · {dur_str} {suffix}"

    if summary.total_words <= 0:
        return ""
    unit = w_sing if summary.total_words == 1 else w_plur
    return f"{summary.total_words:,} {unit}"
