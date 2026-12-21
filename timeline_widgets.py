"""Radio & TV Story Segmenter — Timeline Ruler, Track Views, Playhead, Overview & Canvas Widgets.

Contains:
- WaveformEnvelope: Subclass of list holding waveform peaks and precomputed multi-resolution pyramid levels.
- build_waveform_pyramid: Multi-resolution downsampling pyramid generator for fast waveform rendering.
- TimelineCanvas: Interactive timeline widget rendering time rulers, waveform audio envelopes,
  video thumbnail strips, story segment blocks, fade envelope handles, and playhead cursor.
- TimelineResizeHandle: Drag-handle allowing vertical timeline resizing with persistent geometry.
- TimelineOverviewBar: High-level overview strip featuring mini story segment blocks and draggable viewport pill.
- TimelineWidget: Composite container widget combining TimelineCanvas, TimelineOverviewBar, and TimelineResizeHandle.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
import math
from pathlib import Path
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

try:
    import numpy as np
    HAVE_NUMPY = True
except ImportError:
    np = None
    HAVE_NUMPY = False

from PySide6.QtCore import QLineF, QPointF, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QToolTip, QVBoxLayout, QWidget

from core_utils import (
    INTERNAL_APP_ID,
    calculate_fade_curve_factor,
    calculate_fade_out_factor,
    extract_dropped_file_paths,
)
from theme_tokens import ThemeTokens
from story_widgets import StoryFadesChangeCommand

from waveform_envelope import WaveformEnvelope, build_waveform_pyramid
from timeline_overview_widget import TimelineResizeHandle, TimelineOverviewBar
from timeline_painter import (
    _FADE_STEPS,
    _FADE_IN_CURVE_TABLES,
    _FADE_OUT_CURVE_TABLES,
    render_waveform_buffer as _render_waveform_buffer_impl,
    paint_timeline_canvas as _paint_timeline_canvas_impl,
)
from timeline_context_menus import show_timeline_context_menu, show_selection_context_menu
from timeline_snap import (
    snap_time as _snap_time_impl, find_edge_at_pos as _find_edge_impl,
    find_fade_handle_at_pos as _find_fade_impl, find_story_at_time as _find_story_impl,
    is_near_playhead as _is_near_playhead_impl, get_timeline_hover_info as _get_timeline_hover_impl,
    format_selection_drag_info as _format_sel_drag_impl, format_edge_drag_info as _format_edge_drag_impl,
)


def _handle_media_drag_event(event, drop_signal=None):
    paths = extract_dropped_file_paths(event.mimeData())
    if paths:
        if drop_signal is not None:
            drop_signal.emit(paths[0])
        event.setDropAction(Qt.DropAction.CopyAction)
        event.acceptProposedAction()
        event.accept()
    else:
        event.ignore()


class TimelineCanvas(QWidget):
    positionClicked = Signal(float)
    scrubPositionChanged = Signal(float)
    storyRegionUpdated = Signal(int, float, float)
    newRegionStarted = Signal(float, float)
    newRegionUpdated = Signal(float, float)
    multiSelectionChanged = Signal(list)
    dragOperationFinished = Signal()
    scrollOffsetChanged = Signal(float)
    zoomChanged = Signal()
    mediaDropped = Signal(str)
    selectionRangeChanged = Signal(object, object)
    storyCreatedFromSelection = Signal(float, float)
    storyClicked = Signal(int)
    storyDoubleClicked = Signal(int)
    storyContextMenuRequested = Signal(object, float, int)
    storyEdgeDragStarted = Signal(int, str)
    storyEdgeTrimmed = Signal(int, str, float)
    storyClipReordered = Signal(int, int)
    storyClipReorderHoverChanged = Signal(int, int)

    RULER_HEIGHT = 24
    SB_CLIP_HEADER_HEIGHT = 24
    EDGE_HANDLE_THRESHOLD = 8
    CURSOR_GRAB_THRESHOLD = 12
    DRAG_PIXEL_THRESHOLD = 5

    def __init__(self, parent=None, tokens=None):
        super().__init__(parent)
        self.tokens = tokens if tokens is not None else ThemeTokens()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.duration = 1
        self.position = 0
        self.skip_seconds = 5
        self.is_playing = False
        self.audio_file_name = None

        self.selection_start = None
        self.selection_end = None
        self.is_right_dragging = False
        self.active_selection_handle = None
        self.active_fade_target = None  # Tuple: (story_index, 'fade_in' | 'fade_out')
        self._fade_drag_start_val = 0.0
        self.show_audio_fades = False
        self.enable_magnetic_snapping = False
        self.story_builder_mode = False
        self.sb_enable_edge_drag = True
        self.sb_drag_cut_mode = "safer"
        self.narration_markers = []
        self._sb_drag_start_x = None
        self._sb_drag_start_t = 0.0
        self._sb_did_drag = False
        self._sb_hover_edge = None
        self._sb_edge_drag = None
        self._sb_edge_drag_delta = 0.0
        self._sb_reorder_candidate = None
        self._sb_reorder_drag = None
        self._sb_hover_reorder_idx = None
        self._sb_reorder_cursor_x = 0.0
        self._sb_reorder_grab_offset_x = 0.0
        self._sb_reorder_autoscroll_dir = 0
        self._sb_reorder_autoscroll_timer = QTimer(self)
        self._sb_reorder_autoscroll_timer.setInterval(30)
        self._sb_reorder_autoscroll_timer.timeout.connect(self._on_sb_reorder_autoscroll_tick)
        self._sb_preview_peaks = []
        self._sb_preview_span_sec = 0.0
        self._sb_last_preview_peaks = []
        self._sb_last_preview_span_sec = 0.0
        self._sb_preview_segments = []
        self._sb_preview_eff_start = 0.0
        self._sb_preview_eff_end = 0.0
        self._sb_max_extend_sec = None
        self._last_tooltip_text = ""

        self.stories = []
        self.waveform_peaks = []
        self.waveform_levels = []
        self.waveform_pps = None
        self.waveform_progress_pct = None
        self.thumbnail_progress_pct = None
        self.video_thumbnails = []
        self.is_video = False
        self.show_waveform = True
        self.show_thumbnails = True
        self.thumbnail_position = "below"
        self.selected_story_indices = []
        self.transcript_selection_range = None

        self.zoom_level = 1.0
        self.min_zoom = 1.0
        self.max_zoom = 300.0
        self.scroll_offset = 0.0

        self.is_panning = False
        self.pan_start_x = 0
        self.pan_start_offset = 0.0

        self.is_left_down = False
        self.is_scrubbing = False
        self._right_down_x = None
        self._right_drag_moved = False
        self._right_started_new_selection = False

        self.active_edge_target = None

        self.waveform_pixmap = None
        self.pixmap_dirty = True
        self._resizing_active = False
        self._resize_debounce_timer = QTimer(self)
        self._resize_debounce_timer.setSingleShot(True)
        self._resize_debounce_timer.timeout.connect(self._on_resize_debounce_timeout)
        self.buffered_total_width = 0
        self._last_rendered_width = 0
        self._last_rendered_height = 0
        self._last_rendered_scroll = None
        self._last_rendered_zoom = None

        # Drag performance optimization caches & event rate limiter
        self._last_drag_throttle_time = 0.0
        self._cached_story_snap_points = []
        self._fade_fill_brush_sel = QColor(0, 0, 0, 85)
        self._fade_fill_brush_unsel = QColor(0, 0, 0, 55)
        self._fade_in_ramp_pen_sel = QPen(QColor("#38bdf8"), 1.2)
        self._fade_in_ramp_pen_unsel = QPen(QColor("#7dd3fc"), 1.2)
        self._fade_out_ramp_pen_sel = QPen(QColor("#f43f5e"), 1.2)
        self._fade_out_ramp_pen_unsel = QPen(QColor("#fb7185"), 1.2)
        self._fade_in_handle_pen_sel = QPen(QColor("#38bdf8").darker(130), 1)
        self._fade_in_handle_pen_unsel = QPen(QColor("#60a5fa").darker(130), 1)
        self._fade_in_handle_brush_sel = QColor("#38bdf8")
        self._fade_in_handle_brush_unsel = QColor("#60a5fa")
        self._fade_out_handle_pen_sel = QPen(QColor("#f43f5e").darker(130), 1)
        self._fade_out_handle_pen_unsel = QPen(QColor("#f87171").darker(130), 1)
        self._fade_out_handle_brush_sel = QColor("#f43f5e")
        self._fade_out_handle_brush_unsel = QColor("#f87171")

        # Background generation activity indicators
        self.active_background_tasks = set()
        self.background_status_text = ""
        self.show_background_banner = False
        self._background_delay_timer = QTimer(self)
        self._background_delay_timer.setSingleShot(True)
        self._background_delay_timer.setInterval(100)
        self._background_delay_timer.timeout.connect(self._activate_background_banner)

        self.setMinimumHeight(120)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)

    def set_is_video(self, is_video: bool):
        self.is_video = bool(is_video)
        self.pixmap_dirty = True
        self.update()

    def set_background_generation_active(self, task_name: str, active: bool):
        """Set generation state for 'waveform' or 'thumbnails'."""
        if active:
            self.active_background_tasks.add(task_name)
            self.show_background_banner = True
            if self._background_delay_timer.isActive():
                self._background_delay_timer.stop()
        else:
            self.active_background_tasks.discard(task_name)
            if task_name == "thumbnails":
                self.thumbnail_progress_pct = None
            if not self.active_background_tasks:
                self._background_delay_timer.stop()
                self.show_background_banner = False
                self.background_status_text = ""
                self.pixmap_dirty = True
                self.update()
                return

        self._update_background_status_text()
        self.pixmap_dirty = True
        self.update()

    def _activate_background_banner(self):
        if self.active_background_tasks:
            self.show_background_banner = True
            self._update_background_status_text()
            self.pixmap_dirty = True
            self.update()

    def set_thumbnail_progress(self, pct: Optional[int]):
        """Update live percentage progress (1-99) for background video thumbnail extraction."""
        self.thumbnail_progress_pct = int(pct) if (pct is not None and int(pct) > 0) else None
        self._update_background_status_text()
        self.pixmap_dirty = True
        self.update()

    def _update_background_status_text(self):
        win = self.window()
        is_es = getattr(win, "language", "en") == "es"
        labels = []
        if "waveform" in self.active_background_tasks:
            wf_lbl = "forma de onda" if is_es else "audio waveform"
            if getattr(self, "waveform_progress_pct", None):
                wf_lbl += f" ({self.waveform_progress_pct}%)"
            labels.append(wf_lbl)
        if "thumbnails" in self.active_background_tasks:
            th_lbl = "miniaturas de video" if is_es else "video thumbnails"
            if getattr(self, "thumbnail_progress_pct", None):
                th_lbl += f" ({self.thumbnail_progress_pct}%)"
            labels.append(th_lbl)
        if labels:
            prefix = "Generando " if is_es else "Generating "
            sep = " y " if is_es else " and "
            self.background_status_text = f"{prefix}{sep.join(labels)}..."
        else:
            self.background_status_text = ""

    def set_sb_edge_preview_data(
        self,
        peaks,
        span_sec: float,
        segments,
        eff_start: float,
        eff_end: float,
        max_extend_sec: Optional[float] = None,
    ):
        """Store decoded handle peaks, source segments, and optional same-source outward clamp."""
        self._sb_preview_peaks = list(peaks or [])
        self._sb_preview_span_sec = max(0.0, float(span_sec or 0.0))
        self._sb_preview_segments = list(segments or [])
        self._sb_preview_eff_start = float(eff_start or 0.0)
        self._sb_preview_eff_end = float(eff_end or 0.0)
        self._sb_max_extend_sec = None if max_extend_sec is None else max(0.0, float(max_extend_sec))
        self.update()

    def _sb_find_clip_edge(self, pos_x: float, width: int) -> Optional[Tuple[int, str]]:
        """Disambiguate clip edge hitboxes, prioritizing the currently selected clip's edges.

        When a clip is selected, its left/right borders take priority across `±thresh` so
        grabbing the selected clip's left border to extend it never accidentally trims the
        preceding clip's end. Otherwise falls back to side-of-seam disambiguation:
        left of seam = Clip A 'end', right of seam = Clip B 'start'.
        """
        if not self.stories or width <= 0:
            return None
        sel_indices = getattr(self, "selected_story_indices", None) or []
        if len(sel_indices) == 1:
            s_idx = int(sel_indices[0])
            if 0 <= s_idx < len(self.stories):
                st_sel = self.stories[s_idx]
                x_l = self.time_to_x(st_sel.start, width)
                x_r = self.time_to_x(st_sel.end, width)
                clip_w = max(0.0, x_r - x_l)
                thresh = min(8.0, clip_w * 0.25)
                if thresh > 0.0:
                    dist_l = abs(pos_x - x_l)
                    dist_r = abs(pos_x - x_r)
                    if dist_l <= thresh and dist_l <= dist_r:
                        return (s_idx, "start")
                    if dist_r <= thresh:
                        return (s_idx, "end")
        for idx, st in enumerate(self.stories):
            x_l = self.time_to_x(st.start, width)
            x_r = self.time_to_x(st.end, width)
            clip_w = max(0.0, x_r - x_l)
            thresh = min(8.0, clip_w * 0.25)
            if thresh <= 0.0:
                continue
            if x_r - thresh <= pos_x < x_r:
                return (idx, "end")
            if x_l <= pos_x <= x_l + thresh:
                return (idx, "start")
        return None

    def _sb_find_clip_reorder_target(
        self,
        pos_x: float,
        pos_y: float,
        width: int,
        *,
        force_alt: bool = False,
    ) -> Optional[int]:
        """Return the Story Builder clip index eligible for drag-to-reorder at `(pos_x, pos_y)`.

        Triggers on the top clip header/badge strip (`RULER_HEIGHT < y <= RULER_HEIGHT + SB_CLIP_HEADER_HEIGHT`)
        or anywhere in the clip body when `Alt` is held (`force_alt=True`).
        """
        if not getattr(self, "story_builder_mode", False) or len(self.stories) < 2 or width <= 0:
            return None
        if pos_y <= self.RULER_HEIGHT:
            return None
        if not force_alt:
            if pos_y > self.RULER_HEIGHT + self.SB_CLIP_HEADER_HEIGHT:
                return None
            if getattr(self, "show_audio_fades", False) and self.find_fade_handle_at_pos(pos_x, pos_y, width):
                return None
        t = max(0.0, min(self.duration, self.x_to_time(pos_x, width)))
        return self.find_story_at_time(t)

    def _sb_compute_reorder_slot(self, pos_x: float, width: int) -> int:
        """Compute the nearest 0..N insertion boundary slot for `pos_x` using clip midpoints."""
        if not self.stories or width <= 0:
            return 0
        for idx, st in enumerate(self.stories):
            mid_x = self.time_to_x((float(st.start) + float(st.end)) * 0.5, width)
            if pos_x < mid_x:
                return idx
        return len(self.stories)

    def _sb_format_reorder_tooltip(self, src_idx: int, target_slot: int) -> str:
        """Build a concise user-facing tooltip for an active clip reorder drag."""
        src_lbl = getattr(self.stories[src_idx], "title", "Clip") if 0 <= src_idx < len(self.stories) else "Clip"
        if target_slot in (src_idx, src_idx + 1):
            return f"Release to keep {src_lbl} here"
        if target_slot <= 0:
            return f"Move {src_lbl} to start"
        if target_slot >= len(self.stories):
            return f"Move {src_lbl} to end"
        tgt_lbl = getattr(self.stories[target_slot], "title", "Clip")
        return f"Move {src_lbl} before {tgt_lbl}"

    def _update_sb_reorder_autoscroll(self, pos_x: float, width: int) -> None:
        """Start or stop gentle horizontal edge auto-scroll when dragging a clip on a zoomed timeline."""
        if self._sb_reorder_drag is None or self.zoom_level <= 1.001 or width <= 0:
            self._sb_reorder_autoscroll_dir = 0
            if self._sb_reorder_autoscroll_timer.isActive():
                self._sb_reorder_autoscroll_timer.stop()
            return
        edge_zone = 24.0
        if pos_x < edge_zone:
            new_dir = -1
        elif pos_x > float(width) - edge_zone:
            new_dir = 1
        else:
            new_dir = 0
        self._sb_reorder_autoscroll_dir = new_dir
        if new_dir != 0:
            if not self._sb_reorder_autoscroll_timer.isActive():
                self._sb_reorder_autoscroll_timer.start()
        elif self._sb_reorder_autoscroll_timer.isActive():
            self._sb_reorder_autoscroll_timer.stop()

    def _on_sb_reorder_autoscroll_tick(self) -> None:
        """Advance viewport scroll smoothly while dragging a clip near the left/right edge."""
        if self._sb_reorder_drag is None or self._sb_reorder_autoscroll_dir == 0 or self.zoom_level <= 1.001:
            self._sb_reorder_autoscroll_dir = 0
            if self._sb_reorder_autoscroll_timer.isActive():
                self._sb_reorder_autoscroll_timer.stop()
            return
        prev_off = float(self.scroll_offset)
        step_sec = max(0.05, float(self.visible_duration()) * 0.035)
        self.scroll_offset = prev_off + (self._sb_reorder_autoscroll_dir * step_sec)
        self.clamp_scroll_offset()
        if abs(float(self.scroll_offset) - prev_off) < 1e-6:
            return
        src_idx, old_slot = self._sb_reorder_drag
        new_slot = self._sb_compute_reorder_slot(self._sb_reorder_cursor_x, self.width())
        self._sb_reorder_drag = (src_idx, new_slot)
        if new_slot != old_slot:
            self.storyClipReorderHoverChanged.emit(src_idx, new_slot)
        self.update()

    def cancel_sb_reorder_drag(self) -> bool:
        """Cancel any active or pending Story Builder clip reorder drag and reset visual state."""
        had_drag = self._sb_reorder_drag is not None or self._sb_reorder_candidate is not None
        self._sb_reorder_autoscroll_dir = 0
        if self._sb_reorder_autoscroll_timer.isActive():
            self._sb_reorder_autoscroll_timer.stop()
        if not had_drag:
            return False
        was_active = self._sb_reorder_drag is not None
        self._sb_reorder_drag = None
        self._sb_reorder_candidate = None
        self.is_left_down = False
        self._sb_did_drag = False
        self.unsetCursor()
        QToolTip.hideText()
        if was_active:
            self.storyClipReorderHoverChanged.emit(-1, -1)
        self.update()
        return True

    def cancel_active_drags(self) -> bool:
        """Cancel any active timeline drag/pan/trim/reorder state safely (e.g. on focus loss or hide)."""
        cancelled = self.cancel_sb_reorder_drag()
        if self._sb_edge_drag is not None:
            self._sb_edge_drag = None
            self._sb_edge_drag_delta = 0.0
            self._sb_preview_peaks = []
            self._sb_preview_segments = []
            cancelled = True
        if self.is_right_dragging or self.active_edge_target or self.active_fade_target or self.is_panning or self.is_left_down or self.is_scrubbing:
            self.is_right_dragging = False
            self.active_selection_handle = None
            self.active_edge_target = None
            self.active_fade_target = None
            self.is_panning = False
            self.is_left_down = False
            self.is_scrubbing = False
            cancelled = True
        if cancelled:
            self.unsetCursor()
            QToolTip.hideText()
            self.update()
        return cancelled

    def focusOutEvent(self, event):
        self.cancel_active_drags()
        super().focusOutEvent(event)

    def hideEvent(self, event):
        self.cancel_active_drags()
        super().hideEvent(event)

    def leaveEvent(self, event):
        if getattr(self, "story_builder_mode", False) and self._sb_hover_reorder_idx is not None:
            self._sb_hover_reorder_idx = None
            if self._sb_reorder_drag is None and self._sb_edge_drag is None:
                self.unsetCursor()
            self.update()
        super().leaveEvent(event)

    def mouseDoubleClickEvent(self, event):
        if getattr(self, "story_builder_mode", False) and event.button() == Qt.MouseButton.LeftButton:
            t = max(0.0, min(self.duration, self.x_to_time(event.position().x(), self.width())))
            story_idx = self.find_story_at_time(t)
            if story_idx is not None:
                self.storyDoubleClicked.emit(story_idx)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def dragEnterEvent(self, event): _handle_media_drag_event(event)
    def dragMoveEvent(self, event): _handle_media_drag_event(event)
    def dragLeaveEvent(self, event): event.accept()
    def dropEvent(self, event): _handle_media_drag_event(event, self.mediaDropped)

    def set_audio_filename(self, filename):
        self.audio_file_name = filename
        self.pixmap_dirty = True
        self.update()

    def set_duration(self, duration):
        self.duration = max(1, duration)
        # Upper limit on zoom level: clamp minimum visible window to 0.25s across all file lengths
        min_visible_seconds = 0.25
        self.max_zoom = max(1.0, float(self.duration) / min_visible_seconds)
        self.clamp_scroll_offset()
        self.zoomChanged.emit()
        self.pixmap_dirty = True
        self.update()

    def set_position(self, position):
        self.position = position
        self.ensure_position_visible(self.position)
        self.update()

    def set_playing_state(self, is_playing):
        self.is_playing = is_playing

    def ensure_position_visible(self, target_time):
        if self.zoom_level <= 1.0:
            return

        vis_dur = self.visible_duration()
        old_offset = self.scroll_offset

        if self.is_playing:
            win = self.window()
            if win is not None and not getattr(win, "follow_playhead", True):
                return
            desired_offset = target_time - (vis_dur / 2.0)
            max_offset = max(0.0, float(self.duration or 0.0) - vis_dur)
            desired_offset = max(0.0, min(max_offset, desired_offset))
            # Throttle zoomed follow-playhead waveform re-rasterization to >=2px shift & ~30fps
            min_dt = (vis_dur / float(max(1, self.width()))) * 2.0
            now_mono = time.monotonic()
            last_mono = getattr(self, "_last_follow_scroll_mono", 0.0)
            if abs(desired_offset - old_offset) < min_dt and (now_mono - last_mono) < 0.08:
                return
            if (now_mono - last_mono) < 0.033 and abs(desired_offset - old_offset) < (vis_dur * 0.25):
                return
            self._last_follow_scroll_mono = now_mono
            self.scroll_offset = desired_offset
            self.clamp_scroll_offset()
        else:
            view_start = self.scroll_offset
            view_end = self.scroll_offset + vis_dur
            margin = vis_dur * 0.05
            if target_time < (view_start + margin) or target_time > (view_end - margin):
                self.scroll_offset = target_time - (vis_dur / 2.0)
                self.clamp_scroll_offset()

        if self.scroll_offset != old_offset:
            self.scrollOffsetChanged.emit(self.scroll_offset)
            self.pixmap_dirty = True

    def clear_selection_range(self):
        """Clear active timeline drag selection range without affecting committed stories."""
        self.selection_start = None
        self.selection_end = None
        self.selectionRangeChanged.emit(None, None)
        self.update()

    def set_transcript_selection_range(self, start, end):
        self.transcript_selection_range = None if (start is None or end is None) else (max(0.0, float(start)), min(self.duration, float(end)))
        self.update()

    def set_stories(self, stories, selected_indices=None):
        self.stories = stories
        self.selected_story_indices = selected_indices if selected_indices is not None else []
        self._cached_story_snap_points = [(idx, float(s.start), float(s.end)) for idx, s in enumerate(self.stories or [])]
        self.update()

    def set_waveform_peaks(self, peaks, levels=None):
        self.waveform_peaks = peaks or []
        self.waveform_pps = None
        self.waveform_progress_pct = None
        if levels is not None:
            self.waveform_levels = levels
        elif getattr(peaks, "waveform_levels", None):
            self.waveform_levels = peaks.waveform_levels
        else:
            self.waveform_levels = build_waveform_pyramid(self.waveform_peaks) if self.waveform_peaks else []
        self.pixmap_dirty = True
        self.update()

    def set_progressive_waveform_peaks(self, peaks, pps: float, pct: int = 0):
        self.waveform_peaks = peaks or []
        self.waveform_levels = [self.waveform_peaks]
        self.waveform_pps = float(pps) if pps > 0 else None
        self.waveform_progress_pct = int(pct) if pct > 0 else None
        self._update_background_status_text()
        self.pixmap_dirty = True
        self.update()

    def set_timeline_views(self, show_waveform=True, show_thumbnails=True):
        self.show_waveform = bool(show_waveform)
        self.show_thumbnails = bool(show_thumbnails)
        self.pixmap_dirty = True
        self.update()

    def set_video_thumbnails(self, thumbnails):
        loaded = []
        for t, src in (thumbnails or []):
            if isinstance(src, QPixmap):
                pix = src
            elif isinstance(src, QImage):
                pix = QPixmap.fromImage(src) if not src.isNull() else QPixmap()
            else:
                pix = QPixmap(str(src))
            if not pix.isNull():
                loaded.append((float(t), pix))
        self.video_thumbnails = loaded
        self.thumbnail_progress_pct = None
        self.pixmap_dirty = True
        self.update()

    def set_skip_seconds(self, seconds):
        self.skip_seconds = max(1, int(seconds))

    def visible_duration(self):
        return self.duration / self.zoom_level

    def clamp_scroll_offset(self):
        max_offset = max(0.0, self.duration - self.visible_duration())
        self.scroll_offset = max(0.0, min(max_offset, self.scroll_offset))
        self.scrollOffsetChanged.emit(self.scroll_offset)

    def time_to_x(self, time_val, width):
        if self.visible_duration() <= 0:
            return 0
        return ((time_val - self.scroll_offset) / self.visible_duration()) * width

    def x_to_time(self, x_val, width):
        ratio = x_val / max(1, width)
        return self.scroll_offset + (ratio * self.visible_duration())

    def snap_time(self, raw_time: float, exclude_story_idx: int = None, width: int = None, pixel_threshold: int = 10) -> float:
        return _snap_time_impl(self, raw_time, exclude_story_idx, width, pixel_threshold)

    FADE_HANDLE_THRESHOLD = 12

    def find_edge_at_pos(self, pos_x, width):
        return _find_edge_impl(self, pos_x, width)

    def find_fade_handle_at_pos(self, pos_x, pos_y, width):
        return _find_fade_impl(self, pos_x, pos_y, width)

    def find_story_at_time(self, time):
        return _find_story_impl(self, time)

    def is_near_playhead(self, pos_x, width):
        return _is_near_playhead_impl(self, pos_x, width)

    def set_zoom(self, new_zoom, center_x=None, focus_time=None):
        width = max(1, self.width())
        if focus_time is None:
            # Anchor zoom around the active cursor position (self.position)
            focus_time = getattr(self, "position", 0.0)
            if focus_time is None:
                focus_time = 0.0

        if center_x is None:
            # Keep the active cursor at its current screen x position, or center if off-screen
            cur_x = self.time_to_x(focus_time, width)
            if 0 <= cur_x <= width:
                center_x = cur_x
            else:
                center_x = width / 2.0

        self.zoom_level = max(self.min_zoom, min(self.max_zoom, new_zoom))

        new_visible = self.visible_duration()
        ratio = center_x / max(1, width)
        self.scroll_offset = focus_time - (ratio * new_visible)

        self.clamp_scroll_offset()
        self.zoomChanged.emit()
        self.scrollOffsetChanged.emit(self.scroll_offset)
        self.pixmap_dirty = True
        self.update()

    def _on_resize_debounce_timeout(self):
        self._resizing_active = False
        self.pixmap_dirty = True
        self.update()

    def resizeEvent(self, event):
        if self.waveform_pixmap is not None and not self.waveform_pixmap.isNull():
            self._resizing_active = True
            self._resize_debounce_timer.start(80)
        else:
            self.pixmap_dirty = True
        super().resizeEvent(event)

    def wheelEvent(self, event):
        # 1. Check for horizontal scrolling (trackpad 2-finger horizontal gesture, horizontal tilt/side wheel, or Shift+vertical wheel)
        h_delta_px = event.pixelDelta().x() if hasattr(event, "pixelDelta") else 0
        h_delta_angle = event.angleDelta().x() if hasattr(event, "angleDelta") else 0
        v_delta_angle = event.angleDelta().y() if hasattr(event, "angleDelta") else 0
        v_delta_px = event.pixelDelta().y() if hasattr(event, "pixelDelta") else 0
        modifiers = event.modifiers()

        is_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        # Explicit horizontal input (horizontal scroll wheel or trackpad 2-finger horizontal pan)
        if h_delta_px != 0 or h_delta_angle != 0:
            if h_delta_px != 0:
                pan_dt = (h_delta_px / max(1, self.width())) * self.visible_duration()
                self.scroll_offset -= pan_dt
            else:
                pan_dt = (h_delta_angle / 120.0) * (self.visible_duration() * 0.1)
                self.scroll_offset -= pan_dt
            self.clamp_scroll_offset()
            self.scrollOffsetChanged.emit(self.scroll_offset)
            self.pixmap_dirty = True
            self.update()
            event.accept()
            return

        # Shift + vertical wheel -> horizontal scrolling
        if is_shift:
            if v_delta_px != 0:
                pan_dt = (v_delta_px / max(1, self.width())) * self.visible_duration()
                self.scroll_offset -= pan_dt
            else:
                pan_dt = (v_delta_angle / 120.0) * (self.visible_duration() * 0.1)
                self.scroll_offset -= pan_dt
            self.clamp_scroll_offset()
            self.scrollOffsetChanged.emit(self.scroll_offset)
            self.pixmap_dirty = True
            self.update()
            event.accept()
            return

        # Vertical scroll wheel / standard wheel -> Zoom centered on active cursor
        if v_delta_angle != 0:
            factor = 1.15 ** (abs(v_delta_angle) / 120.0)
            if v_delta_angle > 0:
                self.set_zoom(self.zoom_level * factor)
            else:
                self.set_zoom(self.zoom_level / factor)
            event.accept()
            return

        super().wheelEvent(event)

    def mousePressEvent(self, event):
        self.setFocus()
        pos_x = event.position().x()
        pos_y = event.position().y()
        width = self.width()

        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = True
            self.pan_start_x = pos_x
            self.pan_start_offset = self.scroll_offset
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        # --- FADE ENVELOPE HANDLE INTERACTION (Left-click drag only) ---
        if event.button() == Qt.MouseButton.LeftButton:
            fade_hit = self.find_fade_handle_at_pos(pos_x, event.position().y(), width)
            if fade_hit:
                self.active_fade_target = fade_hit
                idx, f_type = fade_hit
                self._fade_drag_start_val = getattr(self.stories[idx], f_type, 0.0)
                self.setCursor(Qt.CursorShape.SizeHorCursor)
                event.accept()
                return

        # --- RIGHT-CLICK: Drag Selection, Handle Adjustments, or Context Menu ---
        if event.button() == Qt.MouseButton.RightButton:
            curr_t = max(0.0, min(self.duration, self.x_to_time(pos_x, width)))
            if getattr(self, "story_builder_mode", False):
                gpos = event.globalPosition().toPoint() if hasattr(event, "globalPosition") else event.globalPos()
                s_idx = self.find_story_at_time(curr_t)
                if s_idx is not None:
                    self.selected_story_indices = [s_idx]
                    self.storyClicked.emit(s_idx)
                    self.update()
                self.storyContextMenuRequested.emit(gpos, curr_t, s_idx if s_idx is not None else -1)
                event.accept()
                return
            self._right_down_x = pos_x
            self._right_drag_moved = False
            self._right_started_new_selection = False

            if self.selection_start is not None and self.selection_end is not None:
                x_start = self.time_to_x(self.selection_start, width)
                x_end = self.time_to_x(self.selection_end, width)
                x_min, x_max = min(x_start, x_end), max(x_start, x_end)
                near_min = abs(pos_x - x_min) <= self.EDGE_HANDLE_THRESHOLD
                near_max = abs(pos_x - x_max) <= self.EDGE_HANDLE_THRESHOLD
                if near_min or near_max:
                    self.active_selection_handle = (
                        ("start" if x_start <= x_end else "end") if near_min else ("end" if x_start <= x_end else "start")
                    )
                    self.is_right_dragging = True
                    self.setCursor(Qt.CursorShape.SizeHorCursor)
                    event.accept()
                    return
                if x_min < pos_x < x_max:
                    self._show_selection_context_menu(event.globalPosition().toPoint() if hasattr(event, "globalPosition") else event.globalPos())
                    event.accept()
                    return

            edge_hit = self.find_edge_at_pos(pos_x, width)
            if edge_hit:
                self.active_edge_target = edge_hit
                self.setCursor(Qt.CursorShape.SizeHorCursor)
                event.accept()
                return

            self._right_started_new_selection = True
            self.selection_start = curr_t
            self.selection_end = curr_t
            self.active_selection_handle = "end"
            self.is_right_dragging = True
            event.accept()
            return

        # --- LEFT-CLICK: Continuous Audio Scrubbing & Playhead Navigation ---
        # Story boundaries cannot be moved by left-clicking/dragging handles.
        # Use right-click + drag on handles or the Set Story Start/End buttons.
        if event.button() == Qt.MouseButton.LeftButton:
            time = max(0, min(self.duration, self.x_to_time(pos_x, width)))
            if getattr(self, "story_builder_mode", False):
                # Clicking a Story / Section Divider pill badge jumps directly to that section
                for pill_rect, sec_t, sec_cid in getattr(self, "_sb_section_pill_rects", ()) or ():
                    if pill_rect.contains(float(pos_x), float(pos_y)):
                        self._sb_clicked_section_clip_id = sec_cid or None
                        self.position = max(0.0, min(self.duration, float(sec_t)))
                        self.positionClicked.emit(self.position)
                        self.update()
                        event.accept()
                        return
                is_alt = bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
                edge = (
                    self._sb_find_clip_edge(pos_x, width)
                    if (getattr(self, "sb_enable_edge_drag", True) and not is_alt)
                    else None
                )
                if edge is not None:
                    self._sb_preview_peaks = []
                    self._sb_preview_span_sec = 0.0
                    self._sb_preview_segments = []
                    self._sb_edge_drag = (edge[0], edge[1], pos_x)
                    self._sb_edge_drag_delta = 0.0
                    self._sb_reorder_candidate = None
                    self._sb_reorder_drag = None
                    self.setCursor(Qt.CursorShape.SizeHorCursor)
                    self.storyEdgeDragStarted.emit(edge[0], edge[1])
                    self.update()
                    event.accept()
                    return
                reorder_idx = self._sb_find_clip_reorder_target(pos_x, pos_y, width, force_alt=is_alt)
                self._sb_reorder_candidate = (reorder_idx, pos_x) if reorder_idx is not None else None
                self._sb_reorder_drag = None
                in_ruler = event.position().y() <= self.RULER_HEIGHT
                ruler_only = bool(getattr(self, "sb_ruler_only_seek", False))
                self._sb_click_in_ruler = in_ruler
                self._sb_drag_start_x = pos_x
                self._sb_drag_start_t = time
                self._sb_did_drag = False
                self.is_left_down = True
                self.is_scrubbing = False
                if ((not ruler_only) or in_ruler) and not is_alt:
                    self.position = time
                    self.positionClicked.emit(time)
                self.update()
                event.accept()
                return
            self.position = time
            self.is_left_down = True
            self.is_scrubbing = True
            self.positionClicked.emit(time)
            self.scrubPositionChanged.emit(time)
            story_idx = self.find_story_at_time(time)
            if story_idx is not None:
                self.storyClicked.emit(story_idx)
            self.update()
            event.accept()
            return

    def mouseMoveEvent(self, event):
        pos_x = event.position().x()
        width = self.width()

        # Check if an active drag or pan operation is underway
        is_active_drag = bool(
            self.is_panning
            or self.is_right_dragging
            or (self.is_left_down and self.is_scrubbing)
            or self.active_fade_target
            or self.active_edge_target
            or self._sb_edge_drag is not None
            or self._sb_reorder_drag is not None
        )

        if is_active_drag:
            # 60 FPS (16ms) rate limiting for continuous drag & scrub calculations
            now = time.perf_counter()
            if now - self._last_drag_throttle_time < 0.016:
                event.accept()
                return
            self._last_drag_throttle_time = now

        if getattr(self, "story_builder_mode", False):
            if self._sb_edge_drag is not None:
                e_idx, e_side, orig_x = self._sb_edge_drag
                delta_sec = ((pos_x - orig_x) / max(1, width)) * self.visible_duration()
                clamped_at_neighbor = False
                story_obj = self.stories[e_idx] if 0 <= e_idx < len(self.stories) else None
                is_sil_story = bool(getattr(story_obj, "sb_is_silence", False)) if story_obj is not None else False
                if is_sil_story and story_obj is not None:
                    cur_dur = max(0.05, float(story_obj.end) - float(story_obj.start))
                    if e_side == "start":
                        delta_sec = min(delta_sec, max(0.0, cur_dur - 0.05))
                    else:
                        delta_sec = max(delta_sec, -max(0.0, cur_dur - 0.05))
                max_ext = getattr(self, "_sb_max_extend_sec", None)
                if max_ext is not None:
                    if e_side == "start" and delta_sec < -max_ext:
                        delta_sec = -max_ext
                        clamped_at_neighbor = True
                    elif e_side == "end" and delta_sec > max_ext:
                        delta_sec = max_ext
                        clamped_at_neighbor = True
                self._sb_edge_drag_delta = delta_sec
                lbl = getattr(story_obj, "title", "Clip") if story_obj is not None else "Clip"
                side_txt = "End" if e_side == "end" else "Start"
                is_ext = (e_side == "start" and delta_sec < -0.02) or (e_side == "end" and delta_sec > 0.02)
                if is_sil_story and story_obj is not None:
                    cur_dur = max(0.05, float(story_obj.end) - float(story_obj.start))
                    new_dur = max(0.05, cur_dur - delta_sec if e_side == "start" else cur_dur + delta_sec)
                    tip = f"Silence: {new_dur:.2f}s ({new_dur - cur_dur:+.2f}s)"
                else:
                    tip = f"{lbl} ({side_txt}): {delta_sec:+.2f}s"
                    if clamped_at_neighbor:
                        tip += (
                            " — contiguous split (right-click to Heal Split)"
                            if (max_ext is not None and max_ext <= 0.02)
                            else " — reached adjacent clip boundary"
                        )
                    elif is_ext and self._sb_preview_segments:
                        if e_side == "start":
                            r_s = max(0.0, self._sb_preview_eff_start + delta_sec)
                            r_e = self._sb_preview_eff_start
                        else:
                            r_s = self._sb_preview_eff_end
                            r_e = self._sb_preview_eff_end + delta_sec
                        try:
                            from assembly.source_bin import extract_transcript_snippet
                            snip, _spk, _w = extract_transcript_snippet({"segments": self._sb_preview_segments}, r_s, r_e)
                            if snip:
                                tip += f' — recovering: "{snip[:60]}"'
                        except Exception:
                            pass
                    elif (e_side == "start" and delta_sec > 0.02) or (e_side == "end" and delta_sec < -0.02):
                        tip += " (trimming)"
                QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                self.update()
                event.accept()
                return
            if self._sb_reorder_drag is not None:
                src_idx, old_slot = self._sb_reorder_drag
                self._sb_reorder_cursor_x = float(pos_x)
                target_slot = self._sb_compute_reorder_slot(pos_x, width)
                self._sb_reorder_drag = (src_idx, target_slot)
                if target_slot != old_slot:
                    self.storyClipReorderHoverChanged.emit(src_idx, target_slot)
                self._update_sb_reorder_autoscroll(pos_x, width)
                tip = self._sb_format_reorder_tooltip(src_idx, target_slot)
                QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                self.update()
                event.accept()
                return
            if self.is_left_down:
                if self._sb_reorder_candidate is not None:
                    cand_idx, cand_x = self._sb_reorder_candidate
                    if abs(pos_x - cand_x) >= self.DRAG_PIXEL_THRESHOLD:
                        target_slot = self._sb_compute_reorder_slot(pos_x, width)
                        if 0 <= cand_idx < len(self.stories):
                            src_left_x = float(self.time_to_x(self.stories[cand_idx].start, width))
                            self._sb_reorder_grab_offset_x = max(0.0, float(cand_x) - src_left_x)
                        else:
                            self._sb_reorder_grab_offset_x = 0.0
                        self._sb_reorder_cursor_x = float(pos_x)
                        self._sb_reorder_drag = (cand_idx, target_slot)
                        self._sb_reorder_candidate = None
                        self._sb_did_drag = True
                        if self.selection_start is not None or self.selection_end is not None:
                            self.selection_start = None
                            self.selection_end = None
                            self.selectionRangeChanged.emit(None, None)
                        self.setCursor(Qt.CursorShape.ClosedHandCursor)
                        self.storyClipReorderHoverChanged.emit(cand_idx, target_slot)
                        self._update_sb_reorder_autoscroll(pos_x, width)
                        tip = self._sb_format_reorder_tooltip(cand_idx, target_slot)
                        QToolTip.showText(event.globalPosition().toPoint(), tip, self)
                        self.update()
                    event.accept()
                    return
                if (
                    getattr(self, "sb_drag_cut_mode", "safer") != "disabled"
                    and self._sb_drag_start_x is not None
                    and abs(pos_x - self._sb_drag_start_x) >= self.DRAG_PIXEL_THRESHOLD
                ):
                    self._sb_did_drag = True
                    cur_t = max(0.0, min(self.duration, self.x_to_time(pos_x, width)))
                    self.selection_start = min(self._sb_drag_start_t, cur_t)
                    self.selection_end = max(self._sb_drag_start_t, cur_t)
                    self.selectionRangeChanged.emit(self.selection_start, self.selection_end)
                    self.update()
                event.accept()
                return
            pos_y_sb = event.position().y()
            hover = self._sb_find_clip_edge(pos_x, width)
            if hover != self._sb_hover_edge:
                self._sb_hover_edge = hover
                if hover is not None:
                    self._sb_hover_reorder_idx = None
                    self.setCursor(Qt.CursorShape.SizeHorCursor)
                    h_idx, h_side = hover
                    lbl = getattr(self.stories[h_idx], "title", "Clip") if 0 <= h_idx < len(self.stories) else "Clip"
                    side_txt = "End" if h_side == "end" else "Start"
                    QToolTip.showText(event.globalPosition().toPoint(), f"Trim/Extend {lbl} ({side_txt})", self)
                else:
                    self.unsetCursor()
                self.update()
            if hover is None:
                reorder_hover = self._sb_find_clip_reorder_target(pos_x, pos_y_sb, width, force_alt=False)
                if reorder_hover != self._sb_hover_reorder_idx:
                    self._sb_hover_reorder_idx = reorder_hover
                    if reorder_hover is not None:
                        self.setCursor(Qt.CursorShape.OpenHandCursor)
                        lbl = getattr(self.stories[reorder_hover], "title", "Clip") if 0 <= reorder_hover < len(self.stories) else "Clip"
                        QToolTip.showText(event.globalPosition().toPoint(), f"Drag to reorder {lbl}", self)
                    else:
                        self.unsetCursor()
                    self.update()
                if reorder_hover is not None:
                    event.accept()
                    return

        if self.is_panning:
            dx = pos_x - self.pan_start_x
            dt = (dx / max(1, width)) * self.visible_duration()
            self.scroll_offset = self.pan_start_offset - dt
            self.clamp_scroll_offset()
            self.update()
            event.accept()
            return

        # --- RIGHT-CLICK DRAG: Update Selection Region and Handles ---
        if self.is_right_dragging:
            if not self._check_right_drag(pos_x):
                event.accept()
                return
            raw_time = max(0.0, min(self.duration, self.x_to_time(pos_x, width)))
            curr_time = self.snap_time(raw_time, width=width)
            if self.active_selection_handle == "start":
                self.selection_start = curr_time
            elif self.active_selection_handle == "end":
                self.selection_end = curr_time

            s = min(self.selection_start, self.selection_end)
            e = max(self.selection_start, self.selection_end)
            self.selectionRangeChanged.emit(s, e)
            self.update()

            tip_text, stat_text = _format_sel_drag_impl(s, e)
            top_win = self.window() if hasattr(self, "window") else self
            QToolTip.showText(event.globalPosition().toPoint(), tip_text, top_win or self)
            if hasattr(top_win, "statusBar") and top_win.statusBar():
                top_win.statusBar().showMessage(stat_text)
            event.accept()
            return

        # --- LEFT-CLICK DRAG: Continuous Audio Scrubbing ---
        if self.is_left_down and self.is_scrubbing:
            raw_time = max(0, min(self.duration, self.x_to_time(pos_x, width)))
            curr_time = self.snap_time(raw_time, width=width)
            self.scrubPositionChanged.emit(curr_time)
            event.accept()
            return

        # --- FADE HANDLE DRAG ---
        if self.active_fade_target:
            idx, f_type = self.active_fade_target
            if 0 <= idx < len(self.stories):
                story = self.stories[idx]
                story_dur = max(0.01, story.end - story.start)
                raw_time = max(0.0, min(self.duration, self.x_to_time(pos_x, width)))
                curr_time = self.snap_time(raw_time, width=width)
                if f_type == "fade_in":
                    max_in = max(0.0, story_dur - getattr(story, "fade_out", 0.0))
                    story.fade_in = round(max(0.0, min(max_in, curr_time - story.start)), 2)
                elif f_type == "fade_out":
                    max_out = max(0.0, story_dur - getattr(story, "fade_in", 0.0))
                    story.fade_out = round(max(0.0, min(max_out, story.end - curr_time)), 2)
                self.update()
            event.accept()
            return

        if self.active_edge_target:
            if not self._check_right_drag(pos_x):
                event.accept()
                return
            idx, edge_type = self.active_edge_target
            if 0 <= idx < len(self.stories):
                raw_time = max(0, min(self.duration, self.x_to_time(pos_x, width)))
                curr_time = self.snap_time(raw_time, exclude_story_idx=idx, width=width)
                story = self.stories[idx]

                if edge_type == 'start':
                    new_start = min(curr_time, story.end - 0.1)
                    # Emit before mutating shared Story so undo snapshot captures original boundary
                    self.storyRegionUpdated.emit(idx, new_start, story.end)
                    story.start = new_start
                elif edge_type == 'end':
                    new_end = max(curr_time, story.start + 0.1)
                    self.storyRegionUpdated.emit(idx, story.start, new_end)
                    story.end = new_end

                if hasattr(self, "_cached_story_snap_points"):
                    self._cached_story_snap_points = [(i, float(s.start), float(s.end)) for i, s in enumerate(self.stories)]
                self.update()

                tip_text, stat_text = _format_edge_drag_impl(story, edge_type, curr_time)
                top_win = self.window() if hasattr(self, "window") else self
                QToolTip.showText(event.globalPosition().toPoint(), tip_text, top_win or self)
                if hasattr(top_win, "statusBar") and top_win.statusBar():
                    top_win.statusBar().showMessage(stat_text)

            event.accept()
            return

        pos_y = event.position().y()
        edge_hit = self.find_edge_at_pos(pos_x, width)
        fade_hit = self.find_fade_handle_at_pos(pos_x, pos_y, width)

        if self.is_near_playhead(pos_x, width) or edge_hit or fade_hit:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.unsetCursor()

        if not (self.is_panning or self.is_left_down or self.is_right_dragging or self.active_edge_target or self.active_fade_target):
            tooltip_text, status_text = _get_timeline_hover_impl(self, pos_x, pos_y, width)

            if tooltip_text:
                if tooltip_text != getattr(self, "_last_tooltip_text", ""):
                    self._last_tooltip_text = tooltip_text
                    top_win = self.window() if hasattr(self, "window") else self
                    QToolTip.showText(event.globalPosition().toPoint(), tooltip_text, top_win or self)
                    if status_text and hasattr(top_win, "statusBar") and top_win.statusBar():
                        top_win.statusBar().showMessage(status_text)
            else:
                if getattr(self, "_last_tooltip_text", ""):
                    self._last_tooltip_text = ""
                    QToolTip.hideText()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.active_fade_target:
            idx, f_type = self.active_fade_target
            self.active_fade_target = None
            self.unsetCursor()
            if 0 <= idx < len(self.stories):
                win = self.window()
                curr_val = getattr(self.stories[idx], f_type, 0.0)
                if abs(curr_val - self._fade_drag_start_val) >= 0.01:
                    if f_type == "fade_in":
                        old_in, new_in = self._fade_drag_start_val, curr_val
                        old_out, new_out = self.stories[idx].fade_out, self.stories[idx].fade_out
                    else:
                        old_in, new_in = self.stories[idx].fade_in, self.stories[idx].fade_in
                        old_out, new_out = self._fade_drag_start_val, curr_val
                    curr_curve = getattr(self.stories[idx], "fade_curve", "linear") or "linear"
                    if hasattr(win, "undo_stack"):
                        win.undo_stack.push(
                            StoryFadesChangeCommand(
                                win, idx, old_in, old_out, new_in, new_out,
                                old_curve=curr_curve, new_curve=curr_curve,
                            )
                        )
                    elif hasattr(win, "schedule_project_save"):
                        win.schedule_project_save()
                    elif getattr(win, "project_file", None) and hasattr(win, "save_project"):
                        win.save_project(force=False)
                if hasattr(win, "refresh_story_list"):
                    win.refresh_story_list()
            self.update()
            event.accept()
            return
        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = False
            self.unsetCursor()
            event.accept()
            return

        # --- RIGHT-CLICK RELEASE: Finalize Selection Boundaries ---
        if event.button() == Qt.MouseButton.RightButton:
            gpos = event.globalPosition().toPoint() if hasattr(event, "globalPosition") else event.globalPos()
            if self.is_right_dragging:
                self.is_right_dragging = False
                self.active_selection_handle = None
                self.unsetCursor()
                if not self._right_drag_moved:
                    if self._right_started_new_selection:
                        self.selection_start = None
                        self.selection_end = None
                        self.selectionRangeChanged.emit(None, None)
                        self.update()
                        self._show_timeline_context_menu(gpos, event.position().x())
                    else:
                        self._show_selection_context_menu(gpos)
                elif self.selection_start is not None and self.selection_end is not None:
                    s, e = min(self.selection_start, self.selection_end), max(self.selection_start, self.selection_end)
                    self.selection_start, self.selection_end = s, e
                    self.selectionRangeChanged.emit(s, e)
                    self.update()
                event.accept()
                return

            if self.active_edge_target:
                self.active_edge_target = None
                self.unsetCursor()
                if self._right_drag_moved:
                    self.dragOperationFinished.emit()
                else:
                    self._show_timeline_context_menu(gpos, event.position().x())
                event.accept()
                return

        # --- LEFT-CLICK RELEASE: Finalize Audio Scrubbing ---
        if event.button() == Qt.MouseButton.LeftButton:
            if getattr(self, "story_builder_mode", False) and self._sb_edge_drag is not None:
                e_idx, e_side, _orig_x = self._sb_edge_drag
                delta = float(self._sb_edge_drag_delta)
                self._sb_last_preview_peaks = list(self._sb_preview_peaks or [])
                self._sb_last_preview_span_sec = float(self._sb_preview_span_sec or 0.0)
                self._sb_edge_drag = None
                self._sb_edge_drag_delta = 0.0
                self._sb_preview_peaks = []
                self._sb_preview_segments = []
                self.unsetCursor()
                self.update()
                if abs(delta) >= 0.02:
                    self.storyEdgeTrimmed.emit(e_idx, e_side, delta)
                event.accept()
                return
            if getattr(self, "story_builder_mode", False) and self._sb_reorder_drag is not None:
                src_idx, target_slot = self._sb_reorder_drag
                self._sb_reorder_autoscroll_dir = 0
                if self._sb_reorder_autoscroll_timer.isActive():
                    self._sb_reorder_autoscroll_timer.stop()
                self._sb_reorder_drag = None
                self._sb_reorder_candidate = None
                self.is_left_down = False
                self._sb_did_drag = False
                self.unsetCursor()
                QToolTip.hideText()
                self.storyClipReorderHoverChanged.emit(-1, -1)
                self.update()
                if target_slot not in (src_idx, src_idx + 1):
                    self.storyClipReordered.emit(src_idx, target_slot)
                event.accept()
                return
            if getattr(self, "story_builder_mode", False) and self.is_left_down:
                self._sb_reorder_candidate = None
                self.is_left_down = False
                ruler_only = bool(getattr(self, "sb_ruler_only_seek", False))
                in_ruler = bool(getattr(self, "_sb_click_in_ruler", True))
                if not self._sb_did_drag:
                    self.selection_start = None
                    self.selection_end = None
                    self.selectionRangeChanged.emit(None, None)
                    if (not ruler_only) or in_ruler:
                        self.positionClicked.emit(self._sb_drag_start_t)
                    if (not ruler_only) or (not in_ruler):
                        story_idx = self.find_story_at_time(self._sb_drag_start_t)
                        self.selected_story_indices = [story_idx] if story_idx is not None else []
                        if story_idx is not None:
                            self.storyClicked.emit(story_idx)
                    self.update()
                elif self.selection_start is not None and self.selection_end is not None:
                    self.selectionRangeChanged.emit(self.selection_start, self.selection_end)
                    self.update()
                event.accept()
                return
            if self.is_left_down:
                self.is_left_down = False
                self.is_scrubbing = False
                event.accept()
                return

        super().mouseReleaseEvent(event)

    def _check_right_drag(self, pos_x: float) -> bool:
        if not self._right_drag_moved:
            if self._right_down_x is not None and abs(pos_x - self._right_down_x) < 5.0:
                return False
            self._right_drag_moved = True
        return True

    def _show_timeline_context_menu(self, global_pos, pos_x):
        show_timeline_context_menu(self, global_pos, pos_x)

    def _show_selection_context_menu(self, global_pos):
        show_selection_context_menu(self, global_pos)

    def keyPressEvent(self, event):
        main_win = self.window()
        mods = event.modifiers()
        is_ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        is_shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        is_alt = bool(mods & Qt.KeyboardModifier.AltModifier)
        if event.matches(QKeySequence.StandardKey.Copy) or (
            is_ctrl and is_shift and not is_alt and event.key() == Qt.Key.Key_C
        ):
            tview = getattr(main_win, "transcript_view", None)
            fn_name = "copy_selection_as_daw_wav" if is_shift else "copy_highlighted_selection"
            fn = getattr(tview, fn_name, None)
            if fn and fn():
                event.accept()
                return

        if getattr(self, "story_builder_mode", False):
            if event.matches(QKeySequence.StandardKey.Undo):
                if hasattr(main_win, "_trigger_undo"):
                    main_win._trigger_undo()
                    event.accept()
                    return
            if event.matches(QKeySequence.StandardKey.Redo):
                if hasattr(main_win, "_trigger_redo"):
                    main_win._trigger_redo()
                    event.accept()
                    return
            if event.key() == Qt.Key.Key_Escape and (
                self.cancel_sb_reorder_drag()
                or (self._sb_edge_drag is not None and self.cancel_active_drags())
            ):
                event.accept()
                return
            if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace, Qt.Key.Key_Escape):
                super().keyPressEvent(event)
                return

        undo_stack = getattr(main_win, "undo_stack", None)
        if undo_stack:
            if event.matches(QKeySequence.StandardKey.Undo):
                undo_stack.undo()
                event.accept()
                return
            if event.matches(QKeySequence.StandardKey.Redo):
                undo_stack.redo()
                event.accept()
                return

        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            # If there is a selected/highlighted story, delete it directly from the timeline
            if hasattr(main_win, "delete_selected_story") and getattr(main_win, "current_selected_story_indices", None):
                main_win.delete_selected_story()
                event.accept()
                return
            if self.selected_story_indices and hasattr(main_win, "delete_selected_story"):
                if hasattr(main_win, "apply_story_selection_indices"):
                    main_win.apply_story_selection_indices(self.selected_story_indices, seek=False)
                main_win.delete_selected_story()
                event.accept()
                return
            # If there is an active timeline drag selection range without a selected story, clear it
            if self.selection_start is not None or self.selection_end is not None:
                self.selection_start = None
                self.selection_end = None
                self.selectionRangeChanged.emit(None, None)
                self.update()
                event.accept()
                return

        if event.key() == Qt.Key.Key_Escape:
            cleared = False
            if self.selection_start is not None or self.selection_end is not None:
                self.clear_selection_range()
                cleared = True
            if hasattr(main_win, "apply_story_selection_indices") and getattr(main_win, "current_selected_story_indices", None):
                main_win.apply_story_selection_indices([])
                cleared = True
            if cleared:
                event.accept()
                return

        if event.key() in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.set_zoom(self.zoom_level * 1.2)
            event.accept()
            return

        if event.key() == Qt.Key.Key_Minus:
            self.set_zoom(self.zoom_level / 1.2)
            event.accept()
            return

        if event.key() == Qt.Key.Key_A or (event.key() == Qt.Key.Key_Left and event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.scroll_offset -= self.visible_duration() * 0.1
            self.clamp_scroll_offset()
            self.update()
            event.accept()
            return

        if event.key() == Qt.Key.Key_D or (event.key() == Qt.Key.Key_Right and event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.scroll_offset += self.visible_duration() * 0.1
            self.clamp_scroll_offset()
            self.update()
            event.accept()
            return

        if event.key() == Qt.Key.Key_Left:
            self.positionClicked.emit(max(0, self.position - self.skip_seconds))
            event.accept()
            return

        if event.key() == Qt.Key.Key_Right:
            self.positionClicked.emit(min(self.duration, self.position + self.skip_seconds))
            event.accept()
            return

        if event.key() == Qt.Key.Key_Home:
            self.positionClicked.emit(0)
            event.accept()
            return

        if event.key() == Qt.Key.Key_End:
            self.positionClicked.emit(self.duration)
            event.accept()
            return

        super().keyPressEvent(event)

    def set_thumbnail_position(self, position):
        if position in ("above", "below") and self.thumbnail_position != position:
            self.thumbnail_position = position
            self.pixmap_dirty = True
            self.update()

    def render_waveform_buffer(self, width, height):
        return _render_waveform_buffer_impl(self, width, height)

    def paintEvent(self, event):
        painter = QPainter(self)
        if not painter.isActive():
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        try:
            _paint_timeline_canvas_impl(self, painter, event)
        finally:
            painter.end()


class TimelineWidget(QWidget):
    mediaDropped = Signal(str)

    def __init__(self, parent=None, tokens=None):
        super().__init__(parent)
        self.tokens = tokens if tokens is not None else getattr(parent, "tokens", ThemeTokens())
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.canvas = TimelineCanvas(self, tokens=self.tokens)
        self.overview_bar = TimelineOverviewBar(self.canvas, parent=self, tokens=self.tokens)
        self.scrollbar = self.overview_bar
        self.resize_handle = TimelineResizeHandle(self)

        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.overview_bar)
        layout.addWidget(self.resize_handle)

        settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        try:
            self.setFixedHeight(max(90, min(500, int(settings.value("timeline_height", 140)))))
        except (ValueError, TypeError):
            self.setFixedHeight(140)

        self.canvas.scrollOffsetChanged.connect(self.update_scrollbar_from_canvas)
        self.canvas.mediaDropped.connect(self.mediaDropped.emit)
        self.canvas.zoomChanged.connect(self.update_scrollbar_range)
        self.scrollbar.valueChanged.connect(self.update_canvas_from_scrollbar)

        self.selectionRangeChanged = self.canvas.selectionRangeChanged
        self.storyCreatedFromSelection = self.canvas.storyCreatedFromSelection
        self.storyClicked = self.canvas.storyClicked
        self.storyDoubleClicked = self.canvas.storyDoubleClicked
        self.storyContextMenuRequested = self.canvas.storyContextMenuRequested
        self.storyEdgeDragStarted = self.canvas.storyEdgeDragStarted
        self.storyEdgeTrimmed = self.canvas.storyEdgeTrimmed
        self.storyClipReordered = self.canvas.storyClipReordered
        self.storyClipReorderHoverChanged = self.canvas.storyClipReorderHoverChanged

        self.is_internal_scrollbar_update = False
        self.update_scrollbar_range()

    def set_is_video(self, is_video: bool):
        if hasattr(self, "canvas") and hasattr(self.canvas, "set_is_video"):
            self.canvas.set_is_video(is_video)

    def set_background_generation_active(self, task_name: str, active: bool):
        if hasattr(self, "canvas") and hasattr(self.canvas, "set_background_generation_active"):
            self.canvas.set_background_generation_active(task_name, active)

    def set_sb_edge_preview_data(
        self,
        peaks,
        span_sec: float,
        segments,
        eff_start: float,
        eff_end: float,
        max_extend_sec: Optional[float] = None,
    ):
        """Forward decoded handle peaks, source segments, and outward clamp to the inner TimelineCanvas."""
        if hasattr(self, "canvas") and hasattr(self.canvas, "set_sb_edge_preview_data"):
            self.canvas.set_sb_edge_preview_data(
                peaks,
                span_sec,
                segments,
                eff_start,
                eff_end,
                max_extend_sec=max_extend_sec,
            )

    def _sb_find_clip_edge(self, pos_x: float, width: int) -> Optional[Tuple[int, str]]:
        """Disambiguate clip edge hitboxes, prioritizing the currently selected clip's edges.

        When a clip is selected, its left/right borders take priority across `±thresh` so
        grabbing the selected clip's left border to extend it never accidentally trims the
        preceding clip's end. Otherwise falls back to side-of-seam disambiguation:
        left of seam = Clip A 'end', right of seam = Clip B 'start'.
        """
        if not self.stories or width <= 0:
            return None
        sel_indices = getattr(self, "selected_story_indices", None) or []
        if len(sel_indices) == 1:
            s_idx = int(sel_indices[0])
            if 0 <= s_idx < len(self.stories):
                st_sel = self.stories[s_idx]
                x_l = self.time_to_x(st_sel.start, width)
                x_r = self.time_to_x(st_sel.end, width)
                clip_w = max(0.0, x_r - x_l)
                thresh = min(8.0, clip_w * 0.25)
                if thresh > 0.0:
                    dist_l = abs(pos_x - x_l)
                    dist_r = abs(pos_x - x_r)
                    if dist_l <= thresh and dist_l <= dist_r:
                        return (s_idx, "start")
                    if dist_r <= thresh:
                        return (s_idx, "end")
        for idx, st in enumerate(self.stories):
            x_l = self.time_to_x(st.start, width)
            x_r = self.time_to_x(st.end, width)
            clip_w = max(0.0, x_r - x_l)
            thresh = min(8.0, clip_w * 0.25)
            if thresh <= 0.0:
                continue
            if x_r - thresh <= pos_x < x_r:
                return (idx, "end")
            if x_l <= pos_x <= x_l + thresh:
                return (idx, "start")
        return None

    def mouseDoubleClickEvent(self, event):
        if getattr(self, "story_builder_mode", False) and event.button() == Qt.MouseButton.LeftButton:
            t = max(0.0, min(self.duration, self.x_to_time(event.position().x(), self.width())))
            story_idx = self.find_story_at_time(t)
            if story_idx is not None:
                self.storyDoubleClicked.emit(story_idx)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def dragEnterEvent(self, event): _handle_media_drag_event(event)
    def dragMoveEvent(self, event): _handle_media_drag_event(event)
    def dragLeaveEvent(self, event): event.accept()
    def dropEvent(self, event): _handle_media_drag_event(event, self.mediaDropped)

    def update_scrollbar_range(self):
        self.is_internal_scrollbar_update = True
        total = int(self.canvas.duration * 1000)
        visible = int(self.canvas.visible_duration() * 1000)

        self.scrollbar.setRange(0, max(0, total - visible))
        self.scrollbar.setPageStep(visible)
        self.scrollbar.setSingleStep(max(100, visible // 10))
        self.is_internal_scrollbar_update = False
        self.update_scrollbar_from_canvas(self.canvas.scroll_offset)

    def update_scrollbar_from_canvas(self, offset):
        if self.is_internal_scrollbar_update:
            return
        self.is_internal_scrollbar_update = True
        try:
            self.scrollbar.setValue(int(offset * 1000))
        finally:
            self.is_internal_scrollbar_update = False

    def update_canvas_from_scrollbar(self, val):
        if self.is_internal_scrollbar_update:
            return
        self.is_internal_scrollbar_update = True
        try:
            self.canvas.scroll_offset = val / 1000.0
            self.canvas.clamp_scroll_offset()
            self.canvas.update()
        finally:
            self.is_internal_scrollbar_update = False

    def __getattr__(self, name):
        return getattr(self.canvas, name)

