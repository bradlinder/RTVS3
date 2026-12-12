"""assembly/preview_renderer.py — Background FFmpeg Stitched Audio Preview Worker.

Renders playable audio clips from an AssemblyProject into a uniform 44.1 kHz
stereo PCM WAV using alternating temporary filenames (`preview_a.wav` /
`preview_b.wav`) so Windows `QMediaPlayer` file locks never block re-renders.
Strictly headless worker layer: zero Qt GUI widget imports.
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import tempfile
import threading
import wave
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QThread, Signal

from .model import AssemblyClip

DEFAULT_PREVIEW_SAMPLE_RATE = 44100
DEFAULT_PREVIEW_CHANNELS = 2
_MIN_CLIP_DURATION = 0.02
PREVIEW_WAVEFORM_PEAKS_PER_SEC = 160
PREVIEW_WAVEFORM_MIN_BINS = 1200
PREVIEW_WAVEFORM_MAX_BINS = 80000


def recommended_preview_peak_bins(
    duration_sec: float,
    peaks_per_sec: int = PREVIEW_WAVEFORM_PEAKS_PER_SEC,
) -> int:
    """Return a duration-scaled waveform bin count (clamped safely)."""
    dur = max(0.1, float(duration_sec or 0.0))
    pps = max(32, min(400, int(peaks_per_sec or PREVIEW_WAVEFORM_PEAKS_PER_SEC)))
    return max(
        PREVIEW_WAVEFORM_MIN_BINS,
        min(PREVIEW_WAVEFORM_MAX_BINS, int(round(dur * pps))),
    )


def resolve_playable_preview_segments(
    clips: Sequence[AssemblyClip],
    base_dir: Optional[Path] = None,
    *,
    include_narration_silence: bool = False,
    narration_wpm: int = 150,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Resolve playable audio clips into FFmpeg segment descriptors and timeline offsets.

    Returns `(segments, clip_offsets)` where each offset entry maps `clip_id`
    to its `[timeline_start, timeline_end]` inside the stitched preview WAV.
    Unrecorded Narration placeholders are skipped by default unless
    `include_narration_silence=True` (used when flattening to a Standard Project).
    """
    segments: List[Dict[str, Any]] = []
    offsets: List[Dict[str, Any]] = []
    cursor = 0.0
    resolved_audio_cache: Dict[tuple, Optional[Path]] = {}

    for clip in clips:
        if bool(getattr(clip, "is_soft_cut", False)):
            continue
        is_muted_audio = bool(clip.is_audio and getattr(clip, "is_muted", False))
        if clip.is_silence or is_muted_audio or (include_narration_silence and getattr(clip, "is_narration_placeholder", False)):
            dur_s = clip.duration(narration_wpm=narration_wpm) if getattr(clip, "is_narration_placeholder", False) else clip.duration()
            if dur_s < _MIN_CLIP_DURATION:
                continue
            is_narr = bool(getattr(clip, "is_narration_placeholder", False))
            segments.append(
                {
                    "clip_id": clip.id,
                    "is_silence": True,
                    "is_muted": is_muted_audio,
                    "is_narration_placeholder": is_narr,
                    "path": None,
                    "start": 0.0,
                    "end": round(dur_s, 4),
                    "duration": round(dur_s, 4),
                }
            )
            offsets.append(
                {
                    "clip_id": clip.id,
                    "is_silence": True,
                    "is_muted": is_muted_audio,
                    "is_narration_placeholder": is_narr,
                    "timeline_start": round(cursor, 4),
                    "timeline_end": round(cursor + dur_s, 4),
                }
            )
            cursor += dur_s
            continue
        if not clip.is_audio:
            continue
        cache_key = (clip.source_audio, clip.source_audio_abs)
        if cache_key not in resolved_audio_cache:
            resolved_audio_cache[cache_key] = clip.resolve_audio_path(base_dir=base_dir)
        resolved = resolved_audio_cache[cache_key]
        if resolved is None:
            continue
        start_s = clip.effective_start
        end_s = clip.effective_end
        dur_s = end_s - start_s
        if dur_s < _MIN_CLIP_DURATION:
            continue
        segments.append(
            {
                "clip_id": clip.id,
                "path": resolved,
                "start": round(start_s, 4),
                "end": round(end_s, 4),
                "duration": round(dur_s, 4),
                "fade_in": round(max(0.0, float(getattr(clip, "fade_in", 0.0) or 0.0)), 4),
                "fade_out": round(max(0.0, float(getattr(clip, "fade_out", 0.0) or 0.0)), 4),
                "fade_curve": str(getattr(clip, "fade_curve", "linear") or "linear"),
            }
        )
        offsets.append(
            {
                "clip_id": clip.id,
                "timeline_start": round(cursor, 4),
                "timeline_end": round(cursor + dur_s, 4),
            }
        )
        cursor += dur_s

    return (segments, offsets)


