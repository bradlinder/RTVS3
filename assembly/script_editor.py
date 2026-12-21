"""assembly/script_editor.py — Descript-Style Single-Document Word-Processor Editor.

Provides `StoryScriptDocumentEdit(QTextEdit)`: a single continuous Word-doc
canvas with clean, un-highlighted prose and Standard-Window-style inline
painted `[timestamp] Speaker` headers above each paragraph.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QKeySequence,
    QPainter,
    QPen,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QTextEdit, QWidget

from core_utils import format_time, get_active_theme_mode
from speaker_palette import SpeakerColorAssigner
from spellcheck_helper import OfflineSpellChecker, SpellIssue, ignore_word_for_session
from spellcheck_widgets import (
    SpellCheckHighlighter,
    add_word_to_glossary,
    register_spellcheck_refresh_hook,
)
from ui_window_helpers import get_adaptive_ibeam_cursor
from .clipboard import (
    RTVS_CLIP_MIME_TYPE,
    format_clips_as_plain_text,
    format_clips_for_clipboard,
    parse_clipboard_content,
    serialize_clips_payload,
)
from .model import (
    DEFAULT_NARRATION_WPM,
    DEFAULT_SILENCE_DURATION,
    MIN_SILENCE_DURATION,
    SILENCE_DURATION_PRESETS,
    TRACK_ROLE_INTERVIEW,
    TRACK_ROLE_NARRATION,
    TRACK_ROLE_NAT_SOUND,
    VALID_TRACK_ROLES,
    AssemblyClip,
)
from .cut_pause_ops import (
    DEFAULT_LONG_PAUSE_TARGET_SEC,
    DEFAULT_LONG_PAUSE_THRESHOLD_SEC,
    capture_hidden_soft_cut_anchors,
    compute_auto_paragraph_break_indices,
    detect_long_pauses_in_clip,
    reinterleave_hidden_soft_cuts,
)
from .preferences import parse_silence_duration_input
from .script_ergonomics import (
    DEFAULT_FONT_SCALE_PCT,
    clamp_font_scale_pct,
    collect_story_builder_allowlist_words,
    font_pt_for_scale,
)
from .script_formatting import (
    HIGHLIGHT_PALETTE,
    VALID_HIGHLIGHT_COLORS,
    normalize_format_spans,
    sanitize_highlight_name,
    split_text_into_styled_runs,
)
from .silence_ops import (
    capture_hidden_silence_anchors,
    format_silence_duration,
    format_silence_marker,
    reinterleave_hidden_silences,
)
from .trim_engine import correct_clip_word_span, ensure_clip_words, reconcile_runs_to_clips

try:
    _ = QTextFormat.Property.UserProperty + 0
    _USER_PROP_BASE = QTextFormat.Property.UserProperty
except TypeError:
    _USER_PROP_BASE = 0x100000

PROP_IS_AUDIO = _USER_PROP_BASE + 101
PROP_CLIP_ID = _USER_PROP_BASE + 102
PROP_WORD_IDX = _USER_PROP_BASE + 103
PROP_WORD_START = _USER_PROP_BASE + 104
PROP_WORD_END = _USER_PROP_BASE + 105
PROP_IS_SILENCE = _USER_PROP_BASE + 106
PROP_SILENCE_DUR = _USER_PROP_BASE + 107
PROP_IS_SOFT_CUT = _USER_PROP_BASE + 108
PROP_IS_PAUSE_BADGE = _USER_PROP_BASE + 109
PROP_PAUSE_START = _USER_PROP_BASE + 110
PROP_PAUSE_END = _USER_PROP_BASE + 111
PROP_AUTO_PARA_BREAK = _USER_PROP_BASE + 112
PROP_HIGHLIGHT_NAME = _USER_PROP_BASE + 113
PROP_MANUAL_PARA_BREAK = _USER_PROP_BASE + 114
PROP_IS_SECTION = _USER_PROP_BASE + 115

_ROLE_ACCENT_COLORS: Dict[str, QColor] = {
    TRACK_ROLE_INTERVIEW: QColor("#58a6ff"),
    TRACK_ROLE_NARRATION: QColor("#7ee787"),
    TRACK_ROLE_NAT_SOUND: QColor("#E5A04B"),
}

_HEADER_TOP_MARGIN = 28.0


def _fmt_ts(seconds: float, *, include_millis: bool = False) -> str:
    return format_time(seconds, include_millis=include_millis)


def format_narration_estimate(seconds: float) -> str:
    """Format an estimated narration duration as a compact human-readable badge (e.g. '~14s', '~1:25')."""
    sec = max(0.0, float(seconds or 0.0))
    if sec <= 0.0:
        return "~0s"
    total_int = max(1, int(round(sec)))
    if total_int < 60:
        return f"~{total_int}s"
    mins, rem = divmod(total_int, 60)
    return f"~{mins}:{rem:02d}"


def _narration_text_color(theme_mode: str) -> QColor:
    """Return a theme-aware, WCAG-readable foreground color for unrecorded narration text."""
    if theme_mode == "light":
        return QColor("#14532d")
    if theme_mode == "high_contrast":
        return QColor("#7ee787")
    return QColor("#c7f5d9")


def _plain_narration_format(clip_id: str = "") -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setProperty(PROP_IS_AUDIO, False)
    fmt.setForeground(_narration_text_color(get_active_theme_mode("dark")))
    if clip_id:
        fmt.setProperty(PROP_CLIP_ID, str(clip_id))
    return fmt


def _apply_emphasis_to_char_format(
    fmt: QTextCharFormat,
    *,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    highlight: str = "",
) -> QTextCharFormat:
    if bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if italic:
        fmt.setFontItalic(True)
    if underline:
        fmt.setFontUnderline(True)
    hl = sanitize_highlight_name(highlight)
    if hl:
        fmt.setProperty(PROP_HIGHLIGHT_NAME, hl)
        theme_mode = get_active_theme_mode("dark")
        hex_col = HIGHLIGHT_PALETTE[hl]["ui_light"] if theme_mode == "light" else HIGHLIGHT_PALETTE[hl]["ui_dark"]
        fmt.setBackground(QColor(hex_col))
    return fmt


def _audio_word_format(
    clip_id: str,
    word_idx: int,
    word_start: float,
    word_end: float,
    *,
    manual_paragraph_break: bool = False,
) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setProperty(PROP_IS_AUDIO, True)
    fmt.setProperty(PROP_CLIP_ID, str(clip_id))
    fmt.setProperty(PROP_WORD_IDX, int(word_idx))
    fmt.setProperty(PROP_WORD_START, float(word_start))
    fmt.setProperty(PROP_WORD_END, float(word_end))
    if manual_paragraph_break:
        fmt.setProperty(PROP_MANUAL_PARA_BREAK, True)
    return fmt


def _header_block_format() -> QTextBlockFormat:
    bf = QTextBlockFormat()
    bf.setTopMargin(_HEADER_TOP_MARGIN)
    bf.setBottomMargin(4.0)
    return bf


def _continuation_block_format() -> QTextBlockFormat:
    bf = QTextBlockFormat()
    bf.setTopMargin(6.0)
    bf.setBottomMargin(4.0)
    return bf


def _auto_paragraph_block_format(show_timestamps: bool = True) -> QTextBlockFormat:
    bf = _continuation_block_format()
    bf.setTopMargin(_HEADER_TOP_MARGIN if show_timestamps else 12.0)
    bf.setProperty(PROP_AUTO_PARA_BREAK, True)
    return bf


def _load_standard_paragraph_settings() -> Tuple[int, float]:
    """Read Standard Window's paragraph-break thresholds from QSettings (with safe defaults)."""
    min_words = 65
    sil_thresh = 3.0
    try:
        from prs_shared import INTERNAL_APP_ID, MIN_WORDS_PER_PARAGRAPH

        min_words = int(MIN_WORDS_PER_PARAGRAPH)
        s = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        mw = s.value("min_words_per_paragraph", min_words)
        if mw is not None:
            min_words = max(10, int(mw))
        st = s.value("silence_threshold", sil_thresh)
        if st is not None:
            sil_thresh = max(0.5, float(st))
    except Exception:
        pass
    return (min_words, sil_thresh)


def _silence_marker_format(clip_id: str, duration_sec: float) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setProperty(PROP_IS_AUDIO, False)
    fmt.setProperty(PROP_IS_SILENCE, True)
    fmt.setProperty(PROP_CLIP_ID, str(clip_id))
    fmt.setProperty(PROP_SILENCE_DUR, float(max(MIN_SILENCE_DURATION, duration_sec)))
    theme_mode = get_active_theme_mode("dark")
    if theme_mode == "high_contrast":
        fmt.setForeground(QColor("#ffff00"))
    elif theme_mode == "light":
        fmt.setForeground(QColor("#64748b"))
    else:
        fmt.setForeground(QColor("#94a3b8"))
    fmt.setFontItalic(True)
    return fmt


def _silence_block_format() -> QTextBlockFormat:
    bf = QTextBlockFormat()
    bf.setTopMargin(6.0)
    bf.setBottomMargin(4.0)
    return bf


def _section_divider_format(clip_id: str) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setProperty(PROP_IS_AUDIO, False)
    fmt.setProperty(PROP_IS_SECTION, True)
    fmt.setProperty(PROP_CLIP_ID, str(clip_id))
    theme_mode = get_active_theme_mode("dark")
    if theme_mode == "high_contrast":
        fmt.setForeground(QColor("#00ffff"))
    elif theme_mode == "light":
        fmt.setForeground(QColor("#0369a1"))
    else:
        fmt.setForeground(QColor("#38bdf8"))
    fmt.setFontWeight(QFont.Weight.Bold)
    return fmt


def _section_block_format() -> QTextBlockFormat:
    bf = QTextBlockFormat()
    bf.setTopMargin(16.0)
    bf.setBottomMargin(6.0)
    return bf


def _soft_cut_word_format(
    clip_id: str,
    word_idx: int,
    word_start: float,
    word_end: float,
) -> QTextCharFormat:
    fmt = _audio_word_format(clip_id, word_idx, word_start, word_end)
    fmt.setProperty(PROP_IS_SOFT_CUT, True)
    fmt.setFontStrikeOut(True)
    theme_mode = get_active_theme_mode("dark")
    if theme_mode == "high_contrast":
        fmt.setForeground(QColor("#b0b0b0"))
    elif theme_mode == "light":
        fmt.setForeground(QColor("#94a3b8"))
    else:
        fmt.setForeground(QColor("#64748b"))
    return fmt


def _pause_badge_format(clip_id: str, gap_start: float, gap_end: float) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setProperty(PROP_IS_AUDIO, False)
    fmt.setProperty(PROP_IS_PAUSE_BADGE, True)
    fmt.setProperty(PROP_CLIP_ID, str(clip_id))
    fmt.setProperty(PROP_PAUSE_START, float(gap_start))
    fmt.setProperty(PROP_PAUSE_END, float(gap_end))
    theme_mode = get_active_theme_mode("dark")
    if theme_mode == "high_contrast":
        fmt.setForeground(QColor("#ffff00"))
    elif theme_mode == "light":
        fmt.setForeground(QColor("#b45309"))
    else:
        fmt.setForeground(QColor("#f59e0b"))
    fmt.setFontWeight(QFont.Weight.DemiBold)
    fmt.setFontPointSize(9.5)
    return fmt


class StoryScriptSpellHighlighter(SpellCheckHighlighter):
    """Offline spellcheck highlighter that skips soft-cut, silence, and pause-badge spans."""

    def highlightBlock(self, text: str) -> None:
        if not text or self.spellchecker is None:
            return
        skip_ranges: List[Tuple[int, int]] = []
        try:
            block = self.currentBlock()
            if block is not None and block.isValid():
                blk_pos = block.position()
                it = block.begin()
                while not it.atEnd():
                    frag = it.fragment()
                    if frag.isValid():
                        cf = frag.charFormat()
                        if (
                            bool(cf.property(PROP_IS_SOFT_CUT))
                            or bool(cf.property(PROP_IS_SILENCE))
                            or bool(cf.property(PROP_IS_PAUSE_BADGE))
                        ):
                            rel_s = max(0, frag.position() - blk_pos)
                            skip_ranges.append((rel_s, rel_s + frag.length()))
                    it += 1
        except Exception:
            skip_ranges = []

        for issue in self.spellchecker.find_misspelled_spans(text):
            if any(issue.start < rs_e and issue.end > rs_s for rs_s, rs_e in skip_ranges):
                continue
            length = max(0, issue.end - issue.start)
            if length > 0:
                self.setFormat(issue.start, length, self._format)


