"""assembly/audio_polish.py — Headless Room Tone Fill & EBU R128 Loudness Leveling Engine.

Strictly headless (zero Qt GUI imports) implementation of Milestone 4.9:
1. Room Tone Fill:
   - Portable room-tone sample resolution (`resolve_room_tone_spec`)
   - Fast FFmpeg PCM16 room-tone sample decoding (`decode_room_tone_sample_pcm16`)
   - Crossfaded in-memory PCM16 room-tone looping (`synthesize_room_tone_loop_pcm16`)
     for instant streaming playback without digital zero (`-inf dBFS`) dropouts
   - FFmpeg `aloop` filter builder (`build_room_tone_ffmpeg_filter`) for stitched
     preview and rough-cut WAV/MP3 exports
2. EBU R128 Loudness Probing & Per-Clip Leveling:
   - Integrated LUFS probing via FFmpeg `ebur128` (`probe_segment_lufs`)
   - Safe clamped per-clip gain calculation (`compute_clip_gain_db`)
   - Fast in-memory PCM16 gain scaling (`apply_gain_db_pcm16`) for live LUFS preview
   - Batch unique-source loudness measurement (`probe_project_source_loudness`)
"""
from __future__ import annotations

import array
import math
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from audio_normalization import DEFAULT_TARGET_LUFS, parse_ebur128_summary
from .model import AssemblyClip, resolve_portable_path

MIN_ROOM_TONE_SEC: float = 0.15
MAX_ROOM_TONE_SEC: float = 10.0
DEFAULT_ROOM_TONE_CROSSFADE_MS: int = 40
LUFS_PRESETS: tuple[tuple[str, float], ...] = (
    ("Broadcast EBU R128 (-24 LUFS)", -24.0),
    ("Podcast / Web (-16 LUFS)", -16.0),
    ("Streaming / Loud (-14 LUFS)", -14.0),
)


def normalize_source_key(path: str | Path) -> str:
    """Canonical lowercase key for matching audio paths in loudness caches."""
    raw = str(path or "").strip()
    if not raw:
        return ""
    try:
        return str(Path(raw).expanduser().resolve()).lower()
    except OSError:
        return raw.lower()


