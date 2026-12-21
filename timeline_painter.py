"""Timeline canvas rendering engine, waveform drawing, and paint pipeline."""
from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from typing import Any, Optional

try:
    import numpy as np
    HAVE_NUMPY = True
except ImportError:
    np = None
    HAVE_NUMPY = False

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

from core_utils import calculate_fade_curve_factor, calculate_fade_out_factor

# Precomputed fade lookup tables for 60+ FPS curve rendering (16 segments per envelope)
_FADE_STEPS = 16
_FADE_IN_CURVE_TABLES = {
    c: [calculate_fade_curve_factor(i / float(_FADE_STEPS), c) for i in range(1, _FADE_STEPS + 1)]
    for c in ("linear", "s_curve", "logarithmic", "exponential")
}
_FADE_OUT_CURVE_TABLES = {
    c: [calculate_fade_out_factor(i / float(_FADE_STEPS), c) for i in range(1, _FADE_STEPS + 1)]
    for c in ("linear", "s_curve", "logarithmic", "exponential")
}


def resolve_story_builder_clip_label(story: Any) -> str:
    """Return the compact inline speaker/clip label shown on Story Builder timeline blocks."""
    return str(getattr(story, "title", "") or "").strip()


def render_waveform_buffer(canvas: Any, width: int, height: int) -> QPixmap:
    """Render background waveform peaks and video thumbnail strip onto an offscreen QPixmap."""
    dpi_scale = canvas.devicePixelRatioF()
    phys_width = max(1, int(width * dpi_scale))
    phys_height = max(1, int(height * dpi_scale))

    pixmap = QPixmap(phys_width, phys_height)
    pixmap.setDevicePixelRatio(dpi_scale)
    pixmap.fill(canvas.tokens.color(canvas.tokens.bg_surface))

    painter = QPainter(pixmap)
    if not painter.isActive():
        return pixmap
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    available = max(20, height - canvas.RULER_HEIGHT)
    is_video_mode = getattr(canvas, "is_video", False) or bool(canvas.video_thumbnails) or ("thumbnails" in canvas.active_background_tasks)
    has_thumbs = bool(canvas.show_thumbnails and (canvas.video_thumbnails or is_video_mode))

    if has_thumbs and canvas.show_waveform:
        thumbnail_height = int(available * 0.46)
        waveform_height = available - thumbnail_height
    elif has_thumbs:
        thumbnail_height = available
        waveform_height = 0
    elif canvas.show_waveform:
        thumbnail_height = 0
        waveform_height = available
    else:
        thumbnail_height = 0
        waveform_height = 0

    if canvas.thumbnail_position == "below" and canvas.show_waveform and has_thumbs:
        waveform_y = canvas.RULER_HEIGHT
        thumbnail_y = canvas.RULER_HEIGHT + waveform_height
    else:
        thumbnail_y = canvas.RULER_HEIGHT
        waveform_y = canvas.RULER_HEIGHT + thumbnail_height

    middle_y = waveform_y + (waveform_height / 2.0)

    # Draw subtle divider line between waveform and thumbnail tracks when both are visible
    if has_thumbs and canvas.show_waveform and thumbnail_height > 0 and waveform_height > 0:
        divider_y = thumbnail_y if canvas.thumbnail_position == "below" else waveform_y
        painter.setPen(canvas.tokens.pen(canvas.tokens.border_subtle, 1.0))
        painter.drawLine(QPointF(0, divider_y), QPointF(width, divider_y))

    if has_thumbs and thumbnail_height > 0:
        if canvas.video_thumbnails:
            target_h = max(14, int((thumbnail_height - 6) * 0.88))
            vis_dur = max(0.001, canvas.visible_duration())
            sample_pix = canvas.video_thumbnails[0][1] if canvas.video_thumbnails else None
            aspect = (sample_pix.width() / max(1, sample_pix.height())) if (sample_pix and not sample_pix.isNull() and sample_pix.height() > 0) else (16.0 / 9.0)
            target_w = max(24, int(target_h * aspect))

            dt_buffer = (target_w / max(1, width)) * vis_dur * 1.5
            t_min = max(0.0, canvas.scroll_offset - dt_buffer)
            t_max = min(canvas.duration, canvas.scroll_offset + vis_dur + dt_buffer)

            ts_key = (id(canvas.video_thumbnails), len(canvas.video_thumbnails))
            if getattr(canvas, "_thumb_ts_key", None) != ts_key:
                canvas._thumb_ts_list = [item[0] for item in canvas.video_thumbnails]
                canvas._thumb_ts_key = ts_key
            ts_list = canvas._thumb_ts_list
            start_idx = max(0, bisect_left(ts_list, t_min) - 1)
            end_idx = min(len(canvas.video_thumbnails), bisect_right(ts_list, t_max) + 1)

            scaled_cache = getattr(canvas, "_scaled_thumb_cache", None)
            if scaled_cache is None:
                scaled_cache = {}
                canvas._scaled_thumb_cache = scaled_cache
            if getattr(canvas, "_scaled_thumb_dims", None) != (target_w, target_h) or len(scaled_cache) > 512:
                scaled_cache.clear()
                canvas._scaled_thumb_dims = (target_w, target_h)

            last_drawn_right = -100000.0
            min_gap_px = 2.0

            for i in range(start_idx, end_idx):
                timestamp, pix = canvas.video_thumbnails[i]
                if pix is None or pix.isNull():
                    continue
                x = canvas.time_to_x(timestamp, width)
                if x + target_w < 0 or x - target_w > width:
                    continue
                cache_key = (id(pix), pix.cacheKey(), target_w, target_h)
                scaled = scaled_cache.get(cache_key)
                if scaled is None:
                    scaled = pix.scaled(
                        target_w,
                        target_h,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    scaled_cache[cache_key] = scaled
                draw_x = int(x - scaled.width() // 2)
                if draw_x < (last_drawn_right + min_gap_px):
                    continue

                draw_y = thumbnail_y + (thumbnail_height - scaled.height()) // 2
                painter.drawPixmap(draw_x, int(draw_y), scaled)
                painter.setPen(canvas.tokens.pen(canvas.tokens.border_subtle, 1.0))
                painter.drawRect(draw_x, int(draw_y), scaled.width(), scaled.height())
                last_drawn_right = draw_x + scaled.width()
        elif "thumbnails" in canvas.active_background_tasks or is_video_mode:
            win = canvas.window()
            is_es = getattr(win, "language", "en") == "es"
            pct = getattr(canvas, "thumbnail_progress_pct", None)
            pct_suffix = f" ({int(pct)}%)" if pct else ""
            gen_text = (
                f"Generando miniaturas de video{pct_suffix}..."
                if is_es
                else f"Generating video thumbnails{pct_suffix}..."
            )

            target_h = max(14, int((thumbnail_height - 6) * 0.88))
            aspect = 16.0 / 9.0
            target_w = max(24, int(target_h * aspect))
            draw_y = thumbnail_y + (thumbnail_height - target_h) // 2

            painter.save()
            box_pen = canvas.tokens.pen(canvas.tokens.border_subtle, 1.0)
            box_pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(box_pen)

            step_px = target_w + 8
            x_pos = 12
            while x_pos + target_w < width - 12:
                painter.drawRoundedRect(QRectF(x_pos, draw_y, target_w, target_h), 2.0, 2.0)
                x_pos += step_px

            painter.setFont(canvas.font())
            fm = painter.fontMetrics()
            text_w = fm.horizontalAdvance(gen_text)
            text_badge_w = text_w + 24
            text_badge_h = min(26, max(18, thumbnail_height - 6))
            text_badge_x = (width - text_badge_w) / 2.0
            text_badge_y = thumbnail_y + (thumbnail_height - text_badge_h) / 2.0
            text_badge_rect = QRectF(text_badge_x, text_badge_y, text_badge_w, text_badge_h)

            painter.setPen(canvas.tokens.pen(canvas.tokens.status_banner_border, 1.0))
            painter.setBrush(canvas.tokens.brush(canvas.tokens.status_banner_bg, 235))
            painter.drawRoundedRect(text_badge_rect, 4.0, 4.0)
            painter.setPen(canvas.tokens.color(canvas.tokens.status_banner_text))
            painter.drawText(text_badge_rect, Qt.AlignmentFlag.AlignCenter, gen_text)
            painter.restore()

    if canvas.show_waveform and canvas.waveform_peaks and waveform_height > 0:
        progressive_pps = getattr(canvas, "waveform_pps", None)
        if progressive_pps:
            painter.setPen(canvas.tokens.pen(canvas.tokens.waveform_baseline, 1))
            painter.drawLine(QPointF(0, middle_y), QPointF(width, middle_y))

        painter.setPen(canvas.tokens.pen(canvas.tokens.waveform_stroke, 1.0))
        levels = canvas.waveform_levels or [canvas.waveform_peaks]
        total_pixel_width = max(width, int(width * canvas.zoom_level))
        level_index = 0
        while level_index + 1 < len(levels) and (len(levels[level_index]) / max(1, total_pixel_width)) > 2.0:
            level_index += 1
        peaks = levels[level_index]
        total_peaks = len(peaks)
        dur = max(0.001, canvas.duration)
        waveform_lines = []
        eff_pps = (progressive_pps / (4 ** level_index)) if progressive_pps else None
        for x in range(width):
            t0 = canvas.x_to_time(x, width)
            t1 = canvas.x_to_time(x + 1, width)
            if eff_pps:
                start_idx = int(t0 * eff_pps)
                end_idx = int(t1 * eff_pps)
            else:
                start_idx = int((t0 / dur) * total_peaks)
                end_idx = int((t1 / dur) * total_peaks)
            start_idx = max(0, start_idx)
            if start_idx >= total_peaks:
                continue
            end_idx = max(start_idx + 1, min(total_peaks, end_idx))
            if end_idx <= start_idx:
                continue

            peak_slice = peaks[start_idx:end_idx]
            if hasattr(peak_slice, "__len__") and len(peak_slice) > 0:
                try:
                    max_val = float(np.max(peak_slice)) if (HAVE_NUMPY and np is not None and isinstance(peak_slice, np.ndarray)) else float(max(peak_slice))
                except Exception:
                    max_val = float(max(peak_slice))
                amplitude = max_val * (waveform_height * 0.88)
                if amplitude > 0.5:
                    waveform_lines.append(
                        QLineF(x + 0.5, middle_y - amplitude / 2.0, x + 0.5, middle_y + amplitude / 2.0)
                    )
        if waveform_lines:
            painter.drawLines(waveform_lines)
    elif canvas.show_waveform and waveform_height > 0:
        painter.setPen(canvas.tokens.pen(canvas.tokens.waveform_baseline, 1))
        painter.drawLine(QPointF(0, middle_y), QPointF(width, middle_y))

    painter.end()
    return pixmap


def paint_timeline_canvas(canvas: Any, painter: QPainter, event: Any):
    """Execute full timeline paint pipeline onto the canvas QPainter."""
    width = canvas.width()
    height = canvas.height()
    waveform_height = height - canvas.RULER_HEIGHT

    is_resizing = (
        bool(getattr(canvas, "_resizing_active", False))
        and canvas.waveform_pixmap is not None
        and not canvas.waveform_pixmap.isNull()
        and canvas._last_rendered_scroll == canvas.scroll_offset
        and canvas._last_rendered_zoom == canvas.zoom_level
        and not canvas.pixmap_dirty
    )

    if (not is_resizing) and (
        canvas.pixmap_dirty or canvas.waveform_pixmap is None or
        canvas._last_rendered_width != width or
        canvas._last_rendered_height != height or
        canvas._last_rendered_scroll != canvas.scroll_offset or
        canvas._last_rendered_zoom != canvas.zoom_level
    ):

        canvas.waveform_pixmap = render_waveform_buffer(canvas, width, height)
        canvas._last_rendered_width = width
        canvas._last_rendered_height = height
        canvas._last_rendered_scroll = canvas.scroll_offset
        canvas._last_rendered_zoom = canvas.zoom_level
        canvas.buffered_total_width = width
        canvas.pixmap_dirty = False

    if canvas.waveform_pixmap is not None:
        if is_resizing and (canvas._last_rendered_width != width or canvas._last_rendered_height != height):
            painter.drawPixmap(QRectF(0, 0, width, height), canvas.waveform_pixmap, QRectF(canvas.waveform_pixmap.rect()))
        else:
            painter.drawPixmap(0, 0, canvas.waveform_pixmap)

    # Time ruler track
    ruler_rect = QRectF(0, 0, width, canvas.RULER_HEIGHT)
    painter.fillRect(ruler_rect, canvas.tokens.ruler_background_color())
    painter.setPen(canvas.tokens.ruler_divider_pen())
    painter.drawLine(QPointF(0, canvas.RULER_HEIGHT), QPointF(width, canvas.RULER_HEIGHT))

    visible_dur = canvas.visible_duration()
    target_ticks = max(2, width // 100)
    base_interval = visible_dur / target_ticks
    nice_intervals = [0.1, 0.25, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600]
    chosen_interval = nice_intervals[-1]
    for step in nice_intervals:
        if base_interval <= step:
            chosen_interval = step
            break

    painter.setFont(canvas.font())
    painter.setPen(canvas.tokens.ruler_tick_pen())
    start_tick = math.floor(canvas.scroll_offset / chosen_interval) * chosen_interval
    t = start_tick
    while t <= canvas.scroll_offset + visible_dur + (chosen_interval * 0.1):
        t_rounded = round(t, 4)
        x = canvas.time_to_x(t_rounded, width)
        if 0 <= x <= width:
            painter.drawLine(QPointF(x, canvas.RULER_HEIGHT - 6), QPointF(x, canvas.RULER_HEIGHT))
            if chosen_interval < 1.0:
                total_sec = abs(t_rounded)
                hrs = int(total_sec // 3600)
                mins = int((total_sec % 3600) // 60)
                secs = total_sec % 60
                sec_str = f"{secs:04.1f}" if chosen_interval >= 0.2 else f"{secs:05.2f}"
                label = f"{hrs}:{mins:02d}:{sec_str}" if hrs > 0 else f"{mins:02d}:{sec_str}"
            else:
                mins = int(t_rounded // 60)
                secs = int(t_rounded % 60)
                hrs = int(mins // 60)
                mins = mins % 60
                label = f"{hrs}:{mins:02d}:{secs:02d}" if hrs > 0 else f"{mins:02d}:{secs:02d}"
            text_rect = QRectF(x + 3, 2, 70 if chosen_interval < 1.0 else 60, canvas.RULER_HEIGHT - 4)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
        t += chosen_interval

    audio_name = getattr(canvas, "audio_file_name", None)
    if audio_name:
        painter.setPen(canvas.tokens.pen(canvas.tokens.audio_label_text, 1.0))
        filename_rect = QRectF(8, canvas.RULER_HEIGHT + 4, 300, 18)
        painter.drawText(filename_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"Audio: {audio_name}")

    if canvas.transcript_selection_range and not canvas.is_right_dragging and (canvas.selection_start is None or canvas.selection_end is None):
        sel_start, sel_end = canvas.transcript_selection_range
        sx = canvas.time_to_x(sel_start, width)
        ex = canvas.time_to_x(sel_end, width)
        left = max(0, min(width, sx))
        right = max(0, min(width, ex))
        if right > left:
            painter.fillRect(QRectF(left, canvas.RULER_HEIGHT, right-left, waveform_height), canvas.tokens.selection_rect_brush(is_transcript=True))
            painter.setPen(canvas.tokens.selection_rect_pen())
            painter.drawLine(QPointF(left, canvas.RULER_HEIGHT), QPointF(left, height))
            painter.drawLine(QPointF(right, canvas.RULER_HEIGHT), QPointF(right, height))

    # Draw active right-click drag selection with adjustable edge handles
    if canvas.selection_start is not None and canvas.selection_end is not None:
        sx = canvas.time_to_x(canvas.selection_start, width)
        ex = canvas.time_to_x(canvas.selection_end, width)
        left = max(0.0, min(float(width), min(sx, ex)))
        right = max(0.0, min(float(width), max(sx, ex)))
        if right > left:
            painter.fillRect(QRectF(left, canvas.RULER_HEIGHT, right - left, waveform_height), canvas.tokens.selection_rect_brush(is_transcript=False))
            painter.setPen(canvas.tokens.selection_rect_pen())
            painter.drawRect(QRectF(left, canvas.RULER_HEIGHT, right - left, waveform_height))
            painter.fillRect(QRectF(left - 3, canvas.RULER_HEIGHT, 6, waveform_height), canvas.tokens.selection_handle_brush())
            painter.fillRect(QRectF(right - 3, canvas.RULER_HEIGHT, 6, waveform_height), canvas.tokens.selection_handle_brush())

    for index, story in enumerate(canvas.stories):
        start_x = canvas.time_to_x(story.start, width)
        end_x = canvas.time_to_x(story.end, width)
        if end_x < 0 or start_x > width:
            continue

        is_selected = index in canvas.selected_story_indices
        rect_start = max(0, start_x)
        rect_end = min(width, end_x)

        sb_hex = getattr(story, "sb_speaker_color", None) if getattr(canvas, "story_builder_mode", False) else None
        sb_is_silence = bool(getattr(story, "sb_is_silence", False)) if getattr(canvas, "story_builder_mode", False) else False
        seg_rect = QRectF(rect_start, canvas.RULER_HEIGHT, max(1, rect_end - rect_start), waveform_height)
        if sb_is_silence:
            fill_c = QColor(100, 116, 139, 76 if is_selected else 42)
            painter.fillRect(seg_rect, fill_c)
            painter.fillRect(
                QRectF(rect_start, canvas.RULER_HEIGHT, max(1, rect_end - rect_start), 3.0),
                QColor(148, 163, 184, 210 if is_selected else 135),
            )
            mid_y = canvas.RULER_HEIGHT + (waveform_height / 2.0)
            painter.setPen(QPen(QColor(148, 163, 184, 150), 1.0, Qt.PenStyle.DotLine))
            painter.drawLine(QPointF(rect_start, mid_y), QPointF(rect_end, mid_y))
            if index < len(canvas.stories) - 1 and 0 <= end_x <= width:
                painter.setPen(QPen(QColor(248, 250, 252, 200), 1.6, Qt.PenStyle.SolidLine))
                painter.drawLine(QPointF(end_x, canvas.RULER_HEIGHT), QPointF(end_x, height))
        elif sb_hex:
            base_c = QColor(str(sb_hex))
            fill_c = QColor(base_c.red(), base_c.green(), base_c.blue(), 62 if is_selected else 34)
            painter.fillRect(seg_rect, fill_c)
            painter.fillRect(
                QRectF(rect_start, canvas.RULER_HEIGHT, max(1, rect_end - rect_start), 3.0),
                QColor(base_c.red(), base_c.green(), base_c.blue(), 220 if is_selected else 160),
            )
            if index < len(canvas.stories) - 1 and 0 <= end_x <= width:
                if getattr(story, "sb_contiguous_right", False):
                    split_pen = QPen(QColor(226, 232, 240, 150), 1.5, Qt.PenStyle.DashLine)
                    painter.setPen(split_pen)
                else:
                    border_pen = QPen(QColor(248, 250, 252, 220), 1.8, Qt.PenStyle.SolidLine)
                    painter.setPen(border_pen)
                painter.drawLine(QPointF(end_x, canvas.RULER_HEIGHT), QPointF(end_x, height))
        else:
            painter.fillRect(
                seg_rect,
                canvas.tokens.story_segment_brush(index, is_selected=is_selected),
            )

        # --- Audio Fade Ramps & Envelope Visualization ---
        if getattr(canvas, "show_audio_fades", False):
            fin = getattr(story, "fade_in", 0.0)
            fout = getattr(story, "fade_out", 0.0)
            fcurve = getattr(story, "fade_curve", "linear") or "linear"
            fcurve = str(fcurve).lower()

            story_dur = max(0.001, story.end - story.start)
            fin = max(0.0, min(fin, story_dur))
            fout = max(0.0, min(fout, max(0.0, story_dur - fin)))

            top_y = float(canvas.RULER_HEIGHT)
            bottom_y = float(height)

            fin_apex_x = canvas.time_to_x(story.start + fin, width)
            if fin > 0 and fin_apex_x >= 0 and start_x <= width:
                in_table = _FADE_IN_CURVE_TABLES.get(fcurve, _FADE_IN_CURVE_TABLES["linear"])
                in_path = QPainterPath()
                in_path.moveTo(start_x, bottom_y)
                dx = fin_apex_x - start_x
                dy = bottom_y - top_y
                for step_i, val in enumerate(in_table, 1):
                    px = start_x + (step_i / float(_FADE_STEPS)) * dx
                    py = bottom_y - val * dy
                    in_path.lineTo(px, py)

                fill_path = QPainterPath(in_path)
                fill_path.lineTo(start_x, top_y)
                fill_path.lineTo(start_x, bottom_y)
                fill_path.closeSubpath()

                painter.setBrush(canvas._fade_fill_brush_sel if is_selected else canvas._fade_fill_brush_unsel)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawPath(fill_path)

                # Smooth ramp stroke
                painter.setPen(canvas._fade_in_ramp_pen_sel if is_selected else canvas._fade_in_ramp_pen_unsel)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPath(in_path)

            # Tactile Grab Handle for Fade-In at apex along top edge
            if 0 <= fin_apex_x <= width:
                painter.setPen(canvas._fade_in_handle_pen_sel if is_selected else canvas._fade_in_handle_pen_unsel)
                painter.setBrush(canvas._fade_in_handle_brush_sel if is_selected else canvas._fade_in_handle_brush_unsel)
                painter.drawRoundedRect(QRectF(fin_apex_x - 4, top_y + 1, 8, 10), 2.0, 2.0)

            fout_apex_x = canvas.time_to_x(story.end - fout, width)
            if fout > 0 and end_x >= 0 and fout_apex_x <= width:
                out_table = _FADE_OUT_CURVE_TABLES.get(fcurve, _FADE_OUT_CURVE_TABLES["linear"])
                out_path = QPainterPath()
                out_path.moveTo(fout_apex_x, top_y)
                dx = end_x - fout_apex_x
                dy = bottom_y - top_y
                for step_i, val in enumerate(out_table, 1):
                    px = fout_apex_x + (step_i / float(_FADE_STEPS)) * dx
                    py = bottom_y - val * dy
                    out_path.lineTo(px, py)

                fill_path = QPainterPath(out_path)
                fill_path.lineTo(end_x, top_y)
                fill_path.lineTo(fout_apex_x, top_y)
                fill_path.closeSubpath()

                painter.setBrush(canvas._fade_fill_brush_sel if is_selected else canvas._fade_fill_brush_unsel)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawPath(fill_path)

                # Smooth ramp stroke
                painter.setPen(canvas._fade_out_ramp_pen_sel if is_selected else canvas._fade_out_ramp_pen_unsel)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPath(out_path)

            # Tactile Grab Handle for Fade-Out at apex along top edge
            if 0 <= fout_apex_x <= width:
                painter.setPen(canvas._fade_out_handle_pen_sel if is_selected else canvas._fade_out_handle_pen_unsel)
                painter.setBrush(canvas._fade_out_handle_brush_sel if is_selected else canvas._fade_out_handle_brush_unsel)
                painter.drawRoundedRect(QRectF(fout_apex_x - 4, top_y + 1, 8, 10), 2.0, 2.0)

        # Inline speaker/clip label badge in Story Builder mode (single-lane view)
        if getattr(canvas, "story_builder_mode", False) and waveform_height >= 26:
            clip_label = resolve_story_builder_clip_label(story)
            left_inset = 7.0 if (getattr(canvas, "show_audio_fades", False) and rect_start <= start_x + 4.0) else 4.0
            right_inset = 7.0 if (getattr(canvas, "show_audio_fades", False) and rect_end >= end_x - 4.0) else 4.0
            pad_x = 5.0
            avail_w = (rect_end - rect_start) - left_inset - right_inset
            max_text_w = int(avail_w - pad_x * 2.0)
            if clip_label and max_text_w >= 18:
                painter.save()
                try:
                    lbl_font = canvas.font()
                    lbl_font.setPointSize(8)
                    lbl_font.setBold(bool(is_selected))
                    painter.setFont(lbl_font)
                    fm = painter.fontMetrics()
                    elide_enum = getattr(Qt, "TextElideMode", None)
                    if hasattr(fm, "elidedText") and elide_enum is not None:
                        shown_label = fm.elidedText(clip_label, elide_enum.ElideRight, max_text_w)
                    else:
                        shown_label = clip_label
                    text_w = min(float(max_text_w), float(fm.horizontalAdvance(shown_label)))
                    badge_w = min(avail_w, text_w + pad_x * 2.0)
                    badge_h = max(14.0, min(18.0, float(fm.height()) + 2.0))
                    badge_rect = QRectF(rect_start + left_inset, canvas.RULER_HEIGHT + 5.0, badge_w, badge_h)

                    is_hover_reorder = (
                        getattr(canvas, "_sb_hover_reorder_idx", None) == index
                        and getattr(canvas, "_sb_reorder_drag", None) is None
                    )
                    bg_c = QColor(canvas.tokens.color(canvas.tokens.bg_surface))
                    bg_c.setAlpha(240 if is_hover_reorder else (215 if is_selected else 185))
                    if is_hover_reorder:
                        border_c = QColor("#58a6ff")
                    elif sb_hex:
                        border_c = QColor(str(sb_hex))
                        border_c.setAlpha(220 if is_selected else 145)
                    else:
                        border_c = QColor(canvas.tokens.color(canvas.tokens.status_banner_border))
                        border_c.setAlpha(185)

                    painter.setBrush(bg_c)
                    painter.setPen(QPen(border_c, 1.75 if is_hover_reorder else 1.0))
                    painter.drawRoundedRect(badge_rect, 2.5, 2.5)

                    painter.setPen(canvas.tokens.color(canvas.tokens.status_banner_text))
                    lbl_text_rect = QRectF(
                        badge_rect.left() + pad_x,
                        badge_rect.top(),
                        max(1.0, badge_rect.width() - pad_x * 2.0),
                        badge_rect.height(),
                    )
                    painter.drawText(
                        lbl_text_rect,
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                        shown_label,
                    )
                finally:
                    painter.restore()

        painter.setPen(canvas.tokens.story_segment_pen(index, is_selected=is_selected))
        if 0 <= start_x <= width:
            painter.drawLine(QPointF(start_x, canvas.RULER_HEIGHT), QPointF(start_x, height))
        if 0 <= end_x <= width:
            painter.drawLine(QPointF(end_x, canvas.RULER_HEIGHT), QPointF(end_x, height))

    # Draw Playhead Line
    cursor_x = canvas.time_to_x(canvas.position, width)
    if 0 <= cursor_x <= width:
        painter.setPen(canvas.tokens.playhead_pen(2.0))
        painter.drawLine(QPointF(cursor_x, 0), QPointF(cursor_x, height))

    # Draw Background Task Status Banner (Waveform / Thumbnail Generation)
    if canvas.show_background_banner and canvas.background_status_text:
        canvas_font = canvas.font()
        canvas_font.setPointSize(9)
        canvas_font.setBold(True)
        painter.setFont(canvas_font)

        fm = painter.fontMetrics()
        text_w = fm.horizontalAdvance(canvas.background_status_text)
        badge_w = text_w + 24
        badge_h = 24
        badge_x = (width - badge_w) / 2.0
        badge_y = canvas.RULER_HEIGHT + 8
        badge_rect = QRectF(badge_x, badge_y, badge_w, badge_h)

        painter.setPen(canvas.tokens.pen(canvas.tokens.status_banner_border, 1.5))
        painter.setBrush(canvas.tokens.brush(canvas.tokens.status_banner_bg, 230))
        painter.drawRoundedRect(badge_rect, 4.0, 4.0)

        painter.setPen(canvas.tokens.color(canvas.tokens.status_banner_text))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, canvas.background_status_text)

    if getattr(canvas, "story_builder_mode", False):
        vis_start = float(getattr(canvas, "scroll_offset", 0.0) or 0.0)
        vis_end = vis_start + float(canvas.visible_duration())
        for t_sec, label in getattr(canvas, "narration_markers", []) or []:
            if vis_start <= t_sec <= vis_end:
                mx = int(canvas.time_to_x(t_sec, width))
                pen = QPen(QColor("#7ee787"), 1.5, Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawLine(mx, canvas.RULER_HEIGHT, mx, height - 2)
                painter.setFont(canvas.font())
                painter.drawText(mx + 4, canvas.RULER_HEIGHT + 14, str(label))
        if canvas.hasFocus():
            painter.setPen(QPen(QColor("#58a6ff"), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(0, 0, max(0, width - 1), max(0, height - 1))

        active_edge = getattr(canvas, "_sb_edge_drag", None) or getattr(canvas, "_sb_hover_edge", None)
        if active_edge is not None:
            e_idx, e_side = active_edge[0], active_edge[1]
            if 0 <= e_idx < len(canvas.stories):
                st = canvas.stories[e_idx]
                col = QColor("#50B87A") if e_side == "start" else QColor("#E06C75")
                bx = int(canvas.time_to_x(st.start if e_side == "start" else st.end, width))
                rect_x = bx if e_side == "start" else max(0, bx - 4)
                painter.fillRect(rect_x, canvas.RULER_HEIGHT, 4, max(4, height - canvas.RULER_HEIGHT), col)
                if getattr(canvas, "_sb_edge_drag", None) is not None:
                    delta = float(getattr(canvas, "_sb_edge_drag_delta", 0.0) or 0.0)
                    edge_t = st.start if e_side == "start" else st.end
                    target_t = edge_t + delta
                    x_edge = int(canvas.time_to_x(edge_t, width))
                    x_target = int(canvas.time_to_x(target_t, width))
                    y0 = canvas.RULER_HEIGHT
                    h_body = max(8, height - y0)
                    is_trim = (e_side == "start" and delta > 0.01) or (e_side == "end" and delta < -0.01)
                    is_ext = (e_side == "start" and delta < -0.01) or (e_side == "end" and delta > 0.01)

                    if is_trim:
                        rx = min(x_edge, x_target)
                        rw = max(2, abs(x_target - x_edge))
                        painter.fillRect(rx, y0, rw, h_body, QColor(224, 108, 117, 92))
                        painter.setPen(QPen(QColor("#E06C75"), 1.5, Qt.PenStyle.DashLine))
                        painter.drawLine(x_target, y0, x_target, height - 2)
                        painter.drawText(rx + 4, y0 + 14, f"-{abs(delta):.2f}s")
                    elif is_ext:
                        zw = max(2, abs(x_target - x_edge))
                        zx = x_edge if e_side == "end" else max(0, x_edge - zw)
                        painter.fillRect(zx, y0, zw, h_body, QColor(24, 26, 32, 145))
                        painter.fillRect(zx, y0, zw, h_body, QColor(80, 184, 122, 68))
                        peaks = getattr(canvas, "_sb_preview_peaks", []) or []
                        span = float(getattr(canvas, "_sb_preview_span_sec", 0.0) or 0.0)
                        if peaks and span > 0.0:
                            frac = min(1.0, abs(delta) / span)
                            n_take = max(1, int(len(peaks) * frac))
                            sub_p = peaks[-n_take:] if e_side == "start" else peaks[:n_take]
                            mid_y = y0 + h_body / 2.0
                            bw = max(1.0, zw / max(1, len(sub_p)))
                            for pi, amp in enumerate(sub_p):
                                bh = max(2.0, float(amp) * (h_body * 0.78))
                                painter.fillRect(
                                    int(zx + pi * bw),
                                    int(mid_y - bh / 2.0),
                                    max(1, int(bw)),
                                    int(bh),
                                    QColor("#7ee787"),
                                )
                        painter.setPen(QPen(QColor("#50B87A"), 1.5, Qt.PenStyle.DashLine))
                        painter.drawLine(x_target, y0, x_target, height - 2)
                        painter.drawText(zx + 4, y0 + 14, f"+{abs(delta):.2f}s")

        reorder_drag = getattr(canvas, "_sb_reorder_drag", None)
        if reorder_drag is not None and canvas.stories:
            src_idx, target_slot = reorder_drag
            y0 = float(canvas.RULER_HEIGHT)
            h_body = max(8.0, float(height) - y0)
            painter.save()
            try:
                if 0 <= src_idx < len(canvas.stories):
                    src_st = canvas.stories[src_idx]
                    sx0_raw = float(canvas.time_to_x(src_st.start, width))
                    sx1_raw = float(canvas.time_to_x(src_st.end, width))
                    sx0 = max(0.0, sx0_raw)
                    sx1 = min(float(width), sx1_raw)
                    if sx1 > sx0:
                        # Dim original clip slot so it visibly looks "picked up"
                        painter.fillRect(QRectF(sx0, y0, sx1 - sx0, h_body), QColor(15, 23, 42, 110))
                        painter.setPen(QPen(QColor("#58a6ff"), 1.5, Qt.PenStyle.DashLine))
                        painter.setBrush(Qt.BrushStyle.NoBrush)
                        painter.drawRect(QRectF(sx0 + 0.5, y0 + 0.5, max(1.0, sx1 - sx0 - 1.0), max(1.0, h_body - 1.0)))

                    # Translucent cursor-following ghost waveform clip preview (DPR-safe)
                    ghost_w = max(36.0, min(float(width) * 0.65, max(1.0, sx1_raw - sx0_raw)))
                    grab_off = min(ghost_w, max(0.0, float(getattr(canvas, "_sb_reorder_grab_offset_x", 0.0) or 0.0)))
                    cursor_x_drag = float(getattr(canvas, "_sb_reorder_cursor_x", sx0_raw) or 0.0)
                    ghost_x = max(-ghost_w * 0.5, min(float(width) - ghost_w * 0.5, cursor_x_drag - grab_off))
                    ghost_rect = QRectF(ghost_x, y0 + 1.0, ghost_w, max(8.0, h_body - 2.0))

                    painter.save()
                    try:
                        painter.setOpacity(0.58)
                        src_hex = getattr(src_st, "sb_speaker_color", None)
                        ghost_accent = QColor(str(src_hex)) if src_hex else QColor("#58a6ff")
                        ghost_bg = QColor(canvas.tokens.color(canvas.tokens.bg_surface))
                        painter.fillRect(ghost_rect, ghost_bg)

                        wf_pm = getattr(canvas, "waveform_pixmap", None)
                        if wf_pm is not None and not wf_pm.isNull() and sx1 > sx0:
                            dpr = float(wf_pm.devicePixelRatio() or 1.0)
                            pm_w = float(wf_pm.width())
                            pm_h = float(wf_pm.height())
                            src_px_x = max(0.0, min(pm_w - 1.0, sx0 * dpr))
                            src_px_w = max(1.0, min(pm_w - src_px_x, (sx1 - sx0) * dpr))
                            if pm_h > 0.0 and src_px_w > 0.0:
                                painter.drawPixmap(ghost_rect, wf_pm, QRectF(src_px_x, 0.0, src_px_w, pm_h))

                        tint = QColor(ghost_accent)
                        tint.setAlpha(48)
                        painter.fillRect(ghost_rect, tint)
                        painter.fillRect(QRectF(ghost_rect.left(), ghost_rect.top(), ghost_rect.width(), 3.0), ghost_accent)
                        painter.setPen(QPen(QColor("#58a6ff"), 1.5))
                        painter.setBrush(Qt.BrushStyle.NoBrush)
                        painter.drawRoundedRect(ghost_rect, 3.0, 3.0)

                        ghost_lbl = resolve_story_builder_clip_label(src_st)
                        if ghost_lbl and ghost_rect.width() >= 28.0:
                            g_font = canvas.font()
                            g_font.setPointSize(8)
                            g_font.setBold(True)
                            painter.setFont(g_font)
                            fm_g = painter.fontMetrics()
                            max_gw = max(12, int(ghost_rect.width() - 16.0))
                            elide_enum = getattr(Qt, "TextElideMode", None)
                            shown_g = fm_g.elidedText(ghost_lbl, elide_enum.ElideRight, max_gw) if (hasattr(fm_g, "elidedText") and elide_enum is not None) else ghost_lbl
                            pill_w = min(ghost_rect.width() - 8.0, float(fm_g.horizontalAdvance(shown_g)) + 10.0)
                            pill_h = max(14.0, min(18.0, float(fm_g.height()) + 2.0))
                            pill_rect = QRectF(ghost_rect.left() + 4.0, ghost_rect.top() + 5.0, max(16.0, pill_w), pill_h)
                            painter.setBrush(QColor(canvas.tokens.color(canvas.tokens.bg_surface)))
                            painter.setPen(QPen(ghost_accent, 1.0))
                            painter.drawRoundedRect(pill_rect, 2.5, 2.5)
                            painter.setPen(canvas.tokens.color(canvas.tokens.status_banner_text))
                            painter.drawText(
                                QRectF(pill_rect.left() + 5.0, pill_rect.top(), max(1.0, pill_rect.width() - 10.0), pill_rect.height()),
                                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                shown_g,
                            )
                    finally:
                        painter.restore()

                if target_slot <= 0:
                    ins_t = float(canvas.stories[0].start)
                elif target_slot >= len(canvas.stories):
                    ins_t = float(canvas.stories[-1].end)
                else:
                    ins_t = float(canvas.stories[target_slot].start)
                ins_x = max(3.0, min(float(width) - 3.0, float(canvas.time_to_x(ins_t, width))))

                is_noop = target_slot in (src_idx, src_idx + 1)
                if is_noop:
                    painter.setPen(QPen(QColor(148, 163, 184, 180), 2.0, Qt.PenStyle.DashLine))
                    painter.drawLine(QPointF(ins_x, y0), QPointF(ins_x, float(height)))
                else:
                    src_dur = (
                        max(0.0, float(canvas.stories[src_idx].end) - float(canvas.stories[src_idx].start))
                        if 0 <= src_idx < len(canvas.stories)
                        else 0.0
                    )
                    if target_slot < src_idx:
                        land_start_t = ins_t
                        land_end_t = ins_t + src_dur
                    else:
                        land_end_t = ins_t
                        land_start_t = max(0.0, ins_t - src_dur)

                    raw_s_x = float(canvas.time_to_x(land_start_t, width))
                    raw_e_x = float(canvas.time_to_x(land_end_t, width))
                    span_x0 = max(0.0, min(float(width), raw_s_x))
                    span_x1 = max(0.0, min(float(width), raw_e_x))

                    accent = QColor("#58a6ff")
                    if span_x1 > span_x0:
                        painter.fillRect(QRectF(span_x0, y0, span_x1 - span_x0, h_body), QColor(88, 166, 255, 28))

                    def _draw_blue_marker(mx: float) -> None:
                        clamped_x = max(2.0, min(float(width) - 2.0, mx))
                        painter.fillRect(QRectF(clamped_x - 1.5, y0, 3.0, h_body), accent)
                        painter.setPen(Qt.PenStyle.NoPen)
                        painter.setBrush(accent)
                        top_tri = QPainterPath()
                        top_tri.moveTo(clamped_x - 5.5, y0)
                        top_tri.lineTo(clamped_x + 5.5, y0)
                        top_tri.lineTo(clamped_x, y0 + 6.5)
                        top_tri.closeSubpath()
                        painter.drawPath(top_tri)
                        bot_tri = QPainterPath()
                        bot_tri.moveTo(clamped_x - 5.5, float(height))
                        bot_tri.lineTo(clamped_x + 5.5, float(height))
                        bot_tri.lineTo(clamped_x, float(height) - 6.5)
                        bot_tri.closeSubpath()
                        painter.drawPath(bot_tri)

                    if -4.0 <= raw_s_x <= float(width) + 4.0:
                        _draw_blue_marker(raw_s_x)
                    if -4.0 <= raw_e_x <= float(width) + 4.0 and abs(raw_e_x - raw_s_x) >= 3.0:
                        _draw_blue_marker(raw_e_x)
            finally:
                painter.restore()

    # Story Builder Section / Story Divider flags on waveform timeline
    sb_sec_markers = getattr(canvas, "sb_section_markers", None)
    pill_rects_hit: list = []
    if getattr(canvas, "story_builder_mode", False) and sb_sec_markers and width > 0:
        painter.save()
        try:
            y0 = float(canvas.RULER_HEIGHT)
            flag_font = painter.font()
            flag_font.setPointSizeF(8.5)
            flag_font.setBold(True)
            painter.setFont(flag_font)
            fm = painter.fontMetrics()
            line_pen = QPen(QColor("#38bdf8"), 1.75, Qt.PenStyle.DashLine)
            pill_bg = QColor("#0284c7")
            pill_border = QColor("#7dd3fc")
            pill_fg = QColor("#ffffff")
            for entry_m in sb_sec_markers:
                if len(entry_m) >= 3:
                    sec_t, sec_title, sec_cid = entry_m[0], entry_m[1], str(entry_m[2] or "")
                else:
                    sec_t, sec_title, sec_cid = entry_m[0], entry_m[1], ""
                mx = float(canvas.time_to_x(float(sec_t), width))
                if mx < -8.0 or mx > float(width) + 8.0:
                    continue
                clamped_x = max(1.0, min(float(width) - 1.0, mx))
                painter.setPen(line_pen)
                painter.drawLine(QPointF(clamped_x, y0), QPointF(clamped_x, float(height)))
                lbl = str(sec_title or "Section").strip()
                if len(lbl) > 22:
                    lbl = lbl[:20].rstrip() + "..."
                tw = fm.horizontalAdvance(lbl)
                th = fm.height()
                pw = float(tw + 10)
                ph = float(th + 4)
                px = min(float(width) - pw - 2.0, clamped_x + 3.0)
                px = max(2.0, px)
                py = y0 + 2.0
                pill_rect = QRectF(px, py, pw, ph)
                pill_rects_hit.append((pill_rect, float(sec_t), sec_cid))
                painter.setPen(QPen(pill_border, 1.0))
                painter.setBrush(pill_bg)
                painter.drawRoundedRect(pill_rect, 3.0, 3.0)
                painter.setPen(pill_fg)
                painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, lbl)
        finally:
            painter.restore()
    canvas._sb_section_pill_rects = pill_rects_hit
