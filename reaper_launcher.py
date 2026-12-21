"""Radio & TV Story Segmenter — One-Click "Open in REAPER" Export & Launch.

Pure headless module (zero PySide6/Qt imports) providing:
- Cross-platform REAPER executable auto-detection (Windows, macOS, Linux) with
  optional user-configured executable path override.
- Platform-correct launch command construction (macOS ``open -a`` bundle routing
  and Windows/Linux direct CLI invocation so REAPER opens the project cleanly in
  a new tab when already running).
- Companion ``.rpp`` project generation for both Story Builder and Standard View
  with embedded ``rtvs_clip_id`` item tags and absolute media paths.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from core_utils import safe_filename, safe_replace

RTVS_CLIP_ID_PREFIX = "RTVS_CLIP_ID:"
_RTVS_CLIP_ID_RE = re.compile(r"\[RTVS_CLIP_ID:([^\]]+)\]")


def format_rtvs_clip_id_tag(clip_id: str) -> str:
    """Format a stable RTVS clip identifier tag for REAPER item notes."""
    clean = str(clip_id or "").replace("\r", " ").replace("\n", " ").replace("]", "").strip()
    if not clean:
        return ""
    return f"[{RTVS_CLIP_ID_PREFIX}{clean}]"


def extract_rtvs_clip_id_from_notes(notes_text: str) -> str:
    """Extract the embedded RTVS clip ID from a REAPER item notes string, if present."""
    if not notes_text:
        return ""
    match = _RTVS_CLIP_ID_RE.search(str(notes_text))
    return match.group(1).strip() if match else ""


def _normalize_platform(platform_name: Optional[str] = None) -> str:
    raw = str(platform_name or sys.platform or "").strip().lower()
    if raw.startswith("win"):
        return "windows"
    if raw in ("darwin", "macos", "osx", "mac"):
        return "macos"
    return "linux"


def _clean_user_path(raw_path: Any) -> Optional[Path]:
    text = str(raw_path or "").strip()
    if not text:
        return None
    if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
        text = text[1:-1].strip()
    if not text:
        return None
    try:
        return Path(text).expanduser()
    except Exception:
        return None


def is_valid_reaper_executable(path: Any, platform_name: Optional[str] = None) -> bool:
    """Return True if ``path`` points to an existing REAPER executable or macOS .app bundle."""
    p = _clean_user_path(path)
    if p is None:
        return False
    plat = _normalize_platform(platform_name)
    if plat == "macos":
        if p.name.lower().endswith(".app"):
            return p.is_dir()
        return p.is_file()
    return p.is_file()


def get_default_reaper_candidate_paths(
    platform_name: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    home_dir: Optional[Path] = None,
) -> List[Path]:
    """Return ordered default OS installation paths for Cockos REAPER."""
    plat = _normalize_platform(platform_name)
    environ = env if env is not None else os.environ
    home = Path(home_dir) if home_dir is not None else Path.home()

    candidates: List[Path] = []
    if plat == "windows":
        pf = environ.get("ProgramFiles") or environ.get("PROGRAMFILES") or r"C:\Program Files"
        pf86 = environ.get("ProgramFiles(x86)") or environ.get("PROGRAMFILES(X86)") or r"C:\Program Files (x86)"
        local_app = environ.get("LOCALAPPDATA") or ""
        candidates.extend([
            Path(pf) / "REAPER (x64)" / "reaper.exe",
            Path(pf) / "REAPER" / "reaper.exe",
            Path(pf86) / "REAPER" / "reaper.exe",
        ])
        if local_app:
            candidates.extend([
                Path(local_app) / "Programs" / "REAPER (x64)" / "reaper.exe",
                Path(local_app) / "Programs" / "REAPER" / "reaper.exe",
            ])
    elif plat == "macos":
        candidates.extend([
            Path("/Applications/REAPER.app"),
            Path("/Applications/REAPER64.app"),
            home / "Applications" / "REAPER.app",
            home / "Applications" / "REAPER64.app",
        ])
    else:
        candidates.extend([
            Path("/usr/local/bin/reaper"),
            Path("/usr/bin/reaper"),
            Path("/opt/REAPER/reaper"),
            home / "opt" / "REAPER" / "reaper",
            home / ".local" / "bin" / "reaper",
            home / "REAPER" / "reaper",
        ])

    deduped: List[Path] = []
    seen = set()
    for c in candidates:
        key = str(c).lower() if plat == "windows" else str(c)
        if key not in seen:
            seen.add(key)
            deduped.append(c)
    return deduped


def detect_reaper_executable(
    custom_path: Any = "",
    platform_name: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
    home_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Locate the Cockos REAPER executable or macOS .app bundle.

    Priority:
    1. Valid user-specified ``custom_path`` override (if provided).
    2. On Windows/Linux: ``PATH`` lookup via ``shutil.which``.
    3. Standard OS installation paths (Windows Program Files, macOS /Applications,
       Linux /opt & /usr/local/bin).
    4. On macOS: ``PATH`` lookup fallback after ``.app`` bundle checks.
    """
    plat = _normalize_platform(platform_name)
    resolver = which_fn if which_fn is not None else shutil.which

    # 1. Explicit user override
    cleaned_custom = _clean_user_path(custom_path)
    if cleaned_custom is not None and is_valid_reaper_executable(cleaned_custom, platform_name=plat):
        return cleaned_custom

    # 2. PATH lookup first on Windows/Linux
    if plat != "macos":
        for bin_name in (("reaper.exe", "reaper") if plat == "windows" else ("reaper",)):
            found = resolver(bin_name)
            if found and is_valid_reaper_executable(found, platform_name=plat):
                return Path(found)

    # 3. Standard OS install locations
    for candidate in get_default_reaper_candidate_paths(platform_name=plat, env=env, home_dir=home_dir):
        if is_valid_reaper_executable(candidate, platform_name=plat):
            return candidate

    # 4. macOS PATH fallback
    if plat == "macos":
        found = resolver("reaper")
        if found and is_valid_reaper_executable(found, platform_name=plat):
            return Path(found)

    return None