def build_preview_ffmpeg_command(
    segments: Sequence[Dict[str, Any]],
    output_wav: Path,
    ffmpeg_exe: str = "ffmpeg",
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
    fade_ms: int = 15,
    room_tone: Optional[Dict[str, Any]] = None,
    per_file_gain_db: Optional[Dict[str, float]] = None,
) -> List[str]:
    """Build a safe list-vector FFmpeg command that normalizes and concatenates clips and silence."""
    if not segments:
        raise ValueError("No playable audio segments to render.")

    from .audio_polish import build_room_tone_ffmpeg_filter, normalize_source_key

    channel_layout = "mono" if int(channels) <= 1 else "stereo"
    sr = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
    gain_lookup = {str(k).lower(): float(v) for k, v in (per_file_gain_db or {}).items()}
    has_silence = any(seg.get("is_silence") for seg in segments)
    rt_path_str: Optional[str] = None
    if has_silence and isinstance(room_tone, dict) and room_tone.get("path"):
        rt_p = Path(str(room_tone["path"])).expanduser()
        if rt_p.is_file():
            rt_path_str = str(rt_p.resolve())

    # Deduplicate unique input files so long assemblies don't open redundant file handles
    unique_files: List[str] = []
    file_to_idx: Dict[str, int] = {}
    for seg in segments:
        if seg.get("is_silence"):
            continue
        path_str = str(Path(seg["path"]).resolve())
        if path_str not in file_to_idx:
            file_to_idx[path_str] = len(unique_files)
            unique_files.append(path_str)
    if rt_path_str and rt_path_str not in file_to_idx:
        file_to_idx[rt_path_str] = len(unique_files)
        unique_files.append(rt_path_str)

    cmd: List[str] = [str(ffmpeg_exe), "-hide_banner", "-loglevel", "error", "-y"]
    for path_str in unique_files:
        cmd.extend(["-i", path_str])

    filter_parts: List[str] = []
    concat_labels: List[str] = []
    for idx, seg in enumerate(segments):
        lbl = f"a{idx}"
        if seg.get("is_silence"):
            seg_dur = max(_MIN_CLIP_DURATION, float(seg.get("duration", seg.get("end", 0.5)) or 0.5))
            if rt_path_str is not None and isinstance(room_tone, dict):
                filter_parts.append(
                    build_room_tone_ffmpeg_filter(
                        file_to_idx[rt_path_str],
                        float(room_tone.get("start", 0.0) or 0.0),
                        float(room_tone.get("end", 1.0) or 1.0),
                        seg_dur,
                        sample_rate=sr,
                        channels=channels,
                        fade_ms=fade_ms,
                        out_label=lbl,
                    )
                )
            else:
                filter_parts.append(
                    f"anullsrc=r={sr}:cl={channel_layout},atrim=0:{seg_dur:.4f},"
                    f"asetpts=PTS-STARTPTS,aformat=sample_fmts=s16:channel_layouts={channel_layout}[{lbl}]"
                )
            concat_labels.append(f"[{lbl}]")
            continue
        path_str = str(Path(seg["path"]).resolve())
        in_idx = file_to_idx[path_str]
        st = max(0.0, float(seg["start"]))
        en = max(st + _MIN_CLIP_DURATION, float(seg["end"]))
        seg_dur = max(_MIN_CLIP_DURATION, en - st)
        fade_s_req = max(0.0, min(0.1, float(fade_ms or 0) / 1000.0))
        micro_sec = min(fade_s_req, seg_dur / 3.0) if (fade_s_req > 0.0 and seg_dur >= 0.05) else 0.0
        clip_fi = max(0.0, float(seg.get("fade_in", 0.0) or 0.0))
        clip_fo = max(0.0, float(seg.get("fade_out", 0.0) or 0.0))
        eff_fi = min(seg_dur, max(micro_sec, clip_fi))
        eff_fo = min(max(0.0, seg_dur - eff_fi), max(micro_sec, clip_fo))
        curve_map = {"linear": "tri", "exponential": "exp", "logarithmic": "log", "s_curve": "qsin"}
        c_param = curve_map.get(str(seg.get("fade_curve", "linear") or "linear").lower(), "tri")
        fade_filters = []
        if eff_fi > 0.0:
            fi_curve = f":curve={c_param}" if clip_fi > 0.0 else ""
            fade_filters.append(f"afade=t=in:st=0:d={eff_fi:.4f}{fi_curve}")
        if eff_fo > 0.0:
            fo_curve = f":curve={c_param}" if clip_fo > 0.0 else ""
            fade_filters.append(f"afade=t=out:st={max(0.0, seg_dur - eff_fo):.4f}:d={eff_fo:.4f}{fo_curve}")
        fade_chain = ("," + ",".join(fade_filters)) if fade_filters else ""
        g_db = gain_lookup.get(normalize_source_key(path_str), 0.0)
        vol_chain = f",volume={g_db:+.2f}dB" if abs(g_db) >= 0.1 else ""
        filter_parts.append(
            f"[{in_idx}:a]atrim=start={st:.4f}:end={en:.4f},"
            f"asetpts=PTS-STARTPTS,"
            f"aresample={sr},"
            f"aformat=sample_fmts=s16:channel_layouts={channel_layout}{vol_chain}{fade_chain}[{lbl}]"
        )
        concat_labels.append(f"[{lbl}]")

    if len(concat_labels) == 1:
        out_label = "a0"
    else:
        filter_parts.append(f"{''.join(concat_labels)}concat=n={len(concat_labels)}:v=0:a=1[outa]")
        out_label = "outa"

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            f"[{out_label}]",
            "-vn",
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(sr),
            "-ac",
            str(1 if channel_layout == "mono" else 2),
            str(Path(output_wav).resolve()),
        ]
    )
    return cmd


