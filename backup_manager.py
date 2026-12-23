"""Unified State Serialization & Local Backup & Restore Engine.

Provides cryptographically verified settings backup archiving (SHA-256)
and local archive export/import (.rtvs-settings) for Radio & TV Segmenter.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import logging
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from core_utils import INTERNAL_APP_ID, make_dialog_maximizable, PROJECT_VERSION
except ImportError:
    try:
        from prs_shared import INTERNAL_APP_ID, make_dialog_maximizable, PROJECT_VERSION
    except Exception:
        INTERNAL_APP_ID = "RadioTVStorySegmenter"
        PROJECT_VERSION = "3.14.1"
        def make_dialog_maximizable(dlg): pass

logger = logging.getLogger(__name__)

BACKUP_FORMAT_IDENTIFIER = "RadioTVStorySegmenter-Backup"
BACKUP_SCHEMA_VERSION = "3.9.0"

# Declarative single source of truth for persistent user-data JSON files in get_app_data_dir().
# Enforced by scripts/static_audit_rules_ext.py:check_app_data_store_registry().
USER_DATA_STORES: Tuple[Dict[str, str], ...] = (
    {"key": "voice_profiles", "filename": "voice_profiles.json", "label": "Station Voice Profiles"},
    {"key": "id3_presets", "filename": "id3_presets.json", "label": "ID3 Show Presets"},
    {"key": "show_profiles", "filename": "show_profiles.json", "label": "Show Profiles"},
)

# Ephemeral IPC / scratch JSON files under get_app_data_dir() intentionally excluded from backups.
EPHEMERAL_APP_DATA_JSON_FILES: frozenset[str] = frozenset({
    "reaper_ipc/reaper_processed_audio.json",
    "reaper_ipc/latest_clip_cue.json",
    "reaper_ipc/latest_transcript_index.json",
    "reaper_ipc/rtvs_dialogue_push.json",
    "reaper_ipc/reaper_editorial_pull.json",
    "reaper_ipc/reaper_live_playhead.json",
    "reaper_ipc/rtvs_reaper_seek_cmd.json",
    "reaper_processed_audio.json",
    "latest_clip_cue.json",
    "latest_transcript_index.json",
    "rtvs_dialogue_push.json",
    "reaper_editorial_pull.json",
    "reaper_live_playhead.json",
    "rtvs_reaper_seek_cmd.json",
})

# Machine-specific local paths skipped on restore if they do not exist on the target computer.
_MACHINE_SPECIFIC_PATH_PREF_KEYS: frozenset[str] = frozenset({
    "default_projects_dir",
    "reaper_executable_path",
    "models_storage_dir",
    "last_opened_project",
    "export_opt_custom_dir",
    "batch_custom_dir",
    "reaper_rpp_custom_dir",
})

# Sensitive login credential keys excluded from both backup export and restore
# (WordPress Site URL `wp_site_url` is intentionally preserved for station setup).
_EXCLUDED_CREDENTIAL_PREF_KEYS: frozenset[str] = frozenset({
    "wp_username",
})
_EXCLUDED_CREDENTIAL_PREF_PREFIXES: Tuple[str, ...] = (
    "wp_pass_",
)


def _is_excluded_credential_pref_key(key: str) -> bool:
    """Return True if *key* stores login credentials that must never enter backups."""
    if not isinstance(key, str):
        return False
    norm = key.strip().lstrip("/").lower()
    return norm in _EXCLUDED_CREDENTIAL_PREF_KEYS or any(
        norm.startswith(prefix) for prefix in _EXCLUDED_CREDENTIAL_PREF_PREFIXES
    )


def _resolve_app_data_dir(app_data_dir: Optional[Path] = None) -> Path:
    if app_data_dir is not None:
        return Path(app_data_dir)
    try:
        from core_utils import get_app_data_dir
        return Path(get_app_data_dir())
    except Exception:
        return Path.home() / ".radiotvsegmenter"


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        content = json.dumps(payload, indent=2, ensure_ascii=False)
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        try:
            from core_utils import safe_replace
            safe_replace(tmp_path, path)
        except Exception:
            os.replace(str(tmp_path), str(path))
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


def _count_store_entries(store_key: str, raw_obj: Any) -> int:
    if raw_obj is None:
        return 0
    if store_key in ("voice_profiles", "show_profiles"):
        if isinstance(raw_obj, dict) and isinstance(raw_obj.get("profiles"), (dict, list)):
            return len(raw_obj["profiles"])
        if isinstance(raw_obj, (dict, list)):
            return len(raw_obj)
        return 0
    if isinstance(raw_obj, dict):
        return len(raw_obj)
    if isinstance(raw_obj, list):
        return len(raw_obj)
    return 0


def serialize_user_data_stores(app_data_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Read all registered persistent user-data JSON stores from app data dir."""
    base_dir = _resolve_app_data_dir(app_data_dir)
    out: Dict[str, Any] = {}
    for spec in USER_DATA_STORES:
        fpath = base_dir / spec["filename"]
        if not fpath.is_file():
            continue
        try:
            parsed = json.loads(fpath.read_text(encoding="utf-8"))
            if isinstance(parsed, (dict, list)) and len(parsed) > 0:
                out[spec["key"]] = parsed
        except Exception as exc:
            logger.warning(f"Failed reading user data store '{spec['filename']}': {exc}")
    return out


