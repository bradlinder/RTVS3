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
        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()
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
        elif hasattr(main_win, "mark_project_dirty"):
            main_win.mark_project_dirty()
        if self.isReadOnly() and hasattr(main_win, "render_transcript"):
            sb = self.verticalScrollBar()
            prev_scroll = sb.value() if sb is not None else 0
            main_win.render_transcript()
            if sb is not None:
                sb.setValue(prev_scroll)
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

    @staticmethod
    def _norm_highlight_color(word_dict: Dict[str, Any]) -> str:
        val = word_dict.get("highlight")
        if not val or val in (False, "false", "False", 0, None):
            return ""
        if isinstance(val, bool):
            return "#fef08a"
        return str(val).strip().lower()

    @classmethod
    def _expand_contiguous_highlight_span(
        cls,
        flat_words: list,
        seed_indices: Set[int],
        match_same_color: bool = True,
    ) -> Set[int]:
        """Expand seed word indices to cover the full contiguous highlighted span(s) they touch."""
        if not flat_words or not seed_indices:
            return set(seed_indices)
        total = len(flat_words)
        expanded = set(seed_indices)
        for idx in list(seed_indices):
            if not (0 <= idx < total):
                continue
            seed_color = cls._norm_highlight_color(flat_words[idx]["word_dict"])
            if not seed_color:
                continue
            j = idx - 1
            while j >= 0:
                c = cls._norm_highlight_color(flat_words[j]["word_dict"])
                if not c or (match_same_color and c != seed_color):
                    break
                expanded.add(j)
                j -= 1
            j = idx + 1
            while j < total:
                c = cls._norm_highlight_color(flat_words[j]["word_dict"])
                if not c or (match_same_color and c != seed_color):
                    break
                expanded.add(j)
                j += 1
        return expanded

    def _apply_format_to_word_indices(self, fmt: QTextCharFormat, flat_words: list, targeted: Set[int]) -> bool:
        """Apply char format directly across the document ranges of targeted words (preserving cursor)."""
        if not targeted or not flat_words:
            return False
        target_keys = {
            (flat_words[f_i]["seg_idx"], flat_words[f_i]["word_idx"])
            for f_i in targeted
            if 0 <= f_i < len(flat_words)
        }
        ranges = []
        if hasattr(self, "char_timestamp_map") and self.char_timestamp_map:
            for item in self.char_timestamp_map:
                if len(item) >= 6:
                    a, b, s_idx = int(item[0]), int(item[1]), int(item[4])
                    w_idx = int(item[5]) if item[5] is not None else -1
                elif len(item) >= 4:
                    a, b, s_idx = int(item[0]), int(item[1]), int(item[2])
                    w_idx = int(item[3]) if item[3] is not None else -1
                else:
                    continue
                if (s_idx, w_idx) in target_keys and b > a:
                    ranges.append((a, b))

        if not ranges and hasattr(self, "anchor_ranges") and self.anchor_ranges:
            for anchor_name, (a_start, a_end) in self.anchor_ranges.items():
                if a_end <= a_start:
                    continue
                key = None
                if anchor_name.startswith("word:"):
                    parts = anchor_name.split(":")
                    if len(parts) >= 4 and parts[2].isdigit() and parts[3].isdigit():
                        key = (int(parts[2]), int(parts[3]))
                elif anchor_name.startswith("w_"):
                    parts = anchor_name.split("_")
                    if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
                        key = (int(parts[1]), int(parts[2]))
                if key in target_keys:
                    ranges.append((int(a_start), int(a_end)))

        if not ranges:
            return False

        doc = self.document()
        doc_len = max(0, doc.characterCount() - 1) if doc is not None else 0
        if doc_len <= 0:
            return False

        ranges.sort()
        merged = [ranges[0]]
        for a, b in ranges[1:]:
            prev_a, prev_b = merged[-1]
            # Merge adjacent word ranges separated only by short whitespace so highlights are visually continuous
            if a <= prev_b:
                merged[-1] = (prev_a, max(prev_b, b))
            elif a - prev_b <= 3:
                gap_cur = QTextCursor(doc)
                gap_cur.setPosition(min(prev_b, doc_len))
                gap_cur.setPosition(min(a, doc_len), QTextCursor.MoveMode.KeepAnchor)
                if not gap_cur.selectedText().strip():
                    merged[-1] = (prev_a, max(prev_b, b))
                else:
                    merged.append((a, b))
            else:
                merged.append((a, b))

        edit_cur = QTextCursor(doc)
        edit_cur.beginEditBlock()
        try:
            for a, b in merged:
                ca = max(0, min(a, doc_len))
                cb = max(0, min(b, doc_len))
                if cb > ca:
                    edit_cur.setPosition(ca)
                    edit_cur.setPosition(cb, QTextCursor.MoveMode.KeepAnchor)
                    edit_cur.mergeCharFormat(fmt)
        finally:
            edit_cur.endEditBlock()
        return True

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

        existing_colors = [self._norm_highlight_color(flat_words[f_i]["word_dict"]) for f_i in targeted] if targeted else []
        all_highlighted = bool(targeted) and all(bool(c) for c in existing_colors)

        # When editing/recoloring/toggling off an existing highlight, apply to the whole contiguous highlighted section
        if all_highlighted:
            targeted = self._expand_contiguous_highlight_span(flat_words, targeted, match_same_color=True)
            existing_colors = [self._norm_highlight_color(flat_words[f_i]["word_dict"]) for f_i in targeted]

        if force_apply:
            should_apply = True
        elif targeted:
            # Toggle off if targeted words are already highlighted in this color; otherwise apply/recolor
            norm_target = str(color_name or "#fef08a").strip().lower()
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

        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()
        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True

        try:
            applied_ranges = self._apply_format_to_word_indices(fmt, flat_words, targeted)
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.mergeCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            elif not applied_ranges:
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
        elif hasattr(main_win, "mark_project_dirty"):
            main_win.mark_project_dirty()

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

        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()
        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        if hasattr(main_win, "is_updating_transcript_view"):
            main_win.is_updating_transcript_view = True

        try:
            flat_words = []
            targeted = set()
            if t_data and isinstance(t_data, dict) and "segments" in t_data:
                segments = t_data["segments"]
                for s_i, seg in enumerate(segments):
                    words = seg.get("words", [])
                    if words:
                        for w_i, w in enumerate(words):
                            flat_words.append({"seg_idx": s_i, "word_idx": w_i, "word_dict": w})
                    else:
                        flat_words.append({"seg_idx": s_i, "word_idx": -1, "word_dict": seg})

                targeted = self._get_target_word_indices_for_selection_or_cursor(flat_words)
                # Expand to the full contiguous highlighted section(s) touched by the cursor/selection
                targeted = self._expand_contiguous_highlight_span(flat_words, targeted, match_same_color=True)

            applied_ranges = self._apply_format_to_word_indices(fmt, flat_words, targeted)
            if cursor.hasSelection():
                sel_start = cursor.selectionStart()
                sel_end = cursor.selectionEnd()
                cursor.mergeCharFormat(fmt)
                cursor.setPosition(sel_start)
                cursor.setPosition(sel_end, QTextCursor.MoveMode.KeepAnchor)
                self.setTextCursor(cursor)
            elif not applied_ranges:
                self.mergeCurrentCharFormat(fmt)

            for f_i in targeted:
                flat_words[f_i]["word_dict"].pop("highlight", None)
        finally:
            if hasattr(main_win, "is_updating_transcript_view"):
                main_win.is_updating_transcript_view = False

        if before_state and hasattr(main_win, "_commit_project_state_change"):
            main_win._commit_project_state_change(before_state, "Remove Highlight")
        elif hasattr(main_win, "mark_project_dirty"):
            main_win.mark_project_dirty()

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
        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()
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
        elif hasattr(main_win, "mark_project_dirty"):
            main_win.mark_project_dirty()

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
