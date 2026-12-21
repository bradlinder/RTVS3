"""wav_space_reclaimer.py — Headless Intermediate WAV Cleanup, REAPER Sidecar Pruning & Episode Archive Engine.

Scans a project folder (including `Media/`, `Exports/`, and `REAPER/` subfolders) to identify:
  1. Unreferenced intermediate `.wav` files (safe to delete directly).
  2. Superseded `*_reaper_processed.wav` files where a newer sibling `*_reaper_processed.flac`
     already exists and the `.wav` is no longer referenced.
  3. Regenerable REAPER sidecar files (`.reapeaks`, `.rpp-bak`, `.rpp-undo`).
  4. Referenced master `.wav` files used by `.rtvs`, `.rtvs-story`, or `.rpp` projects
     (can be safely converted to lossless stereo FLAC via FFmpeg, verified on disk,
     and atomically relinked in referencing `.rtvs` / `.rtvs-story` / `.rpp` files
     before deleting the original `.wav`).

Also provides a one-click `archive_finished_episode()` workflow for post-publish cleanup.

Strict Single Responsibility: 100% headless engine logic (zero Qt GUI imports).
"""
from __future__ import annotations

import gzip
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from core_utils import ffmpeg_path, safe_replace

_RPP_FILE_RE = re.compile(r'FILE\s+"([^"]+)"', re.IGNORECASE)
_RPP_SOURCE_WAVE_RE = re.compile(r'^(\s*<SOURCE\s+)WAVE(\b.*)$', re.IGNORECASE)
_REAPER_SIDECAR_KINDS = {
    ".reapeaks": "reapeaks",
    ".rpp-bak": "rpp_bak",
    ".rpp-undo": "rpp_undo",
}


def _norm_key(p: Path) -> str:
    try:
        return str(p.expanduser().resolve()).lower()
    except OSError:
        return str(p).lower()


def _read_json_or_gzip(path: Path) -> Optional[Dict[str, Any]]:
    try:
        raw = path.read_bytes()
        if raw[:2] == b"\x1f\x8b":
            text = gzip.decompress(raw).decode("utf-8", errors="replace")
        else:
            text = raw.decode("utf-8", errors="replace")
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _write_rtvs_preserving_format(path: Path, data: Dict[str, Any]) -> None:
    """Atomically write updated `.rtvs` preserving gzip vs plain JSON encoding."""
    was_gzip = False
    try:
        was_gzip = path.read_bytes()[:2] == b"\x1f\x8b"
    except OSError:
        was_gzip = False

    payload_bytes = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
    tmp_path = path.with_suffix(path.suffix + ".reclaim.tmp")
    try:
        if was_gzip:
            with gzip.open(tmp_path, "wb") as gz:
                gz.write(payload_bytes)
        else:
            with open(tmp_path, "wb") as fh:
                fh.write(payload_bytes)
                fh.flush()
                os.fsync(fh.fileno())
        safe_replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def _collect_rtvs_audio_refs(proj_path: Path) -> set[str]:
    """Return normalized audio path keys referenced by a `.rtvs` or `.rtvs-story` file."""
    refs: set[str] = set()
    data = _read_json_or_gzip(proj_path)
    if not isinstance(data, dict):
        return refs

    def _add_ref(raw_val: Any) -> None:
        s = str(raw_val or "").strip()
        if not s:
            return
        p = Path(s).expanduser()
        if not p.is_absolute():
            p = proj_path.parent / p
        refs.add(_norm_key(p))

    for key in ("audio_file", "audio_file_abs", "original_audio_file", "original_audio_file_abs"):
        _add_ref(data.get(key))

    asm = data.get("assembly") or data.get("assembly_project") or data
    if isinstance(asm, dict):
        for src in asm.get("sources") or []:
            if isinstance(src, dict):
                _add_ref(src.get("audio_path"))
                _add_ref(src.get("audio_path_abs"))
        for clip in asm.get("clips") or []:
            if isinstance(clip, dict):
                _add_ref(clip.get("source_audio"))
                _add_ref(clip.get("source_audio_abs"))
        rt = asm.get("room_tone")
        if isinstance(rt, dict):
            _add_ref(rt.get("source_audio"))
            _add_ref(rt.get("source_audio_abs"))
    return refs


