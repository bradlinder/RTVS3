# timeline_painter.pyi — Typing and Interface Stub for timeline_painter
from __future__ import annotations
from __future__ import annotations
import math
from bisect import bisect_left, bisect_right
from typing import Any, Optional
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from core_utils import calculate_fade_curve_factor, calculate_fade_out_factor

def resolve_story_builder_clip_label(story: Any) -> str:
    ...

def render_waveform_buffer(canvas: Any, width: int, height: int) -> QPixmap:
    ...

def paint_timeline_canvas(canvas: Any, painter: QPainter, event: Any):
    ...
