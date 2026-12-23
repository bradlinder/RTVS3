"""Headless Unified Show Profiles storage, normalization, and sparse application.

Allows multi-show producers to bundle recurring per-show defaults under a single
named profile:
  - MP3 export quality preset (bitrate / mono-vs-stereo from `export.mp3_quality`)
  - Optional MP3 chapter embedding toggle
  - Optional link to a saved ID3 Show Preset (from `id3_tags`)
  - Optional plugin-namespaced WordPress defaults (categories, tags, authors,
    podcast series) stored purely as plain JSON data so core never imports from
    `plugins/`.

Design invariant (Rotating Hosts & Per-Episode Metadata):
  Every field other than `name` is strictly optional. Blank/unset fields are
  skipped when a profile is applied so episode-specific metadata (such as
  rotating hosts/authors, episode title, or episode-only tags) is never
  overwritten.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from core_utils import INTERNAL_APP_ID, get_app_data_dir, safe_replace
except Exception:
    INTERNAL_APP_ID = "RadioTVStorySegmenter"
    get_app_data_dir = None  # type: ignore[assignment]
    safe_replace = None  # type: ignore[assignment]

from export.mp3_quality import (
    MP3_EXPORT_QUALITY_KEY,
    MP3_QUALITY_PRESETS,
    normalize_mp3_quality_preset,
)

ACTIVE_SHOW_PROFILE_KEY = "active_show_profile"
DEFAULT_SHOW_PROFILE_KEY = "default_show_profile"

_VALID_MP3_IDS = {pid for pid, _, _, _ in MP3_QUALITY_PRESETS}


def get_show_profiles_path() -> Path:
    """Return the canonical path to the user's `show_profiles.json` file."""
    if callable(get_app_data_dir):
        try:
            return Path(get_app_data_dir()) / "show_profiles.json"
        except Exception:
            pass
    return Path.home() / ".radiotvsegmenter" / "show_profiles.json"


def _coerce_int_list(values: Any) -> List[int]:
    if not isinstance(values, (list, tuple, set)):
        return []
    out: List[int] = []
    seen: set[int] = set()
    for item in values:
        try:
            iv = int(item)
        except (TypeError, ValueError):
            continue
        if iv > 0 and iv not in seen:
            seen.add(iv)
            out.append(iv)
    return out


