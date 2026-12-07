"""Desktop-runtime diagnostic tests requiring real PySide6, QThread, and FFmpeg.

Every test in this module checks `_HAS_REAL_PYSIDE6` (and FFmpeg availability where
needed) at entry and raises `DesktopRuntimeRequired` when run inside a headless
sandbox without desktop runtimes, so AI Studio skips them cleanly while local
desktop and CI runners execute them end-to-end.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, List, Tuple

from diagnostic_helpers import DiagnosticItem, generate_synthetic_wav


def _require_desktop_runtime(*, need_ffmpeg: bool = False) -> Tuple[Any, str]:
    """Ensure real PySide6 (and optionally FFmpeg) are available, or raise DesktopRuntimeRequired."""
    import test_runner as _tr

    if not getattr(_tr, "_HAS_REAL_PYSIDE6", False):
        raise _tr.DesktopRuntimeRequired("PySide6/FFmpeg required")

    ffmpeg_exe = ""
    if need_ffmpeg:
        ffmpeg_exe = shutil.which("ffmpeg") or ""
        if not ffmpeg_exe:
            try:
                from core_utils import ffmpeg_path

                cand = str(ffmpeg_path() or "")
                if cand and (Path(cand).is_file() or shutil.which(cand)):
                    ffmpeg_exe = cand
            except Exception:
                ffmpeg_exe = ""
        if not ffmpeg_exe:
            raise _tr.DesktopRuntimeRequired("PySide6/FFmpeg required")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    return app, ffmpeg_exe


def _run_ffmpeg_quiet(cmd: List[str], timeout: float = 20.0) -> subprocess.CompletedProcess:
    """Invoke FFmpeg silently without console window flashes on Windows."""
    kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "timeout": timeout,
        "check": True,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    return subprocess.run(cmd, **kwargs)


def _assert_valid_jpeg(path: Path, label: str) -> None:
    assert path.is_file(), f"{label}: expected JPEG output at {path}"
    data = path.read_bytes()
    assert len(data) > 256, f"{label}: JPEG file unexpectedly small ({len(data)} bytes)"
    assert data[:2] == b"\xff\xd8", f"{label}: invalid JPEG SOI header ({data[:4]!r})"


class DiagnosticDesktopRuntimeTestsMixin:
    """Desktop-runtime tests for real FFmpeg frame capture, QThread workers, dialogs, and playback sync."""

    def _test_real_ffmpeg_video_frame_capture_8bit_and_10bit(self, item: DiagnosticItem):
        """Exercise real FFmpeg 8-bit and 10-bit video frame capture directly and via Qt workers."""
        app, ffmpeg_exe = _require_desktop_runtime(need_ffmpeg=True)

        from plugins.wordpress.wp_post_builder import capture_video_frame
        from plugins.wordpress.wp_workers import WPVideoFrameCaptureWorker
        from plugins.youtube.frame_worker import YouTubeFrameCaptureWorker

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            clip_8bit = tmp_dir / "synth_8bit.mp4"
            clip_10bit = tmp_dir / "synth_10bit.mkv"

            # 1. Generate synthetic 1.5s 320x180 8-bit MP4 (yuv420p)
            try:
                _run_ffmpeg_quiet(
                    [
                        ffmpeg_exe, "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15:duration=1.5",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
                        str(clip_8bit),
                    ]
                )
            except subprocess.CalledProcessError:
                _run_ffmpeg_quiet(
                    [
                        ffmpeg_exe, "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15:duration=1.5",
                        "-c:v", "mpeg4", "-pix_fmt", "yuv420p",
                        str(clip_8bit),
                    ]
                )

            # 2. Generate synthetic 1.5s 320x180 10-bit MKV (yuv420p10le via FFV1, universally supported)
            _run_ffmpeg_quiet(
                [
                    ffmpeg_exe, "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15:duration=1.5",
                    "-c:v", "ffv1", "-pix_fmt", "yuv420p10le",
                    str(clip_10bit),
                ]
            )

            # 3. Direct capture_video_frame on 8-bit and 10-bit inputs
            jpg_8 = tmp_dir / "direct_8bit.jpg"
            jpg_10 = tmp_dir / "direct_10bit.jpg"
            assert capture_video_frame(str(clip_8bit), 0.5, str(jpg_8), timeout=15.0), (
                "capture_video_frame failed on 8-bit yuv420p MP4"
            )
            _assert_valid_jpeg(jpg_8, "direct 8-bit capture")

            assert capture_video_frame(str(clip_10bit), 0.5, str(jpg_10), timeout=15.0), (
                "capture_video_frame failed on 10-bit yuv420p10le MKV"
            )
            _assert_valid_jpeg(jpg_10, "direct 10-bit capture")

            # 4. WPVideoFrameCaptureWorker end-to-end QThread + Signal emission
            jpg_wp = tmp_dir / "worker_wp_8bit.jpg"
            wp_events: List[tuple] = []
            wp_worker = WPVideoFrameCaptureWorker(1, 0, str(clip_8bit), 0.4, str(jpg_wp))
            wp_worker.finished_signal.connect(
                lambda gen, idx, pos, out_p, ok: wp_events.append((gen, idx, pos, out_p, ok))
            )
            wp_worker.start()
            assert wp_worker.wait(15000), "WPVideoFrameCaptureWorker timed out"
            app.processEvents()
            assert wp_events and wp_events[0][0] == 1 and wp_events[0][4] is True, (
                f"WPVideoFrameCaptureWorker did not emit success: {wp_events}"
            )
            _assert_valid_jpeg(jpg_wp, "WPVideoFrameCaptureWorker")

            # 5. YouTubeFrameCaptureWorker end-to-end QThread + Signal emission (10-bit)
            jpg_yt = tmp_dir / "worker_yt_10bit.jpg"
            yt_events: List[tuple] = []
            yt_worker = YouTubeFrameCaptureWorker(2, str(clip_10bit), 0.4, str(jpg_yt))
            yt_worker.finished_signal.connect(
                lambda gen, out_p, ok: yt_events.append((gen, out_p, ok))
            )
            yt_worker.start()
            assert yt_worker.wait(15000), "YouTubeFrameCaptureWorker timed out"
            app.processEvents()
            assert yt_events and yt_events[0][0] == 2 and yt_events[0][2] is True, (
                f"YouTubeFrameCaptureWorker did not emit success: {yt_events}"
            )
            _assert_valid_jpeg(jpg_yt, "YouTubeFrameCaptureWorker")

        item.status = "PASS"
        item.message = "8-bit (yuv420p) and 10-bit (yuv420p10le) video frame capture and Qt frame workers verified"

    def _test_real_qthread_worker_lifecycle_and_signals(self, item: DiagnosticItem):
        """Exercise real QThread worker lifecycles and signal delivery offline."""
        app, ffmpeg_exe = _require_desktop_runtime(need_ffmpeg=True)

        from assembly.background_worker import ClipWaveformPeaksWorker, LoudnessProbeWorker
        from assembly.export_dialog import StoryBuilderExportWorker
        from assembly.model import AssemblyClip, AssemblyProject
        from plugins.wordpress.wp_workers import WordPressCallableWorker, WordPressMetadataWorker
        from plugins.youtube.yt_import_workers import YouTubeDownloadWorker, YouTubeProbeWorker

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wav_path = tmp_dir / "worker_sample.wav"
            generate_synthetic_wav(duration_seconds=2.0, output_path=str(wav_path))

            # 1. StoryBuilderExportWorker (local rough-cut script/audio export)
            clip = AssemblyClip(
                source_audio=str(wav_path),
                start=0.0,
                end=1.5,
                speaker="Host",
                text="Testing story builder background export.",
                track_role="Interview",
            )
            proj = AssemblyProject(title="Worker Smoke Story", clips=[clip])
            out_wav = tmp_dir / "rough_cut.wav"
            sb_done: List[str] = []
            sb_err: List[str] = []
            sb_worker = StoryBuilderExportWorker(
                proj,
                out_wav,
                "wav",
                base_dir=tmp_dir,
                ffmpeg_exe=ffmpeg_exe,
            )
            sb_worker.export_finished.connect(sb_done.append)
            sb_worker.export_failed.connect(sb_err.append)
            sb_worker.start()
            assert sb_worker.wait(20000), "StoryBuilderExportWorker timed out"
            app.processEvents()
            assert not sb_err and sb_done and out_wav.is_file(), (
                f"StoryBuilderExportWorker failed: done={sb_done}, err={sb_err}"
            )

            # 2. ClipWaveformPeaksWorker
            peaks_events: List[tuple] = []
            peaks_worker = ClipWaveformPeaksWorker(
                7, wav_path, 0.0, 2.0, ffmpeg_exe=ffmpeg_exe, num_bins=64
            )
            peaks_worker.peaks_ready.connect(lambda tok, pks: peaks_events.append((tok, pks)))
            peaks_worker.start()
            assert peaks_worker.wait(15000), "ClipWaveformPeaksWorker timed out"
            app.processEvents()
            assert peaks_events and peaks_events[0][0] == 7 and len(peaks_events[0][1]) > 0, (
                f"ClipWaveformPeaksWorker returned invalid peaks: {peaks_events}"
            )

            # 3. LoudnessProbeWorker
            lufs_done: List[dict] = []
            lufs_err: List[str] = []
            lufs_worker = LoudnessProbeWorker([clip], base_dir=tmp_dir, ffmpeg_exe=ffmpeg_exe)
            lufs_worker.probe_finished.connect(lufs_done.append)
            lufs_worker.probe_failed.connect(lufs_err.append)
            lufs_worker.start()
            assert lufs_worker.wait(15000), "LoudnessProbeWorker timed out"
            app.processEvents()
            assert not lufs_err and lufs_done and isinstance(lufs_done[0], dict), (
                f"LoudnessProbeWorker failed: done={lufs_done}, err={lufs_err}"
            )

            # 4. WordPressMetadataWorker (offline mocked client)
            class _MockWPClient:
                def test_connection(self):
                    return True, "Connected (mock)"

                def fetch_categories(self):
                    return [{"id": 1, "name": "News"}]

                def fetch_tags(self):
                    return [{"id": 2, "name": "Radio"}]

                def fetch_authors(self):
                    return [{"id": 3, "name": "Host"}]

                def fetch_podcast_series(self):
                    return []

            meta_events: List[tuple] = []
            meta_worker = WordPressMetadataWorker(_MockWPClient(), test_conn=True)
            meta_worker.finished_signal.connect(lambda ok, msg, data: meta_events.append((ok, msg, data)))
            meta_worker.start()
            assert meta_worker.wait(10000), "WordPressMetadataWorker timed out"
            app.processEvents()
            assert meta_events and meta_events[0][0] is True, (
                f"WordPressMetadataWorker failed: {meta_events}"
            )

            # 5. WordPressCallableWorker (success + error paths)
            ok_results: List[Any] = []
            cw_ok = WordPressCallableWorker(lambda: {"status": "ok", "count": 3})
            cw_ok.finished_signal.connect(ok_results.append)
            cw_ok.start()
            assert cw_ok.wait(10000), "WordPressCallableWorker(ok) timed out"
            app.processEvents()
            assert ok_results == [{"status": "ok", "count": 3}], f"Unexpected callable result: {ok_results}"

            err_results: List[str] = []

            def _raise_err():
                raise RuntimeError("simulated worker failure")

            cw_err = WordPressCallableWorker(_raise_err)
            cw_err.error_signal.connect(err_results.append)
            cw_err.start()
            assert cw_err.wait(10000), "WordPressCallableWorker(err) timed out"
            app.processEvents()
            assert err_results and "simulated worker failure" in err_results[0], (
                f"WordPressCallableWorker did not emit error: {err_results}"
            )

            # 6. YouTubeProbeWorker & YouTubeDownloadWorker error-handling paths (invalid URL, offline)
            probe_errs: List[tuple] = []
            yt_probe = YouTubeProbeWorker("not-a-valid-youtube-url")
            yt_probe.failed.connect(lambda *args: probe_errs.append(args))
            yt_probe.start()
            assert yt_probe.wait(10000), "YouTubeProbeWorker timed out"
            app.processEvents()
            assert probe_errs, "YouTubeProbeWorker should emit failed on invalid URL"

            dl_errs: List[tuple] = []
            yt_dl = YouTubeDownloadWorker("not-a-valid-youtube-url")
            yt_dl.failed.connect(lambda *args: dl_errs.append(args))
            yt_dl.start()
            assert yt_dl.wait(10000), "YouTubeDownloadWorker timed out"
            app.processEvents()
            assert dl_errs, "YouTubeDownloadWorker should emit failed on invalid URL"

        item.status = "PASS"
        item.message = (
            "Background Qt workers (Story Builder export/peaks/loudness, WordPress metadata/callable, "
            "YouTube probe/download error handling) verified"
        )

    def _test_real_pyside6_dialogs_and_playback_sync_smoke(self, item: DiagnosticItem):
        """Smoke-test real PySide6 dialogs and live Transcript <-> Timeline playback sync mixins."""
        app, _ = _require_desktop_runtime(need_ffmpeg=False)

        from PySide6.QtCore import Qt
        from PySide6.QtGui import QTextCursor
        from assembly.export_dialog import StoryBuilderExportDialog
        from assembly.model import AssemblyClip, AssemblyProject
        from benchmark_dialog import create_benchmark_dialog
        from plugins.youtube.guide_dialog import YouTubeAssistedUploadGuideDialog
        from preferences_reset import RestoreSelectedSettingsDialog
        from timeline_overview import TimelineOverviewBar
        from transcript_editor import InteractiveTranscriptEdit
        from voice_profile_dialog import VoiceProfileMatchDialog
        from waveform_envelope import WaveformEnvelope, build_waveform_pyramid

        # 1. Dialog instantiation + show/close smoke tests (check for zero orphan top-level flashes)
        sb_proj = AssemblyProject(
            title="Dialog Smoke Story",
            clips=[AssemblyClip(text="Sample narration.", speaker="Host", track_role="Narration")],
        )
        dialogs = [
            VoiceProfileMatchDialog(0, "Host", "Host", parent=None),
            create_benchmark_dialog(parent=None),
            StoryBuilderExportDialog(sb_proj, parent=None),
            YouTubeAssistedUploadGuideDialog(
                None,
                {"video": "sample.mp4", "metadata": "metadata.txt"},
                {"title": "Smoke Episode", "description": "Summary"},
            ),
            RestoreSelectedSettingsDialog(parent=None),
        ]
        for dlg in dialogs:
            dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
            dlg.show()
            app.processEvents()
            assert dlg.isVisible(), f"{type(dlg).__name__} failed to show"
            dlg.close()
            dlg.deleteLater()
            app.processEvents()

        # 2. WaveformEnvelope & build_waveform_pyramid
        raw_peaks = [abs(((i % 20) - 10) / 10.0) for i in range(400)]
        pyramid = build_waveform_pyramid(raw_peaks)
        assert pyramid, "build_waveform_pyramid returned empty pyramid"
        env = WaveformEnvelope(raw_peaks, levels=pyramid)
        assert len(env) == 400 and len(pyramid) >= 1

        # 3. TimelineOverviewBar live paint & pill geometry (backed by real TimelineCanvas)
        from timeline_widgets import TimelineWidget

        tl = TimelineWidget()
        tl.set_duration(20.0)
        tl.canvas.waveform_peaks = env
        overview = TimelineOverviewBar(tl.canvas)
        overview.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        overview.resize(400, 22)
        overview.setRange(0, 1000)
        overview.setPageStep(200)
        overview.setValue(150)
        overview.show()
        overview.repaint()
        app.processEvents()
        pill = overview.get_pill_rect()
        assert pill.width() > 0 and pill.height() > 0, f"TimelineOverviewBar pill rect invalid: {pill}"
        overview.close()
        overview.deleteLater()
        tl.close()
        tl.deleteLater()
        app.processEvents()

        # 4. InteractiveTranscriptEdit (TranscriptNavigationMixin + PlaybackHighlightMixin + TimelineSyncMixin)
        view = InteractiveTranscriptEdit()
        view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        view.resize(600, 300)
        view.setHtml(
            '<p>'
            '<a href="time:0.0">Hello</a> '
            '<a href="time:1.0">broadcast</a> '
            '<a href="time:2.0">world</a>'
            '</p>'
        )
        view.rebuild_anchor_index()
        view.set_time_anchor_index(
            [
                (0.0, 0.9, "time:0.0"),
                (1.0, 1.9, "time:1.0"),
                (2.0, 2.9, "time:2.0"),
            ]
        )
        plain = view.toPlainText()
        pos_hello = plain.find("Hello")
        pos_bc = plain.find("broadcast")
        pos_world = plain.find("world")
        view.set_char_timestamp_map(
            [
                (pos_hello, pos_hello + 5, 0.0, 0.9, 0),
                (pos_bc, pos_bc + 9, 1.0, 1.9, 0),
                (pos_world, pos_world + 5, 2.0, 2.9, 0),
            ]
        )
        view.show()
        app.processEvents()

        # Click/cursor-to-timestamp lookup
        cur = QTextCursor(view.document())
        cur.setPosition(pos_bc + 2)
        ts_at_cur = view.get_timestamp_at_cursor(cur)
        assert 0.9 <= float(ts_at_cur) <= 1.9, f"Expected cursor timestamp near 1.0s, got {ts_at_cur}"

        # Playhead highlight sync
        synth_transcript = {
            "segments": [
                {
                    "start": 0.0,
                    "end": 2.9,
                    "text": "Hello broadcast world",
                    "words": [
                        {"word": "Hello", "start": 0.0, "end": 0.9},
                        {"word": "broadcast", "start": 1.0, "end": 1.9},
                        {"word": "world", "start": 2.0, "end": 2.9},
                    ],
                }
            ]
        }
        view.highlight_word_at_time(1.2, synth_transcript)
        app.processEvents()
        assert getattr(view, "active_highlight_anchor", None) is not None, (
            "highlight_word_at_time(1.2) did not activate a word anchor"
        )
        view.clear_highlight()
        assert getattr(view, "active_highlight_anchor", None) is None, "clear_highlight() did not reset anchor"

        view.close()
        view.deleteLater()
        app.processEvents()

        item.status = "PASS"
        item.message = "Desktop dialogs, waveform overview bar, and transcript-timeline playback sync verified"
