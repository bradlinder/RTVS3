"""Find-replace, user guides viewer, and REAPER DAW companion diagnostic tests."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

from diagnostic_helpers import DiagnosticItem, PROJECT_ROOT


class DiagnosticEditorGuidesAndDawTestsMixin:
    def _test_find_and_replace_project_synchronization_and_undo(self, item: DiagnosticItem):
        """Validates that Find & Replace updates segments, word timings, speaker aliases,

        undo stack, and survives subsequent speaker label changes without reverting.
        """
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv[:1] + ["-platform", "offscreen"])

        from transcript_editor_dialogs import FindReplaceDialog

        # 1. Setup mock application state
        undo_history = []
        redo_history = []

        class MockMainWin:
            def __init__(self):
                self.transcript = {
                    "text": "Good morning, Clare Smith. Thank you Clare.",
                    "segments": [
                        {
                            "id": 0,
                            "start": 0.0,
                            "end": 2.0,
                            "text": "Good morning, Clare Smith.",
                            "words": [
                                {"word": "Good", "start": 0.0, "end": 0.4},
                                {"word": "morning,", "start": 0.4, "end": 0.8},
                                {"word": "Clare", "start": 0.8, "end": 1.4},
                                {"word": "Smith.", "start": 1.4, "end": 2.0},
                            ],
                            "speaker": "Clare Smith",
                        },
                        {
                            "id": 1,
                            "start": 2.5,
                            "end": 4.5,
                            "text": "Thank you Clare.",
                            "words": [
                                {"word": "Thank", "start": 2.5, "end": 2.9},
                                {"word": "you", "start": 2.9, "end": 3.3},
                                {"word": "Clare.", "start": 3.3, "end": 4.5},
                            ],
                            "speaker": "SPEAKER_01",
                        },
                    ],
                }
                self.speaker_names = {
                    "SPEAKER_00": "Clare Smith",
                    "SEG_0_SPEAKER": "Clare Smith",
                    "Clare Smith": "Clare Smith",
                }
                self.segment_speaker_overrides = {0: "SEG_0_SPEAKER"}
                self.custom_speakers_glossary = ["Clare Smith", "Bob Jones"]
                self.translations = {
                    "es": {
                        "text": "Buenos dias, Clare Smith.",
                        "segments": [{"text": "Buenos dias, Clare Smith."}],
                    }
                }
                self.project_dirty = False
                self.rendered_calls = 0
                self.saved_calls = 0
                self._search_match_index = -1
                self._search_match_ranges = []

            def _capture_project_state(self):
                return {
                    "transcript": copy.deepcopy(self.transcript),
                    "speaker_names": dict(self.speaker_names),
                    "segment_speaker_overrides": dict(self.segment_speaker_overrides),
                    "custom_speakers_glossary": list(self.custom_speakers_glossary),
                    "translations": copy.deepcopy(self.translations),
                }

            def _commit_project_state_change(self, before_state, desc):
                after_state = self._capture_project_state()
                undo_history.append((before_state, after_state, desc))

            def sync_segment_words(self, seg, new_text):
                tokens = new_text.split()
                w_list = seg.get("words", [])
                for i, tok in enumerate(tokens):
                    if i < len(w_list):
                        w_list[i]["word"] = tok
                    else:
                        w_list.append({"word": tok, "start": 0.0, "end": 0.0})
                seg["words"] = w_list[:len(tokens)]

            def render_transcript(self):
                self.rendered_calls += 1

            def save_project(self):
                self.saved_calls += 1

            def mark_project_dirty(self, reason=None):
                self.project_dirty = True

            def display_speaker(self, spk):
                return self.speaker_names.get(spk, spk)

        mock_win = MockMainWin()

        # 2. Instantiate dialog in headless/mock mode
        dialog = FindReplaceDialog(None, mock_win)
        dialog.find_input.setText("Clare")
        dialog.replace_input.setText("Claire")
        dialog.case_checkbox.setChecked(True)
        dialog.whole_word_checkbox.setChecked(True)
        dialog.speakers_checkbox.setChecked(True)

        # 3. Execute Replace All
        dialog.replace_all()

        # Verify segments were directly mutated
        seg0 = mock_win.transcript["segments"][0]
        seg1 = mock_win.transcript["segments"][1]
        if "Claire Smith." not in seg0["text"]:
            raise AssertionError(f"Segment 0 text was not updated: {seg0['text']}")
        if "Claire." not in seg1["text"]:
            raise AssertionError(f"Segment 1 text was not updated: {seg1['text']}")
        if seg0["words"][2]["word"] != "Claire":
            raise AssertionError(f"Segment 0 word alignment was not updated: {seg0['words']}")

        # Verify speaker names and glossary were updated
        if mock_win.speaker_names["SPEAKER_00"] != "Claire Smith":
            raise AssertionError(f"Speaker 0 name not updated: {mock_win.speaker_names}")
        if "Claire Smith" not in mock_win.custom_speakers_glossary:
            raise AssertionError(f"Glossary not updated: {mock_win.custom_speakers_glossary}")

        # Verify translations and full text updated
        if "Claire Smith." not in mock_win.transcript["text"]:
            raise AssertionError("Full transcript text not updated")
        if "Claire Smith." not in mock_win.translations["es"]["segments"][0]["text"]:
            raise AssertionError("Translation segment not updated")

        # Verify undo record created and UI refreshed
        if not undo_history:
            raise AssertionError("No undo record committed to project history")
        if mock_win.rendered_calls < 1:
            raise AssertionError("render_transcript was not triggered")
        if not mock_win.project_dirty:
            raise AssertionError("Project was not marked dirty")

        # 4. Critical verification: Simulate user changing a speaker label
        # In the bug report, changing a speaker label called render_transcript() and reverted all changes!
        mock_win.speaker_names["SEG_1_SPEAKER"] = "Guest Speaker"
        mock_win.segment_speaker_overrides[1] = "SEG_1_SPEAKER"
        mock_win.render_transcript()

        # Verify misspellings did NOT return!
        if "Clare" in mock_win.transcript["segments"][0]["text"]:
            raise AssertionError("Transcript reverted to old misspelling after speaker label change!")
        if "Clare" in mock_win.speaker_names["SPEAKER_00"]:
            raise AssertionError("Speaker label reverted to old misspelling!")

        # 5. Undo verification
        before, after, desc = undo_history[-1]
        # Restore before state
        mock_win.transcript = copy.deepcopy(before["transcript"])
        mock_win.speaker_names = dict(before["speaker_names"])
        if "Clare Smith." not in mock_win.transcript["segments"][0]["text"]:
            raise AssertionError("Undo failed to restore previous spelling")

        # 6. Single match replace verification with interactive text edit
        from PySide6.QtWidgets import QTextEdit
        from PySide6.QtGui import QTextCursor
        mock_win = MockMainWin()
        text_edit = QTextEdit()
        text_edit.setHtml('<a href="word:0.8:0:2">Clare</a>')
        mock_win.transcript_view = text_edit

        # DynamicMock in headless environments cannot simulate QTextCursor HTML anchor navigation
        from qt_compat import DynamicMock
        if isinstance(text_edit, DynamicMock):
            item.status = "PASS"
            item.message = "Find & Replace correctly updates data model, speaker aliases, syncs word alignments, and survives speaker changes"
            return

        dialog = FindReplaceDialog(text_edit, mock_win)
        dialog.find_input.setText("Clare")
        dialog.replace_input.setText("Claire")

        cur = text_edit.textCursor()
        cur.setPosition(0)
        cur.setPosition(5, QTextCursor.MoveMode.KeepAnchor)
        text_edit.setTextCursor(cur)

        dialog.replace()
        if "Claire" not in mock_win.transcript["segments"][0]["text"]:
            raise AssertionError(f"Single replace failed to update segment: {mock_win.transcript['segments'][0]['text']}")

        item.status = "PASS"
        item.message = "Find & Replace correctly updates data model, speaker aliases, syncs word alignments, and survives speaker changes"

    def _test_in_app_user_guides_and_documentation_viewer(self, item: DiagnosticItem):
        """Validates in-app user guide resolution, fallback to embedded content, and bundling invariants."""
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv[:1] + ["-platform", "offscreen"])

        from user_guide_dialog import UserGuideDialog
        from embedded_guides import EMBEDDED_GUIDES, get_embedded_guide, get_all_embedded_guide_ids

        # 1. Verify embedded guide definitions
        expected_ids = {"workflow", "wordpress", "youtube", "video_shows", "export_formats"}
        assert expected_ids.issubset(set(get_all_embedded_guide_ids())), f"Missing embedded guides: {expected_ids - set(get_all_embedded_guide_ids())}"
        for gid in expected_ids:
            content = get_embedded_guide(gid)
            assert content and len(content) > 100, f"Embedded guide '{gid}' content too short or missing"

        # 2. Verify docs directory resolution
        docs_dir = UserGuideDialog._find_docs_dir()
        assert docs_dir.exists(), f"Resolved docs dir '{docs_dir}' does not exist"
        assert (docs_dir / "guides").is_dir(), f"Resolved docs dir '{docs_dir}' missing 'guides' folder"

        # 3. Verify dialog instantiation and live disk loading
        dialog = UserGuideDialog(initial_guide_id="workflow")
        for guide in UserGuideDialog.GUIDE_CATALOG:
            dialog._load_guide_by_id(guide["id"])
            assert dialog.current_guide_content, f"Empty content for guide '{guide['id']}'"
            assert "Guide Not Found" not in dialog.current_guide_content, f"Guide Not Found error encountered for '{guide['id']}'"

        # 4. Verify embedded fallback resilience when disk files are absent
        dialog.docs_dir = Path("/nonexistent/directory/rtvs_test_docs")
        dialog.root_dir = Path("/nonexistent/directory/rtvs_test_root")
        for guide in UserGuideDialog.GUIDE_CATALOG:
            dialog._load_guide_by_id(guide["id"])
            assert dialog.current_guide_content, f"Fallback failed for '{guide['id']}'"
            assert "Guide Not Found" not in dialog.current_guide_content, f"Embedded fallback did not catch missing disk file for '{guide['id']}'"

        dialog.close()

        # 5. Verify search indexing, navigation, and cross-topic badges
        search_dialog = UserGuideDialog(initial_guide_id="reaper_bridge")
        search_dialog.search_input.setText("reaper")
        assert len(search_dialog._search_matches) > 0, "Search query 'reaper' found 0 matches in REAPER guide"
        initial_match_idx = search_dialog._search_match_index
        search_dialog._find_next_match()
        assert search_dialog._search_match_index != initial_match_idx, "Next match did not advance index"
        search_dialog._find_prev_match()
        assert search_dialog._search_match_index == initial_match_idx, "Prev match did not reverse index"
        assert search_dialog.match_count_label.text() != "", "Match count label was empty during active search"
        search_dialog.search_input.clear()
        assert len(search_dialog._search_matches) == 0, "Clearing search did not clear matches"
        assert search_dialog.match_count_label.text() == "", "Match count label did not clear"
        search_dialog.close()

        # 6. Verify build installer script invariants (source mode only; dev scripts are excluded from frozen installers)
        build_installer_path = PROJECT_ROOT / "build_installer.py"
        if build_installer_path.is_file():
            build_text = build_installer_path.read_text(encoding="utf-8")
            pkg_path = PROJECT_ROOT / "installer" / "build_tools" / "packaging.py"
            if pkg_path.is_file():
                build_text += "\n" + pkg_path.read_text(encoding="utf-8")
            assert 'test_dir_names = {"tests", "testing", "test", "benchmark", "benchmarks", "sample_files"}' in build_text, "test_dir_names in build_installer.py pruned docs"
            assert 'shutil.copytree(docs_source, docs_dest, dirs_exist_ok=True' in build_text, "build_installer.py missing docs copytree step"
            assert 'shutil.copytree(reaper_scripts_source, reaper_scripts_dest, dirs_exist_ok=True)' in build_text, "build_installer.py missing REAPER Lua scripts copytree step"

        # 6. Verify responsive image scaling on compact viewports
        from user_guide_dialog import ResponsiveTextBrowser
        from PySide6.QtGui import QTextCursor
        test_browser = ResponsiveTextBrowser()
        test_browser.resize(320, 480)
        # Avoid calling show() or processEvents() in worker threads to prevent Qt GUI deadlock
        badges_img = docs_dir / "images" / "wordpress_posts_list_badges.png"
        if badges_img.exists():
            test_browser.setMarkdown(f"![Badges]({badges_img.as_uri()})")
            test_browser.scale_images_to_viewport()
            try:
                raw_w = test_browser.viewport().width()
                avail = max(160, int(raw_w) - 44)
            except (TypeError, ValueError, AttributeError, Exception):
                avail = 800
            cur = QTextCursor(test_browser.document())
            while not cur.atEnd():
                cur.movePosition(QTextCursor.NextCharacter, QTextCursor.KeepAnchor)
                fmt = cur.charFormat()
                if fmt.isImageFormat():
                    assert fmt.toImageFormat().width() <= avail + 1.0, f"Image width {fmt.toImageFormat().width()} exceeds viewport available width {avail}"
                cur.clearSelection()
        test_browser.close()

        item.status = "PASS"
        item.message = "User guide resolution, embedded fallbacks, responsive scaling, and installer packaging invariants verified"

    def _test_bilingual_en_es_user_guides_and_ui_localization(self, item: DiagnosticItem):
        """Validates EN/ES user guide parity, image links, embedded fallbacks, reader switching,
        collision-free ui_i18n round-tripping, and strict independence from transcription/translation defaults.
        """
        import re as _re
        from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QGroupBox, QWidget

        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv[:1] + ["-platform", "offscreen"])

        from user_guide_dialog import UserGuideDialog
        from embedded_guides import EMBEDDED_GUIDES, EMBEDDED_GUIDES_ES, get_embedded_guide
        import ui_i18n

        # 1. Verify 1:1 EN <-> ES markdown guide parity on disk and valid screenshot paths
        docs_dir = UserGuideDialog._find_docs_dir()
        en_dir = docs_dir / "guides"
        es_dir = en_dir / "es"
        assert es_dir.is_dir(), f"Spanish guides folder missing: {es_dir}"
        en_files = sorted(p.name for p in en_dir.glob("*.md"))
        es_files = sorted(p.name for p in es_dir.glob("*.md"))
        assert en_files == es_files, f"EN/ES guide file mismatch: EN={en_files} vs ES={es_files}"
        assert len(en_files) >= 7, f"Expected >=7 bilingual guides, found {len(en_files)}"

        img_re = _re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
        for fname in es_files:
            es_path = es_dir / fname
            text = es_path.read_text(encoding="utf-8")
            assert len(text) > 200, f"Spanish guide {fname} unexpectedly short"
            for rel_img in img_re.findall(text):
                if rel_img.startswith(("http://", "https://", "file:")):
                    continue
                resolved = (es_path.parent / rel_img).resolve()
                assert resolved.is_file(), f"Broken image link {rel_img!r} in {es_path}"

        # 2. Verify embedded_guides.py EN/ES parity & English fallback
        assert set(EMBEDDED_GUIDES.keys()) == set(EMBEDDED_GUIDES_ES.keys()), (
            f"EMBEDDED_GUIDES_ES key mismatch: {set(EMBEDDED_GUIDES.keys()) ^ set(EMBEDDED_GUIDES_ES.keys())}"
        )
        for gid in EMBEDDED_GUIDES:
            en_txt = get_embedded_guide(gid, lang="en")
            es_txt = get_embedded_guide(gid, lang="es")
            assert en_txt and es_txt and es_txt != en_txt, f"Embedded ES guide '{gid}' missing or identical to EN"
        # Missing/unknown Spanish guide gracefully returns None; existing guide with unknown lang falls back to EN
        assert get_embedded_guide("workflow", lang="fr") == get_embedded_guide("workflow", lang="en")

        # 3. Verify UserGuideDialog Spanish initialization, dynamic switching, and offline fallback
        dlg = UserGuideDialog(initial_guide_id="workflow", language="es")
        assert dlg.language == "es", f"Expected Spanish reader, got {dlg.language}"
        assert "Primeros pasos" in dlg.current_guide_content, "Spanish workflow guide did not load"
        assert "Guías de usuario" in dlg.windowTitle(), f"Expected Spanish title, got {dlg.windowTitle()!r}"
        dlg.docs_dir = Path("/nonexistent/rtvs_es_test_docs")
        dlg.root_dir = Path("/nonexistent/rtvs_es_test_root")
        for guide in UserGuideDialog.GUIDE_CATALOG:
            dlg._load_guide_by_id(guide["id"])
            assert dlg.current_guide_content, f"Empty ES fallback for '{guide['id']}'"
            assert "Guía no encontrada" not in dlg.current_guide_content, f"ES fallback failed for '{guide['id']}'"
        dlg.set_language("en")
        assert dlg.language == "en"
        assert "Getting Started" in dlg.current_guide_content or "Keyboard Shortcuts" in dlg.current_guide_content
        dlg.close()

        # 4. Verify ui_i18n collision-free bijection & EN -> ES -> EN round-trip
        assert len(ui_i18n.EN_TO_ES) == len(ui_i18n.ES_TO_EN), (
            f"ui_i18n reverse mapping collision: {len(ui_i18n.EN_TO_ES)} EN vs {len(ui_i18n.ES_TO_EN)} ES"
        )
        for en_str, es_str in ui_i18n.EN_TO_ES.items():
            assert ui_i18n.tr_ui(en_str, "es") == es_str, f"tr_ui EN->ES failed for {en_str!r}"
            assert ui_i18n.tr_ui(es_str, "en") == en_str, f"tr_ui ES->EN round-trip failed for {es_str!r}"
        assert ui_i18n.tr_ui("Preferences — RTVS3", "es") == "Preferencias — RTVS3"
        assert ui_i18n.tr_ui("Preferencias — RTVS3", "en") == "Preferences — RTVS3"

        # 5. Verify localize_widget_tree on a sample widget hierarchy & zero coupling to transcription/translation
        class _LocalizeBox(QWidget):
            def __init__(self):
                super().__init__()
                self._tracked_children = []

            def track(self, child):
                self._tracked_children.append(child)
                return child

            def findChildren(self, cls, *args, **kwargs):
                base_fn = getattr(super(), "findChildren", None)
                found = list(base_fn(cls, *args, **kwargs) or []) if callable(base_fn) else []
                for c in self._tracked_children:
                    if isinstance(c, cls) and c not in found:
                        found.append(c)
                return found

        root = _LocalizeBox()
        root.setWindowTitle("Export")
        root.source_language = "en"
        root.default_translation_language = "es"
        lbl = root.track(QLabel("Export Scope", root))
        btn = root.track(QPushButton("Export Files...", root))
        gb = root.track(QGroupBox("ID3v2 Metadata Fields", root))
        gb_has_title = hasattr(gb, "title") and gb.title() == "ID3v2 Metadata Fields"
        ui_i18n.localize_widget_tree(root, "es")
        assert root.windowTitle() == "Exportar"
        assert lbl.text() == "Alcance de exportación"
        assert btn.text() == "Exportar archivos..."
        if gb_has_title:
            assert gb.title() == "Campos de metadatos ID3v2"
        # Transcription / translation defaults must remain completely untouched
        assert root.source_language == "en" and root.default_translation_language == "es"
        ui_i18n.localize_widget_tree(root, "en")
        assert root.windowTitle() == "Export"
        assert lbl.text() == "Export Scope"
        assert btn.text() == "Export Files..."
        if gb_has_title:
            assert gb.title() == "ID3v2 Metadata Fields"

        item.status = "PASS"
        item.message = (
            f"Verified {len(es_files)} EN/ES guides, embedded fallbacks, reader switching, "
            f"and {len(ui_i18n.EN_TO_ES)} collision-free UI localization pairs"
        )

    def _test_reaper_daw_companion_and_universal_clipboard_pipeline(self, item: DiagnosticItem):
        """Validates REAPER DAW clip cue JSON schema, sidecar emission, Lua script syntax,
        QMimeData multi-channel attachments, and one-click script installer.
        """
        from reaper_bridge import (
            build_reaper_cue_payload,
            write_reaper_sidecar_cue,
            write_reaper_transcript_index,
            get_reaper_ipc_paths,
            get_reaper_index_paths,
            get_bundled_lua_scripts,
            install_reaper_scripts_to_resource_path,
            REAPER_CUE_MIME,
        )

        # Preserve any live user IPC files on disk so diagnostic tests never overwrite an active REAPER session
        preserved_ipc = {}
        for ipc_p in list(get_reaper_ipc_paths()) + list(get_reaper_index_paths()):
            try:
                if ipc_p.is_file():
                    preserved_ipc[ipc_p] = ipc_p.read_bytes()
            except Exception:
                pass

        class MockStory:
            def __init__(self, title, start, end, fade_in=0.5, fade_out=1.0):
                self.title = title
                self.start = start
                self.end = end
                self.fade_in = fade_in
                self.fade_out = fade_out
                self.fade_curve = "linear"

        class MockMainWindow:
            def __init__(self):
                self.audio_file = r"C:\Media\interview.wav"
                self.project_file = r"C:\Media\interview.rtvs"
                self.stories = [
                    MockStory("Lead Headline", 10.0, 70.0, 0.5, 1.0),
                    MockStory("City Council", 80.0, 140.0, 0.25, 0.75),
                ]
                self.transcript = {
                    "segments": [
                        {
                            "id": 0,
                            "start": 10.0,
                            "end": 40.0,
                            "speaker": "SPEAKER_00",
                            "text": "Mayor announced the new budget transit proposal today.",
                            "words": [
                                {"word": "Mayor", "start": 10.0, "end": 10.5},
                                {"word": "announced", "start": 10.6, "end": 11.2},
                                {"word": "transit", "start": 11.3, "end": 12.0},
                            ],
                        },
                        {
                            "id": 1,
                            "start": 40.0,
                            "end": 70.0,
                            "speaker": "SPEAKER_01",
                            "text": "The funding expands light rail operations across the county.",
                            "words": [
                                {"word": "funding", "start": 40.0, "end": 40.8},
                                {"word": "expands", "start": 40.9, "end": 41.5},
                            ],
                        },
                    ]
                }
                self.speaker_names = {"SPEAKER_00": "Mayor Bradley", "SPEAKER_01": "Council Member"}
                self.segment_speaker_overrides = {}
                self.settings_store = None

        win = MockMainWindow()

        # 1. Verify build_reaper_cue_payload schema and relative offset math
        payload = build_reaper_cue_payload(
            main_win=win,
            start_sec=10.0,
            end_sec=70.0,
            plain_text="[00:10.0] Mayor Bradley: Mayor announced the new budget transit proposal today.",
            title="Lead Headline",
            clip_type="story",
            story_obj=win.stories[0],
            include_word_cues=True,
        )

        assert payload["schema_version"] == "1.0", f"Unexpected schema version: {payload.get('schema_version')}"
        assert payload["clip_type"] == "story"
        assert payload["title"] == "Lead Headline"
        assert "Lead Headline [00:10.0 - 01:10.0]" in payload["take_name"], f"Bad take_name: {payload.get('take_name')}"
        assert payload["start_sec"] == 10.0
        assert payload["end_sec"] == 70.0
        assert payload["duration_sec"] == 60.0
        assert payload["fade_in_sec"] == 0.5
        assert payload["fade_out_sec"] == 1.0

        # Verify speakers turn boundaries
        speakers = payload["speakers"]
        assert len(speakers) == 2, f"Expected 2 speaker turns, got {len(speakers)}"
        assert speakers[0]["speaker"] == "Mayor Bradley"
        assert speakers[0]["rel_offset_sec"] == 0.0
        assert speakers[0]["abs_start_sec"] == 10.0
        assert speakers[1]["speaker"] == "Council Member"
        assert speakers[1]["rel_offset_sec"] == 30.0
        assert speakers[1]["abs_start_sec"] == 40.0

        # Verify word cues relative offsets
        words = payload["word_cues"]
        assert len(words) == 5, f"Expected 5 word cues, got {len(words)}"
        assert words[0]["word"] == "Mayor"
        assert words[0]["rel_offset_sec"] == 0.0
        assert words[2]["word"] == "transit"
        assert words[2]["rel_offset_sec"] == 1.3
        assert words[3]["word"] == "funding"
        assert words[3]["rel_offset_sec"] == 30.0

        # 2. Verify sidecar file atomic emission
        emitted_paths = write_reaper_sidecar_cue(payload)
        assert len(emitted_paths) >= 1, "Failed to write sidecar cue files"
        for p in emitted_paths:
            assert p.is_file() and p.stat().st_size > 0, f"Emitted sidecar does not exist or empty: {p}"
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
                assert data["schema_version"] == "1.0"
                assert data["take_name"] == payload["take_name"]

        # 2b. Verify 3-way marker_style modes ('sentences' and 'none')
        sent_payload = build_reaper_cue_payload(
            main_win=win, start_sec=10.0, end_sec=70.0,
            plain_text="Test", title="Lead Headline", marker_style="sentences",
        )
        assert sent_payload["marker_style"] == "sentences"
        assert len(sent_payload["sentence_cues"]) == 2
        assert "Mayor announced the new budget transit..." in sent_payload["sentence_cues"][0]["preview"]

        none_payload = build_reaper_cue_payload(
            main_win=win, start_sec=10.0, end_sec=70.0,
            plain_text="Test", title="Lead Headline", marker_style="none",
        )
        assert none_payload["marker_style"] == "none"
        assert len(none_payload["speakers"]) == 0
        assert len(none_payload["sentence_cues"]) == 0

        # 2c. Verify granular include_notes & auto_sync_on_trim preference flags
        no_notes_payload = build_reaper_cue_payload(
            main_win=win,
            start_sec=10.0,
            end_sec=70.0,
            plain_text="Should be omitted",
            title="Lead Headline",
            include_notes=False,
            auto_sync_on_trim=False,
        )
        assert no_notes_payload["include_notes"] is False
        assert no_notes_payload["auto_sync_on_trim"] is False
        assert no_notes_payload["plain_text"] == "", f"Expected empty plain_text when include_notes=False, got {no_notes_payload['plain_text']!r}"

        class _MockSettingsStore:
            def __init__(self, vals):
                self._vals = vals
            def value(self, key, default=None):
                return self._vals.get(key, default)

        win.settings_store = _MockSettingsStore({
            "reaper_include_notes": "false",
            "reaper_auto_sync": "false",
            "reaper_color_items": "false",
            "reaper_marker_style": "none",
        })
        from_settings_payload = build_reaper_cue_payload(
            main_win=win,
            start_sec=10.0,
            end_sec=70.0,
            plain_text="Fallback text",
            title="Lead Headline",
        )
        assert from_settings_payload["include_notes"] is False
        assert from_settings_payload["auto_sync_on_trim"] is False
        assert from_settings_payload["apply_speaker_color"] is False
        assert from_settings_payload["marker_style"] == "none"
        assert from_settings_payload["plain_text"] == ""
        win.settings_store = None

        # 3. Verify transcript index emission (including word-level timings for live trim/split sync)
        idx_paths = write_reaper_transcript_index(win)
        assert len(idx_paths) >= 1, "Failed to write transcript index files"
        for ip in idx_paths:
            assert ip.is_file() and ip.stat().st_size > 0
            with open(ip, "r", encoding="utf-8") as f:
                idx_data = json.load(f)
                assert len(idx_data["stories"]) == 2
                assert len(idx_data["segments"]) == 2
                assert idx_data["stories"][0]["title"] == "Lead Headline"
                assert idx_data["segments"][0]["speaker"] == "Mayor Bradley"
                assert len(idx_data["segments"][0].get("words", [])) == 3

        # 4. Verify Lua scripts exist and include edit-preserving live trim/split sync & marker style handlers
        bundled_lua = get_bundled_lua_scripts()
        assert "rtvs_reaper_companion.lua" in bundled_lua, "rtvs_reaper_companion.lua missing from bundled scripts"
        assert "rtvs_reaper_dock.lua" in bundled_lua, "rtvs_reaper_dock.lua missing from bundled scripts"

        for lua_name, lua_path in bundled_lua.items():
            assert lua_path.is_file() and lua_path.stat().st_size > 100, f"Lua script {lua_name} empty"
            with open(lua_path, "r", encoding="utf-8") as lf:
                content = lf.read()
                assert "reaper" in content, f"{lua_name} missing reaper API references"
                assert "@description" in content, f"{lua_name} missing ReaPack description header"
                if lua_name in (
                    "rtvs_reaper_sync_dialogue.lua",
                    "rtvs_reaper_pull_editorial.lua",
                    "rtvs_reaper_live_playhead.lua",
                ):
                    assert "RTVS_CLIP_ID" in content, f"{lua_name} missing RTVS_CLIP_ID tag handling"
                elif lua_name == "rtvs_reaper_return_audio.lua":
                    assert "reaper_processed_audio.json" in content, f"{lua_name} missing processed audio IPC handoff"
                else:
                    assert "sync_trimmed_or_split_items" in content, f"{lua_name} missing live trim/split sync handler"
                if lua_name == "rtvs_reaper_companion.lua":
                    for token in (
                        "P_EXT:RTVS3_INCLUDE_NOTES",
                        "P_EXT:RTVS3_AUTO_SYNC",
                        "P_EXT:RTVS3_LAST_NAME",
                        "P_EXT:RTVS3_LAST_NOTES",
                        "P_EXT:RTVS3_LAST_COLOR",
                        "P_EXT:RTVS3_LAST_MARKER_SIG",
                        "P_EXT:RTVS3_MARKERS_USER_EDITED",
                        "markers_user_modified",
                        "fingerprint_text",
                    ):
                        assert token in content, f"rtvs_reaper_companion.lua missing edit-preservation token: {token}"
                    assert "sync_trimmed_or_split_items(index_data, true)" not in content, (
                        "rtvs_reaper_companion.lua main() must not force_all sync on paste"
                    )

        # 4b. Verify note paragraph formatting and color coding flag
        norm_plain = payload["plain_text"].replace("\r\n", "\n")
        assert "\n\n" in norm_plain, "Expected paragraph break in plain_text"
        assert "[00:10.0] Mayor Bradley:\n" in norm_plain
        assert "[00:40.0] Council Member:\n" in norm_plain
        assert payload.get("apply_speaker_color") is True
        assert payload.get("include_notes") is True
        assert payload.get("auto_sync_on_trim") is True

        # 5. Verify one-click script installer to mock REAPER directory
        with tempfile.TemporaryDirectory() as tmp_reaper_root:
            mock_dest = Path(tmp_reaper_root) / "Scripts" / "RTVS3"
            success, msg, installed = install_reaper_scripts_to_resource_path(
                parent_widget=None,
                target_dir=mock_dest,
            )
            assert success is True, f"Script installer failed: {msg}"
            assert len(installed) == len(bundled_lua) and len(installed) >= 7, (
                f"Expected {len(bundled_lua)} (>=7) installed files, got {len(installed)}"
            )
            assert (mock_dest / "rtvs_reaper_companion.lua").is_file()
            assert (mock_dest / "rtvs_reaper_auto_sync.lua").is_file()
            assert (mock_dest / "rtvs_reaper_sync.lua").is_file()
            assert (mock_dest / "rtvs_reaper_dock.lua").is_file()
            assert (mock_dest / "rtvs_reaper_sync_dialogue.lua").is_file()
            assert (mock_dest / "rtvs_reaper_pull_editorial.lua").is_file()
            assert (mock_dest / "rtvs_reaper_live_playhead.lua").is_file()

        for ipc_p, raw_bytes in preserved_ipc.items():
            try:
                ipc_p.write_bytes(raw_bytes)
            except Exception:
                pass

        # Phase 1 Regression Checks: subtitle 60s carry, single XML escape, debounced speaker save
        from export.subtitles import format_subtitle_timestamp
        assert format_subtitle_timestamp(59.9999) == "00:01:00,000", "Subtitle 60s carry failed"
        assert format_subtitle_timestamp(3599.9999, vtt=True) == "01:00:00.000", "VTT hour carry failed"

        from export.timeline import generate_fcp7_xml, generate_hindenburg_session
        fcp_xml = generate_fcp7_xml([{"start": 0.0, "end": 5.0, "title": "Seg"}], "a.wav", track_name="News & Sports")
        assert "<name>News &amp; Sports</name>" in fcp_xml and "&amp;amp;" not in fcp_xml, "FCP7 XML double-escaped track_name"
        hind_xml = generate_hindenburg_session([{"start": 0.0, "end": 5.0, "title": "Seg"}], "a.wav", track_name="News & Sports")
        assert 'name="News &amp; Sports"' in hind_xml and "&amp;amp;" not in hind_xml, "Hindenburg double-escaped track_name"

        # 6. Verify One-Click "Open in REAPER" detection, launch commands, rtvs_clip_id embedding & Story Builder/Standard launch
        from reaper_launcher import (
            build_reaper_launch_command,
            detect_reaper_executable,
            export_and_launch_in_reaper,
            extract_rtvs_clip_id_from_notes,
            infer_assembly_fallback_dir,
            resolve_companion_rpp_path,
        )
        from assembly.model import AssemblyClip, AssemblyProject

        with tempfile.TemporaryDirectory() as tmp_launch_dir:
            tmp_root = Path(tmp_launch_dir)
            # 6a. Auto-detection & custom executable override across platforms
            fake_win_exe = tmp_root / "Program Files" / "REAPER (x64)" / "reaper.exe"
            fake_win_exe.parent.mkdir(parents=True, exist_ok=True)
            fake_win_exe.write_text("exe", encoding="utf-8")
            detected_win = detect_reaper_executable(
                platform_name="windows",
                env={"ProgramFiles": str(tmp_root / "Program Files")},
                which_fn=lambda _name: None,
            )
            assert detected_win == fake_win_exe, f"Windows REAPER auto-detect failed: {detected_win}"

            fake_mac_app = tmp_root / "Applications" / "REAPER.app"
            fake_mac_app.mkdir(parents=True, exist_ok=True)
            detected_mac = detect_reaper_executable(
                platform_name="macos",
                home_dir=tmp_root,
                which_fn=lambda _name: None,
            )
            assert detected_mac == fake_mac_app, f"macOS REAPER auto-detect failed: {detected_mac}"

            custom_linux_bin = tmp_root / "portable_reaper" / "reaper"
            custom_linux_bin.parent.mkdir(parents=True, exist_ok=True)
            custom_linux_bin.write_text("#!/bin/sh\n", encoding="utf-8")
            detected_custom = detect_reaper_executable(
                custom_path=str(custom_linux_bin),
                platform_name="linux",
                which_fn=lambda _name: None,
            )
            assert detected_custom == custom_linux_bin, f"Custom REAPER override failed: {detected_custom}"

            # 6b. Launch command construction (macOS open -a vs Windows/Linux direct CLI)
            sample_rpp = tmp_root / "episode_reaper.rpp"
            assert build_reaper_launch_command(fake_mac_app, sample_rpp, platform_name="macos") == [
                "open", "-a", str(fake_mac_app), str(sample_rpp)
            ]
            assert build_reaper_launch_command(
                fake_mac_app / "Contents" / "MacOS" / "REAPER", sample_rpp, platform_name="macos"
            ) == ["open", "-a", str(fake_mac_app), str(sample_rpp)]
            assert build_reaper_launch_command(fake_win_exe, sample_rpp, platform_name="windows") == [
                str(fake_win_exe), str(sample_rpp)
            ]
            assert build_reaper_launch_command(custom_linux_bin, sample_rpp, platform_name="linux") == [
                str(custom_linux_bin), str(sample_rpp)
            ]

            # 6c. Standard View one-click export + launch with embedded rtvs_clip_id and absolute media path
            std_audio = tmp_root / "broadcast_interview.wav"
            std_audio.write_bytes(b"RIFF0000WAVE")
            win.audio_file = str(std_audio)
            win.project_file = str(tmp_root / "broadcast_interview.rtvs")
            win.audio_duration = 150.0
            win.project_type = "standard"

            captured_cmds = []
            std_res = export_and_launch_in_reaper(
                win,
                custom_reaper_path=str(custom_linux_bin),
                popen_fn=lambda cmd, **kw: captured_cmds.append((cmd, kw)),
                platform_name="linux",
            )
            assert std_res["ok"] is True, f"Standard View Open in REAPER failed: {std_res}"
            std_rpp_path = std_res["rpp_path"]
            assert std_rpp_path == resolve_companion_rpp_path(project_file=win.project_file)
            assert std_rpp_path.is_file(), "Standard View companion .rpp was not written"
            std_rpp_txt = std_rpp_path.read_text(encoding="utf-8")
            assert "[RTVS_CLIP_ID:story_1]" in std_rpp_txt, "Standard View .rpp missing rtvs_clip_id for story 1"
            assert "[RTVS_CLIP_ID:story_2]" in std_rpp_txt, "Standard View .rpp missing rtvs_clip_id for story 2"
            assert extract_rtvs_clip_id_from_notes("|[RTVS_CLIP_ID:story_1]\nMayor Bradley:") == "story_1"
            assert str(std_audio.resolve()).replace("\\", "/") in std_rpp_txt, "Standard View companion .rpp missing absolute media path"
            assert len(captured_cmds) == 1 and captured_cmds[0][0] == [str(custom_linux_bin), str(std_rpp_path)]

            # 6d. Story Builder one-click export + launch with embedded rtvs_clip_id per AssemblyClip
            sb_proj = AssemblyProject(title="Morning Feature")
            clip_a = AssemblyClip(
                clip_type="audio",
                source_audio=str(std_audio),
                source_audio_abs=str(std_audio),
                start=10.0,
                end=25.0,
                speaker="Mayor Bradley",
                text="Transit funding expands light rail.",
            )
            sb_proj.clips.append(clip_a)

            class _MockSBWorkspace:
                project = sb_proj
                _project = sb_proj
                _project_base_dir = tmp_root

            class _MockSBMainWindow:
                project_type = "assembly"
                project_file = str(tmp_root / "morning_feature.rtvs")
                settings_store = None
                story_builder_workspace = _MockSBWorkspace()

            sb_res = export_and_launch_in_reaper(
                _MockSBMainWindow(),
                custom_reaper_path=str(custom_linux_bin),
                popen_fn=lambda cmd, **kw: captured_cmds.append((cmd, kw)),
                platform_name="linux",
            )
            assert sb_res["ok"] is True, f"Story Builder Open in REAPER failed: {sb_res}"
            sb_rpp_txt = sb_res["rpp_path"].read_text(encoding="utf-8")
            assert f"[RTVS_CLIP_ID:{clip_a.id}]" in sb_rpp_txt, "Story Builder .rpp missing clip rtvs_clip_id"
            assert "RTVS_PROJECT: Morning Feature" in sb_rpp_txt
            assert "Mayor Bradley: Transit funding expands light rail." in sb_rpp_txt
            assert len(captured_cmds) == 2

            # 6d-2. Unsaved Story Builder project resolves companion .rpp into source project / source media folder (not Temp)
            src_media_dir = tmp_root / "media_folder"
            src_proj_dir = tmp_root / "source_project_folder"
            src_media_dir.mkdir(parents=True, exist_ok=True)
            src_proj_dir.mkdir(parents=True, exist_ok=True)
            unsaved_audio = src_media_dir / "PBJ.mp3"
            unsaved_audio.write_bytes(b"ID3")
            unsaved_proj_with_media = AssemblyProject(
                title="PBJ",
                clips=[
                    AssemblyClip(
                        clip_type="audio",
                        source_audio=str(unsaved_audio),
                        source_audio_abs=str(unsaved_audio),
                        start=0.0,
                        end=12.0,
                        speaker="Speaker 1",
                        text="Lead clip.",
                    )
                ],
            )
            assert infer_assembly_fallback_dir(unsaved_proj_with_media, base_dir=None) == src_media_dir

            class _MockUnsavedSBWorkspace:
                project = unsaved_proj_with_media
                _project = unsaved_proj_with_media
                _project_base_dir = None

            class _MockUnsavedSBMainWindow:
                project_type = "assembly"
                project_file = None
                settings_store = None
                story_builder_workspace = _MockUnsavedSBWorkspace()

            unsaved_res = export_and_launch_in_reaper(
                _MockUnsavedSBMainWindow(),
                custom_reaper_path=str(custom_linux_bin),
                launch=False,
            )
            assert unsaved_res["ok"] is True, f"Unsaved Story Builder REAPER export failed: {unsaved_res}"
            assert unsaved_res["rpp_path"].parent == src_media_dir, (
                f"Expected unsaved Story Builder .rpp in source media dir {src_media_dir}, got {unsaved_res['rpp_path']}"
            )
            assert unsaved_res["rpp_path"].name == "PBJ_reaper.rpp"

            # Source .rtvs project directory takes precedence over source media directory when both exist
            unsaved_proj_with_rtvs = AssemblyProject(
                title="PBJ",
                clips=[
                    AssemblyClip(
                        clip_type="audio",
                        source_audio=str(unsaved_audio),
                        source_audio_abs=str(unsaved_audio),
                        source_project=str(src_proj_dir / "PBJ.rtvs"),
                        source_project_abs=str(src_proj_dir / "PBJ.rtvs"),
                        start=0.0,
                        end=12.0,
                    )
                ],
            )
            assert infer_assembly_fallback_dir(unsaved_proj_with_rtvs, base_dir=None) == src_proj_dir

            # 6e. Graceful error when REAPER is not installed
            missing_res = export_and_launch_in_reaper(
                _MockSBMainWindow(),
                custom_reaper_path="",
                popen_fn=lambda cmd, **kw: None,
                platform_name="linux",
                env={},
                which_fn=lambda _name: None,
                home_dir=tmp_root / "empty_home",
            )
            # Only assert reaper_not_found if no system /usr/bin/reaper exists on host
            if not any(Path(p).is_file() for p in ("/usr/local/bin/reaper", "/usr/bin/reaper", "/opt/REAPER/reaper")):
                assert missing_res["ok"] is False and missing_res["error"] == "reaper_not_found"
                assert missing_res["rpp_path"] is not None and missing_res["rpp_path"].is_file()

        item.status = "PASS"
        item.message = "REAPER companion cues, one-click Open in REAPER export/launch, clip IDs, and script installer verified"