def _coerce_str_list(values: Any) -> List[str]:
    if isinstance(values, str):
        raw_items = [part.strip() for part in values.split(",")]
    elif isinstance(values, (list, tuple, set)):
        raw_items = [str(part or "").strip() for part in values]
    else:
        return []
    out: List[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if not item:
            continue
        key = item.casefold()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _coerce_optional_bool(value: Any) -> Optional[bool]:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("", "none", "unset", "unchanged", "null"):
        return None
    if s in ("1", "true", "yes", "on", "enabled"):
        return True
    if s in ("0", "false", "no", "off", "disabled"):
        return False
    return None


def _normalize_wordpress_section(raw_wp: Any) -> Dict[str, Any]:
    wp = raw_wp if isinstance(raw_wp, dict) else {}
    return {
        "category_ids": _coerce_int_list(wp.get("category_ids")),
        "category_names": _coerce_str_list(wp.get("category_names")),
        "tags": _coerce_str_list(wp.get("tags")),
        "author_ids": _coerce_int_list(wp.get("author_ids")),
        "author_term_ids": _coerce_int_list(wp.get("author_term_ids")),
        "author_names": _coerce_str_list(wp.get("author_names")),
        "is_podcast": _coerce_optional_bool(wp.get("is_podcast")),
        "podcast_feed_ids": _coerce_int_list(wp.get("podcast_feed_ids")),
        "podcast_feeds": _coerce_str_list(wp.get("podcast_feeds")),
        "podcast_feed_names": _coerce_str_list(wp.get("podcast_feed_names")),
    }


def normalize_show_profile(data: Optional[Dict[str, Any]], name_override: str = "") -> Dict[str, Any]:
    """Normalize a raw Show Profile dictionary into canonical sparse form."""
    src = data if isinstance(data, dict) else {}
    name = str(name_override or src.get("name") or "").strip()

    raw_mp3 = str(src.get("mp3_quality") or "").strip()
    if raw_mp3:
        mp3_quality = normalize_mp3_quality_preset(raw_mp3)
        if mp3_quality not in _VALID_MP3_IDS:
            mp3_quality = ""
    else:
        mp3_quality = ""

    return {
        "name": name,
        "mp3_quality": mp3_quality,
        "embed_mp3_chapters": _coerce_optional_bool(src.get("embed_mp3_chapters")),
        "export_dir": str(src.get("export_dir") or "").strip(),
        "filename_prefix": str(src.get("filename_prefix") or "").strip(),
        "id3_preset_name": str(src.get("id3_preset_name") or "").strip(),
        "wordpress": _normalize_wordpress_section(src.get("wordpress")),
    }


def apply_filename_prefix(base_name: str, new_prefix: str, previous_prefix: str = "") -> str:
    """Apply or swap a Show Profile filename prefix cleanly without duplicating it."""
    base = str(base_name or "").strip()
    prev = str(previous_prefix or "").strip()
    new_p = str(new_prefix or "").strip()

    if prev and base.casefold().startswith(prev.casefold()):
        rem = base[len(prev):]
        if not prev.endswith(("_", "-", " ")) and rem.startswith(("_", "-")):
            rem = rem[1:]
        base = rem.lstrip() if prev.endswith(" ") else rem

    if not new_p:
        return base
    if not base:
        return new_p.rstrip("_- ") or new_p
    if base.casefold().startswith(new_p.casefold()):
        return base
    if new_p.endswith(("_", "-", " ")):
        return f"{new_p}{base}"
    return f"{new_p}_{base}"


def _read_raw_profiles_file(path: Path) -> Dict[str, Dict[str, Any]]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}
    # Support both {"profiles": {...}} and flat {name: {...}} payloads
    container = raw.get("profiles") if isinstance(raw.get("profiles"), dict) else raw
    out: Dict[str, Dict[str, Any]] = {}
    for k, v in container.items():
        clean_name = str(k or "").strip()
        if clean_name and isinstance(v, dict):
            out[clean_name] = normalize_show_profile(v, name_override=clean_name)
    return out


