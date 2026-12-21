"""wav_space_reclaimer.py — Headless Intermediate WAV Cleanup & FLAC Space Reclaimer.

Scans a project folder (including `Media/` and `Exports/` subfolders) to identify:
  1. Unreferenced intermediate `.wav` files (safe to delete directly).
  2. Referenced master `.wav` files used by `.rtvs` projects (can be safely
     converted to lossless 24-bit/16-bit FLAC via FFmpeg, verified on disk,
     and atomically relinked in referencing `.rtvs` files before deleting the
     original `.wav`).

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
from typing import Any, Dict, List, Optional, Sequence, Tuple

from core_utils import ffmpeg_path, safe_replace

_RPP_FILE_RE = re.compile(r'FILE\s+"([^"]+)"', re.IGNORECASE)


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


def scan_project_wav_candidates(
    project_dir: str | Path,
    *,
    active_audio_paths: Optional[Sequence[str | Path]] = None,
) -> Dict[str, Any]:
    """Scan `project_dir` (and immediate `Media/`, `Exports/`, `REAPER/` subfolders) for `.wav` cleanup candidates."""
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        return {
            "project_dir": root,
            "unreferenced_intermediates": [],
            "referenced_masters": [],
            "total_unreferenced_bytes": 0,
            "total_referenced_bytes": 0,
        }

    scan_dirs = [root]
    for sub in ("Media", "Exports", "REAPER"):
        sd = root / sub
        if sd.is_dir():
            scan_dirs.append(sd)

    rtvs_files: List[Path] = []
    rpp_files: List[Path] = []
    wav_files: List[Path] = []
    seen_wavs: set[str] = set()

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
        except OSError:
            continue

    ref_by_rtvs: Dict[str, List[Path]] = {}
    all_referenced: set[str] = set()

    for rp in rtvs_files:
        refs = _collect_rtvs_audio_refs(rp)
        for rk in refs:
            all_referenced.add(rk)
            ref_by_rtvs.setdefault(rk, []).append(rp)

    for rpp in rpp_files:
        for rk in _collect_rpp_audio_refs(rpp):
            all_referenced.add(rk)

    for ap in active_audio_paths or ():
        if ap:
            all_referenced.add(_norm_key(Path(ap)))

    unreferenced: List[Dict[str, Any]] = []
    referenced: List[Dict[str, Any]] = []
    total_unref = 0
    total_ref = 0

    for wp in sorted(wav_files, key=lambda p: p.name.lower()):
        try:
            size_bytes = int(wp.stat().st_size)
        except OSError:
            continue
        k = _norm_key(wp)
        if k not in all_referenced:
            unreferenced.append({"path": wp, "size_bytes": size_bytes})
            total_unref += size_bytes
        else:
            referencing_rtvs = [p for p in ref_by_rtvs.get(k, []) if p.suffix.lower() == ".rtvs"]
            if referencing_rtvs:
                referenced.append(
                    {
                        "path": wp,
                        "size_bytes": size_bytes,
                        "referencing_rtvs": referencing_rtvs,
                    }
                )
                total_ref += size_bytes

    return {
        "project_dir": root,
        "unreferenced_intermediates": unreferenced,
        "referenced_masters": referenced,
        "total_unreferenced_bytes": total_unref,
        "total_referenced_bytes": total_ref,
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


def convert_wav_to_flac_and_relink(
    wav_path: str | Path,
    rtvs_files: Sequence[str | Path],
    *,
    ffmpeg_exe: Optional[str] = None,
) -> Tuple[Path, int]:
    """Convert `wav_path` to lossless FLAC, verify on disk, relink `.rtvs` files, then delete `.wav`.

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

    # Atomically relink every referencing .rtvs file before deleting the source WAV
    old_key = _norm_key(src_wav)
    for rf in rtvs_files:
        rp = Path(rf).expanduser().resolve()
        if not rp.is_file():
            continue
        data = _read_json_or_gzip(rp)
        if not isinstance(data, dict):
            continue
        changed = False
        for k_rel, k_abs in (("audio_file", "audio_file_abs"), ("original_audio_file", "original_audio_file_abs")):
            cur_val = str(data.get(k_abs) or data.get(k_rel) or "").strip()
            if not cur_val:
                continue
            cp = Path(cur_val).expanduser()
            if not cp.is_absolute():
                cp = rp.parent / cp
            if _norm_key(cp) == old_key:
                try:
                    data[k_rel] = os.path.relpath(str(dest_flac), str(rp.parent))
                except ValueError:
                    data[k_rel] = str(dest_flac)
                data[k_abs] = str(dest_flac)
                changed = True
        if changed:
            _write_rtvs_preserving_format(rp, data)

    new_size = int(dest_flac.stat().st_size)
    src_wav.unlink()
    bytes_saved = max(0, orig_size - new_size)
    return dest_flac, bytes_saved


__all__ = [
    "convert_wav_to_flac_and_relink",
    "delete_unreferenced_wavs",
    "scan_project_wav_candidates",
]
