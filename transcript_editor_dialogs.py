"""transcript_editor_dialogs.py - Dialog and floating toolbar components for transcript editing.

Provides:
- FindReplaceDialog: Modeless find-and-replace dialog for QTextEdit/InteractiveTranscriptEdit
- TranscriptSelectionBubble: Floating quick-action toolbar on transcript selection
"""

import os
import re
from typing import Optional, Any, List, Set

try:
    from PySide6.QtCore import Qt, Signal
    from PySide6.QtGui import QAction, QKeySequence, QShortcut, QTextCursor, QTextDocument
    from PySide6.QtWidgets import (
        QDialog,
        QWidget,
        QFrame,
        QLabel,
        QToolButton,
        QMenu,
        QLineEdit,
        QCheckBox,
        QPushButton,
        QVBoxLayout,
        QHBoxLayout,
        QFormLayout,
        QMessageBox,
    )
except ImportError:
    from qt_compat import _ensure_pyside6_fallback
    _ensure_pyside6_fallback()
    from PySide6.QtCore import Qt, Signal
    from PySide6.QtGui import QAction, QKeySequence, QShortcut, QTextCursor, QTextDocument
    from PySide6.QtWidgets import (
        QDialog,
        QWidget,
        QFrame,
        QLabel,
        QToolButton,
        QMenu,
        QLineEdit,
        QCheckBox,
        QPushButton,
        QVBoxLayout,
        QHBoxLayout,
        QFormLayout,
        QMessageBox,
    )


from speaker_name_matcher import preserve_case_replace


