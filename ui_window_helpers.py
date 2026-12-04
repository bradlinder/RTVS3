"""ui_window_helpers.py — Reusable Qt UI cursor and screen-safe window frame helpers.

Provides:
- ``get_adaptive_ibeam_cursor``: High-contrast light/yellow I-beam cursor with dark
  outline for Dark / High Contrast themes (prevents Windows' monochrome black
  system I-beam from vanishing over dark transcript editors).
- ``compute_inner_geometry_for_outer_rect``: Pure geometry helper that converts a
  desired outer window frame rect (including OS title bar and borders) into client
  coordinates safely clamped inside the target screen's available work area.
- ``fit_window_outer_frame_to_rect``: Applies outer-frame-aware positioning to a
  top-level ``QWidget``/``QMainWindow`` so title bars and window edges are never
  pushed off-screen (e.g. during Side-by-Side Story Builder launches).
"""
from __future__ import annotations

import sys
from typing import Any, Dict, Optional, Tuple

from core_utils import get_active_theme_mode

_ADAPTIVE_IBEAM_CACHE: Dict[str, Any] = {}


def clear_adaptive_cursor_cache() -> None:
    """Reset cached adaptive cursor instances (primarily for tests)."""
    _ADAPTIVE_IBEAM_CACHE.clear()


