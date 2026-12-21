"""reaper_bundle_paths.py — Single-Folder REAPER Round-Trip Bundle Path Resolver.

100% headless module (zero PySide6/Qt imports) providing deterministic,
zero-prompt single-folder path conventions for the Story Builder <-> REAPER <->
Standard View workflow (Milestone 3.2):

    <project_bundle_dir>/
        <Project>.rtvs-story                  (Story Builder sequence)
        REAPER/<Project>.rpp                  (Companion REAPER session)
        Media/<Project>_reaper_processed.wav  (Processed REAPER master render)
        <Project>_Final.rtvs                  (Flattened Standard View master)
"""

from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from core_utils import safe_filename

_SUFFIX_CLEAN_RE = re.compile(
    r"(?:_reaper_processed|_reaper|_final|_edit(?:_\d+)?)+$",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class ReaperProjectBundle:
    """Canonical single-folder layout for a Story Builder / REAPER / Standard View round-trip."""

    bundle_dir: Path
    project_stem: str
    story_file: Path
    reaper_dir: Path
    rpp_file: Path
    media_dir: Path
    render_pattern: str
    final_rtvs_file: Path


def normalize_bundle_stem(raw_stem: str, fallback: str = "story_project") -> str:
    """Strip repeated round-trip suffixes (`_reaper`, `_reaper_processed`, `_Final`) safely."""
    cleaned = safe_filename(str(raw_stem or "").strip())
    if cleaned:
        stripped = _SUFFIX_CLEAN_RE.sub("", cleaned).strip(" _-")
        if stripped:
            return stripped
        return cleaned
    return fallback


def resolve_bundle_render_dir(rpp_path: str | Path) -> Path:
    """Return `<bundle_dir>/Media` for a companion `.rpp` file.

    If `rpp_path` lives inside a `REAPER/` subfolder (`<bundle_dir>/REAPER/<name>.rpp`),
    the render directory resolves cleanly to the sibling `<bundle_dir>/Media` folder
    rather than nesting `<bundle_dir>/REAPER/Media`.
    """
    rpp_p = Path(str(rpp_path)).expanduser().resolve()
    parent = rpp_p.parent
    if parent.name.lower() == "reaper" and parent.parent != parent:
        return (parent.parent / "Media").resolve()
    return (parent / "Media").resolve()


def resolve_final_standard_rtvs_path(
    *,
    rendered_audio: str | Path,
    story_project_path: Optional[str | Path] = None,
    project_title: str = "",
) -> Path:
    """Resolve `<bundle_dir>/<Project>_Final.rtvs` for a flattened REAPER master render.

    Places the Standard View master inside the project bundle root (next to the
    `.rtvs-story` file, or the parent of `Media/` / `REAPER/` when rendering from
    an unsaved project) without doubling `_reaper_processed` or `_Final` suffixes.
    """
    rend_p = Path(str(rendered_audio)).expanduser().resolve()
    if story_project_path:
        sp = Path(str(story_project_path)).expanduser().resolve()
        bundle_dir = sp.parent
        stem = normalize_bundle_stem(sp.stem, fallback=normalize_bundle_stem(rend_p.stem))
    else:
        parent = rend_p.parent
        if parent.name.lower() in ("media", "reaper", "exports") and parent.parent != parent:
            bundle_dir = parent.parent
        else:
            bundle_dir = parent
        stem = normalize_bundle_stem(project_title or rend_p.stem)
    return (bundle_dir / f"{stem}_Final.rtvs").resolve()


def resolve_story_builder_reaper_bundle(
    *,
    project_file: Any = None,
    project_title: str = "",
    fallback_dir: Optional[Path] = None,
    location_mode: str = "reaper_subfolder",
    custom_dir: Optional[Any] = None,
) -> ReaperProjectBundle:
    """Compute the complete single-folder bundle paths for Story Builder -> REAPER handoff."""
    proj_p: Optional[Path] = None
    if project_file and str(project_file).strip():
        try:
            proj_p = Path(str(project_file)).expanduser().resolve()
        except OSError:
            proj_p = None

    if proj_p is not None:
        bundle_dir = proj_p.parent
        stem = normalize_bundle_stem(proj_p.stem, fallback=normalize_bundle_stem(project_title))
        story_file = proj_p if proj_p.suffix.lower() == ".rtvs-story" else (bundle_dir / f"{stem}.rtvs-story")
    else:
        if fallback_dir is not None:
            bundle_dir = Path(fallback_dir).expanduser().resolve()
        else:
            bundle_dir = (Path(tempfile.gettempdir()) / "RTVS3_Projects").resolve()
        stem = normalize_bundle_stem(project_title, fallback="story")
        story_file = bundle_dir / f"{stem}.rtvs-story"

    mode = str(location_mode or "reaper_subfolder").strip().lower()
    if mode not in ("reaper_subfolder", "project_dir", "custom_dir"):
        mode = "reaper_subfolder"

    if mode == "custom_dir" and custom_dir and str(custom_dir).strip():
        reaper_dir = Path(str(custom_dir)).expanduser().resolve()
        rpp_file = reaper_dir / f"{stem}.rpp"
    elif mode == "project_dir":
        reaper_dir = bundle_dir
        rpp_file = bundle_dir / f"{stem}_reaper.rpp"
    else:
        reaper_dir = bundle_dir / "REAPER"
        rpp_file = reaper_dir / f"{stem}.rpp"

    media_dir = bundle_dir / "Media"
    render_pattern = f"{stem}_reaper_processed"
    final_rtvs_file = bundle_dir / f"{stem}_Final.rtvs"

    return ReaperProjectBundle(
        bundle_dir=bundle_dir,
        project_stem=stem,
        story_file=story_file,
        reaper_dir=reaper_dir,
        rpp_file=rpp_file,
        media_dir=media_dir,
        render_pattern=render_pattern,
        final_rtvs_file=final_rtvs_file,
    )


__all__ = [
    "ReaperProjectBundle",
    "normalize_bundle_stem",
    "resolve_bundle_render_dir",
    "resolve_final_standard_rtvs_path",
    "resolve_story_builder_reaper_bundle",
]
