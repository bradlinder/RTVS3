"""assembly/exporter.py — Headless Story Builder Multi-Track DAW, Rough-Cut Audio & Script Exporter.

100% headless export engine (zero Qt GUI dependencies) supporting:
  - Stitched rough-cut WAV / MP3 audio (with optional FFmpeg loudnorm matching)
  - Non-destructive multi-track REAPER `.rpp` grouped by Track Role (Narration, Interview, Nat Sound)
  - CMX 3600 `.edl` edit decision list
  - Non-destructive FCPXML 1.9 `.fcpxml` referencing full original source media
  - Printable broadcast scripts (`.docx` and `.pdf`)
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

from .model import (
    STORY_BUILDER_NAME,
    TRACK_ROLE_INTERVIEW,
    TRACK_ROLE_NARRATION,
    TRACK_ROLE_NAT_SOUND,
    VALID_TRACK_ROLES,
    AssemblyClip,
    AssemblyProject,
)
from .preview_renderer import (
    DEFAULT_PREVIEW_CHANNELS,
    DEFAULT_PREVIEW_SAMPLE_RATE,
    build_preview_ffmpeg_command,
    resolve_playable_preview_segments,
)


def _format_tc_smpte(seconds: float, fps: int = 30) -> str:
    """Format seconds as HH:MM:SS:FF SMPTE timecode for EDL."""
    fps_i = max(1, int(fps or 30))
    total = max(0.0, float(seconds or 0.0))
    total_frames = int(round(total * fps_i))
    frames = total_frames % fps_i
    total_secs = total_frames // fps_i
    secs = total_secs % 60
    total_mins = total_secs // 60
    minutes = total_mins % 60
    hours = total_mins // 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"


def _format_runtime_hms(seconds: float) -> str:
    total = max(0.0, float(seconds or 0.0))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60.0
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:04.1f}"
    return f"{minutes:02d}:{secs:04.1f}"


def _build_timeline_entries(
    project: AssemblyProject,
    base_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Compute sequential timeline positions for every clip and narration placeholder."""
    entries: List[Dict[str, Any]] = []
    cursor = 0.0
    for idx, clip in enumerate(project.clips):
        if bool(getattr(clip, "is_soft_cut", False)):
            continue
        dur = clip.duration(narration_wpm=project.narration_wpm)
        resolved = clip.resolve_audio_path(base_dir=base_dir) if clip.is_audio else None
        entries.append(
            {
                "index": idx,
                "clip": clip,
                "resolved_audio": resolved,
                "timeline_start": round(cursor, 4),
                "timeline_end": round(cursor + dur, 4),
                "duration": round(dur, 4),
                "source_in": round(clip.effective_start, 4) if clip.is_audio else 0.0,
                "source_out": round(clip.effective_end, 4) if clip.is_audio else 0.0,
            }
        )
        cursor += dur
    return entries


