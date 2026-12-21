"""assembly/streaming_player.py — On-Demand Streaming PCM Playback Engine for Story Builder.

Provides instant, zero-stitch playback for Story Builder timelines of any length
(from 5-second clips to 60+ minute full transcripts) using a virtual `QIODevice`
fed by on-demand FFmpeg window decoding + `QAudioSink`:
  - Decodes only the active playback window (~2.5 s chunks) via fast input-side `-ss`
  - Applies smooth 10-15 ms in-memory micro-fades at clip boundaries
  - Synthesizes silence blocks on the fly with zero subprocess overhead
  - Supports variable playback speed (0.5x-2.0x+) via FFmpeg `atempo`
  - Computes "Play Around Edit" pre/post-roll audition windows
  - Automatically falls back to the stitched-WAV `QMediaPlayer` engine if no audio
    output device is available or if `QAudioSink` reports a driver error.

Strictly headless audio/worker layer: zero Qt GUI widget imports.
"""
from __future__ import annotations

import math
import os
import struct
import subprocess
import threading
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QIODevice, QObject, QTimer, Signal

from .audio_polish import (
    apply_gain_db_pcm16,
    normalize_source_key,
    synthesize_room_tone_loop_pcm16,
)
from .preview_renderer import (
    DEFAULT_PREVIEW_CHANNELS,
    DEFAULT_PREVIEW_SAMPLE_RATE,
    AssemblyPreviewSession,
)

STREAM_INITIAL_CHUNK_DURATION_SEC = 0.5
STREAM_CHUNK_DURATION_SEC = 2.5
STREAM_PREFETCH_AHEAD_BYTES = DEFAULT_PREVIEW_SAMPLE_RATE * DEFAULT_PREVIEW_CHANNELS * 2 * 6  # ~6s
DEFAULT_EDIT_AUDITION_PREROLL_SEC = 1.75
DEFAULT_EDIT_AUDITION_POSTROLL_SEC = 1.75


# ---------------------------------------------------------------------------
# Pure DSP & Timing Helpers (100% Headless / Unit-Testable)
# ---------------------------------------------------------------------------
def build_atempo_filter_chain(speed: float) -> str:
    """Return an FFmpeg `atempo` filter chain for `speed` (empty string if ~1.0x).

    FFmpeg's `atempo` filter accepts `[0.5, 2.0]` per stage; values outside that
    range are decomposed into chained stages automatically.
    """
    try:
        rate = max(0.25, min(3.0, float(speed or 1.0)))
    except (TypeError, ValueError):
        return ""
    if abs(rate - 1.0) < 1e-3:
        return ""

    stages: List[str] = []
    rem = rate
    while rem > 2.0 + 1e-6:
        stages.append("atempo=2.0")
        rem /= 2.0
    while rem < 0.5 - 1e-6:
        stages.append("atempo=0.5")
        rem /= 0.5
    if abs(rem - 1.0) >= 1e-3:
        stages.append(f"atempo={rem:.4f}")
    return ",".join(stages)


def synthesize_silence_pcm16(
    duration_sec: float,
    *,
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
) -> bytes:
    """Generate exact frame-aligned 16-bit PCM silence bytes for `duration_sec`."""
    dur = max(0.0, float(duration_sec or 0.0))
    sr = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
    ch = 1 if int(channels or 2) <= 1 else 2
    n_frames = int(round(dur * sr))
    if n_frames <= 0:
        return b""
    return b"\x00" * (n_frames * ch * 2)