class AssemblyPreviewSession:
    """Manages alternating temp WAV outputs (`preview_a.wav` / `preview_b.wav`) and per-clip PCM cache."""

    def __init__(
        self,
        temp_root: Optional[Path] = None,
        max_cache_entries: int = 64,
        max_cache_bytes: int = 128 * 1024 * 1024,
    ):
        if temp_root is not None:
            self._dir = Path(temp_root).expanduser().resolve()
            self._dir.mkdir(parents=True, exist_ok=True)
            self._owns_dir = False
        else:
            self._dir = Path(tempfile.mkdtemp(prefix="rtvs_assembly_preview_")).resolve()
            self._owns_dir = True
        self._toggle = 0
        self._max_cache_entries = max(4, int(max_cache_entries))
        self._max_cache_bytes = max(4 * 1024 * 1024, int(max_cache_bytes))
        self._pcm_cache: "OrderedDict[tuple, bytes]" = OrderedDict()
        self._pcm_cache_bytes: int = 0
        self._cache_lock = threading.Lock()

    @property
    def directory(self) -> Path:
        return self._dir

    def next_output_path(self) -> Path:
        """Return the alternating temp WAV path for the next preview render."""
        self._dir.mkdir(parents=True, exist_ok=True)
        filename = "preview_a.wav" if self._toggle % 2 == 0 else "preview_b.wav"
        self._toggle += 1
        return self._dir / filename

    def get_cached_pcm(self, key: tuple) -> Optional[bytes]:
        with self._cache_lock:
            data = self._pcm_cache.get(key)
            if data is not None:
                self._pcm_cache.move_to_end(key)
            return data

    def put_cached_pcm(self, key: tuple, data: bytes) -> None:
        if not data or len(data) > self._max_cache_bytes:
            return
        with self._cache_lock:
            old = self._pcm_cache.pop(key, None)
            if old is not None:
                self._pcm_cache_bytes -= len(old)
            self._pcm_cache[key] = data
            self._pcm_cache_bytes += len(data)
            while (
                len(self._pcm_cache) > self._max_cache_entries
                or self._pcm_cache_bytes > self._max_cache_bytes
            ) and self._pcm_cache:
                _, evicted = self._pcm_cache.popitem(last=False)
                self._pcm_cache_bytes -= len(evicted)

    def clear_cache(self) -> None:
        with self._cache_lock:
            self._pcm_cache.clear()
            self._pcm_cache_bytes = 0

    def cleanup(self) -> None:
        """Remove temporary preview WAV files, PCM cache, and owned session directory."""
        self.clear_cache()
        try:
            if self._owns_dir and self._dir.exists():
                shutil.rmtree(self._dir, ignore_errors=True)
            elif self._dir.exists():
                for name in ("preview_a.wav", "preview_b.wav"):
                    p = self._dir / name
                    if p.exists():
                        try:
                            p.unlink()
                        except OSError:
                            pass
        except Exception:
            pass


