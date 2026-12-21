"""Multi-Platform Timeline and DAW Interchange Engine for Radio & TV Story Segmenter.

Provides production-grade timeline formatting and sequence project generators for:
- Cockos REAPER Project (.rpp) with tracks, media items, fades, and regions
- Magix Samplitude EDL (v1.5) broadcast edit decision lists
- Apple Final Cut Pro 7 XML (xmeml v5) / Adobe Premiere Pro / Audition sequence interchange
- Apple Final Cut Pro X XML (.fcpxml) / DaVinci Resolve sequence interchange
- Universal AAF Interchange (.aaf) Advanced Authoring Format XML sequence
- Hindenburg Broadcast Session (.nhx) radio and podcast broadcast timeline
- Audacity Label Track (.txt) marker import format
- Red Book Audio CD CUE Sheet (.cue) with 75 fps frames
- Universal DAW Marker List (.csv) timestamp and boundary metadata
"""
from __future__ import annotations

import os
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from export.subtitles import generate_cue_content


def _sanitize_line_token(text: str) -> str:
    """Sanitize a single-line DAW label for quoted .rpp/.edl tokens."""
    cleaned = "".join(" " if ord(ch) < 32 else ch for ch in str(text or ""))
    return " ".join(cleaned.replace('"', "'").split())


def _sanitize_path_token(text: str) -> str:
    """Sanitize a media file path for .rpp/.edl FILE tokens without collapsing consecutive spaces."""
    cleaned = "".join(" " if ord(ch) < 32 else ch for ch in str(text or ""))
    return cleaned.replace('"', "'").strip()


def _sanitize_rpp_note_line(line: str) -> str:
    """Sanitize a single line inside a REAPER <NOTES block against control characters."""
    return "".join(" " if (ord(ch) < 32 and ch != "\t") else ch for ch in str(line or ""))


def _file_uri(media_filename: str) -> str:
    """Build a percent-encoded RFC 3986 file:/// URI for XML/AAF interchange."""
    raw = str(media_filename or "audio.wav").strip()
    name = Path(raw).name or "audio.wav"
    if os.path.isabs(raw):
        try:
            return Path(raw).as_uri()
        except Exception:
            pass
    return "file:///" + urllib.parse.quote(name, safe="/:@-._~")