def get_adaptive_ibeam_cursor(theme_mode: Optional[str] = None):
    """Return a high-contrast I-beam QCursor suited to the active theme.

    - ``light``: native ``Qt.CursorShape.IBeamCursor`` (dark glyph on light canvas).
    - ``dark``: bright off-white I-beam with a black halo outline.
    - ``high_contrast``: vivid yellow I-beam with a black halo outline.

    Falls back gracefully to ``QCursor(Qt.CursorShape.IBeamCursor)`` when running
    under minimal headless stubs where ``QPixmap``/``QPainter`` are unavailable.
    """
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QCursor

    ibeam_shape = getattr(getattr(Qt, "CursorShape", Qt), "IBeamCursor", 4)
    mode = str(theme_mode if theme_mode is not None else get_active_theme_mode("dark")).strip().lower()
    if mode == "light":
        return QCursor(ibeam_shape)

    cache_key = "high_contrast" if mode == "high_contrast" else "dark"
    cached = _ADAPTIVE_IBEAM_CACHE.get(cache_key)
    if cached is not None:
        return cached

    try:
        from PySide6.QtGui import QColor, QPainter, QPen, QPixmap

        pixmap = QPixmap(20, 24)
        pixmap.fill(Qt.GlobalColor.transparent)

        core_hex = "#ffff00" if cache_key == "high_contrast" else "#f8fafc"
        painter = QPainter(pixmap)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            for hex_color, width in (("#000000", 3.2), (core_hex, 1.4)):
                pen = QPen(QColor(hex_color), width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                # Top serif, bottom serif, and vertical stem centered at x=10
                painter.drawLine(6, 3, 14, 3)
                painter.drawLine(6, 20, 14, 20)
                painter.drawLine(10, 3, 10, 20)
        finally:
            painter.end()

        cursor = QCursor(pixmap, 10, 12)
        _ADAPTIVE_IBEAM_CACHE[cache_key] = cursor
        return cursor
    except Exception:
        return QCursor(ibeam_shape)


def _unpack_rect(rect_like: Any) -> Tuple[int, int, int, int]:
    """Accept a QRect or 4-tuple (x, y, w, h) and return integer (x, y, w, h)."""
    if isinstance(rect_like, (tuple, list)) and len(rect_like) == 4:
        return int(rect_like[0]), int(rect_like[1]), int(rect_like[2]), int(rect_like[3])
    return (
        int(rect_like.x()),
        int(rect_like.y()),
        int(rect_like.width()),
        int(rect_like.height()),
    )


def compute_inner_geometry_for_outer_rect(
    target_rect: Any,
    frame_margins: Tuple[int, int, int, int],
    avail_rect: Any = None,
    min_width: int = 320,
    min_height: int = 240,
) -> Tuple[int, int, int, int]:
    """Convert desired outer window frame rect into client-area ``setGeometry`` coords.

    Qt's ``QWidget.setGeometry()`` positions the *client area* (excluding the OS
    title bar and borders). Passing ``avail.y()`` directly places the menu bar at
    the top edge of the screen and pushes the entire OS title bar off-screen.

    This helper:
    1. Clamps the desired outer rectangle inside ``avail_rect`` (when provided) so
       the window's title bar, resize borders, and close button remain fully
       reachable within the monitor's work area.
    2. Insets the outer rectangle by ``frame_margins = (left, top, right, bottom)``
       to produce the exact inner client rectangle ``(x, y, w, h)`` for
       ``QWidget.setGeometry``.
    """
    tx, ty, tw, th = _unpack_rect(target_rect)
    tw = max(int(min_width), tw)
    th = max(int(min_height), th)

    ml, mt, mr, mb = (max(0, int(v)) for v in frame_margins)

    if avail_rect is not None:
        ax, ay, aw, ah = _unpack_rect(avail_rect)
        if aw > 0:
            tw = min(tw, max(int(min_width), aw))
            tx = max(ax, min(tx, ax + max(0, aw - tw)))
        if ah > 0:
            th = min(th, max(int(min_height), ah))
            ty = max(ay, min(ty, ay + max(0, ah - th)))

    inner_x = tx + ml
    inner_y = ty + mt
    inner_w = max(int(min_width), tw - ml - mr)
    inner_h = max(int(min_height), th - mt - mb)

    if avail_rect is not None:
        ax, ay, aw, ah = _unpack_rect(avail_rect)
        if aw > 0 and (inner_x + inner_w + mr) > (ax + aw):
            inner_w = max(int(min_width), (ax + aw) - mr - inner_x)
        if ah > 0 and (inner_y + inner_h + mb) > (ay + ah):
            inner_h = max(int(min_height), (ay + ah) - mb - inner_y)

    return inner_x, inner_y, inner_w, inner_h


def measure_window_frame_margins(window: Any) -> Tuple[int, int, int, int]:
    """Measure OS title-bar and border margins ``(left, top, right, bottom)`` for a window."""
    ml = mt = mr = mb = 0

    try:
        wh = window.windowHandle() if hasattr(window, "windowHandle") else None
        if wh is not None and hasattr(wh, "frameMargins"):
            m = wh.frameMargins()
            ml = max(0, int(m.left()))
            mt = max(0, int(m.top()))
            mr = max(0, int(m.right()))
            mb = max(0, int(m.bottom()))
    except Exception:
        pass

    if mt == 0:
        try:
            if hasattr(window, "frameGeometry") and hasattr(window, "geometry"):
                fg = window.frameGeometry()
                g = window.geometry()
                ml = max(0, int(g.left() - fg.left()))
                mt = max(0, int(g.top() - fg.top()))
                mr = max(0, int(fg.right() - g.right()))
                mb = max(0, int(fg.bottom() - g.bottom()))
        except Exception:
            pass

    if mt == 0:
        title_h = 0
        try:
            from PySide6.QtWidgets import QStyle

            style = window.style() if hasattr(window, "style") else None
            if style is not None:
                title_h = int(style.pixelMetric(QStyle.PixelMetric.PM_TitleBarHeight, None, window))
        except Exception:
            title_h = 0
        default_top = 32 if sys.platform.startswith("win") else 28
        mt = max(default_top, title_h)

    return ml, mt, mr, mb


def fit_window_outer_frame_to_rect(
    window: Any,
    target_rect: Any,
    avail_rect: Any = None,
    min_width: int = 320,
    min_height: int = 240,
) -> Tuple[int, int, int, int]:
    """Position ``window`` so its outer OS frame fits cleanly inside ``target_rect``.

    Unmaximizes the window if needed, resolves the target screen's
    ``availableGeometry()`` when ``avail_rect`` is omitted, measures OS frame
    margins (with a title-bar fallback when called before the native frame is
    realized), and applies the inset inner client geometry via ``setGeometry``.
    """
    if hasattr(window, "isMaximized") and window.isMaximized():
        if hasattr(window, "showNormal"):
            window.showNormal()

    resolved_avail = avail_rect
    if resolved_avail is None:
        try:
            from PySide6.QtCore import QPoint
            from PySide6.QtGui import QGuiApplication

            tx, ty, tw, th = _unpack_rect(target_rect)
            screen = None
            if hasattr(QGuiApplication, "screenAt"):
                screen = QGuiApplication.screenAt(QPoint(tx + tw // 2, ty + th // 2))
            if screen is None and hasattr(window, "screen"):
                screen = window.screen()
            if screen is None and hasattr(QGuiApplication, "primaryScreen"):
                screen = QGuiApplication.primaryScreen()
            if screen is not None:
                resolved_avail = screen.availableGeometry()
        except Exception:
            resolved_avail = None

    margins = measure_window_frame_margins(window)
    inner = compute_inner_geometry_for_outer_rect(
        target_rect=target_rect,
        frame_margins=margins,
        avail_rect=resolved_avail,
        min_width=min_width,
        min_height=min_height,
    )
    window.setGeometry(*inner)
    return inner
