"""Compact Show Profile selector bar & wiring helper for UnifiedExportDialog.

Kept in a dedicated submodule so `export/dialog.py` stays clean while providing
one-click Show Profile switching across Local Files (MP3 quality, chapters,
ID3 Show Preset) and plugin destinations (such as WordPress defaults) via the
plugin-decoupled `ExportDestination.apply_show_profile()` hook.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QWidget

from prs_shared import INTERNAL_APP_ID
from show_profiles import (
    apply_filename_prefix,
    apply_show_profile_core,
    format_profile_summary,
    get_active_show_profile_name,
    get_default_show_profile_name,
    get_show_profile,
    load_show_profiles,
    set_active_show_profile_name,
)


def attach_show_profile_controls(
    dialog: Any,
    parent_widget: QWidget,
    target_layout: QHBoxLayout,
    *,
    btn_qss: str = "",
) -> None:
    """Attach the inline Show Profile dropdown + Manage button to `UnifiedExportDialog`."""
    dialog._syncing_show_profile = False

    lbl = QLabel("<b>Show Profile:</b>", parent_widget)
    dialog.show_profile_label = lbl

    combo = QComboBox(parent_widget)
    combo.setMinimumWidth(160)
    combo.setToolTip(
        "Switch between saved Show Profiles to apply recurring MP3 quality, "
        "ID3 Show Preset, and optional WordPress defaults in one click. "
        "Fields left blank in a profile remain untouched."
    )
    dialog.show_profile_combo = combo

    manage_btn = QPushButton("Manage...", parent_widget)
    manage_btn.setToolTip("Create, edit, duplicate, or delete Show Profiles in Preferences.")
    if btn_qss:
        manage_btn.setStyleSheet(btn_qss)
    dialog.manage_show_profiles_btn = manage_btn

    target_layout.addSpacing(10)
    target_layout.addWidget(lbl)
    target_layout.addWidget(combo, 1)
    target_layout.addWidget(manage_btn)

    combo.currentIndexChanged.connect(lambda _idx: _on_show_profile_combo_changed(dialog))
    manage_btn.clicked.connect(lambda _checked=False: _open_show_profiles_manager(dialog))

    refresh_show_profiles_combo(dialog, apply_if_default=False)


def _get_settings_store(dialog: Any) -> Any:
    mw = getattr(dialog, "main_window", None)
    store = getattr(mw, "settings_store", None)
    if store is not None and hasattr(store, "value") and hasattr(store, "setValue"):
        return store
    return QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)


def refresh_show_profiles_combo(
    dialog: Any,
    *,
    select_name: Optional[str] = None,
    apply_if_default: bool = False,
) -> None:
    """Repopulate `dialog.show_profile_combo` from `show_profiles.json`."""
    combo = getattr(dialog, "show_profile_combo", None)
    if combo is None:
        return
    mw = getattr(dialog, "main_window", None)
    store = _get_settings_store(dialog)
    profiles = load_show_profiles()

    if select_name is not None:
        target = str(select_name or "").strip()
    else:
        target = get_active_show_profile_name(main_window=mw, settings_store=store)

    none_label = "(None — Custom)"
    try:
        from ui_i18n import get_ui_language, tr_ui

        none_label = tr_ui(none_label, get_ui_language(mw))
    except Exception:
        pass

    dialog._syncing_show_profile = True
    try:
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(none_label, "")
        for name, prof in profiles.items():
            combo.addItem(name, name)
            idx = combo.count() - 1
            combo.setItemData(idx, format_profile_summary(prof), Qt.ItemDataRole.ToolTipRole)
        chosen_idx = combo.findData(target) if target else 0
        combo.setCurrentIndex(chosen_idx if chosen_idx >= 0 else 0)
        _update_combo_tooltip(combo, profiles)
    finally:
        combo.blockSignals(False)
        dialog._syncing_show_profile = False

    if apply_if_default and combo.currentData():
        apply_selected_show_profile(dialog, str(combo.currentData()))


def _update_combo_tooltip(combo: QComboBox, profiles: Dict[str, Dict[str, Any]]) -> None:
    cur = str(combo.currentData() or "").strip()
    if cur and cur in profiles:
        combo.setToolTip(
            f"Active Show Profile: {cur}\n{format_profile_summary(profiles[cur])}\n\n"
            "Fields left blank in this profile remain untouched."
        )
    else:
        combo.setToolTip(
            "Switch between saved Show Profiles to apply recurring MP3 quality, "
            "ID3 Show Preset, and optional WordPress defaults in one click. "
            "Fields left blank in a profile remain untouched."
        )


def apply_selected_show_profile(
    dialog: Any,
    profile_name: str,
    *,
    only_if_empty: bool = False,
) -> Dict[str, Any]:
    """Apply a named Show Profile across Local Files UI and all plugin export destinations."""
    mw = getattr(dialog, "main_window", None)
    store = _get_settings_store(dialog)
    clean_name = str(profile_name or "").strip()

    if not clean_name:
        prev_prefix = str(getattr(dialog, "_applied_show_profile_prefix", "") or "")
        if prev_prefix:
            for edit_attr in ("filename_edit", "tl_filename_edit"):
                edit = getattr(dialog, edit_attr, None)
                if edit is not None and hasattr(edit, "text") and hasattr(edit, "setText"):
                    updated = apply_filename_prefix(edit.text().strip(), "", previous_prefix=prev_prefix)
                    if updated != edit.text().strip():
                        edit.setText(updated)
            dialog._applied_show_profile_prefix = ""
        set_active_show_profile_name("", main_window=mw, settings_store=store)
        _update_combo_tooltip(dialog.show_profile_combo, load_show_profiles())
        return {"profile_name": ""}

    profile = get_show_profile(clean_name)
    if profile is None:
        return {"profile_name": ""}

    summary = apply_show_profile_core(
        profile,
        main_window=mw,
        settings_store=store,
        only_if_empty=only_if_empty,
    )

    # Reflect optional MP3 quality & chapter settings directly in Local Files controls
    if summary.get("mp3_quality_applied") and hasattr(dialog, "mp3_quality_combo"):
        combo_q = dialog.mp3_quality_combo
        q_idx = combo_q.findData(summary["mp3_quality_applied"])
        if q_idx >= 0:
            combo_q.blockSignals(True)
            combo_q.setCurrentIndex(q_idx)
            combo_q.blockSignals(False)
    if summary.get("embed_mp3_chapters_applied") is not None and hasattr(dialog, "cb_mp3_chapters"):
        dialog.cb_mp3_chapters.setChecked(bool(summary["embed_mp3_chapters_applied"]))
        if callable(getattr(dialog, "_sync_media_controls", None)):
            dialog._sync_media_controls()

    # Apply optional default output folder (sparse: blank leaves current folder untouched)
    export_dir_val = str(summary.get("export_dir_applied") or "").strip()
    if export_dir_val:
        for radio_attr, edit_attr in (
            ("loc_radio_custom", "loc_custom_path_edit"),
            ("tl_loc_radio_custom", "tl_custom_path_edit"),
        ):
            radio = getattr(dialog, radio_attr, None)
            edit = getattr(dialog, edit_attr, None)
            if radio is None or edit is None:
                continue
            has_existing = bool(radio.isChecked() and edit.text().strip())
            if not only_if_empty or not has_existing:
                edit.setText(export_dir_val)
                radio.setChecked(True)

    # Apply optional filename prefix (idempotent swap; blank leaves current name untouched)
    new_prefix = str(summary.get("filename_prefix_applied") or "").strip()
    prev_prefix = str(getattr(dialog, "_applied_show_profile_prefix", "") or "")
    if new_prefix:
        for edit_attr in ("filename_edit", "tl_filename_edit"):
            edit = getattr(dialog, edit_attr, None)
            if edit is None or not hasattr(edit, "text") or not hasattr(edit, "setText"):
                continue
            cur_txt = edit.text().strip()
            if only_if_empty and prev_prefix and cur_txt.casefold().startswith(prev_prefix.casefold()):
                continue
            updated = apply_filename_prefix(cur_txt, new_prefix, previous_prefix=prev_prefix)
            if updated != cur_txt:
                edit.setText(updated)
        dialog._applied_show_profile_prefix = new_prefix

    # Notify plugin destinations (e.g., WordPress) without core importing plugins/
    plugin_results: Dict[str, Any] = {}
    for _radio, dest, _page in getattr(dialog, "_plugin_destinations", []) or []:
        apply_fn = getattr(dest, "apply_show_profile", None)
        if callable(apply_fn):
            try:
                try:
                    plugin_results[getattr(dest, "id", "plugin")] = apply_fn(
                        profile,
                        only_if_empty=only_if_empty,
                    )
                except TypeError:
                    plugin_results[getattr(dest, "id", "plugin")] = apply_fn(profile)
            except Exception as exc:
                print(
                    f"[EXPORT] Warning: Plugin destination apply_show_profile failed for "
                    f"'{getattr(dest, 'id', 'unknown')}': {exc}"
                )
    summary["plugins"] = plugin_results

    _update_combo_tooltip(dialog.show_profile_combo, load_show_profiles())

    if not only_if_empty and mw is not None and hasattr(mw, "statusBar") and callable(mw.statusBar):
        try:
            bar = mw.statusBar()
            if bar is not None:
                bar.showMessage(f"Applied Show Profile: {profile['name']}", 4000)
        except Exception:
            pass

    return summary


def apply_default_show_profile_on_open(dialog: Any) -> Dict[str, Any]:
    """If the project has no Show Profile assigned yet and a default exists, gently apply it."""
    mw = getattr(dialog, "main_window", None)
    proj_meta = getattr(mw, "project_metadata", None)
    if isinstance(proj_meta, dict) and str(proj_meta.get("show_profile") or "").strip():
        return {"profile_name": str(proj_meta["show_profile"]).strip(), "auto_applied": False}
    store = _get_settings_store(dialog)
    default_name = get_default_show_profile_name(settings_store=store, main_window=mw)
    if not default_name:
        return {"profile_name": "", "auto_applied": False}
    if get_show_profile(default_name) is None:
        return {"profile_name": "", "auto_applied": False}
    refresh_show_profiles_combo(dialog, select_name=default_name, apply_if_default=False)
    res = apply_selected_show_profile(dialog, default_name, only_if_empty=True)
    res["auto_applied"] = True
    return res


def select_show_profile_in_dialog(
    dialog: Any,
    profile_name: str,
    *,
    apply_defaults: bool = True,
) -> Dict[str, Any]:
    """Programmatically select a Show Profile in `UnifiedExportDialog`."""
    refresh_show_profiles_combo(dialog, select_name=profile_name, apply_if_default=False)
    if apply_defaults:
        return apply_selected_show_profile(dialog, profile_name)
    return {"profile_name": str(profile_name or "").strip()}


def _on_show_profile_combo_changed(dialog: Any) -> None:
    if getattr(dialog, "_syncing_show_profile", False):
        return
    combo = getattr(dialog, "show_profile_combo", None)
    if combo is None:
        return
    name = str(combo.currentData() or "").strip()
    apply_selected_show_profile(dialog, name)


def _open_show_profiles_manager(dialog: Any) -> None:
    mw = getattr(dialog, "main_window", None)
    if mw is not None and callable(getattr(mw, "open_preferences_dialog", None)):
        mw.open_preferences_dialog(initial_category="Show Profiles", modal=False)
        return
    # Standalone fallback when opened without full MainWindow preferences mixin
    from show_profile_dialog import ShowProfileEditorDialog
    from show_profiles import save_show_profile

    existing = list(load_show_profiles().keys())
    cur_name = str(dialog.show_profile_combo.currentData() or "").strip() if hasattr(dialog, "show_profile_combo") else ""
    cur_prof = get_show_profile(cur_name) if cur_name else None
    dlg = ShowProfileEditorDialog(
        profile=cur_prof,
        existing_names=existing,
        settings_store=_get_settings_store(dialog),
        parent=dialog,
    )
    if dlg.exec():
        saved = dlg.get_profile()
        if saved:
            save_show_profile(saved, previous_name=cur_name)
            select_show_profile_in_dialog(dialog, saved["name"], apply_defaults=True)


__all__ = [
    "apply_default_show_profile_on_open",
    "apply_selected_show_profile",
    "attach_show_profile_controls",
    "refresh_show_profiles_combo",
    "select_show_profile_in_dialog",
]
