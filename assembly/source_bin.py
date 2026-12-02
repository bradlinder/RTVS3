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


def extract_transcript_snippet(transcript: Any, start: float, end: float) -> Tuple[str, str, List[Dict[str, Any]]]:
    """Extract concatenated text, primary speaker, and words overlapping [start, end]."""
    if not isinstance(transcript, dict):
        return ("", "", [])
    segments = transcript.get("segments") or []
    texts: List[str] = []
    words: List[Dict[str, Any]] = []
    speaker = ""
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        seg_s = float(seg.get("start", 0.0) or 0.0)
        seg_e = float(seg.get("end", 0.0) or 0.0)
        if seg_e < start or seg_s > end:
            continue
        if not speaker and seg.get("speaker"):
            speaker = str(seg.get("speaker")).strip()
        seg_words = seg.get("words") if isinstance(seg.get("words"), list) else []
        if seg_words:
            for w in seg_words:
                if not isinstance(w, dict):
                    continue
                ws = float(w.get("start", seg_s) or seg_s)
                we = float(w.get("end", seg_e) or seg_e)
                if we >= start and ws <= end:
                    words.append(dict(w))
                    wt = str(w.get("word") or w.get("text") or "").strip()
                    if wt:
                        texts.append(wt)
        else:
            st = str(seg.get("text") or "").strip()
            if st:
                texts.append(st)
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
        snippet, speaker, words = extract_transcript_snippet(transcript, st, en)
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
