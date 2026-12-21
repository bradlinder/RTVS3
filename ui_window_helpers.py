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
- ``compute_autofit_dialog_size``, ``fit_dialog_to_contents``,
  ``install_dialog_autofit``, ``install_global_dialog_autofit``, and
  ``wrap_widget_in_scroll_area``: Central runtime dialog auto-fit safeguard that
  expands dialogs on first show whenever their initial size is smaller than
  ``sizeHint()``, clamps to 90% of the active monitor's available geometry, and
  wraps overflowing non-scrolling dialogs in a borderless ``QScrollArea``.
"""
from __future__ import annotations

import sys
from typing import Any, Dict, NamedTuple, Optional, Tuple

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


# ---------------------------------------------------------------------------
# Central Runtime Dialog Auto-Fit Safeguard
# ---------------------------------------------------------------------------

DEFAULT_DIALOG_MAX_SCREEN_RATIO = 0.90

_SYSTEM_DIALOG_CLASS_NAMES = frozenset({
    "QFileDialog",
    "QMessageBox",
    "QColorDialog",
    "QFontDialog",
    "QInputDialog",
    "QProgressDialog",
    "QErrorMessage",
    "QWizard",
})


class DialogAutoFitResult(NamedTuple):
    """Structured sizing decision returned by ``compute_autofit_dialog_size``."""

    width: int
    height: int
    min_width: int
    min_height: int
    max_width: int
    max_height: int
    resized: bool
    clamped_to_screen: bool
    overflowed_min_height: bool


def _safe_int(val: Any, default: int = 0) -> int:
    if isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return int(val)
    return default


def compute_autofit_dialog_size(
    current_size: Tuple[int, int],
    size_hint: Tuple[int, int],
    min_size_hint: Tuple[int, int] = (0, 0),
    min_size: Tuple[int, int] = (0, 0),
    avail_size: Optional[Tuple[int, int]] = None,
    *,
    has_explicit_size: bool = True,
    height_for_width: int = 0,
    max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO,
    extra_pad: Tuple[int, int] = (0, 0),
) -> DialogAutoFitResult:
    """Compute screen-safe initial dimensions for a dialog without shrinking intentional sizes.

    Rules:
    - Expands ``current_size`` whenever ``size_hint`` or ``min_size_hint`` (or
      ``height_for_width`` for wrapped text) exceeds it, so controls never clip
      past the dialog's default starting size.
    - When ``has_explicit_size`` is False (dialog never called ``resize()``),
      starts from its natural ``size_hint`` rather than Qt's unresized placeholder
      size (e.g. 640x480).
    - Clamps cleanly to ``max_screen_ratio`` (default 90%) of ``avail_size`` and
      relaxes ``min_size`` if the dialog's minimum exceeds the monitor's usable
      bounds (such as 720p or 150% DPI displays).
    """
    cur_w = max(0, _safe_int(current_size[0], 0))
    cur_h = max(0, _safe_int(current_size[1], 0))
    hint_w = max(0, _safe_int(size_hint[0], 0))
    hint_h = max(0, _safe_int(size_hint[1], 0))
    msh_w = max(0, _safe_int(min_size_hint[0], 0))
    msh_h = max(0, _safe_int(min_size_hint[1], 0))
    min_w = max(0, _safe_int(min_size[0], 0))
    min_h = max(0, _safe_int(min_size[1], 0))
    hfw = max(0, _safe_int(height_for_width, 0))
    pad_w = max(0, _safe_int(extra_pad[0], 0))
    pad_h = max(0, _safe_int(extra_pad[1], 0))

    req_w = max(hint_w, msh_w)
    if req_w > 0:
        req_w += pad_w
    req_h = max(hint_h, msh_h, hfw)
    if req_h > 0:
        req_h += pad_h

    if has_explicit_size:
        desired_w = max(cur_w, req_w, min_w)
        desired_h = max(cur_h, req_h, min_h)
    else:
        desired_w = max(req_w, min_w) if max(req_w, min_w) > 0 else cur_w
        desired_h = max(req_h, min_h) if max(req_h, min_h) > 0 else cur_h

    ratio = min(1.0, max(0.40, float(max_screen_ratio or DEFAULT_DIALOG_MAX_SCREEN_RATIO)))
    max_w = 0
    max_h = 0
    clamped = False
    overflowed_min_h = False
    clamped_min_w = min_w
    clamped_min_h = min_h

    if avail_size is not None:
        aw = max(0, _safe_int(avail_size[0], 0))
        ah = max(0, _safe_int(avail_size[1], 0))
        if aw > 0:
            max_w = max(min(320, aw), int(aw * ratio))
            if desired_w > max_w:
                desired_w = max_w
                clamped = True
            if clamped_min_w > max_w:
                clamped_min_w = max_w
        if ah > 0:
            max_h = max(min(240, ah), int(ah * ratio))
            hard_min_h = msh_h if msh_h > 0 else hint_h
            if hard_min_h > max_h:
                overflowed_min_h = True
            if desired_h > max_h:
                desired_h = max_h
                clamped = True
            if clamped_min_h > max_h:
                clamped_min_h = max_h

    target_w = max(1, desired_w)
    target_h = max(1, desired_h)
    resized = (target_w != cur_w) or (target_h != cur_h)
    return DialogAutoFitResult(
        width=target_w,
        height=target_h,
        min_width=clamped_min_w,
        min_height=clamped_min_h,
        max_width=max_w,
        max_height=max_h,
        resized=resized,
        clamped_to_screen=clamped,
        overflowed_min_height=overflowed_min_h,
    )


def wrap_widget_in_scroll_area(
    content: Any,
    parent: Any = None,
    *,
    horizontal_as_needed: bool = True,
) -> Any:
    """Wrap a tall dialog section or page in a borderless, resizable ``QScrollArea``.

    Safe against double-wrapping: returns ``content`` unchanged if it is already
    a ``QScrollArea``.
    """
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFrame, QScrollArea

    if content is None or isinstance(content, QScrollArea):
        return content

    scroll = QScrollArea(parent)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    scroll.setHorizontalScrollBarPolicy(
        Qt.ScrollBarPolicy.ScrollBarAsNeeded
        if horizontal_as_needed
        else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    )
    scroll.setWidget(content)
    return scroll


def _is_button_footer_item(layout_item: Any) -> bool:
    """Return True if a trailing QVBoxLayout item is a dialog action button row."""
    try:
        from PySide6.QtWidgets import QDialogButtonBox, QHBoxLayout, QPushButton
    except Exception:
        return False

    w = layout_item.widget() if hasattr(layout_item, "widget") else None
    if w is not None:
        return isinstance(w, QDialogButtonBox)

    sub = layout_item.layout() if hasattr(layout_item, "layout") else None
    if sub is not None and isinstance(sub, QHBoxLayout):
        btn_count = 0
        for idx in range(sub.count()):
            child = sub.itemAt(idx)
            cw = child.widget() if child is not None and hasattr(child, "widget") else None
            if cw is not None:
                if isinstance(cw, (QPushButton, QDialogButtonBox)):
                    btn_count += 1
                else:
                    return False
            elif child is not None and hasattr(child, "layout") and child.layout() is not None:
                return False
        return btn_count > 0
    return False


def _ensure_dialog_scroll_fallback(dialog: Any) -> bool:
    """Wrap an overflowing non-scrolling ``QVBoxLayout`` dialog body in a ``QScrollArea``.

    Preserves any trailing ``QDialogButtonBox`` or button-only ``QHBoxLayout``
    pinned outside the scroll viewport so OK/Cancel buttons stay reachable.
    """
    if dialog is None or getattr(dialog, "_rtvs_autofit_scroll_wrapped", False):
        return False
    if getattr(dialog, "_rtvs_no_auto_scroll", False):
        return False
    try:
        from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

        layout = dialog.layout() if hasattr(dialog, "layout") else None
        if layout is None or type(layout) is not QVBoxLayout:
            return False
        if layout.count() < 2:
            return False
        if hasattr(dialog, "findChildren") and dialog.findChildren(QScrollArea):
            return False

        last_item = layout.itemAt(layout.count() - 1)
        pin_footer = last_item is not None and _is_button_footer_item(last_item)
        wrap_count = layout.count() - (1 if pin_footer else 0)
        if wrap_count < 1:
            return False

        scroll_container = QWidget(dialog)
        inner_layout = QVBoxLayout(scroll_container)
        inner_layout.setContentsMargins(0, 0, 4, 0)
        spacing = _safe_int(layout.spacing(), 8) if hasattr(layout, "spacing") else 8
        inner_layout.setSpacing(max(4, spacing))

        for _ in range(wrap_count):
            stretch = _safe_int(layout.stretch(0), 0) if hasattr(layout, "stretch") else 0
            item = layout.takeAt(0)
            if item is None:
                break
            w = item.widget() if hasattr(item, "widget") else None
            sub = item.layout() if hasattr(item, "layout") else None
            if w is not None:
                inner_layout.addWidget(w, stretch)
            elif sub is not None:
                inner_layout.addLayout(sub, stretch)
            else:
                inner_layout.addItem(item)

        scroll = wrap_widget_in_scroll_area(scroll_container, parent=dialog)
        layout.insertWidget(0, scroll, 1)
        layout.activate()
        dialog._rtvs_autofit_scroll_wrapped = True
        return True
    except Exception:
        return False


def _resolve_dialog_screen_available_rect(dialog: Any) -> Optional[Tuple[int, int, int, int]]:
    """Return ``(x, y, w, h)`` for the active monitor's available work area, or None."""
    try:
        from PySide6.QtGui import QGuiApplication

        screen = None
        if hasattr(dialog, "screen"):
            screen = dialog.screen()
        if screen is None and hasattr(dialog, "parentWidget"):
            parent = dialog.parentWidget()
            if parent is not None and hasattr(parent, "screen"):
                screen = parent.screen()
        if screen is None and hasattr(QGuiApplication, "screenAt") and hasattr(dialog, "frameGeometry"):
            fg = dialog.frameGeometry()
            if hasattr(fg, "center"):
                screen = QGuiApplication.screenAt(fg.center())
        if screen is None and hasattr(QGuiApplication, "primaryScreen"):
            screen = QGuiApplication.primaryScreen()
        if screen is not None and hasattr(screen, "availableGeometry"):
            ag = screen.availableGeometry()
            ax, ay, aw, ah = _unpack_rect(ag)
            if aw > 0 and ah > 0:
                return ax, ay, aw, ah
    except Exception:
        pass
    return None


