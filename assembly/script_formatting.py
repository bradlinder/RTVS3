"""assembly/script_formatting.py — Headless Broadcast Script Formatting & Producer Notes Engine.

Strictly headless (zero Qt GUI imports) helpers for Milestone 4.11:
1. Anchor Emphasis Formatting & Highlighting:
   - Character-range span normalization and merging (`normalize_format_spans`)
   - Splitting clip/narration text into contiguous styled runs (`split_text_into_styled_runs`)
     for `.docx`, `.pdf`, and script editor rendering
   - Toggling Bold, Italic, Underline, and Highlight colors (`toggle_format_on_spans`)
2. Editorial Comments & Producer Notes:
   - Validation and normalization of range-anchored clip comments (`normalize_clip_comments`)
   - Adapter converting Story Builder clips into Standard View's `CommentsPanel` segment schema
     (`build_comments_panel_items`)
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import DEFAULT_NARRATION_WPM, AssemblyClip

VALID_HIGHLIGHT_COLORS: Tuple[str, ...] = ("yellow", "green", "cyan", "pink")

# Theme-aware UI hex colors + python-docx WD_COLOR_INDEX names + PDF RGB tuples
HIGHLIGHT_PALETTE: Dict[str, Dict[str, Any]] = {
    "yellow": {
        "label": "Yellow",
        "ui_dark": "#5c4d14",
        "ui_light": "#fef08a",
        "docx_color": "YELLOW",
        "pdf_rgb": (1.0, 0.96, 0.65),
    },
    "green": {
        "label": "Green",
        "ui_dark": "#194a2e",
        "ui_light": "#bbf7d0",
        "docx_color": "BRIGHT_GREEN",
        "pdf_rgb": (0.80, 0.97, 0.84),
    },
    "cyan": {
        "label": "Blue / Cyan",
        "ui_dark": "#16465c",
        "ui_light": "#bae6fd",
        "docx_color": "TURQUOISE",
        "pdf_rgb": (0.80, 0.94, 1.0),
    },
    "pink": {
        "label": "Pink",
        "ui_dark": "#5c1f3c",
        "ui_light": "#fbcfe8",
        "docx_color": "PINK",
        "pdf_rgb": (1.0, 0.85, 0.92),
    },
}


def sanitize_highlight_name(name: Optional[str]) -> str:
    raw = str(name or "").strip().lower()
    return raw if raw in HIGHLIGHT_PALETTE else ""


# ---------------------------------------------------------------------------
# 1. Anchor Emphasis Formatting Spans
# ---------------------------------------------------------------------------
def _style_key(span: Dict[str, Any]) -> Tuple[bool, bool, bool, str]:
    return (
        bool(span.get("bold", False)),
        bool(span.get("italic", False)),
        bool(span.get("underline", False)),
        sanitize_highlight_name(span.get("highlight")),
    )


def _is_plain_style(key: Tuple[bool, bool, bool, str]) -> bool:
    return not (key[0] or key[1] or key[2] or bool(key[3]))


def normalize_format_spans(
    spans: Sequence[Dict[str, Any]],
    text_len: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Clamp, sort, deduplicate, and merge adjacent identical formatting spans."""
    if not spans:
        return []
    max_len = None if text_len is None else max(0, int(text_len))
    cleaned: List[Dict[str, Any]] = []
    for raw in spans:
        if not isinstance(raw, dict):
            continue
        try:
            s = max(0, int(raw.get("start", 0)))
            e = max(s, int(raw.get("end", s)))
        except (TypeError, ValueError):
            continue
        if max_len is not None:
            s = min(s, max_len)
            e = min(e, max_len)
        if e <= s:
            continue
        key = _style_key(raw)
        if _is_plain_style(key):
            continue
        cleaned.append(
            {
                "start": s,
                "end": e,
                "bold": key[0],
                "italic": key[1],
                "underline": key[2],
                "highlight": key[3],
            }
        )
    if not cleaned:
        return []

    # Resolve overlaps cleanly via elementary boundary intervals
    boundaries = sorted({sp["start"] for sp in cleaned} | {sp["end"] for sp in cleaned})
    merged: List[Dict[str, Any]] = []
    for i in range(len(boundaries) - 1):
        b0, b1 = boundaries[i], boundaries[i + 1]
        if b1 <= b0:
            continue
        bold = False
        italic = False
        underline = False
        hl = ""
        for sp in cleaned:
            if sp["start"] <= b0 and sp["end"] >= b1:
                bold = bold or sp["bold"]
                italic = italic or sp["italic"]
                underline = underline or sp["underline"]
                if sp["highlight"]:
                    hl = sp["highlight"]
        key = (bold, italic, underline, hl)
        if _is_plain_style(key):
            continue
        if merged and merged[-1]["end"] == b0 and _style_key(merged[-1]) == key:
            merged[-1]["end"] = b1
        else:
            merged.append(
                {
                    "start": b0,
                    "end": b1,
                    "bold": bold,
                    "italic": italic,
                    "underline": underline,
                    "highlight": hl,
                }
            )
    return merged