def _extract_macos_app_bundle(path: Path) -> Optional[Path]:
    """If ``path`` is a macOS ``.app`` bundle or points inside one, return the ``.app`` Path."""
    parts = path.parts
    for idx, part in enumerate(parts):
        if part.lower().endswith(".app"):
            return Path(*parts[: idx + 1])
    return None


def build_reaper_launch_command(
    reaper_path: Any,
    rpp_path: Any,
    platform_name: Optional[str] = None,
) -> List[str]:
    """Build the subprocess argv vector to open ``rpp_path`` in REAPER.

    On macOS, routes ``.app`` bundles through ``open -a <REAPER.app> <project.rpp>``
    so LaunchServices opens the project cleanly in a new project tab when REAPER
    is already running instead of spawning a duplicate instance.
    On Windows and Linux, invokes ``[reaper_exe, rpp_path]`` directly, which
    REAPER natively routes into a new project tab in the running instance.
    """
    plat = _normalize_platform(platform_name)
    reaper_p = _clean_user_path(reaper_path) or Path(str(reaper_path))
    rpp_p = Path(str(rpp_path))

    if plat == "macos":
        app_bundle = _extract_macos_app_bundle(reaper_p)
        if app_bundle is not None:
            return ["open", "-a", str(app_bundle), str(rpp_p)]
    return [str(reaper_p), str(rpp_p)]


def infer_assembly_fallback_dir(
    project: Any,
    base_dir: Optional[Any] = None,
) -> Optional[Path]:
    """Infer a sensible local folder for an unsaved Story Builder project.

    Prefers an existing ``base_dir``, then the parent folder of the first clip's
    source ``.rtvs`` project, then the parent folder of the first clip's source
    audio file. Returns ``None`` only when no valid local directory exists.
    """
    base_p = _clean_user_path(base_dir)
    if base_p is not None:
        try:
            if base_p.is_dir():
                return base_p
        except OSError:
            pass

    clips = list(getattr(project, "clips", None) or []) if project is not None else []
    if not clips:
        return None

    # Prefer active (non-soft-cut) audio clips first, then any remaining clips.
    ordered_clips = sorted(
        clips,
        key=lambda c: (
            0 if getattr(c, "clip_type", "") == "audio" else 1,
            1 if getattr(c, "is_soft_cut", False) else 0,
        ),
    )

    def _existing_parent(raw_val: Any) -> Optional[Path]:
        cand = _clean_user_path(raw_val)
        if cand is None:
            return None
        try:
            if not cand.is_absolute() and base_p is not None:
                cand = (base_p / cand).resolve()
            parent = cand.parent
            if parent and str(parent).strip() and parent.is_dir():
                return parent
        except OSError:
            return None
        return None

    # 1. Source .rtvs project directory (keeps REAPER files alongside the source project)
    for clip in ordered_clips:
        for attr in ("source_project_abs", "source_project"):
            parent = _existing_parent(getattr(clip, attr, ""))
            if parent is not None:
                return parent

    # 2. Source audio/video media directory
    for clip in ordered_clips:
        for attr in ("source_audio_abs", "source_audio"):
            parent = _existing_parent(getattr(clip, attr, ""))
            if parent is not None:
                return parent

    return None


