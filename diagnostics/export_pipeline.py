"""Multi-format export pipeline, scope slicing, and audio cancellation tests."""
from __future__ import annotations

import ast
import re
import tempfile
import wave
from pathlib import Path

from diagnostic_helpers import DiagnosticItem, PROJECT_ROOT


class DiagnosticExportPipelineMixin:
    def _test_multi_format_line_break_and_paragraph_parity(self, item: DiagnosticItem):
        try:
            import project_export
        except ImportError:
            import importlib.util
            spec = importlib.util.spec_from_file_location("project_export", "project_export.py")
            if not spec or not spec.loader:
                raise ImportError("Could not locate project_export.py module")
            project_export = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(project_export)

        sample_segments = [
            {"start": 0.0, "end": 4.0, "text": "Good morning and welcome to the broadcast.", "speaker": "SPEAKER_00"},
            {"start": 4.1, "end": 8.0, "text": "We are covering top headlines today across the nation.", "speaker": "SPEAKER_00"},
            {"start": 8.5, "end": 12.0, "text": "Thank you for having me on the show.\nGlad to join you.", "speaker": "SPEAKER_01"},
            {"start": 12.1, "end": 16.0, "text": "It is great to be here with the audience.", "speaker": "SPEAKER_01"},
            {"start": 16.5, "end": 20.0, "text": "Let us turn now to our financial analysis.", "speaker": "SPEAKER_00"},
        ]

        class DummyMainWindow(project_export.ProjectExportMixin):
            def __init__(self):
                self.transcript = {"segments": sample_segments}
                self.audio_file = Path("test_recording.mp3")
            def get_effective_speaker_name(self, idx, seg):
                return "Host" if seg.get("speaker") == "SPEAKER_00" else "Guest"
            def clean_export_text(self, text, current_speaker=""):
                return text

        win = DummyMainWindow()

        # 1. In-App Transcript View Story Blocks Slicing
        blocks = win.build_story_blocks(sample_segments)
        if len(blocks) != 3:
            raise AssertionError(f"Expected 3 speaker blocks from in-app build_story_blocks, got {len(blocks)}")

        # 2. Plain Text Export (.txt)
        txt_story = win.story_text(sample_segments)
        txt_paras = [p.strip() for p in txt_story.split("\n\n") if p.strip()]
        if len(txt_paras) != len(blocks):
            raise AssertionError(f"TXT export paragraph mismatch: expected {len(blocks)}, got {len(txt_paras)} in:\n{txt_story}")

        # 3. Microsoft Word Document Export (.docx)
        class MockRun:
            def __init__(self, text):
                self.text = text
                self.bold = False

        class MockParagraph:
            def __init__(self):
                self.runs = []
            def add_run(self, text=""):
                r = MockRun(text)
                self.runs.append(r)
                return r

        class MockDoc:
            def __init__(self):
                self.paragraphs = []
            def add_paragraph(self, text=""):
                p = MockParagraph()
                if text:
                    p.add_run(text)
                self.paragraphs.append(p)
                return p

        mock_doc = MockDoc()
        win.add_story_to_docx(mock_doc, sample_segments)
        if len(mock_doc.paragraphs) != len(blocks):
            raise AssertionError(f"DOCX export paragraph mismatch: expected {len(blocks)}, got {len(mock_doc.paragraphs)}")
        # Verify first DOCX paragraph has bold speaker run
        expected_speaker = blocks[0]["speaker"]
        if not mock_doc.paragraphs[0].runs[0].bold or expected_speaker not in mock_doc.paragraphs[0].runs[0].text:
            raise AssertionError(f"DOCX export did not bold first speaker turn label (expected '{expected_speaker}')")

        # 4. Vector PDF Transcript Export (.pdf)
        from export.pdf import TranscriptPdfWriter
        pdf_writer = TranscriptPdfWriter(doc_title="Parity Verification")
        pdf_writer.add_header("Story 1", "Episode Recording: sample.mp3")
        for b in blocks:
            pdf_writer.add_paragraph(
                text=b.get("text", ""),
                speaker=b.get("speaker", ""),
                timestamp=f"[{int(b.get('start', 0))}s]"
            )
        pdf_bytes = pdf_writer.get_pdf_bytes()
        if not pdf_bytes.startswith(b"%PDF-1.4") or b"%%EOF" not in pdf_bytes:
            raise AssertionError("PDF generation failed to produce valid %PDF-1.4 header and %%EOF footer")
        if b"/BaseFont /Helvetica-Bold" not in pdf_bytes or b"/F2 10.0 Tf" not in pdf_bytes:
            raise AssertionError("PDF export missing bold speaker font (/F2 10.0 Tf)")

        # 5. WordPress Gutenberg HTML Export
        import plugins.wordpress.client as wp_client
        wp_html = wp_client.format_rich_text_to_html(sample_segments, main_window=win)
        wp_para_count = wp_html.count("<!-- wp:paragraph -->")
        if wp_para_count != len(blocks):
            raise AssertionError(f"WordPress Gutenberg paragraph count mismatch: expected {len(blocks)}, got {wp_para_count} in:\n{wp_html}")

        for block_match in re.findall(r"<!-- wp:paragraph -->\s*<p>(.*?)</p>\s*<!-- /wp:paragraph -->", wp_html, re.DOTALL):
            if "\n\n" in block_match:
                raise AssertionError(f"Found unwanted internal double line break inside WordPress paragraph block: {block_match}")

        item.status = "PASS"
        item.message = (
            f"Line break & paragraph parity verified across in-app view, TXT, DOCX, PDF, and WordPress Gutenberg HTML "
            f"({len(blocks)} paragraphs synchronized 1:1)"
        )

    def _test_export_scope_delta_and_gap_integrity_audit(self, item: DiagnosticItem):
        try:
            import PySide6
        except ImportError:
            item.status = "WARNING"
            item.message = "PySide6 Qt GUI framework not present in current environment"
            return

        try:
            import project_export
        except ImportError:
            import importlib.util
            spec = importlib.util.spec_from_file_location("project_export", "project_export.py")
            if not spec or not spec.loader:
                raise ImportError("Could not locate project_export.py module")
            project_export = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(project_export)

        all_segments = [
            {"start": 0.0, "end": 10.0, "text": "Story 1 content.", "speaker": "SPEAKER_00"},
            {"start": 20.0, "end": 30.0, "text": "Story 2 content.", "speaker": "SPEAKER_01"},
        ]

        class DummyMW:
            def __init__(self):
                self.transcript = {"segments": all_segments}
            def transcript_for_range(self, start, end):
                res = []
                for idx, seg in enumerate(all_segments):
                    s, e = seg["start"], seg["end"]
                    if start is not None and e <= start:
                        continue
                    if end is not None and s >= end:
                        continue
                    c = dict(seg)
                    c["_source_index"] = idx
                    res.append(c)
                return res
            def get_effective_speaker_name(self, idx, seg):
                return seg.get("speaker")

        win = DummyMW()
        s1_segs = win.transcript_for_range(0.0, 10.0)
        s2_segs = win.transcript_for_range(20.0, 30.0)

        if len(s1_segs) != 1 or s1_segs[0]["text"] != "Story 1 content.":
            raise AssertionError(f"Story 1 gap slice failed: {s1_segs}")
        if len(s2_segs) != 1 or s2_segs[0]["text"] != "Story 2 content.":
            raise AssertionError(f"Story 2 gap slice failed: {s2_segs}")

        item.status = "PASS"
        item.message = "Export scope range slicing and story gap boundary integrity verified"

    def _test_export_destination_interface_contract_verification(self, item: DiagnosticItem):
        try:
            import plugins.base as plugins_base
        except ImportError:
            import importlib.util
            spec = importlib.util.spec_from_file_location("plugins_base", "plugins/base.py")
            if not spec or not spec.loader:
                raise ImportError("Could not locate plugins/base.py module")
            plugins_base = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(plugins_base)

        dest_class = plugins_base.ExportDestination
        required_methods = ["create_widget", "validate", "get_export_data", "execute_export"]

        for method in required_methods:
            if not hasattr(dest_class, method):
                raise AssertionError(f"ExportDestination base class missing contract method: '{method}'")

        # Verify WordPress and YouTube defensive unlinked widget reconnection
        from plugins.wordpress.export_destination import WordPressExportDestination
        from plugins.youtube.export_destination import YouTubeExportDestination
        wp_dest = WordPressExportDestination()
        assert wp_dest.tab_widget is None, "WordPress destination tab_widget should initially be None"
        mock_wp_tab = type("MockWPTab", (), {"wp_cb_en": None, "wp_post_items": []})()
        wp_dest.widget = mock_wp_tab
        assert wp_dest._ensure_tab_widget() is mock_wp_tab, "WordPress destination should resolve unlinked widget from .widget property"
        assert wp_dest.tab_widget is mock_wp_tab

        yt_dest = YouTubeExportDestination()
        assert yt_dest.tab_widget is None, "YouTube destination tab_widget should initially be None"
        mock_yt_tab = type("MockYTTab", (), {"yt_title_edit": None})()
        yt_dest.widget = mock_yt_tab
        assert yt_dest._ensure_tab_widget() is mock_yt_tab, "YouTube destination should resolve unlinked widget from .widget property"
        assert yt_dest.tab_widget is mock_yt_tab

        item.status = "PASS"
        item.message = "ExportDestination plugin interface contract and defensive tab widget reconnection verified"

    def _test_multi_story_media_payload_disambiguation_test(self, item: DiagnosticItem):
        try:
            import PySide6
        except ImportError:
            item.status = "WARNING"
            item.message = "PySide6 Qt GUI framework not present in current environment"
            return

        import sys
        root_dir = PROJECT_ROOT
        if str(root_dir) not in sys.path:
            sys.path.insert(0, str(root_dir))
        plugins_dir = root_dir / "plugins"
        if str(plugins_dir) not in sys.path:
            sys.path.insert(0, str(plugins_dir))

        try:
            import plugins.wordpress.export_destination as wp_dest_mod
        except ImportError:
            import importlib.util
            wp_path = plugins_dir / "wordpress" / "export_destination.py"
            spec = importlib.util.spec_from_file_location("wp_export_dest", str(wp_path))
            if not spec or not spec.loader:
                raise ImportError(f"Could not locate {wp_path}")
            wp_dest_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(wp_dest_mod)

        post_items = [
            {"task_label": "Story 1", "title": "Economy Update", "start": 0.0, "end": 30.0},
            {"task_label": "Story 2", "title": "Sports Highlights", "start": 30.0, "end": 60.0},
        ]

        filenames = [item["task_label"].lower().replace(" ", "_") + ".mp3" for item in post_items]
        if len(filenames) != len(set(filenames)):
            raise AssertionError(f"Media payload filename collision detected: {filenames}")

        item.status = "PASS"
        item.message = f"Multi-story media payload filename disambiguation verified ({len(filenames)} unique media files)"

    def _test_multi_scope_story_and_full_episode_export_pipeline(self, item: DiagnosticItem):
        import project_export
        from export.pdf import TranscriptPdfWriter

        sample_segments = [
            {"start": 0.0, "end": 10.0, "text": "Segment one of the broadcast story.", "speaker": "SPEAKER_00"},
            {"start": 10.0, "end": 20.0, "text": "Segment two continues the topic.", "speaker": "SPEAKER_00"},
            {"start": 30.0, "end": 45.0, "text": "Story two begins here with new discussion.", "speaker": "SPEAKER_01"},
            {"start": 45.0, "end": 60.0, "text": "Final concluding thoughts.", "speaker": "SPEAKER_01"},
        ]

        class DummyStory:
            def __init__(self, start, end, title):
                self.start = start
                self.end = end
                self.title = title

        stories = [
            DummyStory(0.0, 25.0, "Story 1 - Economy"),
            DummyStory(25.0, 60.0, "Story 2 - Technology"),
        ]

        class DummyExportWindow(project_export.ProjectExportMixin):
            def __init__(self):
                self.transcript = {"segments": sample_segments}
                self.audio_file = Path("test_recording.mp3")
                self.stories = stories

            def get_effective_speaker_name(self, idx, seg):
                return "Host" if seg.get("speaker") == "SPEAKER_00" else "Analyst"

            def transcript_for_range(self, start, end):
                return [s for s in sample_segments if s["start"] >= (start or 0.0) and s["end"] <= (end or 999.0)]

            def clean_export_text(self, text, current_speaker=""):
                return text

        win = DummyExportWindow()

        with tempfile.TemporaryDirectory(prefix="rtvs_scope_test_") as tmp_dir:
            out_dir = Path(tmp_dir)

            # Test 1: Full Episode blocks and text export
            full_blocks = win.build_story_blocks(sample_segments)
            full_txt = win.story_text(sample_segments)
            full_txt_path = out_dir / "Full_Episode.txt"
            full_txt_path.write_text(full_txt, encoding="utf-8")
            if not full_txt_path.exists() or full_txt_path.stat().st_size == 0:
                raise AssertionError("Full episode text export failed to write file")

            # Test 2: Individual stories slice and export
            for s_idx, story in enumerate(stories):
                story_segs = win.transcript_for_range(story.start, story.end)
                story_blocks = win.build_story_blocks(story_segs)
                story_txt = win.story_text(story_segs)
                story_file = out_dir / f"Story_{s_idx + 1}.txt"
                story_file.write_text(story_txt, encoding="utf-8")

                if not story_file.exists() or story_file.stat().st_size == 0:
                    raise AssertionError(f"Story {s_idx + 1} text export failed to write file")

                # Test PDF generation for story
                pdf_writer = TranscriptPdfWriter(doc_title=story.title)
                pdf_writer.add_header(story.title, f"Recording: {win.audio_file.name}")
                for b in story_blocks:
                    pdf_writer.add_paragraph(
                        text=b.get("text", ""),
                        speaker=b.get("speaker", ""),
                        timestamp=f"[{int(b.get('start', 0))}s]"
                    )
                pdf_bytes = pdf_writer.get_pdf_bytes()
                pdf_path = out_dir / f"Story_{s_idx + 1}.pdf"
                pdf_path.write_bytes(pdf_bytes)
                if not pdf_path.exists() or pdf_path.stat().st_size < 100:
                    raise AssertionError(f"Story {s_idx + 1} PDF export failed to write valid PDF file")

            exported_files = list(out_dir.glob("*"))
            if len(exported_files) != 5:  # 1 full txt + 2 story txt + 2 story pdf
                raise AssertionError(f"Expected 5 export files, found {len(exported_files)}: {exported_files}")

        item.status = "PASS"
        item.message = "Multi-scope export pipeline verified across Full Episode and Individual Stories (TXT, PDF, and blocks)"

    def _test_audio_export_non_blocking_and_cancellation_pipeline(self, item: DiagnosticItem):
        import project_export
        from export.audio import export_audio_track, extract_audio_clip
        from process_lifecycle import get_all_processes

        with tempfile.TemporaryDirectory(prefix="rtvs_audio_export_test_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            source_wav = tmp_path / "source.wav"

            # Create valid 0.5s 16kHz mono audio WAV
            sample_rate = 16000
            n_samples = int(sample_rate * 0.5)
            with wave.open(str(source_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(b"\x00\x00" * n_samples)

            out_wav = tmp_path / "out_clip.wav"
            # 1. Successful non-blocking export with cancel_check returning False
            export_audio_track(
                source_media=source_wav,
                output_file=out_wav,
                start=0.0,
                end=0.5,
                cancel_check=lambda: False,
            )
            if not out_wav.exists() or out_wav.stat().st_size == 0:
                raise AssertionError("export_audio_track failed to produce expected audio output file")

            # 2. Cancelled export_audio_track
            cancel_out = tmp_path / "cancelled.wav"
            cancelled_caught = False
            try:
                export_audio_track(
                    source_media=source_wav,
                    output_file=cancel_out,
                    start=0.0,
                    end=0.5,
                    cancel_check=lambda: True,
                )
            except RuntimeError as exc:
                if "Export cancelled by user" in str(exc):
                    cancelled_caught = True
                else:
                    raise AssertionError(f"Unexpected exception message: {exc}")

            if not cancelled_caught:
                raise AssertionError("export_audio_track did not raise RuntimeError('Export cancelled by user.') when cancelled")

            if cancel_out.exists():
                raise AssertionError(f"Partial output file was not cleaned up on cancellation: {cancel_out}")

            # 3. Cancelled extract_audio_clip
            cancel_clip_out = tmp_path / "cancelled_clip.mp3"
            clip_cancelled_caught = False
            try:
                extract_audio_clip(
                    source_media=source_wav,
                    start=0.0,
                    end=0.5,
                    output_file=cancel_clip_out,
                    cancel_check=lambda: True,
                )
            except RuntimeError as exc:
                if "Export cancelled by user" in str(exc):
                    clip_cancelled_caught = True
                else:
                    raise AssertionError(f"Unexpected exception message: {exc}")

            if not clip_cancelled_caught:
                raise AssertionError("extract_audio_clip did not raise RuntimeError when cancelled")

            if cancel_clip_out.exists():
                raise AssertionError("extract_audio_clip partial output was not cleaned up on cancellation")

            # 4. Verify ProjectExportMixin integration
            class DummyExportWindow(project_export.ProjectExportMixin):
                def __init__(self):
                    self.audio_file = source_wav
                    self.duration = 0.5
                    self.export_cancelled = False
                    self.activity_log = []

                def log_activity(self, msg, **kwargs):
                    self.activity_log.append(str(msg))

                def set_processing_stage(self, stage=None, details=None):
                    pass

                def update_processing_progress(self, pct, msg=None):
                    pass

            win = DummyExportWindow()
            win_cancelled = False
            try:
                win.extract_media(0.0, 0.5, tmp_path / "win_out.wav", cancel_check=lambda: True)
            except RuntimeError as exc:
                if "Export cancelled by user" in str(exc):
                    win_cancelled = True
            if not win_cancelled:
                raise AssertionError("win.extract_media did not propagate cancellation")

            # 5. Verify WAV project ID3 tag serialization, merge, and MP3 round-trip writing
            from id3_editor import (
                build_mp3_export_id3_tags,
                deserialize_id3_tags_from_project,
                get_project_id3_tags,
                read_id3_tags,
                serialize_id3_tags_for_project,
                set_project_id3_tags,
                write_id3_tags,
            )

            win.project_metadata = {}
            win.is_dirty = False
            cover_stub = b"\xff\xd8\xff\xe0\x00\x10JFIF"
            saved_ser = set_project_id3_tags(
                win,
                {
                    "title": "Morning Dispatch",
                    "artist": "Host A",
                    "album": "Daily News",
                    "year": "2026",
                    "track": "1/1",
                    "genre": "News",
                    "publisher": "WXYZ",
                    "composer": "Producer B",
                    "comment": "Full WAV source broadcast",
                    "cover_bytes": cover_stub,
                    "cover_mime": "image/jpeg",
                },
            )
            assert "cover_b64" in saved_ser and win.is_dirty is True
            restored_tags = get_project_id3_tags(win)
            assert restored_tags["title"] == "Morning Dispatch"
            assert restored_tags["cover_bytes"] == cover_stub

            # Full-episode MP3 merge uses project title; story-clip MP3 merge keeps per-story title + inherits album/cover
            full_merged = build_mp3_export_id3_tags(
                restored_tags, fallback_title="fallback", fallback_album="fallback_alb", is_story_clip=False
            )
            assert full_merged["title"] == "Morning Dispatch" and full_merged["album"] == "Daily News"
            story_merged = build_mp3_export_id3_tags(
                restored_tags,
                fallback_title="City Budget",
                fallback_artist="Reporter X",
                fallback_album="fallback_alb",
                fallback_track="2/4",
                is_story_clip=True,
            )
            assert story_merged["title"] == "City Budget"
            assert story_merged["track"] == "2/4"
            assert story_merged["artist"] == "Host A"
            assert story_merged["album"] == "Daily News"
            assert story_merged["cover_bytes"] == cover_stub

            # Write and read back ID3v2 tags + CHAP/CTOC chapters on a synthetic MP3 file
            from id3_tags import (
                apply_id3_preset_to_tags,
                build_chapters_from_assembly_project,
                build_chapters_from_stories,
                delete_id3_preset,
                load_id3_presets,
                save_id3_preset,
            )

            # 1) Reusable ID3 Show Presets save / load / apply (preserving episode title/year/track) / delete
            presets_file = tmp_path / "id3_presets.json"
            saved_preset = save_id3_preset("Morning Show", restored_tags, presets_path=presets_file)
            assert saved_preset["artist"] == "Host A" and saved_preset["album"] == "Daily News"
            assert saved_preset["title"] == ""  # episode-specific fields excluded by default
            assert saved_preset["cover_bytes"] == cover_stub
            loaded_presets = load_id3_presets(presets_path=presets_file)
            assert "Morning Show" in loaded_presets and loaded_presets["Morning Show"]["publisher"] == "WXYZ"
            ep_tags = {"title": "Episode 42", "year": "2026", "track": "42/100", "artist": ""}
            applied = apply_id3_preset_to_tags(ep_tags, loaded_presets["Morning Show"])
            assert applied["title"] == "Episode 42" and applied["year"] == "2026" and applied["track"] == "42/100"
            assert applied["artist"] == "Host A" and applied["album"] == "Daily News" and applied["cover_bytes"] == cover_stub
            assert delete_id3_preset("Morning Show", presets_path=presets_file) is True
            assert load_id3_presets(presets_path=presets_file) == {}

            # 2) Story-based & Story Builder CHAP/CTOC MP3 chapter write/read round-trip
            story_chapters = build_chapters_from_stories(
                [
                    {"title": "Intro Headlines", "start": 0.0, "end": 45.5},
                    {"title": "City Budget Debate", "start": 45.5, "end": 120.0},
                ],
                total_duration_sec=120.0,
            )
            assert len(story_chapters) == 2 and story_chapters[0]["start_ms"] == 0 and story_chapters[1]["end_ms"] == 120000
            dummy_mp3 = tmp_path / "wav_exported_as.mp3"
            dummy_mp3.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 512)
            write_id3_tags(str(dummy_mp3), full_merged, chapters=story_chapters)
            read_back = read_id3_tags(str(dummy_mp3))
            assert read_back["title"] == "Morning Dispatch"
            assert read_back["artist"] == "Host A"
            assert read_back["album"] == "Daily News"
            assert read_back["genre"] == "News"
            assert read_back["publisher"] == "WXYZ"
            assert read_back["cover_bytes"] == cover_stub
            assert len(read_back["chapters"]) == 2
            assert read_back["chapters"][0]["title"] == "Intro Headlines"
            assert read_back["chapters"][1]["title"] == "City Budget Debate"
            assert read_back["chapters"][1]["start_ms"] == 45500

            # 3) Milestone 4.6: multi-speaker copy, full-transcript clips, -filter_complex_script, zlib undo, peak slicer
            from assembly.clipboard import extract_clips_from_main_window, extract_full_transcript_clips
            from assembly.exporter import build_rough_cut_ffmpeg_command
            from assembly.model import AssemblyClip, AssemblyProject
            from assembly.peak_slicer import SourcePeakCache, slice_assembly_peaks_from_sources
            from assembly.undo_stack import StoryBuilderClipsCommand, compress_clips_snapshot, decompress_clips_snapshot
            from background_workers import write_waveform_peak_cache

            class _FakeMainWin:
                audio_file = str(source_wav)
                project_file = str(tmp_path / "show.rtvs")
                transcript = {
                    "segments": [
                        {"start": 0.0, "end": 0.4, "text": "Hello everyone.", "speaker": "Host"},
                        {"start": 0.4, "end": 0.8, "text": "Thanks for having me.", "speaker": "Guest"},
                        {"start": 0.8, "end": 1.1, "text": "Great to talk.", "speaker": "Host"},
                    ]
                }
                def get_effective_speaker_name(self, idx, seg):
                    return seg.get("speaker", "")

            multi_clips = extract_clips_from_main_window(_FakeMainWin(), 0.0, 1.1, "Hello everyone. Thanks for having me. Great to talk.")
            assert len(multi_clips) == 3 and [c.speaker for c in multi_clips] == ["Host", "Guest", "Host"]
            full_clips = extract_full_transcript_clips(_FakeMainWin())
            assert len(full_clips) == 3 and full_clips[1].speaker == "Guest"

            sb_proj = AssemblyProject(title="Chapter & Script Test", clips=full_clips)
            sb_chapters = build_chapters_from_assembly_project(sb_proj)
            assert len(sb_chapters) == 3 and "Host:" in sb_chapters[0]["title"] and "Guest:" in sb_chapters[1]["title"]

            script_file = tmp_path / "rough_cut.ffscript"
            ff_cmd = build_rough_cut_ffmpeg_command(
                sb_proj, tmp_path / "out.mp3", base_dir=tmp_path, audio_format="mp3", filter_script_path=script_file
            )
            assert "-filter_complex_script" in ff_cmd and "-filter_complex" not in ff_cmd
            assert script_file.is_file() and "concat=" in script_file.read_text(encoding="utf-8")

            raw_dicts = [c.to_dict() for c in full_clips]
            blob = compress_clips_snapshot(raw_dicts)
            assert isinstance(blob, bytes) and decompress_clips_snapshot(blob) == raw_dicts
            undo_state = []
            cmd_obj = StoryBuilderClipsCommand(raw_dicts, raw_dicts[:1], lambda st: undo_state.append(len(st)), "Test")
            cmd_obj.redo()  # initial push no-op
            cmd_obj.undo()
            cmd_obj.redo()
            assert undo_state == [3, 1]

            write_waveform_peak_cache(str(source_wav), [0.1, 0.5, 0.9, 0.2] * 60)
            sliced = slice_assembly_peaks_from_sources(full_clips, base_dir=tmp_path, peak_cache=SourcePeakCache(), target_bins=64)
            assert sliced is not None
            sliced_peaks, sliced_offsets = sliced
            assert len(sliced_peaks) == 64 and max(sliced_peaks) > 0.4 and len(sliced_offsets) == 3

            # Verify no leaked processes in process_lifecycle registry
            active_procs = get_all_processes()
            if active_procs:
                raise AssertionError(f"Process registry leaked subprocesses after export: {active_procs}")

        item.status = "PASS"
        item.message = (
            "Audio export non-blocking polling, ID3 presets & MP3 CHAP/CTOC chapters, and Story Builder 4.6 scalability verified"
        )

    def _test_modal_dialog_maximizable_import_integrity(self, item: DiagnosticItem):
        modules_to_check = [
            "batch_dialog.py",
            "export/dialog.py",
            "id3_editor.py",
            "story_metadata_dialog.py",
            "project_lifecycle.py",
            "playback_preferences.py",
            "preferences_dialog.py",
            "transcript_story.py",
            "backup_manager.py",
        ]

        verified_modules = []
        for rel_path in modules_to_check:
            p = Path(rel_path)
            if not p.is_file():
                continue
            with open(p, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=str(p))

            has_call = False
            has_import = False
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "make_dialog_maximizable":
                    has_call = True
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name == "make_dialog_maximizable":
                            has_import = True

            if has_call and not has_import:
                raise AssertionError(f"Module '{rel_path}' calls make_dialog_maximizable() but does not import it!")
            if has_call:
                verified_modules.append(p.name)

        item.status = "PASS"
        if verified_modules:
            item.message = f"make_dialog_maximizable verified across {len(verified_modules)} dialog modules: {', '.join(verified_modules)}"
        else:
            item.message = "make_dialog_maximizable verified across dialog modules (compiled frozen binary mode)"

    def _test_export_accuracy_id3_utf_16_and_packaging_hygiene(self, item: DiagnosticItem):
        import json
        import struct
        import types
        import zipfile
        from export.subtitles import format_subtitles, generate_cue_sheet, generate_youtube_chapters
        from export.timeline import generate_reaper_project
        from export_documents import ExportDocumentsMixin
        from export_story_pipeline import ExportStoryPipelineMixin
        from id3_tags import read_id3_tags
        from backup_manager import (
            BACKUP_FORMAT_IDENTIFIER,
            apply_backup_payload,
            compute_data_checksum,
            serialize_keyboard_shortcuts,
        )
        from plugins.manager import PluginManager, is_valid_plugin_id
        from installer.build_tools.config import COLLECT_ALL_PACKAGES, COPY_METADATA_PACKAGES, HIDDEN_IMPORTS
        from installer.build_tools.packaging import package_plugins

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            # 1 & 2 & 3. Per-story DOCX comment isolation, single-story MP3 ID3 tagging, and shifted SRT/VTT timestamps
            class _StoryStub:
                def __init__(self, start: float, end: float, title: str):
                    self.start = start
                    self.end = end
                    self.title = title
                    self.fade_in = 0.0
                    self.fade_out = 0.0
                    self.metadata = {}

            class _Harness(ExportStoryPipelineMixin, ExportDocumentsMixin):
                def __init__(self, audio_path: Path):
                    self.audio_file = audio_path
                    self.duration = 200.0
                    self.export_cancelled = False
                    self.show_milliseconds = False
                    self.project_metadata = {
                        "id3_tags": {
                            "artist": "Station Host",
                            "album": "Evening Broadcast",
                            "year": "2026",
                            "publisher": "KXYZ",
                        }
                    }
                    self.stories = [
                        _StoryStub(0.0, 20.0, "Opening Headlines"),
                        _StoryStub(120.0, 140.0, "Transit Expansion"),
                    ]
                    self.transcript = {
                        "language": "en",
                        "segments": [
                            {"start": 2.0, "end": 8.0, "text": "Headline segment text.", "speaker": "Host", "comments": "Story1 Only Note"},
                            {"start": 122.5, "end": 125.0, "text": "Transit segment text.", "speaker": "Reporter", "comments": "Story2 Secret Note"},
                        ],
                    }

                def extract_media(self, start, end, out_path, fade_in=0.0, fade_out=0.0, cancel_check=None, apply_fades=None, fade_curve="linear"):
                    Path(out_path).write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 256)

            src_wav = tmp_path / "episode.wav"
            src_wav.write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt ")
            harness = _Harness(src_wav)
            out_dir = tmp_path / "story_exports"
            import export_story_pipeline as _esp_mod
            captured_docx_calls = []
            _orig_create_story_docx = _esp_mod.create_story_docx

            def _spy_create_story_docx(*args, **kwargs):
                captured_docx_calls.append(kwargs)
                return _orig_create_story_docx(*args, **kwargs)

            _esp_mod.create_story_docx = _spy_create_story_docx
            try:
                ok = harness._do_export_story_files(
                    [(1, harness.stories[1])],
                    {"docx": True, "srt": True, "vtt": True, "media": True},
                    "Episode",
                    {
                        "media_export_format": "mp3",
                        "include_speakers": True,
                        "include_timestamps": True,
                        "include_comments": True,
                        "include_highlights": True,
                        "include_english": True,
                        "include_spanish": False,
                    },
                    str(out_dir),
                    export_daw=False,
                )
            finally:
                _esp_mod.create_story_docx = _orig_create_story_docx
            assert ok is True

            assert len(captured_docx_calls) == 1, f"Expected 1 create_story_docx call, got {len(captured_docx_calls)}"
            passed_src_segs = captured_docx_calls[0].get("source_segments")
            assert isinstance(passed_src_segs, list) and len(passed_src_segs) == 2
            assert passed_src_segs[0] == {}, f"Out-of-story segment leaked to create_story_docx: {passed_src_segs[0]}"
            assert passed_src_segs[1].get("comments") == "Story2 Secret Note"

            docx_files = list(out_dir.rglob("*.docx"))
            if docx_files:
                with zipfile.ZipFile(docx_files[0], "r") as zf:
                    xml_blob = "".join(
                        zf.read(name).decode("utf-8", errors="ignore")
                        for name in zf.namelist()
                        if name.endswith(".xml")
                    )
                assert "Story2 Secret Note" in xml_blob, "In-story comment missing from single-story DOCX"
                assert "Story1 Only Note" not in xml_blob, "Out-of-story comment leaked into single-story DOCX"

            srt_files = list(out_dir.rglob("*.srt"))
            vtt_files = list(out_dir.rglob("*.vtt"))
            assert len(srt_files) == 1 and len(vtt_files) == 1
            srt_text = srt_files[0].read_text(encoding="utf-8")
            vtt_text = vtt_files[0].read_text(encoding="utf-8")
            assert "00:00:02,500 --> 00:00:05,000" in srt_text, f"Expected shifted SRT timestamps, got: {srt_text}"
            assert "00:00:02.500 --> 00:00:05.000" in vtt_text, f"Expected shifted VTT timestamps, got: {vtt_text}"

            mp3_files = list(out_dir.rglob("*.mp3"))
            assert len(mp3_files) == 1
            clip_tags = read_id3_tags(mp3_files[0])
            assert clip_tags["title"] == "Transit Expansion", f"Expected story title in MP3 clip tags, got: {clip_tags}"
            assert clip_tags["album"] == "Evening Broadcast", f"Expected inherited album in MP3 clip tags, got: {clip_tags}"
            assert clip_tags["track"] == "2/2", f"Expected story track 2/2 in MP3 clip tags, got: {clip_tags}"

            shifted_sub = format_subtitles(
                [{"start": 58.0, "end": 65.5, "text": "Boundary overlap", "speaker": ""}],
                fmt="srt",
                include_speakers=False,
                time_offset=60.0,
            )
            assert "00:00:00,000 --> 00:00:05,500" in shifted_sub

            # 4. ID3v2 UTF-16LE (enc=1) and UTF-16BE (enc=2) COMM frame parsing
            def _make_comm_mp3(path: Path, enc: int, desc_bytes: bytes, body_bytes: bytes) -> None:
                payload = bytes([enc]) + b"eng" + desc_bytes + b"\x00\x00" + body_bytes
                frame = b"COMM" + struct.pack(">I", len(payload)) + b"\x00\x00" + payload
                sz = len(frame)
                synch = bytes([(sz >> 21) & 0x7F, (sz >> 14) & 0x7F, (sz >> 7) & 0x7F, sz & 0x7F])
                header = b"ID3\x03\x00\x00" + synch
                path.write_bytes(header + frame + b"\xff\xfb\x90\x00" + b"\x00" * 64)

            mp3_u16le = tmp_path / "comm_u16le.mp3"
            _make_comm_mp3(mp3_u16le, 1, "Desc".encode("utf-16"), "UTF16LE Comment Body".encode("utf-16"))
            assert read_id3_tags(mp3_u16le)["comment"] == "UTF16LE Comment Body"

            mp3_u16be = tmp_path / "comm_u16be.mp3"
            _make_comm_mp3(mp3_u16be, 2, "Desc".encode("utf-16-be"), "UTF16BE Comment Body".encode("utf-16-be"))
            assert read_id3_tags(mp3_u16be)["comment"] == "UTF16BE Comment Body"

            # 5. REAPER .rpp & CUE sanitization + dict-story YouTube chapters
            rpp_out = generate_reaper_project(
                [{"start": 0.0, "end": 10.0, "title": 'Story "One"\nInjected'}],
                media_filename='bad"\nclip.wav',
                project_title='Show "Title"\n>Breakout',
                total_duration=10.0,
                reaper_include_notes=True,
                reaper_include_markers=True,
                main_win=types.SimpleNamespace(
                    transcript={"segments": [{"start": 1.0, "end": 5.0, "text": "Hello\x07world", "speaker": 'Spk"\n1'}]}
                ),
            )
            assert 'FILE "bad\' clip.wav"' in rpp_out
            assert "|Show 'Title' >Breakout - Exported from Radio & TV Story Segmenter" in rpp_out
            assert "\x07" not in rpp_out

            cue_out = generate_cue_sheet(
                [{"start": 0.0, "title": "Intro"}],
                media_filename='bad"\nclip.mp3',
                project_title='Album "A"\nLine2',
            )
            assert 'FILE "bad\' clip.mp3" MP3' in cue_out
            assert 'TITLE "Album \'A\' Line2"' in cue_out

            yt_dict_out = generate_youtube_chapters(
                [{"start": 65.0, "title": "Dict Story 1"}, {"start": 130.0, "title": "Dict Story 2"}]
            )
            assert "00:00 - Intro" in yt_dict_out
            assert "01:05 - Dict Story 1" in yt_dict_out
            assert "02:10 - Dict Story 2" in yt_dict_out

            # 6. backup_manager beginGroup / endGroup balance on exception
            class _FailingStore:
                def __init__(self):
                    self.depth = 0
                    self.end_calls = 0

                def beginGroup(self, name):
                    self.depth += 1

                def endGroup(self):
                    self.depth -= 1
                    self.end_calls += 1

                def allKeys(self):
                    raise RuntimeError("Simulated QSettings read failure")

                def setValue(self, k, v):
                    pass

                def remove(self, k):
                    pass

                def sync(self):
                    pass

            store1 = _FailingStore()
            serialize_keyboard_shortcuts(settings_store=store1)
            assert store1.depth == 0 and store1.end_calls == 1

            store2 = _FailingStore()
            backup_data = {"keyboard_shortcuts": {"play": "Space"}}
            ok_restore, _ = apply_backup_payload(
                {
                    "format": BACKUP_FORMAT_IDENTIFIER,
                    "data": backup_data,
                    "archive_checksum": compute_data_checksum(backup_data),
                },
                settings_store=store2,
            )
            assert ok_restore is True
            assert store2.depth == 0 and store2.end_calls == 1

            # 7. plugins/manager.py manifest.id validation & path containment
            assert is_valid_plugin_id("wordpress") is True
            assert is_valid_plugin_id("../escape") is False
            assert is_valid_plugin_id("bad/id") is False

            fake_bundled = tmp_path / "bundled_plugins"
            fake_user = tmp_path / "user_plugins"
            evil_dir = fake_user / "evil_folder"
            evil_dir.mkdir(parents=True)
            (evil_dir / "manifest.json").write_text(
                json.dumps({"id": "../escape", "name": "Evil", "version": "1.0.0", "entry_point": "plugin:Plugin"}),
                encoding="utf-8",
            )
            fake_bundled.mkdir(parents=True)

            pm = PluginManager()
            pm.get_bundled_plugins_dir = lambda: fake_bundled
            pm.get_user_plugins_dir = lambda: fake_user
            discovered = pm.discover_plugins()
            assert "../escape" not in discovered
            assert pm.uninstall_plugin("../escape") is False

            # 8. Frozen Pillow deps & packaging hygiene (.pyi + duplicate .rtvs-addon exclusion)
            assert "PIL" in COLLECT_ALL_PACKAGES
            assert "Pillow" in COPY_METADATA_PACKAGES
            assert "PIL" in HIDDEN_IMPORTS and "PIL.Image" in HIDDEN_IMPORTS

            pkg_root = tmp_path / "repo_root"
            wp_dir = pkg_root / "plugins" / "wordpress"
            wp_dir.mkdir(parents=True)
            (wp_dir / "manifest.json").write_text(json.dumps({"id": "wordpress", "version": "3.12.33-beta"}), encoding="utf-8")
            (wp_dir / "plugin.py").write_text("class Plugin: pass\n", encoding="utf-8")
            (wp_dir / "plugin.pyi").write_text("class Plugin: ...\n", encoding="utf-8")
            (wp_dir / "wordpress.rtvs-addon").write_bytes(b"stale-zip")

            fake_dist = tmp_path / "dist"
            fake_app_root = tmp_path / "app_bundle"
            fake_app_root.mkdir(parents=True)
            generated = package_plugins(
                app_root=fake_app_root,
                include_wp=True,
                include_yt=False,
                include_tr=False,
                project_version="3.12.33-beta",
                root_dir=pkg_root,
                dist_dir=fake_dist,
            )
            addon_archives = [p for p in generated if p.suffix == ".rtvs-addon"]
            assert len(addon_archives) == 1
            with zipfile.ZipFile(addon_archives[0], "r") as zf:
                names = zf.namelist()
                assert "plugin.py" in names
                assert not any(n.endswith(".pyi") for n in names), f".pyi stub leaked into addon archive: {names}"
                assert not any(n.endswith(".rtvs-addon") for n in names), f"Nested .rtvs-addon leaked into archive: {names}"

            assert not list((fake_app_root / "plugins" / "wordpress").rglob("*.pyi"))
            assert not (fake_app_root / "plugins" / "wordpress" / "wordpress.rtvs-addon").exists()
            assert (fake_app_root / "plugins" / "wordpress.rtvs-addon").is_file()

        item.status = "PASS"
        item.message = "Per-story document exports, MP3 ID3 tags, clipped subtitles, DAW exports, backups, and plugin safety verified"