# ---------------------------------------------------------------------------
# 1. Room Tone Fill Helpers
# ---------------------------------------------------------------------------
def resolve_room_tone_spec(
    room_tone: Optional[Dict[str, Any]],
    *,
    base_dir: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Resolve a persisted `AssemblyProject.room_tone` dict into an active playable spec.

    Returns `None` if room tone is disabled, missing on disk, or shorter than `MIN_ROOM_TONE_SEC`.
    """
    if not isinstance(room_tone, dict) or not room_tone:
        return None
    if not bool(room_tone.get("enabled", True)):
        return None
    rel_p = str(room_tone.get("source_audio") or "").strip()
    abs_p = str(room_tone.get("source_audio_abs") or "").strip()
    resolved = resolve_portable_path(rel_p, abs_p, base_dir=base_dir)
    if resolved is None or not resolved.is_file():
        return None
    try:
        st = max(0.0, float(room_tone.get("start", 0.0) or 0.0))
        en = max(st, float(room_tone.get("end", st) or st))
    except (TypeError, ValueError):
        return None
    dur = en - st
    if dur < MIN_ROOM_TONE_SEC:
        return None
    if dur > MAX_ROOM_TONE_SEC:
        en = st + MAX_ROOM_TONE_SEC
        dur = MAX_ROOM_TONE_SEC
    return {
        "path": str(resolved),
        "start": round(st, 4),
        "end": round(en, 4),
        "duration": round(dur, 4),
        "enabled": True,
    }


def decode_room_tone_sample_pcm16(
    audio_path: str | Path,
    start_sec: float,
    end_sec: float,
    *,
    ffmpeg_exe: str = "ffmpeg",
    sample_rate: int = 44100,
    channels: int = 2,
    timeout: float = 10.0,
) -> bytes:
    """Decode the captured room-tone window into interleaved signed 16-bit PCM bytes."""
    st = max(0.0, float(start_sec or 0.0))
    en = max(st, float(end_sec or st))
    dur = min(MAX_ROOM_TONE_SEC, en - st)
    if dur < MIN_ROOM_TONE_SEC:
        return b""

    sr = max(8000, int(sample_rate or 44100))
    ch = max(1, min(2, int(channels or 2)))
    cmd = [
        str(ffmpeg_exe or "ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{st:.4f}",
        "-i",
        str(Path(audio_path).expanduser().resolve()),
        "-t",
        f"{dur:.4f}",
        "-vn",
        "-ar",
        str(sr),
        "-ac",
        str(ch),
        "-f",
        "s16le",
        "pipe:1",
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=creationflags)
        if res.returncode != 0 or not res.stdout:
            return b""
        frame_bytes = 2 * ch
        usable = (len(res.stdout) // frame_bytes) * frame_bytes
        return res.stdout[:usable]
    except Exception:
        return b""


def synthesize_room_tone_loop_pcm16(
    sample_pcm: bytes,
    duration_sec: float,
    *,
    sample_rate: int = 44100,
    channels: int = 2,
    crossfade_ms: int = DEFAULT_ROOM_TONE_CROSSFADE_MS,
    boundary_fade_ms: int = 12,
) -> bytes:
    """Loop a PCM16 room-tone sample seamlessly to `duration_sec` with crossfaded seams.

    Uses overlap-add linear crossfades at every loop wrap so there are no clicks or
    step discontinuities, plus gentle boundary micro-fades at the outer edges.
    """
    sr = max(8000, int(sample_rate or 44100))
    ch = max(1, min(2, int(channels or 2)))
    target_frames = max(0, int(round(max(0.0, float(duration_sec or 0.0)) * sr)))
    if target_frames == 0:
        return b""
    frame_bytes = 2 * ch
    if not sample_pcm or len(sample_pcm) < frame_bytes * 4:
        return b"\x00" * (target_frames * frame_bytes)

    usable = (len(sample_pcm) // frame_bytes) * frame_bytes
    src = array.array("h")
    src.frombytes(sample_pcm[:usable])
    src_frames = len(src) // ch
    if src_frames < 4:
        return b"\x00" * (target_frames * frame_bytes)

    xfade_frames = min(src_frames // 3, max(0, int(round((max(0, int(crossfade_ms)) / 1000.0) * sr))))
    step_frames = max(1, src_frames - xfade_frames)

    out = array.array("h", [0]) * (target_frames * ch)
    if target_frames <= src_frames:
        out[: target_frames * ch] = src[: target_frames * ch]
    else:
        pos = 0
        # First pass copied verbatim
        first_copy = min(src_frames, target_frames)
        out[: first_copy * ch] = src[: first_copy * ch]
        pos = step_frames

        while pos < target_frames:
            # Crossfade overlap region [pos, pos + xfade_frames)
            ov = min(xfade_frames, target_frames - pos, src_frames)
            if ov > 0:
                denom = float(max(1, ov))
                for f in range(ov):
                    w_in = (f + 1) / denom
                    w_out = 1.0 - w_in
                    dst_i = (pos + f) * ch
                    src_i = f * ch
                    for c in range(ch):
                        mixed = int(round(out[dst_i + c] * w_out + src[src_i + c] * w_in))
                        out[dst_i + c] = max(-32768, min(32767, mixed))
            # Copy non-overlapping body after crossfade
            body_start = ov
            body_end = min(src_frames, target_frames - pos)
            if body_end > body_start:
                dst_s = (pos + body_start) * ch
                dst_e = (pos + body_end) * ch
                src_s = body_start * ch
                src_e = body_end * ch
                out[dst_s:dst_e] = src[src_s:src_e]
            pos += step_frames

    # Gentle outer boundary micro-fades to prevent clicks against adjacent dialogue clips
    bf_frames = min(target_frames // 3, max(0, int(round((max(0, int(boundary_fade_ms)) / 1000.0) * sr))))
    if bf_frames > 1:
        denom_b = float(bf_frames)
        for f in range(bf_frames):
            g = f / denom_b
            base_in = f * ch
            base_out = (target_frames - 1 - f) * ch
            for c in range(ch):
                out[base_in + c] = int(round(out[base_in + c] * g))
                out[base_out + c] = int(round(out[base_out + c] * g))

    return out.tobytes()


def build_room_tone_ffmpeg_filter(
    input_idx: int,
    rt_start: float,
    rt_end: float,
    target_dur: float,
    *,
    sample_rate: int = 44100,
    channels: int = 2,
    fade_ms: int = 15,
    out_label: str = "a0",
) -> str:
    """Build an FFmpeg filtergraph segment that loops a room-tone sample to `target_dur`."""
    sr = max(8000, int(sample_rate or 44100))
    ch_layout = "mono" if int(channels or 2) <= 1 else "stereo"
    st = max(0.0, float(rt_start or 0.0))
    en = max(st + MIN_ROOM_TONE_SEC, float(rt_end or st + MIN_ROOM_TONE_SEC))
    sample_dur = min(MAX_ROOM_TONE_SEC, en - st)
    dur = max(0.02, float(target_dur or 0.5))
    loop_size = max(1, int(round(sample_dur * sr)))
    fade_s_req = max(0.0, min(0.05, float(fade_ms or 0) / 1000.0))
    fade_sec = min(fade_s_req, dur / 3.0) if (fade_s_req > 0.0 and dur >= 0.05) else 0.0
    fade_chain = (
        f",afade=t=in:st=0:d={fade_sec:.4f},afade=t=out:st={max(0.0, dur - fade_sec):.4f}:d={fade_sec:.4f}"
        if fade_sec > 0.0
        else ""
    )
    return (
        f"[{input_idx}:a]atrim=start={st:.4f}:end={st + sample_dur:.4f},"
        f"asetpts=PTS-STARTPTS,"
        f"aresample={sr},"
        f"aformat=sample_fmts=s16:channel_layouts={ch_layout},"
        f"aloop=loop=-1:size={loop_size},"
        f"atrim=0:{dur:.4f},asetpts=PTS-STARTPTS{fade_chain}[{out_label}]"
    )


# ---------------------------------------------------------------------------
# 2. EBU R128 Loudness Probing & Per-Clip Gain Matching
# ---------------------------------------------------------------------------
def probe_segment_lufs(
    audio_path: str | Path,
    *,
    start_sec: float = 0.0,
    end_sec: Optional[float] = None,
    ffmpeg_exe: str = "ffmpeg",
    timeout: float = 15.0,
) -> Optional[float]:
    """Measure integrated EBU R128 loudness (LUFS) of an audio file or slice via FFmpeg."""
    p = Path(audio_path).expanduser()
    if not p.is_file():
        return None
    cmd = [str(ffmpeg_exe or "ffmpeg"), "-hide_banner", "-nostats"]
    st = max(0.0, float(start_sec or 0.0))
    if st > 0.0:
        cmd.extend(["-ss", f"{st:.4f}"])
    cmd.extend(["-i", str(p.resolve())])
    if end_sec is not None and float(end_sec) > st + 0.05:
        cmd.extend(["-t", f"{min(120.0, float(end_sec) - st):.4f}"])
    else:
        # Cap probe window at 60s for sub-second speed on multi-hour broadcasts
        cmd.extend(["-t", "60.0"])
    cmd.extend(["-vn", "-filter_complex", "ebur128=peak=true", "-f", "null", "-"])

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
    try:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=creationflags,
        )
        integrated, _lra, _peak = parse_ebur128_summary(res.stderr or "")
        if integrated <= -69.5:
            return None
        return round(float(integrated), 2)
    except Exception:
        return None


def compute_clip_gain_db(
    measured_lufs: Optional[float],
    target_lufs: float = DEFAULT_TARGET_LUFS,
    *,
    max_boost_db: float = 18.0,
    max_cut_db: float = -18.0,
) -> float:
    """Return clamped gain offset (dB) needed to match `measured_lufs` to `target_lufs`."""
    if measured_lufs is None:
        return 0.0
    try:
        m = float(measured_lufs)
        t = max(-30.0, min(-8.0, float(target_lufs or DEFAULT_TARGET_LUFS)))
    except (TypeError, ValueError):
        return 0.0
    if math.isnan(m) or m <= -60.0:
        return 0.0
    delta = t - m
    return round(max(float(max_cut_db), min(float(max_boost_db), delta)), 2)


def apply_gain_db_pcm16(pcm_bytes: bytes, gain_db: float) -> bytes:
    """Apply linear dB gain scaling to interleaved PCM16 audio with int16 saturation guard."""
    if not pcm_bytes or abs(float(gain_db or 0.0)) < 0.05:
        return pcm_bytes
    usable = (len(pcm_bytes) // 2) * 2
    if usable <= 0:
        return pcm_bytes
    scale = math.pow(10.0, float(gain_db) / 20.0)
    samples = array.array("h")
    samples.frombytes(pcm_bytes[:usable])
    for i in range(len(samples)):
        val = int(round(samples[i] * scale))
        if val > 32767:
            val = 32767
        elif val < -32768:
            val = -32768
        samples[i] = val
    return samples.tobytes()


def probe_project_source_loudness(
    clips: Sequence[AssemblyClip],
    *,
    base_dir: Optional[Path] = None,
    ffmpeg_exe: str = "ffmpeg",
    existing_cache: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Measure integrated LUFS for each unique active audio source file in `clips`."""
    cache: Dict[str, float] = dict(existing_cache or {})
    for clip in clips or []:
        if not clip.is_audio or clip.is_silence or bool(getattr(clip, "is_soft_cut", False)):
            continue
        resolved = clip.resolve_audio_path(base_dir=base_dir)
        if resolved is None or not resolved.is_file():
            continue
        key = normalize_source_key(resolved)
        if key in cache:
            continue
        lufs = probe_segment_lufs(resolved, ffmpeg_exe=ffmpeg_exe)
        if lufs is not None:
            cache[key] = lufs
    return cache


def build_per_file_gain_map(
    source_lufs_cache: Optional[Dict[str, float]],
    target_lufs: float = DEFAULT_TARGET_LUFS,
) -> Dict[str, float]:
    """Convert `{source_key: measured_lufs}` into `{source_key: gain_db}` for leveling."""
    if not source_lufs_cache:
        return {}
    out: Dict[str, float] = {}
    for key, lufs in source_lufs_cache.items():
        g = compute_clip_gain_db(lufs, target_lufs=target_lufs)
        if abs(g) >= 0.1:
            out[str(key).lower()] = g
    return out


__all__ = [
    "MIN_ROOM_TONE_SEC",
    "MAX_ROOM_TONE_SEC",
    "DEFAULT_ROOM_TONE_CROSSFADE_MS",
    "LUFS_PRESETS",
    "normalize_source_key",
    "resolve_room_tone_spec",
    "decode_room_tone_sample_pcm16",
    "synthesize_room_tone_loop_pcm16",
    "build_room_tone_ffmpeg_filter",
    "probe_segment_lufs",
    "compute_clip_gain_db",
    "apply_gain_db_pcm16",
    "probe_project_source_loudness",
    "build_per_file_gain_map",
]