def resolve_companion_rpp_path(
    project_file: Any = None,
    media_file: Any = None,
    project_title: str = "",
    fallback_dir: Optional[Path] = None,
    location_mode: str = "project_dir",
    custom_dir: Optional[Any] = None,
) -> Path:
    """Resolve the companion ``.rpp`` destination path respecting user save-location preferences."""
    mode = str(location_mode or "project_dir").strip().lower()
    if mode not in ("project_dir", "reaper_subfolder", "custom_dir"):
        mode = "project_dir"

    proj_p = _clean_user_path(project_file)
    media_p = _clean_user_path(media_file)

    if proj_p is not None and str(proj_p).strip():
        stem = safe_filename(proj_p.stem) or "project"
        base_dir = proj_p.parent
    elif media_p is not None and str(media_p).strip() and media_p.parent.exists():
        stem = safe_filename(media_p.stem) or "episode"
        base_dir = media_p.parent
    else:
        base_dir = Path(fallback_dir) if fallback_dir is not None else (Path(tempfile.gettempdir()) / "RTVS3_REAPER")
        stem = safe_filename(project_title or "story_project") or "story_project"

    if mode == "custom_dir":
        c_dir = _clean_user_path(custom_dir)
        if c_dir is not None and str(c_dir).strip():
            return c_dir / f"{stem}_reaper.rpp"
    elif mode == "reaper_subfolder":
        return base_dir / "REAPER" / f"{stem}_reaper.rpp"

    if proj_p is None and (media_p is None or not media_p.parent.exists()):
        base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / f"{stem}_reaper.rpp"


def build_versioned_rpp_path(rpp_path: Path, modifier: str = "") -> Path:
    """Return a non-colliding `.rpp` path with a suffix modifier (e.g. `_v2` or `_per_speaker`)."""
    base = Path(rpp_path)
    parent = base.parent
    stem = base.stem
    suffix = base.suffix or ".rpp"

    raw_mod = str(modifier or "").strip()
    clean_mod = safe_filename(raw_mod).strip(" _-") if raw_mod else ""
    if clean_mod:
        ver_match = re.fullmatch(r"v(\d+)", clean_mod, flags=re.IGNORECASE)
        if ver_match:
            idx = max(2, int(ver_match.group(1)))
            while True:
                cand = parent / f"{stem}_v{idx}{suffix}"
                if not cand.exists():
                    return cand
                idx += 1
        cand = parent / f"{stem}_{clean_mod}{suffix}"
        if not cand.exists():
            return cand
        idx = 2
        while True:
            cand_n = parent / f"{stem}_{clean_mod}_{idx}{suffix}"
            if not cand_n.exists():
                return cand_n
            idx += 1

    idx = 2
    while True:
        cand = parent / f"{stem}_v{idx}{suffix}"
        if not cand.exists():
            return cand
        idx += 1


def launch_reaper_with_project(
    rpp_path: Any,
    custom_path: Any = "",
    popen_fn: Optional[Callable[..., Any]] = None,
    platform_name: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
    home_dir: Optional[Path] = None,
) -> Tuple[bool, str, Optional[Path]]:
    """Launch REAPER with ``rpp_path`` using auto-detection or custom executable override."""
    rpp_p = Path(str(rpp_path))
    if not rpp_p.is_file():
        return False, f"REAPER project file not found: {rpp_p}", None

    plat = _normalize_platform(platform_name)
    reaper_exe = detect_reaper_executable(
        custom_path=custom_path,
        platform_name=plat,
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
    )
    if reaper_exe is None:
        return False, "reaper_not_found", None

    cmd = build_reaper_launch_command(reaper_exe, rpp_p, platform_name=plat)
    launcher = popen_fn if popen_fn is not None else subprocess.Popen
    try:
        kwargs: Dict[str, Any] = {"shell": False, "close_fds": True}
        if plat != "windows" and popen_fn is None:
            kwargs["start_new_session"] = True
        launcher(cmd, **kwargs)
        return True, f"Opened {rpp_p.name} in REAPER.", reaper_exe
    except Exception as exc:
        logging.error("Failed to launch REAPER (%s): %s", cmd, exc)
        return False, f"Could not launch REAPER: {exc}", reaper_exe