def compute_data_checksum(data: Dict[str, Any]) -> str:
    """Computes a deterministic SHA-256 checksum over normalized JSON serialization of data."""
    canonical_json = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()


def serialize_preferences(settings_store=None) -> Dict[str, Any]:
    """Extracts all persistent preferences from QSettings while safely coercing values."""
    if settings_store is None:
        try:
            from PySide6.QtCore import QSettings
            settings_store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        except Exception:
            return {}

    prefs: Dict[str, Any] = {}
    try:
        keys = settings_store.allKeys() if hasattr(settings_store, "allKeys") else []
        for k in keys:
            if k.startswith("keyboard_shortcuts/"):
                continue
            if _is_excluded_credential_pref_key(k):
                continue
            val = settings_store.value(k)
            if isinstance(val, (str, int, float, bool, list, dict)) or val is None:
                prefs[k] = val
            else:
                # Skip opaque Qt binary/geometry objects (QByteArray, QRect, QSize)
                # so backup restore never overwrites them with Python repr strings.
                continue
    except Exception as exc:
        logger.warning(f"Error enumerating preferences: {exc}")
    return prefs


def serialize_keyboard_shortcuts(settings_store=None, shortcuts_mgr=None) -> Dict[str, str]:
    """Extracts custom keyboard shortcut keybindings from ShortcutsManager or QSettings."""
    shortcuts: Dict[str, str] = {}
    if shortcuts_mgr is not None and hasattr(shortcuts_mgr, "custom_shortcuts"):
        shortcuts = dict(shortcuts_mgr.custom_shortcuts)
    elif settings_store is not None:
        try:
            settings_store.beginGroup("keyboard_shortcuts")
            try:
                for k in settings_store.allKeys():
                    shortcuts[k] = str(settings_store.value(k, ""))
            finally:
                settings_store.endGroup()
        except Exception:
            pass
    else:
        try:
            from PySide6.QtCore import QSettings
            store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
            store.beginGroup("keyboard_shortcuts")
            try:
                for k in store.allKeys():
                    shortcuts[k] = str(store.value(k, ""))
            finally:
                store.endGroup()
        except Exception:
            pass
    return shortcuts


def serialize_glossary(settings_store=None) -> List[Dict[str, Any]]:
    """Extracts shared terminology glossary entries."""
    try:
        from terminology import load_glossary
        return load_glossary(settings_store=settings_store)
    except Exception:
        return []


