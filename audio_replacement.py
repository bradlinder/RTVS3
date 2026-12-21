"""Headless audio replacement validation, video-stream remuxing, and REAPER render detection.

100% pure-Python (zero PySide6/Qt GUI dependencies):
- Probes candidate replacement audio files via FFprobe for readability, audio streams,
  and duration alignment against the active project's original media.
- Classifies duration deltas into seamless (<= 0.15s), tail warning (0.15s-2.0s),
  and drift block (> 2.0s).
- Preserves video streams when replacing audio on video projects (.mp4/.mov/.mkv/etc.)
  by remuxing with FFmpeg `-c:v copy` into a non-destructive sibling video file so
  thumbnails, video preview, frame grabs, and YouTube/WordPress exports continue
  working through a single `audio_file`.
- Detects processed REAPER audio renders via IPC handoff (`reaper_processed_audio.json`)
  and project `Media/<stem>_reaper_processed.*` scans with strict identity matching.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from core_utils import ffmpeg_path, ffprobe_path, safe_replace

SEAMLESS_TOLERANCE_SEC = 0.15
TAIL_WARNING_TOLERANCE_SEC = 2.0

VIDEO_SOURCE_EXTENSIONS = frozenset({
    ".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".ts", ".mts", ".m2ts", ".mpg", ".mpeg",
})

AUDIO_REPLACEMENT_EXTENSIONS = frozenset({
    ".wav", ".flac", ".mp3", ".m4a", ".aiff", ".aif", ".ogg", ".opus", ".aac", ".wma",
})

REAPER_PROCESSED_SUFFIX = "_reaper_processed"
REAPER_PROCESSED_SCAN_EXTS = (".wav", ".flac", ".mp3", ".m4a", ".aiff", ".aif", ".ogg", ".opus")


@dataclass
class AudioReplacementValidation:
    """Result of probing and validating a candidate replacement audio file."""

    ok: bool
    status: str  # "ok" | "warn_tail" | "drift_block" | "error"
    candidate_path: Path
    candidate_duration: float
    original_duration: float
    delta_sec: float
    has_audio_stream: bool
    has_video_stream: bool
    message: str


def is_video_source_file(path: str | Path | None) -> bool:
    """Return True if `path` has a video container extension."""
    if not path:
        return False
    return Path(path).suffix.lower() in VIDEO_SOURCE_EXTENSIONS


def probe_media_streams_and_duration(
    media_path: str | Path,
    *,
    ffprobe_bin: Optional[str] = None,
    timeout: int = 12,
) -> tuple[Optional[float], bool, bool, str]:
    """Return `(duration_sec, has_audio, has_video, error_msg)` via FFprobe."""
    p = Path(media_path).expanduser()
    if not p.is_file():
        return None, False, False, f"File does not exist: {p}"
    try:
        if p.stat().st_size <= 0:
            return None, False, False, f"File is empty (0 bytes): {p.name}"
    except OSError as exc:
        return None, False, False, f"Could not access file: {exc}"

    probe_exe = ffprobe_bin or ffprobe_path() or "ffprobe"
    cmd = [
        probe_exe,
        "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,duration",
        "-of", "json",
        str(p),
    ]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=flags,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return None, False, False, f"Timed out probing {p.name} with FFprobe."
    except OSError as exc:
        return None, False, False, f"Failed to run FFprobe: {exc}"

    if res.returncode != 0:
        err = (res.stderr or "").strip() or f"FFprobe exited with code {res.returncode}"
        return None, False, False, f"Unreadable media file ({p.name}): {err}"

    try:
        info = json.loads(res.stdout or "{}")
    except json.JSONDecodeError as exc:
        return None, False, False, f"Invalid FFprobe output for {p.name}: {exc}"

    streams = info.get("streams") or []
    has_audio = any(str(s.get("codec_type", "")).lower() == "audio" for s in streams if isinstance(s, dict))
    has_video = any(str(s.get("codec_type", "")).lower() == "video" for s in streams if isinstance(s, dict))

    dur_val: Optional[float] = None
    fmt_dur = (info.get("format") or {}).get("duration") if isinstance(info.get("format"), dict) else None
    if fmt_dur not in (None, "", "N/A"):
        try:
            dur_val = float(fmt_dur)
        except (TypeError, ValueError):
            dur_val = None
    if dur_val is None:
        for s in streams:
            if isinstance(s, dict) and str(s.get("codec_type", "")).lower() == "audio":
                sd = s.get("duration")
                if sd not in (None, "", "N/A"):
                    try:
                        dur_val = float(sd)
                        break
                    except (TypeError, ValueError):
                        pass

    if dur_val is None or not (dur_val == dur_val) or dur_val <= 0.0 or dur_val == float("inf"):
        return None, has_audio, has_video, f"Could not determine a valid duration for {p.name}."
    return dur_val, has_audio, has_video, ""


def validate_replacement_audio(
    candidate_path: str | Path,
    original_duration: float,
    *,
    ffprobe_bin: Optional[str] = None,
    seamless_tol_sec: float = SEAMLESS_TOLERANCE_SEC,
    warn_tol_sec: float = TAIL_WARNING_TOLERANCE_SEC,
) -> AudioReplacementValidation:
    """Validate a candidate replacement audio file against the project's original duration."""
    p = Path(candidate_path).expanduser()
    orig_dur = max(0.0, float(original_duration or 0.0))
    cand_dur, has_audio, has_video, err = probe_media_streams_and_duration(p, ffprobe_bin=ffprobe_bin)
    if err or cand_dur is None:
        return AudioReplacementValidation(
            ok=False,
            status="error",
            candidate_path=p,
            candidate_duration=0.0,
            original_duration=orig_dur,
            delta_sec=0.0,
            has_audio_stream=has_audio,
            has_video_stream=has_video,
            message=err or f"Could not read {p.name}.",
        )
    if not has_audio:
        return AudioReplacementValidation(
            ok=False,
            status="error",
            candidate_path=p,
            candidate_duration=cand_dur,
            original_duration=orig_dur,
            delta_sec=cand_dur - orig_dur,
            has_audio_stream=False,
            has_video_stream=has_video,
            message=f"{p.name} does not contain an audio stream.",
        )

    delta = cand_dur - orig_dur
    abs_delta = abs(delta)
    if orig_dur <= 0.05 or abs_delta <= seamless_tol_sec:
        return AudioReplacementValidation(
            ok=True,
            status="ok",
            candidate_path=p,
            candidate_duration=cand_dur,
            original_duration=orig_dur,
            delta_sec=delta,
            has_audio_stream=True,
            has_video_stream=has_video,
            message="Duration matches within tolerance.",
        )
    if abs_delta <= warn_tol_sec:
        return AudioReplacementValidation(
            ok=True,
            status="warn_tail",
            candidate_path=p,
            candidate_duration=cand_dur,
            original_duration=orig_dur,
            delta_sec=delta,
            has_audio_stream=True,
            has_video_stream=has_video,
            message=(
                f"Duration differs by {delta:+.2f}s (original {orig_dur:.2f}s vs. replacement {cand_dur:.2f}s). "
                "Small tails from reverb, limiters, or MP3 padding are usually safe, but check alignment after swapping."
            ),
        )
    return AudioReplacementValidation(
        ok=False,
        status="drift_block",
        candidate_path=p,
        candidate_duration=cand_dur,
        original_duration=orig_dur,
        delta_sec=delta,
        has_audio_stream=True,
        has_video_stream=has_video,
        message=(
            f"Duration shifted by {delta:+.2f}s (original {orig_dur:.2f}s vs. replacement {cand_dur:.2f}s). "
            "Large timing differences can misalign transcript word timestamps and story boundaries."
        ),
    )


