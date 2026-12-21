"""assembly/standard_flatten.py — Headless Story Builder → Standard Project Flattener.

Renders a Story Builder (`AssemblyProject`) into a single stitched master WAV or MP3
and deterministically remaps every kept clip's word-level timestamps, speaker labels,
inline formatting (bold/italic/underline/strikethrough/highlights), comments, and
optional Narration placeholder cards into a ready-to-segment Standard `.rtvs` project
with zero re-transcription.

Strict Single Responsibility: 100% headless engine logic (zero Qt GUI imports).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .exporter import export_assembly_rough_cut_audio
from .model import AssemblyClip, AssemblyProject, extract_section_spans
from .preview_renderer import resolve_playable_preview_segments
from .trim_engine import ensure_clip_words


def _section_stories_from_assembly(
    project: AssemblyProject,
    *,
    base_dir: Optional[Path] = None,
    include_narration_silence: bool = True,
) -> List[Dict[str, Any]]:
    """Extract non-empty section divider spans from Story Builder for Standard View stories."""
    try:
        return extract_section_spans(
            project,
            base_dir=base_dir,
            include_narration_silence=include_narration_silence,
        )
    except Exception:
        return []


def _apply_formatting_spans_to_words(
    text: str,
    words: List[Dict[str, Any]],
    formatting: List[Dict[str, Any]],
) -> None:
    """Map Story Builder character-offset formatting spans onto Standard View word dicts."""
    if not text or not words or not formatting:
        return
    # Compute each word's approximate character span inside `text`
    word_spans: List[Tuple[int, int, Dict[str, Any]]] = []
    pos = 0
    for w in words:
        w_str = str(w.get("word") or "").strip()
        if not w_str:
            continue
        idx = text.find(w_str, pos)
        if idx < 0:
            idx = pos
        end_idx = idx + len(w_str)
        word_spans.append((idx, end_idx, w))
        pos = end_idx

    for span in formatting:
        if not isinstance(span, dict):
            continue
        try:
            s_a = int(span.get("start", 0))
            s_b = int(span.get("end", 0))
        except (TypeError, ValueError):
            continue
        if s_b <= s_a:
            continue
        for w_a, w_b, w_dict in word_spans:
            if w_b <= s_a or w_a >= s_b:
                continue
            for flag in ("bold", "italic", "underline", "strike"):
                if span.get(flag):
                    w_dict[flag] = True
            if span.get("strikethrough"):
                w_dict["strike"] = True
            hl = span.get("highlight")
            if hl and hl not in (False, "false", "False", 0, None):
                w_dict["highlight"] = "#fef08a" if isinstance(hl, bool) else str(hl)


def _extract_clip_comment_text(clip: AssemblyClip) -> str:
    """Combine producer comments and notes attached to an AssemblyClip into a clean string."""
    parts: List[str] = []
    for c in getattr(clip, "comments", None) or []:
        if isinstance(c, dict):
            txt = str(c.get("text") or c.get("comment") or "").strip()
            if txt:
                parts.append(txt)
        elif isinstance(c, str) and c.strip():
            parts.append(c.strip())
    note = str(getattr(clip, "notes", "") or "").strip()
    if note and note not in parts:
        parts.append(note)
    return "\n".join(parts)


def build_standard_project_from_assembly(
    project: AssemblyProject,
    rendered_audio_path: str | Path,
    output_project_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
    include_narration_silence: bool = True,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build a valid Standard `.rtvs` project dict aligned to `rendered_audio_path`.

    Returns `(project_payload, summary_stats)`.
    """
    audio_p = Path(rendered_audio_path).expanduser().resolve()
    proj_p = Path(output_project_path).expanduser().resolve()
    narration_wpm = int(getattr(project, "narration_wpm", 150) or 150)

    _segments_meta, offsets = resolve_playable_preview_segments(
        project.clips,
        base_dir=base_dir,
        include_narration_silence=include_narration_silence,
        narration_wpm=narration_wpm,
    )
    if not offsets:
        raise ValueError("No playable clips found to flatten into a Standard Project.")

    clip_by_id: Dict[str, AssemblyClip] = {c.id: c for c in project.clips}
    std_segments: List[Dict[str, Any]] = []
    custom_speakers: List[str] = []
    seen_speakers: set[str] = set()
    audio_clips_kept = 0
    narration_cards_kept = 0
    silence_gaps_kept = 0

    for off in offsets:
        cid = str(off.get("clip_id") or "")
        clip = clip_by_id.get(cid)
        t_start = round(float(off.get("timeline_start", 0.0) or 0.0), 3)
        t_end = round(float(off.get("timeline_end", t_start) or t_start), 3)
        if clip is None or t_end <= t_start:
            continue

        if clip.is_silence:
            silence_gaps_kept += 1
            continue

        speaker = str(getattr(clip, "speaker", "") or "").strip()
        if clip.is_narration_placeholder:
            if not include_narration_silence:
                continue
            narration_cards_kept += 1
            speaker = speaker or "Host"
            text = str(getattr(clip, "text", "") or "").strip()
            raw_tokens = text.split() if text else []
            dur = max(0.05, t_end - t_start)
            step = dur / max(1, len(raw_tokens)) if raw_tokens else dur
            remapped_words: List[Dict[str, Any]] = []
            for idx_w, tok in enumerate(raw_tokens):
                ws = round(t_start + idx_w * step, 3)
                we = round(min(t_end, t_start + (idx_w + 1) * step), 3)
                remapped_words.append({"word": tok, "start": ws, "end": max(ws, we), "probability": 1.0})
            _apply_formatting_spans_to_words(text, remapped_words, list(getattr(clip, "formatting", None) or []))
            seg_rec: Dict[str, Any] = {
                "start": t_start,
                "end": t_end,
                "text": text,
                "speaker": speaker,
                "words": remapped_words,
                "is_narration_placeholder": True,
            }
            comment_txt = _extract_clip_comment_text(clip)
            if comment_txt:
                seg_rec["comment"] = comment_txt
            std_segments.append(seg_rec)
            if speaker and speaker not in seen_speakers:
                seen_speakers.add(speaker)
                custom_speakers.append(speaker)
            continue

        if not clip.is_audio:
            continue

        audio_clips_kept += 1
        eff_start = float(clip.effective_start)
        eff_end = float(clip.effective_end)
        src_words = ensure_clip_words(clip)
        remapped_words = []
        for w in src_words:
            if not isinstance(w, dict):
                continue
            w_txt = str(w.get("word") or "").strip()
            if not w_txt:
                continue
            w_s = float(w.get("start", eff_start) or eff_start)
            w_e = float(w.get("end", w_s) or w_s)
            w_mid = 0.5 * (w_s + w_e)
            if w_mid < eff_start or w_mid > eff_end:
                continue
            new_s = round(t_start + max(0.0, w_s - eff_start), 3)
            new_e = round(min(t_end, max(new_s, t_start + max(0.0, min(eff_end, w_e) - eff_start))), 3)
            w_copy = dict(w)
            w_copy["word"] = w_txt
            w_copy["start"] = new_s
            w_copy["end"] = new_e
            remapped_words.append(w_copy)

        seg_text = str(getattr(clip, "text", "") or "").strip()
        if not seg_text and remapped_words:
            seg_text = " ".join(w["word"] for w in remapped_words).strip()
        _apply_formatting_spans_to_words(seg_text, remapped_words, list(getattr(clip, "formatting", None) or []))

        seg_rec = {
            "start": t_start,
            "end": t_end,
            "text": seg_text,
            "words": remapped_words,
        }
        if speaker:
            seg_rec["speaker"] = speaker
            if speaker not in seen_speakers:
                seen_speakers.add(speaker)
                custom_speakers.append(speaker)
        comment_txt = _extract_clip_comment_text(clip)
        if comment_txt:
            seg_rec["comment"] = comment_txt
            seg_rec["comments"] = comment_txt
            seg_rec["notes"] = comment_txt
        std_segments.append(seg_rec)

    total_duration = round(float(offsets[-1].get("timeline_end", 0.0) or 0.0), 3)
    full_text = " ".join(s.get("text", "") for s in std_segments if s.get("text")).strip()

    try:
        rel_audio = os.path.relpath(str(audio_p), str(proj_p.parent))
    except ValueError:
        rel_audio = str(audio_p)

    payload: Dict[str, Any] = {
        "format": "Radio & TV Story Segmenter Project",
        "version": "3.12",
        "project_type": "standard",
        "audio_file": rel_audio,
        "audio_file_abs": str(audio_p),
        "duration": total_duration,
        "transcript": {
            "language": "en",
            "text": full_text,
            "segments": std_segments,
        },
        "transcript_notes": str(getattr(project, "notes", "") or ""),
        "diarization": None,
        "speaker_names": {spk: spk for spk in custom_speakers},
        "segment_speaker_overrides": {},
        "translations": {},
        "translation_display_mode": "en",
        "stories": [
            {
                "start": round(float(sp["start"]), 3),
                "end": round(float(sp["end"]), 3),
                "title": str(sp["title"]),
                "metadata": {},
            }
            for sp in _section_stories_from_assembly(
                project, base_dir=base_dir, include_narration_silence=include_narration_silence
            )
        ],
        "project_metadata": {
            "title": str(getattr(project, "title", "") or proj_p.stem),
            "flattened_from_story_builder": True,
        },
        "custom_speakers": custom_speakers,
        "processing_status": {
            "transcription": bool(std_segments),
            "diarization": bool(custom_speakers),
            "story_detection": bool(
                _section_stories_from_assembly(
                    project, base_dir=base_dir, include_narration_silence=include_narration_silence
                )
            ),
        },
        "session": {
            "position": 0.0,
            "timeline_zoom": 1.0,
            "timeline_scroll_offset": 0.0,
        },
    }

    stats = {
        "duration": total_duration,
        "segments_count": len(std_segments),
        "audio_clips_kept": audio_clips_kept,
        "narration_cards_kept": narration_cards_kept,
        "silence_gaps_kept": silence_gaps_kept,
        "speakers_count": len(custom_speakers),
    }
    return payload, stats