class FindReplaceDialog(QDialog):
    """Modeless find-and-replace dialog for QTextEdit / InteractiveTranscriptEdit."""

    def __init__(self, text_edit, parent=None):
        dlg_parent = parent if (isinstance(parent, QWidget) or hasattr(parent, "winId")) else None
        super().__init__(dlg_parent)
        self._custom_parent = parent
        self.text_edit = text_edit
        self.setWindowTitle("Find and Replace")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("Search phrase...")
        self.count_label = QLabel("", self)
        self.count_label.setStyleSheet("color: #94a3b8; font-size: 11px; font-weight: 600; padding: 0 4px;")
        find_row = QHBoxLayout()
        find_row.addWidget(self.find_input, 1)
        find_row.addWidget(self.count_label)

        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("Replacement text...")

        self._selected_speakers: Set[str] = set()
        self.speaker_filter_btn = QPushButton("All Speakers", self)
        self.speaker_filter_btn.setStyleSheet("QPushButton { text-align: left; padding-left: 10px; padding-right: 24px; }")
        self.speaker_filter_btn.setToolTip(
            "Limit Find & Replace to words spoken by one or more selected speakers (after diarization)"
        )
        self.speaker_filter_menu = QMenu(self.speaker_filter_btn)
        self.speaker_filter_btn.setMenu(self.speaker_filter_menu)

        form.addRow("Find:", find_row)
        form.addRow("Replace with:", self.replace_input)
        form.addRow("Speaker:", self.speaker_filter_btn)
        layout.addLayout(form)

        self.whitespace_warn_widget = QWidget(self)
        warn_lay = QHBoxLayout(self.whitespace_warn_widget)
        warn_lay.setContentsMargins(2, 0, 2, 0)
        warn_lay.setSpacing(8)
        self.whitespace_warn_label = QLabel("Replace text has leading or trailing spaces.", self.whitespace_warn_widget)
        self.whitespace_warn_label.setStyleSheet("color: #f59e0b; font-size: 11px;")
        self.trim_replace_btn = QPushButton("Trim", self.whitespace_warn_widget)
        self.trim_replace_btn.clicked.connect(self._on_trim_replace_text)
        warn_lay.addWidget(self.whitespace_warn_label, 1)
        warn_lay.addWidget(self.trim_replace_btn)
        self.whitespace_warn_widget.setVisible(False)
        layout.addWidget(self.whitespace_warn_widget)

        options_layout = QHBoxLayout()
        self.case_checkbox = QCheckBox("Match Case")
        self.whole_word_checkbox = QCheckBox("Whole Word")
        self.speakers_checkbox = QCheckBox("Include Speakers")
        self.speakers_checkbox.setChecked(True)
        self.speakers_checkbox.setToolTip("Also replace occurrences matching speaker display aliases")
        self.preserve_case_checkbox = QCheckBox("Preserve Case")
        self.preserve_case_checkbox.setChecked(True)
        self.preserve_case_checkbox.setToolTip(
            "Match ALL CAPS / Title Case from the found text (e.g. ife -> Iffy also replaces IFE -> IFFY)"
        )
        options_layout.addWidget(self.case_checkbox)
        options_layout.addWidget(self.whole_word_checkbox)
        options_layout.addWidget(self.speakers_checkbox)
        options_layout.addWidget(self.preserve_case_checkbox)
        layout.addLayout(options_layout)

        btn_layout = QHBoxLayout()
        self.find_prev_btn = QPushButton("Find Prev")
        self.find_prev_btn.setToolTip("Find previous occurrence (Shift+Enter / Ctrl+Shift+G)")
        self.find_prev_btn.clicked.connect(self.find_prev)
        self.find_next_btn = QPushButton("Find Next")
        self.find_next_btn.setToolTip("Find next occurrence (Enter / Ctrl+G)")
        self.find_next_btn.clicked.connect(self.find_next)
        self.replace_btn = QPushButton("Replace")
        self.replace_btn.setToolTip("Replace current match")
        self.replace_btn.clicked.connect(self.replace)
        self.replace_all_btn = QPushButton("Replace All")
        self.replace_all_btn.setToolTip("Replace all occurrences in transcript")
        self.replace_all_btn.clicked.connect(self.replace_all)

        btn_layout.addWidget(self.find_prev_btn)
        btn_layout.addWidget(self.find_next_btn)
        btn_layout.addWidget(self.replace_btn)
        btn_layout.addWidget(self.replace_all_btn)
        layout.addLayout(btn_layout)

        tools_layout = QHBoxLayout()
        self.add_glossary_btn = QPushButton("Add to Glossary", self)
        self.add_glossary_btn.setToolTip("Save this Find -> Replace pair to the persistent custom Glossary")
        self.add_glossary_btn.setEnabled(False)
        self.add_glossary_btn.clicked.connect(self._on_add_to_glossary)
        self.fix_names_btn = QPushButton("Fix Speaker Names...", self)
        self.fix_names_btn.setToolTip("Scan transcript for misspellings of confirmed speaker/guest names")
        self.fix_names_btn.clicked.connect(self._on_open_fix_speaker_names)
        tools_layout.addWidget(self.add_glossary_btn)
        tools_layout.addWidget(self.fix_names_btn)
        tools_layout.addStretch()
        layout.addLayout(tools_layout)

        self.status_label = QLabel("", self)
        self.status_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        self.find_input.textChanged.connect(self._on_find_text_changed)
        self.replace_input.textChanged.connect(self._update_replace_field_helpers)
        self.case_checkbox.toggled.connect(self._on_search_option_toggled)
        self.whole_word_checkbox.toggled.connect(self._on_search_option_toggled)
        self.set_target_text_edit(text_edit)

        orig_find_key_press = self.find_input.keyPressEvent
        def _find_input_key_press(event):
            ctrl = bool(event.modifiers() & (Qt.ControlModifier | Qt.MetaModifier))
            shift = bool(event.modifiers() & Qt.ShiftModifier)
            if (ctrl and event.key() == Qt.Key_G) or event.key() == Qt.Key_F3:
                if shift:
                    self.find_prev()
                else:
                    self.find_next()
                event.accept()
                return
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                if shift:
                    self.find_prev()
                else:
                    self.find_next()
                event.accept()
                return
            orig_find_key_press(event)
        self.find_input.keyPressEvent = _find_input_key_press

        orig_replace_key_press = self.replace_input.keyPressEvent
        def _replace_input_key_press(event):
            ctrl = bool(event.modifiers() & (Qt.ControlModifier | Qt.MetaModifier))
            shift = bool(event.modifiers() & Qt.ShiftModifier)
            if (ctrl and event.key() == Qt.Key_G) or event.key() == Qt.Key_F3:
                if shift:
                    self.find_prev()
                else:
                    self.find_next()
                event.accept()
                return
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.replace()
                event.accept()
                return
            orig_replace_key_press(event)
        self.replace_input.keyPressEvent = _replace_input_key_press

    def keyPressEvent(self, event):
        ctrl = bool(event.modifiers() & Qt.ControlModifier or event.modifiers() & Qt.MetaModifier)
        shift = bool(event.modifiers() & Qt.ShiftModifier)

        # Ctrl+G / Cmd+G or F3: Find Next (or Find Previous with Shift)
        if (ctrl and event.key() == Qt.Key_G) or event.key() == Qt.Key_F3:
            if shift:
                self.find_prev()
            else:
                self.find_next()
            event.accept()
            return

        # Ctrl+F / Cmd+F: Refocus search query
        if ctrl and event.key() == Qt.Key_F:
            self.find_input.setFocus()
            self.find_input.selectAll()
            event.accept()
            return

        # Shift+Enter inside Find input: Find Previous
        if shift and event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.find_prev()
            event.accept()
            return

        super().keyPressEvent(event)

    def _story_builder_workspace(self):
        win = self.main_window
        if (
            win is not None
            and getattr(win, "project_type", "standard") == "assembly"
            and getattr(win, "story_builder_workspace", None) is not None
        ):
            return win.story_builder_workspace
        return None

    def _is_story_builder_mode(self) -> bool:
        ws = self._story_builder_workspace()
        return ws is not None and (
            self.text_edit is None or self.text_edit is getattr(ws, "script_editor", None)
        )

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_speaker_filter_choices()

    def set_target_text_edit(self, text_edit: Any) -> None:
        self.text_edit = text_edit
        is_sb = self._is_story_builder_mode()
        if hasattr(self, "fix_names_btn") and self.fix_names_btn is not None:
            self.fix_names_btn.setVisible(not is_sb)
        if hasattr(self, "speakers_checkbox") and self.speakers_checkbox is not None:
            self.speakers_checkbox.setToolTip(
                "Also replace occurrences matching speaker labels across clips"
                if is_sb
                else "Also replace occurrences matching speaker display aliases"
            )
        self.refresh_speaker_filter_choices()

    def selected_speakers(self) -> Optional[List[str]]:
        """Return list of selected lowercase speaker names, or None for All Speakers."""
        if not self._selected_speakers:
            return None
        return sorted(self._selected_speakers)

    def _collect_project_speakers(self) -> List[str]:
        """Collect unique display speaker labels in appearance order for the active project."""
        seen: Set[str] = set()
        out: List[str] = []

        def _add(raw_name: Any) -> None:
            name = str(raw_name or "").strip()
            if not name:
                return
            key = name.lower()
            if key not in seen:
                seen.add(key)
                out.append(name)

        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            clips = getattr(getattr(ws, "_project", None), "clips", None) or []
            for clip in clips:
                if getattr(clip, "is_silence", False) or getattr(clip, "is_soft_cut", False):
                    continue
                spk = str(getattr(clip, "speaker", "") or "").strip()
                if not spk and getattr(clip, "is_narration_placeholder", False):
                    spk = "Narration"
                _add(spk)
            return out

        main_win = self.main_window
        transcript = getattr(main_win, "transcript", None) if main_win else None
        segments = transcript.get("segments", []) if isinstance(transcript, dict) else []
        for idx, seg in enumerate(segments):
            if not isinstance(seg, dict):
                continue
            _add(self._segment_speaker_label(main_win, idx, seg))
        return out

    @staticmethod
    def _segment_speaker_label(main_win: Any, seg_idx: int, seg: dict) -> str:
        if main_win is not None and hasattr(main_win, "get_effective_speaker_name"):
            try:
                eff = str(main_win.get_effective_speaker_name(seg_idx, seg) or "").strip()
                if eff:
                    return eff
            except Exception:
                pass
        raw_spk = seg.get("speaker")
        if raw_spk and main_win is not None and hasattr(main_win, "display_speaker"):
            try:
                return str(main_win.display_speaker(raw_spk) or "").strip()
            except Exception:
                pass
        return str(raw_spk or "").strip()

    def refresh_speaker_filter_choices(self) -> None:
        if not hasattr(self, "speaker_filter_menu") or self.speaker_filter_menu is None:
            return
        speakers = self._collect_project_speakers()
        valid_keys = {s.lower() for s in speakers}
        self._selected_speakers &= valid_keys

        self.speaker_filter_menu.clear()
        all_act = QAction("All Speakers", self.speaker_filter_menu)
        all_act.setCheckable(True)
        all_act.setChecked(not bool(self._selected_speakers))
        all_act.triggered.connect(lambda _checked=False: self._set_all_speakers_filter())
        self.speaker_filter_menu.addAction(all_act)

        if speakers:
            self.speaker_filter_menu.addSeparator()
            for spk in speakers:
                key = spk.lower()
                act = QAction(spk, self.speaker_filter_menu)
                act.setCheckable(True)
                act.setChecked(key in self._selected_speakers)
                act.triggered.connect(lambda checked=False, k=key: self._toggle_speaker_filter(k, bool(checked)))
                self.speaker_filter_menu.addAction(act)

        self.speaker_filter_btn.setEnabled(bool(speakers))
        self._update_speaker_filter_button_text(speakers)

    def _set_all_speakers_filter(self) -> None:
        self._selected_speakers.clear()
        self.refresh_speaker_filter_choices()
        self._on_speaker_filter_changed()

    def _toggle_speaker_filter(self, speaker_key: str, checked: bool) -> None:
        if checked:
            self._selected_speakers.add(speaker_key)
        else:
            self._selected_speakers.discard(speaker_key)
        self.refresh_speaker_filter_choices()
        self._on_speaker_filter_changed()

    def _update_speaker_filter_button_text(self, speakers: Optional[List[str]] = None) -> None:
        if not self._selected_speakers:
            self.speaker_filter_btn.setText("All Speakers")
            return
        spks = speakers if speakers is not None else self._collect_project_speakers()
        chosen = [s for s in spks if s.lower() in self._selected_speakers]
        if len(chosen) == 1:
            self.speaker_filter_btn.setText(chosen[0])
        elif len(chosen) == 2:
            self.speaker_filter_btn.setText(f"{chosen[0]}, {chosen[1]}")
        else:
            self.speaker_filter_btn.setText(f"{len(chosen)} speakers")

    def _on_speaker_filter_changed(self) -> None:
        target = self.find_input.text().strip()
        if self._is_story_builder_mode():
            self._sync_parent_search(target)
            self._update_local_match_count()
            return
        main_win = self.main_window
        if main_win is not None and hasattr(main_win, "_on_transcript_search_text_changed"):
            main_win._on_transcript_search_text_changed(target)
        self._update_local_match_count()

    def _position_matches_speaker_filter(self, sel_start: int, sel_end: int) -> bool:
        """Return True if a Standard View document match [sel_start, sel_end) belongs to selected speakers."""
        allowed = self._selected_speakers
        if not allowed:
            return True
        main_win = self.main_window
        if not main_win or not getattr(main_win, "transcript", None) or not self.text_edit:
            return True
        doc = self.text_edit.document()
        probe_cur = QTextCursor(doc)
        probe_cur.setPosition(max(0, min(int(sel_start), doc.characterCount() - 1)))
        href = probe_cur.charFormat().anchorHref() or ""
        if not href and sel_start + 1 < doc.characterCount():
            probe_cur.setPosition(sel_start + 1)
            href = probe_cur.charFormat().anchorHref() or ""

        if href.startswith("speaker:") or href.startswith("ts:"):
            return False

        target_seg_idx = None
        if href.startswith("word:"):
            parts = href.split(":")
            if len(parts) >= 3 and parts[2].isdigit():
                target_seg_idx = int(parts[2])
        if target_seg_idx is None:
            for c_start, c_end, _ws, _we, s_idx, _wi in getattr(self.text_edit, "char_timestamp_map", []):
                if (c_start <= sel_start < c_end) or (c_start >= sel_start and c_end <= sel_end):
                    target_seg_idx = s_idx
                    break
        if target_seg_idx is None:
            blk_num = doc.findBlock(max(0, int(sel_start))).blockNumber()
            block_groups = getattr(main_win, "_block_segment_groups", [])
            if blk_num < len(block_groups) and block_groups[blk_num]:
                target_seg_idx = block_groups[blk_num][0][0]

        segments = main_win.transcript.get("segments", [])
        if target_seg_idx is None or not (0 <= target_seg_idx < len(segments)):
            return False
        seg = segments[target_seg_idx]
        return self._segment_speaker_label(main_win, target_seg_idx, seg).lower() in allowed

    def _on_search_option_toggled(self, *_args):
        if self._is_story_builder_mode():
            target = self.find_input.text().strip()
            self._sync_parent_search(target)
            self._update_local_match_count()

    def _on_find_text_changed(self, text: str):
        target = text.strip()
        self._sync_parent_search(target)
        self._update_local_match_count()
        self._update_replace_field_helpers()

    def _update_replace_field_helpers(self, *_args):
        repl_raw = self.replace_input.text()
        has_edge_ws = bool(repl_raw) and (repl_raw != repl_raw.strip())
        if hasattr(self, "whitespace_warn_widget"):
            self.whitespace_warn_widget.setVisible(has_edge_ws)
        if hasattr(self, "add_glossary_btn"):
            find_clean = self.find_input.text().strip()
            repl_clean = repl_raw.strip()
            self.add_glossary_btn.setEnabled(
                bool(find_clean and repl_clean and find_clean.casefold() != repl_clean.casefold())
            )

    def _on_trim_replace_text(self):
        self.replace_input.setText(self.replace_input.text().strip())

    def _on_add_to_glossary(self):
        find_clean = self.find_input.text().strip()
        repl_clean = self.replace_input.text().strip()
        if not find_clean or not repl_clean or find_clean.casefold() == repl_clean.casefold():
            return
        main_win = self.main_window
        if not main_win:
            return
        try:
            from terminology import add_alternate_spelling
            entries = getattr(main_win, "glossary", [])
            main_win.glossary = add_alternate_spelling(
                entries,
                preferred_term=repl_clean,
                alternate_spelling=find_clean,
            )
            if hasattr(main_win, "_save_glossary"):
                main_win._save_glossary()
            if hasattr(main_win, "apply_glossary_to_whisper_context"):
                main_win.apply_glossary_to_whisper_context()
            try:
                from spellcheck_widgets import refresh_all_spellcheckers
                refresh_all_spellcheckers(main_window=main_win)
            except Exception:
                pass
            msg = f"Saved '{find_clean}' -> '{repl_clean}' to Glossary."
            if hasattr(self, "status_label"):
                self.status_label.setText(msg)
                self.status_label.setVisible(True)
            if hasattr(main_win, "statusBar") and callable(main_win.statusBar) and main_win.statusBar():
                main_win.statusBar().showMessage(msg)
        except Exception as exc:
            if hasattr(self, "status_label"):
                self.status_label.setText(f"Could not save to Glossary: {exc}")
                self.status_label.setVisible(True)

    def _on_open_fix_speaker_names(self):
        main_win = self.main_window
        if not main_win:
            return
        from speaker_name_cleanup_dialog import SpeakerNameCleanupDialog
        dlg = SpeakerNameCleanupDialog(main_win, parent=self)
        dlg.exec()
        self._update_local_match_count()

    def _format_replacement(self, matched_text: str, replacement: str) -> str:
        if getattr(self, "preserve_case_checkbox", None) and self.preserve_case_checkbox.isChecked():
            return preserve_case_replace(matched_text, replacement)
        return replacement

    def _trigger_project_save(self, main_win: Any) -> None:
        if hasattr(main_win, "schedule_project_save"):
            main_win.schedule_project_save()
        elif hasattr(main_win, "save_project"):
            main_win.save_project()

    def _update_local_match_count(self):
        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None and hasattr(ws, "find_count_label") and ws.find_count_label is not None:
                self.count_label.setText(ws.find_count_label.text() if self.find_input.text().strip() else "")
                return
        parent = self.parent()
        if parent and hasattr(parent, "transcript_search_count_lbl") and parent.transcript_search_count_lbl:
            self.count_label.setText(parent.transcript_search_count_lbl.text())
        elif parent and hasattr(parent, "_search_match_ranges"):
            matches = getattr(parent, "_search_match_ranges", [])
            idx = getattr(parent, "_search_match_index", -1)
            if matches:
                self.count_label.setText(f"{idx + 1} / {len(matches)}")
            else:
                self.count_label.setText("0 / 0" if self.find_input.text().strip() else "")

    def _sync_parent_search(self, target: str):
        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None and hasattr(ws, "set_script_search_query"):
                ws.set_script_search_query(
                    target,
                    case_sensitive=self.case_checkbox.isChecked(),
                    whole_word=bool(getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked()),
                    sync_find_input=True,
                    allowed_speakers=self.selected_speakers(),
                )
            return
        parent = self.parent()
        if parent and hasattr(parent, "transcript_search_input") and parent.transcript_search_input:
            if parent.transcript_search_input.text() != target:
                parent.transcript_search_input.setText(target)

    @property
    def main_window(self):
        parent = getattr(self, "_custom_parent", None) or self.parent()
        if parent and (hasattr(parent, "transcript") or hasattr(parent, "story_builder_workspace")):
            return parent
        if self.text_edit:
            win = getattr(self.text_edit, "window", lambda: None)()
            if win and (hasattr(win, "transcript") or hasattr(win, "story_builder_workspace")):
                return win
        return parent

    def get_flags(self):
        flags = QTextDocument.FindFlag(0)
        if self.case_checkbox.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        if getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked():
            flags |= QTextDocument.FindFlag.FindWholeWords
        return flags

    def find_next(self):
        target = self.find_input.text()
        if not target:
            return False

        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None:
                q_clean = target.strip()
                case_s = self.case_checkbox.isChecked()
                whole_w = bool(getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked())
                spk_filter = self.selected_speakers()
                ed = getattr(ws, "script_editor", None)
                if not getattr(ed, "_search_matches", None) or (
                    ws.find_input.text().strip() != q_clean
                    or getattr(ws, "_search_case_sensitive", False) != case_s
                    or getattr(ws, "_search_whole_word", False) != whole_w
                    or getattr(ws, "_search_allowed_speakers", None) != spk_filter
                ):
                    _idx, total = ws.set_script_search_query(
                        q_clean,
                        case_sensitive=case_s,
                        whole_word=whole_w,
                        sync_find_input=True,
                        allowed_speakers=spk_filter,
                    )
                    found = total > 0
                else:
                    found = ws.find_in_script(forward=True)
                self._update_local_match_count()
                main_win = self.main_window
                if main_win and hasattr(main_win, "statusBar") and main_win.statusBar():
                    msg = f"Found next: '{q_clean}'" if found else f"Phrase not found: '{q_clean}'"
                    main_win.statusBar().showMessage(msg, 2000 if found else 2500)
                return found

        parent = self.parent()
        self._sync_parent_search(target)

        # Advance via parent match tracker if active and no custom case/word flags
        flags = self.get_flags()
        if not self.case_checkbox.isChecked() and not (getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked()):
            if parent and hasattr(parent, "_search_match_ranges") and isinstance(getattr(parent, "_search_match_ranges", None), list) and parent._search_match_ranges:
                curr_idx = getattr(parent, "_search_match_index", 0)
                if not isinstance(curr_idx, int):
                    curr_idx = 0
                parent._search_match_index = (curr_idx + 1) % len(parent._search_match_ranges)
                parent._sync_search_match_ui(scroll_to_match=True, explicit_step=True)
                self._update_local_match_count()
                return True

        doc = self.text_edit.document()
        start_pos = self.text_edit.textCursor().selectionEnd() if self.text_edit.textCursor().hasSelection() else self.text_edit.textCursor().position()
        cur = doc.find(target, start_pos, flags)
        wrapped = False
        found = False
        seen_spans: Set[tuple] = set()
        while True:
            if cur.isNull():
                if wrapped:
                    break
                cur = doc.find(target, 0, flags)
                wrapped = True
                if cur.isNull():
                    break
            span = (cur.selectionStart(), cur.selectionEnd())
            if span in seen_spans:
                break
            seen_spans.add(span)
            if self._position_matches_speaker_filter(span[0], span[1]):
                self.text_edit.setTextCursor(cur)
                found = True
                break
            cur = doc.find(target, span[1], flags)

        if found:
            self.text_edit.ensureCursorVisible()
            if parent and hasattr(parent, "_seek_playhead_to_search_match"):
                parent._seek_playhead_to_search_match(cur.selectionStart(), cur.selectionEnd(), explicit_step=True)

        if parent and hasattr(parent, "statusBar") and parent.statusBar():
            if found:
                msg = f"Found next: '{target}'" + (" (wrapped to start)" if wrapped else "")
                parent.statusBar().showMessage(msg, 2000)
            else:
                parent.statusBar().showMessage(f"Phrase not found: '{target}'", 2500)

        self._update_local_match_count()
        return found

    def find_prev(self):
        target = self.find_input.text()
        if not target:
            return False

        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None:
                q_clean = target.strip()
                case_s = self.case_checkbox.isChecked()
                whole_w = bool(getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked())
                spk_filter = self.selected_speakers()
                ed = getattr(ws, "script_editor", None)
                if not getattr(ed, "_search_matches", None) or (
                    ws.find_input.text().strip() != q_clean
                    or getattr(ws, "_search_case_sensitive", False) != case_s
                    or getattr(ws, "_search_whole_word", False) != whole_w
                    or getattr(ws, "_search_allowed_speakers", None) != spk_filter
                ):
                    _idx, total = ws.set_script_search_query(
                        q_clean,
                        case_sensitive=case_s,
                        whole_word=whole_w,
                        sync_find_input=True,
                        allowed_speakers=spk_filter,
                    )
                    found = total > 0
                else:
                    found = ws.find_in_script(forward=False)
                self._update_local_match_count()
                main_win = self.main_window
                if main_win and hasattr(main_win, "statusBar") and main_win.statusBar():
                    msg = f"Found previous: '{q_clean}'" if found else f"Phrase not found: '{q_clean}'"
                    main_win.statusBar().showMessage(msg, 2000 if found else 2500)
                return found

        parent = self.parent()
        self._sync_parent_search(target)

        flags = self.get_flags() | QTextDocument.FindFlag.FindBackward
        if not self.case_checkbox.isChecked() and not (getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked()):
            if parent and hasattr(parent, "_search_match_ranges") and isinstance(getattr(parent, "_search_match_ranges", None), list) and parent._search_match_ranges:
                curr_idx = getattr(parent, "_search_match_index", 0)
                if not isinstance(curr_idx, int):
                    curr_idx = 0
                parent._search_match_index = (curr_idx - 1) % len(parent._search_match_ranges)
                parent._sync_search_match_ui(scroll_to_match=True, explicit_step=True)
                self._update_local_match_count()
                return True

        # Move cursor to beginning of existing selection so backward search advances to the prior match
        cur_orig = self.text_edit.textCursor()
        search_pos = cur_orig.selectionStart() if cur_orig.hasSelection() else cur_orig.position()
        doc = self.text_edit.document()
        cur = doc.find(target, search_pos, flags)
        wrapped = False
        found = False
        seen_spans: Set[tuple] = set()
        while True:
            if cur.isNull():
                if wrapped:
                    break
                cur = doc.find(target, max(0, doc.characterCount() - 1), flags)
                wrapped = True
                if cur.isNull():
                    break
            span = (cur.selectionStart(), cur.selectionEnd())
            if span in seen_spans:
                break
            seen_spans.add(span)
            if self._position_matches_speaker_filter(span[0], span[1]):
                self.text_edit.setTextCursor(cur)
                found = True
                break
            cur = doc.find(target, span[0], flags)

        if found:
            self.text_edit.ensureCursorVisible()
            if parent and hasattr(parent, "_seek_playhead_to_search_match"):
                parent._seek_playhead_to_search_match(cur.selectionStart(), cur.selectionEnd(), explicit_step=True)

        if parent and hasattr(parent, "statusBar") and parent.statusBar():
            if found:
                msg = f"Found previous: '{target}'" + (" (wrapped to end)" if wrapped else "")
                parent.statusBar().showMessage(msg, 2000)
            else:
                parent.statusBar().showMessage(f"Phrase not found: '{target}'", 2500)

        self._update_local_match_count()
        return found

    def replace(self):
        target = self.find_input.text()
        replacement = self.replace_input.text()
        if not target:
            return

        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None:
                case_sensitive = self.case_checkbox.isChecked()
                whole_word = bool(getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked())
                preserve_case = bool(getattr(self, "preserve_case_checkbox", None) and self.preserve_case_checkbox.isChecked())
                q_clean = target.strip()
                spk_filter = self.selected_speakers()
                ed = getattr(ws, "script_editor", None)
                if (
                    ws.find_input.text().strip() != q_clean
                    or getattr(ws, "_search_case_sensitive", False) != case_sensitive
                    or getattr(ws, "_search_whole_word", False) != whole_word
                    or getattr(ws, "_search_allowed_speakers", None) != spk_filter
                ):
                    ws.set_script_search_query(
                        q_clean,
                        case_sensitive=case_sensitive,
                        whole_word=whole_word,
                        sync_find_input=True,
                        allowed_speakers=spk_filter,
                    )
                cursor = ed.textCursor() if ed is not None else None
                matches_list = list(getattr(ed, "_search_matches", []) or [])
                sel_matches = False
                if cursor is not None and cursor.hasSelection():
                    sel_txt = cursor.selectedText()
                    span = (cursor.selectionStart(), cursor.selectionEnd())
                    txt_ok = (sel_txt == q_clean) if case_sensitive else (sel_txt.lower() == q_clean.lower())
                    sel_matches = txt_ok and (not whole_word or span in matches_list)
                if not sel_matches:
                    if not self.find_next():
                        return
                    cursor = ed.textCursor() if ed is not None else None
                    matches_list = list(getattr(ed, "_search_matches", []) or [])

                match_idx = ed.active_search_match_index() if ed is not None else 0
                if cursor is not None and cursor.hasSelection():
                    span = (cursor.selectionStart(), cursor.selectionEnd())
                    for idx, m_span in enumerate(matches_list):
                        if m_span == span:
                            match_idx = idx
                            break
                if match_idx < 0:
                    match_idx = 0

                replaced_ok = ws.replace_current_in_script(
                    query=q_clean,
                    replacement=replacement,
                    case_sensitive=case_sensitive,
                    whole_word=whole_word,
                    preserve_case=preserve_case,
                    occurrence_index=match_idx,
                    allowed_speakers=spk_filter,
                )
                if replaced_ok:
                    # If replacement text itself contains the search phrase, step past the newly inserted hit(s)
                    try:
                        from assembly.script_ergonomics import find_matches_in_text
                        self_hits = len(
                            find_matches_in_text(
                                self._format_replacement(q_clean, replacement),
                                q_clean,
                                case_sensitive=case_sensitive,
                                whole_word=whole_word,
                            )
                        )
                        if self_hits > 0 and getattr(ed, "_search_matches", None):
                            total_after = len(ed._search_matches)
                            next_idx = (match_idx + self_hits) % total_after
                            ws.set_script_search_query(
                                q_clean,
                                case_sensitive=case_sensitive,
                                whole_word=whole_word,
                                preserve_index=next_idx,
                                sync_find_input=True,
                                allowed_speakers=spk_filter,
                            )
                    except Exception:
                        pass
                self._update_local_match_count()
                main_win = self.main_window
                if main_win and hasattr(main_win, "statusBar") and main_win.statusBar():
                    main_win.statusBar().showMessage(
                        f"Replaced '{q_clean}' -> '{replacement}'" if replaced_ok else f"Phrase not found: '{q_clean}'",
                        2000,
                    )
                return

        cursor = self.text_edit.textCursor() if self.text_edit else None
        if not cursor or not cursor.hasSelection():
            if not self.find_next():
                return
            cursor = self.text_edit.textCursor()
            if not cursor or not cursor.hasSelection():
                return

        case_sensitive = self.case_checkbox.isChecked()
        sel_text = cursor.selectedText()
        matches = (sel_text == target) if case_sensitive else (sel_text.lower() == target.lower())
        if not matches:
            if not self.find_next():
                return
            cursor = self.text_edit.textCursor()
            sel_text = cursor.selectedText()
            matches = (sel_text == target) if case_sensitive else (sel_text.lower() == target.lower())
            if not matches:
                return

        main_win = self.main_window
        if not main_win or not getattr(main_win, "transcript", None):
            self._fallback_widget_replace(replacement)
            return

        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()

        sel_start = cursor.selectionStart()
        probe_cur = QTextCursor(cursor)
        probe_cur.setPosition(sel_start)
        href = probe_cur.charFormat().anchorHref() or ""
        if not href and sel_start + 1 <= self.text_edit.document().characterCount():
            probe_cur.setPosition(sel_start + 1)
            href = probe_cur.charFormat().anchorHref() or ""

        # Case A: Match is on a speaker anchor
        if href.startswith("speaker:"):
            parts = href.split(":", 2)
            seg_idx = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else -1
            raw_spk = parts[2] if len(parts) > 2 else ""

            before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None
            curr_name = main_win.display_speaker(raw_spk) if hasattr(main_win, "display_speaker") else sel_text
            pattern = re.compile(re.escape(target), 0 if case_sensitive else re.IGNORECASE)
            new_spk_name = pattern.sub(lambda m: self._format_replacement(m.group(0), replacement), curr_name, count=1)

            if hasattr(main_win, "speaker_names"):
                if raw_spk:
                    main_win.speaker_names[str(raw_spk)] = new_spk_name
                override_key = f"SEG_{seg_idx}_SPEAKER"
                main_win.speaker_names[override_key] = new_spk_name
                if hasattr(main_win, "segment_speaker_overrides") and seg_idx >= 0:
                    main_win.segment_speaker_overrides[seg_idx] = override_key
                if hasattr(main_win, "add_custom_speaker_to_glossary"):
                    main_win.add_custom_speaker_to_glossary(new_spk_name)

            if before_state is not None and hasattr(main_win, "_commit_project_state_change"):
                main_win._commit_project_state_change(before_state, f"Replace Speaker Name: '{target}' → '{replacement}'")
            if hasattr(main_win, "render_transcript"):
                main_win.render_transcript()
            self._trigger_project_save(main_win)
            if hasattr(main_win, "mark_project_dirty"):
                main_win.mark_project_dirty(f"Replace Speaker Name: '{target}' → '{replacement}'")
            self.find_next()
            return

        # Case B: Match is in transcript text
        target_seg_idx = None
        target_word_idx = None

        if href.startswith("word:"):
            parts = href.split(":")
            if len(parts) >= 4 and parts[2].isdigit():
                target_seg_idx = int(parts[2])
                target_word_idx = int(parts[3]) if parts[3].isdigit() else None

        if target_seg_idx is None:
            char_map = getattr(self.text_edit, "char_timestamp_map", [])
            for c_start, c_end, w_start, w_end, s_idx, w_idx in char_map:
                if (c_start <= sel_start < c_end) or (c_start >= sel_start and c_end <= cursor.selectionEnd()):
                    target_seg_idx = s_idx
                    target_word_idx = w_idx
                    break

        if target_seg_idx is None:
            block_num = cursor.blockNumber()
            block_groups = getattr(main_win, "_block_segment_groups", [])
            if block_num < len(block_groups) and block_groups[block_num]:
                target_seg_idx = block_groups[block_num][0][0]

        segments = main_win.transcript.get("segments", [])
        if target_seg_idx is not None and 0 <= target_seg_idx < len(segments):
            seg = segments[target_seg_idx]
            before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

            pattern = re.compile(
                r'\b' + re.escape(target) + r'\b' if (getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked()) else re.escape(target),
                0 if case_sensitive else re.IGNORECASE
            )

            replaced_in_word = False
            words = seg.get("words", [])
            if target_word_idx is not None and 0 <= target_word_idx < len(words):
                w_obj = words[target_word_idx]
                w_text = w_obj.get("word", "")
                if pattern.search(w_text):
                    w_obj["word"] = pattern.sub(lambda m: self._format_replacement(m.group(0), replacement), w_text, count=1)
                    replaced_in_word = True
                    seg["text"] = " ".join(w.get("word", "") for w in words)

            if not replaced_in_word:
                old_text = seg.get("text", "")
                new_text, n = pattern.subn(lambda m: self._format_replacement(m.group(0), replacement), old_text, count=1)
                seg["text"] = new_text
                if hasattr(main_win, "sync_segment_words"):
                    main_win.sync_segment_words(seg, new_text)
            elif hasattr(main_win, "sync_segment_words"):
                main_win.sync_segment_words(seg, seg.get("text", ""))

            # Sync full transcript text string if present
            if "text" in main_win.transcript and isinstance(main_win.transcript["text"], str):
                main_win.transcript["text"] = pattern.sub(
                    lambda m: self._format_replacement(m.group(0), replacement),
                    main_win.transcript["text"],
                    count=1,
                )

            if before_state is not None and hasattr(main_win, "_commit_project_state_change"):
                main_win._commit_project_state_change(before_state, f"Replace: '{target}' → '{replacement}'")
            if hasattr(main_win, "render_transcript"):
                main_win.render_transcript()
            self._trigger_project_save(main_win)
            if hasattr(main_win, "mark_project_dirty"):
                main_win.mark_project_dirty(f"Replace: '{target}' → '{replacement}'")

            self.find_next()
            return

        self._fallback_widget_replace(replacement)

    def replace_all(self):
        target = self.find_input.text()
        replacement = self.replace_input.text()
        if not target:
            return

        if self._is_story_builder_mode():
            ws = self._story_builder_workspace()
            if ws is not None:
                case_sensitive = self.case_checkbox.isChecked()
                whole_word = bool(getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked())
                preserve_case = bool(getattr(self, "preserve_case_checkbox", None) and self.preserve_case_checkbox.isChecked())
                include_speakers = bool(getattr(self, "speakers_checkbox", None) and self.speakers_checkbox.isChecked())
                q_clean = target.strip()
                count = ws.replace_all_in_script(
                    query=q_clean,
                    replacement=replacement,
                    case_sensitive=case_sensitive,
                    whole_word=whole_word,
                    preserve_case=preserve_case,
                    include_speakers=include_speakers,
                    allowed_speakers=self.selected_speakers(),
                )
                self._update_local_match_count()
                if count > 0:
                    if os.environ.get("RTVS_TEST_MODE") != "1":
                        try:
                            QMessageBox.information(
                                self, "Replace All", f"Replaced {count} occurrence(s) across the story."
                            )
                        except Exception:
                            pass
                else:
                    if os.environ.get("RTVS_TEST_MODE") != "1":
                        try:
                            QMessageBox.information(self, "Replace All", f"Phrase '{q_clean}' not found.")
                        except Exception:
                            pass
                return

        main_win = self.main_window
        if not main_win or not getattr(main_win, "transcript", None):
            self._fallback_widget_replace_all(target, replacement)
            return

        if hasattr(main_win, "flush_pending_transcript_undo"):
            main_win.flush_pending_transcript_undo()

        before_state = main_win._capture_project_state() if hasattr(main_win, "_capture_project_state") else None

        case_sensitive = self.case_checkbox.isChecked()
        whole_word = getattr(self, "whole_word_checkbox", None) and self.whole_word_checkbox.isChecked()
        include_speakers = getattr(self, "speakers_checkbox", None) and self.speakers_checkbox.isChecked()

        flags = 0 if case_sensitive else re.IGNORECASE
        pattern_str = r'\b' + re.escape(target) + r'\b' if whole_word else re.escape(target)
        try:
            regex = re.compile(pattern_str, flags)
        except Exception:
            regex = re.compile(re.escape(target), flags)

        count = 0
        transcript = main_win.transcript
        segments = transcript.get("segments", [])
        allowed_speakers = set(self._selected_speakers or ())
        matched_seg_indices: Set[int] = set()

        # 1. Replace in transcript segments & update word timings
        for seg_idx, seg in enumerate(segments):
            if allowed_speakers:
                seg_spk = self._segment_speaker_label(main_win, seg_idx, seg).lower()
                if seg_spk not in allowed_speakers:
                    continue
            text = seg.get("text", "")
            if text and regex.search(text):
                new_text, n = regex.subn(lambda m: self._format_replacement(m.group(0), replacement), text)
                if n > 0:
                    count += n
                    matched_seg_indices.add(seg_idx)
                    seg["text"] = new_text
                    if hasattr(main_win, "sync_segment_words"):
                        main_win.sync_segment_words(seg, new_text)

        # 2. Replace in full transcript text string if present
        if "text" in transcript and isinstance(transcript["text"], str):
            if allowed_speakers:
                transcript["text"] = " ".join(
                    str(s.get("text", "")).strip() for s in segments if str(s.get("text", "")).strip()
                )
            else:
                new_full_text, _ = regex.subn(
                    lambda m: self._format_replacement(m.group(0), replacement),
                    transcript["text"],
                )
                transcript["text"] = new_full_text

        # 3. Replace in translation segments if present
        translations = getattr(main_win, "translations", {})
        if isinstance(translations, dict):
            for t_item in translations.values():
                if isinstance(t_item, dict):
                    t_segs = t_item.get("segments", [])
                    for t_idx, t_seg in enumerate(t_segs):
                        if allowed_speakers:
                            if t_idx < len(segments):
                                t_spk = self._segment_speaker_label(main_win, t_idx, segments[t_idx]).lower()
                                if t_spk not in allowed_speakers:
                                    continue
                            else:
                                continue
                        t_text = t_seg.get("text", "")
                        if t_text and regex.search(t_text):
                            new_t_text, n = regex.subn(
                                lambda m: self._format_replacement(m.group(0), replacement),
                                t_text,
                            )
                            if n > 0:
                                t_seg["text"] = new_t_text
                    if "text" in t_item and isinstance(t_item["text"], str):
                        if allowed_speakers:
                            t_item["text"] = " ".join(
                                str(ts.get("text", "")).strip() for ts in t_segs if str(ts.get("text", "")).strip()
                            )
                        else:
                            new_t_full, _ = regex.subn(
                                lambda m: self._format_replacement(m.group(0), replacement),
                                t_item["text"],
                            )
                            t_item["text"] = new_t_full

        # 4. Replace in speaker names if enabled (skipped when scoping search to specific speaker dialogue)
        if include_speakers and not allowed_speakers and hasattr(main_win, "speaker_names"):
            spk_names = main_win.speaker_names
            spk_count = 0
            for k in list(spk_names.keys()):
                old_spk = spk_names[k]
                if isinstance(old_spk, str) and regex.search(old_spk):
                    new_spk, n = regex.subn(
                        lambda m: self._format_replacement(m.group(0), replacement),
                        old_spk,
                    )
                    if n > 0:
                        spk_names[k] = new_spk
                        spk_count += n
            count += spk_count

            # Update custom_speakers_glossary
            glossary = getattr(main_win, "custom_speakers_glossary", None)
            if isinstance(glossary, (list, set)):
                new_glossary = []
                for g in glossary:
                    if isinstance(g, str) and regex.search(g):
                        new_g, _ = regex.subn(
                            lambda m: self._format_replacement(m.group(0), replacement),
                            g,
                        )
                        new_glossary.append(new_g)
                    else:
                        new_glossary.append(g)
                main_win.custom_speakers_glossary = type(glossary)(new_glossary)

        if count > 0:
            if before_state is not None and hasattr(main_win, "_commit_project_state_change"):
                main_win._commit_project_state_change(
                    before_state,
                    f"Replace All: '{target}' → '{replacement}'"
                )
            if hasattr(main_win, "mark_project_dirty"):
                main_win.mark_project_dirty(f"Replace All: '{target}' → '{replacement}'")
            if hasattr(main_win, "render_transcript"):
                main_win.render_transcript()
            self._trigger_project_save(main_win)

            if hasattr(main_win, "_on_transcript_search_text_changed"):
                main_win._on_transcript_search_text_changed(target)
            self._update_local_match_count()
            if os.environ.get("RTVS_TEST_MODE") != "1":
                try:
                    QMessageBox.information(self, "Replace All", f"Replaced {count} occurrence(s) across the project.")
                except Exception:
                    pass
        else:
            if os.environ.get("RTVS_TEST_MODE") != "1":
                try:
                    QMessageBox.information(self, "Replace All", f"Phrase '{target}' not found.")
                except Exception:
                    pass

    def _fallback_widget_replace(self, replacement: str):
        cursor = self.text_edit.textCursor()
        if cursor.hasSelection():
            cursor.insertText(self._format_replacement(cursor.selectedText(), replacement))
        self.find_next()

    def _fallback_widget_replace_all(self, target: str, replacement: str):
        cursor = self.text_edit.textCursor()
        cursor.beginEditBlock()
        cursor.movePosition(QTextCursor.Start)
        self.text_edit.setTextCursor(cursor)

        count = 0
        flags = self.get_flags()
        while self.text_edit.find(target, flags):
            match_cursor = self.text_edit.textCursor()
            match_cursor.insertText(self._format_replacement(match_cursor.selectedText(), replacement))
            count += 1

        cursor.endEditBlock()
        parent = self.parent()
        if parent and hasattr(parent, "_on_transcript_search_text_changed"):
            parent._on_transcript_search_text_changed(target)
        self._update_local_match_count()
        if os.environ.get("RTVS_TEST_MODE") != "1":
            try:
                QMessageBox.information(self, "Replace All", f"Replaced {count} occurrence(s).")
            except Exception:
                pass