def serialize_models_inventory(models_dir_override: str | Path | None = None) -> List[Dict[str, Any]]:
    """Extracts installed local model metadata."""
    models: List[Dict[str, Any]] = []
    try:
        md = str(models_dir_override) if models_dir_override is not None else None
        if md is None:
            try:
                from core_utils import get_models_storage_dir
                md = str(get_models_storage_dir())
            except (ImportError, AttributeError):
                pass

            if not md:
                try:
                    from prs_shared import models_dir
                    md = str(models_dir())
                except Exception:
                    pass

        if md and os.path.exists(md):
            def _scandir_size(root_p: str) -> int:
                total = 0
                try:
                    with os.scandir(root_p) as it:
                        for ent in it:
                            try:
                                if ent.is_file(follow_symlinks=False):
                                    total += ent.stat(follow_symlinks=False).st_size
                                elif ent.is_dir(follow_symlinks=False):
                                    total += _scandir_size(ent.path)
                            except OSError:
                                pass
                except OSError:
                    pass
                return total

            for entry in sorted(os.listdir(md)):
                entry_path = os.path.join(md, entry)
                if os.path.isdir(entry_path):
                    size_mb = round(_scandir_size(entry_path) / (1024 * 1024), 2)
                    models.append({
                        "name": entry,
                        "type": "directory",
                        "size_mb": size_mb,
                    })
    except Exception:
        pass
    return models


def serialize_plugin_states(settings_store=None) -> Dict[str, Any]:
    """Extracts enabled states for installed plugins."""
    plugins_state: Dict[str, Any] = {}
    known_plugins = ["youtube", "wordpress", "translation"]
    if settings_store is None:
        try:
            from PySide6.QtCore import QSettings
            settings_store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        except Exception:
            pass

    for pid in known_plugins:
        enabled = True
        if settings_store is not None:
            val = settings_store.value(f"plugin_{pid}_enabled", True)
            enabled = str(val).lower() in {"1", "true", "yes"} if isinstance(val, str) else bool(val)
        plugins_state[pid] = {"enabled": enabled}
    return plugins_state