def _is_system_dialog(dialog: Any) -> bool:
    for cls in type(dialog).__mro__:
        if cls.__name__ in _SYSTEM_DIALOG_CLASS_NAMES:
            return True
    return False


def fit_dialog_to_contents(
    dialog: Any,
    *,
    max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO,
    allow_scroll_fallback: bool = True,
    force: bool = False,
) -> Optional[DialogAutoFitResult]:
    """Expand a dialog on first show if its initial size is smaller than ``sizeHint()``.

    - Clamps to ``max_screen_ratio`` (default 90%) of the active monitor's available
      geometry and relaxes overly large ``minimumSize()`` bounds if needed.
    - Wraps tall overflowing non-scrolling ``QVBoxLayout`` dialog bodies in a
      borderless ``QScrollArea`` (preserving bottom buttons) when the dialog's
      minimum height exceeds the screen clamp.
    - Nudges the dialog gently back inside the active screen's work area if
      expanding pushed an edge off-screen.
    """
    if dialog is None or getattr(dialog, "_rtvs_skip_autofit", False):
        return None
    if not force and getattr(dialog, "_rtvs_autofit_done", False):
        return None
    if _is_system_dialog(dialog):
        return None

    try:
        if hasattr(dialog, "isMaximized") and dialog.isMaximized():
            return None
        if hasattr(dialog, "isFullScreen") and dialog.isFullScreen():
            return None

        layout = dialog.layout() if hasattr(dialog, "layout") else None
        if layout is not None and hasattr(layout, "activate"):
            layout.activate()

        from PySide6.QtCore import Qt

        has_explicit_size = True
        if hasattr(dialog, "testAttribute"):
            wa_resized = getattr(getattr(Qt, "WidgetAttribute", Qt), "WA_Resized", None)
            if wa_resized is not None:
                res_attr = dialog.testAttribute(wa_resized)
                if isinstance(res_attr, bool):
                    has_explicit_size = res_attr

        cur_w = _safe_int(dialog.width(), 0) if hasattr(dialog, "width") else 0
        cur_h = _safe_int(dialog.height(), 0) if hasattr(dialog, "height") else 0

        sh = dialog.sizeHint() if hasattr(dialog, "sizeHint") else None
        sh_w = _safe_int(sh.width(), 0) if sh is not None and hasattr(sh, "width") else 0
        sh_h = _safe_int(sh.height(), 0) if sh is not None and hasattr(sh, "height") else 0

        msh = dialog.minimumSizeHint() if hasattr(dialog, "minimumSizeHint") else None
        msh_w = _safe_int(msh.width(), 0) if msh is not None and hasattr(msh, "width") else 0
        msh_h = _safe_int(msh.height(), 0) if msh is not None and hasattr(msh, "height") else 0

        min_w = _safe_int(dialog.minimumWidth(), 0) if hasattr(dialog, "minimumWidth") else 0
        min_h = _safe_int(dialog.minimumHeight(), 0) if hasattr(dialog, "minimumHeight") else 0

        if not hasattr(dialog, "_rtvs_pre_autofit_metrics"):
            dialog._rtvs_pre_autofit_metrics = {
                "init_size": (cur_w, cur_h),
                "has_explicit_size": has_explicit_size,
                "pre_autofit_size_hint": (sh_w, sh_h),
                "pre_autofit_min_hint": (msh_w, msh_h),
            }

        avail_rect = _resolve_dialog_screen_available_rect(dialog)
        avail_size = (avail_rect[2], avail_rect[3]) if avail_rect is not None else None

        # First pass determines target width so we can query wrapped height-for-width
        prelim = compute_autofit_dialog_size(
            (cur_w, cur_h),
            (sh_w, sh_h),
            (msh_w, msh_h),
            (min_w, min_h),
            avail_size,
            has_explicit_size=has_explicit_size,
            max_screen_ratio=max_screen_ratio,
        )

        hfw = 0
        if prelim.width > 0:
            if layout is not None and hasattr(layout, "hasHeightForWidth") and layout.hasHeightForWidth() and hasattr(layout, "totalHeightForWidth"):
                hfw = _safe_int(layout.totalHeightForWidth(prelim.width), 0)
            elif hasattr(dialog, "hasHeightForWidth") and dialog.hasHeightForWidth() and hasattr(dialog, "heightForWidth"):
                hfw = _safe_int(dialog.heightForWidth(prelim.width), 0)

        result = compute_autofit_dialog_size(
            (cur_w, cur_h),
            (sh_w, sh_h),
            (msh_w, msh_h),
            (min_w, min_h),
            avail_size,
            has_explicit_size=has_explicit_size,
            height_for_width=hfw,
            max_screen_ratio=max_screen_ratio,
        )

        # Emergency scroll-area fallback when minimum height genuinely overflows the screen
        if allow_scroll_fallback and result.overflowed_min_height:
            if _ensure_dialog_scroll_fallback(dialog):
                sh2 = dialog.sizeHint() if hasattr(dialog, "sizeHint") else None
                sh2_w = _safe_int(sh2.width(), sh_w) if sh2 is not None and hasattr(sh2, "width") else sh_w
                sh2_h = _safe_int(sh2.height(), sh_h) if sh2 is not None and hasattr(sh2, "height") else sh_h
                msh2 = dialog.minimumSizeHint() if hasattr(dialog, "minimumSizeHint") else None
                msh2_w = _safe_int(msh2.width(), 0) if msh2 is not None and hasattr(msh2, "width") else 0
                msh2_h = _safe_int(msh2.height(), 0) if msh2 is not None and hasattr(msh2, "height") else 0
                result = compute_autofit_dialog_size(
                    (cur_w, cur_h),
                    (sh2_w, sh2_h),
                    (msh2_w, msh2_h),
                    (min_w, min_h),
                    avail_size,
                    has_explicit_size=has_explicit_size,
                    max_screen_ratio=max_screen_ratio,
                )

        # Relax minimumSize if it exceeds the active monitor's clamped ceiling
        if (result.min_width < min_w or result.min_height < min_h) and hasattr(dialog, "setMinimumSize"):
            dialog.setMinimumSize(result.min_width, result.min_height)

        if result.resized and hasattr(dialog, "resize"):
            dialog.resize(result.width, result.height)

        # Keep outer window frame cleanly within the active monitor's available work area
        if avail_rect is not None and hasattr(dialog, "frameGeometry") and hasattr(dialog, "move"):
            ax, ay, aw, ah = avail_rect
            fg = dialog.frameGeometry()
            fx = _safe_int(fg.x(), ax) if hasattr(fg, "x") else ax
            fy = _safe_int(fg.y(), ay) if hasattr(fg, "y") else ay
            ml, mt, mr, mb = measure_window_frame_margins(dialog)
            outer_w = result.width + ml + mr
            outer_h = result.height + mt + mb
            new_fx = max(ax, min(fx, ax + max(0, aw - outer_w)))
            new_fy = max(ay, min(fy, ay + max(0, ah - outer_h)))
            if (new_fx, new_fy) != (fx, fy):
                dialog.move(new_fx, new_fy)

        dialog._rtvs_autofit_done = True
        return result
    except Exception:
        return None