class TranscriptSelectionBubble(QFrame):
    """Floating quick-action toolbar on transcript selection (Milestone 3.12)."""
    playRequested = Signal()
    storyRequested = Signal()
    cutRequested = Signal()
    exportRequested = Signal()
    commentRequested = Signal()
    noteRequested = Signal()  # alias for backward compatibility

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("transcript_selection_bubble")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)
        layout.setSpacing(4)

        self.play_btn = QToolButton(self)
        self.play_btn.setText("▶ Play")
        self.play_btn.setToolTip("Preview audio for this selection (Space)")
        self.play_btn.clicked.connect(self.playRequested.emit)
        layout.addWidget(self.play_btn)

        self.story_btn = QToolButton(self)
        self.story_btn.setText("+ Segment")
        self.story_btn.setToolTip("Create a new segment cut from highlighted text (Enter)")
        self.story_btn.clicked.connect(self.storyRequested.emit)
        layout.addWidget(self.story_btn)

        self.comment_btn = QToolButton(self)
        self.comment_btn.setText("💬 Comment")
        self.comment_btn.setToolTip("Add comment to highlighted section (Ctrl+M)")
        self.comment_btn.clicked.connect(self._emit_comment)
        layout.addWidget(self.comment_btn)

        self.note_btn = self.comment_btn  # alias

        self.cut_btn = QToolButton(self)
        self.cut_btn.setText("✂ Exclude")
        self.cut_btn.setToolTip("Exclude or cut this range")
        self.cut_btn.clicked.connect(self.cutRequested.emit)
        layout.addWidget(self.cut_btn)

        self.export_btn = QToolButton(self)
        self.export_btn.setText("⚡ Export")
        self.export_btn.setToolTip("Quick export selection as audio soundbite")
        self.export_btn.clicked.connect(self.exportRequested.emit)
        layout.addWidget(self.export_btn)

        self.setStyleSheet("""
            QFrame#transcript_selection_bubble {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 6px;
            }
            QToolButton {
                background-color: transparent;
                color: #f1f5f9;
                border: none;
                border-radius: 4px;
                padding: 4px 9px;
                font-size: 11px;
                font-weight: bold;
                min-width: 52px;
            }
            QToolButton:hover {
                background-color: #334155;
                color: #38bdf8;
            }
            QToolButton:pressed {
                background-color: #0f172a;
            }
        """)
        self.hide()

    def _emit_comment(self):
        self.commentRequested.emit()
        self.noteRequested.emit()
        self.hide()
