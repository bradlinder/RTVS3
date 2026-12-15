"""assembly/clipboard.py — Dual-Format OS Clipboard & Smart Paste Engine.

Writes both `text/plain` (human-readable fallback for external apps) and
`application/x-rtvs-clip+json` (lossless clip metadata payload) to the OS
clipboard, and performs Smart Paste when reading:
  - RTVS clip JSON payload -> restores full AssemblyClip objects by value.
  - Plain text only (e.g., copied from Word, Google Docs, or browser) ->
    auto-converts into an editable Narration / Script placeholder card.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import (
    CLIP_TYPE_AUDIO,
    CLIP_TYPE_NARRATION,
    DEFAULT_NARRATION_WPM,
    TRACK_ROLE_INTERVIEW,
    TRACK_ROLE_NARRATION,
    TRACK_ROLE_NAT_SOUND,
    AssemblyClip,
    make_portable_path,
)

RTVS_CLIP_MIME_TYPE = "application/x-rtvs-clip+json"
CLIPBOARD_SCHEMA_VERSION = 1


def _format_timestamp_short(seconds: float) -> str:
    total = max(0.0, float(seconds or 0.0))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60.0
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    return f"{minutes:02d}:{secs:06.3f}"


def build_clip_from_transcript_selection(
    *,
    source_audio: str | Path,
    start: float,
    end: float,
    text: str,
    speaker: str = "",
    words: Optional[List[Dict[str, Any]]] = None,
    source_project: Optional[str | Path] = None,
    track_role: str = TRACK_ROLE_INTERVIEW,
    pad_in: float = 0.0,
    pad_out: float = 0.0,
) -> AssemblyClip:
    """Create a self-contained AssemblyClip from a standard project's transcript selection."""
    _, abs_audio = make_portable_path(source_audio)
    _, abs_proj = make_portable_path(source_project) if source_project else ("", "")
    start_f = max(0.0, float(start or 0.0))
    end_f = max(start_f, float(end or start_f))
    return AssemblyClip(
        clip_type=CLIP_TYPE_AUDIO,
        source_audio=abs_audio,
        source_audio_abs=abs_audio,
        source_project=abs_proj,
        source_project_abs=abs_proj,
        start=start_f,
        end=end_f,
        speaker=str(speaker or "").strip(),
        text=str(text or "").strip(),
        words=list(words or []),
        track_role=track_role,
        pad_in=float(pad_in or 0.0),
        pad_out=float(pad_out or 0.0),
    )


def _norm_tok(tok: str) -> str:
    return re.sub(r"[^\w']", "", str(tok or "").lower())


