"""preferences_tab_story_builder.py — Story Builder Preferences Tab.

Builds the dedicated settings panel for Story Builder timeline editing safety,
audio preview micro-fades, waveform resolution, script timing, and layout defaults.
"""
from __future__ import annotations

from typing import Any, Callable, Dict

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from assembly.model import STORY_BUILDER_NAME
from assembly.preferences import load_story_builder_prefs
from shortcuts.schema import format_sequence_display


def _shortcut_suffix(win: Any, action_id: str) -> str:
    """Return ' (Key)' for the user's currently assigned shortcut, or '' if unbound."""
    mgr = getattr(win, "shortcuts_manager", None)
    if mgr is None or not hasattr(mgr, "get_current_shortcut"):
        return ""
    seq = str(mgr.get_current_shortcut(action_id) or "").strip()
    if not seq or seq.lower() in ("none", "<none>"):
        return ""
    disp = format_sequence_display(seq)
    return f" ({disp})" if disp else ""


def build_story_builder_tab(
    win: Any,
    dialog: Any,
    live_widgets: Dict[str, Any],
    add_custom_defaults_btn: Callable,
) -> QWidget:
    """Construct the Story Builder preferences tab."""
    prefs = load_story_builder_prefs(getattr(win, "settings_store", None))
    split_sfx = _shortcut_suffix(win, "sb_split_playhead")
    cut_sfx = _shortcut_suffix(win, "sb_cut_selection")
    del_sfx = _shortcut_suffix(win, "sb_delete_clip")

    page = QWidget()
    tab_layout = QVBoxLayout(page)
    tab_layout.setSpacing(12)

    # 1. Timeline Editing & Deletion Safety
    edit_group = QGroupBox("Timeline Editing && Deletion Safety")
    edit_layout = QVBoxLayout(edit_group)
    edit_layout.setSpacing(8)

    split_del_chk = QCheckBox(
        f"Enable Split at Playhead{split_sfx} and click-to-select Clip Delete{del_sfx}"
    )
    split_del_chk.setChecked(bool(prefs["sb_enable_split_delete"]))
    split_del_chk.setToolTip(
        "Allows splitting the audio clip at the playhead and clicking any clip on the timeline "
        "to select and delete it. Keyboard shortcuts can be customized under Keyboard Shortcuts."
    )
    edit_layout.addWidget(split_del_chk)
    live_widgets["sb_enable_split_delete_chk"] = split_del_chk

    drag_row = QHBoxLayout()
    drag_lbl = QLabel("Drag-Highlight Range Cut:")
    drag_combo = QComboBox()
    drag_combo.addItem(f"Cut Selection button{cut_sfx} only (Safer)", "safer")
    drag_combo.addItem(f"Allow Delete / Backspace key{del_sfx} (Immediate)", "immediate")
    drag_combo.addItem("Disabled (scrub and select clips only)", "disabled")
    idx = drag_combo.findData(prefs["sb_drag_cut_mode"])
    if idx >= 0:
        drag_combo.setCurrentIndex(idx)
    drag_combo.setToolTip(
        "Controls how dragging across the Story Builder waveform to cut silence/audio behaves. "
        "'Safer' prevents accidental deletions from pressing Delete while still allowing Cut Selection or Shift+Delete."
    )
    drag_row.addWidget(drag_lbl)
    drag_row.addWidget(drag_combo, 1)
    edit_layout.addLayout(drag_row)
    live_widgets["sb_drag_cut_mode_combo"] = drag_combo

    edge_drag_chk = QCheckBox("Enable direct clip-edge drag trimming and extending on timeline")
    edge_drag_chk.setChecked(bool(prefs["sb_enable_edge_drag"]))
    edge_drag_chk.setToolTip(
        "Drag the left or right boundary of a clip on the timeline to trim inward or recover surrounding audio."
    )
    edit_layout.addWidget(edge_drag_chk)
    live_widgets["sb_enable_edge_drag_chk"] = edge_drag_chk

    confirm_del_chk = QCheckBox("Ask for confirmation before deleting an entire clip from the timeline")
    confirm_del_chk.setChecked(bool(prefs["sb_confirm_clip_delete"]))
    confirm_del_chk.setToolTip("Displays a confirmation prompt before removing a selected clip (Ctrl+Z always undoes).")
    edit_layout.addWidget(confirm_del_chk)
    live_widgets["sb_confirm_clip_delete_chk"] = confirm_del_chk

    ruler_seek_chk = QCheckBox("Move playhead only when clicking the top time ruler (waveform clicks select clips)")
    ruler_seek_chk.setChecked(bool(prefs.get("sb_ruler_only_seek", False)))
    ruler_seek_chk.setToolTip(
        "When enabled, clicking inside the waveform selects clips without moving the playhead; "
        "click the top time ruler bar to reposition the playhead."
    )
    edit_layout.addWidget(ruler_seek_chk)
    live_widgets["sb_ruler_only_seek_chk"] = ruler_seek_chk

    sil_dur_row = QHBoxLayout()
    sil_dur_lbl = QLabel("Default insert silence duration:")
    sil_dur_spin = QDoubleSpinBox()
    sil_dur_spin.setRange(0.05, 10.0)
    sil_dur_spin.setDecimals(2)
    sil_dur_spin.setSingleStep(0.25)
    sil_dur_spin.setSuffix(" s")
    sil_dur_spin.setValue(float(prefs.get("sb_default_silence_sec", 0.5)))
    sil_dur_spin.setToolTip(
        "Default silence duration used by one-click Insert Silence in the Story Builder timeline and script menus."
    )
    sil_dur_row.addWidget(sil_dur_lbl)
    sil_dur_row.addWidget(sil_dur_spin)
    sil_dur_row.addStretch(1)
    edit_layout.addLayout(sil_dur_row)
    live_widgets["sb_default_silence_sec_spin"] = sil_dur_spin

    replace_sil_chk = QCheckBox(
        "Replace deleted words/phrases with silence (exact duration) instead of collapsing space"
    )
    replace_sil_chk.setChecked(bool(prefs.get("sb_delete_replace_with_silence", False)))
    replace_sil_chk.setToolTip(
        "When checked, pressing Delete or Backspace on selected audio words replaces the cut with an exact-duration "
        "silence pause. You can always override per edit from the right-click menu."
    )
    edit_layout.addWidget(replace_sil_chk)
    live_widgets["sb_delete_replace_with_silence_chk"] = replace_sil_chk

    show_sil_chk = QCheckBox("Show silence markers ([0.5s silence]) in Story Builder script editor")
    show_sil_chk.setChecked(bool(prefs.get("sb_show_silence_markers", True)))
    show_sil_chk.setToolTip(
        "Show inline silence markers so you can view or delete pauses in text view; hide them for clean text copy/paste."
    )
    edit_layout.addWidget(show_sil_chk)
    live_widgets["sb_show_silence_markers_chk"] = show_sil_chk

    show_cuts_chk = QCheckBox("Show deleted cuts as strikethrough text in Story Builder script editor")
    show_cuts_chk.setChecked(bool(prefs.get("sb_show_deleted_cuts", False)))
    show_cuts_chk.setToolTip(
        "Reveal non-destructive deleted cuts as dimmed strikethrough text so you can right-click any individual cut "
        "to Restore Cut or Permanently Remove Cut. Hide for clean reading and copy/paste."
    )
    edit_layout.addWidget(show_cuts_chk)
    live_widgets["sb_show_deleted_cuts_chk"] = show_cuts_chk

    show_pauses_chk = QCheckBox("Show inline long-pause indicators ([1.8s]) between words")
    show_pauses_chk.setChecked(bool(prefs.get("sb_show_long_pauses", True)))
    show_pauses_chk.setToolTip(
        "Highlight inter-word pauses longer than the threshold below with subtle clickable badges for one-click trimming."
    )
    edit_layout.addWidget(show_pauses_chk)
    live_widgets["sb_show_long_pauses_chk"] = show_pauses_chk

    pause_row = QHBoxLayout()
    pause_thresh_lbl = QLabel("Long-pause threshold:")
    pause_thresh_spin = QDoubleSpinBox()
    pause_thresh_spin.setRange(0.3, 10.0)
    pause_thresh_spin.setDecimals(2)
    pause_thresh_spin.setSingleStep(0.1)
    pause_thresh_spin.setSuffix(" s")
    pause_thresh_spin.setValue(float(prefs.get("sb_long_pause_threshold_sec", 1.0)))
    pause_target_lbl = QLabel("Trim pauses to:")
    pause_target_spin = QDoubleSpinBox()
    pause_target_spin.setRange(0.1, 2.0)
    pause_target_spin.setDecimals(2)
    pause_target_spin.setSingleStep(0.05)
    pause_target_spin.setSuffix(" s")
    pause_target_spin.setValue(float(prefs.get("sb_long_pause_target_sec", 0.35)))
    pause_row.addWidget(pause_thresh_lbl)
    pause_row.addWidget(pause_thresh_spin)
    pause_row.addSpacing(12)
    pause_row.addWidget(pause_target_lbl)
    pause_row.addWidget(pause_target_spin)
    pause_row.addStretch(1)
    edit_layout.addLayout(pause_row)
    live_widgets["sb_long_pause_threshold_sec_spin"] = pause_thresh_spin
    live_widgets["sb_long_pause_target_sec_spin"] = pause_target_spin

    tab_layout.addWidget(edit_group)

    # 2. Audio Preview & Clip Seams
    audio_group = QGroupBox("Audio Preview && Clip Seams")
    audio_layout = QVBoxLayout(audio_group)
    audio_layout.setSpacing(8)

    auto_xfade_chk = QCheckBox("Apply automatic short crossfades at cuts (recommended)")
    auto_xfade_chk.setChecked(bool(prefs.get("sb_auto_crossfade_cuts", True)))
    auto_xfade_chk.setToolTip(
        "Automatically apply a short equal-power crossfade at adjacent audio cuts to prevent clicks and pops."
    )
    audio_layout.addWidget(auto_xfade_chk)
    live_widgets["sb_auto_crossfade_cuts_chk"] = auto_xfade_chk

    fade_row = QHBoxLayout()
    fade_lbl = QLabel("Cut crossfade duration:")
    fade_spin = QSpinBox()
    fade_spin.setRange(5, 100)
    fade_spin.setSingleStep(5)
    fade_spin.setSuffix(" ms")
    fade_spin.setValue(max(5, int(prefs["sb_micro_fade_ms"] or 15)))
    fade_spin.setEnabled(auto_xfade_chk.isChecked())
    auto_xfade_chk.toggled.connect(fade_spin.setEnabled)
    fade_spin.setToolTip("Short equal-power crossfade applied at clip boundaries to prevent clicks (default: 15 ms).")
    fade_row.addWidget(fade_lbl)
    fade_row.addWidget(fade_spin)
    fade_row.addStretch(1)
    audio_layout.addLayout(fade_row)
    live_widgets["sb_micro_fade_ms_spin"] = fade_spin

    lufs_row = QHBoxLayout()
    lufs_lbl = QLabel("Default target loudness (LUFS):")
    lufs_spin = QDoubleSpinBox()
    lufs_spin.setRange(-30.0, -8.0)
    lufs_spin.setDecimals(1)
    lufs_spin.setSingleStep(0.5)
    lufs_spin.setSuffix(" LUFS")
    lufs_spin.setValue(float(prefs.get("sb_default_target_lufs", -16.0)))
    lufs_spin.setToolTip(
        "Default EBU R128 target loudness for new Story Builder projects "
        "(e.g. -24.0 Broadcast EBU R128, -16.0 Podcast/Web, -14.0 Streaming)."
    )
    lufs_row.addWidget(lufs_lbl)
    lufs_row.addWidget(lufs_spin)
    lufs_row.addStretch(1)
    audio_layout.addLayout(lufs_row)
    live_widgets["sb_default_target_lufs_spin"] = lufs_spin

    recover_chk = QCheckBox("Auto-recover transcript text from source project when extending clips")
    recover_chk.setChecked(bool(prefs["sb_auto_recover_text"]))
    recover_chk.setToolTip(
        "When extending a clip outward past its original boundaries, automatically pull newly revealed words "
        "from the linked source .rtvs project."
    )
    audio_layout.addWidget(recover_chk)
    live_widgets["sb_auto_recover_text_chk"] = recover_chk

    pps_row = QHBoxLayout()
    pps_lbl = QLabel("Timeline waveform resolution:")
    pps_combo = QComboBox()
    pps_combo.addItem("High — Word-Level (160 peaks/sec)", 160)
    pps_combo.addItem("Standard (80 peaks/sec)", 80)
    pps_idx = pps_combo.findData(int(prefs["sb_waveform_pps"]))
    if pps_idx >= 0:
        pps_combo.setCurrentIndex(pps_idx)
    pps_combo.setToolTip("Higher resolution keeps syllables crisp when zoomed in; Standard uses less memory on older PCs.")
    pps_row.addWidget(pps_lbl)
    pps_row.addWidget(pps_combo, 1)
    audio_layout.addLayout(pps_row)
    live_widgets["sb_waveform_pps_combo"] = pps_combo

    tab_layout.addWidget(audio_group)

    # 3. Script, Timing & Window Defaults
    script_group = QGroupBox("Script, Timing && Window Defaults")
    script_layout = QVBoxLayout(script_group)
    script_layout.setSpacing(8)

    wpm_row = QHBoxLayout()
    wpm_lbl = QLabel("Narration reading pace (WPM):")
    wpm_spin = QSpinBox()
    wpm_spin.setRange(60, 300)
    wpm_spin.setSingleStep(5)
    wpm_spin.setSuffix(" WPM")
    wpm_spin.setValue(int(prefs["sb_default_wpm"]))
    wpm_spin.setToolTip(
        "Words-per-minute used to estimate broadcast duration of unrecorded Narration blocks "
        "(typical radio/podcast pace: 130–170 WPM; default 150 WPM). Updates Story Builder estimates immediately."
    )
    wpm_row.addWidget(wpm_lbl)
    wpm_row.addWidget(wpm_spin)
    wpm_row.addStretch(1)
    script_layout.addLayout(wpm_row)
    live_widgets["sb_default_wpm_spin"] = wpm_spin

    src_times_chk = QCheckBox("Show Source Times by default in new Story Builder windows", script_group)
    src_times_chk.setChecked(bool(prefs["sb_default_show_source_times"]))
    src_times_chk.setToolTip("Displays original source-media timestamps alongside story timestamps in speaker headers.")
    script_layout.addWidget(src_times_chk)
    live_widgets["sb_default_show_source_times_chk"] = src_times_chk

    follow_ph_chk = QCheckBox("Follow Playhead (auto-scroll script during playback)", script_group)
    follow_ph_chk.setChecked(bool(prefs.get("sb_follow_playhead", True)))
    follow_ph_chk.setToolTip(
        "Automatically scrolls the Story Builder script editor to keep the active spoken word visible during playback."
    )
    script_layout.addWidget(follow_ph_chk)
    live_widgets["sb_follow_playhead_chk"] = follow_ph_chk

    full_tx_new_win_chk = QCheckBox(
        "Open 'Edit Full Transcript in Story Builder' in a new window (keep current window open)"
    )
    full_tx_new_win_chk.setChecked(bool(prefs.get("sb_full_transcript_new_window", True)))
    full_tx_new_win_chk.setToolTip(
        "When checked, Tools -> Edit Full Transcript in Story Builder launches a new Story Builder window "
        "without closing the current Standard View project. Uncheck to switch the current window in place."
    )
    script_layout.addWidget(full_tx_new_win_chk)
    live_widgets["sb_full_transcript_new_window_chk"] = full_tx_new_win_chk

    preserve_non_speech_chk = QCheckBox(
        "Default: Preserve intro, outro, and non-speech audio when sending to Story Builder (do not truncate)"
    )
    preserve_non_speech_chk.setChecked(bool(prefs.get("sb_preserve_non_speech_audio", True)))
    preserve_non_speech_chk.setToolTip(
        "Keep leading audio before the first spoken word, long non-speech/music breaks, and trailing outro audio as playable clips when opening a full transcript in Story Builder."
    )
    script_layout.addWidget(preserve_non_speech_chk)
    live_widgets["sb_preserve_non_speech_audio_chk"] = preserve_non_speech_chk

    prompt_preserve_chk = QCheckBox(
        "Ask whether to preserve intro/outro & non-speech audio each time when sending to Story Builder"
    )
    prompt_preserve_chk.setChecked(bool(prefs.get("sb_prompt_preserve_non_speech", True)))
    prompt_preserve_chk.setToolTip(
        "Show a quick confirmation checkbox when clicking 'Edit Full Transcript in Story Builder' so you can toggle truncation per project. Uncheck to always use the default above without prompting."
    )
    script_layout.addWidget(prompt_preserve_chk)
    live_widgets["sb_prompt_preserve_non_speech_chk"] = prompt_preserve_chk

    ratio_row = QHBoxLayout()
    ratio_lbl = QLabel("Side-by-Side window split:")
    ratio_combo = QComboBox()
    ratio_combo.addItem("50% / 50% (Balanced)", "50_50")
    ratio_combo.addItem("60% Source / 40% Story Builder", "60_40")
    ratio_combo.addItem("40% Source / 60% Story Builder", "40_60")
    r_idx = ratio_combo.findData(prefs["sb_side_by_side_ratio"])
    if r_idx >= 0:
        ratio_combo.setCurrentIndex(r_idx)
    ratio_combo.setToolTip("Screen split used by File -> New Window -> Story Builder (Side-by-Side).")
    ratio_row.addWidget(ratio_lbl)
    ratio_row.addWidget(ratio_combo, 1)
    script_layout.addLayout(ratio_row)
    live_widgets["sb_side_by_side_ratio_combo"] = ratio_combo

    suffix_row = QHBoxLayout()
    suffix_lbl = QLabel("Default Story Builder filename suffix:")
    suffix_combo = QComboBox()
    suffix_combo.setEditable(True)
    for preset_suf in ("_edit", "_story", "_cut", "_script", "_assembly", ""):
        suffix_combo.addItem(preset_suf)
    cur_suf = str(prefs.get("sb_filename_suffix", "_edit") or "")
    suffix_combo.setCurrentText(cur_suf)
    if suffix_combo.lineEdit() is not None:
        suffix_combo.lineEdit().setPlaceholderText("(none)")
    suffix_combo.setToolTip(
        "Appended by default when saving a new Story Builder project (e.g. episode_edit.rtvs) "
        "to distinguish it from the original Standard View project. Leave blank to disable."
    )
    suffix_row.addWidget(suffix_lbl)
    suffix_row.addWidget(suffix_combo, 1)
    script_layout.addLayout(suffix_row)
    live_widgets["sb_filename_suffix_combo"] = suffix_combo

    guide_row = QHBoxLayout()
    guide_btn = QPushButton(f"View {STORY_BUILDER_NAME} Guide...")
    guide_btn.setToolTip("Open the built-in Story Builder & Paper-Edit workflow guide.")

    def _on_view_sb_guide():
        if hasattr(win, "open_user_documentation"):
            win.open_user_documentation("story_builder")
        else:
            from user_guide_dialog import UserGuideDialog

            d = UserGuideDialog(dialog, initial_guide_id="story_builder")
            d.exec()

    guide_btn.clicked.connect(_on_view_sb_guide)
    guide_row.addWidget(guide_btn)
    guide_row.addStretch(1)
    script_layout.addLayout(guide_row)

    tab_layout.addWidget(script_group)

    # 4. Copy, Paste & Source Attribution
    copy_group = QGroupBox("Copy, Paste && Source Attribution")
    copy_layout = QVBoxLayout(copy_group)
    copy_layout.setSpacing(8)

    copy_del_row = QHBoxLayout()
    copy_del_lbl = QLabel("When copying deleted text:")
    copy_del_combo = QComboBox()
    copy_del_combo.addItem("Omit deleted text (Default)", "omit")
    copy_del_combo.addItem("Follow 'Show Deleted Cuts' view", "follow_view")
    copy_del_combo.addItem("Always include as strikethrough", "strikethrough")
    cd_idx = copy_del_combo.findData(prefs.get("sb_copy_deleted_cuts_mode", "omit"))
    if cd_idx >= 0:
        copy_del_combo.setCurrentIndex(cd_idx)
    copy_del_combo.setToolTip(
        "Controls whether non-destructive deleted (soft-cut) text is omitted or included as strikethrough "
        "when copying from Story Builder into Word, Google Docs, or another editor."
    )
    copy_del_row.addWidget(copy_del_lbl)
    copy_del_row.addWidget(copy_del_combo, 1)
    copy_layout.addLayout(copy_del_row)
    live_widgets["sb_copy_deleted_cuts_mode_combo"] = copy_del_combo

    copy_ts_row = QHBoxLayout()
    copy_ts_lbl = QLabel("Time markers in copied text:")
    copy_ts_combo = QComboBox()
    copy_ts_combo.addItem("Follow current view (Default)", "follow_view")
    copy_ts_combo.addItem("Always use assembled story time", "assembled")
    copy_ts_combo.addItem("Always use original source time", "source")
    copy_ts_combo.addItem("Include both assembled and source time", "both")
    ct_idx = copy_ts_combo.findData(prefs.get("sb_copy_timestamp_mode", "follow_view"))
    if ct_idx >= 0:
        copy_ts_combo.setCurrentIndex(ct_idx)
    copy_ts_combo.setToolTip(
        "Chooses whether timestamps in copied Story Builder text reflect the assembled story timeline, "
        "the original recording timecode, both, or whatever is currently shown in Story Builder."
    )
    copy_ts_row.addWidget(copy_ts_lbl)
    copy_ts_row.addWidget(copy_ts_combo, 1)
    copy_layout.addLayout(copy_ts_row)
    live_widgets["sb_copy_timestamp_mode_combo"] = copy_ts_combo

    src_ind_row = QHBoxLayout()
    src_ind_lbl = QLabel("Source file indicators:")
    src_ind_combo = QComboBox()
    src_ind_combo.addItem("Auto — only when multiple source files are used (Default)", "auto")
    src_ind_combo.addItem("Always show source file names", "always")
    src_ind_combo.addItem("Never show source file names", "never")
    si_idx = src_ind_combo.findData(prefs.get("sb_source_file_indicator_mode", "auto"))
    if si_idx >= 0:
        src_ind_combo.setCurrentIndex(si_idx)
    src_ind_combo.setToolTip(
        "Default rule for showing the originating audio filename alongside speaker labels "
        "in Story Builder transcripts and copied text."
    )
    src_ind_row.addWidget(src_ind_lbl)
    src_ind_row.addWidget(src_ind_combo, 1)
    copy_layout.addLayout(src_ind_row)
    live_widgets["sb_source_file_indicator_mode_combo"] = src_ind_combo

    tab_layout.addWidget(copy_group)

    add_custom_defaults_btn(tab_layout, STORY_BUILDER_NAME, ["story_builder"])
    tab_layout.addStretch()
    return page