def build_remuxed_video_output_path(
    original_video_path: str | Path,
    replacement_audio_path: str | Path,
) -> Path:
    """Return a non-destructive sibling video path next to `original_video_path`."""
    orig = Path(original_video_path).expanduser().resolve()
    ext = orig.suffix.lower() if orig.suffix.lower() in {".mp4", ".mov", ".m4v", ".mkv", ".webm"} else ".mp4"
    stem = orig.stem
    parent = orig.parent
    if not parent.exists():
        parent = Path(replacement_audio_path).expanduser().resolve().parent

    base_name = f"{stem}_processed"
    candidate = parent / f"{base_name}{ext}"
    idx = 2
    while candidate.exists() or candidate == orig:
        candidate = parent / f"{base_name}_{idx}{ext}"
        idx += 1
    return candidate


def remux_video_with_processed_audio(
    original_video_path: str | Path,
    replacement_audio_path: str | Path,
    output_video_path: Optional[str | Path] = None,
    *,
    ffmpeg_bin: Optional[str] = None,
    timeout: int = 300,
    cancel_event: Any = None,
) -> Path:
    """Mux `original_video_path`'s video stream (`-c:v copy`) with `replacement_audio_path` into a new file."""
    import time as _time
    from process_lifecycle import register_process, unregister_process

    orig_v = Path(original_video_path).expanduser().resolve()
    rep_a = Path(replacement_audio_path).expanduser().resolve()
    if not orig_v.is_file():
        raise FileNotFoundError(f"Original video file not found: {orig_v}")
    if not rep_a.is_file():
        raise FileNotFoundError(f"Replacement audio file not found: {rep_a}")

    out_p = Path(output_video_path).expanduser().resolve() if output_video_path else build_remuxed_video_output_path(orig_v, rep_a)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    ext = out_p.suffix.lower() or ".mp4"
    tmp_p = out_p.with_name(f".{out_p.stem}.remux_tmp{ext}")

    ff_exe = ffmpeg_bin or ffmpeg_path() or "ffmpeg"
    if ext == ".webm":
        audio_args = ["-c:a", "libopus", "-b:a", "192k"]
    else:
        audio_args = ["-c:a", "aac", "-b:a", "256k"]

    cmd = [
        ff_exe,
        "-y",
        "-v", "error",
        "-i", str(orig_v),
        "-i", str(rep_a),
        "-map", "0:V:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        *audio_args,
        "-shortest",
    ]
    if ext in {".mp4", ".mov", ".m4v"}:
        cmd.extend(["-movflags", "+faststart"])
    cmd.append(str(tmp_p))

    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    proc = None
    stderr_chunks: list[str] = []
    stderr_thread = None
    try:
        import threading as _threading

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=flags,
            shell=False,
        )
        register_process(proc)

        def _drain_stderr() -> None:
            try:
                if proc.stderr is not None:
                    for line in proc.stderr:
                        if len(stderr_chunks) < 200:
                            stderr_chunks.append(line)
            except Exception:
                pass

        stderr_thread = _threading.Thread(target=_drain_stderr, daemon=True)
        stderr_thread.start()

        deadline = _time.monotonic() + max(5.0, float(timeout or 300))
        while proc.poll() is None:
            if cancel_event is not None and cancel_event.is_set():
                try:
                    proc.terminate()
                    proc.wait(timeout=3)
                except Exception:
                    try:
                        proc.kill()
                        proc.wait(timeout=3)
                    except Exception:
                        pass
                raise InterruptedError("Video remux cancelled by user.")
            if _time.monotonic() > deadline:
                try:
                    proc.kill()
                    proc.wait(timeout=3)
                except Exception:
                    pass
                raise TimeoutError(f"Video remux timed out after {timeout}s.")
            _time.sleep(0.1)

        if stderr_thread is not None:
            stderr_thread.join(timeout=3.0)
        stderr_txt = "".join(stderr_chunks)
        if proc.returncode != 0:
            err = (stderr_txt or "").strip() or f"FFmpeg exited with code {proc.returncode}"
            raise RuntimeError(f"Video remux failed: {err}")
        if not tmp_p.is_file() or tmp_p.stat().st_size <= 0:
            raise RuntimeError("Video remux completed without producing a valid output file.")
        safe_replace(tmp_p, out_p)
        return out_p
    except Exception:
        try:
            if tmp_p.exists():
                tmp_p.unlink()
        except OSError:
            pass
        raise
    finally:
        if proc is not None:
            unregister_process(proc)


