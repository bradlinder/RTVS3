"""Headless MP3 export quality presets and FFmpeg codec argument builder.

Centralizes configurable CBR bitrate and channel presets across Local Files,
WordPress, and Story Builder MP3 exports (zero Qt GUI widget dependencies).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

try:
    from core_utils import INTERNAL_APP_ID
except Exception:
    INTERNAL_APP_ID = "RadioTVStorySegmenter"

MP3_EXPORT_QUALITY_KEY = "mp3_export_quality"
DEFAULT_MP3_EXPORT_QUALITY = "128k"

# Ordered list of (preset_id, display_label, ffmpeg_bitrate, channels_or_None)
# channels=None preserves the source/pipeline channel layout (typically stereo).
MP3_QUALITY_PRESETS: Tuple[Tuple[str, str, str, Optional[int]], ...] = (
    ("64k_mono", "64 kbps CBR (Mono - Voice)", "64k", 1),
    ("96k_mono", "96 kbps CBR (Mono - News / Talk)", "96k", 1),
    ("128k", "128 kbps CBR (Recommended)", "128k", None),
    ("192k", "192 kbps CBR (High / Music)", "192k", None),
    ("256k", "256 kbps CBR (Broadcast Master)", "256k", None),
)

_PRESET_MAP: Dict[str, Dict[str, Any]] = {
    pid: {
        "id": pid,
        "label": label,
        "bitrate": bitrate,
        "channels": channels,
    }
    for pid, label, bitrate, channels in MP3_QUALITY_PRESETS
}

_ALIASES: Dict[str, str] = {
    "64": "64k_mono",
    "64k": "64k_mono",
    "64kbps": "64k_mono",
    "64k_mono": "64k_mono",
    "96": "96k_mono",
    "96k": "96k_mono",
    "96kbps": "96k_mono",
    "96k_mono": "96k_mono",
    "128": "128k",
    "128k": "128k",
    "128kbps": "128k",
    "192": "192k",
    "192k": "192k",
    "192kbps": "192k",
    "256": "256k",
    "256k": "256k",
    "256kbps": "256k",
}


def normalize_mp3_quality_preset(preset_id: Optional[str]) -> str:
    """Normalize a preset identifier or bitrate string to a valid canonical preset ID."""
    if not preset_id:
        return DEFAULT_MP3_EXPORT_QUALITY
    raw = str(preset_id).strip().lower().replace(" ", "")
    if raw in _PRESET_MAP:
        return raw
    if raw in _ALIASES:
        return _ALIASES[raw]
    return DEFAULT_MP3_EXPORT_QUALITY


def get_mp3_quality_spec(preset_id: Optional[str] = None) -> Dict[str, Any]:
    """Return the normalized preset metadata dict (id, label, bitrate, channels)."""
    pid = normalize_mp3_quality_preset(preset_id)
    return dict(_PRESET_MAP[pid])


def get_saved_mp3_export_quality(settings_store: Any = None) -> str:
    """Read the saved global MP3 export quality preset from QSettings (default: 128k)."""
    store = settings_store
    if store is None:
        try:
            from PySide6.QtCore import QSettings

            store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        except Exception:
            return DEFAULT_MP3_EXPORT_QUALITY
    try:
        if store is not None and hasattr(store, "value"):
            val = store.value("mp3_export_quality", DEFAULT_MP3_EXPORT_QUALITY)
            return normalize_mp3_quality_preset(str(val or DEFAULT_MP3_EXPORT_QUALITY))
    except Exception:
        pass
    return DEFAULT_MP3_EXPORT_QUALITY


def build_mp3_ffmpeg_codec_args(
    preset_id: Optional[str] = None,
    *,
    settings_store: Any = None,
    include_channels: bool = True,
) -> List[str]:
    """Build FFmpeg libmp3lame CBR codec arguments for the requested or saved MP3 preset."""
    resolved_id = (
        normalize_mp3_quality_preset(preset_id)
        if preset_id is not None
        else get_saved_mp3_export_quality(settings_store)
    )
    spec = _PRESET_MAP[resolved_id]
    args = ["-c:a", "libmp3lame", "-b:a", str(spec["bitrate"])]
    if include_channels and spec["channels"] is not None:
        args.extend(["-ac", str(int(spec["channels"]))])
    return args


__all__ = [
    "DEFAULT_MP3_EXPORT_QUALITY",
    "MP3_EXPORT_QUALITY_KEY",
    "MP3_QUALITY_PRESETS",
    "build_mp3_ffmpeg_codec_args",
    "get_mp3_quality_spec",
    "get_saved_mp3_export_quality",
    "normalize_mp3_quality_preset",
]