_AUTOFIT_FILTER_CLASSES: Optional[Tuple[Any, Any]] = None


def _get_autofit_filter_classes():
    """Lazily create QObject event filter subclasses so module stays headless-safe."""
    global _AUTOFIT_FILTER_CLASSES
    if _AUTOFIT_FILTER_CLASSES is not None:
        return _AUTOFIT_FILTER_CLASSES

    from PySide6.QtCore import QEvent, QObject
    from PySide6.QtWidgets import QDialog

    show_event_type = getattr(getattr(QEvent, "Type", QEvent), "Show", 17)

    class _DialogAutoFitFilter(QObject):
        def __init__(self, dialog, max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO):
            super().__init__(dialog if isinstance(dialog, QObject) else None)
            self._dialog = dialog
            self._max_screen_ratio = max_screen_ratio

        def eventFilter(self, watched, event):
            try:
                if (
                    watched is self._dialog
                    and event is not None
                    and event.type() == show_event_type
                    and not (hasattr(event, "spontaneous") and event.spontaneous())
                    and not getattr(self._dialog, "_rtvs_autofit_done", False)
                ):
                    fit_dialog_to_contents(self._dialog, max_screen_ratio=self._max_screen_ratio)
            except Exception:
                pass
            return False

    class _GlobalDialogAutoFitFilter(QObject):
        def __init__(self, app, max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO):
            super().__init__(app if isinstance(app, QObject) else None)
            self._app = app
            self._max_screen_ratio = max_screen_ratio

        def eventFilter(self, watched, event):
            try:
                if (
                    event is not None
                    and event.type() == show_event_type
                    and isinstance(watched, QDialog)
                    and not (hasattr(event, "spontaneous") and event.spontaneous())
                    and not getattr(watched, "_rtvs_autofit_done", False)
                    and not getattr(watched, "_rtvs_skip_autofit", False)
                ):
                    fit_dialog_to_contents(watched, max_screen_ratio=self._max_screen_ratio)
            except Exception:
                pass
            return False

    _AUTOFIT_FILTER_CLASSES = (_DialogAutoFitFilter, _GlobalDialogAutoFitFilter)
    return _AUTOFIT_FILTER_CLASSES