def create_backup_payload(
    settings_store=None,
    shortcuts_mgr=None,
    main_window=None,
    app_data_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Creates a unified, cryptographically verified state backup payload dictionary."""
    data = {
        "preferences": serialize_preferences(settings_store),
        "keyboard_shortcuts": serialize_keyboard_shortcuts(settings_store, shortcuts_mgr),
        "glossary": serialize_glossary(settings_store),
        "models_inventory": serialize_models_inventory(),
        "plugins": serialize_plugin_states(settings_store),
    }
    data.update(serialize_user_data_stores(app_data_dir))

    checksum = compute_data_checksum(data)
    payload = {
        "format": BACKUP_FORMAT_IDENTIFIER,
        "schema_version": BACKUP_SCHEMA_VERSION,
        "app_version": PROJECT_VERSION,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "platform": sys.platform,
        "archive_checksum": checksum,
        "data": data,
    }
    return payload


def verify_backup_payload(payload_raw: Any) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Validates structure, format identifier, and SHA-256 cryptographic checksum."""
    if isinstance(payload_raw, (bytes, bytearray)):
        try:
            payload_raw = payload_raw.decode("utf-8")
        except Exception as exc:
            return False, f"Failed to decode payload bytes: {exc}", None

    if isinstance(payload_raw, str):
        try:
            payload = json.loads(payload_raw)
        except Exception as exc:
            return False, f"Invalid JSON payload: {exc}", None
    elif isinstance(payload_raw, dict):
        payload = payload_raw
    else:
        return False, "Unsupported payload container", None

    if not isinstance(payload, dict):
        return False, "Backup payload root must be a JSON object", None

    fmt = payload.get("format")
    if fmt != BACKUP_FORMAT_IDENTIFIER:
        return False, f"Unrecognized backup format: '{fmt}' (expected '{BACKUP_FORMAT_IDENTIFIER}')", None

    expected_checksum = payload.get("archive_checksum")
    data = payload.get("data")
    if not isinstance(data, dict):
        return False, "Backup payload missing 'data' container", None

    computed_checksum = compute_data_checksum(data)
    if expected_checksum != computed_checksum:
        return (
            False,
            f"Cryptographic integrity failure: SHA-256 digest mismatch (computed {computed_checksum[:12]}..., expected {str(expected_checksum)[:12]}...)",
            None,
        )

    return True, "Integrity verified (SHA-256 match)", payload


def apply_backup_payload(
    payload: Dict[str, Any],
    main_window=None,
    settings_store=None,
    shortcuts_mgr=None,
    app_data_dir: Optional[Path] = None,
) -> Tuple[bool, List[str]]:
    """Applies a verified backup payload to system settings, shortcuts, glossary, and user data stores."""
    valid, msg, validated_payload = verify_backup_payload(payload)
    if not valid or not validated_payload:
        return False, [f"Validation error: {msg}"]

    data = validated_payload.get("data", {})
    restored_items: List[str] = []

    if settings_store is None:
        try:
            from PySide6.QtCore import QSettings
            settings_store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        except Exception:
            pass

    # 1. Preferences
    prefs = data.get("preferences", {})
    if isinstance(prefs, dict) and prefs and settings_store is not None:
        restored_pref_count = 0
        skipped_paths_count = 0
        for k, v in prefs.items():
            if _is_excluded_credential_pref_key(k):
                continue
            # Guard against legacy backups that serialized Qt binary objects as repr strings
            if isinstance(v, str) and (v.startswith("PySide6.QtCore.QByteArray(") or v.startswith("PySide6.QtCore.QRect(") or v.startswith("PySide6.QtCore.QSize(")):
                continue
            if k in _MACHINE_SPECIFIC_PATH_PREF_KEYS and isinstance(v, str) and v.strip():
                try:
                    if not Path(v.strip()).exists():
                        skipped_paths_count += 1
                        continue
                except Exception:
                    skipped_paths_count += 1
                    continue
            try:
                settings_store.setValue(k, v)
                restored_pref_count += 1
            except Exception as exc:
                logger.warning(f"Failed restoring preference '{k}': {exc}")
        if hasattr(settings_store, "sync"):
            settings_store.sync()
        pref_summary = f"Preferences ({restored_pref_count} keys restored"
        if skipped_paths_count:
            pref_summary += f", {skipped_paths_count} missing local path(s) skipped"
        pref_summary += ")"
        restored_items.append(pref_summary)

    # 2. Keyboard Shortcuts
    shortcuts = data.get("keyboard_shortcuts")
    if isinstance(shortcuts, dict):
        if settings_store is not None:
            try:
                settings_store.beginGroup("keyboard_shortcuts")
                try:
                    existing_keys = list(settings_store.allKeys())
                    validated = {str(k): str(v) for k, v in shortcuts.items() if k is not None and v is not None}
                    for k, v in validated.items():
                        settings_store.setValue(k, v)
                    for k in existing_keys:
                        if k not in validated:
                            settings_store.remove(k)
                finally:
                    settings_store.endGroup()
                if hasattr(settings_store, "sync"):
                    settings_store.sync()
            except Exception as exc:
                logger.warning(f"Failed restoring keyboard shortcuts: {exc}")
        eff_shortcuts_mgr = shortcuts_mgr or (getattr(main_window, "shortcuts_manager", None) if main_window is not None else None)
        if eff_shortcuts_mgr is not None:
            try:
                if hasattr(eff_shortcuts_mgr, "reload_shortcuts"):
                    eff_shortcuts_mgr.reload_shortcuts()
                else:
                    if hasattr(eff_shortcuts_mgr, "load"):
                        eff_shortcuts_mgr.load()
                    if main_window is not None and hasattr(eff_shortcuts_mgr, "apply_to_window"):
                        eff_shortcuts_mgr.apply_to_window(main_window)
                if hasattr(eff_shortcuts_mgr, "shortcutsChanged"):
                    eff_shortcuts_mgr.shortcutsChanged.emit()
            except Exception as exc:
                logger.warning(f"Failed applying restored shortcuts: {exc}")
        restored_items.append(f"Keyboard Shortcuts ({len(shortcuts)} custom overrides restored)")

    # 3. Glossary
    glossary = data.get("glossary", [])
    if glossary is not None and settings_store is not None:
        try:
            settings_store.setValue("glossary", json.dumps(glossary))
            if hasattr(settings_store, "sync"):
                settings_store.sync()
        except Exception:
            pass
        if main_window is not None:
            try:
                main_window.glossary = [dict(e) for e in glossary if isinstance(e, dict)]
            except Exception:
                pass
            if hasattr(main_window, "apply_glossary_to_whisper_context"):
                try:
                    main_window.apply_glossary_to_whisper_context()
                except Exception:
                    pass
            try:
                from spellcheck_widgets import refresh_all_spellcheckers
                refresh_all_spellcheckers(main_window=main_window)
            except Exception:
                pass
        restored_items.append(f"Glossary ({len(glossary)} entries restored)")

    # 4. Plugins
    plugins_data = data.get("plugins", {})
    if plugins_data and settings_store is not None:
        for pid, pconf in plugins_data.items():
            if isinstance(pconf, dict) and "enabled" in pconf:
                settings_store.setValue(f"plugin_{pid}_enabled", pconf["enabled"])
        if hasattr(settings_store, "sync"):
            settings_store.sync()
        restored_items.append(f"Plugin States ({len(plugins_data)} plugins configured)")

    # 4b. Registered User Data Stores (Voice Profiles, ID3 Show Presets, Show Profiles)
    target_data_dir = _resolve_app_data_dir(app_data_dir)
    for spec in USER_DATA_STORES:
        key = spec["key"]
        raw_store = data.get(key)
        if not isinstance(raw_store, (dict, list)) or len(raw_store) == 0:
            continue
        try:
            _write_json_atomic(target_data_dir / spec["filename"], raw_store)
            cnt = _count_store_entries(key, raw_store)
            restored_items.append(f"{spec['label']} ({cnt} restored)")
            if main_window is not None:
                if key == "voice_profiles":
                    vp_store = getattr(main_window, "voice_profile_store", None)
                    if vp_store is not None and callable(getattr(vp_store, "load", None)):
                        vp_store.load()
                    try:
                        from spellcheck_widgets import refresh_all_spellcheckers
                        refresh_all_spellcheckers(main_window=main_window)
                    except Exception:
                        pass
                elif key == "show_profiles":
                    active_exp = getattr(main_window, "_active_export_dialog", None)
                    if active_exp is not None and callable(getattr(active_exp, "refresh_show_profiles", None)):
                        active_exp.refresh_show_profiles()
        except Exception as exc:
            logger.warning(f"Failed restoring user data store '{spec['filename']}': {exc}")

    # 5. Live UI Refresh
    if main_window is not None:
        if hasattr(main_window, "show_timestamps") and settings_store is not None:
            main_window.show_timestamps = str(settings_store.value("show_timestamps", "true")).lower() in {"1", "true", "yes"}
            if hasattr(main_window, "show_timestamps_action"):
                main_window.show_timestamps_action.setChecked(main_window.show_timestamps)
        if hasattr(main_window, "show_milliseconds") and settings_store is not None:
            main_window.show_milliseconds = str(settings_store.value("show_milliseconds", "false")).lower() in {"1", "true", "yes"}
            if hasattr(main_window, "show_milliseconds_action"):
                main_window.show_milliseconds_action.setChecked(main_window.show_milliseconds)
        if hasattr(main_window, "silence_threshold") and settings_store is not None:
            main_window.silence_threshold = float(settings_store.value("silence_threshold", 3.0) or 3.0)
        if hasattr(main_window, "lead_in_padding") and settings_store is not None:
            main_window.lead_in_padding = float(settings_store.value("lead_in_padding", 0.5) or 0.5)
        if hasattr(main_window, "story_detection_mode") and settings_store is not None:
            main_window.story_detection_mode = str(settings_store.value("story_detection_mode", "voice") or "voice")
            if hasattr(main_window, "update_story_segment_terminology"):
                try:
                    main_window.update_story_segment_terminology()
                except Exception:
                    pass
        if hasattr(main_window, "enable_audio_fades") and settings_store is not None:
            main_window.enable_audio_fades = str(settings_store.value("enable_audio_fades", "false")).lower() in {"1", "true", "yes"}
            if hasattr(main_window, "timeline") and hasattr(main_window.timeline, "canvas"):
                main_window.timeline.canvas.show_audio_fades = main_window.enable_audio_fades
                main_window.timeline.canvas.update()
        if hasattr(main_window, "preview_audio_fades") and settings_store is not None:
            main_window.preview_audio_fades = str(settings_store.value("preview_audio_fades", "false")).lower() in {"1", "true", "yes"}
        if hasattr(main_window, "skip_seconds") and settings_store is not None:
            try:
                main_window.skip_seconds = int(settings_store.value("skip_seconds", 5) or 5)
                if hasattr(main_window, "timeline"):
                    main_window.timeline.set_skip_seconds(main_window.skip_seconds)
            except Exception:
                pass
        if hasattr(main_window, "render_transcript"):
            try:
                main_window.render_transcript()
            except Exception:
                pass
        if hasattr(main_window, "log_activity"):
            main_window.log_activity(f"[SYSTEM] Restored backup archive ({', '.join(restored_items)})", mark_dirty=False)

    return True, restored_items


def export_local_backup(
    target_path: str | Path,
    settings_store=None,
    shortcuts_mgr=None,
    main_window=None,
) -> Tuple[bool, str]:
    """Writes a verified state backup archive to a local file atomically."""
    tmp_path = None
    try:
        from core_utils import safe_replace
        payload = create_backup_payload(settings_store, shortcuts_mgr, main_window)
        p = Path(target_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(payload, indent=2, ensure_ascii=False)
        tmp_path = p.with_name(f".{p.name}.{os.getpid()}.tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        safe_replace(tmp_path, p)
        return True, str(p)
    except Exception as exc:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass
        return False, str(exc)


def restore_local_backup(
    source_path: str | Path,
    main_window=None,
    settings_store=None,
    shortcuts_mgr=None,
) -> Tuple[bool, str, List[str]]:
    """Restores settings and configurations from a local backup file."""
    try:
        p = Path(source_path)
        if not p.is_file():
            return False, f"File does not exist: {p}", []
        raw_text = p.read_text(encoding="utf-8")
        valid, msg, payload = verify_backup_payload(raw_text)
        if not valid or not payload:
            return False, msg, []
        success, items = apply_backup_payload(
            payload,
            main_window=main_window,
            settings_store=settings_store,
            shortcuts_mgr=shortcuts_mgr,
        )
        if not success:
            return False, f"Failed to restore items: {', '.join(items)}", []
        return True, "Backup successfully restored", items
    except Exception as exc:
        return False, str(exc), []


# --- PySide6 Backup & Restore Center Dialog ---

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QDialog,
        QVBoxLayout,
        QHBoxLayout,
        QLabel,
        QPushButton,
        QTabWidget,
        QWidget,
        QFileDialog,
        QMessageBox,
        QGroupBox,
        QTextEdit,
    )
    HAS_QT = True
except ImportError:
    HAS_QT = False


if HAS_QT:
    class BackupRestoreDialog(QDialog):
        """Modal Dialog for Local System Settings Backup & Restore."""

        def __init__(self, parent=None):
            super().__init__(parent)
            self.main_window = parent
            self.setWindowTitle("Backup & Restore Center")
            self.setMinimumSize(720, 520)
            self.resize(840, 630)
            make_dialog_maximizable(self)
            self._setup_ui()
            self._refresh_local_summary()
            try:
                from ui_i18n import get_ui_language, localize_widget_tree
                localize_widget_tree(self, get_ui_language(parent))
            except Exception:
                pass

        def _setup_ui(self):
            layout = QVBoxLayout(self)
            layout.setContentsMargins(16, 16, 16, 16)
            layout.setSpacing(12)

            # Header
            header_lbl = QLabel("<h2>Backup & Restore Center</h2>", self)
            header_lbl.setStyleSheet("color: #38bdf8; margin-bottom: 2px;")
            layout.addWidget(header_lbl)

            desc_lbl = QLabel(
                "Export and restore your preferences, keyboard shortcuts, glossary, station voice profiles, "
                "ID3 show presets (with cover art), show profiles, and plugin states as a single "
                ".rtvs-settings backup file.",
                self,
            )
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color: #94a3b8; font-size: 13px; margin-bottom: 6px;")
            layout.addWidget(desc_lbl)

            # Current state summary card
            self.summary_box = QGroupBox("Active System State Summary", self)
            box_layout = QVBoxLayout(self.summary_box)
            self.summary_label = QLabel("Analyzing current state...", self.summary_box)
            self.summary_label.setWordWrap(True)
            self.summary_label.setStyleSheet("color: #cbd5e1; font-size: 13px;")
            box_layout.addWidget(self.summary_label)
            layout.addWidget(self.summary_box)

            # Actions Box
            actions_box = QGroupBox("Backup && Restore Actions", self)
            act_layout = QHBoxLayout(actions_box)
            act_layout.setSpacing(12)

            self.btn_export_local = QPushButton("Backup Settings...", actions_box)
            self.btn_export_local.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 8px 14px;")
            self.btn_export_local.clicked.connect(lambda _checked=False: self._on_export_local())
            act_layout.addWidget(self.btn_export_local)

            self.btn_restore_local = QPushButton("Restore from Backup...", actions_box)
            self.btn_restore_local.setStyleSheet("background-color: #334155; color: white; font-weight: bold; padding: 8px 14px;")
            self.btn_restore_local.clicked.connect(lambda _checked=False: self._on_restore_local())
            act_layout.addWidget(self.btn_restore_local)

            self.btn_restore_defaults = QPushButton("Restore System Defaults...", actions_box)
            self.btn_restore_defaults.setStyleSheet("background-color: #475569; color: white; font-weight: bold; padding: 8px 14px;")
            self.btn_restore_defaults.setToolTip("Reset system preferences, shortcuts, and configurations back to factory defaults.")
            def _on_restore_defaults_clicked(_checked=False):
                if self.main_window and hasattr(self.main_window, "open_restore_system_defaults_dialog"):
                    self.main_window.open_restore_system_defaults_dialog()
                    self._refresh_local_summary()
            self.btn_restore_defaults.clicked.connect(_on_restore_defaults_clicked)
            act_layout.addWidget(self.btn_restore_defaults)

            layout.addWidget(actions_box)

            # Status log
            layout.addWidget(QLabel("<b>Operation Log & Verification:</b>", self))
            self.log_text = QTextEdit(self)
            self.log_text.setReadOnly(True)
            self.log_text.setStyleSheet("background-color: #0f172a; color: #cbd5e1; font-family: monospace; font-size: 11px;")
            layout.addWidget(self.log_text, 1)

            # Close button
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            close_btn = QPushButton("Close", self)
            close_btn.clicked.connect(lambda _checked=False: self.accept())
            btn_row.addWidget(close_btn)
            layout.addLayout(btn_row)

        def _refresh_local_summary(self):
            prefs = serialize_preferences()
            shortcuts = serialize_keyboard_shortcuts()
            glossary = serialize_glossary()
            models = serialize_models_inventory()
            plugins = serialize_plugin_states()
            stores = serialize_user_data_stores()
            vp_count = _count_store_entries("voice_profiles", stores.get("voice_profiles"))
            id3_count = _count_store_entries("id3_presets", stores.get("id3_presets"))
            sp_count = _count_store_entries("show_profiles", stores.get("show_profiles"))

            summary = (
                f"• Preferences: <b>{len(prefs)}</b> persistent keys<br>"
                f"• Custom Keyboard Shortcuts: <b>{len(shortcuts)}</b> overrides<br>"
                f"• Glossary Rules: <b>{len(glossary)}</b> custom terms<br>"
                f"• Station Voice Profiles: <b>{vp_count}</b> saved voices<br>"
                f"• ID3 Show Presets: <b>{id3_count}</b> presets (with embedded cover art)<br>"
                f"• Show Profiles: <b>{sp_count}</b> saved shows<br>"
                f"• Downloaded Models: <b>{len(models)}</b> model packages<br>"
                f"• Active Plugins: <b>{len(plugins)}</b> extensions"
            )
            self.summary_label.setText(summary)

        def _on_export_local(self):
            now_str = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
            default_name = f"RTVS_Settings_{now_str}.rtvs-settings"
            save_path, _ = QFileDialog.getSaveFileName(
                self,
                "Backup Settings",
                default_name,
                "RTVS Settings (*.rtvs-settings *.rtvs-preferences *.rtvs-backup);;JSON Files (*.json);;All Files (*)",
            )
            if not save_path:
                return

            ok, err = export_local_backup(save_path, main_window=self.main_window)
            if ok:
                cs = ""
                try:
                    cs = json.loads(Path(save_path).read_text(encoding="utf-8")).get("archive_checksum", "")
                except Exception:
                    pass
                self.log_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Exported settings file: {save_path}")
                self.log_text.append(f"       SHA-256 Digest: {cs}")
                QMessageBox.information(
                    self,
                    "Settings Export Complete",
                    f"Successfully created verified settings archive:\n\n{save_path}\n\nSHA-256 Digest: {cs[:16]}...",
                )
            else:
                self.log_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Export failed: {err}")
                QMessageBox.critical(self, "Export Failed", f"Failed to export settings:\n{err}")

        def _on_restore_local(self):
            open_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select RTVS Settings File",
                "",
                "RTVS Settings (*.rtvs-settings *.rtvs-preferences *.rtvs-backup);;JSON Files (*.json);;All Files (*)",
            )
            if not open_path:
                return

            try:
                raw_text = Path(open_path).read_text(encoding="utf-8")
                valid, msg, payload = verify_backup_payload(raw_text)
                if not valid or not payload:
                    QMessageBox.critical(self, "Integrity Verification Failed", f"Invalid settings file:\n{msg}")
                    return

                data = payload.get("data", {})
                p_count = len(data.get("preferences", {}))
                s_count = len(data.get("keyboard_shortcuts", {}))
                g_count = len(data.get("glossary", []))
                cs = payload.get("archive_checksum", "")[:16]

                confirm = QMessageBox.question(
                    self,
                    "Confirm State Restore",
                    f"Verified settings from v{payload.get('app_version', 'unknown')} ({payload.get('created_at', '')[:10]}):\n\n"
                    f"• {p_count} Preferences\n"
                    f"• {s_count} Custom Keyboard Shortcuts\n"
                    f"• {g_count} Glossary Entries\n"
                    f"• Cryptographic SHA-256: {cs}...\n\n"
                    "Would you like to restore this configuration into the application?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if confirm != QMessageBox.StandardButton.Yes:
                    return

                ok, items = apply_backup_payload(payload, main_window=self.main_window)
                if ok:
                    self.log_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Restored settings from {open_path}")
                    for it in items:
                        self.log_text.append(f"       + {it}")
                    self._refresh_local_summary()
                    QMessageBox.information(
                        self,
                        "Restore Successful",
                        f"State successfully restored:\n\n• " + "\n• ".join(items),
                    )
                else:
                    err_msg = ", ".join(items) if items else "Unknown restore error"
                    self.log_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Restore failed: {err_msg}")
                    QMessageBox.critical(self, "Restore Failed", f"Restore error:\n{err_msg}")
            except Exception as exc:
                QMessageBox.critical(self, "Restore Error", f"Unexpected error reading backup:\n{exc}")