def _write_raw_profiles_file(path: Path, data: Dict[str, Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        payload = json.dumps({"version": 1, "profiles": data}, indent=2, ensure_ascii=False)
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        if callable(safe_replace):
            safe_replace(tmp_path, path)
        else:
            os.replace(str(tmp_path), str(path))
    finally:
        tmp_path.unlink(missing_ok=True)


def load_show_profiles(profiles_path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Load all saved Show Profiles sorted case-insensitively by name."""
    path = Path(profiles_path) if profiles_path is not None else get_show_profiles_path()
    raw = _read_raw_profiles_file(path)
    return {name: raw[name] for name in sorted(raw.keys(), key=lambda s: s.casefold())}


def get_show_profile(name: str, profiles_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Retrieve a single Show Profile by exact or case-insensitive name."""
    clean = str(name or "").strip()
    if not clean:
        return None
    profiles = load_show_profiles(profiles_path)
    if clean in profiles:
        return normalize_show_profile(profiles[clean], name_override=clean)
    cf = clean.casefold()
    for k, v in profiles.items():
        if k.casefold() == cf:
            return normalize_show_profile(v, name_override=k)
    return None


def save_show_profile(
    profile: Dict[str, Any],
    profiles_path: Optional[Path] = None,
    *,
    previous_name: str = "",
) -> Dict[str, Any]:
    """Create or update a Show Profile (supporting rename via `previous_name`)."""
    norm = normalize_show_profile(profile)
    if not norm["name"]:
        raise ValueError("Show Profile name cannot be empty.")
    path = Path(profiles_path) if profiles_path is not None else get_show_profiles_path()
    raw = _read_raw_profiles_file(path)
    prev = str(previous_name or "").strip()
    target_cf = norm["name"].casefold()
    prev_cf = prev.casefold() if prev else ""
    for existing_key in list(raw.keys()):
        ek_cf = existing_key.casefold()
        if existing_key != norm["name"] and (ek_cf == target_cf or (prev_cf and ek_cf == prev_cf)):
            del raw[existing_key]
    raw[norm["name"]] = norm
    _write_raw_profiles_file(path, raw)
    return normalize_show_profile(norm)


def delete_show_profile(name: str, profiles_path: Optional[Path] = None) -> bool:
    """Delete a Show Profile by exact or case-insensitive name. Returns True if removed."""
    clean = str(name or "").strip()
    if not clean:
        return False
    path = Path(profiles_path) if profiles_path is not None else get_show_profiles_path()
    raw = _read_raw_profiles_file(path)
    target_key = clean if clean in raw else None
    if target_key is None:
        clean_cf = clean.casefold()
        for existing_key in raw.keys():
            if existing_key.casefold() == clean_cf:
                target_key = existing_key
                break
    if target_key is None:
        return False
    del raw[target_key]
    _write_raw_profiles_file(path, raw)
    return True


def duplicate_show_profile(
    source_name: str,
    new_name: str,
    profiles_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Clone an existing Show Profile under `new_name`."""
    clean_new = str(new_name or "").strip()
    if not clean_new:
        raise ValueError("New Show Profile name cannot be empty.")
    src = get_show_profile(source_name, profiles_path=profiles_path)
    if src is None:
        raise KeyError(f"Show Profile '{source_name}' not found.")
    cloned = normalize_show_profile(src, name_override=clean_new)
    return save_show_profile(cloned, profiles_path=profiles_path)


def _resolve_settings_store(settings_store: Any = None, main_window: Any = None) -> Any:
    if settings_store is not None and hasattr(settings_store, "value") and hasattr(settings_store, "setValue"):
        return settings_store
    mw_store = getattr(main_window, "settings_store", None)
    if mw_store is not None and hasattr(mw_store, "value") and hasattr(mw_store, "setValue"):
        return mw_store
    try:
        from PySide6.QtCore import QSettings

        return QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    except Exception:
        return None


def get_default_show_profile_name(settings_store: Any = None, main_window: Any = None) -> str:
    """Return the user's configured default Show Profile name (or '')."""
    store = _resolve_settings_store(settings_store, main_window)
    if store is None:
        return ""
    try:
        return str(store.value(DEFAULT_SHOW_PROFILE_KEY, "") or "").strip()
    except Exception:
        return ""


def set_default_show_profile_name(name: str, settings_store: Any = None, main_window: Any = None) -> str:
    """Persist the user's default Show Profile name in QSettings."""
    clean = str(name or "").strip()
    store = _resolve_settings_store(settings_store, main_window)
    if store is not None:
        try:
            store.setValue(DEFAULT_SHOW_PROFILE_KEY, clean)
        except Exception:
            pass
    return clean


def get_active_show_profile_name(main_window: Any = None, settings_store: Any = None) -> str:
    """Resolve the active Show Profile for the current project, falling back to default."""
    proj_meta = getattr(main_window, "project_metadata", None)
    if isinstance(proj_meta, dict):
        proj_val = str(proj_meta.get("show_profile") or "").strip()
        if proj_val:
            return proj_val
    store = _resolve_settings_store(settings_store, main_window)
    if store is not None:
        try:
            val = str(store.value(ACTIVE_SHOW_PROFILE_KEY, "") or "").strip()
            if val:
                return val
            return str(store.value(DEFAULT_SHOW_PROFILE_KEY, "") or "").strip()
        except Exception:
            pass
    return ""


def set_active_show_profile_name(name: str, main_window: Any = None, settings_store: Any = None) -> str:
    """Record the active Show Profile name on the project metadata and QSettings."""
    clean = str(name or "").strip()
    proj_meta = getattr(main_window, "project_metadata", None)
    if isinstance(proj_meta, dict):
        if clean:
            proj_meta["show_profile"] = clean
        else:
            proj_meta.pop("show_profile", None)
    store = _resolve_settings_store(settings_store, main_window)
    if store is not None:
        try:
            store.setValue(ACTIVE_SHOW_PROFILE_KEY, clean)
        except Exception:
            pass
    return clean


def apply_show_profile_core(
    profile: Optional[Dict[str, Any]],
    *,
    main_window: Any = None,
    settings_store: Any = None,
    id3_presets_path: Optional[Path] = None,
    only_if_empty: bool = False,
) -> Dict[str, Any]:
    """Apply core (non-plugin) Show Profile defaults sparsely.

    Only populated fields are applied; blank/None fields are left untouched.
    When `only_if_empty=True` (used for automatic default-profile application on
    fresh projects), existing non-empty ID3 tag values on the project are also
    preserved. Returns a summary dictionary including the normalized `wordpress`
    sub-dict so plugin export destinations can consume it without core importing
    plugins.
    """
    if not isinstance(profile, dict):
        return {
            "profile_name": "",
            "mp3_quality_applied": "",
            "embed_mp3_chapters_applied": None,
            "export_dir_applied": "",
            "filename_prefix_applied": "",
            "id3_preset_applied": "",
            "id3_preset_missing": "",
            "wordpress": _normalize_wordpress_section({}),
        }

    norm = normalize_show_profile(profile)
    store = _resolve_settings_store(settings_store, main_window)

    prev_proj_profile = ""
    proj_meta_before = getattr(main_window, "project_metadata", None)
    if isinstance(proj_meta_before, dict):
        prev_proj_profile = str(proj_meta_before.get("show_profile") or "").strip()
    project_mutated = bool(isinstance(proj_meta_before, dict) and prev_proj_profile != norm["name"])

    set_active_show_profile_name(norm["name"], main_window=main_window, settings_store=store)

    mp3_applied = ""
    if norm["mp3_quality"]:
        mp3_applied = norm["mp3_quality"]
        if store is not None:
            try:
                store.setValue(MP3_EXPORT_QUALITY_KEY, mp3_applied)
            except Exception:
                pass

    chapters_applied: Optional[bool] = None
    if norm["embed_mp3_chapters"] is not None:
        chapters_applied = bool(norm["embed_mp3_chapters"])
        if store is not None:
            try:
                store.setValue("export_opt_mp3_chapters", chapters_applied)
            except Exception:
                pass

    id3_applied = ""
    id3_missing = ""
    dirty_already_marked = False
    preset_name = norm["id3_preset_name"]
    if preset_name:
        try:
            from id3_tags import (
                apply_id3_preset_to_tags,
                get_project_id3_tags,
                load_id3_presets,
                set_project_id3_tags,
            )

            presets = load_id3_presets(id3_presets_path)
            preset_tags = presets.get(preset_name)
            if preset_tags is None:
                # Case-insensitive fallback match
                cf = preset_name.casefold()
                for k, v in presets.items():
                    if k.casefold() == cf:
                        preset_tags = v
                        preset_name = k
                        break
            if preset_tags is not None:
                if main_window is not None:
                    current_tags = get_project_id3_tags(main_window)
                    if only_if_empty and isinstance(current_tags, dict):
                        filtered_preset = {
                            k: v
                            for k, v in preset_tags.items()
                            if k in ("cover_bytes", "cover_mime")
                            or not str(current_tags.get(k) or "").strip()
                        }
                        if current_tags.get("cover_bytes"):
                            filtered_preset.pop("cover_bytes", None)
                            filtered_preset.pop("cover_mime", None)
                        merged = apply_id3_preset_to_tags(current_tags, filtered_preset)
                    else:
                        merged = apply_id3_preset_to_tags(current_tags, preset_tags)
                    if merged != current_tags:
                        project_mutated = True
                        set_project_id3_tags(main_window, merged)
                        dirty_already_marked = True
                id3_applied = preset_name
            else:
                id3_missing = preset_name
        except Exception:
            id3_missing = preset_name

    if not only_if_empty and project_mutated and not dirty_already_marked and main_window is not None:
        try:
            mark_dirty = getattr(main_window, "mark_project_dirty", None)
            if callable(mark_dirty):
                mark_dirty("Apply Show Profile")
            else:
                upd_title = getattr(main_window, "update_window_title", None)
                if callable(upd_title):
                    upd_title()
        except Exception:
            pass

    return {
        "profile_name": norm["name"],
        "mp3_quality_applied": mp3_applied,
        "embed_mp3_chapters_applied": chapters_applied,
        "export_dir_applied": norm["export_dir"],
        "filename_prefix_applied": norm["filename_prefix"],
        "id3_preset_applied": id3_applied,
        "id3_preset_missing": id3_missing,
        "wordpress": dict(norm["wordpress"]),
    }


def format_profile_summary(profile: Optional[Dict[str, Any]]) -> str:
    """Build a compact plain-text summary of populated defaults in a Show Profile."""
    norm = normalize_show_profile(profile)
    parts: List[str] = []

    if norm["mp3_quality"]:
        short_map = {
            "64k_mono": "64k Mono",
            "96k_mono": "96k Mono",
            "128k": "128k",
            "192k": "192k",
            "256k": "256k",
        }
        parts.append(f"MP3: {short_map.get(norm['mp3_quality'], norm['mp3_quality'])}")

    if norm["embed_mp3_chapters"] is True:
        parts.append("Chapters: On")
    elif norm["embed_mp3_chapters"] is False:
        parts.append("Chapters: Off")

    if norm["id3_preset_name"]:
        parts.append(f"ID3: {norm['id3_preset_name']}")

    if norm["filename_prefix"]:
        parts.append(f"Prefix: {norm['filename_prefix']}")

    if norm["export_dir"]:
        parts.append(f"Folder: {Path(norm['export_dir']).name or norm['export_dir']}")

    wp = norm["wordpress"]
    wp_bits: List[str] = []
    cat_count = max(len(wp.get("category_ids") or []), len(wp.get("category_names") or []))
    if cat_count:
        wp_bits.append(f"{cat_count} cat" if cat_count == 1 else f"{cat_count} cats")
    tag_count = len(wp.get("tags") or [])
    if tag_count:
        wp_bits.append(f"{tag_count} tag" if tag_count == 1 else f"{tag_count} tags")
    auth_count = max(
        len(wp.get("author_ids") or []),
        len(wp.get("author_term_ids") or []),
        len(wp.get("author_names") or []),
    )
    if auth_count:
        wp_bits.append(f"{auth_count} author" if auth_count == 1 else f"{auth_count} authors")
    if wp.get("is_podcast") is True:
        feed_names = wp.get("podcast_feed_names") or wp.get("podcast_feeds") or []
        wp_bits.append(f"Podcast ({feed_names[0]})" if feed_names else "Podcast")
    elif wp.get("is_podcast") is False:
        wp_bits.append("Non-podcast")
    elif wp.get("podcast_feeds") or wp.get("podcast_feed_ids"):
        feed_names = wp.get("podcast_feed_names") or wp.get("podcast_feeds") or []
        wp_bits.append(f"Feed: {feed_names[0]}" if feed_names else "Feed set")

    if wp_bits:
        parts.append("WP: " + ", ".join(wp_bits))

    return " | ".join(parts) if parts else "No defaults set (all fields per-episode)"


def read_cached_wp_metadata(settings_store: Any = None) -> Dict[str, List[Dict[str, Any]]]:
    """Read cached WordPress categories, authors, and podcast feeds from QSettings.

    Purely reads persisted JSON strings from QSettings without importing any
    module from `plugins/`, preserving the core/plugin decoupling invariant.
    """
    store = _resolve_settings_store(settings_store)
    result: Dict[str, List[Dict[str, Any]]] = {
        "categories": [],
        "authors": [],
        "podcast_feeds": [],
    }
    if store is None:
        return result
    mapping = (
        ("categories", "wp_cached_categories"),
        ("authors", "wp_cached_authors"),
        ("podcast_feeds", "wp_cached_podcast_feeds"),
    )
    for out_key, qkey in mapping:
        try:
            raw = store.value(qkey, "")
            if raw:
                parsed = json.loads(str(raw))
                if isinstance(parsed, list):
                    result[out_key] = [item for item in parsed if isinstance(item, dict)]
        except Exception:
            pass
    return result


__all__ = [
    "ACTIVE_SHOW_PROFILE_KEY",
    "DEFAULT_SHOW_PROFILE_KEY",
    "apply_filename_prefix",
    "apply_show_profile_core",
    "delete_show_profile",
    "duplicate_show_profile",
    "format_profile_summary",
    "get_active_show_profile_name",
    "get_default_show_profile_name",
    "get_show_profile",
    "get_show_profiles_path",
    "load_show_profiles",
    "normalize_show_profile",
    "read_cached_wp_metadata",
    "save_show_profile",
    "set_active_show_profile_name",
    "set_default_show_profile_name",
]