def split_text_into_styled_runs(
    text: str,
    spans: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Split `text` into contiguous styled runs covering `[0, len(text))`."""
    src = str(text or "")
    if not src:
        return []
    norm = normalize_format_spans(spans, text_len=len(src))
    if not norm:
        return [{"text": src, "bold": False, "italic": False, "underline": False, "highlight": ""}]

    runs: List[Dict[str, Any]] = []
    cursor = 0
    for sp in norm:
        s, e = sp["start"], sp["end"]
        if s > cursor:
            runs.append(
                {"text": src[cursor:s], "bold": False, "italic": False, "underline": False, "highlight": ""}
            )
        if e > s:
            runs.append(
                {
                    "text": src[s:e],
                    "bold": sp["bold"],
                    "italic": sp["italic"],
                    "underline": sp["underline"],
                    "highlight": sp["highlight"],
                }
            )
            cursor = e
    if cursor < len(src):
        runs.append(
            {"text": src[cursor:], "bold": False, "italic": False, "underline": False, "highlight": ""}
        )
    return runs


def toggle_format_on_spans(
    spans: Sequence[Dict[str, Any]],
    start: int,
    end: int,
    text_len: int,
    *,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    underline: Optional[bool] = None,
    highlight: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Apply or clear formatting attributes on character range `[start, end)`."""
    n = max(0, int(text_len))
    s = max(0, min(n, int(start)))
    e = max(s, min(n, int(end)))
    if e <= s:
        return normalize_format_spans(spans, text_len=n)

    existing = normalize_format_spans(spans, text_len=n)
    pts = sorted({0, n, s, e} | {sp["start"] for sp in existing} | {sp["end"] for sp in existing})
    out: List[Dict[str, Any]] = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if b <= a:
            continue
        cur = {"bold": False, "italic": False, "underline": False, "highlight": ""}
        for sp in existing:
            if sp["start"] <= a and sp["end"] >= b:
                cur = {
                    "bold": sp["bold"],
                    "italic": sp["italic"],
                    "underline": sp["underline"],
                    "highlight": sp["highlight"],
                }
                break
        if a >= s and b <= e:
            if bold is not None:
                cur["bold"] = bool(bold)
            if italic is not None:
                cur["italic"] = bool(italic)
            if underline is not None:
                cur["underline"] = bool(underline)
            if highlight is not None:
                cur["highlight"] = sanitize_highlight_name(highlight)
        key = _style_key(cur)
        if not _is_plain_style(key):
            out.append({"start": a, "end": b, **cur})
    return normalize_format_spans(out, text_len=n)


# ---------------------------------------------------------------------------
# 2. Range-Anchored Producer Notes / Editorial Comments
# ---------------------------------------------------------------------------
def new_comment_id() -> str:
    return f"cmt_{uuid.uuid4().hex[:10]}"


def normalize_clip_comments(comments: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Validate and normalize range-anchored comment entries on an AssemblyClip."""
    out: List[Dict[str, Any]] = []
    if not isinstance(comments, (list, tuple)):
        return out
    for raw in comments:
        if not isinstance(raw, dict):
            continue
        body = str(raw.get("text") or "").strip()
        if not body:
            continue
        cid = str(raw.get("id") or "").strip() or new_comment_id()
        sel = str(raw.get("selected_text") or "").strip()
        try:
            sc = max(0, int(raw.get("start_char", 0) or 0))
            ec = max(sc, int(raw.get("end_char", sc) or sc))
        except (TypeError, ValueError):
            sc, ec = 0, 0
        out.append(
            {
                "id": cid,
                "text": body,
                "selected_text": sel,
                "start_char": sc,
                "end_char": ec,
                "author": str(raw.get("author") or "Producer").strip() or "Producer",
            }
        )
    return out


def build_comments_panel_items(
    clips: Sequence[AssemblyClip],
    offsets: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    narration_wpm: float = DEFAULT_NARRATION_WPM,
) -> List[Dict[str, Any]]:
    """Build segment-like dicts compatible with Standard View's `CommentsPanel.set_comments()`."""
    offset_map = {
        str(o.get("clip_id") or ""): (float(o.get("timeline_start", 0.0)), float(o.get("timeline_end", 0.0)))
        for o in (offsets or [])
        if isinstance(o, dict) and o.get("clip_id")
    }
    items: List[Dict[str, Any]] = []
    cursor_t = 0.0
    for clip in clips or []:
        if bool(getattr(clip, "is_soft_cut", False)):
            continue
        dur = clip.duration(narration_wpm=narration_wpm)
        if clip.id in offset_map:
            tl_s, tl_e = offset_map[clip.id]
        else:
            tl_s, tl_e = cursor_t, cursor_t + dur
        cursor_t += dur

        for cmt in normalize_clip_comments(getattr(clip, "comments", [])):
            items.append(
                {
                    "clip_id": clip.id,
                    "comment_id": cmt["id"],
                    "start": round(tl_s, 3),
                    "end": round(tl_e, 3),
                    "comments": cmt["text"],
                    "comment_selected_text": cmt["selected_text"] or clip.text[:80],
                    "text": clip.text,
                    "start_char": cmt["start_char"],
                    "end_char": cmt["end_char"],
                    "author": cmt["author"],
                }
            )
    return items


def preserve_clip_annotations(
    clip: Any,
    new_text: str,
    *,
    char_offset: Optional[int] = None,
    keep_unanchored_comments: bool = True,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Preserve and remap range-anchored comments and formatting spans across trim/split/pad edits."""
    orig_comments = list(getattr(clip, "comments", None) or [])
    orig_formatting = list(getattr(clip, "formatting", None) or [])
    if not orig_comments and not orig_formatting:
        return [], []

    orig_text = str(getattr(clip, "text", "") or "")
    target_text = str(new_text or "")
    new_len = len(target_text)

    # Determine shift from orig_text coordinates -> target_text coordinates:
    # target_idx = orig_idx + shift
    if char_offset is not None:
        shift = -int(char_offset)
    elif target_text == orig_text:
        shift = 0
    elif target_text and orig_text and target_text in orig_text:
        shift = -orig_text.find(target_text)
    elif orig_text and target_text and orig_text in target_text:
        shift = target_text.find(orig_text)
    else:
        shift = 0

    remapped_fmt: List[Dict[str, Any]] = []
    for sp in orig_formatting:
        if not isinstance(sp, dict):
            continue
        try:
            s = int(sp.get("start", 0)) + shift
            e = int(sp.get("end", s)) + shift
        except (TypeError, ValueError):
            continue
        s_clamped = max(0, min(new_len, s))
        e_clamped = max(0, min(new_len, e))
        if e_clamped > s_clamped:
            remapped_fmt.append(
                {
                    "start": s_clamped,
                    "end": e_clamped,
                    "bold": bool(sp.get("bold", False)),
                    "italic": bool(sp.get("italic", False)),
                    "underline": bool(sp.get("underline", False)),
                    "highlight": sanitize_highlight_name(sp.get("highlight")),
                }
            )
    final_fmt = normalize_format_spans(remapped_fmt, text_len=new_len)

    remapped_comments: List[Dict[str, Any]] = []
    for raw in normalize_clip_comments(orig_comments):
        sc = int(raw.get("start_char", 0))
        ec = int(raw.get("end_char", sc))
        if ec <= sc:
            if keep_unanchored_comments:
                remapped_comments.append(dict(raw))
            continue
        ns = sc + shift
        ne = ec + shift
        if ne <= 0 or ns >= new_len:
            continue
        c_copy = dict(raw)
        c_copy["start_char"] = max(0, min(new_len, ns))
        c_copy["end_char"] = max(c_copy["start_char"], min(new_len, ne))
        remapped_comments.append(c_copy)

    return remapped_comments, final_fmt


def merge_clip_annotations(
    left: Any,
    right: Any,
    merged_text: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Combine and shift comments and formatting spans when healing two contiguous split clips."""
    left_text = str(getattr(left, "text", "") or "")
    right_text = str(getattr(right, "text", "") or "")
    target_text = str(merged_text or "")
    new_len = len(target_text)

    if left_text and right_text:
        r_offset = len(left_text) + 1
        found_r = target_text.find(right_text, max(0, len(left_text) - 1))
        if found_r >= 0:
            r_offset = found_r
    else:
        r_offset = 0

    merged_fmt: List[Dict[str, Any]] = []
    for sp in list(getattr(left, "formatting", None) or []):
        if isinstance(sp, dict):
            merged_fmt.append(dict(sp))
    for sp in list(getattr(right, "formatting", None) or []):
        if not isinstance(sp, dict):
            continue
        try:
            s = int(sp.get("start", 0)) + r_offset
            e = int(sp.get("end", s)) + r_offset
        except (TypeError, ValueError):
            continue
        sp_copy = dict(sp)
        sp_copy["start"] = s
        sp_copy["end"] = e
        merged_fmt.append(sp_copy)
    final_fmt = normalize_format_spans(merged_fmt, text_len=new_len)

    merged_comments: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()
    for cmt in normalize_clip_comments(getattr(left, "comments", None) or []):
        seen_ids.add(cmt["id"])
        merged_comments.append(dict(cmt))
    for cmt in normalize_clip_comments(getattr(right, "comments", None) or []):
        if cmt["id"] in seen_ids:
            continue
        c_copy = dict(cmt)
        sc = int(c_copy.get("start_char", 0))
        ec = int(c_copy.get("end_char", sc))
        if ec > sc:
            c_copy["start_char"] = max(0, min(new_len, sc + r_offset))
            c_copy["end_char"] = max(c_copy["start_char"], min(new_len, ec + r_offset))
        seen_ids.add(c_copy["id"])
        merged_comments.append(c_copy)

    return merged_comments, final_fmt


__all__ = [
    "VALID_HIGHLIGHT_COLORS",
    "HIGHLIGHT_PALETTE",
    "sanitize_highlight_name",
    "normalize_format_spans",
    "split_text_into_styled_runs",
    "toggle_format_on_spans",
    "new_comment_id",
    "normalize_clip_comments",
    "build_comments_panel_items",
    "preserve_clip_annotations",
    "merge_clip_annotations",
]