def get_reaper_processed_ipc_path() -> Path:
    """Return the IPC handoff JSON path written by `rtvs_reaper_return_audio.lua`."""
    from core_utils import get_app_data_dir

    return get_app_data_dir() / "reaper_ipc" / "reaper_processed_audio.json"


def _strip_processed_stem_suffix(stem: str) -> str:
    s = (stem or "").strip().lower()
    for suffix in ("_reaper_processed", "_processed"):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
    return s


def _ipc_payload_matches_project(
    payload: dict,
    project_file: Optional[Path],
    audio_file: Path,
    original_audio_file: Optional[Path],
) -> bool:
    """Return True if a REAPER return-audio IPC payload belongs to the active project."""
    active_paths = {str(audio_file).lower()}
    active_stems = {_strip_processed_stem_suffix(audio_file.stem)}
    if original_audio_file is not None:
        active_paths.add(str(original_audio_file).lower())
        active_stems.add(_strip_processed_stem_suffix(original_audio_file.stem))
    if project_file is not None:
        active_stems.add(_strip_processed_stem_suffix(project_file.stem))
    active_stems.discard("")

    src_raw = str(payload.get("source_audio") or "").strip()
    if src_raw:
        try:
            src_p = Path(src_raw).expanduser().resolve()
            if str(src_p).lower() in active_paths:
                return True
            candidate_parents = {audio_file.parent}
            if original_audio_file is not None:
                candidate_parents.add(original_audio_file.parent)
            if project_file is not None:
                candidate_parents.add(project_file.parent)
                candidate_parents.add(project_file.parent / "Media")
            if src_p.parent in candidate_parents and _strip_processed_stem_suffix(src_p.stem) in active_stems:
                return True
        except Exception:
            pass
        # Explicit source_audio did not match this project; reject cross-project handoff.
        return False

    rpp_raw = str(payload.get("rpp_path") or "").strip()
    if rpp_raw:
        try:
            rpp_p = Path(rpp_raw).expanduser().resolve()
            rpp_stem = _strip_processed_stem_suffix(rpp_p.stem)
            candidate_parents = {audio_file.parent}
            if project_file is not None:
                candidate_parents.add(project_file.parent)
            if rpp_p.parent in candidate_parents and any(
                rpp_stem == st or rpp_stem.startswith(st) for st in active_stems
            ):
                return True
        except Exception:
            pass
    return False