# ---------------------------------------------------------------------------
# 1. Stitched Rough-Cut Audio Export (WAV / MP3)
# ---------------------------------------------------------------------------
def build_rough_cut_ffmpeg_command(
    project: AssemblyProject,
    output_path: Path,
    *,
    base_dir: Optional[Path] = None,
    ffmpeg_exe: str = "ffmpeg",
    audio_format: str = "wav",
    normalize_loudness: bool = False,
    target_lufs: float = -16.0,
    filter_script_path: Optional[Path] = None,
    include_narration_silence: bool = False,
    mp3_quality: Optional[str] = None,
) -> List[str]:
    """Build an FFmpeg command for stitched rough-cut WAV or MP3 export."""
    segments, _ = resolve_playable_preview_segments(
        project.clips,
        base_dir=base_dir,
        include_narration_silence=include_narration_silence,
        narration_wpm=int(getattr(project, "narration_wpm", 150) or 150),
    )
    if not segments:
        raise ValueError("No playable audio clips found to export.")

    from .audio_polish import build_per_file_gain_map, probe_project_source_loudness, resolve_room_tone_spec

    out_path = Path(output_path).expanduser().resolve()
    fmt = str(audio_format or out_path.suffix.lstrip(".") or "wav").strip().lower()
    rt_spec = resolve_room_tone_spec(getattr(project, "room_tone", None), base_dir=base_dir)
    per_file_gain: Optional[Dict[str, float]] = None
    if normalize_loudness:
        lufs_cache = dict(getattr(project, "clip_lufs_cache", {}) or {})
        unique_audio_paths = {str(s["path"]) for s in segments if not s.get("is_silence") and s.get("path")}
        if len(unique_audio_paths) >= 2 and any(p not in lufs_cache for p in unique_audio_paths):
            lufs_cache = probe_project_source_loudness(
                project.clips,
                base_dir=base_dir,
                ffmpeg_exe=ffmpeg_exe,
                existing_cache=lufs_cache,
            )
            project.clip_lufs_cache = dict(lufs_cache)
        if lufs_cache:
            per_file_gain = build_per_file_gain_map(lufs_cache, target_lufs=target_lufs)

    mp3_spec: Optional[Dict[str, Any]] = None
    out_channels = DEFAULT_PREVIEW_CHANNELS
    if fmt == "mp3":
        from export.mp3_quality import get_mp3_quality_spec, get_saved_mp3_export_quality

        resolved_mp3_q = mp3_quality if mp3_quality is not None else get_saved_mp3_export_quality()
        mp3_spec = get_mp3_quality_spec(resolved_mp3_q)
        if mp3_spec.get("channels") is not None:
            out_channels = int(mp3_spec["channels"])

    base_cmd = build_preview_ffmpeg_command(
        segments,
        output_wav=out_path,
        ffmpeg_exe=ffmpeg_exe,
        sample_rate=DEFAULT_PREVIEW_SAMPLE_RATE,
        channels=out_channels,
        room_tone=rt_spec,
        per_file_gain_db=per_file_gain,
    )

    if normalize_loudness:
        fc_idx = base_cmd.index("-filter_complex") + 1
        fc = base_cmd[fc_idx]
        map_idx = base_cmd.index("-map") + 1
        out_label = base_cmd[map_idx].strip("[]")
        lufs = max(-30.0, min(-8.0, float(target_lufs or -16.0)))
        base_cmd[fc_idx] = f"{fc};[{out_label}]loudnorm=I={lufs:.1f}:TP=-1.5:LRA=11[norma]"
        base_cmd[map_idx] = "[norma]"

    if filter_script_path is not None and "-filter_complex" in base_cmd:
        fc_flag_idx = base_cmd.index("-filter_complex")
        fc_body = base_cmd[fc_flag_idx + 1]
        script_p = Path(filter_script_path).expanduser().resolve()
        script_p.parent.mkdir(parents=True, exist_ok=True)
        script_p.write_text(fc_body, encoding="utf-8")
        base_cmd[fc_flag_idx] = "-filter_complex_script"
        base_cmd[fc_flag_idx + 1] = str(script_p)

    if fmt == "mp3":
        bitrate_val = str(mp3_spec["bitrate"]) if mp3_spec else "128k"
        codec_idx = base_cmd.index("-c:a") + 1
        base_cmd[codec_idx] = "libmp3lame"
        base_cmd.insert(codec_idx + 1, "-b:a")
        base_cmd.insert(codec_idx + 2, bitrate_val)

    return base_cmd


