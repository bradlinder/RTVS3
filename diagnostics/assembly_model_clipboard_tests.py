"""Diagnostic tests for Milestone 4.1: Story Builder Model, Clipboard & .rtvs Serialization."""
from __future__ import annotations

import tempfile
from pathlib import Path

from diagnostic_helpers import DiagnosticItem


class _MockMimeData:
    def __init__(self):
        self._text = ""
        self._formats = {}

    def setText(self, text: str):
        self._text = str(text or "")

    def text(self) -> str:
        return self._text

    def hasText(self) -> bool:
        return bool(self._text)

    def setData(self, mime_type: str, data):
        self._formats[mime_type] = bytes(data.data()) if hasattr(data, "data") else bytes(data)

    def hasFormat(self, mime_type: str) -> bool:
        return mime_type in self._formats

    def data(self, mime_type: str) -> bytes:
        return self._formats.get(mime_type, b"")


class _MockClipboard:
    def __init__(self):
        self._mime = None

    def setMimeData(self, mime):
        self._mime = mime

    def mimeData(self):
        return self._mime


class _StubStatusBar:
    def __init__(self):
        self.last_message = ""

    def showMessage(self, msg: str, *_args):
        self.last_message = str(msg)


class DiagnosticAssemblyModelClipboardTestsMixin:
    """Validates Milestone 4.1 headless model, clipboard, and .rtvs serialization."""

    def _test_story_builder_model_dual_format_clipboard_and_rtvs_serialization(self, item: DiagnosticItem):
        from assembly import (
            PROJECT_TYPE_ASSEMBLY,
            PROJECT_TYPE_STANDARD,
            RTVS_CLIP_MIME_TYPE,
            STORY_BUILDER_NAME,
            TRACK_ROLE_INTERVIEW,
            TRACK_ROLE_NARRATION,
            TRACK_ROLE_NAT_SOUND,
            AssemblyClip,
            AssemblyProject,
            AssemblySourceRef,
            build_clip_from_transcript_selection,
            copy_clips_to_clipboard,
            deserialize_clips_payload,
            format_clips_as_plain_text,
            parse_clipboard_content,
            paste_clips_from_clipboard,
            serialize_clips_payload,
            story_builder_title_tag,
            validate_assembly_payload,
        )
        from prs_shared import read_rtvs_project_file, write_rtvs_project_file
        from project_lifecycle import ProjectLifecycleMixin

        # 1. Centralized display-name constant
        assert STORY_BUILDER_NAME == "Story Builder", f"Unexpected display name: {STORY_BUILDER_NAME}"
        assert story_builder_title_tag() == "[Story Builder]"

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            root = Path(tmpdir).resolve()
            media_dir = root / "Media"
            proj_dir = root / "Projects"
            relink_dir = root / "RelinkedMedia"
            media_dir.mkdir(parents=True, exist_ok=True)
            proj_dir.mkdir(parents=True, exist_ok=True)
            relink_dir.mkdir(parents=True, exist_ok=True)

            interview_wav = media_dir / "interview_01.wav"
            interview_wav.write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt ")
            src_rtvs = proj_dir / "interview_01.rtvs"
            src_rtvs.write_text("{}", encoding="utf-8")

            # 2. Build clips by value + narration placeholder
            clip1 = build_clip_from_transcript_selection(
                source_audio=interview_wav,
                source_project=src_rtvs,
                start=12.5,
                end=20.0,
                text="We saw a major shift in local transit ridership.",
                speaker="Mayor Alvarez",
                words=[
                    {"word": "We", "start": 12.5, "end": 12.7},
                    {"word": "saw", "start": 12.7, "end": 13.0},
                ],
                track_role=TRACK_ROLE_INTERVIEW,
                pad_in=0.25,
                pad_out=0.5,
            )
            assert clip1.is_audio is True
            assert clip1.is_narration_placeholder is False
            assert abs(clip1.effective_start - 12.25) < 1e-6
            assert abs(clip1.effective_end - 20.5) < 1e-6
            assert abs(clip1.duration() - 8.25) < 1e-3

            narr = AssemblyClip(
                clip_type="narration",
                track_role=TRACK_ROLE_NARRATION,
                speaker="Host",
                text="City officials say new bus rapid transit lanes are already paying off.",
            )
            assert narr.is_audio is False
            assert narr.is_narration_placeholder is True
            assert narr.duration() > 0.5

            nat_clip = AssemblyClip(
                clip_type="audio",
                source_audio=str(interview_wav),
                source_audio_abs=str(interview_wav),
                start=2.0,
                end=5.0,
                text="[bus doors hiss]",
                track_role="nats",  # alias normalization -> Nat Sound
            )
            assert nat_clip.track_role == TRACK_ROLE_NAT_SOUND

            asm = AssemblyProject(
                title="Transit Feature",
                clips=[narr, clip1, nat_clip],
                sources=[
                    AssemblySourceRef(
                        project_path=str(src_rtvs),
                        project_path_abs=str(src_rtvs),
                        audio_path=str(interview_wav),
                        audio_path_abs=str(interview_wav),
                        title="Interview 01",
                    )
                ],
            )
            assert asm.total_duration() > 11.0
            assert asm.find_missing_media(base_dir=proj_dir) == []

            # 3. Portable serialization + missing media detection + relinking
            asm_dict = asm.to_dict(base_dir=proj_dir)
            assert validate_assembly_payload(asm_dict) == []
            # Relative path from Projects/ to Media/interview_01.wav
            assert "interview_01.wav" in asm_dict["clips"][1]["source_audio"]
            assert not Path(asm_dict["clips"][1]["source_audio"]).is_absolute()

            # Simulate moving the audio file into RelinkedMedia/
            moved_wav = relink_dir / "interview_01.wav"
            interview_wav.replace(moved_wav)

            restored = AssemblyProject.from_dict(asm_dict)
            missing = restored.find_missing_media(base_dir=proj_dir)
            assert len(missing) == 1, f"Expected 1 unique missing file, got {missing}"
            assert missing[0]["clip_count"] == 2

            relinked_count = restored.relink_media_in_directory(relink_dir, base_dir=proj_dir)
            assert relinked_count == 2, f"Expected 2 clips relinked, got {relinked_count}"
            assert restored.find_missing_media(base_dir=proj_dir) == []
            assert restored.clips[1].resolve_audio_path(base_dir=proj_dir) == moved_wav

            # 4. Dual-format clipboard & Smart Paste
            payload_bytes = serialize_clips_payload([clip1, narr])
            plain_out = format_clips_as_plain_text([clip1, narr])
            assert "Mayor Alvarez:" in plain_out
            assert "City officials say" in plain_out

            parsed_clips = deserialize_clips_payload(payload_bytes)
            assert len(parsed_clips) == 2
            assert parsed_clips[0].id != clip1.id  # Fresh ID on paste
            assert parsed_clips[0].words == clip1.words
            assert parsed_clips[0].pad_in == clip1.pad_in

            clips_from_mime, kind_mime = parse_clipboard_content(mime_bytes=payload_bytes, plain_text="ignored")
            assert kind_mime == "rtvs_clip" and len(clips_from_mime) == 2

            clips_from_text, kind_text = parse_clipboard_content(
                mime_bytes=None,
                plain_text="Good evening, I'm reporting live from downtown.",
            )
            assert kind_text == "plain_text"
            assert len(clips_from_text) == 1
            assert clips_from_text[0].is_narration_placeholder is True
            assert clips_from_text[0].track_role == TRACK_ROLE_NARRATION

            empty_clips, kind_empty = parse_clipboard_content(mime_bytes=None, plain_text="   \n ")
            assert kind_empty == "empty" and empty_clips == []

            # Qt clipboard bridge round-trip with mock clipboard
            mock_cb = _MockClipboard()
            assert copy_clips_to_clipboard([clip1], clipboard=mock_cb) is True
            assert mock_cb.mimeData() is not None
            assert mock_cb.mimeData().hasFormat(RTVS_CLIP_MIME_TYPE)
            assert mock_cb.mimeData().hasText()
            pasted_cb, pasted_kind = paste_clips_from_clipboard(clipboard=mock_cb)
            assert pasted_kind == "rtvs_clip" and len(pasted_cb) == 1
            assert pasted_cb[0].speaker == "Mayor Alvarez"

            # 5. ProjectLifecycleMixin validation + .rtvs write/load round-trip
            class _StubHost(ProjectLifecycleMixin):
                def __init__(self):
                    self.audio_file = None
                    self.project_file = None
                    self.project_type = PROJECT_TYPE_ASSEMBLY
                    self.assembly_project = restored
                    self.duration = restored.total_duration()
                    self.transcript = None
                    self.transcript_notes = ""
                    self.diarization = None
                    self.speaker_names = {}
                    self.segment_speaker_overrides = {}
                    self.translations = {}
                    self.translation_display_mode = "off"
                    self.stories = []
                    self.project_metadata = {}
                    self.custom_speakers = []
                    self.plugins_project_data = {}
                    self.project_dirty = False
                    self._debounced_save_pending = False
                    self._status = _StubStatusBar()
                    self.loaded_hook_called = False
                    self.window_title = ""

                def statusBar(self):
                    return self._status

                def close_project(self, prompt=True):
                    self.project_type = PROJECT_TYPE_STANDARD
                    self.assembly_project = None
                    return True

                def on_assembly_project_loaded(self, _path):
                    self.loaded_hook_called = True

                def update_window_title(self):
                    self.window_title = f"{self.project_type}:{self.project_file.name if self.project_file else ''}"

                def _remember_saved_project(self, _path):
                    pass

            host = _StubHost()
            asm_rtvs_path = proj_dir / "transit_feature.rtvs"
            host.project_file = asm_rtvs_path
            data = host.project_data()
            assert data["project_type"] == PROJECT_TYPE_ASSEMBLY
            assert host.validate_project_data(data) == []

            # Legacy standard dict without project_type must remain valid
            legacy_data = {"format": "Radio & TV Story Segmenter Project", "duration": 10.0, "stories": []}
            assert host.validate_project_data(legacy_data) == []

            # Invalid assembly clip timestamps must fail validation
            bad_data = {
                "format": "Radio & TV Story Segmenter Project",
                "project_type": PROJECT_TYPE_ASSEMBLY,
                "duration": 0.0,
                "assembly": {"clips": [{"clip_type": "audio", "start": 10.0, "end": 5.0}]},
            }
            assert len(host.validate_project_data(bad_data)) >= 1

            write_rtvs_project_file(asm_rtvs_path, data)
            raw_read = read_rtvs_project_file(asm_rtvs_path)
            assert raw_read["project_type"] == PROJECT_TYPE_ASSEMBLY

            host2 = _StubHost()
            host2.project_type = PROJECT_TYPE_STANDARD
            host2.assembly_project = None
            assert host2.load_project_file(asm_rtvs_path, prompt=False) is True
            assert host2.project_type == PROJECT_TYPE_ASSEMBLY
            assert host2.loaded_hook_called is True
            assert host2.assembly_project is not None
            assert len(host2.assembly_project.clips) == 3
            assert host2.assembly_project.title == "Transit Feature"

            # 6. Milestone 4.2: Preview FFmpeg command builder + alternating temp WAVs
            from assembly.preview_renderer import (
                AssemblyPreviewSession,
                build_preview_ffmpeg_command,
                resolve_playable_preview_segments,
            )
            segs, offsets = resolve_playable_preview_segments(restored.clips, base_dir=proj_dir)
            assert len(segs) == 2, f"Expected 2 playable audio clips (narration skipped), got {len(segs)}"
            assert len(offsets) == 2
            assert offsets[0]["timeline_start"] == 0.0
            assert offsets[1]["timeline_start"] == offsets[0]["timeline_end"]

            sess = AssemblyPreviewSession(temp_root=root / "preview_tmp")
            wav_a = sess.next_output_path()
            wav_b = sess.next_output_path()
            wav_c = sess.next_output_path()
            assert wav_a.name == "preview_a.wav"
            assert wav_b.name == "preview_b.wav"
            assert wav_c.name == "preview_a.wav"

            ff_cmd = build_preview_ffmpeg_command(segs, output_wav=wav_a, ffmpeg_exe="ffmpeg")
            assert ff_cmd[0] == "ffmpeg"
            assert "-filter_complex" in ff_cmd
            fc = ff_cmd[ff_cmd.index("-filter_complex") + 1]
            assert "aresample=44100" in fc and "channel_layouts=stereo" in fc and "concat=n=2:v=0:a=1" in fc
            assert "afade=t=in" in fc and "afade=t=out" in fc
            sess.cleanup()

            # 7. Milestone 4.4: Word-level trim/split engine + Single-Document Word-Processor Canvas
            from PySide6.QtGui import QTextCursor
            from PySide6.QtWidgets import QApplication
            from assembly.canvas_widget import StoryBuilderWorkspace
            from assembly.exporter import (
                build_rough_cut_ffmpeg_command,
                export_assembly_edl,
                export_assembly_fcpxml,
                export_assembly_reaper_rpp,
                export_assembly_script_docx,
                export_assembly_script_pdf,
            )
            from assembly.trim_engine import (
                ensure_clip_words,
                split_clip_at_word_index,
                trim_or_split_clip_by_word_indices,
            )

            # Proportional word-timing synthesis when words=[]
            no_words_clip = AssemblyClip(
                clip_type="audio",
                source_audio=str(moved_wav),
                source_audio_abs=str(moved_wav),
                start=10.0,
                end=14.0,
                text="One two three four",
                words=[],
            )
            synth_words = ensure_clip_words(no_words_clip)
            assert len(synth_words) == 4
            assert abs(synth_words[0]["start"] - 10.0) < 1e-4
            assert abs(synth_words[-1]["end"] - 14.0) < 1e-4

            # Mid-clip word deletion splits into 2 trimmed sub-clips
            split_halves = trim_or_split_clip_by_word_indices(no_words_clip, [0, 3])
            assert len(split_halves) == 2
            assert split_halves[0].text == "One" and split_halves[1].text == "four"
            assert split_halves[0].id != split_halves[1].id

            left_c, right_c = split_clip_at_word_index(no_words_clip, 2)
            assert left_c is not None and right_c is not None
            assert left_c.text == "One two" and right_c.text == "three four"

            app = QApplication.instance() or QApplication([])
            ws = StoryBuilderWorkspace()
            try:
                ws.set_project(AssemblyProject(title="Live Test"), base_dir=proj_dir)
                assert ws.title_input.text() == "Live Test"
                assert ws.block_count == 0
                assert ws.source_bin_toggle_btn.isChecked() is False

                # Smart paste plain text -> Narration block
                plain_cb = _MockClipboard()
                plain_mime = _MockMimeData()
                plain_mime.setText("Welcome to the evening broadcast.")
                plain_cb.setMimeData(plain_mime)
                assert ws.paste_from_clipboard(clipboard=plain_cb) == 1
                assert ws.block_count == 1
                assert ws.get_project().clips[0].is_narration_placeholder is True

                # Smart paste 4-word audio clip into the same Word-doc editor
                four_word_mime = _MockMimeData()
                from assembly.clipboard import RTVS_CLIP_MIME_TYPE, serialize_clips_payload
                four_word_mime.setText("One two three four")
                four_word_mime.setData(RTVS_CLIP_MIME_TYPE, serialize_clips_payload([no_words_clip]))
                four_cb = _MockClipboard()
                four_cb.setMimeData(four_word_mime)
                assert ws.paste_from_clipboard(clipboard=four_cb) == 1
                assert ws.block_count == 2
                assert ws.get_project().clips[1].is_audio is True

                # Delete middle word "two " inside the audio clip -> splits into 2 audio sub-clips
                ed = ws.script_editor
                full_txt = ed.toPlainText()
                two_pos = full_txt.index("two ")
                del_cur = ed.textCursor()
                del_cur.setPosition(two_pos)
                del_cur.setPosition(two_pos + len("two "), QTextCursor.MoveMode.KeepAnchor)
                del_cur.removeSelectedText()
                assert ws.block_count == 3  # Narration + "One" + "three four"
                assert ws.get_project().clips[1].text == "One"
                assert ws.get_project().clips[2].text == "three four"

                # Undo restores deleted word and merges back into 1 audio clip
                ed.undo()
                assert ws.block_count == 2
                assert ws.get_project().clips[1].text == "One two three four"

                # Redo re-splits it
                ed.redo()
                assert ws.block_count == 3
                ed.undo()

                # Option A: Enter inside audio clip splits it with Narration line between
                enter_pos = ed.toPlainText().index("three")
                enter_cur = ed.textCursor()
                enter_cur.setPosition(enter_pos)
                ed.setTextCursor(enter_cur)
                assert ed.split_audio_at_cursor() is True
                ed.textCursor().insertText("Host bridge.")
                assert ws.block_count == 4  # Narration + "One two" + "Host bridge." + "three four"
                assert ws.get_project().clips[2].is_narration_placeholder is True
                assert "Host bridge." in ws.get_project().clips[2].text

                # Internal createMimeDataFromSelection -> insertFromMimeData preserves audio metadata
                sel_cur = ed.textCursor()
                sel_cur.select(QTextCursor.SelectionType.Document)
                ed.setTextCursor(sel_cur)
                copied_mime = ed.createMimeDataFromSelection()
                assert copied_mime.hasFormat(RTVS_CLIP_MIME_TYPE)
                end_c = ed.textCursor()
                end_c.clearSelection()
                end_c.movePosition(QTextCursor.MoveOperation.End)
                ed.setTextCursor(end_c)

                # Source Bin: add source .rtvs with marked segments and import them
                marked_src = proj_dir / "marked_source.rtvs"
                write_rtvs_project_file(
                    marked_src,
                    {
                        "format": "Radio & TV Story Segmenter Project",
                        "audio_file": str(moved_wav),
                        "audio_file_abs": str(moved_wav),
                        "duration": 30.0,
                        "stories": [{"title": "Segment A", "start": 1.0, "end": 4.5}],
                        "transcript": {
                            "segments": [
                                {"start": 1.0, "end": 4.5, "speaker": "SPEAKER_00", "text": "Marked quote here."}
                            ]
                        },
                    },
                )
                assert ws.add_source_project_path(marked_src) is True
                ws._refresh_source_list()
                ws.source_list.setCurrentRow(0)
                imported_n = ws.import_marked_segments_from_selected_source()
                assert imported_n == 1
                assert "Marked quote here." in ws.get_project().clips[-1].text

                # Verify Block 0 root frame topMargin >= 28.0, speaker-change-only headers, and word_clicked
                assert ed.document().rootFrame().frameFormat().topMargin() >= 28.0
                assert len(ed._header_entries) >= 1
                ed.set_show_source_times(True)
                assert ed._show_source_times is True
                ed.set_show_source_times(False)
                ed.set_playing_clip_id(ws.get_project().clips[1].id)
                assert ed._playing_clip_id == ws.get_project().clips[1].id

                # Speaker-change headers vs. timestamp-only continuation headers:
                # 2 consecutive clips by same speaker -> block 0 shows speaker, block 1 shows timestamp only;
                # adding a 2nd speaker -> block 2 shows speaker
                spk_a1 = AssemblyClip(
                    clip_type="audio", source_audio=str(moved_wav), source_audio_abs=str(moved_wav),
                    start=1.0, end=2.0, speaker="Kimberlei Davis", text="Quote one.",
                )
                spk_a2 = AssemblyClip(
                    clip_type="audio", source_audio=str(moved_wav), source_audio_abs=str(moved_wav),
                    start=3.0, end=4.0, speaker="Kimberlei Davis", text="Quote two.",
                )
                spk_b = AssemblyClip(
                    clip_type="audio", source_audio=str(moved_wav), source_audio_abs=str(moved_wav),
                    start=5.0, end=6.0, speaker="Coltrane", text="Quote three.",
                )
                ed.load_clips([spk_a1, spk_a2, spk_b])
                spk_headers = [b for b, e in sorted(ed._header_entries.items()) if e.get("show_speaker")]
                assert spk_headers == [0, 2], f"Expected speaker-change headers on [0, 2], got {spk_headers}"
                assert 0 in ed._header_entries and ed._header_entries[0]["speaker"] == "Kimberlei Davis"
                assert 1 in ed._header_entries and ed._header_entries[1].get("show_speaker") is False
                assert 2 in ed._header_entries and ed._header_entries[2]["speaker"] == "Coltrane"
            finally:
                ws.cleanup()
                ws.deleteLater()
                app.processEvents()

            # 7b. Negative inward In/Out trimming + extract_clip_from_main_window speaker & word snapping
            from assembly.clipboard import extract_clip_from_main_window

            trim_clip = AssemblyClip(
                clip_type="audio",
                source_audio=str(moved_wav),
                source_audio_abs=str(moved_wav),
                start=10.0,
                end=20.0,
                pad_in=-1.0,   # trim 1s inward from start -> 11.0
                pad_out=-1.5,  # trim 1.5s inward from end -> 18.5
                text="Trimmed test.",
            )
            assert abs(trim_clip.effective_start - 11.0) < 1e-6
            assert abs(trim_clip.effective_end - 18.5) < 1e-6
            assert abs(trim_clip.duration() - 7.5) < 1e-3
            assert validate_assembly_payload({"clips": [trim_clip.to_dict()]}) == []

            class _FakeMainWin:
                def __init__(self):
                    self.audio_file = moved_wav
                    self.project_file = src_rtvs
                    self.segment_speaker_overrides = {0: "SPEAKER_01"}
                    self.transcript = {
                        "segments": [
                            {
                                "start": 5.0,
                                "end": 12.0,  # loose segment tail
                                "speaker": "SPEAKER_00",
                                "words": [
                                    {"word": "Financial", "start": 5.2, "end": 5.8},
                                    {"word": "sense.", "start": 5.85, "end": 6.4},
                                ],
                            }
                        ]
                    }

                def speaker_at_time(self, st, en):
                    assert st <= en
                    return "SPEAKER_00"

                def display_speaker(self, spk):
                    return {"SPEAKER_01": "Kimberlei", "SPEAKER_00": "Coltrane"}.get(spk, spk)

            extracted = extract_clip_from_main_window(_FakeMainWin(), 5.0, 12.0, "Financial sense.")
            assert extracted is not None
            assert extracted.speaker == "Kimberlei"
            assert abs(extracted.start - 5.2) < 1e-4
            assert abs(extracted.end - 6.4) < 1e-4

            # 7c. Exact word-selection alignment (no extra touching words before/after selection)
            touching_win = _FakeMainWin()
            touching_win.transcript = {
                "segments": [
                    {
                        "start": 4.0,
                        "end": 12.0,
                        "speaker": "SPEAKER_00",
                        "words": [
                            {"word": "So,", "start": 4.5, "end": 4.9},
                            {"word": "Financial", "start": 5.2, "end": 5.8},
                            {"word": "sense.", "start": 5.85, "end": 6.4},
                            {"word": "Extra", "start": 6.4, "end": 6.9},
                        ],
                    }
                ]
            }
            exact_ext = extract_clip_from_main_window(touching_win, 4.9, 6.4, "Financial sense.")
            assert exact_ext is not None
            assert exact_ext.text == "Financial sense."
            assert len(exact_ext.words) == 2
            assert abs(exact_ext.start - 5.2) < 1e-4 and abs(exact_ext.end - 6.4) < 1e-4

            # Verify ClipTrimDialog & extract_clip_waveform_peaks import cleanly
            from assembly.trim_dialog import ClipTrimDialog
            from assembly.preview_renderer import compute_wav_peaks, extract_clip_waveform_peaks
            from assembly.trim_engine import cut_time_range_from_clips
            assert callable(extract_clip_waveform_peaks) and ClipTrimDialog is not None

            # 7d. Waveform-range silence cutting (tail, head, interior split) + compute_wav_peaks + unified undo
            cut_clip = AssemblyClip(
                clip_type="audio",
                source_audio=str(moved_wav),
                source_audio_abs=str(moved_wav),
                start=10.0,
                end=20.0,
                speaker="Kimberlei Davis",
                text="Alpha beta gamma",
                words=[
                    {"word": "Alpha", "start": 10.5, "end": 12.0},
                    {"word": "beta", "start": 12.5, "end": 14.0},
                    {"word": "gamma", "start": 14.5, "end": 16.0},
                ],
            )
            cut_offsets = [{"clip_id": cut_clip.id, "timeline_start": 0.0, "timeline_end": 10.0}]

            # Tail silence cut (8.0..10.0s) -> end becomes 18.0, all words preserved
            tail_res = cut_time_range_from_clips([cut_clip], cut_offsets, 8.0, 10.0)
            assert len(tail_res) == 1
            assert abs(tail_res[0].end - 18.0) < 1e-4
            assert tail_res[0].text == "Alpha beta gamma"

            # Head silence cut (0.0..0.4s) -> start becomes 10.4, all words preserved
            head_res = cut_time_range_from_clips([cut_clip], cut_offsets, 0.0, 0.4)
            assert len(head_res) == 1
            assert abs(head_res[0].start - 10.4) < 1e-4
            assert head_res[0].text == "Alpha beta gamma"

            # Interior pause cut (2.1..2.4s -> 12.1..12.4s) -> splits into 2 clips
            mid_res = cut_time_range_from_clips([cut_clip], cut_offsets, 2.1, 2.4)
            assert len(mid_res) == 2
            assert mid_res[0].text == "Alpha" and mid_res[1].text == "beta gamma"

            # compute_wav_peaks on tiny synthetic 16-bit PCM WAV
            import wave as _wave, struct as _struct
            tiny_wav = root / "tiny_peaks.wav"
            with _wave.open(str(tiny_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(8000)
                wf.writeframes(_struct.pack("<64h", *([16000] * 32 + [0] * 32)))
            peaks = compute_wav_peaks(tiny_wav, num_bins=32)
            assert len(peaks) == 32 and peaks[0] > 0.4 and peaks[-1] == 0.0

            # StoryBuilderWorkspace TimelineWidget reuse + speed_combo + highlight_playing_word + Find + Rename
            from timeline_widgets import TimelineWidget
            ws.set_project(AssemblyProject(title="Waveform Test", clips=[cut_clip]), base_dir=proj_dir)
            assert isinstance(ws.preview_timeline, TimelineWidget)
            assert ws.preview_timeline.canvas.story_builder_mode is True
            ws.preview_timeline.canvas.set_duration(10.0)
            ws.preview_timeline.canvas.set_waveform_peaks(peaks)
            ws._preview_offsets = cut_offsets
            ws.script_editor.set_preview_offsets(cut_offsets)
            ws.speed_combo.setCurrentText("1.5x")
            assert abs(ws._player.playbackRate() - 1.5) < 1e-3
            ws.script_editor.highlight_playing_word(cut_clip.id, 11.0)
            assert len(ws.script_editor.extraSelections()) == 1
            ws.script_editor.highlight_playing_word(None, 0.0)
            assert len(ws.script_editor.extraSelections()) == 0
            ws._on_waveform_cut_selection(8.0, 10.0)
            assert abs(ws.get_project().clips[0].end - 18.0) < 1e-4
            ws.script_editor.undo()
            assert abs(ws.get_project().clips[0].end - 20.0) < 1e-4

            # Bulk speaker rename + Ctrl+F Find bar + font scaling + Escape
            assert ws.script_editor.rename_speaker_all("Kimberlei Davis", "Kimberlei D.") >= 1
            assert ws.get_project().clips[0].speaker == "Kimberlei D."
            # Always-visible search bar + match counter + auto-seek playhead + Escape clear
            seek_hits = []
            ws.script_editor.word_clicked.connect(lambda sec: seek_hits.append(sec))
            ws.find_input.setText("beta")
            assert ws.find_count_label.text() == "1 / 1"
            assert ws.find_in_script(forward=True) is True
            assert len(seek_hits) >= 1
            ws._on_search_return_pressed()
            assert ws.find_input.text() == "beta"
            ws.handle_escape_action()
            assert ws.find_input.text() == ""
            assert ws.find_count_label.text() == "0 / 0"

            # set_project clears stale search query
            ws.find_input.setText("Alpha")
            ws.set_project(AssemblyProject(title="Fresh", clips=[cut_clip]), base_dir=proj_dir)
            assert ws.find_input.text() == ""

            ws.adjust_script_font_size(2)
            assert ws.script_editor.font().pointSize() == 13
            ws.reset_script_font_size()
            assert ws.script_editor.font().pointSize() == 11

            # 7e. NLE clip-edge trimming/extending + automatic source-.rtvs word recovery
            from assembly.trim_engine import extend_or_trim_clip_edge
            ext_src_rtvs = proj_dir / "ext_source.rtvs"
            write_rtvs_project_file(
                ext_src_rtvs,
                {
                    "format": "Radio & TV Story Segmenter Project",
                    "audio_file": str(moved_wav),
                    "audio_file_abs": str(moved_wav),
                    "duration": 30.0,
                    "transcript": {
                        "segments": [
                            {
                                "start": 8.0,
                                "end": 18.0,
                                "speaker": "SPEAKER_00",
                                "words": [
                                    {"word": "Earlier", "start": 8.5, "end": 9.5},
                                    {"word": "Alpha", "start": 10.5, "end": 12.0},
                                    {"word": "beta", "start": 12.5, "end": 14.0},
                                    {"word": "Recovered", "start": 16.5, "end": 17.5},
                                ],
                            }
                        ]
                    },
                },
            )
            ext_clip = AssemblyClip(
                clip_type="audio",
                source_audio=str(moved_wav),
                source_audio_abs=str(moved_wav),
                source_project=str(ext_src_rtvs),
                source_project_abs=str(ext_src_rtvs),
                start=10.0,
                end=15.0,
                speaker="Kimberlei",
                text="Alpha beta",
                words=[
                    {"word": "Alpha", "start": 10.5, "end": 12.0},
                    {"word": "beta", "start": 12.5, "end": 14.0},
                ],
            )
            extended_end = extend_or_trim_clip_edge(ext_clip, "end", 3.0, base_dir=proj_dir)
            assert abs(extended_end.end - 18.0) < 1e-4
            assert "Recovered" in extended_end.text

            extended_start = extend_or_trim_clip_edge(ext_clip, "start", -2.0, base_dir=proj_dir)
            assert abs(extended_start.start - 8.0) < 1e-4
            assert "Earlier" in extended_start.text

            # Side-of-seam disambiguation on TimelineCanvas
            from transcript_story import Story
            tl_c = ws.preview_timeline.canvas
            tl_c.set_duration(10.0)
            tl_c.set_stories([Story(start=0.0, end=5.0, title="A"), Story(start=5.0, end=10.0, title="B")])
            seam_x = tl_c.time_to_x(5.0, 400)
            assert tl_c._sb_find_clip_edge(seam_x - 3.0, 400) == (0, "end")
            assert tl_c._sb_find_clip_edge(seam_x + 3.0, 400) == (1, "start")

            # Edge preview data + ClipTrimDialog text preview
            tl_c.set_sb_edge_preview_data([0.5, 0.8], 2.0, [{"start": 15.0, "end": 18.0, "text": "Recovered."}], 10.0, 15.0)
            assert len(tl_c._sb_preview_peaks) == 2 and tl_c._sb_preview_span_sec == 2.0
            trim_dlg = ClipTrimDialog(ext_clip, moved_wav)
            assert "Alpha beta" in trim_dlg.text_preview_label.text()
            trim_dlg.close()
            trim_dlg.deleteLater()

            # 8. Milestone 4.3: Rough-cut FFmpeg builder, REAPER .rpp, EDL, FCPXML, DOCX & PDF exports
            out_dir = root / "Exports"
            rc_wav_cmd = build_rough_cut_ffmpeg_command(
                restored, out_dir / "rough.wav", base_dir=proj_dir, audio_format="wav", normalize_loudness=True, target_lufs=-16.0
            )
            assert "loudnorm=I=-16.0" in rc_wav_cmd[rc_wav_cmd.index("-filter_complex") + 1]
            rc_mp3_cmd = build_rough_cut_ffmpeg_command(
                restored, out_dir / "rough.mp3", base_dir=proj_dir, audio_format="mp3"
            )
            assert "libmp3lame" in rc_mp3_cmd

            rpp_proj = AssemblyProject(
                title="Speaker Track Test",
                clips=[
                    AssemblyClip(
                        clip_type="audio",
                        source_audio=str(moved_wav),
                        source_audio_abs=str(moved_wav),
                        start=1.0,
                        end=3.0,
                        speaker="Kimberlei Davis",
                        text="First quote.",
                    ),
                    AssemblyClip(
                        clip_type="audio",
                        source_audio=str(root / "coltrane.m4a"),
                        source_audio_abs=str(root / "coltrane.m4a"),
                        start=4.0,
                        end=7.0,
                        speaker="Coltrane",
                        text="Second quote.",
                    ),
                ],
            )
            rpp_path = export_assembly_reaper_rpp(rpp_proj, out_dir / "story.rpp", base_dir=proj_dir)
            rpp_txt = rpp_path.read_text(encoding="utf-8")
            assert 'NAME "Kimberlei Davis"' in rpp_txt and 'NAME "Coltrane"' in rpp_txt
            assert 'NAME "Nat Sound"' not in rpp_txt and 'NAME "Narration"' not in rpp_txt
            assert "<SOURCE WAVE" in rpp_txt and "<SOURCE VIDEO" in rpp_txt
            assert "SOFFS " in rpp_txt

            edl_path = export_assembly_edl(restored, out_dir / "story.edl", base_dir=proj_dir)
            edl_txt = edl_path.read_text(encoding="utf-8")
            assert "FROM CLIP NAME:" in edl_txt and "TRACK ROLE:" in edl_txt

            xml_path = export_assembly_fcpxml(restored, out_dir / "story.fcpxml", base_dir=proj_dir)
            xml_txt = xml_path.read_text(encoding="utf-8")
            assert '<fcpxml version="1.9">' in xml_txt and "asset-clip" in xml_txt

            docx_path = export_assembly_script_docx(restored, out_dir / "script.docx", base_dir=proj_dir)
            assert docx_path.exists() and docx_path.stat().st_size > 100

            pdf_path = export_assembly_script_pdf(restored, out_dir / "script.pdf", base_dir=proj_dir)
            assert pdf_path.exists() and pdf_path.read_bytes().startswith(b"%PDF")

            # High-res duration-scaled waveform peaks + int16 -32768 safety
            import struct
            import wave
            from assembly.preview_renderer import (
                PREVIEW_WAVEFORM_MAX_BINS,
                PREVIEW_WAVEFORM_MIN_BINS,
                compute_wav_peaks,
                recommended_preview_peak_bins,
            )

            assert recommended_preview_peak_bins(1.0) == PREVIEW_WAVEFORM_MIN_BINS
            assert recommended_preview_peak_bins(180.0) == 180 * 160
            assert recommended_preview_peak_bins(7200.0) == PREVIEW_WAVEFORM_MAX_BINS

            synth_wav = out_dir / "synth_hi_res.wav"
            sr_test = 8000
            n_frames_test = sr_test * 2  # 2s stereo
            with wave.open(str(synth_wav), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(sr_test)
                # Include -32768 to verify int32 promotion avoids int16 overflow
                frame_bytes = struct.pack("<hh", -32768, 16384) * n_frames_test
                wf.writeframes(frame_bytes)

            dyn_peaks = compute_wav_peaks(synth_wav)
            assert len(dyn_peaks) == PREVIEW_WAVEFORM_MIN_BINS
            assert all(abs(p - 1.0) < 1e-4 for p in dyn_peaks)
            fixed_peaks = compute_wav_peaks(synth_wav, num_bins=64)
            assert len(fixed_peaks) == 64

            # Playhead, visible zoom span & scroll offset preservation across preview re-renders
            ws_keep = StoryBuilderWorkspace()
            try:
                ws_keep.set_project(AssemblyProject(title="Preserve"), base_dir=proj_dir)
                ws_keep._preview_wav_path = str(synth_wav)
                ws_keep._render_token = 1
                c_tl = ws_keep.preview_timeline.canvas
                c_tl.set_duration(20.0)
                c_tl.zoom_level = 4.0  # visible_duration == 5.0s
                c_tl.scroll_offset = 12.0
                c_tl.position = 14.5

                new_offsets = [{"clip_id": "c1", "timeline_start": 0.0, "timeline_end": 24.0}]
                ws_keep._on_preview_render_finished(1, str(synth_wav), new_offsets, dyn_peaks)
                assert abs(c_tl.position - 14.5) < 1e-4
                assert abs(c_tl.visible_duration() - 5.0) < 0.05
                assert abs(c_tl.scroll_offset - 12.0) < 1e-4

                # Transient QMediaPlayer positionChanged(0) during pending seek must not reset playhead
                ws_keep._on_preview_position_changed(0)
                assert abs(c_tl.position - 14.5) < 1e-4

                # Story Builder Preferences load / save / reset / ratio
                from assembly.preferences import (
                    STORY_BUILDER_PREF_DEFAULTS,
                    load_story_builder_prefs,
                    reset_story_builder_prefs,
                    save_story_builder_prefs,
                    side_by_side_left_fraction,
                )

                class _MemSettings:
                    def __init__(self):
                        self._d = {}
                    def value(self, k, default=None):
                        return self._d.get(k, default)
                    def setValue(self, k, v):
                        self._d[k] = v
                    def sync(self):
                        pass

                mem_s = _MemSettings()
                saved_p = save_story_builder_prefs(
                    {
                        "sb_drag_cut_mode": "immediate",
                        "sb_micro_fade_ms": 25,
                        "sb_waveform_pps": 80,
                        "sb_default_wpm": 170,
                        "sb_side_by_side_ratio": "60_40",
                    },
                    settings_store=mem_s,
                )
                assert saved_p["sb_drag_cut_mode"] == "immediate"
                assert saved_p["sb_micro_fade_ms"] == 25
                assert saved_p["sb_waveform_pps"] == 80
                assert saved_p["sb_default_wpm"] == 170
                assert abs(side_by_side_left_fraction("60_40") - 0.60) < 1e-6
                assert abs(side_by_side_left_fraction("40_60") - 0.40) < 1e-6
                reset_p = reset_story_builder_prefs(settings_store=mem_s)
                assert reset_p == STORY_BUILDER_PREF_DEFAULTS

                # Split at playhead & Delete clip headless helpers
                from assembly.trim_engine import delete_clip_by_id, split_clip_at_timeline_time
                from assembly.preview_renderer import AssemblyPreviewSession

                spl_clip = AssemblyClip(
                    id="spl_1",
                    clip_type="audio",
                    source_audio=str(synth_wav),
                    source_audio_abs=str(synth_wav),
                    start=0.0,
                    end=4.0,
                    speaker="Host",
                    text="Alpha beta gamma delta",
                    words=[
                        {"word": "Alpha", "start": 0.0, "end": 1.0},
                        {"word": "beta", "start": 1.0, "end": 2.0},
                        {"word": "gamma", "start": 2.0, "end": 3.0},
                        {"word": "delta", "start": 3.0, "end": 4.0},
                    ],
                )
                spl_res = split_clip_at_timeline_time(
                    [spl_clip],
                    [{"clip_id": "spl_1", "timeline_start": 0.0, "timeline_end": 4.0}],
                    2.0,
                )
                assert len(spl_res) == 2
                assert spl_res[0].text == "Alpha beta" and spl_res[1].text == "gamma delta"
                assert spl_res[0].id != spl_res[1].id and spl_res[0].id != "spl_1"
                del_res = delete_clip_by_id(spl_res, spl_res[0].id)
                assert len(del_res) == 1 and del_res[0].text == "gamma delta"

                # Per-clip LRU PCM cache hit & eviction
                sess = AssemblyPreviewSession(temp_root=out_dir / "sess_cache", max_cache_entries=4)
                try:
                    for k_i in range(5):
                        sess.put_cached_pcm(("f", k_i), b"\x01\x02" * 16)
                    assert sess.get_cached_pcm(("f", 0)) is None  # LRU evicted
                    assert sess.get_cached_pcm(("f", 4)) == b"\x01\x02" * 16
                finally:
                    sess.cleanup()

                # Milestone 4.5: Shortcuts registry + embedded Story Builder user guide
                from shortcuts.schema import SHORTCUT_DEFINITIONS
                from embedded_guides import get_embedded_guide

                sb_ids = {s.action_id for s in SHORTCUT_DEFINITIONS if s.category == "Story Builder"}
                assert {"new_story_builder", "new_window_story_builder", "new_window_side_by_side", "sb_split_playhead"}.issubset(sb_ids)
                sb_guide_md = get_embedded_guide("story_builder")
                assert sb_guide_md and "Story Builder" in sb_guide_md
                assert ws_keep.find_input.parentWidget() is ws_keep.script_pane

                # Dedicated snapshot QUndoStack + multi-source speaker relabel + dynamic shortcuts
                from assembly.speaker_relabel import apply_speaker_relabel
                from shortcuts.manager import ShortcutsManager

                c_src_a1 = AssemblyClip(
                    id="sa1", clip_type="audio", source_audio=str(synth_wav), source_audio_abs=str(synth_wav),
                    start=0.0, end=1.0, speaker="SPEAKER_01", text="First from A",
                )
                c_src_a2 = AssemblyClip(
                    id="sa2", clip_type="audio", source_audio=str(synth_wav), source_audio_abs=str(synth_wav),
                    start=1.0, end=2.0, speaker="SPEAKER_01", text="Second from A",
                )
                other_wav = out_dir / "other_source.wav"
                other_wav.write_bytes(synth_wav.read_bytes())
                c_src_b1 = AssemblyClip(
                    id="sb1", clip_type="audio", source_audio=str(other_wav), source_audio_abs=str(other_wav),
                    start=0.0, end=1.0, speaker="SPEAKER_01", text="First from B",
                )
                # Source-scoped relabel must ONLY rename clips from source A, leaving source B untouched
                src_scoped, cnt_src = apply_speaker_relabel([c_src_a1, c_src_a2, c_src_b1], "sa1", "Kimberlei", scope="source")
                assert cnt_src == 2
                assert [c.speaker for c in src_scoped] == ["Kimberlei", "Kimberlei", "SPEAKER_01"]
                # All-scoped relabel renames across all sources
                all_scoped, cnt_all = apply_speaker_relabel([c_src_a1, c_src_a2, c_src_b1], "sa1", "Kimberlei", scope="all")
                assert cnt_all == 3
                assert [c.speaker for c in all_scoped] == ["Kimberlei", "Kimberlei", "Kimberlei"]

                # Snapshot QUndoStack undoes & redoes metadata/speaker/role edits cleanly
                ws_keep.set_project(AssemblyProject(title="UndoTest", clips=[c_src_a1, c_src_a2, c_src_b1]), base_dir=proj_dir)
                assert ws_keep.commit_clips_edit(src_scoped, "Relabel source A", immediate_render=False) is True
                assert [c.speaker for c in ws_keep.get_project().clips] == ["Kimberlei", "Kimberlei", "SPEAKER_01"]
                assert ws_keep.undo() is True
                assert [c.speaker for c in ws_keep.get_project().clips] == ["SPEAKER_01", "SPEAKER_01", "SPEAKER_01"]
                assert ws_keep.redo() is True
                assert [c.speaker for c in ws_keep.get_project().clips] == ["Kimberlei", "Kimberlei", "SPEAKER_01"]

                # Dynamic Story Builder shortcut rebinding + tooltip sync
                sc_mgr = ShortcutsManager(_MemSettings())
                sc_mgr.set_shortcut("sb_split_playhead", "Ctrl+K")
                ws_keep.apply_shortcuts(sc_mgr)
                assert "Ctrl+K" in ws_keep.split_clip_btn.toolTip()
                sc_mgr.set_shortcut("sb_split_playhead", "None")
                ws_keep.apply_shortcuts(sc_mgr)
                assert "(" not in ws_keep.split_clip_btn.toolTip()

                # Contiguous split seam detection, same-source outward clamping & non-destructive Heal Split
                from assembly.trim_engine import (
                    adjacent_same_source_extend_limit,
                    are_contiguous_split_clips,
                    heal_split_between_clips,
                )

                sp_l, sp_r = split_clip_at_timeline_time(
                    [spl_clip],
                    [{"clip_id": "spl_1", "timeline_start": 0.0, "timeline_end": 4.0}],
                    2.0,
                )
                assert are_contiguous_split_clips(sp_l, sp_r) is True
                sp_offs = [
                    {"clip_id": sp_l.id, "timeline_start": 0.0, "timeline_end": 2.0},
                    {"clip_id": sp_r.id, "timeline_start": 2.0, "timeline_end": 4.0},
                ]
                # Contiguous split clamps outward extension to 0.0s (no accidental double-audio)
                assert adjacent_same_source_extend_limit([sp_l, sp_r], sp_offs, 0, "end") == 0.0
                assert adjacent_same_source_extend_limit([sp_l, sp_r], sp_offs, 1, "start") == 0.0
                # Trimming a 0.5s gap turns it into a normal clip border with 0.5s safe recovery limit
                sp_l_trimmed = extend_or_trim_clip_edge(sp_l, "end", -0.5, recover_text=False)
                assert are_contiguous_split_clips(sp_l_trimmed, sp_r) is False
                gap_offs = [
                    {"clip_id": sp_l_trimmed.id, "timeline_start": 0.0, "timeline_end": 1.5},
                    {"clip_id": sp_r.id, "timeline_start": 1.5, "timeline_end": 3.5},
                ]
                assert abs(adjacent_same_source_extend_limit([sp_l_trimmed, sp_r], gap_offs, 0, "end") - 0.5) < 1e-4
                assert abs(adjacent_same_source_extend_limit([sp_l_trimmed, sp_r], gap_offs, 1, "start") - 0.5) < 1e-4
                # Different-source neighbor is unclamped (None)
                assert adjacent_same_source_extend_limit([sp_l, c_src_b1], [{"clip_id": sp_l.id, "timeline_start": 0.0, "timeline_end": 2.0}, {"clip_id": c_src_b1.id, "timeline_start": 2.0, "timeline_end": 3.0}], 0, "end") is None

                # Heal Split merges contiguous split non-destructively and supports Undo/Redo
                ws_keep.set_project(AssemblyProject(title="HealTest", clips=[sp_l, sp_r]), base_dir=proj_dir)
                assert ws_keep.heal_split_at(sp_l.id, sp_r.id) is True
                assert len(ws_keep.get_project().clips) == 1
                assert ws_keep.get_project().clips[0].text == "Alpha beta gamma delta"
                assert ws_keep.undo() is True and len(ws_keep.get_project().clips) == 2
                assert ws_keep.redo() is True and len(ws_keep.get_project().clips) == 1

                # Safer drag-cut mode must block plain Delete even when a clip was previously selected
                ws_keep._sb_prefs["sb_drag_cut_mode"] = "safer"
                ws_keep._selected_timeline_clip_id = ws_keep.get_project().clips[0].id
                ws_keep.preview_timeline.canvas.selection_start = 0.2
                ws_keep.preview_timeline.canvas.selection_end = 0.8
                ws_keep._on_timeline_delete_key()
                assert len(ws_keep.get_project().clips) == 1
                assert "Cut Selection" in ws_keep.preview_status_label.text()

                # v3.12.4-beta regressions: SMPTE rollover, Source Bin speaker resolution, Trim text sync,
                # Qt clicked(bool) guards, Narration WPM sync, and empty-preview cleanup
                from assembly.exporter import _format_tc_smpte
                from assembly.source_bin import extract_transcript_snippet
                from assembly.trim_engine import apply_trim_padding_to_clip

                assert _format_tc_smpte(59.999, 30) == "00:01:00:00"
                assert _format_tc_smpte(3599.999, 30) == "01:00:00:00"

                src_tx = {
                    "segments": [
                        {"start": 0.0, "end": 2.0, "speaker": "SPEAKER_00", "text": "Hello world"},
                        {"start": 2.0, "end": 4.0, "speaker": "SPEAKER_00", "text": "Second line"},
                    ]
                }
                _t1, spk_renamed, _w1 = extract_transcript_snippet(
                    src_tx, 0.0, 2.0, speaker_names={"SPEAKER_00": "Jane Doe"}
                )
                assert spk_renamed == "Jane Doe"
                _t2, spk_overridden, _w2 = extract_transcript_snippet(
                    src_tx,
                    2.1,
                    3.9,
                    speaker_names={"SPEAKER_00": "Jane Doe", "SPEAKER_01": "Bob Smith"},
                    segment_speaker_overrides={"1": "SPEAKER_01"},
                )
                assert spk_overridden == "Bob Smith"

                trimmed_cl = apply_trim_padding_to_clip(spl_clip, -1.0, -1.0, recover_text=False)
                assert abs(trimmed_cl.start - 1.0) < 1e-4 and abs(trimmed_cl.end - 3.0) < 1e-4
                assert trimmed_cl.text == "beta gamma"

                # Passing Qt clicked(False) bool must not crash Paste or force Split to 0.0s
                ws_keep.set_project(AssemblyProject(title="BoolGuard", clips=[spl_clip]), base_dir=proj_dir)
                ws_keep._preview_offsets = [{"clip_id": spl_clip.id, "timeline_start": 0.0, "timeline_end": 4.0}]
                ws_keep.preview_timeline.canvas.position = 2.0
                assert ws_keep.split_clip_at_playhead(False) is True
                assert len(ws_keep.get_project().clips) == 2

                # Narration WPM sync and empty-preview cleanup
                ws_keep.script_editor.set_narration_wpm(120.0)
                assert abs(ws_keep.script_editor._narration_wpm - 120.0) < 1e-4
                ws_keep.set_project(AssemblyProject(title="EmptyTest", clips=[]), base_dir=proj_dir)
                ws_keep._start_preview_render()
                assert ws_keep.script_editor._preview_offset_map == {}
                assert ws_keep.ctx_play_clip_btn.isEnabled() is False

                # Story Builder View menu panel visibility toggles & QSettings persistence
                from assembly.preferences import set_story_builder_view_pref

                set_story_builder_view_pref("sb_view_timeline", False, settings_store=mem_s)
                set_story_builder_view_pref("sb_view_source_bin", True, settings_store=mem_s)
                loaded_vp = load_story_builder_prefs(settings_store=mem_s)
                assert loaded_vp["sb_view_timeline"] is False
                assert loaded_vp["sb_view_source_bin"] is True

                ws_keep.set_view_panel_visible("timeline", False, persist=False)
                ws_keep.set_view_panel_visible("transport", False, persist=False)
                ws_keep.set_view_panel_visible("inspector", False, persist=False)
                ws_keep.set_view_panel_visible("source_bin", True, persist=False)
                ws_keep.set_view_panel_visible("waveform", False, persist=False)
                ws_keep.set_view_panel_visible("silence_markers", False, persist=False)
                ws_keep.set_view_panel_visible("deleted_cuts", False, persist=False)
                ws_keep.set_view_panel_visible("long_pauses", True, persist=False)
                ws_keep.set_view_panel_visible("follow_playhead", True, persist=False)
                vp_states = ws_keep.get_view_panel_states()
                assert vp_states == {
                    "timeline": False,
                    "transport": False,
                    "inspector": False,
                    "source_bin": True,
                    "waveform": False,
                    "silence_markers": False,
                    "deleted_cuts": False,
                    "long_pauses": True,
                    "follow_playhead": True,
                }
                assert ws_keep.source_bin_toggle_btn.isChecked() is True

                # Story Builder silence clips: insertion, exact-duration replacement,
                # resizing, hidden-marker preservation, FFmpeg anullsrc, and DAW/script exports
                from assembly.model import CLIP_TYPE_SILENCE
                from assembly.preferences import parse_silence_duration_input
                from assembly.silence_ops import (
                    capture_hidden_silence_anchors,
                    insert_silence_at_timeline_time,
                    reinterleave_hidden_silences,
                    replace_clip_with_silence,
                    replace_time_range_with_silence,
                    resize_silence_clip,
                )
                from assembly.preview_renderer import (
                    build_preview_ffmpeg_command,
                    resolve_playable_preview_segments,
                )
                from assembly.exporter import (
                    export_assembly_edl,
                    export_assembly_fcpxml,
                    export_assembly_reaper_rpp,
                    format_broadcast_script_lines,
                )

                assert abs((parse_silence_duration_input("0.5") or 0.0) - 0.5) < 1e-6
                assert abs((parse_silence_duration_input("250ms") or 0.0) - 0.25) < 1e-6
                assert abs((parse_silence_duration_input("1.25s") or 0.0) - 1.25) < 1e-6
                assert parse_silence_duration_input("not-a-number") is None

                sil_demo = AssemblyClip.make_silence(0.75)
                assert sil_demo.clip_type == CLIP_TYPE_SILENCE
                assert sil_demo.is_silence is True and sil_demo.is_audio is False
                assert sil_demo.is_narration_placeholder is False
                assert abs(sil_demo.duration() - 0.75) < 1e-6
                sil_rt = AssemblyClip.from_dict(sil_demo.to_dict())
                assert sil_rt.is_silence is True and abs(sil_rt.duration() - 0.75) < 1e-6

                base_audio = AssemblyClip(
                    clip_type="audio",
                    source_audio=str(moved_wav),
                    source_audio_abs=str(moved_wav),
                    start=0.0,
                    end=4.0,
                    speaker="Anchor",
                    text="one two three four",
                    words=[
                        {"word": "one", "start": 0.1, "end": 0.8},
                        {"word": "two", "start": 1.1, "end": 1.8},
                        {"word": "three", "start": 2.1, "end": 2.8},
                        {"word": "four", "start": 3.1, "end": 3.8},
                    ],
                )
                base_offsets = [{"clip_id": base_audio.id, "timeline_start": 0.0, "timeline_end": 4.0}]

                # Mid-clip silence insertion auto-splits audio around 0.5s silence
                ins_clips = insert_silence_at_timeline_time([base_audio], base_offsets, 2.0, 0.5)
                assert len(ins_clips) == 3
                assert ins_clips[0].is_audio and ins_clips[1].is_silence and ins_clips[2].is_audio
                assert abs(ins_clips[1].duration() - 0.5) < 1e-6
                assert abs(sum(c.duration() for c in ins_clips) - 4.5) < 1e-3

                # Replace range with exact-duration silence preserves total duration (4.0s)
                rep_clips = replace_time_range_with_silence([base_audio], base_offsets, 1.0, 2.5)
                assert len(rep_clips) == 3
                assert rep_clips[1].is_silence and abs(rep_clips[1].duration() - 1.5) < 1e-4
                assert abs(sum(c.duration() for c in rep_clips) - 4.0) < 1e-3

                # Resize silence clip (end & start edges, clamped to >= 0.05s)
                grown = resize_silence_clip(rep_clips[1], "end", 0.75)
                assert abs(grown.duration() - 2.25) < 1e-4
                clamped = resize_silence_clip(rep_clips[1], "start", 2.0)
                assert abs(clamped.duration() - 0.05) < 1e-4

                # Replace entire clip with exact-duration silence
                rep_full = replace_clip_with_silence([base_audio], base_audio.id)
                assert len(rep_full) == 1 and rep_full[0].is_silence
                assert abs(rep_full[0].duration() - 4.0) < 1e-4

                # Hidden silence anchors preserve silence clips when markers are hidden
                anchors = capture_hidden_silence_anchors(ins_clips)
                visible_only = [c for c in ins_clips if not c.is_silence]
                restored = reinterleave_hidden_silences(visible_only, anchors)
                assert len(restored) == 3 and restored[1].is_silence and abs(restored[1].duration() - 0.5) < 1e-6

                # Preview segments & FFmpeg command generate anullsrc for silence (no None path)
                sil_proj = AssemblyProject(title="GapExportTest", clips=ins_clips)
                segs, seg_offsets = resolve_playable_preview_segments(sil_proj.clips, base_dir=proj_dir)
                assert len(segs) == 3 and segs[1].get("is_silence") is True and len(seg_offsets) == 3
                cmd = build_preview_ffmpeg_command(segs, proj_dir / "sil_preview.wav", ffmpeg_exe="ffmpeg")
                assert cmd is not None and any("anullsrc" in str(arg) for arg in cmd)

                # DAW/NLE exports emit clean timeline gaps (zero dummy silence files); script omits silence
                rpp_out = proj_dir / "sil_test.rpp"
                edl_out = proj_dir / "sil_test.edl"
                xml_out = proj_dir / "sil_test.fcpxml"
                export_assembly_reaper_rpp(sil_proj, rpp_out, base_dir=proj_dir)
                export_assembly_edl(sil_proj, edl_out, base_dir=proj_dir)
                export_assembly_fcpxml(sil_proj, xml_out, base_dir=proj_dir)
                rpp_txt = rpp_out.read_text(encoding="utf-8")
                assert "POSITION 2.5000" in rpp_txt and "silence" not in rpp_txt.lower()
                edl_txt = edl_out.read_text(encoding="utf-8")
                assert "00:00:02:15" in edl_txt or "00:00:02:14" in edl_txt
                assert "silence" not in edl_txt.lower()
                xml_txt = xml_out.read_text(encoding="utf-8")
                assert 'offset="2.500s"' in xml_txt and "silence" not in xml_txt.lower()
                script_lines = format_broadcast_script_lines(sil_proj)
                assert all("silence" not in ln.lower() for ln in script_lines)

                # Adaptive high-contrast I-beam cursor & outer-frame Side-by-Side geometry
                from ui_window_helpers import (
                    compute_inner_geometry_for_outer_rect,
                    get_adaptive_ibeam_cursor,
                )

                assert get_adaptive_ibeam_cursor("light") is not None
                assert get_adaptive_ibeam_cursor("dark") is not None
                assert get_adaptive_ibeam_cursor("high_contrast") is not None
                ix, iy, iw, ih = compute_inner_geometry_for_outer_rect(
                    target_rect=(0, 0, 960, 1040),
                    frame_margins=(8, 32, 8, 8),
                    avail_rect=(0, 0, 1920, 1040),
                )
                assert ix == 8 and iy == 32
                assert iw == 944 and ih == 1000
                # Outer frame stays strictly inside available work area (title bar never clipped off top)
                assert (iy - 32) >= 0 and (iy + ih + 8) <= 1040

                # Milestone 4.7: Streaming PCM DSP helpers, Play Around Edit & Shift+Space shortcut
                from assembly.streaming_player import (
                    apply_boundary_fades_pcm16,
                    build_atempo_filter_chain,
                    compute_play_around_edit_window,
                    synthesize_silence_pcm16,
                )

                assert build_atempo_filter_chain(1.0) == ""
                assert build_atempo_filter_chain(1.5) == "atempo=1.5000"
                assert build_atempo_filter_chain(2.5) == "atempo=2.0,atempo=1.2500"
                assert build_atempo_filter_chain(0.4) == "atempo=0.5,atempo=0.8000"

                sil_pcm = synthesize_silence_pcm16(0.5, sample_rate=8000, channels=2)
                assert len(sil_pcm) == 4000 * 2 * 2 and sil_pcm == b"\x00" * len(sil_pcm)

                tone_pcm = struct.pack("<hh", 16000, -16000) * 1000
                faded_pcm = apply_boundary_fades_pcm16(
                    tone_pcm, sample_rate=8000, channels=2, fade_in_ms=10, fade_out_ms=10
                )
                assert len(faded_pcm) == len(tone_pcm)
                first_l, first_r = struct.unpack_from("<hh", faded_pcm, 0)
                mid_l, mid_r = struct.unpack_from("<hh", faded_pcm, 500 * 4)
                assert abs(first_l) < 1000 and abs(mid_l) == 16000 and abs(mid_r) == 16000

                assert compute_play_around_edit_window(10.0, 30.0, preroll_sec=1.75, postroll_sec=1.75) == (8.25, 11.75)
                assert compute_play_around_edit_window(0.5, 30.0, preroll_sec=1.75, postroll_sec=1.75) == (0.0, 2.25)
                assert compute_play_around_edit_window(29.5, 30.0, preroll_sec=1.75, postroll_sec=1.75) == (27.75, 30.0)

                ws_keep._preview_wav_path = str(synth_wav)
                ws_keep._preview_offsets = [{"clip_id": "c1", "timeline_start": 0.0, "timeline_end": 20.0}]
                ws_keep._last_edit_anchor_sec = 10.0
                ws_keep.preview_timeline.canvas.position = 10.0
                aud_s, aud_e = ws_keep.play_around_edit()
                assert abs(aud_s - 8.25) < 1e-3 and abs(aud_e - 11.75) < 1e-3
                assert ws_keep._clip_stop_at_ms == 11750

                assert any(
                    s.action_id == "sb_play_around_edit" and s.default_seq == "Shift+Space"
                    for s in SHORTCUT_DEFINITIONS
                )

                # --- Milestone 4.8: Soft-Cuts & Inline Long-Pause Indicators ---
                from assembly.model import CLIP_TYPE_AUDIO
                from assembly.cut_pause_ops import (
                    capture_hidden_soft_cut_anchors,
                    detect_long_pauses_in_clip,
                    permanently_remove_soft_cut_clip,
                    reinterleave_hidden_soft_cuts,
                    restore_soft_cut_clip,
                    shorten_all_long_pauses_in_clips,
                    soft_cut_clip_by_id,
                    trim_single_pause_in_clips,
                )

                pause_clip = AssemblyClip(
                    id="pause_c1",
                    clip_type=CLIP_TYPE_AUDIO,
                    source_audio=str(synth_wav),
                    source_audio_abs=str(synth_wav),
                    start=0.0,
                    end=6.0,
                    speaker="Host",
                    text="Hello world again",
                    words=[
                        {"word": "Hello", "start": 0.0, "end": 0.5},
                        {"word": "world", "start": 2.3, "end": 2.8},
                        {"word": "again", "start": 4.4, "end": 5.0},
                    ],
                )
                pauses = detect_long_pauses_in_clip(pause_clip, threshold_sec=1.0)
                assert len(pauses) == 2
                assert pauses[0]["label"] == "[1.8s]" and pauses[1]["label"] == "[1.6s]"

                # Single pause trim
                trimmed_one, saved_one = trim_single_pause_in_clips(
                    [pause_clip], "pause_c1", pauses[0]["gap_start"], pauses[0]["gap_end"], target_sec=0.35
                )
                assert len(trimmed_one) == 2 and saved_one > 1.4

                # Batch pause shortening
                shortened, cnt, total_saved = shorten_all_long_pauses_in_clips(
                    [pause_clip], threshold_sec=1.0, target_sec=0.35
                )
                assert cnt == 2 and len(shortened) == 3 and total_saved > 2.5

                # Soft-cut lifecycle: mark -> zero duration & skipped in preview -> hidden anchors -> restore -> purge
                sc_list = soft_cut_clip_by_id(trimmed_one, trimmed_one[0].id)
                assert sc_list[0].is_soft_cut is True
                assert sc_list[0].duration() == 0.0
                segs_sc, offs_sc = resolve_playable_preview_segments(sc_list)
                assert len(segs_sc) == 1 and offs_sc[0]["clip_id"] == trimmed_one[1].id

                anchors_sc = capture_hidden_soft_cut_anchors(sc_list)
                assert len(anchors_sc) == 1
                reint_sc = reinterleave_hidden_soft_cuts([sc_list[1]], anchors_sc)
                assert len(reint_sc) == 2 and reint_sc[0].is_soft_cut is True

                restored_sc = restore_soft_cut_clip(sc_list, sc_list[0].id, auto_heal=False)
                assert restored_sc[0].is_soft_cut is False and restored_sc[0].duration() > 0.0

                purged_sc = permanently_remove_soft_cut_clip(sc_list, sc_list[0].id)
                assert len(purged_sc) == 1 and purged_sc[0].id == trimmed_one[1].id

                # Script editor rendering: pause badges & strikethrough soft-cuts cleanly excluded from reconciliation/copy
                ws_keep.script_editor.set_show_long_pauses(True)
                ws_keep.script_editor.set_show_deleted_cuts(True)
                ws_keep.script_editor.load_clips([sc_list[0], pause_clip])
                doc_txt = ws_keep.script_editor.toPlainText()
                assert "[1.8s]" in doc_txt and "[1.6s]" in doc_txt
                rec_48 = ws_keep.script_editor.reconcile_to_clips()
                assert any(c.is_soft_cut for c in rec_48)
                assert all("[1.8s]" not in c.text for c in rec_48)

                # Hide deleted cuts -> hidden from editor text, preserved on reconcile
                ws_keep.script_editor.set_show_deleted_cuts(False)
                rec_hidden = ws_keep.script_editor.reconcile_to_clips()
                assert any(c.is_soft_cut for c in rec_hidden)

                # Verify Option C preference key round-trips
                ws_keep.set_view_panel_visible("deleted_cuts", True, persist=False)
                ws_keep.set_view_panel_visible("long_pauses", False, persist=False)
                st_48 = ws_keep.get_view_panel_states()
                assert st_48["deleted_cuts"] is True and st_48["long_pauses"] is False

                # --- Inline word-delete (no spurious line break) & Standard Window auto-paragraphing ---
                from assembly.cut_pause_ops import compute_auto_paragraph_break_indices

                # 1) Same-speaker clips split by word deletion stay inline on 1 line (no newline)
                ws_keep.script_editor.set_show_long_pauses(False)
                ws_keep.script_editor.set_show_deleted_cuts(False)
                ws_keep.script_editor.load_clips(trimmed_one)
                assert "\n" not in ws_keep.script_editor.toPlainText().strip()

                # With deleted cuts revealed, soft-cut renders inline on the same line too
                ws_keep.script_editor.set_show_deleted_cuts(True)
                sc_inline = AssemblyClip.from_dict({**sc_list[0].to_dict(), "inline_continuation": True})
                ws_keep.script_editor.load_clips([trimmed_one[0], sc_inline, trimmed_one[1]])
                assert "\n" not in ws_keep.script_editor.toPlainText().strip()

                # 2) Long same-speaker clip auto-breaks at sentence boundary following Standard Window rules
                from assembly.script_editor import _load_standard_paragraph_settings

                saved_mw, _saved_st = _load_standard_paragraph_settings()
                break_at = max(69, saved_mw + 2)
                total_w = break_at + 40
                long_words = []
                t_w = 0.0
                for wi in range(total_w):
                    w_txt = "sentence." if wi == break_at else "word"
                    long_words.append({"word": w_txt, "start": round(t_w, 3), "end": round(t_w + 0.2, 3)})
                    t_w += 0.25
                auto_idx = compute_auto_paragraph_break_indices(long_words, min_words=saved_mw, silence_threshold=3.0)
                assert (break_at + 1) in auto_idx
                long_clip = AssemblyClip(
                    id="long_para_c1",
                    clip_type=CLIP_TYPE_AUDIO,
                    source_audio=str(synth_wav),
                    source_audio_abs=str(synth_wav),
                    start=0.0,
                    end=t_w,
                    speaker="Host",
                    text=" ".join(w["word"] for w in long_words),
                    words=long_words,
                )
                ws_keep.script_editor.load_clips([long_clip])
                assert "\n" in ws_keep.script_editor.toPlainText()
                rec_long = ws_keep.script_editor.reconcile_to_clips()
                assert len(rec_long) == 1 and rec_long[0].id == "long_para_c1"

                # --- Milestone 4.9: Room Tone Fill & EBU R128 Loudness Leveling ---
                from assembly.audio_polish import (
                    apply_gain_db_pcm16,
                    build_per_file_gain_map,
                    build_room_tone_ffmpeg_filter,
                    compute_clip_gain_db,
                    normalize_source_key,
                    resolve_room_tone_spec,
                    synthesize_room_tone_loop_pcm16,
                )
                from assembly.exporter import build_rough_cut_ffmpeg_command

                # Crossfaded room-tone loop synthesis (0.2s sample -> 1.0s looped PCM)
                rt_sample = struct.pack("<hh", 1200, -1200) * 1600  # 0.2s @ 8kHz stereo
                rt_looped = synthesize_room_tone_loop_pcm16(
                    rt_sample, 1.0, sample_rate=8000, channels=2, crossfade_ms=25, boundary_fade_ms=10
                )
                assert len(rt_looped) == 8000 * 2 * 2
                mid_rt_l, mid_rt_r = struct.unpack_from("<hh", rt_looped, 4000 * 4)
                assert abs(mid_rt_l) > 500 and abs(mid_rt_r) > 500

                # Loudness gain math & PCM16 gain scaling with saturation guard
                assert compute_clip_gain_db(-22.0, -16.0) == 6.0
                assert compute_clip_gain_db(-50.0, -16.0) == 18.0  # clamped
                assert compute_clip_gain_db(-68.0, -16.0) == 0.0   # silence guard
                boosted = apply_gain_db_pcm16(struct.pack("<hh", 1000, 25000), 6.0206)
                b_l, b_r = struct.unpack_from("<hh", boosted, 0)
                assert 1950 <= b_l <= 2050 and b_r == 32767

                # AssemblyProject round-trip & rough-cut FFmpeg filtergraph with room tone + per-clip volume + loudnorm
                rt_proj = AssemblyProject(
                    title="Polish Test",
                    clips=[
                        AssemblyClip(
                            id="rt_c1",
                            clip_type=CLIP_TYPE_AUDIO,
                            source_audio=str(synth_wav),
                            source_audio_abs=str(synth_wav),
                            start=0.0,
                            end=1.0,
                            speaker="Host",
                            text="One.",
                        ),
                        AssemblyClip.make_silence(0.8, clip_id="rt_sil"),
                    ],
                    room_tone={
                        "source_audio": str(synth_wav),
                        "source_audio_abs": str(synth_wav),
                        "start": 0.1,
                        "end": 0.6,
                        "duration": 0.5,
                        "enabled": True,
                    },
                    preview_normalize_loudness=True,
                    target_lufs=-16.0,
                    clip_lufs_cache={normalize_source_key(synth_wav): -22.0},
                )
                rt_roundtrip = AssemblyProject.from_dict(rt_proj.to_dict())
                assert rt_roundtrip.preview_normalize_loudness is True
                assert rt_roundtrip.target_lufs == -16.0
                rt_spec_ok = resolve_room_tone_spec(rt_roundtrip.room_tone)
                assert rt_spec_ok is not None and abs(rt_spec_ok["duration"] - 0.5) < 1e-3

                ff_cmd_49 = build_rough_cut_ffmpeg_command(
                    rt_roundtrip,
                    synth_wav.parent / "polish_out.wav",
                    normalize_loudness=True,
                    target_lufs=-16.0,
                )
                fc_str_49 = ff_cmd_49[ff_cmd_49.index("-filter_complex") + 1]
                assert "aloop=" in fc_str_49
                assert "volume=+6.00dB" in fc_str_49
                assert "loudnorm=I=-16.0" in fc_str_49

                # --- Milestone 4.11: Broadcast Script Formatting & Producer Notes ---
                import zipfile
                from assembly.model import CLIP_TYPE_NARRATION
                from assembly.script_formatting import (
                    build_comments_panel_items,
                    normalize_format_spans,
                    split_text_into_styled_runs,
                    toggle_format_on_spans,
                )
                from assembly.exporter import export_assembly_script_docx, export_assembly_script_pdf

                spans_411 = toggle_format_on_spans([], 0, 5, 20, bold=True)
                spans_411 = toggle_format_on_spans(spans_411, 6, 12, 20, italic=True, underline=True, highlight="yellow")
                runs_411 = split_text_into_styled_runs("Hello Anchor world!!", spans_411)
                assert runs_411[0]["bold"] is True and runs_411[0]["text"] == "Hello"
                assert any(r["italic"] and r["underline"] and r["highlight"] == "yellow" for r in runs_411)

                fmt_clip = AssemblyClip(
                    id="fmt_nar_1",
                    clip_type=CLIP_TYPE_NARRATION,
                    speaker="Host",
                    text="Hello Anchor world!!",
                    formatting=spans_411,
                    comments=[
                        {
                            "id": "cmt_test_1",
                            "text": "Punch the word Anchor on air",
                            "selected_text": "Anchor",
                            "start_char": 6,
                            "end_char": 12,
                            "author": "Producer",
                        }
                    ],
                )
                fmt_proj = AssemblyProject(title="Broadcast Script 411", clips=[fmt_clip])
                fmt_rt = AssemblyProject.from_dict(fmt_proj.to_dict())
                assert len(fmt_rt.clips[0].comments) == 1
                assert fmt_rt.clips[0].comments[0]["text"] == "Punch the word Anchor on air"
                assert len(fmt_rt.clips[0].formatting) == 2

                panel_items = build_comments_panel_items(fmt_rt.clips)
                assert len(panel_items) == 1 and panel_items[0]["comments"] == "Punch the word Anchor on air"

                docx_411 = synth_wav.parent / "script_411.docx"
                export_assembly_script_docx(fmt_rt, docx_411)
                assert docx_411.is_file()
                with zipfile.ZipFile(docx_411, "r") as zf:
                    assert "word/comments.xml" in zf.namelist()
                    cmt_xml = zf.read("word/comments.xml").decode("utf-8", errors="ignore")
                    doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
                    assert "Punch the word Anchor on air" in cmt_xml
                    assert "<w:b" in doc_xml and "<w:i" in doc_xml and "<w:u " in doc_xml and "<w:highlight " in doc_xml

                pdf_411 = synth_wav.parent / "script_411.pdf"
                export_assembly_script_pdf(fmt_rt, pdf_411)
                pdf_raw = pdf_411.read_bytes()
                assert pdf_raw.startswith(b"%PDF-1.4")
                assert b"Helvetica-BoldOblique" in pdf_raw
                assert b"Punch the word Anchor on air" in pdf_raw
            finally:
                ws_keep.cleanup()
                ws_keep.deleteLater()

        item.status = "PASS"
        item.message = "Story Builder model, clipboard, Descript canvas, preview & multi-track/script exports verified."