def _collect_rpp_audio_refs(rpp_path: Path) -> set[str]:
    """Return normalized audio path keys referenced by a REAPER `.rpp` project."""
    refs: set[str] = set()
    try:
        text = rpp_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return refs
    for match in _RPP_FILE_RE.finditer(text):
        raw = match.group(1).strip()
        if not raw:
            continue
        p = Path(raw).expanduser()
        if not p.is_absolute():
            p = rpp_path.parent / p
        refs.add(_norm_key(p))
    return refs


def _relink_rpp_wav_to_flac(rpp_path: Path, src_wav: Path, dest_flac: Path) -> bool:
    """Atomically relink `src_wav` -> `dest_flac` inside a REAPER `.rpp` file (including `<SOURCE WAVE` -> `<SOURCE FLAC`)."""
    try:
        raw_text = rpp_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False

    old_key = _norm_key(src_wav)
    lines = raw_text.splitlines(keepends=True)
    changed = False

    # Track the most recent `<SOURCE WAVE` line index for each nesting depth
    source_wave_idx: Optional[int] = None
    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        if _RPP_SOURCE_WAVE_RE.match(line):
            source_wave_idx = idx
        elif stripped.startswith(">"):
            source_wave_idx = None

        m = _RPP_FILE_RE.search(line)
        if not m:
            continue
        raw_ref = m.group(1).strip()
        if not raw_ref:
            continue
        ref_path = Path(raw_ref).expanduser()
        was_absolute = ref_path.is_absolute()
        resolved_ref = ref_path if was_absolute else (rpp_path.parent / ref_path)
        if _norm_key(resolved_ref) != old_key:
            continue

        if was_absolute:
            new_ref = str(dest_flac)
        else:
            try:
                new_ref = os.path.relpath(str(dest_flac), str(rpp_path.parent))
            except ValueError:
                new_ref = str(dest_flac)
        if "/" in raw_ref and "\\" not in raw_ref:
            new_ref = new_ref.replace("\\", "/")

        lines[idx] = line[: m.start(1)] + new_ref + line[m.end(1) :]
        if source_wave_idx is not None:
            lines[source_wave_idx] = _RPP_SOURCE_WAVE_RE.sub(r"\1FLAC\2", lines[source_wave_idx])
            source_wave_idx = None
        changed = True

    if not changed:
        return False

    tmp_path = rpp_path.with_suffix(rpp_path.suffix + ".reclaim.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="") as fh:
            fh.write("".join(lines))
            fh.flush()
            os.fsync(fh.fileno())
        safe_replace(tmp_path, rpp_path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
    return True


def _relink_rtvs_dict_audio(data: Dict[str, Any], proj_parent: Path, old_key: str, dest_flac: Path) -> bool:
    """Update matching audio references in an `.rtvs` or `.rtvs-story` JSON dict in place."""
    changed = False

    def _replace_pair(container: Dict[str, Any], k_rel: str, k_abs: str) -> None:
        nonlocal changed
        cur_val = str(container.get(k_abs) or container.get(k_rel) or "").strip()
        if not cur_val:
            return
        cp = Path(cur_val).expanduser()
        if not cp.is_absolute():
            cp = proj_parent / cp
        if _norm_key(cp) != old_key:
            return
        try:
            container[k_rel] = os.path.relpath(str(dest_flac), str(proj_parent))
        except ValueError:
            container[k_rel] = str(dest_flac)
        if k_abs in container or k_abs in ("audio_file_abs", "original_audio_file_abs"):
            container[k_abs] = str(dest_flac)
        changed = True

    _replace_pair(data, "audio_file", "audio_file_abs")
    _replace_pair(data, "original_audio_file", "original_audio_file_abs")

    asm = data.get("assembly") or data.get("assembly_project") or data
    if isinstance(asm, dict):
        for src in asm.get("sources") or []:
            if isinstance(src, dict):
                _replace_pair(src, "audio_path", "audio_path_abs")
        for clip in asm.get("clips") or []:
            if isinstance(clip, dict):
                _replace_pair(clip, "source_audio", "source_audio_abs")
        rt = asm.get("room_tone")
        if isinstance(rt, dict):
            _replace_pair(rt, "source_audio", "source_audio_abs")
    return changed


def scan_project_wav_candidates(
    project_dir: str | Path,
    *,
    active_audio_paths: Optional[Sequence[str | Path]] = None,
) -> Dict[str, Any]:
    """Scan `project_dir` (and `Media/`, `Exports/`, `REAPER/` subfolders) for WAV & REAPER sidecar cleanup candidates."""
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        return {
            "project_dir": root,
            "unreferenced_intermediates": [],
            "superseded_reaper_wavs": [],
            "reaper_sidecars": [],
            "referenced_masters": [],
            "total_unreferenced_bytes": 0,
            "total_superseded_bytes": 0,
            "total_reaper_sidecars_bytes": 0,
            "total_referenced_bytes": 0,
            "referenced_compressed_count": 0,
        }

    scan_dirs = [root]
    for sub in ("Media", "Exports", "REAPER"):
        sd = root / sub
        if sd.is_dir():
            scan_dirs.append(sd)
            if sub == "REAPER":
                try:
                    for child in sd.iterdir():
                        if child.is_dir():
                            scan_dirs.append(child)
                except OSError:
                    pass

    rtvs_files: List[Path] = []
    rpp_files: List[Path] = []
    wav_files: List[Path] = []
    reaper_sidecars: List[Dict[str, Any]] = []
    seen_wavs: set[str] = set()
    seen_sidecars: set[str] = set()

    for d in scan_dirs:
        try:
            for entry in d.iterdir():
                if not entry.is_file():
                    continue
                suf = entry.suffix.lower()
                if suf in (".rtvs", ".rtvs-story"):
                    rtvs_files.append(entry.resolve())
                elif suf == ".rpp":
                    rpp_files.append(entry.resolve())
                elif suf == ".wav":
                    k = _norm_key(entry)
                    if k not in seen_wavs:
                        seen_wavs.add(k)
                        wav_files.append(entry.resolve())
                elif suf in _REAPER_SIDECAR_KINDS:
                    k = _norm_key(entry)
                    if k not in seen_sidecars:
                        seen_sidecars.add(k)
                        try:
                            sz = int(entry.stat().st_size)
                        except OSError:
                            continue
                        reaper_sidecars.append(
                            {
                                "path": entry.resolve(),
                                "size_bytes": sz,
                                "kind": _REAPER_SIDECAR_KINDS[suf],
                            }
                        )
        except OSError:
            continue

    reaper_sidecars.sort(key=lambda item: item["path"].name.lower())
    total_sidecars = sum(int(item["size_bytes"]) for item in reaper_sidecars)

    ref_by_rtvs: Dict[str, List[Path]] = {}
    ref_by_rpp: Dict[str, List[Path]] = {}
    all_referenced: set[str] = set()

    for rp in rtvs_files:
        refs = _collect_rtvs_audio_refs(rp)
        for rk in refs:
            all_referenced.add(rk)
            ref_by_rtvs.setdefault(rk, []).append(rp)

    for rpp in rpp_files:
        for rk in _collect_rpp_audio_refs(rpp):
            all_referenced.add(rk)
            ref_by_rpp.setdefault(rk, []).append(rpp)

    for ap in active_audio_paths or ():
        if ap:
            all_referenced.add(_norm_key(Path(ap)))

    unreferenced: List[Dict[str, Any]] = []
    superseded: List[Dict[str, Any]] = []
    referenced: List[Dict[str, Any]] = []
    total_unref = 0
    total_superseded = 0
    total_ref = 0

    for wp in sorted(wav_files, key=lambda p: p.name.lower()):
        try:
            size_bytes = int(wp.stat().st_size)
        except OSError:
            continue
        k = _norm_key(wp)
        if k not in all_referenced:
            sibling_flac = wp.with_suffix(".flac")
            if (
                wp.stem.lower().endswith("_reaper_processed")
                and sibling_flac.is_file()
                and sibling_flac.stat().st_size > 0
            ):
                superseded.append(
                    {
                        "path": wp,
                        "size_bytes": size_bytes,
                        "superseded_by": sibling_flac.resolve(),
                    }
                )
                total_superseded += size_bytes
            else:
                unreferenced.append({"path": wp, "size_bytes": size_bytes})
                total_unref += size_bytes
        else:
            referencing_rtvs = [p for p in ref_by_rtvs.get(k, []) if p.suffix.lower() in (".rtvs", ".rtvs-story")]
            referencing_rpp = list(ref_by_rpp.get(k, []))
            if referencing_rtvs or referencing_rpp:
                referenced.append(
                    {
                        "path": wp,
                        "size_bytes": size_bytes,
                        "referencing_rtvs": referencing_rtvs,
                        "referencing_rpp": referencing_rpp,
                    }
                )
                total_ref += size_bytes

    referenced_compressed_count = sum(
        1
        for rk in all_referenced
        if Path(rk).suffix.lower() in {".flac", ".mp3", ".m4a", ".ogg", ".opus"}
    )

    return {
        "project_dir": root,
        "unreferenced_intermediates": unreferenced,
        "superseded_reaper_wavs": superseded,
        "reaper_sidecars": reaper_sidecars,
        "referenced_masters": referenced,
        "total_unreferenced_bytes": total_unref,
        "total_superseded_bytes": total_superseded,
        "total_reaper_sidecars_bytes": total_sidecars,
        "total_referenced_bytes": total_ref,
        "referenced_compressed_count": referenced_compressed_count,
    }


def delete_unreferenced_wavs(paths: Sequence[str | Path]) -> Tuple[int, int, List[str]]:
    """Safely delete selected unreferenced `.wav` files. Returns `(deleted_count, bytes_reclaimed, errors)`."""
    deleted = 0
    reclaimed = 0
    errors: List[str] = []
    for raw_p in paths:
        p = Path(raw_p).expanduser().resolve()
        if p.suffix.lower() != ".wav" or not p.is_file():
            continue
        try:
            sz = int(p.stat().st_size)
            p.unlink()
            deleted += 1
            reclaimed += sz
        except OSError as exc:
            errors.append(f"{p.name}: {exc}")
    return deleted, reclaimed, errors


def delete_reaper_sidecars(paths: Sequence[str | Path]) -> Tuple[int, int, List[str]]:
    """Safely delete selected REAPER sidecar files (`.reapeaks`, `.rpp-bak`, `.rpp-undo`)."""
    deleted = 0
    reclaimed = 0
    errors: List[str] = []
    for raw_p in paths:
        p = Path(raw_p).expanduser().resolve()
        if p.suffix.lower() not in _REAPER_SIDECAR_KINDS or not p.is_file():
            continue
        try:
            sz = int(p.stat().st_size)
            p.unlink()
            deleted += 1
            reclaimed += sz
        except OSError as exc:
            errors.append(f"{p.name}: {exc}")
    return deleted, reclaimed, errors


def convert_wav_to_flac_and_relink(
    wav_path: str | Path,
    rtvs_files: Sequence[str | Path],
    *,
    rpp_files: Optional[Sequence[str | Path]] = None,
    ffmpeg_exe: Optional[str] = None,
) -> Tuple[Path, int]:
    """Convert `wav_path` to lossless FLAC, verify on disk, relink `.rtvs`/`.rtvs-story`/`.rpp` files, then delete `.wav`.

    Raises RuntimeError if FFmpeg fails or the FLAC output cannot be verified—never deletes
    the source `.wav` unless the converted `.flac` is verified non-empty and readable.
    """
    src_wav = Path(wav_path).expanduser().resolve()
    if not src_wav.is_file() or src_wav.suffix.lower() != ".wav":
        raise RuntimeError(f"Source WAV not found: {src_wav}")

    orig_size = int(src_wav.stat().st_size)
    dest_flac = src_wav.with_suffix(".flac")
    ff = str(ffmpeg_exe or ffmpeg_path() or "ffmpeg")
    cmd = [ff, "-y", "-i", str(src_wav), "-vn", "-c:a", "flac", "-compression_level", "5", str(dest_flac)]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    res = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=600,
        creationflags=flags,
    )
    if res.returncode != 0 or not dest_flac.is_file() or dest_flac.stat().st_size <= 0:
        raise RuntimeError(f"FLAC conversion failed for {src_wav.name}: {(res.stderr or '').strip()[:300]}")

    from audio_replacement import probe_media_streams_and_duration

    dur, has_audio, _hv, err = probe_media_streams_and_duration(dest_flac)
    if not has_audio or not dur or dur <= 0.0:
        raise RuntimeError(f"Converted FLAC failed verification ({dest_flac.name}): {err}")

    # Atomically relink every referencing .rtvs / .rtvs-story file before deleting the source WAV
    old_key = _norm_key(src_wav)
    for rf in rtvs_files:
        rp = Path(rf).expanduser().resolve()
        if not rp.is_file():
            continue
        data = _read_json_or_gzip(rp)
        if not isinstance(data, dict):
            continue
        if _relink_rtvs_dict_audio(data, rp.parent, old_key, dest_flac):
            _write_rtvs_preserving_format(rp, data)

    # Atomically relink every referencing .rpp file (including <SOURCE WAVE -> <SOURCE FLAC)
    for rpp_raw in rpp_files or ():
        rpp_p = Path(rpp_raw).expanduser().resolve()
        if rpp_p.is_file() and rpp_p.suffix.lower() == ".rpp":
            _relink_rpp_wav_to_flac(rpp_p, src_wav, dest_flac)

    new_size = int(dest_flac.stat().st_size)
    src_wav.unlink()
    bytes_saved = max(0, orig_size - new_size)
    return dest_flac, bytes_saved


def archive_finished_episode(
    project_dir: str | Path,
    *,
    active_audio_paths: Optional[Sequence[str | Path]] = None,
    ffmpeg_exe: Optional[str] = None,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """One-click post-publish cleanup for a finished episode folder.

    1. Converts all referenced master `.wav` files to lossless stereo `.flac` and safely
       relinks `.rtvs`, `.rtvs-story`, and `.rpp` references before deleting the `.wav`.
    2. Deletes unreferenced intermediate `.wav` files and superseded `*_reaper_processed.wav` files.
    3. Deletes regenerable REAPER sidecars (`.reapeaks`, `.rpp-bak`, `.rpp-undo`).
    """
    scan = scan_project_wav_candidates(project_dir, active_audio_paths=active_audio_paths)
    converted_count = 0
    bytes_reclaimed = 0
    relinked_audio_map: Dict[str, Path] = {}
    errors: List[str] = []

    for entry in scan.get("referenced_masters") or []:
        src_wav: Path = entry["path"]
        rtvs_list = entry.get("referencing_rtvs") or []
        rpp_list = entry.get("referencing_rpp") or []
        if progress_callback:
            progress_callback(f"Converting {src_wav.name} to lossless FLAC...")
        try:
            flac_p, saved = convert_wav_to_flac_and_relink(
                src_wav,
                rtvs_list,
                rpp_files=rpp_list,
                ffmpeg_exe=ffmpeg_exe,
            )
            relinked_audio_map[str(src_wav.resolve()).lower()] = flac_p
            converted_count += 1
            bytes_reclaimed += saved
        except Exception as exc:
            errors.append(f"{src_wav.name}: {exc}")

    wav_targets = [e["path"] for e in (scan.get("unreferenced_intermediates") or [])] + [
        e["path"] for e in (scan.get("superseded_reaper_wavs") or [])
    ]
    if wav_targets and progress_callback:
        progress_callback(f"Removing {len(wav_targets)} unreferenced/superseded WAV file(s)...")
    del_wavs, reclaimed_wavs, wav_errs = delete_unreferenced_wavs(wav_targets)
    bytes_reclaimed += reclaimed_wavs
    errors.extend(wav_errs)

    sidecar_targets = [e["path"] for e in (scan.get("reaper_sidecars") or [])]
    if sidecar_targets and progress_callback:
        progress_callback(f"Removing {len(sidecar_targets)} REAPER sidecar file(s)...")
    del_sidecars, reclaimed_sidecars, sidecar_errs = delete_reaper_sidecars(sidecar_targets)
    bytes_reclaimed += reclaimed_sidecars
    errors.extend(sidecar_errs)

    return {
        "converted_count": converted_count,
        "deleted_wavs_count": del_wavs,
        "deleted_sidecars_count": del_sidecars,
        "bytes_reclaimed": bytes_reclaimed,
        "relinked_audio_map": relinked_audio_map,
        "errors": errors,
    }


__all__ = [
    "archive_finished_episode",
    "convert_wav_to_flac_and_relink",
    "delete_reaper_sidecars",
    "delete_unreferenced_wavs",
    "scan_project_wav_candidates",
]