def _align_words_to_plain_text(
    candidate_words: List[Dict[str, Any]],
    plain_text: str,
    st: float,
    en: float,
) -> List[Dict[str, Any]]:
    """Align `candidate_words` strictly to the user's highlighted `plain_text`."""
    if not candidate_words:
        return []
    cleaned_plain = re.sub(r"^\s*(?:\[\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?\]\s*)?(?:[^:\n]{1,40}:\s*)?", "", str(plain_text or ""))
    sel_tokens = [_norm_tok(t) for t in re.findall(r"\S+", cleaned_plain)]
    sel_tokens = [t for t in sel_tokens if t]
    cand_norms = [_norm_tok(w.get("word") if w.get("word") is not None else w.get("text", "")) for w in candidate_words]

    if sel_tokens:
        n_sel = len(sel_tokens)
        n_cand = len(cand_norms)
        # 1. Exact contiguous subsequence match (closest to [st, en])
        best_slice: Optional[Tuple[int, int]] = None
        best_dist = float("inf")
        for i in range(0, max(0, n_cand - n_sel + 1)):
            if cand_norms[i : i + n_sel] == sel_tokens:
                ws = float(candidate_words[i].get("start", st) or st)
                we = float(candidate_words[i + n_sel - 1].get("end", en) or en)
                dist = abs(ws - st) + abs(we - en)
                if dist < best_dist:
                    best_dist = dist
                    best_slice = (i, i + n_sel)
        if best_slice is not None:
            return candidate_words[best_slice[0] : best_slice[1]]

        # 2. Tightest span from first matching token to last matching token
        first_tok, last_tok = sel_tokens[0], sel_tokens[-1]
        best_len_diff = float("inf")
        for i, ct in enumerate(cand_norms):
            if ct != first_tok:
                continue
            for j in range(i, n_cand):
                if cand_norms[j] == last_tok:
                    span_len = j - i + 1
                    len_diff = abs(span_len - n_sel)
                    if len_diff < best_len_diff:
                        best_len_diff = len_diff
                        best_slice = (i, j + 1)
        if best_slice is not None and best_len_diff <= max(3, n_sel // 2):
            return candidate_words[best_slice[0] : best_slice[1]]

    # 3. Fallback: strict word midpoint inside [st, en]
    mid_filtered = [
        w for w in candidate_words
        if st <= (float(w.get("start", 0.0) or 0.0) + float(w.get("end", 0.0) or 0.0)) * 0.5 <= en
    ]
    return mid_filtered if mid_filtered else candidate_words


def _resolve_segment_speaker(
    main_win: Any,
    seg_idx: Optional[int],
    seg: Optional[Dict[str, Any]],
    start_sec: float,
    end_sec: float,
) -> str:
    """Resolve display speaker label for a transcript segment or time range."""
    if seg_idx is not None and isinstance(seg, dict) and hasattr(main_win, "get_effective_speaker_name"):
        try:
            eff_name = str(main_win.get_effective_speaker_name(seg_idx, seg) or "").strip()
            if eff_name:
                return eff_name
        except Exception:
            pass

    raw_spk = None
    overrides = getattr(main_win, "segment_speaker_overrides", None)
    if isinstance(overrides, dict) and seg_idx is not None:
        raw_spk = overrides.get(seg_idx) or overrides.get(str(seg_idx))
    if not raw_spk and isinstance(seg, dict):
        raw_spk = seg.get("speaker")
    if not raw_spk and hasattr(main_win, "speaker_at_time"):
        try:
            raw_spk = main_win.speaker_at_time(start_sec, end_sec)
        except Exception:
            raw_spk = None

    if not raw_spk:
        return ""
    if hasattr(main_win, "display_speaker"):
        try:
            return str(main_win.display_speaker(raw_spk) or "").strip()
        except Exception:
            return str(raw_spk).strip()
    if isinstance(getattr(main_win, "speaker_names", None), dict):
        return str(main_win.speaker_names.get(raw_spk, raw_spk) or "").strip()
    return str(raw_spk).strip()


def _group_speaker_turns_into_clips(
    turns: Sequence[Dict[str, Any]],
    *,
    source_audio: str | Path,
    source_project: Optional[str | Path] = None,
    track_role: str = TRACK_ROLE_INTERVIEW,
) -> List[AssemblyClip]:
    """Merge contiguous same-speaker segments into one AssemblyClip per speaker turn."""
    grouped: List[Dict[str, Any]] = []
    for item in turns:
        spk = str(item.get("speaker") or "").strip()
        words = list(item.get("words") or [])
        text = str(item.get("text") or "").strip()
        st = max(0.0, float(item.get("start", 0.0) or 0.0))
        en = max(st, float(item.get("end", st) or st))
        if not text and not words:
            continue
        if grouped and grouped[-1]["speaker"] == spk:
            prev = grouped[-1]
            prev["start"] = min(prev["start"], st)
            prev["end"] = max(prev["end"], en)
            if words:
                prev["words"].extend(words)
            if text:
                prev["texts"].append(text)
        else:
            grouped.append(
                {
                    "speaker": spk,
                    "start": st,
                    "end": en,
                    "words": list(words),
                    "texts": [text] if text else [],
                }
            )

    clips: List[AssemblyClip] = []
    for grp in grouped:
        words = grp["words"]
        st = grp["start"]
        en = grp["end"]
        if words:
            w_first = float(words[0].get("start", st) or st)
            w_last = float(words[-1].get("end", en) or en)
            if w_last > w_first + 0.02:
                st = w_first
                en = w_last
        clean_text = (
            " ".join(str(w.get("word") or w.get("text") or "").strip() for w in words).strip()
            or " ".join(grp["texts"]).strip()
        )
        if not clean_text and en <= st:
            continue
        clips.append(
            build_clip_from_transcript_selection(
                source_audio=source_audio,
                source_project=source_project,
                start=st,
                end=en,
                text=clean_text,
                speaker=grp["speaker"],
                words=words,
                track_role=track_role,
            )
        )
    return clips


def extract_clips_from_main_window(
    main_win: Any,
    start_sec: float,
    end_sec: float,
    plain_text: str,
) -> List[AssemblyClip]:
    """Build one or more AssemblyClips from a standard-project selection, preserving speaker turns."""
    audio_file = getattr(main_win, "audio_file", None)
    if not audio_file:
        return []

    st = max(0.0, float(start_sec or 0.0))
    en = max(st, float(end_sec or st))

    overlapping_segs: List[Tuple[int, Dict[str, Any], str]] = []
    candidate_words: List[Dict[str, Any]] = []
    word_speakers: List[str] = []
    best_seg_idx: Optional[int] = None
    best_seg: Optional[Dict[str, Any]] = None
    best_overlap = 0.0

    transcript = getattr(main_win, "transcript", None)
    if isinstance(transcript, dict):
        for idx, seg in enumerate(transcript.get("segments") or []):
            if not isinstance(seg, dict):
                continue
            seg_s = float(seg.get("start", 0.0) or 0.0)
            seg_e = float(seg.get("end", 0.0) or 0.0)
            if seg_e < st - 0.5:
                continue
            if seg_s > en + 0.5:
                break
            ov = min(en, seg_e) - max(st, seg_s)
            if ov > best_overlap:
                best_overlap = ov
                best_seg_idx = idx
                best_seg = seg
            seg_spk = _resolve_segment_speaker(main_win, idx, seg, seg_s, seg_e)
            if ov > 0.0:
                overlapping_segs.append((idx, seg, seg_spk))
            for w in seg.get("words") or []:
                if isinstance(w, dict):
                    ws = float(w.get("start", seg_s) or seg_s)
                    we = float(w.get("end", ws) or ws)
                    if we >= st - 0.5 and ws <= en + 0.5:
                        w_copy = dict(w)
                        w_copy["_rtvs_spk"] = seg_spk
                        candidate_words.append(w_copy)
                        word_speakers.append(seg_spk)

    source_project = getattr(main_win, "project_file", None)

    # Check if selection spans multiple distinct speakers
    aligned_words = _align_words_to_plain_text(candidate_words, plain_text, st, en)
    distinct_speakers = {
        str(w.get("_rtvs_spk") or "").strip()
        for w in aligned_words
        if str(w.get("_rtvs_spk") or "").strip()
    }
    if not distinct_speakers and overlapping_segs:
        distinct_speakers = {spk for _, _, spk in overlapping_segs if spk}

    if len(distinct_speakers) >= 2:
        turns: List[Dict[str, Any]] = []
        if aligned_words:
            for w in aligned_words:
                w_spk = str(w.get("_rtvs_spk") or "").strip()
                clean_w = {k: v for k, v in w.items() if k != "_rtvs_spk"}
                ws = float(clean_w.get("start", st) or st)
                we = float(clean_w.get("end", ws) or ws)
                turns.append(
                    {
                        "speaker": w_spk,
                        "start": ws,
                        "end": we,
                        "words": [clean_w],
                        "text": str(clean_w.get("word") or clean_w.get("text") or "").strip(),
                    }
                )
        else:
            for _, seg, seg_spk in overlapping_segs:
                seg_s = max(st, float(seg.get("start", st) or st))
                seg_e = min(en, float(seg.get("end", en) or en))
                seg_txt = str(seg.get("text") or "").strip()
                if seg_txt and seg_e > seg_s:
                    turns.append(
                        {
                            "speaker": seg_spk,
                            "start": seg_s,
                            "end": seg_e,
                            "words": [],
                            "text": seg_txt,
                        }
                    )
        multi_clips = _group_speaker_turns_into_clips(
            turns,
            source_audio=audio_file,
            source_project=source_project,
        )
        if multi_clips:
            return multi_clips

    # Single-speaker selection path
    clean_words = [{k: v for k, v in w.items() if k != "_rtvs_spk"} for w in aligned_words]
    snapped_start = st
    snapped_end = en
    if clean_words:
        w_first = float(clean_words[0].get("start", st) or st)
        w_last = float(clean_words[-1].get("end", en) or en)
        if w_last > w_first + 0.02:
            snapped_start = w_first
            snapped_end = w_last

    speaker = _resolve_segment_speaker(main_win, best_seg_idx, best_seg, snapped_start, snapped_end)
    clean_text = " ".join(str(w.get("word") or w.get("text") or "").strip() for w in clean_words).strip() or plain_text

    return [
        build_clip_from_transcript_selection(
            source_audio=audio_file,
            source_project=source_project,
            start=snapped_start,
            end=snapped_end,
            text=clean_text,
            speaker=speaker,
            words=clean_words,
        )
    ]


def extract_clip_from_main_window(
    main_win: Any,
    start_sec: float,
    end_sec: float,
    plain_text: str,
) -> Optional[AssemblyClip]:
    """Build an AssemblyClip from a standard-project selection (single-clip compatibility wrapper)."""
    clips = extract_clips_from_main_window(main_win, start_sec, end_sec, plain_text)
    return clips[0] if clips else None


def _make_non_speech_audio_clip(
    source_audio: Any,
    source_project: Any,
    start_sec: float,
    end_sec: float,
    label: str,
) -> AssemblyClip:
    rel_audio, abs_audio = make_portable_path(source_audio)
    rel_proj, abs_proj = make_portable_path(source_project) if source_project else ("", "")
    return AssemblyClip(
        clip_type=CLIP_TYPE_AUDIO,
        source_audio=rel_audio,
        source_audio_abs=abs_audio,
        source_project=rel_proj,
        source_project_abs=abs_proj,
        start=round(max(0.0, float(start_sec)), 4),
        end=round(max(float(start_sec) + 0.05, float(end_sec)), 4),
        speaker="Audio / Music",
        text=label,
        words=[],
        track_role=TRACK_ROLE_NAT_SOUND,
    )


def extract_full_transcript_clips(
    main_win: Any,
    *,
    preserve_non_speech: bool = False,
) -> List[AssemblyClip]:
    """Convert the entire active transcript into contiguous speaker-turn AssemblyClips.

    When `preserve_non_speech=True`, preserves 100% of the source recording from 0:00
    through `main_win.duration` by inserting playable Nat Sound clips for leading
    intro audio, long non-speech/music breaks (>= 1.5s), and trailing outro audio,
    while seamlessly bridging short natural pauses (< 1.5s) between speaker turns.
    """
    audio_file = getattr(main_win, "audio_file", None)
    transcript = getattr(main_win, "transcript", None)
    if not audio_file or not isinstance(transcript, dict):
        return []
    segments = transcript.get("segments") or []
    if not segments:
        return []

    turns: List[Dict[str, Any]] = []
    curr_speaker_name = ""
    for idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        seg_s = max(0.0, float(seg.get("start", 0.0) or 0.0))
        seg_e = max(seg_s, float(seg.get("end", seg_s) or seg_s))
        seg_spk = _resolve_segment_speaker(main_win, idx, seg, seg_s, seg_e)
        # Match Standard View's speaker inheritance across unassigned/empty segments
        if not seg_spk and curr_speaker_name:
            seg_spk = curr_speaker_name
        elif seg_spk:
            curr_speaker_name = seg_spk

        seg_words = [
            dict(w)
            for w in (seg.get("words") or [])
            if isinstance(w, dict) and str(w.get("word") if w.get("word") is not None else w.get("text", "")).strip()
        ]
        seg_text = str(seg.get("text") or "").strip()
        if not seg_words and seg_text:
            raw_tokens = seg_text.split()
            n_toks = len(raw_tokens)
            span = max(0.0, seg_e - seg_s)
            step = (span / n_toks) if n_toks > 0 else 0.0
            seg_words = [
                {
                    "word": tok,
                    "start": round(seg_s + (i * step), 4),
                    "end": round(seg_s + ((i + 1) * step), 4),
                }
                for i, tok in enumerate(raw_tokens)
            ]
        if not seg_text and seg_words:
            seg_text = " ".join(str(w.get("word") or w.get("text") or "").strip() for w in seg_words).strip()
        if not seg_text and seg_e <= seg_s:
            continue
        if seg.get("manual_paragraph_break") and seg_words:
            seg_words[0]["manual_paragraph_break"] = True
        turns.append(
            {
                "speaker": seg_spk,
                "start": seg_s,
                "end": seg_e,
                "words": seg_words,
                "text": seg_text,
            }
        )

    src_proj = getattr(main_win, "project_file", None)
    speech_clips = _group_speaker_turns_into_clips(
        turns,
        source_audio=audio_file,
        source_project=src_proj,
        track_role=TRACK_ROLE_INTERVIEW,
    )
    if not preserve_non_speech or not speech_clips:
        return speech_clips

    total_duration = float(getattr(main_win, "duration", 0.0) or 0.0)
    full_clips: List[AssemblyClip] = []

    # 1. Leading audio before the first spoken segment (0.0 -> first.start)
    first_clip = speech_clips[0]
    if first_clip.start >= 0.25:
        full_clips.append(
            _make_non_speech_audio_clip(
                audio_file, src_proj, 0.0, first_clip.start, "[Intro / Non-Speech Audio]"
            )
        )
    elif first_clip.start > 0.01:
        first_clip.start = 0.0

    # 2. Speech clips + inter-turn gaps
    for i, clip in enumerate(speech_clips):
        if i > 0 and full_clips:
            prev_clip = full_clips[-1]
            gap = clip.start - prev_clip.end
            if gap >= 1.5:
                full_clips.append(
                    _make_non_speech_audio_clip(
                        audio_file, src_proj, prev_clip.end, clip.start, "[Non-Speech Audio]"
                    )
                )
            elif gap > 0.01:
                prev_clip.end = round(clip.start, 4)
        full_clips.append(clip)

    # 3. Trailing audio after the last spoken segment (last.end -> total_duration)
    if full_clips and total_duration > full_clips[-1].end:
        tail_gap = total_duration - full_clips[-1].end
        if tail_gap >= 0.25:
            full_clips.append(
                _make_non_speech_audio_clip(
                    audio_file, src_proj, full_clips[-1].end, total_duration, "[Outro / Non-Speech Audio]"
                )
            )
        elif tail_gap > 0.01:
            full_clips[-1].end = round(total_duration, 4)

    return full_clips


def _format_clipboard_ts(seconds: float, *, include_millis: bool = False) -> str:
    total = max(0.0, float(seconds or 0.0))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60.0
    if include_millis:
        if hours > 0:
            return f"[{hours:02d}:{minutes:02d}:{secs:06.3f}]"
        return f"[{minutes:02d}:{secs:06.3f}]"
    if hours > 0:
        return f"[{hours:02d}:{minutes:02d}:{int(secs):02d}]"
    return f"[{minutes:02d}:{int(secs):02d}]"


def _render_formatted_clip_text_html(text: str, formatting: Optional[Sequence[Dict[str, Any]]] = None) -> str:
    """Render clip text with inline bold/italic/underline/highlight spans as clean light-mode HTML."""
    import html as _html

    raw = str(text or "")
    if not raw:
        return ""
    spans = [s for s in (formatting or []) if isinstance(s, dict)]
    if not spans:
        return _html.escape(raw).replace("\n", "<br>")

    n = len(raw)
    boundaries = {0, n}
    for sp in spans:
        try:
            s = max(0, min(n, int(sp.get("start", 0))))
            e = max(s, min(n, int(sp.get("end", 0))))
            if e > s:
                boundaries.add(s)
                boundaries.add(e)
        except (TypeError, ValueError):
            continue
    pts = sorted(boundaries)
    out: List[str] = []
    for i in range(len(pts) - 1):
        seg_s, seg_e = pts[i], pts[i + 1]
        if seg_e <= seg_s:
            continue
        chunk_html = _html.escape(raw[seg_s:seg_e]).replace("\n", "<br>")
        is_b = is_i = is_u = False
        hl_color = ""
        for sp in spans:
            try:
                sp_s = int(sp.get("start", 0))
                sp_e = int(sp.get("end", 0))
            except (TypeError, ValueError):
                continue
            if sp_s <= seg_s and seg_e <= sp_e:
                if sp.get("bold"):
                    is_b = True
                if sp.get("italic"):
                    is_i = True
                if sp.get("underline"):
                    is_u = True
                if sp.get("highlight"):
                    hl_color = str(sp.get("highlight") or "").strip()
        if is_b:
            chunk_html = f"<b>{chunk_html}</b>"
        if is_i:
            chunk_html = f"<i>{chunk_html}</i>"
        if is_u:
            chunk_html = f"<u>{chunk_html}</u>"
        if hl_color:
            chunk_html = f'<span style="background-color:{_html.escape(hl_color)};color:#000000;">{chunk_html}</span>'
        out.append(chunk_html)
    return "".join(out)


def _format_narration_est_short(seconds: float) -> str:
    sec = max(0.0, float(seconds or 0.0))
    if sec <= 0.0:
        return "~0s"
    total_int = max(1, int(round(sec)))
    if total_int < 60:
        return f"~{total_int}s"
    mins, rem = divmod(total_int, 60)
    return f"~{mins}:{rem:02d}"


def format_clips_for_clipboard(
    clips: Sequence[AssemblyClip],
    *,
    show_timestamps: bool = True,
    show_millis: bool = False,
    show_speakers: bool = True,
    colorize_speakers: bool = True,
    show_source_times: bool = False,
    show_source_file_names: bool = False,
    show_deleted_cuts: bool = False,
    copy_deleted_cuts_mode: str = "omit",
    copy_timestamp_mode: str = "follow_view",
    preview_offset_map: Optional[Dict[str, tuple[float, float]]] = None,
    narration_wpm: float = 150.0,
) -> tuple[str, str]:
    """Format Story Builder clips as `(plain_text, rich_html)` matching Standard Mode clipboard rules.

    Produces clean light-mode HTML (`#000000` body text, `#545b66` muted timestamps, bold speaker
    labels, inline bold/italic/underline/highlight/strikethrough, and distinct green-tinted cards
    for unrecorded narration blocks) ready for Word and Google Docs.
    """
    import html as _html
    from speaker_palette import SpeakerColorAssigner

    del_mode = str(copy_deleted_cuts_mode or "omit").strip().lower()
    include_soft_cuts = (del_mode == "strikethrough") or (del_mode == "follow_view" and bool(show_deleted_cuts))
    ts_mode = str(copy_timestamp_mode or "follow_view").strip().lower()
    wpm_val = max(30.0, float(narration_wpm or 150.0))
    offsets = preview_offset_map or {}
    assigner = SpeakerColorAssigner() if colorize_speakers else None

    plain_paras: List[str] = []
    html_paras: List[str] = []

    cur_plain_parts: List[str] = []
    cur_html_parts: List[str] = []
    cur_header_plain = ""
    cur_header_html = ""
    cur_is_narration = False
    last_speaker_key: Optional[tuple] = None
    running_asm_sec = 0.0

    def _flush_para() -> None:
        nonlocal cur_plain_parts, cur_html_parts, cur_header_plain, cur_header_html, cur_is_narration
        body_plain = " ".join(p for p in cur_plain_parts if p).strip()
        body_html = " ".join(p for p in cur_html_parts if p).strip()
        if body_plain or body_html:
            if cur_header_plain:
                plain_paras.append(f"{cur_header_plain}\n{body_plain}".strip())
            else:
                plain_paras.append(body_plain)
            if cur_is_narration:
                p_style = (
                    "margin:0 0 10px 0;padding:6px 10px;border-left:3px solid #16a34a;"
                    "background-color:#f0fdf4;color:#14532d;font-family:'Segoe UI',Arial,sans-serif;font-size:11pt;"
                )
            else:
                p_style = (
                    "margin:0 0 10px 0;color:#000000;font-family:'Segoe UI',Arial,sans-serif;font-size:11pt;"
                )
            if cur_header_html:
                html_paras.append(f'<p style="{p_style}">{cur_header_html}<br>{body_html}</p>')
            else:
                html_paras.append(f'<p style="{p_style}">{body_html}</p>')
        cur_plain_parts = []
        cur_html_parts = []
        cur_header_plain = ""
        cur_header_html = ""
        cur_is_narration = False

    for clip in (clips or []):
        is_cut = bool(getattr(clip, "is_soft_cut", False))
        if clip.is_silence:
            running_asm_sec += clip.duration()
            continue
        if is_cut and not include_soft_cuts:
            continue

        text = str(clip.text or "").strip()
        if not text:
            if not is_cut and clip.is_audio:
                running_asm_sec += clip.duration()
            continue

        asm_start = offsets[clip.id][0] if clip.id in offsets else running_asm_sec
        src_start = float(clip.effective_start) if clip.is_audio else 0.0
        if not is_cut:
            running_asm_sec += clip.duration(narration_wpm=wpm_val)

        spk_label = str(clip.speaker or "").strip()
        cur_key = (bool(clip.is_audio), spk_label.lower())
        is_inline = bool(getattr(clip, "inline_continuation", False)) and bool(cur_plain_parts) and (cur_key == last_speaker_key)

        if not is_inline:
            _flush_para()
            cur_is_narration = not bool(clip.is_audio)
            hdr_plain_bits: List[str] = []
            hdr_html_bits: List[str] = []

            if cur_is_narration:
                nar_spk = spk_label or "Narration"
                wc = len(text.split())
                est_str = _format_narration_est_short(clip.duration(narration_wpm=wpm_val))
                word_lbl = "word" if wc == 1 else "words"
                hdr_plain_bits.append(f"{nar_spk} (Unrecorded · {est_str}, {wc} {word_lbl}):")
                hdr_html_bits.append(
                    f'<span style="color:#15803d;font-weight:bold;font-style:italic;">'
                    f'{_html.escape(nar_spk)} (Unrecorded)</span>'
                    f' <span style="color:#545b66;font-size:9pt;">&middot; {_html.escape(est_str)} '
                    f'({wc} {word_lbl} @ {int(round(wpm_val))} WPM)</span>'
                )
            else:
                if show_timestamps and clip.is_audio:
                    if ts_mode == "both":
                        ts_p = f"{_format_clipboard_ts(asm_start, include_millis=show_millis)} (src {_format_clipboard_ts(src_start, include_millis=show_millis)[1:-1]})"
                    elif ts_mode == "source" or (ts_mode == "follow_view" and show_source_times):
                        ts_p = _format_clipboard_ts(src_start, include_millis=show_millis)
                    else:
                        ts_p = _format_clipboard_ts(asm_start, include_millis=show_millis)
                    hdr_plain_bits.append(ts_p)
                    hdr_html_bits.append(f'<span style="color:#545b66;font-weight:bold;">{_html.escape(ts_p)}</span>')

                if show_speakers and spk_label:
                    spk_color = (
                        assigner.get_hex(spk_label, dark_mode=False, high_contrast=False)
                        if assigner is not None
                        else "#205493"
                    )
                    hdr_plain_bits.append(f"{spk_label}:")
                    hdr_html_bits.append(f'<span style="color:{spk_color};font-weight:bold;">{_html.escape(spk_label)}</span>')

                if show_source_file_names and clip.is_audio:
                    raw_src = str(clip.source_audio_abs or clip.source_audio or "").strip()
                    if raw_src:
                        src_name = Path(raw_src).name
                        hdr_plain_bits.append(f"[{src_name}]")
                        hdr_html_bits.append(f'<span style="color:#545b66;font-size:9pt;">&middot; {_html.escape(src_name)}</span>')

            cur_header_plain = " ".join(hdr_plain_bits)
            cur_header_html = " ".join(hdr_html_bits)
            last_speaker_key = cur_key

        if is_cut:
            cur_plain_parts.append(text)
            cur_html_parts.append(f'<s style="color:#64748b;">{_html.escape(text)}</s>')
        else:
            cur_plain_parts.append(text)
            cur_html_parts.append(_render_formatted_clip_text_html(text, getattr(clip, "formatting", None)))

    _flush_para()

    plain_out = "\n\n".join(plain_paras)
    if html_paras:
        html_out = (
            '<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
            '<body style="color:#000000;background-color:#ffffff;">'
            + "".join(html_paras)
            + "</body></html>"
        )
    else:
        html_out = ""
    return (plain_out, html_out)


def format_clips_as_plain_text(clips: Sequence[AssemblyClip]) -> str:
    """Format clips as clean plain text for pasting into external editors."""
    blocks: List[str] = []
    for clip in clips:
        text = str(clip.text or "").strip()
        if clip.is_audio:
            ts = f"[{_format_timestamp_short(clip.start)} - {_format_timestamp_short(clip.end)}]"
            prefix = f"{ts} {clip.speaker}:" if clip.speaker else ts
            blocks.append(f"{prefix} {text}".strip())
        else:
            if clip.speaker:
                blocks.append(f"{clip.speaker}: {text}".strip())
            elif text:
                blocks.append(text)
    return "\n\n".join(b for b in blocks if b)


def serialize_clips_payload(clips: Sequence[AssemblyClip]) -> bytes:
    """Serialize one or more AssemblyClip objects into UTF-8 JSON bytes for the custom MIME type."""
    payload = {
        "schema": CLIPBOARD_SCHEMA_VERSION,
        "kind": "rtvs_assembly_clips",
        "clips": [clip.to_dict(base_dir=None) for clip in clips],
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def deserialize_clips_payload(raw: bytes | bytearray | str | None) -> List[AssemblyClip]:
    """Parse UTF-8 JSON bytes/string from `application/x-rtvs-clip+json` into AssemblyClip list.

    Assigns fresh clip IDs so pasting the same clip multiple times creates
    distinct editable instances.
    """
    if not raw:
        return []
    try:
        if isinstance(raw, (bytes, bytearray)):
            text = bytes(raw).decode("utf-8")
        else:
            text = str(raw)
        data = json.loads(text)
    except Exception:
        return []

    raw_clips: List[Dict[str, Any]] = []
    if isinstance(data, dict):
        if data.get("kind") == "rtvs_assembly_clips" and isinstance(data.get("clips"), list):
            raw_clips = [c for c in data["clips"] if isinstance(c, dict)]
        elif "source_audio" in data or "clip_type" in data:
            raw_clips = [data]
    elif isinstance(data, list):
        raw_clips = [c for c in data if isinstance(c, dict)]

    result: List[AssemblyClip] = []
    for entry in raw_clips:
        try:
            cloned = dict(entry)
            cloned.pop("id", None)  # Ensure each paste gets a unique clip ID
            result.append(AssemblyClip.from_dict(cloned))
        except Exception:
            continue
    return result


def parse_clipboard_content(
    mime_bytes: Optional[bytes | bytearray | str] = None,
    plain_text: Optional[str] = None,
    default_wpm: float = DEFAULT_NARRATION_WPM,
) -> Tuple[List[AssemblyClip], str]:
    """Smart-paste resolver returning `(clips, source_kind)`.

    `source_kind` is one of:
      - `"rtvs_clip"`: structured RTVS audio/narration clip payload
      - `"plain_text"`: external plain text auto-converted to a Narration/Script card
      - `"empty"`: nothing usable on the clipboard
    """
    if mime_bytes:
        parsed = deserialize_clips_payload(mime_bytes)
        if parsed:
            return (parsed, "rtvs_clip")

    cleaned = str(plain_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if cleaned:
        narration_clip = AssemblyClip(
            clip_type=CLIP_TYPE_NARRATION,
            track_role=TRACK_ROLE_NARRATION,
            text=cleaned,
        )
        # Ensure duration calculation works with caller's WPM if needed later;
        # leave estimated_duration=None so it tracks dynamic text edits.
        _ = default_wpm
        return ([narration_clip], "plain_text")

    return ([], "empty")


def copy_clips_to_clipboard(clips: Sequence[AssemblyClip], clipboard: Any = None) -> bool:
    """Write clips to the OS clipboard in both `text/plain` and `application/x-rtvs-clip+json`."""
    clip_list = list(clips)
    if not clip_list:
        return False

    payload_bytes = serialize_clips_payload(clip_list)
    plain_text = format_clips_as_plain_text(clip_list)

    from PySide6.QtCore import QByteArray, QMimeData
    from PySide6.QtWidgets import QApplication

    target_cb = clipboard if clipboard is not None else QApplication.clipboard()
    if target_cb is None:
        return False

    mime = QMimeData()
    mime.setText(plain_text)
    mime.setData(RTVS_CLIP_MIME_TYPE, QByteArray(payload_bytes))
    target_cb.setMimeData(mime)
    return True


def paste_clips_from_clipboard(
    clipboard: Any = None,
    default_wpm: float = DEFAULT_NARRATION_WPM,
) -> Tuple[List[AssemblyClip], str]:
    """Read clips from the OS clipboard using Smart Paste."""
    from PySide6.QtWidgets import QApplication

    target_cb = clipboard if clipboard is not None else QApplication.clipboard()
    if target_cb is None:
        return ([], "empty")

    mime = target_cb.mimeData()
    if mime is None:
        return ([], "empty")

    mime_bytes: Optional[bytes] = None
    try:
        if mime.hasFormat(RTVS_CLIP_MIME_TYPE):
            raw_ba = mime.data(RTVS_CLIP_MIME_TYPE)
            mime_bytes = bytes(raw_ba.data()) if hasattr(raw_ba, "data") else bytes(raw_ba)
    except Exception:
        mime_bytes = None

    plain_text: Optional[str] = None
    try:
        if mime.hasText():
            plain_text = mime.text()
    except Exception:
        plain_text = None

    return parse_clipboard_content(
        mime_bytes=mime_bytes,
        plain_text=plain_text,
        default_wpm=default_wpm,
    )