def _xml_escape(text: str) -> str:
    """Escape special XML characters and strip illegal XML 1.0 control chars."""
    if not text:
        return ""
    cleaned = "".join(
        ch for ch in str(text)
        if ord(ch) in (0x09, 0x0A, 0x0D) or ord(ch) >= 0x20
    )
    return (
        cleaned
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


# Harmonized accessible 8-color palette used for story segments in RTVS (theme_tokens.py)
RTVS_STORY_PALETTE: tuple[str, ...] = (
    "#2563eb",  # Cerulean
    "#d97706",  # Amber
    "#059669",  # Emerald
    "#7c3aed",  # Violet
    "#e11d48",  # Coral/Rose
    "#0d9488",  # Teal
    "#4f46e5",  # Indigo
    "#db2777",  # Berry/Pink
)


def reaper_color_from_hex(hex_str: str) -> int:
    """Convert #RRGGBB hex color to Cockos REAPER custom color integer (0x1000000 | 0x1RRGGBB)."""
    h = str(hex_str or "").lstrip("#")
    if len(h) != 6:
        return 0
    try:
        r = int(h[0:2], 16)
        g = int(h[2:4], 16)
        b = int(h[4:6], 16)
        return 0x1000000 | (r << 16) | (g << 8) | b
    except Exception:
        return 0


def _reaper_fade_curve_index(curve_name: str) -> int:
    """Map RTVS fade curve name to Cockos REAPER native curve shape index."""
    c = str(curve_name or "").lower().strip()
    if c in ("s_curve", "scurve", "cosine", "smooth"):
        return 3
    elif c in ("exponential", "exp", "fast_start"):
        return 1
    elif c in ("logarithmic", "log", "fast_end"):
        return 2
    return 0  # Linear default


def format_edl_timestamp(seconds: float) -> str:
    """Format seconds into standard Samplitude EDL timecode (HH:MM:SS:mmm)."""
    secs = max(0.0, float(seconds or 0.0))
    h = int(secs // 3600)
    m = int((secs % 3600) // 60)
    s = int(secs % 60)
    ms = int(round((secs - int(secs)) * 1000))
    if ms >= 1000:
        s += 1
        ms = 0
    if s >= 60:
        m += 1
        s = 0
    if m >= 60:
        h += 1
        m = 0
    return f"{h:02d}:{m:02d}:{s:02d}:{ms:03d}"


def _get_story_start(s: Any) -> float:
    if isinstance(s, dict):
        val = s.get("start", s.get("start_time", 0.0))
    else:
        val = getattr(s, "start", getattr(s, "start_time", 0.0))
    return max(0.0, float(val or 0.0))


def _get_story_end(s: Any, start_val: float) -> float:
    if isinstance(s, dict):
        val = s.get("end", s.get("end_time", start_val))
    else:
        val = getattr(s, "end", getattr(s, "end_time", start_val))
    return max(start_val, float(val if val is not None else start_val))


def build_timeline_clips(
    stories: list,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    apply_fades: bool = True,
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> List[Dict[str, Any]]:
    """Build an ordered list of timeline clips, supporting Full Episode continuous splits and story cuts."""
    norm_scope = str(scope or "all_stories").lower().strip()
    is_full_episode_scope = norm_scope in ("full", "full_and_all_stories")
    mode = str(unselected_audio_mode or "exclude").lower().strip()

    # Determine reference story list for indexing & palette colors
    ref_list = all_stories if all_stories else (stories or [])
    story_to_idx = {id(s): i for i, s in enumerate(ref_list)}

    # Target stories to place on timeline
    target_stories = all_stories if (is_full_episode_scope and all_stories) else (stories or [])
    sorted_stories = sorted(target_stories, key=lambda s: _get_story_start(s))

    selected_ids = {id(s) for s in (stories or [])}

    # For Full Episode scope, the entire episode from 0:00 to total_duration must be continuous with splits.
    include_gaps = is_full_episode_scope or (mode in ("split", "muted"))

    if not include_gaps or not sorted_stories:
        clips: List[Dict[str, Any]] = []
        for s in sorted_stories:
            start = _get_story_start(s)
            end = _get_story_end(s, start)
            title = str(getattr(s, "title", "") if not isinstance(s, dict) else s.get("title", "")).strip() or "Story"
            f_in = float(getattr(s, "fade_in", 0.0) if not isinstance(s, dict) else s.get("fade_in", 0.0)) if apply_fades else 0.0
            f_out = float(getattr(s, "fade_out", 0.0) if not isinstance(s, dict) else s.get("fade_out", 0.0)) if apply_fades else 0.0
            f_curve = str(getattr(s, "fade_curve", "linear") if not isinstance(s, dict) else s.get("fade_curve", "linear")) or "linear"
            idx = story_to_idx.get(id(s), 0)
            c_hex = RTVS_STORY_PALETTE[idx % len(RTVS_STORY_PALETTE)]
            c_val = reaper_color_from_hex(c_hex)
            raw_cid = (s.get("rtvs_clip_id") or s.get("id")) if isinstance(s, dict) else (getattr(s, "rtvs_clip_id", None) or getattr(s, "id", None))
            clips.append({
                "start": start,
                "end": end,
                "duration": max(0.0, end - start),
                "title": title,
                "is_unselected": False,
                "is_muted": False,
                "fade_in": f_in,
                "fade_out": f_out,
                "fade_curve": f_curve,
                "is_story": True,
                "color_hex": c_hex,
                "color_val": c_val,
                "story_index": idx + 1,
                "rtvs_clip_id": str(raw_cid).strip() if raw_cid else f"story_{idx + 1}",
            })
        return clips

    clips = []
    current_time = 0.0
    is_muted = (mode == "muted")

    for s in sorted_stories:
        start = _get_story_start(s)
        end = _get_story_end(s, start)
        title = str(getattr(s, "title", "") if not isinstance(s, dict) else s.get("title", "")).strip() or "Story"
        f_in = float(getattr(s, "fade_in", 0.0) if not isinstance(s, dict) else s.get("fade_in", 0.0)) if apply_fades else 0.0
        f_out = float(getattr(s, "fade_out", 0.0) if not isinstance(s, dict) else s.get("fade_out", 0.0)) if apply_fades else 0.0
        f_curve = str(getattr(s, "fade_curve", "linear") if not isinstance(s, dict) else s.get("fade_curve", "linear")) or "linear"

        # Audio section before this story (not associated with any story: no label)
        if start > current_time + 0.005:
            clips.append({
                "start": current_time,
                "end": start,
                "duration": max(0.0, start - current_time),
                "title": "",  # Sections not associated with a story are not labeled
                "is_unselected": True,
                "is_muted": is_muted,
                "fade_in": 0.0,
                "fade_out": 0.0,
                "fade_curve": "linear",
                "is_story": False,
                "color_hex": "",
                "color_val": 0,
                "story_index": 0,
            })

        idx = story_to_idx.get(id(s), 0)
        c_hex = RTVS_STORY_PALETTE[idx % len(RTVS_STORY_PALETTE)]
        c_val = reaper_color_from_hex(c_hex)
        is_unselected_story = (id(s) not in selected_ids) and (not is_full_episode_scope)
        story_is_muted = is_muted if is_unselected_story else False
        raw_cid = (s.get("rtvs_clip_id") or s.get("id")) if isinstance(s, dict) else (getattr(s, "rtvs_clip_id", None) or getattr(s, "id", None))

        clips.append({
            "start": start,
            "end": end,
            "duration": max(0.0, end - start),
            "title": title,
            "is_unselected": is_unselected_story,
            "is_muted": story_is_muted,
            "fade_in": f_in,
            "fade_out": f_out,
            "fade_curve": f_curve,
            "is_story": True,
            "color_hex": c_hex,
            "color_val": c_val,
            "story_index": idx + 1,
            "rtvs_clip_id": str(raw_cid).strip() if raw_cid else f"story_{idx + 1}",
        })
        current_time = max(current_time, end)

    eff_total = max(float(total_duration or 0.0), current_time)
    if eff_total > current_time + 0.005:
        # Audio section after last story (not associated with any story: no label)
        clips.append({
            "start": current_time,
            "end": eff_total,
            "duration": max(0.0, eff_total - current_time),
            "title": "",  # Sections not associated with a story are not labeled
            "is_unselected": True,
            "is_muted": is_muted,
            "fade_in": 0.0,
            "fade_out": 0.0,
            "fade_curve": "linear",
            "is_story": False,
            "color_hex": "",
            "color_val": 0,
            "story_index": 0,
        })

    return clips


def _build_reaper_track_block(
    track_name: str,
    clips: List[Dict[str, Any]],
    source_type: str,
    media_name_only: str,
    main_win: Any = None,
    reaper_include_notes: bool = False,
    reaper_include_markers: bool = False,
    reaper_marker_style: str = "speakers",
    reaper_speaker_colors: bool = False,
    reaper_apply_story_colors: bool = True,
    precomputed_sentences: Optional[List[Dict[str, Any]]] = None,
    embed_clip_ids: bool = False,
) -> List[str]:
    """Generate a clean Cockos REAPER <TRACK block with media items, fades, colors, notes, markers, and source offsets."""
    track_guid = f"{{{str(uuid.uuid4()).upper()}}}"
    clean_track_name = _sanitize_line_token(track_name) or "Track"
    clean_media_name = _sanitize_path_token(media_name_only) or "audio.wav"

    lines: List[str] = [
        f'  <TRACK {track_guid}',
        f'    NAME "{clean_track_name}"',
        '    PEAKCOL 16576',
        '    BEAT -1',
        '    VOLPAN 1 0 -1 -1 1',
        '    MUTESOLO 0 0 0',
        '    IPHASE 0',
    ]

    has_extra_reaper_features = bool(
        (reaper_include_notes or reaper_include_markers or reaper_speaker_colors)
        and (main_win is not None or precomputed_sentences is not None)
    )

    for clip_idx, clip in enumerate(clips, 1):
        start = clip["start"]
        end = clip["end"]
        length = max(0.001, end - start)
        title = _sanitize_line_token(clip["title"])
        item_guid = f"{{{str(uuid.uuid4()).upper()}}}"
        mute_val = 1 if clip.get("is_muted") else 0
        f_in = clip.get("fade_in", 0.0)
        f_out = clip.get("fade_out", 0.0)
        c_in = _reaper_fade_curve_index(clip.get("fade_curve", "linear"))
        c_out = _reaper_fade_curve_index(clip.get("fade_curve", "linear"))
        color_val = clip.get("color_val", 0) if reaper_apply_story_colors else 0

        clip_data: Dict[str, Any] = {}
        if has_extra_reaper_features and clip.get("is_story", True):
            try:
                from reaper_bridge import get_reaper_clip_notes_and_markers
                clip_data = get_reaper_clip_notes_and_markers(
                    main_win=main_win,
                    start_sec=start,
                    end_sec=end,
                    marker_style=reaper_marker_style,
                    apply_speaker_color=reaper_speaker_colors,
                    include_notes=reaper_include_notes,
                    include_markers=reaper_include_markers,
                    precomputed_sentences=precomputed_sentences,
                )
            except Exception:
                clip_data = {}

        if reaper_speaker_colors and clip_data.get("primary_color", 0) > 0:
            color_val = clip_data["primary_color"]

        item_lines = [
            '    <ITEM',
            f'      POSITION {start:.6f}',
            '      SNAPOFFS 0.000000',
            f'      LENGTH {length:.6f}',
            '      LOOP 0',
            '      ALLTAKES 0',
        ]
        if color_val > 0:
            item_lines.append(f'      COLOR {color_val} B')
        item_lines.extend([
            f'      FADEIN {c_in} {f_in:.6f} 0.000000 1 0 0 0',
            f'      FADEOUT {c_out} {f_out:.6f} 0.000000 1 0 0 0',
            f'      MUTE {mute_val}',
            '      SEL 0',
            f'      IGUID {item_guid}',
            f'      NAME "{title}"',
            f'      SOFFS {start:.6f}',
        ])

        take_markers = clip_data.get("markers", [])
        if reaper_include_markers and take_markers:
            for m in take_markers:
                # REAPER .rpp TKM positions are in source-media time (matching SOFFS), not item-relative time.
                m_off = start + max(0.0, float(m.get("rel_offset_sec", 0.0)))
                m_name = _sanitize_line_token(m.get("name", ""))
                m_col = int(m.get("color", 0) or 0)
                item_lines.append(f'      TKM {m_off:.6f} "{m_name}" {m_col} 0')

        item_lines.extend([
            f'      <SOURCE {source_type}',
            f'        FILE "{clean_media_name}"',
            '      >',
        ])

        notes_text = str(clip_data.get("notes", "") or "").strip()
        note_lines_out: List[str] = []
        if embed_clip_ids:
            cid = str(
                clip.get("rtvs_clip_id")
                or (f"story_{clip.get('story_index')}" if clip.get("story_index") else f"clip_{clip_idx}")
            ).strip()
            if cid:
                note_lines_out.append(f"[RTVS_CLIP_ID:{_sanitize_rpp_note_line(cid)}]")
        if reaper_include_notes and notes_text:
            note_lines_out.extend(_sanitize_rpp_note_line(n_line) for n_line in notes_text.splitlines())
        if note_lines_out:
            item_lines.append('      <NOTES')
            for n_line in note_lines_out:
                item_lines.append(f'        |{n_line}')
            item_lines.append('      >')
        if not reaper_include_notes:
            item_lines.extend([
                '      <EXT',
                '        RTVS3_INCLUDE_NOTES 0',
                '      >',
            ])

        item_lines.append('    >')
        lines.extend(item_lines)

    lines.append('  >')  # Close TRACK
    return lines


def generate_reaper_project(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    apply_fades: bool = True,
    sample_rate: int = 44100,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
    main_win: Any = None,
    reaper_include_notes: bool = False,
    reaper_include_markers: bool = False,
    reaper_marker_style: str = "speakers",
    reaper_speaker_colors: bool = False,
    use_absolute_media_path: bool = False,
    embed_clip_ids: bool = False,
    reaper_track_layout: str = "single",
    reaper_include_regions: bool = True,
    reaper_apply_story_colors: bool = True,
    render_target_dir: Optional[str] = None,
    render_pattern: Optional[str] = None,
    render_format: str = "wav24",
) -> str:
    """Generate a clean, warning-free Cockos REAPER project file (.rpp) with scope-aware tracks, fades, and regions."""
    norm_scope = str(scope or "all_stories").lower().strip()
    norm_layout = str(reaper_track_layout or "single").lower().strip()
    if norm_layout not in ("single", "per_story", "per_speaker"):
        norm_layout = "single"
    clean_proj_title = _sanitize_line_token(project_title or "Segmented Project") or "Segmented Project"
    media_path_str = str(media_filename or "audio.wav")
    if use_absolute_media_path and media_filename:
        try:
            abs_media = str(Path(media_path_str).expanduser().resolve()).replace("\\", "/")
        except Exception:
            abs_media = media_path_str.replace("\\", "/")
        media_name_only = _sanitize_path_token(abs_media) or "audio.wav"
    else:
        media_name_only = _sanitize_path_token(Path(media_path_str).name) or "audio.wav"
    ext = Path(media_path_str).suffix.lower()

    if ext == ".mp3":
        source_type = "MP3"
    elif ext in (".flac", ".fla"):
        source_type = "FLAC"
    elif ext in (".ogg", ".oga"):
        source_type = "VORBIS"
    elif ext == ".opus":
        source_type = "OPUS"
    elif ext in (".aif", ".aiff"):
        source_type = "AIFF"
    elif ext in (".m4a", ".mp4", ".aac", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".wma"):
        source_type = "VIDEO"
    else:
        source_type = "WAVE"

    precomputed_sentences = None
    if (reaper_include_notes or reaper_include_markers or reaper_speaker_colors or norm_layout == "per_speaker") and main_win is not None:
        try:
            from reaper_bridge import _extract_formatted_transcript_sentences
            precomputed_sentences = _extract_formatted_transcript_sentences(main_win)
        except Exception:
            precomputed_sentences = []

    lines: List[str] = [
        '<REAPER_PROJECT 0.1 "7.0/OSX64" 1710000000',
        '  RIPPLE 0',
        '  GROUPOVERRIDE 0 0 0',
        '  AUTOXFADE 1',
        '  ENVATTACH 1',
        '  POOLEDENVATTACH 0',
        f'  SAMPLERATE {int(sample_rate)} 0 0',
        '  TIMEMODE 0 0 -1 30 0',
        f'  <NOTES\n    |{clean_proj_title} - Exported from Radio & TV Story Segmenter\n  >',
    ]
    if render_target_dir and render_pattern:
        from export.rpp_writer import build_rpp_render_target_lines
        lines.extend(
            build_rpp_render_target_lines(
                render_dir=render_target_dir,
                render_pattern=render_pattern,
                render_end_sec=max(0.05, float(total_duration or 0.0)),
                render_format=render_format,
                sample_rate=sample_rate,
            )
        )

    track_extra_kwargs = {
        "main_win": main_win,
        "reaper_include_notes": reaper_include_notes,
        "reaper_include_markers": reaper_include_markers,
        "reaper_marker_style": reaper_marker_style,
        "reaper_speaker_colors": reaper_speaker_colors,
        "reaper_apply_story_colors": reaper_apply_story_colors,
        "precomputed_sentences": precomputed_sentences,
        "embed_clip_ids": embed_clip_ids,
    }

    def _emit_tracks_for_clips(default_track_label: str, clip_list: List[Dict[str, Any]]) -> None:
        if norm_layout == "per_story":
            groups: Dict[str, List[Dict[str, Any]]] = {}
            for c in clip_list:
                t_lbl = c["title"] if c.get("is_story", True) else "Non-Story Audio"
                groups.setdefault(t_lbl, []).append(c)
            for t_lbl, grp in groups.items():
                lines.extend(_build_reaper_track_block(t_lbl, grp, source_type, media_name_only, **track_extra_kwargs))
            return
        if norm_layout == "per_speaker" and precomputed_sentences:
            spk_groups: Dict[str, List[Dict[str, Any]]] = {}
            for c in clip_list:
                if not c.get("is_story", True):
                    spk_groups.setdefault("Non-Story Audio", []).append(c)
                    continue
                cs, ce = float(c["start"]), float(c["end"])
                in_rng = [s for s in precomputed_sentences if float(s.get("end_sec", 0.0)) > cs and float(s.get("start_sec", 0.0)) < ce]
                if not in_rng:
                    spk_groups.setdefault(default_track_label, []).append(c)
                    continue
                merged: List[Tuple[str, float, float]] = []
                for s in in_rng:
                    spk = str(s.get("speaker") or "Speaker").strip() or "Speaker"
                    st = max(cs, float(s.get("start_sec", cs)))
                    en = min(ce, float(s.get("end_sec", ce)))
                    if en <= st + 0.01:
                        continue
                    if merged and merged[-1][0] == spk and st <= merged[-1][2] + 0.75:
                        merged[-1] = (spk, merged[-1][1], max(merged[-1][2], en))
                    else:
                        merged.append((spk, st, en))
                if not merged:
                    spk_groups.setdefault(default_track_label, []).append(c)
                    continue
                for idx_m, (spk, st, en) in enumerate(merged):
                    sub = dict(c)
                    sub["start"], sub["end"], sub["duration"] = st, en, max(0.001, en - st)
                    sub["title"] = f"{spk} - {c['title']}" if c.get("title") else spk
                    base_cid = str(c.get("rtvs_clip_id") or f"story_{c.get('story_index', 1)}")
                    sub["rtvs_clip_id"] = base_cid if idx_m == 0 else f"{base_cid}_spk{idx_m + 1}"
                    spk_groups.setdefault(spk, []).append(sub)
            for spk_lbl, grp in spk_groups.items():
                lines.extend(_build_reaper_track_block(spk_lbl, grp, source_type, media_name_only, **track_extra_kwargs))
            return
        lines.extend(_build_reaper_track_block(default_track_label, clip_list, source_type, media_name_only, **track_extra_kwargs))

    if norm_scope == "full_and_all_stories":
        full_clips = build_timeline_clips(
            stories, total_duration, unselected_audio_mode, apply_fades, scope="full", all_stories=all_stories
        )
        _emit_tracks_for_clips("Full Episode (Splits)", full_clips)

        story_clips = build_timeline_clips(
            stories, total_duration, unselected_audio_mode="exclude", apply_fades=apply_fades, scope="all_stories", all_stories=all_stories
        )
        _emit_tracks_for_clips("Story Cuts", story_clips)

    elif norm_scope == "full":
        full_clips = build_timeline_clips(
            stories, total_duration, unselected_audio_mode, apply_fades, scope="full", all_stories=all_stories
        )
        _emit_tracks_for_clips("Full Episode (Splits)", full_clips)

    else:
        story_clips = build_timeline_clips(
            stories, total_duration, unselected_audio_mode, apply_fades, scope="all_stories", all_stories=all_stories
        )
        t_name = track_name or "Segmented Stories"
        _emit_tracks_for_clips(t_name, story_clips)

    # Generate paired color-coded REAPER Regions for each story across the timeline matching RTVS story selection colors
    if reaper_include_regions:
        stories_for_regions = all_stories if (norm_scope in ("full", "full_and_all_stories") and all_stories) else (stories or [])
        for i, s in enumerate(stories_for_regions, 1):
            s_start = _get_story_start(s)
            s_end = _get_story_end(s, s_start)
            s_title = str(getattr(s, "title", "") if not isinstance(s, dict) else s.get("title", "")).strip() or f"Story {i}"
            clean_s_title = _sanitize_line_token(s_title)
            c_hex = RTVS_STORY_PALETTE[(i - 1) % len(RTVS_STORY_PALETTE)]
            c_val = reaper_color_from_hex(c_hex) if reaper_apply_story_colors else 0
            region_guid = f"{{{str(uuid.uuid4()).upper()}}}"
            lines.append(f'  MARKER {i} {s_start:.6f} "{clean_s_title}" 1 {c_val} 1 B {region_guid} 0')
            lines.append(f'  MARKER {i} {s_end:.6f} "" 1')

    lines.append('>')  # Close REAPER_PROJECT
    return "\n".join(lines) + "\n"


def generate_samplitude_edl(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    sample_rate: int = 44100,
    apply_fades: bool = True,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate a standard Magix Samplitude EDL (v1.5) broadcast edit decision list."""
    clips = build_timeline_clips(stories, total_duration, unselected_audio_mode, apply_fades, scope=scope, all_stories=all_stories)
    clean_proj_title = _sanitize_line_token(project_title or "Segmented Project")
    media_name_only = _sanitize_path_token(Path(media_filename or "audio.wav").name)

    lines: List[str] = [
        '"Samplitude EDL File Version 1.5"',
        f'"Project: {clean_proj_title}"',
        f'"Sample Rate: {int(sample_rate)}"',
        '"Tracks: 1"',
        '',
        '// Track   Index   Source-In      Source-Out     Dest-In        Dest-Out       FadeIn FadeOut Name             File',
    ]

    dst_cursor = 0.0
    for i, clip in enumerate(clips, 1):
        start = clip["start"]
        end = clip["end"]
        dur = max(0.0, end - start)
        title = _sanitize_line_token(clip["title"])

        src_in_tc = format_edl_timestamp(start)
        src_out_tc = format_edl_timestamp(end)

        if unselected_audio_mode == "exclude":
            dst_in_tc = format_edl_timestamp(dst_cursor)
            dst_cursor += dur
            dst_out_tc = format_edl_timestamp(dst_cursor)
        else:
            dst_in_tc = src_in_tc
            dst_out_tc = src_out_tc

        f_in = clip.get("fade_in", 0.0)
        f_out = clip.get("fade_out", 0.0)

        lines.append(
            f'0001    {i:04d}    {src_in_tc}   {src_out_tc}   {dst_in_tc}   {dst_out_tc}   {f_in:06.3f} {f_out:06.3f}   "{title}"\t"{media_name_only}"'
        )

    return "\n".join(lines) + "\n"


def generate_fcp7_xml(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    sample_rate: int = 48000,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate Final Cut Pro 7 XML (xmeml v5) interchange format for Premiere Pro and Audition."""
    clean_title = _xml_escape(project_title or "Segmented Project")
    raw_track = track_name or "Segmented Stories"
    media_name = _xml_escape(Path(media_filename or "audio.wav").name)
    timebase = 30

    norm_scope = str(scope or "all_stories").lower().strip()
    if norm_scope == "full_and_all_stories":
        track_configs = [
            ("Full Episode (Splits)", build_timeline_clips(stories, total_duration, unselected_audio_mode, scope="full", all_stories=all_stories)),
            ("Story Cuts", build_timeline_clips(stories, total_duration, unselected_audio_mode="exclude", scope="all_stories", all_stories=all_stories)),
        ]
    elif norm_scope == "full":
        track_configs = [
            ("Full Episode (Splits)", build_timeline_clips(stories, total_duration, unselected_audio_mode, scope="full", all_stories=all_stories)),
        ]
    else:
        track_configs = [
            (raw_track, build_timeline_clips(stories, total_duration, unselected_audio_mode, scope="all_stories", all_stories=all_stories)),
        ]

    lines: List[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE xmeml>',
        '<xmeml version="5">',
        '  <sequence>',
        f'    <name>{clean_title}</name>',
        '    <rate>',
        f'      <timebase>{timebase}</timebase>',
        '      <ntsc>FALSE</ntsc>',
        '    </rate>',
        '    <media>',
        '      <audio>',
    ]

    clip_id_counter = 1
    for t_name, clips in track_configs:
        c_track_esc = _xml_escape(t_name)
        lines.append('        <track>')
        lines.append(f'          <name>{c_track_esc}</name>')

        for clip in clips:
            c_title = _xml_escape(clip["title"])
            start_frame = int(round(clip["start"] * timebase))
            end_frame = int(round(clip["end"] * timebase))
            mute_str = "TRUE" if clip.get("is_muted") else "FALSE"

            lines.extend([
                f'          <clipitem id="clip-{clip_id_counter}">',
                f'            <name>{c_title}</name>',
                f'            <start>{start_frame}</start>',
                f'            <end>{end_frame}</end>',
                f'            <in>{start_frame}</in>',
                f'            <out>{end_frame}</out>',
                f'            <mute>{mute_str}</mute>',
            ])
            if clip_id_counter == 1:
                lines.extend([
                    '            <file id="file-1">',
                    f'              <name>{media_name}</name>',
                    f'              <pathurl>{_xml_escape(_file_uri(media_filename))}</pathurl>',
                    '              <rate>',
                    f'                <timebase>{timebase}</timebase>',
                    '                <ntsc>FALSE</ntsc>',
                    '              </rate>',
                    '            </file>',
                ])
            else:
                lines.append('            <file id="file-1"/>')
            lines.append('          </clipitem>')
            clip_id_counter += 1

        lines.append('        </track>')

    lines.extend([
        '      </audio>',
        '    </media>',
        '  </sequence>',
        '</xmeml>',
    ])

    return "\n".join(lines) + "\n"


# Backward-compatible alias
generate_audition_xml = generate_fcp7_xml


def generate_fcpxml(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    sample_rate: int = 48000,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate Apple Final Cut Pro X XML (.fcpxml) format for FCPX, DaVinci Resolve, and Logic Pro."""
    clips = build_timeline_clips(stories, total_duration, unselected_audio_mode, scope=scope, all_stories=all_stories)
    clean_title = _xml_escape(project_title or "Segmented Project")
    media_name = _xml_escape(Path(media_filename or "audio.wav").name)
    eff_total = max(float(total_duration or 0.0), max((c["end"] for c in clips), default=0.0))
    total_ms = int(round(eff_total * 1000))

    lines: List[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE fcpxml>',
        '<fcpxml version="1.9">',
        '  <resources>',
        '    <format id="r1" name="FFVideoFormatRateUndefined" frameDuration="1/30s"/>',
        f'    <asset id="r2" name="{media_name}" src="{_xml_escape(_file_uri(media_filename))}" hasAudio="1" audioSources="1" audioChannels="2" audioRate="{int(sample_rate)}"/>',
        '  </resources>',
        '  <library>',
        f'    <event name="{clean_title}">',
        f'      <project name="{clean_title}">',
        f'        <sequence format="r1" duration="{total_ms}/1000s" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="{int(sample_rate)}">',
        '          <spine>',
    ]

    for clip in clips:
        c_title = _xml_escape(clip["title"])
        start_ms = int(round(clip["start"] * 1000))
        dur_ms = int(round(clip["duration"] * 1000))
        enabled_attr = ' enabled="0"' if clip.get("is_muted") else ''

        lines.append(
            f'            <asset-clip ref="r2" offset="{start_ms}/1000s" name="{c_title}" start="{start_ms}/1000s" duration="{dur_ms}/1000s" audioRole="dialogue"{enabled_attr}>'
        )
        lines.append(
            f'              <marker start="{start_ms}/1000s" duration="0s" value="{c_title}"/>'
        )
        lines.append('            </asset-clip>')

    lines.extend([
        '          </spine>',
        '        </sequence>',
        '      </project>',
        '    </event>',
        '  </library>',
        '</fcpxml>',
    ])

    return "\n".join(lines) + "\n"


def generate_aaf_interchange(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    sample_rate: int = 48000,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate Universal AAF XML Interchange format (.aaf) for Avid Media Composer and Pro Tools."""
    clips = build_timeline_clips(stories, total_duration, unselected_audio_mode, scope=scope, all_stories=all_stories)
    clean_title = _xml_escape(project_title or "Segmented Project")
    clean_track = _xml_escape(track_name or "Segmented Stories")
    media_name = _xml_escape(Path(media_filename or "audio.wav").name)

    comp_mob_id = f"urn:smpte:umid:060a2b34.01010105.01010f20.13000000.{uuid.uuid4().hex[:16]}"
    master_mob_id = f"urn:smpte:umid:060a2b34.01010105.01010f20.13000000.{uuid.uuid4().hex[:16]}"
    timebase = 30

    lines: List[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<AAF xmlns="http://www.amwa.tv/standards/rules/aaf" version="1.1">',
        '  <Header>',
        '    <Identification>',
        '      <ApplicationName>Radio &amp; TV Story Segmenter</ApplicationName>',
        '      <ApplicationVersion>3.8.9</ApplicationVersion>',
        '    </Identification>',
        '    <ContentStorage>',
        '      <Mob>',
        f'        <CompositionMob id="{comp_mob_id}">',
        f'          <Name>{clean_title}</Name>',
        '          <Slots>',
        f'            <TimelineMobSlot slotID="1" name="{clean_track}">',
        '              <Segment>',
        '                <Sequence>',
        '                  <Components>',
    ]

    for clip in clips:
        c_title = _xml_escape(clip["title"])
        start_frame = int(round(clip["start"] * timebase))
        dur_frame = max(1, int(round(clip["duration"] * timebase)))

        lines.extend([
            f'                    <SourceClip length="{dur_frame}">',
            f'                      <Name>{c_title}</Name>',
            f'                      <SourceID>{master_mob_id}</SourceID>',
            f'                      <StartTime>{start_frame}</StartTime>',
            '                    </SourceClip>',
        ])

    lines.extend([
        '                  </Components>',
        '                </Sequence>',
        '              </Segment>',
        '            </TimelineMobSlot>',
        '          </Slots>',
        '        </CompositionMob>',
        f'        <MasterMob id="{master_mob_id}">',
        f'          <Name>{media_name}</Name>',
        f'          <NetworkLocator url="{_xml_escape(_file_uri(media_filename))}"/>',
        '        </MasterMob>',
        '      </Mob>',
        '    </ContentStorage>',
        '  </Header>',
        '</AAF>',
    ])

    return "\n".join(lines) + "\n"


def generate_hindenburg_session(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    sample_rate: int = 44100,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    track_name: str = "Segmented Stories",
    apply_fades: bool = True,
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate a Hindenburg Broadcast Session (.nhx) for Hindenburg Journalist and Broadcaster."""
    clean_title = _xml_escape(project_title or "Segmented Project")
    raw_track = track_name or "Segmented Stories"
    media_name = _xml_escape(Path(media_filename or "audio.wav").name)

    norm_scope = str(scope or "all_stories").lower().strip()
    if norm_scope == "full_and_all_stories":
        track_configs = [
            ("Full Episode (Splits)", build_timeline_clips(stories, total_duration, unselected_audio_mode, apply_fades=apply_fades, scope="full", all_stories=all_stories)),
            ("Story Cuts", build_timeline_clips(stories, total_duration, unselected_audio_mode="exclude", apply_fades=apply_fades, scope="all_stories", all_stories=all_stories)),
        ]
    elif norm_scope == "full":
        track_configs = [
            ("Full Episode (Splits)", build_timeline_clips(stories, total_duration, unselected_audio_mode, apply_fades=apply_fades, scope="full", all_stories=all_stories)),
        ]
    else:
        track_configs = [
            (raw_track, build_timeline_clips(stories, total_duration, unselected_audio_mode, apply_fades=apply_fades, scope="all_stories", all_stories=all_stories)),
        ]

    lines: List[str] = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<Session version="1.0" sampleRate="{int(sample_rate)}" channels="2">',
        f'  <Project name="{clean_title}">',
        '    <Tracks>',
    ]

    for t_name, clips in track_configs:
        t_name_esc = _xml_escape(t_name)
        lines.append(f'      <Track name="{t_name_esc}" volume="1.0" pan="0.0" muted="0">')
        lines.append('        <Clips>')
        for clip in clips:
            c_title = _xml_escape(clip["title"])
            mute_val = 1 if clip.get("is_muted") else 0
            f_in = clip.get("fade_in", 0.0)
            f_out = clip.get("fade_out", 0.0)
            lines.append(
                f'          <Clip name="{c_title}" file="{media_name}" start="{clip["start"]:.6f}" length="{clip["duration"]:.6f}" offset="{clip["start"]:.6f}" fadeIn="{f_in:.6f}" fadeOut="{f_out:.6f}" mute="{mute_val}"/>'
            )
        lines.append('        </Clips>')
        lines.append('      </Track>')

    lines.extend([
        '    </Tracks>',
        '    <Markers>',
    ])

    # Markers for stories
    stories_for_markers = all_stories if (norm_scope in ("full", "full_and_all_stories") and all_stories) else (stories or [])
    for i, s in enumerate(stories_for_markers, 1):
        s_start = _get_story_start(s)
        s_end = _get_story_end(s, s_start)
        s_dur = max(0.0, s_end - s_start)
        s_title = str(getattr(s, "title", "") if not isinstance(s, dict) else s.get("title", "")).strip() or f"Story {i}"
        c_title = _xml_escape(s_title)
        lines.append(
            f'      <Marker name="{c_title}" time="{s_start:.6f}" duration="{s_dur:.6f}"/>'
        )

    lines.extend([
        '    </Markers>',
        '  </Project>',
        '</Session>',
    ])

    return "\n".join(lines) + "\n"


def generate_audacity_labels(
    stories: list,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate an Audacity Label Track (.txt) import file."""
    clips = build_timeline_clips(stories, total_duration, unselected_audio_mode, scope=scope, all_stories=all_stories)
    lines: List[str] = []
    for clip in clips:
        clean_lbl = " ".join(str(clip["title"]).split())
        lines.append(f"{clip['start']:.6f}\t{clip['end']:.6f}\t{clean_lbl}")
    return "\n".join(lines) + ("\n" if lines else "")


def generate_cue_sheet(
    stories: list,
    media_filename: str = "",
    project_title: str = "Segmented Project",
    total_duration: float = 0.0,
) -> str:
    """Generate a standard Red Book Audio CD CUE sheet (.cue)."""
    return generate_cue_content(
        stories,
        media_filename=media_filename or "audio.wav",
        project_title=project_title or "Segmented Project",
    )


def generate_daw_marker_csv(
    stories: list,
    total_duration: float = 0.0,
    unselected_audio_mode: str = "exclude",
    scope: str = "all_stories",
    all_stories: Optional[list] = None,
) -> str:
    """Generate a Universal DAW & NLE Marker List (.csv) format."""
    clips = build_timeline_clips(stories, total_duration, unselected_audio_mode, scope=scope, all_stories=all_stories)
    lines: List[str] = [
        '"Marker Name","Start Time (s)","End Time (s)","Duration (s)","Type","Status"',
    ]

    for clip in clips:
        t_type = "Unselected" if clip.get("is_unselected") else "Story"
        t_status = "Muted" if clip.get("is_muted") else "Active"
        dur = max(0.0, clip["end"] - clip["start"])
        name_clean = clip["title"].replace('"', '""')
        lines.append(
            f'"{name_clean}","{clip["start"]:.3f}","{clip["end"]:.3f}","{dur:.3f}","{t_type}","{t_status}"'
        )

    return "\n".join(lines) + "\n"