def export_assembly_rough_cut_audio(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
    ffmpeg_exe: str = "ffmpeg",
    audio_format: str = "wav",
    normalize_loudness: bool = False,
    target_lufs: float = -16.0,
    embed_chapters: bool = False,
    include_narration_silence: bool = False,
    mp3_quality: Optional[str] = None,
    timeout: float = 1800.0,
    cancel_check: Optional[Any] = None,
) -> Path:
    """Render a stitched rough-cut WAV or MP3 file from all playable clips."""
    import tempfile

    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_script: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            prefix="rtvs_fc_",
            suffix=".ffscript",
            delete=False,
            encoding="utf-8",
        ) as tf:
            tmp_script = Path(tf.name)

        cmd = build_rough_cut_ffmpeg_command(
            project,
            out_path,
            base_dir=base_dir,
            ffmpeg_exe=ffmpeg_exe,
            audio_format=audio_format,
            normalize_loudness=normalize_loudness,
            target_lufs=target_lufs,
            filter_script_path=tmp_script,
            include_narration_silence=include_narration_silence,
            mp3_quality=mp3_quality,
        )
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
        import threading as _threading
        import time as _time
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=creationflags,
        )
        stderr_chunks: List[str] = []

        def _drain_stderr() -> None:
            try:
                if proc.stderr is not None:
                    kept = 0
                    while True:
                        chunk = proc.stderr.read(8192)
                        if not chunk:
                            break
                        stderr_chunks.append(chunk)
                        kept += len(chunk)
                        while kept > 32768 and len(stderr_chunks) > 1:
                            kept -= len(stderr_chunks.pop(0))
            except Exception:
                pass

        err_thread = _threading.Thread(target=_drain_stderr, daemon=True)
        err_thread.start()
        deadline = _time.monotonic() + max(10.0, float(timeout))
        try:
            while True:
                rc = proc.poll()
                if rc is not None:
                    break
                if callable(cancel_check) and cancel_check():
                    proc.kill()
                    proc.wait(timeout=5)
                    raise RuntimeError("Rough-cut audio export cancelled by user.")
                if _time.monotonic() >= deadline:
                    proc.kill()
                    proc.wait(timeout=5)
                    raise RuntimeError(f"FFmpeg rough-cut export timed out after {timeout:.0f}s.")
                _time.sleep(0.05)
        finally:
            err_thread.join(timeout=2.0)
            if proc.stderr is not None:
                try:
                    proc.stderr.close()
                except Exception:
                    pass
        stderr_txt = "".join(stderr_chunks)
        if rc != 0 or not out_path.exists():
            raise RuntimeError(stderr_txt.strip() or f"FFmpeg exited with code {rc}")
    finally:
        if tmp_script is not None:
            try:
                tmp_script.unlink(missing_ok=True)
            except OSError:
                pass

    if str(audio_format or "").lower().strip() == "mp3" or out_path.suffix.lower() == ".mp3":
        from id3_tags import apply_mp3_export_id3_tags, build_chapters_from_assembly_project
        chapters = build_chapters_from_assembly_project(project) if embed_chapters else None
        apply_mp3_export_id3_tags(
            out_path,
            getattr(project, "id3_tags", None) or {},
            fallback_title=project.title or out_path.stem,
            fallback_album=project.title or out_path.stem,
            is_story_clip=False,
            chapters=chapters,
        )

    return out_path


# ---------------------------------------------------------------------------
# 2. Non-Destructive Multi-Track REAPER (.rpp) Export
# ---------------------------------------------------------------------------
def _rpp_escape(text: str) -> str:
    return str(text or "").replace('"', "'").replace("\r", " ").replace("\n", " ").strip()


def _reaper_source_type(src_path: Path) -> str:
    """Map audio/video file extension to Cockos REAPER `<SOURCE ...>` block type."""
    ext = src_path.suffix.lower()
    if ext == ".mp3":
        return "MP3"
    if ext in (".flac", ".fla"):
        return "FLAC"
    if ext in (".ogg", ".oga"):
        return "VORBIS"
    if ext == ".opus":
        return "OPUS"
    if ext in (".aif", ".aiff"):
        return "AIFF"
    if ext in (".m4a", ".mp4", ".aac", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".wma"):
        return "VIDEO"
    return "WAVE"


def _speaker_track_name(clip: AssemblyClip) -> str:
    """Return the DAW/NLE track name for a clip: Nat Sound, speaker name, or track role."""
    if clip.track_role == TRACK_ROLE_NAT_SOUND:
        return TRACK_ROLE_NAT_SOUND
    spk = str(clip.speaker or "").strip()
    return spk if spk else clip.track_role