def flatten_assembly_to_standard_project(
    project: AssemblyProject,
    output_project_path: str | Path,
    *,
    audio_format: str = "wav",
    base_dir: Optional[Path] = None,
    ffmpeg_exe: str = "ffmpeg",
    normalize_loudness: bool = False,
    target_lufs: float = -16.0,
    embed_chapters: bool = False,
    include_narration_silence: bool = True,
    mp3_quality: Optional[str] = None,
    timeout: float = 1800.0,
    cancel_check: Optional[Any] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    """Render stitched master audio and write a matching Standard `.rtvs` project atomically."""
    fmt = "mp3" if str(audio_format or "wav").strip().lower() == "mp3" else "wav"
    proj_path = Path(output_project_path).expanduser().resolve()
    if proj_path.suffix.lower() != ".rtvs":
        proj_path = proj_path.with_suffix(".rtvs")
    proj_path.parent.mkdir(parents=True, exist_ok=True)
    audio_path = proj_path.with_suffix(f".{fmt}")

    export_assembly_rough_cut_audio(
        project,
        audio_path,
        base_dir=base_dir,
        ffmpeg_exe=ffmpeg_exe,
        audio_format=fmt,
        normalize_loudness=normalize_loudness,
        target_lufs=target_lufs,
        embed_chapters=(embed_chapters and fmt == "mp3"),
        include_narration_silence=include_narration_silence,
        mp3_quality=mp3_quality if fmt == "mp3" else None,
        timeout=timeout,
        cancel_check=cancel_check,
    )

    payload, stats = build_standard_project_from_assembly(
        project,
        audio_path,
        proj_path,
        base_dir=base_dir,
        include_narration_silence=include_narration_silence,
    )

    tmp_path = proj_path.with_suffix(".rtvs.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, proj_path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

    return proj_path, audio_path, stats


def _apply_reaper_regions_and_markers_to_payload(
    payload: Dict[str, Any],
    stats: Dict[str, Any],
    *,
    reaper_regions: Optional[List[Dict[str, Any]]] = None,
    reaper_markers: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Apply optional REAPER regions (as Standard View stories) and point markers (as comments)."""
    duration = float(payload.get("duration") or 0.0) or None
    regions_imported = 0
    markers_imported = 0

    if reaper_regions:
        from reaper_return_mapper import build_stories_from_reaper_regions

        imported_stories = build_stories_from_reaper_regions(reaper_regions, duration=duration)
        if imported_stories:
            payload["stories"] = imported_stories
            regions_imported = len(imported_stories)
            ps = payload.get("processing_status")
            if isinstance(ps, dict):
                ps["story_detection"] = True

    if reaper_markers:
        from reaper_return_mapper import anchor_reaper_markers_to_segments

        tr = payload.get("transcript")
        segs = tr.get("segments") if isinstance(tr, dict) else None
        if isinstance(segs, list) and segs:
            res = anchor_reaper_markers_to_segments(reaper_markers, segs, duration=duration)
            markers_imported = int(res.get("markers_imported", 0) or 0)

    stats["regions_imported"] = regions_imported
    stats["markers_imported"] = markers_imported


def build_standard_project_from_reaper_render(
    project: AssemblyProject,
    rendered_audio_path: str | Path,
    output_project_path: str | Path,
    *,
    reaper_items: Optional[List[Dict[str, Any]]] = None,
    reaper_regions: Optional[List[Dict[str, Any]]] = None,
    reaper_markers: Optional[List[Dict[str, Any]]] = None,
    base_dir: Optional[Path] = None,
    include_narration_silence: bool = True,
    audio_duration_override: Optional[float] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build a Standard `.rtvs` project aligned to a REAPER-rendered Story Builder WAV.

    When `reaper_items` (exported by `rtvs_reaper_return_audio.lua`) are provided,
    every unmuted `[RTVS_CLIP_ID:...]` item's words, timestamps, formatting, comments,
    and speaker labels are remapped directly onto its exact REAPER timeline position
    (`D_POSITION` / `D_LENGTH` / `D_STARTOFFS` / `D_PLAYRATE`) with zero re-transcription.
    Optional `reaper_regions` are imported as Standard View stories and named
    `reaper_markers` are anchored to the nearest transcript word/segment as editorial
    comments. Falls back to `build_standard_project_from_assembly()` when no item list
    is supplied.
    """
    active_items = [
        it for it in (reaper_items or [])
        if isinstance(it, dict)
        and not bool(it.get("muted", False))
        and float(it.get("timeline_len", 0.0) or 0.0) > 0.01
    ]
    if not active_items:
        payload, stats = build_standard_project_from_assembly(
            project,
            rendered_audio_path,
            output_project_path,
            base_dir=base_dir,
            include_narration_silence=include_narration_silence,
        )
        if audio_duration_override is not None and float(audio_duration_override) > 0.0:
            payload["duration"] = round(float(audio_duration_override), 3)
            stats["duration"] = payload["duration"]
        meta = payload.setdefault("project_metadata", {})
        if isinstance(meta, dict):
            meta["reaper_processed_return"] = True
        _apply_reaper_regions_and_markers_to_payload(
            payload,
            stats,
            reaper_regions=reaper_regions,
            reaper_markers=reaper_markers,
        )
        return payload, stats

    audio_p = Path(rendered_audio_path).expanduser().resolve()
    proj_p = Path(output_project_path).expanduser().resolve()

    clip_by_id: Dict[str, AssemblyClip] = {c.id: c for c in project.clips}
    audio_clips: List[AssemblyClip] = [c for c in project.clips if c.is_audio]

    def _find_matching_clip(it: Dict[str, Any]) -> Optional[AssemblyClip]:
        cid = str(it.get("rtvs_clip_id") or "").strip()
        src_name = Path(str(it.get("source_file") or "")).name.lower()
        s_in = float(it.get("source_in", 0.0) or 0.0)
        s_out = float(it.get("source_out", s_in) or s_in)
        if cid and cid in clip_by_id:
            tagged = clip_by_id[cid]
            # Verify the tagged clip actually overlaps this REAPER item's source range
            # (prevents split/extended REAPER items inheriting an adjacent clip's ID from duplicating its text)
            ov_tagged = min(float(tagged.effective_end), s_out) - max(float(tagged.effective_start), s_in)
            if ov_tagged > 0.05 or (s_out <= s_in):
                return tagged
        best: Optional[AssemblyClip] = None
        best_overlap = 0.0
        for c in audio_clips:
            c_name = Path(c.source_audio_abs or c.source_audio or "").name.lower()
            if src_name and c_name and src_name != c_name:
                continue
            ov = min(float(c.effective_end), s_out) - max(float(c.effective_start), s_in)
            if ov > best_overlap:
                best_overlap = ov
                best = c
        return best

    active_items.sort(key=lambda x: (float(x.get("timeline_pos", 0.0) or 0.0), float(x.get("source_in", 0.0) or 0.0)))

    std_segments: List[Dict[str, Any]] = []
    custom_speakers: List[str] = []
    seen_speakers: set[str] = set()
    audio_clips_kept = 0
    max_timeline_end = 0.0

    for it in active_items:
        clip = _find_matching_clip(it)
        if clip is None or not clip.is_audio:
            continue
        t_start = round(max(0.0, float(it.get("timeline_pos", 0.0) or 0.0)), 3)
        t_len = float(it.get("timeline_len", 0.0) or 0.0)
        t_end = round(t_start + max(0.01, t_len), 3)
        max_timeline_end = max(max_timeline_end, t_end)
        playrate = float(it.get("playrate", 1.0) or 1.0)
        if playrate <= 0.0:
            playrate = 1.0
        s_in = float(it.get("source_in", clip.effective_start) or 0.0)
        s_out = float(it.get("source_out", s_in + t_len * playrate) or (s_in + t_len * playrate))

        src_words = ensure_clip_words(clip)
        remapped_words: List[Dict[str, Any]] = []
        for w in src_words:
            if not isinstance(w, dict):
                continue
            w_txt = str(w.get("word") or "").strip()
            if not w_txt:
                continue
            w_s = float(w.get("start", s_in) or s_in)
            w_e = float(w.get("end", w_s) or w_s)
            w_mid = 0.5 * (w_s + w_e)
            if w_mid < s_in or w_mid > s_out:
                continue
            new_s = round(t_start + max(0.0, (w_s - s_in) / playrate), 3)
            new_e = round(min(t_end, max(new_s, t_start + max(0.0, (min(s_out, w_e) - s_in) / playrate))), 3)
            w_copy = dict(w)
            w_copy["word"] = w_txt
            w_copy["start"] = new_s
            w_copy["end"] = new_e
            remapped_words.append(w_copy)

        seg_text = " ".join(w["word"] for w in remapped_words).strip()
        if not seg_text and not src_words:
            seg_text = str(getattr(clip, "text", "") or "").strip()
        if not seg_text:
            continue

        _apply_formatting_spans_to_words(seg_text, remapped_words, list(getattr(clip, "formatting", None) or []))
        audio_clips_kept += 1
        speaker = str(getattr(clip, "speaker", "") or "").strip()
        seg_rec: Dict[str, Any] = {
            "start": t_start,
            "end": t_end,
            "text": seg_text,
            "words": remapped_words,
        }
        if speaker:
            seg_rec["speaker"] = speaker
            if speaker not in seen_speakers:
                seen_speakers.add(speaker)
                custom_speakers.append(speaker)
        comment_txt = _extract_clip_comment_text(clip)
        if comment_txt:
            seg_rec["comment"] = comment_txt
            seg_rec["comments"] = comment_txt
            seg_rec["notes"] = comment_txt
        std_segments.append(seg_rec)

    if not std_segments:
        return build_standard_project_from_reaper_render(
            project,
            rendered_audio_path,
            output_project_path,
            reaper_items=None,
            reaper_regions=reaper_regions,
            reaper_markers=reaper_markers,
            base_dir=base_dir,
            include_narration_silence=include_narration_silence,
            audio_duration_override=audio_duration_override,
        )

    total_duration = round(
        float(audio_duration_override) if (audio_duration_override and float(audio_duration_override) > 0.0) else max_timeline_end,
        3,
    )
    full_text = " ".join(s.get("text", "") for s in std_segments if s.get("text")).strip()

    try:
        rel_audio = os.path.relpath(str(audio_p), str(proj_p.parent))
    except ValueError:
        rel_audio = str(audio_p)

    payload: Dict[str, Any] = {
        "format": "Radio & TV Story Segmenter Project",
        "version": "3.13",
        "project_type": "standard",
        "audio_file": rel_audio,
        "audio_file_abs": str(audio_p),
        "duration": total_duration,
        "transcript": {
            "language": "en",
            "text": full_text,
            "segments": std_segments,
        },
        "transcript_notes": str(getattr(project, "notes", "") or ""),
        "diarization": None,
        "speaker_names": {spk: spk for spk in custom_speakers},
        "segment_speaker_overrides": {},
        "translations": {},
        "translation_display_mode": "en",
        "stories": [],
        "project_metadata": {
            "title": str(getattr(project, "title", "") or proj_p.stem),
            "flattened_from_story_builder": True,
            "reaper_processed_return": True,
        },
        "custom_speakers": custom_speakers,
        "processing_status": {
            "transcription": bool(std_segments),
            "diarization": bool(custom_speakers),
            "story_detection": False,
        },
        "session": {
            "position": 0.0,
            "timeline_zoom": 1.0,
            "timeline_scroll_offset": 0.0,
        },
    }

    stats = {
        "duration": total_duration,
        "segments_count": len(std_segments),
        "audio_clips_kept": audio_clips_kept,
        "narration_cards_kept": 0,
        "silence_gaps_kept": 0,
        "speakers_count": len(custom_speakers),
    }
    _apply_reaper_regions_and_markers_to_payload(
        payload,
        stats,
        reaper_regions=reaper_regions,
        reaper_markers=reaper_markers,
    )
    if not payload.get("stories"):
        sec_stories = _section_stories_from_assembly(
            project, base_dir=base_dir, include_narration_silence=include_narration_silence
        )
        if sec_stories:
            payload["stories"] = [
                {
                    "start": round(float(sp["start"]), 3),
                    "end": round(float(sp["end"]), 3),
                    "title": str(sp["title"]),
                    "metadata": {},
                }
                for sp in sec_stories
            ]
            payload["processing_status"]["story_detection"] = True
            stats["sections_imported"] = len(sec_stories)
    return payload, stats


def write_standard_project_from_reaper_render(
    project: AssemblyProject,
    rendered_audio_path: str | Path,
    output_project_path: str | Path,
    *,
    reaper_items: Optional[List[Dict[str, Any]]] = None,
    reaper_regions: Optional[List[Dict[str, Any]]] = None,
    reaper_markers: Optional[List[Dict[str, Any]]] = None,
    base_dir: Optional[Path] = None,
    include_narration_silence: bool = True,
    audio_duration_override: Optional[float] = None,
) -> Tuple[Path, Dict[str, Any]]:
    """Atomically write a Standard `.rtvs` project aligned to a REAPER-rendered WAV."""
    proj_path = Path(output_project_path).expanduser().resolve()
    if proj_path.suffix.lower() != ".rtvs":
        proj_path = proj_path.with_suffix(".rtvs")
    proj_path.parent.mkdir(parents=True, exist_ok=True)

    payload, stats = build_standard_project_from_reaper_render(
        project,
        rendered_audio_path,
        proj_path,
        reaper_items=reaper_items,
        reaper_regions=reaper_regions,
        reaper_markers=reaper_markers,
        base_dir=base_dir,
        include_narration_silence=include_narration_silence,
        audio_duration_override=audio_duration_override,
    )

    tmp_path = proj_path.with_suffix(".rtvs.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, proj_path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

    return proj_path, stats


__all__ = [
    "build_standard_project_from_assembly",
    "build_standard_project_from_reaper_render",
    "flatten_assembly_to_standard_project",
    "write_standard_project_from_reaper_render",
]
