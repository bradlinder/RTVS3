"""assembly/source_bin.py — Headless Source Bin .rtvs Project Inspection & Segment Importer.

Reads external `.rtvs` source projects to create `AssemblySourceRef` entries
and extract marked segments (`stories`) with overlapping transcript snippets
and word timings into `AssemblyClip` objects. Zero Qt GUI dependencies.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from prs_shared import read_rtvs_project_file
from .clipboard import build_clip_from_transcript_selection
from .model import (
    TRACK_ROLE_INTERVIEW,
    AssemblyClip,
    AssemblySourceRef,
    make_portable_path,
    resolve_portable_path,
)


def _resolve_diarization_speaker(diarization: Any, start: float, end: float) -> str:
    """Return the speaker with greatest overlap in `diarization` for `[start, end]`."""
    if not isinstance(diarization, list) or end <= start:
        return ""
    best_spk = ""
    best_overlap = 0.0
    for span in diarization:
        if not isinstance(span, dict):
            continue
        sp_s = float(span.get("start", 0.0) or 0.0)
        sp_e = float(span.get("end", 0.0) or 0.0)
        ov = min(end, sp_e) - max(start, sp_s)
        if ov > best_overlap:
            spk = str(span.get("speaker") or "").strip()
            if spk:
                best_overlap = ov
                best_spk = spk
    return best_spk


def _resolve_display_speaker(
    raw_speaker: str,
    speaker_names: Optional[Dict[str, Any]] = None,
) -> str:
    spk = str(raw_speaker or "").strip()
    if not spk:
        return ""
    if isinstance(speaker_names, dict):
        mapped = speaker_names.get(spk)
        if mapped:
            return str(mapped).strip()
    return spk


def extract_transcript_snippet(
    transcript: Any,
    start: float,
    end: float,
    *,
    speaker_names: Optional[Dict[str, Any]] = None,
    segment_speaker_overrides: Optional[Dict[Any, Any]] = None,
    diarization: Any = None,
) -> Tuple[str, str, List[Dict[str, Any]]]:
    """Extract concatenated text, primary speaker, and words overlapping [start, end]."""
    if not isinstance(transcript, dict):
        return ("", "", [])
    segments = transcript.get("segments") or []
    overrides = segment_speaker_overrides if isinstance(segment_speaker_overrides, dict) else {}
    texts: List[str] = []
    words: List[Dict[str, Any]] = []
    speaker = ""
    for seg_idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        seg_s = float(seg.get("start", 0.0) or 0.0)
        seg_e = float(seg.get("end", 0.0) or 0.0)
        if seg_e < start or seg_s > end:
            continue
        if not speaker:
            raw_spk = overrides.get(seg_idx)
            if not raw_spk:
                raw_spk = overrides.get(str(seg_idx))
            if not raw_spk:
                raw_spk = seg.get("speaker")
            if not raw_spk and diarization:
                raw_spk = _resolve_diarization_speaker(diarization, seg_s, seg_e)
            resolved_spk = _resolve_display_speaker(str(raw_spk or ""), speaker_names)
            if resolved_spk:
                speaker = resolved_spk
        seg_words = seg.get("words") if isinstance(seg.get("words"), list) else []
        if seg_words:
            for w in seg_words:
                if not isinstance(w, dict):
                    continue
                ws = float(w.get("start", seg_s) or seg_s)
                we = float(w.get("end", seg_e) or seg_e)
                w_mid = 0.5 * (ws + we)
                if start <= w_mid <= end:
                    words.append(dict(w))
                    wt = str(w.get("word") or w.get("text") or "").strip()
                    if wt:
                        texts.append(wt)
        else:
            st = str(seg.get("text") or "").strip()
            if st:
                texts.append(st)
    if not speaker and diarization:
        speaker = _resolve_display_speaker(
            _resolve_diarization_speaker(diarization, start, end),
            speaker_names,
        )
    return (" ".join(texts).strip(), speaker, words)


def build_source_ref_from_rtvs(
    proj_path: Path,
    base_dir: Optional[Path] = None,
) -> Optional[AssemblySourceRef]:
    """Read a source `.rtvs` file and return an `AssemblySourceRef`."""
    resolved = Path(proj_path).expanduser().resolve()
    if not resolved.exists():
        return None
    audio_abs = ""
    title = resolved.stem
    try:
        data = read_rtvs_project_file(resolved)
        if isinstance(data, dict):
            audio_resolved = resolve_portable_path(
                data.get("audio_file"), data.get("audio_file_abs"), base_dir=resolved.parent
            )
            if audio_resolved is not None:
                audio_abs = str(audio_resolved)
            meta = data.get("project_metadata")
            if isinstance(meta, dict) and meta.get("title"):
                title = str(meta["title"]).strip()
    except Exception:
        pass
    rel_p, abs_p = make_portable_path(resolved, base_dir=base_dir)
    rel_a, abs_a = make_portable_path(audio_abs, base_dir=base_dir) if audio_abs else ("", "")
    return AssemblySourceRef(
        project_path=rel_p,
        project_path_abs=abs_p,
        audio_path=rel_a,
        audio_path_abs=abs_a,
        title=title,
    )


def extract_marked_clips_from_source(
    source_ref: AssemblySourceRef,
    base_dir: Optional[Path] = None,
) -> Tuple[List[AssemblyClip], Optional[str]]:
    """Load marked `stories` from a source `.rtvs` project as `AssemblyClip` items.

    Returns `(clips, error_message)`. `error_message` is None on success.
    """
    proj_path = source_ref.resolve_project_path(base_dir=base_dir)
    if proj_path is None:
        return ([], "The selected source project file could not be found.")
    try:
        data = read_rtvs_project_file(proj_path)
    except Exception as exc:
        return ([], f"Could not read source project: {exc}")

    stories = data.get("stories") if isinstance(data, dict) else []
    if not isinstance(stories, list) or not stories:
        return ([], f"No marked segments were found in '{proj_path.name}'.")

    audio_resolved = resolve_portable_path(
        data.get("audio_file"), data.get("audio_file_abs"), base_dir=proj_path.parent
    ) or source_ref.resolve_audio_path(base_dir=base_dir)
    if audio_resolved is None:
        return ([], f"Could not locate the source media file for '{proj_path.name}'.")

    transcript = data.get("transcript")
    speaker_names = data.get("speaker_names") if isinstance(data.get("speaker_names"), dict) else None
    segment_speaker_overrides = (
        data.get("segment_speaker_overrides")
        if isinstance(data.get("segment_speaker_overrides"), dict)
        else None
    )
    diarization = data.get("diarization")
    imported: List[AssemblyClip] = []
    for story in stories:
        if not isinstance(story, dict):
            continue
        try:
            st = max(0.0, float(story.get("start", 0.0) or 0.0))
            en = max(st, float(story.get("end", 0.0) or 0.0))
        except (TypeError, ValueError):
            continue
        if en <= st:
            continue
        snippet, speaker, words = extract_transcript_snippet(
            transcript,
            st,
            en,
            speaker_names=speaker_names,
            segment_speaker_overrides=segment_speaker_overrides,
            diarization=diarization,
        )
        title = str(story.get("title") or "").strip()
        imported.append(
            build_clip_from_transcript_selection(
                source_audio=audio_resolved,
                source_project=proj_path,
                start=st,
                end=en,
                text=snippet or title,
                speaker=speaker,
                words=words,
                track_role=TRACK_ROLE_INTERVIEW,
            )
        )
    return (imported, None)


def extract_full_transcript_clips_from_source(
    source_ref: AssemblySourceRef,
    base_dir: Optional[Path] = None,
) -> Tuple[List[AssemblyClip], Optional[str]]:
    """Load the entire transcript from a source `.rtvs` project split by contiguous speaker turns."""
    proj_path = source_ref.resolve_project_path(base_dir=base_dir)
    if proj_path is None:
        return ([], "The selected source project file could not be found.")
    try:
        data = read_rtvs_project_file(proj_path)
    except Exception as exc:
        return ([], f"Could not read source project: {exc}")

    transcript = data.get("transcript") if isinstance(data, dict) else None
    segments = transcript.get("segments") if isinstance(transcript, dict) else None
    if not isinstance(segments, list) or not segments:
        return ([], f"No transcript segments were found in '{proj_path.name}'.")

    audio_resolved = resolve_portable_path(
        data.get("audio_file"), data.get("audio_file_abs"), base_dir=proj_path.parent
    ) or source_ref.resolve_audio_path(base_dir=base_dir)
    if audio_resolved is None:
        return ([], f"Could not locate the source media file for '{proj_path.name}'.")

    speaker_names = data.get("speaker_names") if isinstance(data.get("speaker_names"), dict) else None
    overrides = (
        data.get("segment_speaker_overrides")
        if isinstance(data.get("segment_speaker_overrides"), dict)
        else {}
    )
    diarization = data.get("diarization")

    from .clipboard import _group_speaker_turns_into_clips

    turns: List[Dict[str, Any]] = []
    for seg_idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        seg_s = max(0.0, float(seg.get("start", 0.0) or 0.0))
        seg_e = max(seg_s, float(seg.get("end", seg_s) or seg_s))
        raw_spk = overrides.get(seg_idx) or overrides.get(str(seg_idx)) or seg.get("speaker")
        if not raw_spk and diarization:
            raw_spk = _resolve_diarization_speaker(diarization, seg_s, seg_e)
        resolved_spk = _resolve_display_speaker(str(raw_spk or ""), speaker_names)
        seg_words = [dict(w) for w in (seg.get("words") or []) if isinstance(w, dict)]
        seg_text = str(seg.get("text") or "").strip()
        if not seg_text and seg_words:
            seg_text = " ".join(str(w.get("word") or w.get("text") or "").strip() for w in seg_words).strip()
        if not seg_text and seg_e <= seg_s:
            continue
        turns.append(
            {
                "speaker": resolved_spk,
                "start": seg_s,
                "end": seg_e,
                "words": seg_words,
                "text": seg_text,
            }
        )

    clips = _group_speaker_turns_into_clips(
        turns,
        source_audio=audio_resolved,
        source_project=proj_path,
        track_role=TRACK_ROLE_INTERVIEW,
    )
    if not clips:
        return ([], f"No playable transcript clips were found in '{proj_path.name}'.")
    return (clips, None)