def export_assembly_reaper_rpp(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
    embed_clip_ids: bool = True,
    include_notes: bool = True,
    color_items: bool = False,
    include_markers: bool = False,
    marker_style: str = "speakers",
    track_layout: str = "per_speaker",
    story_project_path: Optional[str | Path] = None,
) -> Path:
    """Export a non-destructive REAPER `.rpp` using the shared `export.rpp_writer` emitter."""
    from export.rpp_writer import build_rpp_item_lines, build_rpp_track_lines
    from reaper_bridge import reaper_color_from_hex
    from reaper_bundle_paths import normalize_bundle_stem, resolve_bundle_render_dir
    from speaker_palette import SpeakerColorAssigner

    color_assigner = SpeakerColorAssigner()

    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    entries = _build_timeline_entries(project, base_dir=base_dir)
    proj_title = _rpp_escape(project.title or f"{STORY_BUILDER_NAME} Sequence")
    norm_layout = str(track_layout or "per_speaker").strip().lower()
    if norm_layout not in ("single", "per_speaker"):
        norm_layout = "per_speaker"
    norm_mstyle = str(marker_style or "speakers").strip().lower()

    render_dir_path = resolve_bundle_render_dir(out_path)
    try:
        render_dir_path.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    render_dir = str(render_dir_path).replace("\\", "/")
    rpp_stem = normalize_bundle_stem(out_path.stem, fallback=out_path.stem)
    render_pattern = _rpp_escape(f"{rpp_stem}_reaper_processed")

    note_lines = [f"    |RTVS_PROJECT: {proj_title}"]
    if story_project_path and str(story_project_path).strip():
        sp_clean = str(Path(str(story_project_path)).expanduser().resolve()).replace("\\", "/")
        note_lines.append(f"    |RTVS_STORY_PROJECT: {_rpp_escape(sp_clean)}")

    from export.rpp_writer import build_rpp_render_target_lines

    sb_render_fmt = "flac"
    try:
        from PySide6.QtCore import QSettings
        from prs_shared import INTERNAL_APP_ID
        _rset = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        _rf = str(_rset.value("reaper_render_format", "flac") or "flac").strip().lower()
        if _rf in ("wav24", "flac", "mp3"):
            sb_render_fmt = _rf
    except Exception:
        pass

    total_est = max(0.05, float(entries[-1]["timeline_end"]) if entries else 0.05)
    render_lines = build_rpp_render_target_lines(
        render_dir,
        render_pattern,
        total_est,
        render_format=sb_render_fmt,
        sample_rate=44100,
    )

    lines: List[str] = [
        '<REAPER_PROJECT 0.1 "7.0" 1700000000',
        "  RIPPLE 0",
        "  GROUPOVERRIDE 0 0 0",
        "  AUTOXFADE 1",
        "  SAMPLERATE 44100 0 0",
        *render_lines,
        "  <NOTES",
        *note_lines,
        "  >",
    ]

    # Emit Story / Section Divider spans as REAPER Regions (flag 1)
    from .model import extract_section_spans

    section_spans = extract_section_spans(project, base_dir=base_dir, include_narration_silence=True)
    for reg_idx, sp in enumerate(section_spans, 1):
        reg_label = _rpp_escape(str(sp.get("title") or f"Story {reg_idx}"))
        lines.append(f'  MARKER {reg_idx} {float(sp["start"]):.4f} "{reg_label}" 1 0 1 R')
        lines.append(f'  MARKER {reg_idx} {float(sp["end"]):.4f} "" 1 0 1 R')

    marker_id = len(section_spans) + 1
    for entry in entries:
        clip: AssemblyClip = entry["clip"]
        if clip.is_narration_placeholder:
            label = _rpp_escape(f"NARRATION: {clip.text[:60]}")
            lines.append(f'  MARKER {marker_id} {entry["timeline_start"]:.4f} "{label}" 0 0 1 R')
            marker_id += 1

    # Group audio clips either onto one track or per speaker in first-appearance order
    track_groups: Dict[str, List[Dict[str, Any]]] = {}
    for entry in entries:
        clip = entry["clip"]
        if not clip.is_audio:
            continue
        t_name = proj_title if norm_layout == "single" else _speaker_track_name(clip)
        track_groups.setdefault(t_name, []).append(entry)

    for track_name, group_entries in track_groups.items():
        item_blocks: List[List[str]] = []
        for entry in group_entries:
            clip = entry["clip"]
            src_path = entry["resolved_audio"] or Path(clip.source_audio_abs or clip.source_audio)
            src_str = str(src_path).replace("\\", "/")
            item_name = (
                f"{clip.speaker}: {clip.text[:45]}" if clip.speaker else clip.text[:50] or src_path.name
            )
            spk_color_val = 0
            if color_items and clip.speaker:
                spk_hex = color_assigner.get_hex(clip.speaker)
                spk_color_val = reaper_color_from_hex(spk_hex)

            take_markers: List[Dict[str, Any]] = []
            if include_markers and norm_mstyle != "none":
                if norm_mstyle == "speakers":
                    take_markers.append({
                        "rel_offset_sec": 0.0,
                        "name": clip.speaker or "Speaker",
                        "color": spk_color_val,
                    })
                elif norm_mstyle == "sentences":
                    src_in = float(entry["source_in"])
                    src_out = float(entry.get("source_out", src_in + float(entry["duration"])))
                    clip_words = [
                        w
                        for w in (clip.words or [])
                        if isinstance(w, dict)
                        and str(w.get("word", "")).strip()
                        and float(w.get("end", w.get("start", src_in)) or src_in) > src_in
                        and float(w.get("start", src_in) or src_in) < src_out
                    ]
                    if clip_words:
                        sent_start: Optional[float] = None
                        sent_tokens: List[str] = []

                        def _flush_sent_marker() -> None:
                            nonlocal sent_start, sent_tokens
                            if sent_start is None or not sent_tokens:
                                sent_start = None
                                sent_tokens = []
                                return
                            snippet = " ".join(sent_tokens[:6])
                            if len(snippet) > 42:
                                snippet = snippet[:39].rstrip() + "..."
                            elif len(sent_tokens) > 6:
                                snippet += "..."
                            rel_off = max(0.0, min(float(entry["duration"]), sent_start - src_in))
                            lbl = (
                                f"{clip.speaker}: {snippet}"
                                if (clip.speaker and not take_markers)
                                else snippet
                            )
                            take_markers.append({
                                "rel_offset_sec": round(rel_off, 4),
                                "name": lbl,
                                "color": spk_color_val,
                            })
                            sent_start = None
                            sent_tokens = []

                        for w in clip_words:
                            w_txt = str(w.get("word", "")).strip()
                            if sent_start is None:
                                sent_start = max(src_in, float(w.get("start", src_in) or src_in))
                            sent_tokens.append(w_txt)
                            if w_txt.endswith((".", "!", "?")):
                                _flush_sent_marker()
                        _flush_sent_marker()
                    else:
                        take_markers.append({
                            "rel_offset_sec": 0.0,
                            "name": (f"{clip.speaker}: {clip.text[:32]}" if clip.speaker else clip.text[:32]) or "Clip",
                            "color": spk_color_val,
                        })

            notes_body = ""
            if include_notes and clip.text:
                prefix = f"{clip.speaker}: " if clip.speaker else ""
                notes_body = f"{prefix}{clip.text}"

            _curve_map = {"linear": 0, "logarithmic": 1, "exponential": 2, "s_curve": 6}
            _rpp_curve = _curve_map.get(str(getattr(clip, "fade_curve", "linear") or "linear").strip().lower(), 1)
            item_blocks.append(
                build_rpp_item_lines(
                    position=float(entry["timeline_start"]),
                    length=float(entry["duration"]),
                    source_offset=float(entry["source_in"]),
                    title=item_name,
                    source_file=src_str,
                    source_type=_reaper_source_type(src_path),
                    fade_in=max(0.015, float(getattr(clip, "fade_in", 0.0) or 0.0)),
                    fade_out=max(0.015, float(getattr(clip, "fade_out", 0.0) or 0.0)),
                    fade_in_curve=_rpp_curve,
                    fade_out_curve=_rpp_curve,
                    is_muted=bool(getattr(clip, "is_muted", False)),
                    color_val=spk_color_val,
                    take_markers=take_markers,
                    clip_id=clip.id if embed_clip_ids else "",
                    notes_text=notes_body,
                    include_notes=bool(include_notes),
                )
            )
        lines.extend(build_rpp_track_lines(track_name, item_blocks))

    lines.append(">")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# 3. CMX 3600 EDL Export
