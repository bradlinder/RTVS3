"""assembly/trim_engine.py — Headless Word-Level Trimming, Clip Splitting & Document Reconciler.

100% headless engine (zero PySide6/Qt GUI dependencies) that powers the Descript-style
single-document Word-processor Story Builder:
  - Synthesizes proportional per-word timestamps whenever a clip lacks ASR word timings.
  - Trims edges or splits audio clips when words/phrases are deleted mid-clip.
  - Splits an audio clip cleanly at any word boundary (e.g. pressing Enter to insert narration).
  - Reconciles a flat stream of styled document runs back into an ordered `List[AssemblyClip]`.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import (
    CLIP_TYPE_AUDIO,
    CLIP_TYPE_NARRATION,
    CLIP_TYPE_SILENCE,
    MIN_SILENCE_DURATION,
    TRACK_ROLE_INTERVIEW,
    TRACK_ROLE_NARRATION,
    AssemblyClip,
)

_MIN_AUDIO_SPAN = 0.02


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def ensure_clip_words(clip: AssemblyClip) -> List[Dict[str, Any]]:
    """Return a clean list of per-word timing dicts covering `clip.text` within `[start, end]`.

    If `clip.words` already contains valid timed entries, normalizes and clamps
    them into `[clip.start, clip.end]`. Otherwise, interpolates word timings
    proportionally by character length across `clip.text`.
    """
    start_f = max(0.0, float(clip.start or 0.0))
    end_f = max(start_f, float(clip.end or start_f))

    if clip.words:
        timed: List[Dict[str, Any]] = []
        for raw in clip.words:
            if not isinstance(raw, dict):
                continue
            w_text = str(raw.get("word") if raw.get("word") is not None else raw.get("text", "")).strip()
            if not w_text:
                continue
            try:
                ws = float(raw.get("start", start_f))
                we = float(raw.get("end", ws))
            except (TypeError, ValueError):
                ws, we = start_f, start_f
            ws = max(start_f, min(end_f, ws))
            we = max(ws, min(end_f, we))
            entry: Dict[str, Any] = {"word": w_text, "start": round(ws, 4), "end": round(we, 4)}
            if raw.get("speaker"):
                entry["speaker"] = str(raw["speaker"])
            if raw.get("manual_paragraph_break"):
                entry["manual_paragraph_break"] = True
            timed.append(entry)
        if timed:
            return timed

    tokens = re.findall(r"\S+", str(clip.text or "").strip())
    if not tokens:
        return []
    total_dur = max(0.0, end_f - start_f)
    weights = [max(1, len(tok)) for tok in tokens]
    total_weight = float(sum(weights))
    cursor = start_f
    result: List[Dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        span = (total_dur * (w / total_weight)) if total_weight > 0 else 0.0
        nxt = min(end_f, cursor + span)
        result.append({"word": tok, "start": round(cursor, 4), "end": round(nxt, 4)})
        cursor = nxt
    if result:
        result[-1]["end"] = round(end_f, 4)
    return result


def trim_or_split_clip_by_word_indices(
    clip: AssemblyClip,
    kept_indices: Sequence[int],
) -> List[AssemblyClip]:
    """Return 0, 1 (edge-trimmed), or N (mid-split) AssemblyClips for the surviving word indices."""
    if not clip.is_audio:
        return [clip]
    words = ensure_clip_words(clip)
    if not words:
        return [clip] if kept_indices else []

    valid_sorted = sorted({int(i) for i in kept_indices if 0 <= int(i) < len(words)})
    if not valid_sorted:
        return []

    runs: List[List[int]] = []
    cur_run: List[int] = [valid_sorted[0]]
    for idx in valid_sorted[1:]:
        if idx == cur_run[-1] + 1:
            cur_run.append(idx)
        else:
            runs.append(cur_run)
            cur_run = [idx]
    runs.append(cur_run)

    total_words = len(words)
    out_clips: List[AssemblyClip] = []
    for run_pos, run in enumerate(runs):
        first_i, last_i = run[0], run[-1]
        sub_words = [dict(words[i]) for i in run]
        new_start = clip.start if first_i == 0 else float(sub_words[0]["start"])
        new_end = clip.end if last_i == total_words - 1 else float(sub_words[-1]["end"])
        if new_end < new_start + _MIN_AUDIO_SPAN:
            new_end = min(clip.end, new_start + _MIN_AUDIO_SPAN)
        new_pad_in = clip.pad_in if first_i == 0 else 0.0
        new_pad_out = clip.pad_out if last_i == total_words - 1 else 0.0
        new_id = clip.id if (len(runs) == 1 and run_pos == 0) else _new_id()
        from .script_formatting import preserve_clip_annotations

        sub_text = " ".join(w["word"] for w in sub_words)
        sub_comments, sub_fmt = preserve_clip_annotations(
            clip, sub_text, keep_unanchored_comments=(run_pos == 0)
        )
        out_clips.append(
            AssemblyClip(
                id=new_id,
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=clip.source_audio,
                source_audio_abs=clip.source_audio_abs,
                source_project=clip.source_project,
                source_project_abs=clip.source_project_abs,
                start=new_start,
                end=new_end,
                speaker=clip.speaker,
                text=sub_text,
                words=sub_words,
                track_role=clip.track_role,
                pad_in=new_pad_in,
                pad_out=new_pad_out,
                notes=clip.notes,
                fade_in=clip.fade_in if run_pos == 0 else 0.0,
                fade_out=clip.fade_out if run_pos == len(runs) - 1 else 0.0,
                fade_curve=clip.fade_curve,
                is_muted=clip.is_muted,
                inline_continuation=clip.inline_continuation if run_pos == 0 else False,
                comments=sub_comments,
                formatting=sub_fmt,
            )
        )
    return out_clips


def split_clip_at_word_index(
    clip: AssemblyClip,
    split_index: int,
) -> Tuple[Optional[AssemblyClip], Optional[AssemblyClip]]:
    """Split an audio clip into `(left_clip, right_clip)` at `split_index`."""
    words = ensure_clip_words(clip)
    n = len(words)
    if n == 0 or split_index <= 0:
        return (None, clip)
    if split_index >= n:
        return (clip, None)
    left_list = trim_or_split_clip_by_word_indices(clip, list(range(0, split_index)))
    right_list = trim_or_split_clip_by_word_indices(clip, list(range(split_index, n)))
    return (left_list[0] if left_list else None, right_list[0] if right_list else None)


def reconcile_runs_to_clips(
    runs: Sequence[Dict[str, Any]],
    clip_meta_registry: Dict[str, Dict[str, Any]],
) -> List[AssemblyClip]:
    """Compile flat document runs from `QTextDocument` into an ordered `List[AssemblyClip]`."""
    from .script_formatting import normalize_format_spans, sanitize_highlight_name

    result: List[AssemblyClip] = []
    narration_buf: List[Tuple[int, str, Dict[str, Any], str]] = []
    audio_group: Optional[Dict[str, Any]] = None
    used_clip_ids: set[str] = set()

    def _run_style(run: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "bold": bool(run.get("bold", False)),
            "italic": bool(run.get("italic", False)),
            "underline": bool(run.get("underline", False)),
            "highlight": sanitize_highlight_name(run.get("highlight")),
        }

    def _flush_narration() -> None:
        if not narration_buf:
            return
        parts: List[str] = []
        raw_spans: List[Dict[str, Any]] = []
        last_blk: Optional[int] = None
        cursor_idx = 0
        orig_nar_id = ""
        for blk, txt, st_dict, n_cid in narration_buf:
            if n_cid and not orig_nar_id:
                orig_nar_id = n_cid
            if last_blk is not None and blk != last_blk:
                parts.append("\n")
                cursor_idx += 1
            parts.append(txt)
            end_idx = cursor_idx + len(txt)
            if st_dict["bold"] or st_dict["italic"] or st_dict["underline"] or st_dict["highlight"]:
                raw_spans.append({"start": cursor_idx, "end": end_idx, **st_dict})
            cursor_idx = end_idx
            last_blk = blk
        narration_buf.clear()
        full_raw = "".join(parts)
        lead_trim = len(full_raw) - len(full_raw.lstrip())
        combined = full_raw.strip()
        if combined:
            shifted_spans = [
                {
                    "start": max(0, sp["start"] - lead_trim),
                    "end": min(len(combined), sp["end"] - lead_trim),
                    "bold": sp["bold"],
                    "italic": sp["italic"],
                    "underline": sp["underline"],
                    "highlight": sp["highlight"],
                }
                for sp in raw_spans
                if sp["end"] > lead_trim
            ]
            meta_n = clip_meta_registry.get(orig_nar_id, {}) if orig_nar_id else {}
            ncid = orig_nar_id if orig_nar_id and orig_nar_id not in used_clip_ids else _new_id()
            used_clip_ids.add(ncid)
            result.append(
                AssemblyClip(
                    id=ncid,
                    clip_type=CLIP_TYPE_NARRATION,
                    track_role=TRACK_ROLE_NARRATION,
                    speaker=str(meta_n.get("speaker") or ""),
                    text=combined,
                    notes=str(meta_n.get("notes") or ""),
                    comments=[dict(c) for c in (meta_n.get("comments") or []) if isinstance(c, dict)],
                    formatting=normalize_format_spans(shifted_spans, text_len=len(combined)),
                )
            )

    def _flush_audio() -> None:
        nonlocal audio_group
        if audio_group is None:
            return
        grp = audio_group
        audio_group = None

        words_list: List[Dict[str, Any]] = []
        raw_audio_spans: List[Dict[str, Any]] = []
        char_pos = 0
        for tok in grp["tokens"]:
            w_clean = str(tok["text"]).strip()
            if not w_clean:
                continue
            if words_list:
                char_pos += 1  # single space separator
            w_start_c = char_pos
            w_end_c = char_pos + len(w_clean)
            st_dict = tok.get("style") or {}
            if st_dict.get("bold") or st_dict.get("italic") or st_dict.get("underline") or st_dict.get("highlight"):
                raw_audio_spans.append(
                    {
                        "start": w_start_c,
                        "end": w_end_c,
                        "bold": bool(st_dict.get("bold", False)),
                        "italic": bool(st_dict.get("italic", False)),
                        "underline": bool(st_dict.get("underline", False)),
                        "highlight": sanitize_highlight_name(st_dict.get("highlight")),
                    }
                )
            char_pos = w_end_c
            w_entry: Dict[str, Any] = {
                "word": w_clean,
                "start": round(float(tok["word_start"]), 4),
                "end": round(float(tok["word_end"]), 4),
            }
            if tok.get("manual_paragraph_break"):
                w_entry["manual_paragraph_break"] = True
            words_list.append(w_entry)
        if not words_list:
            return

        orig_id = grp["clip_id"]
        meta = clip_meta_registry.get(orig_id, {})
        orig_count = int(meta.get("orig_word_count") or 0)
        first_idx = grp["first_word_idx"]
        last_idx = grp["last_word_idx"]

        start_s = (
            float(meta.get("orig_start", words_list[0]["start"]))
            if first_idx == 0 and "orig_start" in meta
            else float(words_list[0]["start"])
        )
        end_s = (
            float(meta.get("orig_end", words_list[-1]["end"]))
            if orig_count > 0 and last_idx == orig_count - 1 and "orig_end" in meta
            else float(words_list[-1]["end"])
        )
        if end_s < start_s + _MIN_AUDIO_SPAN:
            end_s = start_s + _MIN_AUDIO_SPAN

        pad_in = float(meta.get("pad_in", 0.0) or 0.0) if first_idx == 0 else 0.0
        pad_out = float(meta.get("pad_out", 0.0) or 0.0) if (orig_count > 0 and last_idx == orig_count - 1) else 0.0
        fade_in = float(meta.get("fade_in", 0.0) or 0.0) if first_idx == 0 else 0.0
        fade_out = float(meta.get("fade_out", 0.0) or 0.0) if (orig_count > 0 and last_idx == orig_count - 1) else 0.0
        fade_curve = str(meta.get("fade_curve", "linear") or "linear")
        is_muted = bool(meta.get("is_muted", False))

        cid = orig_id if orig_id and orig_id not in used_clip_ids else _new_id()
        is_primary_for_orig = bool(orig_id and orig_id not in used_clip_ids)
        used_clip_ids.add(cid)
        joined_text = " ".join(w["word"] for w in words_list)

        result.append(
            AssemblyClip(
                id=cid,
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=str(meta.get("source_audio") or ""),
                source_audio_abs=str(meta.get("source_audio_abs") or ""),
                source_project=str(meta.get("source_project") or ""),
                source_project_abs=str(meta.get("source_project_abs") or ""),
                start=start_s,
                end=end_s,
                speaker=str(meta.get("speaker") or ""),
                text=joined_text,
                words=words_list,
                track_role=str(meta.get("track_role") or TRACK_ROLE_INTERVIEW),
                pad_in=pad_in,
                pad_out=pad_out,
                fade_in=fade_in,
                fade_out=fade_out,
                fade_curve=fade_curve,
                notes=str(meta.get("notes") or ""),
                is_soft_cut=bool(grp.get("is_soft_cut", False)),
                is_muted=is_muted,
                inline_continuation=bool(grp.get("inline_continuation", False)),
                comments=[dict(c) for c in (meta.get("comments") or []) if isinstance(c, dict)] if (first_idx == 0 or is_primary_for_orig) else [],
                formatting=normalize_format_spans(raw_audio_spans, text_len=len(joined_text)),
            )
        )

    last_audio_blk: Optional[int] = None
    for run in runs:
        if bool(run.get("is_section")):
            _flush_audio()
            _flush_narration()
            sec_title = str(run.get("text") or "").strip()
            if sec_title:
                orig_sec_id = str(run.get("clip_id") or "")
                sec_id = orig_sec_id if orig_sec_id and orig_sec_id not in used_clip_ids else _new_id()
                used_clip_ids.add(sec_id)
                result.append(AssemblyClip.make_section(sec_title, clip_id=sec_id))
            last_audio_blk = None
            continue

        if bool(run.get("is_silence")):
            _flush_audio()
            _flush_narration()
            sil_dur = max(MIN_SILENCE_DURATION, float(run.get("silence_duration", 0.5) or 0.5))
            orig_sid = str(run.get("clip_id") or "")
            sid = orig_sid if orig_sid and orig_sid not in used_clip_ids else _new_id()
            used_clip_ids.add(sid)
            result.append(AssemblyClip.make_silence(sil_dur, clip_id=sid))
            last_audio_blk = None
            continue

        is_audio = bool(run.get("is_audio"))
        text = str(run.get("text") or "")
        blk = int(run.get("block_idx", 0))

        if not is_audio:
            if text.strip() == "" and audio_group is not None and audio_group["block_idx"] == blk:
                continue
            _flush_audio()
            if text:
                narration_buf.append((blk, text, _run_style(run), str(run.get("clip_id") or "")))
                last_audio_blk = None
            continue

        if text.strip() == "":
            continue
        _flush_narration()

        cid = str(run.get("clip_id") or "")
        w_idx = int(run.get("word_idx", 0))
        ws = float(run.get("word_start", 0.0) or 0.0)
        we = float(run.get("word_end", ws) or ws)
        is_sc = bool(run.get("is_soft_cut", False))
        auto_para = bool(run.get("auto_para_break", False))
        manual_para = bool(run.get("manual_paragraph_break", False))
        r_style = _run_style(run)

        same_logical_block = (
            audio_group is not None
            and (audio_group["block_idx"] == blk or (auto_para and blk > audio_group["block_idx"]))
        )
        can_append = (
            same_logical_block
            and audio_group["clip_id"] == cid
            and bool(audio_group.get("is_soft_cut", False)) == is_sc
            and (w_idx == audio_group["last_word_idx"] or w_idx == audio_group["last_word_idx"] + 1)
        )

        if can_append:
            audio_group["block_idx"] = blk
            if w_idx == audio_group["last_word_idx"] and audio_group["tokens"]:
                audio_group["tokens"][-1]["text"] += text
                if manual_para:
                    audio_group["tokens"][-1]["manual_paragraph_break"] = True
            else:
                tok_entry: Dict[str, Any] = {"text": text, "word_start": ws, "word_end": we, "style": r_style}
                if manual_para:
                    tok_entry["manual_paragraph_break"] = True
                audio_group["tokens"].append(tok_entry)
                audio_group["last_word_idx"] = w_idx
        else:
            prev_blk = audio_group["block_idx"] if audio_group is not None else last_audio_blk
            _flush_audio()
            same_line_cont = bool(prev_blk is not None and blk == prev_blk)
            tok_entry = {"text": text, "word_start": ws, "word_end": we, "style": r_style}
            if manual_para:
                tok_entry["manual_paragraph_break"] = True
            audio_group = {
                "clip_id": cid,
                "block_idx": blk,
                "is_soft_cut": is_sc,
                "inline_continuation": same_line_cont,
                "first_word_idx": w_idx,
                "last_word_idx": w_idx,
                "tokens": [tok_entry],
            }
        last_audio_blk = blk

    _flush_audio()
    _flush_narration()
    return result


def cut_time_range_from_clips(
    clips: Sequence[AssemblyClip],
    preview_offsets: Sequence[Dict[str, Any]],
    cut_start: float,
    cut_end: float,
) -> List[AssemblyClip]:
    """Remove a highlighted `[cut_start, cut_end]` span on the stitched preview waveform.

    Maps preview timeline offsets back to source media times. Assigns fresh clip IDs
    to trimmed/split clips so `StoryScriptDocumentEdit._clip_meta` retains the original
    metadata for 1-keystroke `Ctrl+Z` undo.
    """
    c_start = max(0.0, float(cut_start or 0.0))
    c_end = max(c_start, float(cut_end or c_start))
    if c_end <= c_start + _MIN_AUDIO_SPAN:
        return list(clips)

    offset_map: Dict[str, Tuple[float, float]] = {
        str(o["clip_id"]): (float(o["timeline_start"]), float(o["timeline_end"]))
        for o in (preview_offsets or [])
        if isinstance(o, dict) and o.get("clip_id")
    }

    out: List[AssemblyClip] = []
    for clip in clips:
        if clip.is_silence and clip.id in offset_map:
            tl_start, tl_end = offset_map[clip.id]
            if c_end <= tl_start + 0.01 or c_start >= tl_end - 0.01:
                out.append(clip)
                continue
            ov_s = max(tl_start, c_start)
            ov_e = min(tl_end, c_end)
            rem = (tl_end - tl_start) - max(0.0, ov_e - ov_s)
            if rem >= MIN_SILENCE_DURATION:
                out.append(AssemblyClip.make_silence(rem))
            continue

        if not clip.is_audio or clip.id not in offset_map:
            out.append(clip)
            continue

        tl_start, tl_end = offset_map[clip.id]
        if c_end <= tl_start + 0.01 or c_start >= tl_end - 0.01:
            out.append(clip)
            continue

        ov_s = max(tl_start, c_start)
        ov_e = min(tl_end, c_end)
        eff_s = clip.effective_start
        eff_e = clip.effective_end
        src_cut_s = eff_s + (ov_s - tl_start)
        src_cut_e = eff_s + (ov_e - tl_start)

        # Full cover -> drop clip
        if src_cut_s <= eff_s + 0.03 and src_cut_e >= eff_e - 0.03:
            continue

        words = list(clip.words) if clip.words else ensure_clip_words(clip)

        def _word_kept_for_head(w: Dict[str, Any]) -> bool:
            ws = float(w.get("start", 0.0) or 0.0)
            we = float(w.get("end", ws) or ws)
            dur = max(0.01, we - ws)
            cut_ov = max(0.0, min(we, src_cut_e) - max(ws, src_cut_s))
            return (cut_ov / dur) < 0.80 and we > src_cut_e - 0.02

        def _word_kept_for_tail(w: Dict[str, Any]) -> bool:
            ws = float(w.get("start", 0.0) or 0.0)
            we = float(w.get("end", ws) or ws)
            dur = max(0.01, we - ws)
            cut_ov = max(0.0, min(we, src_cut_e) - max(ws, src_cut_s))
            return (cut_ov / dur) < 0.80 and ws < src_cut_s + 0.02

        from .script_formatting import preserve_clip_annotations

        # Head trim (including tiny <0.15s edge slivers)
        if src_cut_s <= eff_s + 0.15:
            kept = [dict(w) for w in words if _word_kept_for_head(w)]
            txt = " ".join(w["word"] for w in kept).strip() if kept else clip.text
            c_cmts, c_fmt = preserve_clip_annotations(clip, txt)
            out.append(
                AssemblyClip(
                    id=_new_id(),
                    clip_type=CLIP_TYPE_AUDIO,
                    source_audio=clip.source_audio,
                    source_audio_abs=clip.source_audio_abs,
                    source_project=clip.source_project,
                    source_project_abs=clip.source_project_abs,
                    start=src_cut_e,
                    end=max(src_cut_e + _MIN_AUDIO_SPAN, eff_e),
                    speaker=clip.speaker,
                    text=txt,
                    words=kept if kept else words,
                    track_role=clip.track_role,
                    pad_in=0.0,
                    pad_out=0.0,
                    notes=clip.notes,
                    fade_in=0.0,
                    fade_out=clip.fade_out,
                    fade_curve=clip.fade_curve,
                    is_muted=clip.is_muted,
                    inline_continuation=clip.inline_continuation,
                    comments=c_cmts,
                    formatting=c_fmt,
                )
            )
            continue

        # Tail trim (including tiny <0.15s edge slivers)
        if src_cut_e >= eff_e - 0.15:
            kept = [dict(w) for w in words if _word_kept_for_tail(w)]
            txt = " ".join(w["word"] for w in kept).strip() if kept else clip.text
            c_cmts, c_fmt = preserve_clip_annotations(clip, txt, char_offset=0)
            out.append(
                AssemblyClip(
                    id=_new_id(),
                    clip_type=CLIP_TYPE_AUDIO,
                    source_audio=clip.source_audio,
                    source_audio_abs=clip.source_audio_abs,
                    source_project=clip.source_project,
                    source_project_abs=clip.source_project_abs,
                    start=eff_s,
                    end=max(eff_s + _MIN_AUDIO_SPAN, src_cut_s),
                    speaker=clip.speaker,
                    text=txt,
                    words=kept if kept else words,
                    track_role=clip.track_role,
                    pad_in=0.0,
                    pad_out=0.0,
                    notes=clip.notes,
                    fade_in=clip.fade_in,
                    fade_out=0.0,
                    fade_curve=clip.fade_curve,
                    is_muted=clip.is_muted,
                    inline_continuation=clip.inline_continuation,
                    comments=c_cmts,
                    formatting=c_fmt,
                )
            )
            continue

        # Interior pause cut -> split into 2 trimmed sub-clips
        left_words = [dict(w) for w in words if _word_kept_for_tail(w)]
        right_words = [dict(w) for w in words if _word_kept_for_head(w)]
        left_txt = " ".join(w["word"] for w in left_words).strip() if left_words else "[audio]"
        right_txt = " ".join(w["word"] for w in right_words).strip() if right_words else "[audio]"
        l_cmts, l_fmt = preserve_clip_annotations(clip, left_txt, char_offset=0, keep_unanchored_comments=True)
        r_cmts, r_fmt = preserve_clip_annotations(clip, right_txt, keep_unanchored_comments=False)

        out.append(
            AssemblyClip(
                id=_new_id(),
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=clip.source_audio,
                source_audio_abs=clip.source_audio_abs,
                source_project=clip.source_project,
                source_project_abs=clip.source_project_abs,
                start=eff_s,
                end=max(eff_s + _MIN_AUDIO_SPAN, src_cut_s),
                speaker=clip.speaker,
                text=left_txt,
                words=left_words,
                track_role=clip.track_role,
                pad_in=0.0,
                pad_out=0.0,
                notes=clip.notes,
                fade_in=clip.fade_in,
                fade_out=0.0,
                fade_curve=clip.fade_curve,
                is_muted=clip.is_muted,
                inline_continuation=clip.inline_continuation,
                comments=l_cmts,
                formatting=l_fmt,
            )
        )
        out.append(
            AssemblyClip(
                id=_new_id(),
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=clip.source_audio,
                source_audio_abs=clip.source_audio_abs,
                source_project=clip.source_project,
                source_project_abs=clip.source_project_abs,
                start=src_cut_e,
                end=max(src_cut_e + _MIN_AUDIO_SPAN, eff_e),
                speaker=clip.speaker,
                text=right_txt,
                words=right_words,
                track_role=clip.track_role,
                pad_in=0.0,
                pad_out=0.0,
                notes=clip.notes,
                fade_in=0.0,
                fade_out=clip.fade_out,
                fade_curve=clip.fade_curve,
                is_muted=clip.is_muted,
                inline_continuation=False,
                comments=r_cmts,
                formatting=r_fmt,
            )
        )

    return out


def extend_or_trim_clip_edge(
    clip: AssemblyClip,
    edge_side: str,
    delta_sec: float,
    *,
    base_dir: Optional[Path] = None,
    min_source_start: Optional[float] = None,
    max_source_duration: Optional[float] = None,
    recover_text: bool = True,
) -> AssemblyClip:
    """Trim inward or extend outward a clip's `start` or `end` edge non-destructively.

    When extending outward and `recover_text` is True and `clip.resolve_project_path(base_dir)` exists,
    automatically recovers spoken words for `[new_start, new_end]` from the source `.rtvs`.
    """
    if not clip.is_audio or abs(float(delta_sec or 0.0)) < 0.01:
        return clip

    eff_s = clip.effective_start
    eff_e = clip.effective_end
    if edge_side == "start":
        floor_s = max(0.0, float(min_source_start)) if min_source_start is not None else 0.0
        new_s = max(floor_s, min(eff_e - 0.05, eff_s + float(delta_sec)))
        new_e = eff_e
        extending = new_s < eff_s - 0.02
    else:
        new_s = eff_s
        raw_e = max(eff_s + 0.05, eff_e + float(delta_sec))
        if max_source_duration is not None and max_source_duration > eff_s + 0.05:
            raw_e = min(float(max_source_duration), raw_e)
        new_e = raw_e
        extending = new_e > eff_e + 0.02

    new_words = list(clip.words) if clip.words else ensure_clip_words(clip)
    new_text = clip.text

    if extending and recover_text:
        proj_path = clip.resolve_project_path(base_dir=base_dir)
        if proj_path is not None and proj_path.exists():
            try:
                from prs_shared import read_rtvs_project_file
                from .source_bin import extract_transcript_snippet

                data = read_rtvs_project_file(proj_path)
                if isinstance(data, dict) and data.get("transcript"):
                    snippet, _spk, rec_words = extract_transcript_snippet(data["transcript"], new_s, new_e)
                    if rec_words:
                        new_words = rec_words
                        new_text = snippet or " ".join(w["word"] for w in rec_words)
            except Exception:
                pass
    else:
        kept = [
            dict(w)
            for w in new_words
            if float(w.get("end", 0.0) or 0.0) > new_s + 0.02 and float(w.get("start", 0.0) or 0.0) < new_e - 0.02
        ]
        if kept:
            new_words = kept
            new_text = " ".join(w["word"] for w in kept)

    from .script_formatting import preserve_clip_annotations

    new_cmts, new_fmt = preserve_clip_annotations(clip, new_text)
    return AssemblyClip(
        id=_new_id(),
        clip_type=CLIP_TYPE_AUDIO,
        source_audio=clip.source_audio,
        source_audio_abs=clip.source_audio_abs,
        source_project=clip.source_project,
        source_project_abs=clip.source_project_abs,
        start=new_s,
        end=new_e,
        speaker=clip.speaker,
        text=new_text,
        words=new_words,
        track_role=clip.track_role,
        pad_in=0.0,
        pad_out=0.0,
        notes=clip.notes,
        fade_in=clip.fade_in,
        fade_out=clip.fade_out,
        fade_curve=clip.fade_curve,
        is_muted=clip.is_muted,
        inline_continuation=clip.inline_continuation,
        comments=new_cmts,
        formatting=new_fmt,
    )


def apply_trim_padding_to_clip(
    clip: AssemblyClip,
    pad_in: float,
    pad_out: float,
    *,
    base_dir: Optional[Path] = None,
    recover_text: bool = True,
) -> AssemblyClip:
    """Apply `pad_in` / `pad_out` from the visual Trim Audio dialog and synchronize script text/words."""
    if not clip.is_audio:
        return clip

    new_s = max(0.0, min(clip.end - 0.05, clip.start - float(pad_in or 0.0)))
    new_e = max(new_s + 0.05, clip.end + float(pad_out or 0.0))
    extending = (new_s < clip.effective_start - 0.02) or (new_e > clip.effective_end + 0.02)

    new_words = list(clip.words) if clip.words else ensure_clip_words(clip)
    new_text = clip.text

    recovered = False
    if extending and recover_text:
        proj_path = clip.resolve_project_path(base_dir=base_dir)
        if proj_path is not None and proj_path.exists():
            try:
                from prs_shared import read_rtvs_project_file
                from .source_bin import extract_transcript_snippet

                data = read_rtvs_project_file(proj_path)
                if isinstance(data, dict) and data.get("transcript"):
                    snippet, _spk, rec_words = extract_transcript_snippet(data["transcript"], new_s, new_e)
                    if rec_words:
                        new_words = rec_words
                        new_text = snippet or " ".join(w["word"] for w in rec_words)
                        recovered = True
            except Exception:
                pass

    if not recovered:
        kept = [
            dict(w)
            for w in new_words
            if float(w.get("end", 0.0) or 0.0) > new_s + 0.02 and float(w.get("start", 0.0) or 0.0) < new_e - 0.02
        ]
        if kept:
            new_words = kept
            new_text = " ".join(w["word"] for w in kept)

    from .script_formatting import preserve_clip_annotations

    new_cmts, new_fmt = preserve_clip_annotations(clip, new_text)
    return AssemblyClip(
        id=_new_id(),
        clip_type=CLIP_TYPE_AUDIO,
        source_audio=clip.source_audio,
        source_audio_abs=clip.source_audio_abs,
        source_project=clip.source_project,
        source_project_abs=clip.source_project_abs,
        start=new_s,
        end=new_e,
        speaker=clip.speaker,
        text=new_text,
        words=new_words,
        track_role=clip.track_role,
        pad_in=0.0,
        pad_out=0.0,
        notes=clip.notes,
        fade_in=clip.fade_in,
        fade_out=clip.fade_out,
        fade_curve=clip.fade_curve,
        is_muted=clip.is_muted,
        inline_continuation=clip.inline_continuation,
        comments=new_cmts,
        formatting=new_fmt,
    )


def split_clip_at_timeline_time(
    clips: Sequence[AssemblyClip],
    preview_offsets: Sequence[Dict[str, Any]],
    split_time_sec: float,
) -> List[AssemblyClip]:
    """Split the audio clip spanning `split_time_sec` on the stitched preview timeline into two clips.

    Requires at least 0.05s of audio on each side of the split point. Assigns fresh clip IDs
    to both halves so `StoryScriptDocumentEdit._clip_meta` preserves 1-keystroke `Ctrl+Z` undo.
    """
    t_split = float(split_time_sec or 0.0)
    offset_map: Dict[str, Tuple[float, float]] = {
        str(o["clip_id"]): (float(o["timeline_start"]), float(o["timeline_end"]))
        for o in (preview_offsets or [])
        if isinstance(o, dict) and o.get("clip_id")
    }

    out: List[AssemblyClip] = []
    did_split = False
    for clip in clips:
        if did_split or not clip.is_audio or clip.id not in offset_map:
            out.append(clip)
            continue
        tl_start, tl_end = offset_map[clip.id]
        if not (tl_start + 0.05 <= t_split <= tl_end - 0.05):
            out.append(clip)
            continue

        eff_s = clip.effective_start
        eff_e = clip.effective_end
        src_split = eff_s + (t_split - tl_start)
        if not (eff_s + 0.05 <= src_split <= eff_e - 0.05):
            out.append(clip)
            continue

        words = list(clip.words) if clip.words else ensure_clip_words(clip)
        left_words: List[Dict[str, Any]] = []
        right_words: List[Dict[str, Any]] = []
        for w in words:
            ws = float(w.get("start", eff_s) or eff_s)
            we = float(w.get("end", ws) or ws)
            mid = 0.5 * (ws + we)
            if mid <= src_split:
                left_words.append(dict(w))
            else:
                right_words.append(dict(w))

        from .script_formatting import preserve_clip_annotations

        left_txt = " ".join(w["word"] for w in left_words).strip() if left_words else "[audio]"
        right_txt = " ".join(w["word"] for w in right_words).strip() if right_words else "[audio]"
        l_cmts, l_fmt = preserve_clip_annotations(clip, left_txt, char_offset=0, keep_unanchored_comments=True)
        r_cmts, r_fmt = preserve_clip_annotations(clip, right_txt, keep_unanchored_comments=False)

        out.append(
            AssemblyClip(
                id=_new_id(),
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=clip.source_audio,
                source_audio_abs=clip.source_audio_abs,
                source_project=clip.source_project,
                source_project_abs=clip.source_project_abs,
                start=eff_s,
                end=src_split,
                speaker=clip.speaker,
                text=left_txt,
                words=left_words,
                track_role=clip.track_role,
                pad_in=0.0,
                pad_out=0.0,
                notes=clip.notes,
                fade_in=clip.fade_in,
                fade_out=0.0,
                fade_curve=clip.fade_curve,
                is_muted=clip.is_muted,
                inline_continuation=clip.inline_continuation,
                comments=l_cmts,
                formatting=l_fmt,
            )
        )
        out.append(
            AssemblyClip(
                id=_new_id(),
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=clip.source_audio,
                source_audio_abs=clip.source_audio_abs,
                source_project=clip.source_project,
                source_project_abs=clip.source_project_abs,
                start=src_split,
                end=eff_e,
                speaker=clip.speaker,
                text=right_txt,
                words=right_words,
                track_role=clip.track_role,
                pad_in=0.0,
                pad_out=0.0,
                notes=clip.notes,
                fade_in=0.0,
                fade_out=clip.fade_out,
                fade_curve=clip.fade_curve,
                is_muted=clip.is_muted,
                inline_continuation=False,
                comments=r_cmts,
                formatting=r_fmt,
            )
        )
        did_split = True

    return out


def delete_clip_by_id(clips: Sequence[AssemblyClip], clip_id: str) -> List[AssemblyClip]:
    """Return a new clip list with the clip matching `clip_id` removed."""
    cid = str(clip_id or "")
    if not cid:
        return list(clips)
    return [c for c in clips if c.id != cid]


def _normalized_audio_key(clip: AssemblyClip) -> str:
    raw = str(clip.source_audio_abs or clip.source_audio or "").strip()
    if not raw:
        return ""
    try:
        return str(Path(raw)).lower()
    except Exception:
        return raw.lower()


def are_contiguous_split_clips(
    left: Optional[AssemblyClip],
    right: Optional[AssemblyClip],
    tol_sec: float = 0.05,
) -> bool:
    """Return True when two audio clips come from the same source and meet with no deleted gap."""
    if left is None or right is None or not left.is_audio or not right.is_audio:
        return False
    lk = _normalized_audio_key(left)
    if not lk or lk != _normalized_audio_key(right):
        return False
    return abs(float(left.effective_end) - float(right.effective_start)) <= float(tol_sec)


def adjacent_same_source_extend_limit(
    clips: Sequence[AssemblyClip],
    preview_offsets: Sequence[Dict[str, Any]],
    clip_idx: int,
    edge_side: str,
) -> Optional[float]:
    """Return max safe outward extension (in seconds) before overlapping an adjacent same-source clip.

    Returns `0.0` at a contiguous split seam, `gap_sec` when a deleted gap exists between
    sequential clips from the same source, or `None` when there is no sequential same-source neighbor.
    """
    if not (0 <= clip_idx < len(preview_offsets)):
        return None
    clip_map = {c.id: c for c in clips if c.is_audio}
    cur_cid = str(preview_offsets[clip_idx].get("clip_id") or "")
    cur = clip_map.get(cur_cid)
    if cur is None:
        return None

    neighbor_idx = clip_idx - 1 if edge_side == "start" else clip_idx + 1
    if not (0 <= neighbor_idx < len(preview_offsets)):
        return None
    nb_cid = str(preview_offsets[neighbor_idx].get("clip_id") or "")
    nb = clip_map.get(nb_cid)
    if nb is None:
        return None

    ck = _normalized_audio_key(cur)
    if not ck or ck != _normalized_audio_key(nb):
        return None

    if edge_side == "start":
        if nb.effective_end <= cur.effective_start + 0.05:
            return max(0.0, float(cur.effective_start) - float(nb.effective_end))
        return None
    else:
        if cur.effective_end <= nb.effective_start + 0.05:
            return max(0.0, float(nb.effective_start) - float(cur.effective_end))
        return None


def heal_split_between_clips(
    clips: Sequence[AssemblyClip],
    left_clip_id: str,
    right_clip_id: str,
    *,
    tol_sec: float = 0.05,
) -> List[AssemblyClip]:
    """Non-destructively merge two adjacent contiguous split clips back into a single clip."""
    clip_list = list(clips)
    left_idx = next((i for i, c in enumerate(clip_list) if c.id == left_clip_id), None)
    right_idx = next((i for i, c in enumerate(clip_list) if c.id == right_clip_id), None)
    if left_idx is None or right_idx is None or right_idx != left_idx + 1:
        return clip_list

    left = clip_list[left_idx]
    right = clip_list[right_idx]
    if not are_contiguous_split_clips(left, right, tol_sec=tol_sec):
        return clip_list

    l_words = list(left.words) if left.words else ensure_clip_words(left)
    r_words = list(right.words) if right.words else ensure_clip_words(right)
    merged_words = [dict(w) for w in l_words] + [dict(w) for w in r_words]
    merged_text = " ".join(w["word"] for w in merged_words if str(w.get("word") or "").strip()).strip()
    if not merged_text:
        merged_text = f"{left.text} {right.text}".strip()

    from .script_formatting import merge_clip_annotations

    m_cmts, m_fmt = merge_clip_annotations(left, right, merged_text)
    merged = AssemblyClip(
        id=_new_id(),
        clip_type=CLIP_TYPE_AUDIO,
        source_audio=left.source_audio,
        source_audio_abs=left.source_audio_abs,
        source_project=left.source_project,
        source_project_abs=left.source_project_abs,
        start=left.effective_start,
        end=right.effective_end,
        speaker=left.speaker or right.speaker,
        text=merged_text,
        words=merged_words,
        track_role=left.track_role,
        pad_in=0.0,
        pad_out=0.0,
        notes=left.notes or right.notes,
        fade_in=left.fade_in,
        fade_out=right.fade_out,
        fade_curve=left.fade_curve,
        is_muted=bool(left.is_muted and right.is_muted),
        inline_continuation=left.inline_continuation,
        comments=m_cmts,
        formatting=m_fmt,
    )
    return clip_list[:left_idx] + [merged] + clip_list[right_idx + 1 :]


def correct_clip_word_span(
    clip: AssemblyClip,
    start_word_idx: int,
    end_word_idx: int,
    replacement_text: str,
) -> AssemblyClip:
    """Update displayed transcript text for `words[start_word_idx..end_word_idx]` without disturbing audio timing.

    Preserves `clip.id`, `clip.start`, `clip.end`, padding, speaker, formatting, comments, and all
    surrounding word timestamps; distributes the original span's `[span_start, span_end]` window
    proportionally across replacement tokens when the word count changes.
    """
    if not clip.is_audio:
        return clip
    words = [dict(w) for w in (clip.words if clip.words else ensure_clip_words(clip))]
    n = len(words)
    if n == 0:
        return clip
    s_idx = max(0, min(n - 1, int(start_word_idx)))
    e_idx = max(s_idx, min(n - 1, int(end_word_idx)))
    new_tokens = re.findall(r"\S+", str(replacement_text or "").strip())
    if not new_tokens:
        return clip

    span_start = float(words[s_idx].get("start", clip.start))
    span_end = max(span_start, float(words[e_idx].get("end", span_start)))
    had_manual_break = bool(words[s_idx].get("manual_paragraph_break", False))
    orig_speaker = words[s_idx].get("speaker")

    span_dur = max(0.0, span_end - span_start)
    weights = [max(1, len(tok)) for tok in new_tokens]
    total_w = float(sum(weights))
    cursor = span_start
    replacement_words: List[Dict[str, Any]] = []
    for idx_t, (tok, w_len) in enumerate(zip(new_tokens, weights)):
        piece = (span_dur * (w_len / total_w)) if total_w > 0 else 0.0
        nxt = span_end if idx_t == len(new_tokens) - 1 else min(span_end, cursor + piece)
        entry: Dict[str, Any] = {
            "word": tok,
            "start": round(cursor, 4),
            "end": round(nxt, 4),
        }
        if orig_speaker:
            entry["speaker"] = orig_speaker
        if idx_t == 0 and had_manual_break:
            entry["manual_paragraph_break"] = True
        replacement_words.append(entry)
        cursor = nxt

    # Compute original & replacement char offsets so formatting spans and comments stay aligned
    orig_prefix = " ".join(str(w.get("word") or "") for w in words[:s_idx] if str(w.get("word") or "").strip())
    orig_span = " ".join(str(w.get("word") or "") for w in words[s_idx : e_idx + 1] if str(w.get("word") or "").strip())
    new_span = " ".join(new_tokens)
    orig_char_start = (len(orig_prefix) + 1) if orig_prefix else 0
    orig_char_end = orig_char_start + len(orig_span)
    char_delta = len(new_span) - len(orig_span)

    merged_words = words[:s_idx] + replacement_words + words[e_idx + 1 :]
    new_text = " ".join(str(w.get("word") or "") for w in merged_words if str(w.get("word") or "").strip())
    d = clip.to_dict()
    d["words"] = merged_words
    d["text"] = new_text

    if char_delta != 0:
        new_len = len(new_text)
        def _remap_span(st_i: int, en_i: int) -> Tuple[int, int]:
            if en_i <= orig_char_start:
                return st_i, en_i
            if st_i >= orig_char_end:
                return max(0, min(new_len, st_i + char_delta)), max(0, min(new_len, en_i + char_delta))
            ns = st_i if st_i <= orig_char_start else orig_char_start
            ne = max(ns, min(new_len, en_i + char_delta))
            return ns, ne

        remapped_fmt = []
        for sp in d.get("formatting") or []:
            if not isinstance(sp, dict):
                continue
            sp2 = dict(sp)
            try:
                ns, ne = _remap_span(int(sp2.get("start", 0)), int(sp2.get("end", 0)))
                if ne > ns:
                    sp2["start"], sp2["end"] = ns, ne
                    remapped_fmt.append(sp2)
            except (TypeError, ValueError):
                remapped_fmt.append(sp2)
        d["formatting"] = remapped_fmt

        remapped_cmts = []
        for cm in d.get("comments") or []:
            if not isinstance(cm, dict):
                continue
            cm2 = dict(cm)
            if "start_char" in cm2 and "end_char" in cm2:
                try:
                    ns, ne = _remap_span(int(cm2["start_char"]), int(cm2["end_char"]))
                    cm2["start_char"], cm2["end_char"] = ns, ne
                except (TypeError, ValueError):
                    pass
            remapped_cmts.append(cm2)
        d["comments"] = remapped_cmts

    return AssemblyClip.from_dict(d)


def move_clip_in_sequence(
    clips: Sequence[AssemblyClip],
    clip_id: str,
    direction: int,
) -> Tuple[List[AssemblyClip], bool]:
    """Move an active (non-soft-cut) clip one active slot earlier (`direction < 0`) or later (`direction > 0`).

    Skips over hidden soft-cut clips so each keypress visibly reorders the story sequence,
    and clears `inline_continuation` on the moved clip and displaced neighbor so speaker
    headers remain accurate after reordering.
    """
    clip_list = list(clips)
    cid = str(clip_id or "")
    step = -1 if int(direction) < 0 else (1 if int(direction) > 0 else 0)
    if not cid or step == 0 or len(clip_list) < 2:
        return clip_list, False

    src_idx = next((i for i, c in enumerate(clip_list) if c.id == cid), None)
    if src_idx is None or bool(getattr(clip_list[src_idx], "is_soft_cut", False)):
        return clip_list, False

    # Find nearest active (non-soft-cut) neighbor in the requested direction
    target_idx: Optional[int] = None
    probe = src_idx + step
    while 0 <= probe < len(clip_list):
        if not bool(getattr(clip_list[probe], "is_soft_cut", False)):
            target_idx = probe
            break
        probe += step
    if target_idx is None:
        return clip_list, False

    def _clear_inline(clip_obj: AssemblyClip) -> AssemblyClip:
        if not bool(getattr(clip_obj, "inline_continuation", False)):
            return clip_obj
        d = clip_obj.to_dict()
        d["inline_continuation"] = False
        return AssemblyClip.from_dict(d)

    moved_clip = _clear_inline(clip_list[src_idx])
    clip_list[target_idx] = _clear_inline(clip_list[target_idx])

    if step < 0:
        clip_list.pop(src_idx)
        clip_list.insert(target_idx, moved_clip)
    else:
        clip_list.pop(src_idx)
        # After popping src_idx (< target_idx), target_idx shifted left by 1,
        # so inserting at target_idx places moved_clip immediately AFTER the displaced neighbor.
        clip_list.insert(target_idx, moved_clip)

    return clip_list, True


def reorder_clip_to_slot(
    clips: Sequence[AssemblyClip],
    clip_id: str,
    target_timeline_slot: int,
    timeline_clip_ids: Optional[Sequence[str]] = None,
) -> Tuple[List[AssemblyClip], bool]:
    """Reorder an active clip to a specific 0..N insertion slot among timeline clips.

    `target_timeline_slot` is an insertion gap index in `[0, len(visible_ids)]`:
    - `0` inserts before the first timeline clip.
    - `k` inserts immediately before `visible_ids[k]`.
    - `len(visible_ids)` inserts immediately after the last timeline clip.

    Preserves relative positions of hidden soft-cut and narration clips, and clears
    `inline_continuation` on the moved clip and affected adjacent active clips so
    speaker headers remain accurate after reordering.
    """
    clip_list = list(clips)
    cid = str(clip_id or "")
    if not cid or len(clip_list) < 2:
        return clip_list, False

    if timeline_clip_ids is not None:
        visible_ids = [str(x or "") for x in timeline_clip_ids if str(x or "")]
    else:
        visible_ids = [
            c.id
            for c in clip_list
            if not bool(getattr(c, "is_soft_cut", False))
            and (bool(getattr(c, "is_audio", False)) or bool(getattr(c, "is_silence", False)))
        ]

    if cid not in visible_ids or len(visible_ids) < 2:
        return clip_list, False

    src_visible_idx = visible_ids.index(cid)
    slot = max(0, min(len(visible_ids), int(target_timeline_slot)))
    if slot in (src_visible_idx, src_visible_idx + 1):
        return clip_list, False

    src_idx = next((i for i, c in enumerate(clip_list) if c.id == cid), None)
    if src_idx is None or bool(getattr(clip_list[src_idx], "is_soft_cut", False)):
        return clip_list, False

    def _clear_inline(clip_obj: AssemblyClip) -> AssemblyClip:
        if not bool(getattr(clip_obj, "inline_continuation", False)):
            return clip_obj
        d = clip_obj.to_dict()
        d["inline_continuation"] = False
        return AssemblyClip.from_dict(d)

    # Track clips whose immediate predecessor changes so their speaker header refreshes
    affected_ids = set()
    if src_visible_idx + 1 < len(visible_ids):
        affected_ids.add(visible_ids[src_visible_idx + 1])
    if slot < len(visible_ids):
        affected_ids.add(visible_ids[slot])

    moved_clip = _clear_inline(clip_list.pop(src_idx))

    if slot >= len(visible_ids):
        anchor_id = visible_ids[-1]
        anchor_idx = next((i for i, c in enumerate(clip_list) if c.id == anchor_id), len(clip_list) - 1)
        insert_idx = anchor_idx + 1
    else:
        anchor_id = visible_ids[slot]
        anchor_idx = next((i for i, c in enumerate(clip_list) if c.id == anchor_id), len(clip_list))
        insert_idx = anchor_idx

    clip_list.insert(insert_idx, moved_clip)

    if affected_ids:
        for i, c in enumerate(clip_list):
            if c.id in affected_ids:
                clip_list[i] = _clear_inline(c)

    return clip_list, True


