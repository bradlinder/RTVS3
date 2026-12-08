"""Radio & TV Story Segmenter — Interactive Transcript Formatting Mixin.

Provides:
- TranscriptFormattingMixin: Bold, italic, underline, strikethrough, highlight,
  and formatting clear/query methods for InteractiveTranscriptEdit.
"""

from __future__ import annotations
from typing import Any, Dict, Optional, Set

try:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import (
        QBrush,
        QColor,
        QFont,
        QTextCharFormat,
        QTextCursor,
    )
except ImportError:
    from qt_compat import _ensure_pyside6_fallback
    _ensure_pyside6_fallback()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import (
        QBrush,
        QColor,
        QFont,
        QTextCharFormat,
        QTextCursor,
    )


class TranscriptFormattingMixin:
    """Mixin for text formatting actions (bold, italic, underline, highlight, clear)."""

    def _apply_style_toggle(self, fmt: QTextCharFormat, word_key: str, enabled: bool, undo_label: str):
        cursor = self.textCursor()
        main_win = self.window()
        t_data = getattr(self, "transcript_data", None)
        if not t_data and hasattr(main_win, "transcript"):
            t_data = main_win.transcript
        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None
        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True
        try:
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.mergeCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            else:
                self.mergeCurrentCharFormat(fmt)

            if t_data and isinstance(t_data, dict) and "segments" in t_data:
                flat_words = []
                for s_i, seg in enumerate(t_data["segments"]):
                    words = seg.get("words", [])
                    if words:
                        for w_i, w in enumerate(words):
                            flat_words.append({"seg_idx": s_i, "word_idx": w_i, "word_dict": w})
                    else:
                        flat_words.append({"seg_idx": s_i, "word_idx": -1, "word_dict": seg})
                for f_i in self._get_target_word_indices_for_selection_or_cursor(flat_words):
                    w_dict = flat_words[f_i]["word_dict"]
                    if enabled:
                        w_dict[word_key] = True
                    else:
                        w_dict.pop(word_key, None)
        finally:
            if hasattr(main_win, "is_updating_transcript_view"):
                main_win.is_updating_transcript_view = False

        if before_state and hasattr(main_win, "_commit_project_state_change"):
            main_win._commit_project_state_change(before_state, undo_label)
        self.setFocus()
        if hasattr(self, "formatChanged"):
            self.formatChanged.emit()

    def toggle_bold(self):
        fmt = QTextCharFormat()
        enable = not (self.fontWeight() > QFont.Weight.Medium)
        fmt.setFontWeight(QFont.Weight.Bold if enable else QFont.Weight.Normal)
        self._apply_style_toggle(fmt, "bold", enable, "Toggle Bold")

    def toggle_italic(self):
        fmt = QTextCharFormat()
        enable = not self.fontItalic()
        fmt.setFontItalic(enable)
        self._apply_style_toggle(fmt, "italic", enable, "Toggle Italic")

    def toggle_underline(self):
        fmt = QTextCharFormat()
        enable = not self.fontUnderline()
        fmt.setFontUnderline(enable)
        self._apply_style_toggle(fmt, "underline", enable, "Toggle Underline")

    def toggle_strikethrough(self):
        fmt = QTextCharFormat()
        enable = not self.currentCharFormat().fontStrikeOut()
        fmt.setFontStrikeOut(enable)
        self._apply_style_toggle(fmt, "strike", enable, "Toggle Strikethrough")

    def _get_target_word_indices_for_selection_or_cursor(self, flat_words):
        cursor = self.textCursor()
        total_words = len(flat_words)
        if total_words == 0:
            return set()

        targeted_indices = set()
        seg_word_to_fi = {}
        for f_i, fw in enumerate(flat_words):
            seg_word_to_fi[(fw["seg_idx"], fw["word_idx"])] = f_i

        if cursor.hasSelection():
            sel_start = min(cursor.selectionStart(), cursor.selectionEnd())
            sel_end = max(cursor.selectionStart(), cursor.selectionEnd())

            if hasattr(self, "char_timestamp_map") and self.char_timestamp_map:
                for item in self.char_timestamp_map:
                    if len(item) >= 6:
                        a, b, s_idx = item[0], item[1], int(item[4])
                        w_idx = int(item[5]) if item[5] is not None else -1
                    elif len(item) >= 4:
                        a, b, s_idx = item[0], item[1], int(item[2])
                        w_idx = int(item[3]) if item[3] is not None else -1
                    else:
                        continue
                    if b > sel_start and a < sel_end:
                        fi = seg_word_to_fi.get((s_idx, w_idx))
                        if fi is not None:
                            targeted_indices.add(fi)

            if not targeted_indices and hasattr(self, "anchor_ranges") and self.anchor_ranges:
                for anchor_name, (a_start, a_end) in self.anchor_ranges.items():
                    if a_end > sel_start and a_start < sel_end:
                        if anchor_name.startswith("word:"):
                            parts = anchor_name.split(":")
                            if len(parts) >= 4 and parts[2].isdigit() and parts[3].isdigit():
                                fi = seg_word_to_fi.get((int(parts[2]), int(parts[3])))
                                if fi is not None:
                                    targeted_indices.add(fi)
                        elif anchor_name.startswith("w_"):
                            parts = anchor_name.split("_")
                            if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
                                fi = seg_word_to_fi.get((int(parts[1]), int(parts[2])))
                                if fi is not None:
                                    targeted_indices.add(fi)

            if not targeted_indices:
                doc = self.document()
                start_block = doc.findBlock(sel_start).blockNumber()
                end_block = doc.findBlock(sel_end).blockNumber()
                for f_i, fw in enumerate(flat_words):
                    if start_block <= fw["seg_idx"] <= end_block:
                        targeted_indices.add(f_i)
        else:
            pos = cursor.position()
            if hasattr(self, "char_timestamp_map") and self.char_timestamp_map:
                for item in self.char_timestamp_map:
                    if len(item) >= 6:
                        a, b, s_idx = item[0], item[1], int(item[4])
                        w_idx = int(item[5]) if item[5] is not None else -1
                    elif len(item) >= 4:
                        a, b, s_idx = item[0], item[1], int(item[2])
                        w_idx = int(item[3]) if item[3] is not None else -1
                    else:
                        continue
                    if a <= pos <= b:
                        fi = seg_word_to_fi.get((s_idx, w_idx))
                        if fi is not None:
                            targeted_indices.add(fi)
                            break

            if not targeted_indices and hasattr(self, "anchor_ranges") and self.anchor_ranges:
                for anchor_name, (a_start, a_end) in self.anchor_ranges.items():
                    if a_start <= pos <= a_end:
                        if anchor_name.startswith("word:"):
                            parts = anchor_name.split(":")
                            if len(parts) >= 4 and parts[2].isdigit() and parts[3].isdigit():
                                fi = seg_word_to_fi.get((int(parts[2]), int(parts[3])))
                                if fi is not None:
                                    targeted_indices.add(fi)
                                    break
                        elif anchor_name.startswith("w_"):
                            parts = anchor_name.split("_")
                            if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
                                fi = seg_word_to_fi.get((int(parts[1]), int(parts[2])))
                                if fi is not None:
                                    targeted_indices.add(fi)
                                    break

            if not targeted_indices:
                doc = self.document()
                curr_block = doc.findBlock(pos).blockNumber()
                for f_i, fw in enumerate(flat_words):
                    if fw["seg_idx"] == curr_block:
                        targeted_indices.add(f_i)

        return targeted_indices

    def toggle_highlight(self, color_name="#fef08a", force_apply=False):
        cursor = self.textCursor()
        main_win = self.window()
        t_data = getattr(self, "transcript_data", None)
        if not t_data and hasattr(main_win, "transcript"):
            t_data = main_win.transcript

        flat_words = []
        targeted = set()
        if t_data and isinstance(t_data, dict) and "segments" in t_data:
            for s_i, seg in enumerate(t_data["segments"]):
                words = seg.get("words", [])
                if words:
                    for w_i, w in enumerate(words):
                        flat_words.append({"seg_idx": s_i, "word_idx": w_i, "word_dict": w})
                else:
                    flat_words.append({"seg_idx": s_i, "word_idx": -1, "word_dict": seg})
            targeted = self._get_target_word_indices_for_selection_or_cursor(flat_words)

        if force_apply:
            should_apply = True
        elif targeted:
            # Toggle off if targeted words are already highlighted in this color; otherwise apply/recolor
            norm_target = str(color_name or "#fef08a").strip().lower()
            existing_colors = [str(flat_words[f_i]["word_dict"].get("highlight") or "").strip().lower() for f_i in targeted]
            all_highlighted = all(bool(c) for c in existing_colors)
            all_same_color = all_highlighted and all(c == norm_target for c in existing_colors)
            should_apply = not all_same_color
        else:
            current_bg = self.currentCharFormat().background().color()
            has_color = current_bg.isValid() and current_bg.alpha() > 0 and self.currentCharFormat().background().style() != Qt.BrushStyle.NoBrush
            should_apply = not has_color

        fmt = QTextCharFormat()
        if should_apply:
            c = QColor(color_name)
            c.setAlpha(220)
            fmt.setBackground(QBrush(c))
            fmt.setForeground(QBrush(QColor("#1e293b")))
        else:
            fmt.setBackground(QBrush(Qt.BrushStyle.NoBrush))
            fmt.setForeground(QBrush(Qt.BrushStyle.NoBrush))

        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True

        try:
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.mergeCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            else:
                self.mergeCurrentCharFormat(fmt)

            for f_i in targeted:
                w_dict = flat_words[f_i]["word_dict"]
                if should_apply:
                    w_dict["highlight"] = color_name
                else:
                    w_dict.pop("highlight", None)
        finally:
            if hasattr(main_win, "is_updating_transcript_view"):
                main_win.is_updating_transcript_view = False

        if before_state and hasattr(main_win, "_commit_project_state_change"):
            main_win._commit_project_state_change(before_state, "Apply Highlight" if should_apply else "Remove Highlight")

        if self.isReadOnly() and hasattr(main_win, "render_transcript"):
            sb = self.verticalScrollBar()
            prev_scroll = sb.value() if sb is not None else 0
            main_win.render_transcript()
            if sb is not None:
                sb.setValue(prev_scroll)

        self.setFocus()
        if hasattr(self, "formatChanged"):
            self.formatChanged.emit()
        if hasattr(self, "update_extra_selections"):
            self.update_extra_selections()

    def remove_highlight(self):
        cursor = self.textCursor()
        fmt = QTextCharFormat()
        fmt.setBackground(QBrush(Qt.BrushStyle.NoBrush))
        fmt.setForeground(QBrush(Qt.BrushStyle.NoBrush))

        main_win = self.window()
        t_data = getattr(self, "transcript_data", None)
        if not t_data and hasattr(main_win, "transcript"):
            t_data = main_win.transcript

        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True

        try:
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.mergeCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            else:
                self.mergeCurrentCharFormat(fmt)

            if t_data and isinstance(t_data, dict) and "segments" in t_data:
                segments = t_data["segments"]
                flat_words = []
                for s_i, seg in enumerate(segments):
                    words = seg.get("words", [])
                    if words:
                        for w_i, w in enumerate(words):
                            flat_words.append({"seg_idx": s_i, "word_idx": w_i, "word_dict": w})
                    else:
                        flat_words.append({"seg_idx": s_i, "word_idx": -1, "word_dict": seg})

                targeted = self._get_target_word_indices_for_selection_or_cursor(flat_words)
                for f_i in targeted:
                    flat_words[f_i]["word_dict"].pop("highlight", None)
        finally:
            if hasattr(main_win, "is_updating_transcript_view"):
                main_win.is_updating_transcript_view = False

        if before_state and hasattr(main_win, "_commit_project_state_change"):
            main_win._commit_project_state_change(before_state, "Remove Highlight")

        if self.isReadOnly() and hasattr(main_win, "render_transcript"):
            sb = self.verticalScrollBar()
            prev_scroll = sb.value() if sb is not None else 0
            main_win.render_transcript()
            if sb is not None:
                sb.setValue(prev_scroll)

        self.setFocus()
        if hasattr(self, "formatChanged"):
            self.formatChanged.emit()
        if hasattr(self, "update_extra_selections"):
            self.update_extra_selections()

    def clear_formatting(self):
        cursor = self.textCursor()
        main_win = self.window()
        t_data = getattr(self, "transcript_data", None)
        if not t_data and hasattr(main_win, "transcript"):
            t_data = main_win.transcript
        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        fmt.setFontStrikeOut(False)
        fmt.setBackground(QBrush(Qt.BrushStyle.NoBrush))
        fmt.setForeground(QBrush(Qt.BrushStyle.NoBrush))
        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True
        try:
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.setCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            else:
                self.setCurrentCharFormat(fmt)

            if t_data and isinstance(t_data, dict) and "segments" in t_data:
                flat_words = []
                for s_i, seg in enumerate(t_data["segments"]):
                    words = seg.get("words", [])
                    if words:
                        for w_i, w in enumerate(words):
                            flat_words.append({"seg_idx": s_i, "word_idx": w_i, "word_dict": w})
                    else:
                        flat_words.append({"seg_idx": s_i, "word_idx": -1, "word_dict": seg})
                for f_i in self._get_target_word_indices_for_selection_or_cursor(flat_words):
                    w_dict = flat_words[f_i]["word_dict"]
                    for k in ("bold", "italic", "underline", "strike", "strikethrough", "highlight"):
                        w_dict.pop(k, None)
        finally:
            if hasattr(main_win, "is_updating_transcript_view"):
                main_win.is_updating_transcript_view = False

        if before_state and hasattr(main_win, "_commit_project_state_change"):
            main_win._commit_project_state_change(before_state, "Clear Formatting")

        if self.isReadOnly() and hasattr(main_win, "render_transcript"):
            sb = self.verticalScrollBar()
            prev_scroll = sb.value() if sb is not None else 0
            main_win.render_transcript()
            if sb is not None:
                sb.setValue(prev_scroll)

        self.setFocus()
        if hasattr(self, "formatChanged"):
            self.formatChanged.emit()
        if hasattr(self, "update_extra_selections"):
            self.update_extra_selections()

    def get_current_formatting(self):
        fmt = self.currentCharFormat()
        bg = fmt.background().color()
        has_highlight = bg.isValid() and bg.alpha() > 0 and fmt.background().style() != Qt.BrushStyle.NoBrush
        return {
            "bold": fmt.fontWeight() > QFont.Weight.Medium,
            "italic": fmt.fontItalic(),
            "underline": fmt.fontUnderline(),
            "strike": fmt.fontStrikeOut(),
            "highlight": has_highlight,
        }