def find_reaper_processed_audio_candidate(
    project_file: Optional[str | Path],
    audio_file: Optional[str | Path],
    original_audio_file: Optional[str | Path] = None,
    *,
    seen_signatures: Optional[set[tuple[str, int]]] = None,
    ipc_path: Optional[str | Path] = None,
) -> Optional[tuple[Path, int, str]]:
    """Locate an unseen processed REAPER render matching the active Standard View project.

    Checks `reaper_processed_audio.json` IPC first (with strict project/source identity
    matching), then scans `<project_dir>/Media/<stem>_reaper_processed.*` across common
    audio formats. Returns `(candidate_path, mtime_ns, source_kind)` or `None`.
    """
    if not audio_file:
        return None
    try:
        cur_audio_p = Path(audio_file).expanduser().resolve()
    except Exception:
        return None
    if not cur_audio_p.is_file():
        return None

    orig_audio_p: Optional[Path] = None
    if original_audio_file:
        try:
            orig_audio_p = Path(original_audio_file).expanduser().resolve()
        except Exception:
            orig_audio_p = None

    proj_p: Optional[Path] = None
    if project_file:
        try:
            proj_p = Path(project_file).expanduser().resolve()
        except Exception:
            proj_p = None

    seen = seen_signatures or set()

    try:
        baseline_mtime_ns = int(cur_audio_p.stat().st_mtime_ns)
    except OSError:
        baseline_mtime_ns = 0

    # 1. Check explicit IPC handoff written by rtvs_reaper_return_audio.lua
    ipc_p = Path(ipc_path) if ipc_path is not None else get_reaper_processed_ipc_path()
    if ipc_p.is_file():
        try:
            payload = json.loads(ipc_p.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and _ipc_payload_matches_project(
                payload, proj_p, cur_audio_p, orig_audio_p
            ):
                rendered_raw = str(payload.get("rendered_audio") or "").strip()
                if rendered_raw:
                    cand = Path(rendered_raw).expanduser().resolve()
                    if cand.is_file() and cand != cur_audio_p:
                        st = cand.stat()
                        if st.st_size > 0 and int(st.st_mtime_ns) >= baseline_mtime_ns:
                            sig = (str(cand), int(st.st_mtime_ns))
                            if sig not in seen:
                                return cand, int(st.st_mtime_ns), "ipc"
        except Exception:
            pass

    # 2. Scan project Media/ directory for <stem>_reaper_processed.<ext>

    scan_dirs: list[Path] = []
    if proj_p is not None:
        scan_dirs.append(proj_p.parent / "Media")
    scan_dirs.append(cur_audio_p.parent / "Media")
    scan_dirs.append(cur_audio_p.parent)

    unique_dirs: list[Path] = []
    seen_dir_keys: set[str] = set()
    for d in scan_dirs:
        key = str(d).lower()
        if key not in seen_dir_keys and d.is_dir():
            seen_dir_keys.add(key)
            unique_dirs.append(d)

    raw_stems: list[str] = []
    if orig_audio_p is not None:
        raw_stems.append(orig_audio_p.stem)
    raw_stems.append(cur_audio_p.stem)
    if proj_p is not None:
        raw_stems.append(proj_p.stem)

    unique_stems: list[str] = []
    for st_name in raw_stems:
        if st_name and st_name not in unique_stems:
            unique_stems.append(st_name)

    best_cand: Optional[Path] = None
    best_mtime_ns = -1
    for d in unique_dirs:
        for stem in unique_stems:
            prefix = f"{stem}{REAPER_PROCESSED_SUFFIX}"
            for ext in REAPER_PROCESSED_SCAN_EXTS:
                cand = d / f"{prefix}{ext}"
                if not cand.is_file():
                    continue
                try:
                    resolved = cand.resolve()
                    if resolved == cur_audio_p:
                        continue
                    st = resolved.stat()
                    if st.st_size <= 0 or int(st.st_mtime_ns) < baseline_mtime_ns:
                        continue
                    sig = (str(resolved), int(st.st_mtime_ns))
                    if sig in seen:
                        continue
                    if int(st.st_mtime_ns) > best_mtime_ns:
                        best_mtime_ns = int(st.st_mtime_ns)
                        best_cand = resolved
                except OSError:
                    continue

    if best_cand is not None:
        return best_cand, best_mtime_ns, "media_folder"
    return None


def _strip_reaper_stem_suffix(stem: str) -> str:
    s = str(stem or "").strip()
    if s.lower().endswith("_reaper") and len(s) > 7:
        return s[:-7]
    return s


def find_story_builder_reaper_render_candidate(
    project_file: Any,
    source_audio_paths: list[Any],
    *,
    seen_signatures: Optional[set[tuple[str, int]]] = None,
    ipc_path: Optional[Path] = None,
) -> Optional[tuple[Path, int, dict[str, Any]]]:
    """Detect an unseen REAPER Render & Return payload for a Story Builder sequence.

    Returns `(rendered_audio_path, mtime_ns, payload_dict)` or `None`.
    """
    ipc_p = Path(ipc_path) if ipc_path is not None else get_reaper_processed_ipc_path()
    if not ipc_p.is_file():
        return None
    try:
        payload = json.loads(ipc_p.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None

    items = payload.get("items")
    mode = str(payload.get("project_mode") or "").strip().lower()
    if mode != "story_builder" and not (isinstance(items, list) and len(items) > 0):
        return None

    rendered_raw = str(payload.get("rendered_audio") or "").strip()
    if not rendered_raw:
        return None
    try:
        cand = Path(rendered_raw).expanduser().resolve()
        if not cand.is_file():
            return None
        st = cand.stat()
        if st.st_size <= 0:
            return None
        mtime_ns = int(st.st_mtime_ns)
    except OSError:
        return None

    seen = seen_signatures or set()
    if (str(cand), mtime_ns) in seen:
        return None

    # Match against project_file stem or any known source audio path/name
    matched = False
    proj_stem = ""
    if project_file:
        try:
            proj_stem = _strip_reaper_stem_suffix(Path(str(project_file)).stem).lower()
        except Exception:
            proj_stem = ""
    rpp_raw = str(payload.get("rpp_path") or "").strip()
    if rpp_raw and proj_stem:
        rpp_stem = _strip_reaper_stem_suffix(Path(rpp_raw).stem).lower()
        if rpp_stem == proj_stem or rpp_stem.startswith(f"{proj_stem}_"):
            matched = True

    if not matched and source_audio_paths:
        known_names: set[str] = set()
        known_resolved: set[str] = set()
        for sp in source_audio_paths:
            if not sp:
                continue
            try:
                p_obj = Path(str(sp)).expanduser().resolve()
                known_names.add(p_obj.name.lower())
                known_resolved.add(str(p_obj).lower())
            except Exception:
                known_names.add(Path(str(sp)).name.lower())
        cand_sources = [str(payload.get("source_audio") or "").strip()]
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict) and it.get("source_file"):
                    cand_sources.append(str(it.get("source_file")).strip())
        for src_raw in cand_sources:
            if not src_raw:
                continue
            try:
                sp_obj = Path(src_raw).expanduser().resolve()
                if str(sp_obj).lower() in known_resolved or sp_obj.name.lower() in known_names:
                    matched = True
                    break
            except Exception:
                if Path(src_raw).name.lower() in known_names:
                    matched = True
                    break

    if not matched:
        return None
    return cand, mtime_ns, payload


def _read_rtvs_audio_file_ref(rtvs_path: Path) -> Optional[Path]:
    """Read `audio_file` / `audio_file_abs` from a `.rtvs` project (plain JSON or gzip)."""
    import gzip

    raw_bytes = rtvs_path.read_bytes()
    if raw_bytes[:2] == b"\x1f\x8b":
        text = gzip.decompress(raw_bytes).decode("utf-8", errors="replace")
    else:
        text = raw_bytes.decode("utf-8", errors="replace")
    data = json.loads(text)
    if not isinstance(data, dict):
        return None
    for key in ("audio_file_abs", "audio_file"):
        val = str(data.get(key) or "").strip()
        if not val:
            continue
        p = Path(val).expanduser()
        if not p.is_absolute():
            p = (rtvs_path.parent / p)
        try:
            resolved = p.resolve()
            if resolved.is_file() and resolved.stat().st_size > 0:
                return resolved
        except OSError:
            continue
    return None


def find_updated_story_builder_sources(
    project: Any,
    *,
    base_dir: Optional[Path] = None,
    seen_signatures: Optional[set[tuple[str, str, int]]] = None,
) -> list[dict[str, Any]]:
    """Detect Story Builder source `.rtvs` projects whose active audio file changed on disk.

    Enables automatic one-click relinking when a source recording is processed via
    Standard View REAPER Render & Return (`<stem>_reaper_processed.wav`).
    """
    updates: list[dict[str, Any]] = []
    sources = getattr(project, "sources", None) or []
    clips = getattr(project, "clips", None) or []
    seen = seen_signatures or set()

    for src in sources:
        try:
            proj_p = src.resolve_project_path(base_dir=base_dir)
            cur_audio_p = src.resolve_audio_path(base_dir=base_dir)
        except Exception:
            continue
        if proj_p is None or not proj_p.is_file() or proj_p.suffix.lower() != ".rtvs":
            continue
        try:
            new_audio_p = _read_rtvs_audio_file_ref(proj_p)
        except Exception:
            continue
        if new_audio_p is None:
            continue
        try:
            cur_resolved = cur_audio_p.resolve() if cur_audio_p is not None else None
        except OSError:
            cur_resolved = cur_audio_p
        if cur_resolved is not None and str(cur_resolved).lower() == str(new_audio_p).lower():
            continue
        try:
            mtime_ns = int(new_audio_p.stat().st_mtime_ns)
        except OSError:
            continue
        sig = (str(proj_p), str(new_audio_p), mtime_ns)
        if sig in seen:
            continue

        # Count matching audio clips referencing the previous audio path
        old_keys = set()
        if cur_resolved is not None:
            old_keys.add(str(cur_resolved).lower())
            old_keys.add(cur_resolved.name.lower())
        if getattr(src, "audio_path", ""):
            old_keys.add(Path(src.audio_path).name.lower())
        if getattr(src, "audio_path_abs", ""):
            old_keys.add(str(src.audio_path_abs).lower())
        clip_count = 0
        for c in clips:
            if not getattr(c, "is_audio", False):
                continue
            c_abs = str(getattr(c, "source_audio_abs", "") or "").lower()
            c_rel = str(getattr(c, "source_audio", "") or "").lower()
            c_name = Path(c_abs or c_rel).name.lower() if (c_abs or c_rel) else ""
            if (c_abs and c_abs in old_keys) or (c_name and c_name in old_keys):
                clip_count += 1

        if clip_count <= 0 and cur_resolved is None:
            continue

        updates.append(
            {
                "source_project": proj_p,
                "old_audio": cur_resolved or Path(str(getattr(src, "audio_path_abs", "") or getattr(src, "audio_path", ""))),
                "new_audio": new_audio_p,
                "clip_count": clip_count,
                "mtime_ns": mtime_ns,
                "signature": sig,
            }
        )
    return updates