# ---------------------------------------------------------------------------
def export_assembly_edl(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
) -> Path:
    """Export a CMX 3600 `.edl` referencing full original source media."""
    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    entries = _build_timeline_entries(project, base_dir=base_dir)
    title = (project.title or f"{STORY_BUILDER_NAME} Sequence").upper()

    lines: List[str] = [f"TITLE: {title}", "FCM: NON-DROP FRAME", ""]
    edit_num = 1
    for entry in entries:
        clip: AssemblyClip = entry["clip"]
        if clip.is_silence:
            continue
        if getattr(clip, "is_section_divider", False):
            lines.append(f"* SECTION @ {_format_tc_smpte(entry['timeline_start'])}: {clip.text[:80]}")
            lines.append("")
            continue
        if not clip.is_audio:
            lines.append(f"* NARRATION PLACEHOLDER @ {_format_tc_smpte(entry['timeline_start'])}: {clip.text[:80]}")
            lines.append("")
            continue
        if bool(getattr(clip, "is_muted", False)):
            lines.append(f"* MUTED CLIP @ {_format_tc_smpte(entry['timeline_start'])} - {_format_tc_smpte(entry['timeline_end'])}")
            lines.append("")
            continue
        src_path = entry["resolved_audio"] or Path(clip.source_audio_abs or clip.source_audio)
        reel = src_path.stem[:8].upper() or "AX"
        src_in = _format_tc_smpte(entry["source_in"])
        src_out = _format_tc_smpte(entry["source_out"])
        rec_in = _format_tc_smpte(entry["timeline_start"])
        rec_out = _format_tc_smpte(entry["timeline_end"])
        lines.append(f"{edit_num:03d}  {reel:<8} AA    C        {src_in} {src_out} {rec_in} {rec_out}")
        lines.append(f"* FROM CLIP NAME: {src_path.name}")
        lines.append(f"* TRACK ROLE: {clip.track_role}")
        if clip.speaker:
            lines.append(f"* SPEAKER: {clip.speaker}")
        lines.append("")
        edit_num += 1

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# 4. Non-Destructive Multi-Track FCPXML 1.9 Export
# ---------------------------------------------------------------------------
def export_assembly_fcpxml(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
) -> Path:
    """Export a non-destructive multi-track FCPXML 1.9 timeline grouped by Track Role."""
    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    entries = _build_timeline_entries(project, base_dir=base_dir)
    title = xml_escape(project.title or f"{STORY_BUILDER_NAME} Sequence")

    # Assign lanes sequentially per non-empty speaker/track group
    track_lanes: Dict[str, int] = {}
    for entry in entries:
        if entry["clip"].is_audio and not bool(getattr(entry["clip"], "is_muted", False)):
            t_name = _speaker_track_name(entry["clip"])
            if t_name not in track_lanes:
                track_lanes[t_name] = len(track_lanes) + 1

    # Deduplicate audio assets
    asset_ids: Dict[str, str] = {}
    asset_xml: List[str] = []
    for entry in entries:
        clip: AssemblyClip = entry["clip"]
        if not clip.is_audio or bool(getattr(clip, "is_muted", False)):
            continue
        src_path = entry["resolved_audio"] or Path(clip.source_audio_abs or clip.source_audio)
        key = str(src_path)
        if key not in asset_ids:
            aid = f"r{len(asset_ids) + 2}"
            asset_ids[key] = aid
            uri = src_path.as_uri() if src_path.is_absolute() else key
            asset_xml.append(
                f'    <asset id="{aid}" name="{xml_escape(src_path.name)}" src="{xml_escape(uri)}" hasAudio="1" audioSources="1" audioChannels="2" audioRate="44100"/>'
            )

    total_dur = max(0.1, project.total_duration())
    clip_xml: List[str] = []
    for entry in entries:
        clip = entry["clip"]
        if not clip.is_audio or bool(getattr(clip, "is_muted", False)):
            continue
        src_path = entry["resolved_audio"] or Path(clip.source_audio_abs or clip.source_audio)
        aid = asset_ids[str(src_path)]
        lane = track_lanes.get(_speaker_track_name(clip), 1)
        name = xml_escape(f"{clip.speaker}: {clip.text[:40]}" if clip.speaker else src_path.name)
        clip_xml.append(
            f'            <asset-clip ref="{aid}" lane="{lane}" offset="{entry["timeline_start"]:.3f}s" '
            f'name="{name}" start="{entry["source_in"]:.3f}s" duration="{entry["duration"]:.3f}s" '
            f'audioRole="{xml_escape(clip.track_role.lower())}"/>'
        )

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<!DOCTYPE fcpxml>",
        '<fcpxml version="1.9">',
        "  <resources>",
        '    <format id="r1" name="FFVideoFormat1080p30" frameDuration="100/3000s" width="1920" height="1080"/>',
        *asset_xml,
        "  </resources>",
        "  <library>",
        f'    <event name="{title}">',
        f'      <project name="{title}">',
        f'        <sequence format="r1" duration="{total_dur:.3f}s" tcStart="0s" tcFormat="NDF">',
        "          <spine>",
        f'            <gap name="Timeline" offset="0s" duration="{total_dur:.3f}s">',
        *clip_xml,
        "            </gap>",
        "          </spine>",
        "        </sequence>",
        "      </project>",
        "    </event>",
        "  </library>",
        "</fcpxml>",
    ]
    out_path.write_text("\n".join(xml_lines) + "\n", encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# 5. Printable Broadcast Script Exports (DOCX & PDF)
# ---------------------------------------------------------------------------
def format_broadcast_script_lines(project: AssemblyProject, base_dir: Optional[Path] = None) -> List[str]:
    """Build clean broadcast script lines for printable DOCX/PDF/TXT export."""
    title = project.title or f"Untitled {STORY_BUILDER_NAME}"
    lines: List[str] = [
        title.upper(),
        f"Total Broadcast Runtime: {_format_runtime_hms(project.total_duration())}",
        "=" * 64,
        "",
    ]
    idx = 0
    for clip in project.clips:
        if clip.is_silence or bool(getattr(clip, "is_soft_cut", False)) or bool(getattr(clip, "is_muted", False)):
            continue
        idx += 1
        dur = _format_runtime_hms(clip.duration(narration_wpm=project.narration_wpm))
        if clip.is_audio:
            src_name = Path(clip.source_audio_abs or clip.source_audio).name
            header = f"{idx}. [{clip.track_role.upper()}] {clip.speaker or 'SPEAKER'} ({dur} | {src_name} {_format_runtime_hms(clip.effective_start)}-{_format_runtime_hms(clip.effective_end)})"
        else:
            header = f"{idx}. [{clip.track_role.upper()} - SCRIPT] {clip.speaker or 'HOST'} (Est. {dur})"
        lines.append(header)
        lines.append(clip.text.strip() or "(empty)")
        lines.append("")
    return lines


def export_assembly_script_docx(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
) -> Path:
    """Export a formatted printable broadcast script `.docx` with emphasis formatting and native Word comments."""
    import io
    from docx import Document
    from docx.enum.text import WD_COLOR_INDEX
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, RGBColor
    from export.docx import inject_native_comments_to_docx
    from .script_formatting import HIGHLIGHT_PALETTE, normalize_clip_comments, split_text_into_styled_runs

    def _style_narration_paragraph(p: Any) -> None:
        """Apply light-green shading and a solid green left accent border to an unrecorded narration paragraph."""
        p_pr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F0FDF4")
        p_pr.append(shd)
        pbdr = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "18")
        left.set(qn("w:space"), "8")
        left.set(qn("w:color"), "16A34A")
        pbdr.append(left)
        p_pr.append(pbdr)
        p.paragraph_format.left_indent = Inches(0.12)

    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    title = project.title or f"Untitled {STORY_BUILDER_NAME}"
    doc.add_heading(title, level=1)
    doc.add_paragraph(f"Total Broadcast Runtime: {_format_runtime_hms(project.total_duration())}")
    para_idx = 2  # 0=heading, 1=runtime subtitle
    comments_map: Dict[int, List[Dict[str, Any]]] = {}
    wpm_val = max(30.0, float(getattr(project, "narration_wpm", 150.0) or 150.0))

    idx = 0
    for clip in project.clips:
        if clip.is_silence or bool(getattr(clip, "is_soft_cut", False)) or bool(getattr(clip, "is_muted", False)):
            continue
        idx += 1
        is_nar = bool(clip.is_narration_placeholder)
        dur_sec = clip.duration(narration_wpm=wpm_val)
        dur = _format_runtime_hms(dur_sec)
        body_text = clip.text.strip() or "(empty)"
        p_head = doc.add_paragraph()
        if is_nar:
            wc = len(clip.text.split())
            word_lbl = "word" if wc == 1 else "words"
            est_int = max(1, int(round(dur_sec))) if dur_sec > 0 else 0
            est_disp = f"~{est_int}s" if est_int < 60 else f"~{est_int // 60}:{est_int % 60:02d}"
            run_head = p_head.add_run(
                f"{idx}. [NARRATION — UNRECORDED] {clip.speaker or 'Host'} "
                f"({est_disp} · {wc} {word_lbl} @ {int(round(wpm_val))} WPM)"
            )
            run_head.bold = True
            run_head.italic = True
            run_head.font.color.rgb = RGBColor(0x15, 0x80, 0x3D)
            _style_narration_paragraph(p_head)
        else:
            run_head = p_head.add_run(
                f"{idx}. [{clip.track_role.upper()}] {clip.speaker or 'SPEAKER'} ({dur})"
            )
            run_head.bold = True
        para_idx += 1

        p_body = doc.add_paragraph()
        if is_nar:
            _style_narration_paragraph(p_body)
        styled_runs = split_text_into_styled_runs(body_text, getattr(clip, "formatting", []) or [])
        if not styled_runs:
            r = p_body.add_run(body_text)
            if is_nar:
                r.font.color.rgb = RGBColor(0x14, 0x53, 0x2D)
        else:
            for sr in styled_runs:
                r = p_body.add_run(sr["text"])
                if is_nar:
                    r.font.color.rgb = RGBColor(0x14, 0x53, 0x2D)
                if sr["bold"]:
                    r.bold = True
                if sr["italic"]:
                    r.italic = True
                if sr["underline"]:
                    r.underline = True
                hl = sr.get("highlight") or ""
                if hl and hl in HIGHLIGHT_PALETTE:
                    color_attr = HIGHLIGHT_PALETTE[hl]["docx_color"]
                    wd_color = getattr(WD_COLOR_INDEX, color_attr, None)
                    if wd_color is not None:
                        r.font.highlight_color = wd_color

        clip_cmts = normalize_clip_comments(getattr(clip, "comments", []) or [])
        if clip_cmts:
            comments_map[para_idx] = [
                {
                    "text": c["text"],
                    "selected_text": c.get("selected_text", ""),
                    "author": c.get("author", "Producer"),
                }
                for c in clip_cmts
            ]
        para_idx += 1

    buf = io.BytesIO()
    doc.save(buf)
    docx_bytes = buf.getvalue()
    if comments_map:
        docx_bytes = inject_native_comments_to_docx(docx_bytes, comments_map)
    out_path.write_bytes(docx_bytes)
    return out_path


