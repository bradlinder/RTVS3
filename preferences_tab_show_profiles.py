"""preferences_tab_show_profiles.py — Show Profiles Preferences Tab.

Provides management UI inside Preferences for creating, editing, duplicating,
deleting, and setting a default Unified Show Profile.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from show_profile_dialog import ShowProfileEditorDialog
from show_profiles import (
    apply_show_profile_core,
    delete_show_profile,
    duplicate_show_profile,
    format_profile_summary,
    get_default_show_profile_name,
    get_show_profile,
    load_show_profiles,
    save_show_profile,
    set_default_show_profile_name,
)


def build_show_profiles_tab(
    win: Any,
    dialog: Any,
    live_widgets: Dict[str, Any],
    add_custom_defaults_btn: Callable,
) -> QWidget:
    """Construct the Show Profiles management tab for the Preferences dialog."""
    page = QWidget(dialog)
    layout = QVBoxLayout(page)
    layout.setSpacing(12)

    intro = QLabel(
        "<b>Unified Show Profiles</b> — Bundle recurring MP3 export quality, ID3 Show Presets & cover art, "
        "and optional WordPress defaults under a single show name. Any field left blank in a profile stays "
        "untouched so per-episode details and rotating hosts are preserved.",
        page,
    )
    intro.setWordWrap(True)
    layout.addWidget(intro)

    # Default Startup Show Profile
    default_box = QGroupBox("Default Show Profile", page)
    default_row = QHBoxLayout(default_box)
    default_row.setSpacing(8)
    default_lbl = QLabel("Default Profile for New Exports:", default_box)
    default_combo = QComboBox(default_box)
    default_combo.setToolTip(
        "Optional Show Profile pre-selected in the Unified Export Center when a project has no Show Profile assigned yet."
    )
    default_row.addWidget(default_lbl)
    default_row.addWidget(default_combo, 1)
    layout.addWidget(default_box)
    live_widgets["default_show_profile_combo"] = default_combo

    # Saved Profiles List + Actions
    list_box = QGroupBox("Saved Show Profiles", page)
    list_layout = QVBoxLayout(list_box)
    list_layout.setSpacing(8)

    profiles_list = QListWidget(list_box)
    profiles_list.setMinimumHeight(210)
    list_layout.addWidget(profiles_list)
    live_widgets["show_profiles_list"] = profiles_list

    status_lbl = QLabel("", list_box)
    status_lbl.setWordWrap(True)
    status_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
    list_layout.addWidget(status_lbl)

    btn_row = QHBoxLayout()
    btn_row.setSpacing(8)
    new_btn = QPushButton("New Profile...", list_box)
    edit_btn = QPushButton("Edit...", list_box)
    dup_btn = QPushButton("Duplicate...", list_box)
    del_btn = QPushButton("Delete", list_box)
    apply_btn = QPushButton("Apply to Current Project", list_box)
    apply_btn.setToolTip("Apply this Show Profile's non-empty defaults to the active project right now.")

    btn_row.addWidget(new_btn)
    btn_row.addWidget(edit_btn)
    btn_row.addWidget(dup_btn)
    btn_row.addWidget(del_btn)
    btn_row.addStretch()
    btn_row.addWidget(apply_btn)
    list_layout.addLayout(btn_row)
    layout.addWidget(list_box, 1)

    settings_store = getattr(win, "settings_store", None)

    def _selected_profile_name() -> str:
        item = profiles_list.currentItem()
        if item is None:
            return ""
        return str(item.data(Qt.ItemDataRole.UserRole) or "").strip()

    def _sync_buttons() -> None:
        has_sel = bool(_selected_profile_name())
        edit_btn.setEnabled(has_sel)
        dup_btn.setEnabled(has_sel)
        del_btn.setEnabled(has_sel)
        apply_btn.setEnabled(has_sel)

    def _notify_active_export_dialog() -> None:
        active_export = getattr(win, "_active_export_dialog", None)
        if active_export is not None and callable(getattr(active_export, "refresh_show_profiles", None)):
            try:
                active_export.refresh_show_profiles()
            except Exception:
                pass

    def _refresh_profiles(select_name: str = "") -> None:
        target = select_name or _selected_profile_name()
        profiles = load_show_profiles()

        profiles_list.blockSignals(True)
        profiles_list.clear()
        select_row = -1
        for idx, (name, prof) in enumerate(profiles.items()):
            summary = format_profile_summary(prof)
            item = QListWidgetItem(f"{name}  —  {summary}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setToolTip(f"{name}\n{summary}")
            profiles_list.addItem(item)
            if target and name == target:
                select_row = idx
        if select_row >= 0:
            profiles_list.setCurrentRow(select_row)
        elif profiles_list.count() > 0:
            profiles_list.setCurrentRow(0)
        profiles_list.blockSignals(False)

        saved_default = get_default_show_profile_name(settings_store=settings_store, main_window=win)
        default_combo.blockSignals(True)
        default_combo.clear()
        default_combo.addItem("(None — Use Last Settings)", "")
        for name in profiles.keys():
            default_combo.addItem(name, name)
        def_idx = default_combo.findData(saved_default)
        default_combo.setCurrentIndex(def_idx if def_idx >= 0 else 0)
        default_combo.blockSignals(False)

        if not profiles:
            status_lbl.setText("No Show Profiles saved yet. Click 'New Profile...' to create your first show.")
        else:
            status_lbl.setText(f"{len(profiles)} Show Profile{'s' if len(profiles) != 1 else ''} saved.")
        _sync_buttons()
        _notify_active_export_dialog()

    def _on_new_profile() -> None:
        existing = list(load_show_profiles().keys())
        dlg = ShowProfileEditorDialog(
            profile=None,
            existing_names=existing,
            settings_store=settings_store,
            parent=dialog,
        )
        if dlg.exec():
            new_prof = dlg.get_profile()
            if new_prof:
                save_show_profile(new_prof)
                _refresh_profiles(select_name=new_prof["name"])
                status_lbl.setText(f"Created Show Profile: {new_prof['name']}")

    def _on_edit_profile() -> None:
        name = _selected_profile_name()
        if not name:
            return
        prof = get_show_profile(name)
        if not prof:
            return
        existing = list(load_show_profiles().keys())
        dlg = ShowProfileEditorDialog(
            profile=prof,
            existing_names=existing,
            settings_store=settings_store,
            parent=dialog,
        )
        if dlg.exec():
            updated = dlg.get_profile()
            if updated:
                save_show_profile(updated, previous_name=name)
                if get_default_show_profile_name(settings_store=settings_store, main_window=win) == name:
                    set_default_show_profile_name(updated["name"], settings_store=settings_store, main_window=win)
                _refresh_profiles(select_name=updated["name"])
                status_lbl.setText(f"Saved Show Profile: {updated['name']}")

    def _on_duplicate_profile() -> None:
        name = _selected_profile_name()
        if not name:
            return
        new_name, ok = QInputDialog.getText(
            dialog,
            "Duplicate Show Profile",
            f"Enter a name for the copy of '{name}':",
            text=f"{name} (Copy)",
        )
        if not ok:
            return
        clean = str(new_name or "").strip()
        if not clean:
            QMessageBox.warning(dialog, "Invalid Name", "Please enter a non-empty profile name.")
            return
        existing_cf = {k.casefold() for k in load_show_profiles().keys()}
        if clean.casefold() in existing_cf:
            QMessageBox.warning(dialog, "Duplicate Name", f"A Show Profile named '{clean}' already exists.")
            return
        try:
            duplicate_show_profile(name, clean)
            _refresh_profiles(select_name=clean)
            status_lbl.setText(f"Duplicated '{name}' as '{clean}'.")
        except Exception as exc:
            QMessageBox.critical(dialog, "Duplicate Error", f"Could not duplicate Show Profile:\n{exc}")

    def _on_delete_profile() -> None:
        name = _selected_profile_name()
        if not name:
            return
        reply = QMessageBox.question(
            dialog,
            "Delete Show Profile",
            f"Delete Show Profile '{name}'?\n\nYour ID3 Show Presets and WordPress credentials will not be affected.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        if delete_show_profile(name):
            if get_default_show_profile_name(settings_store=settings_store, main_window=win) == name:
                set_default_show_profile_name("", settings_store=settings_store, main_window=win)
            _refresh_profiles()
            status_lbl.setText(f"Deleted Show Profile: {name}")

    def _on_apply_profile() -> None:
        name = _selected_profile_name()
        if not name:
            return
        prof = get_show_profile(name)
        if not prof:
            return
        summary = apply_show_profile_core(prof, main_window=win, settings_store=settings_store)
        # Keep Audio Settings MP3 combo synced in Preferences if open
        mp3_combo = live_widgets.get("mp3_quality_combo")
        if mp3_combo is not None and summary.get("mp3_quality_applied"):
            idx = mp3_combo.findData(summary["mp3_quality_applied"])
            if idx >= 0:
                mp3_combo.setCurrentIndex(idx)
        active_export = getattr(win, "_active_export_dialog", None)
        if active_export is not None and callable(getattr(active_export, "select_show_profile", None)):
            try:
                active_export.select_show_profile(name, apply_defaults=True)
            except Exception:
                pass
        msg = f"Applied Show Profile '{name}' to the current project."
        if summary.get("id3_preset_missing"):
            msg += f" (Note: linked ID3 preset '{summary['id3_preset_missing']}' was not found.)"
        status_lbl.setText(msg)

    profiles_list.currentRowChanged.connect(lambda _row: _sync_buttons())
    profiles_list.itemDoubleClicked.connect(lambda _item: _on_edit_profile())
    new_btn.clicked.connect(lambda _checked=False: _on_new_profile())
    edit_btn.clicked.connect(lambda _checked=False: _on_edit_profile())
    dup_btn.clicked.connect(lambda _checked=False: _on_duplicate_profile())
    del_btn.clicked.connect(lambda _checked=False: _on_delete_profile())
    apply_btn.clicked.connect(lambda _checked=False: _on_apply_profile())

    _refresh_profiles()
    live_widgets["refresh_show_profiles_tab"] = _refresh_profiles

    layout.addStretch()
    return page


__all__ = ["build_show_profiles_tab"]