class StoryScriptDocumentEdit(QTextEdit):
    """Single-document Word-processor editor with inline painted [timestamp] Speaker headers."""

    document_reconciled = Signal(list)
    active_clip_changed = Signal(dict)
    open_source_requested = Signal(str, float)
    gutter_clip_clicked = Signal(str, float)
    word_clicked = Signal(float)
    undo_requested = Signal()
    redo_requested = Signal()
    speaker_relabel_requested = Signal(str, str, str)
    clip_role_change_requested = Signal(str, str)
    clip_play_requested = Signal(str)
    clip_trim_requested = Signal(str)
    silence_clips_committed = Signal(list, str)
    toggle_silence_markers_requested = Signal(bool)
    toggle_deleted_cuts_requested = Signal(bool)
    toggle_long_pauses_requested = Signal(bool)
    restore_soft_cut_requested = Signal(str)
    purge_soft_cut_requested = Signal(str)
    pause_trim_requested = Signal(str, float, float)
    shorten_all_pauses_requested = Signal()
    add_comment_requested = Signal()
    clip_move_requested = Signal(str, int)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._clip_meta: Dict[str, Dict[str, Any]] = {}
        self._reconciling = False
        self._show_source_times = False
        self._show_source_file_names: bool = False
        self._copy_deleted_cuts_mode: str = "omit"
        self._copy_timestamp_mode: str = "follow_view"
        self._show_silence_markers: bool = True
        self._show_deleted_cuts: bool = False
        self._show_long_pauses: bool = True
        self._long_pause_threshold_sec: float = DEFAULT_LONG_PAUSE_THRESHOLD_SEC
        self._long_pause_target_sec: float = DEFAULT_LONG_PAUSE_TARGET_SEC
        self._default_silence_sec: float = DEFAULT_SILENCE_DURATION
        self._delete_replace_with_silence: bool = False
        self._hidden_silence_anchors: List[Dict[str, Any]] = []
        self._hidden_soft_cut_anchors: List[Dict[str, Any]] = []
        self._playing_clip_id: Optional[str] = None
        self._preview_offset_map: Dict[str, tuple[float, float]] = {}
        self._clip_eff_start_map: Dict[str, float] = {}
        self._header_entries: Dict[int, Dict[str, Any]] = {}
        self._narration_block_nums: set[int] = set()
        self._block_to_nar_header: Dict[int, int] = {}
        self._hovered_speaker_block: Optional[int] = None
        self._speaker_color_assigner = SpeakerColorAssigner()
        self._playing_word_sel: Optional[QTextEdit.ExtraSelection] = None
        self._waveform_mirror_sels: List[QTextEdit.ExtraSelection] = []
        self._reorder_drag_sels: List[QTextEdit.ExtraSelection] = []
        self._reorder_drop_preview: Optional[Dict[str, Any]] = None
        self._search_sels: List[QTextEdit.ExtraSelection] = []
        self._search_matches: List[Tuple[int, int]] = []
        self._search_index: int = -1
        self._narration_wpm: float = DEFAULT_NARRATION_WPM
        self._follow_playhead: bool = True
        self._font_scale_pct: int = DEFAULT_FONT_SCALE_PCT
        self._spell_main_window: Any = None
        self._spellchecker: Optional[OfflineSpellChecker] = None
        self._spell_highlighter: Optional[StoryScriptSpellHighlighter] = None
        self._para_min_words: Optional[int] = None
        self._para_silence_threshold: Optional[float] = None
        self._para_language: Optional[str] = None

        self.setAcceptRichText(False)
        self.viewport().setMouseTracking(True)
        self.viewport().setCursor(get_adaptive_ibeam_cursor())
        self.setFont(QFont("Segoe UI", font_pt_for_scale(self._font_scale_pct)))
        self.setStyleSheet("QTextEdit { padding: 4px 12px; line-height: 1.5; }")
        self.setPlaceholderText(
            "Type your narration script here, or copy quotes from another window and press Ctrl+V..."
        )
        self._apply_root_frame_margins()
        self._init_spellchecker()

        self.document().contentsChanged.connect(self._on_contents_changed)
        self.cursorPositionChanged.connect(self._on_cursor_position_changed)
        self.verticalScrollBar().valueChanged.connect(lambda _v: self.viewport().update())

    def _apply_root_frame_margins(self) -> None:
        rf = self.document().rootFrame()
        ff = rf.frameFormat()
        ff.setTopMargin(32.0)
        ff.setLeftMargin(16.0)
        ff.setRightMargin(16.0)
        ff.setBottomMargin(20.0)
        rf.setFrameFormat(ff)

    @property
    def _gutter_entries(self) -> Dict[int, Dict[str, Any]]:
        """Backward-compatible alias for tests inspecting header entries."""
        return self._header_entries

    # ------------------------------------------------------------------
    # Inline Painted Headers & Click-to-Seek
    # ------------------------------------------------------------------
    def set_paragraph_rules(
        self,
        *,
        min_words: Optional[int] = None,
        silence_threshold: Optional[float] = None,
        language: Optional[str] = None,
    ) -> None:
        """Configure live/project paragraph-break thresholds and language to match Standard View."""
        self._para_min_words = max(10, int(min_words)) if min_words is not None else None
        self._para_silence_threshold = max(0.5, float(silence_threshold)) if silence_threshold is not None else None
        lang_clean = str(language).strip() if language is not None else ""
        self._para_language = lang_clean if lang_clean else None

    def _resolve_paragraph_settings(self) -> Tuple[int, float, Optional[str]]:
        """Resolve effective (min_words, silence_threshold, language) preferring project/window over QSettings."""
        q_min_words, q_sil_thresh = _load_standard_paragraph_settings()
        win = self._spell_main_window
        if win is None:
            try:
                win = self.window()
            except Exception:
                win = None

        min_words = self._para_min_words
        if min_words is None and win is not None:
            raw_mw = getattr(win, "min_words_per_paragraph", None)
            if raw_mw is not None:
                try:
                    min_words = max(10, int(raw_mw))
                except (TypeError, ValueError):
                    min_words = None
        if min_words is None:
            min_words = q_min_words

        sil_thresh = self._para_silence_threshold
        if sil_thresh is None and win is not None:
            raw_st = getattr(win, "silence_threshold", None)
            if raw_st is not None:
                try:
                    sil_thresh = max(0.5, float(raw_st))
                except (TypeError, ValueError):
                    sil_thresh = None
        if sil_thresh is None:
            sil_thresh = q_sil_thresh

        lang = self._para_language
        if lang is None and win is not None:
            raw_lang = getattr(win, "language", None)
            if raw_lang:
                lang = str(raw_lang).strip() or None
        return (min_words, sil_thresh, lang)

    def _resolve_display_flags(self) -> Tuple[bool, bool, bool, bool]:
        """Resolve Standard View transcript display flags (timestamps, millis, speaker labels, colorize)."""
        import time as _t_df
        now_m = _t_df.monotonic()
        cached_qs = getattr(self, "_cached_qsettings_display_flags", None)
        if cached_qs is not None and (now_m - cached_qs[0]) < 1.0:
            show_ts, show_ms, show_spk, colorize_spk = cached_qs[1]
        else:
            show_ts = True
            show_ms = False
            show_spk = True
            colorize_spk = True
            try:
                from prs_shared import INTERNAL_APP_ID

                s = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                show_ts = str(s.value("show_timestamps", "true")).lower() in {"1", "true", "yes"}
                show_ms = str(s.value("show_milliseconds", "false")).lower() in {"1", "true", "yes"}
                show_spk = str(s.value("show_speaker_labels", "true")).lower() in {"1", "true", "yes"}
                colorize_spk = str(s.value("colorize_speaker_labels", "true")).lower() in {"1", "true", "yes"}
            except Exception:
                pass
            self._cached_qsettings_display_flags = (now_m, (show_ts, show_ms, show_spk, colorize_spk))

        win = None
        if hasattr(self, "window"):
            try:
                win = self.window()
            except Exception:
                win = None
        if win is not None:
            if hasattr(win, "show_timestamps"):
                show_ts = bool(getattr(win, "show_timestamps"))
            if hasattr(win, "show_milliseconds"):
                show_ms = bool(getattr(win, "show_milliseconds"))
            if hasattr(win, "show_speaker_labels"):
                show_spk = bool(getattr(win, "show_speaker_labels"))
            if hasattr(win, "colorize_speaker_labels"):
                colorize_spk = bool(getattr(win, "colorize_speaker_labels"))
        return (show_ts, show_ms, show_spk, colorize_spk)

    def set_show_source_times(self, enabled: bool) -> None:
        self._show_source_times = bool(enabled)
        self._rebuild_header_entries(self.reconcile_to_clips())
        self.viewport().update()

    def set_show_source_file_names(self, enabled: bool) -> None:
        self._show_source_file_names = bool(enabled)
        self.viewport().update()

    def set_clipboard_preferences(
        self,
        *,
        copy_deleted_cuts_mode: Optional[str] = None,
        copy_timestamp_mode: Optional[str] = None,
    ) -> None:
        if copy_deleted_cuts_mode is not None:
            self._copy_deleted_cuts_mode = str(copy_deleted_cuts_mode or "omit").strip().lower()
        if copy_timestamp_mode is not None:
            self._copy_timestamp_mode = str(copy_timestamp_mode or "follow_view").strip().lower()

    @staticmethod
    def count_distinct_source_files(clips: Sequence[AssemblyClip]) -> int:
        """Count distinct audio source files referenced by active (non-soft-cut) clips."""
        seen: set[str] = set()
        for c in (clips or []):
            if c.is_audio and not bool(getattr(c, "is_soft_cut", False)):
                raw = str(c.source_audio_abs or c.source_audio or "").strip()
                if raw:
                    seen.add(raw.replace("\\", "/").lower())
        return len(seen)

    def set_silence_preferences(
        self,
        *,
        default_silence_sec: Optional[float] = None,
        delete_replace_with_silence: Optional[bool] = None,
    ) -> None:
        if default_silence_sec is not None:
            self._default_silence_sec = round(max(MIN_SILENCE_DURATION, min(10.0, float(default_silence_sec))), 3)
        if delete_replace_with_silence is not None:
            self._delete_replace_with_silence = bool(delete_replace_with_silence)

    def set_show_silence_markers(self, enabled: bool) -> None:
        flag = bool(enabled)
        if flag == self._show_silence_markers:
            return
        cur_clips = self.reconcile_to_clips()
        self._show_silence_markers = flag
        self.load_clips(cur_clips, preserve_cursor_scroll=True)

    def set_show_deleted_cuts(self, enabled: bool) -> None:
        flag = bool(enabled)
        if flag == self._show_deleted_cuts:
            return
        cur_clips = self.reconcile_to_clips()
        self._show_deleted_cuts = flag
        self.load_clips(cur_clips, preserve_cursor_scroll=True)

    def set_show_long_pauses(self, enabled: bool) -> None:
        flag = bool(enabled)
        if flag == self._show_long_pauses:
            return
        cur_clips = self.reconcile_to_clips()
        self._show_long_pauses = flag
        self.load_clips(cur_clips, preserve_cursor_scroll=True)

    def set_long_pause_preferences(
        self,
        *,
        threshold_sec: Optional[float] = None,
        target_sec: Optional[float] = None,
    ) -> None:
        changed = False
        if threshold_sec is not None:
            new_t = round(max(0.3, min(10.0, float(threshold_sec))), 3)
            if abs(new_t - self._long_pause_threshold_sec) > 1e-4:
                self._long_pause_threshold_sec = new_t
                changed = True
        if target_sec is not None:
            self._long_pause_target_sec = round(max(0.1, min(2.0, float(target_sec))), 3)
        if changed and self._show_long_pauses:
            cur_clips = self.reconcile_to_clips()
            self.load_clips(cur_clips, preserve_cursor_scroll=True)

    def set_narration_wpm(self, wpm: float) -> None:
        self._narration_wpm = max(30.0, float(wpm or DEFAULT_NARRATION_WPM))
        self._rebuild_header_entries(self.reconcile_to_clips())
        self.viewport().update()

    def set_follow_playhead(self, enabled: bool) -> None:
        self._follow_playhead = bool(enabled)

    def set_font_scale_pct(self, scale_pct: int) -> int:
        pct = clamp_font_scale_pct(scale_pct)
        self._font_scale_pct = pct
        f = self.font()
        f.setPointSize(font_pt_for_scale(pct))
        self.setFont(f)
        self.viewport().update()
        return pct

    def get_font_scale_pct(self) -> int:
        return int(self._font_scale_pct)

    def _init_spellchecker(self) -> None:
        try:
            self._spellchecker = OfflineSpellChecker(main_window=self._spell_main_window)
            self._spell_highlighter = StoryScriptSpellHighlighter(self.document(), self._spellchecker)
            register_spellcheck_refresh_hook(self.refresh_spellcheck)
        except Exception:
            self._spellchecker = None
            self._spell_highlighter = None

    def refresh_spellcheck(
        self,
        main_window: Any = None,
        clips: Optional[Sequence[AssemblyClip]] = None,
        added_word: Optional[str] = None,
    ) -> None:
        if main_window is not None:
            self._spell_main_window = main_window
        if self._spellchecker is None:
            return
        win = self._spell_main_window
        if win is None:
            try:
                win = self.window()
            except Exception:
                win = None
        if win is not None:
            self._spellchecker.refresh_from_window(win)
        extra_speakers: List[str] = [
            str(m.get("speaker") or "")
            for m in self._clip_meta.values()
            if isinstance(m, dict) and m.get("speaker")
        ]
        allow_words = collect_story_builder_allowlist_words(clips=clips, extra_speakers=extra_speakers)
        if allow_words:
            self._spellchecker.add_words(allow_words)
        if added_word:
            self._spellchecker.add_words([added_word])
        if self._spell_highlighter is not None:
            prev_rec = self._reconciling
            self._reconciling = True
            try:
                self._spell_highlighter.refresh_format()
                self._spell_highlighter.rehighlight()
            except RuntimeError:
                pass
            finally:
                self._reconciling = prev_rec

    def _is_non_editable_marker_pos(self, pos: int) -> bool:
        cf = self._char_format_at(pos)
        if cf is None:
            return False
        return bool(
            cf.property(PROP_IS_SOFT_CUT)
            or cf.property(PROP_IS_SILENCE)
            or cf.property(PROP_IS_PAUSE_BADGE)
        )

    def _replace_spell_issue(self, block_pos: int, issue: SpellIssue, replacement: str) -> None:
        abs_start = int(block_pos) + int(issue.start)
        abs_end = int(block_pos) + int(issue.end)
        orig_fmt = self._char_format_at(abs_start)
        cur = QTextCursor(self.document())
        cur.beginEditBlock()
        cur.setPosition(abs_start)
        cur.setPosition(abs_end, QTextCursor.MoveMode.KeepAnchor)
        if orig_fmt is not None:
            cur.insertText(replacement, orig_fmt)
        else:
            cur.insertText(replacement)
        cur.endEditBlock()
        self.setTextCursor(cur)

    def active_search_match_index(self) -> int:
        return int(self._search_index)

    def set_preview_offsets(self, offsets: Sequence[Dict[str, Any]]) -> None:
        self._preview_offset_map = {
            str(o["clip_id"]): (float(o["timeline_start"]), float(o["timeline_end"]))
            for o in (offsets or [])
            if isinstance(o, dict) and o.get("clip_id")
        }
        for entry in self._header_entries.values():
            cid = entry.get("clip_id")
            if cid in self._preview_offset_map:
                word_off = float(entry.get("clip_word_offset", 0.0) or 0.0)
                entry["preview_start"] = self._preview_offset_map[cid][0] + word_off
            else:
                entry["preview_start"] = None
        self.viewport().update()

    def set_playing_clip_id(self, clip_id: Optional[str]) -> None:
        if self._playing_clip_id == clip_id:
            return
        self._playing_clip_id = clip_id
        self.viewport().update()

    def _refresh_extra_selections(self) -> None:
        sels: List[QTextEdit.ExtraSelection] = list(self._search_sels)
        if self._waveform_mirror_sels:
            sels.extend(self._waveform_mirror_sels)
        if self._reorder_drag_sels:
            sels.extend(self._reorder_drag_sels)
        if self._playing_word_sel is not None:
            sels.append(self._playing_word_sel)
        self.setExtraSelections(sels)

    def set_reorder_drop_preview(
        self,
        src_clip_id: Optional[str],
        anchor_clip_id: Optional[str],
        *,
        place_after: bool = False,
        src_label: str = "",
        is_noop: bool = False,
        auto_scroll: bool = True,
    ) -> bool:
        """Show or clear a paint-only reorder drop preview (dimmed source + horizontal seam bar)."""
        src_cid = str(src_clip_id or "")
        if not src_cid:
            changed = bool(self._reorder_drag_sels or self._reorder_drop_preview is not None)
            self._reorder_drag_sels = []
            self._reorder_drop_preview = None
            if changed:
                self._refresh_extra_selections()
                self.viewport().update()
            return False

        anchor_cid = str(anchor_clip_id or "")
        doc = self.document()
        src_start: Optional[int] = None
        src_end: Optional[int] = None
        anchor_blk_num: Optional[int] = None

        block = doc.begin()
        while block.isValid():
            blk_num = block.blockNumber()
            hdr = self._header_entries.get(blk_num)
            blk_cids = set()
            if hdr is not None and hdr.get("clip_id"):
                blk_cids.add(str(hdr["clip_id"]))
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    cid_f = str(frag.charFormat().property(PROP_CLIP_ID) or "")
                    if cid_f:
                        blk_cids.add(cid_f)
                        if cid_f == src_cid:
                            fp0 = frag.position()
                            fp1 = fp0 + frag.length()
                            src_start = fp0 if src_start is None else min(src_start, fp0)
                            src_end = fp1 if src_end is None else max(src_end, fp1)
                it += 1
            if anchor_cid and anchor_cid in blk_cids:
                if place_after:
                    anchor_blk_num = blk_num
                elif anchor_blk_num is None:
                    anchor_blk_num = blk_num
            block = block.next()

        new_sels: List[QTextEdit.ExtraSelection] = []
        if src_start is not None and src_end is not None and src_end > src_start:
            sel = QTextEdit.ExtraSelection()
            c = QTextCursor(doc)
            c.setPosition(src_start)
            c.setPosition(src_end, QTextCursor.MoveMode.KeepAnchor)
            sel.cursor = c
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(88, 166, 255, 42))
            fmt.setForeground(QColor("#94a3b8"))
            sel.format = fmt
            new_sels.append(sel)

        self._reorder_drag_sels = new_sels
        if anchor_blk_num is not None:
            clean_lbl = str(src_label or "").strip()
            pill_text = (
                "Current position"
                if is_noop
                else (f"Move {clean_lbl} here" if clean_lbl else "Drop clip here")
            )
            self._reorder_drop_preview = {
                "block_num": int(anchor_blk_num),
                "edge": "after" if place_after else "before",
                "label": pill_text,
                "is_noop": bool(is_noop),
            }
            if auto_scroll:
                t_blk = doc.findBlockByNumber(int(anchor_blk_num))
                if t_blk.isValid():
                    layout = doc.documentLayout()
                    sb = self.verticalScrollBar()
                    if layout is not None and sb is not None:
                        rect = layout.blockBoundingRect(t_blk)
                        y_target = rect.bottom() if place_after else max(0.0, rect.top() - _HEADER_TOP_MARGIN)
                        vp_h = float(self.viewport().height())
                        cur_top = float(sb.value())
                        if y_target < cur_top + 16.0 or y_target > cur_top + max(32.0, vp_h - 24.0):
                            sb.setValue(max(sb.minimum(), min(sb.maximum(), int(y_target - vp_h * 0.35))))
        else:
            self._reorder_drop_preview = None

        self._refresh_extra_selections()
        self.viewport().update()
        return self._reorder_drop_preview is not None

    def selected_timeline_range(self) -> Optional[Tuple[float, float]]:
        """Map the currently selected audio words in the script editor to `(timeline_start, timeline_end)`."""
        cur = self.textCursor()
        if not cur.hasSelection() or not self._preview_offset_map:
            return None
        s_pos = cur.selectionStart()
        e_pos = cur.selectionEnd()
        if e_pos <= s_pos:
            return None

        min_tl: Optional[float] = None
        max_tl: Optional[float] = None
        doc = self.document()
        block = doc.findBlock(s_pos)
        while block.isValid() and block.position() < e_pos:
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    f_s = frag.position()
                    f_e = f_s + frag.length()
                    if f_e > s_pos and f_s < e_pos:
                        fmt = frag.charFormat()
                        if bool(fmt.property(PROP_IS_AUDIO)) and not bool(fmt.property(PROP_IS_SOFT_CUT)):
                            cid = str(fmt.property(PROP_CLIP_ID) or "")
                            if cid in self._preview_offset_map:
                                p_start, p_end = self._preview_offset_map[cid]
                                eff_start = self._clip_eff_start_map.get(
                                    cid, float(self._clip_meta.get(cid, {}).get("orig_start", 0.0))
                                )
                                ws = float(fmt.property(PROP_WORD_START) or eff_start)
                                we = float(fmt.property(PROP_WORD_END) or ws)
                                tl_s = max(p_start, min(p_end, p_start + max(0.0, ws - eff_start)))
                                tl_e = max(tl_s, min(p_end, p_start + max(0.0, we - eff_start)))
                                if min_tl is None or tl_s < min_tl:
                                    min_tl = tl_s
                                if max_tl is None or tl_e > max_tl:
                                    max_tl = tl_e
                it += 1
            block = block.next()
        if min_tl is not None and max_tl is not None and max_tl > min_tl + 0.01:
            return (round(min_tl, 4), round(max_tl, 4))
        return None

    def set_waveform_mirrored_range(
        self,
        tl_start: Optional[float],
        tl_end: Optional[float],
        *,
        auto_scroll: bool = True,
    ) -> int:
        """Highlight script words matching a waveform time selection using non-mutating ExtraSelections."""
        if tl_start is None or tl_end is None or float(tl_end) <= float(tl_start) + 0.02 or not self._preview_offset_map:
            if self._waveform_mirror_sels:
                self._waveform_mirror_sels = []
                self._refresh_extra_selections()
            return 0

        s_tl = min(float(tl_start), float(tl_end))
        e_tl = max(float(tl_start), float(tl_end))
        clip_src_windows: Dict[str, Tuple[float, float]] = {}
        for cid, (p_start, p_end) in self._preview_offset_map.items():
            ov_s = max(s_tl, p_start)
            ov_e = min(e_tl, p_end)
            if ov_e > ov_s + 0.005:
                eff_s = self._clip_eff_start_map.get(cid, float(self._clip_meta.get(cid, {}).get("orig_start", 0.0)))
                clip_src_windows[cid] = (eff_s + (ov_s - p_start), eff_s + (ov_e - p_start))

        if not clip_src_windows:
            if self._waveform_mirror_sels:
                self._waveform_mirror_sels = []
                self._refresh_extra_selections()
            return 0

        theme_mode = get_active_theme_mode("dark")
        if theme_mode == "light":
            bg_color = QColor(14, 165, 233, 64)
        elif theme_mode == "high_contrast":
            bg_color = QColor(0, 255, 255, 96)
        else:
            bg_color = QColor(45, 212, 191, 68)

        doc = self.document()
        new_sels: List[QTextEdit.ExtraSelection] = []
        first_cur: Optional[QTextCursor] = None
        block = doc.begin()
        while block.isValid():
            blk_runs: List[Tuple[int, int]] = []
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    fmt = frag.charFormat()
                    if bool(fmt.property(PROP_IS_AUDIO)) and not bool(fmt.property(PROP_IS_SOFT_CUT)):
                        cid = str(fmt.property(PROP_CLIP_ID) or "")
                        win = clip_src_windows.get(cid)
                        if win is not None:
                            ws = float(fmt.property(PROP_WORD_START) or 0.0)
                            we = float(fmt.property(PROP_WORD_END) or ws)
                            if we >= win[0] - 0.02 and ws <= win[1] + 0.02:
                                f_s = frag.position()
                                f_e = f_s + frag.length()
                                # Merge contiguous matched words (bridging spaces between words) for parity with text drag
                                if blk_runs and f_s <= blk_runs[-1][1] + 2:
                                    blk_runs[-1] = (blk_runs[-1][0], max(blk_runs[-1][1], f_e))
                                else:
                                    blk_runs.append((f_s, f_e))
                it += 1
            for r_s, r_e in blk_runs:
                sel = QTextEdit.ExtraSelection()
                cur = QTextCursor(doc)
                cur.setPosition(r_s)
                cur.setPosition(r_e, QTextCursor.MoveMode.KeepAnchor)
                sel.cursor = cur
                sel.format.setBackground(bg_color)
                new_sels.append(sel)
                if first_cur is None:
                    first_cur = cur
            block = block.next()

        self._waveform_mirror_sels = new_sels
        self._refresh_extra_selections()
        if auto_scroll and first_cur is not None:
            c_rect = self.cursorRect(first_cur)
            vp_rect = self.viewport().rect()
            if c_rect.top() < vp_rect.top() + 24 or c_rect.bottom() > vp_rect.bottom() - 24:
                sb = self.verticalScrollBar()
                sb.setValue(sb.value() + c_rect.center().y() - vp_rect.center().y())
        return len(new_sels)

    @staticmethod
    def ensure_unique_clip_ids(clips: Sequence[AssemblyClip]) -> List[AssemblyClip]:
        """Guarantee every clip in `clips` carries a distinct ID (preventing dict overwrites on split/soft-cut)."""
        seen: set[str] = set()
        out: List[AssemblyClip] = []
        for c in (clips or []):
            cid = str(getattr(c, "id", "") or "")
            if not cid or cid in seen:
                d = c.to_dict()
                new_id = uuid.uuid4().hex[:12]
                while new_id in seen:
                    new_id = uuid.uuid4().hex[:12]
                d["id"] = new_id
                c = AssemblyClip.from_dict(d)
                cid = new_id
            seen.add(cid)
            out.append(c)
        return out

    def sync_clip_eff_starts(self, clips: Sequence[AssemblyClip]) -> None:
        """Keep per-clip effective start map aligned with active clips after text edits."""
        self._clip_eff_start_map.clear()
        for c in (clips or []):
            if c.is_audio and not bool(getattr(c, "is_soft_cut", False)):
                self._clip_eff_start_map[c.id] = float(c.effective_start)

    def _seek_time_for_doc_pos(self, pos: int) -> Optional[float]:
        cf = self._char_format_at(pos)
        if cf is None or not bool(cf.property(PROP_IS_AUDIO)):
            cf = self._char_format_at(max(0, pos - 1))
        if cf is None or not bool(cf.property(PROP_IS_AUDIO)):
            return None
        cid = str(cf.property(PROP_CLIP_ID) or "")
        if cid not in self._preview_offset_map:
            return None
        p_start, p_end = self._preview_offset_map[cid]
        eff_start = self._clip_eff_start_map.get(cid, float(self._clip_meta.get(cid, {}).get("orig_start", 0.0)))
        w_start = float(cf.property(PROP_WORD_START) or eff_start)
        return max(p_start, min(p_end, p_start + max(0.0, w_start - eff_start)))

    def _apply_active_search_match(self, *, emit_seek: bool = True) -> Tuple[int, int]:
        total = len(self._search_matches)
        if total == 0 or not (0 <= self._search_index < total):
            self._search_sels = []
            self._refresh_extra_selections()
            return (0, 0)

        doc = self.document()
        sels: List[QTextEdit.ExtraSelection] = []
        for idx, (m_start, m_end) in enumerate(self._search_matches):
            sel = QTextEdit.ExtraSelection()
            cur = QTextCursor(doc)
            cur.setPosition(m_start)
            cur.setPosition(m_end, QTextCursor.MoveMode.KeepAnchor)
            sel.cursor = cur
            is_active = idx == self._search_index
            sel.format.setBackground(QColor(229, 160, 75, 145 if is_active else 58))
            sels.append(sel)

        self._search_sels = sels
        self._refresh_extra_selections()

        act_s, act_e = self._search_matches[self._search_index]
        view_cur = QTextCursor(doc)
        view_cur.setPosition(act_s)
        view_cur.setPosition(act_e, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(view_cur)
        self._center_cursor_in_viewport()

        if emit_seek:
            seek_sec = self._seek_time_for_doc_pos(act_s)
            if seek_sec is not None:
                self.word_clicked.emit(seek_sec)

        return (self._search_index + 1, total)

    def _position_speaker_key(self, pos: int) -> str:
        """Return normalized lowercase speaker name owning document position `pos`."""
        fmt = self._char_format_at(pos)
        if fmt is not None and bool(fmt.property(PROP_IS_AUDIO)):
            cid = str(fmt.property(PROP_CLIP_ID) or "")
            meta = self._clip_meta.get(cid) or {}
            return str(meta.get("speaker") or "").strip().lower()
        blk_num = self.document().findBlock(max(0, int(pos))).blockNumber()
        hdr_blk = self._block_to_nar_header.get(blk_num)
        hdr = self._header_entries.get(hdr_blk) if hdr_blk is not None else None
        if hdr is not None:
            return str(hdr.get("speaker") or "Narration").strip().lower()
        return "narration"

    def set_search_query(
        self,
        query: str,
        *,
        case_sensitive: bool = False,
        whole_word: bool = False,
        preserve_index: Optional[int] = None,
        allowed_speakers: Optional[Sequence[str]] = None,
        emit_seek: bool = True,
    ) -> Tuple[int, int]:
        q = str(query or "").strip()
        if not q:
            self.clear_search()
            return (0, 0)
        allowed_norm = {str(s or "").strip().lower() for s in (allowed_speakers or []) if str(s or "").strip()}
        doc = self.document()
        flags = QTextDocument.FindFlag(0)
        if case_sensitive:
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        if whole_word:
            flags |= QTextDocument.FindFlag.FindWholeWords
        matches: List[Tuple[int, int]] = []
        cur = doc.find(q, 0, flags)
        while not cur.isNull():
            m_start, m_end = cur.selectionStart(), cur.selectionEnd()
            if m_end <= m_start:
                break
            if not self._is_non_editable_marker_pos(m_start):
                if not allowed_norm or self._position_speaker_key(m_start) in allowed_norm:
                    matches.append((m_start, m_end))
            cur = doc.find(q, m_end, flags)
        self._search_matches = matches
        if not matches:
            self._search_index = -1
        elif preserve_index is not None:
            self._search_index = max(0, min(len(matches) - 1, int(preserve_index)))
        else:
            self._search_index = 0
        return self._apply_active_search_match(emit_seek=emit_seek)

    def step_search_match(self, delta: int) -> Tuple[int, int]:
        total = len(self._search_matches)
        if total == 0:
            return (0, 0)
        self._search_index = (self._search_index + int(delta)) % total
        return self._apply_active_search_match(emit_seek=True)

    def clear_search(self) -> None:
        self._search_matches = []
        self._search_index = -1
        self._search_sels = []
        self._refresh_extra_selections()

    def highlight_playing_word(
        self,
        clip_id: Optional[str],
        source_sec: float,
        *,
        auto_scroll: bool = True,
    ) -> None:
        """Highlight the currently spoken word during playback using a non-mutating ExtraSelection."""
        if not clip_id:
            self._last_playing_word_bounds = None
            if self._playing_word_sel is not None:
                self._playing_word_sel = None
                self._refresh_extra_selections()
            return

        # Fast-path O(1) cache check: skip full-document scan & repaint while still strictly inside the same word
        cached = getattr(self, "_last_playing_word_bounds", None)
        if cached is not None and cached[0] == clip_id and cached[1] <= source_sec < cached[2]:
            return

        doc = self.document()
        best_match: Optional[Tuple[float, int, int, float, float]] = None
        block = doc.begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    fmt = frag.charFormat()
                    if (
                        bool(fmt.property(PROP_IS_AUDIO))
                        and not bool(fmt.property(PROP_IS_SOFT_CUT))
                        and str(fmt.property(PROP_CLIP_ID) or "") == clip_id
                    ):
                        ws = float(fmt.property(PROP_WORD_START) or 0.0)
                        we = float(fmt.property(PROP_WORD_END) or ws)
                        if ws <= source_sec < we or (we <= ws + 1e-4 and abs(source_sec - ws) <= 0.015):
                            best_match = (0.0, frag.position(), frag.length(), ws, we)
                            break
                        if ws - 0.05 <= source_sec <= we + 0.05:
                            dist = abs(source_sec - ws) if source_sec < ws else abs(source_sec - we)
                            if best_match is None or dist < best_match[0] or (
                                abs(dist - best_match[0]) <= 1e-6 and ws > best_match[3]
                            ):
                                best_match = (dist, frag.position(), frag.length(), ws, we)
                it += 1
            if best_match is not None and best_match[0] == 0.0:
                break
            block = block.next()

        if best_match is not None:
            _, f_pos, f_len, ws, we = best_match
            self._last_playing_word_bounds = (clip_id, ws, we)
            sel = QTextEdit.ExtraSelection()
            cur = QTextCursor(doc)
            cur.setPosition(f_pos)
            cur.setPosition(f_pos + f_len, QTextCursor.MoveMode.KeepAnchor)
            sel.cursor = cur
            sel.format.setBackground(QColor(88, 166, 255, 64))
            self._playing_word_sel = sel
            self._refresh_extra_selections()
            if auto_scroll and self._follow_playhead:
                # Gently auto-scroll to keep the spoken word visible during active playback
                c_rect = self.cursorRect(cur)
                vp_rect = self.viewport().rect()
                if c_rect.top() < vp_rect.top() + 24 or c_rect.bottom() > vp_rect.bottom() - 24:
                    sb = self.verticalScrollBar()
                    sb.setValue(sb.value() + c_rect.center().y() - vp_rect.center().y())
            return
        self._last_playing_word_bounds = None
        if self._playing_word_sel is not None:
            self._playing_word_sel = None
            self._refresh_extra_selections()

    def _rebuild_header_entries(self, clips: Sequence[AssemblyClip]) -> None:
        entries: Dict[int, Dict[str, Any]] = {}
        doc = self.document()
        block = doc.begin()

        seen_audio_blocks: set[str] = set()
        audio_clip_map = {c.id: c for c in clips if c.is_audio}
        narration_iter = iter([c for c in clips if c.is_narration_placeholder])

        clip_start_times: Dict[str, float] = {}
        self._clip_eff_start_map.clear()
        narration_times: List[float] = []
        t_cur = 0.0
        for c in clips:
            dur = c.duration(narration_wpm=self._narration_wpm)
            if c.is_audio:
                clip_start_times[c.id] = t_cur
                if not bool(getattr(c, "is_soft_cut", False)):
                    self._clip_eff_start_map[c.id] = c.effective_start
            elif c.is_narration_placeholder:
                narration_times.append(t_cur)
            t_cur += dur

        nar_idx = 0
        last_speaker_key: Optional[tuple] = None
        narration_blocks: set[int] = set()
        block_to_nar_header: Dict[int, int] = {}
        active_nar_header_blk: Optional[int] = None
        wpm_rate = max(30.0, float(self._narration_wpm or DEFAULT_NARRATION_WPM))
        while block.isValid():
            blk_num = block.blockNumber()
            it = block.begin()
            first_audio_cid: Optional[str] = None
            first_word_start: Optional[float] = None
            fallback_audio_cid: Optional[str] = None
            fallback_word_start: Optional[float] = None
            is_silence_blk = False
            is_section_blk = False
            has_text = bool(block.text().strip())
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid() and frag.text().strip():
                    fmt = frag.charFormat()
                    if bool(fmt.property(PROP_IS_SECTION)):
                        is_section_blk = True
                        break
                    if bool(fmt.property(PROP_IS_SILENCE)):
                        is_silence_blk = True
                        break
                    if bool(fmt.property(PROP_IS_AUDIO)):
                        cid_val = str(fmt.property(PROP_CLIP_ID) or "")
                        ws_prop = fmt.property(PROP_WORD_START)
                        ws_val = float(ws_prop) if ws_prop is not None else None
                        if not bool(fmt.property(PROP_IS_SOFT_CUT)):
                            first_audio_cid = cid_val
                            first_word_start = ws_val
                            break
                        if fallback_audio_cid is None:
                            fallback_audio_cid = cid_val
                            fallback_word_start = ws_val
                it += 1

            if first_audio_cid is None and fallback_audio_cid is not None:
                first_audio_cid = fallback_audio_cid
                first_word_start = fallback_word_start

            if is_section_blk:
                prev_key = None
                active_nar_header_blk = None
                block = block.next()
                continue

            if is_silence_blk:
                block = block.next()
                continue

            is_auto_para = bool(block.blockFormat().property(PROP_AUTO_PARA_BREAK))

            if first_audio_cid:
                active_nar_header_blk = None
                clip = audio_clip_map.get(first_audio_cid)
                if clip is not None:
                    spk_label = clip.speaker or "Speaker"
                    cur_key = (True, spk_label.strip().lower())
                    word_off = (
                        max(0.0, float(first_word_start) - float(clip.effective_start))
                        if first_word_start is not None
                        else 0.0
                    )
                    para_asm_start = clip_start_times.get(first_audio_cid, 0.0) + word_off
                    para_src_start = (
                        float(first_word_start)
                        if first_word_start is not None
                        else float(clip.effective_start)
                    )
                    p_clip_start = self._preview_offset_map.get(first_audio_cid, (None, None))[0]
                    para_preview_start = (p_clip_start + word_off) if p_clip_start is not None else None

                    src_file_name = ""
                    raw_src_path = str(clip.source_audio_abs or clip.source_audio or "").strip()
                    if raw_src_path:
                        src_file_name = Path(raw_src_path).name

                    if is_auto_para:
                        entries[blk_num] = {
                            "clip_id": first_audio_cid,
                            "clip_word_offset": word_off,
                            "is_audio": True,
                            "show_speaker": False,
                            "is_continuation": True,
                            "assembly_start": para_asm_start,
                            "source_start": para_src_start,
                            "source_end": clip.effective_end,
                            "source_file_name": src_file_name,
                            "speaker": spk_label,
                            "track_role": clip.track_role,
                            "preview_start": para_preview_start,
                        }
                    elif first_audio_cid not in seen_audio_blocks:
                        seen_audio_blocks.add(first_audio_cid)
                        is_speaker_change = last_speaker_key is None or cur_key != last_speaker_key
                        entries[blk_num] = {
                            "clip_id": first_audio_cid,
                            "clip_word_offset": word_off,
                            "is_audio": True,
                            "show_speaker": bool(is_speaker_change),
                            "is_continuation": not bool(is_speaker_change),
                            "assembly_start": para_asm_start,
                            "source_start": para_src_start,
                            "source_end": clip.effective_end,
                            "source_file_name": src_file_name,
                            "speaker": spk_label,
                            "track_role": clip.track_role,
                            "preview_start": para_preview_start,
                        }
                        last_speaker_key = cur_key
            elif has_text and not first_audio_cid:
                narration_blocks.add(blk_num)
                nar_clip = next(narration_iter, None)
                asm_start = narration_times[nar_idx] if nar_idx < len(narration_times) else 0.0
                nar_idx += 1
                spk_label = nar_clip.speaker if nar_clip and nar_clip.speaker else "Narration"
                cur_key = (False, spk_label.strip().lower())
                is_speaker_change = last_speaker_key is None or cur_key != last_speaker_key
                blk_words = len(block.text().split())
                blk_dur = (blk_words / (wpm_rate / 60.0)) if blk_words > 0 else 0.0
                if is_speaker_change or active_nar_header_blk is None:
                    entries[blk_num] = {
                        "clip_id": nar_clip.id if nar_clip else "",
                        "clip_word_offset": 0.0,
                        "is_audio": False,
                        "show_speaker": True,
                        "is_continuation": False,
                        "assembly_start": asm_start,
                        "source_start": 0.0,
                        "source_end": 0.0,
                        "speaker": spk_label,
                        "track_role": TRACK_ROLE_NARRATION,
                        "preview_start": None,
                        "word_count": blk_words,
                        "est_duration": blk_dur,
                    }
                    active_nar_header_blk = blk_num
                else:
                    hdr_entry = entries.get(active_nar_header_blk)
                    if hdr_entry is not None:
                        hdr_entry["word_count"] = int(hdr_entry.get("word_count", 0)) + blk_words
                        hdr_entry["est_duration"] = float(hdr_entry.get("est_duration", 0.0)) + blk_dur
                block_to_nar_header[blk_num] = active_nar_header_blk
                last_speaker_key = cur_key
            block = block.next()

        self._header_entries = entries
        self._narration_block_nums = narration_blocks
        self._block_to_nar_header = block_to_nar_header
        self.viewport().update()
        # Keep Clip Inspector narration word count / estimated duration live while typing
        try:
            cur_blk = self.textCursor().blockNumber()
            if cur_blk in block_to_nar_header:
                self.active_clip_changed.emit(self.active_audio_info())
        except Exception:
            pass

    def paintEvent(self, event) -> None:
        # Paint subtle tinted card + left accent bar behind unrecorded narration blocks BEFORE text renders
        if self._narration_block_nums:
            bg_painter = QPainter(self.viewport())
            try:
                bg_layout = self.document().documentLayout()
                bg_scroll_y = self.verticalScrollBar().value()
                bg_vp_w = self.viewport().width()
                bg_vp_h = self.viewport().height()
                bg_theme = get_active_theme_mode("dark")
                if bg_theme == "light":
                    nar_fill = QColor(22, 163, 74, 22)
                    nar_bar = QColor("#16a34a")
                elif bg_theme == "high_contrast":
                    nar_fill = QColor(0, 90, 35, 90)
                    nar_bar = QColor("#7ee787")
                else:
                    nar_fill = QColor(63, 185, 80, 24)
                    nar_bar = QColor("#3fb950")
                blk = self.cursorForPosition(QPoint(0, 0)).block()
                if blk.previous().isValid():
                    blk = blk.previous()
                while blk.isValid():
                    bnum = blk.blockNumber()
                    if bnum in self._narration_block_nums:
                        brect = bg_layout.blockBoundingRect(blk)
                        y_top = float(brect.top()) - float(bg_scroll_y)
                        y_bot = float(brect.bottom()) - float(bg_scroll_y)
                        if bnum in self._header_entries:
                            y_top -= (_HEADER_TOP_MARGIN - 4.0)
                        if y_top > bg_vp_h + 48.0:
                            break
                        if y_bot >= -24.0 and y_top <= bg_vp_h + 24.0:
                            card_x = max(4.0, float(brect.left()) - 10.0)
                            card_w = max(24.0, float(bg_vp_w) - card_x - 8.0)
                            card_h = max(14.0, (y_bot - y_top) + 4.0)
                            bg_painter.fillRect(QRectF(card_x, y_top, card_w, card_h), nar_fill)
                            bg_painter.fillRect(QRectF(card_x, y_top, 3.5, card_h), nar_bar)
                    blk = blk.next()
            finally:
                bg_painter.end()

        super().paintEvent(event)
        if not self._header_entries and self._reorder_drop_preview is None:
            return

        painter = QPainter(self.viewport())
        layout = self.document().documentLayout()
        scroll_y = self.verticalScrollBar().value()
        vp_w = self.viewport().width()

        show_ts, show_ms, show_spk, colorize_spk = self._resolve_display_flags()
        ts_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        spk_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        src_font = QFont("Segoe UI", 8)
        theme_mode = get_active_theme_mode("dark")
        is_dark = theme_mode == "dark"
        is_hc = theme_mode == "high_contrast"
        if theme_mode == "light":
            time_color = QColor("#545b66")
            default_spk_color = QColor("#205493")
        elif is_hc:
            time_color = QColor("#ffff00")
            default_spk_color = QColor("#00ffff")
        else:
            time_color = QColor("#8b949e")
            default_spk_color = QColor("#58a6ff")
        assigner = SpeakerColorAssigner() if colorize_spk else None
        self._speaker_color_assigner = assigner

        vp_h = self.viewport().height()
        block = self.cursorForPosition(QPoint(0, 0)).block()
        if block.previous().isValid():
            block = block.previous()
        while block.isValid():
            blk_num = block.blockNumber()
            entry = self._header_entries.get(blk_num)
            if entry is not None:
                rect = layout.blockBoundingRect(block)
                # blockBoundingRect().top() is the top of the text; header sits in the 28px topMargin above it
                y_text_top = rect.top() - scroll_y
                y_header_base = int(y_text_top - 7)
                if y_header_base > vp_h + 48:
                    break
                if -24 <= y_header_base <= vp_h + 24:
                    x = int(rect.left())
                    is_cont = bool(entry.get("is_continuation", False))
                    show_entry_speaker = bool(entry.get("show_speaker", True)) and (
                        show_spk or not entry["is_audio"]
                    )
                    is_playing = bool(
                        not is_cont
                        and self._playing_clip_id
                        and entry["clip_id"] == self._playing_clip_id
                    )
                    if is_playing:
                        painter.fillRect(
                            QRectF(max(0, x - 4), y_header_base - 14, vp_w - x, 18),
                            QColor(74, 144, 226, 48),
                        )

                    if show_ts:
                        ts_str = f"{_fmt_ts(entry['assembly_start'], include_millis=show_ms)} "
                        painter.setFont(ts_font)
                        painter.setPen(time_color)
                        ts_w = painter.fontMetrics().horizontalAdvance(ts_str)
                        entry["ts_rect"] = QRectF(x, y_text_top - _HEADER_TOP_MARGIN, ts_w, _HEADER_TOP_MARGIN)
                        painter.drawText(x, y_header_base, ts_str)
                        x += ts_w
                    else:
                        entry.pop("ts_rect", None)

                    if show_entry_speaker:
                        if entry["is_audio"]:
                            if assigner is not None:
                                spk_label_key = str(entry.get("speaker") or entry.get("track_role") or "Speaker")
                                accent = QColor(assigner.get_hex(spk_label_key, dark_mode=is_dark, high_contrast=is_hc))
                            else:
                                accent = default_spk_color
                        else:
                            if theme_mode == "light":
                                accent = QColor("#15803d")
                            elif is_hc:
                                accent = QColor("#7ee787")
                            else:
                                accent = _ROLE_ACCENT_COLORS.get(entry["track_role"], QColor("#3fb950"))

                        spk_font_use = QFont(spk_font)
                        if not entry["is_audio"]:
                            spk_font_use.setItalic(True)
                        elif self._hovered_speaker_block == blk_num:
                            spk_font_use.setUnderline(True)
                        painter.setFont(spk_font_use)
                        painter.setPen(accent)
                        spk_str = (
                            str(entry["speaker"])
                            if entry["is_audio"]
                            else f"{entry['speaker']} (Unrecorded)"
                        )
                        spk_w = painter.fontMetrics().horizontalAdvance(spk_str)
                        entry["speaker_rect"] = QRectF(x, y_text_top - _HEADER_TOP_MARGIN, spk_w, _HEADER_TOP_MARGIN)
                        painter.drawText(x, y_header_base, spk_str)
                        x += spk_w
                        if not entry["is_audio"]:
                            wc = int(entry.get("word_count", 0))
                            est_dur = float(entry.get("est_duration", 0.0))
                            est_str = (
                                f"  ·  {format_narration_estimate(est_dur)} "
                                f"({wc} {'word' if wc == 1 else 'words'} @ {int(round(self._narration_wpm))} WPM)"
                            )
                            painter.setFont(src_font)
                            painter.setPen(time_color)
                            painter.drawText(x, y_header_base, est_str)
                            x += painter.fontMetrics().horizontalAdvance(est_str)
                    else:
                        entry.pop("speaker_rect", None)

                    if self._show_source_times and entry["is_audio"]:
                        if is_cont:
                            src_str = f" (src {_fmt_ts(entry['source_start'], include_millis=show_ms)})"
                        else:
                            src_str = (
                                f"  (src {_fmt_ts(entry['source_start'], include_millis=show_ms)}"
                                f"-{_fmt_ts(entry['source_end'], include_millis=show_ms)})"
                            )
                        painter.setFont(src_font)
                        painter.setPen(time_color)
                        painter.drawText(x, y_header_base, src_str)
                        x += painter.fontMetrics().horizontalAdvance(src_str)

                    if self._show_source_file_names and entry["is_audio"] and not is_cont:
                        src_fname = str(entry.get("source_file_name") or "").strip()
                        avail_w = int(vp_w - x - 14)
                        if src_fname and avail_w >= 48:
                            painter.setFont(src_font)
                            painter.setPen(time_color)
                            sep = "  ·  " if (show_ts or show_entry_speaker or self._show_source_times) else ""
                            sep_w = painter.fontMetrics().horizontalAdvance(sep)
                            elided_name = painter.fontMetrics().elidedText(
                                src_fname,
                                Qt.TextElideMode.ElideMiddle,
                                max(24, avail_w - sep_w),
                            )
                            painter.drawText(x, y_header_base, f"{sep}{elided_name}")
                else:
                    entry.pop("ts_rect", None)
                    entry.pop("speaker_rect", None)
            block = block.next()

        if self._reorder_drop_preview is not None:
            info = self._reorder_drop_preview
            t_blk = self.document().findBlockByNumber(int(info.get("block_num", -1)))
            if t_blk.isValid():
                rect = layout.blockBoundingRect(t_blk)
                edge = str(info.get("edge") or "before")
                if edge == "after":
                    line_y = float(rect.bottom()) - float(scroll_y) + 4.0
                else:
                    hdr_pad = (_HEADER_TOP_MARGIN - 4.0) if (t_blk.blockNumber() in self._header_entries) else 2.0
                    line_y = float(rect.top()) - float(scroll_y) - hdr_pad
                vp_h = float(self.viewport().height())
                if -24.0 <= line_y <= vp_h + 24.0:
                    y_draw = max(4.0, min(vp_h - 4.0, line_y))
                    x0 = 10.0
                    x1 = max(x0 + 24.0, float(vp_w) - 14.0)
                    is_noop = bool(info.get("is_noop", False))
                    painter.save()
                    try:
                        if is_noop:
                            painter.setPen(QPen(QColor(148, 163, 184, 190), 2.0, Qt.PenStyle.DashLine))
                            painter.drawLine(QPointF(x0, y_draw), QPointF(x1, y_draw))
                        else:
                            accent = QColor("#58a6ff")
                            painter.fillRect(QRectF(x0, y_draw - 1.5, x1 - x0, 3.0), accent)
                            painter.setBrush(accent)
                            painter.setPen(Qt.PenStyle.NoPen)
                            painter.drawEllipse(QPointF(x0, y_draw), 3.5, 3.5)
                        pill_txt = str(info.get("label") or "").strip()
                        if pill_txt:
                            p_font = QFont("Segoe UI", 8, QFont.Weight.Bold)
                            painter.setFont(p_font)
                            fm_p = painter.fontMetrics()
                            pw = float(fm_p.horizontalAdvance(pill_txt)) + 14.0
                            ph = max(16.0, float(fm_p.height()) + 4.0)
                            px = max(x0 + 8.0, x1 - pw)
                            py = max(2.0, min(vp_h - ph - 2.0, y_draw - ph * 0.5))
                            pill_rect = QRectF(px, py, pw, ph)
                            painter.setBrush(QColor("#1e293b") if not is_noop else QColor("#334155"))
                            painter.setPen(QPen(QColor("#58a6ff") if not is_noop else QColor("#94a3b8"), 1.0))
                            painter.drawRoundedRect(pill_rect, 3.5, 3.5)
                            painter.setPen(QColor("#f8fafc"))
                            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, pill_txt)
                    finally:
                        painter.restore()

    def _hit_test_header(self, pt) -> Optional[Tuple[int, Dict[str, Any], str]]:
        """Return `(block_num, entry, zone)` where zone is `'speaker'`, `'timestamp'`, or `'header'`."""
        if not self._header_entries:
            return None
        layout = self.document().documentLayout()
        scroll_y = self.verticalScrollBar().value()
        click_x = float(pt.x())
        click_y = float(pt.y())
        block = self.document().begin()
        while block.isValid():
            blk_num = block.blockNumber()
            entry = self._header_entries.get(blk_num)
            if entry is not None:
                rect = layout.blockBoundingRect(block)
                y_text_top = rect.top() - scroll_y
                if y_text_top - _HEADER_TOP_MARGIN <= click_y <= y_text_top:
                    spk_rect = entry.get("speaker_rect")
                    if spk_rect is not None and spk_rect.contains(click_x, click_y):
                        return (blk_num, entry, "speaker")
                    ts_rect = entry.get("ts_rect")
                    if ts_rect is not None and ts_rect.contains(click_x, click_y):
                        return (blk_num, entry, "timestamp")
                    if spk_rect is not None or ts_rect is not None or self._show_source_times or self._show_source_file_names:
                        return (blk_num, entry, "header")
            block = block.next()
        return None

    def enterEvent(self, event) -> None:
        self.viewport().setCursor(get_adaptive_ibeam_cursor())
        super().enterEvent(event)

    def mouseMoveEvent(self, event) -> None:
        hit = self._hit_test_header(event.position().toPoint())
        new_hover = hit[0] if (hit is not None and hit[1].get("is_audio") and hit[2] == "speaker") else None
        if new_hover != self._hovered_speaker_block:
            self._hovered_speaker_block = new_hover
            self.viewport().update()
        if hit is not None and hit[1].get("is_audio") and hit[2] in ("speaker", "timestamp"):
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.viewport().setCursor(get_adaptive_ibeam_cursor())
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._header_entries:
            hit = self._hit_test_header(event.position().toPoint())
            if hit is not None:
                blk_num, entry, zone = hit
                block = self.document().findBlockByNumber(blk_num)
                if block.isValid():
                    self.setTextCursor(QTextCursor(block))
                cid = str(entry.get("clip_id") or "")
                if zone == "speaker" and entry.get("is_audio") and cid:
                    self.speaker_relabel_requested.emit(cid, str(entry.get("speaker") or ""), "")
                    event.accept()
                    return
                p_start = entry.get("preview_start")
                self.gutter_clip_clicked.emit(
                    cid,
                    float(p_start) if p_start is not None else -1.0,
                )
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and not self.textCursor().hasSelection():
            cur_pos = self.textCursor().position()
            cf = self._char_format_at(cur_pos) or self._char_format_at(cur_pos - 1)
            if cf is not None and bool(cf.property(PROP_IS_PAUSE_BADGE)):
                cid = str(cf.property(PROP_CLIP_ID) or "")
                gs = float(cf.property(PROP_PAUSE_START) or 0.0)
                ge = float(cf.property(PROP_PAUSE_END) or 0.0)
                if cid and ge > gs + 0.05:
                    self.pause_trim_requested.emit(cid, gs, ge)
                    return
            if cf is not None and bool(cf.property(PROP_IS_SECTION)):
                sec_blk = self.document().findBlock(cur_pos).next()
                while sec_blk.isValid():
                    bit = sec_blk.begin()
                    found_sec_t: Optional[float] = None
                    while not bit.atEnd():
                        fr = bit.fragment()
                        if fr.isValid() and bool(fr.charFormat().property(PROP_IS_AUDIO)):
                            nxt_cid = str(fr.charFormat().property(PROP_CLIP_ID) or "")
                            if nxt_cid in self._preview_offset_map:
                                found_sec_t = float(self._preview_offset_map[nxt_cid][0])
                                break
                        bit += 1
                    if found_sec_t is not None:
                        self.word_clicked.emit(found_sec_t)
                        return
                    sec_blk = sec_blk.next()
                return
            info = self.active_audio_info()
            if info.get("is_audio") and not bool(cf.property(PROP_IS_SOFT_CUT) if cf is not None else False):
                cid = str(info.get("clip_id") or "")
                if cid in self._preview_offset_map:
                    p_start, p_end = self._preview_offset_map[cid]
                    eff_start = self._clip_eff_start_map.get(cid, float(info.get("orig_start", 0.0)))
                    w_start = float(info.get("word_start", eff_start))
                    seek_sec = max(p_start, min(p_end, p_start + max(0.0, w_start - eff_start)))
                    self.word_clicked.emit(seek_sec)

    # ------------------------------------------------------------------
    # Metadata Registry & Document Population
    # ------------------------------------------------------------------
    def _register_clip_meta(self, clip: AssemblyClip, words: List[Dict[str, Any]]) -> str:
        cid = clip.id
        if cid in self._clip_meta:
            cid = uuid.uuid4().hex[:12]
        self._clip_meta[cid] = {
            "source_audio": clip.source_audio,
            "source_audio_abs": clip.source_audio_abs,
            "source_project": clip.source_project,
            "source_project_abs": clip.source_project_abs,
            "speaker": clip.speaker,
            "track_role": clip.track_role,
            "pad_in": clip.pad_in,
            "pad_out": clip.pad_out,
            "fade_in": float(getattr(clip, "fade_in", 0.0) or 0.0),
            "fade_out": float(getattr(clip, "fade_out", 0.0) or 0.0),
            "fade_curve": str(getattr(clip, "fade_curve", "linear") or "linear"),
            "is_muted": bool(getattr(clip, "is_muted", False)),
            "inline_continuation": bool(getattr(clip, "inline_continuation", False)),
            "estimated_duration": float(getattr(clip, "estimated_duration", 0.0) or 0.0),
            "orig_word_count": len(words),
            "orig_start": clip.start,
            "orig_end": clip.end,
            "notes": clip.notes,
            "comments": [dict(c) for c in (getattr(clip, "comments", None) or []) if isinstance(c, dict)],
        }
        return cid

    def _insert_clips_into_cursor(self, cursor: QTextCursor, clips: Sequence[AssemblyClip]) -> None:
        plain_fmt = _plain_narration_format()
        show_ts, _show_ms, _show_spk, _col_spk = self._resolve_display_flags()
        header_bf = _header_block_format()
        auto_para_bf = _auto_paragraph_block_format(show_timestamps=show_ts)
        sil_bf = _silence_block_format()
        min_words_para, sil_thresh_para, lang_para = self._resolve_paragraph_settings()

        clip_list = list(clips)
        n_clips = len(clip_list)
        precomputed_words: List[List[Dict[str, Any]]] = [
            ensure_clip_words(c) if (c.is_audio and not bool(getattr(c, "is_soft_cut", False))) else []
            for c in clip_list
        ]

        # Precompute trailing same-speaker word counts across contiguous inline-continuation audio clips
        # so orphan-sentence prevention (< 25 remaining words) looks ahead across the whole speaker turn.
        trailing_turn_words: List[int] = [0] * n_clips
        for idx in range(n_clips):
            c = clip_list[idx]
            if not c.is_audio or bool(getattr(c, "is_soft_cut", False)):
                continue
            key_i = (
                str(c.speaker or "").strip().lower(),
                str(c.source_audio_abs or c.source_audio or "").strip().lower(),
            )
            rem_total = 0
            for j in range(idx + 1, n_clips):
                nxt = clip_list[j]
                if bool(getattr(nxt, "is_soft_cut", False)):
                    # Soft-cut clips do not contribute spoken words; if inline, turn continues after them
                    nxt_key = (
                        str(nxt.speaker or "").strip().lower(),
                        str(nxt.source_audio_abs or nxt.source_audio or "").strip().lower(),
                    )
                    if nxt_key == key_i and bool(getattr(nxt, "inline_continuation", False)):
                        continue
                    break
                if not nxt.is_audio:
                    break
                nxt_key = (
                    str(nxt.speaker or "").strip().lower(),
                    str(nxt.source_audio_abs or nxt.source_audio or "").strip().lower(),
                )
                if nxt_key == key_i and bool(getattr(nxt, "inline_continuation", False)):
                    rem_total += max(1, len(precomputed_words[j]))
                else:
                    break
            trailing_turn_words[idx] = rem_total

        inserted_any = False
        prev_inline_key: Optional[Tuple[str, str]] = None
        prev_audio_word: Optional[Dict[str, Any]] = None
        para_word_count = 0

        for clip_idx, clip in enumerate(clip_list):
            cur_spk_key = str(clip.speaker or "").strip().lower()
            cur_src_key = str(clip.source_audio_abs or clip.source_audio or "").strip().lower()
            is_inline_cont = bool(getattr(clip, "inline_continuation", False))

            if bool(getattr(clip, "is_soft_cut", False)):
                if not self._show_deleted_cuts:
                    continue
                stay_inline = bool(
                    inserted_any
                    and prev_inline_key is not None
                    and (cur_spk_key, cur_src_key) == prev_inline_key
                    and is_inline_cont
                )
                if stay_inline:
                    cursor.insertText(" ", plain_fmt)
                elif inserted_any:
                    cursor.insertBlock(header_bf, plain_fmt)
                    para_word_count = 0
                    prev_audio_word = None
                else:
                    cursor.setBlockFormat(header_bf)
                    para_word_count = 0
                    prev_audio_word = None
                words = ensure_clip_words(clip)
                cid = self._register_clip_meta(clip, words)
                if not words:
                    cursor.insertText(clip.text or "(deleted)", _soft_cut_word_format(cid, 0, clip.start, clip.end))
                else:
                    for w_idx, w in enumerate(words):
                        if w_idx > 0:
                            cursor.insertText(" ", plain_fmt)
                        fmt = _soft_cut_word_format(
                            cid, w_idx, float(w.get("start", clip.start)), float(w.get("end", clip.end))
                        )
                        cursor.insertText(str(w["word"]), fmt)
                prev_inline_key = (cur_spk_key, cur_src_key)
                inserted_any = True
                continue
            if getattr(clip, "is_section_divider", False):
                sec_bf = _section_block_format()
                if inserted_any:
                    cursor.insertBlock(sec_bf, plain_fmt)
                else:
                    cursor.setBlockFormat(sec_bf)
                sec_title = str(clip.text or "Untitled Section").strip()
                cursor.insertText(sec_title, _section_divider_format(clip.id))
                prev_inline_key = None
                prev_audio_word = None
                para_word_count = 0
                inserted_any = True
                continue
            if clip.is_silence:
                if not self._show_silence_markers:
                    continue
                if inserted_any:
                    cursor.insertBlock(sil_bf, plain_fmt)
                else:
                    cursor.setBlockFormat(sil_bf)
                dur = clip.duration()
                cursor.insertText(format_silence_marker(dur), _silence_marker_format(clip.id, dur))
                prev_inline_key = None
                prev_audio_word = None
                para_word_count = 0
                inserted_any = True
                continue
            if clip.is_audio:
                stay_inline = bool(
                    inserted_any
                    and prev_inline_key is not None
                    and (cur_spk_key, cur_src_key) == prev_inline_key
                    and is_inline_cont
                )
                words = precomputed_words[clip_idx]
                cid = self._register_clip_meta(clip, words)
                pause_by_idx: Dict[int, Dict[str, Any]] = {}
                if self._show_long_pauses and len(words) >= 2:
                    for p_info in detect_long_pauses_in_clip(clip, threshold_sec=self._long_pause_threshold_sec):
                        pause_by_idx[int(p_info["after_word_idx"])] = p_info
                auto_breaks = compute_auto_paragraph_break_indices(
                    words,
                    min_words=min_words_para,
                    silence_threshold=sil_thresh_para,
                    initial_word_count=para_word_count if stay_inline else 0,
                    language=lang_para,
                    trailing_same_speaker_words=trailing_turn_words[clip_idx],
                    prev_word=prev_audio_word if stay_inline else None,
                )
                seam_break = stay_inline and (0 in auto_breaks)
                if stay_inline:
                    if seam_break:
                        cursor.insertBlock(auto_para_bf, plain_fmt)
                        para_word_count = 0
                    else:
                        cursor.insertText(" ", plain_fmt)
                elif inserted_any:
                    cursor.insertBlock(header_bf, plain_fmt)
                    para_word_count = 0
                    prev_audio_word = None
                else:
                    cursor.setBlockFormat(header_bf)
                    para_word_count = 0
                    prev_audio_word = None

                fmt_spans = normalize_format_spans(getattr(clip, "formatting", []) or [])
                if not words:
                    w_fmt = _audio_word_format(cid, 0, clip.start, clip.end)
                    if fmt_spans:
                        sp0 = fmt_spans[0]
                        _apply_emphasis_to_char_format(
                            w_fmt,
                            bold=sp0["bold"],
                            italic=sp0["italic"],
                            underline=sp0["underline"],
                            highlight=sp0["highlight"],
                        )
                    cursor.insertText(clip.text or "(audio)", w_fmt)
                    para_word_count += 1
                    prev_audio_word = {"word": clip.text or "", "start": clip.start, "end": clip.end}
                else:
                    char_off = 0
                    for w_idx, w in enumerate(words):
                        if w_idx > 0 and (w_idx in auto_breaks or bool(w.get("manual_paragraph_break", False))):
                            cursor.insertBlock(auto_para_bf, plain_fmt)
                            para_word_count = 0
                        elif w_idx > 0:
                            cursor.insertText(" ", plain_fmt)
                        w_str = str(w["word"])
                        w_mid = char_off + max(0, len(w_str) // 2)
                        fmt = _audio_word_format(
                            cid,
                            w_idx,
                            float(w.get("start", clip.start)),
                            float(w.get("end", clip.end)),
                            manual_paragraph_break=bool(w.get("manual_paragraph_break", False)),
                        )
                        for sp in fmt_spans:
                            if sp["start"] <= w_mid < sp["end"]:
                                _apply_emphasis_to_char_format(
                                    fmt,
                                    bold=sp["bold"],
                                    italic=sp["italic"],
                                    underline=sp["underline"],
                                    highlight=sp["highlight"],
                                )
                                break
                        cursor.insertText(w_str, fmt)
                        char_off += len(w_str) + 1
                        para_word_count += 1
                        p_info = pause_by_idx.get(w_idx)
                        if p_info is not None:
                            cursor.insertText(" ", plain_fmt)
                            cursor.insertText(
                                str(p_info["label"]),
                                _pause_badge_format(cid, float(p_info["gap_start"]), float(p_info["gap_end"])),
                            )
                    prev_audio_word = words[-1]
                prev_inline_key = (cur_spk_key, cur_src_key)
            else:
                if inserted_any:
                    cursor.insertBlock(header_bf, plain_fmt)
                else:
                    cursor.setBlockFormat(header_bf)
                nar_cid = self._register_clip_meta(clip, [])
                nar_runs = split_text_into_styled_runs(str(clip.text or ""), getattr(clip, "formatting", []) or [])
                if not nar_runs:
                    cursor.insertText("", _plain_narration_format(nar_cid))
                else:
                    for nr in nar_runs:
                        n_fmt = _plain_narration_format(nar_cid)
                        _apply_emphasis_to_char_format(
                            n_fmt,
                            bold=nr["bold"],
                            italic=nr["italic"],
                            underline=nr["underline"],
                            highlight=nr["highlight"],
                        )
                        cursor.insertText(nr["text"], n_fmt)
                prev_inline_key = None
                prev_audio_word = None
                para_word_count = 0
            inserted_any = True
        cursor.setCharFormat(plain_fmt)

    def load_clips(
        self,
        clips: Sequence[AssemblyClip],
        *,
        preserve_cursor_scroll: bool = False,
        target_pos: Optional[int] = None,
    ) -> None:
        sb = self.verticalScrollBar()
        saved_scroll = sb.value() if (preserve_cursor_scroll and sb is not None) else 0
        if target_pos is not None:
            saved_pos = max(0, int(target_pos))
        elif preserve_cursor_scroll:
            cur_now = self.textCursor()
            saved_pos = cur_now.selectionStart() if cur_now.hasSelection() else cur_now.position()
        else:
            saved_pos = 0
        self._waveform_mirror_sels = []
        self._reorder_drag_sels = []
        self._reorder_drop_preview = None
        self._hidden_silence_anchors = (
            capture_hidden_silence_anchors(clips) if not self._show_silence_markers else []
        )
        self._hidden_soft_cut_anchors = (
            capture_hidden_soft_cut_anchors(clips) if not self._show_deleted_cuts else []
        )
        self._reconciling = True
        try:
            self._clip_meta.clear()
            self.clear()
            self._apply_root_frame_margins()
            cursor = self.textCursor()
            cursor.beginEditBlock()
            cursor.setBlockFormat(_header_block_format())
            self._insert_clips_into_cursor(cursor, clips)
            cursor.endEditBlock()
            if preserve_cursor_scroll or target_pos is not None:
                end_cur = QTextCursor(self.document())
                end_cur.movePosition(QTextCursor.MoveOperation.End)
                cursor.setPosition(max(0, min(saved_pos, end_cur.position())))
            else:
                cursor.movePosition(QTextCursor.MoveOperation.Start)
            self.setTextCursor(cursor)
            self.setCurrentCharFormat(_plain_narration_format())
            self.document().clearUndoRedoStacks()
        finally:
            self._reconciling = False
        reconciled = self.reconcile_to_clips()
        self._rebuild_header_entries(reconciled)
        if not preserve_cursor_scroll and target_pos is None and sb is not None:
            sb.setValue(0)
            QTimer.singleShot(
                0,
                self,
                lambda: self.verticalScrollBar().setValue(0) if self.verticalScrollBar() is not None else None,
            )
        if preserve_cursor_scroll and sb is not None:
            try:
                # Force Qt document layout so sb.maximum() is accurate before restoring scroll
                self.document().documentLayout().documentSize()
            except Exception:
                pass
            sb.setValue(min(saved_scroll, sb.maximum()))
            QTimer.singleShot(
                0,
                self,
                lambda s_val=saved_scroll: (
                    self.verticalScrollBar().setValue(min(s_val, self.verticalScrollBar().maximum()))
                    if self.verticalScrollBar() is not None
                    else None
                ),
            )
        self._on_cursor_position_changed()

    def insert_clips_at_cursor(self, clips: Sequence[AssemblyClip], cursor: Optional[QTextCursor] = None) -> None:
        if not clips:
            return
        cur = QTextCursor(cursor) if cursor is not None else self.textCursor()
        cur.beginEditBlock()
        plain_fmt = _plain_narration_format()
        if not cur.atBlockStart() and cur.block().text().strip():
            cur.insertBlock(_header_block_format(), plain_fmt)
        self._insert_clips_into_cursor(cur, clips)
        cur.endEditBlock()
        self.setTextCursor(cur)
        self.setCurrentCharFormat(plain_fmt)

    def replace_clips_undoable(self, clips: Sequence[AssemblyClip]) -> None:
        """Replace the document contents in a single undoable edit block (for waveform cuts)."""
        self._waveform_mirror_sels = []
        self._reorder_drag_sels = []
        self._reorder_drop_preview = None
        self._hidden_silence_anchors = (
            capture_hidden_silence_anchors(clips) if not self._show_silence_markers else []
        )
        self._hidden_soft_cut_anchors = (
            capture_hidden_soft_cut_anchors(clips) if not self._show_deleted_cuts else []
        )
        cur = QTextCursor(self.document())
        cur.beginEditBlock()
        cur.select(QTextCursor.SelectionType.Document)
        cur.removeSelectedText()
        cur.setBlockFormat(_header_block_format())
        self._insert_clips_into_cursor(cur, clips)
        cur.endEditBlock()
        self.setTextCursor(cur)
        self.setCurrentCharFormat(_plain_narration_format())

    # ------------------------------------------------------------------
    # Document -> AssemblyClip Reconciliation
    # ------------------------------------------------------------------
    def extract_runs_from_range(self, start_pos: int, end_pos: int) -> List[Dict[str, Any]]:
        doc = self.document()
        s_pos = max(0, int(start_pos))
        e_pos = max(s_pos, int(end_pos))
        if s_pos == e_pos:
            return []

        runs: List[Dict[str, Any]] = []
        block = doc.findBlock(s_pos)
        while block.isValid() and block.position() <= e_pos:
            blk_idx = block.blockNumber()
            is_auto_para = bool(block.blockFormat().property(PROP_AUTO_PARA_BREAK))
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    f_start = frag.position()
                    f_end = f_start + frag.length()
                    ov_start = max(s_pos, f_start)
                    ov_end = min(e_pos, f_end)
                    if ov_end > ov_start:
                        sub_text = frag.text()[ov_start - f_start : ov_end - f_start]
                        fmt = frag.charFormat()
                        if bool(fmt.property(PROP_IS_PAUSE_BADGE)):
                            pass
                        elif bool(fmt.property(PROP_IS_SECTION)):
                            if sub_text.strip():
                                runs.append(
                                    {
                                        "is_audio": False,
                                        "is_section": True,
                                        "text": sub_text,
                                        "block_idx": blk_idx,
                                        "clip_id": str(fmt.property(PROP_CLIP_ID) or ""),
                                    }
                                )
                        elif bool(fmt.property(PROP_IS_SILENCE)):
                            if sub_text.strip():
                                runs.append(
                                    {
                                        "is_audio": False,
                                        "is_silence": True,
                                        "text": sub_text,
                                        "block_idx": blk_idx,
                                        "clip_id": str(fmt.property(PROP_CLIP_ID) or ""),
                                        "silence_duration": float(
                                            fmt.property(PROP_SILENCE_DUR) or DEFAULT_SILENCE_DURATION
                                        ),
                                    }
                                )
                        elif bool(fmt.property(PROP_IS_AUDIO)):
                            runs.append(
                                {
                                    "is_audio": True,
                                    "is_soft_cut": bool(fmt.property(PROP_IS_SOFT_CUT)),
                                    "auto_para_break": is_auto_para,
                                    "manual_paragraph_break": bool(fmt.property(PROP_MANUAL_PARA_BREAK)),
                                    "text": sub_text,
                                    "block_idx": blk_idx,
                                    "clip_id": str(fmt.property(PROP_CLIP_ID) or ""),
                                    "word_idx": int(fmt.property(PROP_WORD_IDX) or 0),
                                    "word_start": float(fmt.property(PROP_WORD_START) or 0.0),
                                    "word_end": float(fmt.property(PROP_WORD_END) or 0.0),
                                    "bold": fmt.fontWeight() >= QFont.Weight.Bold,
                                    "italic": bool(fmt.fontItalic()),
                                    "underline": bool(fmt.fontUnderline()),
                                    "highlight": sanitize_highlight_name(fmt.property(PROP_HIGHLIGHT_NAME)),
                                }
                            )
                        else:
                            runs.append(
                                {
                                    "is_audio": False,
                                    "text": sub_text,
                                    "block_idx": blk_idx,
                                    "clip_id": str(fmt.property(PROP_CLIP_ID) or ""),
                                    "bold": fmt.fontWeight() >= QFont.Weight.Bold,
                                    "italic": bool(fmt.fontItalic()),
                                    "underline": bool(fmt.fontUnderline()),
                                    "highlight": sanitize_highlight_name(fmt.property(PROP_HIGHLIGHT_NAME)),
                                }
                            )
                it += 1
            block = block.next()
        return runs

    def reconcile_to_clips(self) -> List[AssemblyClip]:
        end_cur = QTextCursor(self.document())
        end_cur.movePosition(QTextCursor.MoveOperation.End)
        runs = self.extract_runs_from_range(0, end_cur.position())
        clips = reconcile_runs_to_clips(runs, self._clip_meta)
        if not self._show_silence_markers and self._hidden_silence_anchors:
            clips = reinterleave_hidden_silences(clips, self._hidden_silence_anchors)
        if not self._show_deleted_cuts and self._hidden_soft_cut_anchors:
            clips = reinterleave_hidden_soft_cuts(clips, self._hidden_soft_cut_anchors)
        return self.ensure_unique_clip_ids(clips)

    def _on_contents_changed(self) -> None:
        if self._reconciling:
            return
        clips = self.reconcile_to_clips()
        self._rebuild_header_entries(clips)
        self.document_reconciled.emit(clips)
        self._on_cursor_position_changed()

    # ------------------------------------------------------------------
    # Option A Key Handling & Clip Splitting
    # ------------------------------------------------------------------
    def _char_format_at(self, pos: int) -> Optional[QTextCharFormat]:
        if pos < 0:
            return None
        end_cur = QTextCursor(self.document())
        end_cur.movePosition(QTextCursor.MoveOperation.End)
        if pos >= end_cur.position():
            return None
        cur = QTextCursor(self.document())
        cur.setPosition(pos)
        cur.setPosition(pos + 1, QTextCursor.MoveMode.KeepAnchor)
        return cur.charFormat()

    def _is_cursor_inside_audio(self, cur: QTextCursor) -> bool:
        if cur.atBlockStart() or cur.atBlockEnd():
            return False
        pos = cur.position()
        before = self._char_format_at(pos - 1)
        after = self._char_format_at(pos)
        if before is None or after is None:
            return False
        if bool(before.property(PROP_IS_AUDIO)) and bool(after.property(PROP_IS_AUDIO)):
            return True
        blk_start = cur.block().position()
        blk_end = blk_start + cur.block().length() - 1
        has_left = any(
            (cf := self._char_format_at(p)) is not None and bool(cf.property(PROP_IS_AUDIO))
            for p in range(pos - 1, blk_start - 1, -1)
        )
        has_right = any(
            (cf := self._char_format_at(p)) is not None and bool(cf.property(PROP_IS_AUDIO))
            for p in range(pos, blk_end)
        )
        return has_left and has_right

    def insert_manual_paragraph_break_at_cursor(self) -> bool:
        """Insert a visual manual paragraph break at the cursor without splitting the audio clip."""
        cur = self.textCursor()
        if cur.hasSelection() or not self._is_cursor_inside_audio(cur):
            return False
        pos = cur.position()
        blk_end = cur.block().position() + cur.block().length() - 1
        next_cf = self._char_format_at(pos)
        # Step past spaces and inline pause badges so the break attaches to the next spoken word
        probe = pos
        while probe < blk_end:
            cf_p = self._char_format_at(probe)
            if (
                cf_p is not None
                and bool(cf_p.property(PROP_IS_AUDIO))
                and not bool(cf_p.property(PROP_IS_PAUSE_BADGE))
                and not bool(cf_p.property(PROP_IS_SOFT_CUT))
            ):
                pos = probe
                next_cf = cf_p
                break
            probe += 1
        if (
            next_cf is None
            or not bool(next_cf.property(PROP_IS_AUDIO))
            or bool(next_cf.property(PROP_IS_PAUSE_BADGE))
            or bool(next_cf.property(PROP_IS_SOFT_CUT))
        ):
            return False

        target_cid = str(next_cf.property(PROP_CLIP_ID) or "")
        target_widx = int(next_cf.property(PROP_WORD_IDX) or 0)
        if not target_cid:
            return False

        clips = self.reconcile_to_clips()
        changed = False
        new_clips: List[AssemblyClip] = []
        for cl in clips:
            if cl.id == target_cid and cl.is_audio and not bool(getattr(cl, "is_soft_cut", False)):
                words = [dict(w) for w in (cl.words if cl.words else ensure_clip_words(cl))]
                if 0 < target_widx < len(words):
                    words[target_widx]["manual_paragraph_break"] = True
                    d = cl.to_dict()
                    d["words"] = words
                    new_clips.append(AssemblyClip.from_dict(d))
                    changed = True
                    continue
                if target_widx == 0 and bool(getattr(cl, "inline_continuation", False)):
                    d = cl.to_dict()
                    d["inline_continuation"] = False
                    if words:
                        words[0]["manual_paragraph_break"] = True
                        d["words"] = words
                    new_clips.append(AssemblyClip.from_dict(d))
                    changed = True
                    continue
            new_clips.append(cl)
        if not changed:
            return False
        self.load_clips(new_clips, preserve_cursor_scroll=True, target_pos=pos)
        self.silence_clips_committed.emit(new_clips, "Insert paragraph break")
        return True

    def correct_selected_words(self, replacement_text: Optional[str] = None) -> bool:
        """Correct misspelled words or punctuation in-place without disturbing audio timing."""
        cur = self.textCursor()
        doc = self.document()
        if cur.hasSelection():
            s_pos, e_pos = cur.selectionStart(), cur.selectionEnd()
        else:
            p = cur.position()
            cf = self._char_format_at(p)
            if cf is None or not bool(cf.property(PROP_IS_AUDIO)):
                p = max(0, p - 1)
                cf = self._char_format_at(p)
            if cf is None or not bool(cf.property(PROP_IS_AUDIO)) or bool(cf.property(PROP_IS_SOFT_CUT)):
                return False
            s_pos, e_pos = p, p + 1

        target_cid = ""
        word_indices: List[int] = []
        block = doc.findBlock(s_pos)
        while block.isValid() and block.position() < e_pos:
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    f_s = frag.position()
                    f_e = f_s + frag.length()
                    if f_e > s_pos and f_s < e_pos:
                        fmt = frag.charFormat()
                        if bool(fmt.property(PROP_IS_AUDIO)) and not bool(fmt.property(PROP_IS_SOFT_CUT)):
                            cid = str(fmt.property(PROP_CLIP_ID) or "")
                            if not target_cid:
                                target_cid = cid
                            if cid == target_cid:
                                word_indices.append(int(fmt.property(PROP_WORD_IDX) or 0))
                it += 1
            block = block.next()

        if not target_cid or not word_indices:
            return False

        clips = self.reconcile_to_clips()
        target_clip = next((c for c in clips if c.id == target_cid and c.is_audio), None)
        if target_clip is None:
            return False
        words = list(target_clip.words) if target_clip.words else ensure_clip_words(target_clip)
        s_idx = max(0, min(len(words) - 1, min(word_indices)))
        e_idx = max(s_idx, min(len(words) - 1, max(word_indices)))
        orig_phrase = " ".join(str(w.get("word") or "") for w in words[s_idx : e_idx + 1]).strip()

        if replacement_text is None:
            new_txt, ok = QInputDialog.getText(
                self,
                "Correct Word(s)",
                "Edit displayed transcript text (audio timing is preserved):",
                text=orig_phrase,
            )
            if not ok or not str(new_txt or "").strip() or str(new_txt).strip() == orig_phrase:
                return False
            replacement_text = str(new_txt).strip()

        updated_clip = correct_clip_word_span(target_clip, s_idx, e_idx, replacement_text)
        if updated_clip.text == target_clip.text:
            return False
        new_clips = [updated_clip if c.id == target_cid else c for c in clips]
        self.load_clips(new_clips, preserve_cursor_scroll=True, target_pos=s_pos)
        self.silence_clips_committed.emit(new_clips, "Correct word(s)")
        return True

    def split_audio_at_cursor(self) -> bool:
        cur = self.textCursor()
        if not self._is_cursor_inside_audio(cur):
            return False
        plain_fmt = _plain_narration_format()
        header_bf = _header_block_format()
        cur.beginEditBlock()
        cur.insertBlock(header_bf, plain_fmt)
        cur.insertBlock(header_bf, plain_fmt)
        cur.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, 1)
        cur.endEditBlock()
        self.setTextCursor(cur)
        self.setCurrentCharFormat(plain_fmt)
        return True

    def undo(self) -> None:
        if self.receivers("2undo_requested()") > 0:
            self.undo_requested.emit()
            return
        super().undo()

    def redo(self) -> None:
        if self.receivers("2redo_requested()") > 0:
            self.redo_requested.emit()
            return
        super().redo()

    def selected_audio_duration(self) -> float:
        """Compute the exact audio duration (in seconds) of the currently selected words."""
        cur = self.textCursor()
        if not cur.hasSelection():
            return 0.0
        runs = self.extract_runs_from_range(cur.selectionStart(), cur.selectionEnd())
        clips = reconcile_runs_to_clips(runs, self._clip_meta)
        total = 0.0
        for cl in clips:
            if cl.is_audio:
                total += max(0.0, float(cl.end) - float(cl.start))
            elif cl.is_silence:
                total += cl.duration()
        return round(total, 3)

    def insert_section_divider_at_cursor(self, title: str = "New Section") -> bool:
        """Insert a zero-duration Story / Section Divider heading at the current cursor position."""
        clean_title = str(title or "").strip() or "New Section"
        sec = AssemblyClip.make_section(clean_title)
        cur = self.textCursor()
        plain_fmt = _plain_narration_format()
        header_bf = _header_block_format()
        sec_bf = _section_block_format()

        self._reconciling = True
        try:
            cur.beginEditBlock()
            if cur.hasSelection():
                cur.clearSelection()
            at_start = cur.atBlockStart()
            has_blk_txt = bool(cur.block().text().strip())
            if has_blk_txt and at_start:
                cur.setBlockFormat(sec_bf)
                cur.insertText(clean_title, _section_divider_format(sec.id))
                cur.insertBlock(header_bf, plain_fmt)
            elif has_blk_txt:
                cur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                cur.insertBlock(sec_bf, plain_fmt)
                cur.movePosition(QTextCursor.MoveOperation.PreviousBlock)
                cur.setBlockFormat(sec_bf)
                cur.insertText(clean_title, _section_divider_format(sec.id))
            else:
                cur.setBlockFormat(sec_bf)
                cur.insertText(clean_title, _section_divider_format(sec.id))
            cur.endEditBlock()
            new_clips = self.reconcile_to_clips()
        finally:
            self._reconciling = False

        desc = f"Insert section divider: {clean_title}"
        self.load_clips(new_clips, preserve_cursor_scroll=True)
        self.silence_clips_committed.emit(new_clips, desc)
        return True

    def _prompt_and_insert_section_divider(self) -> None:
        from PySide6.QtWidgets import QInputDialog

        title, ok = QInputDialog.getText(
            self,
            "Insert Story / Section Divider",
            "Section or story heading (carries into REAPER Regions, MP3 Chapters, and Standard View Stories):",
            text="Story 1: ",
        )
        if ok and str(title or "").strip():
            self.insert_section_divider_at_cursor(str(title).strip())

    def insert_silence_at_cursor(self, duration_sec: float) -> bool:
        """Insert a silence block of `duration_sec` at the current script cursor position."""
        dur = round(max(MIN_SILENCE_DURATION, min(60.0, float(duration_sec or self._default_silence_sec))), 3)
        sil = AssemblyClip.make_silence(dur)
        cur = self.textCursor()
        plain_fmt = _plain_narration_format()
        header_bf = _header_block_format()
        sil_bf = _silence_block_format()

        self._reconciling = True
        try:
            cur.beginEditBlock()
            if cur.hasSelection():
                cur.removeSelectedText()
            at_start = cur.atBlockStart()
            at_end = cur.atBlockEnd()
            has_blk_txt = bool(cur.block().text().strip())
            if has_blk_txt and not at_start and not at_end:
                cur.insertBlock(sil_bf, plain_fmt)
                cur.insertText(format_silence_marker(dur), _silence_marker_format(sil.id, dur))
                cur.insertBlock(header_bf, plain_fmt)
            elif has_blk_txt and at_start:
                cur.setBlockFormat(sil_bf)
                cur.insertText(format_silence_marker(dur), _silence_marker_format(sil.id, dur))
                cur.insertBlock(header_bf, plain_fmt)
            elif has_blk_txt and at_end:
                cur.insertBlock(sil_bf, plain_fmt)
                cur.insertText(format_silence_marker(dur), _silence_marker_format(sil.id, dur))
            else:
                cur.setBlockFormat(sil_bf)
                cur.insertText(format_silence_marker(dur), _silence_marker_format(sil.id, dur))
            cur.endEditBlock()
            new_clips = self.reconcile_to_clips()
        finally:
            self._reconciling = False

        desc = f"Insert {format_silence_duration(dur)} silence"
        if self.receivers("2silence_clips_committed(QVariantList,QString)") > 0 or True:
            self.load_clips(new_clips, preserve_cursor_scroll=True)
            self.silence_clips_committed.emit(new_clips, desc)
        return True

    def delete_selection_replace_with_silence(self) -> bool:
        """Delete the selected words/phrases and replace them with exact-duration silence."""
        cur = self.textCursor()
        if not cur.hasSelection():
            return False
        dur = self.selected_audio_duration()
        if dur < MIN_SILENCE_DURATION:
            return False
        return self.insert_silence_at_cursor(dur)

    def delete_selection_as_soft_cut(self, desc: str = "Cut selected words") -> bool:
        """Convert selected active audio words into non-destructive soft-cuts (`is_soft_cut=True`)."""
        cur = self.textCursor()
        if not cur.hasSelection():
            return False
        s_pos = cur.selectionStart()
        e_pos = cur.selectionEnd()
        sel_runs = self.extract_runs_from_range(s_pos, e_pos)
        active_audio_runs = [r for r in sel_runs if r.get("is_audio") and not r.get("is_soft_cut")]
        if not active_audio_runs:
            return False

        end_cur = QTextCursor(self.document())
        end_cur.movePosition(QTextCursor.MoveOperation.End)
        doc_end = end_cur.position()

        before_clips = reconcile_runs_to_clips(self.extract_runs_from_range(0, s_pos), self._clip_meta)
        sel_clips = reconcile_runs_to_clips(sel_runs, self._clip_meta)
        after_clips = reconcile_runs_to_clips(self.extract_runs_from_range(e_pos, doc_end), self._clip_meta)

        converted_sel: List[AssemblyClip] = []
        for c in sel_clips:
            if c.is_audio and not c.is_soft_cut:
                d = c.to_dict()
                d["id"] = uuid.uuid4().hex[:12]
                d["is_soft_cut"] = True
                d["inline_continuation"] = bool(before_clips)
                converted_sel.append(AssemblyClip.from_dict(d))

        if after_clips and after_clips[0].is_audio and (before_clips or converted_sel):
            d_after = after_clips[0].to_dict()
            d_after["inline_continuation"] = True
            after_clips[0] = AssemblyClip.from_dict(d_after)

        merged = list(before_clips) + converted_sel + list(after_clips)
        if not self._show_silence_markers and self._hidden_silence_anchors:
            merged = reinterleave_hidden_silences(merged, self._hidden_silence_anchors)
        if not self._show_deleted_cuts and self._hidden_soft_cut_anchors:
            merged = reinterleave_hidden_soft_cuts(merged, self._hidden_soft_cut_anchors)
        merged = self.ensure_unique_clip_ids(merged)

        self.load_clips(merged, preserve_cursor_scroll=True, target_pos=s_pos)
        self.silence_clips_committed.emit(merged, desc)
        return True

    # ------------------------------------------------------------------
    # Milestone 4.11: Anchor Emphasis Formatting & Comment Anchoring
    # ------------------------------------------------------------------
    def _merge_selection_emphasis(self, fmt: QTextCharFormat, desc: str) -> bool:
        cur = self.textCursor()
        if not cur.hasSelection():
            self.mergeCurrentCharFormat(fmt)
            return False
        self._reconciling = True
        try:
            cur.mergeCharFormat(fmt)
            self.setTextCursor(cur)
            new_clips = self.reconcile_to_clips()
        finally:
            self._reconciling = False
        self.silence_clips_committed.emit(new_clips, desc)
        return True

    def toggle_selection_bold(self) -> bool:
        cur = self.textCursor()
        cf = cur.charFormat() if not cur.hasSelection() else (self._char_format_at(cur.selectionStart()) or cur.charFormat())
        turn_on = cf.fontWeight() < QFont.Weight.Bold
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Bold if turn_on else QFont.Weight.Normal)
        return self._merge_selection_emphasis(fmt, "Toggle Bold")

    def toggle_selection_italic(self) -> bool:
        cur = self.textCursor()
        cf = cur.charFormat() if not cur.hasSelection() else (self._char_format_at(cur.selectionStart()) or cur.charFormat())
        fmt = QTextCharFormat()
        fmt.setFontItalic(not bool(cf.fontItalic()))
        return self._merge_selection_emphasis(fmt, "Toggle Italic")

    def toggle_selection_underline(self) -> bool:
        cur = self.textCursor()
        cf = cur.charFormat() if not cur.hasSelection() else (self._char_format_at(cur.selectionStart()) or cur.charFormat())
        fmt = QTextCharFormat()
        fmt.setFontUnderline(not bool(cf.fontUnderline()))
        return self._merge_selection_emphasis(fmt, "Toggle Underline")

    def apply_selection_highlight(self, color_name: str = "yellow") -> bool:
        hl = sanitize_highlight_name(color_name)
        fmt = QTextCharFormat()
        if hl:
            theme_mode = get_active_theme_mode("dark")
            hex_col = HIGHLIGHT_PALETTE[hl]["ui_light"] if theme_mode == "light" else HIGHLIGHT_PALETTE[hl]["ui_dark"]
            fmt.setBackground(QColor(hex_col))
            fmt.setProperty(PROP_HIGHLIGHT_NAME, hl)
            desc = f"Highlight ({HIGHLIGHT_PALETTE[hl]['label']})"
        else:
            fmt.setBackground(QColor(0, 0, 0, 0))
            fmt.setProperty(PROP_HIGHLIGHT_NAME, "")
            desc = "Clear Highlight"
        return self._merge_selection_emphasis(fmt, desc)

    def clear_selection_formatting(self) -> bool:
        """Clear bold, italic, underline, and highlight formatting on the active selection."""
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        fmt.setBackground(QColor(0, 0, 0, 0))
        fmt.setProperty(PROP_HIGHLIGHT_NAME, "")
        return self._merge_selection_emphasis(fmt, "Clear Formatting")

    def get_selection_comment_anchor(self) -> Optional[Dict[str, Any]]:
        """Return `{clip_id, selected_text, start_char, end_char}` for the active selection or cursor block."""
        cur = self.textCursor()
        if cur.hasSelection():
            s_pos = cur.selectionStart()
            e_pos = cur.selectionEnd()
            sel_text = cur.selectedText().replace("\u2029", " ").strip()
            cf = self._char_format_at(s_pos) or self._char_format_at(max(0, e_pos - 1))
        else:
            blk = cur.block()
            s_pos = blk.position()
            e_pos = s_pos + max(0, blk.length() - 1)
            sel_text = blk.text().strip()
            cf = self._char_format_at(s_pos)
        cid = str(cf.property(PROP_CLIP_ID) or "") if cf is not None else ""
        if not cid:
            blk = cur.block()
            it = blk.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    c_try = str(frag.charFormat().property(PROP_CLIP_ID) or "")
                    if c_try:
                        cid = c_try
                        break
                it += 1
        if not cid:
            return None
        blk_start = self.document().findBlock(s_pos).position()
        return {
            "clip_id": cid,
            "selected_text": sel_text[:160],
            "start_char": max(0, s_pos - blk_start),
            "end_char": max(0, e_pos - blk_start),
        }

    def _center_cursor_in_viewport(self) -> None:
        """Scroll the viewport so the current text cursor sits vertically centered."""
        self.ensureCursorVisible()
        sb = self.verticalScrollBar()
        vp = self.viewport()
        if sb is None or vp is None or sb.maximum() <= 0:
            return
        cr = self.cursorRect()
        target = sb.value() + cr.center().y() - (vp.height() // 2)
        sb.setValue(max(sb.minimum(), min(sb.maximum(), int(target))))

    def scroll_to_clip_id(self, clip_id: str) -> bool:
        """Move the cursor and recenter the viewport on the first fragment belonging to `clip_id`."""
        target = str(clip_id or "")
        if not target:
            return False
        block = self.document().begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid() and str(frag.charFormat().property(PROP_CLIP_ID) or "") == target:
                    cur = QTextCursor(self.document())
                    cur.setPosition(frag.position())
                    self.setTextCursor(cur)
                    self._center_cursor_in_viewport()
                    return True
                it += 1
            block = block.next()
        return False

    def scroll_to_timeline_time(self, timeline_sec: float, preview_offsets: Sequence[Dict[str, Any]]) -> bool:
        """Jump cursor and recenter the viewport on the word/clip matching `timeline_sec`."""
        if not preview_offsets:
            return False
        t_val = max(0.0, float(timeline_sec))
        target_off: Optional[Dict[str, Any]] = None
        for off in preview_offsets:
            s_t = float(off.get("timeline_start", 0.0) or 0.0)
            e_t = float(off.get("timeline_end", s_t) or s_t)
            if s_t <= t_val <= e_t:
                target_off = off
                break
        if target_off is None:
            # Clamp to nearest offset if click landed slightly past the end
            target_off = min(
                preview_offsets,
                key=lambda o: min(
                    abs(t_val - float(o.get("timeline_start", 0.0) or 0.0)),
                    abs(t_val - float(o.get("timeline_end", 0.0) or 0.0)),
                ),
            )
        cid = str(target_off.get("clip_id") or "")
        if not cid:
            return False
        p_start = float(target_off.get("timeline_start", 0.0) or 0.0)
        eff_start = self._clip_eff_start_map.get(cid, 0.0)
        target_src_t = eff_start + max(0.0, t_val - p_start)

        best_pos: Optional[int] = None
        best_dist = float("inf")
        block = self.document().begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid() and str(frag.charFormat().property(PROP_CLIP_ID) or "") == cid:
                    fmt = frag.charFormat()
                    if bool(fmt.property(PROP_IS_AUDIO)):
                        ws = float(fmt.property(PROP_WORD_START) or eff_start)
                        we = float(fmt.property(PROP_WORD_END) or ws)
                        if ws <= target_src_t <= we:
                            best_pos = frag.position()
                            best_dist = 0.0
                            break
                        dist = min(abs(target_src_t - ws), abs(target_src_t - we))
                        if dist < best_dist:
                            best_dist = dist
                            best_pos = frag.position()
                    elif best_pos is None:
                        best_pos = frag.position()
                it += 1
            if best_dist == 0.0:
                break
            block = block.next()

        if best_pos is not None:
            cur = QTextCursor(self.document())
            cur.setPosition(best_pos)
            self.setTextCursor(cur)
            self._center_cursor_in_viewport()
            return True
        return self.scroll_to_clip_id(cid)

    def _prompt_custom_silence_and_insert(self) -> None:
        raw, ok = QInputDialog.getText(
            self,
            "Insert Custom Silence",
            "Enter silence duration in seconds or milliseconds (e.g. 0.5, 1.25s, 250ms):",
            text=format_silence_duration(self._default_silence_sec),
        )
        if not ok:
            return
        parsed = parse_silence_duration_input(raw)
        if parsed is not None:
            self.insert_silence_at_cursor(parsed)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        mods = event.modifiers()
        if (mods & Qt.KeyboardModifier.ControlModifier) and not (mods & Qt.KeyboardModifier.AltModifier):
            if event.matches(QKeySequence.StandardKey.Find) or (
                key in (Qt.Key.Key_F, Qt.Key.Key_H) and not (mods & Qt.KeyboardModifier.ShiftModifier)
            ):
                main_win = self.window()
                if hasattr(main_win, "open_find_replace"):
                    main_win.open_find_replace()
                    event.accept()
                    return
                if hasattr(main_win, "open_find_dialog"):
                    main_win.open_find_dialog()
                    event.accept()
                    return
            if key == Qt.Key.Key_B:
                self.toggle_selection_bold()
                event.accept()
                return
            if key == Qt.Key.Key_I:
                self.toggle_selection_italic()
                event.accept()
                return
            if key == Qt.Key.Key_U:
                self.toggle_selection_underline()
                event.accept()
                return
            if key == Qt.Key.Key_M:
                self.add_comment_requested.emit()
                event.accept()
                return
            if key == Qt.Key.Key_H and (mods & Qt.KeyboardModifier.ShiftModifier):
                self.apply_selection_highlight("yellow")
                event.accept()
                return
        if (mods & Qt.KeyboardModifier.ControlModifier) and key in (Qt.Key.Key_Z, Qt.Key.Key_Y):
            is_redo = bool(key == Qt.Key.Key_Y or (mods & Qt.KeyboardModifier.ShiftModifier))
            if is_redo:
                self.redo_requested.emit()
            else:
                self.undo_requested.emit()
            event.accept()
            return
        cur = self.textCursor()
        plain_fmt = _plain_narration_format()

        if (
            key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
            and cur.hasSelection()
            and not (mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier))
        ):
            want_silence = bool(mods & Qt.KeyboardModifier.ShiftModifier) or bool(self._delete_replace_with_silence)
            if want_silence:
                if self.selected_audio_duration() >= MIN_SILENCE_DURATION:
                    if self.delete_selection_replace_with_silence():
                        event.accept()
                        return
            elif self.delete_selection_as_soft_cut():
                event.accept()
                return

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not cur.hasSelection() and self._is_cursor_inside_audio(cur):
                if mods & Qt.KeyboardModifier.ControlModifier:
                    self.split_audio_at_cursor()
                else:
                    if not self.insert_manual_paragraph_break_at_cursor():
                        self.split_audio_at_cursor()
                event.accept()
                return
            super().keyPressEvent(event)
            c = self.textCursor()
            c.setBlockFormat(_header_block_format())
            self.setTextCursor(c)
            self.setCurrentCharFormat(plain_fmt)
            return

        txt = event.text()
        if txt and not (event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)):
            if not cur.hasSelection():
                blk = cur.block()
                if not blk.text().strip():
                    self.setCurrentCharFormat(plain_fmt)
                elif cur.atBlockEnd():
                    prev_cf = self._char_format_at(cur.position() - 1)
                    if prev_cf is not None and bool(prev_cf.property(PROP_IS_AUDIO)):
                        self.setCurrentCharFormat(prev_cf)
                    else:
                        self.setCurrentCharFormat(plain_fmt)

        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Dual-Format Clipboard
    # ------------------------------------------------------------------
    def build_mime_data_for_clips(
        self,
        clips: Sequence[AssemblyClip],
        *,
        fallback_plain: str = "",
        force_clip_mime: bool = False,
    ) -> QMimeData:
        """Build dual-format clipboard payload (`text/plain`, light-mode `text/html`, and RTVS clip JSON)."""
        mime = QMimeData()
        all_clips = list(clips or [])
        if not all_clips:
            if fallback_plain:
                mime.setText(fallback_plain)
            return mime
        active_clips = [c for c in all_clips if not getattr(c, "is_soft_cut", False)]
        show_ts, show_ms, show_spk, colorize_spk = self._resolve_display_flags()
        plain_out, html_out = format_clips_for_clipboard(
            all_clips,
            show_timestamps=show_ts,
            show_millis=show_ms,
            show_speakers=show_spk,
            colorize_speakers=colorize_spk,
            show_source_times=self._show_source_times,
            show_source_file_names=self._show_source_file_names,
            show_deleted_cuts=self._show_deleted_cuts,
            copy_deleted_cuts_mode=self._copy_deleted_cuts_mode,
            copy_timestamp_mode=self._copy_timestamp_mode,
            preview_offset_map=self._preview_offset_map,
            narration_wpm=self._narration_wpm,
        )
        if active_clips and (force_clip_mime or any(c.is_audio for c in active_clips)):
            clean_payload_clips: List[AssemblyClip] = []
            for c in active_clips:
                if bool(getattr(c, "inline_continuation", False)):
                    d = c.to_dict()
                    d["inline_continuation"] = False
                    clean_payload_clips.append(AssemblyClip.from_dict(d))
                else:
                    clean_payload_clips.append(c)
            mime.setText(plain_out or format_clips_as_plain_text(clean_payload_clips) or fallback_plain)
            if html_out:
                mime.setHtml(html_out)
            mime.setData(RTVS_CLIP_MIME_TYPE, QByteArray(serialize_clips_payload(clean_payload_clips)))
        else:
            mime.setText(plain_out or fallback_plain)
            if html_out:
                mime.setHtml(html_out)
        return mime

    def createMimeDataFromSelection(self) -> QMimeData:
        cur = self.textCursor()
        if not cur.hasSelection():
            return QMimeData()

        runs = self.extract_runs_from_range(cur.selectionStart(), cur.selectionEnd())
        all_clips = reconcile_runs_to_clips(runs, self._clip_meta)
        fallback_plain = cur.selectedText().replace("\u2029", "\n")
        return self.build_mime_data_for_clips(all_clips, fallback_plain=fallback_plain)

    def cut_selection_to_clipboard(self) -> bool:
        """Copy dual-format clip payload (plain + HTML + RTVS audio clip JSON) and cleanly remove/soft-cut selection."""
        cur = self.textCursor()
        if not cur.hasSelection():
            return False
        mime = self.createMimeDataFromSelection()
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setMimeData(mime)

        # If selection includes spoken audio, soft-cut cleanly (with unified Undo/Redo)
        if self.delete_selection_as_soft_cut(desc="Cut selection"):
            return True

        # Pure narration / silence selection: remove and commit cleanly for single-step Undo/Redo
        self._reconciling = True
        try:
            cur.removeSelectedText()
            self.setTextCursor(cur)
            new_clips = self.reconcile_to_clips()
        finally:
            self._reconciling = False
        self.silence_clips_committed.emit(new_clips, "Cut selection")
        return True

    def cut(self) -> None:  # type: ignore[override]
        """Override QTextEdit.cut() so both Ctrl+X and context-menu Cut preserve dual-format clip payloads."""
        if not self.cut_selection_to_clipboard():
            super().cut()

    def insertFromMimeData(self, source: QMimeData) -> None:
        if source is None:
            return
        mime_bytes: Optional[bytes] = None
        if source.hasFormat(RTVS_CLIP_MIME_TYPE):
            raw = source.data(RTVS_CLIP_MIME_TYPE)
            mime_bytes = bytes(raw.data()) if hasattr(raw, "data") else bytes(raw)
        plain = source.text() if source.hasText() else ""
        clips, kind = parse_clipboard_content(mime_bytes=mime_bytes, plain_text=plain)
        if kind == "rtvs_clip" and clips:
            self.insert_clips_at_cursor(clips)
            return

        cleaned = str(plain or "").replace("\r\n", "\n").replace("\r", "\n")
        if cleaned:
            cur = self.textCursor()
            cur.beginEditBlock()
            cur.setBlockFormat(_header_block_format())
            cur.insertText(cleaned, _plain_narration_format())
            cur.endEditBlock()
            self.setTextCursor(cur)
            self.setCurrentCharFormat(_plain_narration_format())

    # ------------------------------------------------------------------
    # Active Cursor Inspection & Metadata Updates
    # ------------------------------------------------------------------
    def active_audio_info(self) -> Dict[str, Any]:
        cur = self.textCursor()
        pos = cur.position()
        cf = self._char_format_at(pos)
        if cf is None or not bool(cf.property(PROP_IS_AUDIO)):
            cf = self._char_format_at(pos - 1)
        if cf is not None and bool(cf.property(PROP_IS_AUDIO)):
            cid = str(cf.property(PROP_CLIP_ID) or "")
            meta = dict(self._clip_meta.get(cid, {}))
            meta["is_audio"] = True
            meta["clip_id"] = cid
            meta["word_start"] = float(cf.property(PROP_WORD_START) or 0.0)
            meta["word_end"] = float(cf.property(PROP_WORD_END) or 0.0)
            return meta
        blk_num = cur.blockNumber()
        hdr_blk = self._block_to_nar_header.get(blk_num)
        hdr = self._header_entries.get(hdr_blk) if hdr_blk is not None else None
        if hdr is not None and not hdr.get("is_audio", True):
            return {
                "is_audio": False,
                "word_count": int(hdr.get("word_count", 0)),
                "est_duration": float(hdr.get("est_duration", 0.0)),
                "wpm": int(round(max(30.0, float(self._narration_wpm or DEFAULT_NARRATION_WPM)))),
            }
        blk_words = len(cur.block().text().split())
        wpm_val = max(30.0, float(self._narration_wpm or DEFAULT_NARRATION_WPM))
        return {
            "is_audio": False,
            "word_count": blk_words,
            "est_duration": (blk_words / (wpm_val / 60.0)) if blk_words > 0 else 0.0,
            "wpm": int(round(wpm_val)),
        }

    def _on_cursor_position_changed(self) -> None:
        self.active_clip_changed.emit(self.active_audio_info())

    def update_clip_metadata(
        self,
        clip_id: str,
        *,
        track_role: Optional[str] = None,
        speaker: Optional[str] = None,
        pad_in: Optional[float] = None,
        pad_out: Optional[float] = None,
    ) -> bool:
        if clip_id not in self._clip_meta:
            return False
        meta = self._clip_meta[clip_id]
        if track_role is not None:
            meta["track_role"] = str(track_role)
        if speaker is not None:
            meta["speaker"] = str(speaker).strip()
        if pad_in is not None:
            meta["pad_in"] = max(-60.0, min(30.0, float(pad_in)))
        if pad_out is not None:
            meta["pad_out"] = max(-60.0, min(30.0, float(pad_out)))

        self._on_contents_changed()
        return True

    def rename_speaker_all(self, old_speaker: str, new_speaker: str) -> int:
        """Rename all audio clips matching `old_speaker` (or active clip if blank) to `new_speaker`."""
        new_name = str(new_speaker or "").strip()
        old_norm = str(old_speaker or "").strip().lower()
        if not new_name:
            return 0
        updated = 0
        for meta in self._clip_meta.values():
            cur_norm = str(meta.get("speaker") or "").strip().lower()
            if cur_norm == old_norm:
                meta["speaker"] = new_name
                updated += 1
        if updated:
            self._on_contents_changed()
        return updated

    def _prompt_rename_speaker(self, clip_id: str, current_speaker: str) -> None:
        new_name, ok = QInputDialog.getText(
            self,
            "Rename Speaker",
            "Enter speaker name for all clips by this speaker:",
            text=current_speaker,
        )
        if ok and new_name.strip():
            if current_speaker.strip():
                self.rename_speaker_all(current_speaker, new_name.strip())
            else:
                self.update_clip_metadata(clip_id, speaker=new_name.strip())

    def contextMenuEvent(self, event) -> None:
        hit = self._hit_test_header(event.pos())
        header_entry = hit[1] if (hit is not None and hit[1].get("is_audio")) else None

        if header_entry is not None:
            menu = QMenu(self)
        else:
            menu = self.createStandardContextMenu()
        main_win = self.window()
        cur = self.textCursor()

        # Check if right-clicking directly on a strikethrough soft-cut or inline long-pause badge
        if header_entry is None:
            click_cur = self.cursorForPosition(event.pos())
            click_pos = click_cur.position()
            click_cf = self._char_format_at(click_pos) or self._char_format_at(click_pos - 1)
            if (
                click_cf is not None
                and bool(click_cf.property(PROP_IS_AUDIO))
                and not bool(click_cf.property(PROP_IS_SOFT_CUT))
                and not bool(click_cf.property(PROP_IS_SILENCE))
                and not bool(click_cf.property(PROP_IS_PAUSE_BADGE))
            ):
                first_act_cw = menu.actions()[0] if menu.actions() else None
                correct_act = QAction("Correct Word(s)... (Alt+W)", menu)

                def _on_ctx_correct(_chk=False, p=click_pos):
                    if not self.textCursor().hasSelection():
                        c_move = self.textCursor()
                        c_move.setPosition(p)
                        self.setTextCursor(c_move)
                    self.correct_selected_words()

                correct_act.triggered.connect(_on_ctx_correct)
                if first_act_cw is not None:
                    menu.insertAction(first_act_cw, correct_act)
                    menu.insertSeparator(first_act_cw)
                else:
                    menu.addAction(correct_act)
                    menu.addSeparator()

            if click_cf is not None and bool(click_cf.property(PROP_IS_SOFT_CUT)):
                sc_cid = str(click_cf.property(PROP_CLIP_ID) or "")
                if sc_cid:
                    first_act = menu.actions()[0] if menu.actions() else None
                    restore_act = QAction("Restore Cut", menu)
                    restore_act.triggered.connect(lambda _chk=False, c=sc_cid: self.restore_soft_cut_requested.emit(c))
                    purge_act = QAction("Permanently Remove Cut", menu)
                    purge_act.triggered.connect(lambda _chk=False, c=sc_cid: self.purge_soft_cut_requested.emit(c))
                    if first_act is not None:
                        menu.insertAction(first_act, restore_act)
                        menu.insertAction(first_act, purge_act)
                        menu.insertSeparator(first_act)
                    else:
                        menu.addAction(restore_act)
                        menu.addAction(purge_act)
                        menu.addSeparator()
            elif click_cf is not None and bool(click_cf.property(PROP_IS_PAUSE_BADGE)):
                p_cid = str(click_cf.property(PROP_CLIP_ID) or "")
                p_gs = float(click_cf.property(PROP_PAUSE_START) or 0.0)
                p_ge = float(click_cf.property(PROP_PAUSE_END) or 0.0)
                if p_cid and p_ge > p_gs + 0.05:
                    first_act = menu.actions()[0] if menu.actions() else None
                    trim_p_act = QAction(f"Trim Pause to {self._long_pause_target_sec:.2f}s", menu)
                    trim_p_act.triggered.connect(
                        lambda _chk=False, c=p_cid, gs=p_gs, ge=p_ge: self.pause_trim_requested.emit(c, gs, ge)
                    )
                    batch_p_act = QAction("Shorten All Long Pauses...", menu)
                    batch_p_act.triggered.connect(lambda _chk=False: self.shorten_all_pauses_requested.emit())
                    if first_act is not None:
                        menu.insertAction(first_act, trim_p_act)
                        menu.insertAction(first_act, batch_p_act)
                        menu.insertSeparator(first_act)
                    else:
                        menu.addAction(trim_p_act)
                        menu.addAction(batch_p_act)
                        menu.addSeparator()
            elif (
                self._spellchecker is not None
                and not (
                    click_cf is not None
                    and (
                        bool(click_cf.property(PROP_IS_SILENCE))
                        or bool(click_cf.property(PROP_IS_SOFT_CUT))
                        or bool(click_cf.property(PROP_IS_PAUSE_BADGE))
                    )
                )
            ):
                if main_win is not None:
                    self._spellchecker.refresh_from_window(main_win)
                block = click_cur.block()
                if block.isValid():
                    pos_in_blk = click_pos - block.position()
                    spell_issue = self._spellchecker.find_issue_at(block.text(), pos_in_blk)
                    if spell_issue is not None:
                        first_act = menu.actions()[0] if menu.actions() else None
                        spell_actions: List[QAction] = []
                        suggestions = self._spellchecker.get_suggestions(spell_issue.word, max_suggestions=5)
                        if suggestions:
                            bold_font = QFont(menu.font())
                            bold_font.setBold(True)
                            for sug in suggestions:
                                s_act = QAction(sug, menu)
                                s_act.setFont(bold_font)
                                s_act.triggered.connect(
                                    lambda _chk=False, bp=block.position(), iss=spell_issue, rep=sug: (
                                        self._replace_spell_issue(bp, iss, rep)
                                    )
                                )
                                spell_actions.append(s_act)
                        else:
                            no_sug = QAction("No spelling suggestions", menu)
                            no_sug.setEnabled(False)
                            spell_actions.append(no_sug)

                        def _add_to_gloss(_chk: bool = False, w: str = spell_issue.word) -> None:
                            add_word_to_glossary(w, main_window=main_win)
                            self.refresh_spellcheck(main_window=main_win, added_word=w)

                        def _ignore_word(_chk: bool = False, w: str = spell_issue.word) -> None:
                            ignore_word_for_session(w)
                            self.refresh_spellcheck(main_window=main_win)

                        add_gl_act = QAction(f'Add "{spell_issue.word}" to Glossary', menu)
                        add_gl_act.triggered.connect(_add_to_gloss)
                        ign_act = QAction(f'Ignore "{spell_issue.word}" (This Session)', menu)
                        ign_act.triggered.connect(_ignore_word)

                        if first_act is not None:
                            for act in spell_actions:
                                menu.insertAction(first_act, act)
                            menu.insertSeparator(first_act)
                            menu.insertAction(first_act, add_gl_act)
                            menu.insertAction(first_act, ign_act)
                            menu.insertSeparator(first_act)
                        else:
                            for act in spell_actions:
                                menu.addAction(act)
                            menu.addSeparator()
                            menu.addAction(add_gl_act)
                            menu.addAction(ign_act)
                            menu.addSeparator()
        if header_entry is None and cur.hasSelection() and hasattr(main_win, "add_to_glossary"):
            sel_txt = cur.selectedText().replace("\u2029", " ").strip()
            if sel_txt:
                menu.addSeparator()
                gloss_act = QAction("Add Selected Text to Glossary", menu)
                gloss_act.triggered.connect(lambda _chk=False, t=sel_txt: main_win.add_to_glossary(t))
                menu.addAction(gloss_act)
        if header_entry is None and (hasattr(main_win, "open_find_replace") or hasattr(main_win, "open_find_dialog")):
            menu.addSeparator()
            find_act = QAction("Find and Replace...\tCtrl+F", menu)
            find_act.triggered.connect(
                lambda _chk=False: (
                    main_win.open_find_replace()
                    if hasattr(main_win, "open_find_replace")
                    else main_win.open_find_dialog()
                )
            )
            menu.addAction(find_act)

        if header_entry is not None:
            cid = str(header_entry.get("clip_id") or "")
            meta = dict(self._clip_meta.get(cid, {}))
            info = {
                "is_audio": bool(cid),
                "clip_id": cid,
                "speaker": str(header_entry.get("speaker") or meta.get("speaker") or ""),
                "track_role": str(header_entry.get("track_role") or meta.get("track_role") or TRACK_ROLE_INTERVIEW),
                "word_start": float(header_entry.get("source_start", 0.0)),
            }
        else:
            info = self.active_audio_info()

        if header_entry is None:
            cmt_act = QAction("Add Comment / Producer Note...\tCtrl+M", menu)
            cmt_act.triggered.connect(lambda _chk=False: self.add_comment_requested.emit())
            menu.addAction(cmt_act)

            fmt_menu = menu.addMenu("Format")
            b_act = QAction("Bold\tCtrl+B", fmt_menu)
            b_act.triggered.connect(lambda _chk=False: self.toggle_selection_bold())
            fmt_menu.addAction(b_act)
            i_act = QAction("Italic\tCtrl+I", fmt_menu)
            i_act.triggered.connect(lambda _chk=False: self.toggle_selection_italic())
            fmt_menu.addAction(i_act)
            u_act = QAction("Underline\tCtrl+U", fmt_menu)
            u_act.triggered.connect(lambda _chk=False: self.toggle_selection_underline())
            fmt_menu.addAction(u_act)
            hl_menu = fmt_menu.addMenu("Highlight")
            for hl_key in VALID_HIGHLIGHT_COLORS:
                h_act = QAction(HIGHLIGHT_PALETTE[hl_key]["label"], hl_menu)
                h_act.triggered.connect(lambda _chk=False, c=hl_key: self.apply_selection_highlight(c))
                hl_menu.addAction(h_act)
            hl_menu.addSeparator()
            hl_clr = QAction("Clear Highlight", hl_menu)
            hl_clr.triggered.connect(lambda _chk=False: self.apply_selection_highlight(""))
            hl_menu.addAction(hl_clr)

        if info.get("is_audio"):
            cid = str(info["clip_id"])
            cur_spk = str(info.get("speaker") or "")
            w_start = float(info.get("word_start", 0.0))

            if header_entry is None:
                menu.addSeparator()
                spk_target_menu = menu.addMenu("Speaker")
                clip_target_menu = menu.addMenu("Clip && Audio")
            else:
                spk_target_menu = menu
                clip_target_menu = menu

            ren_act = QAction("Relabel Speaker...", spk_target_menu)
            ren_act.triggered.connect(
                lambda _chk=False, c=cid, s=cur_spk: self.speaker_relabel_requested.emit(c, s, "")
            )
            spk_target_menu.addAction(ren_act)

            # Collect existing project speakers + saved Station Voice Profiles for 1-click assignment
            existing_spks: List[str] = []
            seen_spks: set[str] = set()
            for m in self._clip_meta.values():
                sn = str(m.get("speaker") or "").strip()
                if sn and sn.lower() not in seen_spks and sn.lower() != cur_spk.strip().lower():
                    seen_spks.add(sn.lower())
                    existing_spks.append(sn)
            vp_names: List[str] = []
            try:
                vp_store = getattr(main_win, "voice_profile_store", None)
                profiles = vp_store.list_profiles() if vp_store is not None else []
                for prof in profiles:
                    p_name = str(getattr(prof, "name", "") or getattr(prof, "speaker_name", "") or "").strip()
                    if p_name and p_name.lower() not in seen_spks:
                        seen_spks.add(p_name.lower())
                        vp_names.append(p_name)
            except Exception:
                pass

            if existing_spks or vp_names:
                assign_menu = spk_target_menu.addMenu("Assign Speaker / Voice Profile")
                for spk_name in existing_spks:
                    s_act = QAction(spk_name, assign_menu)
                    s_act.triggered.connect(
                        lambda _chk=False, c=cid, old_s=cur_spk, new_s=spk_name: self.speaker_relabel_requested.emit(
                            c, old_s, new_s
                        )
                    )
                    assign_menu.addAction(s_act)
                if existing_spks and vp_names:
                    assign_menu.addSeparator()
                for p_name in vp_names:
                    p_act = QAction(f"{p_name} (Voice Profile)", assign_menu)
                    p_act.triggered.connect(
                        lambda _chk=False, c=cid, old_s=cur_spk, new_s=p_name: self.speaker_relabel_requested.emit(
                            c, old_s, new_s
                        )
                    )
                    assign_menu.addAction(p_act)

            if hasattr(main_win, "open_manage_voice_profiles_dialog"):
                mvp_act = QAction("Manage Voice Profiles...", spk_target_menu)
                mvp_act.triggered.connect(main_win.open_manage_voice_profiles_dialog)
                spk_target_menu.addAction(mvp_act)

            if header_entry is not None:
                menu.addSeparator()
            play_act = QAction("Play Clip", clip_target_menu)
            play_act.triggered.connect(lambda _chk=False, c=cid: self.clip_play_requested.emit(c))
            clip_target_menu.addAction(play_act)

            trim_act = QAction("Trim Audio...", clip_target_menu)
            trim_act.triggered.connect(lambda _chk=False, c=cid: self.clip_trim_requested.emit(c))
            clip_target_menu.addAction(trim_act)

            open_act = QAction("Open Source at Timestamp", clip_target_menu)
            open_act.triggered.connect(lambda _chk=False, c=cid, ws=w_start: self.open_source_requested.emit(c, ws))
            clip_target_menu.addAction(open_act)

            role_menu = clip_target_menu.addMenu("Track Role")
            cur_role = str(info.get("track_role") or TRACK_ROLE_INTERVIEW)
            for role in VALID_TRACK_ROLES:
                act = QAction(role, role_menu)
                act.setCheckable(True)
                act.setChecked(cur_role == role)
                act.triggered.connect(
                    lambda _chk=False, r=role, c=cid: self.clip_role_change_requested.emit(c, r)
                )
                role_menu.addAction(act)

            if header_entry is None and self._is_cursor_inside_audio(self.textCursor()):
                split_act = QAction("Split Clip Here (Insert Narration)", clip_target_menu)
                split_act.triggered.connect(self.split_audio_at_cursor)
                clip_target_menu.addAction(split_act)

            clip_target_menu.addSeparator()
            move_up_act = QAction("Move Clip Earlier\tAlt+Up", clip_target_menu)
            move_up_act.triggered.connect(lambda _chk=False, c=cid: self.clip_move_requested.emit(c, -1))
            clip_target_menu.addAction(move_up_act)

            move_dn_act = QAction("Move Clip Later\tAlt+Down", clip_target_menu)
            move_dn_act.triggered.connect(lambda _chk=False, c=cid: self.clip_move_requested.emit(c, 1))
            clip_target_menu.addAction(move_dn_act)

        if header_entry is None:
            sil_pauses_menu = menu.addMenu("Silence && Pauses")
            sel_audio_dur = self.selected_audio_duration() if cur.hasSelection() else 0.0
            if sel_audio_dur >= MIN_SILENCE_DURATION:
                rep_act = QAction(
                    f"Delete && Replace with Silence ({format_silence_duration(sel_audio_dur)})",
                    sil_pauses_menu,
                )
                rep_act.triggered.connect(lambda _chk=False: self.delete_selection_replace_with_silence())
                sil_pauses_menu.addAction(rep_act)
                if self._delete_replace_with_silence:
                    col_act = QAction("Delete && Collapse Space", sil_pauses_menu)
                    col_act.triggered.connect(lambda _chk=False: self.textCursor().removeSelectedText())
                    sil_pauses_menu.addAction(col_act)
                sil_pauses_menu.addSeparator()

            def_dur = self._default_silence_sec
            ins_def = QAction(f"Insert Silence ({format_silence_duration(def_dur)})", sil_pauses_menu)
            ins_def.triggered.connect(lambda _chk=False, d=def_dur: self.insert_silence_at_cursor(d))
            sil_pauses_menu.addAction(ins_def)

            sil_menu = sil_pauses_menu.addMenu("Insert Silence Preset")
            for preset in SILENCE_DURATION_PRESETS:
                p_act = QAction(format_silence_duration(preset), sil_menu)
                p_act.triggered.connect(lambda _chk=False, d=preset: self.insert_silence_at_cursor(d))
                sil_menu.addAction(p_act)
            sil_menu.addSeparator()
            cust_act = QAction("Custom...", sil_menu)
            cust_act.triggered.connect(lambda _chk=False: self._prompt_custom_silence_and_insert())
            sil_menu.addAction(cust_act)

            sil_pauses_menu.addSeparator()
            shorten_all_act = QAction("Shorten All Long Pauses...", sil_pauses_menu)
            shorten_all_act.triggered.connect(lambda _chk=False: self.shorten_all_pauses_requested.emit())
            sil_pauses_menu.addAction(shorten_all_act)

            sec_div_act = QAction("Insert Story / Section Divider...", menu)
            sec_div_act.triggered.connect(lambda _chk=False: self._prompt_and_insert_section_divider())
            menu.addAction(sec_div_act)

            disp_menu = menu.addMenu("Display")
            show_sil_act = QAction("Show Silence Markers", disp_menu)
            show_sil_act.setCheckable(True)
            show_sil_act.setChecked(bool(self._show_silence_markers))
            show_sil_act.toggled.connect(lambda checked: self.toggle_silence_markers_requested.emit(bool(checked)))
            disp_menu.addAction(show_sil_act)

            show_cuts_act = QAction("Show Deleted Cuts (Strikethrough)", disp_menu)
            show_cuts_act.setCheckable(True)
            show_cuts_act.setChecked(bool(self._show_deleted_cuts))
            show_cuts_act.toggled.connect(lambda checked: self.toggle_deleted_cuts_requested.emit(bool(checked)))
            disp_menu.addAction(show_cuts_act)

            show_pauses_act = QAction("Show Long-Pause Indicators", disp_menu)
            show_pauses_act.setCheckable(True)
            show_pauses_act.setChecked(bool(self._show_long_pauses))
            show_pauses_act.toggled.connect(lambda checked: self.toggle_long_pauses_requested.emit(bool(checked)))
            disp_menu.addAction(show_pauses_act)

        menu.exec(event.globalPos())
