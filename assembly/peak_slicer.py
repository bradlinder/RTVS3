"""assembly/peak_slicer.py — Headless Source-File Waveform Peak Slicer for Story Builder.

Slices cached source-file `.peaks` envelopes (`read_waveform_peak_cache`) directly
along the Story Builder clip sequence so timeline waveforms render instantaneously
on 5–60+ minute compositions without waiting for FFmpeg preview WAV re-stitching.
Zero Qt GUI dependencies.
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .model import AssemblyClip
from .preview_renderer import resolve_playable_preview_segments

DEFAULT_PEAK_PPS = 200.0
DEFAULT_TIMELINE_BINS = 2400
DEFAULT_TIMELINE_PPS = 50.0
MAX_TIMELINE_BINS = 120_000


def _resample_peaks(peaks: Sequence[float], target_bins: int) -> List[float]:
    """Downsample or upsample a peak sequence into `target_bins` via max-pooling / nearest-neighbor."""
    n = len(peaks)
    bins = max(1, int(target_bins))
    if n == 0:
        return [0.0] * bins
    if n == bins:
        return [float(v) for v in peaks]
    if n > bins:
        step = n / float(bins)
        out: List[float] = []
        for i in range(bins):
            s = int(i * step)
            e = max(s + 1, int((i + 1) * step))
            if e > n:
                e = n
            out.append(float(max(peaks[s:e])))
        return out
    # Upsample cleanly
    scale = (n - 1) / float(max(1, bins - 1)) if n > 1 else 0.0
    return [float(peaks[min(n - 1, int(round(i * scale)))]) for i in range(bins)]


class SourcePeakCache:
    """Bounded in-memory LRU cache of source-file `.peaks` envelopes."""

    def __init__(
        self,
        max_entries: int = 16,
        reader: Optional[Callable[..., Any]] = None,
    ):
        self._max_entries = max(1, int(max_entries))
        self._reader = reader
        self._entries: "OrderedDict[Tuple[str, str], Optional[Tuple[List[float], float]]]" = OrderedDict()

    def _load_from_disk(
        self,
        audio_path: Path,
        project_path: Optional[Path] = None,
    ) -> Optional[Tuple[List[float], float]]:
        reader = self._reader
        pps = DEFAULT_PEAK_PPS
        if reader is None:
            try:
                from background_workers import WAVEFORM_POINTS_PER_SECOND, read_waveform_peak_cache
                reader = read_waveform_peak_cache
                pps = float(WAVEFORM_POINTS_PER_SECOND or DEFAULT_PEAK_PPS)
            except Exception:
                return None
        try:
            env = reader(audio_path, project_file=project_path)
        except TypeError:
            try:
                env = reader(audio_path)
            except Exception:
                return None
        except Exception:
            return None
        if not env:
            return None
        peaks = list(env)
        if not peaks:
            return None
        env_pps = float(getattr(env, "points_per_second", 0.0) or pps or DEFAULT_PEAK_PPS)
        return (peaks, env_pps)

    def get(
        self,
        audio_path: str | Path,
        project_path: Optional[str | Path] = None,
    ) -> Optional[Tuple[List[float], float]]:
        raw_key = (str(audio_path), str(project_path) if project_path else "")
        if raw_key in self._entries:
            self._entries.move_to_end(raw_key)
            return self._entries[raw_key]
        p_audio = Path(audio_path).expanduser().resolve()
        p_proj = Path(project_path).expanduser().resolve() if project_path else None
        key = (str(p_audio), str(p_proj) if p_proj else "")
        if key in self._entries:
            self._entries.move_to_end(key)
            self._entries[raw_key] = self._entries[key]
            return self._entries[key]
        loaded = self._load_from_disk(p_audio, p_proj)
        self._entries[key] = loaded
        if raw_key != key:
            self._entries[raw_key] = loaded
        while len(self._entries) > self._max_entries * 2:
            self._entries.popitem(last=False)
        return loaded

    def clear(self) -> None:
        self._entries.clear()


def slice_assembly_peaks_from_sources(
    clips: Sequence[AssemblyClip],
    *,
    base_dir: Optional[Path] = None,
    peak_cache: Optional[SourcePeakCache] = None,
    target_bins: Optional[int] = None,
    precomputed_segments: Optional[Sequence[Dict[str, Any]]] = None,
    precomputed_offsets: Optional[Sequence[Dict[str, Any]]] = None,
) -> Optional[Tuple[List[float], List[Dict[str, Any]]]]:
    """Build Story Builder timeline peaks directly by slicing cached source `.peaks` envelopes.

    Returns `(peaks, offsets)` if at least one audio clip has a cached source peak envelope
    (or if all playable segments are silence), otherwise returns `None` so callers can fall
    back to preview-decoded peaks.
    """
    if precomputed_segments is not None and precomputed_offsets is not None:
        segments, offsets = list(precomputed_segments), list(precomputed_offsets)
    else:
        segments, offsets = resolve_playable_preview_segments(clips, base_dir=base_dir)
    if not segments or not offsets:
        return None

    total_dur = float(offsets[-1].get("timeline_end", 0.0) or 0.0)
    if total_dur <= 0.01:
        return None

    cache = peak_cache or SourcePeakCache()
    clip_by_id = {c.id: c for c in clips}
    proj_path_cache: Dict[Tuple[str, str], Optional[Path]] = {}
    if target_bins is not None and int(target_bins) > 0:
        bins_total = max(64, int(target_bins))
    else:
        bins_total = min(
            MAX_TIMELINE_BINS,
            max(DEFAULT_TIMELINE_BINS, int(round(total_dur * DEFAULT_TIMELINE_PPS))),
        )

    out_peaks: List[float] = [0.0] * bins_total
    found_audio_peaks = False
    has_any_audio = False

    for seg, off in zip(segments, offsets):
        tl_s = max(0.0, float(off["timeline_start"]))
        tl_e = max(tl_s, float(off["timeline_end"]))
        b0 = max(0, min(bins_total, int(round((tl_s / total_dur) * bins_total))))
        b1 = max(b0, min(bins_total, int(round((tl_e / total_dur) * bins_total))))
        seg_bins = b1 - b0

        if seg.get("is_silence"):
            continue

        has_any_audio = True
        src_path = seg.get("path")
        cl = clip_by_id.get(str(seg.get("clip_id") or ""))
        src_proj = None
        if cl is not None:
            pkey = (cl.source_project, cl.source_project_abs)
            if pkey not in proj_path_cache:
                proj_path_cache[pkey] = cl.resolve_project_path(base_dir=base_dir)
            src_proj = proj_path_cache[pkey]
        cached = cache.get(src_path, src_proj) if src_path else None
        if not cached:
            if seg_bins > 0:
                out_peaks[b0:b1] = [0.05] * seg_bins
            continue

        found_audio_peaks = True
        if seg_bins <= 0:
            continue
        src_peaks, pps = cached
        n_src = len(src_peaks)
        st = max(0.0, float(seg.get("start", 0.0) or 0.0))
        en = max(st + 0.01, float(seg.get("end", st + 0.01) or (st + 0.01)))
        i0 = max(0, min(n_src - 1, int(round(st * pps))))
        i1 = max(i0 + 1, min(n_src, int(round(en * pps))))
        sub = src_peaks[i0:i1]
        out_peaks[b0:b1] = _resample_peaks(sub, seg_bins)

    if has_any_audio and not found_audio_peaks:
        return None

    try:
        from waveform_envelope import WaveformEnvelope, build_waveform_pyramid

        envelope: List[float] = WaveformEnvelope(
            out_peaks,
            levels=build_waveform_pyramid(out_peaks),
            points_per_second=bins_total / total_dur,
        )
    except Exception:
        envelope = out_peaks

    return (envelope, offsets)


__all__ = [
    "SourcePeakCache",
    "slice_assembly_peaks_from_sources",
]
