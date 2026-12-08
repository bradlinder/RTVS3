"""assembly/preferences.py — Headless Story Builder Preferences Store & Defaults.

Centralizes QSettings persistence and validation for all Story Builder
editing, preview, seam micro-fade, waveform resolution, and layout options.
Strictly headless: zero Qt GUI widget imports.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

from PySide6.QtCore import QSettings

from prs_shared import INTERNAL_APP_ID

VALID_DRAG_CUT_MODES = ("safer", "immediate", "disabled")
VALID_WAVEFORM_PPS = (80, 160)
VALID_SIDE_BY_SIDE_RATIOS = ("50_50", "60_40", "40_60")

STORY_BUILDER_PREF_DEFAULTS: Dict[str, Any] = {
    "sb_enable_split_delete": True,
    "sb_drag_cut_mode": "safer",
    "sb_enable_edge_drag": True,
    "sb_confirm_clip_delete": False,
    "sb_ruler_only_seek": False,
    "sb_micro_fade_ms": 15,
    "sb_default_target_lufs": -16.0,
    "sb_auto_recover_text": True,
    "sb_waveform_pps": 160,
    "sb_default_wpm": 150,
    "sb_default_show_source_times": False,
    "sb_side_by_side_ratio": "50_50",
    "sb_full_transcript_new_window": True,
    "sb_preserve_non_speech_audio": True,
    "sb_prompt_preserve_non_speech": True,
    "sb_default_silence_sec": 0.5,
    "sb_delete_replace_with_silence": False,
    "sb_show_silence_markers": True,
    "sb_show_deleted_cuts": False,
    "sb_show_long_pauses": True,
    "sb_long_pause_threshold_sec": 1.0,
    "sb_long_pause_target_sec": 0.35,
    "sb_view_timeline": True,
    "sb_view_transport": True,
    "sb_view_inspector": True,
    "sb_view_source_bin": False,
    "sb_view_waveform": True,
    "sb_follow_playhead": True,
    "sb_font_scale_pct": 100,
    "sb_filename_suffix": "_edit",
}

PRESET_FILENAME_SUFFIXES = ("_edit", "_story", "_cut", "_script", "_assembly", "")


def sanitize_filename_suffix(raw: Any) -> str:
    """Sanitize a configurable Story Builder filename suffix (empty string disables suffixing)."""
    if raw is None:
        return "_edit"
    s = str(raw).strip()
    if not s:
        return ""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", s).strip()
    return s[:24]


def apply_story_builder_filename_suffix(stem: str, suffix: str) -> str:
    """Append `suffix` to `stem` if non-empty and not already present (case-insensitive)."""
    base = str(stem or "").strip() or "story_builder"
    suf = sanitize_filename_suffix(suffix)
    if not suf:
        return base
    if base.lower().endswith(suf.lower()):
        return base
    return f"{base}{suf}"


def _to_bool(val: Any, default: bool) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in ("1", "true", "yes", "on"):
        return True
    if s in ("0", "false", "no", "off"):
        return False
    return default


def _to_int(val: Any, default: int, lo: int, hi: int) -> int:
    try:
        return max(lo, min(hi, int(round(float(val)))))
    except (TypeError, ValueError):
        return default


def _to_float(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        return round(max(lo, min(hi, float(val))), 3)
    except (TypeError, ValueError):
        return default


def parse_silence_duration_input(raw_text: str) -> Optional[float]:
    """Parse user-entered silence duration in seconds or milliseconds (e.g. '0.5', '0.75s', '250ms').

    Returns duration in seconds clamped to `[0.05, 60.0]`, or `None` if invalid.
    """
    txt = str(raw_text or "").strip().lower()
    if not txt:
        return None
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*(ms|msec|millisecond|milliseconds|s|sec|secs|second|seconds)?", txt)
    if not m:
        return None
    try:
        val = float(m.group(1))
    except ValueError:
        return None
    unit = (m.group(2) or "s").strip()
    if unit.startswith("ms"):
        val = val / 1000.0
    if val <= 0.0:
        return None
    return round(max(0.05, min(60.0, val)), 3)


def _get_store(settings_store: Any = None) -> Any:
    if settings_store is not None:
        return settings_store
    return QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)


def load_story_builder_prefs(settings_store: Any = None) -> Dict[str, Any]:
    """Read and validate all Story Builder preferences from QSettings."""
    store = _get_store(settings_store)
    d = STORY_BUILDER_PREF_DEFAULTS

    drag_mode = str(store.value("sb_drag_cut_mode", d["sb_drag_cut_mode"]) or d["sb_drag_cut_mode"]).strip().lower()
    if drag_mode not in VALID_DRAG_CUT_MODES:
        drag_mode = d["sb_drag_cut_mode"]

    pps = _to_int(store.value("sb_waveform_pps", d["sb_waveform_pps"]), d["sb_waveform_pps"], 80, 160)
    if pps not in VALID_WAVEFORM_PPS:
        pps = 160 if pps >= 120 else 80

    ratio = str(store.value("sb_side_by_side_ratio", d["sb_side_by_side_ratio"]) or d["sb_side_by_side_ratio"]).strip()
    if ratio not in VALID_SIDE_BY_SIDE_RATIOS:
        ratio = d["sb_side_by_side_ratio"]

    return {
        "sb_enable_split_delete": _to_bool(store.value("sb_enable_split_delete", d["sb_enable_split_delete"]), d["sb_enable_split_delete"]),
        "sb_drag_cut_mode": drag_mode,
        "sb_enable_edge_drag": _to_bool(store.value("sb_enable_edge_drag", d["sb_enable_edge_drag"]), d["sb_enable_edge_drag"]),
        "sb_confirm_clip_delete": _to_bool(store.value("sb_confirm_clip_delete", d["sb_confirm_clip_delete"]), d["sb_confirm_clip_delete"]),
        "sb_ruler_only_seek": _to_bool(store.value("sb_ruler_only_seek", d["sb_ruler_only_seek"]), d["sb_ruler_only_seek"]),
        "sb_micro_fade_ms": _to_int(store.value("sb_micro_fade_ms", d["sb_micro_fade_ms"]), d["sb_micro_fade_ms"], 0, 100),
        "sb_default_target_lufs": round(
            _to_float(store.value("sb_default_target_lufs", d["sb_default_target_lufs"]), d["sb_default_target_lufs"], -30.0, -8.0),
            1,
        ),
        "sb_auto_recover_text": _to_bool(store.value("sb_auto_recover_text", d["sb_auto_recover_text"]), d["sb_auto_recover_text"]),
        "sb_waveform_pps": pps,
        "sb_default_wpm": _to_int(store.value("sb_default_wpm", d["sb_default_wpm"]), d["sb_default_wpm"], 80, 260),
        "sb_default_show_source_times": _to_bool(
            store.value("sb_default_show_source_times", d["sb_default_show_source_times"]),
            d["sb_default_show_source_times"],
        ),
        "sb_side_by_side_ratio": ratio,
        "sb_full_transcript_new_window": _to_bool(
            store.value("sb_full_transcript_new_window", d["sb_full_transcript_new_window"]),
            d["sb_full_transcript_new_window"],
        ),
        "sb_preserve_non_speech_audio": _to_bool(
            store.value("sb_preserve_non_speech_audio", d["sb_preserve_non_speech_audio"]),
            d["sb_preserve_non_speech_audio"],
        ),
        "sb_prompt_preserve_non_speech": _to_bool(
            store.value("sb_prompt_preserve_non_speech", d["sb_prompt_preserve_non_speech"]),
            d["sb_prompt_preserve_non_speech"],
        ),
        "sb_default_silence_sec": _to_float(
            store.value("sb_default_silence_sec", d["sb_default_silence_sec"]),
            d["sb_default_silence_sec"],
            0.05,
            10.0,
        ),
        "sb_delete_replace_with_silence": _to_bool(
            store.value("sb_delete_replace_with_silence", d["sb_delete_replace_with_silence"]),
            d["sb_delete_replace_with_silence"],
        ),
        "sb_show_silence_markers": _to_bool(
            store.value("sb_show_silence_markers", d["sb_show_silence_markers"]),
            d["sb_show_silence_markers"],
        ),
        "sb_show_deleted_cuts": _to_bool(
            store.value("sb_show_deleted_cuts", d["sb_show_deleted_cuts"]),
            d["sb_show_deleted_cuts"],
        ),
        "sb_show_long_pauses": _to_bool(
            store.value("sb_show_long_pauses", d["sb_show_long_pauses"]),
            d["sb_show_long_pauses"],
        ),
        "sb_long_pause_threshold_sec": _to_float(
            store.value("sb_long_pause_threshold_sec", d["sb_long_pause_threshold_sec"]),
            d["sb_long_pause_threshold_sec"],
            0.3,
            10.0,
        ),
        "sb_long_pause_target_sec": _to_float(
            store.value("sb_long_pause_target_sec", d["sb_long_pause_target_sec"]),
            d["sb_long_pause_target_sec"],
            0.1,
            2.0,
        ),
        "sb_view_timeline": _to_bool(store.value("sb_view_timeline", d["sb_view_timeline"]), d["sb_view_timeline"]),
        "sb_view_transport": _to_bool(store.value("sb_view_transport", d["sb_view_transport"]), d["sb_view_transport"]),
        "sb_view_inspector": _to_bool(store.value("sb_view_inspector", d["sb_view_inspector"]), d["sb_view_inspector"]),
        "sb_view_source_bin": _to_bool(store.value("sb_view_source_bin", d["sb_view_source_bin"]), d["sb_view_source_bin"]),
        "sb_view_waveform": _to_bool(store.value("sb_view_waveform", d["sb_view_waveform"]), d["sb_view_waveform"]),
        "sb_follow_playhead": _to_bool(store.value("sb_follow_playhead", d["sb_follow_playhead"]), d["sb_follow_playhead"]),
        "sb_font_scale_pct": _to_int(
            store.value("sb_font_scale_pct", d["sb_font_scale_pct"]),
            d["sb_font_scale_pct"],
            75,
            250,
        ),
        "sb_filename_suffix": sanitize_filename_suffix(
            store.value("sb_filename_suffix", d["sb_filename_suffix"])
        ),
    }


def save_story_builder_prefs(prefs: Dict[str, Any], settings_store: Any = None) -> Dict[str, Any]:
    """Validate and persist Story Builder preferences to QSettings."""
    store = _get_store(settings_store)
    merged = load_story_builder_prefs(store)
    for k in STORY_BUILDER_PREF_DEFAULTS:
        if k in prefs:
            merged[k] = prefs[k]

    for key, val in merged.items():
        if isinstance(STORY_BUILDER_PREF_DEFAULTS[key], bool):
            store.setValue(key, "true" if _to_bool(val, STORY_BUILDER_PREF_DEFAULTS[key]) else "false")
        else:
            store.setValue(key, val)
    if hasattr(store, "sync"):
        store.sync()
    return load_story_builder_prefs(store)


def reset_story_builder_prefs(settings_store: Any = None) -> Dict[str, Any]:
    """Restore all Story Builder preferences to factory defaults."""
    return save_story_builder_prefs(dict(STORY_BUILDER_PREF_DEFAULTS), settings_store=settings_store)


def set_story_builder_view_pref(key: str, visible: bool, settings_store: Any = None) -> bool:
    """Persist a single Story Builder panel or toggle flag to QSettings."""
    val = bool(visible)
    if key not in (
        "sb_view_timeline",
        "sb_view_transport",
        "sb_view_inspector",
        "sb_view_source_bin",
        "sb_view_waveform",
        "sb_show_silence_markers",
        "sb_show_deleted_cuts",
        "sb_show_long_pauses",
        "sb_delete_replace_with_silence",
        "sb_follow_playhead",
    ):
        return val
    store = _get_store(settings_store)
    store.setValue(key, "true" if val else "false")
    if hasattr(store, "sync"):
        store.sync()
    return val


def set_story_builder_font_scale_pct(scale_pct: int, settings_store: Any = None) -> int:
    """Validate and persist the Story Builder script font scale percentage."""
    val = _to_int(scale_pct, STORY_BUILDER_PREF_DEFAULTS["sb_font_scale_pct"], 75, 250)
    store = _get_store(settings_store)
    store.setValue("sb_font_scale_pct", val)
    if hasattr(store, "sync"):
        store.sync()
    return val


def side_by_side_left_fraction(ratio_key: Optional[str]) -> float:
    """Return the left-window width fraction for Story Builder Side-by-Side tiling."""
    key = str(ratio_key or "50_50").strip()
    if key == "60_40":
        return 0.60
    if key == "40_60":
        return 0.40
    return 0.50


__all__ = [
    "STORY_BUILDER_PREF_DEFAULTS",
    "VALID_DRAG_CUT_MODES",
    "VALID_WAVEFORM_PPS",
    "VALID_SIDE_BY_SIDE_RATIOS",
    "parse_silence_duration_input",
    "load_story_builder_prefs",
    "save_story_builder_prefs",
    "reset_story_builder_prefs",
    "set_story_builder_view_pref",
    "set_story_builder_font_scale_pct",
    "side_by_side_left_fraction",
]
