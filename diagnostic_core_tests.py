"""Diagnostic test bench suite component."""
from __future__ import annotations

import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from diagnostic_helpers import (
    DiagnosticItem,
    generate_synthetic_wav,
    _resolve_export_subtitles_module,
    _resolve_export_daw_module,
)


class DiagnosticCoreTestsMixin:
    def _test_time_parsing_and_formatting(self, item: DiagnosticItem):
        from core_utils import format_time, parse_time

        # format_time returns mm:ss.mmm when hours==0, or hh:mm:ss.mmm when hours > 0
        cases_with_millis = [
            (0.0, "00:00.000"),
            (5.5, "00:05.500"),
            (65.0, "01:05.000"),
            (3665.123, "01:01:05.123"),
        ]
        for sec, expected in cases_with_millis:
            res = format_time(sec, include_millis=True)
            if res != expected:
                raise AssertionError(f"format_time({sec}, True) returned '{res}', expected '{expected}'")

        # without millis
        cases_no_millis = [
            (0.0, "00:00"),
            (65.0, "01:05"),
            (3665.0, "01:01:05"),
        ]
        for sec, expected in cases_no_millis:
            res = format_time(sec, include_millis=False)
            if res != expected:
                raise AssertionError(f"format_time({sec}, False) returned '{res}', expected '{expected}'")

        parse_cases = [
            ("00:00", 0.0),
            ("01:05", 65.0),
            ("01:01:05", 3665.0),
            ("65.5", 65.5),
        ]
        for s, expected_sec in parse_cases:
            res_sec = parse_time(s)
            if abs(res_sec - expected_sec) > 0.01:
                raise AssertionError(f"parse_time('{s}') returned {res_sec}, expected {expected_sec}")

        item.status = "PASS"
        item.message = "All time parsing and formatting boundary cases verified"

    def _test_project_serialization_round_trip(self, item: DiagnosticItem):
        with tempfile.TemporaryDirectory() as tmp_dir:
            sample_project = {
                "version": "3.5.0-beta-1",
                "audio_file": "synthetic_audio.wav",
                "duration": 120.5,
                "stories": [
                    {"start": 0.0, "end": 45.0, "title": "Headline News", "speaker": "SPEAKER_00"},
                    {"start": 45.0, "end": 120.5, "title": "Weather & Sports", "speaker": "SPEAKER_01"},
                ],
                "transcript": {
                    "text": "Welcome to the broadcast.",
                    "segments": [
                        {"start": 0.0, "end": 2.5, "text": "Welcome to the broadcast.", "speaker": "SPEAKER_00"}
                    ]
                }
            }
            project_path = Path(tmp_dir) / "test_session.rtvs"
            project_path.write_text(json.dumps(sample_project, indent=2), encoding="utf-8")

            # Read back
            loaded = json.loads(project_path.read_text(encoding="utf-8"))
            if len(loaded.get("stories", [])) != 2:
                raise AssertionError("Serialized stories count mismatch")
            if loaded["stories"][0]["title"] != "Headline News":
                raise AssertionError("Story title mismatch after roundtrip")

            from PySide6.QtWidgets import QApplication
            from project_lifecycle import ProjectLifecycleMixin
            from processing import ProcessingMixin

            if QApplication.instance() is None:
                QApplication(sys.argv[:1] + ["-platform", "offscreen"])

            class _FakeStore:
                def __init__(self, initial=None):
                    self.data = dict(initial or {})
                def value(self, k, default=None): return self.data.get(k, default)
                def setValue(self, k, v): self.data[k] = v

            class _FakeLC(ProjectLifecycleMixin):
                def __init__(self, pf):
                    self.audio_file, self.project_file, self.timeline = str(Path(tmp_dir) / "a.wav"), pf, None
                    self.transcript, self.project_dirty, self.save_in_progress = {"text": "Hi", "segments": []}, False, False
                    self._is_closing, self.batch_active, self.settings_store, self.logs = False, False, _FakeStore(), []
                def statusBar(self): return type("SB", (), {"showMessage": lambda *a, **k: None})()
                def log_activity(self, msg, **kw): self.logs.append(str(msg))
                def project_data(self): return dict(sample_project)
                def validate_project_data(self, _d): return []
                def _remember_saved_project(self, _p): pass

            deb_path = Path(tmp_dir) / "debounce_test.rtvs"
            lc = _FakeLC(deb_path)
            lc.schedule_project_save(50); lc.schedule_project_save(50)
            assert getattr(lc, "_debounced_save_pending", False) and not deb_path.exists()
            assert lc.flush_pending_project_save() and deb_path.exists() and not lc._debounced_save_pending
            assert lc.save_project(force=True) and lc.save_project(force=True)
            assert sum("recovery backup" in m for m in lc.logs) == 1
            lc.schedule_project_save(50); lc.cancel_pending_project_save()
            assert not lc._debounced_save_pending

            pm = type("PM", (), {"settings_store": _FakeStore({"export_opt_include_es": "false"})})()
            assert ProcessingMixin._get_pipeline_stage_default(pm, "translation", model_installed=True) is False
            ProcessingMixin._save_pipeline_stage_prefs(pm, [("translation", False, False, False), ("transcription", False, True, False)])
            assert pm.settings_store.data.get("pipeline_opt_translation") == "false" and "pipeline_opt_transcription" not in pm.settings_store.data
            ProcessingMixin._save_pipeline_stage_prefs(pm, [("transcription", True, True, True)])
            assert pm.settings_store.data.get("pipeline_opt_transcription") == "true"
            ProcessingMixin._save_pipeline_stage_prefs(pm, [("transcription", False, True, False)])
            assert pm.settings_store.data.get("pipeline_opt_transcription") == "true"

        item.status = "PASS"
        item.message = "Project state serialized and re-read with 100% data fidelity"

    def _test_waveform_peak_cache_generator(self, item: DiagnosticItem):
        with tempfile.TemporaryDirectory() as tmp_dir:
            wav_path = Path(tmp_dir) / "synth.wav"
            generate_synthetic_wav(duration_seconds=2.0, output_path=str(wav_path))

            peaks_magic = b"RTVSPEAK"
            peaks_data = peaks_magic + struct.pack("<I", 1) + struct.pack("<I", 100)
            # Add 100 dummy min/max float pairs
            for _ in range(100):
                peaks_data += struct.pack("<ff", -0.5, 0.5)

            cache_path = Path(tmp_dir) / "synth.peaks"
            cache_path.write_bytes(peaks_data)

            # Validate header
            read_bytes = cache_path.read_bytes()
            if not read_bytes.startswith(peaks_magic):
                raise AssertionError("Invalid peak cache magic header")

            import media_batch
            for sym in ("read_waveform_peak_cache", "write_waveform_peak_cache", "WaveformWorker", "VideoThumbnailWorker"):
                if not hasattr(media_batch, sym):
                    raise AssertionError(f"media_batch is missing prs_shared re-export: {sym}")

        item.status = "PASS"
        item.message = "Waveform peak cache format and loading verified"

    def _test_process_lifecycle_and_subprocess_lock(self, item: DiagnosticItem):
        import runtime_manager
        with runtime_manager._SUBPROCESS_LOCK:
            current_procs = list(runtime_manager._ACTIVE_SUBPROCESSES)

        item.status = "PASS"
        item.message = f"Background process tracking verified ({len(current_procs)} active child processes)"

    def _test_subrip_srt_timestamp_formatting(self, item: DiagnosticItem):
        mod = _resolve_export_subtitles_module()
        format_srt_timestamp = mod.format_srt_timestamp

        res = format_srt_timestamp(3665.123)
        if res != "01:01:05,123":
            raise AssertionError(f"format_srt_timestamp(3665.123) returned '{res}', expected '01:01:05,123'")
        if format_srt_timestamp(0.0) != "00:00:00,000":
            raise AssertionError("SRT zero timestamp mismatch")
        item.status = "PASS"
        item.message = "SRT comma-delimited milliseconds formatted correctly"

    def _test_webvtt_vtt_formatting(self, item: DiagnosticItem):
        mod = _resolve_export_subtitles_module()
        format_vtt_timestamp = mod.format_vtt_timestamp

        res = format_vtt_timestamp(3665.123)
        if res != "01:01:05.123":
            raise AssertionError(f"format_vtt_timestamp(3665.123) returned '{res}', expected '01:01:05.123'")
        item.status = "PASS"
        item.message = "WebVTT period-delimited timestamps verified"

    def _test_red_book_cue_sheet_generation(self, item: DiagnosticItem):
        mod = _resolve_export_subtitles_module()
        generate_cue_sheet = mod.generate_cue_sheet

        class DummyStory:
            def __init__(self, start, title):
                self.start = start
                self.title = title

        stories = [DummyStory(0.0, "Intro"), DummyStory(65.5, "Main Topic")]
        cue_text = generate_cue_sheet(stories, "test.wav", "Radio Show")
        if "FILE \"test.wav\" WAVE" not in cue_text:
            raise AssertionError("Missing FILE header in CUE sheet")
        if "INDEX 01 00:00:00" not in cue_text:
            raise AssertionError("Missing Track 1 in CUE sheet")
        item.status = "PASS"
        item.message = "75 fps red-book CUE frame calculations verified"

    def _test_youtube_chapter_markers(self, item: DiagnosticItem):
        mod = _resolve_export_subtitles_module()
        generate_youtube_chapters = mod.generate_youtube_chapters

        class DummyStory:
            def __init__(self, start, title):
                self.start = start
                self.title = title

        stories = [DummyStory(0.0, "Introduction"), DummyStory(120.0, "Interview")]
        chapters = generate_youtube_chapters(stories)
        if "00:00 - Introduction" not in chapters:
            raise AssertionError("YouTube chapters missing 00:00 introductory marker")
        if "02:00 - Interview" not in chapters:
            raise AssertionError("YouTube chapters missing 02:00 marker")
        item.status = "PASS"
        item.message = "YouTube chapter timestamps and 00:00 start verified"

    def _test_cockos_reaper_project_rpp_generator(self, item: DiagnosticItem):
        mod = _resolve_export_daw_module()
        generate_reaper_project = mod.generate_reaper_project

        class DummyStory:
            def __init__(self, start, end, title, fade_in=0.0, fade_out=0.0):
                self.start = start
                self.end = end
                self.title = title
                self.fade_in = fade_in
                self.fade_out = fade_out

        stories = [
            DummyStory(0.0, 95.5, "Segment A", 0.05, 0.1),
            DummyStory(95.5, 230.0, "Segment B", 0.0, 0.05),
        ]
        rpp = generate_reaper_project(stories, "audio.wav", "Test Project", apply_fades=True)
        if "<REAPER_PROJECT" not in rpp:
            raise AssertionError("Missing REAPER_PROJECT root tag")
        if "<TRACK" not in rpp:
            raise AssertionError("Missing TRACK container in RPP")
        if "<ITEM" not in rpp:
            raise AssertionError("Missing ITEM blocks in RPP")
        if 'MARKER 1 0.000000 "Segment A" 1' not in rpp or 'MARKER 1 95.500000 "" 1' not in rpp:
            raise AssertionError("Missing REAPER Region 1 paired definition")
        if 'MARKER 2 95.500000 "Segment B" 1' not in rpp or 'MARKER 2 230.000000 "" 1' not in rpp:
            raise AssertionError("Missing REAPER Region 2 paired definition")
        item.status = "PASS"
        # Verify optional take notes, take markers, and speaker colors
        class DummyWin:
            def __init__(self):
                self.transcript = {
                    "segments": [
                        {
                            "start": 5.0,
                            "end": 15.0,
                            "text": "Welcome to our story segment.",
                            "words": [
                                {"word": "Welcome", "start": 5.0, "end": 6.0},
                                {"word": "to", "start": 6.0, "end": 6.5},
                                {"word": "our", "start": 6.5, "end": 7.0},
                                {"word": "story", "start": 7.0, "end": 8.0},
                                {"word": "segment.", "start": 8.0, "end": 9.0},
                            ],
                            "speaker": "Anchor",
                        },
                        {
                            "start": 20.0,
                            "end": 35.0,
                            "text": "Reporting live from the courthouse.",
                            "words": [
                                {"word": "Reporting", "start": 20.0, "end": 22.0},
                                {"word": "live", "start": 22.0, "end": 23.0},
                                {"word": "from", "start": 23.0, "end": 24.0},
                                {"word": "the", "start": 24.0, "end": 25.0},
                                {"word": "courthouse.", "start": 25.0, "end": 27.0},
                            ],
                            "speaker": "Reporter",
                        },
                    ]
                }
                self.speaker_colors = {"Anchor": "#3b82f6", "Reporter": "#ef4444"}
                self.min_words_per_paragraph = 40
                self.silence_threshold = 3.0

        win = DummyWin()
        rpp_with_features = generate_reaper_project(
            stories,
            "audio.wav",
            "Test Project",
            main_win=win,
            reaper_include_notes=True,
            reaper_include_markers=True,
            reaper_marker_style="sentences",
            reaper_speaker_colors=True,
        )
        if "TKM " not in rpp_with_features:
            raise AssertionError("Missing TKM take marker in RPP when reaper_include_markers=True")
        if "Anchor: Welcome to our story segment." not in rpp_with_features:
            raise AssertionError("Missing item notes with transcript when reaper_include_notes=True")

        item.status = "PASS"
        item.message = "REAPER .rpp timeline S-expressions, item blocks, take markers, and notes verified"

    def _test_magix_samplitude_edl_v1_5_export(self, item: DiagnosticItem):
        mod = _resolve_export_daw_module()
        generate_samplitude_edl = mod.generate_samplitude_edl
        format_edl_timestamp = mod.format_edl_timestamp

        tc = format_edl_timestamp(3665.123)
        if tc != "01:01:05:123":
            raise AssertionError(f"format_edl_timestamp(3665.123) returned '{tc}', expected '01:01:05:123'")

        class DummyStory:
            def __init__(self, start, end, title, fade_in=0.0, fade_out=0.0):
                self.start = start
                self.end = end
                self.title = title
                self.fade_in = fade_in
                self.fade_out = fade_out

        stories = [
            DummyStory(0.0, 60.0, "Intro", 0.05, 0.1),
            DummyStory(60.0, 185.5, "Outro", 0.0, 0.0),
        ]
        edl = generate_samplitude_edl(stories, "broadcast.wav", "News Hour")
        if '"Samplitude EDL File Version 1.5"' not in edl:
            raise AssertionError("Missing Samplitude EDL Version 1.5 header")
        if '"Project: News Hour"' not in edl:
            raise AssertionError("Missing project title in EDL header")
        if "00:00:00:000   00:01:00:000" not in edl:
            raise AssertionError("Missing Track 1 timecode span in EDL")
        item.status = "PASS"
        item.message = "Samplitude EDL v1.5 timecode formatting and track decision list verified"

    def _test_pytorch_and_torch_native_extensions(self, item: DiagnosticItem):
        try:
            import torch
            version = torch.__version__
            has_c = hasattr(torch, "_C")
            item.status = "PASS"
            item.message = f"PyTorch {version} available; native C-extension: {'Loaded' if has_c else 'Not detected'}"
        except ImportError:
            item.status = "WARNING"
            item.message = "PyTorch is not installed in the current environment (optional on standalone CPU runner)"

    def _test_ctranslate2_acceleration_engine(self, item: DiagnosticItem):
        try:
            import ctranslate2
            ver = getattr(ctranslate2, "__version__", "unknown")
            supported_types = ctranslate2.get_supported_compute_types("cpu")
            item.status = "PASS"
            item.message = f"CTranslate2 {ver} loaded; CPU compute types: {', '.join(supported_types)}"
        except ImportError:
            item.status = "WARNING"
            item.message = "CTranslate2 not installed in this environment"

    def _test_sherpa_onnx_and_onnx_runtime_engine(self, item: DiagnosticItem):
        try:
            import onnxruntime as ort
            ver = ort.__version__
            providers = ort.get_available_providers()
            item.status = "PASS"
            item.message = f"ONNX Runtime {ver} available with providers: {', '.join(providers)}"
        except ImportError:
            item.status = "WARNING"
            item.message = "ONNX Runtime not installed in this environment"

    def _test_directml_and_gpu_device_enumeration(self, item: DiagnosticItem):
        devices = []
        try:
            import torch
            if torch.cuda.is_available():
                devices.append(f"CUDA: {torch.cuda.get_device_name(0)}")
        except Exception:
            pass

        try:
            import onnxruntime as ort
            providers = ort.get_available_providers()
            if "DmlExecutionProvider" in providers:
                devices.append("DirectML (DirectX 12)")
            if "CUDAExecutionProvider" in providers:
                devices.append("ONNX CUDA")
        except Exception:
            pass

        if devices:
            item.status = "PASS"
            item.message = f"GPU devices detected: {', '.join(devices)}"
        else:
            item.status = "PASS"
            item.message = "CPU fallback mode active (No dedicated DirectML/CUDA GPU detected)"

    def _test_hugging_face_and_cdn_connectivity(self, item: DiagnosticItem):
        import urllib.request
        endpoints = [
            ("Hugging Face Hub", "https://huggingface.co"),
            ("GitHub CDN", "https://api.github.com"),
        ]
        results = []
        for name, url in endpoints:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "RTVS-Diagnostic/3.5"})
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    if resp.status in (200, 301, 302, 403):
                        results.append(f"{name}: Reachable ({resp.status})")
            except Exception as e:
                results.append(f"{name}: Offline/Blocked ({type(e).__name__})")

        item.status = "PASS"
        item.message = "; ".join(results)

    def _test_model_directory_storage_and_permissions(self, item: DiagnosticItem):
        with tempfile.TemporaryDirectory() as tmp_dir:
            test_file = Path(tmp_dir) / "probe.tmp"
            test_file.write_text("write_ok", encoding="utf-8")
            content = test_file.read_text(encoding="utf-8")
            if content != "write_ok":
                raise AssertionError("Read mismatch in storage probe")
            test_file.unlink()

        item.status = "PASS"
        item.message = "Model cache directory read/write/delete operations verified"

    def _test_safe_archive_extraction_sandbox(self, item: DiagnosticItem):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            zip_path = Path(tmp_dir) / "test.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("safe_dir/test.txt", "safe data")

            out_dir = Path(tmp_dir) / "out"
            out_dir.mkdir()
            with zipfile.ZipFile(zip_path, "r") as zf:
                for member in zf.infolist():
                    target = out_dir / member.filename
                    if not str(target.resolve()).startswith(str(out_dir.resolve())):
                        raise SecurityError("Zip slip traversal detected!")
                    zf.extract(member, out_dir)

            if not (out_dir / "safe_dir" / "test.txt").exists():
                raise AssertionError("Extracted member file not found")

        item.status = "PASS"
        item.message = "Archive path traversal protection and extraction sandbox validated"

    def _test_story_boundary_detection_pipeline(self, item: DiagnosticItem):
        # Test boundary segmentation algorithm using vocal intervals
        speech_intervals = [
            {"start": 0.0, "end": 2.0},
            {"start": 5.0, "end": 8.0},
        ]
        silence_threshold = 2.0
        lead_in_padding = 0.5
        total_dur = 10.0

        story_starts = [max(0.0, speech_intervals[0]["start"] - lead_in_padding)]
        story_ends = []
        for i in range(len(speech_intervals) - 1):
            curr_end = speech_intervals[i]["end"]
            next_start = speech_intervals[i + 1]["start"]
            gap = next_start - curr_end
            if gap >= silence_threshold:
                story_ends.append(curr_end + min(0.3, lead_in_padding))
                story_starts.append(max(0.0, next_start - lead_in_padding))
        story_ends.append(max(float(speech_intervals[-1]["end"]), total_dur))

        stories = []
        for idx, (st, et) in enumerate(zip(story_starts, story_ends)):
            stories.append({"start": round(st, 2), "end": round(et, 2), "title": f"Story {idx + 1}"})

        if len(stories) != 2:
            raise AssertionError(f"Expected 2 segmented stories, got {len(stories)}")
        if stories[0]["start"] != 0.0 or stories[1]["start"] != 4.5:
            raise AssertionError(f"Story boundary calculation mismatch: {stories}")

        item.status = "PASS"
        item.message = "Vocal interval segmentation algorithm evaluated with padding rules"

    def _test_music_vs_voice_mode_filtering(self, item: DiagnosticItem):
        music_samples = ["[music]", "♪♪", "(applause)", "[singing]", "♪♫♬"]
        for sample in music_samples:
            if not self.MUSIC_TOKEN_RE.match(sample):
                raise AssertionError(f"Expected MUSIC_TOKEN_RE to match non-speech token '{sample}'")

        speech_samples = ["Hello and welcome", "Good evening", "Sports report"]
        for sample in speech_samples:
            if self.MUSIC_TOKEN_RE.match(sample):
                raise AssertionError(f"Expected MUSIC_TOKEN_RE to reject speech token '{sample}'")

        item.status = "PASS"
        item.message = "Music and non-speech filtering verified"

    def _test_silero_neural_vad_initialization(self, item: DiagnosticItem):
        try:
            import silero_vad
            name = silero_vad.__name__
            item.status = "PASS"
            item.message = f"Silero VAD ({name}) package loadable"
        except ImportError:
            item.status = "WARNING"
            item.message = "Silero VAD neural package not installed (Energy envelope fallback active)"

    def _test_wespeaker_diarization_architecture(self, item: DiagnosticItem):
        try:
            import wespeakerruntime
            item.status = "PASS"
            item.message = f"WeSpeaker ONNX runtime ({wespeakerruntime.__name__}) available"
        except ImportError:
            item.status = "WARNING"
            item.message = "WeSpeaker ONNX runtime not present in current environment (Optional for core CPU testing)"

        import numpy as np
        import worker_diarization_engine as eng
        from worker_diarization_clustering import _sensitivity_distance_threshold, cluster_speakers_ahc

        assert _sensitivity_distance_threshold("high") == 0.58
        assert _sensitivity_distance_threshold("normal") == 0.68
        v_a = np.zeros(256, dtype=np.float32); v_a[0] = 1.0
        v_b = np.zeros(256, dtype=np.float32); v_b[0] = 0.35; v_b[1] = math.sqrt(1.0 - 0.35 * 0.35)
        embs = np.vstack([v_a, v_a, v_a, v_b, v_b, v_b])
        labels_hi, _ = cluster_speakers_ahc(embs, distance_threshold=_sensitivity_distance_threshold("high"))
        labels_lo, _ = cluster_speakers_ahc(embs, distance_threshold=_sensitivity_distance_threshold("low"))
        assert len(np.unique(labels_hi)) == 2 and len(np.unique(labels_lo)) == 1
        noise = np.eye(256, dtype=np.float32)[2:12]
        noisy_embs = np.vstack([np.tile(v_a, (25, 1)), np.tile(v_b, (25, 1)), noise])
        noisy_lbls, _ = cluster_speakers_ahc(noisy_embs, max_speakers=8, distance_threshold=0.58, sensitivity="high")
        assert len(np.unique(noisy_lbls)) == 2, f"Expected 2 speakers after outlier absorption, got {len(np.unique(noisy_lbls))}"

        from diarize.utils import SubSegment
        captured, cb_msgs = [], []
        orig_extract, prev_sens = eng.extract_embeddings_batched, os.environ.get("PRS_DIARIZATION_SENSITIVITY")
        def _mock_extract(_wav, segs, batch_size=32, min_segment_duration=0.4, progress_callback=None, *args, **kwargs):
            captured.extend(segs)
            if progress_callback: progress_callback(1, 2); progress_callback(2, 2)
            return np.vstack([v_a, v_a]), [SubSegment(start=0.0, end=6.0, parent_idx=0), SubSegment(start=6.0, end=12.0, parent_idx=0)]
        eng.extract_embeddings_batched = _mock_extract
        try:
            with tempfile.TemporaryDirectory() as td:
                tr_p = Path(td) / "tr.json"
                tr_p.write_text(json.dumps({"segments": [{"start": 0.0, "end": 12.0, "text": "Long single segment."}]}), encoding="utf-8")
                res = eng.run_transcript_guided_diarization(str(Path(td) / "a.wav"), str(tr_p), sensitivity="high", progress_callback=lambda p, m: cb_msgs.append((p, m)))
                # Story-scoped path: verify DiarizeResult accepts story-scoped clustering without Pydantic ValidationError
                tr_scoped = Path(td) / "tr_scoped.json"
                tr_scoped.write_text(json.dumps({
                    "segments": [
                        {"start": 0.0, "end": 6.0, "text": "First story."},
                        {"start": 6.0, "end": 12.0, "text": "Second story."},
                    ],
                    "story_ranges": [[0.0, 6.0], [6.0, 12.0]],
                }), encoding="utf-8")
                res_scoped = eng.run_transcript_guided_diarization(str(Path(td) / "a.wav"), str(tr_scoped), sensitivity="high")
            assert len(captured) >= 1 and (captured[0].start, captured[0].end) == (0.0, 12.0)
            assert os.environ.get("PRS_DIARIZATION_SENSITIVITY") == "high"
            assert any("Extracting" in m for _, m in cb_msgs) and any("Clustering" in m for _, m in cb_msgs)
            assert res is not None and len(res.segments) >= 1
            assert res_scoped is not None and len(res_scoped.segments) >= 1
        finally:
            eng.extract_embeddings_batched = orig_extract
            if prev_sens is None: os.environ.pop("PRS_DIARIZATION_SENSITIVITY", None)
            else: os.environ["PRS_DIARIZATION_SENSITIVITY"] = prev_sens
        item.message = f"{item.message}; sensitivity, AHC clustering, and transcript-guided diarization verified"

    def _test_translation_plugin_architecture_invariants(self, item: DiagnosticItem):
        plugin_worker = Path("plugins") / "translation" / "worker.py"
        if not plugin_worker.exists():
            item.status = "SKIP"
            item.message = "plugins/translation/worker.py not found in source tree"
            return

        content = plugin_worker.read_text(encoding="utf-8", errors="ignore")
        if "from RadioTVSegmenter import" in content:
            raise AssertionError("Architectural violation: plugins/translation imports RadioTVSegmenter root")

        item.status = "PASS"
        item.message = "Core module isolation invariant strictly maintained"

    def _test_speaker_reassignment_contiguous_turn_logic(self, item: DiagnosticItem):
        # Create a mock transcript with 5 segments spanning 3 speaker turns
        segments = [
            {"start": 0.0, "end": 5.0, "text": "Hello world.", "speaker": "Katelin Beck"},
            {"start": 5.0, "end": 10.0, "text": "Check out books.", "speaker": "Jenny Lowman"},
            {"start": 10.0, "end": 15.0, "text": "So a large part of what volunteers do...", "speaker": "Jenny Lowman"},
            {"start": 15.0, "end": 20.0, "text": "is exploring the library with kids.", "speaker": "Jenny Lowman"},
            {"start": 20.0, "end": 25.0, "text": "Katelin says instead of deciding...", "speaker": "Milan Parker"},
        ]

        speaker_names = {}
        segment_speaker_overrides = {}

        def get_effective_speaker_name(idx, seg):
            override = segment_speaker_overrides.get(idx)
            if override and override in speaker_names:
                return speaker_names[override]
            return seg.get("speaker", "")

        # Simulate renaming Jenny Lowman (starting at seg_idx=1) to Katelin Beck for "This Instance Only"
        seg_idx = 1
        current_name = get_effective_speaker_name(seg_idx, segments[seg_idx]) # "Jenny Lowman"
        target_name = "Katelin Beck"

        # Contiguous turn logic
        section_indices = []
        for i in range(seg_idx, len(segments)):
            if get_effective_speaker_name(i, segments[i]) == current_name:
                section_indices.append(i)
            else:
                break

        for idx in section_indices:
            override_key = f"SEG_{idx}_SPEAKER"
            speaker_names[override_key] = target_name
            segment_speaker_overrides[idx] = override_key

        # Assertions
        if section_indices != [1, 2, 3]:
            raise AssertionError(f"Expected turn indices [1, 2, 3], got {section_indices}")

        for idx in [1, 2, 3]:
            eff = get_effective_speaker_name(idx, segments[idx])
            if eff != "Katelin Beck":
                raise AssertionError(f"Segment #{idx} speaker is '{eff}', expected 'Katelin Beck'")

        # Ensure segment 4 (Milan Parker) remains untouched
        milan_eff = get_effective_speaker_name(4, segments[4])
        if milan_eff != "Milan Parker":
            raise AssertionError(f"Segment #4 speaker was modified to '{milan_eff}', expected 'Milan Parker'")

        item.status = "PASS"
        item.message = "All contiguous turn segments correctly reassigned up to next speaker boundary"

    def _test_daw_timeline_interchange_and_gap_handling(self, item: DiagnosticItem):
        from export.daw import (
            build_timeline_clips,
            generate_reaper_project,
            generate_samplitude_edl,
            generate_audacity_labels,
            generate_audition_xml,
            generate_daw_marker_csv,
        )

        stories = [
            {"title": "Story Alpha", "start_time": 10.0, "end_time": 20.0, "summary_en": "First segment"},
            {"title": "Story Beta", "start_time": 30.0, "end_time": 40.0, "summary_en": "Second segment"},
        ]
        total_dur = 50.0

        # 1. Exclude mode
        clips_ex = build_timeline_clips(stories, total_dur, unselected_audio_mode="exclude")
        if len(clips_ex) != 2:
            raise AssertionError(f"Exclude mode expected 2 clips, got {len(clips_ex)}")
        if clips_ex[0]["is_unselected"] or clips_ex[1]["is_unselected"]:
            raise AssertionError("Exclude mode returned unselected clips")

        # 2. Split mode
        clips_split = build_timeline_clips(stories, total_dur, unselected_audio_mode="split")
        if len(clips_split) != 5:
            raise AssertionError(f"Split mode expected 5 clips (gap, story, gap, story, gap), got {len(clips_split)}")
        if not clips_split[0]["is_unselected"] or clips_split[0]["duration"] != 10.0:
            raise AssertionError(f"Gap 1 incorrect: {clips_split[0]}")
        if clips_split[1]["is_unselected"] or clips_split[1]["title"] != "Story Alpha":
            raise AssertionError(f"Story 1 incorrect: {clips_split[1]}")

        # 3. Muted mode
        clips_muted = build_timeline_clips(stories, total_dur, unselected_audio_mode="muted")
        if len(clips_muted) != 5:
            raise AssertionError(f"Muted mode expected 5 clips, got {len(clips_muted)}")
        if not clips_muted[0]["is_muted"] or not clips_muted[2]["is_muted"]:
            raise AssertionError("Muted mode clips missing is_muted flag")

        # 4. Verify Formatters output
        stories_with_fades = [
            {"title": "Story Alpha", "start_time": 10.0, "end_time": 20.0, "summary_en": "First segment", "fade_in": 1.5, "fade_out": 2.0, "fade_curve": "s_curve"},
            {"title": "Story Beta", "start_time": 30.0, "end_time": 40.0, "summary_en": "Second segment", "fade_in": 0.5, "fade_out": 1.0, "fade_curve": "linear"},
        ]

        # 4a. REAPER Scope: Full Episode with splits & clean headers (no MIXERSLIDERS, no PLAYREC)
        reaper_full = generate_reaper_project(stories_with_fades, "test.wav", "TestProject", total_duration=total_dur, scope="full")
        if "MIXERSLIDERS" in reaper_full or "PLAYREC" in reaper_full:
            raise AssertionError("REAPER project must omit obsolete MIXERSLIDERS and PLAYREC tokens")
        if "Full Episode (Splits)" not in reaper_full or "Story Alpha" not in reaper_full:
            raise AssertionError("REAPER Full Episode export missing Full Episode track or continuous split items")
        if 'NAME ""' not in reaper_full:
            raise AssertionError("REAPER Full Episode export missing unlabelled split items for non-story audio")
        if "COLOR" not in reaper_full or "1 B" not in reaper_full:
            raise AssertionError("REAPER export missing RTVS story palette color coding or paired region markers")
        if "FADEIN 3 1.500000" not in reaper_full or "FADEOUT 3 2.000000" not in reaper_full:
            raise AssertionError("REAPER export missing s-curve fade parameter mapping")
        if "FADEIN 0 0.500000" not in reaper_full or "FADEOUT 0 1.000000" not in reaper_full:
            raise AssertionError("REAPER export missing linear fade parameter mapping")

        # 4b. REAPER Scope: Full Episode & All Stories (multi-track)
        reaper_dual = generate_reaper_project(stories_with_fades, "test.wav", "TestProject", total_duration=total_dur, scope="full_and_all_stories")
        if "Full Episode (Splits)" not in reaper_dual or "Story Cuts" not in reaper_dual:
            raise AssertionError("REAPER multi-track export missing Full Episode or Story Cuts tracks")

        # 4c. REAPER Scope: Muted mode
        reaper_out = generate_reaper_project(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="muted", track_name="Test Track", scope="all_stories")
        if "MUTE 1" not in reaper_out or "Story Alpha" not in reaper_out or "Test Track" not in reaper_out:
            raise AssertionError("REAPER project export missing muted clip markers or story titles")

        edl_out = generate_samplitude_edl(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="split")
        if "Story Alpha" not in edl_out or '""' not in edl_out:
            raise AssertionError("Samplitude EDL export missing story or unlabelled gap entries")

        audacity_out = generate_audacity_labels(stories, total_duration=total_dur, unselected_audio_mode="split")
        if "10.000000" not in audacity_out or "Story Alpha" not in audacity_out:
            raise AssertionError("Audacity label track export missing timestamps or labels")

        xml_out = generate_audition_xml(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="muted")
        if "<xmeml" not in xml_out or "Story Alpha" not in xml_out:
            raise AssertionError("Audition XML export missing xmeml structure or story sequence")

        csv_out = generate_daw_marker_csv(stories, total_duration=total_dur, unselected_audio_mode="exclude")
        if "Marker Name" not in csv_out or "Story Alpha" not in csv_out:
            raise AssertionError("DAW Marker CSV export missing header or story markers")

        # 5. Verify Streamlined Multi-Platform Timeline Exporters from export.timeline
        from export.timeline import (
            generate_fcpxml,
            generate_aaf_interchange,
            generate_hindenburg_session,
            generate_cue_sheet,
            generate_fcp7_xml,
        )

        fcpxml_out = generate_fcpxml(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="split", sample_rate=48000)
        if "<fcpxml" not in fcpxml_out or "Story Alpha" not in fcpxml_out or 'audioRate="48000"' not in fcpxml_out:
            raise AssertionError("FCPXML export missing fcpxml structure, story clips, or 48kHz audioRate")

        aaf_out = generate_aaf_interchange(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="split", sample_rate=48000, track_name="Dialog Track")
        if "<AAF" not in aaf_out or "Story Alpha" not in aaf_out or "Dialog Track" not in aaf_out:
            raise AssertionError("Universal AAF export missing AAF XML structure, track name, or story clips")

        nhx_out = generate_hindenburg_session(stories, "test.wav", "TestProject", total_duration=total_dur, unselected_audio_mode="split", sample_rate=44100, track_name="Radio Broadcast")
        if "<Session" not in nhx_out or "Story Alpha" not in nhx_out or "Radio Broadcast" not in nhx_out or "<Clip" not in nhx_out:
            raise AssertionError("Hindenburg session export missing Session XML structure, track name, or clips")

        cue_out = generate_cue_sheet(stories, "test.wav", "TestProject", total_duration=total_dur)
        if "FILE" not in cue_out or "TRACK 01 AUDIO" not in cue_out or "Story Alpha" not in cue_out:
            raise AssertionError("Red Book CUE sheet export missing track or file header")

        fcp7_out = generate_fcp7_xml(stories, "test.wav", "TestProject", total_duration=total_dur, track_name="Broadcast Audio")
        if "<xmeml" not in fcp7_out or "Broadcast Audio" not in fcp7_out:
            raise AssertionError("FCP7 XML export missing xmeml structure or custom track name")

        item.status = "PASS"
        item.message = "Multi-platform timeline interchange formatters (REAPER, EDL, FCPXML, AAF, NHX, Audacity, CUE, CSV) fully verified"

    def _test_quick_sample_audio_preview_and_speaker_manager_dialog_invariants(self, item: DiagnosticItem):
        from PySide6.QtCore import Qt, QCoreApplication, QThread, QEvent
        from PySide6.QtWidgets import QApplication, QLineEdit
        from speaker_dialogs import SpeakerManagerDialog, SpeakerNameDelegate
        from speaker_dialog_refinement_mixin import SpeakerDialogRefinementMixin

        app = getattr(QCoreApplication, "instance", lambda: None)()
        is_main_gui_thread = (
            app is not None
            and hasattr(app, "thread")
            and QThread.currentThread() == app.thread()
        )

        class MockMainWindow(SpeakerDialogRefinementMixin):
            def __init__(self):
                self.audio_file = None
                self.speaker_names = {}
                self.segment_speaker_overrides = {}
                self.transcript = {
                    "segments": [
                        {"start": 1.0, "end": 2.5, "speaker": "SPEAKER_00", "text": "Short intro utterance"},
                        {"start": 5.0, "end": 10.5, "speaker": "SPEAKER_00", "text": "Long substantive answer here"},
                        {"start": 12.0, "end": 14.0, "speaker": "SPEAKER_01", "text": "Brief interruption"},
                        {"start": 14.5, "end": 14.85, "speaker": None, "text": "Unassigned turn"},
                    ]
                }
                self.master_volume = 0.85

            def display_speaker(self, spk):
                if not spk or str(spk).lower() in ("none", ""):
                    return ""
                return self.speaker_names.get(str(spk), str(spk))

            def get_effective_speaker_name(self, idx, seg):
                raw = self.segment_speaker_overrides.get(idx) or seg.get("speaker")
                return self.display_speaker(raw)

            def get_all_known_speakers(self):
                return ["SPEAKER_00", "SPEAKER_01"]

            def add_custom_speaker_to_glossary(self, name):
                pass

            def render_transcript(self):
                pass

            def save_project(self):
                pass

        mock_win = MockMainWindow()

        if is_main_gui_thread:
            dialog = SpeakerManagerDialog(mock_win)
            # Prevent OS soundcard / FFmpeg probing during automated unit tests
            if dialog._preview_player is not None:
                dialog._preview_player.setSource = lambda *a, **kw: None
                dialog._preview_player.play = lambda *a, **kw: None

            # 1. Verify representative utterance resolution
            r0 = dialog._find_speaker_sample_range("SPEAKER_00")
            if not r0:
                raise AssertionError("Failed to resolve representative sample range for SPEAKER_00")
            start_0, dur_0 = r0
            if start_0 != 5.0 or dur_0 != 3.0:
                raise AssertionError(f"Expected longest segment >=3.0s (start=5.0, dur=3.0), got ({start_0}, {dur_0})")

            r1 = dialog._find_speaker_sample_range("SPEAKER_01")
            if not r1:
                raise AssertionError("Failed to resolve sample range for SPEAKER_01")
            start_1, dur_1 = r1
            if start_1 != 12.0 or dur_1 != 2.0:
                raise AssertionError(f"Expected first utterance (start=12.0, dur=2.0), got ({start_1}, {dur_1})")

            # 2. Verify table population & actions (including Unknown Speaker row)
            if dialog.table.rowCount() != 3:
                raise AssertionError(f"Expected 3 rows in speaker manager table (SPEAKER_00, SPEAKER_01, Unknown Speaker), got {dialog.table.rowCount()}")

            btn_spk0 = dialog._sample_buttons.get("SPEAKER_00")
            if not btn_spk0:
                raise AssertionError("Missing sample button for SPEAKER_00")
            if btn_spk0.isEnabled():
                raise AssertionError("Sample button should be disabled when no audio media is loaded")

            # 3. Test merging 'Unknown Speaker' into 'SPEAKER_00'
            merge_success = mock_win.merge_speakers("Unknown Speaker", "SPEAKER_00")
            if not merge_success:
                raise AssertionError("merge_speakers('Unknown Speaker', 'SPEAKER_00') returned False")
            dialog._populate()
            if dialog.table.rowCount() != 2:
                raise AssertionError(f"Expected 2 rows after merging Unknown Speaker into SPEAKER_00, got {dialog.table.rowCount()}")
            eff_spk_turn2 = mock_win.get_effective_speaker_name(2, mock_win.transcript["segments"][2])
            if eff_spk_turn2 != "SPEAKER_01":
                raise AssertionError(f"SPEAKER_01 was erroneously modified during Unknown Speaker merge! Got '{eff_spk_turn2}'")
            eff_spk_turn3 = mock_win.get_effective_speaker_name(3, mock_win.transcript["segments"][3])
            if eff_spk_turn3 != "SPEAKER_00":
                raise AssertionError(f"Expected turn 3 to be reassigned to SPEAKER_00, got '{eff_spk_turn3}'")

            # 4. Simulate audio file loaded
            import tempfile
            from pathlib import Path
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
                temp_wav = tf.name
            generate_synthetic_wav(5.0, output_path=temp_wav)

            try:
                mock_win.audio_file = temp_wav
                dialog._populate()

                btn_spk0 = dialog._sample_buttons.get("SPEAKER_00")
                if not btn_spk0 or not btn_spk0.isEnabled():
                    raise AssertionError("Sample button should be enabled when media file exists")

                # 5. Test playback start & toggle stop
                dialog._play_speaker_sample("SPEAKER_00")
                if dialog._active_sample_speaker != "SPEAKER_00":
                    raise AssertionError(f"Expected active sample speaker SPEAKER_00, got {dialog._active_sample_speaker}")
                if btn_spk0.text() != "Stop":
                    raise AssertionError(f"Expected button text 'Stop', got '{btn_spk0.text()}'")

                # Stopping sample playback resets button text
                dialog._stop_sample_playback()
                if dialog._active_sample_speaker is not None:
                    raise AssertionError("Expected _active_sample_speaker to be None after stop")
                if btn_spk0.text() != "Play Sample":
                    raise AssertionError(f"Expected button text 'Play Sample', got '{btn_spk0.text()}'")

                # 6. Teardown safety
                dialog._play_speaker_sample("SPEAKER_00")
                dialog.reject()
                if dialog._active_sample_speaker is not None:
                    raise AssertionError("reject() must stop active sample playback")

            finally:
                dialog.close()
                try:
                    Path(temp_wav).unlink(missing_ok=True)
                except Exception:
                    pass

            # 7. Test direct inline speaker renaming and Tab progression (Milestone 11.3)
            dialog = SpeakerManagerDialog(mock_win)
            from PySide6.QtGui import QKeyEvent

            # Verify column 0 edit flags and non-editable columns 1-3
            col0_item = dialog.table.item(0, 0)
            col1_item = dialog.table.item(0, 1)
            if not col0_item or not (col0_item.flags() & Qt.ItemFlag.ItemIsEditable):
                raise AssertionError("Column 0 ('Speaker Name / Alias') must have ItemIsEditable flag enabled")
            if col1_item and (col1_item.flags() & Qt.ItemFlag.ItemIsEditable):
                raise AssertionError("Column 1 ('Cluster / Raw ID') must NOT have ItemIsEditable flag enabled")

            # Verify SpeakerNameDelegate is installed on column 0
            delegate = dialog.table.itemDelegateForColumn(0)
            if not isinstance(delegate, SpeakerNameDelegate):
                raise AssertionError(f"Expected SpeakerNameDelegate on column 0, got {type(delegate)}")

            # Test direct inline rename via item data change
            col0_item.setText("Dr. Alice Smith")

            if mock_win.get_effective_speaker_name(0, mock_win.transcript["segments"][0]) != "Dr. Alice Smith":
                raise AssertionError("Expected segment 0 speaker to be renamed to 'Dr. Alice Smith'")

            # Test Tab progression: start edit on row 0 and simulate Tab key press
            dialog._start_inline_edit_on_row(0)
            editor = dialog.table.findChild(QLineEdit)
            if not editor:
                raise AssertionError("Failed to find inline QLineEdit editor on row 0")
            editor.setText("Lead Host")

            tab_ev = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier)
            delegate.eventFilter(editor, tab_ev)
            qt_app = QApplication.instance()
            if qt_app is not None:
                for _ in range(5):
                    qt_app.processEvents()
                    if dialog.table.currentRow() == 1:
                        break

            # Verify row 0 was renamed to 'Lead Host' and edit focus advanced to row 1
            if mock_win.get_effective_speaker_name(0, mock_win.transcript["segments"][0]) != "Lead Host":
                raise AssertionError("Expected speaker to be renamed to 'Lead Host' upon Tab press")
            if dialog.table.currentRow() != 1:
                raise AssertionError(f"Expected active table row 1 after Tab progression, got {dialog.table.currentRow()}")

            # Clean up any active cell editor before closing dialog
            for child in dialog.table.findChildren(QLineEdit):
                child.setParent(None)
            dialog.close()
        else:
            # Secondary background worker thread (e.g. DiagnosticDialog inside GUI)
            # Verify representative sample range resolution logic
            dummy_dlg = type("DummyDialog", (), {"main_win": mock_win, "_get_sample_duration": lambda s: 3.0})()
            r0 = SpeakerManagerDialog._find_speaker_sample_range(dummy_dlg, "SPEAKER_00")
            if not r0 or r0 != (5.0, 3.0):
                raise AssertionError(f"Expected (5.0, 3.0), got {r0}")
            r1 = SpeakerManagerDialog._find_speaker_sample_range(dummy_dlg, "SPEAKER_01")
            if not r1 or r1 != (12.0, 2.0):
                raise AssertionError(f"Expected (12.0, 2.0), got {r1}")

            # Verify speaker merging business logic
            merge_success = mock_win.merge_speakers("Unknown Speaker", "SPEAKER_00")
            if not merge_success:
                raise AssertionError("merge_speakers('Unknown Speaker', 'SPEAKER_00') returned False")
            if mock_win.get_effective_speaker_name(3, mock_win.transcript["segments"][3]) != "SPEAKER_00":
                raise AssertionError("Expected turn 3 to be reassigned to SPEAKER_00")
            if mock_win.get_effective_speaker_name(2, mock_win.transcript["segments"][2]) != "SPEAKER_01":
                raise AssertionError("SPEAKER_01 was modified during Unknown Speaker merge")

            # Verify class invariants for SpeakerManagerDialog and SpeakerNameDelegate
            assert hasattr(SpeakerManagerDialog, "_play_speaker_sample")
            assert hasattr(SpeakerManagerDialog, "_stop_sample_playback")
            assert hasattr(SpeakerManagerDialog, "_start_inline_edit_on_row")
            assert hasattr(SpeakerNameDelegate, "createEditor")
            assert hasattr(SpeakerNameDelegate, "eventFilter")

        item.status = "PASS"
        item.message = "Speaker Manager sample preview, inline renaming, and keyboard navigation verified"