def install_dialog_autofit(
    dialog: Any,
    *,
    max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO,
) -> bool:
    """Attach a first-show auto-fit event filter to a single dialog (idempotent)."""
    if dialog is None or getattr(dialog, "_rtvs_autofit_installed", False):
        return False
    if _is_system_dialog(dialog):
        return False
    try:
        if not hasattr(dialog, "installEventFilter"):
            return False
        dialog_filter_cls, _ = _get_autofit_filter_classes()
        filt = dialog_filter_cls(dialog, max_screen_ratio=max_screen_ratio)
        dialog.installEventFilter(filt)
        dialog._rtvs_autofit_filter = filt
        dialog._rtvs_autofit_installed = True
        return True
    except Exception:
        return False


def install_global_dialog_autofit(
    app: Any = None,
    *,
    max_screen_ratio: float = DEFAULT_DIALOG_MAX_SCREEN_RATIO,
) -> bool:
    """Install an application-wide first-show auto-fit safeguard for all QDialogs (idempotent)."""
    try:
        if app is None:
            from PySide6.QtWidgets import QApplication
            app = QApplication.instance()
        if app is None or getattr(app, "_rtvs_global_dialog_autofit_installed", False):
            return False
        if not hasattr(app, "installEventFilter"):
            return False
        _, global_filter_cls = _get_autofit_filter_classes()
        filt = global_filter_cls(app, max_screen_ratio=max_screen_ratio)
        app.installEventFilter(filt)
        app._rtvs_global_dialog_autofit_filter = filt
        app._rtvs_global_dialog_autofit_installed = True
        return True
    except Exception:
        return False

