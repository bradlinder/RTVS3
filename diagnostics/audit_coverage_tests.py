"""Headless diagnostic coverage tests for static wiring audits, preferences reset, benchmark engine, and workers."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

from diagnostic_helpers import DiagnosticItem


class _InMemorySettingsStore:
    """Minimal QSettings-compatible in-memory store for headless Preferences reset verification."""

    def __init__(self, initial: Dict[str, Any] | None = None):
        self._data: Dict[str, Any] = dict(initial or {})

    def value(self, key: str, default: Any = None, type: Any = None) -> Any:  # noqa: A002
        val = self._data.get(key, default)
        if type is bool:
            if isinstance(val, bool):
                return val
            return str(val).strip().lower() in ("1", "true", "yes", "on")
        if type is int:
            try:
                return int(val)
            except Exception:
                return int(default or 0)
        return val

    def setValue(self, key: str, val: Any) -> None:
        self._data[key] = val

    def contains(self, key: str) -> bool:
        return key in self._data

    def remove(self, key: str) -> None:
        self._data.pop(key, None)


class DiagnosticAuditCoverageTestsMixin:
    """Headless audit tests covering static wiring guards, Preferences Reset, Benchmark Engine, and Worker contracts."""

    def _test_preferences_reset_and_static_wiring_contracts(self, item: DiagnosticItem):
        """Verify Tier 1 QSettings/worker static audits and PreferencesResetMixin scoped category resets."""
        root_dir = Path(__file__).resolve().parent.parent

        # 1. Execute Tier 1 static wiring audits when running from a source checkout (scripts/ excluded from frozen bundles)
        wiring_summary = "static wiring audits skipped in frozen bundle"
        if not getattr(sys, "frozen", False) and (root_dir / "scripts" / "static_wiring_audits.py").is_file():
            from scripts.static_wiring_audits import (
                check_qsettings_key_parity,
                check_worker_and_dialog_call_signatures,
            )

            qs_ok, qs_msg = check_qsettings_key_parity(root_dir)
            assert qs_ok, f"QSettings key parity audit failed: {qs_msg}"

            sig_ok, sig_msg = check_worker_and_dialog_call_signatures(root_dir)
            assert sig_ok, f"Worker/Dialog call-signature audit failed: {sig_msg}"
            wiring_summary = f"{qs_msg}; {sig_msg}"

        # 2. Exercise PreferencesResetMixin scoped reset logic without touching real user settings
        from preferences_reset import PreferencesResetMixin

        class _ResetHost(PreferencesResetMixin):
            def __init__(self):
                self.settings_store = _InMemorySettingsStore(
                    {
                        "theme_mode": "light",
                        "startup_project_mode": "blank",
                        "min_words_per_paragraph": 120,
                        "auto_save_minutes": 15,
                        "default_project_directory": "/tmp/custom_projects",
                        "unrelated_custom_key": "keep_me",
                    }
                )
                self.theme_applied = None
                self.autosave_updated = False
                self.activity_logs = []

            def set_theme(self, mode: str) -> None:
                self.theme_applied = mode

            def update_auto_save_timer(self) -> None:
                self.autosave_updated = True

            def log_activity(self, msg: str) -> None:
                self.activity_logs.append(str(msg))

        host = _ResetHost()

        # Empty selection must be a clean no-op
        host.apply_settings_reset([])
        assert host.settings_store.value("theme_mode") == "light"
        assert host.settings_store.value("auto_save_minutes") == 15

        # Scoped reset of general_appearance + general_autosave must reset only those categories
        host.apply_settings_reset(["general_appearance", "general_autosave"])
        assert host.settings_store.value("theme_mode") == "dark"
        assert host.settings_store.value("startup_project_mode") == "last"
        assert host.settings_store.value("min_words_per_paragraph") == 65
        assert host.settings_store.value("auto_save_minutes") == 5
        assert host.theme_applied == "dark"
        assert host.autosave_updated is True
        # Unselected categories and keys must remain untouched
        assert host.settings_store.value("default_project_directory") == "/tmp/custom_projects"
        assert host.settings_store.value("unrelated_custom_key") == "keep_me"

        # Now reset general_project_dirs
        host.apply_settings_reset(["general_project_dirs"])
        assert host.settings_store.value("default_project_directory") == ""
        assert host.settings_store.value("unrelated_custom_key") == "keep_me"

        item.status = "PASS"
        item.message = f"Static wiring audits ({wiring_summary}) and scoped Preferences reset verified"

    def _test_ai_benchmark_engine_and_hardware_estimation_models(self, item: DiagnosticItem):
        """Verify BenchmarkEngine pure-Python metrics, composite scoring, and hardware estimation models."""
        import benchmark_models as bm
        from benchmark_engine import BenchmarkEngine

        # 1. Hardware profile & duration estimate formatting
        hw = bm.get_system_hardware_profile()
        assert isinstance(hw, dict) and hw.get("platform"), f"Invalid hardware profile: {hw}"
        assert bm.format_duration_estimate(0.0), "format_duration_estimate(0) must return non-empty label"
        assert bm.format_duration_estimate(45.0), "format_duration_estimate(45) must return non-empty label"
        assert bm.format_duration_estimate(3725.0), "format_duration_estimate(3725) must return non-empty label"

        # 2. BenchmarkEngine initialization & duration mapping
        eng_quick = BenchmarkEngine(quick=True, duration_mode="quick", audio_source_mode="synthetic")
        eng_std = BenchmarkEngine(quick=False, duration_mode="standard", audio_source_mode="synthetic")
        assert eng_quick._get_target_audio_seconds() > 0
        assert eng_std._get_target_audio_seconds() >= eng_quick._get_target_audio_seconds()

        # 3. Exercise pure-Python benchmark kernels directly (no numpy/torch/ffmpeg required)
        m_ser = bm.BenchmarkMetric(name="Project Serialization & Indexing", category="Memory & I/O")
        eng_quick._bench_project_serialization_and_indexing(m_ser)
        assert not m_ser.error and m_ser.score_points > 0, f"Serialization benchmark failed: {m_ser}"

        m_tr = bm.BenchmarkMetric(name="Transcript Formatting & Search", category="UI & Text Engine")
        eng_quick._bench_transcript_formatting_and_search(m_tr)
        assert not m_tr.error and m_tr.score_points > 0, f"Transcript benchmark failed: {m_tr}"

        m_exp = bm.BenchmarkMetric(name="Multi-Format Export Throughput", category="UI & Text Engine")
        eng_quick._bench_multi_format_export_generation_throughput(m_exp)
        assert not m_exp.error and m_exp.score_points > 0, f"Export throughput benchmark failed: {m_exp}"

        # 4. Composite scoring & processing time estimates
        for m in (m_ser, m_tr, m_exp):
            m.status = "COMPLETED"
        eng_quick.metrics = [m_ser, m_tr, m_exp]
        eng_quick._compute_composite_score()
        assert eng_quick.composite_score > 0, f"Expected positive composite score, got {eng_quick.composite_score}"

        est = eng_quick.compute_processing_estimates(audio_duration_minutes=60.0)
        assert est is not None and est.audio_duration_minutes == 60.0
        assert est.transcription_whisper_seconds > 0 and est.diarization_seconds > 0 and est.total_seconds > 0

        item.status = "PASS"
        item.message = (
            f"Benchmark models, 3 pure-Python kernels, composite score ({eng_quick.composite_score}), "
            f"and 60m processing estimates verified"
        )

    def _test_worker_constructors_and_dialog_launcher_contracts(self, item: DiagnosticItem):
        """Verify previously-untested QThread worker constructors and dialog launcher module imports cleanly."""
        from assembly.background_worker import (
            ClipAuditionRenderWorker,
            ClipWaveformPeaksWorker,
            LoudnessProbeWorker,
            RoomToneDecodeWorker,
            StoryBuilderExportWorker,
        )
        from assembly.model import AssemblyProject
        from plugins.installer_workers import GitHubBatchDownloadWorker, GitHubDownloadWorker, GitHubPluginsWorker
        from plugins.wordpress.wp_workers import (
            WordPressCallableWorker,
            WordPressMetadataWorker,
            WPVideoFrameCaptureWorker,
            YouTubeThumbnailFetchWorker,
        )
        from plugins.youtube.frame_worker import YouTubeFrameCaptureWorker
        from plugins.youtube.yt_import_workers import YouTubeDownloadWorker, YouTubeProbeWorker, YtDlpInstallWorker
        import ui_dialog_launchers as _launchers_mod

        # Instantiate Story Builder workers with realistic args & parent=None
        proj = AssemblyProject(title="Audit Test")
        w_exp = StoryBuilderExportWorker(proj, Path("/tmp/out.mp3"), ".mp3", parent=None)
        w_pk = ClipWaveformPeaksWorker(1, Path("/tmp/a.wav"), 0.0, 5.0, parent=None)
        w_aud = ClipAuditionRenderWorker(2, Path("/tmp/a.wav"), 0.0, 2.0, Path("/tmp/aud.wav"), parent=None)
        w_loud = LoudnessProbeWorker([], parent=None)
        w_rt = RoomToneDecodeWorker(("k",), Path("/tmp/a.wav"), 0.0, 1.0, parent=None)
        assert (
            w_exp._ext == ".mp3"
            and w_pk._token == 1
            and w_aud._token == 2
            and w_loud is not None
            and w_rt is not None
        ), "Story Builder worker attributes did not initialize as expected"

        # Instantiate WordPress & YouTube workers (including callable worker execution)
        w_wp_meta = WordPressMetadataWorker(client=None, test_conn=True, feeds_only=False)
        called = []
        w_wp_cb = WordPressCallableWorker(lambda: called.append("ok") or "done")
        w_wp_cb.isInterruptionRequested = lambda: False
        w_wp_cb.run()
        assert called == ["ok"], "WordPressCallableWorker.run() did not invoke target callable"

        w_wp_frame = WPVideoFrameCaptureWorker(3, 0, "/tmp/v.mp4", 4.0, "/tmp/f.jpg", parent=None)
        w_wp_yt = YouTubeThumbnailFetchWorker("dQw4w9WgXcQ", parent=None)
        w_yt_frame = YouTubeFrameCaptureWorker(4, "/tmp/v.mp4", 2.5, "/tmp/yf.jpg")
        w_yt_inst = YtDlpInstallWorker(parent=None)
        w_yt_probe = YouTubeProbeWorker("https://youtu.be/dQw4w9WgXcQ", parent=None)
        w_yt_dl = YouTubeDownloadWorker("https://youtu.be/dQw4w9WgXcQ", parent=None)
        assert (
            w_wp_meta.test_conn is True
            and w_wp_frame.gen == 3
            and w_wp_yt.video_id == "dQw4w9WgXcQ"
            and w_yt_frame.gen == 4
            and w_yt_inst is not None
            and w_yt_probe is not None
            and w_yt_dl is not None
        )

        # Instantiate plugin installer workers
        w_gh_list = GitHubPluginsWorker("owner/repo", parent=None)
        w_gh_dl = GitHubDownloadWorker("https://example.invalid/p.zip", Path("/tmp/p.zip"), parent=None)
        w_gh_batch = GitHubBatchDownloadWorker([], manager=None, parent=None)
        assert w_gh_list is not None and w_gh_dl is not None and w_gh_batch is not None

        # Verify dialog launcher mixin exposes expected launcher methods
        assert hasattr(_launchers_mod, "UiDialogLaunchersMixin"), "Missing UiDialogLaunchersMixin"
        for method_name in (
            "open_wordpress_publish_dialog",
            "open_youtube_publish_dialog",
            "show_diagnostic_test_bench",
            "show_performance_benchmark",
            "open_plugins_manager",
            "open_loudness_normalization_dialog",
        ):
            assert hasattr(_launchers_mod.UiDialogLaunchersMixin, method_name), f"Missing launcher method: {method_name}"

        item.status = "PASS"
        item.message = "14 worker constructors, callable worker execution, and UiDialogLaunchersMixin contracts verified"
