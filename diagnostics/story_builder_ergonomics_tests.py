"""diagnostics/story_builder_ergonomics_tests.py — Headless Milestone 4.10 Tests.

Validates Story Builder Script Editor Ergonomics:
- Offline spellcheck speaker/Glossary allowlisting & refresh hook registration
- Timing-preserving Find & Replace (single occurrence & Replace All) across
  narration and audio clips while skipping silence and soft-cut clips
- Follow Playhead & Font Size % preferences load/save/partial-save/reset parity
- Font scale stepping, clamping, and point-size conversion
"""
from __future__ import annotations

from typing import Any


class _MemSettings:
    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def value(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def setValue(self, key: str, val: Any) -> None:
        self._data[key] = val

    def sync(self) -> None:
        pass


class DiagnosticStoryBuilderErgonomicsTestsMixin:
    """Headless diagnostics for Story Builder Milestone 4.10 Script Editor Ergonomics."""

    def _test_story_builder_script_editor_ergonomics(self, item) -> None:
        from assembly.model import AssemblyClip
        from assembly.preferences import (
            STORY_BUILDER_PREF_DEFAULTS,
            load_story_builder_prefs,
            reset_story_builder_prefs,
            save_story_builder_prefs,
            set_story_builder_font_scale_pct,
            set_story_builder_view_pref,
        )
        from assembly.script_ergonomics import (
            FONT_SCALE_PRESETS,
            clamp_font_scale_pct,
            collect_story_builder_allowlist_words,
            count_matches_in_clips,
            find_matches_in_text,
            font_pt_for_scale,
            format_font_scale_label,
            parse_font_scale_label,
            replace_all_in_clips,
            replace_occurrence_in_clips,
            step_font_scale_pct,
        )
        from spellcheck_helper import (
            OfflineSpellChecker,
            clear_session_ignored_words,
            ignore_word_for_session,
        )
        from spellcheck_widgets import refresh_all_spellcheckers, register_spellcheck_refresh_hook

        # 1. Font scale helpers & preset stepping
        assert clamp_font_scale_pct(50) == 75
        assert clamp_font_scale_pct(300) == 250
        assert clamp_font_scale_pct("130") == 130
        assert font_pt_for_scale(100) == 11
        assert font_pt_for_scale(150) == 16
        assert font_pt_for_scale(200) == 22
        assert format_font_scale_label(115) == "115%"
        assert parse_font_scale_label("175%") == 175
        assert step_font_scale_pct(100, 1) == 115
        assert step_font_scale_pct(100, -1) == 90
        assert FONT_SCALE_PRESETS[0] == 80 and FONT_SCALE_PRESETS[-1] == 200

        # 2. Preferences persistence (sb_follow_playhead & sb_font_scale_pct) + partial-save preservation
        store = _MemSettings()
        prefs0 = load_story_builder_prefs(store)
        assert prefs0["sb_follow_playhead"] is True
        assert prefs0["sb_font_scale_pct"] == 100

        assert set_story_builder_view_pref("sb_follow_playhead", False, settings_store=store) is False
        assert set_story_builder_font_scale_pct(130, settings_store=store) == 130
        prefs1 = load_story_builder_prefs(store)
        assert prefs1["sb_follow_playhead"] is False
        assert prefs1["sb_font_scale_pct"] == 130

        # Saving unrelated Story Builder preferences must preserve sb_font_scale_pct & sb_follow_playhead
        prefs2 = save_story_builder_prefs({"sb_default_wpm": 165}, settings_store=store)
        assert prefs2["sb_default_wpm"] == 165
        assert prefs2["sb_follow_playhead"] is False
        assert prefs2["sb_font_scale_pct"] == 130

        reset_p = reset_story_builder_prefs(settings_store=store)
        assert reset_p == STORY_BUILDER_PREF_DEFAULTS
        assert reset_p["sb_follow_playhead"] is True
        assert reset_p["sb_font_scale_pct"] == 100

        # 3. Speaker & Glossary offline spellcheck allowlisting + refresh hook
        c_audio = AssemblyClip(
            id="aud_1",
            clip_type="audio",
            source_audio="interview.wav",
            source_audio_abs="/tmp/interview.wav",
            start=10.0,
            end=14.0,
            speaker="Mayor Ximenez",
            text="The council met near Ximenez Plaza today.",
            words=[
                {"word": "The", "start": 10.0, "end": 10.4},
                {"word": "council", "start": 10.4, "end": 11.1},
                {"word": "met", "start": 11.1, "end": 11.5},
                {"word": "near", "start": 11.5, "end": 12.0},
                {"word": "Ximenez", "start": 12.0, "end": 12.8},
                {"word": "Plaza", "start": 12.8, "end": 13.4},
                {"word": "today.", "start": 13.4, "end": 14.0},
            ],
        )
        c_generic = AssemblyClip(
            id="aud_2",
            clip_type="audio",
            source_audio="interview.wav",
            source_audio_abs="/tmp/interview.wav",
            start=15.0,
            end=17.0,
            speaker="Speaker 1",
            text="Council budget update.",
            words=[
                {"word": "Council", "start": 15.0, "end": 15.7},
                {"word": "budget", "start": 15.7, "end": 16.3},
                {"word": "update.", "start": 16.3, "end": 17.0},
            ],
        )
        c_narr = AssemblyClip(
            id="nar_1",
            clip_type="narration",
            speaker="Narration",
            text="Council members reviewed the council proposal.",
        )
        c_sil = AssemblyClip.make_silence(0.5)
        c_soft = AssemblyClip(
            id="soft_1",
            clip_type="audio",
            source_audio="interview.wav",
            source_audio_abs="/tmp/interview.wav",
            start=20.0,
            end=21.5,
            speaker="Mayor Ximenez",
            text="Council cut words.",
            words=[
                {"word": "Council", "start": 20.0, "end": 20.5},
                {"word": "cut", "start": 20.5, "end": 21.0},
                {"word": "words.", "start": 21.0, "end": 21.5},
            ],
            is_soft_cut=True,
        )

        allow = collect_story_builder_allowlist_words([c_audio, c_generic, c_narr, c_sil])
        assert "Mayor Ximenez" in allow
        assert not any(a.lower() in {"speaker 1", "silence", "narration"} for a in allow)

        clear_session_ignored_words()
        sp = OfflineSpellChecker(use_pyspellchecker=False)
        assert not sp.is_word_known("Ximenez")
        sp.add_words(allow)
        assert sp.is_word_known("Ximenez")
        assert sp.find_misspelled_spans("Mayor Ximenez talked about [0.5s silence] today.") == []
        # Misspelled word detected and session-ignorable
        issues = sp.find_misspelled_spans("Ximenez announced a broadcst update.")
        assert len(issues) == 1 and issues[0].word == "broadcst"
        ignore_word_for_session("broadcst")
        assert sp.find_misspelled_spans("Ximenez announced a broadcst update.") == []
        clear_session_ignored_words()

        hook_hits = []

        def _hook(main_window=None, added_word=None):
            hook_hits.append(added_word)

        register_spellcheck_refresh_hook(_hook)
        refresh_all_spellcheckers(added_word="Zapotec")
        assert "Zapotec" in hook_hits

        # 4. Timing-preserving Find & Replace (single occurrence & Replace All)
        clips = [c_audio, c_sil, c_soft, c_generic, c_narr]
        assert len(find_matches_in_text("Council and council", "council", case_sensitive=False)) == 2
        assert len(find_matches_in_text("Council and council", "council", case_sensitive=True)) == 1
        # Active matches: 1 in c_audio, 0 in c_sil, 0 in c_soft, 1 in c_generic, 2 in c_narr => 4 total
        assert count_matches_in_clips(clips, "council", case_sensitive=False) == 4
        assert count_matches_in_clips(clips, "Council", case_sensitive=True) == 2

        # Replace 1st occurrence (in c_audio): preserves word start/end timestamps & clip bounds
        one_clips, did_rep = replace_occurrence_in_clips(clips, "council", "city board", 0, case_sensitive=False)
        assert did_rep is True
        rep_aud = one_clips[0]
        assert rep_aud.text == "The city board met near Ximenez Plaza today."
        assert rep_aud.start == 10.0 and rep_aud.end == 14.0
        assert rep_aud.words[0] == {"word": "The", "start": 10.0, "end": 10.4}
        assert rep_aud.words[1]["word"] == "city" and abs(rep_aud.words[1]["start"] - 10.4) < 1e-4
        assert rep_aud.words[2]["word"] == "board" and abs(rep_aud.words[2]["end"] - 11.1) < 1e-4
        assert rep_aud.words[3] == {"word": "met", "start": 11.1, "end": 11.5}
        # Soft-cut and silence clips remain completely untouched
        assert one_clips[1].is_silence and abs(one_clips[1].duration() - 0.5) < 1e-4
        assert one_clips[2].is_soft_cut and one_clips[2].text == "Council cut words."

        # Replace All across all active clips
        all_clips, total_rep = replace_all_in_clips(clips, "council", "board", case_sensitive=False)
        assert total_rep == 4
        assert all_clips[0].text == "The board met near Ximenez Plaza today."
        assert all_clips[0].words[1] == {"word": "board", "start": 10.4, "end": 11.1}
        assert all_clips[2].text == "Council cut words."  # soft-cut untouched
        assert all_clips[3].text == "board budget update."
        assert all_clips[3].words[0] == {"word": "board", "start": 15.0, "end": 15.7}
        assert all_clips[4].text == "board members reviewed the board proposal."

        # 5. Whole-word, preserve-case & speaker replacement options
        c_ww = AssemblyClip(
            id="ww_1",
            clip_type="narration",
            speaker="Clare Smith",
            text="Clare and Clarence met CLARE.",
        )
        ww_clips, ww_cnt = replace_all_in_clips(
            [c_ww],
            "clare",
            "claire",
            case_sensitive=False,
            whole_word=True,
            preserve_case=True,
            include_speakers=True,
        )
        assert ww_cnt == 3  # "Clare", "CLARE", and speaker "Clare Smith" ("Clarence" untouched)
        assert ww_clips[0].text == "Claire and Clarence met CLAIRE."
        assert ww_clips[0].speaker == "Claire Smith"

        # 6. StoryScriptSpellHighlighter uses base self.spellchecker / self._format without AttributeError
        from PySide6.QtGui import QTextDocument
        from qt_compat import DynamicMock
        from assembly.script_editor import StoryScriptDocumentEdit, StoryScriptSpellHighlighter

        doc_probe = QTextDocument()
        hl = StoryScriptSpellHighlighter(doc_probe, sp)
        recorded_formats = []
        hl.setFormat = lambda start, count, fmt: recorded_formats.append((start, count, fmt))
        hl.highlightBlock("Ximenez announced a broadcst update.")
        assert len(recorded_formats) == 1
        assert recorded_formats[0][0] == "Ximenez announced a broadcst update.".index("broadcst")
        assert recorded_formats[0][1] == len("broadcst")
        assert recorded_formats[0][2] is hl._format

        # 7. Active playing word highlight uses background tint only (no underline)
        import inspect
        import sys
        try:
            hpw_src = inspect.getsource(StoryScriptDocumentEdit.highlight_playing_word)
        except (OSError, TypeError):
            if not getattr(sys, "frozen", False):
                raise
            hpw_src = ""
        if hpw_src:
            assert "setFontUnderline" not in hpw_src
            assert "setBackground(" in hpw_src
        else:
            co_names = set(getattr(StoryScriptDocumentEdit.highlight_playing_word.__code__, "co_names", ()))
            assert "setFontUnderline" not in co_names
            assert "setBackground" in co_names

        if not isinstance(doc_probe, DynamicMock):
            ed = StoryScriptDocumentEdit()
            ed.load_clips([c_audio])
            ed.highlight_playing_word(c_audio.id, 10.6)
            assert ed._playing_word_sel is not None
            assert ed._playing_word_sel.format.fontUnderline() is False

            # 8. Shared Standard-View FindReplaceDialog operates cleanly in Story Builder mode
            from transcript_editor_dialogs import FindReplaceDialog

            class _FakeWS:
                def __init__(self, script_ed):
                    from PySide6.QtWidgets import QLabel, QLineEdit
                    self.script_editor = script_ed
                    self.find_input = QLineEdit()
                    self.find_count_label = QLabel("0 / 0")
                    self._search_case_sensitive = False
                    self._search_whole_word = False
                    self.calls = []

                def set_script_search_query(self, query, **kwargs):
                    self._search_case_sensitive = bool(kwargs.get("case_sensitive", False))
                    self._search_whole_word = bool(kwargs.get("whole_word", False))
                    if kwargs.get("sync_find_input"):
                        self.find_input.setText(str(query or ""))
                    self.find_count_label.setText("1 / 2" if str(query or "").strip() else "0 / 0")
                    return (1, 2) if str(query or "").strip() else (0, 0)

                def find_in_script(self, forward=True):
                    self.calls.append(("find", forward))
                    return True

                def replace_current_in_script(self, **kwargs):
                    self.calls.append(("replace_one", kwargs))
                    return True

                def replace_all_in_script(self, **kwargs):
                    self.calls.append(("replace_all", kwargs))
                    return 3

            class _FakeMainWin:
                def __init__(self, ws):
                    self.project_type = "assembly"
                    self.story_builder_workspace = ws
                    self.transcript = None

            fake_ws = _FakeWS(ed)
            fake_win = _FakeMainWin(fake_ws)
            dlg = FindReplaceDialog(ed, fake_win)
            assert dlg._is_story_builder_mode() is True
            dlg.find_input.setText("council")
            dlg.replace_input.setText("board")
            dlg.whole_word_checkbox.setChecked(True)
            dlg.replace()
            assert any(kind == "replace_one" and kw["whole_word"] is True for kind, kw in fake_ws.calls)
            dlg.replace_all()
            assert any(kind == "replace_all" and kw["query"] == "council" for kind, kw in fake_ws.calls)

        item.status = "PASS"
        item.message = "Spellcheck highlighter, unified FindReplaceDialog, highlight-only playback, Follow Playhead, and Font Size % verified"