def export_assembly_script_pdf(
    project: AssemblyProject,
    output_path: str | Path,
    *,
    base_dir: Optional[Path] = None,
) -> Path:
    """Export a formatted printable broadcast script `.pdf` preserving emphasis formatting and producer notes."""
    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    from export.pdf import TranscriptPdfWriter
    from .script_formatting import HIGHLIGHT_PALETTE, normalize_clip_comments, split_text_into_styled_runs

    title = project.title or f"Untitled {STORY_BUILDER_NAME}"
    writer = TranscriptPdfWriter()
    writer.add_header(title, f"Total Broadcast Runtime: {_format_runtime_hms(project.total_duration())}")
    wpm_val = max(30.0, float(getattr(project, "narration_wpm", 150.0) or 150.0))
    idx = 0
    for clip in project.clips:
        if clip.is_silence or bool(getattr(clip, "is_soft_cut", False)) or bool(getattr(clip, "is_muted", False)):
            continue
        idx += 1
        is_nar = bool(clip.is_narration_placeholder)
        dur_sec = clip.duration(narration_wpm=wpm_val)
        dur = _format_runtime_hms(dur_sec)
        body_text = clip.text.strip() or "(empty)"
        if is_nar:
            wc = len(clip.text.split())
            word_lbl = "word" if wc == 1 else "words"
            est_int = max(1, int(round(dur_sec))) if dur_sec > 0 else 0
            est_disp = f"~{est_int}s" if est_int < 60 else f"~{est_int // 60}:{est_int % 60:02d}"
            label = (
                f"{idx}. [NARRATION - UNRECORDED] {clip.speaker or 'Host'} "
                f"({est_disp} · {wc} {word_lbl} @ {int(round(wpm_val))} WPM)"
            )
            writer.add_styled_paragraph(
                [{"text": label, "bold": True, "italic": True}],
                font_size=10.0,
                text_rgb=(0.082, 0.502, 0.239),
                narration_card=True,
            )
        else:
            label = f"{idx}. [{clip.track_role.upper()}] {clip.speaker or 'SPEAKER'} ({dur})"
            writer.add_paragraph(label)
        styled_runs = split_text_into_styled_runs(body_text, getattr(clip, "formatting", []) or [])
        if not styled_runs:
            pdf_runs = [{"text": body_text, "bold": False, "italic": False, "underline": False, "highlight_rgb": None}]
        else:
            pdf_runs = [
                {
                    "text": sr["text"],
                    "bold": sr["bold"],
                    "italic": sr["italic"],
                    "underline": sr["underline"],
                    "highlight_rgb": HIGHLIGHT_PALETTE[sr["highlight"]]["pdf_rgb"]
                    if sr.get("highlight") in HIGHLIGHT_PALETTE
                    else None,
                }
                for sr in styled_runs
            ]
        clip_cmts = normalize_clip_comments(getattr(clip, "comments", []) or [])
        cmt_str = " | ".join(
            f"\"{c['selected_text']}\": {c['text']}" if c.get("selected_text") else c["text"]
            for c in clip_cmts
        ) or None
        writer.add_styled_paragraph(
            pdf_runs,
            comment=cmt_str,
            text_rgb=(0.078, 0.325, 0.176) if is_nar else None,
            narration_card=is_nar,
        )
    out_path.write_bytes(writer.get_pdf_bytes())
    return out_path
