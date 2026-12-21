"""
preferences_tab_daw.py — External Audio & Video Editors Preferences Tab.

Builds the dedicated settings panel for configuring integrations with external
DAWs and NLEs (Cockos REAPER, Adobe Audition, Premiere Pro, DaVinci Resolve, etc.).
"""

import sys
from pathlib import Path
from typing import Any, Callable, Dict
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QCheckBox,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QFileDialog,
    QMessageBox,
)


def build_external_editors_tab(
    win: Any,
    dialog: Any,
    live_widgets: Dict[str, Any],
    add_custom_defaults_btn: Callable,
) -> QWidget:
    """Construct the External Audio & Video Editors preferences tab."""
    page = QWidget()
    tab_layout = QVBoxLayout(page)
    tab_layout.setSpacing(12)

    # 1. REAPER Companion Integration Group
    reaper_group = QGroupBox("REAPER DAW Companion Bridge")
    reaper_layout = QVBoxLayout(reaper_group)
    reaper_layout.setSpacing(10)

    show_reaper_chk = QCheckBox("Show REAPER integration in menus and toolbars")
    show_reaper_val = win.settings_store.value("show_reaper_integration", "true")
    show_reaper_chk.setChecked(str(show_reaper_val).strip().lower() in ("1", "true", "yes"))
    show_reaper_chk.setToolTip(
        "Show or hide REAPER-specific commands (Send to REAPER, Tools -> REAPER Sync, and REAPER items "
        "in Story Builder's DAW / NLE menu). Uncheck if you use another DAW or NLE."
    )
    reaper_layout.addWidget(show_reaper_chk)
    live_widgets["show_reaper_integration_chk"] = show_reaper_chk

    reaper_auto_chk = QCheckBox("Automatically emit REAPER DAW clip cues when copying transcript text or stories")
    auto_cue_val = win.settings_store.value("reaper_auto_sidecar", "true")
    reaper_auto_chk.setChecked(str(auto_cue_val).strip().lower() in ("1", "true", "yes"))
    reaper_auto_chk.setToolTip("Writes JSON clip sidecar to disk and QMimeData whenever text or stories are copied.")
    reaper_layout.addWidget(reaper_auto_chk)
    live_widgets["reaper_auto_sidecar_chk"] = reaper_auto_chk

    reaper_notes_chk = QCheckBox("Include verbatim transcript in REAPER Item Notes")
    reaper_notes_val = win.settings_store.value("reaper_include_notes", "true")
    reaper_notes_chk.setChecked(str(reaper_notes_val).strip().lower() in ("1", "true", "yes"))
    reaper_notes_chk.setToolTip(
        "Populates REAPER Media Item Notes (P_NOTES) with speaker-attributed transcript text on paste and sync. "
        "Uncheck to leave Item Notes blank."
    )
    reaper_layout.addWidget(reaper_notes_chk)
    live_widgets["reaper_include_notes_chk"] = reaper_notes_chk

    reaper_color_chk = QCheckBox("Apply speaker color coding to pasted DAW clips")
    reaper_color_val = win.settings_store.value("reaper_color_items", "true")
    reaper_color_chk.setChecked(str(reaper_color_val).strip().lower() in ("1", "true", "yes"))
    reaper_color_chk.setToolTip("Applies speaker turn colors to media items and takes when pasting into REAPER.")
    reaper_layout.addWidget(reaper_color_chk)
    live_widgets["reaper_color_items_chk"] = reaper_color_chk

    reaper_auto_sync_chk = QCheckBox("Auto-sync transcript and markers when trimming or splitting clips in REAPER")
    reaper_auto_sync_val = win.settings_store.value("reaper_auto_sync", "true")
    reaper_auto_sync_chk.setChecked(str(reaper_auto_sync_val).strip().lower() in ("1", "true", "yes"))
    reaper_auto_sync_chk.setToolTip(
        "Runs background live sync in REAPER after pasting so trimming or splitting a clip updates its notes and markers "
        "while preserving manual REAPER edits (deleted markers, custom colors, renames, or edited notes). "
        "Uncheck for one-shot pasting unless you manually run rtvs_reaper_sync.lua."
    )
    reaper_layout.addWidget(reaper_auto_sync_chk)
    live_widgets["reaper_auto_sync_chk"] = reaper_auto_sync_chk

    marker_row = QHBoxLayout()
    marker_lbl = QLabel("REAPER Take Marker Style:")
    marker_combo = QComboBox()
    marker_combo.addItem("Speaker Changes Only (Default)", "speakers")
    marker_combo.addItem("Speaker Changes + True Sentence Cues", "sentences")
    marker_combo.addItem("None (No Take Markers)", "none")

    curr_marker_style = str(win.settings_store.value("reaper_marker_style", "speakers") or "speakers").strip().lower()
    if curr_marker_style not in ("speakers", "sentences", "none"):
        legacy_w = str(win.settings_store.value("reaper_include_word_markers", "false")).strip().lower()
        curr_marker_style = "sentences" if legacy_w in ("1", "true", "yes") else "speakers"

    idx = marker_combo.findData(curr_marker_style)
    if idx >= 0:
        marker_combo.setCurrentIndex(idx)
    marker_combo.setToolTip(
        "Controls what take markers are created on media items when pasted into REAPER. "
        "Sentence cues place take markers only at true grammatical sentence breaks or long pauses (>= 1.5s)."
    )
    marker_row.addWidget(marker_lbl)
    marker_row.addWidget(marker_combo, 1)
    reaper_layout.addLayout(marker_row)
    live_widgets["reaper_marker_style_combo"] = marker_combo

    def _sync_reaper_dependent_enabled(enabled: bool):
        for w in (reaper_notes_chk, reaper_color_chk, reaper_auto_sync_chk, marker_lbl, marker_combo):
            w.setEnabled(bool(enabled))

    reaper_auto_chk.toggled.connect(_sync_reaper_dependent_enabled)
    _sync_reaper_dependent_enabled(reaper_auto_chk.isChecked())

    # Optional REAPER executable path override for One-Click "Send to REAPER"
    exe_row = QHBoxLayout()
    exe_lbl = QLabel("REAPER Executable Path (Optional):")
    exe_edit = QLineEdit()
    saved_exe = str(win.settings_store.value("reaper_executable_path", "") or "").strip()
    exe_edit.setText(saved_exe)
    try:
        from reaper_launcher import detect_reaper_executable
        detected_exe = detect_reaper_executable()
    except Exception:
        detected_exe = None
    exe_edit.setPlaceholderText(
        f"Auto-detected: {detected_exe}" if detected_exe else "Leave blank to auto-detect REAPER"
    )
    exe_edit.setToolTip(
        "Optional custom path to REAPER (reaper.exe, REAPER.app, or reaper binary) used by "
        "'Send to REAPER'. Leave blank to detect REAPER automatically."
    )

    browse_exe_btn = QPushButton("Browse...")

    def _on_browse_reaper_exe():
        start_dir = saved_exe or (str(detected_exe.parent) if detected_exe else "")
        if sys.platform == "win32":
            file_filter = "REAPER Executable (reaper.exe);;Executables (*.exe);;All Files (*)"
        elif sys.platform == "darwin":
            file_filter = "REAPER Application (*.app);;All Files (*)"
        else:
            file_filter = "All Files (*)"
        chosen, _ = QFileDialog.getOpenFileName(dialog, "Select REAPER Executable", start_dir, file_filter)
        if chosen:
            exe_edit.setText(chosen)

    browse_exe_btn.clicked.connect(_on_browse_reaper_exe)

    clear_exe_btn = QPushButton("Auto-Detect")
    clear_exe_btn.setToolTip("Clear custom path and detect REAPER automatically")
    clear_exe_btn.clicked.connect(exe_edit.clear)

    exe_row.addWidget(exe_lbl)
    exe_row.addWidget(exe_edit, 1)
    exe_row.addWidget(browse_exe_btn)
    exe_row.addWidget(clear_exe_btn)
    reaper_layout.addLayout(exe_row)
    live_widgets["reaper_executable_path_edit"] = exe_edit

    prompt_send_chk = QCheckBox("Ask what to send before launching REAPER (Ctrl+Shift+R)")
    prompt_val = win.settings_store.value("reaper_prompt_before_send", "true")
    prompt_send_chk.setChecked(str(prompt_val).strip().lower() in ("1", "true", "yes"))
    prompt_send_chk.setToolTip(
        "Show a compact options dialog before Send to REAPER so you can pick timeline scope, "
        "take markers, notes, and colors. Uncheck (or use 'Don't ask again' in the dialog) for one-click launch."
    )
    reaper_layout.addWidget(prompt_send_chk)
    live_widgets["reaper_prompt_before_send_chk"] = prompt_send_chk

    send_defaults_row = QHBoxLayout()
    scope_lbl = QLabel("Default Send to REAPER Scope:")
    scope_combo = QComboBox()
    scope_combo.addItem("Full Episode (with story splits)", "full")
    scope_combo.addItem("All Stories Only", "all_stories")
    scope_combo.addItem("Selected Stories Only", "selected_stories")
    cur_def_scope = str(win.settings_store.value("reaper_default_scope", "full") or "full").strip().lower()
    idx_ds = scope_combo.findData(cur_def_scope)
    if idx_ds >= 0:
        scope_combo.setCurrentIndex(idx_ds)
    send_defaults_row.addWidget(scope_lbl)
    send_defaults_row.addWidget(scope_combo)
    live_widgets["reaper_default_scope_combo"] = scope_combo

    unsel_lbl = QLabel("Non-Story Audio:")
    unsel_combo = QComboBox()
    unsel_combo.addItem("Keep Active (Split)", "split")
    unsel_combo.addItem("Muted", "muted")
    cur_unsel = str(win.settings_store.value("reaper_unselected_audio_mode", "split") or "split").strip().lower()
    idx_un = unsel_combo.findData(cur_unsel)
    if idx_un >= 0:
        unsel_combo.setCurrentIndex(idx_un)
    send_defaults_row.addWidget(unsel_lbl)
    send_defaults_row.addWidget(unsel_combo)
    send_defaults_row.addStretch()
    reaper_layout.addLayout(send_defaults_row)
    live_widgets["reaper_unselected_audio_mode_combo"] = unsel_combo

    layout_row = QHBoxLayout()
    layout_lbl = QLabel("Default Track Layout:")
    layout_combo = QComboBox()
    layout_combo.addItem("Single Track", "single")
    layout_combo.addItem("Separate Track per Story / Segment", "per_story")
    layout_combo.addItem("Separate Track per Speaker", "per_speaker")
    cur_lay = str(win.settings_store.value("reaper_track_layout", "single") or "single").strip().lower()
    idx_ly = layout_combo.findData(cur_lay)
    if idx_ly >= 0:
        layout_combo.setCurrentIndex(idx_ly)
    layout_row.addWidget(layout_lbl)
    layout_row.addWidget(layout_combo)
    layout_row.addStretch()
    reaper_layout.addLayout(layout_row)
    live_widgets["reaper_track_layout_combo"] = layout_combo

    render_fmt_row = QHBoxLayout()
    render_fmt_lbl = QLabel("Default REAPER Render Target:")
    render_fmt_combo = QComboBox()
    render_fmt_combo.addItem("24-bit WAV (Uncompressed)", "wav24")
    render_fmt_combo.addItem("24-bit FLAC (Lossless, ~50% smaller)", "flac")
    cur_rfmt = str(win.settings_store.value("reaper_render_format", "wav24") or "wav24").strip().lower()
    idx_rf = render_fmt_combo.findData(cur_rfmt)
    if idx_rf >= 0:
        render_fmt_combo.setCurrentIndex(idx_rf)
    render_fmt_row.addWidget(render_fmt_lbl)
    render_fmt_row.addWidget(render_fmt_combo)
    render_fmt_row.addStretch()
    reaper_layout.addLayout(render_fmt_row)
    live_widgets["reaper_render_format_combo"] = render_fmt_combo

    rpp_loc_row = QHBoxLayout()
    rpp_loc_lbl = QLabel("Default .rpp Save Location:")
    rpp_loc_combo = QComboBox()
    rpp_loc_combo.addItem("Same folder as project / media", "project_dir")
    rpp_loc_combo.addItem("REAPER subfolder inside project folder", "reaper_subfolder")
    rpp_loc_combo.addItem("Custom folder...", "custom_dir")
    cur_rpp_mode = str(win.settings_store.value("reaper_rpp_location_mode", "project_dir") or "project_dir").strip().lower()
    idx_rm = rpp_loc_combo.findData(cur_rpp_mode)
    if idx_rm >= 0:
        rpp_loc_combo.setCurrentIndex(idx_rm)
    rpp_loc_row.addWidget(rpp_loc_lbl)
    rpp_loc_row.addWidget(rpp_loc_combo)
    rpp_loc_row.addStretch()
    reaper_layout.addLayout(rpp_loc_row)
    live_widgets["reaper_rpp_location_mode_combo"] = rpp_loc_combo

    rpp_custom_row = QHBoxLayout()
    rpp_custom_lbl = QLabel("Custom .rpp Folder:")
    rpp_custom_edit = QLineEdit()
    rpp_custom_edit.setPlaceholderText("Select a folder when using 'Custom folder...' above")
    rpp_custom_edit.setText(str(win.settings_store.value("reaper_rpp_custom_dir", "") or "").strip())
    browse_rpp_dir_btn = QPushButton("Browse...")

    def _on_browse_rpp_custom_dir():
        start_dir = rpp_custom_edit.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(dialog, "Select Default REAPER .rpp Folder", start_dir)
        if chosen:
            rpp_custom_edit.setText(chosen)

    browse_rpp_dir_btn.clicked.connect(_on_browse_rpp_custom_dir)

    def _sync_rpp_custom_enabled():
        is_custom = str(rpp_loc_combo.currentData() or "project_dir") == "custom_dir"
        rpp_custom_edit.setEnabled(is_custom)
        browse_rpp_dir_btn.setEnabled(is_custom)

    rpp_loc_combo.currentIndexChanged.connect(_sync_rpp_custom_enabled)
    _sync_rpp_custom_enabled()

    rpp_custom_row.addWidget(rpp_custom_lbl)
    rpp_custom_row.addWidget(rpp_custom_edit, 1)
    rpp_custom_row.addWidget(browse_rpp_dir_btn)
    reaper_layout.addLayout(rpp_custom_row)
    live_widgets["reaper_rpp_custom_dir_edit"] = rpp_custom_edit

    rpp_regions_chk = QCheckBox("Include story region markers on REAPER ruler")
    rpp_regions_val = win.settings_store.value("reaper_include_regions", "true")
    rpp_regions_chk.setChecked(str(rpp_regions_val).strip().lower() in ("1", "true", "yes"))
    rpp_regions_chk.setToolTip("Add color-coded story title regions along the top timeline ruler in exported .rpp projects.")
    reaper_layout.addWidget(rpp_regions_chk)
    live_widgets["reaper_include_regions_chk"] = rpp_regions_chk

    rpp_story_colors_chk = QCheckBox("Apply story palette colors when speaker colors are off")
    rpp_story_colors_val = win.settings_store.value("reaper_apply_story_colors", "true")
    rpp_story_colors_chk.setChecked(str(rpp_story_colors_val).strip().lower() in ("1", "true", "yes"))
    rpp_story_colors_chk.setToolTip("Tint story items and regions using RTVS story colors when 'Color items by speaker' is unchecked.")
    reaper_layout.addWidget(rpp_story_colors_chk)
    live_widgets["reaper_apply_story_colors_chk"] = rpp_story_colors_chk

    install_btn_row = QHBoxLayout()
    install_reaper_btn = QPushButton("Install REAPER Companion Scripts...")
    install_reaper_btn.setToolTip("Copy rtvs_reaper_companion.lua, rtvs_reaper_auto_sync.lua, and dock scripts into your REAPER Scripts directory.")

    def _on_install_reaper_scripts():
        try:
            from reaper_bridge import install_reaper_scripts_to_resource_path
            install_reaper_scripts_to_resource_path(parent_widget=dialog)
        except Exception as exc:
            QMessageBox.warning(dialog, "Script Installation Error", str(exc))

    install_reaper_btn.clicked.connect(_on_install_reaper_scripts)
    install_btn_row.addWidget(install_reaper_btn)

    guide_btn = QPushButton("View DAW && Video Integration Guide...")
    guide_btn.setToolTip("Open the comprehensive documentation for the REAPER and DAW copy/paste bridge.")

    def _on_view_daw_guide():
        if hasattr(win, "open_user_documentation"):
            win.open_user_documentation("reaper_bridge")
        else:
            from user_guide_dialog import UserGuideDialog
            d = UserGuideDialog(dialog, initial_guide_id="reaper_bridge")
            d.exec()

    guide_btn.clicked.connect(_on_view_daw_guide)
    install_btn_row.addWidget(guide_btn)
    install_btn_row.addStretch()
    reaper_layout.addLayout(install_btn_row)

    tab_layout.addWidget(reaper_group)

    # 2. Non-REAPER DAWs & Video Editors Group
    other_group = QGroupBox("Non-REAPER DAWs && Video Editors (Audition, Premiere Pro, DaVinci Resolve)")
    other_layout = QVBoxLayout(other_group)
    other_layout.setSpacing(8)

    daw_wav_chk = QCheckBox("Enable WAV audio clip rendering (Ctrl+Shift+C) for non-REAPER DAWs")
    wav_clip_val = win.settings_store.value("daw_wav_clipboard", "false")
    daw_wav_chk.setChecked(str(wav_clip_val).strip().lower() in ("1", "true", "yes"))
    daw_wav_chk.setToolTip(
        "Renders uncompressed 24-bit 48kHz WAV audio slice to OS clipboard file list (CF_HDROP) via Ctrl+Shift+C "
        "or right-click menu for direct paste into Audition, Premiere, or DaVinci Resolve. Standard Ctrl+C remains strictly text-only."
    )
    other_layout.addWidget(daw_wav_chk)
    live_widgets["daw_wav_clipboard_chk"] = daw_wav_chk

    info_lbl = QLabel(
        "<b>Dedicated Audio Clip Copying:</b> When enabled, pressing <b>Ctrl+Shift+C</b> (or choosing "
        "<i>Copy Selection as Audio Clip</i> from the context menu) renders an uncompressed WAV slice to the system "
        "file clipboard for direct pasting into external timeline editors.<br><br>"
        "Standard <b>Ctrl+C</b> remains strictly clean text (+ REAPER JSON sidecar) so copying quotes never triggers "
        "unintended file uploads in chat apps or word processors."
    )
    info_lbl.setWordWrap(True)
    info_lbl.setStyleSheet("color: #888888; font-size: 11px; margin-top: 4px; margin-bottom: 4px;")
    other_layout.addWidget(info_lbl)

    tab_layout.addWidget(other_group)

    add_custom_defaults_btn(tab_layout, "External Audio & Video Editors", ["reaper_companion", "external_editors", "daw_wav_clipboard"])
    tab_layout.addStretch()
    return page
