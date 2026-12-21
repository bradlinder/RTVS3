"""assembly/canvas_widget.py — Single-Document Word-Processor Story Builder Workspace.

Hosts the isolated QStackedWidget page for `"project_type": "assembly"` projects:
  - One continuous `StoryScriptDocumentEdit` Word-processor canvas (zero per-clip cards)
  - Slim contextual bar for whichever audio clip the cursor is currently inside
  - Collapsible Source Bin (hidden by default)
  - Live Total Broadcast Runtime counter, Undo/Redo, Paste, Relink, and Export...
  - Debounced background FFmpeg stitched audio preview with alternating temp WAVs
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_UNSET_SPEAKERS_ARG = object()

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QKeySequence, QShortcut, QUndoStack
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core_utils import get_active_theme_mode
from prs_shared import ffmpeg_path, platform_seq
from shortcuts.schema import format_sequence_display
from speaker_palette import SpeakerColorAssigner
from spellcheck_widgets import attach_spellcheck
from timeline_widgets import TimelineWidget
from transcript_story import Story
from .clipboard import paste_clips_from_clipboard
from .export_dialog import StoryBuilderExportDialog
from .model import (
    CLIP_TYPE_NARRATION,
    MAX_SILENCE_DURATION,
    MIN_SILENCE_DURATION,
    SILENCE_DURATION_PRESETS,
    STORY_BUILDER_NAME,
    TRACK_ROLE_NARRATION,
    VALID_TRACK_ROLES,
    AssemblyClip,
    AssemblyProject,
    AssemblySourceRef,
    resolve_portable_path,
)
from .preferences import (
    effective_story_builder_cut_fade_ms,
    load_story_builder_prefs,
    parse_silence_duration_input,
    set_story_builder_font_scale_pct,
    set_story_builder_view_pref,
)
from .preview_renderer import (
    AssemblyPreviewRenderWorker,
    AssemblyPreviewSession,
    resolve_playable_preview_segments,
)
from .script_editor import StoryScriptDocumentEdit
from .script_ergonomics import (
    DEFAULT_FONT_SCALE_PCT,
    FONT_SCALE_PRESETS,
    clamp_font_scale_pct,
    format_font_scale_label,
    parse_font_scale_label,
    replace_all_in_clips,
    replace_occurrence_in_clips,
    step_font_scale_pct,
)
from .silence_ops import (
    format_silence_duration,
    insert_silence_at_timeline_time,
    replace_clip_with_silence,
    replace_time_range_with_silence,
    resize_silence_clip,
)
from .peak_slicer import SourcePeakCache, slice_assembly_peaks_from_sources
from .source_bin import (
    build_source_ref_from_rtvs,
    extract_full_transcript_clips_from_source,
    extract_marked_clips_from_source,
)
from .speaker_relabel import prompt_relabel_story_speaker
from .cut_pause_ops import (
    permanently_remove_soft_cut_clip,
    restore_soft_cut_clip,
    shorten_all_long_pauses_in_clips,
    soft_cut_clip_by_id,
    trim_single_pause_in_clips,
)
from .streaming_player import (
    StoryBuilderStreamPlayer,
    compute_play_around_edit_window,
)
from comment_widgets import CommentEditorDialog, CommentsPanel
from ui_responsive import FlowLayout
from .script_formatting import (
    HIGHLIGHT_PALETTE,
    VALID_HIGHLIGHT_COLORS,
    build_comments_panel_items,
    new_comment_id,
    normalize_clip_comments,
)
from .audio_polish import (
    LUFS_PRESETS,
    build_per_file_gain_map,
    decode_room_tone_sample_pcm16,
    resolve_room_tone_spec,
)
from .background_worker import ClipWaveformPeaksWorker, LoudnessProbeWorker, RoomToneDecodeWorker
from .trim_engine import (
    adjacent_same_source_extend_limit,
    apply_trim_padding_to_clip,
    are_contiguous_split_clips,
    cut_time_range_from_clips,
    delete_clip_by_id,
    extend_or_trim_clip_edge,
    heal_split_between_clips,
    move_clip_in_sequence,
    reorder_clip_to_slot,
    split_clip_at_timeline_time,
)
from .undo_stack import (
    StoryBuilderClipsCommand,
    serialize_clips_snapshot,
)


def compute_adjacent_edit_point(
    offsets: Sequence[Dict[str, Any]],
    current_sec: float,
    direction: int,
    *,
    epsilon: float = 0.05,
) -> Optional[float]:
    """Return the previous (`direction < 0`) or next (`direction > 0`) clip boundary / edit point."""
    pts: set[float] = {0.0}
    for off in (offsets or []):
        if isinstance(off, dict):
            pts.add(max(0.0, float(off.get("timeline_start", 0.0) or 0.0)))
            pts.add(max(0.0, float(off.get("timeline_end", 0.0) or 0.0)))
    ordered = sorted(pts)
    if not ordered:
        return None
    cur = max(0.0, float(current_sec or 0.0))
    eps = max(0.005, float(epsilon or 0.05))
    if int(direction) < 0:
        earlier = [t for t in ordered if t < cur - eps]
        return earlier[-1] if earlier else ordered[0]
    later = [t for t in ordered if t > cur + eps]
    return later[0] if later else ordered[-1]


def format_broadcast_runtime(seconds: float) -> str:
    """Format duration in seconds as MM:SS.d or HH:MM:SS.d."""
    total = max(0.0, float(seconds or 0.0))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60.0
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:04.1f}"
    return f"{minutes:02d}:{secs:04.1f}"


class StoryBuilderWorkspace(QWidget):
    """Single-document Word-processor Story Builder workspace inside MainWindow."""

    project_modified = Signal(str)
    open_source_requested = Signal(str, float)
    view_state_changed = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._project: AssemblyProject = AssemblyProject()
        self._project_base_dir: Optional[Path] = None
        self._active_clip_id: Optional[str] = None
        self._active_word_start: float = 0.0
        self._syncing = False
        self._render_token = 0
        self._render_worker: Optional[AssemblyPreviewRenderWorker] = None
        self._preview_session = AssemblyPreviewSession()
        self._preview_offsets: List[Dict[str, Any]] = []
        self._preview_wav_path: str = ""
        self._scrubbing = False
        self._last_audio_sig: tuple = ()
        self._clip_stop_at_ms: Optional[int] = None
        self._edge_peak_cache: Dict[tuple, List[float]] = {}
        self._source_peak_cache = SourcePeakCache(max_entries=16)
        self._edge_peaks_token: int = 0
        self._edge_peaks_worker: Optional[ClipWaveformPeaksWorker] = None
        self._edge_peaks_context: Optional[Dict[str, Any]] = None
        self._reloading_preview: bool = False
        self._pending_seek_ms: Optional[int] = None
        self._pending_auto_play: bool = False
        self._immediate_next_render: bool = False
        self._selected_timeline_clip_id: Optional[str] = None
        self._last_edit_anchor_sec: Optional[float] = None
        self._room_tone_pcm_cache: Optional[bytes] = None
        self._room_tone_spec_key: Optional[tuple] = None
        self._room_tone_decode_worker: Optional[RoomToneDecodeWorker] = None
        self._retired_room_tone_workers: List[RoomToneDecodeWorker] = []
        self._loudness_probe_worker: Optional[LoudnessProbeWorker] = None
        self._sb_prefs: Dict[str, Any] = load_story_builder_prefs()
        self._live_shortcut_labels: Dict[str, str] = {}
        self._search_case_sensitive: bool = False
        self._search_whole_word: bool = False
        self._search_allowed_speakers: Optional[List[str]] = None
        self._reaper_live_sync_enabled: bool = False
        self._last_reaper_live_key: Optional[tuple] = None
        self._last_reaper_live_mtime: Optional[float] = None
        self._reaper_live_timer = QTimer(self)
        self._reaper_live_timer.setInterval(120)
        self._reaper_live_timer.timeout.connect(self._poll_reaper_live_playhead)

        self.undo_stack = QUndoStack(self)
        self.undo_stack.setUndoLimit(100)
        self._restoring_undo: bool = False
        self._committed_clips_snapshot: List[Dict[str, Any]] = []
        self._text_undo_timer = QTimer(self)
        self._text_undo_timer.setSingleShot(True)
        self._text_undo_timer.setInterval(600)
        self._text_undo_timer.timeout.connect(self.flush_pending_text_undo)

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._start_preview_render)

        # Primary instant on-demand streaming PCM player (falls back to QMediaPlayer if unavailable)
        self._stream_player = StoryBuilderStreamPlayer(self)
        self._stream_player.positionChanged.connect(self._on_stream_position_changed)
        self._stream_player.durationChanged.connect(self._on_stream_duration_changed)
        self._stream_player.playbackStateChanged.connect(self._on_stream_state_changed)
        self._stream_player.fallbackRequested.connect(self._on_stream_fallback_requested)
        self._use_streaming: bool = self._stream_player.is_available()

        self._player = QMediaPlayer(self)
        self._audio_output = QAudioOutput(self)
        self._player.setAudioOutput(self._audio_output)
        self._player.positionChanged.connect(self._on_preview_position_changed)
        self._player.durationChanged.connect(self._on_preview_duration_changed)
        self._player.playbackStateChanged.connect(self._on_preview_state_changed)
        self._player.mediaStatusChanged.connect(self._on_preview_media_status_changed)

        self._build_ui()
        self._setup_shortcuts()
        self.apply_preferences(re_render=False)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(6)

        # 1. Top Document Header Bar
        header_row = FlowLayout(margin=0, h_spacing=6, v_spacing=4)

        title_lbl = QLabel(f"{STORY_BUILDER_NAME}:", self)
        self.title_input = QLineEdit(self)
        self.title_input.setMinimumWidth(140)
        self.title_input.setPlaceholderText("Untitled Story")
        self.title_input.textEdited.connect(self._on_title_edited)
        try:
            self._title_spellcheck = attach_spellcheck(self.title_input, main_window=self.window())
        except Exception:
            self._title_spellcheck = None

        self.runtime_label = QLabel("Total Runtime: 00:00.0", self)
        self.runtime_label.setStyleSheet("font-weight: 600; padding: 2px 8px;")

        self.undo_btn = QPushButton("Undo", self)
        self.undo_btn.setToolTip("Undo last edit (Ctrl+Z)")
        self.undo_btn.setEnabled(False)

        self.redo_btn = QPushButton("Redo", self)
        self.redo_btn.setToolTip("Redo last edit (Ctrl+Y)")
        self.redo_btn.setEnabled(False)

        self.source_bin_toggle_btn = QPushButton("Source Bin", self)
        self.source_bin_toggle_btn.setCheckable(True)
        self.source_bin_toggle_btn.setChecked(False)
        self.source_bin_toggle_btn.toggled.connect(self._on_toggle_source_bin)

        self.relink_btn = QPushButton("Relink Media...", self)
        self.relink_btn.setEnabled(False)
        self.relink_btn.setVisible(False)
        self.relink_btn.clicked.connect(lambda _chk=False: self.prompt_relink_missing_media())

        self.export_btn = QPushButton("Export", self)
        self.export_btn.setToolTip("Export rough-cut WAV/MP3, Standard Project, multi-track DAW timeline, or printable script (Ctrl+E)")
        export_menu = QMenu(self)
        export_menu.addAction(
            "Export Story... (Ctrl+E)",
            lambda _chk=False: self.open_export_dialog(),
        )
        export_menu.addAction(
            "Export to Standard Project...",
            lambda _chk=False: self.open_as_standard_project_dialog(),
        )
        self.export_btn.setMenu(export_menu)

        self.finish_in_reaper_btn = QPushButton("Send to REAPER", self)
        self.finish_in_reaper_btn.setToolTip(
            "Send this Story Builder sequence to Cockos REAPER (follows your Send to REAPER prompt preference; "
            "press Alt+Shift+R in REAPER when done to return processed audio and edits)"
        )
        self.finish_in_reaper_btn.clicked.connect(lambda _chk=False: self.open_in_reaper())

        self.reaper_sync_btn = QPushButton("DAW / NLE", self)
        self.reaper_sync_btn.setToolTip(
            "REAPER round-trip options or export multi-track timelines for DaVinci Resolve, Final Cut Pro, Premiere Pro, Audition, and Pro Tools"
        )
        reaper_sync_menu = QMenu(self)
        self._reaper_menu_actions: List[Any] = []
        act_finish_rpr = reaper_sync_menu.addAction(
            "Send to REAPER (Ctrl+Shift+R)",
            lambda _chk=False: self.open_in_reaper(),
        )
        act_send_rpr = reaper_sync_menu.addAction(
            "Send to REAPER with Options...",
            lambda _chk=False: self.open_in_reaper(force_options=True),
        )
        sep_rpr_1 = reaper_sync_menu.addSeparator()
        self.reaper_live_sync_action = reaper_sync_menu.addAction("Live Playhead Sync (REAPER Companion)")
        self.reaper_live_sync_action.setCheckable(True)
        self.reaper_live_sync_action.toggled.connect(self.toggle_reaper_live_sync)
        sep_rpr_2 = reaper_sync_menu.addSeparator()
        self.reaper_advanced_sync_menu = reaper_sync_menu.addMenu("Advanced REAPER Sync")
        self.reaper_push_action = self.reaper_advanced_sync_menu.addAction(
            "Push Dialogue Update to REAPER (Alt+Shift+U)",
            lambda _chk=False: self.push_dialogue_to_reaper(),
        )
        self.reaper_pull_action = self.reaper_advanced_sync_menu.addAction(
            "Return Clip Edits Only from REAPER (No Audio Render) (Alt+Shift+B)",
            lambda _chk=False: self.pull_editorial_from_reaper(),
        )
        self.reaper_pull_action.setToolTip(
            "Optional mid-edit sync: Alt+Shift+R already returns both processed audio and edited dialogue timings in one step."
        )
        self.reaper_advanced_sync_menu.addSeparator()
        act_inst_rpr = self.reaper_advanced_sync_menu.addAction(
            "Install REAPER Lua Scripts...",
            lambda _chk=False: self.install_reaper_lua_scripts(),
        )
        sep_rpr_3 = reaper_sync_menu.addSeparator()
        self._reaper_menu_actions.extend([
            act_finish_rpr,
            act_send_rpr,
            sep_rpr_1,
            self.reaper_live_sync_action,
            sep_rpr_2,
            self.reaper_advanced_sync_menu.menuAction(),
            sep_rpr_3,
        ])
        self.daw_fcpxml_action = reaper_sync_menu.addAction(
            "Export FCPXML (DaVinci Resolve / Final Cut)...",
            lambda _chk=False: self.open_export_dialog(initial_format="fcpxml"),
        )
        self.daw_edl_action = reaper_sync_menu.addAction(
            "Export EDL (Premiere / Audition / Pro Tools)...",
            lambda _chk=False: self.open_export_dialog(initial_format="edl"),
        )
        self.reaper_sync_btn.setMenu(reaper_sync_menu)
        self._apply_reaper_integration_visibility()

        header_row.addWidget(title_lbl)
        header_row.addWidget(self.title_input)
        header_row.addWidget(self.runtime_label)
        header_row.addWidget(self.undo_btn)
        header_row.addWidget(self.redo_btn)
        header_row.addWidget(self.source_bin_toggle_btn)
        header_row.addWidget(self.relink_btn)
        header_row.addWidget(self.export_btn)
        header_row.addWidget(self.finish_in_reaper_btn)
        header_row.addWidget(self.reaper_sync_btn)
        root_layout.addLayout(header_row)

        # 2. Compact Stitched Audio Preview Transport Bar
        preview_frame = QFrame(self)
        self.preview_transport_bar = preview_frame
        preview_frame.setFrameShape(QFrame.Shape.StyledPanel)
        preview_vbox = QVBoxLayout(preview_frame)
        preview_vbox.setContentsMargins(8, 4, 8, 4)
        preview_vbox.setSpacing(3)
        preview_row = FlowLayout(margin=0, h_spacing=6, v_spacing=4)

        self.preview_play_btn = QPushButton("Play Preview", preview_frame)
        self.preview_play_btn.setEnabled(False)
        self.preview_play_btn.clicked.connect(self.toggle_preview_playback)

        self.preview_stop_btn = QPushButton("Stop", preview_frame)
        self.preview_stop_btn.setEnabled(False)
        self.preview_stop_btn.clicked.connect(self.stop_preview_playback)

        self.audition_edit_btn = QPushButton("Audition Edit", preview_frame)
        self.audition_edit_btn.setToolTip("Play ~1.75s before and after the current edit or playhead (Shift+Space)")
        self.audition_edit_btn.setEnabled(False)
        self.audition_edit_btn.clicked.connect(lambda _checked=False: self.play_around_edit())

        self.split_clip_btn = QPushButton("Split", preview_frame)
        self.split_clip_btn.setToolTip("Split audio clip at playhead (S)")
        self.split_clip_btn.setEnabled(False)
        self.split_clip_btn.clicked.connect(lambda _checked=False: self.split_clip_at_playhead())

        self.delete_clip_btn = QPushButton("Delete Clip", preview_frame)
        self.delete_clip_btn.setToolTip("Delete selected clip from timeline (Delete)")
        self.delete_clip_btn.setEnabled(False)
        self.delete_clip_btn.clicked.connect(lambda _checked=False: self.delete_selected_timeline_clip())

        self.cut_selection_btn = QPushButton("Cut Selection", preview_frame)
        self.cut_selection_btn.setToolTip("Remove highlighted silence/audio from the waveform (Shift+Delete)")
        self.cut_selection_btn.setEnabled(False)
        self.cut_selection_btn.clicked.connect(self._on_cut_selection_btn_clicked)

        self.speed_combo = QComboBox(preview_frame)
        self.speed_combo.addItems(["0.75x", "1.0x", "1.25x", "1.5x", "2.0x"])
        self.speed_combo.setCurrentText("1.0x")
        self.speed_combo.setToolTip("Preview playback speed")
        self.speed_combo.currentTextChanged.connect(self._on_speed_changed)

        self.audio_polish_btn = QPushButton("Audio Polish", preview_frame)
        self.audio_polish_btn.setToolTip(
            "Configure Room Tone Fill for pauses and EBU R128 Target LUFS loudness leveling"
        )
        self.audio_polish_btn.clicked.connect(self._show_audio_polish_menu)

        self.add_section_btn = QPushButton("Add Section...", preview_frame)
        self.add_section_btn.setToolTip(
            "Insert a Story / Section Divider heading at the script cursor (carries into REAPER Regions, MP3 Chapters, and Standard View Stories)"
        )
        self.add_section_btn.clicked.connect(lambda _checked=False: self.add_section_divider())

        self.preview_time_label = QLabel("00:00.0 / 00:00.0", preview_frame)
        self.preview_loading_bar = QProgressBar(preview_frame)
        self.preview_loading_bar.setRange(0, 0)
        self.preview_loading_bar.setTextVisible(False)
        self.preview_loading_bar.setFixedSize(90, 12)
        self.preview_loading_bar.setVisible(False)
        self.preview_status_label = QLabel("Paste audio clips or type narration to begin", preview_frame)
        self.preview_status_label.setWordWrap(True)

        preview_row.addWidget(self.preview_play_btn)
        preview_row.addWidget(self.preview_stop_btn)
        preview_row.addWidget(self.audition_edit_btn)
        preview_row.addWidget(QLabel("Speed:", preview_frame))
        preview_row.addWidget(self.speed_combo)
        preview_row.addWidget(self.preview_time_label)
        preview_vbox.addLayout(preview_row)

        preview_status_row = FlowLayout(margin=0, h_spacing=6, v_spacing=4)
        preview_status_row.addWidget(self.split_clip_btn)
        preview_status_row.addWidget(self.delete_clip_btn)
        preview_status_row.addWidget(self.cut_selection_btn)
        preview_status_row.addWidget(self.audio_polish_btn)
        preview_status_row.addWidget(self.add_section_btn)
        preview_status_row.addWidget(self.preview_loading_bar)
        preview_status_row.addWidget(self.preview_status_label)
        preview_vbox.addLayout(preview_status_row)
        root_layout.addWidget(preview_frame)

        # Standard-Window TimelineWidget (isolated via story_builder_mode=True)
        self.preview_timeline = TimelineWidget(self)
        self.preview_timeline.canvas.story_builder_mode = True
        self.preview_timeline.canvas.positionClicked.connect(self._on_timeline_position_clicked)
        self.preview_timeline.canvas.selectionRangeChanged.connect(self._on_waveform_selection_changed)
        self.preview_timeline.storyClicked.connect(self._on_timeline_story_clicked)
        self.preview_timeline.storyDoubleClicked.connect(self._on_timeline_story_double_clicked)
        self.preview_timeline.storyContextMenuRequested.connect(self._show_timeline_context_menu)
        self.preview_timeline.storyEdgeDragStarted.connect(self._on_timeline_edge_drag_started)
        self.preview_timeline.storyEdgeTrimmed.connect(self._on_timeline_edge_trimmed)
        self.preview_timeline.storyClipReordered.connect(self._on_timeline_clip_reordered)
        self.preview_timeline.storyClipReorderHoverChanged.connect(self._on_timeline_clip_reorder_hover)
        root_layout.addWidget(self.preview_timeline)

        # 3. Slim Contextual Clip Bar (tracks active cursor clip)
        self.context_bar = QFrame(self)
        self.context_bar.setFrameShape(QFrame.Shape.StyledPanel)
        ctx_vbox = QVBoxLayout(self.context_bar)
        ctx_vbox.setContentsMargins(8, 4, 8, 4)
        ctx_vbox.setSpacing(3)
        ctx_row = FlowLayout(margin=0, h_spacing=6, v_spacing=4)

        self.ctx_status_label = QLabel("Narration / Script (Plain Text)", self.context_bar)
        self.ctx_status_label.setWordWrap(True)
        self.ctx_role_combo = QComboBox(self.context_bar)
        self.ctx_role_combo.addItems(list(VALID_TRACK_ROLES))
        self.ctx_role_combo.setEnabled(False)
        self.ctx_role_combo.currentTextChanged.connect(self._on_ctx_role_changed)

        self.ctx_speaker_input = QLineEdit(self.context_bar)
        self.ctx_speaker_input.setPlaceholderText("Speaker")
        self.ctx_speaker_input.setMaximumWidth(150)
        self.ctx_speaker_input.setEnabled(False)
        self.ctx_speaker_input.textEdited.connect(self._on_ctx_speaker_changed)

        self.ctx_pad_in_spin = QDoubleSpinBox(self.context_bar)
        self.ctx_pad_in_spin.setRange(-30.0, 10.0)
        self.ctx_pad_in_spin.setSingleStep(0.1)
        self.ctx_pad_in_spin.setDecimals(2)
        self.ctx_pad_in_spin.setSuffix("s")
        self.ctx_pad_in_spin.setToolTip("Negative trims inward; positive adds padding")
        self.ctx_pad_in_spin.setEnabled(False)
        self.ctx_pad_in_spin.valueChanged.connect(self._on_ctx_padding_changed)

        self.ctx_pad_out_spin = QDoubleSpinBox(self.context_bar)
        self.ctx_pad_out_spin.setRange(-30.0, 10.0)
        self.ctx_pad_out_spin.setSingleStep(0.1)
        self.ctx_pad_out_spin.setDecimals(2)
        self.ctx_pad_out_spin.setSuffix("s")
        self.ctx_pad_out_spin.setToolTip("Negative trims inward; positive adds padding")
        self.ctx_pad_out_spin.setEnabled(False)
        self.ctx_pad_out_spin.valueChanged.connect(self._on_ctx_padding_changed)

        self.ctx_fade_in_spin = QDoubleSpinBox(self.context_bar)
        self.ctx_fade_in_spin.setRange(0.0, 30.0)
        self.ctx_fade_in_spin.setSingleStep(0.25)
        self.ctx_fade_in_spin.setDecimals(2)
        self.ctx_fade_in_spin.setSuffix("s")
        self.ctx_fade_in_spin.setToolTip("Audible fade-in duration for this clip (live preview & export)")
        self.ctx_fade_in_spin.setEnabled(False)
        self.ctx_fade_in_spin.valueChanged.connect(self._on_ctx_fades_changed)

        self.ctx_fade_out_spin = QDoubleSpinBox(self.context_bar)
        self.ctx_fade_out_spin.setRange(0.0, 30.0)
        self.ctx_fade_out_spin.setSingleStep(0.25)
        self.ctx_fade_out_spin.setDecimals(2)
        self.ctx_fade_out_spin.setSuffix("s")
        self.ctx_fade_out_spin.setToolTip("Audible fade-out duration for this clip (live preview & export)")
        self.ctx_fade_out_spin.setEnabled(False)
        self.ctx_fade_out_spin.valueChanged.connect(self._on_ctx_fades_changed)

        self.ctx_fade_curve_combo = QComboBox(self.context_bar)
        self.ctx_fade_curve_combo.addItem("Linear", "linear")
        self.ctx_fade_curve_combo.addItem("Exponential", "exponential")
        self.ctx_fade_curve_combo.addItem("Logarithmic", "logarithmic")
        self.ctx_fade_curve_combo.addItem("S-Curve", "s_curve")
        self.ctx_fade_curve_combo.setToolTip("Fade curve shape for this clip")
        self.ctx_fade_curve_combo.setEnabled(False)
        self.ctx_fade_curve_combo.currentIndexChanged.connect(self._on_ctx_fades_changed)

        self.ctx_play_clip_btn = QPushButton("Play Clip", self.context_bar)
        self.ctx_play_clip_btn.setToolTip("Audition only the active clip")
        self.ctx_play_clip_btn.setEnabled(False)
        self.ctx_play_clip_btn.clicked.connect(self.play_active_clip)

        self.ctx_trim_btn = QPushButton("Trim Audio...", self.context_bar)
        self.ctx_trim_btn.setToolTip("Open visual waveform trimmer for the active clip")
        self.ctx_trim_btn.setEnabled(False)
        self.ctx_trim_btn.clicked.connect(self.open_trim_dialog)

        self.ctx_open_source_btn = QPushButton("Open Source", self.context_bar)
        self.ctx_open_source_btn.setEnabled(False)
        self.ctx_open_source_btn.clicked.connect(self._on_ctx_open_source)

        ctx_row.addWidget(self.ctx_status_label)
        ctx_row.addWidget(QLabel("Role:", self.context_bar))
        ctx_row.addWidget(self.ctx_role_combo)
        ctx_row.addWidget(QLabel("Speaker:", self.context_bar))
        ctx_row.addWidget(self.ctx_speaker_input)
        self.ctx_rename_spk_btn = QPushButton("Rename...", self.context_bar)
        self.ctx_rename_spk_btn.setToolTip("Rename this speaker across all clips in the Story Builder project")
        self.ctx_rename_spk_btn.setEnabled(False)
        self.ctx_rename_spk_btn.clicked.connect(self._on_ctx_rename_speaker)
        ctx_row.addWidget(self.ctx_rename_spk_btn)
        ctx_vbox.addLayout(ctx_row)

        ctx_row2 = FlowLayout(margin=0, h_spacing=6, v_spacing=4)
        ctx_row2.addWidget(QLabel("In:", self.context_bar))
        ctx_row2.addWidget(self.ctx_pad_in_spin)
        ctx_row2.addWidget(QLabel("Out:", self.context_bar))
        ctx_row2.addWidget(self.ctx_pad_out_spin)
        ctx_row2.addWidget(QLabel("Fade In:", self.context_bar))
        ctx_row2.addWidget(self.ctx_fade_in_spin)
        ctx_row2.addWidget(QLabel("Fade Out:", self.context_bar))
        ctx_row2.addWidget(self.ctx_fade_out_spin)
        ctx_row2.addWidget(self.ctx_fade_curve_combo)
        ctx_row2.addWidget(self.ctx_play_clip_btn)
        ctx_row2.addWidget(self.ctx_trim_btn)
        ctx_row2.addWidget(self.ctx_open_source_btn)
        ctx_vbox.addLayout(ctx_row2)
        root_layout.addWidget(self.context_bar)

        # 4. Main Splitter: Optional Source Bin (collapsed by default) | Search Bar + Word-Doc Script Editor
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal, self)

        self.source_bin_panel = QWidget(self.main_splitter)
        bin_layout = QVBoxLayout(self.source_bin_panel)
        bin_layout.setContentsMargins(0, 0, 4, 0)
        bin_layout.setSpacing(4)

        bin_header = QLabel("Source Bin", self.source_bin_panel)
        bin_header.setStyleSheet("font-weight: 600;")
        bin_layout.addWidget(bin_header)

        bin_btn_row = QHBoxLayout()
        bin_btn_row.setSpacing(4)
        self.add_source_btn = QPushButton("Add Source Project...", self.source_bin_panel)
        self.add_source_btn.clicked.connect(self.add_source_project_dialog)
        self.import_marked_btn = QPushButton("Import Marked Segments", self.source_bin_panel)
        self.import_marked_btn.setEnabled(False)
        self.import_marked_btn.clicked.connect(self.import_marked_segments_from_selected_source)
        bin_btn_row.addWidget(self.add_source_btn)
        bin_btn_row.addWidget(self.import_marked_btn)
        bin_layout.addLayout(bin_btn_row)

        self.source_list = QListWidget(self.source_bin_panel)
        self.source_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.source_list.customContextMenuRequested.connect(self._show_source_context_menu)
        self.source_list.currentRowChanged.connect(self._on_source_selection_changed)
        bin_layout.addWidget(self.source_list, 1)

        self.script_pane = QWidget(self.main_splitter)
        script_pane_layout = QVBoxLayout(self.script_pane)
        script_pane_layout.setContentsMargins(0, 0, 0, 0)
        script_pane_layout.setSpacing(4)

        script_search_row = FlowLayout(margin=0, h_spacing=6, v_spacing=4)

        self.find_input = QLineEdit(self.script_pane)
        self.find_input.setPlaceholderText("Search script... (Ctrl+F)")
        self.find_input.setToolTip(
            "Search script text (Enter: focus timeline for Space play/pause, Ctrl+G: Next, Ctrl+Shift+G: Previous, Esc: clear search)"
        )
        self.find_input.setClearButtonEnabled(True)
        self.find_input.setMaximumWidth(240)
        self.find_input.textChanged.connect(self._on_search_text_changed)
        self.find_input.returnPressed.connect(self._on_search_return_pressed)

        self.find_prev_btn = QPushButton("▲", self.script_pane)
        self.find_prev_btn.setObjectName("find_prev_btn")
        self.find_prev_btn.setFixedWidth(28)
        self.find_prev_btn.setToolTip("Previous match (Ctrl+Shift+G)")
        self.find_prev_btn.clicked.connect(lambda: self.find_in_script(forward=False))

        self.find_next_btn = QPushButton("▼", self.script_pane)
        self.find_next_btn.setObjectName("find_next_btn")
        self.find_next_btn.setFixedWidth(28)
        self.find_next_btn.setToolTip("Next match (Ctrl+G)")
        self.find_next_btn.clicked.connect(lambda: self.find_in_script(forward=True))

        self.find_count_label = QLabel("0 / 0", self.script_pane)
        self.find_count_label.setMinimumWidth(36)

        self.script_display_btn = QPushButton("Display", self.script_pane)
        self.script_display_btn.setToolTip(
            "Toggle script display options (Silence Markers, Long Pauses, Deleted Cuts, Source Times, Follow Playhead)"
        )
        self.script_display_menu = QMenu(self)

        self.act_show_silence_markers = QAction("Show Silence Markers", self.script_display_menu)
        self.act_show_silence_markers.setCheckable(True)
        self.act_show_silence_markers.setChecked(True)
        self.act_show_silence_markers.toggled.connect(
            lambda checked: self.set_view_panel_visible("silence_markers", bool(checked), persist=True)
        )
        self.script_display_menu.addAction(self.act_show_silence_markers)

        self.act_show_long_pauses = QAction("Show Long-Pause Indicators", self.script_display_menu)
        self.act_show_long_pauses.setCheckable(True)
        self.act_show_long_pauses.setChecked(True)
        self.act_show_long_pauses.toggled.connect(
            lambda checked: self.set_view_panel_visible("long_pauses", bool(checked), persist=True)
        )
        self.script_display_menu.addAction(self.act_show_long_pauses)

        self.act_show_deleted_cuts = QAction("Show Deleted Cuts (Strikethrough)", self.script_display_menu)
        self.act_show_deleted_cuts.setCheckable(True)
        self.act_show_deleted_cuts.setChecked(False)
        self.act_show_deleted_cuts.toggled.connect(
            lambda checked: self.set_view_panel_visible("deleted_cuts", bool(checked), persist=True)
        )
        self.script_display_menu.addAction(self.act_show_deleted_cuts)

        self.act_show_source_times = QAction("Show Source Times", self.script_display_menu)
        self.act_show_source_times.setCheckable(True)
        self.act_show_source_times.setChecked(False)
        self.act_show_source_times.toggled.connect(self._on_toggle_source_times)
        self.script_display_menu.addAction(self.act_show_source_times)

        self.act_show_source_file_names = QAction("Show Source File Names", self.script_display_menu)
        self.act_show_source_file_names.setCheckable(True)
        self.act_show_source_file_names.setChecked(False)
        self.act_show_source_file_names.toggled.connect(self._on_toggle_source_file_names)
        self.script_display_menu.addAction(self.act_show_source_file_names)
        self._source_file_names_user_override: Optional[bool] = None

        self.act_follow_playhead = QAction("Follow Playhead (Ctrl+F12)", self.script_display_menu)
        self.act_follow_playhead.setCheckable(True)
        self.act_follow_playhead.setChecked(True)
        self.act_follow_playhead.toggled.connect(
            lambda checked: self.set_view_panel_visible("follow_playhead", bool(checked), persist=True)
        )
        self.script_display_menu.addAction(self.act_follow_playhead)

        self.act_show_comments_panel = QAction("Comments Sidebar (Ctrl+Alt+C)", self.script_display_menu)
        self.act_show_comments_panel.setCheckable(True)
        self.act_show_comments_panel.setChecked(False)
        self.act_show_comments_panel.toggled.connect(self.set_comments_panel_visible)
        self.script_display_menu.addAction(self.act_show_comments_panel)

        self.script_display_menu.addSeparator()
        self.act_shorten_pauses_menu = QAction("Shorten All Long Pauses...", self.script_display_menu)
        self.act_shorten_pauses_menu.triggered.connect(lambda _chk=False: self.shorten_all_long_pauses())
        self.script_display_menu.addAction(self.act_shorten_pauses_menu)

        self.script_display_btn.setMenu(self.script_display_menu)

        _compact_fmt_qss = "QPushButton { padding: 3px 8px; min-width: 24px; }"
        self.fmt_bold_btn = QPushButton("B", self.script_pane)
        self.fmt_bold_btn.setStyleSheet(_compact_fmt_qss)
        self.fmt_bold_btn.setToolTip("Bold selected script text (Ctrl+B)")
        f_b = self.fmt_bold_btn.font()
        f_b.setBold(True)
        self.fmt_bold_btn.setFont(f_b)

        self.fmt_italic_btn = QPushButton("I", self.script_pane)
        self.fmt_italic_btn.setStyleSheet(_compact_fmt_qss)
        self.fmt_italic_btn.setToolTip("Italicize selected script text (Ctrl+I)")
        f_i = self.fmt_italic_btn.font()
        f_i.setItalic(True)
        self.fmt_italic_btn.setFont(f_i)

        self.fmt_underline_btn = QPushButton("U", self.script_pane)
        self.fmt_underline_btn.setStyleSheet(_compact_fmt_qss)
        self.fmt_underline_btn.setToolTip("Underline selected script text (Ctrl+U)")
        f_u = self.fmt_underline_btn.font()
        f_u.setUnderline(True)
        self.fmt_underline_btn.setFont(f_u)

        self.fmt_highlight_btn = QPushButton("Highlight", self.script_pane)
        self.fmt_highlight_btn.setStyleSheet("QPushButton { padding: 3px 10px; }")
        self.fmt_highlight_btn.setToolTip("Highlight selected script text")
        self.fmt_highlight_menu = QMenu(self)
        for hl_key in VALID_HIGHLIGHT_COLORS:
            h_act = QAction(HIGHLIGHT_PALETTE[hl_key]["label"], self.fmt_highlight_menu)
            h_act.triggered.connect(lambda _chk=False, c=hl_key: self.script_editor.apply_selection_highlight(c))
            self.fmt_highlight_menu.addAction(h_act)
        self.fmt_highlight_menu.addSeparator()
        hl_clr_act = QAction("Clear Highlight", self.fmt_highlight_menu)
        hl_clr_act.triggered.connect(lambda _chk=False: self.script_editor.apply_selection_highlight(""))
        self.fmt_highlight_menu.addAction(hl_clr_act)
        self.fmt_highlight_btn.setMenu(self.fmt_highlight_menu)

        self.font_size_label = QLabel("Font:", self.script_pane)
        self.font_size_combo = QComboBox(self.script_pane)
        for pct in FONT_SCALE_PRESETS:
            self.font_size_combo.addItem(format_font_scale_label(pct), pct)
        self.font_size_combo.setCurrentText(format_font_scale_label(DEFAULT_FONT_SCALE_PCT))
        self.font_size_combo.setToolTip("Script font size (Ctrl++ / Ctrl+- / Ctrl+0)")
        self.font_size_combo.setMinimumWidth(68)
        self.font_size_combo.currentTextChanged.connect(self._on_font_size_combo_changed)

        script_search_row.addWidget(self.find_input)
        script_search_row.addWidget(self.find_prev_btn)
        script_search_row.addWidget(self.find_next_btn)
        script_search_row.addWidget(self.find_count_label)
        script_search_row.addWidget(self.fmt_bold_btn)
        script_search_row.addWidget(self.fmt_italic_btn)
        script_search_row.addWidget(self.fmt_underline_btn)
        script_search_row.addWidget(self.fmt_highlight_btn)
        script_search_row.addWidget(self.script_display_btn)
        script_search_row.addWidget(self.font_size_label)
        script_search_row.addWidget(self.font_size_combo)
        script_pane_layout.addLayout(script_search_row)

        self.script_editor = StoryScriptDocumentEdit(self.script_pane)
        self.script_editor.document_reconciled.connect(self._on_document_reconciled)
        self.script_editor.active_clip_changed.connect(self._on_active_clip_changed)
        self.script_editor.selectionChanged.connect(self._on_script_selection_changed)
        self._mirroring_selection: bool = False
        self._waveform_selection_from_script: bool = False
        self.script_editor.open_source_requested.connect(self._on_editor_open_source)
        self.script_editor.gutter_clip_clicked.connect(self._on_gutter_clip_clicked)
        self.script_editor.word_clicked.connect(self._on_word_clicked)
        self.script_editor.undo_requested.connect(self.undo)
        self.script_editor.redo_requested.connect(self.redo)
        self.script_editor.speaker_relabel_requested.connect(self._on_speaker_relabel_requested)
        self.script_editor.clip_role_change_requested.connect(self._on_clip_role_change_requested)
        self.script_editor.clip_play_requested.connect(
            lambda cid: (setattr(self, "_active_clip_id", cid), self.play_active_clip())
        )
        self.script_editor.clip_trim_requested.connect(
            lambda cid: (setattr(self, "_active_clip_id", cid), self.open_trim_dialog())
        )
        self.script_editor.clip_move_requested.connect(
            lambda cid, direction: self.move_selected_clip(direction, clip_id=cid)
        )
        self.script_editor.silence_clips_committed.connect(self._on_editor_silence_clips_committed)
        self.script_editor.toggle_silence_markers_requested.connect(
            lambda checked: self.set_view_panel_visible("silence_markers", bool(checked), persist=True)
        )
        self.script_editor.toggle_deleted_cuts_requested.connect(
            lambda checked: self.set_view_panel_visible("deleted_cuts", bool(checked), persist=True)
        )
        self.script_editor.toggle_long_pauses_requested.connect(
            lambda checked: self.set_view_panel_visible("long_pauses", bool(checked), persist=True)
        )
        self.script_editor.restore_soft_cut_requested.connect(self.restore_soft_cut)
        self.script_editor.purge_soft_cut_requested.connect(self.permanently_remove_soft_cut)
        self.script_editor.pause_trim_requested.connect(self.trim_long_pause)
        self.script_editor.shorten_all_pauses_requested.connect(self.shorten_all_long_pauses)
        self.script_editor.add_comment_requested.connect(self.add_comment_from_selection)
        self.fmt_bold_btn.clicked.connect(lambda _chk=False: self.script_editor.toggle_selection_bold())
        self.fmt_italic_btn.clicked.connect(lambda _chk=False: self.script_editor.toggle_selection_italic())
        self.fmt_underline_btn.clicked.connect(lambda _chk=False: self.script_editor.toggle_selection_underline())
        self.undo_stack.canUndoChanged.connect(lambda _v: self._sync_undo_buttons())
        self.undo_stack.canRedoChanged.connect(lambda _v: self._sync_undo_buttons())
        self.undo_btn.clicked.connect(self.undo)
        self.redo_btn.clicked.connect(self.redo)
        script_pane_layout.addWidget(self.script_editor, 1)

        # Reusable Standard-View Comments Sidebar (docked right pane, hidden by default)
        self._comments_panel_items: List[Dict[str, Any]] = []
        self.comments_panel = CommentsPanel(self.main_splitter)
        self.comments_panel.addRequested.connect(self.add_comment_from_selection)
        self.comments_panel.closeRequested.connect(lambda: self.set_comments_panel_visible(False))
        self.comments_panel.commentSeekRequested.connect(self._on_comment_card_clicked)
        self.comments_panel.commentEditRequested.connect(self._edit_comment_by_panel_index)
        self.comments_panel.commentDeleteRequested.connect(self._delete_comment_by_panel_index)

        self.main_splitter.addWidget(self.source_bin_panel)
        self.main_splitter.addWidget(self.script_pane)
        self.main_splitter.addWidget(self.comments_panel)
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 4)
        self.main_splitter.setStretchFactor(2, 1)
        root_layout.addWidget(self.main_splitter, 1)

        # Collapse Source Bin and Comments Sidebar by default (zero-flash discipline)
        self.source_bin_panel.setVisible(False)
        self.comments_panel.setVisible(False)

    def _setup_shortcuts(self) -> None:
        # Route workspace-level Ctrl+V / Ctrl+X cleanly respecting QLineEdit & script editor focus
        self._sc_paste = QShortcut(QKeySequence.StandardKey.Paste, self)
        self._sc_paste.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_paste.activated.connect(self._on_workspace_paste_shortcut)

        self._sc_cut_clip = QShortcut(platform_seq("Ctrl+X"), self)
        self._sc_cut_clip.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_cut_clip.activated.connect(self._on_workspace_cut_shortcut)

        self._sc_move_clip_earlier = QShortcut(QKeySequence("Alt+Up"), self)
        self._sc_move_clip_earlier.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_move_clip_earlier.activated.connect(self.move_selected_clip_earlier)

        self._sc_move_clip_later = QShortcut(QKeySequence("Alt+Down"), self)
        self._sc_move_clip_later.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_move_clip_later.activated.connect(self.move_selected_clip_later)

        self._sc_play_pause = QShortcut(QKeySequence("Ctrl+Space"), self)
        self._sc_play_pause.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_play_pause.activated.connect(self.toggle_preview_playback)

        self._sc_play_around_edit = QShortcut(QKeySequence("Shift+Space"), self)
        self._sc_play_around_edit.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_play_around_edit.activated.connect(self.play_around_edit)

        self._sc_capture_room_tone = QShortcut(platform_seq("Ctrl+Alt+R"), self)
        self._sc_capture_room_tone.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_capture_room_tone.activated.connect(lambda: self.capture_room_tone_from_timeline())

        self._sc_toggle_lufs_preview = QShortcut(platform_seq("Ctrl+Alt+L"), self)
        self._sc_toggle_lufs_preview.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_toggle_lufs_preview.activated.connect(
            lambda: self.set_preview_loudness_enabled(
                not bool(getattr(self._project, "preview_normalize_loudness", False))
            )
        )

        self._sc_escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self._sc_escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_escape.activated.connect(self.handle_escape_action)
        self._sc_escape.activatedAmbiguously.connect(self.handle_escape_action)

        # Milestone 5.5 DAW navigation & playback shortcuts + Milestone 5.3 mute/silence shortcuts
        self._sc_jump_prev_edit = QShortcut(QKeySequence("Alt+Left"), self)
        self._sc_jump_prev_edit.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_jump_prev_edit.activated.connect(self.jump_to_previous_edit_point)

        self._sc_jump_next_edit = QShortcut(QKeySequence("Alt+Right"), self)
        self._sc_jump_next_edit.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_jump_next_edit.activated.connect(self.jump_to_next_edit_point)

        self._sc_toggle_loop = QShortcut(QKeySequence("Ctrl+L"), self)
        self._sc_toggle_loop.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_toggle_loop.activated.connect(self.toggle_loop_playback)

        self._sc_jump_start = QShortcut(QKeySequence("Ctrl+Home"), self)
        self._sc_jump_start.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_jump_start.activated.connect(self.jump_to_story_start)

        self._sc_jump_end = QShortcut(QKeySequence("Ctrl+End"), self)
        self._sc_jump_end.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_jump_end.activated.connect(self.jump_to_story_end)

        self._sc_zoom_fit = QShortcut(QKeySequence("Ctrl+Shift+0"), self)
        self._sc_zoom_fit.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_zoom_fit.activated.connect(self.zoom_timeline_to_fit)

        self._sc_toggle_mute_clip = QShortcut(QKeySequence("Alt+M"), self)
        self._sc_toggle_mute_clip.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_toggle_mute_clip.activated.connect(self.toggle_mute_selected_clip)

        self._sc_replace_with_silence = QShortcut(QKeySequence("Ctrl+Shift+Delete"), self)
        self._sc_replace_with_silence.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_replace_with_silence.activated.connect(self.replace_selected_with_silence)

        self._sc_reaper_push = QShortcut(QKeySequence("Alt+Shift+U"), self)
        self._sc_reaper_push.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_reaper_push.activated.connect(self.push_dialogue_to_reaper)

        self._sc_reaper_pull = QShortcut(QKeySequence("Alt+Shift+B"), self)
        self._sc_reaper_pull.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_reaper_pull.activated.connect(self.pull_editorial_from_reaper)

        self._sc_reaper_live_sync = QShortcut(QKeySequence("Alt+Shift+L"), self)
        self._sc_reaper_live_sync.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_reaper_live_sync.activated.connect(lambda: self.reaper_live_sync_action.toggle())

        self._sc_correct_words = QShortcut(QKeySequence("Alt+W"), self.script_editor)
        self._sc_correct_words.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_correct_words.activated.connect(lambda: self.script_editor.correct_selected_words())

        self._sc_split_audio_narration = QShortcut(QKeySequence("Ctrl+Return"), self.script_editor)
        self._sc_split_audio_narration.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_split_audio_narration.activated.connect(self.script_editor.split_audio_at_cursor)

        # Focused timeline-only shortcuts (never interfere with typing in transcript)
        self._sc_tl_split = QShortcut(QKeySequence(Qt.Key.Key_S), self.preview_timeline)
        self._sc_tl_split.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_split.activated.connect(self.split_clip_at_playhead)

        self._sc_tl_shift_del = QShortcut(QKeySequence("Shift+Delete"), self.preview_timeline)
        self._sc_tl_shift_del.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_shift_del.activated.connect(self._on_cut_selection_btn_clicked)

        self._sc_tl_del = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.preview_timeline)
        self._sc_tl_del.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_del.activated.connect(self._on_timeline_delete_key)

        self._sc_tl_bksp = QShortcut(QKeySequence(Qt.Key.Key_Backspace), self.preview_timeline)
        self._sc_tl_bksp.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_bksp.activated.connect(self._on_timeline_delete_key)

        self._sc_tl_space = QShortcut(QKeySequence(Qt.Key.Key_Space), self.preview_timeline)
        self._sc_tl_space.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_space.activated.connect(self.toggle_preview_playback)

        self._sc_tl_left = QShortcut(QKeySequence(Qt.Key.Key_Left), self.preview_timeline)
        self._sc_tl_left.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_left.activated.connect(lambda: self._nudge_playhead(-1.0))

        self._sc_tl_right = QShortcut(QKeySequence(Qt.Key.Key_Right), self.preview_timeline)
        self._sc_tl_right.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_right.activated.connect(lambda: self._nudge_playhead(1.0))

        self._sc_tl_sleft = QShortcut(QKeySequence("Shift+Left"), self.preview_timeline)
        self._sc_tl_sleft.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_sleft.activated.connect(lambda: self._nudge_playhead(-5.0))

        self._sc_tl_sright = QShortcut(QKeySequence("Shift+Right"), self.preview_timeline)
        self._sc_tl_sright.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_sright.activated.connect(lambda: self._nudge_playhead(5.0))

        self._sc_tl_home = QShortcut(QKeySequence(Qt.Key.Key_Home), self.preview_timeline)
        self._sc_tl_home.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_home.activated.connect(self.jump_to_story_start)

        self._sc_tl_end = QShortcut(QKeySequence(Qt.Key.Key_End), self.preview_timeline)
        self._sc_tl_end.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_end.activated.connect(self.jump_to_story_end)

        self._sc_tl_fit = QShortcut(QKeySequence(Qt.Key.Key_0), self.preview_timeline)
        self._sc_tl_fit.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_fit.activated.connect(self.zoom_timeline_to_fit)

        self._sc_tl_mute = QShortcut(QKeySequence(Qt.Key.Key_M), self.preview_timeline)
        self._sc_tl_mute.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._sc_tl_mute.activated.connect(self.toggle_mute_selected_clip)

    def _shortcut_label(self, action_id: str, default_label: str = "") -> str:
        val = self._live_shortcut_labels.get(action_id)
        if val is None:
            return default_label
        return val

    def _shortcut_suffix(self, action_id: str, default_label: str = "") -> str:
        lbl = self._shortcut_label(action_id, default_label)
        return f" ({lbl})" if lbl else ""

    def apply_shortcuts(self, shortcuts_mgr: Any = None) -> None:
        """Synchronize Story Builder QShortcuts and tooltips to the user's current shortcut bindings."""
        mgr = shortcuts_mgr
        if mgr is None:
            win = self.window()
            mgr = getattr(win, "shortcuts_manager", None) if win is not None else None
        if mgr is None or not hasattr(mgr, "get_current_shortcut"):
            return

        bindings = [
            ("sb_play_pause", self._sc_play_pause),
            ("sb_play_around_edit", self._sc_play_around_edit),
            ("sb_capture_room_tone", self._sc_capture_room_tone),
            ("sb_toggle_lufs_preview", self._sc_toggle_lufs_preview),
            ("sb_split_playhead", self._sc_tl_split),
            ("sb_cut_selection", self._sc_tl_shift_del),
            ("sb_delete_clip", self._sc_tl_del),
            ("sb_replace_with_silence", self._sc_replace_with_silence),
            ("sb_toggle_mute_clip", self._sc_toggle_mute_clip),
            ("sb_jump_prev_edit", self._sc_jump_prev_edit),
            ("sb_jump_next_edit", self._sc_jump_next_edit),
            ("sb_toggle_loop", self._sc_toggle_loop),
            ("sb_jump_start", self._sc_jump_start),
            ("sb_jump_end", self._sc_jump_end),
            ("sb_zoom_fit", self._sc_zoom_fit),
            ("sb_correct_words", self._sc_correct_words),
            ("sb_split_audio_narration", self._sc_split_audio_narration),
            ("sb_cut_clip", self._sc_cut_clip),
            ("sb_move_clip_earlier", self._sc_move_clip_earlier),
            ("sb_move_clip_later", self._sc_move_clip_later),
            ("sb_reaper_push_dialogue", self._sc_reaper_push),
            ("sb_reaper_pull_editorial", self._sc_reaper_pull),
            ("sb_reaper_toggle_live_sync", self._sc_reaper_live_sync),
        ]
        for action_id, sc_obj in bindings:
            seq_str = str(mgr.get_current_shortcut(action_id) or "").strip()
            if not seq_str or seq_str.lower() in ("none", "<none>"):
                sc_obj.setKey(QKeySequence())
                self._live_shortcut_labels[action_id] = ""
            else:
                sc_obj.setKey(platform_seq(seq_str))
                self._live_shortcut_labels[action_id] = format_sequence_display(seq_str)

        self.preview_play_btn.setToolTip(
            f"Play or pause stitched audio preview{self._shortcut_suffix('sb_play_pause', 'Ctrl+Space')}"
        )
        if hasattr(self, "reaper_push_action"):
            self.reaper_push_action.setText(
                f"Push Dialogue Update to REAPER{self._shortcut_suffix('sb_reaper_push_dialogue', 'Alt+Shift+U')}"
            )
        if hasattr(self, "reaper_pull_action"):
            self.reaper_pull_action.setText(
                f"Return Clip Edits Only from REAPER (No Audio Render){self._shortcut_suffix('sb_reaper_pull_editorial', 'Alt+Shift+B')}"
            )
        if hasattr(self, "reaper_live_sync_action"):
            self.reaper_live_sync_action.setText(
                f"Live Playhead Sync (REAPER Companion){self._shortcut_suffix('sb_reaper_toggle_live_sync', 'Alt+Shift+L')}"
            )
        self.audition_edit_btn.setToolTip(
            f"Play ~1.75s before and after the current edit or playhead"
            f"{self._shortcut_suffix('sb_play_around_edit', 'Shift+Space')}"
        )
        self.split_clip_btn.setToolTip(
            f"Split audio clip at playhead{self._shortcut_suffix('sb_split_playhead', 'S')}"
        )
        self.delete_clip_btn.setToolTip(
            f"Delete selected clip from timeline{self._shortcut_suffix('sb_delete_clip', 'Del')}"
        )
        drag_mode = str(self._sb_prefs.get("sb_drag_cut_mode", "safer"))
        cut_lbl = self._shortcut_label("sb_cut_selection", "Shift+Del")
        del_lbl = self._shortcut_label("sb_delete_clip", "Del")
        if drag_mode == "immediate":
            combo_keys = " / ".join(k for k in (del_lbl, cut_lbl) if k)
            sfx = f" ({combo_keys})" if combo_keys else ""
        else:
            sfx = f" ({cut_lbl})" if cut_lbl else ""
        self.cut_selection_btn.setToolTip(f"Remove highlighted silence/audio from the waveform{sfx}")

    def _on_workspace_paste_shortcut(self) -> None:
        focused = self.focusWidget()
        if focused is self.script_editor:
            self.script_editor.paste()
            return
        if isinstance(focused, QLineEdit):
            focused.paste()
            return
        self.paste_from_clipboard()

    def _on_workspace_cut_shortcut(self) -> None:
        focused = self.focusWidget()
        if isinstance(focused, QLineEdit):
            focused.cut()
            return
        if focused is self.script_editor:
            if self.script_editor.textCursor().hasSelection():
                self.script_editor.cut()
            return
        self.cut_selected_clip()

    # ------------------------------------------------------------------
    # Project Binding & Reconciliation
    # ------------------------------------------------------------------
    @property
    def block_count(self) -> int:
        return len(self._project.clips)

    def _audio_signature(self, clips: List[AssemblyClip]) -> tuple:
        sig = []
        for c in clips:
            if bool(getattr(c, "is_soft_cut", False)):
                continue
            if c.is_audio:
                sig.append((
                    "audio",
                    c.id,
                    c.source_audio_abs or c.source_audio,
                    round(c.effective_start, 3),
                    round(c.effective_end, 3),
                    round(float(getattr(c, "fade_in", 0.0) or 0.0), 3),
                    round(float(getattr(c, "fade_out", 0.0) or 0.0), 3),
                    str(getattr(c, "fade_curve", "linear") or "linear"),
                    bool(getattr(c, "is_muted", False)),
                ))
            elif c.is_silence:
                sig.append(("silence", c.id, round(c.duration(), 3)))
        return tuple(sig)

    def set_project(self, project: AssemblyProject, base_dir: Optional[Path] = None) -> None:
        self.stop_preview_playback()
        self._cancel_active_render()
        self._reloading_preview = False
        self._pending_seek_ms = None
        self._pending_auto_play = False
        self._immediate_next_render = False
        self._selected_timeline_clip_id = None
        self._preview_wav_path = ""
        self._preview_session.clear_cache()
        self._cancel_edge_peaks_worker()
        self._edge_peak_cache.clear()
        self._cancel_loudness_probe_worker()
        self._cancel_room_tone_decode_worker()
        self._room_tone_pcm_cache = None
        self._room_tone_spec_key = None
        self._reaper_source_project_cache = {}
        if getattr(self, "_reaper_live_sync_enabled", False):
            self.toggle_reaper_live_sync(False)
        self._text_undo_timer.stop()
        self.undo_stack.clear()
        self._restoring_undo = False
        c = self.preview_timeline.canvas
        c.zoom_level = 1.0
        c.scroll_offset = 0.0
        c.position = 0.0
        c.selected_story_indices = []
        self._project = project if isinstance(project, AssemblyProject) else AssemblyProject()
        if self._project.clips:
            self._project.clips = self.script_editor.ensure_unique_clip_ids(self._project.clips)
        self._project_base_dir = base_dir
        if self._project.clips:
            self._set_loading_indicator(True, "Loading Story Builder script & waveform...")
            if not os.environ.get("RTVS_TEST_MODE"):
                try:
                    from PySide6.QtWidgets import QApplication as _QApp
                    _QApp.processEvents()
                except Exception:
                    pass
        else:
            self._set_loading_indicator(False)
        self.apply_preferences(re_render=False)
        self._syncing = True
        try:
            self.title_input.setText(self._project.title)
            self.find_input.clear()
            self._search_case_sensitive = False
            self._search_whole_word = False
            self._search_allowed_speakers = None
            self.find_count_label.setText("0 / 0")
            self.act_show_source_times.setChecked(bool(self._sb_prefs.get("sb_default_show_source_times", False)))
            self._source_file_names_user_override = None
            self.script_editor.set_narration_wpm(self._project.narration_wpm)
            if hasattr(self.script_editor, "set_paragraph_rules"):
                self.script_editor.set_paragraph_rules(
                    min_words=getattr(self._project, "min_words_per_paragraph", None),
                    silence_threshold=getattr(self._project, "silence_threshold", None),
                    language=getattr(self._project, "transcript_language", None),
                )
            self.script_editor.load_clips(self._project.clips)
            self._sync_source_file_names_visibility()
        finally:
            self._syncing = False
        self._committed_clips_snapshot = serialize_clips_snapshot(self._project.clips)
        self._last_audio_sig = self._audio_signature(self._project.clips)
        self._sync_undo_buttons()
        self._refresh_source_list()
        self._update_runtime_and_missing_indicators()
        self._on_active_clip_changed(self.script_editor.active_audio_info())
        self._sync_audio_polish_to_player()
        self._refresh_comments_panel()
        QTimer.singleShot(50, self.refresh_spellcheck)
        self.script_editor.setFocus()
        self.schedule_preview_render(delay_ms=100)

    def _set_loading_indicator(self, active: bool, status_text: Optional[str] = None) -> None:
        """Show or hide the slim indeterminate loading progress bar in the preview transport bar."""
        bar = getattr(self, "preview_loading_bar", None)
        if bar is not None:
            bar.setVisible(bool(active))
        if status_text is not None and hasattr(self, "preview_status_label"):
            self.preview_status_label.setText(str(status_text))

    def get_project(self) -> AssemblyProject:
        return self._project

    def set_project_base_dir(self, base_dir: Optional[Path]) -> None:
        self._project_base_dir = base_dir
        self._update_runtime_and_missing_indicators()
        self._on_active_clip_changed(self.script_editor.active_audio_info())

    def cleanup(self) -> None:
        self._preview_timer.stop()
        for t_attr in ("_text_undo_timer", "_ctx_speaker_debounce_timer", "_wf_mirror_timer"):
            tmr = getattr(self, t_attr, None)
            if tmr is not None and hasattr(tmr, "stop"):
                try:
                    tmr.stop()
                except Exception:
                    pass
        self._reaper_source_project_cache = {}
        if getattr(self, "_reaper_live_sync_enabled", False):
            self.toggle_reaper_live_sync(False)
        else:
            self._reaper_live_timer.stop()
        self._cancel_active_render()
        self._cancel_edge_peaks_worker()
        self._edge_peak_cache.clear()
        self._cancel_loudness_probe_worker()
        self._cancel_room_tone_decode_worker()
        self._room_tone_pcm_cache = None
        self._room_tone_spec_key = None
        self.stop_preview_playback()
        self._stream_player.cleanup()
        self._player.setSource(QUrl())
        self._preview_session.cleanup()

    def apply_audio_output_device(
        self,
        audio_device: Any = None,
        *,
        device_name: str = "",
        volume: Optional[float] = None,
    ) -> None:
        """Apply hot-swapped or user-selected audio output device to Story Builder players."""
        try:
            if audio_device is not None and not audio_device.isNull() and getattr(self, "_audio_output", None) is not None:
                self._audio_output.setDevice(audio_device)
            if volume is not None and getattr(self, "_audio_output", None) is not None:
                self._audio_output.setVolume(max(0.0, min(1.0, float(volume))))
        except Exception:
            pass
        sp = getattr(self, "_stream_player", None)
        if sp is not None and hasattr(sp, "set_output_device"):
            try:
                sp.set_output_device(device_name, volume=volume)
            except Exception:
                pass

    def _on_toggle_source_bin(self, visible: bool) -> None:
        self.set_view_panel_visible("source_bin", bool(visible), persist=True)

    def get_view_panel_states(self) -> Dict[str, bool]:
        """Return current visibility states for all toggleable Story Builder UI panels."""
        return {
            "timeline": not self.preview_timeline.isHidden(),
            "transport": not self.preview_transport_bar.isHidden(),
            "inspector": not self.context_bar.isHidden(),
            "source_bin": not self.source_bin_panel.isHidden(),
            "waveform": bool(getattr(self.preview_timeline.canvas, "show_waveform", True)),
            "silence_markers": bool(getattr(self.script_editor, "_show_silence_markers", True)),
            "deleted_cuts": bool(getattr(self.script_editor, "_show_deleted_cuts", False)),
            "long_pauses": bool(getattr(self.script_editor, "_show_long_pauses", True)),
            "follow_playhead": bool(getattr(self.script_editor, "_follow_playhead", True)),
        }

    def set_view_panel_visible(self, panel_key: str, visible: bool, *, persist: bool = True) -> None:
        """Show or hide a Story Builder panel (`timeline`, `transport`, `inspector`, `source_bin`, `waveform`, `silence_markers`, `deleted_cuts`, `long_pauses`, `follow_playhead`)."""
        v = bool(visible)
        pref_key = None
        if panel_key == "timeline":
            self.preview_timeline.setVisible(v)
            pref_key = "sb_view_timeline"
        elif panel_key == "transport":
            self.preview_transport_bar.setVisible(v)
            pref_key = "sb_view_transport"
        elif panel_key == "inspector":
            self.context_bar.setVisible(v)
            pref_key = "sb_view_inspector"
        elif panel_key == "source_bin":
            self.source_bin_panel.setVisible(v)
            self.source_bin_toggle_btn.blockSignals(True)
            self.source_bin_toggle_btn.setChecked(v)
            self.source_bin_toggle_btn.blockSignals(False)
            pref_key = "sb_view_source_bin"
        elif panel_key == "waveform":
            if hasattr(self.preview_timeline, "set_timeline_views"):
                self.preview_timeline.set_timeline_views(v, False)
            elif hasattr(self.preview_timeline.canvas, "set_timeline_views"):
                self.preview_timeline.canvas.set_timeline_views(v, False)
            pref_key = "sb_view_waveform"
        elif panel_key == "silence_markers":
            self.script_editor.set_show_silence_markers(v)
            self.act_show_silence_markers.blockSignals(True)
            self.act_show_silence_markers.setChecked(v)
            self.act_show_silence_markers.blockSignals(False)
            pref_key = "sb_show_silence_markers"
        elif panel_key == "deleted_cuts":
            self.script_editor.set_show_deleted_cuts(v)
            self.act_show_deleted_cuts.blockSignals(True)
            self.act_show_deleted_cuts.setChecked(v)
            self.act_show_deleted_cuts.blockSignals(False)
            pref_key = "sb_show_deleted_cuts"
        elif panel_key == "long_pauses":
            self.script_editor.set_show_long_pauses(v)
            self.act_show_long_pauses.blockSignals(True)
            self.act_show_long_pauses.setChecked(v)
            self.act_show_long_pauses.blockSignals(False)
            pref_key = "sb_show_long_pauses"
        elif panel_key == "follow_playhead":
            self.script_editor.set_follow_playhead(v)
            self.act_follow_playhead.blockSignals(True)
            self.act_follow_playhead.setChecked(v)
            self.act_follow_playhead.blockSignals(False)
            pref_key = "sb_follow_playhead"
        else:
            return

        if pref_key:
            self._sb_prefs[pref_key] = v
            if persist:
                set_story_builder_view_pref(pref_key, v)
        self.view_state_changed.emit()

    def _apply_saved_view_panel_states(self) -> None:
        self.set_view_panel_visible("timeline", bool(self._sb_prefs.get("sb_view_timeline", True)), persist=False)
        self.set_view_panel_visible("transport", bool(self._sb_prefs.get("sb_view_transport", True)), persist=False)
        self.set_view_panel_visible("inspector", bool(self._sb_prefs.get("sb_view_inspector", True)), persist=False)
        self.set_view_panel_visible("source_bin", bool(self._sb_prefs.get("sb_view_source_bin", False)), persist=False)
        self.set_view_panel_visible("waveform", bool(self._sb_prefs.get("sb_view_waveform", True)), persist=False)
        self.set_view_panel_visible(
            "silence_markers", bool(self._sb_prefs.get("sb_show_silence_markers", True)), persist=False
        )
        self.set_view_panel_visible(
            "deleted_cuts", bool(self._sb_prefs.get("sb_show_deleted_cuts", False)), persist=False
        )
        self.set_view_panel_visible(
            "long_pauses", bool(self._sb_prefs.get("sb_show_long_pauses", True)), persist=False
        )
        self.set_view_panel_visible(
            "follow_playhead", bool(self._sb_prefs.get("sb_follow_playhead", True)), persist=False
        )
        self.set_script_font_scale_pct(int(self._sb_prefs.get("sb_font_scale_pct", DEFAULT_FONT_SCALE_PCT)), persist=False)

    def _on_title_edited(self, text: str) -> None:
        if self._syncing:
            return
        self._project.title = text.strip()
        self.project_modified.emit("Updated story title")

    def apply_preferences(self, re_render: bool = True) -> None:
        """Reload Story Builder preferences from QSettings and apply live to timeline and renderer."""
        old_fade = effective_story_builder_cut_fade_ms(self._sb_prefs)
        old_pps = int(self._sb_prefs.get("sb_waveform_pps", 160))
        old_wpm = float(self._sb_prefs.get("sb_default_wpm", 150.0))
        self._sb_prefs = load_story_builder_prefs()
        self._apply_saved_view_panel_states()

        self.script_editor.set_silence_preferences(
            default_silence_sec=float(self._sb_prefs.get("sb_default_silence_sec", 0.5)),
            delete_replace_with_silence=bool(self._sb_prefs.get("sb_delete_replace_with_silence", False)),
        )
        self.script_editor.set_long_pause_preferences(
            threshold_sec=float(self._sb_prefs.get("sb_long_pause_threshold_sec", 1.0)),
            target_sec=float(self._sb_prefs.get("sb_long_pause_target_sec", 0.35)),
        )
        self.script_editor.set_clipboard_preferences(
            copy_deleted_cuts_mode=str(self._sb_prefs.get("sb_copy_deleted_cuts_mode", "omit")),
            copy_timestamp_mode=str(self._sb_prefs.get("sb_copy_timestamp_mode", "follow_view")),
        )
        self._sync_source_file_names_visibility()

        c = self.preview_timeline.canvas
        c.sb_enable_edge_drag = bool(self._sb_prefs["sb_enable_edge_drag"])
        c.sb_drag_cut_mode = str(self._sb_prefs["sb_drag_cut_mode"])
        c.sb_ruler_only_seek = bool(self._sb_prefs.get("sb_ruler_only_seek", False))

        split_on = bool(self._sb_prefs["sb_enable_split_delete"])
        self.split_clip_btn.setVisible(split_on)
        self.delete_clip_btn.setVisible(split_on)

        drag_mode = str(self._sb_prefs["sb_drag_cut_mode"])
        self.cut_selection_btn.setVisible(drag_mode != "disabled")
        if drag_mode == "disabled":
            self._clear_timeline_selection()
        self.apply_shortcuts()

        new_wpm = max(30.0, float(self._sb_prefs.get("sb_default_wpm", 150.0)))
        if re_render and abs(new_wpm - old_wpm) > 1e-4:
            self._project.narration_wpm = new_wpm
            self.script_editor.set_narration_wpm(new_wpm)
            self._update_runtime_and_missing_indicators()
            self._on_active_clip_changed(self.script_editor.active_audio_info())
        else:
            self.script_editor.set_narration_wpm(self._project.narration_wpm)

        new_fade = effective_story_builder_cut_fade_ms(self._sb_prefs)
        new_pps = int(self._sb_prefs["sb_waveform_pps"])
        if new_fade != old_fade:
            self._preview_session.clear_cache()
        if re_render and (new_fade != old_fade or new_pps != old_pps) and self._preview_wav_path:
            self.schedule_preview_render(delay_ms=0)
        if re_render:
            self.refresh_transcript_display()
        self._apply_reaper_integration_visibility()

    def _apply_reaper_integration_visibility(self) -> None:
        """Show or hide REAPER-specific items inside the DAW / NLE menu based on Preferences."""
        win = self.window()
        store = getattr(win, "settings_store", None) if win is not None else None
        if store is None:
            try:
                from PySide6.QtCore import QSettings

                store = QSettings("RadioTVSegmenter", "Segmenter")
            except Exception:
                store = None
        show_reaper = True
        if store is not None:
            try:
                raw = store.value("show_reaper_integration", "true")
                show_reaper = str(raw).strip().lower() in ("1", "true", "yes")
            except Exception:
                show_reaper = True
        if hasattr(self, "finish_in_reaper_btn") and self.finish_in_reaper_btn is not None:
            try:
                self.finish_in_reaper_btn.setVisible(bool(show_reaper))
            except Exception:
                pass
        for act in getattr(self, "_reaper_menu_actions", []) or []:
            try:
                act.setVisible(bool(show_reaper))
            except Exception:
                pass
        if not show_reaper and getattr(self, "_reaper_live_sync_enabled", False):
            self.toggle_reaper_live_sync(False)

    def refresh_transcript_display(self) -> None:
        """Reload Story Builder script headers/margins when transcript display flags change."""
        if not getattr(self, "_project", None):
            return
        if self._project.clips:
            self.script_editor.load_clips(self._project.clips, preserve_cursor_scroll=True)
            if self._preview_offsets:
                self.script_editor.set_preview_offsets(self._preview_offsets)
        else:
            self.script_editor.viewport().update()

    # ------------------------------------------------------------------
    # Dedicated Snapshot Undo / Redo Engine
    # ------------------------------------------------------------------
    def has_pending_text_undo(self) -> bool:
        if not self._text_undo_timer.isActive():
            return False
        return serialize_clips_snapshot(self._project.clips) != self._committed_clips_snapshot

    def _sync_undo_buttons(self) -> None:
        try:
            can_u = bool(self.undo_stack.canUndo() or self.has_pending_text_undo())
            can_r = bool(self.undo_stack.canRedo())
            self.undo_btn.setEnabled(can_u)
            self.redo_btn.setEnabled(can_r)
            win = self.window()
            if win is not None and hasattr(win, "_sync_undo_redo_actions"):
                win._sync_undo_redo_actions()
        except RuntimeError:
            pass

    def flush_pending_text_undo(self, description: str = "Edit script") -> None:
        self._text_undo_timer.stop()
        if self._restoring_undo:
            return
        after_snap = serialize_clips_snapshot(self._project.clips)
        if after_snap != self._committed_clips_snapshot:
            cmd = StoryBuilderClipsCommand(
                self._committed_clips_snapshot,
                after_snap,
                self._apply_undo_snapshot,
                description,
                already_applied=True,
            )
            self._committed_clips_snapshot = after_snap
            self.undo_stack.push(cmd)
        self._sync_undo_buttons()

    def commit_clips_edit(
        self,
        new_clips: List[AssemblyClip],
        description: str = "Edit story",
        *,
        reload_editor: bool = True,
        immediate_render: bool = True,
    ) -> bool:
        """Atomically commit a clip-list mutation onto the dedicated Story Builder QUndoStack."""
        self.flush_pending_text_undo()
        before_snap = list(self._committed_clips_snapshot)
        after_snap = serialize_clips_snapshot(new_clips)
        if after_snap == before_snap:
            return False

        self._project.clips = list(new_clips)
        if reload_editor:
            self._syncing = True
            try:
                self.script_editor.load_clips(self._project.clips, preserve_cursor_scroll=True)
                self.script_editor.set_preview_offsets(self._preview_offsets)
            finally:
                self._syncing = False

        self._committed_clips_snapshot = after_snap
        self.undo_stack.push(
            StoryBuilderClipsCommand(
                before_snap,
                after_snap,
                self._apply_undo_snapshot,
                description,
                already_applied=True,
            )
        )
        self._sync_undo_buttons()
        self._update_runtime_and_missing_indicators()
        self._on_active_clip_changed(self.script_editor.active_audio_info())
        self._sync_source_file_names_visibility()
        self._refresh_comments_panel()
        self.project_modified.emit(description)

        sig = self._audio_signature(self._project.clips)
        if sig != self._last_audio_sig:
            self._last_audio_sig = sig
            self.schedule_preview_render(delay_ms=0 if immediate_render else 350)
        else:
            # Speaker/role metadata-only change -> refresh timeline block labels & speaker colors immediately
            if self._preview_offsets:
                stories = self._build_colored_timeline_stories(self._project.clips, self._preview_offsets)
                self.preview_timeline.canvas.set_stories(stories)
                self.preview_timeline.canvas.update()
        return True

    def _apply_undo_snapshot(self, clips: List[AssemblyClip]) -> None:
        self._text_undo_timer.stop()
        self._restoring_undo = True
        self._syncing = True
        try:
            self._project.clips = list(clips)
            self.script_editor.load_clips(self._project.clips, preserve_cursor_scroll=True)
            self.script_editor.set_preview_offsets(self._preview_offsets)
            self._committed_clips_snapshot = serialize_clips_snapshot(self._project.clips)
        finally:
            self._syncing = False
            self._restoring_undo = False

        self._sync_undo_buttons()
        self._update_runtime_and_missing_indicators()
        self._on_active_clip_changed(self.script_editor.active_audio_info())
        self._sync_source_file_names_visibility()
        self._refresh_comments_panel()
        self.project_modified.emit("Undo/Redo story edit")

        sig = self._audio_signature(self._project.clips)
        if sig != self._last_audio_sig:
            self._last_audio_sig = sig
            self.schedule_preview_render(delay_ms=0)
        elif self._preview_offsets:
            stories = self._build_colored_timeline_stories(self._project.clips, self._preview_offsets)
            self.preview_timeline.canvas.set_stories(stories)
            self.preview_timeline.canvas.update()

    def undo(self) -> bool:
        self.flush_pending_text_undo()
        if not self.undo_stack.canUndo():
            return False
        self.undo_stack.undo()
        return True

    def redo(self) -> bool:
        if not self.undo_stack.canRedo():
            return False
        self.undo_stack.redo()
        return True

    def _on_document_reconciled(self, clips: List[AssemblyClip]) -> None:
        if self._syncing or self._restoring_undo:
            return
        self._project.clips = list(clips)
        self.script_editor.sync_clip_eff_starts(self._project.clips)
        self._update_runtime_and_missing_indicators(check_media=False)
        was_typing = self._text_undo_timer.isActive()
        self._text_undo_timer.start()
        if not was_typing:
            self.project_modified.emit("Edited story script")
        self._sync_undo_buttons()
        sig = self._audio_signature(self._project.clips)
        if sig != self._last_audio_sig:
            self._last_audio_sig = sig
            delay = 0 if self._immediate_next_render else 350
            self._immediate_next_render = False
            self.schedule_preview_render(delay_ms=delay)
        elif self._preview_offsets:
            stories = self._build_colored_timeline_stories(self._project.clips, self._preview_offsets)
            self.preview_timeline.canvas.set_stories(stories)
            self.preview_timeline.canvas.update()

    def _on_active_clip_changed(self, info: Dict[str, Any]) -> None:
        self._syncing = True
        try:
            is_audio = bool(info.get("is_audio"))
            self._active_clip_id = str(info.get("clip_id") or "") if is_audio else None
            self._active_word_start = float(info.get("word_start") or 0.0) if is_audio else 0.0
            self.ctx_role_combo.setEnabled(is_audio)
            self.ctx_speaker_input.setEnabled(is_audio)
            self.ctx_rename_spk_btn.setEnabled(is_audio)
            self.ctx_pad_in_spin.setEnabled(is_audio)
            self.ctx_pad_out_spin.setEnabled(is_audio)
            if hasattr(self, "ctx_fade_in_spin"):
                self.ctx_fade_in_spin.setEnabled(is_audio)
            if hasattr(self, "ctx_fade_out_spin"):
                self.ctx_fade_out_spin.setEnabled(is_audio)
            if hasattr(self, "ctx_fade_curve_combo"):
                self.ctx_fade_curve_combo.setEnabled(is_audio)
            self.ctx_play_clip_btn.setEnabled(
                is_audio and (bool(self._preview_wav_path) or bool(self._use_streaming and self._stream_player.is_available()))
            )
            self.ctx_trim_btn.setEnabled(is_audio)
            self.ctx_open_source_btn.setEnabled(is_audio)

            if not is_audio:
                wc = int(info.get("word_count") or 0)
                est_dur = float(info.get("est_duration") or 0.0)
                wpm_val = int(round(float(info.get("wpm") or getattr(self._project, "narration_wpm", 150) or 150)))
                if wc > 0:
                    from assembly.script_editor import format_narration_estimate

                    word_lbl = "word" if wc == 1 else "words"
                    self.ctx_status_label.setText(
                        f"Unrecorded Narration · {format_narration_estimate(est_dur)} ({wc} {word_lbl} @ {wpm_val} WPM)"
                    )
                else:
                    self.ctx_status_label.setText("Unrecorded Narration (Plain Text)")
                self.ctx_speaker_input.clear()
                self.ctx_pad_in_spin.setValue(0.0)
                self.ctx_pad_out_spin.setValue(0.0)
                if hasattr(self, "ctx_fade_in_spin"):
                    self.ctx_fade_in_spin.setValue(0.0)
                if hasattr(self, "ctx_fade_out_spin"):
                    self.ctx_fade_out_spin.setValue(0.0)
                if hasattr(self, "ctx_fade_curve_combo"):
                    self.ctx_fade_curve_combo.setCurrentIndex(0)
                return

            src_name = Path(str(info.get("source_audio_abs") or info.get("source_audio") or "Audio")).name
            role = str(info.get("track_role") or "Interview")
            spk = str(info.get("speaker") or "")
            self.ctx_status_label.setText(
                f"{role} | {src_name} @ {format_broadcast_runtime(self._active_word_start)}"
            )
            idx = self.ctx_role_combo.findText(role)
            if idx >= 0:
                self.ctx_role_combo.setCurrentIndex(idx)
            if not (self.ctx_speaker_input.hasFocus() and self.ctx_speaker_input.text().strip() == spk):
                self.ctx_speaker_input.setText(spk)
            self.ctx_pad_in_spin.setValue(float(info.get("pad_in") or 0.0))
            self.ctx_pad_out_spin.setValue(float(info.get("pad_out") or 0.0))
            if hasattr(self, "ctx_fade_in_spin") and hasattr(self, "ctx_fade_out_spin") and hasattr(self, "ctx_fade_curve_combo"):
                proj_clips = getattr(getattr(self, "_project", None), "clips", None) or []
                active_clip_obj = next((c for c in proj_clips if c.id == self._active_clip_id), None)
                fi_val = float(getattr(active_clip_obj, "fade_in", 0.0) or 0.0) if active_clip_obj is not None else 0.0
                fo_val = float(getattr(active_clip_obj, "fade_out", 0.0) or 0.0) if active_clip_obj is not None else 0.0
                fc_val = str(getattr(active_clip_obj, "fade_curve", "linear") or "linear") if active_clip_obj is not None else "linear"
                self.ctx_fade_in_spin.setValue(fi_val)
                self.ctx_fade_out_spin.setValue(fo_val)
                fc_idx = self.ctx_fade_curve_combo.findData(fc_val)
                self.ctx_fade_curve_combo.setCurrentIndex(fc_idx if fc_idx >= 0 else 0)
        finally:
            self._syncing = False

    def _on_ctx_role_changed(self, role: str) -> None:
        if self._syncing or not self._active_clip_id:
            return
        self._on_clip_role_change_requested(self._active_clip_id, role)

    def _on_clip_role_change_requested(self, clip_id: str, role: str) -> None:
        if not clip_id:
            return
        new_clips: List[AssemblyClip] = []
        changed = False
        for c in self._project.clips:
            d = c.to_dict()
            if c.id == clip_id and c.is_audio and str(c.track_role) != str(role):
                d["track_role"] = str(role)
                changed = True
            new_clips.append(AssemblyClip.from_dict(d))
        if changed:
            self.commit_clips_edit(new_clips, f"Change track role to {role}", immediate_render=False)

    def _on_ctx_speaker_changed(self, text: str) -> None:
        if self._syncing or not self._active_clip_id:
            return
        self._pending_ctx_speaker_edit = (str(self._active_clip_id), str(text))
        timer = getattr(self, "_ctx_speaker_debounce_timer", None)
        if timer is None:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(250)
            timer.timeout.connect(self._flush_ctx_speaker_change)
            self._ctx_speaker_debounce_timer = timer
        timer.start()

    def _flush_ctx_speaker_change(self) -> None:
        pending = getattr(self, "_pending_ctx_speaker_edit", None)
        self._pending_ctx_speaker_edit = None
        if not pending or self._syncing:
            return
        cid, text = pending
        if cid:
            self.script_editor.update_clip_metadata(cid, speaker=text)
            self.refresh_spellcheck()

    def _on_ctx_padding_changed(self, _val: float) -> None:
        if self._syncing or not self._active_clip_id:
            return
        pin = max(-60.0, min(30.0, float(self.ctx_pad_in_spin.value())))
        pout = max(-60.0, min(30.0, float(self.ctx_pad_out_spin.value())))
        new_clips: List[AssemblyClip] = []
        changed = False
        for c in self._project.clips:
            d = c.to_dict()
            if c.id == self._active_clip_id and c.is_audio:
                if abs(float(c.pad_in) - pin) > 1e-4 or abs(float(c.pad_out) - pout) > 1e-4:
                    d["pad_in"] = pin
                    d["pad_out"] = pout
                    changed = True
            new_clips.append(AssemblyClip.from_dict(d))
        if changed:
            self.commit_clips_edit(new_clips, "Adjust clip padding", immediate_render=True)

    def _on_ctx_fades_changed(self) -> None:
        if self._syncing or not self._active_clip_id:
            return
        fin = max(0.0, min(30.0, float(self.ctx_fade_in_spin.value())))
        fout = max(0.0, min(30.0, float(self.ctx_fade_out_spin.value())))
        fcurve = str(self.ctx_fade_curve_combo.currentData() or "linear")
        new_clips: List[AssemblyClip] = []
        changed = False
        for c in self._project.clips:
            d = c.to_dict()
            if c.id == self._active_clip_id and c.is_audio:
                if (
                    abs(float(getattr(c, "fade_in", 0.0) or 0.0) - fin) > 1e-4
                    or abs(float(getattr(c, "fade_out", 0.0) or 0.0) - fout) > 1e-4
                    or str(getattr(c, "fade_curve", "linear") or "linear") != fcurve
                ):
                    d["fade_in"] = fin
                    d["fade_out"] = fout
                    d["fade_curve"] = fcurve
                    changed = True
            new_clips.append(AssemblyClip.from_dict(d))
        if changed:
            self.commit_clips_edit(new_clips, "Adjust clip fades", immediate_render=True)

    def _on_ctx_open_source(self) -> None:
        if self._active_clip_id:
            self._on_editor_open_source(self._active_clip_id, self._active_word_start)

    def _on_ctx_rename_speaker(self) -> None:
        if self._active_clip_id:
            self._on_speaker_relabel_requested(self._active_clip_id, self.ctx_speaker_input.text(), "")

    def _on_speaker_relabel_requested(self, clip_id: str, current_speaker: str, preset_new: str = "") -> None:
        if not clip_id:
            return
        self.flush_pending_text_undo()
        vp_names: List[str] = []
        try:
            win = self.window()
            vp_store = getattr(win, "voice_profile_store", None) if win is not None else None
            if vp_store is not None:
                for p in vp_store.list_profiles():
                    nm = str(getattr(p, "name", "") or getattr(p, "speaker_name", "") or "").strip()
                    if nm:
                        vp_names.append(nm)
        except Exception:
            pass
        res = prompt_relabel_story_speaker(
            self,
            self._project.clips,
            clip_id,
            current_speaker,
            preset_new_speaker=preset_new or None,
            voice_profile_names=vp_names,
        )
        if res is None:
            return
        new_clips, desc = res
        self.commit_clips_edit(new_clips, desc, immediate_render=False)
        self.refresh_spellcheck()

    def refresh_spellcheck(self) -> None:
        """Synchronize Story Builder title and script offline spellcheckers with Glossary & project speakers."""
        win = self.window()
        if self._title_spellcheck is not None:
            try:
                self._title_spellcheck.refresh(main_window=win)
                from .script_ergonomics import collect_story_builder_allowlist_words
                sb_speakers = collect_story_builder_allowlist_words(clips=self._project.clips)
                if sb_speakers and getattr(self._title_spellcheck, "spellchecker", None) is not None:
                    self._title_spellcheck.spellchecker.add_words(sb_speakers)
                    self._title_spellcheck.refresh(main_window=win)
            except Exception:
                pass
        self.script_editor.refresh_spellcheck(main_window=win, clips=self._project.clips)

    def open_find_bar(self) -> None:
        if hasattr(self, "script_editor") and self.script_editor is not None:
            try:
                cur = self.script_editor.textCursor()
                if cur.hasSelection():
                    sel = str(cur.selectedText() or "").strip()
                    if sel and "\u2029" not in sel and "\n" not in sel and "\r" not in sel and len(sel) <= 120:
                        self.find_input.setText(sel)
            except Exception:
                pass
        self.find_input.setFocus()
        self.find_input.selectAll()

    def set_script_search_query(
        self,
        query: str,
        *,
        case_sensitive: Optional[bool] = None,
        whole_word: Optional[bool] = None,
        preserve_index: Optional[int] = None,
        sync_find_input: bool = False,
        allowed_speakers: Any = _UNSET_SPEAKERS_ARG,
        emit_seek: bool = True,
    ) -> Tuple[int, int]:
        if case_sensitive is not None:
            self._search_case_sensitive = bool(case_sensitive)
        if whole_word is not None:
            self._search_whole_word = bool(whole_word)
        if allowed_speakers is not _UNSET_SPEAKERS_ARG:
            self._search_allowed_speakers = list(allowed_speakers) if allowed_speakers else None
        if sync_find_input and self.find_input.text() != str(query or ""):
            self.find_input.blockSignals(True)
            self.find_input.setText(str(query or ""))
            self.find_input.blockSignals(False)
        cur_idx, total = self.script_editor.set_search_query(
            query,
            case_sensitive=self._search_case_sensitive,
            whole_word=self._search_whole_word,
            preserve_index=preserve_index,
            allowed_speakers=self._search_allowed_speakers,
            emit_seek=emit_seek,
        )
        self.find_count_label.setText(f"{cur_idx} / {total}")
        return (cur_idx, total)

    def _on_search_text_changed(self, text: str) -> None:
        is_playing = bool(getattr(self, "_stream_player", None) and self._stream_player.is_playing())
        cur_idx, total = self.set_script_search_query(text, emit_seek=not is_playing)
        win = self.window()
        find_dialog = getattr(win, "find_dialog", None) if win is not None else None
        if find_dialog is not None and getattr(find_dialog, "text_edit", None) is self.script_editor:
            if hasattr(find_dialog, "count_label") and find_dialog.count_label is not None:
                find_dialog.count_label.setText(f"{cur_idx} / {total}" if str(text or "").strip() else "")

    def _on_search_return_pressed(self) -> None:
        """Seek to active search match, exit the search box on Enter, and focus the timeline so Space toggles play/pause."""
        if getattr(self.script_editor, "_search_matches", None):
            self.script_editor._apply_active_search_match(emit_seek=True)
        if hasattr(self.find_input, "clearFocus"):
            self.find_input.clearFocus()
        canvas = getattr(self.preview_timeline, "canvas", None)
        if canvas is not None:
            canvas.setFocus()
        else:
            self.preview_timeline.setFocus()

    def find_in_script(self, forward: bool = True) -> bool:
        if not self.find_input.text().strip():
            return False
        cur_idx, total = self.script_editor.step_search_match(1 if forward else -1)
        self.find_count_label.setText(f"{cur_idx} / {total}")
        win = self.window()
        find_dialog = getattr(win, "find_dialog", None) if win is not None else None
        if find_dialog is not None and getattr(find_dialog, "text_edit", None) is self.script_editor:
            if hasattr(find_dialog, "count_label") and find_dialog.count_label is not None:
                find_dialog.count_label.setText(f"{cur_idx} / {total}")
        return total > 0

    def replace_current_in_script(
        self,
        query: Optional[str] = None,
        replacement: str = "",
        *,
        case_sensitive: Optional[bool] = None,
        whole_word: Optional[bool] = None,
        preserve_case: bool = True,
        occurrence_index: Optional[int] = None,
        allowed_speakers: Any = _UNSET_SPEAKERS_ARG,
    ) -> bool:
        """Replace a single script match via atomic QUndoStack commit while preserving timing."""
        q = str(query if query is not None else self.find_input.text()).strip()
        if not q:
            return False
        cs = self._search_case_sensitive if case_sensitive is None else bool(case_sensitive)
        ww = self._search_whole_word if whole_word is None else bool(whole_word)
        spk_filter = self._search_allowed_speakers if allowed_speakers is _UNSET_SPEAKERS_ARG else (list(allowed_speakers) if allowed_speakers else None)
        self.flush_pending_text_undo()
        match_idx = occurrence_index
        if match_idx is None:
            match_idx = self.script_editor.active_search_match_index()
            if match_idx < 0:
                _cur_idx, total = self.set_script_search_query(
                    q, case_sensitive=cs, whole_word=ww, sync_find_input=True, allowed_speakers=spk_filter
                )
                if total == 0:
                    return False
                match_idx = self.script_editor.active_search_match_index()

        new_clips, did_replace = replace_occurrence_in_clips(
            self._project.clips,
            q,
            replacement,
            max(0, int(match_idx)),
            case_sensitive=cs,
            whole_word=ww,
            preserve_case=preserve_case,
            allowed_speakers=spk_filter,
        )
        if not did_replace:
            return False

        self.commit_clips_edit(new_clips, f"Replace '{q}' with '{replacement}'", immediate_render=False)
        self.refresh_spellcheck()
        self.set_script_search_query(
            q,
            case_sensitive=cs,
            whole_word=ww,
            preserve_index=max(0, int(match_idx)),
            sync_find_input=True,
            allowed_speakers=spk_filter,
        )
        return True

    def replace_all_in_script(
        self,
        query: Optional[str] = None,
        replacement: str = "",
        *,
        case_sensitive: Optional[bool] = None,
        whole_word: Optional[bool] = None,
        preserve_case: bool = True,
        include_speakers: bool = True,
        allowed_speakers: Any = _UNSET_SPEAKERS_ARG,
    ) -> int:
        """Replace all script matches across active clips in one atomic QUndoStack step."""
        q = str(query if query is not None else self.find_input.text()).strip()
        if not q:
            return 0
        cs = self._search_case_sensitive if case_sensitive is None else bool(case_sensitive)
        ww = self._search_whole_word if whole_word is None else bool(whole_word)
        spk_filter = self._search_allowed_speakers if allowed_speakers is _UNSET_SPEAKERS_ARG else (list(allowed_speakers) if allowed_speakers else None)
        self.flush_pending_text_undo()
        new_clips, count = replace_all_in_clips(
            self._project.clips,
            q,
            replacement,
            case_sensitive=cs,
            whole_word=ww,
            preserve_case=preserve_case,
            include_speakers=include_speakers,
            allowed_speakers=spk_filter,
        )
        if count <= 0:
            return 0

        self.commit_clips_edit(
            new_clips,
            f"Replace all ({count}) '{q}' with '{replacement}'",
            immediate_render=False,
        )
        self.refresh_spellcheck()
        self.set_script_search_query(q, case_sensitive=cs, whole_word=ww, sync_find_input=True, allowed_speakers=spk_filter)
        return count

    def handle_copy_action(self) -> None:
        from PySide6.QtWidgets import QApplication, QPlainTextEdit, QTextEdit
        focused = QApplication.focusWidget() or self.focusWidget()
        if isinstance(focused, (QLineEdit, QPlainTextEdit, QTextEdit)) and focused is not self.script_editor:
            focused.copy()
        else:
            self.script_editor.copy()

    def handle_escape_action(self) -> None:
        if self.find_input.text() or self.find_input.hasFocus():
            if self.find_input.text():
                self.find_input.clear()
            self._on_search_return_pressed()
            return
        c = self.preview_timeline.canvas
        if c.selection_start is not None or c.selection_end is not None:
            self._clear_timeline_selection()
            return
        cur = self.script_editor.textCursor()
        if cur.hasSelection():
            cur.clearSelection()
            self.script_editor.setTextCursor(cur)

    def set_follow_playhead(self, enabled: bool, *, persist: bool = True) -> None:
        self.set_view_panel_visible("follow_playhead", bool(enabled), persist=persist)

    def set_script_font_scale_pct(self, scale_pct: int, *, persist: bool = True) -> int:
        pct = self.script_editor.set_font_scale_pct(scale_pct)
        label = format_font_scale_label(pct)
        self.font_size_combo.blockSignals(True)
        idx = self.font_size_combo.findData(pct)
        if idx >= 0:
            self.font_size_combo.setCurrentIndex(idx)
        else:
            self.font_size_combo.setCurrentText(label)
        self.font_size_combo.blockSignals(False)
        self._sb_prefs["sb_font_scale_pct"] = pct
        if persist:
            set_story_builder_font_scale_pct(pct)
        return pct

    def _on_font_size_combo_changed(self, label: str) -> None:
        pct = parse_font_scale_label(label, default=DEFAULT_FONT_SCALE_PCT)
        self.set_script_font_scale_pct(pct, persist=True)

    def adjust_script_font_size(self, delta: int) -> None:
        cur_pct = self.script_editor.get_font_scale_pct()
        next_pct = step_font_scale_pct(cur_pct, int(delta))
        self.set_script_font_scale_pct(next_pct, persist=True)

    def reset_script_font_size(self) -> None:
        self.set_script_font_scale_pct(DEFAULT_FONT_SCALE_PCT, persist=True)

    def _on_editor_open_source(self, clip_id: str, word_start: float) -> None:
        meta = self.script_editor._clip_meta.get(clip_id, {})
        target = resolve_portable_path(
            meta.get("source_project"), meta.get("source_project_abs"), base_dir=self._project_base_dir
        ) or resolve_portable_path(
            meta.get("source_audio"), meta.get("source_audio_abs"), base_dir=self._project_base_dir
        )
        if target is None:
            QMessageBox.warning(
                self,
                "Source Not Found",
                "Could not locate the source project or audio file for this clip. Use 'Relink Media...' first.",
            )
            return
        self.open_source_requested.emit(str(target), float(word_start))

    def _update_runtime_and_missing_indicators(self, *, check_media: bool = True) -> None:
        total_sec = self._project.total_duration()
        self.runtime_label.setText(f"Total Runtime: {format_broadcast_runtime(total_sec)}")
        wpm = max(30.0, float(getattr(self._project, "narration_wpm", 150.0) or 150.0))
        nar_sec = sum(
            c.duration(narration_wpm=wpm)
            for c in self._project.clips
            if getattr(c, "is_narration_placeholder", False) and not getattr(c, "is_soft_cut", False)
        )
        if nar_sec > 0.0:
            audio_sec = max(0.0, total_sec - nar_sec)
            self.runtime_label.setToolTip(
                f"Recorded audio: {format_broadcast_runtime(audio_sec)} | "
                f"Unrecorded narration: ~{format_broadcast_runtime(nar_sec)} (@ {int(round(wpm))} WPM)"
            )
        else:
            self.runtime_label.setToolTip("Total story runtime")
        if check_media:
            missing = self._project.find_missing_media(base_dir=self._project_base_dir)
            self.relink_btn.setEnabled(bool(missing))
            self.relink_btn.setVisible(bool(missing))
            self.relink_btn.setText(f"Relink Media ({len(missing)})..." if missing else "Relink Media...")

    # ------------------------------------------------------------------
    # Clip Operations & Export
    # ------------------------------------------------------------------
    def paste_from_clipboard(self, clipboard: Any = None) -> int:
        if isinstance(clipboard, bool):
            clipboard = None
        clips, _kind = paste_clips_from_clipboard(
            clipboard=clipboard,
            default_wpm=self._project.narration_wpm,
        )
        if not clips:
            return 0
        self.flush_pending_text_undo()
        self.script_editor.insert_clips_at_cursor(clips)
        self.flush_pending_text_undo("Paste clip")
        self.script_editor.setFocus()
        return len(clips)

    def add_narration_card(self, text: str = "") -> AssemblyClip:
        card = AssemblyClip(
            clip_type=CLIP_TYPE_NARRATION,
            track_role=TRACK_ROLE_NARRATION,
            text=text,
        )
        self.script_editor.insert_clips_at_cursor([card])
        self.script_editor.setFocus()
        return card

    def add_section_divider(self, title: str = "") -> Optional[AssemblyClip]:
        """Insert a Story / Section Divider heading at the script cursor (prompts if title is empty)."""
        clean = str(title or "").strip()
        if not clean:
            self.script_editor._prompt_and_insert_section_divider()
            return None
        self.script_editor.insert_section_divider_at_cursor(clean)
        self.script_editor.setFocus()
        return next((c for c in reversed(self._project.clips) if getattr(c, "is_section_divider", False)), None)

    def open_export_dialog(self, *, initial_format: Optional[str] = None) -> None:
        if not self._project.clips:
            QMessageBox.information(
                self,
                f"Export {STORY_BUILDER_NAME}",
                "Add at least one clip or narration block before exporting.",
            )
            return
        dlg = StoryBuilderExportDialog(
            self._project,
            base_dir=self._project_base_dir,
            initial_format=initial_format,
            parent=self,
        )
        if dlg.exec() and getattr(dlg, "open_standard_project_path", None):
            self._open_flattened_standard_project(dlg.open_standard_project_path)

    def open_as_standard_project_dialog(self) -> None:
        if not self._project or not self._project.clips:
            QMessageBox.information(
                self,
                "Nothing to Flatten",
                "Add at least one clip to the Story Builder before flattening to a Standard Project.",
            )
            return
        dlg = StoryBuilderExportDialog(
            self._project,
            base_dir=self._project_base_dir,
            initial_format="standard_wav",
            parent=self,
        )
        if dlg.exec() and getattr(dlg, "open_standard_project_path", None):
            self._open_flattened_standard_project(dlg.open_standard_project_path)

    def _open_flattened_standard_project(self, project_path: Path) -> None:
        win = self.window()
        if win is not None and win is not self and hasattr(win, "load_project_file"):
            win.load_project_file(Path(project_path))

    def finish_in_reaper(self) -> None:
        """One-click zero-prompt handoff into REAPER/<Project>.rpp inside the project bundle folder."""
        win = self.window()
        if win is not None and win is not self and hasattr(win, "finish_in_reaper"):
            win.finish_in_reaper()
            return
        if not any(c.clip_type == "audio" for c in self._project.clips):
            QMessageBox.information(
                self,
                "Finish in REAPER",
                "Add at least one audio clip to the Story Builder before sending to REAPER.",
            )
            return
        from reaper_bundle_paths import resolve_story_builder_reaper_bundle
        from reaper_launcher import export_and_launch_in_reaper, infer_assembly_fallback_dir

        fb_dir = infer_assembly_fallback_dir(self._project, base_dir=self._project_base_dir)
        bundle = resolve_story_builder_reaper_bundle(
            project_title=getattr(self._project, "title", "") or "Story_Builder",
            fallback_dir=fb_dir,
            location_mode="reaper_subfolder",
        )
        try:
            bundle.bundle_dir.mkdir(parents=True, exist_ok=True)
            self._project.save(bundle.story_file, base_dir=bundle.bundle_dir)
            self._project_base_dir = bundle.bundle_dir
        except Exception:
            pass

        class _StandaloneHost:
            project_type = "assembly"
            project_file = bundle.story_file
            settings_store = None
            story_builder_workspace = self

        res = export_and_launch_in_reaper(_StandaloneHost(), output_path=bundle.rpp_file)
        if not res.get("ok"):
            QMessageBox.information(self, "Finish in REAPER", str(res.get("message") or "Could not send project to REAPER."))

    def open_in_reaper(self, *, force_options: bool = False) -> None:
        win = self.window()
        if win is not None and win is not self and hasattr(win, "open_in_reaper"):
            win.open_in_reaper(force_options=force_options)
            return
        if not any(c.clip_type == "audio" for c in self._project.clips):
            QMessageBox.information(
                self,
                "Send to REAPER",
                "Add at least one audio clip to the Story Builder before sending to REAPER.",
            )
            return
        from reaper_launcher import export_and_launch_in_reaper

        class _StandaloneHost:
            project_type = "assembly"
            project_file = None
            settings_store = None
            story_builder_workspace = self

        res = export_and_launch_in_reaper(_StandaloneHost())
        if not res.get("ok"):
            QMessageBox.information(self, "Send to REAPER", str(res.get("message") or "Could not send project to REAPER."))

    def push_dialogue_to_reaper(self) -> None:
        """Write a scoped dialogue-only push payload for REAPER's Lua sync script."""
        if not any(c.clip_type == "audio" for c in self._project.clips):
            QMessageBox.information(
                self,
                "Push Dialogue Update to REAPER",
                "Add at least one audio clip to the Story Builder before pushing a dialogue update.",
            )
            return
        from .reaper_sync import write_dialogue_push_payload

        win = self.window()
        proj_file = getattr(win, "project_file", None) if win is not None else None
        payload, written = write_dialogue_push_payload(
            self._project,
            base_dir=self._project_base_dir,
            project_path=Path(proj_file) if proj_file else None,
        )
        if not written:
            QMessageBox.warning(
                self,
                "Push Dialogue Update to REAPER",
                "Could not write the REAPER dialogue sync file to the IPC folder.",
            )
            return
        count = len(payload.get("dialogue_items") or [])
        QMessageBox.information(
            self,
            "Push Dialogue Update to REAPER",
            f"Prepared {count} dialogue clip(s) for non-destructive REAPER sync.\n\n"
            "In REAPER, run the action:\n"
            "  rtvs_reaper_sync_dialogue.lua\n\n"
            "Only RTVS-managed dialogue items will be updated or added; music beds, SFX, FX chains, "
            "and envelopes stay untouched.",
        )

    def pull_editorial_from_reaper(self) -> None:
        """Import a scoped dialogue editorial cut from REAPER into Story Builder (undoable)."""
        from .reaper_sync import (
            has_matching_reaper_clip_ids,
            load_editorial_pull_payload,
            reconcile_reaper_editorial_pull,
        )

        pull_payload, _pull_path, err_msg = load_editorial_pull_payload()
        if pull_payload is None:
            QMessageBox.information(
                self,
                "Return Clip Edits Only from REAPER",
                err_msg or "No REAPER editorial pull file was found.",
            )
            return

        if not has_matching_reaper_clip_ids(self._project, pull_payload, base_dir=self._project_base_dir):
            QMessageBox.warning(
                self,
                "Return Clip Edits Only from REAPER",
                "The latest REAPER editorial pull file does not match any dialogue clips or source audio in this Story Builder project.\n\n"
                "Make sure the matching project tab is active in REAPER and run 'RTVS3: Return Clip Edits Only to Story Builder (No Audio Render)' (Alt+Shift+B) first.",
            )
            return

        from PySide6.QtWidgets import QApplication as _QApp
        _used_wait = not os.environ.get("RTVS_TEST_MODE")
        if _used_wait:
            try:
                _QApp.setOverrideCursor(Qt.CursorShape.WaitCursor)
                _QApp.processEvents()
            except Exception:
                _used_wait = False
        try:
            if not hasattr(self, "_reaper_source_project_cache") or self._reaper_source_project_cache is None:
                self._reaper_source_project_cache = {}
            result = reconcile_reaper_editorial_pull(
                self._project,
                pull_payload,
                base_dir=self._project_base_dir,
                project_cache=self._reaper_source_project_cache,
            )
            changed = self.commit_clips_edit(
                result.clips,
                "Pull editorial cut from REAPER",
                reload_editor=True,
                immediate_render=False,
            )
        finally:
            if _used_wait:
                try:
                    _QApp.restoreOverrideCursor()
                except Exception:
                    pass

        lines = [result.summary]
        if not changed:
            lines.append("Story Builder was already up to date with the REAPER editorial cut.")
        else:
            lines.append("You can undo this import at any time with Ctrl+Z.")
        if result.divergences:
            lines.append("")
            lines.append("Divergence warnings (original transcript alignment preserved):")
            for warn in result.divergences[:8]:
                lines.append(f"  - {warn.message}")
            if len(result.divergences) > 8:
                lines.append(f"  ... and {len(result.divergences) - 8} more.")

        if result.divergences:
            QMessageBox.warning(self, "Return Clip Edits Only from REAPER", "\n".join(lines))
        else:
            QMessageBox.information(self, "Return Clip Edits Only from REAPER", "\n".join(lines))

    def install_reaper_lua_scripts(self) -> None:
        """Install or refresh all bundled RTVS3 REAPER Lua ReaScripts."""
        from reaper_bridge import install_reaper_scripts_to_resource_path

        install_reaper_scripts_to_resource_path(parent_widget=self)

    def toggle_reaper_live_sync(self, enabled: bool) -> None:
        """Enable or disable read-only Live Playhead Sync & word-click mirroring with REAPER."""
        new_state = bool(enabled)
        self._reaper_live_sync_enabled = new_state
        self._last_reaper_live_key = None
        self._last_reaper_live_mtime = None

        # Keep both Story Builder menu action and Tools > REAPER Sync action synchronized
        if hasattr(self, "reaper_live_sync_action"):
            self.reaper_live_sync_action.blockSignals(True)
            self.reaper_live_sync_action.setChecked(new_state)
            self.reaper_live_sync_action.blockSignals(False)
        win = self.window()
        if win is not None and hasattr(win, "tools_reaper_live_sync_action"):
            win.tools_reaper_live_sync_action.blockSignals(True)
            win.tools_reaper_live_sync_action.setChecked(new_state)
            win.tools_reaper_live_sync_action.blockSignals(False)

        if new_state:
            self._reaper_live_timer.start()
            self.reaper_sync_btn.setText("DAW / NLE (Live)")
            if win is not None and hasattr(win, "statusBar"):
                win.statusBar().showMessage("REAPER Live Playhead Sync ON (read-only cursor & word mirroring).", 4000)
        else:
            self._reaper_live_timer.stop()
            self.reaper_sync_btn.setText("DAW / NLE")
            if win is not None and hasattr(win, "statusBar"):
                win.statusBar().showMessage("REAPER Live Playhead Sync OFF.", 3000)

    def _emit_reaper_seek_for_timeline_pos(self, seek_sec: float) -> None:
        """Emit a read-only seek command to REAPER matching `seek_sec` in Story Builder."""
        from .reaper_sync import resolve_live_playhead_target, write_reaper_seek_command

        mapped = resolve_live_playhead_target(
            self._project,
            {"is_playing": False, "edit_cursor": float(seek_sec), "play_position": float(seek_sec)},
            preview_offsets=self._preview_offsets,
        )
        if mapped is not None:
            clip_id, source_sec, _tl = mapped
            write_reaper_seek_command(seek_sec, clip_id=clip_id, source_sec=source_sec)
        else:
            write_reaper_seek_command(seek_sec)

    def _poll_reaper_live_playhead(self) -> None:
        """Poll REAPER's live playhead snapshot and highlight the matching word in Story Builder."""
        if not self._reaper_live_sync_enabled:
            return
        # Avoid fighting local RTVS preview playback
        is_local_playing = (
            self._stream_player.is_playing()
            if (self._use_streaming and self._stream_player.is_available())
            else (self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)
        )
        if is_local_playing:
            return

        from .reaper_sync import load_reaper_live_playhead, resolve_live_playhead_target

        payload = load_reaper_live_playhead(
            max_age_sec=30.0,
            since_mtime=self._last_reaper_live_mtime,
        )
        if payload is None:
            return
        if payload.get("_mtime") is not None:
            self._last_reaper_live_mtime = float(payload["_mtime"])

        state_key = (
            bool(payload.get("is_playing", False)),
            round(float(payload.get("play_position", 0.0) or 0.0), 2),
            round(float(payload.get("edit_cursor", 0.0) or 0.0), 2),
            str(payload.get("active_clip_id") or ""),
        )
        if state_key == self._last_reaper_live_key:
            return
        self._last_reaper_live_key = state_key

        mapped = resolve_live_playhead_target(
            self._project,
            payload,
            preview_offsets=self._preview_offsets,
        )
        if mapped is None:
            return
        clip_id, source_sec, timeline_sec = mapped
        is_reaper_playing = bool(payload.get("is_playing", False))
        self.script_editor.highlight_playing_word(
            clip_id,
            source_sec,
            auto_scroll=is_reaper_playing,
        )
        if timeline_sec >= 0.0:
            self.preview_timeline.canvas.set_position(timeline_sec)

    # ------------------------------------------------------------------
    # Source Bin Operations
    # ------------------------------------------------------------------
    def _refresh_source_list(self) -> None:
        self.source_list.clear()
        for src in self._project.sources:
            label = src.title or Path(src.project_path or src.audio_path or "Source").name
            item = QListWidgetItem(label)
            item.setToolTip(src.project_path_abs or src.project_path or src.audio_path_abs or "")
            self.source_list.addItem(item)
        self._on_source_selection_changed(self.source_list.currentRow())

    def _on_source_selection_changed(self, row: int) -> None:
        self.import_marked_btn.setEnabled(0 <= row < len(self._project.sources))

    def add_source_project_dialog(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Add Source Project(s)",
            str(self._project_base_dir or Path.home()),
            "Radio & TV Story Segmenter Project (*.rtvs);;All Files (*)",
        )
        if not paths:
            return
        added = sum(1 for p_str in paths if self.add_source_project_path(Path(p_str)))
        if added:
            self._refresh_source_list()
            self.project_modified.emit(f"Added {added} source project(s)")

    def add_source_project_path(self, proj_path: Path) -> bool:
        resolved = Path(proj_path).expanduser().resolve()
        if not resolved.exists():
            return False
        for existing in self._project.sources:
            if existing.resolve_project_path(self._project_base_dir) == resolved:
                return False
        ref = build_source_ref_from_rtvs(resolved, base_dir=self._project_base_dir)
        if ref is None:
            return False
        self._project.sources.append(ref)
        return True

    def import_marked_segments_from_selected_source(self) -> int:
        row = self.source_list.currentRow()
        if row < 0 or row >= len(self._project.sources):
            return 0
        return self.import_marked_segments_from_source(self._project.sources[row])

    def import_marked_segments_from_source(self, source_ref: AssemblySourceRef) -> int:
        imported, err = extract_marked_clips_from_source(source_ref, base_dir=self._project_base_dir)
        if err:
            QMessageBox.warning(self, "Import Marked Segments", err)
            return 0
        if not imported:
            return 0
        self.flush_pending_text_undo()
        self.script_editor.insert_clips_at_cursor(imported)
        self.flush_pending_text_undo(f"Import {len(imported)} segment(s)")
        return len(imported)

    def import_full_transcript_from_source(self, source_ref: AssemblySourceRef) -> int:
        self._set_loading_indicator(True, "Importing full transcript...")
        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                from PySide6.QtWidgets import QApplication as _QApp
                _QApp.processEvents()
            except Exception:
                pass
        imported, err = extract_full_transcript_clips_from_source(source_ref, base_dir=self._project_base_dir)
        if err:
            self._set_loading_indicator(False, "Import failed")
            QMessageBox.warning(self, "Import Full Transcript", err)
            return 0
        if not imported:
            self._set_loading_indicator(False)
            return 0
        self.flush_pending_text_undo()
        self.script_editor.insert_clips_at_cursor(imported)
        self.flush_pending_text_undo(f"Import full transcript ({len(imported)} turn(s))")
        return len(imported)

    def _show_source_context_menu(self, pos) -> None:
        item = self.source_list.itemAt(pos)
        if item is None:
            return
        row = self.source_list.row(item)
        if row < 0 or row >= len(self._project.sources):
            return
        src = self._project.sources[row]
        menu = QMenu(self)
        imp_act = QAction("Import Marked Segments", menu)
        imp_act.triggered.connect(lambda: self.import_marked_segments_from_source(src))
        menu.addAction(imp_act)
        imp_full_act = QAction("Import Full Transcript", menu)
        imp_full_act.triggered.connect(lambda: self.import_full_transcript_from_source(src))
        menu.addAction(imp_full_act)
        open_act = QAction("Open Source Project in New Window", menu)
        open_act.triggered.connect(lambda _checked=False: self._open_source_ref(src))
        menu.addAction(open_act)
        sync_audio_act = QAction("Sync Updated Audio from Source Project", menu)
        sync_audio_act.triggered.connect(lambda _checked=False: self.sync_updated_source_audio(src, interactive=True))
        menu.addAction(sync_audio_act)
        menu.addSeparator()
        rem_act = QAction("Remove from Source Bin", menu)
        rem_act.triggered.connect(lambda _checked=False: self._remove_source_row(row))
        menu.addAction(rem_act)
        menu.exec(self.source_list.mapToGlobal(pos))

    def apply_source_audio_relink(
        self,
        old_audio_path: Any,
        new_audio_path: Any,
        *,
        description: Optional[str] = None,
    ) -> int:
        """Relink clips/sources from `old_audio_path` to `new_audio_path` with full undo & preview refresh."""
        self.flush_pending_text_undo()
        before_snap = list(self._committed_clips_snapshot)
        relinked = self._project.relink_media(
            str(old_audio_path),
            str(new_audio_path),
            base_dir=self._project_base_dir,
        )
        new_name = Path(str(new_audio_path)).name
        desc = description or f"Relink {relinked} clip(s) to {new_name}"
        after_snap = serialize_clips_snapshot(self._project.clips)
        if after_snap != before_snap:
            self._committed_clips_snapshot = after_snap
            self.undo_stack.push(
                StoryBuilderClipsCommand(
                    before_snap,
                    after_snap,
                    self._apply_undo_snapshot,
                    desc,
                    already_applied=True,
                )
            )
            self._sync_undo_buttons()
        self._preview_session.clear_cache()
        self._edge_peak_cache.clear()
        self._last_audio_sig = None
        self.script_editor.load_clips(self._project.clips, preserve_cursor_scroll=True)
        self._refresh_source_list()
        self._update_runtime_and_missing_indicators()
        self.project_modified.emit(desc)
        self.schedule_preview_render(delay_ms=0)
        return relinked

    def sync_updated_source_audio(
        self,
        src: Optional[AssemblySourceRef] = None,
        *,
        interactive: bool = True,
    ) -> int:
        """Check source `.rtvs` project(s) for swapped/processed audio and relink clips."""
        from audio_replacement import find_updated_story_builder_sources

        class _SingleSourceProxy:
            def __init__(self, sources_list, clips_list):
                self.sources = sources_list
                self.clips = clips_list

        target = _SingleSourceProxy([src], self._project.clips) if src is not None else self._project
        updates = find_updated_story_builder_sources(target, base_dir=self._project_base_dir)
        if not updates:
            if interactive:
                QMessageBox.information(
                    self,
                    "Source Audio Up to Date",
                    "The selected source project's audio file is already in sync with Story Builder.",
                )
            return 0
        total_relinked = 0
        for upd in updates:
            total_relinked += self.apply_source_audio_relink(
                upd["old_audio"],
                upd["new_audio"],
                description=f"Sync source audio to {upd['new_audio'].name}",
            )
        if interactive and total_relinked > 0:
            names = ", ".join(u["new_audio"].name for u in updates)
            QMessageBox.information(
                self,
                "Source Audio Updated",
                f"Updated {total_relinked} clip(s) to use the latest processed source audio:\n{names}",
            )
        return total_relinked

    def _open_source_ref(self, src: AssemblySourceRef) -> None:
        target = src.resolve_project_path(base_dir=self._project_base_dir) or src.resolve_audio_path(
            base_dir=self._project_base_dir
        )
        if target is not None:
            self.open_source_requested.emit(str(target), 0.0)

    def _remove_source_row(self, row: int) -> None:
        if 0 <= row < len(self._project.sources):
            self._project.sources.pop(row)
            self._refresh_source_list()
            self.project_modified.emit("Removed source from Source Bin")

    def prompt_relink_missing_media(self) -> int:
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder Containing Missing Source Media",
            str(self._project_base_dir or Path.home()),
        )
        if not folder:
            return 0
        self.flush_pending_text_undo()
        before_snap = list(self._committed_clips_snapshot)
        relinked = self._project.relink_media_in_directory(folder, base_dir=self._project_base_dir)
        if relinked > 0:
            after_snap = serialize_clips_snapshot(self._project.clips)
            if after_snap != before_snap:
                self._committed_clips_snapshot = after_snap
                self.undo_stack.push(
                    StoryBuilderClipsCommand(
                        before_snap,
                        after_snap,
                        self._apply_undo_snapshot,
                        f"Relink {relinked} Missing Media Clip(s)",
                        already_applied=True,
                    )
                )
                self._sync_undo_buttons()
            self.script_editor.load_clips(self._project.clips)
            self._update_runtime_and_missing_indicators()
            self.project_modified.emit(f"Relinked {relinked} clip(s)")
            self.schedule_preview_render()
        else:
            QMessageBox.information(
                self,
                "No Matching Files Found",
                "No files matching the missing source filenames were found in the selected folder.",
            )
        return relinked

    # ------------------------------------------------------------------
    # Background Debounced FFmpeg Preview Rendering & Playback
    # ------------------------------------------------------------------
    def schedule_preview_render(self, delay_ms: int = 350) -> None:
        d = max(0, int(delay_ms))
        if d == 0:
            self._preview_timer.stop()
            self._start_preview_render()
        else:
            self._preview_timer.start(d)

    def _cancel_active_render(self, *, wait_ms: int = 0) -> None:
        worker = self._render_worker
        if worker is not None:
            self._render_worker = None
            try:
                worker.cancel()
                if worker.isRunning():
                    if wait_ms > 0:
                        worker.wait(wait_ms)
                    else:
                        retired = getattr(self, "_retired_render_workers", None)
                        if retired is None:
                            retired = []
                            self._retired_render_workers = retired
                        retired.append(worker)
                        worker.finished.connect(lambda w=worker: retired.remove(w) if w in retired else None)
                        worker.finished.connect(worker.deleteLater)
            except Exception:
                pass

    def _start_preview_render(self) -> None:
        self._cancel_active_render()
        self._render_token += 1
        token = self._render_token

        segments, offsets = resolve_playable_preview_segments(
            self._project.clips,
            base_dir=self._project_base_dir,
        )
        if not segments:
            self.stop_preview_playback()
            self._stream_player.set_timeline([], [])
            self._player.setSource(QUrl())
            self._preview_wav_path = ""
            self._preview_offsets = []
            self.preview_play_btn.setEnabled(False)
            self.preview_stop_btn.setEnabled(False)
            self.audition_edit_btn.setEnabled(False)
            self.split_clip_btn.setEnabled(False)
            self.delete_clip_btn.setEnabled(False)
            self.cut_selection_btn.setEnabled(False)
            self.ctx_play_clip_btn.setEnabled(False)
            self.script_editor.set_preview_offsets([])
            self.preview_timeline.canvas.set_duration(1.0)
            self.preview_timeline.canvas.set_waveform_peaks([])
            self.preview_timeline.canvas.set_stories([])
            self.preview_timeline.canvas.narration_markers = []
            self.preview_timeline.update_scrollbar_range()
            self.preview_time_label.setText("00:00.0 / 00:00.0")
            self._set_loading_indicator(False, "Paste audio clips or type narration to begin")
            return

        # Configure instant on-demand streaming PCM player immediately (zero wait even on 60+ min timelines)
        fade_ms_pref = effective_story_builder_cut_fade_ms(self._sb_prefs)
        self._preview_offsets = list(offsets)
        self.script_editor.set_preview_offsets(self._preview_offsets)
        total_dur_now = float(offsets[-1]["timeline_end"]) if offsets else 0.0
        self._stream_player.set_timeline(
            segments,
            offsets,
            session=self._preview_session,
            fade_ms=fade_ms_pref,
            ffmpeg_exe=ffmpeg_path(),
        )

        # Immediately slice cached source-file .peaks for instant timeline redraws
        has_sliced_peaks = False
        try:
            sliced = slice_assembly_peaks_from_sources(
                self._project.clips,
                base_dir=self._project_base_dir,
                peak_cache=self._source_peak_cache,
                precomputed_segments=segments,
                precomputed_offsets=offsets,
            )
            if sliced is not None:
                s_peaks, s_offsets = sliced
                c = self.preview_timeline.canvas
                total_d = float(s_offsets[-1]["timeline_end"]) if s_offsets else 0.0
                if total_d > 0.05 and s_peaks:
                    prev_zoom = float(c.zoom_level or 1.0)
                    prev_vis_dur = float(c.visible_duration()) if prev_zoom > 1.0 else 0.0
                    prev_scroll = float(c.scroll_offset or 0.0)
                    prev_pos = float(c.position or 0.0)
                    c.set_duration(max(0.1, total_d))
                    c.set_waveform_peaks(s_peaks)
                    c.set_stories(self._build_colored_timeline_stories(self._project.clips, s_offsets))
                    self._sync_narration_markers(s_offsets)
                    if prev_zoom > 1.0 and prev_vis_dur > 0.0:
                        c.zoom_level = max(1.0, min(c.max_zoom, c.duration / prev_vis_dur))
                        c.scroll_offset = max(0.0, prev_scroll)
                        c.clamp_scroll_offset()
                        c.zoomChanged.emit()
                    c.position = max(0.0, min(total_d, prev_pos))
                    c.pixmap_dirty = True
                    c.update()
                    self.preview_timeline.update_scrollbar_range()
                    has_sliced_peaks = True
        except Exception:
            pass

        if self._use_streaming and self._stream_player.is_available():
            self.preview_play_btn.setEnabled(True)
            self.preview_stop_btn.setEnabled(True)
            self.audition_edit_btn.setEnabled(True)
            self.split_clip_btn.setEnabled(
                bool(self._preview_offsets) and bool(self._sb_prefs.get("sb_enable_split_delete", True))
            )
            self.delete_clip_btn.setEnabled(
                bool(self._selected_timeline_clip_id) and bool(self._sb_prefs.get("sb_enable_split_delete", True))
            )
            self.ctx_play_clip_btn.setEnabled(bool(self._active_clip_id))
            pos_now = self._stream_player.position() / 1000.0
            self.preview_time_label.setText(
                f"{format_broadcast_runtime(pos_now)} / {format_broadcast_runtime(total_dur_now)}"
            )
            if has_sliced_peaks:
                self._set_loading_indicator(False, "Streaming preview ready")
                return

        out_wav = self._preview_session.next_output_path()
        self._set_loading_indicator(True, "Rendering preview...")
        worker = AssemblyPreviewRenderWorker(
            token=token,
            segments=segments,
            clip_offsets=offsets,
            output_wav=out_wav,
            ffmpeg_exe=ffmpeg_path(),
            session=self._preview_session,
            fade_ms=fade_ms_pref,
            peaks_per_sec=int(self._sb_prefs.get("sb_waveform_pps", 160)),
            parent=self,
        )
        worker.render_finished.connect(self._on_preview_render_finished)
        worker.render_failed.connect(self._on_preview_render_failed)
        self._render_worker = worker
        worker.start()

    def _sync_narration_markers(self, offsets: Sequence[Dict[str, Any]]) -> None:
        markers = []
        audio_cursor = 0.0
        off_by_id = {str(o.get("clip_id") or ""): o for o in (offsets or [])}
        for cl in self._project.clips:
            if (cl.is_audio or cl.is_silence) and cl.id in off_by_id:
                audio_cursor = float(off_by_id[cl.id]["timeline_end"])
            elif cl.is_narration_placeholder and cl.text.strip():
                dur_est = int(round(cl.duration(narration_wpm=self._project.narration_wpm)))
                markers.append((audio_cursor, f"Narration ~{dur_est}s"))
        self.preview_timeline.canvas.narration_markers = markers

    def _on_toggle_source_times(self, checked: bool) -> None:
        self.script_editor.set_show_source_times(checked)

    def _on_toggle_source_file_names(self, checked: bool) -> None:
        self._source_file_names_user_override = bool(checked)
        self.script_editor.set_show_source_file_names(bool(checked))

    def _sync_source_file_names_visibility(self) -> None:
        if self._source_file_names_user_override is not None:
            show_names = bool(self._source_file_names_user_override)
        else:
            mode = str(self._sb_prefs.get("sb_source_file_indicator_mode", "auto") or "auto").strip().lower()
            if mode == "always":
                show_names = True
            elif mode == "never":
                show_names = False
            else:
                show_names = self.script_editor.count_distinct_source_files(self._project.clips) >= 2
        if hasattr(self, "act_show_source_file_names"):
            self.act_show_source_file_names.blockSignals(True)
            try:
                self.act_show_source_file_names.setChecked(show_names)
            finally:
                self.act_show_source_file_names.blockSignals(False)
        self.script_editor.set_show_source_file_names(show_names)

    def _on_gutter_clip_clicked(self, _clip_id: str, preview_start: float) -> None:
        self._on_word_clicked(preview_start)

    def _can_play_preview(self) -> bool:
        if self._use_streaming and self._stream_player.is_available() and self._stream_player.duration() > 0:
            return True
        return bool(self._preview_wav_path)

    def _active_playback_duration_sec(self) -> float:
        if self._use_streaming and self._stream_player.is_available() and self._stream_player.duration() > 0:
            return self._stream_player.duration() / 1000.0
        if self._player.duration() > 0:
            return self._player.duration() / 1000.0
        return float(self._preview_offsets[-1]["timeline_end"]) if self._preview_offsets else 0.0

    def _on_timeline_position_clicked(self, seek_sec: float) -> None:
        """Seek playback from a timeline click and recenter the Script Editor on the matching section or word."""
        self._on_word_clicked(seek_sec)
        c_tl = self.preview_timeline.canvas
        sec_cid = getattr(c_tl, "_sb_clicked_section_clip_id", None)
        if sec_cid:
            c_tl._sb_clicked_section_clip_id = None
            self.script_editor.scroll_to_clip_id(str(sec_cid))
            return
        if not getattr(c_tl, "is_dragging", False) and self._preview_offsets:
            self.script_editor.scroll_to_timeline_time(seek_sec, self._preview_offsets)

    def _on_word_clicked(self, seek_sec: float) -> None:
        if seek_sec < 0.0:
            return
        if self._reaper_live_sync_enabled:
            self._emit_reaper_seek_for_timeline_pos(seek_sec)
        if not self._can_play_preview():
            return
        self._last_edit_anchor_sec = None
        self._pending_seek_ms = None
        self._clip_stop_at_ms = None
        c_tl = self.preview_timeline.canvas
        if c_tl.selection_start is not None or c_tl.selection_end is not None:
            self._clear_timeline_selection()
        pos_ms = max(0, int(round(seek_sec * 1000.0)))
        if self._use_streaming and self._stream_player.is_available():
            self._stream_player.setPosition(pos_ms)
            dur_s = self._active_playback_duration_sec()
        else:
            self._player.setPosition(pos_ms)
            dur_s = max(0.0, self._player.duration() / 1000.0)
        self.preview_timeline.canvas.set_position(pos_ms / 1000.0)
        self.preview_time_label.setText(
            f"{format_broadcast_runtime(pos_ms / 1000.0)} / {format_broadcast_runtime(dur_s)}"
        )

    def _nudge_playhead(self, delta_sec: float) -> None:
        if not self._can_play_preview():
            return
        if self._use_streaming and self._stream_player.is_available():
            cur_sec = self._stream_player.position() / 1000.0
            dur_sec = self._active_playback_duration_sec()
        else:
            cur_sec = self._player.position() / 1000.0
            dur_sec = max(0.0, self._player.duration() / 1000.0)
        target_sec = max(0.0, min(dur_sec, cur_sec + delta_sec))
        self._on_word_clicked(target_sec)

    def _current_playhead_sec(self) -> float:
        if self._use_streaming and self._stream_player.is_available():
            return self._stream_player.position() / 1000.0
        if self._player.duration() > 0:
            return self._player.position() / 1000.0
        return float(self.preview_timeline.canvas.position or 0.0)

    def jump_to_previous_edit_point(self) -> Optional[float]:
        target = compute_adjacent_edit_point(self._preview_offsets, self._current_playhead_sec(), -1)
        if target is not None:
            self._on_word_clicked(target)
        return target

    def jump_to_next_edit_point(self) -> Optional[float]:
        target = compute_adjacent_edit_point(self._preview_offsets, self._current_playhead_sec(), 1)
        if target is not None:
            self._on_word_clicked(target)
        return target

    def jump_to_story_start(self) -> None:
        self._on_word_clicked(0.0)

    def jump_to_story_end(self) -> None:
        dur_sec = self._active_playback_duration_sec()
        if dur_sec > 0.0:
            self._on_word_clicked(dur_sec)

    def zoom_timeline_to_fit(self) -> None:
        c = self.preview_timeline.canvas
        c.zoom_level = 1.0
        c.scroll_offset = 0.0
        c.clamp_scroll_offset()
        c.pixmap_dirty = True
        c.zoomChanged.emit()
        c.update()
        self.preview_timeline.update_scrollbar_range()

    def toggle_loop_playback(self) -> bool:
        new_state = not bool(self._stream_player.is_loop_enabled())
        self._stream_player.set_loop_enabled(new_state)
        self._loop_playback_enabled = new_state
        if hasattr(self, "preview_status_label"):
            self.preview_status_label.setText("Loop playback ON" if new_state else "Loop playback OFF")
        return new_state

    def _clear_timeline_selection(self) -> None:
        self._waveform_selection_from_script = False
        c = self.preview_timeline.canvas
        c.selection_start = None
        c.selection_end = None
        c.selectionRangeChanged.emit(None, None)
        c.update()

    def _on_speed_changed(self, text: str) -> None:
        try:
            rate = max(0.5, min(3.0, float(str(text or "1.0x").rstrip("xX"))))
            self._stream_player.setPlaybackRate(rate)
            self._player.setPlaybackRate(rate)
        except (TypeError, ValueError):
            pass

    def _on_script_selection_changed(self) -> None:
        if self._mirroring_selection or self._syncing:
            return
        rng = self.script_editor.selected_timeline_range()
        c = self.preview_timeline.canvas
        self._mirroring_selection = True
        try:
            if rng is not None:
                c.selection_start, c.selection_end = rng
                self._waveform_selection_from_script = True
                c.update()
                self.cut_selection_btn.setEnabled(True)
                self.script_editor.set_waveform_mirrored_range(None, None, auto_scroll=False)
            elif self._waveform_selection_from_script:
                c.selection_start = None
                c.selection_end = None
                self._waveform_selection_from_script = False
                c.update()
                self.cut_selection_btn.setEnabled(False)
        finally:
            self._mirroring_selection = False

    def _on_waveform_selection_changed(self, sel_s, sel_e) -> None:
        if self._mirroring_selection:
            return
        self._waveform_selection_from_script = False
        valid = sel_s is not None and sel_e is not None and float(sel_e) > float(sel_s) + 0.02
        self.cut_selection_btn.setEnabled(valid)
        if valid:
            # Drag-highlight range supersedes clip selection so Delete never falls through to deleting a whole clip
            self._selected_timeline_clip_id = None
            self.preview_timeline.canvas.selected_story_indices = []
            self.delete_clip_btn.setEnabled(False)
            self._pending_wf_mirror_range = (float(sel_s), float(sel_e))
            timer = getattr(self, "_wf_mirror_timer", None)
            if timer is None:
                timer = QTimer(self)
                timer.setSingleShot(True)
                timer.setInterval(60)
                timer.timeout.connect(self._flush_waveform_mirror_selection)
                self._wf_mirror_timer = timer
            timer.start()
        else:
            self._pending_wf_mirror_range = None
            timer = getattr(self, "_wf_mirror_timer", None)
            if timer is not None and timer.isActive():
                timer.stop()
            self._mirroring_selection = True
            try:
                self.script_editor.set_waveform_mirrored_range(None, None, auto_scroll=False)
            finally:
                self._mirroring_selection = False

    def _flush_waveform_mirror_selection(self) -> None:
        rng = getattr(self, "_pending_wf_mirror_range", None)
        if not rng:
            return
        self._mirroring_selection = True
        try:
            self.script_editor.set_waveform_mirrored_range(rng[0], rng[1])
        finally:
            self._mirroring_selection = False

    def _on_timeline_story_clicked(self, story_idx: int) -> None:
        if 0 <= story_idx < len(self._preview_offsets):
            cid = str(self._preview_offsets[story_idx].get("clip_id") or "")
            self._selected_timeline_clip_id = cid or None
            if cid:
                self._active_clip_id = cid
                self.script_editor.scroll_to_clip_id(cid)
        else:
            self._selected_timeline_clip_id = None
        self.delete_clip_btn.setEnabled(
            bool(self._selected_timeline_clip_id) and bool(self._sb_prefs.get("sb_enable_split_delete", True))
        )

    def _on_timeline_delete_key(self) -> None:
        c = self.preview_timeline.canvas
        has_sel = (
            c.selection_start is not None
            and c.selection_end is not None
            and abs(float(c.selection_end) - float(c.selection_start)) > 0.02
        )
        drag_mode = str(self._sb_prefs.get("sb_drag_cut_mode", "safer"))
        if has_sel:
            if drag_mode == "immediate":
                if bool(self._sb_prefs.get("sb_delete_replace_with_silence", False)):
                    s = min(float(c.selection_start), float(c.selection_end))
                    e = max(float(c.selection_start), float(c.selection_end))
                    self.replace_timeline_selection_with_silence(s, e)
                else:
                    self._on_cut_selection_btn_clicked()
            elif drag_mode == "safer":
                cut_lbl = self._shortcut_label("sb_cut_selection", "Shift+Del")
                hint = (
                    f"Click 'Cut Selection' or press {cut_lbl} to cut highlighted range"
                    if cut_lbl
                    else "Click 'Cut Selection' to cut highlighted range"
                )
                self.preview_status_label.setText(hint)
            return
        if self._selected_timeline_clip_id and bool(self._sb_prefs.get("sb_enable_split_delete", True)):
            self.delete_selected_timeline_clip()

    def split_clip_at_playhead(self, split_time_sec: Optional[float] = None) -> bool:
        """Split the audio clip under the playhead (or `split_time_sec`) into two editable clips."""
        if not bool(self._sb_prefs.get("sb_enable_split_delete", True)):
            return False
        if not self._preview_offsets:
            return False
        if isinstance(split_time_sec, bool):
            split_time_sec = None
        t_sec = (
            float(split_time_sec)
            if split_time_sec is not None
            else float(self.preview_timeline.canvas.position or 0.0)
        )
        new_clips = split_clip_at_timeline_time(self._project.clips, self._preview_offsets, t_sec)
        if len(new_clips) == len(self._project.clips):
            self.preview_status_label.setText("Move playhead inside a clip to split")
            return False
        self._last_edit_anchor_sec = float(t_sec)
        self._apply_optimistic_timeline_update(new_clips)
        self.commit_clips_edit(new_clips, "Split clip at playhead", immediate_render=True)
        return True

    def toggle_mute_selected_clip(self, clip_id: Optional[str] = None) -> bool:
        """Non-destructively mute or unmute the selected audio clip while keeping its timeline slot."""
        target_cid = str(clip_id or self._selected_timeline_clip_id or self._active_clip_id or "")
        if not target_cid:
            return False
        target_clip = next((c for c in self._project.clips if c.id == target_cid and c.is_audio), None)
        if target_clip is None:
            return False
        new_muted = not bool(getattr(target_clip, "is_muted", False))
        new_clips: List[AssemblyClip] = []
        for cl in self._project.clips:
            if cl.id == target_cid:
                d = cl.to_dict()
                d["is_muted"] = new_muted
                new_clips.append(AssemblyClip.from_dict(d))
            else:
                new_clips.append(cl)
        desc = "Mute clip" if new_muted else "Unmute clip"
        self.commit_clips_edit(new_clips, desc, immediate_render=True)
        return True

    def replace_selected_with_silence(self) -> bool:
        """Replace the active script text selection or selected timeline clip/range with silence."""
        if self.script_editor.hasFocus() and self.script_editor.textCursor().hasSelection():
            return self.script_editor.delete_selection_replace_with_silence()
        c = self.preview_timeline.canvas
        if c.selection_start is not None and c.selection_end is not None:
            s_t, e_t = min(float(c.selection_start), float(c.selection_end)), max(float(c.selection_start), float(c.selection_end))
            if e_t > s_t + 0.02:
                self.replace_timeline_selection_with_silence(s_t, e_t)
                self._clear_timeline_selection()
                return True
        target_cid = str(self._selected_timeline_clip_id or self._active_clip_id or "")
        if target_cid:
            return bool(self.replace_clip_with_silence(target_cid))
        return False

    def delete_selected_timeline_clip(self, clip_id: Optional[str] = None) -> bool:
        """Delete the currently selected clip from the timeline (with optional confirmation)."""
        if not bool(self._sb_prefs.get("sb_enable_split_delete", True)):
            return False
        target_cid = str(clip_id or self._selected_timeline_clip_id or "")
        if not target_cid:
            return False
        if bool(self._sb_prefs.get("sb_confirm_clip_delete", False)):
            ans = QMessageBox.question(
                self,
                "Delete Clip",
                "Delete the selected audio clip from the story? (Ctrl+Z will undo.)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return False
        del_range = None
        for off in self._preview_offsets:
            if str(off.get("clip_id") or "") == target_cid:
                del_range = (float(off["timeline_start"]), float(off["timeline_end"]))
                break
        target_clip = next((c for c in self._project.clips if c.id == target_cid), None)
        if target_clip is None:
            return False
        if target_clip.is_silence or bool(getattr(target_clip, "is_soft_cut", False)):
            new_clips = delete_clip_by_id(self._project.clips, target_cid)
        else:
            new_clips = soft_cut_clip_by_id(self._project.clips, target_cid)
        self._selected_timeline_clip_id = None
        self.preview_timeline.canvas.selected_story_indices = []
        self.delete_clip_btn.setEnabled(False)
        self._apply_optimistic_timeline_update(new_clips, removed_range=del_range)
        self.commit_clips_edit(new_clips, "Delete clip", immediate_render=True)
        return True

    def cut_selected_clip(self, clip_id: Optional[str] = None) -> bool:
        """Cut the active selection or clip to clipboard (dual-format payload) with single-step Undo/Redo."""
        if clip_id is None and self.script_editor.hasFocus() and self.script_editor.textCursor().hasSelection():
            return self.script_editor.cut_selection_to_clipboard()
        target_cid = str(clip_id or self._selected_timeline_clip_id or self._active_clip_id or "")
        if not target_cid:
            return False
        target_clip = next((c for c in self._project.clips if c.id == target_cid), None)
        if target_clip is None or bool(getattr(target_clip, "is_soft_cut", False)):
            return False

        mime = self.script_editor.build_mime_data_for_clips([target_clip], force_clip_mime=True)
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setMimeData(mime)

        del_range = None
        for off in self._preview_offsets:
            if str(off.get("clip_id") or "") == target_cid:
                del_range = (float(off["timeline_start"]), float(off["timeline_end"]))
                break

        if target_clip.is_audio:
            new_clips = soft_cut_clip_by_id(self._project.clips, target_cid)
        else:
            new_clips = delete_clip_by_id(self._project.clips, target_cid)
        self._selected_timeline_clip_id = None
        self.preview_timeline.canvas.selected_story_indices = []
        self.delete_clip_btn.setEnabled(False)
        self._apply_optimistic_timeline_update(new_clips, removed_range=del_range)
        self.commit_clips_edit(new_clips, "Cut clip", immediate_render=True)
        return True

    def move_selected_clip(self, direction: int, clip_id: Optional[str] = None) -> bool:
        """Reorder the selected or active clip one active slot earlier (`-1`) or later (`+1`)."""
        target_cid = str(clip_id or self._selected_timeline_clip_id or self._active_clip_id or "")
        if not target_cid:
            return False
        new_clips, moved = move_clip_in_sequence(self._project.clips, target_cid, direction)
        if not moved:
            return False
        self._selected_timeline_clip_id = target_cid
        self._active_clip_id = target_cid
        desc = "Move clip earlier" if int(direction) < 0 else "Move clip later"
        self._apply_optimistic_timeline_update(new_clips, reordered=True)
        self.commit_clips_edit(new_clips, desc, immediate_render=True)
        # Keep moved clip highlighted on the timeline for consecutive Alt+Up / Alt+Down steps
        for idx_o, off in enumerate(self._preview_offsets):
            if str(off.get("clip_id") or "") == target_cid:
                self.preview_timeline.canvas.selected_story_indices = [idx_o]
                self.preview_timeline.canvas.update()
                break
        return True

    def move_selected_clip_earlier(self) -> bool:
        return self.move_selected_clip(-1)

    def move_selected_clip_later(self) -> bool:
        return self.move_selected_clip(1)

    def _on_timeline_clip_reorder_hover(self, src_idx: int, target_slot: int) -> None:
        """Mirror an active timeline clip reorder drag as a paint-only seam preview in the transcript."""
        editor = getattr(self, "script_editor", None)
        if editor is None or not hasattr(editor, "set_reorder_drop_preview"):
            return
        offsets = list(self._preview_offsets or [])
        if src_idx < 0 or target_slot < 0 or not (0 <= int(src_idx) < len(offsets)):
            editor.set_reorder_drop_preview(None, None)
            return
        src_cid = str(offsets[int(src_idx)].get("clip_id") or "")
        if not src_cid:
            editor.set_reorder_drop_preview(None, None)
            return
        clip_map = {c.id: c for c in self._project.clips}
        src_clip = clip_map.get(src_cid)
        src_label = ""
        if src_clip is not None:
            src_label = (
                f"Silence"
                if src_clip.is_silence
                else str(src_clip.speaker or src_clip.track_role or "Clip")
            )
        if int(target_slot) >= len(offsets):
            anchor_cid = str(offsets[-1].get("clip_id") or "")
            place_after = True
        else:
            anchor_cid = str(offsets[int(target_slot)].get("clip_id") or "")
            place_after = False
        is_noop = int(target_slot) in (int(src_idx), int(src_idx) + 1)
        editor.set_reorder_drop_preview(
            src_cid,
            anchor_cid,
            place_after=place_after,
            src_label=src_label,
            is_noop=is_noop,
        )

    def _on_timeline_clip_reordered(self, src_idx: int, target_slot: int) -> bool:
        """Commit a direct timeline clip drag-to-reorder operation as a single undo step."""
        offsets = list(self._preview_offsets or [])
        if not (0 <= int(src_idx) < len(offsets)):
            return False
        timeline_clip_ids = [str(off.get("clip_id") or "") for off in offsets]
        target_cid = timeline_clip_ids[int(src_idx)]
        if not target_cid:
            return False
        new_clips, moved = reorder_clip_to_slot(
            self._project.clips,
            target_cid,
            int(target_slot),
            timeline_clip_ids=timeline_clip_ids,
        )
        if not moved:
            return False
        self._selected_timeline_clip_id = target_cid
        self._active_clip_id = target_cid
        self._apply_optimistic_timeline_update(new_clips, reordered=True)
        self.commit_clips_edit(new_clips, "Reorder clip", immediate_render=True)
        for idx_o, off in enumerate(self._preview_offsets):
            if str(off.get("clip_id") or "") == target_cid:
                self.preview_timeline.canvas.selected_story_indices = [idx_o]
                self.preview_timeline.canvas.update()
                break
        return True

    def restore_soft_cut(self, clip_id: str) -> bool:
        """Restore a single non-destructive soft-cut clip back into active playback."""
        new_clips = restore_soft_cut_clip(self._project.clips, clip_id, auto_heal=True)
        if new_clips == self._project.clips:
            return False
        self._apply_optimistic_timeline_update(new_clips)
        return self.commit_clips_edit(new_clips, "Restore deleted cut", immediate_render=True)

    def permanently_remove_soft_cut(self, clip_id: str) -> bool:
        """Permanently remove a single soft-cut clip from the project."""
        new_clips = permanently_remove_soft_cut_clip(self._project.clips, clip_id)
        if len(new_clips) == len(self._project.clips):
            return False
        return self.commit_clips_edit(new_clips, "Permanently remove cut", immediate_render=False)

    def trim_long_pause(self, clip_id: str, gap_start: float, gap_end: float) -> bool:
        """One-click trim an inline long inter-word pause down to the configured target duration."""
        target_sec = float(self._sb_prefs.get("sb_long_pause_target_sec", 0.35))
        new_clips, saved = trim_single_pause_in_clips(
            self._project.clips,
            clip_id,
            gap_start,
            gap_end,
            target_sec=target_sec,
        )
        if saved <= 0.0:
            return False
        self._apply_optimistic_timeline_update(new_clips)
        return self.commit_clips_edit(new_clips, f"Trim pause (-{saved:.2f}s)", immediate_render=True)

    def shorten_all_long_pauses(self) -> int:
        """Batch-shorten all inter-word pauses above the configured threshold in one undoable step."""
        thresh = float(self._sb_prefs.get("sb_long_pause_threshold_sec", 1.0))
        target = float(self._sb_prefs.get("sb_long_pause_target_sec", 0.35))
        new_clips, count, saved = shorten_all_long_pauses_in_clips(
            self._project.clips,
            threshold_sec=thresh,
            target_sec=target,
        )
        if count <= 0:
            self.preview_status_label.setText(f"No long pauses (>= {thresh:.2f}s) found.")
            return 0
        self._apply_optimistic_timeline_update(new_clips)
        self.commit_clips_edit(new_clips, f"Shorten {count} long pauses (-{saved:.1f}s)", immediate_render=True)
        self.preview_status_label.setText(f"Shortened {count} long pause(s), saved {saved:.1f}s.")
        return count

    def heal_split_at(self, left_clip_id: str, right_clip_id: str) -> bool:
        """Non-destructively merge two contiguous same-source split clips back into one clip."""
        new_clips = heal_split_between_clips(self._project.clips, left_clip_id, right_clip_id)
        if len(new_clips) == len(self._project.clips):
            return False
        self._apply_optimistic_timeline_update(new_clips)
        return self.commit_clips_edit(new_clips, "Heal split", immediate_render=True)

    def _on_editor_silence_clips_committed(self, new_clips: list, description: str) -> None:
        clips_list = list(new_clips)
        _, fresh_offsets = resolve_playable_preview_segments(clips_list, base_dir=self._project_base_dir)
        self._preview_offsets = fresh_offsets
        self.script_editor.set_preview_offsets(fresh_offsets)
        self.commit_clips_edit(clips_list, str(description or "Insert silence"), reload_editor=False, immediate_render=True)

    def _prompt_custom_silence_duration(self, initial_sec: Optional[float] = None, title: str = "Insert Custom Silence") -> Optional[float]:
        default_s = float(initial_sec if initial_sec is not None else self._sb_prefs.get("sb_default_silence_sec", 0.5))
        raw, ok = QInputDialog.getText(
            self,
            title,
            "Enter silence duration in seconds or milliseconds (e.g. 0.5, 1.25s, 250ms):",
            text=format_silence_duration(default_s),
        )
        if not ok:
            return None
        return parse_silence_duration_input(raw)

    def insert_silence_at_timeline(self, insert_time_sec: float, duration_sec: float) -> bool:
        dur = round(max(MIN_SILENCE_DURATION, min(MAX_SILENCE_DURATION, float(duration_sec or 0.5))), 3)
        new_clips = insert_silence_at_timeline_time(
            self._project.clips,
            self._preview_offsets,
            float(insert_time_sec or 0.0),
            dur,
        )
        self._apply_optimistic_timeline_update(new_clips, inserted_silence=(float(insert_time_sec or 0.0), dur))
        return self.commit_clips_edit(
            new_clips,
            f"Insert {format_silence_duration(dur)} silence",
            immediate_render=True,
        )

    def replace_timeline_selection_with_silence(self, sel_start: float, sel_end: float) -> bool:
        s, e = min(float(sel_start), float(sel_end)), max(float(sel_start), float(sel_end))
        if (e - s) < MIN_SILENCE_DURATION:
            return False
        new_clips = replace_time_range_with_silence(
            self._project.clips,
            self._preview_offsets,
            s,
            e,
        )
        self._apply_optimistic_timeline_update(new_clips, zeroed_range=(s, e))
        self._clear_timeline_selection()
        return self.commit_clips_edit(
            new_clips,
            f"Replace selection with {format_silence_duration(e - s)} silence",
            immediate_render=True,
        )

    def replace_timeline_clip_with_silence(self, clip_id: str) -> bool:
        cid = str(clip_id or "")
        if not cid:
            return False
        zero_range = None
        for off in self._preview_offsets:
            if str(off.get("clip_id") or "") == cid:
                zero_range = (float(off["timeline_start"]), float(off["timeline_end"]))
                break
        new_clips = replace_clip_with_silence(
            self._project.clips,
            cid,
            narration_wpm=self._project.narration_wpm,
        )
        self._apply_optimistic_timeline_update(new_clips, zeroed_range=zero_range)
        return self.commit_clips_edit(new_clips, "Replace clip with silence", immediate_render=True)

    def resize_silence_clip_prompt(self, clip_id: str) -> bool:
        cl = next((c for c in self._project.clips if c.id == clip_id and c.is_silence), None)
        if cl is None:
            return False
        new_dur = self._prompt_custom_silence_duration(initial_sec=cl.duration(), title="Resize Silence")
        if new_dur is None or abs(new_dur - cl.duration()) < 0.01:
            return False
        delta = new_dur - cl.duration()
        tl_end = None
        for off in self._preview_offsets:
            if str(off.get("clip_id") or "") == clip_id:
                tl_end = float(off["timeline_end"])
                break
        new_clips = [
            AssemblyClip.make_silence(new_dur, clip_id=c.id) if (c.id == clip_id and c.is_silence) else c
            for c in self._project.clips
        ]
        edge_edit = (tl_end, "end", delta) if tl_end is not None else None
        self._apply_optimistic_timeline_update(new_clips, edge_edit=edge_edit, zero_extend=True)
        return self.commit_clips_edit(
            new_clips,
            f"Resize silence to {format_silence_duration(new_dur)}",
            immediate_render=True,
        )

    def _show_timeline_context_menu(self, global_pos, click_time: float, clip_idx: int) -> None:
        menu = QMenu(self)
        split_on = bool(self._sb_prefs.get("sb_enable_split_delete", True))
        cid = (
            str(self._preview_offsets[clip_idx].get("clip_id") or "")
            if 0 <= clip_idx < len(self._preview_offsets)
            else ""
        )
        all_clip_map = {c.id: c for c in self._project.clips}
        clicked_clip = all_clip_map.get(cid)
        clip_map = {c.id: c for c in self._project.clips if c.is_audio}
        # Detect contiguous same-source splits adjacent to the clicked clip (or seam)
        heal_actions_added = False
        if 0 <= clip_idx < len(self._preview_offsets):
            cur_cl = clip_map.get(cid)
            if clip_idx > 0:
                prev_cid = str(self._preview_offsets[clip_idx - 1].get("clip_id") or "")
                if are_contiguous_split_clips(clip_map.get(prev_cid), cur_cl):
                    h_prev = QAction("Heal Split with Previous Clip", menu)
                    h_prev.triggered.connect(lambda _chk=False, l=prev_cid, r=cid: self.heal_split_at(l, r))
                    menu.addAction(h_prev)
                    heal_actions_added = True
            if clip_idx + 1 < len(self._preview_offsets):
                next_cid = str(self._preview_offsets[clip_idx + 1].get("clip_id") or "")
                if are_contiguous_split_clips(cur_cl, clip_map.get(next_cid)):
                    h_next = QAction("Heal Split with Next Clip", menu)
                    h_next.triggered.connect(lambda _chk=False, l=cid, r=next_cid: self.heal_split_at(l, r))
                    menu.addAction(h_next)
                    heal_actions_added = True
        if heal_actions_added:
            menu.addSeparator()

        if split_on:
            split_act = QAction(f"Split Here{self._shortcut_suffix('sb_split_playhead', 'S')}", menu)
            split_act.setEnabled(bool(self._preview_offsets))
            split_act.triggered.connect(lambda _chk=False, t=click_time: self.split_clip_at_playhead(t))
            menu.addAction(split_act)

        aud_act = QAction(
            f"Play Around Edit{self._shortcut_suffix('sb_play_around_edit', 'Shift+Space')}",
            menu,
        )
        aud_act.setEnabled(self._can_play_preview())
        aud_act.triggered.connect(lambda _chk=False, t=click_time: self.play_around_edit(t))
        menu.addAction(aud_act)

        def_sil = float(self._sb_prefs.get("sb_default_silence_sec", 0.5))
        ins_def = QAction(f"Insert Silence Here ({format_silence_duration(def_sil)})", menu)
        ins_def.triggered.connect(lambda _chk=False, t=click_time, d=def_sil: self.insert_silence_at_timeline(t, d))
        menu.addAction(ins_def)

        sil_menu = menu.addMenu("Insert Silence Here")
        for preset in SILENCE_DURATION_PRESETS:
            p_act = QAction(format_silence_duration(preset), sil_menu)
            p_act.triggered.connect(lambda _chk=False, t=click_time, d=preset: self.insert_silence_at_timeline(t, d))
            sil_menu.addAction(p_act)
        sil_menu.addSeparator()
        cust_sil = QAction("Custom...", sil_menu)

        def _on_custom_tl_silence(t=click_time):
            dur_val = self._prompt_custom_silence_duration()
            if dur_val is not None:
                self.insert_silence_at_timeline(t, dur_val)

        cust_sil.triggered.connect(lambda _chk=False: _on_custom_tl_silence())
        sil_menu.addAction(cust_sil)

        c = self.preview_timeline.canvas
        has_sel = (
            c.selection_start is not None
            and c.selection_end is not None
            and abs(float(c.selection_end) - float(c.selection_start)) > 0.02
        )
        if has_sel and str(self._sb_prefs.get("sb_drag_cut_mode", "safer")) != "disabled":
            s_t = min(float(c.selection_start), float(c.selection_end))
            e_t = max(float(c.selection_start), float(c.selection_end))
            cut_act = QAction(
                f"Cut Highlighted Selection{self._shortcut_suffix('sb_cut_selection', 'Shift+Del')}",
                menu,
            )
            cut_act.triggered.connect(self._on_cut_selection_btn_clicked)
            menu.addAction(cut_act)

            rep_sel_act = QAction(
                f"Replace Selection with Silence ({format_silence_duration(e_t - s_t)})",
                menu,
            )
            rep_sel_act.triggered.connect(
                lambda _chk=False, s=s_t, e=e_t: self.replace_timeline_selection_with_silence(s, e)
            )
            menu.addAction(rep_sel_act)

        if cid and clicked_clip is not None:
            menu.addSeparator()
            if clicked_clip.is_silence:
                rsz_act = QAction(f"Resize Silence ({format_silence_duration(clicked_clip.duration())})...", menu)
                rsz_act.triggered.connect(lambda _chk=False, c_id=cid: self.resize_silence_clip_prompt(c_id))
                menu.addAction(rsz_act)
                move_e_act = QAction(f"Move Clip Earlier{self._shortcut_suffix('sb_move_clip_earlier', 'Alt+Up')}", menu)
                move_e_act.triggered.connect(lambda _chk=False, c_id=cid: self.move_selected_clip(-1, clip_id=c_id))
                menu.addAction(move_e_act)
                move_l_act = QAction(f"Move Clip Later{self._shortcut_suffix('sb_move_clip_later', 'Alt+Down')}", menu)
                move_l_act.triggered.connect(lambda _chk=False, c_id=cid: self.move_selected_clip(1, clip_id=c_id))
                menu.addAction(move_l_act)
                cut_c_act = QAction(f"Cut Clip{self._shortcut_suffix('sb_cut_clip', 'Ctrl+X')}", menu)
                cut_c_act.triggered.connect(lambda _chk=False, c_id=cid: self.cut_selected_clip(c_id))
                menu.addAction(cut_c_act)
                if split_on:
                    del_sil_act = QAction(f"Delete Silence{self._shortcut_suffix('sb_delete_clip', 'Del')}", menu)
                    del_sil_act.triggered.connect(lambda _chk=False, c_id=cid: self.delete_selected_timeline_clip(c_id))
                    menu.addAction(del_sil_act)
            else:
                play_act = QAction("Play Clip", menu)
                play_act.triggered.connect(lambda _chk=False, c_id=cid: (setattr(self, "_active_clip_id", c_id), self.play_active_clip()))
                menu.addAction(play_act)

                trim_act = QAction("Trim Audio...", menu)
                trim_act.triggered.connect(lambda _chk=False, c_id=cid: (setattr(self, "_active_clip_id", c_id), self.open_trim_dialog()))
                menu.addAction(trim_act)

                is_muted_now = bool(getattr(clicked_clip, "is_muted", False))
                mute_lbl = "Unmute Clip" if is_muted_now else "Mute Clip"
                mute_act = QAction(f"{mute_lbl}{self._shortcut_suffix('sb_toggle_mute_clip', 'Alt+M')}", menu)
                mute_act.triggered.connect(lambda _chk=False, c_id=cid: self.toggle_mute_selected_clip(c_id))
                menu.addAction(mute_act)

                move_e_act = QAction(f"Move Clip Earlier{self._shortcut_suffix('sb_move_clip_earlier', 'Alt+Up')}", menu)
                move_e_act.triggered.connect(lambda _chk=False, c_id=cid: self.move_selected_clip(-1, clip_id=c_id))
                menu.addAction(move_e_act)

                move_l_act = QAction(f"Move Clip Later{self._shortcut_suffix('sb_move_clip_later', 'Alt+Down')}", menu)
                move_l_act.triggered.connect(lambda _chk=False, c_id=cid: self.move_selected_clip(1, clip_id=c_id))
                menu.addAction(move_l_act)

                cut_c_act = QAction(f"Cut Clip{self._shortcut_suffix('sb_cut_clip', 'Ctrl+X')}", menu)
                cut_c_act.triggered.connect(lambda _chk=False, c_id=cid: self.cut_selected_clip(c_id))
                menu.addAction(cut_c_act)

                rep_clip_act = QAction(
                    f"Replace Clip with Silence ({format_silence_duration(clicked_clip.duration(narration_wpm=self._project.narration_wpm))})",
                    menu,
                )
                rep_clip_act.triggered.connect(lambda _chk=False, c_id=cid: self.replace_timeline_clip_with_silence(c_id))
                menu.addAction(rep_clip_act)

                if split_on:
                    del_act = QAction(f"Delete Clip{self._shortcut_suffix('sb_delete_clip', 'Del')}", menu)
                    del_act.triggered.connect(lambda _chk=False, c_id=cid: self.delete_selected_timeline_clip(c_id))
                    menu.addAction(del_act)

        menu.addSeparator()
        prefs_act = QAction(f"{STORY_BUILDER_NAME} Preferences...", menu)
        prefs_act.triggered.connect(self._open_story_builder_preferences)
        menu.addAction(prefs_act)
        if clicked_clip is not None and clicked_clip.is_audio and not clicked_clip.is_silence:
            menu.addSeparator()
            rt_act = QAction("Capture Room Tone Sample Here", menu)
            rt_act.triggered.connect(lambda _chk=False, t=click_time: self.capture_room_tone_from_timeline(anchor_sec=t))
            menu.addAction(rt_act)

        menu.exec(global_pos)

    # ------------------------------------------------------------------
    # Milestone 4.9: Room Tone Fill & EBU R128 Loudness Leveling
    # ------------------------------------------------------------------
    def _cancel_loudness_probe_worker(self) -> None:
        w = self._loudness_probe_worker
        self._loudness_probe_worker = None
        if w is not None:
            try:
                try:
                    w.probe_finished.disconnect()
                except Exception:
                    pass
                w.cancel()
                if w.isRunning():
                    w.quit()
                    w.wait(500)
                if w.isRunning():
                    w.setParent(None)
                    detached = getattr(StoryBuilderWorkspace, "_detached_bg_workers", None)
                    if detached is None:
                        detached = []
                        StoryBuilderWorkspace._detached_bg_workers = detached
                    detached.append(w)
                    w.finished.connect(lambda wk=w, pool=detached: (pool.remove(wk) if wk in pool else None, wk.deleteLater()))
                else:
                    w.deleteLater()
            except Exception:
                pass

    def _cancel_room_tone_decode_worker(self) -> None:
        w = getattr(self, "_room_tone_decode_worker", None)
        self._room_tone_decode_worker = None
        if w is not None:
            try:
                w.cancel()
            except Exception:
                pass
            for sig in (getattr(w, "decode_finished", None), getattr(w, "decode_failed", None)):
                if sig is not None:
                    try:
                        sig.disconnect()
                    except Exception:
                        pass
            try:
                if w.isRunning():
                    w.setParent(None)
                    self._retired_room_tone_workers.append(w)
                    w.finished.connect(
                        lambda wk=w: (
                            self._retired_room_tone_workers.remove(wk)
                            if wk in self._retired_room_tone_workers
                            else None,
                            wk.deleteLater(),
                        )
                    )
                else:
                    w.deleteLater()
            except RuntimeError:
                pass

    def _on_room_tone_decoded(self, spec_key: tuple, pcm: bytes) -> None:
        if spec_key != getattr(self, "_room_tone_spec_key", None):
            return
        self._room_tone_pcm_cache = bytes(pcm) if pcm else None
        self._room_tone_decode_worker = None
        gain_map: Dict[str, float] = {}
        if bool(getattr(self._project, "preview_normalize_loudness", False)):
            gain_map = build_per_file_gain_map(
                getattr(self._project, "clip_lufs_cache", {}),
                target_lufs=float(getattr(self._project, "target_lufs", -16.0) or -16.0),
            )
        self._stream_player.set_audio_polish(
            room_tone_pcm=self._room_tone_pcm_cache,
            per_file_gain_db=gain_map,
        )

    def _sync_audio_polish_to_player(self) -> None:
        """Apply current project Room Tone PCM and Target LUFS gain map to live playback."""
        rt_spec = resolve_room_tone_spec(getattr(self._project, "room_tone", None), base_dir=self._project_base_dir)
        if rt_spec is not None:
            spec_key = (
                str(rt_spec["path"]),
                round(float(rt_spec["start"]), 4),
                round(float(rt_spec["end"]), 4),
            )
            if not self._room_tone_pcm_cache or self._room_tone_spec_key != spec_key:
                self._room_tone_pcm_cache = None
                self._room_tone_spec_key = spec_key
                self._cancel_room_tone_decode_worker()
                worker = RoomToneDecodeWorker(
                    spec_key,
                    rt_spec["path"],
                    rt_spec["start"],
                    rt_spec["end"],
                    ffmpeg_exe=ffmpeg_path(),
                    parent=self,
                )
                worker.decode_finished.connect(self._on_room_tone_decoded)
                worker.finished.connect(worker.deleteLater)
                self._room_tone_decode_worker = worker
                worker.start()
        else:
            self._cancel_room_tone_decode_worker()
            self._room_tone_pcm_cache = None
            self._room_tone_spec_key = None

        gain_map: Dict[str, float] = {}
        if bool(getattr(self._project, "preview_normalize_loudness", False)):
            gain_map = build_per_file_gain_map(
                getattr(self._project, "clip_lufs_cache", {}),
                target_lufs=float(getattr(self._project, "target_lufs", -16.0) or -16.0),
            )

        self._stream_player.set_audio_polish(
            room_tone_pcm=self._room_tone_pcm_cache,
            per_file_gain_db=gain_map,
        )
        parts = []
        if rt_spec is not None:
            parts.append(f"RT {rt_spec['duration']:.1f}s")
        if bool(getattr(self._project, "preview_normalize_loudness", False)):
            parts.append(f"{float(getattr(self._project, 'target_lufs', -16.0)):.0f} LUFS")
        self.audio_polish_btn.setText(f"Audio Polish ({', '.join(parts)})" if parts else "Audio Polish")

    def capture_room_tone_from_timeline(self, anchor_sec: Optional[float] = None) -> bool:
        """Capture a 0.2s–10.0s room-tone sample from the highlighted timeline range or playhead."""
        c = self.preview_timeline.canvas
        sel_s = c.selection_start
        sel_e = c.selection_end
        if sel_s is not None and sel_e is not None and abs(sel_e - sel_s) >= 0.2:
            tl_s, tl_e = min(sel_s, sel_e), max(sel_s, sel_e)
        else:
            t_ref = float(anchor_sec if anchor_sec is not None else (c.position or 0.0))
            tl_s = max(0.0, t_ref)
            tl_e = tl_s + 2.0

        clip_map = {cl.id: cl for cl in self._project.clips if cl.is_audio and not cl.is_silence}
        for off in self._preview_offsets:
            if off.get("is_silence"):
                continue
            o_s = float(off.get("timeline_start", 0.0))
            o_e = float(off.get("timeline_end", 0.0))
            if o_e <= tl_s or o_s >= tl_e:
                continue
            cl = clip_map.get(str(off.get("clip_id") or ""))
            if cl is None:
                continue
            resolved = cl.resolve_audio_path(base_dir=self._project_base_dir)
            if resolved is None:
                continue
            ov_s = max(tl_s, o_s)
            ov_e = min(tl_e, o_e)
            dur = min(10.0, ov_e - ov_s)
            if dur < 0.15:
                continue
            src_s = round(cl.effective_start + (ov_s - o_s), 4)
            src_e = round(src_s + dur, 4)
            from .model import make_portable_path

            rel_a, abs_a = make_portable_path(resolved, base_dir=self._project_base_dir)
            self._project.room_tone = {
                "source_audio": rel_a,
                "source_audio_abs": abs_a,
                "start": src_s,
                "end": src_e,
                "duration": round(dur, 3),
                "enabled": True,
            }
            self._room_tone_pcm_cache = None
            self._sync_audio_polish_to_player()
            self.project_modified.emit(f"Captured {dur:.2f}s room tone sample")
            self.preview_status_label.setText(f"Captured {dur:.2f}s room tone fill sample.")
            return True

        self.preview_status_label.setText("Select a 0.2s–3.0s quiet audio section on the timeline to capture room tone.")
        return False

    def set_room_tone_enabled(self, enabled: bool) -> None:
        if not isinstance(self._project.room_tone, dict) or not self._project.room_tone:
            return
        self._project.room_tone["enabled"] = bool(enabled)
        self._room_tone_pcm_cache = None
        self._sync_audio_polish_to_player()
        self.project_modified.emit("Toggled room tone fill")

    def clear_room_tone(self) -> None:
        if not self._project.room_tone:
            return
        self._project.room_tone = {}
        self._room_tone_pcm_cache = None
        self._sync_audio_polish_to_player()
        self.project_modified.emit("Cleared room tone sample")
        self.preview_status_label.setText("Room tone sample cleared.")

    def set_preview_loudness_enabled(self, enabled: bool) -> None:
        flag = bool(enabled)
        self._project.preview_normalize_loudness = flag
        self.project_modified.emit("Toggled Target LUFS loudness preview")
        if flag:
            self.measure_project_loudness()
        else:
            self._sync_audio_polish_to_player()

    def set_target_lufs(self, lufs: float) -> None:
        self._project.target_lufs = round(max(-30.0, min(-8.0, float(lufs or -16.0))), 1)
        self.project_modified.emit(f"Set Target Loudness to {self._project.target_lufs:.1f} LUFS")
        self._sync_audio_polish_to_player()

    def prompt_custom_target_lufs(self) -> Optional[float]:
        cur = float(getattr(self._project, "target_lufs", -16.0) or -16.0)
        val, ok = QInputDialog.getDouble(
            self,
            "Custom Target Loudness",
            "Enter target integrated loudness (LUFS, -30.0 to -8.0):",
            cur,
            -30.0,
            -8.0,
            1,
        )
        if not ok:
            return None
        self.set_target_lufs(val)
        return float(self._project.target_lufs)

    def measure_project_loudness(self, *, force: bool = False) -> None:
        if not self._project.clips:
            return
        self._cancel_loudness_probe_worker()
        existing = {} if force else dict(getattr(self._project, "clip_lufs_cache", {}) or {})
        self.preview_status_label.setText("Measuring clip loudness (EBU R128)...")
        worker = LoudnessProbeWorker(
            self._project.clips,
            base_dir=self._project_base_dir,
            ffmpeg_exe=ffmpeg_path(),
            existing_cache=existing,
            parent=self,
        )
        worker.probe_finished.connect(self._on_loudness_probe_finished)
        worker.probe_failed.connect(self._on_loudness_probe_failed)
        self._loudness_probe_worker = worker
        worker.start()

    def _on_loudness_probe_finished(self, lufs_map: dict) -> None:
        self._loudness_probe_worker = None
        self._project.clip_lufs_cache = {str(k): round(float(v), 2) for k, v in (lufs_map or {}).items()}
        self._sync_audio_polish_to_player()
        count = len(self._project.clip_lufs_cache)
        if count > 0:
            self.preview_status_label.setText(
                f"Loudness leveled ({count} source(s) -> {self._project.target_lufs:.1f} LUFS)."
            )
        else:
            self.preview_status_label.setText("Loudness measurement complete.")

    def _on_loudness_probe_failed(self, err: str) -> None:
        self._loudness_probe_worker = None
        self.preview_status_label.setText(f"Loudness probe failed: {err}")

    def _show_audio_polish_menu(self) -> None:
        menu = QMenu(self)
        c = self.preview_timeline.canvas
        has_sel = c.selection_start is not None and c.selection_end is not None and abs(c.selection_end - c.selection_start) >= 0.2
        cap_lbl = "Capture Room Tone from Selection" if has_sel else "Capture 2.0s Room Tone at Playhead"
        cap_act = QAction(cap_lbl, menu)
        cap_act.triggered.connect(lambda _chk=False: self.capture_room_tone_from_timeline())
        menu.addAction(cap_act)

        has_rt = bool(isinstance(self._project.room_tone, dict) and self._project.room_tone)
        rt_en_act = QAction("Use Room Tone Fill for Pauses", menu)
        rt_en_act.setCheckable(True)
        rt_en_act.setEnabled(has_rt)
        rt_en_act.setChecked(bool(self._project.room_tone.get("enabled", True)) if has_rt else False)
        rt_en_act.toggled.connect(self.set_room_tone_enabled)
        menu.addAction(rt_en_act)

        clear_rt_act = QAction("Clear Room Tone Sample", menu)
        clear_rt_act.setEnabled(has_rt)
        clear_rt_act.triggered.connect(lambda _chk=False: self.clear_room_tone())
        menu.addAction(clear_rt_act)

        menu.addSeparator()

        norm_act = QAction("Preview Target LUFS Leveling", menu)
        norm_act.setCheckable(True)
        norm_act.setChecked(bool(getattr(self._project, "preview_normalize_loudness", False)))
        norm_act.toggled.connect(self.set_preview_loudness_enabled)
        menu.addAction(norm_act)

        lufs_menu = menu.addMenu("Target Loudness")
        cur_lufs = float(getattr(self._project, "target_lufs", -16.0) or -16.0)
        matched_preset = False
        for label, val in LUFS_PRESETS:
            p_act = QAction(label, lufs_menu)
            p_act.setCheckable(True)
            is_match = abs(cur_lufs - val) < 0.25
            if is_match:
                matched_preset = True
            p_act.setChecked(is_match)
            p_act.triggered.connect(lambda _chk=False, v=val: self.set_target_lufs(v))
            lufs_menu.addAction(p_act)
        lufs_menu.addSeparator()
        cust_lbl = f"Custom ({cur_lufs:.1f} LUFS)..." if not matched_preset else "Custom..."
        cust_lufs_act = QAction(cust_lbl, lufs_menu)
        cust_lufs_act.setCheckable(True)
        cust_lufs_act.setChecked(not matched_preset)
        cust_lufs_act.triggered.connect(lambda _chk=False: self.prompt_custom_target_lufs())
        lufs_menu.addAction(cust_lufs_act)

        reprobe_act = QAction("Re-Measure Clip Loudness (EBU R128)", menu)
        reprobe_act.triggered.connect(lambda _chk=False: self.measure_project_loudness(force=True))
        menu.addAction(reprobe_act)

        menu.exec(self.audio_polish_btn.mapToGlobal(self.audio_polish_btn.rect().bottomLeft()))

    # ------------------------------------------------------------------
    # Milestone 4.11: Editorial Comments & Producer Notes Sidebar
    # ------------------------------------------------------------------
    def set_comments_panel_visible(self, visible: bool) -> None:
        flag = bool(visible)
        self.comments_panel.setVisible(flag)
        self.act_show_comments_panel.blockSignals(True)
        self.act_show_comments_panel.setChecked(flag)
        self.act_show_comments_panel.blockSignals(False)
        if flag:
            self._refresh_comments_panel()
        self.view_state_changed.emit()

    def _refresh_comments_panel(self) -> None:
        self._comments_panel_items = build_comments_panel_items(
            self._project.clips,
            self._preview_offsets,
            narration_wpm=self._project.narration_wpm,
        )
        self.comments_panel.set_comments(self._comments_panel_items)

    def add_comment_from_selection(self) -> bool:
        """Open Standard View's CommentEditorDialog to attach a range-anchored Producer Note."""
        anchor = self.script_editor.get_selection_comment_anchor()
        if anchor is None:
            self.preview_status_label.setText("Place the cursor or select text inside a quote or Narration block first.")
            return False
        dlg = CommentEditorDialog(
            self,
            comment_text="",
            title="Add Comment / Producer Note",
            prompt=(
                f"Producer note for \"{anchor['selected_text'][:60]}\":"
                if anchor.get("selected_text")
                else "Enter comment or producer note:"
            ),
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False
        note_text = dlg.get_comment_text()
        if not note_text:
            return False
        return self.add_comment_to_clip(
            anchor["clip_id"],
            note_text,
            selected_text=anchor["selected_text"],
            start_char=anchor["start_char"],
            end_char=anchor["end_char"],
        )

    def add_comment_to_clip(
        self,
        clip_id: str,
        comment_text: str,
        *,
        selected_text: str = "",
        start_char: int = 0,
        end_char: int = 0,
        author: str = "Producer",
    ) -> bool:
        """Attach a range-anchored comment to the matching clip in one undoable step."""
        body = str(comment_text or "").strip()
        if not body or not clip_id:
            return False
        new_clips: List[AssemblyClip] = []
        found = False
        for cl in self._project.clips:
            if cl.id == clip_id:
                d = cl.to_dict()
                existing = normalize_clip_comments(d.get("comments") or [])
                existing.append(
                    {
                        "id": new_comment_id(),
                        "text": body,
                        "selected_text": str(selected_text or "").strip(),
                        "start_char": max(0, int(start_char or 0)),
                        "end_char": max(0, int(end_char or 0)),
                        "author": str(author or "Producer").strip() or "Producer",
                    }
                )
                d["comments"] = existing
                new_clips.append(AssemblyClip.from_dict(d))
                found = True
            else:
                new_clips.append(cl)
        if not found:
            return False
        ok = self.commit_clips_edit(new_clips, "Add comment", immediate_render=False)
        if ok and self.comments_panel.isHidden():
            self.set_comments_panel_visible(True)
        return ok

    def _on_comment_card_clicked(self, start_sec: float, item_idx: int) -> None:
        if 0 <= item_idx < len(self._comments_panel_items):
            cid = str(self._comments_panel_items[item_idx].get("clip_id") or "")
            if cid:
                self.script_editor.scroll_to_clip_id(cid)
            self.comments_panel.highlight_segment(item_idx)
        if start_sec >= 0.0 and self._can_play_preview():
            self._on_word_clicked(start_sec)

    def _edit_comment_by_panel_index(self, item_idx: int) -> bool:
        if not (0 <= item_idx < len(self._comments_panel_items)):
            return False
        item = self._comments_panel_items[item_idx]
        target_cid = str(item.get("clip_id") or "")
        target_cmt_id = str(item.get("comment_id") or "")
        dlg = CommentEditorDialog(
            self,
            comment_text=str(item.get("comments") or ""),
            title="Edit Comment / Producer Note",
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False
        if dlg.is_deleted():
            return self._delete_comment_by_panel_index(item_idx)
        updated_text = dlg.get_comment_text()
        if not updated_text:
            return self._delete_comment_by_panel_index(item_idx)
        new_clips: List[AssemblyClip] = []
        changed = False
        for cl in self._project.clips:
            if cl.id == target_cid:
                d = cl.to_dict()
                cmts = normalize_clip_comments(d.get("comments") or [])
                for c in cmts:
                    if c["id"] == target_cmt_id:
                        c["text"] = updated_text
                        changed = True
                d["comments"] = cmts
                new_clips.append(AssemblyClip.from_dict(d))
            else:
                new_clips.append(cl)
        if not changed:
            return False
        return self.commit_clips_edit(new_clips, "Edit comment", immediate_render=False)

    def _delete_comment_by_panel_index(self, item_idx: int) -> bool:
        if not (0 <= item_idx < len(self._comments_panel_items)):
            return False
        item = self._comments_panel_items[item_idx]
        target_cid = str(item.get("clip_id") or "")
        target_cmt_id = str(item.get("comment_id") or "")
        new_clips: List[AssemblyClip] = []
        changed = False
        for cl in self._project.clips:
            if cl.id == target_cid:
                d = cl.to_dict()
                cmts = normalize_clip_comments(d.get("comments") or [])
                kept = [c for c in cmts if c["id"] != target_cmt_id]
                if len(kept) != len(cmts):
                    changed = True
                d["comments"] = kept
                new_clips.append(AssemblyClip.from_dict(d))
            else:
                new_clips.append(cl)
        if not changed:
            return False
        return self.commit_clips_edit(new_clips, "Delete comment", immediate_render=False)

    def _build_colored_timeline_stories(
        self,
        clips: List[AssemblyClip],
        offsets: List[Dict[str, Any]],
    ) -> List[Story]:
        theme_mode = get_active_theme_mode("dark")
        is_dark = theme_mode == "dark"
        is_hc = theme_mode == "high_contrast"
        assigner = SpeakerColorAssigner()
        clip_map = {cl.id: cl for cl in clips}
        stories: List[Story] = []
        for idx_o, off in enumerate(offsets):
            cid = str(off.get("clip_id") or "")
            cl = clip_map.get(cid)
            if cl is not None and cl.is_silence:
                lbl = f"Silence ({format_silence_duration(cl.duration())})"
                st = Story(start=float(off["timeline_start"]), end=float(off["timeline_end"]), title=lbl)
                st.sb_is_silence = True
                st.sb_speaker_color = "#64748b"
                st.sb_contiguous_right = False
            else:
                is_muted = bool(cl is not None and getattr(cl, "is_muted", False))
                base_lbl = (cl.speaker or cl.track_role) if cl is not None else "Clip"
                lbl = f"[Muted] {base_lbl}" if is_muted else base_lbl
                st = Story(start=float(off["timeline_start"]), end=float(off["timeline_end"]), title=lbl)
                st.sb_is_silence = False
                st.sb_is_muted = is_muted
                st.sb_speaker_color = (
                    "#64748b"
                    if is_muted
                    else assigner.get_hex(base_lbl, dark_mode=is_dark, high_contrast=is_hc)
                )
                if idx_o + 1 < len(offsets):
                    nxt_cid = str(offsets[idx_o + 1].get("clip_id") or "")
                    st.sb_contiguous_right = are_contiguous_split_clips(cl, clip_map.get(nxt_cid))
                else:
                    st.sb_contiguous_right = False
            stories.append(st)

        # Sync Story / Section Divider flags onto the waveform timeline canvas
        offset_by_cid = {str(off.get("clip_id") or ""): float(off.get("timeline_start", 0.0) or 0.0) for off in offsets}
        sec_markers: List[tuple[float, str, str]] = []
        pending_secs: List[tuple[str, str]] = []
        for cl in clips:
            if getattr(cl, "is_section_divider", False):
                pending_secs.append((str(cl.text or "Section").strip() or "Section", str(cl.id or "")))
            elif pending_secs and cl.id in offset_by_cid:
                t_start = offset_by_cid[cl.id]
                for title, sec_cid in pending_secs:
                    sec_markers.append((t_start, title, sec_cid))
                pending_secs.clear()
        if hasattr(self, "preview_timeline") and hasattr(self.preview_timeline, "canvas"):
            self.preview_timeline.canvas.sb_section_markers = sec_markers
        return stories

    def _open_story_builder_preferences(self) -> None:
        win = self.window()
        if win is not None and hasattr(win, "open_preferences_dialog"):
            win.open_preferences_dialog(initial_category="Story Builder")

    def _apply_optimistic_timeline_update(
        self,
        new_clips: List[AssemblyClip],
        *,
        removed_range: Optional[tuple] = None,
        zeroed_range: Optional[tuple] = None,
        inserted_silence: Optional[tuple] = None,
        edge_edit: Optional[tuple] = None,
        zero_extend: bool = False,
        reordered: bool = False,
    ) -> None:
        """Immediately update timeline blocks and splice local waveform peaks so edits feel instant."""
        if removed_range is not None:
            self._last_edit_anchor_sec = float(min(removed_range))
        elif zeroed_range is not None:
            self._last_edit_anchor_sec = float(min(zeroed_range))
        elif inserted_silence is not None:
            self._last_edit_anchor_sec = float(inserted_silence[0])
        elif edge_edit is not None:
            self._last_edit_anchor_sec = max(
                0.0, float(edge_edit[0]) + (float(edge_edit[2]) if edge_edit[1] == "end" else 0.0)
            )
        c = self.preview_timeline.canvas
        old_dur = max(0.05, float(c.duration or 0.05))
        old_peaks = list(c.waveform_peaks or [])
        old_offsets = list(self._preview_offsets or [])
        prev_pos = float(c.position or 0.0)
        prev_zoom = float(c.zoom_level or 1.0)
        prev_vis_dur = float(c.visible_duration()) if prev_zoom > 1.0 else 0.0
        prev_scroll = float(c.scroll_offset or 0.0)

        _, new_offsets = resolve_playable_preview_segments(new_clips, base_dir=self._project_base_dir)
        self._preview_offsets = list(new_offsets)
        new_dur = float(new_offsets[-1]["timeline_end"]) if new_offsets else 0.0
        if new_dur <= 0.05:
            return

        new_peaks = old_peaks
        if old_peaks:
            n_old = len(old_peaks)
            if reordered and old_offsets and new_offsets:
                old_slices = {}
                for o_off in old_offsets:
                    cid_o = str(o_off.get("clip_id") or "")
                    if not cid_o:
                        continue
                    i0 = max(0, min(n_old, int(round((float(o_off["timeline_start"]) / old_dur) * n_old))))
                    i1 = max(i0, min(n_old, int(round((float(o_off["timeline_end"]) / old_dur) * n_old))))
                    old_slices[cid_o] = old_peaks[i0:i1]
                rebuilt: List[float] = []
                for n_off in new_offsets:
                    cid_n = str(n_off.get("clip_id") or "")
                    seg_p = old_slices.get(cid_n)
                    if seg_p is not None:
                        rebuilt.extend(seg_p)
                    else:
                        seg_dur = max(0.0, float(n_off["timeline_end"]) - float(n_off["timeline_start"]))
                        rebuilt.extend([0.0] * max(1, int(round((seg_dur / old_dur) * n_old))))
                if rebuilt:
                    new_peaks = rebuilt
            elif zeroed_range is not None:
                zs, ze = min(zeroed_range), max(zeroed_range)
                i0 = max(0, min(n_old, int(round((zs / old_dur) * n_old))))
                i1 = max(i0, min(n_old, int(round((ze / old_dur) * n_old))))
                new_peaks = old_peaks[:i0] + ([0.0] * (i1 - i0)) + old_peaks[i1:]
            elif inserted_silence is not None:
                t_ins, dur_s = inserted_silence
                idx_ins = max(0, min(n_old, int(round((t_ins / old_dur) * n_old))))
                ins_bins = max(1, int(round((dur_s / old_dur) * n_old)))
                new_peaks = old_peaks[:idx_ins] + ([0.0] * ins_bins) + old_peaks[idx_ins:]
            elif removed_range is not None:
                rs, re_t = min(removed_range), max(removed_range)
                i0 = max(0, min(n_old, int(round((rs / old_dur) * n_old))))
                i1 = max(i0, min(n_old, int(round((re_t / old_dur) * n_old))))
                spliced = old_peaks[:i0] + old_peaks[i1:]
                if spliced:
                    new_peaks = spliced
            elif edge_edit is not None:
                tl_edge, edge_side, delta_sec = edge_edit
                idx_edge = max(0, min(n_old, int(round((tl_edge / old_dur) * n_old))))
                delta_bins = int(round((abs(delta_sec) / old_dur) * n_old))
                is_extend = (edge_side == "start" and delta_sec < 0.0) or (edge_side == "end" and delta_sec > 0.0)
                if is_extend and delta_bins > 0:
                    if zero_extend:
                        ins = [0.0] * delta_bins
                    else:
                        g_peaks = list(getattr(c, "_sb_last_preview_peaks", []) or [])
                        g_span = float(getattr(c, "_sb_last_preview_span_sec", 0.0) or 0.0)
                        if g_peaks and g_span > 0.05:
                            frac = min(1.0, abs(delta_sec) / g_span)
                            take = max(1, int(round(len(g_peaks) * frac)))
                            src_slice = g_peaks[-take:] if edge_side == "start" else g_peaks[:take]
                            ins = [
                                src_slice[min(len(src_slice) - 1, int(i * len(src_slice) / delta_bins))]
                                for i in range(delta_bins)
                            ]
                        else:
                            ins = [0.05] * delta_bins
                    new_peaks = old_peaks[:idx_edge] + ins + old_peaks[idx_edge:]
                elif not is_extend and delta_bins > 0:
                    if edge_side == "start":
                        new_peaks = old_peaks[:idx_edge] + old_peaks[min(n_old, idx_edge + delta_bins) :]
                    else:
                        new_peaks = old_peaks[: max(0, idx_edge - delta_bins)] + old_peaks[idx_edge:]
                    if not new_peaks:
                        new_peaks = old_peaks

        c.set_duration(max(0.1, new_dur))
        c.set_waveform_peaks(new_peaks)
        c.set_stories(self._build_colored_timeline_stories(new_clips, new_offsets))
        if prev_zoom > 1.0 and prev_vis_dur > 0.0:
            c.zoom_level = max(1.0, min(c.max_zoom, c.duration / prev_vis_dur))
            new_scroll = max(0.0, prev_scroll)
            if removed_range is not None:
                rs_s, re_s = min(removed_range), max(removed_range)
                if new_scroll > rs_s:
                    new_scroll = max(0.0, new_scroll - min(new_scroll - rs_s, re_s - rs_s))
            c.scroll_offset = new_scroll
            c.clamp_scroll_offset()
            c.zoomChanged.emit()
        new_pos = prev_pos
        if removed_range is not None:
            rs, re_t = min(removed_range), max(removed_range)
            if rs <= prev_pos <= re_t:
                new_pos = rs
            elif prev_pos > re_t:
                new_pos = prev_pos - (re_t - rs)
        new_pos = max(0.0, min(new_dur, new_pos))
        c.position = new_pos
        c.pixmap_dirty = True
        c.update()
        self.preview_timeline.update_scrollbar_range()
        if abs(new_pos - prev_pos) > 1e-3:
            pos_ms = int(round(new_pos * 1000.0))
            if self._use_streaming and self._stream_player.is_available():
                self._stream_player.setPosition(pos_ms)
            elif self._player.duration() > 0:
                self._player.setPosition(pos_ms)
            self.preview_time_label.setText(
                f"{format_broadcast_runtime(new_pos)} / {format_broadcast_runtime(new_dur)}"
            )

    def _on_cut_selection_btn_clicked(self) -> None:
        c = self.preview_timeline.canvas
        if c.selection_start is not None and c.selection_end is not None:
            s, e = min(c.selection_start, c.selection_end), max(c.selection_start, c.selection_end)
            if e > s + 0.02:
                self._on_waveform_cut_selection(s, e)
                self._clear_timeline_selection()

    def _on_waveform_cut_selection(self, sel_start: float, sel_end: float) -> None:
        new_clips = cut_time_range_from_clips(
            self._project.clips,
            self._preview_offsets,
            sel_start,
            sel_end,
        )
        self._apply_optimistic_timeline_update(new_clips, removed_range=(sel_start, sel_end))
        self.commit_clips_edit(new_clips, "Cut highlighted range", immediate_render=True)

    def _on_timeline_story_double_clicked(self, story_idx: int) -> None:
        if 0 <= story_idx < len(self._preview_offsets):
            cid = str(self._preview_offsets[story_idx].get("clip_id") or "")
            if cid:
                cl = next((c for c in self._project.clips if c.id == cid), None)
                if cl is not None and cl.is_silence:
                    self.resize_silence_clip_prompt(cid)
                    return
                self._active_clip_id = cid
                self.open_trim_dialog()

    def _cancel_edge_peaks_worker(self) -> None:
        self._edge_peaks_token += 1
        self._edge_peaks_context = None
        worker = self._edge_peaks_worker
        if worker is not None:
            try:
                worker.cancel()
                if worker.isRunning():
                    worker.wait(500)
            except Exception:
                pass
            self._edge_peaks_worker = None

    def _on_edge_peaks_ready(self, token: int, peaks: list) -> None:
        if token != self._edge_peaks_token:
            return
        self._edge_peaks_worker = None
        ctx = self._edge_peaks_context
        if not ctx:
            return
        cache_key = ctx.get("cache_key")
        if cache_key is not None and peaks:
            if len(self._edge_peak_cache) >= 64:
                self._edge_peak_cache.clear()
            self._edge_peak_cache[cache_key] = list(peaks)
        self.preview_timeline.canvas.set_sb_edge_preview_data(
            list(peaks),
            ctx["actual_span"],
            ctx["segments"],
            ctx["eff_start"],
            ctx["eff_end"],
            max_extend_sec=ctx["max_ext"],
        )

    def _on_timeline_edge_drag_started(self, clip_idx: int, edge_side: str) -> None:
        if not (0 <= clip_idx < len(self._preview_offsets)):
            return
        target_cid = str(self._preview_offsets[clip_idx].get("clip_id") or "")
        cl = next((c for c in self._project.clips if c.id == target_cid and (c.is_audio or c.is_silence)), None)
        if cl is None:
            return
        if cl.is_silence:
            self._cancel_edge_peaks_worker()
            max_ext = max(0.0, MAX_SILENCE_DURATION - cl.duration())
            self.preview_timeline.canvas.set_sb_edge_preview_data(
                [], 0.0, [], 0.0, cl.duration(), max_extend_sec=max_ext
            )
            return
        audio_path = cl.resolve_audio_path(base_dir=self._project_base_dir)
        if audio_path is None:
            return

        span = 10.0
        if edge_side == "start":
            h_s = max(0.0, cl.effective_start - span)
            h_e = cl.effective_start
        else:
            h_s = cl.effective_end
            h_e = cl.effective_end + span
        actual_span = max(0.0, h_e - h_s)

        segments: List[Dict[str, Any]] = []
        proj_path = cl.resolve_project_path(base_dir=self._project_base_dir)
        if proj_path is not None and proj_path.exists():
            try:
                from prs_shared import read_rtvs_project_file
                data = read_rtvs_project_file(proj_path)
                if isinstance(data, dict) and isinstance(data.get("transcript"), dict):
                    segments = list(data["transcript"].get("segments") or [])
            except Exception:
                segments = []

        max_ext = adjacent_same_source_extend_limit(
            self._project.clips, self._preview_offsets, clip_idx, edge_side
        )

        self._cancel_edge_peaks_worker()
        peaks: List[float] = []
        cache_key = None
        if actual_span > 0.05:
            ghost_bins = max(240, min(2000, int(round(actual_span * 150.0))))
            cache_key = (str(audio_path), round(h_s, 1), round(h_e, 1), ghost_bins)
            if cache_key in self._edge_peak_cache:
                peaks = self._edge_peak_cache[cache_key]
            else:
                token = self._edge_peaks_token
                self._edge_peaks_context = {
                    "cache_key": cache_key,
                    "actual_span": actual_span,
                    "segments": segments,
                    "eff_start": cl.effective_start,
                    "eff_end": cl.effective_end,
                    "max_ext": max_ext,
                }
                worker = ClipWaveformPeaksWorker(
                    token=token,
                    audio_path=audio_path,
                    start_sec=h_s,
                    end_sec=h_e,
                    ffmpeg_exe=ffmpeg_path(),
                    num_bins=ghost_bins,
                    parent=self,
                )
                worker.peaks_ready.connect(self._on_edge_peaks_ready)
                self._edge_peaks_worker = worker
                worker.start()

        self.preview_timeline.canvas.set_sb_edge_preview_data(
            peaks, actual_span, segments, cl.effective_start, cl.effective_end, max_extend_sec=max_ext
        )

    def _on_timeline_edge_trimmed(self, clip_idx: int, edge_side: str, delta_sec: float) -> None:
        if not (0 <= clip_idx < len(self._preview_offsets)):
            return
        off = self._preview_offsets[clip_idx]
        target_cid = str(off.get("clip_id") or "")
        if not target_cid:
            return
        target_clip = next((c for c in self._project.clips if c.id == target_cid), None)
        if target_clip is not None and target_clip.is_silence:
            if abs(delta_sec) < 0.02:
                return
            tl_edge = float(off["timeline_start"]) if edge_side == "start" else float(off["timeline_end"])
            resized = resize_silence_clip(target_clip, edge_side, delta_sec)
            if abs(resized.duration() - target_clip.duration()) < 0.005:
                return
            new_clips = [resized if c.id == target_cid else c for c in self._project.clips]
            self._apply_optimistic_timeline_update(
                new_clips,
                edge_edit=(tl_edge, edge_side, delta_sec),
                zero_extend=True,
            )
            self.commit_clips_edit(
                new_clips,
                f"Resize silence to {format_silence_duration(resized.duration())}",
                immediate_render=True,
            )
            return

        max_ext = adjacent_same_source_extend_limit(
            self._project.clips, self._preview_offsets, clip_idx, edge_side
        )
        if max_ext is not None:
            if edge_side == "start" and delta_sec < -max_ext:
                delta_sec = -max_ext
            elif edge_side == "end" and delta_sec > max_ext:
                delta_sec = max_ext
        if abs(delta_sec) < 0.02:
            return
        tl_edge = float(off["timeline_start"]) if edge_side == "start" else float(off["timeline_end"])
        recover_txt = bool(self._sb_prefs.get("sb_auto_recover_text", True))
        new_clips: List[AssemblyClip] = []
        changed = False
        for cl in self._project.clips:
            if cl.id == target_cid and cl.is_audio:
                new_clips.append(
                    extend_or_trim_clip_edge(
                        cl,
                        edge_side,
                        delta_sec,
                        base_dir=self._project_base_dir,
                        recover_text=recover_txt,
                    )
                )
                changed = True
            else:
                new_clips.append(cl)
        if changed:
            self._apply_optimistic_timeline_update(new_clips, edge_edit=(tl_edge, edge_side, delta_sec))
            self.commit_clips_edit(new_clips, "Trim / extend clip edge", immediate_render=True)

    def play_active_clip(self) -> None:
        if not self._active_clip_id or not self._can_play_preview():
            return
        for off in self._preview_offsets:
            if off.get("clip_id") == self._active_clip_id:
                st_s = float(off.get("timeline_start", 0.0))
                en_s = float(off.get("timeline_end", 0.0))
                if en_s > st_s:
                    if self._use_streaming and self._stream_player.is_available():
                        self._player.stop()
                        self._stream_player.play(start_sec=st_s, stop_at_sec=en_s)
                    else:
                        self._stream_player.stop()
                        self._clip_stop_at_ms = int(en_s * 1000.0)
                        self._player.setPosition(int(st_s * 1000.0))
                        self._player.play()
                return

    def play_around_edit(self, anchor_sec: Optional[float] = None) -> Tuple[float, float]:
        """Audition ~1.75s before and after the current edit boundary or playhead (`Shift+Space`)."""
        total_dur = self._active_playback_duration_sec()
        if total_dur <= 0.05 or not self._can_play_preview():
            return (0.0, 0.0)

        if anchor_sec is not None:
            anchor = float(anchor_sec)
        elif (
            self._last_edit_anchor_sec is not None
            and 0.0 <= self._last_edit_anchor_sec <= total_dur
        ):
            anchor = float(self._last_edit_anchor_sec)
        else:
            anchor = float(self.preview_timeline.canvas.position or 0.0)

        start_s, end_s = compute_play_around_edit_window(anchor, total_dur)
        if end_s <= start_s + 0.02:
            return (0.0, 0.0)

        if self._use_streaming and self._stream_player.is_available():
            self._player.stop()
            self._stream_player.play(start_sec=start_s, stop_at_sec=end_s)
        else:
            self._stream_player.stop()
            self._clip_stop_at_ms = int(round(end_s * 1000.0))
            self._player.setPosition(int(round(start_s * 1000.0)))
            self._player.play()
        self.preview_timeline.canvas.set_position(start_s)
        return (start_s, end_s)

    def open_trim_dialog(self) -> None:
        if not self._active_clip_id:
            return
        active_clip = next((c for c in self._project.clips if c.id == self._active_clip_id), None)
        if active_clip is None or not active_clip.is_audio:
            return
        audio_path = active_clip.resolve_audio_path(base_dir=self._project_base_dir)
        if audio_path is None:
            QMessageBox.warning(self, "Media Missing", "Locate or relink the source audio file before trimming.")
            return
        from .trim_dialog import ClipTrimDialog

        dlg = ClipTrimDialog(active_clip, audio_path, base_dir=self._project_base_dir, parent=self)
        if dlg.exec():
            pad_in, pad_out = dlg.result_padding()
            recover_txt = bool(self._sb_prefs.get("sb_auto_recover_text", True))
            new_clips: List[AssemblyClip] = []
            for cl in self._project.clips:
                if cl.id == active_clip.id and cl.is_audio:
                    new_clips.append(
                        apply_trim_padding_to_clip(
                            cl,
                            pad_in,
                            pad_out,
                            base_dir=self._project_base_dir,
                            recover_text=recover_txt,
                        )
                    )
                else:
                    new_clips.append(cl)
            self.commit_clips_edit(new_clips, "Trim audio clip", immediate_render=True)

    def _on_preview_render_finished(self, token: int, wav_path: str, offsets: list, peaks: list) -> None:
        if token != self._render_token:
            return
        self._render_worker = None
        if not wav_path:
            self.preview_play_btn.setEnabled(False)
            self.preview_stop_btn.setEnabled(False)
            self.split_clip_btn.setEnabled(False)
            self.delete_clip_btn.setEnabled(False)
            self.cut_selection_btn.setEnabled(False)
            self.ctx_play_clip_btn.setEnabled(False)
            self.script_editor.set_preview_offsets([])
            self.preview_timeline.canvas.set_duration(1.0)
            self.preview_timeline.canvas.set_waveform_peaks([])
            self.preview_timeline.canvas.set_stories([])
            self.preview_timeline.canvas.narration_markers = []
            self.preview_timeline.update_scrollbar_range()
            self.preview_status_label.setText("No playable audio clips")
            return
        had_existing_preview = bool(self._preview_wav_path)
        c = self.preview_timeline.canvas
        prev_pos_sec = float(c.position or 0.0)
        if prev_pos_sec <= 0.0 and self._player.position() > 0:
            prev_pos_sec = self._player.position() / 1000.0
        prev_zoom = float(c.zoom_level or 1.0)
        prev_vis_dur = float(c.visible_duration()) if prev_zoom > 1.0 else 0.0
        prev_scroll = float(c.scroll_offset or 0.0)
        was_playing = self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState

        self._preview_wav_path = wav_path
        self._preview_offsets = list(offsets or [])
        total_dur = float(self._preview_offsets[-1]["timeline_end"]) if self._preview_offsets else 0.0
        target_pos = max(0.0, min(total_dur, prev_pos_sec)) if had_existing_preview else 0.0

        # Populate reused TimelineWidget with detailed peaks, speaker-colored clip blocks & Narration markers
        c.set_duration(max(0.1, total_dur))
        c.set_waveform_peaks(peaks)
        c.set_stories(self._build_colored_timeline_stories(self._project.clips, self._preview_offsets))

        # Compute unrecorded Narration markers along the audio preview timeline
        markers = []
        audio_cursor = 0.0
        off_by_id = {str(o.get("clip_id") or ""): o for o in self._preview_offsets}
        for cl in self._project.clips:
            if (cl.is_audio or cl.is_silence) and cl.id in off_by_id:
                audio_cursor = float(off_by_id[cl.id]["timeline_end"])
            elif cl.is_narration_placeholder and cl.text.strip():
                dur_est = int(round(cl.duration(narration_wpm=self._project.narration_wpm)))
                markers.append((audio_cursor, f"Narration ~{dur_est}s"))
        c.narration_markers = markers

        if had_existing_preview and prev_zoom > 1.0 and prev_vis_dur > 0.0:
            c.zoom_level = max(1.0, min(c.max_zoom, c.duration / prev_vis_dur))
            c.scroll_offset = max(0.0, prev_scroll)
            c.clamp_scroll_offset()
            c.zoomChanged.emit()

        c.position = target_pos
        c.pixmap_dirty = True
        c.update()
        self.preview_timeline.update_scrollbar_range()
        self.preview_time_label.setText(
            f"{format_broadcast_runtime(target_pos)} / {format_broadcast_runtime(total_dur)}"
        )

        self.script_editor.set_preview_offsets(self._preview_offsets)
        self._pending_seek_ms = int(round(target_pos * 1000.0)) if target_pos > 0.0 else None
        self._pending_auto_play = bool(was_playing)

        self._reloading_preview = True
        try:
            self._player.stop()
            self._player.setSource(QUrl.fromLocalFile(wav_path))
        finally:
            self._reloading_preview = False

        self.preview_play_btn.setEnabled(True)
        self.preview_stop_btn.setEnabled(True)
        self.audition_edit_btn.setEnabled(True)
        self.split_clip_btn.setEnabled(bool(self._preview_offsets) and bool(self._sb_prefs.get("sb_enable_split_delete", True)))
        self.delete_clip_btn.setEnabled(
            bool(self._selected_timeline_clip_id) and bool(self._sb_prefs.get("sb_enable_split_delete", True))
        )
        self.ctx_play_clip_btn.setEnabled(bool(self._active_clip_id))
        self._set_loading_indicator(False, "Preview ready")

        if self._player.mediaStatus() in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            self._on_preview_media_status_changed(self._player.mediaStatus())
        elif was_playing and self._pending_seek_ms is None:
            self._player.play()

    def _on_preview_media_status_changed(self, status) -> None:
        if status not in (
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferedMedia,
        ):
            return
        if self._pending_seek_ms is None and not self._pending_auto_play:
            return
        target_ms = self._pending_seek_ms
        auto_play = self._pending_auto_play
        self._pending_seek_ms = None
        self._pending_auto_play = False
        if target_ms is not None and target_ms > 0:
            dur_ms = int(self._player.duration() or 0)
            if dur_ms > 0:
                target_ms = min(target_ms, dur_ms)
            self._player.setPosition(target_ms)
        if auto_play:
            self._player.play()

    def _on_preview_render_failed(self, token: int, error_msg: str) -> None:
        if token != self._render_token:
            return
        self._render_worker = None
        self._set_loading_indicator(False, f"Preview error: {error_msg[:80]}")

    def toggle_preview_playback(self) -> None:
        if not self._can_play_preview():
            return
        if self._use_streaming and self._stream_player.is_available():
            if self._stream_player.is_playing():
                self._stream_player.pause()
            else:
                c = self.preview_timeline.canvas
                start_s = None
                stop_s = None
                if c.selection_start is not None and c.selection_end is not None:
                    s, e = min(c.selection_start, c.selection_end), max(c.selection_start, c.selection_end)
                    if e > s + 0.02:
                        start_s, stop_s = float(s), float(e)
                self._player.stop()
                self._stream_player.play(start_sec=start_s, stop_at_sec=stop_s)
            return

        if not self._preview_wav_path:
            return
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
        else:
            self._stream_player.stop()
            c = self.preview_timeline.canvas
            if c.selection_start is not None and c.selection_end is not None:
                s, e = min(c.selection_start, c.selection_end), max(c.selection_start, c.selection_end)
                if e > s + 0.02:
                    self._clip_stop_at_ms = int(e * 1000.0)
                    self._player.setPosition(int(s * 1000.0))
            self._player.play()

    def pause_preview_playback(self) -> None:
        if self._use_streaming and self._stream_player.is_available():
            if self._stream_player.is_playing():
                self._stream_player.pause()
        elif self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()

    def seek_preview_relative(self, delta_sec: float) -> None:
        if self._use_streaming and self._stream_player.is_available():
            cur_sec = float(self._stream_player.position()) / 1000.0
            dur_sec = float(self._stream_player.duration()) / 1000.0
            new_sec = max(0.0, min(dur_sec, cur_sec + float(delta_sec)))
            self._stream_player.setPosition(int(round(new_sec * 1000.0)))
        elif self._preview_wav_path:
            dur_ms = max(0, int(self._player.duration() or 0))
            new_ms = max(0, min(dur_ms, int(self._player.position()) + int(float(delta_sec) * 1000.0)))
            self._player.setPosition(new_ms)

    def stop_preview_playback(self) -> None:
        self._stream_player.stop()
        self._player.stop()

    def _on_stream_fallback_requested(self, reason: str) -> None:
        self._use_streaming = False
        self._stream_player.cleanup()
        self.preview_status_label.setText("Switching to stitched WAV preview...")
        if not self._preview_wav_path and self._preview_offsets:
            self.schedule_preview_render(delay_ms=0)

    def _on_stream_state_changed(self, is_playing: bool) -> None:
        self.preview_play_btn.setText("Pause" if is_playing else "Play Preview")
        if not is_playing:
            self.script_editor.set_playing_clip_id(None)
            self.script_editor.highlight_playing_word(None, 0.0)

    def _on_stream_duration_changed(self, duration_ms: int) -> None:
        if not (self._use_streaming and self._stream_player.is_available()):
            return
        dur = max(0, int(duration_ms))
        pos = max(0, int(self._stream_player.position()))
        self.preview_time_label.setText(
            f"{format_broadcast_runtime(pos / 1000.0)} / {format_broadcast_runtime(dur / 1000.0)}"
        )

    def _on_stream_position_changed(self, position_ms: int) -> None:
        if not (self._use_streaming and self._stream_player.is_available()):
            return
        self._sync_ui_to_playback_position(position_ms, self._stream_player.duration())

    def _on_preview_state_changed(self, state) -> None:
        if self._use_streaming and self._stream_player.is_available():
            return
        is_playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.preview_play_btn.setText("Pause" if is_playing else "Play Preview")
        if not is_playing:
            self._clip_stop_at_ms = None
            self.script_editor.set_playing_clip_id(None)
            self.script_editor.highlight_playing_word(None, 0.0)

    def _on_preview_duration_changed(self, duration_ms: int) -> None:
        if self._use_streaming and self._stream_player.is_available():
            return
        dur = max(0, int(duration_ms))
        pos = int(self._pending_seek_ms) if self._pending_seek_ms is not None else max(0, int(self._player.position()))
        self.preview_time_label.setText(
            f"{format_broadcast_runtime(pos / 1000.0)} / {format_broadcast_runtime(dur / 1000.0)}"
        )

    def _on_preview_position_changed(self, position_ms: int) -> None:
        if self._use_streaming and self._stream_player.is_available():
            return
        if self._reloading_preview:
            return
        if self._pending_seek_ms is not None and self._pending_seek_ms > 0 and position_ms == 0:
            return
        if self._clip_stop_at_ms is not None and position_ms >= self._clip_stop_at_ms:
            self._clip_stop_at_ms = None
            self._player.pause()
        self._sync_ui_to_playback_position(position_ms, max(0, int(self._player.duration())))

    def _sync_ui_to_playback_position(self, position_ms: int, duration_ms: int) -> None:
        pos_sec = position_ms / 1000.0
        self.preview_timeline.canvas.set_position(pos_sec)
        dur = max(0, int(duration_ms))
        self.preview_time_label.setText(
            f"{format_broadcast_runtime(pos_sec)} / {format_broadcast_runtime(dur / 1000.0)}"
        )
        active_id = None
        source_sec = 0.0
        for off in self._preview_offsets:
            tl_s = float(off.get("timeline_start", 0.0))
            tl_e = float(off.get("timeline_end", 0.0))
            if tl_s <= pos_sec <= tl_e:
                active_id = str(off.get("clip_id") or "")
                eff_s = self.script_editor._clip_eff_start_map.get(active_id)
                if eff_s is None:
                    eff_s = next((c.effective_start for c in self._project.clips if c.id == active_id), 0.0)
                source_sec = eff_s + (pos_sec - tl_s)
                break
        is_playing_now = (
            self._stream_player.is_playing()
            if (self._use_streaming and self._stream_player.is_available())
            else (self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState)
        )
        self.script_editor.set_playing_clip_id(active_id if is_playing_now else None)
        self.script_editor.highlight_playing_word(active_id, source_sec, auto_scroll=is_playing_now)