def _read_reaper_export_prefs(main_win: Any) -> Dict[str, Any]:
    """Read REAPER preferences safely from ``main_win.settings_store``."""
    prefs = {
        "include_notes": True,
        "color_items": True,
        "marker_style": "speakers",
        "custom_reaper_path": "",
        "prompt_before_send": True,
        "scope": "full",
        "unselected_audio_mode": "split",
        "track_layout": "single",
        "rpp_location_mode": "project_dir",
        "rpp_custom_dir": "",
        "include_regions": True,
        "apply_story_colors": True,
    }
    settings = getattr(main_win, "settings_store", None)
    if settings is None or not hasattr(settings, "value"):
        return prefs

    try:
        prefs["include_notes"] = str(settings.value("reaper_include_notes", "true")).strip().lower() == "true"
        prefs["color_items"] = str(settings.value("reaper_color_items", "true")).strip().lower() == "true"
        raw_style = str(settings.value("reaper_marker_style", "speakers") or "speakers").strip().lower()
        prefs["marker_style"] = raw_style if raw_style in ("speakers", "sentences", "none") else "speakers"
        prefs["custom_reaper_path"] = str(settings.value("reaper_executable_path", "") or "").strip()
        prefs["prompt_before_send"] = str(settings.value("reaper_prompt_before_send", "true")).strip().lower() == "true"
        raw_scope = str(settings.value("reaper_default_scope", "full") or "full").strip().lower()
        prefs["scope"] = raw_scope if raw_scope in ("full", "all_stories", "selected_stories") else "full"
        raw_unselected = str(settings.value("reaper_unselected_audio_mode", "split") or "split").strip().lower()
        prefs["unselected_audio_mode"] = raw_unselected if raw_unselected in ("split", "muted") else "split"
        raw_layout = str(settings.value("reaper_track_layout", "single") or "single").strip().lower()
        prefs["track_layout"] = raw_layout if raw_layout in ("single", "per_story", "per_speaker") else "single"
        raw_loc_mode = str(settings.value("reaper_rpp_location_mode", "project_dir") or "project_dir").strip().lower()
        prefs["rpp_location_mode"] = raw_loc_mode if raw_loc_mode in ("project_dir", "reaper_subfolder", "custom_dir") else "project_dir"
        prefs["rpp_custom_dir"] = str(settings.value("reaper_rpp_custom_dir", "") or "").strip()
        prefs["include_regions"] = str(settings.value("reaper_include_regions", "true")).strip().lower() == "true"
        prefs["apply_story_colors"] = str(settings.value("reaper_apply_story_colors", "true")).strip().lower() == "true"
        raw_rfmt = str(settings.value("reaper_render_format", "wav24") or "wav24").strip().lower()
        prefs["render_format"] = raw_rfmt if raw_rfmt in ("wav24", "flac", "mp3") else "wav24"
    except Exception:
        pass
    return prefs