def decode_segment_to_pcm16(
    segment: Dict[str, Any],
    *,
    ffmpeg_exe: str = "ffmpeg",
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
    fade_ms: int = 15,
    on_proc_created=None,
) -> Optional[bytes]:
    """Fast-seek decode a single clip segment into uniform 16-bit PCM bytes via FFmpeg pipe."""
    path_str = str(Path(segment["path"]).resolve())
    st = max(0.0, float(segment["start"]))
    en = max(st + _MIN_CLIP_DURATION, float(segment["end"]))
    seg_dur = max(_MIN_CLIP_DURATION, en - st)
    sr = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
    ch = 1 if int(channels or 2) <= 1 else 2
    layout = "mono" if ch == 1 else "stereo"

    # Fast input-side seek slightly before `st`, then sample-accurate `atrim`
    pre_seek = max(0.0, st - 0.25)
    trim_off = st - pre_seek
    read_dur = seg_dur + 0.50

    fade_s_req = max(0.0, min(0.1, float(fade_ms or 0) / 1000.0))
    fade_sec = min(fade_s_req, seg_dur / 3.0) if (fade_s_req > 0.0 and seg_dur >= 0.05) else 0.0
    fade_chain = (
        f",afade=t=in:st=0:d={fade_sec:.4f},afade=t=out:st={max(0.0, seg_dur - fade_sec):.4f}:d={fade_sec:.4f}"
        if fade_sec > 0.0
        else ""
    )
    af_str = (
        f"atrim=start={trim_off:.4f}:end={trim_off + seg_dur:.4f},"
        f"asetpts=PTS-STARTPTS,"
        f"aresample={sr},"
        f"aformat=sample_fmts=s16:channel_layouts={layout}{fade_chain}"
    )

    cmd = [
        str(ffmpeg_exe or "ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{pre_seek:.4f}",
        "-t",
        f"{read_dur:.4f}",
        "-i",
        path_str,
        "-vn",
        "-af",
        af_str,
        "-f",
        "s16le",
        "-ar",
        str(sr),
        "-ac",
        str(ch),
        "pipe:1",
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=creationflags,
    )
    if callable(on_proc_created):
        on_proc_created(proc)
    stdout_bytes, _ = proc.communicate()
    if proc.returncode != 0 or not stdout_bytes:
        return None
    frame_bytes = 2 * ch
    usable = (len(stdout_bytes) // frame_bytes) * frame_bytes
    return stdout_bytes[:usable] if usable > 0 else None


def _pcm16_bytes_to_peaks(raw: bytes, n_channels: int, bins: int) -> List[float]:
    """Convert raw 16-bit signed little-endian PCM bytes into normalized `[0.0..1.0]` peaks."""
    bins = max(1, int(bins))
    n_ch = max(1, int(n_channels or 1))
    frame_bytes = 2 * n_ch
    usable = (len(raw) // frame_bytes) * frame_bytes
    if usable <= 0:
        return [0.0] * bins

    try:
        import numpy as np

        samples = np.frombuffer(raw[:usable], dtype="<i2")
        if n_ch > 1:
            samples = samples.reshape(-1, n_ch)
            mono_abs = np.abs(samples.astype(np.int32)).max(axis=1)
        else:
            mono_abs = np.abs(samples.astype(np.int32))
        n_frames = int(mono_abs.shape[0])
        if n_frames <= 0:
            return [0.0] * bins
        if bins >= n_frames:
            idx = (np.arange(bins, dtype=np.float64) * n_frames / bins).astype(np.int64)
            idx = np.clip(idx, 0, n_frames - 1)
            return np.clip(mono_abs[idx] / 32768.0, 0.0, 1.0).tolist()
        edges = np.linspace(0, n_frames, bins + 1, dtype=np.int64)
        starts = edges[:-1]
        peaks_arr = np.maximum.reduceat(mono_abs, starts)
        return np.clip(peaks_arr / 32768.0, 0.0, 1.0).tolist()
    except Exception:
        n_samp = usable // 2
        vals = struct.unpack(f"<{n_samp}h", raw[:usable])
        n_frames = n_samp // n_ch
        if n_frames <= 0:
            return [0.0] * bins
        peaks: List[float] = []
        for i in range(bins):
            s_f = int(i * n_frames / bins)
            e_f = max(s_f + 1, int((i + 1) * n_frames / bins))
            s_i = s_f * n_ch
            e_i = min(n_samp, e_f * n_ch)
            if e_i <= s_i:
                peaks.append(0.0)
            else:
                peaks.append(min(1.0, max(abs(v) for v in vals[s_i:e_i]) / 32768.0))
        return peaks


def compute_wav_peaks(wav_path: Path, num_bins: Optional[int] = None) -> List[float]:
    """Read a 16-bit PCM WAV file into normalized `[0.0..1.0]` peak amplitudes."""
    fallback_bins = max(32, int(num_bins)) if num_bins is not None else PREVIEW_WAVEFORM_MIN_BINS
    p = Path(wav_path)
    if not p.exists():
        return [0.0] * fallback_bins
    try:
        with wave.open(str(p), "rb") as wf:
            n_frames = wf.getnframes()
            n_ch = max(1, wf.getnchannels())
            samp_w = wf.getsampwidth()
            framerate = max(1, wf.getframerate())
            if n_frames <= 0 or samp_w != 2:
                return [0.0] * fallback_bins
            if num_bins is None:
                bins = max(32, min(n_frames, recommended_preview_peak_bins(n_frames / float(framerate))))
            else:
                bins = max(32, int(num_bins))

            total_bytes = n_frames * n_ch * 2
            if total_bytes <= 64 * 1024 * 1024:
                raw = wf.readframes(n_frames)
                return _pcm16_bytes_to_peaks(raw, n_ch, bins)

            # Chunked read for very large WAVs (>64 MB)
            peaks: List[float] = []
            for i in range(bins):
                s_frame = int(i * n_frames / bins)
                e_frame = max(s_frame + 1, int((i + 1) * n_frames / bins))
                raw = wf.readframes(e_frame - s_frame)
                if not raw:
                    peaks.append(0.0)
                    continue
                n_samp = len(raw) // 2
                vals = struct.unpack(f"<{n_samp}h", raw[: n_samp * 2])
                peaks.append(min(1.0, max(abs(v) for v in vals) / 32768.0))
            return peaks
    except Exception:
        return [0.0] * fallback_bins


class AssemblyPreviewRenderWorker(QThread):
    """Background QThread that runs FFmpeg to stitch an Assembly preview WAV."""

    render_finished = Signal(int, str, list, list)
    render_failed = Signal(int, str)

    def __init__(
        self,
        *,
        token: int,
        segments: Sequence[Dict[str, Any]],
        clip_offsets: Sequence[Dict[str, Any]],
        output_wav: Path,
        ffmpeg_exe: str,
        session: Optional[AssemblyPreviewSession] = None,
        fade_ms: int = 15,
        peaks_per_sec: int = PREVIEW_WAVEFORM_PEAKS_PER_SEC,
        parent=None,
    ):
        super().__init__(parent)
        self.token = int(token)
        self.segments = [dict(s) for s in segments]
        self.clip_offsets = [dict(o) for o in clip_offsets]
        self.output_wav = Path(output_wav).resolve()
        self.ffmpeg_exe = str(ffmpeg_exe or "ffmpeg")
        self.session = session
        self.fade_ms = max(0, min(100, int(fade_ms if fade_ms is not None else 15)))
        self.peaks_per_sec = max(32, min(400, int(peaks_per_sec or PREVIEW_WAVEFORM_PEAKS_PER_SEC)))
        self._cancelled = False
        self._proc: Optional[subprocess.Popen] = None

    def cancel(self) -> None:
        self._cancelled = True
        proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass

    def _run_cached_pcm_stitch(self) -> Optional[List[float]]:
        """Stitch clips using per-clip fast-seek PCM cache; returns peaks or None to fallback."""
        sr = DEFAULT_PREVIEW_SAMPLE_RATE
        ch = DEFAULT_PREVIEW_CHANNELS
        chunks: List[bytes] = []
        for seg in self.segments:
            if self._cancelled:
                return None
            if seg.get("is_silence"):
                dur_s = max(_MIN_CLIP_DURATION, float(seg.get("duration", seg.get("end", 0.5)) or 0.5))
                n_frames_sil = max(1, int(round(dur_s * sr)))
                chunks.append(b"\x00" * (n_frames_sil * 2 * ch))
                continue
            p_str = str(Path(seg["path"]).resolve())
            st = round(max(0.0, float(seg["start"])), 4)
            en = round(max(st + _MIN_CLIP_DURATION, float(seg["end"])), 4)
            cache_key = (p_str, st, en, self.fade_ms, sr, ch)
            pcm = self.session.get_cached_pcm(cache_key) if self.session is not None else None
            if pcm is None:
                pcm = decode_segment_to_pcm16(
                    seg,
                    ffmpeg_exe=self.ffmpeg_exe,
                    sample_rate=sr,
                    channels=ch,
                    fade_ms=self.fade_ms,
                    on_proc_created=lambda p: setattr(self, "_proc", p),
                )
                self._proc = None
                if self._cancelled:
                    return None
                if pcm is None:
                    return None
                if self.session is not None:
                    self.session.put_cached_pcm(cache_key, pcm)
            chunks.append(pcm)

        if self._cancelled or not chunks:
            return None

        combined = b"".join(chunks)
        self.output_wav.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(self.output_wav), "wb") as wf:
            wf.setnchannels(ch)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(combined)

        n_frames = len(combined) // (2 * ch)
        dur_sec = n_frames / float(sr) if n_frames > 0 else 0.1
        bins = max(32, min(n_frames, recommended_preview_peak_bins(dur_sec, peaks_per_sec=self.peaks_per_sec))) if n_frames > 0 else PREVIEW_WAVEFORM_MIN_BINS
        return _pcm16_bytes_to_peaks(combined, ch, bins)

    def run(self) -> None:
        if self._cancelled:
            return
        if not self.segments:
            self.render_finished.emit(self.token, "", [], [])
            return

        # Fast path: per-clip fast-seek PCM cache + in-memory stitching
        if self.session is not None:
            try:
                fast_peaks = self._run_cached_pcm_stitch()
                if self._cancelled:
                    return
                if fast_peaks is not None and self.output_wav.exists():
                    self.render_finished.emit(self.token, str(self.output_wav), self.clip_offsets, fast_peaks)
                    return
            except FileNotFoundError:
                self.render_failed.emit(self.token, "FFmpeg executable not found.")
                return
            except Exception:
                if self._cancelled:
                    return

        try:
            cmd = build_preview_ffmpeg_command(
                self.segments,
                output_wav=self.output_wav,
                ffmpeg_exe=self.ffmpeg_exe,
                fade_ms=self.fade_ms,
            )
        except Exception as exc:
            self.render_failed.emit(self.token, str(exc))
            return

        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=creationflags,
            )
            _, stderr_bytes = self._proc.communicate()
            rc = self._proc.returncode
            self._proc = None
            if self._cancelled:
                return
            if rc != 0 or not self.output_wav.exists():
                err_txt = (stderr_bytes or b"").decode("utf-8", errors="ignore").strip()
                self.render_failed.emit(
                    self.token,
                    err_txt or f"FFmpeg exited with status {rc}.",
                )
                return
            peaks = compute_wav_peaks(self.output_wav)
            self.render_finished.emit(self.token, str(self.output_wav), self.clip_offsets, peaks)
        except FileNotFoundError:
            self.render_failed.emit(self.token, "FFmpeg executable not found.")
        except Exception as exc:
            if not self._cancelled:
                self.render_failed.emit(self.token, str(exc))


def extract_clip_waveform_peaks(
    audio_path: Path,
    window_start: float,
    window_end: float,
    ffmpeg_exe: str = "ffmpeg",
    num_bins: int = 320,
) -> List[float]:
    """Decode a short audio window via FFmpeg into normalized `[0.0..1.0]` peak amplitudes."""
    ws = max(0.0, float(window_start or 0.0))
    dur = max(0.05, float(window_end or ws) - ws)
    bins = max(32, int(num_bins or 320))
    cmd = [
        str(ffmpeg_exe or "ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{ws:.4f}",
        "-t",
        f"{dur:.4f}",
        "-i",
        str(Path(audio_path).resolve()),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "8000",
        "-f",
        "s16le",
        "pipe:1",
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
    try:
        res = subprocess.run(cmd, capture_output=True, creationflags=creationflags, timeout=15)
        raw = res.stdout or b""
    except Exception:
        return [0.0] * bins

    if len(raw) < 2:
        return [0.0] * bins
    return _pcm16_bytes_to_peaks(raw, 1, bins)