def apply_boundary_fades_pcm16(
    pcm: bytes,
    *,
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
    fade_in_ms: int = 12,
    fade_out_ms: int = 12,
) -> bytes:
    """Apply smooth in-memory leading/trailing micro-fades to s16le PCM bytes."""
    if not pcm:
        return b""
    sr = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
    ch = 1 if int(channels or 2) <= 1 else 2
    frame_bytes = 2 * ch
    usable = (len(pcm) // frame_bytes) * frame_bytes
    if usable <= 0:
        return b""

    fi_ms = max(0, min(100, int(fade_in_ms or 0)))
    fo_ms = max(0, min(100, int(fade_out_ms or 0)))
    if fi_ms == 0 and fo_ms == 0:
        return pcm[:usable]

    n_frames = usable // frame_bytes
    max_fade_frames = max(0, n_frames // 3)
    in_frames = min(max_fade_frames, int(round((fi_ms / 1000.0) * sr)))
    out_frames = min(max_fade_frames, int(round((fo_ms / 1000.0) * sr)))
    if in_frames <= 0 and out_frames <= 0:
        return pcm[:usable]

    try:
        import numpy as np

        arr = np.frombuffer(pcm[:usable], dtype="<i2").astype(np.float32).reshape(-1, ch).copy()
        if in_frames > 0:
            t_in = np.linspace(0.0, 0.5 * math.pi, in_frames, endpoint=False, dtype=np.float32)
            ramp_in = np.sin(t_in)[:, None]
            arr[:in_frames] *= ramp_in
        if out_frames > 0:
            t_out = np.linspace(0.0, 0.5 * math.pi, out_frames, endpoint=False, dtype=np.float32)
            ramp_out = np.cos(t_out)[:, None]
            arr[-out_frames:] *= ramp_out
        return np.clip(np.rint(arr), -32768, 32767).astype("<i2").tobytes()
    except Exception:
        n_samp = usable // 2
        vals = list(struct.unpack(f"<{n_samp}h", pcm[:usable]))
        if in_frames > 0:
            for f in range(in_frames):
                gain = math.sin((f / float(in_frames)) * 0.5 * math.pi)
                base = f * ch
                for c_i in range(ch):
                    vals[base + c_i] = int(round(vals[base + c_i] * gain))
        if out_frames > 0:
            start_f = n_frames - out_frames
            for i in range(out_frames):
                gain = math.cos((i / float(out_frames)) * 0.5 * math.pi)
                base = (start_f + i) * ch
                for c_i in range(ch):
                    vals[base + c_i] = int(round(vals[base + c_i] * gain))
        return struct.pack(f"<{n_samp}h", *vals)


def apply_clip_fade_envelope_pcm16(
    pcm: bytes,
    *,
    chunk_start_sec: float,
    chunk_end_sec: float,
    seg_dur: float,
    fade_in_sec: float = 0.0,
    fade_out_sec: float = 0.0,
    fade_curve: str = "linear",
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
) -> bytes:
    """Apply an arbitrary-length per-clip fade-in/fade-out envelope across a streaming PCM chunk."""
    if not pcm or (fade_in_sec <= 0.0 and fade_out_sec <= 0.0):
        return pcm
    ch = 1 if int(channels or 2) <= 1 else 2
    frame_bytes = 2 * ch
    usable = (len(pcm) // frame_bytes) * frame_bytes
    if usable <= 0:
        return b""

    dur = max(0.001, float(seg_dur))
    fin = min(dur, max(0.0, float(fade_in_sec or 0.0)))
    fout = min(max(0.0, dur - fin), max(0.0, float(fade_out_sec or 0.0)))
    c_start = max(0.0, float(chunk_start_sec))
    c_end = max(c_start, float(chunk_end_sec))

    # Fast skip if this chunk doesn't intersect either fade region
    in_fade_in = fin > 0.0 and c_start < fin
    in_fade_out = fout > 0.0 and c_end > (dur - fout)
    if not in_fade_in and not in_fade_out:
        return pcm[:usable]

    n_frames = usable // frame_bytes
    curve = str(fade_curve or "linear").strip().lower()
    try:
        import numpy as np

        arr = np.frombuffer(pcm[:usable], dtype="<i2").astype(np.float32).reshape(-1, ch).copy()
        times = np.linspace(c_start, c_end, n_frames, endpoint=False, dtype=np.float32)
        env = np.ones(n_frames, dtype=np.float32)

        def _curve_gain(u: "np.ndarray") -> "np.ndarray":
            u_c = np.clip(u, 0.0, 1.0)
            if curve == "exponential":
                return u_c * u_c
            if curve == "logarithmic":
                return np.sqrt(u_c)
            if curve == "s_curve":
                return 0.5 * (1.0 - np.cos(np.pi * u_c))
            return u_c

        if in_fade_in:
            mask_in = times < fin
            if np.any(mask_in):
                env[mask_in] = np.minimum(env[mask_in], _curve_gain(times[mask_in] / fin))
        if in_fade_out:
            fo_start = dur - fout
            mask_out = times > fo_start
            if np.any(mask_out):
                u_out = (times[mask_out] - fo_start) / fout
                env[mask_out] = np.minimum(env[mask_out], _curve_gain(1.0 - u_out))

        arr *= env[:, None]
        return np.clip(np.rint(arr), -32768, 32767).astype("<i2").tobytes()
    except Exception:
        return pcm[:usable]


def compute_play_around_edit_window(
    anchor_sec: float,
    total_duration: float,
    *,
    preroll_sec: float = DEFAULT_EDIT_AUDITION_PREROLL_SEC,
    postroll_sec: float = DEFAULT_EDIT_AUDITION_POSTROLL_SEC,
) -> Tuple[float, float]:
    """Compute `[start_sec, end_sec]` audition bounds centered around an edit boundary or cursor."""
    dur = max(0.0, float(total_duration or 0.0))
    if dur <= 0.0:
        return (0.0, 0.0)
    anc = max(0.0, min(dur, float(anchor_sec or 0.0)))
    pre = max(0.25, float(preroll_sec or DEFAULT_EDIT_AUDITION_PREROLL_SEC))
    post = max(0.25, float(postroll_sec or DEFAULT_EDIT_AUDITION_POSTROLL_SEC))
    start_s = max(0.0, anc - pre)
    end_s = min(dur, anc + post)
    if end_s <= start_s + 0.05:
        start_s = max(0.0, dur - min(dur, pre + post))
        end_s = dur
    return (round(start_s, 4), round(end_s, 4))


def decode_window_slice_pcm16(
    segment: Dict[str, Any],
    slice_offset_in_seg: float,
    slice_duration: float,
    *,
    ffmpeg_exe: str = "ffmpeg",
    sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
    channels: int = DEFAULT_PREVIEW_CHANNELS,
    speed: float = 1.0,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
    room_tone_pcm: Optional[bytes] = None,
    gain_db: float = 0.0,
    on_proc_created=None,
) -> bytes:
    """Decode only `[seg.start + slice_offset, seg.start + slice_offset + slice_duration]` into s16le PCM."""
    sr = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
    ch = 1 if int(channels or 2) <= 1 else 2
    rate = max(0.25, min(3.0, float(speed or 1.0)))
    dur = max(0.01, float(slice_duration or 0.0))

    if segment.get("is_silence") or not segment.get("path"):
        if room_tone_pcm:
            return synthesize_room_tone_loop_pcm16(
                room_tone_pcm,
                dur / rate,
                sample_rate=sr,
                channels=ch,
            )
        return synthesize_silence_pcm16(dur / rate, sample_rate=sr, channels=ch)

    path_str = str(Path(segment["path"]).resolve())
    st = max(0.0, float(segment["start"]) + max(0.0, float(slice_offset_in_seg or 0.0)))
    layout = "mono" if ch == 1 else "stereo"

    if st < 15.0:
        # Exact decode from 0.0 for near-start offsets (e.g. intro silence trims)
        # so compressed VBR MP3/M4A files align sample-for-sample with sequential .peaks.
        pre_seek = 0.0
        trim_off = st
        read_dur = st + dur + 0.45
    else:
        pre_seek = max(0.0, st - 1.0)
        trim_off = st - pre_seek
        read_dur = trim_off + dur + 0.45

    atempo_str = build_atempo_filter_chain(rate)
    af_parts = [
        "asetpts=PTS-STARTPTS",
        f"atrim=start={trim_off:.4f}:end={trim_off + dur:.4f}",
        "asetpts=PTS-STARTPTS",
    ]
    if atempo_str:
        af_parts.append(atempo_str)
    af_parts.append(f"aresample={sr}")
    af_parts.append(f"aformat=sample_fmts=s16:channel_layouts={layout}")

    cmd = [
        str(ffmpeg_exe or "ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
    ]
    if pre_seek > 0.0:
        cmd.extend(["-ss", f"{pre_seek:.4f}"])
    cmd.extend([
        "-t",
        f"{read_dur:.4f}",
        "-i",
        path_str,
        "-vn",
        "-af",
        ",".join(af_parts),
        "-f",
        "s16le",
        "-ar",
        str(sr),
        "-ac",
        str(ch),
        "pipe:1",
    ])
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
        return b""

    frame_bytes = 2 * ch
    usable = (len(stdout_bytes) // frame_bytes) * frame_bytes
    if usable <= 0:
        return b""
    pcm = stdout_bytes[:usable]
    if abs(float(gain_db or 0.0)) >= 0.05:
        pcm = apply_gain_db_pcm16(pcm, float(gain_db))
    if fade_in_ms > 0 or fade_out_ms > 0:
        pcm = apply_boundary_fades_pcm16(
            pcm,
            sample_rate=sr,
            channels=ch,
            fade_in_ms=fade_in_ms,
            fade_out_ms=fade_out_ms,
        )
    return pcm


# ---------------------------------------------------------------------------
# Virtual Streaming QIODevice + Background Prefetch Thread
# ---------------------------------------------------------------------------
class StreamingTimelineBuffer(QIODevice):
    """Thread-safe pull-mode `QIODevice` streaming on-demand decoded Story Builder PCM."""

    def __init__(
        self,
        segments: Sequence[Dict[str, Any]],
        offsets: Sequence[Dict[str, Any]],
        *,
        start_sec: float = 0.0,
        stop_at_sec: Optional[float] = None,
        speed: float = 1.0,
        fade_ms: int = 15,
        ffmpeg_exe: str = "ffmpeg",
        session: Optional[AssemblyPreviewSession] = None,
        sample_rate: int = DEFAULT_PREVIEW_SAMPLE_RATE,
        channels: int = DEFAULT_PREVIEW_CHANNELS,
        room_tone_pcm: Optional[bytes] = None,
        per_file_gain_db: Optional[Dict[str, float]] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._segments = [dict(s) for s in (segments or [])]
        self._offsets = [dict(o) for o in (offsets or [])]
        self._start_sec = max(0.0, float(start_sec or 0.0))
        self._stop_at_sec = None if stop_at_sec is None else max(self._start_sec, float(stop_at_sec))
        self._speed = max(0.5, min(3.0, float(speed or 1.0)))
        self._fade_ms = max(0, min(100, int(fade_ms if fade_ms is not None else 15)))
        self._ffmpeg_exe = str(ffmpeg_exe or "ffmpeg")
        self._session = session
        self._sample_rate = max(8000, int(sample_rate or DEFAULT_PREVIEW_SAMPLE_RATE))
        self._channels = 1 if int(channels or 2) <= 1 else 2
        self._room_tone_pcm: Optional[bytes] = room_tone_pcm if room_tone_pcm else None
        self._per_file_gain_db: Dict[str, float] = {
            str(k).lower(): float(v) for k, v in (per_file_gain_db or {}).items()
        }

        self._lock = threading.Lock()
        self._space_cv = threading.Condition(self._lock)
        self._chunks: Deque[bytes] = deque()
        self._chunk_offset: int = 0
        self._buffered_bytes: int = 0
        self._eof: bool = False
        self._cancelled: bool = False
        self._pad_frames_emitted: int = 0
        self._active_proc: Optional[subprocess.Popen] = None
        self._worker_thread: Optional[threading.Thread] = None

    def isSequential(self) -> bool:
        return True

    def bytesAvailable(self) -> int:
        with self._lock:
            return self._buffered_bytes + super().bytesAvailable()

    def is_drained(self) -> bool:
        with self._lock:
            return bool((self._eof or self._cancelled) and self._buffered_bytes <= 0)

    def padded_seconds(self) -> float:
        """Total seconds of startup/underrun silence padding emitted to QAudioSink."""
        with self._lock:
            return self._pad_frames_emitted / float(self._sample_rate)

    def start_prefetch(self) -> None:
        self.open(QIODevice.OpenModeFlag.ReadOnly)
        self._worker_thread = threading.Thread(
            target=self._prefetch_loop,
            name="StoryBuilderStreamPrefetch",
            daemon=True,
        )
        self._worker_thread.start()

    def cancel(self, *, close_device: bool = False) -> None:
        with self._lock:
            self._cancelled = True
            self._eof = True
            self._chunks.clear()
            self._chunk_offset = 0
            self._buffered_bytes = 0
            proc = self._active_proc
            self._space_cv.notify_all()
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        # Keep QIODevice open until QAudioSink finishes detaching its WASAPI pull thread
        # (readData() returns b"" immediately once _cancelled is True, avoiding Qt stderr spam).
        if close_device and self.isOpen():
            self.close()

    def _push_pcm(self, data: bytes) -> None:
        if not data:
            return
        with self._lock:
            while not self._cancelled and self._buffered_bytes >= STREAM_PREFETCH_AHEAD_BYTES:
                self._space_cv.wait(timeout=0.05)
            if self._cancelled:
                return
            self._chunks.append(data)
            self._buffered_bytes += len(data)

    def _prefetch_loop(self) -> None:
        sr = self._sample_rate
        ch = self._channels
        is_first_chunk = True
        try:
            for seg, off in zip(self._segments, self._offsets):
                if self._cancelled:
                    break
                tl_s = float(off.get("timeline_start", 0.0))
                tl_e = float(off.get("timeline_end", tl_s))
                if tl_e <= self._start_sec + 1e-4:
                    continue
                if self._stop_at_sec is not None and tl_s >= self._stop_at_sec - 1e-4:
                    break

                play_s = max(tl_s, self._start_sec)
                play_e = min(tl_e, self._stop_at_sec) if self._stop_at_sec is not None else tl_e
                if play_e <= play_s + 0.005:
                    continue

                seg_dur = max(0.01, tl_e - tl_s)
                rel_s = max(0.0, play_s - tl_s)
                rel_e = min(seg_dur, play_e - tl_s)
                seg_fi = max(0.0, float(seg.get("fade_in", 0.0) or 0.0))
                seg_fo = max(0.0, float(seg.get("fade_out", 0.0) or 0.0))
                seg_fc = str(seg.get("fade_curve", "linear") or "linear")

                # Fast path: reuse full cached PCM chunk when speed == 1.0 and entire clip is cached
                if (
                    abs(self._speed - 1.0) < 1e-3
                    and self._session is not None
                    and not seg.get("is_silence")
                    and seg.get("path")
                ):
                    p_str = str(Path(seg["path"]).resolve())
                    key = (p_str, round(float(seg["start"]), 4), round(float(seg["end"]), 4), self._fade_ms, sr, ch)
                    cached = self._session.get_cached_pcm(key)
                    if cached is not None:
                        frame_bytes = 2 * ch
                        b0 = int(round(rel_s * sr)) * frame_bytes
                        b1 = int(round(rel_e * sr)) * frame_bytes
                        b0 = max(0, min(len(cached), b0))
                        b1 = max(b0, min(len(cached), b1))
                        if b1 > b0:
                            chunk = cached[b0:b1]
                            cached_gain = self._per_file_gain_db.get(normalize_source_key(seg["path"]), 0.0)
                            if abs(cached_gain) >= 0.05:
                                chunk = apply_gain_db_pcm16(chunk, cached_gain)
                            if seg_fi > 0.0 or seg_fo > 0.0:
                                chunk = apply_clip_fade_envelope_pcm16(
                                    chunk,
                                    chunk_start_sec=rel_s,
                                    chunk_end_sec=rel_e,
                                    seg_dur=seg_dur,
                                    fade_in_sec=seg_fi,
                                    fade_out_sec=seg_fo,
                                    fade_curve=seg_fc,
                                    sample_rate=sr,
                                    channels=ch,
                                )
                            self._push_pcm(chunk)
                            is_first_chunk = False
                        continue

                # Windowed on-demand streaming decode (fast 0.5s initial chunk, then 2.5s chunks)
                cur = rel_s
                while cur < rel_e - 0.004 and not self._cancelled:
                    chunk_span = STREAM_INITIAL_CHUNK_DURATION_SEC if is_first_chunk else STREAM_CHUNK_DURATION_SEC
                    chunk_end = min(rel_e, cur + chunk_span)
                    is_first_chunk = False
                    chunk_dur = chunk_end - cur
                    at_clip_start = cur <= 0.005
                    at_clip_end = chunk_end >= seg_dur - 0.005
                    fi = 0 if seg_fi > 0.0 else (self._fade_ms if at_clip_start else 0)
                    fo = 0 if seg_fo > 0.0 else (self._fade_ms if at_clip_end else 0)

                    def _set_proc(p):
                        with self._lock:
                            self._active_proc = p

                    seg_gain = (
                        self._per_file_gain_db.get(normalize_source_key(seg["path"]), 0.0)
                        if (not seg.get("is_silence") and seg.get("path"))
                        else 0.0
                    )
                    pcm = decode_window_slice_pcm16(
                        seg,
                        cur,
                        chunk_dur,
                        ffmpeg_exe=self._ffmpeg_exe,
                        sample_rate=sr,
                        channels=ch,
                        speed=self._speed,
                        fade_in_ms=fi,
                        fade_out_ms=fo,
                        room_tone_pcm=self._room_tone_pcm,
                        gain_db=seg_gain,
                        on_proc_created=_set_proc,
                    )
                    with self._lock:
                        self._active_proc = None
                    if self._cancelled:
                        break
                    if pcm and (seg_fi > 0.0 or seg_fo > 0.0) and not seg.get("is_silence"):
                        pcm = apply_clip_fade_envelope_pcm16(
                            pcm,
                            chunk_start_sec=cur,
                            chunk_end_sec=chunk_end,
                            seg_dur=seg_dur,
                            fade_in_sec=seg_fi,
                            fade_out_sec=seg_fo,
                            fade_curve=seg_fc,
                            sample_rate=sr,
                            channels=ch,
                        )
                    if pcm:
                        self._push_pcm(pcm)
                    cur = chunk_end
        except Exception:
            pass
        finally:
            with self._lock:
                self._eof = True
                self._space_cv.notify_all()

    def readData(self, maxlen: int) -> bytes:
        want = max(0, int(maxlen or 0))
        if want == 0:
            return b""
        frame_bytes = 2 * self._channels
        want = (want // frame_bytes) * frame_bytes
        if want == 0:
            return b""

        out = bytearray()
        with self._lock:
            if self._cancelled:
                return b""
            while len(out) < want and self._chunks:
                head = self._chunks[0]
                avail = len(head) - self._chunk_offset
                take = min(want - len(out), avail)
                out.extend(head[self._chunk_offset : self._chunk_offset + take])
                self._chunk_offset += take
                self._buffered_bytes -= take
                if self._chunk_offset >= len(head):
                    self._chunks.popleft()
                    self._chunk_offset = 0
            self._space_cv.notify_all()
            if out:
                return bytes(out)
            if self._eof or self._cancelled:
                return b""

        # Brief non-blocking silence pad while first FFmpeg chunk decodes (~20ms)
        # so QAudioSink stays active instead of hitting premature IdleState.
        pad_frames = min(want // frame_bytes, max(64, self._sample_rate // 50))
        with self._lock:
            self._pad_frames_emitted += pad_frames
        return b"\x00" * (pad_frames * frame_bytes)


# ---------------------------------------------------------------------------
# High-Level Streaming Player Coordinator (`QAudioSink` + Fallback Signal)
# ---------------------------------------------------------------------------
def _is_audio_sink_error(err: Any) -> bool:
    """Return True only when a QAudioSink/QtAudio error enum represents an actual error.

    PySide6 6.8+ returns ``QtAudio.Error.NoError`` from ``QAudioSink.error()``, which
    does not compare equal to the legacy ``QAudio.Error.NoError`` enum class.
    """
    if err is None:
        return False
    name = getattr(err, "name", None)
    if name is not None:
        return str(name) != "NoError"
    return str(err) not in ("NoError", "Error.NoError", "0")


class StoryBuilderStreamPlayer(QObject):
    """Streaming PCM playback coordinator for Story Builder with automatic fallback."""

    positionChanged = Signal(int)      # milliseconds
    durationChanged = Signal(int)      # milliseconds
    playbackStateChanged = Signal(bool)  # True=playing, False=stopped/paused
    fallbackRequested = Signal(str)    # emitted if QAudioSink fails on host audio driver

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._segments: List[Dict[str, Any]] = []
        self._offsets: List[Dict[str, Any]] = []
        self._session: Optional[AssemblyPreviewSession] = None
        self._fade_ms: int = 15
        self._ffmpeg_exe: str = "ffmpeg"

        self._duration_ms: int = 0
        self._position_ms: int = 0
        self._play_start_sec: float = 0.0
        self._stop_at_sec: Optional[float] = None
        self._playback_rate: float = 1.0
        self._playing: bool = False
        self._suspended: bool = False
        self._loop_enabled: bool = False

        self._sink = None
        self._buffer: Optional[StreamingTimelineBuffer] = None
        self._room_tone_pcm: Optional[bytes] = None
        self._per_file_gain_db: Dict[str, float] = {}
        self._preferred_device_name: str = ""
        self._volume: float = 1.0
        self._available: bool = self._probe_audio_sink_support()

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(25)
        self._tick_timer.timeout.connect(self._on_tick)

    @staticmethod
    def _probe_audio_sink_support() -> bool:
        if os.environ.get("RTVS_TEST_MODE"):
            return False
        try:
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

            dev = QMediaDevices.defaultAudioOutput()
            if dev is None or dev.isNull():
                return False
            fmt = QAudioFormat()
            fmt.setSampleRate(DEFAULT_PREVIEW_SAMPLE_RATE)
            fmt.setChannelCount(DEFAULT_PREVIEW_CHANNELS)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            return bool(dev.isFormatSupported(fmt))
        except Exception:
            return False

    def _resolve_output_device(self):
        from PySide6.QtMultimedia import QMediaDevices

        pref = str(getattr(self, "_preferred_device_name", "") or "").strip()
        if pref and pref not in ("System Default", "default"):
            for d in QMediaDevices.audioOutputs():
                if d.description() == pref:
                    return d
        return QMediaDevices.defaultAudioOutput()

    def set_output_device(self, device_name: str = "", *, volume: Optional[float] = None) -> None:
        """Update preferred output device/volume and hot-swap active streaming playback if playing."""
        self._preferred_device_name = str(device_name or "")
        if volume is not None:
            self._volume = max(0.0, min(1.0, float(volume)))
            if self._sink is not None:
                try:
                    self._sink.setVolume(self._volume)
                except Exception:
                    pass
        if self._playing:
            cur_sec = self.position() / 1000.0
            stop_at = self._stop_at_sec
            self.play(start_sec=cur_sec, stop_at_sec=stop_at)

    def is_available(self) -> bool:
        return bool(self._available)

    def is_playing(self) -> bool:
        return bool(self._playing)

    def duration(self) -> int:
        return int(self._duration_ms)

    def position(self) -> int:
        return int(self._position_ms)

    def playbackRate(self) -> float:
        return float(self._playback_rate)

    def is_loop_enabled(self) -> bool:
        return bool(self._loop_enabled)

    def set_loop_enabled(self, enabled: bool) -> None:
        self._loop_enabled = bool(enabled)

    def set_audio_polish(
        self,
        *,
        room_tone_pcm: Optional[bytes] = None,
        per_file_gain_db: Optional[Dict[str, float]] = None,
    ) -> None:
        """Update live room-tone fill PCM and per-source LUFS gain map (takes effect immediately)."""
        self._room_tone_pcm = room_tone_pcm if room_tone_pcm else None
        self._per_file_gain_db = {str(k).lower(): float(v) for k, v in (per_file_gain_db or {}).items()}
        if self._playing:
            self.play(start_sec=self._position_ms / 1000.0, stop_at_sec=self._stop_at_sec)
        elif self._suspended:
            self._teardown_sink(emit_state=False)

    def set_timeline(
        self,
        segments: Sequence[Dict[str, Any]],
        offsets: Sequence[Dict[str, Any]],
        *,
        session: Optional[AssemblyPreviewSession] = None,
        fade_ms: int = 15,
        ffmpeg_exe: str = "ffmpeg",
    ) -> None:
        was_playing = self._playing
        prev_pos_sec = self._position_ms / 1000.0
        if was_playing or self._suspended:
            self._teardown_sink(emit_state=False)

        self._segments = [dict(s) for s in (segments or [])]
        self._offsets = [dict(o) for o in (offsets or [])]
        self._session = session
        self._fade_ms = max(0, min(100, int(fade_ms if fade_ms is not None else 15)))
        self._ffmpeg_exe = str(ffmpeg_exe or "ffmpeg")

        total_sec = float(self._offsets[-1]["timeline_end"]) if self._offsets else 0.0
        self._duration_ms = max(0, int(round(total_sec * 1000.0)))
        self._position_ms = max(0, min(self._duration_ms, int(round(prev_pos_sec * 1000.0))))
        self.durationChanged.emit(self._duration_ms)

        if was_playing and self._duration_ms > 0 and self._available:
            self.play(start_sec=self._position_ms / 1000.0, stop_at_sec=self._stop_at_sec)
        elif was_playing:
            self._playing = False
            self.playbackStateChanged.emit(False)

    def setPlaybackRate(self, rate: float) -> None:
        new_rate = max(0.5, min(3.0, float(rate or 1.0)))
        if abs(new_rate - self._playback_rate) < 1e-3:
            return
        was_playing = self._playing
        cur_sec = self._position_ms / 1000.0
        stop_at = self._stop_at_sec
        self._playback_rate = new_rate
        if was_playing:
            self.play(start_sec=cur_sec, stop_at_sec=stop_at)
        elif self._suspended:
            self._teardown_sink(emit_state=False)

    def setPosition(self, pos_ms: int) -> None:
        clamped = max(0, min(self._duration_ms, int(pos_ms or 0)))
        self._position_ms = clamped
        if self._playing:
            self.play(start_sec=clamped / 1000.0, stop_at_sec=self._stop_at_sec)
        else:
            if self._suspended:
                self._teardown_sink(emit_state=False)
            self.positionChanged.emit(clamped)

    def play(self, start_sec: Optional[float] = None, stop_at_sec: Optional[float] = None) -> bool:
        if not self._available or not self._segments or self._duration_ms <= 0:
            return False
        # Fast-path instant resume (<10ms) when paused without seeking or editing
        if (
            self._suspended
            and self._sink is not None
            and self._buffer is not None
            and start_sec is None
            and stop_at_sec is None
            and self._position_ms < self._duration_ms - 20
        ):
            try:
                self._suspended = False
                self._playing = True
                self._sink.resume()
                self._tick_timer.start()
                self.playbackStateChanged.emit(True)
                self.positionChanged.emit(self._position_ms)
                return True
            except Exception:
                self._suspended = False
        self._teardown_sink(emit_state=False)

        total_sec = self._duration_ms / 1000.0
        s_sec = self._position_ms / 1000.0 if start_sec is None else max(0.0, min(total_sec, float(start_sec)))
        if s_sec >= total_sec - 0.02:
            s_sec = 0.0
        end_sec = None if stop_at_sec is None else max(s_sec, min(total_sec, float(stop_at_sec)))

        self._play_start_sec = s_sec
        self._stop_at_sec = end_sec
        self._position_ms = int(round(s_sec * 1000.0))

        try:
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink

            dev = self._resolve_output_device()
            if dev is None or dev.isNull():
                raise RuntimeError("No default audio output device")
            fmt = QAudioFormat()
            fmt.setSampleRate(DEFAULT_PREVIEW_SAMPLE_RATE)
            fmt.setChannelCount(DEFAULT_PREVIEW_CHANNELS)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)

            buf = StreamingTimelineBuffer(
                self._segments,
                self._offsets,
                start_sec=s_sec,
                stop_at_sec=end_sec,
                speed=self._playback_rate,
                fade_ms=self._fade_ms,
                ffmpeg_exe=self._ffmpeg_exe,
                session=self._session,
                room_tone_pcm=self._room_tone_pcm,
                per_file_gain_db=self._per_file_gain_db,
                parent=self,
            )
            self._buffer = buf
            buf.start_prefetch()

            sink = QAudioSink(dev, fmt, self)
            try:
                sink.setVolume(float(getattr(self, "_volume", 1.0)))
            except Exception:
                pass
            self._sink = sink
            sink.setBufferSize(DEFAULT_PREVIEW_SAMPLE_RATE * DEFAULT_PREVIEW_CHANNELS * 2 // 10)
            sink.start(buf)
            if _is_audio_sink_error(sink.error()):
                raise RuntimeError(f"QAudioSink error: {sink.error()}")

            self._playing = True
            self._tick_timer.start()
            self.playbackStateChanged.emit(True)
            self.positionChanged.emit(self._position_ms)
            return True
        except Exception as exc:
            self._teardown_sink(emit_state=False)
            self._available = False
            self._playing = False
            self.playbackStateChanged.emit(False)
            self.fallbackRequested.emit(str(exc))
            return False

    def pause(self) -> None:
        if not self._playing:
            return
        self._update_position_from_sink()
        self._stop_at_sec = None
        if self._sink is not None and self._buffer is not None and hasattr(self._sink, "suspend"):
            try:
                self._tick_timer.stop()
                self._playing = False
                self._suspended = True
                self._sink.suspend()
                self.playbackStateChanged.emit(False)
                return
            except Exception:
                self._suspended = False
        self._teardown_sink(emit_state=True)

    def stop(self) -> None:
        self._stop_at_sec = None
        self._teardown_sink(emit_state=self._playing)
        self._position_ms = 0
        self.positionChanged.emit(0)

    def _update_position_from_sink(self) -> None:
        if self._sink is None:
            return
        try:
            raw_sec = self._sink.processedUSecs() / 1_000_000.0
            pad_sec = self._buffer.padded_seconds() if self._buffer is not None else 0.0
            elapsed_sec = max(0.0, raw_sec - pad_sec) * self._playback_rate
            cur_sec = self._play_start_sec + elapsed_sec
            self._position_ms = max(0, min(self._duration_ms, int(round(cur_sec * 1000.0))))
        except Exception:
            pass

    def _on_tick(self) -> None:
        if not self._playing or self._sink is None:
            self._tick_timer.stop()
            return
        self._update_position_from_sink()
        self.positionChanged.emit(self._position_ms)

        cur_sec = self._position_ms / 1000.0
        limit_sec = self._stop_at_sec if self._stop_at_sec is not None else (self._duration_ms / 1000.0)
        buf_drained = False
        if self._buffer is not None and self._buffer.is_drained():
            sink_state = getattr(self._sink.state(), "name", "")
            if sink_state in ("IdleState", "StoppedState"):
                buf_drained = True
        if cur_sec >= limit_sec - 0.015 or buf_drained:
            if self._loop_enabled and self._duration_ms > 0:
                loop_start = self._play_start_sec
                loop_end = self._stop_at_sec
                if loop_end is None or loop_end <= loop_start + 0.05:
                    loop_start = 0.0
                    loop_end = None
                self.play(start_sec=loop_start, stop_at_sec=loop_end)
                return
            self._stop_at_sec = None
            self._teardown_sink(emit_state=True)

    def _teardown_sink(self, *, emit_state: bool) -> None:
        self._tick_timer.stop()
        was_playing = self._playing
        self._playing = False
        self._suspended = False
        sink = self._sink
        buf = self._buffer
        self._sink = None
        self._buffer = None
        if sink is not None:
            try:
                sink.reset()
                sink.stop()
                sink.deleteLater()
            except Exception:
                pass
        if buf is not None:
            try:
                buf.cancel(close_device=False)
                buf.deleteLater()
            except Exception:
                pass
        if emit_state and was_playing:
            self.playbackStateChanged.emit(False)

    def cleanup(self) -> None:
        self._teardown_sink(emit_state=False)


__all__ = [
    "DEFAULT_EDIT_AUDITION_PREROLL_SEC",
    "DEFAULT_EDIT_AUDITION_POSTROLL_SEC",
    "build_atempo_filter_chain",
    "synthesize_silence_pcm16",
    "apply_boundary_fades_pcm16",
    "compute_play_around_edit_window",
    "decode_window_slice_pcm16",
    "StreamingTimelineBuffer",
    "StoryBuilderStreamPlayer",
]