def export_companion_rpp_for_window(
    main_win: Any,
    output_path: Optional[Path] = None,
    export_options: Optional[Mapping[str, Any]] = None,
) -> Tuple[bool, str, Optional[Path]]:
    """Write a companion ``.rpp`` project for the active Standard View or Story Builder session.

    Every audio item embeds its ``rtvs_clip_id`` tag in ``<NOTES`` and references
    an absolute media path so REAPER can open the project cleanly from any folder.
    """
    prefs = _read_reaper_export_prefs(main_win)
    if isinstance(export_options, Mapping):
        for key in (
            "include_notes",
            "color_items",
            "marker_style",
            "scope",
            "unselected_audio_mode",
            "track_layout",
            "include_regions",
            "apply_story_colors",
        ):
            if key in export_options and export_options[key] is not None:
                prefs[key] = export_options[key]
    project_type = str(getattr(main_win, "project_type", "standard") or "standard").strip().lower()

    if project_type == "assembly":
        ws = getattr(main_win, "story_builder_workspace", None)
        project = getattr(ws, "project", None) or getattr(ws, "_project", None)
        if project is None:
            return False, "no_audio_clips", None
        audio_clips = [c for c in (getattr(project, "clips", None) or []) if getattr(c, "clip_type", "") == "audio"]
        if not audio_clips:
            return False, "no_audio_clips", None

        sb_fallback_dir = infer_assembly_fallback_dir(
            project,
            base_dir=getattr(ws, "_project_base_dir", None),
        )
        rpp_path = Path(output_path) if output_path is not None else resolve_companion_rpp_path(
            project_file=getattr(main_win, "project_file", None),
            project_title=getattr(project, "title", "") or "Story_Builder",
            fallback_dir=sb_fallback_dir,
            location_mode=str(prefs.get("rpp_location_mode", "project_dir")),
            custom_dir=prefs.get("rpp_custom_dir", ""),
        )
        try:
            rpp_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return False, f"Failed to prepare REAPER export folder ({rpp_path.parent}): {exc}", None
        from assembly.exporter import export_assembly_reaper_rpp

        try:
            marker_style_sb = str(prefs.get("marker_style", "speakers") or "speakers").strip().lower()
            raw_sb_layout = str(prefs.get("track_layout", "per_speaker") or "per_speaker").strip().lower()
            sb_layout = "single" if raw_sb_layout == "single" else "per_speaker"
            written_path = export_assembly_reaper_rpp(
                project,
                rpp_path,
                base_dir=getattr(ws, "_project_base_dir", None),
                embed_clip_ids=True,
                include_notes=bool(prefs["include_notes"]),
                color_items=bool(prefs.get("color_items", True)),
                include_markers=(marker_style_sb != "none"),
                marker_style=marker_style_sb,
                track_layout=sb_layout,
                story_project_path=getattr(main_win, "project_file", None),
            )
        except Exception as exc:
            return False, f"Failed to generate REAPER project: {exc}", None
        # Best-effort transcript index sync so the REAPER Transcript Dock populates immediately
        try:
            from reaper_bridge import write_reaper_transcript_index_for_assembly

            write_reaper_transcript_index_for_assembly(
                project,
                project_file=getattr(main_win, "project_file", None),
                include_notes=bool(prefs["include_notes"]),
            )
        except Exception:
            pass
        return True, f"Exported REAPER companion project: {written_path.name}", written_path

    # Standard View
    audio_file = getattr(main_win, "audio_file", None)
    if not audio_file or not str(audio_file).strip():
        return False, "no_media", None

    from export.timeline import generate_reaper_project

    stories = list(getattr(main_win, "stories", None) or [])
    total_dur = float(
        getattr(main_win, "duration", 0.0)
        or getattr(main_win, "audio_duration", 0.0)
        or 0.0
    )
    if total_dur <= 0.0 and stories:
        total_dur = max(float(getattr(s, "end", 0.0) or 0.0) for s in stories)
    if total_dur <= 0.0:
        tr = getattr(main_win, "transcript", None)
        if isinstance(tr, dict):
            segs = tr.get("segments") or []
            if segs:
                total_dur = max(float(seg.get("end", 0.0) or 0.0) for seg in segs if isinstance(seg, dict))
    total_dur = max(0.001, total_dur)

    media_stem = Path(str(audio_file)).stem or "Episode"
    req_scope = str(prefs.get("scope", "full") or "full").strip().lower()
    unselected_mode = str(prefs.get("unselected_audio_mode", "split") or "split").strip().lower()
    if unselected_mode not in ("split", "muted"):
        unselected_mode = "split"

    if stories:
        if req_scope == "selected_stories":
            sel_indices = [
                int(i)
                for i in (getattr(main_win, "current_selected_story_indices", None) or [])
                if isinstance(i, int) and 0 <= i < len(stories)
            ]
            rpp_stories = [stories[i] for i in sel_indices] if sel_indices else stories
            rpp_scope = "selected_stories"
            eff_unselected = "exclude"
        elif req_scope == "all_stories":
            rpp_stories = stories
            rpp_scope = "all_stories"
            eff_unselected = "exclude"
        else:
            rpp_stories = stories
            rpp_scope = "full"
            eff_unselected = unselected_mode
    else:
        rpp_stories = [{
            "start": 0.0,
            "end": total_dur,
            "title": media_stem,
            "fade_in": 0.0,
            "fade_out": 0.0,
            "fade_curve": "linear",
            "rtvs_clip_id": "full_episode_1",
        }]
        rpp_scope = "all_stories"
        eff_unselected = "exclude"

    from export.rpp_writer import resolve_reaper_render_target
    render_dir, render_pattern = resolve_reaper_render_target(
        getattr(main_win, "project_file", None),
        audio_file,
    )
    try:
        render_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

    marker_style = prefs["marker_style"]
    rpp_content = generate_reaper_project(
        stories=rpp_stories,
        media_filename=str(audio_file),
        project_title=media_stem,
        total_duration=total_dur,
        unselected_audio_mode=eff_unselected,
        track_name=media_stem,
        scope=rpp_scope,
        all_stories=stories if stories else rpp_stories,
        main_win=main_win,
        reaper_include_notes=bool(prefs["include_notes"]),
        reaper_include_markers=(marker_style != "none"),
        reaper_marker_style=marker_style,
        reaper_speaker_colors=bool(prefs["color_items"]),
        use_absolute_media_path=True,
        embed_clip_ids=True,
        reaper_track_layout=str(prefs.get("track_layout", "single") or "single"),
        reaper_include_regions=bool(prefs.get("include_regions", True)),
        reaper_apply_story_colors=bool(prefs.get("apply_story_colors", True)),
        render_target_dir=str(render_dir),
        render_pattern=render_pattern,
        render_format=str(prefs.get("render_format", "wav24") or "wav24"),
    )

    rpp_path = Path(output_path) if output_path is not None else resolve_companion_rpp_path(
        project_file=getattr(main_win, "project_file", None),
        media_file=audio_file,
        project_title=Path(str(audio_file)).stem,
        location_mode=str(prefs.get("rpp_location_mode", "project_dir")),
        custom_dir=prefs.get("rpp_custom_dir", ""),
    )
    tmp_path = rpp_path.with_suffix(".rpp.tmp")
    try:
        rpp_path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(rpp_content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except Exception:
                pass
        safe_replace(str(tmp_path), str(rpp_path))
    except OSError as exc:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        return False, f"Failed to write REAPER project ({rpp_path.name}): {exc}", None

    # Best-effort transcript index sync so REAPER companion Lua scripts stay in sync
    try:
        from reaper_bridge import write_reaper_transcript_index
        write_reaper_transcript_index(main_win, include_notes=bool(prefs["include_notes"]))
    except Exception:
        pass

    return True, f"Exported REAPER companion project: {rpp_path.name}", rpp_path


def export_and_launch_in_reaper(
    main_win: Any,
    custom_reaper_path: str = "",
    output_path: Optional[Path] = None,
    launch: bool = True,
    popen_fn: Optional[Callable[..., Any]] = None,
    platform_name: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    which_fn: Optional[Callable[[str], Optional[str]]] = None,
    home_dir: Optional[Path] = None,
    export_options: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate the companion ``.rpp`` project and open it directly in REAPER."""
    ok, msg, rpp_path = export_companion_rpp_for_window(
        main_win,
        output_path=output_path,
        export_options=export_options,
    )
    if not ok or rpp_path is None:
        return {
            "ok": False,
            "error": msg if msg in ("no_media", "no_audio_clips") else "export_failed",
            "message": msg,
            "rpp_path": None,
            "reaper_path": None,
        }

    if not launch:
        return {
            "ok": True,
            "error": "",
            "message": msg,
            "rpp_path": rpp_path,
            "reaper_path": None,
        }

    prefs = _read_reaper_export_prefs(main_win)
    eff_custom = str(custom_reaper_path or prefs.get("custom_reaper_path") or "").strip()
    launched, launch_msg, reaper_exe = launch_reaper_with_project(
        rpp_path,
        custom_path=eff_custom,
        popen_fn=popen_fn,
        platform_name=platform_name,
        env=env,
        which_fn=which_fn,
        home_dir=home_dir,
    )
    if not launched:
        return {
            "ok": False,
            "error": "reaper_not_found" if launch_msg == "reaper_not_found" else "launch_failed",
            "message": launch_msg,
            "rpp_path": rpp_path,
            "reaper_path": reaper_exe,
        }

    return {
        "ok": True,
        "error": "",
        "message": launch_msg,
        "rpp_path": rpp_path,
        "reaper_path": reaper_exe,
    }
