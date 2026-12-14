"""Subtitle and timeline formatters for Radio & TV Story Segmenter.

Provides formatting and file generation for:
- SubRip (.srt)
- WebVTT (.vtt)
- Red Book CUE sheets (.cue)
- YouTube Chapter markers
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def format_subtitle_timestamp(seconds: float, vtt: bool = False) -> str:
    """Format seconds into SRT (HH:MM:SS,mmm) or VTT (HH:MM:SS.mmm) timestamp."""
    secs = max(0.0, float(seconds or 0.0))
    h = int(secs // 3600)
    m = int((secs % 3600) // 60)
    s = secs % 60
    ms = int(round((s - int(s)) * 1000))
    sec = int(s)
    if ms >= 1000:
        ms = 0
        sec += 1
        if sec >= 60:
            sec = 0
            m += 1
            if m >= 60:
                m = 0
                h += 1
    delimiter = "." if vtt else ","
    return f"{h:02d}:{m:02d}:{sec:02d}{delimiter}{ms:03d}"


def format_srt_timestamp(seconds: float) -> str:
    """Format seconds into SRT (HH:MM:SS,mmm) timestamp."""
    return format_subtitle_timestamp(seconds, vtt=False)


def format_vtt_timestamp(seconds: float) -> str:
    """Format seconds into WebVTT (HH:MM:SS.mmm) timestamp."""
    return format_subtitle_timestamp(seconds, vtt=True)


def format_cue_timestamp(seconds: float) -> str:
    """Format seconds into standard CUE sheet MM:SS:FF (75 frames per second)."""
    return seconds_to_cue_time(seconds)


def format_youtube_timestamp(seconds: float) -> str:
    """Format seconds into YouTube chapter timestamp (e.g. 03:45 or 01:23:45)."""
    t = max(0.0, float(seconds or 0.0))
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def seconds_to_cue_time(seconds: float) -> str:
    """Format seconds into standard CUE sheet MM:SS:FF (75 frames per second)."""
    total_secs = max(0.0, float(seconds or 0.0))
    minutes = int(total_secs // 60)
    secs = int(total_secs % 60)
    frames = int(round((total_secs - int(total_secs)) * 75))
    if frames >= 75:
        frames = 0
        secs += 1
        if secs >= 60:
            secs = 0
            minutes += 1
    return f"{minutes:02d}:{secs:02d}:{frames:02d}"


def _sanitize_cue_token(text: str, fallback: str = "") -> str:
    """Sanitize a quoted single-line CUE sheet token against control chars, newlines, and quotes."""
    cleaned = "".join(" " if ord(ch) < 32 else ch for ch in str(text or ""))
    cleaned = " ".join(cleaned.replace('"', "'").split())
    return cleaned or fallback


def _get_story_start(story: Any) -> float:
    if isinstance(story, dict):
        return float(story.get("start", story.get("start_time", 0.0)) or 0.0)
    return float(getattr(story, "start", getattr(story, "start_time", 0.0)) or 0.0)


def _get_story_title(story: Any, default_lbl: str) -> str:
    if isinstance(story, dict):
        val = story.get("title") or story.get("suggestion") or default_lbl
    else:
        val = getattr(story, "title", None) or getattr(story, "suggestion", None) or default_lbl
    return _sanitize_cue_token(str(val).strip() if val else default_lbl, fallback=default_lbl)


def generate_cue_sheet(
    stories: list,
    media_filename: str = "",
    album_title: str = "Album",
    project_title: Optional[str] = None,
    total_duration: float = 0.0,
) -> str:
    """Generate a standard red-book compatible .cue sheet from story segments."""
    lines = []
    title_to_use = project_title if project_title is not None else album_title
    clean_title = _sanitize_cue_token(title_to_use, fallback="Album")
    lines.append(f'TITLE "{clean_title}"')
    if media_filename:
        ext = Path(media_filename).suffix.lower()
        file_type = "MP3" if ext == ".mp3" else ("AIFF" if ext in (".aif", ".aiff") else "WAVE")
        clean_file = _sanitize_cue_token(Path(media_filename).name, fallback="audio.wav")
        lines.append(f'FILE "{clean_file}" {file_type}')
    else:
        lines.append('FILE "audio.wav" WAVE')

    sorted_stories = sorted(stories or [], key=_get_story_start)
    for i, story in enumerate(sorted_stories, 1):
        title = _get_story_title(story, f"Track {i}")
        cue_time = seconds_to_cue_time(_get_story_start(story))
        lines.append(f'  TRACK {i:02d} AUDIO')
        lines.append(f'    TITLE "{title}"')
        lines.append(f'    INDEX 01 {cue_time}')
    return "\n".join(lines) + "\n"


def generate_cue_content(
    stories: list,
    media_filename: str = "",
    album_title: str = "Album",
    project_title: Optional[str] = None,
    total_duration: float = 0.0,
) -> str:
    """Generate CUE sheet content from story segments (alias for generate_cue_sheet)."""
    return generate_cue_sheet(
        stories,
        media_filename=media_filename,
        album_title=album_title,
        project_title=project_title,
        total_duration=total_duration,
    )


def generate_youtube_chapters(stories: list, ensure_zero_start: bool = True) -> str:
    """Generate YouTube chapter markers / tracklist (e.g. 00:00 - Intro, 03:45 - Track 1)."""
    lines = []
    if not stories:
        return ""
    sorted_stories = sorted(stories, key=_get_story_start)
    first_start = _get_story_start(sorted_stories[0])
    if ensure_zero_start and first_start > 0.5:
        lines.append("00:00 - Intro")
    for story in sorted_stories:
        t = max(0.0, _get_story_start(story))
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = int(t % 60)
        if h > 0:
            ts_str = f"{h:02d}:{m:02d}:{s:02d}"
        else:
            ts_str = f"{m:02d}:{s:02d}"
        raw_title = (
            story.get("title") or story.get("suggestion")
            if isinstance(story, dict)
            else getattr(story, "title", None) or getattr(story, "suggestion", None)
        )
        title = " ".join(str(raw_title or "").split()) or "Untitled Segment"
        lines.append(f"{ts_str} - {title}")
    return "\n".join(lines) + "\n"


def format_subtitles(
    blocks: List[Dict[str, Any]],
    fmt: str = "srt",
    include_speakers: bool = True,
    clean_text_fn: Optional[Callable[[str, str], str]] = None,
    time_offset: float = 0.0,
) -> str:
    """Format a list of story/transcript blocks into an SRT or WebVTT formatted string."""
    lines: List[str] = []
    is_vtt = (fmt.lower() == "vtt")
    if is_vtt:
        lines.append("WEBVTT\n")

    offset = float(time_offset or 0.0)
    counter = 1
    for block in blocks:
        raw_start = float(block.get("start", 0.0) or 0.0)
        raw_end = block.get("end")
        start = max(0.0, raw_start - offset)
        end = max(start, float(raw_end) - offset) if raw_end is not None else (start + 1.0)
        raw_text = block.get("text", "")
        spk = block.get("speaker", "")

        if clean_text_fn:
            text = clean_text_fn(raw_text, spk)
        else:
            text = raw_text.strip()

        if not text:
            continue

        # Collapse blank lines so multi-paragraph cues never break SRT/WebVTT block delimiters
        text = re.sub(r"\r\n?|\n", "\n", text)
        text = re.sub(r"\n{2,}", "\n", text).strip()
        if not text:
            continue
        if is_vtt and "-->" in text:
            text = text.replace("-->", "--&gt;")

        if include_speakers and spk:
            text = f"{spk}: {text}"

        start_ts = format_subtitle_timestamp(start, vtt=is_vtt)
        end_ts = format_subtitle_timestamp(end, vtt=is_vtt)

        if not is_vtt:
            lines.extend([str(counter), f"{start_ts} --> {end_ts}", text, ""])
        else:
            lines.extend([f"{start_ts} --> {end_ts}", text, ""])
        counter += 1

    return "\n".join(lines)


def write_subtitles_file(
    blocks: List[Dict[str, Any]],
    path: Path | str,
    fmt: str = "srt",
    include_speakers: bool = True,
    clean_text_fn: Optional[Callable[[str, str], str]] = None,
    time_offset: float = 0.0,
) -> None:
    """Writes formatted subtitles (SRT or VTT) to a destination path."""
    content = format_subtitles(
        blocks,
        fmt=fmt,
        include_speakers=include_speakers,
        clean_text_fn=clean_text_fn,
        time_offset=time_offset,
    )
    Path(path).write_text(content, encoding="utf-8")


def generate_srt_content(
    blocks: List[Dict[str, Any]],
    include_speakers: bool = True,
    clean_text_fn: Optional[Callable[[str, str], str]] = None,
    time_offset: float = 0.0,
) -> str:
    """Generate SubRip (.srt) subtitle content from blocks."""
    return format_subtitles(
        blocks,
        fmt="srt",
        include_speakers=include_speakers,
        clean_text_fn=clean_text_fn,
        time_offset=time_offset,
    )


def generate_vtt_content(
    blocks: List[Dict[str, Any]],
    include_speakers: bool = True,
    clean_text_fn: Optional[Callable[[str, str], str]] = None,
    time_offset: float = 0.0,
) -> str:
    """Generate WebVTT (.vtt) subtitle content from blocks."""
    return format_subtitles(
        blocks,
        fmt="vtt",
        include_speakers=include_speakers,
        clean_text_fn=clean_text_fn,
        time_offset=time_offset,
    )

