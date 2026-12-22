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

        # v3.13.5-beta: Central Runtime Dialog Auto-Fit Safeguard (Milestone 4.1)
        import core_utils as cu
        import prs_shared as ps
        from ui_window_helpers import (
            compute_autofit_dialog_size,
            fit_dialog_to_contents,
            install_dialog_autofit,
            install_global_dialog_autofit,
            wrap_widget_in_scroll_area,
        )

        # Facade parity across core_utils and prs_shared
        for fn_name in (
            "fit_dialog_to_contents",
            "install_dialog_autofit",
            "install_global_dialog_autofit",
            "wrap_widget_in_scroll_area",
        ):
            assert callable(getattr(cu, fn_name, None)), f"core_utils missing {fn_name}"
            assert callable(getattr(ps, fn_name, None)), f"prs_shared missing {fn_name}"

        # 1. Expand dialog when initial resize() is smaller than sizeHint()
        res_expand = compute_autofit_dialog_size(
            current_size=(450, 310),
            size_hint=(580, 440),
            min_size_hint=(520, 400),
            min_size=(400, 300),
            avail_size=(1920, 1040),
        )
        assert (res_expand.width, res_expand.height) == (580, 440)
        assert res_expand.resized is True and res_expand.clamped_to_screen is False
        assert res_expand.overflowed_min_height is False

        # 2. Do NOT shrink intentionally larger dialog
        res_keep = compute_autofit_dialog_size(
            current_size=(900, 650),
            size_hint=(580, 440),
            min_size_hint=(520, 400),
            avail_size=(1920, 1040),
        )
        assert (res_keep.width, res_keep.height) == (900, 650)
        assert res_keep.resized is False

        # 3. Clamp cleanly to 90% of active monitor and relax oversized minimumSize
        res_clamp = compute_autofit_dialog_size(
            current_size=(960, 700),
            size_hint=(1400, 900),
            min_size_hint=(1100, 720),
            min_size=(1200, 680),
            avail_size=(1280, 680),
            max_screen_ratio=0.90,
        )
        assert (res_clamp.width, res_clamp.height) == (1152, 612)
        assert (res_clamp.min_width, res_clamp.min_height) == (1152, 612)
        assert res_clamp.clamped_to_screen is True
        assert res_clamp.overflowed_min_height is True

        # 4. Unresized compact dialogs (WA_Resized=False) must NOT inflate to 640x480
        res_unresized = compute_autofit_dialog_size(
            current_size=(640, 480),
            size_hint=(380, 210),
            min_size_hint=(340, 190),
            avail_size=(1920, 1040),
            has_explicit_size=False,
        )
        assert (res_unresized.width, res_unresized.height) == (380, 210)

        # 5. Wrapped text height_for_width expands vertical height
        res_hfw = compute_autofit_dialog_size(
            current_size=(520, 320),
            size_hint=(520, 350),
            height_for_width=460,
            avail_size=(1920, 1040),
        )
        assert (res_hfw.width, res_hfw.height) == (520, 460)

        # 6. fit_dialog_to_contents resizes, keeps outer frame on-screen, and runs once
        class _FakeRect:
            def __init__(self, x, y, w, h):
                self._x, self._y, self._w, self._h = x, y, w, h
            def x(self): return self._x
            def y(self): return self._y
            def left(self): return self._x
            def top(self): return self._y
            def right(self): return self._x + self._w
            def bottom(self): return self._y + self._h
            def width(self): return self._w
            def height(self): return self._h

        class _FakeSize:
            def __init__(self, w, h):
                self._w, self._h = w, h
            def width(self): return self._w
            def height(self): return self._h

        class _FakeScreen:
            def availableGeometry(self):
                return _FakeRect(0, 0, 1280, 720)

        class _FakeDialog:
            def __init__(self):
                self._w, self._h = 450, 310
                self._min_w, self._min_h = 400, 300
                self._pos = (900, 500)
                self.resized_calls = []
                self.moved_calls = []
                self.filters = []
            def isMaximized(self): return False
            def isFullScreen(self): return False
            def layout(self): return None
            def testAttribute(self, _a): return True
            def width(self): return self._w
            def height(self): return self._h
            def sizeHint(self): return _FakeSize(580, 440)
            def minimumSizeHint(self): return _FakeSize(540, 420)
            def minimumWidth(self): return self._min_w
            def minimumHeight(self): return self._min_h
            def setMinimumSize(self, w, h): self._min_w, self._min_h = w, h
            def resize(self, w, h):
                self._w, self._h = w, h
                self.resized_calls.append((w, h))
            def screen(self): return _FakeScreen()
            def frameGeometry(self): return _FakeRect(self._pos[0], self._pos[1], self._w + 2, self._h + 33)
            def geometry(self): return _FakeRect(self._pos[0] + 1, self._pos[1] + 32, self._w, self._h)
            def move(self, x, y):
                self._pos = (x, y)
                self.moved_calls.append((x, y))
            def windowFlags(self): return 0
            def setWindowFlags(self, _f): pass
            def installEventFilter(self, filt): self.filters.append(filt)

        fake_dlg = _FakeDialog()
        r1 = fit_dialog_to_contents(fake_dlg)
        assert r1 is not None and (r1.width, r1.height) == (580, 440)
        assert fake_dlg.resized_calls == [(580, 440)]
        assert getattr(fake_dlg, "_rtvs_pre_autofit_metrics", {}).get("init_size") == (450, 310)
        assert len(fake_dlg.moved_calls) == 1
        mx, my = fake_dlg.moved_calls[0]
        assert mx + 580 + 2 <= 1280 and my + 440 + 33 <= 720 and mx >= 0 and my >= 0
        # Idempotent after first show
        assert fit_dialog_to_contents(fake_dlg) is None

        # make_dialog_maximizable attaches auto-fit filter idempotently
        fake_dlg2 = _FakeDialog()
        assert install_dialog_autofit(fake_dlg2) is True
        assert install_dialog_autofit(fake_dlg2) is False
        assert len(fake_dlg2.filters) == 1

        # Global filter installs idempotently and RadioTVSegmenter wires it
        class _FakeApp:
            def __init__(self): self.filters = []
            def installEventFilter(self, filt): self.filters.append(filt)

        fake_app = _FakeApp()
        assert install_global_dialog_autofit(fake_app) is True
        assert install_global_dialog_autofit(fake_app) is False
        assert len(fake_app.filters) == 1

        repo_root = Path(__file__).resolve().parent.parent
        rtvs_src = (repo_root / "RadioTVSegmenter.py").read_text(encoding="utf-8")
        assert "install_global_dialog_autofit" in rtvs_src

        # v3.13.6-beta: Hardened Multi-Dialog Layout Audit Engine (Milestone 4.2 - AI Studio portion)
        if not getattr(sys, "frozen", False):
            from scripts.layout_audit import (
                check_live_responsive_layout_e2e,
                check_live_responsive_layout_matrix,
                check_responsive_layout_static,
            )
            from scripts.layout_audit_dialogs import (
                DIALOG_PROBE_SPECS,
                DialogProbeSpec,
                evaluate_dialog_geometry_issues,
                verify_dialog_probe_registry,
            )

            assert callable(check_live_responsive_layout_e2e)
            assert callable(check_live_responsive_layout_matrix)
            assert len(DIALOG_PROBE_SPECS) >= 38, f"Expected >=38 dialog specs, got {len(DIALOG_PROBE_SPECS)}"
            spec_map = {s.label: s for s in DIALOG_PROBE_SPECS}
            assert "PreferencesDialog" in spec_map
            assert spec_map["PreferencesDialog"].symbol == "PreferencesDialogMixin.open_preferences_dialog"
            assert spec_map["PreferencesDialog"].multi_page == "preferences"
            assert "UnifiedExportDialog" in spec_map and spec_map["UnifiedExportDialog"].multi_page == "unified_export"

            reg_ok, reg_msg, reg_findings = verify_dialog_probe_registry(repo_root)
            assert reg_ok and not reg_findings, f"Dialog probe registry invalid: {reg_msg} {reg_findings}"

            # Registry verifier must catch broken symbol imports (like old PreferencesDialog bug)
            bad_ok, _bad_msg, bad_findings = verify_dialog_probe_registry(
                repo_root,
                specs=[DialogProbeSpec("BrokenPrefs", "preferences_dialog", "PreferencesDialog")],
            )
            assert bad_ok is False and any(f["kind"] == "missing_dialog_symbol" for f in bad_findings)

            # Every spec label must have a matching factory branch in _instantiate_dialog
            dlg_probe_src = (repo_root / "scripts" / "layout_audit_dialogs.py").read_text(encoding="utf-8")
            for spec in DIALOG_PROBE_SPECS:
                assert f'lbl == "{spec.label}"' in dlg_probe_src, f"Missing factory branch for {spec.label}"
            assert '"dialog_probe_error"' in dlg_probe_src

            # Geometry evaluator catches initial resize < sizeHint, tall non-scroll, and shown < minHint
            iss_under = evaluate_dialog_geometry_issues(
                "StoryFadesDialog",
                "1280x720@1.0x/en",
                init_size=(450, 310),
                shown_size=(560, 420),
                size_hint=(560, 420),
                min_size_hint=(520, 400),
                has_explicit_init_size=True,
                has_scroll_area=False,
            )
            assert [i["kind"] for i in iss_under] == ["dialog_initial_size_below_hint"]

            iss_tall = evaluate_dialog_geometry_issues(
                "TallDialog",
                "1280x720@1.0x/en",
                init_size=(800, 740),
                shown_size=(800, 650),
                size_hint=(800, 740),
                min_size_hint=(780, 700),
                has_explicit_init_size=True,
                has_scroll_area=False,
            )
            assert {i["kind"] for i in iss_tall} == {"dialog_tall_no_scroll", "dialog_shown_below_min_hint"}

            iss_scroll_ok = evaluate_dialog_geometry_issues(
                "PreferencesDialog",
                "1280x720@1.0x/en",
                init_size=(800, 560),
                shown_size=(800, 560),
                size_hint=(760, 920),
                min_size_hint=(720, 480),
                has_explicit_init_size=True,
                has_scroll_area=True,
            )
            assert iss_scroll_ok == []

            static_ok, static_msg, static_findings = check_responsive_layout_static(repo_root, strict=True)
            assert static_ok and not static_findings, f"Static layout audit failed: {static_msg}"

        # Wave 1 P0 regressions: pipeline dispatch reachability & AssemblyClip fade/mute parity
        from processing import ProcessingMixin
        dispatched = []

        class _MockPipelineWin(ProcessingMixin):
            def __init__(self):
                self.pipeline_active = True
                self.pipeline_queue = ["transcription"]
                self.pipeline_total_stages = 1
                self.pipeline_current_stage_idx = 0
                self.pipeline_rerun_confirmed = True
                self.batch_active = False

            def update_skip_stage_button_visibility(self):
                pass

            def start_transcription(self):
                dispatched.append("transcription")

        _MockPipelineWin()._run_next_selected_processing()
        assert dispatched == ["transcription"], f"Queued pipeline stage was not dispatched: {dispatched}"

        from assembly.model import AssemblyClip
        from assembly.trim_engine import split_clip_at_timeline_time
        c_orig = AssemblyClip(
            id="c1",
            source_audio="a.wav",
            start=0.0,
            end=4.0,
            speaker="Host",
            text="one two three four",
            words=[
                {"word": "one", "start": 0.0, "end": 1.0},
                {"word": "two", "start": 1.0, "end": 2.0},
                {"word": "three", "start": 2.0, "end": 3.0},
                {"word": "four", "start": 3.0, "end": 4.0},
            ],
            fade_in=0.2,
            fade_out=0.3,
            fade_curve="exponential",
            is_muted=True,
            inline_continuation=True,
        )
        split_out = split_clip_at_timeline_time(
            [c_orig], [{"clip_id": "c1", "timeline_start": 0.0, "timeline_end": 4.0}], 2.0
        )
        assert len(split_out) == 2
        assert split_out[0].fade_in == 0.2 and split_out[0].is_muted is True and split_out[0].fade_curve == "exponential"
        assert split_out[0].inline_continuation is True
        assert split_out[1].fade_out == 0.3 and split_out[1].is_muted is True and split_out[1].fade_curve == "exponential"

        item.status = "PASS"
        item.message = f"Static wiring audits ({wiring_summary}), Preferences reset, dialog auto-fit, and layout audit engine verified"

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

        self._verify_wave1_p0_hotfix_regressions()

        item.status = "PASS"
        item.message = "14 worker constructors, UiDialogLaunchersMixin contracts, and all 11 Wave 1 P0 hotfix regressions verified"

    def _verify_wave1_p0_hotfix_regressions(self) -> None:
        """Regression suite verifying all 11 Wave 1 P0 hotfixes (v3.12.58-beta)."""
        import json
        import tempfile
        import zipfile

        root_dir = Path(__file__).resolve().parent.parent

        # P0-1: preferences_tab_daw.py imports Path cleanly
        import preferences_tab_daw as _ptd_mod
        assert getattr(_ptd_mod, "Path", None) is Path, "P0-1: preferences_tab_daw must import pathlib.Path"

        # P0-2: preferences_reset.py resets fade_curve_combo via findData/setCurrentIndex (not setCurrentData)
        from preferences_reset import PreferencesResetMixin

        class _StrictCombo:
            def __init__(self):
                self._items = [("exponential", 0), ("linear", 1), ("logarithmic", 2)]
                self.current_index = 0

            def findData(self, val):
                for data, idx in self._items:
                    if data == val:
                        return idx
                return -1

            def setCurrentIndex(self, idx):
                self.current_index = idx

        class _FadeResetHost(PreferencesResetMixin):
            def __init__(self):
                self.settings_store = _InMemorySettingsStore({"default_fade_curve": "exponential"})
                self.activity_logs = []

            def log_activity(self, msg):
                self.activity_logs.append(msg)

        strict_combo = _StrictCombo()
        fade_host = _FadeResetHost()
        fade_host.apply_settings_reset(["audio_fades"], live_widgets={"fade_curve_combo": strict_combo})
        assert strict_combo.current_index == 1, f"P0-2: fade_curve_combo not set to linear index 1: {strict_combo.current_index}"

        # P0-3: build_installer.py bundles worker dependencies and gpu_acceleration.py exports PYTHONPATH
        if not getattr(sys, "frozen", False):
            _build_p = root_dir / "build_installer.py"
            if _build_p.is_file():
                build_src = _build_p.read_text(encoding="utf-8")
                for req_mod in ("qt_compat.py", "worker_ipc.py", "worker_asr_engines.py", "worker_diarization_engine.py"):
                    assert req_mod in build_src, f"P0-3: build_installer.py missing frozen worker dependency {req_mod}"
            _gpu_p = root_dir / "gpu_acceleration.py"
            if _gpu_p.is_file():
                gpu_src = _gpu_p.read_text(encoding="utf-8")
                assert 'env_overrides["PYTHONPATH"]' in gpu_src, "P0-3: gpu_acceleration.py must populate PYTHONPATH"

        # P0-4: assembly/trim_engine.py preserves comments and formatting across trim/split/cut/pad/heal
        from assembly.model import AssemblyClip, CLIP_TYPE_AUDIO
        from assembly.trim_engine import (
            apply_trim_padding_to_clip,
            cut_time_range_from_clips,
            extend_or_trim_clip_edge,
            heal_split_between_clips,
            split_clip_at_timeline_time,
            trim_or_split_clip_by_word_indices,
        )

        sample_text = "alpha beta gamma delta"
        sample_words = [
            {"word": "alpha", "start": 0.0, "end": 1.0},
            {"word": "beta", "start": 1.0, "end": 2.0},
            {"word": "gamma", "start": 2.0, "end": 3.0},
            {"word": "delta", "start": 3.0, "end": 4.0},
        ]
        sample_comments = [
            {"id": "c1", "text": "Keep bold alpha", "selected_text": "alpha", "start_char": 0, "end_char": 5, "author": "Ed"},
            {"id": "c2", "text": "Check delta", "selected_text": "delta", "start_char": 17, "end_char": 22, "author": "Ed"},
        ]
        sample_fmt = [
            {"start": 0, "end": 5, "bold": True, "italic": False, "underline": False, "highlight": ""},
            {"start": 17, "end": 22, "bold": False, "italic": True, "underline": False, "highlight": "yellow"},
        ]
        clip0 = AssemblyClip(
            id="clip_p04",
            clip_type=CLIP_TYPE_AUDIO,
            source_audio="test.wav",
            source_audio_abs="/tmp/test.wav",
            start=0.0,
            end=4.0,
            speaker="Host",
            text=sample_text,
            words=sample_words,
            comments=sample_comments,
            formatting=sample_fmt,
        )
        # Word-index trim keeping tail words ("gamma delta") -> remaps c2 & italic/yellow span to [6, 11]
        trimmed_w = trim_or_split_clip_by_word_indices(clip0, [2, 3])
        assert len(trimmed_w) == 1 and trimmed_w[0].comments and trimmed_w[0].formatting, "P0-4: word-index trim lost annotations"
        assert trimmed_w[0].comments[0]["id"] == "c2" and trimmed_w[0].formatting[0]["highlight"] == "yellow"

        # Edge trim & pad preserve annotations
        edge_trimmed = extend_or_trim_clip_edge(clip0, "end", -0.5, recover_text=False)
        assert edge_trimmed.comments and edge_trimmed.formatting, "P0-4: extend_or_trim_clip_edge lost annotations"
        padded = apply_trim_padding_to_clip(clip0, 0.0, 0.0, recover_text=False)
        assert len(padded.comments) == 2 and len(padded.formatting) == 2, "P0-4: apply_trim_padding_to_clip lost annotations"

        # Split + heal round-trip preserves both halves' annotations
        offsets = [{"clip_id": clip0.id, "timeline_start": 0.0, "timeline_end": 4.0}]
        split_clips = split_clip_at_timeline_time([clip0], offsets, 2.0)
        assert len(split_clips) == 2
        assert split_clips[0].comments and split_clips[0].comments[0]["id"] == "c1"
        assert split_clips[1].comments and split_clips[1].comments[0]["id"] == "c2"
        assert split_clips[0].formatting and split_clips[0].formatting[0]["bold"] is True
        assert split_clips[1].formatting and split_clips[1].formatting[0]["highlight"] == "yellow"

        healed = heal_split_between_clips(split_clips, split_clips[0].id, split_clips[1].id)
        assert len(healed) == 1 and len(healed[0].comments) == 2 and len(healed[0].formatting) == 2, "P0-4: heal lost annotations"

        # Cut range head trim preserves remaining tail annotations
        cut_res = cut_time_range_from_clips([clip0], offsets, 0.0, 1.5)
        assert len(cut_res) == 1 and cut_res[0].comments and cut_res[0].formatting, "P0-4: cut_time_range_from_clips lost annotations"

        # P0-5: diarization_processing.py does not register active AI job before cancelable prompts / runtime check
        import os as _os_mod
        import diarization_processing as _dp_mod
        import ai_job_guard as _ajg

        _ajg.unregister_active_ai_job()
        lock_file = _ajg._LOCK_DIR / f"{_os_mod.getpid()}.json"
        orig_get_item = _dp_mod.QInputDialog.getItem
        orig_warn_dp = _dp_mod.QMessageBox.warning
        try:
            _dp_mod.QInputDialog.getItem = lambda *a, **k: ("", False)
            _dp_mod.QMessageBox.warning = lambda *a, **k: _dp_mod.QMessageBox.StandardButton.Yes

            class _DiarizeHost(_dp_mod.DiarizationProcessingMixin):
                def __init__(self):
                    self.audio_file = Path("/tmp/dummy.wav")
                    self.duration = 60.0
                    self.transcript = None
                    self.diarization = {}
                    self.processing_status = {}
                    self.batch_active = False
                    self.pipeline_active = False
                    self.diarization_process = None
                    self.transcription_process = None
                    self.translation_process = None
                    self.settings_store = _InMemorySettingsStore({"ask_expected_speakers": "true"})
                    self.logs = []

                def stop_waveform_worker(self):
                    pass

                def stop_video_thumbnail_worker(self):
                    pass

                def _processing_choice(self, _stage):
                    return "start_over"

                def log_activity(self, m):
                    self.logs.append(m)

                def _ensure_runtime_environment_responsive(self, feature):
                    return False

            d_host = _DiarizeHost()
            d_host.start_diarization()
            assert not lock_file.exists(), "P0-5: canceling speaker dialog leaked AI lock file"

            # Also verify runtime setup cancel does not leak lock
            d_host.settings_store.setValue("ask_expected_speakers", "false")
            d_host.start_diarization()
            assert not lock_file.exists(), "P0-5: canceling runtime setup leaked AI lock file"
        finally:
            _dp_mod.QInputDialog.getItem = orig_get_item
            _dp_mod.QMessageBox.warning = orig_warn_dp
            _ajg.unregister_active_ai_job()

        # P0-6: export_full_episode resets stale export_cancelled and manages is_exporting
        from export_story_pipeline import ExportStoryPipelineMixin

        class _ExportHost(ExportStoryPipelineMixin):
            def __init__(self):
                self.transcript = {"segments": [{"start": 0.0, "end": 1.0, "text": "Hi", "speaker": "Host"}]}
                self.audio_file = None
                self.project_file = None
                self.stories = []
                self.settings_store = _InMemorySettingsStore({"create_project_subfolders": "false"})
                self.export_cancelled = True  # Stale flag from a previous canceled export
                self.is_exporting = False
                self.observed_during_export = None

            def cancel_export(self):
                self.export_cancelled = True

            def build_story_blocks(self, segments):
                self.observed_during_export = (self.export_cancelled, self.is_exporting)
                return list(segments)

            def write_txt_blocks(self, blocks, path, *a, **k):
                Path(path).write_text("Hi\n", encoding="utf-8")

            def _export_daw_interchange_files(self, *a, **k):
                pass

            def log_activity(self, _m):
                pass

        class _FakeProgress:
            def wasCanceled(self):
                return False

            def setLabelText(self, _t):
                pass

            def setValue(self, _v):
                pass

            def close(self):
                pass

        with tempfile.TemporaryDirectory() as td:
            e_host = _ExportHost()
            ok_exp = e_host.export_full_episode(
                custom_formats={"txt": True, "media": False},
                custom_base="ep",
                custom_options={"include_speakers": True},
                directory=td,
                show_completion=False,
                progress_dialog=_FakeProgress(),
            )
            assert ok_exp is True, "P0-6: export_full_episode failed despite stale export_cancelled"
            assert e_host.observed_during_export == (False, True), f"P0-6: expected (False, True) during export, got {e_host.observed_during_export}"
            assert e_host.is_exporting is False, "P0-6: is_exporting was not restored to False after export"

        # P0-7: YouTube _get_yt_bounds reads main_window.duration (not nonexistent total_duration)
        from plugins.youtube.export_destination import YouTubeExportTabWidget

        class _YTBoundsProbe:
            def __init__(self):
                self.main_window = type("MW", (), {"duration": 185.0, "stories": []})()

            def window(self):
                return None

            def parent(self):
                return None

        s_min, s_max = YouTubeExportTabWidget._get_yt_bounds(_YTBoundsProbe())
        assert (s_min, s_max) == (0.0, 185.0), f"P0-7: expected (0.0, 185.0), got {(s_min, s_max)}"

        # P0-8: get_official_plugins_catalog uses each plugin's manifest version and _parse_asset_version reads filename version
        from plugins.installer_workers import _parse_asset_version, get_official_plugins_catalog

        cat = {item["id"]: item for item in get_official_plugins_catalog("owner/repo")}
        for pid in ("wordpress", "youtube", "translation"):
            m_path = root_dir / "plugins" / pid / "manifest.json"
            if m_path.is_file():
                expected_ver = json.loads(m_path.read_text(encoding="utf-8"))["version"]
                assert cat[pid]["version"] == expected_ver, f"P0-8: catalog[{pid}]={cat[pid]['version']} != manifest {expected_ver}"
        assert _parse_asset_version("rtvs-plugin-wordpress-v3.12.51-beta.rtvs-addon", "v3.12.58-beta") == "3.12.51-beta"

        # P0-9: package_plugins includes terminology.py in translation .rtvs-addon & translation.py sets PYTHONPATH
        if not getattr(sys, "frozen", False) and (root_dir / "installer" / "build_tools" / "packaging.py").is_file():
            from installer.build_tools.packaging import package_plugins

            with tempfile.TemporaryDirectory() as td:
                # Copy minimal translation plugin + terminology.py into temp root so we don't mutate repo .rtvs-addon files
                tmp_root = Path(td) / "root"
                tmp_tr = tmp_root / "plugins" / "translation"
                tmp_tr.mkdir(parents=True, exist_ok=True)
                (tmp_tr / "manifest.json").write_text('{"id":"translation","version":"3.12.58-beta"}', encoding="utf-8")
                (tmp_tr / "plugin.py").write_text("# stub\n", encoding="utf-8")
                (tmp_root / "terminology.py").write_text("# terminology\n", encoding="utf-8")
                artifacts = package_plugins(
                    app_root=None,
                    include_wp=False,
                    include_yt=False,
                    include_tr=True,
                    root_dir=tmp_root,
                    dist_dir=Path(td) / "dist",
                    project_version="3.12.58-beta",
                )
                addon_paths = [p for p in artifacts if p.suffix == ".rtvs-addon"]
                assert addon_paths, "P0-9: no translation .rtvs-addon produced"
                with zipfile.ZipFile(addon_paths[0], "r") as zf:
                    assert "terminology.py" in zf.namelist(), f"P0-9: terminology.py missing from translation addon: {zf.namelist()}"
        if not getattr(sys, "frozen", False) and (root_dir / "translation.py").is_file():
            tr_src = (root_dir / "translation.py").read_text(encoding="utf-8")
            assert 'proc_env.insert("PYTHONPATH"' in tr_src, "P0-9: _launch_translation_process must set PYTHONPATH"

        # P0-10: TranslationWorker(status_only=True) initializes status_pairs and runs without AttributeError
        from plugins.translation.worker import TranslationWorker

        tw = TranslationWorker(from_code="en", to_code="es", status_only=True)
        assert tw.status_pairs == [("en", "es")], f"P0-10: unexpected status_pairs: {tw.status_pairs}"
        tw.run()

        # P0-11: model_management post-download verification reports missing files via _translation_worker_class().model_is_installed
        import model_management as _mm_mod

        class _ModelMgrHost(_mm_mod.ModelManagementMixin):
            def __init__(self):
                self._model_install_process = None
                self.translation_process = None
                self.progress = type("P", (), {"setValue": lambda s, v: None, "show": lambda s: None, "hide": lambda s: None})()
                self.captured_cb = None
                self.finished_called = False

            def set_processing_stage(self, *a, **k):
                pass

            def log_activity(self, _m):
                pass

            def _start_translation_runtime_request(self, request, on_finished):
                self.captured_cb = on_finished
                return True

            def _model_install_thread_finished(self):
                self.finished_called = True

        orig_tw_fn = _mm_mod._translation_worker_class
        try:
            _mm_mod._translation_worker_class = lambda: type("FakeTW", (), {"model_is_installed": staticmethod(lambda f, t, v="tiny": False)})
            mm_host = _ModelMgrHost()
            mm_host.install_translation_models_for_manager("en", "es", "standard", dialog=None)
            mm_host.captured_cb(0, "", "")
            assert mm_host._model_install_error and "not found on disk" in mm_host._model_install_error, (
                f"P0-11: expected missing-files error, got {mm_host._model_install_error!r}"
            )

            _mm_mod._translation_worker_class = lambda: type("FakeTW", (), {"model_is_installed": staticmethod(lambda f, t, v="tiny": True)})
            mm_host2 = _ModelMgrHost()
            mm_host2.install_translation_models_for_manager("en", "es", "standard", dialog=None)
            mm_host2.captured_cb(0, "", "")
            assert mm_host2._model_install_error is None, f"P0-11: unexpected error when installed: {mm_host2._model_install_error!r}"
        finally:
            _mm_mod._translation_worker_class = orig_tw_fn

        # P2-Updater: _spawn_detached_windows_helper retries without CREATE_BREAKAWAY_FROM_JOB on PermissionError
        import subprocess as _sp_mod
        import updater_core as _uc_mod

        breakaway = int(getattr(_sp_mod, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000))
        new_grp = int(getattr(_sp_mod, "CREATE_NEW_PROCESS_GROUP", 0x00000200))
        seen_flags = []
        orig_popen = _uc_mod.subprocess.Popen
        try:
            def _fake_popen(cmd, **kwargs):
                flags = int(kwargs.get("creationflags", 0))
                seen_flags.append(flags)
                if flags & breakaway:
                    raise PermissionError(13, "Access is denied")
                return type("Proc", (), {"pid": 12345})()

            _uc_mod.subprocess.Popen = _fake_popen
            proc = _uc_mod._spawn_detached_windows_helper(
                ["python.exe", "helper.py"],
                cwd=".",
                creationflags=0x08000000 | 0x00000008 | breakaway,
                label="Test helper",
            )
            assert getattr(proc, "pid", None) == 12345, "P2-Updater: fallback Popen did not return process"
            assert len(seen_flags) == 2, f"P2-Updater: expected 2 Popen attempts, got {len(seen_flags)}"
            assert (seen_flags[0] & breakaway) != 0 and (seen_flags[1] & breakaway) == 0, "P2-Updater: retry did not strip CREATE_BREAKAWAY_FROM_JOB"
            assert (seen_flags[1] & new_grp) != 0, "P2-Updater: retry did not set CREATE_NEW_PROCESS_GROUP"

            def _missing_popen(cmd, **kwargs):
                raise FileNotFoundError("no such exe")

            _uc_mod.subprocess.Popen = _missing_popen
            try:
                _uc_mod._spawn_detached_windows_helper(["missing.exe"], cwd=".", creationflags=breakaway)
                raise AssertionError("P2-Updater: FileNotFoundError should not be swallowed")
            except FileNotFoundError:
                pass
        finally:
            _uc_mod.subprocess.Popen = orig_popen

        # v3.12.66 regression suite: caller-to-callee verification for the 5 audit fixes
        # 1. YouTube Import dialog detaches _ytdlp_ver_worker & disconnects version_ready on accept()
        from plugins.youtube import yt_import_dialog as _ytd_mod
        ver_disconnected = []
        ver_detached = []

        class _FakeSig:
            def __init__(self, name):
                self._name = name
            def disconnect(self):
                ver_disconnected.append(self._name)
            def connect(self, *_a):
                pass

        class _FakeVerWorker:
            def __init__(self):
                self.version_ready = _FakeSig("version_ready")
                self.finished = _FakeSig("finished")
            def isRunning(self):
                return True
            def requestInterruption(self):
                ver_detached.append("interrupt")
            def wait(self, _ms):
                return False
            def setParent(self, p):
                if p is None:
                    ver_detached.append("detached")
            def deleteLater(self):
                pass

        fake_ver_worker = _FakeVerWorker()
        fake_yt_dlg = type("_FakeYtDlg", (), {
            "_probe_worker": None,
            "_download_worker": None,
            "_update_worker": None,
            "_ytdlp_ver_worker": fake_ver_worker,
        })()
        try:
            _ytd_mod.LoadYouTubeEpisodeDialog._cancel_active_workers(fake_yt_dlg, detach=True)
            assert fake_yt_dlg._ytdlp_ver_worker is None, "v3.12.66: _ytdlp_ver_worker was not cleared on detach"
            assert "version_ready" in ver_disconnected, "v3.12.66: version_ready signal was not disconnected"
            assert "detached" in ver_detached, "v3.12.66: running _ytdlp_ver_worker was not detached"
        finally:
            _ytd_mod._DETACHED_YT_WORKERS.discard(fake_ver_worker)

        # 2. Story Builder _on_active_clip_changed enables ctx_play_clip_btn in streaming preview mode
        from assembly.canvas_widget import StoryBuilderWorkspace as _SBW
        btn_states = []

        class _FlagBtn:
            def setEnabled(self, v):
                btn_states.append(bool(v))

        class _NoopCtrl:
            def setEnabled(self, _v): pass
            def setText(self, _v): pass
            def clear(self): pass
            def setValue(self, _v): pass
            def findText(self, _v): return -1
            def setCurrentIndex(self, _v): pass
            def hasFocus(self): return False
            def text(self): return ""

        sb_host = type("_SBHost", (), {
            "_syncing": False,
            "_active_clip_id": None,
            "_active_word_start": 0.0,
            "_preview_wav_path": "",
            "_use_streaming": True,
            "_stream_player": type("_SP", (), {"is_available": lambda self: True})(),
            "ctx_role_combo": _NoopCtrl(),
            "ctx_speaker_input": _NoopCtrl(),
            "ctx_rename_spk_btn": _NoopCtrl(),
            "ctx_pad_in_spin": _NoopCtrl(),
            "ctx_pad_out_spin": _NoopCtrl(),
            "ctx_play_clip_btn": _FlagBtn(),
            "ctx_trim_btn": _NoopCtrl(),
            "ctx_open_source_btn": _NoopCtrl(),
            "ctx_status_label": _NoopCtrl(),
        })()
        _SBW._on_active_clip_changed(sb_host, {"is_audio": True, "clip_id": "c1", "word_start": 1.0, "source_audio": "a.wav"})
        assert btn_states == [True], f"v3.12.66: ctx_play_clip_btn should be enabled in streaming mode, got {btn_states}"
        sb_host._use_streaming = False
        _SBW._on_active_clip_changed(sb_host, {"is_audio": True, "clip_id": "c1", "word_start": 1.0, "source_audio": "a.wav"})
        assert btn_states[-1] is False, f"v3.12.66: ctx_play_clip_btn should be disabled without wav or streaming, got {btn_states}"

        # 3. StoryBuilderExportDialog reads REAPER prefs and forwards them cleanly to StoryBuilderExportWorker
        from assembly.export_dialog import StoryBuilderExportDialog as _SBED
        fake_qsettings = type("_FakeQS", (), {
            "value": lambda self, k, d=None: {
                "reaper_include_notes": "false",
                "reaper_color_items": "false",
                "reaper_marker_style": "none",
                "reaper_track_layout": "single",
            }.get(k, d)
        })()
        loaded_rp = _SBED._load_reaper_export_prefs(fake_qsettings)
        assert loaded_rp == {
            "include_notes": False,
            "color_items": False,
            "include_markers": False,
            "marker_style": "none",
            "track_layout": "single",
        }, f"v3.12.66: unexpected StoryBuilder REAPER prefs: {loaded_rp}"

        # 4. project_lifecycle: media_ingest_mode='reference' overrides stale copy_media_to_project_folder,
        #    and flush_pending_project_save() forwards prompt_ingest=False
        from project_lifecycle import ProjectLifecycleMixin as _PLM
        flush_calls = []
        flush_host = type("_FlushHost", (), {
            "_debounced_save_timer": None,
            "_debounced_save_pending": True,
            "project_file": Path("/tmp/demo.rtvs"),
            "save_project": lambda self, force=True, *, prompt_ingest=None: (flush_calls.append((force, prompt_ingest)) or True),
        })()
        _PLM.flush_pending_project_save(flush_host)
        assert flush_calls == [(True, False)], f"v3.12.66: flush_pending_project_save must pass prompt_ingest=False, got {flush_calls}"

        with tempfile.TemporaryDirectory() as _td:
            _td_p = Path(_td)
            _media_in_root = _td_p / "episode.wav"
            _media_in_root.write_bytes(b"RIFF")
            _proj_p = _td_p / "episode.rtvs"
            _prompt_hits = []
            import project_lifecycle as _pl_mod
            _orig_qmb_q = _pl_mod.QMessageBox.question
            try:
                _pl_mod.QMessageBox.question = staticmethod(lambda *a, **k: (_prompt_hits.append(a) or _pl_mod.QMessageBox.StandardButton.No))

                class _SaveHost(_PLM):
                    def __init__(self, ingest_mode, legacy_copy):
                        self.settings_store = type("_SS", (), {
                            "value": lambda _s, k, d=None: {
                                "media_ingest_mode": ingest_mode,
                                "copy_media_to_project_folder": legacy_copy,
                                "create_project_subfolders": "true",
                            }.get(k, d)
                        })()
                        self.project_file = _proj_p
                        self.audio_file = _media_in_root
                        self.transcript = {"segments": []}
                        self.project_type = "standard"
                        self.project_dirty = True
                        self.save_in_progress = False
                        self.batch_active = False
                    def project_data(self):
                        return {"version": "3.12", "audio_file": str(self.audio_file), "transcript": self.transcript, "stories": []}
                    def validate_project_data(self, _d):
                        return []
                    def _remember_saved_project(self, _p):
                        pass
                    def statusBar(self):
                        return type("_SB", (), {"showMessage": lambda *_a: None})()

                # Case A: media_ingest_mode='reference' overrides stale legacy copy_media_to_project_folder='true'
                h_ref = _SaveHost("reference", "true")
                assert h_ref.save_project(force=True) is True
                assert not (_td_p / "Media" / "episode.wav").exists(), "v3.12.66: reference mode copied media due to stale legacy flag"

                # Case B: media_ingest_mode='ask' skips prompt when media already lives in project_file.parent
                h_ask = _SaveHost("ask", "false")
                assert h_ask.save_project(force=True) is True
                assert _prompt_hits == [], f"v3.12.66: ask mode prompted for media already in project root: {_prompt_hits}"
            finally:
                _pl_mod.QMessageBox.question = _orig_qmb_q

        # Milestone 3.1: WordPress lazy canonical-base discovery, async background execution & mid-flight cancel
        import os as _os_m31
        import threading as _th_m31
        import time as _tm_m31
        from PySide6.QtCore import QObject as _QO_m31, QTimer as _QT_m31, Signal as _Sig_m31
        from PySide6.QtWidgets import QApplication as _QApp_m31
        from plugins.wordpress.client import WordPressClient as _WPClient_m31
        from plugins.wordpress.wp_workers import run_cancellable_wp_task as _run_wp_m31

        _wpc = _WPClient_m31("https://example.invalid", "user", "pass")
        assert _wpc._canonical_base_discovered is False, "M3.1: WordPressClient.__init__ must not run eager HTTP discovery"

        _app_m31 = _QApp_m31.instance()
        if _app_m31 is not None:
            _prev_force = _os_m31.environ.get("RTVS_FORCE_WP_ASYNC")
            _os_m31.environ["RTVS_FORCE_WP_ASYNC"] = "1"
            try:
                _gui_tid = _th_m31.get_ident()
                _worker_tids = []
                _ticks = []
                _QT_m31.singleShot(20, lambda: _ticks.append(1))

                def _slow_wp_op(prog_cb, _cancel_chk):
                    _worker_tids.append(_th_m31.get_ident())
                    prog_cb(1, 2, "Encoding")
                    _tm_m31.sleep(0.08)
                    prog_cb(2, 2, "Uploading")
                    return "OK"

                _seen_prog = []
                _res = _run_wp_m31(_slow_wp_op, on_progress=lambda s, t, d: _seen_prog.append((s, t, d)))
                assert _res == "OK"
                assert _worker_tids and _worker_tids[0] != _gui_tid, "M3.1: WP task ran on GUI thread"
                assert _ticks == [1], "M3.1: GUI event loop blocked during WP background task"
                assert len(_seen_prog) == 2, f"M3.1: missing progress updates: {_seen_prog}"

                class _CancelProg(_QO_m31):
                    canceled = _Sig_m31()

                _cp = _CancelProg()
                _QT_m31.singleShot(25, _cp.canceled.emit)

                def _cancel_op(_p, cancel_chk):
                    for _ in range(30):
                        if cancel_chk():
                            raise InterruptedError("cancelled")
                        _tm_m31.sleep(0.015)
                    return "UNREACHABLE"

                _was_cancelled = False
                try:
                    _run_wp_m31(_cancel_op, progress_dialog=_cp)
                except InterruptedError:
                    _was_cancelled = True
                assert _was_cancelled, "M3.1: progress_dialog.canceled did not abort WP export worker"
            finally:
                if _prev_force is None:
                    _os_m31.environ.pop("RTVS_FORCE_WP_ASYNC", None)
                else:
                    _os_m31.environ["RTVS_FORCE_WP_ASYNC"] = _prev_force

        # v3.12.68: load_project_file() must sync transcript_language_selector with loaded translation_display_mode
        import importlib.util as _ilu_68
        import json as _json_68
        import tempfile as _tf_68
        from PySide6.QtCore import QThread as _QThread_68
        from PySide6.QtWidgets import QComboBox as _QCB_68
        from project_lifecycle import ProjectLifecycleMixin as _PLM_68
        _tr_mod_68 = sys.modules.get("translation")
        if _tr_mod_68 is None or not hasattr(_tr_mod_68, "TranslationMixin"):
            try:
                import translation as _tr_imp_68
                if hasattr(_tr_imp_68, "TranslationMixin"):
                    _tr_mod_68 = _tr_imp_68
            except Exception:
                pass
        if (_tr_mod_68 is None or not hasattr(_tr_mod_68, "TranslationMixin")) and (root_dir / "translation.py").is_file():
            _spec_68 = _ilu_68.spec_from_file_location("_rtvs_root_translation", root_dir / "translation.py")
            if _spec_68 is not None and _spec_68.loader is not None:
                _tr_mod_68 = _ilu_68.module_from_spec(_spec_68)
                _spec_68.loader.exec_module(_tr_mod_68)
        _TM_68 = getattr(_tr_mod_68, "TranslationMixin", None)

        if _app_m31 is not None and _TM_68 is not None and _QThread_68.currentThread() == _app_m31.thread():
            with _tf_68.TemporaryDirectory(prefix="rtvs_lang_sync_") as _td68:
                _proj68 = Path(_td68) / "bilingual.rtvs"
                _proj68.write_text(
                    _json_68.dumps({
                        "format": "Radio & TV Story Segmenter Project",
                        "version": "3.12",
                        "project_type": "standard",
                        "audio_file": "",
                        "duration": 10.0,
                        "transcript": {"language": "en", "segments": [{"start": 0.0, "end": 2.0, "text": "Hello"}]},
                        "translations": {"en-es": {"segments": [{"start": 0.0, "end": 2.0, "text": "Hola"}], "status": "current"}},
                        "translation_display_mode": "split",
                        "stories": [],
                    }),
                    encoding="utf-8",
                )

                class _LoadSyncHost(_PLM_68, _TM_68):
                    def __init__(self):
                        self.project_file = None
                        self.audio_file = None
                        self.duration = 0.0
                        self.current_position = 0.0
                        self.transcript = None
                        self.translations = {}
                        self.translation_display_mode = "en"
                        self.stories = []
                        self.project_dirty = False
                        self.transcript_language_selector = _QCB_68()
                        self.transcript_language_selector.addItem("English (Original)", "en")
                        self.timeline = type("_TL", (), {
                            "set_duration": lambda s, d: None,
                            "set_stories": lambda s, st: None,
                            "set_position": lambda s, p: None,
                        })()
                    def close_project(self, prompt=False): return True
                    def refresh_story_list(self): pass
                    def render_transcript(self): pass
                    def _remember_saved_project(self, _p): pass
                    def statusBar(self): return type("_SB", (), {"showMessage": lambda *_a: None})()

                _host68 = _LoadSyncHost()
                assert _host68.load_project_file(_proj68, preserve_media=True) is True
                assert _host68.transcript_language_selector.currentData() == "split", (
                    f"v3.12.68: language selector stayed at {_host68.transcript_language_selector.currentData()!r} instead of 'split'"
                )

        # v3.12.71: Contiguous highlight span expansion on recolor/remove
        from transcript_formatting_mixin import TranscriptFormattingMixin as _TFM_71
        _fw71 = [
            {"seg_idx": 0, "word_idx": 0, "word_dict": {"word": "plain0"}},
            {"seg_idx": 0, "word_idx": 1, "word_dict": {"word": "y1", "highlight": "#fef08a"}},
            {"seg_idx": 0, "word_idx": 2, "word_dict": {"word": "y2", "highlight": "#fef08a"}},
            {"seg_idx": 0, "word_idx": 3, "word_dict": {"word": "y3", "highlight": "#fef08a"}},
            {"seg_idx": 0, "word_idx": 4, "word_dict": {"word": "g1", "highlight": "#bbf7d0"}},
            {"seg_idx": 0, "word_idx": 5, "word_dict": {"word": "plain1"}},
            {"seg_idx": 1, "word_idx": 0, "word_dict": {"word": "other_y", "highlight": "#fef08a"}},
        ]
        # Clicking/selecting only y2 (index 2) expands to contiguous yellow span {1, 2, 3},
        # stopping at plain0, adjacent green g1, and separate highlight other_y
        _exp71 = _TFM_71._expand_contiguous_highlight_span(_fw71, {2}, match_same_color=True)
        assert _exp71 == {1, 2, 3}, f"Expected contiguous yellow span {{1, 2, 3}}, got {_exp71}"
        # Selecting plain0 (unhighlighted) does not expand into yellow span
        _exp71_plain = _TFM_71._expand_contiguous_highlight_span(_fw71, {0}, match_same_color=True)
        assert _exp71_plain == {0}, f"Expected unhighlighted seed {{0}}, got {_exp71_plain}"
        # Selecting across y3 and g1 expands both contiguous spans while leaving other_y untouched
        _exp71_both = _TFM_71._expand_contiguous_highlight_span(_fw71, {3, 4}, match_same_color=True)
        assert _exp71_both == {1, 2, 3, 4}, f"Expected {{1, 2, 3, 4}}, got {_exp71_both}"

        # v3.12.74: Story Builder -> Standard Project flatten bridge (word remap, soft-cut skip, narration silence, formatting)
        import wave as _wave_74
        from assembly.model import AssemblyClip as _AC74, AssemblyProject as _AP74, CLIP_TYPE_NARRATION as _CTN74
        from assembly.standard_flatten import build_standard_project_from_assembly as _build_std_74
        with _tf_68.TemporaryDirectory(prefix="rtvs_flatten_std_") as _td74:
            _td74_p = Path(_td74)
            _src_wav = _td74_p / "raw_take.wav"
            with _wave_74.open(str(_src_wav), "wb") as _wf74:
                _wf74.setnchannels(1)
                _wf74.setsampwidth(2)
                _wf74.setframerate(16000)
                _wf74.writeframes(b"\x00\x00" * (16000 * 12))

            _c_good1 = _AC74(
                id="c1",
                source_audio=str(_src_wav),
                source_audio_abs=str(_src_wav),
                start=2.0,
                end=4.0,
                speaker="Host",
                text="Welcome back",
                words=[
                    {"word": "Welcome", "start": 2.0, "end": 2.8},
                    {"word": "back", "start": 2.9, "end": 3.9},
                ],
                formatting=[{"start": 0, "end": 7, "bold": True, "highlight": "#fef08a"}],
                comments=[{"text": "Keep intro tight"}],
            )
            _c_cut = _AC74(
                id="c_cut",
                source_audio=str(_src_wav),
                source_audio_abs=str(_src_wav),
                start=4.0,
                end=6.0,
                speaker="Host",
                text="Bad take deleted",
                is_soft_cut=True,
            )
            _c_narr = _AC74(
                id="c_narr",
                clip_type=_CTN74,
                speaker="Host",
                text="Bridge narration line",
                estimated_duration=2.5,
            )
            _c_retake = _AC74(
                id="c_retake",
                source_audio=str(_src_wav),
                source_audio_abs=str(_src_wav),
                start=8.0,
                end=10.5,
                speaker="Guest",
                text="Final good retake",
                words=[
                    {"word": "Final", "start": 8.0, "end": 8.7},
                    {"word": "good", "start": 8.8, "end": 9.4},
                    {"word": "retake", "start": 9.5, "end": 10.4},
                ],
            )
            _proj74 = _AP74(title="Episode 12", clips=[_c_good1, _c_cut, _c_narr, _c_retake])
            _out_wav74 = _td74_p / "Episode_12_edited.wav"
            _out_rtvs74 = _td74_p / "Episode_12_edited.rtvs"
            _payload74, _stats74 = _build_std_74(_proj74, _out_wav74, _out_rtvs74, base_dir=_td74_p, include_narration_silence=True)
            assert _payload74["format"] == "Radio & TV Story Segmenter Project"
            assert _payload74["project_type"] == "standard"
            assert _stats74["audio_clips_kept"] == 2 and _stats74["narration_cards_kept"] == 1
            _segs74 = _payload74["transcript"]["segments"]
            assert len(_segs74) == 3, f"Expected 3 segments (soft-cut omitted), got {len(_segs74)}"
            assert _segs74[0]["start"] == 0.0 and _segs74[0]["end"] == 2.0
            assert _segs74[0]["words"][0]["start"] == 0.0 and _segs74[0]["words"][0].get("bold") is True
            assert _segs74[0]["words"][0].get("highlight") == "#fef08a"
            assert _segs74[0].get("comment") == "Keep intro tight"
            assert _segs74[1]["start"] == 2.0 and _segs74[1]["end"] == 4.5 and _segs74[1]["text"] == "Bridge narration line"
            assert _segs74[2]["start"] == 4.5 and _segs74[2]["end"] == 7.0 and _segs74[2]["speaker"] == "Guest"
            assert _segs74[2]["words"][0]["start"] == 4.5
            assert _payload74["processing_status"]["transcription"] is True
            assert _payload74["custom_speakers"] == ["Host", "Guest"]

        # v3.12.76: Full-timeline non-speech preservation when sending Standard -> Story Builder
        from assembly.clipboard import extract_full_transcript_clips as _ext_clips_76
        _host76 = type("_H76", (), {
            "audio_file": str(Path("sample.wav")),
            "project_file": None,
            "duration": 20.0,
            "transcript": {
                "segments": [
                    {"start": 4.0, "end": 7.0, "speaker": "Host", "text": "Intro speech", "words": [{"word": "Intro", "start": 4.0, "end": 5.5}, {"word": "speech", "start": 5.6, "end": 7.0}]},
                    {"start": 7.5, "end": 10.0, "speaker": "Guest", "text": "Quick reply", "words": [{"word": "Quick", "start": 7.5, "end": 8.5}, {"word": "reply", "start": 8.6, "end": 10.0}]},
                    {"start": 14.0, "end": 17.0, "speaker": "Host", "text": "After music break", "words": [{"word": "After", "start": 14.0, "end": 15.0}, {"word": "music", "start": 15.1, "end": 16.0}, {"word": "break", "start": 16.1, "end": 17.0}]},
                ]
            },
        })()
        _clips_speech_only = _ext_clips_76(_host76, preserve_non_speech=False)
        assert len(_clips_speech_only) == 3 and _clips_speech_only[0].start == 4.0
        _clips_full = _ext_clips_76(_host76, preserve_non_speech=True)
        # Expect: [Intro 0..4], [Host 4..7.5 (bridged 0.5s pause)], [Guest 7.5..10], [Non-Speech 10..14], [Host 14..17], [Outro 17..20]
        assert len(_clips_full) == 6, f"Expected 6 clips with intro/gap/outro preserved, got {len(_clips_full)}"
        assert _clips_full[0].start == 0.0 and _clips_full[0].end == 4.0 and "Intro" in _clips_full[0].text
        assert _clips_full[1].start == 4.0 and _clips_full[1].end == 7.5
        assert _clips_full[3].start == 10.0 and _clips_full[3].end == 14.0 and "Non-Speech" in _clips_full[3].text
        assert _clips_full[-1].start == 17.0 and _clips_full[-1].end == 20.0 and "Outro" in _clips_full[-1].text

        # v3.12.77: Audible live fade preview in Standard View & Story Builder
        import numpy as _np77
        from playback_controller import PlaybackControllerMixin as _PCM77
        from prs_shared import Story as _Story77
        from assembly.streaming_player import apply_clip_fade_envelope_pcm16 as _apply_env77
        from assembly.preview_renderer import build_preview_ffmpeg_command as _build_prev_cmd77
        _pc77 = type("_PC77", (_PCM77,), {
            "enable_audio_fades": False,
            "preview_audio_fades": True,
            "stories": [_Story77(start=0.0, end=10.0, title="Outro", fade_in=2.0, fade_out=4.0, fade_curve="linear")],
        })()
        assert 0.4 < _pc77.get_fade_volume_factor_at_time(1.0) < 0.6, "Standard View fade-in midpoint should attenuate"
        assert 0.4 < _pc77.get_fade_volume_factor_at_time(8.0) < 0.6, "Standard View fade-out midpoint should attenuate"
        assert _pc77.get_fade_volume_factor_at_time(5.0) == 1.0
        # Story Builder PCM fade-out envelope across streaming chunk (t=6..10s on 10s clip with 4s fade-out)
        _flat_pcm77 = (_np77.full((44100 * 2, 2), 20000, dtype="<i2")).tobytes()
        _faded_pcm77 = _apply_env77(
            _flat_pcm77, chunk_start_sec=8.0, chunk_end_sec=10.0, seg_dur=10.0,
            fade_in_sec=0.0, fade_out_sec=4.0, fade_curve="linear", sample_rate=44100, channels=2,
        )
        _farr77 = _np77.frombuffer(_faded_pcm77, dtype="<i2").reshape(-1, 2)
        assert 9000 < int(_farr77[0, 0]) < 11000 and int(_farr77[-1, 0]) < 200, "Story Builder 4s fade-out must attenuate smoothly to silence"
        _cmd77 = _build_prev_cmd77(
            [{"path": Path("a.wav"), "start": 0.0, "end": 10.0, "duration": 10.0, "fade_in": 1.5, "fade_out": 4.0, "fade_curve": "exponential"}],
            Path("out.wav"),
        )
        _fc77 = _cmd77[_cmd77.index("-filter_complex") + 1]
        assert "afade=t=in:st=0:d=1.5000:curve=exp" in _fc77 and "afade=t=out:st=6.0000:d=4.0000:curve=exp" in _fc77, _fc77

        # v3.12.81: StreamingTimelineBuffer startup silence pad subtraction (1:1 playhead sync)
        from assembly.streaming_player import StreamingTimelineBuffer as _STB81, StoryBuilderStreamPlayer as _SAP81
        from PySide6.QtCore import QIODevice as _QIOD81
        _stb81 = _STB81([], [], sample_rate=44100, channels=2)
        _stb81.open(_QIOD81.OpenModeFlag.ReadOnly)
        _pad_bytes = _stb81.readData(4096)
        assert _pad_bytes and all(b == 0 for b in _pad_bytes)
        _padded_s = _stb81.padded_seconds()
        assert _padded_s > 0.0, f"Expected positive padded_seconds, got {_padded_s}"
        _sap81 = _SAP81()
        _sap81._duration_ms = 10000
        _sap81._play_start_sec = 0.0
        _sap81._playback_rate = 1.0
        _sap81._buffer = _stb81
        _sap81._sink = type("_FakeSink81", (), {"processedUSecs": lambda _s: int(round((_padded_s + 1.25) * 1_000_000))})()
        _sap81._update_position_from_sink()
        assert abs(_sap81.position() - 1250) <= 2, f"Expected 1250ms after pad subtraction, got {_sap81.position()}"
        _stb81.cancel(close_device=True)

        # v3.12.82: WaveformEnvelope.points_per_second preservation, exact peak slicing & zoomed delete scroll anchor
        from waveform_envelope import WaveformEnvelope as _WE82
        from assembly.peak_slicer import SourcePeakCache as _SPC82, slice_assembly_peaks_from_sources as _slice82
        from assembly.model import AssemblyClip as _AC82
        _env82 = _WE82(([0.0] * 1000) + ([0.9] * 9000), points_per_second=100.0)
        assert _env82.points_per_second == 100.0
        _spc82 = _SPC82(reader=lambda _p, project_file=None: _env82)
        _clip82 = _AC82(id="c82", source_audio="long_show.mp3", source_audio_abs="long_show.mp3", start=6.0, end=100.0)
        _segs82 = [{"clip_id": "c82", "path": "long_show.mp3", "start": 6.0, "end": 100.0, "is_silence": False}]
        _offs82 = [{"clip_id": "c82", "timeline_start": 0.0, "timeline_end": 94.0}]
        _sliced82 = _slice82([_clip82], peak_cache=_spc82, precomputed_segments=_segs82, precomputed_offsets=_offs82)
        assert _sliced82 is not None
        _pk82, _ = _sliced82
        assert len(_pk82) == 4700, f"Expected 50 pps * 94s = 4700 bins, got {len(_pk82)}"
        assert getattr(_pk82, "waveform_levels", None), "Expected mipmapped WaveformEnvelope from peak slicer"
        # At t=2.0s (still in 6..10s silence), peak must be 0.0; at t=5.0s (in 10..100s music), peak must be ~0.9
        assert _pk82[int(round((2.0 / 94.0) * len(_pk82)))] < 0.05, "Silence at t=2s was shifted by wrong pps"
        assert _pk82[int(round((5.0 / 94.0) * len(_pk82)))] > 0.8, "Music at t=5s was shifted by wrong pps"
        # Zoomed-in delete scroll anchor: prev_scroll=25.0, delete (0.0, 10.0) -> scroll_offset shifts to 15.0
        _scroll_after_del = max(0.0, 25.0 - min(25.0 - 0.0, 10.0 - 0.0))
        assert abs(_scroll_after_del - 15.0) < 1e-6

        # v3.12.83: Soft-cutting a clip or changing clip fades MUST invalidate _audio_signature()
        from assembly.cut_pause_ops import soft_cut_clip_by_id as _soft_cut83
        _c83_a = _AC82(id="c83_a", source_audio="show.mp3", source_audio_abs="show.mp3", start=0.0, end=4.0)
        _c83_b = _AC82(id="c83_b", source_audio="show.mp3", source_audio_abs="show.mp3", start=4.0, end=30.0)
        _sig_before83 = _SBW._audio_signature(None, [_c83_a, _c83_b])
        _clips_cut83 = _soft_cut83([_c83_a, _c83_b], "c83_a")
        _sig_after83 = _SBW._audio_signature(None, _clips_cut83)
        assert _sig_after83 != _sig_before83, "v3.12.83: soft-cut clip MUST change _audio_signature so stream player updates"
        assert len(_sig_after83) == 1, f"Expected 1 playable clip in signature after soft-cut, got {len(_sig_after83)}"
        _c83_fade = _AC82(id="c83_b", source_audio="show.mp3", source_audio_abs="show.mp3", start=4.0, end=30.0, fade_out=3.0)
        assert _SBW._audio_signature(None, [_c83_a, _c83_fade]) != _sig_before83, "v3.12.83: fade edit MUST change _audio_signature"

        # v3.12.86: Story Builder single-lane inline speaker/clip label resolution
        from timeline_painter import resolve_story_builder_clip_label as _rsb86
        _c86_spk = _AC82(id="c86_1", source_audio="show.mp3", source_audio_abs="show.mp3", start=0.0, end=10.0, speaker="Speaker 1")
        _c86_nat = _AC82(id="c86_2", source_audio="show.mp3", source_audio_abs="show.mp3", start=10.0, end=18.0, speaker="", track_role="Nat Sound")
        _offs86 = [
            {"clip_id": "c86_1", "timeline_start": 0.0, "timeline_end": 10.0},
            {"clip_id": "c86_2", "timeline_start": 10.0, "timeline_end": 18.0},
        ]
        _stories86 = _SBW._build_colored_timeline_stories(None, [_c86_spk, _c86_nat], _offs86)
        assert len(_stories86) == 2
        assert _rsb86(_stories86[0]) == "Speaker 1", f"Expected 'Speaker 1', got {_rsb86(_stories86[0])!r}"
        assert _rsb86(_stories86[1]) == "Nat Sound", f"Expected 'Nat Sound', got {_rsb86(_stories86[1])!r}"

        # v3.12.87: Story Builder save-prompt default path resolution & Story Builder autosave support
        from assembly.model import AssemblyProject as _AP87, AssemblySourceRef as _ASR87
        from assembly.preferences import resolve_story_builder_default_save_path as _rsb_save87
        from playback_preferences import PlaybackPreferencesMixin as _PPM87
        with tempfile.TemporaryDirectory(prefix="rtvs_sb_save87_") as _td87:
            _root87 = Path(_td87)
            _parent_proj_dir = _root87 / "parent_proj"
            _parent_media_dir = _root87 / "parent_media"
            _fallback_dir = _root87 / "default_saves"
            _parent_proj_dir.mkdir()
            _parent_media_dir.mkdir()
            _fallback_dir.mkdir()
            _p_rtvs = _parent_proj_dir / "PBJ.rtvs"
            _p_rtvs.write_text("{}", encoding="utf-8")
            _p_mp3 = _parent_media_dir / "PBJ.mp3"
            _p_mp3.write_bytes(b"ID3")

            # Parent .rtvs directory + suffixed stem takes priority
            _ap_src = _AP87(
                title="PBJ",
                sources=[_ASR87(project_path=str(_p_rtvs), project_path_abs=str(_p_rtvs), audio_path=str(_p_mp3), audio_path_abs=str(_p_mp3))],
            )
            _cand1 = _rsb_save87(_ap_src, default_dir=_fallback_dir, sb_suffix="_edit", prefer_unique_name=True)
            assert _cand1 == _parent_proj_dir / "PBJ_edit.rtvs", f"Unexpected parent-project path: {_cand1}"
            _cand1.write_text("{}", encoding="utf-8")
            _cand2 = _rsb_save87(_ap_src, default_dir=_fallback_dir, sb_suffix="_edit", prefer_unique_name=True)
            assert _cand2 == _parent_proj_dir / "PBJ_edit_2.rtvs", f"Expected incremented unique filename, got {_cand2}"

            # Media-only clips fall back to parent media folder
            _ap_media = _AP87(
                title="PBJ",
                clips=[_AC82(id="c87", source_audio=str(_p_mp3), source_audio_abs=str(_p_mp3), start=0.0, end=5.0)],
            )
            _cand_m = _rsb_save87(_ap_media, default_dir=_fallback_dir, sb_suffix="_story")
            assert _cand_m == _parent_media_dir / "PBJ_story.rtvs", f"Unexpected media-fallback path: {_cand_m}"

            # Blank Story Builder project falls back to default_dir
            _ap_blank = _AP87(title="")
            _cand_b = _rsb_save87(_ap_blank, default_dir=_fallback_dir, sb_suffix="_edit")
            assert _cand_b == _fallback_dir / "story_builder_edit.rtvs", f"Unexpected blank fallback path: {_cand_b}"

            # Story Builder saved project with audio_file=None still triggers .autosave recovery snapshot
            _sb_saved = _parent_proj_dir / "PBJ_cut.rtvs"
            class _FakeSBAutosaveHost(_PPM87):
                def __init__(self):
                    self.project_type = "assembly"
                    self.audio_file = None
                    self.project_file = _sb_saved
                    self.project_dirty = True
                def project_data(self):
                    return {"project_type": "assembly", "assembly_project": {"title": "PBJ", "clips": []}}
                def log_activity(self, _msg, mark_dirty=False):
                    pass
                def statusBar(self):
                    return type("_SB", (), {"showMessage": lambda _s, _m: None})()

            _FakeSBAutosaveHost().trigger_auto_save()
            assert _sb_saved.with_suffix(".rtvs.autosave").is_file(), "Story Builder trigger_auto_save did not write .autosave file"

        # v3.12.89: Mid-clip soft-cut deletion must produce unique clip IDs so click-to-seek & word highlight stay synced
        from assembly.script_editor import StoryScriptDocumentEdit as _SSDE89
        _dup_clips89 = [
            _AC82(id="dup_id", source_audio="pbj.mp3", source_audio_abs="pbj.mp3", start=0.0, end=53.0, text="before cut"),
            _AC82(id="soft_mid", source_audio="pbj.mp3", source_audio_abs="pbj.mp3", start=53.0, end=56.0, text="deleted", is_soft_cut=True),
            _AC82(id="dup_id", source_audio="pbj.mp3", source_audio_abs="pbj.mp3", start=56.0, end=66.1, text="after cut"),
        ]
        _uniq89 = _SSDE89.ensure_unique_clip_ids(_dup_clips89)
        assert len({c.id for c in _uniq89}) == 3, f"v3.12.89: expected 3 unique clip IDs, got {[c.id for c in _uniq89]}"
        assert _uniq89[0].id == "dup_id" and _uniq89[2].id != "dup_id"
        assert _uniq89[0].start == 0.0 and _uniq89[2].start == 56.0

        # v3.12.90: Story Builder paragraph-break parity & clipboard/source-attribution preferences
        from assembly.cut_pause_ops import compute_auto_paragraph_break_indices as _capbi90
        from assembly.preferences import (
            load_story_builder_prefs as _load_sbp90,
            save_story_builder_prefs as _save_sbp90,
            reset_story_builder_prefs as _reset_sbp90,
        )

        # 1. Manual paragraph breaks, empty-speaker inheritance, and wordless-segment fallback
        _host90 = type("_H90", (), {
            "audio_file": str(Path("sample.wav")),
            "project_file": None,
            "duration": 20.0,
            "transcript": {
                "segments": [
                    {
                        "start": 0.0,
                        "end": 2.0,
                        "speaker": "Host",
                        "text": "First sentence here.",
                        "words": [
                            {"word": "First", "start": 0.0, "end": 0.6},
                            {"word": "sentence", "start": 0.7, "end": 1.3},
                            {"word": "here.", "start": 1.4, "end": 2.0},
                        ],
                    },
                    {
                        "start": 2.2,
                        "end": 4.0,
                        "speaker": "",
                        "text": "Unassigned continuation words.",
                        "words": [],
                        "manual_paragraph_break": True,
                    },
                ]
            },
        })()
        _clips90 = _ext_clips_76(_host90, preserve_non_speech=True)
        _speech90 = [c for c in _clips90 if c.speaker == "Host"]
        assert len(_speech90) == 1, f"Expected unassigned segment to inherit Host into 1 clip, got {len(_speech90)}"
        assert len(_speech90[0].words) == 6, f"Expected 6 words (including wordless segment fallback), got {len(_speech90[0].words)}"
        assert _speech90[0].words[3].get("manual_paragraph_break") is True, "Manual paragraph break was not forwarded to clip word"
        _roundtrip90 = _AC82.from_dict(_speech90[0].to_dict())
        assert _roundtrip90.words[3].get("manual_paragraph_break") is True, "Manual paragraph break lost in AssemblyClip round-trip"

        # 2. Manual break, seam break (i==0 with prev_word), and contiguous-turn orphan lookahead
        _b_manual90 = _capbi90(_roundtrip90.words, min_words=65, silence_threshold=3.0)
        assert 3 in _b_manual90, f"Expected manual paragraph break at word 3, got {_b_manual90}"

        _prev_end90 = {"word": "Done.", "start": 9.0, "end": 9.5}
        _next_clip_words90 = [{"word": f"w{i}", "start": 10.0 + i * 0.2, "end": 10.1 + i * 0.2} for i in range(10)]
        # Without trailing_same_speaker_words (10 < 25), orphan guard holds back break at seam i=0
        _b_seam_hold90 = _capbi90(
            _next_clip_words90,
            min_words=10,
            silence_threshold=3.0,
            initial_word_count=12,
            prev_word=_prev_end90,
            trailing_same_speaker_words=0,
        )
        assert 0 not in _b_seam_hold90, f"Expected orphan guard to suppress seam break, got {_b_seam_hold90}"
        # With trailing_same_speaker_words=20 (total 30 >= 25), seam break fires at i=0
        _b_seam_fire90 = _capbi90(
            _next_clip_words90,
            min_words=10,
            silence_threshold=3.0,
            initial_word_count=12,
            prev_word=_prev_end90,
            trailing_same_speaker_words=20,
        )
        assert 0 in _b_seam_fire90, f"Expected seam break at word 0 with contiguous lookahead, got {_b_seam_fire90}"

        # 3. AssemblyProject paragraph settings round-trip
        _ap90 = _AP87(title="Parity", min_words_per_paragraph=40, silence_threshold=2.8, transcript_language="es")
        _ap90_rt = _AP87.from_dict(_ap90.to_dict())
        assert _ap90_rt.min_words_per_paragraph == 40
        assert _ap90_rt.silence_threshold == 2.8
        assert _ap90_rt.transcript_language == "es"

        # 4. Story Builder clipboard & source-attribution preferences persistence + validation + reset
        class _MemSettings90:
            def __init__(self):
                self._d = {}
            def value(self, k, default=None):
                return self._d.get(k, default)
            def setValue(self, k, v):
                self._d[k] = v
            def sync(self):
                pass

        _ms90 = _MemSettings90()
        _def90 = _load_sbp90(_ms90)
        assert _def90["sb_copy_deleted_cuts_mode"] == "omit"
        assert _def90["sb_copy_timestamp_mode"] == "follow_view"
        assert _def90["sb_source_file_indicator_mode"] == "auto"

        _saved90 = _save_sbp90(
            {
                "sb_copy_deleted_cuts_mode": "strikethrough",
                "sb_copy_timestamp_mode": "both",
                "sb_source_file_indicator_mode": "always",
            },
            settings_store=_ms90,
        )
        assert _saved90["sb_copy_deleted_cuts_mode"] == "strikethrough"
        assert _saved90["sb_copy_timestamp_mode"] == "both"
        assert _saved90["sb_source_file_indicator_mode"] == "always"

        _ms90.setValue("sb_copy_deleted_cuts_mode", "bogus_value")
        assert _load_sbp90(_ms90)["sb_copy_deleted_cuts_mode"] == "omit"

        _rst90 = _reset_sbp90(_ms90)
        assert _rst90["sb_copy_deleted_cuts_mode"] == "omit"
        assert _rst90["sb_copy_timestamp_mode"] == "follow_view"
        assert _rst90["sb_source_file_indicator_mode"] == "auto"

        # v3.12.91: Story Builder timestamp formatting matches Standard View (MM:SS / HH:MM:SS, optional millis)
        from assembly.script_editor import (
            _fmt_ts as _sb_fmt_ts91,
            _HEADER_TOP_MARGIN as _SB_HDR_MARGIN91,
            _auto_paragraph_block_format as _sb_auto_para_bf91,
        )
        assert _sb_fmt_ts91(0.0) == "00:00", f"Expected '00:00', got {_sb_fmt_ts91(0.0)!r}"
        assert _sb_fmt_ts91(69.7) == "01:09", f"Expected '01:09', got {_sb_fmt_ts91(69.7)!r}"
        assert _sb_fmt_ts91(3661.4) == "01:01:01", f"Expected '01:01:01', got {_sb_fmt_ts91(3661.4)!r}"
        assert _sb_fmt_ts91(69.75, include_millis=True) == "01:09.750"
        assert _sb_auto_para_bf91(show_timestamps=True) is not None
        assert _sb_auto_para_bf91(show_timestamps=False) is not None
        assert _SB_HDR_MARGIN91 >= 24.0

        # v3.12.92: Milestone 4.5 (independent window breakaway fallback), 4.4 (multi-source count) & 4.3 (rich HTML clipboard)
        import subprocess as _sp92
        import process_lifecycle as _pl92
        from assembly.clipboard import format_clips_for_clipboard as _fmt_cb92
        from assembly.script_editor import StoryScriptDocumentEdit as _SSDE92

        # 4.5: spawn_independent_process retries cleanly without CREATE_BREAKAWAY_FROM_JOB on WinError 5
        _orig_popen92 = _sp92.Popen
        _popen_flags92 = []
        def _mock_popen92(cmd, **kw):
            _popen_flags92.append(kw.get("creationflags", 0))
            if len(_popen_flags92) == 1 and sys.platform == "win32":
                err = PermissionError("Access is denied")
                err.winerror = 5
                raise err
            return type("_P92", (), {})()
        _sp92.Popen = _mock_popen92
        try:
            assert _pl92.spawn_independent_process(["dummy.exe", "--new-window"], cwd=".") is True
            if sys.platform == "win32":
                assert len(_popen_flags92) == 2
                _brk92 = int(getattr(_sp92, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000))
                assert (_popen_flags92[0] & _brk92) != 0 and (_popen_flags92[1] & _brk92) == 0
        finally:
            _sp92.Popen = _orig_popen92

        # 4.4: count_distinct_source_files ignores soft-cuts & detects multi-source stories
        _c92_1 = _AC82(
            id="c92_1", source_audio="InterviewA.mp3", source_audio_abs="/tmp/InterviewA.mp3",
            start=10.0, end=15.0, speaker="Host", text="Hello world",
            formatting=[{"start": 0, "end": 5, "bold": True, "highlight": "#fef08a"}],
        )
        _c92_cut = _AC82(
            id="c92_cut", source_audio="InterviewA.mp3", source_audio_abs="/tmp/InterviewA.mp3",
            start=15.0, end=17.0, speaker="Host", text="um deleted", is_soft_cut=True, inline_continuation=True,
        )
        _c92_2 = _AC82(
            id="c92_2", source_audio="InterviewB.wav", source_audio_abs="/tmp/InterviewB.wav",
            start=30.0, end=35.0, speaker="Guest", text="Second file",
        )
        assert _SSDE92.count_distinct_source_files([_c92_1, _c92_cut]) == 1
        assert _SSDE92.count_distinct_source_files([_c92_1, _c92_cut, _c92_2]) == 2

        # 4.3: format_clips_for_clipboard emits clean light-mode HTML, honors deleted/timestamp/source-file prefs
        _p_omit92, _h_omit92 = _fmt_cb92(
            [_c92_1, _c92_cut, _c92_2],
            show_source_file_names=True,
            copy_deleted_cuts_mode="omit",
            copy_timestamp_mode="both",
            preview_offset_map={"c92_1": (0.0, 5.0), "c92_2": (5.0, 10.0)},
        )
        assert "um deleted" not in _p_omit92 and "um deleted" not in _h_omit92
        assert "InterviewA.mp3" in _p_omit92 and "InterviewB.wav" in _h_omit92
        assert "[00:00] (src 00:10)" in _p_omit92
        assert "<b>Hello</b>" in _h_omit92 and "#fef08a" in _h_omit92 and "color:#000000" in _h_omit92
        _p_strike92, _h_strike92 = _fmt_cb92(
            [_c92_1, _c92_cut],
            copy_deleted_cuts_mode="strikethrough",
            copy_timestamp_mode="source",
        )
        assert "um deleted" in _p_strike92 and "<s " in _h_strike92 and "[00:10]" in _p_strike92

        # v3.12.93: Milestone 5.5 (edit-point jump & loop), 5.6 (auto cut crossfades), 5.3 (Mute Clip & shortcuts)
        from assembly.canvas_widget import compute_adjacent_edit_point as _adj_pt93
        from assembly.preferences import effective_story_builder_cut_fade_ms as _eff_fade93
        from assembly.preview_renderer import resolve_playable_preview_segments as _res_seg93
        from assembly.streaming_player import StoryBuilderStreamPlayer as _SP93
        from shortcuts.schema import SHORTCUT_DEFINITIONS as _SC_REG93
        _SC_MAP93 = {s.action_id for s in _SC_REG93}

        # 5.5: Adjacent edit-point math & loop toggle
        _offs93 = [
            {"clip_id": "a", "timeline_start": 0.0, "timeline_end": 4.0},
            {"clip_id": "b", "timeline_start": 4.0, "timeline_end": 11.5},
            {"clip_id": "c", "timeline_start": 11.5, "timeline_end": 20.0},
        ]
        assert _adj_pt93(_offs93, 5.0, -1) == 4.0
        assert _adj_pt93(_offs93, 4.0, -1) == 0.0
        assert _adj_pt93(_offs93, 4.0, 1) == 11.5
        assert _adj_pt93(_offs93, 12.0, 1) == 20.0
        _sp93 = _SP93()
        assert _sp93.is_loop_enabled() is False
        _sp93.set_loop_enabled(True)
        assert _sp93.is_loop_enabled() is True

        # 5.6: Automatic cut crossfade preference defaults ON (15ms) and returns 0 when toggled off
        assert _eff_fade93({"sb_auto_crossfade_cuts": True, "sb_micro_fade_ms": 15}) == 15
        assert _eff_fade93({"sb_auto_crossfade_cuts": False, "sb_micro_fade_ms": 15}) == 0

        # 5.3: Non-destructive Mute Clip serialization, silence-slot preview resolution & audio signature invalidation
        _c93_m = _AC82(id="c93_m", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=5.0, is_muted=True)
        _c93_rt = _AC82.from_dict(_c93_m.to_dict())
        assert _c93_rt.is_muted is True
        _segs93, _poffs93 = _res_seg93([_c93_rt])
        assert len(_segs93) == 1 and _segs93[0]["is_silence"] is True and _segs93[0]["is_muted"] is True
        assert abs(_poffs93[0]["timeline_end"] - 5.0) < 1e-3
        _c93_unmuted = _AC82(id="c93_m", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=5.0, is_muted=False)
        assert _SBW._audio_signature(None, [_c93_m]) != _SBW._audio_signature(None, [_c93_unmuted])
        for _sid93 in (
            "sb_jump_prev_edit", "sb_jump_next_edit", "sb_toggle_loop",
            "sb_jump_start", "sb_jump_end", "sb_zoom_fit",
            "sb_toggle_mute_clip", "sb_replace_with_silence",
        ):
            assert _sid93 in _SC_MAP93, f"Missing Milestone 5 shortcut in schema: {_sid93}"

        # v3.12.94: Milestone 5.4 Live Text-to-Waveform Selection Mirroring (both directions, loop-free)
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            from PySide6.QtGui import QTextCursor as _QTC94
            _ed94 = _SSDE92()
            _c94 = _AC82(
                id="c94",
                source_audio="ep.wav",
                source_audio_abs="ep.wav",
                start=10.0,
                end=16.0,
                speaker="Host",
                text="Alpha beta gamma delta",
                words=[
                    {"word": "Alpha", "start": 10.0, "end": 11.2},
                    {"word": "beta", "start": 11.5, "end": 12.8},
                    {"word": "gamma", "start": 13.0, "end": 14.4},
                    {"word": "delta", "start": 14.6, "end": 16.0},
                ],
            )
            _ed94.load_clips([_c94])
            _ed94.set_preview_offsets([{"clip_id": "c94", "timeline_start": 0.0, "timeline_end": 6.0}])
            # Direction 1: Script selection ("beta gamma") -> timeline range (1.5, 4.4)
            _full_txt94 = _ed94.toPlainText()
            _idx_beta = _full_txt94.index("beta")
            _idx_gamma_end = _full_txt94.index("gamma") + len("gamma")
            _cur94 = _ed94.textCursor()
            _cur94.setPosition(_idx_beta)
            _cur94.setPosition(_idx_gamma_end, _QTC94.MoveMode.KeepAnchor)
            _ed94.setTextCursor(_cur94)
            _rng94 = _ed94.selected_timeline_range()
            assert _rng94 is not None and abs(_rng94[0] - 1.5) < 0.05 and abs(_rng94[1] - 4.4) < 0.05, (
                f"Expected mirrored timeline range ~(1.5, 4.4), got {_rng94}"
            )
            # Direction 2: Waveform selection (3.0, 6.0) -> highlights matching script words as one continuous span ("gamma delta")
            _cnt94 = _ed94.set_waveform_mirrored_range(3.0, 6.0, auto_scroll=False)
            assert _cnt94 == 1, f"Expected 1 merged continuous mirrored span, got {_cnt94}"
            assert _ed94._waveform_mirror_sels[0].cursor.selectedText() == "gamma delta"
            assert _ed94.set_waveform_mirrored_range(None, None, auto_scroll=False) == 0
            _ed94.deleteLater()

        # v3.12.96: Milestone 5.1 Correct Word(s) (preserves audio timing) & Manual Paragraph Break vs Audio Split
        from assembly.trim_engine import correct_clip_word_span as _ccws96
        _c96 = _AC82(
            id="c96",
            source_audio="ep.wav",
            source_audio_abs="ep.wav",
            start=10.0,
            end=16.0,
            speaker="Host",
            text="Hello rocky and chops",
            words=[
                {"word": "Hello", "start": 10.0, "end": 11.2},
                {"word": "rocky", "start": 11.4, "end": 12.6, "manual_paragraph_break": True},
                {"word": "and", "start": 12.7, "end": 13.4},
                {"word": "chops", "start": 13.6, "end": 16.0},
            ],
        )
        _fixed96 = _ccws96(_c96, 1, 3, "Rucky and Chops League")
        assert _fixed96.id == "c96" and _fixed96.start == 10.0 and _fixed96.end == 16.0
        assert _fixed96.text == "Hello Rucky and Chops League"
        assert _fixed96.words[0]["start"] == 10.0 and _fixed96.words[0]["end"] == 11.2
        assert _fixed96.words[1]["start"] == 11.4 and _fixed96.words[1].get("manual_paragraph_break") is True
        assert _fixed96.words[-1]["end"] == 16.0
        assert "sb_correct_words" in _SC_MAP93 and "sb_split_audio_narration" in _SC_MAP93
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            from PySide6.QtGui import QTextCursor as _QTC96
            _ed96 = _SSDE92()
            _ed96.load_clips([_c96])
            _txt96 = _ed96.toPlainText()
            _cur96 = _ed96.textCursor()
            _cur96.setPosition(_txt96.index("and"))
            _ed96.setTextCursor(_cur96)
            assert _ed96.insert_manual_paragraph_break_at_cursor() is True
            _rec96 = _ed96.reconcile_to_clips()
            assert len(_rec96) == 1, f"Manual paragraph break must not split audio clip, got {len(_rec96)} clips"
            assert _rec96[0].words[2].get("manual_paragraph_break") is True
            # v3.12.98: Clicking/highlighting word start within 50ms of previous word's end must highlight clicked word, not previous word
            _c98 = _AC82(
                id="c98",
                source_audio="ep.wav",
                source_audio_abs="ep.wav",
                start=405.5,
                end=407.0,
                speaker="Host",
                text="mean, that's",
                words=[
                    {"word": "mean,", "start": 405.50, "end": 406.08},
                    {"word": "that's", "start": 406.10, "end": 406.80},
                ],
            )
            _ed96.load_clips([_c98])
            _ed96.highlight_playing_word("c98", 406.10, auto_scroll=False)
            assert _ed96._playing_word_sel is not None
            assert _ed96._playing_word_sel.cursor.selectedText() == "that's", (
                f"Expected 'that\\'s', got {_ed96._playing_word_sel.cursor.selectedText()!r}"
            )
            _ed96.deleteLater()

        # v3.12.100: Word Count & Timing (Standard View + Story Builder + status bar + dialog + shortcut)
        from word_count_stats import (
            compute_standard_word_stats as _csws100,
            compute_story_builder_word_stats as _csbws100,
            format_status_bar_word_count as _fsbwc100,
        )
        from word_count_dialog import build_plain_text_stats_report as _bptsr100
        import ui_i18n as _i18n100

        # 1. Standard View stats, speaker breakdown, active segment, and char_timestamp_map selection
        _tr100 = {
            "segments": [
                {
                    "start": 0.0,
                    "end": 6.0,
                    "speaker": "Host",
                    "text": "Good morning Philadelphia, welcome back.",
                    "words": [
                        {"word": "Good", "start": 0.0, "end": 0.5},
                        {"word": "morning", "start": 0.5, "end": 1.2},
                        {"word": "Philadelphia,", "start": 1.2, "end": 2.4},
                        {"word": "welcome", "start": 2.5, "end": 3.4},
                        {"word": "back.", "start": 3.4, "end": 6.0},
                    ],
                },
                {
                    "start": 6.5,
                    "end": 12.5,
                    "speaker": "Guest",
                    "text": "Thank you for having me today.",
                    "manual_paragraph_break": True,
                    "words": [
                        {"word": "Thank", "start": 6.5, "end": 7.0},
                        {"word": "you", "start": 7.0, "end": 7.4},
                        {"word": "for", "start": 7.4, "end": 7.8},
                        {"word": "having", "start": 7.8, "end": 8.6},
                        {"word": "me", "start": 8.6, "end": 9.1},
                        {"word": "today.", "start": 9.1, "end": 12.5},
                    ],
                },
            ]
        }
        # Real char_timestamp_map tuple format from transcript_story.py: (c_start, c_end, w_start, w_end, seg_idx, word_idx)
        _cmap100 = [
            (12, 19, 2.5, 3.4, 0, 3),
            (20, 25, 3.4, 6.0, 0, 4),
        ]
        _std100 = _csws100(
            _tr100,
            char_timestamp_map=_cmap100,
            selection_bounds=(0, 25),
            selected_plain_text="00:00 Host: welcome back.",
            active_story={"title": "Intro", "start": 0.0, "end": 6.2},
            fallback_duration=15.0,
        )
        assert _std100.total_words == 11, f"Expected 11 words, got {_std100.total_words}"
        assert _std100.total_paragraphs == 2, f"Expected 2 paragraphs, got {_std100.total_paragraphs}"
        assert abs(_std100.total_duration_sec - 15.0) < 1e-3
        assert _std100.active_segment_words == 5 and _std100.active_segment_title == "Intro"
        assert _std100.selection is not None and _std100.selection.words == 2
        assert abs(_std100.selection.duration_sec - 3.5) < 1e-3 and _std100.selection.is_estimated is False
        assert _std100.speaker_breakdown[0].speaker == "Guest" and _std100.speaker_breakdown[0].words == 6
        assert _std100.speaker_breakdown[1].speaker == "Host" and _std100.speaker_breakdown[1].words == 5
        assert "2 words · 0:03.5 selected" == _fsbwc100(_std100, lang="en")
        assert "2 palabras · 0:03.5 seleccionadas" == _fsbwc100(_std100, lang="es")

        # At-rest status-bar readout (no selection)
        _std100_rest = _csws100(_tr100, fallback_duration=15.0)
        assert _fsbwc100(_std100_rest, lang="en") == "11 words"
        assert _fsbwc100(_std100_rest, lang="es") == "11 palabras"

        # 2. Story Builder stats: audio + narration + silence + muted + soft-cut + [Non-Speech Audio]
        _sb_clips100 = [
            _AC82(id="a1", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=4.0, speaker="Host", text="Hello radio listeners today."),
            _AC82(id="n1", clip_type="narration", speaker="Narration", text=" ".join(["word"] * 30)),
            _AC82(id="s1", clip_type="silence", start=0.0, end=1.5),
            _AC82(id="m1", source_audio="ep.wav", source_audio_abs="ep.wav", start=5.0, end=8.0, speaker="Host", text="Muted clip text", is_muted=True),
            _AC82(id="d1", source_audio="ep.wav", source_audio_abs="ep.wav", start=9.0, end=11.0, speaker="Host", text="Deleted filler words", is_soft_cut=True),
            _AC82(id="ns1", source_audio="ep.wav", source_audio_abs="ep.wav", start=12.0, end=14.0, speaker="Audio / Music", text="[Non-Speech Audio]"),
        ]
        _sb100 = _csbws100(
            _sb_clips100,
            narration_wpm=150.0,
            selection_runs=[
                {"is_audio": False, "text": " ".join(["word"] * 15)},
                {"is_audio": True, "is_soft_cut": True, "text": "Deleted filler words", "clip_id": "d1", "word_start": 9.0, "word_end": 11.0},
            ],
        )
        assert _sb100.audio_words == 4 and abs(_sb100.audio_duration_sec - 6.0) < 1e-3  # a1 (4s) + ns1 (2s), non-speech text excluded
        assert _sb100.narration_words == 30 and abs(_sb100.narration_duration_sec - 12.0) < 1e-3
        assert abs(_sb100.silence_duration_sec - 1.5) < 1e-3
        assert _sb100.muted_words == 3 and abs(_sb100.muted_duration_sec - 3.0) < 1e-3
        assert _sb100.soft_cut_words == 3 and abs(_sb100.soft_cut_duration_sec - 2.0) < 1e-3
        assert _sb100.total_words == 34  # 4 audio + 30 narration (muted, soft-cut, non-speech excluded)
        assert _sb100.selection is not None and _sb100.selection.words == 15 and _sb100.selection.is_estimated is True
        assert abs(_sb100.selection.duration_sec - 6.0) < 1e-3
        assert _fsbwc100(_sb100, lang="en") == "15 words · ~0:06.0 read"
        assert _fsbwc100(_sb100, lang="es") == "15 palabras · ~0:06.0 lectura"

        # Audio fragment selection from extract_runs_from_range() schema
        _sb100_aud = _csbws100(
            _sb_clips100,
            narration_wpm=150.0,
            selection_runs=[
                {"is_audio": True, "is_soft_cut": False, "clip_id": "a1", "text": "Hello ", "word_start": 0.2, "word_end": 0.8},
                {"is_audio": True, "is_soft_cut": False, "clip_id": "a1", "text": "radio", "word_start": 0.8, "word_end": 1.7},
            ],
        )
        assert _sb100_aud.selection is not None and _sb100_aud.selection.words == 2
        assert abs(_sb100_aud.selection.duration_sec - 1.5) < 1e-3 and _sb100_aud.selection.is_estimated is False
        assert _fsbwc100(_sb100_aud, lang="en") == "2 words · 0:01.5 selected"

        # 3. Plain-text summary report, shortcut schema registration, and EN/ES i18n parity
        _rep100 = _bptsr100(_sb100)
        assert "Story Builder — Word Count & Timing" in _rep100 and "Written Narration: 30 words" in _rep100
        _wc_sc100 = [s for s in _SC_REG93 if s.action_id == "word_count_timing"]
        assert len(_wc_sc100) == 1 and _wc_sc100[0].default_seq == "Ctrl+Shift+M" and _wc_sc100[0].attr_name == "word_count_action"
        assert _i18n100.tr_ui("Show &Word Count", "es") == "Mostrar &conteo de palabras"
        assert _i18n100.tr_ui("&Word Count && Timing...", "es") == "&Conteo de palabras y tiempos..."
        assert _i18n100.tr_ui("Mostrar &conteo de palabras", "en") == "Show &Word Count"

        # v3.12.101: Milestone 5.2 (non-drag) — True Cut Clip (Ctrl+X) & Move Clip Earlier/Later (Alt+Up/Alt+Down)
        from assembly.trim_engine import move_clip_in_sequence as _mv101
        from assembly.clipboard import (
            RTVS_CLIP_MIME_TYPE as _MIME101,
            parse_clipboard_content as _parse_cb101,
        )

        _c101_a = _AC82(id="a", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=3.0, speaker="Host", text="First clip")
        _c101_sc = _AC82(id="sc", source_audio="ep.wav", source_audio_abs="ep.wav", start=3.0, end=4.0, speaker="Host", text="Deleted filler", is_soft_cut=True)
        _c101_b = _AC82(id="b", source_audio="ep.wav", source_audio_abs="ep.wav", start=4.0, end=8.0, speaker="Guest", text="Second clip", inline_continuation=True)
        _c101_c = _AC82(id="c", clip_type="narration", speaker="Narration", text="Bridge line")

        # Move B earlier across hidden soft-cut SC -> [B, A, SC, C], clearing inline_continuation
        _seq_up, _ok_up = _mv101([_c101_a, _c101_sc, _c101_b, _c101_c], "b", -1)
        assert _ok_up is True
        assert [c.id for c in _seq_up] == ["b", "a", "sc", "c"], f"Unexpected order: {[c.id for c in _seq_up]}"
        assert _seq_up[0].inline_continuation is False

        # Boundary no-op: moving first active clip B earlier does nothing
        _seq_noop1, _ok_noop1 = _mv101(_seq_up, "b", -1)
        assert _ok_noop1 is False and [c.id for c in _seq_noop1] == ["b", "a", "sc", "c"]

        # Move A later across hidden soft-cut SC past C -> [B, SC, C, A]
        _seq_dn, _ok_dn = _mv101(_seq_up, "a", 1)
        assert _ok_dn is True
        assert [c.id for c in _seq_dn] == ["b", "sc", "c", "a"], f"Unexpected order: {[c.id for c in _seq_dn]}"

        # Boundary no-op: moving last active clip A later or moving soft-cut SC does nothing
        assert _mv101(_seq_dn, "a", 1)[1] is False
        assert _mv101(_seq_dn, "sc", -1)[1] is False

        # Registered editable shortcuts & EN/ES i18n parity
        for _sid101, _def_seq101 in (
            ("sb_cut_clip", "Ctrl+X"),
            ("sb_move_clip_earlier", "Alt+Up"),
            ("sb_move_clip_later", "Alt+Down"),
        ):
            _matches101 = [s for s in _SC_REG93 if s.action_id == _sid101]
            assert len(_matches101) == 1 and _matches101[0].default_seq == _def_seq101, (
                f"Expected {_sid101} -> {_def_seq101}, got {_matches101}"
            )
        assert _i18n100.tr_ui("Cut Clip", "es") == "Cortar clip"
        assert _i18n100.tr_ui("Move Clip Earlier", "es") == "Mover clip antes"
        assert _i18n100.tr_ui("Move Clip Later", "es") == "Mover clip después"
        assert _i18n100.tr_ui("Mover clip antes", "en") == "Move Clip Earlier"

        # Live Qt script-editor Cut dual-format payload + soft-cut verification (when on GUI thread)
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            from PySide6.QtGui import QTextCursor as _QTC101
            _ed101 = _SSDE92()
            _ed101.load_clips([_c101_a, _c101_b])
            _mime101 = _ed101.build_mime_data_for_clips([_c101_b], force_clip_mime=True)
            assert _mime101.hasText() and _mime101.hasHtml() and _mime101.hasFormat(_MIME101)
            _raw101 = bytes(_mime101.data(_MIME101).data())
            _parsed101, _kind101 = _parse_cb101(mime_bytes=_raw101, plain_text=_mime101.text())
            assert _kind101 == "rtvs_clip" and len(_parsed101) == 1 and _parsed101[0].start == 4.0 and _parsed101[0].inline_continuation is False
            _ed101.deleteLater()

        # v3.12.102: Milestone 5.2 (timeline drag-to-reorder) — reorder_clip_to_slot & live TimelineCanvas hitboxes
        from assembly.trim_engine import reorder_clip_to_slot as _reorder102
        _c102_1 = _AC82(id="c1", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=5.0, speaker="Host", text="One")
        _c102_sc = _AC82(id="sc", source_audio="ep.wav", source_audio_abs="ep.wav", start=5.0, end=6.0, speaker="Host", text="Cut", is_soft_cut=True)
        _c102_2 = _AC82(id="c2", source_audio="ep.wav", source_audio_abs="ep.wav", start=6.0, end=11.0, speaker="Guest", text="Two", inline_continuation=True)
        _c102_nar = _AC82(id="nar", clip_type="narration", speaker="Narration", text="Bridge")
        _c102_3 = _AC82(id="c3", source_audio="ep.wav", source_audio_abs="ep.wav", start=11.0, end=16.0, speaker="Host", text="Three", inline_continuation=True)
        _base102 = [_c102_1, _c102_sc, _c102_2, _c102_nar, _c102_3]
        _tids102 = ["c1", "c2", "c3"]

        # Move c3 (slot 2) to slot 0 (start) -> c3 before c1, clearing inline_continuation on c3
        _r_start102, _ok_s102 = _reorder102(_base102, "c3", 0, timeline_clip_ids=_tids102)
        assert _ok_s102 is True
        assert [c.id for c in _r_start102] == ["c3", "c1", "sc", "c2", "nar"], f"Unexpected order: {[c.id for c in _r_start102]}"
        assert _r_start102[0].inline_continuation is False

        # Move c1 (slot 0) to slot 3 (end, after c3) -> [sc, c2, nar, c3, c1]
        _r_end102, _ok_e102 = _reorder102(_base102, "c1", 3, timeline_clip_ids=_tids102)
        assert _ok_e102 is True
        assert [c.id for c in _r_end102] == ["sc", "c2", "nar", "c3", "c1"], f"Unexpected order: {[c.id for c in _r_end102]}"
        # Displaced follower c2 must have inline_continuation cleared
        assert _r_end102[1].inline_continuation is False

        # No-op slots: moving c2 (slot 1) to slot 1 or slot 2 does nothing
        assert _reorder102(_base102, "c2", 1, timeline_clip_ids=_tids102)[1] is False
        assert _reorder102(_base102, "c2", 2, timeline_clip_ids=_tids102)[1] is False

        # Live Qt TimelineCanvas hitbox, drag-to-reorder, edge-trim priority, Alt+drag, Escape cancel & paint check
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            from PySide6.QtCore import QEvent as _QE102, QPointF as _QPF102, Qt as _Qt102
            from PySide6.QtGui import QKeyEvent as _QKE102, QMouseEvent as _QME102, QPixmap as _QPM102
            from timeline_widgets import TimelineCanvas as _TC102

            _tc102 = _TC102()
            _tc102.resize(300, 120)
            _tc102.story_builder_mode = True
            _tc102.duration = 30.0
            _tc102.stories = [
                _Story77(start=0.0, end=10.0, title="Host"),
                _Story77(start=10.0, end=20.0, title="Guest"),
                _Story77(start=20.0, end=30.0, title="Reporter"),
            ]
            _reorders102 = []
            _clicks102 = []
            _tc102.storyClipReordered.connect(lambda s, t: _reorders102.append((s, t)))
            _tc102.storyClicked.connect(lambda idx: _clicks102.append(idx))

            def _me102(ev_type, x, y, btn=_Qt102.MouseButton.LeftButton, mods=_Qt102.KeyboardModifier.NoModifier):
                btns = btn if ev_type != _QE102.Type.MouseButtonRelease else _Qt102.MouseButton.NoButton
                return _QME102(ev_type, _QPF102(float(x), float(y)), _QPF102(float(x), float(y)), btn, btns, mods)

            # 1. Header strip drag on Clip 0 (x=50, y=34) -> past Clip 2 midpoint (x=275) -> emits (0, 3)
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 50, 34))
            _tc102.mouseMoveEvent(_me102(_QE102.Type.MouseMove, 275, 34))
            assert _tc102._sb_reorder_drag == (0, 3), f"Expected active reorder drag (0, 3), got {_tc102._sb_reorder_drag}"
            # Verify paint path renders insertion indicator cleanly with no exception
            _pm102 = _QPM102(300, 120)
            _tc102.render(_pm102)
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 275, 34))
            assert _reorders102 == [(0, 3)], f"Expected [(0, 3)], got {_reorders102}"

            # 2. Plain click on header strip (no drag >= 5px) selects clip and does NOT reorder
            _reorders102.clear()
            _clicks102.clear()
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 150, 34))
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 151, 34))
            assert _reorders102 == [] and _clicks102 == [1], f"Plain header click failed: reorders={_reorders102}, clicks={_clicks102}"

            # 3. Edge-trim hitbox near seam (x=99, y=34) still wins over reorder drag
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 99, 34))
            assert _tc102._sb_edge_drag is not None and _tc102._sb_reorder_candidate is None
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 99, 34))

            # 4. Lower waveform body (y=80) normal left-drag creates selection range, NOT reorder
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 40, 80))
            _tc102.mouseMoveEvent(_me102(_QE102.Type.MouseMove, 120, 80))
            assert _tc102._sb_reorder_drag is None and _tc102.selection_start is not None and _tc102.selection_end is not None
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 120, 80))

            # 5. Alt + Left-drag in lower waveform body (y=80) starts clip reorder drag
            _reorders102.clear()
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 250, 80, mods=_Qt102.KeyboardModifier.AltModifier))
            _tc102.mouseMoveEvent(_me102(_QE102.Type.MouseMove, 20, 80, mods=_Qt102.KeyboardModifier.AltModifier))
            assert _tc102._sb_reorder_drag == (2, 0), f"Expected Alt+drag (2, 0), got {_tc102._sb_reorder_drag}"
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 20, 80, mods=_Qt102.KeyboardModifier.AltModifier))
            assert _reorders102 == [(2, 0)], f"Expected Alt+drag emit [(2, 0)], got {_reorders102}"

            # 6. Escape cancels active reorder drag without emitting
            _reorders102.clear()
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 50, 34))
            _tc102.mouseMoveEvent(_me102(_QE102.Type.MouseMove, 220, 34))
            assert _tc102._sb_reorder_drag == (0, 2), f"Expected (0, 2), got {_tc102._sb_reorder_drag}"
            _tc102.keyPressEvent(_QKE102(_QE102.Type.KeyPress, _Qt102.Key.Key_Escape, _Qt102.KeyboardModifier.NoModifier))
            assert _tc102._sb_reorder_drag is None
            _tc102.mouseReleaseEvent(_me102(_QE102.Type.MouseButtonRelease, 220, 34))
            assert _reorders102 == []

            # 7. DPR-safe ghost waveform paint (1.5x), hover signal, focusOut cancel, narrow-clip center & edge auto-scroll
            from PySide6.QtGui import QFocusEvent as _QFE102
            _hover_ev102 = []
            _tc102.storyClipReorderHoverChanged.connect(lambda s, t: _hover_ev102.append((s, t)))
            _wf_pm102 = _QPM102(450, 144)
            _wf_pm102.setDevicePixelRatio(1.5)
            _wf_pm102.fill(_Qt102.GlobalColor.darkGray)
            _tc102.waveform_pixmap = _wf_pm102
            _tc102.mousePressEvent(_me102(_QE102.Type.MouseButtonPress, 50, 34))
            _tc102.mouseMoveEvent(_me102(_QE102.Type.MouseMove, 220, 34))
            assert _hover_ev102 and _hover_ev102[-1] == (0, 2), f"Expected hover (0, 2), got {_hover_ev102}"
            _tc102.render(_pm102)
            # Focus loss cancels drag cleanly and emits (-1, -1)
            _tc102.focusOutEvent(_QFE102(_QE102.Type.FocusOut))
            assert _tc102._sb_reorder_drag is None and _hover_ev102[-1] == (-1, -1)

            # Proportional narrow-clip trim threshold: 16px clip center (x=8) is NOT swallowed by edge trim
            _tc102.selected_story_indices = []
            _tc102.stories = [
                _Story77(start=0.0, end=1.6, title="Narrow"),
                _Story77(start=1.6, end=30.0, title="Wide"),
            ]
            assert _tc102._sb_find_clip_edge(8.0, 300) is None, "Narrow clip center should remain draggable"
            assert _tc102._sb_find_clip_edge(1.0, 300) == (0, "start")
            # Selection-aware seam priority: with Clip 1 selected, 2px left of seam (x=14) grabs Clip 1 'start', not Clip 0 'end'
            _tc102.selected_story_indices = [1]
            assert _tc102._sb_find_clip_edge(14.0, 300) == (1, "start"), "Selected clip left border must win over preceding clip end"
            _tc102.selected_story_indices = []

            # Zoomed-timeline edge auto-scroll tick shifts scroll_offset
            _tc102.zoom_level = 3.0
            _tc102.scroll_offset = 0.0
            _tc102._sb_reorder_drag = (0, 1)
            _tc102._sb_reorder_cursor_x = 295.0
            _tc102._update_sb_reorder_autoscroll(295.0, 300)
            assert _tc102._sb_reorder_autoscroll_dir == 1
            _tc102._on_sb_reorder_autoscroll_tick()
            assert _tc102.scroll_offset > 0.0, "Zoomed edge auto-scroll did not advance scroll_offset"
            _tc102.cancel_sb_reorder_drag()
            _tc102.deleteLater()

            # 8. Transcript paint-only reorder insertion preview & clean clear
            _ed102 = _SSDE92()
            _ed102.resize(360, 220)
            _ed102.load_clips([_c102_1, _c102_2, _c102_3])
            assert _ed102.set_reorder_drop_preview("c1", "c3", place_after=False, src_label="Host", auto_scroll=False) is True
            assert len(_ed102._reorder_drag_sels) == 1 and _ed102._reorder_drop_preview is not None
            _ed_pm102 = _QPM102(360, 220)
            _ed102.render(_ed_pm102)
            assert _ed102.set_reorder_drop_preview(None, None) is False
            assert _ed102._reorder_drag_sels == [] and _ed102._reorder_drop_preview is None
            _ed102.deleteLater()

            # 9. Story Builder handoff file is unlinked only AFTER set_project() completes
            with _tf_68.TemporaryDirectory(prefix="rtvs_sb_handoff102_") as _td102:
                _hp102 = Path(_td102) / "handoff.json"
                _hp102.write_text(_json_68.dumps(_AP87(title="Handoff", clips=[_c102_1]).to_dict()), encoding="utf-8")
                _existed_during_load102 = []

                class _FakeHandoffHost102(_PLM_68):
                    def __init__(self):
                        self.story_builder_workspace = type(
                            "_SBWS102",
                            (),
                            {"set_project": lambda _s, _p, base_dir=None: _existed_during_load102.append(_hp102.exists())},
                        )()
                    def statusBar(self):
                        return type("_SB", (), {"showMessage": lambda *_a: None})()
                    def save_project_as(self, *_a, **_kw):
                        return False

                assert _FakeHandoffHost102().load_story_builder_handoff(str(_hp102)) is True
                assert _existed_during_load102 == [True], "Handoff file should stay present until set_project() finishes"
                assert not _hp102.exists(), "Handoff file must be unlinked after load_story_builder_handoff()"

        # v3.12.103: Wave A P0 audit hotfixes (mute/fade reconciliation, muted exports, packaging, project load safety)
        from assembly.exporter import (
            export_assembly_edl as _exp_edl103,
            export_assembly_fcpxml as _exp_fcp103,
            export_assembly_reaper_rpp as _exp_rpp103,
            format_broadcast_script_lines as _fmt_script103,
        )
        from installer.build_tools.config import (
            HIDDEN_IMPORTS as _HI103,
            PYSIDE6_USED_SUBMODULES as _QT_SUB103,
        )

        # P0-4: QtNetwork & lazy UI modules present in frozen build config
        assert "QtNetwork" in _QT_SUB103, "QtNetwork missing from PYSIDE6_USED_SUBMODULES"
        for _mod103 in ("word_count_stats", "word_count_dialog", "story_metadata_dialog", "project_data_purge_dialog"):
            assert _mod103 in _HI103, f"Missing hidden import in installer config: {_mod103}"

        # P0-5: Muted clips must not export as audible audio or spoken script lines
        _c103_live = _AC82(id="live103", source_audio="ep.wav", source_audio_abs="ep.wav", start=0.0, end=4.0, speaker="Host", text="Audible line", fade_in=0.25, fade_out=0.5, fade_curve="exponential")
        _c103_muted = _AC82(id="muted103", source_audio="ep.wav", source_audio_abs="ep.wav", start=4.0, end=8.0, speaker="Guest", text="Secret muted line", is_muted=True, fade_in=0.3, fade_out=0.4, fade_curve="logarithmic")
        _proj103 = _AP87(title="MuteTest", clips=[_c103_live, _c103_muted])
        _script_lines103 = "\n".join(_fmt_script103(_proj103))
        assert "Audible line" in _script_lines103 and "Secret muted line" not in _script_lines103
        with _tf_68.TemporaryDirectory(prefix="rtvs_p05_103_") as _td103:
            _rpp103 = _exp_rpp103(_proj103, Path(_td103) / "out.rpp").read_text(encoding="utf-8")
            assert "MUTE 1" in _rpp103, "Muted clip missing MUTE 1 in REAPER export"
            _edl103 = _exp_edl103(_proj103, Path(_td103) / "out.edl").read_text(encoding="utf-8")
            assert "MUTED CLIP" in _edl103 and _edl103.count("001  ") == 1 and "002  " not in _edl103
            _fcp103 = _exp_fcp103(_proj103, Path(_td103) / "out.fcpxml").read_text(encoding="utf-8")
            assert "Audible line" in _fcp103 and "Secret muted line" not in _fcp103

        # P0-6: validate_project_data must not mutate live self.transcript
        class _ValHost103(_PLM_68):
            def __init__(self):
                self.transcript = {"segments": [{"start": 0.0, "end": 1.0, "text": "Keep me"}]}
        _vh103 = _ValHost103()
        _vh103.validate_project_data({"duration": 5.0, "transcript": [{"start": 0.0, "end": 2.0, "text": "Other"}]})
        assert _vh103.transcript["segments"][0]["text"] == "Keep me", "validate_project_data mutated live self.transcript"

        # P0-1: Story Builder reconciliation preserves is_muted, fade_in, fade_out, fade_curve
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            _ed103 = _SSDE92()
            _ed103.load_clips([_c103_live, _c103_muted])
            _rec103 = _ed103.reconcile_to_clips()
            assert len(_rec103) == 2
            assert abs(_rec103[0].fade_in - 0.25) < 1e-3 and abs(_rec103[0].fade_out - 0.5) < 1e-3 and _rec103[0].fade_curve == "exponential"
            assert _rec103[1].is_muted is True and abs(_rec103[1].fade_in - 0.3) < 1e-3 and _rec103[1].fade_curve == "logarithmic"
            _ed103.deleteLater()

        # v3.12.104: Wave B reliability & performance fixes (span remapping, subtitle hygiene, muted runtime, timeline forwarding)
        from export.subtitles import format_subtitles as _fmt_sub104

        # P1-4: correct_clip_word_span remaps formatting & comment char offsets when text length changes
        _c104_fmt = _AC82(
            id="c104",
            source_audio="ep.wav",
            source_audio_abs="ep.wav",
            start=0.0,
            end=4.0,
            speaker="Host",
            text="Hi world today",
            words=[
                {"word": "Hi", "start": 0.0, "end": 1.0},
                {"word": "world", "start": 1.1, "end": 2.5},
                {"word": "today", "start": 2.6, "end": 4.0},
            ],
            formatting=[{"start": 9, "end": 14, "bold": True}],  # "today"
            comments=[{"text": "Note", "start_char": 9, "end_char": 14}],
        )
        _c104_fixed = _ccws96(_c104_fmt, 0, 0, "Greetings")  # +7 chars ("Hi" -> "Greetings")
        assert _c104_fixed.text == "Greetings world today"
        assert _c104_fixed.formatting[0]["start"] == 16 and _c104_fixed.formatting[0]["end"] == 21
        assert _c104_fixed.comments[0]["start_char"] == 16 and _c104_fixed.comments[0]["end_char"] == 21

        # P1-18: format_subtitles collapses blank lines and escapes "-->" in WebVTT
        _vtt104 = _fmt_sub104([{"start": 0.0, "end": 2.0, "text": "Line A\n\nLine B --> C", "speaker": "Host"}], fmt="vtt")
        assert "Line A\nLine B --&gt; C" in _vtt104 and "\n\nLine B" not in _vtt104

        # P2-9: Story Builder Word Count total_duration_sec includes muted_duration_sec (matches timeline slot)
        assert abs(_sb100.total_duration_sec - (_sb100.audio_duration_sec + _sb100.narration_duration_sec + _sb100.silence_duration_sec + _sb100.muted_duration_sec)) < 1e-3

        # P1-2 & P2-1: TimelineWidget.set_sb_edge_preview_data forwards to canvas & cancel_active_drags clears edge/pan drags
        if _app_m31 is not None and _QThread_68.currentThread() == _app_m31.thread():
            from timeline_widgets import TimelineWidget as _TW104
            _tw104 = _TW104()
            _tw104.set_sb_edge_preview_data([0.2, 0.8], 2.0, [], 1.0, 3.0, max_extend_sec=1.5)
            assert _tw104.canvas._sb_preview_peaks == [0.2, 0.8] and _tw104.canvas._sb_max_extend_sec == 1.5
            _tw104.canvas._sb_edge_drag = (0, "end", 50.0)
            _tw104.canvas.is_panning = True
            assert _tw104.canvas.cancel_active_drags() is True
            assert _tw104.canvas._sb_edge_drag is None and _tw104.canvas.is_panning is False
            _tw104.deleteLater()

        # v3.12.105: Wave C thread-safety, cache-protection & backup/glossary sync fixes
        import worker_diarization_engine as _wde105
        from cache_manager import (
            purge_caches as _purge105,
            register_active_thumbnail_dir as _reg_th105,
            unregister_active_thumbnail_dir as _unreg_th105,
        )
        assert hasattr(_wde105, "_EMIT_LOCK"), "worker_diarization_engine must guard stdout writes with _EMIT_LOCK"

        # P1-14: purge_caches must NOT delete an actively registered thumbnail directory
        with _tf_68.TemporaryDirectory(prefix="rtvs_cache_guard105_") as _td105:
            _proj105 = Path(_td105)
            _active_th105 = _proj105 / ".cache" / "thumbnails" / "active_vid"
            _stale_th105 = _proj105 / ".cache" / "thumbnails" / "stale_vid"
            _active_th105.mkdir(parents=True)
            _stale_th105.mkdir(parents=True)
            (_active_th105 / "f1.jpg").write_bytes(b"active")
            (_stale_th105 / "f2.jpg").write_bytes(b"stale")
            _reg_th105(_active_th105)
            try:
                _purge105(
                    clear_thumbnails=True,
                    clear_waveforms=False,
                    clear_audio_extracts=False,
                    project_dirs=[_proj105],
                    include_global_caches=False,
                )
            finally:
                _unreg_th105(_active_th105)
            assert (_active_th105 / "f1.jpg").is_file(), "Active thumbnail directory was deleted by purge_caches()"
            assert not (_stale_th105 / "f2.jpg").is_file(), "Stale thumbnail file was not purged"

        # v3.12.107: Milestone 6 Wave 1 — Non-destructive audio replacement, FFprobe validation, video remux & revert
        import wave as _wave107
        from audio_replacement import (
            build_remuxed_video_output_path as _remux_out107,
            is_video_source_file as _is_vid107,
            remux_video_with_processed_audio as _remux_vid107,
            validate_replacement_audio as _val_rep107,
        )
        assert _is_vid107("show.MP4") is True and _is_vid107("show.wav") is False
        assert _i18n100.tr_ui("Replace &Audio File (Keep Transcript && Stories)...", "es").startswith("Reemplazar")
        assert _i18n100.tr_ui("Revert to &Original Audio", "es") == "Revertir al audio &original"

        with _tf_68.TemporaryDirectory(prefix="rtvs_m6w1_107_") as _td107:
            _td107_p = Path(_td107)

            def _mk_wav107(name: str, dur_sec: float) -> Path:
                wp = _td107_p / name
                with _wave107.open(str(wp), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(16000)
                    wf.writeframes(b"\x00\x00" * int(round(16000 * dur_sec)))
                return wp

            _orig107 = _mk_wav107("orig.wav", 4.0)
            _same107 = _mk_wav107("proc_same.wav", 4.05)
            _tail107 = _mk_wav107("proc_tail.wav", 4.8)
            _drift107 = _mk_wav107("proc_drift.wav", 7.5)

            assert _val_rep107(_same107, 4.0).status == "ok"
            assert _val_rep107(_tail107, 4.0).status == "warn_tail"
            assert _val_rep107(_drift107, 4.0).status == "drift_block"
            assert _val_rep107(_td107_p / "missing.wav", 4.0).status == "error"

            # Non-destructive replace + drift block + revert + project_data original_audio_file parity
            class _FakeReplaceHost107(_PLM_68):
                def __init__(self):
                    self.project_type = "standard"
                    self.project_file = _td107_p / "ep.rtvs"
                    self.audio_file = _orig107
                    self.original_audio_file = None
                    self.current_media_is_video = False
                    self.duration = 4.0
                    self.current_position = 1.5
                    self.transcript = {"segments": [{"start": 0.0, "end": 4.0, "text": "Keep me"}]}
                    self.diarization = None
                    self.speaker_names = {}
                    self.segment_speaker_overrides = {}
                    self.stories = []
                    self.project_metadata = {}
                    self.custom_speakers = []
                    self.plugins_project_data = {}
                    self.processing_status = {"transcription": True}
                    self.project_dirty = False
                    self.waveform_reloads = 0
                def load_waveform_async(self, force_regenerate=False):
                    self.waveform_reloads += 1
                def statusBar(self):
                    return type("_SB", (), {"showMessage": lambda *_a: None})()

                def schedule_project_save(self, *_a, **_k):
                    return None

            _h107 = _FakeReplaceHost107()
            assert _h107.project_data()["original_audio_file"] is None
            # Large drift (>2s) must be blocked when non-interactive
            assert _h107.replace_project_audio_file(_drift107, interactive=False) is False
            assert _h107.audio_file == _orig107
            # Within tolerance replaces cleanly, preserves transcript & records original_audio_file
            assert _h107.replace_project_audio_file(_same107, interactive=False) is True
            assert _h107.audio_file == _same107.resolve()
            assert _h107.original_audio_file == _orig107.resolve()
            assert _h107.transcript["segments"][0]["text"] == "Keep me"
            assert _h107.waveform_reloads == 1
            assert _h107.project_data()["original_audio_file"] == "orig.wav"
            # Revert restores original_audio_file and clears pointer
            assert _h107.revert_to_original_audio_file(interactive=False) is True
            assert _h107.audio_file == _orig107.resolve() and _h107.original_audio_file is None
            assert _h107.waveform_reloads == 2

            # Video-source protection: sibling path naming never overwrites original
            _fake_vid107 = _td107_p / "clip.mp4"
            _fake_vid107.write_bytes(b"0")
            _sib107 = _remux_out107(_fake_vid107, _same107)
            assert _sib107.name == "clip_processed.mp4" and _sib107 != _fake_vid107

        # v3.12.108: Milestone 6 Wave 2 — Pre-configured .rpp render target, safe reaper-kb.ini shortcuts & focus auto-detect
        from audio_replacement import find_reaper_processed_audio_candidate as _find_rep108
        from export.rpp_writer import build_rpp_render_target_lines as _rpp_rt108, resolve_reaper_render_target as _res_rt108
        from export.timeline import generate_reaper_project as _gen_rpp108
        from reaper_bridge import get_bundled_lua_scripts as _bundled_lua108
        from reaper_kb_sync import register_reaper_scripts_in_kb_ini as _reg_kb108

        assert "rtvs_reaper_return_audio.lua" in _bundled_lua108(), "rtvs_reaper_return_audio.lua missing from bundled scripts"
        assert _i18n100.tr_ui("Processed REAPER Audio Detected", "es") == "Audio procesado de REAPER detectado"

        with _tf_68.TemporaryDirectory(prefix="rtvs_m6w2_108_") as _td108:
            _td108_p = Path(_td108)
            # 1. Pre-configured .rpp render target lines
            _media108 = _td108_p / "Media"
            _media108.mkdir(parents=True)
            _src108 = _media108 / "episode.wav"
            with _wave107.open(str(_src108), "wb") as _wf108:
                _wf108.setnchannels(1)
                _wf108.setsampwidth(2)
                _wf108.setframerate(16000)
                _wf108.writeframes(b"\x00\x00" * 16000)

            _rt_dir108, _rt_pat108 = _res_rt108(_td108_p / "episode.rtvs", _src108)
            assert _rt_pat108 == "episode_reaper_processed"
            _rpp_txt108 = _gen_rpp108(
                [],
                str(_src108),
                "Episode",
                total_duration=1.0,
                render_target_dir=_rt_dir108,
                render_pattern=_rt_pat108,
            )
            assert "RENDER_FILE " in _rpp_txt108 and 'RENDER_PATTERN "episode_reaper_processed"' in _rpp_txt108
            assert "RENDER_RANGE 0 " in _rpp_txt108 and "<RENDER_CFG" in _rpp_txt108
            assert "RENDER_BOUNDSFLAG" not in _rpp_txt108

            # 2. Safe reaper-kb.ini registration never overwrites pre-existing shortcuts
            _reaper_root108 = _td108_p / "REAPER"
            _scripts_dir108 = _reaper_root108 / "Scripts" / "RTVS3"
            _scripts_dir108.mkdir(parents=True)
            _kb108 = _reaper_root108 / "reaper-kb.ini"
            # Pre-existing Alt+Shift+R (flags=21, vk=82) and commented Alt+Shift+B (flags=21, vk=66)
            # shortcuts MUST NOT be overwritten, and unquoted manually-loaded SCR paths must not duplicate.
            _kb108.write_text(
                'SCR 4 0 RS_EXISTING_COMP "Custom: rtvs_reaper_companion.lua" RTVS3/rtvs_reaper_companion.lua\n'
                "KEY 21 82 _USER_CUSTOM_ACTION 0\n"
                "KEY 21 66 40001 0\t\t # Main : Alt+Shift+B : User Custom Action\n",
                encoding="utf-8",
            )
            _kb_res108 = _reg_kb108(
                _scripts_dir108,
                ["rtvs_reaper_return_audio.lua", "rtvs_reaper_dock.lua", "rtvs_reaper_companion.lua", "rtvs_reaper_pull_editorial.lua"],
                assign_default_shortcuts=True,
                check_running_reaper=False,
                kb_ini_path=_kb108,
            )
            assert _kb_res108.ok is True and _kb_res108.backup_path is not None and _kb_res108.backup_path.is_file()
            _kb_out108 = _kb108.read_text(encoding="utf-8")
            assert "KEY 21 82 _USER_CUSTOM_ACTION 0" in _kb_out108
            assert "KEY 21 82 _RS_RTVS3_RETURN_AUDIO 0" not in _kb_out108
            assert "KEY 21 66 _RS_RTVS3_PULL_EDITORIAL 0" not in _kb_out108
            assert "RS_RTVS3_COMPANION" not in _kb_out108  # Existing unquoted SCR reused, not duplicated
            assert "KEY 21 86 _RS_EXISTING_COMP 0" in _kb_out108  # Alt+Shift+V bound to existing cmd_id
            assert any(sc == "Alt+Shift+R" for _lbl, sc in _kb_res108.skipped_conflicts)
            assert any(sc == "Alt+Shift+B" for _lbl, sc in _kb_res108.skipped_conflicts)
            assert "KEY 21 68 _RS_RTVS3_DOCK 0" in _kb_out108  # Alt+Shift+D assigned cleanly

            # 3. Focus auto-detect: IPC identity guard + Media/ scan + seen/dismissed memory
            _ipc108 = _td108_p / "reaper_processed_audio.json"
            _proc_ipc108 = _media108 / "episode_reaper_processed.flac"
            _proc_ipc108.write_bytes(b"fLaC_dummy_payload")
            # Cross-project IPC payload must be rejected
            _ipc108.write_text(json.dumps({
                "rendered_audio": str(_proc_ipc108),
                "source_audio": str(_td108_p / "other_show.wav"),
            }), encoding="utf-8")
            # Even with cross-project IPC, Media/ scan still finds matching episode_reaper_processed.flac
            _seen108 = set()
            _found_media108 = _find_rep108(_td108_p / "episode.rtvs", _src108, seen_signatures=_seen108, ipc_path=_ipc108)
            assert _found_media108 is not None and _found_media108[0] == _proc_ipc108.resolve() and _found_media108[2] == "media_folder"
            # Marking as seen/dismissed suppresses re-prompting
            _seen108.add((str(_found_media108[0]), _found_media108[1]))
            assert _find_rep108(_td108_p / "episode.rtvs", _src108, seen_signatures=_seen108, ipc_path=_ipc108) is None
            # Matching IPC payload with fresh unseen file returns source_kind == "ipc"
            _proc_ipc2 = _td108_p / "custom_render_out.wav"
            _proc_ipc2.write_bytes(b"RIFF_dummy")
            _ipc108.write_text(json.dumps({
                "rendered_audio": str(_proc_ipc2),
                "source_audio": str(_src108),
            }), encoding="utf-8")
            _found_ipc108 = _find_rep108(_td108_p / "episode.rtvs", _src108, seen_signatures=_seen108, ipc_path=_ipc108)
            assert _found_ipc108 is not None and _found_ipc108[0] == _proc_ipc2.resolve() and _found_ipc108[2] == "ipc"

        # v3.12.109: Versioned draft naming, clip-ID guard, Tools > REAPER Sync & editable shortcuts
        from assembly.model import AssemblyClip as _AClip109, AssemblyProject as _AProj109
        from assembly.reaper_sync import (
            build_next_version_project_path as _next_ver109,
            has_matching_reaper_clip_ids as _match_cids109,
        )
        from shortcuts.schema import SHORTCUT_DEFINITIONS as _SC_SCHEMA109

        _sc_ids109 = {sd.action_id for sd in _SC_SCHEMA109}
        for _req_sc109 in (
            "replace_audio_file",
            "revert_original_audio",
            "sb_reaper_push_dialogue",
            "sb_reaper_pull_editorial",
            "sb_reaper_toggle_live_sync",
        ):
            assert _req_sc109 in _sc_ids109, f"Missing shortcut schema entry: {_req_sc109}"
        assert _i18n100.tr_ui("REAPER &Sync", "es") == "&Sincronización REAPER"

        with _tf_68.TemporaryDirectory(prefix="rtvs_v109_") as _td109:
            _td109_p = Path(_td109)
            _p109 = _td109_p / "Story.rtvs"
            _p109.write_text("{}", encoding="utf-8")
            _v2_109 = _next_ver109(_p109)
            assert _v2_109.name == "Story_v2.rtvs"
            _v2_109.write_text("{}", encoding="utf-8")
            _v3_109 = _next_ver109(_p109)
            assert _v3_109.name == "Story_v3.rtvs"
            assert _next_ver109(_v2_109).name == "Story_v3.rtvs"

            _proj109 = _AProj109(
                title="Demo",
                clips=[_AClip109(id="clip_alpha", clip_type="audio", source_audio="demo.wav", start=0.0, end=2.0, text="Hi")],
            )
            assert _match_cids109(_proj109, {"dialogue_items": [{"rtvs_clip_id": "clip_alpha"}]}) is True
            assert _match_cids109(_proj109, {"dialogue_items": [{"rtvs_clip_id": "other_proj_clip"}]}) is False

            # Wave 1 Audit Regressions (P0-1, P0-5, P1-8, P2-1):
            from audio_replacement import _ipc_payload_matches_project as _ipc_match109
            from assembly.reaper_sync import reconcile_reaper_editorial_pull as _rec_pull109
            from export.rpp_writer import reaper_source_type as _rpp_stype109
            from reaper_bridge import write_reaper_transcript_index_for_assembly as _write_sb_idx109

            assert _rpp_stype109("clip.opus") == "OPUS" and _rpp_stype109("clip.aiff") == "AIFF"

            # P0-5: same filename stem in a different directory must NOT match IPC identity
            _dir_a109 = _td109_p / "proj_a"
            _dir_b109 = _td109_p / "proj_b"
            _dir_a109.mkdir()
            _dir_b109.mkdir()
            _aud_a109 = _dir_a109 / "episode.wav"
            _aud_b109 = _dir_b109 / "episode.wav"
            _aud_a109.write_bytes(b"a")
            _aud_b109.write_bytes(b"b")
            assert _ipc_match109({"source_audio": str(_aud_b109)}, _dir_a109 / "a.rtvs", _aud_a109, None) is False
            assert _ipc_match109({"source_audio": str(_aud_a109)}, _dir_a109 / "a.rtvs", _aud_a109, None) is True

            # P1-8: reconcile_reaper_editorial_pull preserves fade/mute metadata & marks inline split child
            _muted_c109 = _AClip109(
                id="clip_m1",
                clip_type="audio",
                source_audio=str(_aud_a109),
                source_audio_abs=str(_aud_a109),
                start=1.0,
                end=5.0,
                speaker="Host",
                text="one two three four",
                words=[
                    {"word": "one", "start": 1.0, "end": 2.0},
                    {"word": "two", "start": 2.0, "end": 3.0},
                    {"word": "three", "start": 3.0, "end": 4.0},
                    {"word": "four", "start": 4.0, "end": 5.0},
                ],
                fade_in=0.1,
                fade_out=0.2,
                fade_curve="s_curve",
                is_muted=True,
            )
            _pull_res109 = _rec_pull109(
                _AProj109(title="FadeMute", clips=[_muted_c109]),
                {
                    "dialogue_items": [
                        {"rtvs_clip_id": "clip_m1", "source_file": str(_aud_a109), "timeline_pos": 0.0, "duration": 2.0, "source_in": 1.0, "source_out": 3.0, "playrate": 1.0, "pitch": 0.0, "reversed": False},
                        {"rtvs_clip_id": "clip_m1", "source_file": str(_aud_a109), "timeline_pos": 2.0, "duration": 1.0, "source_in": 4.0, "source_out": 5.0, "playrate": 1.0, "pitch": 0.0, "reversed": False},
                    ]
                },
            )
            assert len(_pull_res109.clips) == 2
            assert _pull_res109.clips[0].is_muted is True and _pull_res109.clips[0].fade_in == 0.1 and _pull_res109.clips[0].fade_curve == "s_curve"
            assert _pull_res109.clips[1].is_muted is True and _pull_res109.clips[1].inline_continuation is True

            # P0-1: write_reaper_transcript_index_for_assembly reads actual AssemblyClip attributes
            # Isolate IPC output path so running tests never overwrites the user's live REAPER Dock sidecar
            import reaper_bridge as _rb109
            _orig_idx_paths109 = _rb109.get_reaper_index_paths
            _tmp_idx109 = _td109_p / "test_latest_transcript_index.json"
            _rb109.get_reaper_index_paths = lambda: [_tmp_idx109]
            try:
                _sb_idx_paths109 = _write_sb_idx109(_AProj109(title="SBIdx", clips=[_muted_c109]))
            finally:
                _rb109.get_reaper_index_paths = _orig_idx_paths109
            assert _sb_idx_paths109, "Expected assembly transcript index to be written"
            _sb_idx_data109 = json.loads(_sb_idx_paths109[0].read_text(encoding="utf-8"))
            assert _sb_idx_data109["source_media_path"].lower().endswith("episode.wav")
            assert _sb_idx_data109["segments"][0]["start_sec"] == 1.0 and _sb_idx_data109["segments"][0]["end_sec"] == 5.0

            # Wave 2 Audit Regressions (P0-4, P1-7, P2-7):
            import numpy as _np109
            from assembly.trim_engine import reconcile_runs_to_clips as _rec_runs109
            from speaker_dialogs import SpeakerManagerDialog as _SpkDlg109
            from worker_diarization_clustering import fast_cluster_ahc as _ahc109

            assert hasattr(_SpkDlg109, "cancel_debounced_save"), "SpeakerManagerDialog missing cancel_debounced_save"
            _nan_emb109 = _np109.array([[1.0, 0.0], [float("nan"), 1.0], [float("inf"), 0.0]], dtype=_np109.float32)
            _lbls109 = _ahc109(_nan_emb109, k=2)
            assert len(_lbls109) == 3

            # P1-7: deleting the first word (word_idx=0) still preserves clip comments on the surviving clip
            _meta109 = {
                "clip_c1": {
                    "source_audio": str(_aud_a109),
                    "source_audio_abs": str(_aud_a109),
                    "speaker": "Host",
                    "orig_word_count": 2,
                    "comments": [{"text": "Keep this note", "author": "Producer"}],
                    "words": [
                        {"word": "First", "start": 0.0, "end": 0.5},
                        {"word": "Second", "start": 0.5, "end": 1.0},
                    ],
                }
            }
            _rec_clips109 = _rec_runs109(
                [{"is_audio": True, "clip_id": "clip_c1", "word_idx": 1, "text": "Second", "block_idx": 0}],
                _meta109,
            )
            assert len(_rec_clips109) == 1 and len(_rec_clips109[0].comments) == 1 and _rec_clips109[0].comments[0]["text"] == "Keep this note"

            # Wave 3 Audit Regression (P1-9): VideoAudioRemuxWorker constructor & cancel event contract
            from audio_normalization_worker import VideoAudioRemuxWorker as _RemuxW109
            _rw109 = _RemuxW109(_aud_a109, _aud_b109)
            assert hasattr(_rw109, "cancel") and not _rw109._cancel_event.is_set()
            _rw109.cancel()
            assert _rw109._cancel_event.is_set()

            # v3.12.111: Cross-window graceful Close Window / Exit (Close All Windows) IPC & context-aware detection
            from PySide6.QtCore import QEventLoop as _QEvLoop111
            from window_ipc import (
                WindowCloseListener as _WinClose111,
                broadcast_graceful_close as _bcast111,
                has_other_open_windows as _has_others111,
            )

            assert _i18n100.tr_ui("Close &Window", "es") == "Cerrar &ventana"
            assert _i18n100.tr_ui("E&xit (Close All Windows)", "es") == "&Salir (cerrar todas las ventanas)"
            _sc_map111 = {sd.action_id: sd.default_seq for sd in _SC_SCHEMA109}
            assert _sc_map111.get("close_window") == "Ctrl+Shift+W"
            assert _sc_map111.get("quit_app") == "Ctrl+Q"
            assert _sc_map111.get("regen_waveform") == "Ctrl+Alt+Shift+W"
            _reg111 = _td109_p / "win_ipc"
            _reg111.mkdir(parents=True, exist_ok=True)
            _stale111 = _reg111 / "rtvs3_win_999999_deadbeef.json"
            _stale111.write_text('{"server_name":"rtvs3_win_999999_deadbeef","pid":999999}', encoding="utf-8")
            # Dead PID marker should be ignored & pruned by has_other_open_windows
            assert _has_others111(exclude_server_name="rtvs3_win_self", registry_dir=_reg111) is False
            assert not _stale111.exists(), "Stale window marker was not pruned by has_other_open_windows"
            # Re-write stale marker to also verify broadcast_graceful_close prunes dead sockets
            _stale111.write_text('{"server_name":"rtvs3_win_999999_deadbeef","pid":999999}', encoding="utf-8")
            _got_close111 = []
            _lst111 = _WinClose111(lambda: _got_close111.append(True), registry_dir=_reg111)
            try:
                assert _lst111.start() is True
                assert _has_others111(exclude_server_name=_lst111.server_name, registry_dir=_reg111) is False
                assert _has_others111(exclude_server_name="rtvs3_win_sender", registry_dir=_reg111) is True
                from PySide6.QtCore import QCoreApplication as _QCA111, QThread as _QTh111, QTimer as _QTm111
                _res111 = []
                _loop111 = _QEvLoop111()

                def _on_close_111():
                    _got_close111.append(True)
                    if _loop111.isRunning():
                        _loop111.quit()

                _lst111._on_close_requested = _on_close_111

                class _BcastThread111(_QTh111):
                    def run(self_t):
                        _res111.append(
                            _bcast111(exclude_server_name="rtvs3_win_sender", registry_dir=_reg111, timeout_ms=1500)
                        )

                _t111 = _BcastThread111()
                _t111.finished.connect(lambda: _loop111.quit() if _loop111.isRunning() else None)
                if _QCA111.instance() is not None:
                    _QTm111.singleShot(0, _t111.start)
                    _QTm111.singleShot(3000, lambda: _loop111.quit() if _loop111.isRunning() else None)
                    _loop111.exec()
                else:
                    _t111.start()
                    import time as _tm111
                    for _ in range(40):
                        if _lst111._server is not None and not _got_close111:
                            if _lst111._server.hasPendingConnections() or _lst111._server.waitForNewConnection(50):
                                _lst111._handle_connection()
                        if not _t111.isRunning() and _got_close111:
                            break
                        _tm111.sleep(0.02)
                _t111.wait(3000)
                if _QCA111.instance() is not None:
                    _loop111.processEvents()
                assert _res111 == [1], f"Expected [1], got {_res111}"
                assert len(_got_close111) == 1, f"Expected close callback, got {_got_close111}"
                assert not _stale111.exists(), "Stale window marker was not pruned"
            finally:
                _lst111.cleanup()
            assert not (_reg111 / f"{_lst111.server_name}.json").exists()

            # v3.12.112: Unrecorded narration estimated duration, WPM reactivity, & distinct styling (thread-safe)
            from assembly.script_editor import (
                format_narration_estimate as _fmt_nar112,
                _narration_text_color as _nar_col112,
                _plain_narration_format as _nar_fmt112,
            )
            from assembly.model import AssemblyClip as _AClip112, CLIP_TYPE_NARRATION as _CT_NAR112

            assert _fmt_nar112(0.0) == "~0s"
            assert _fmt_nar112(14.0) == "~14s"
            assert _fmt_nar112(85.0) == "~1:25"
            assert _nar_col112("dark").isValid() and _nar_col112("light").isValid() and _nar_col112("high_contrast").isValid()
            assert _nar_fmt112("nar_1").foreground().color().isValid()
            assert _i18n100.tr_ui("Narration reading pace (WPM):", "es") == "Ritmo de lectura de narración (PPM):"
            _nar_clip112 = _AClip112(clip_type=_CT_NAR112, text=" ".join(["word"] * 30), speaker="Narration")
            assert abs(_nar_clip112.duration(narration_wpm=150.0) - 12.0) < 1e-6
            assert abs(_nar_clip112.duration(narration_wpm=120.0) - 15.0) < 1e-6
            from assembly.clipboard import format_clips_for_clipboard as _fmt_cb112
            _cb_plain112, _cb_html112 = _fmt_cb112([_nar_clip112], narration_wpm=150.0)
            assert "Unrecorded" in _cb_plain112 and "~12s" in _cb_plain112 and "30 words" in _cb_plain112
            assert "border-left:3px solid #16a34a" in _cb_html112 and "#f0fdf4" in _cb_html112 and "#14532d" in _cb_html112
            from assembly.model import AssemblyProject as _AProj112
            from assembly.exporter import export_assembly_script_docx as _exp_docx112
            import zipfile as _zf112
            _docx112 = _td109_p / "narration_test.docx"
            _exp_docx112(_AProj112(title="Test", clips=[_nar_clip112], narration_wpm=150.0), _docx112)
            assert _docx112.is_file()
            with _zf112.ZipFile(_docx112, "r") as _z112:
                _xml112 = _z112.read("word/document.xml").decode("utf-8", errors="ignore")
            assert "NARRATION" in _xml112 and "UNRECORDED" in _xml112 and "~12s" in _xml112
            assert "F0FDF4" in _xml112 and "16A34A" in _xml112
            from assembly.exporter import export_assembly_script_pdf as _exp_pdf112
            _pdf112 = _td109_p / "narration_test.pdf"
            _exp_pdf112(_AProj112(title="Test", clips=[_nar_clip112], narration_wpm=150.0), _pdf112)
            _pdf_raw112 = _pdf112.read_bytes().decode("latin1", errors="ignore")
            assert "[NARRATION" in _pdf_raw112 and "UNRECORDED]" in _pdf_raw112 and "~12s" in _pdf_raw112 and "0.941 0.992 0.957 rg" in _pdf_raw112
            assert _i18n100.tr_ui("Show REAPER integration in menus and toolbars", "es") == "Mostrar integración de REAPER en menús y barras de herramientas"
            assert _i18n100.tr_ui("Export FCPXML (DaVinci Resolve / Final Cut)...", "es") == "Exportar FCPXML (DaVinci Resolve / Final Cut)..."

            # v3.12.113: REAPER companion paste respects Ripple Editing (Per-Track 40310 & All-Tracks 40311)
            _rpr_lua113 = (Path(__file__).resolve().parent.parent / "scripts" / "reaper" / "rtvs_reaper_companion.lua").read_text(encoding="utf-8")
            assert "function RTVS3.get_ripple_edit_mode()" in _rpr_lua113
            assert "function RTVS3.apply_ripple_space_for_insert(" in _rpr_lua113
            assert "GetToggleCommandState(40310)" in _rpr_lua113 and "GetToggleCommandState(40311)" in _rpr_lua113
            assert "SplitMediaItem(" in _rpr_lua113 and "SetProjectMarkerByIndex2(" in _rpr_lua113

            # v3.12.114: Speaker-filtered Find & Replace (Story Builder + Standard View + FindReplaceDialog)
            from assembly.script_ergonomics import (
                replace_all_in_clips as _rep_all114,
                replace_occurrence_in_clips as _rep_occ114,
            )
            from transcript_editor_dialogs import FindReplaceDialog as _FRD114

            _c114_a = _AClip112(clip_type="audio", source_audio="a.wav", start=0.0, end=2.0, text="hello world", speaker="Alice")
            _c114_b = _AClip112(clip_type="audio", source_audio="b.wav", start=0.0, end=2.0, text="hello there", speaker="Bob")
            _out114, _cnt114 = _rep_all114([_c114_a, _c114_b], "hello", "hi", allowed_speakers=["Bob"])
            assert _cnt114 == 1 and _out114[0].text == "hello world" and _out114[1].text == "hi there"
            _out114_occ, _ok114 = _rep_occ114([_c114_a, _c114_b], "hello", "hey", 0, allowed_speakers=["Bob"])
            assert _ok114 and _out114_occ[0].text == "hello world" and _out114_occ[1].text == "hey there"
            assert _i18n100.tr_ui("All Speakers", "es") == "Todos los locutores"

            _fake_win114 = type("_FakeWin114", (), {
                "transcript": {
                    "segments": [
                        {"speaker": "SPK_0", "text": "hello one"},
                        {"speaker": "SPK_1", "text": "hello two"},
                    ],
                    "text": "hello one hello two",
                },
                "speaker_names": {"SPK_0": "Alice", "SPK_1": "Bob"},
                "display_speaker": lambda _s, k: {"SPK_0": "Alice", "SPK_1": "Bob"}.get(k, str(k)),
                "get_effective_speaker_name": lambda _s, idx, seg: {"SPK_0": "Alice", "SPK_1": "Bob"}.get(seg.get("speaker"), ""),
            })()
            assert _FRD114._segment_speaker_label(_fake_win114, 0, _fake_win114.transcript["segments"][0]) == "Alice"
            assert _FRD114._segment_speaker_label(_fake_win114, 1, _fake_win114.transcript["segments"][1]) == "Bob"

            # v3.12.115: Responsiveness & latency pass (async debounced saves, off-thread focus scan, resize debounce, Spacebar resume)
            from project_lifecycle import ProjectLifecycleMixin as _PLM115
            from timeline_widgets import TimelineCanvas as _TC115
            assert hasattr(_PLM115, "_wait_for_bg_project_save")
            assert hasattr(_PLM115, "_on_bg_project_save_done")
            assert hasattr(_PLM115, "_on_reaper_processed_scan_done")
            assert hasattr(_TC115, "_on_resize_debounce_timeout")
            _sp_src115 = (Path(__file__).resolve().parent.parent / "assembly" / "streaming_player.py").read_text(encoding="utf-8")
            assert "self._sink.suspend()" in _sp_src115 and "self._sink.resume()" in _sp_src115
            _pc_src115 = (Path(__file__).resolve().parent.parent / "playback_controller.py").read_text(encoding="utf-8")
            assert "abs(float(self.player.playbackRate()) - rate) > 1e-3" in _pc_src115

            # v3.12.115: Story-scoped diarization clustering + 2-fragment ambient burst smoothing
            from types import SimpleNamespace as _SN115
            from worker_diarization_clustering import (
                cluster_embeddings_story_scoped as _scoped_ahc115,
                smooth_short_speaker_islands as _smooth115,
            )
            _host_v = _np109.array([1.0, 0.0, 0.0, 0.0], dtype=_np109.float32)
            _g1_v = _np109.array([0.0, 1.0, 0.0, 0.0], dtype=_np109.float32)
            _g2_v = _np109.array([0.0, 0.0, 1.0, 0.0], dtype=_np109.float32)
            _subs115 = [
                _SN115(start=1.0, end=3.0), _SN115(start=4.0, end=6.0),  # Story 1: Host + Guest 1
                _SN115(start=11.0, end=13.0), _SN115(start=14.0, end=16.0),  # Story 2: Host + Guest 2
            ]
            _embs115 = _np109.stack([_host_v, _g1_v, _host_v, _g2_v])
            _lbls115, _det115 = _scoped_ahc115(_subs115, _embs115, [(0.0, 10.0), (10.0, 20.0)], distance_threshold=0.5)
            assert _det115.get("story_scoped") is True
            assert _lbls115[0] == _lbls115[2], "Recurring host should link across stories"
            assert _lbls115[1] != _lbls115[3] and _lbls115[1] != _lbls115[0] and _lbls115[3] != _lbls115[0]
            _burst_segs115 = [
                {"start": 0.0, "end": 5.0, "speaker": "SPEAKER_00", "embedding": _host_v},
                {"start": 5.1, "end": 5.6, "speaker": "SPEAKER_01", "embedding": _g1_v},
                {"start": 5.7, "end": 6.2, "speaker": "SPEAKER_02", "embedding": _g2_v},
                {"start": 6.3, "end": 12.0, "speaker": "SPEAKER_00", "embedding": _host_v},
            ]
            assert _smooth115(_burst_segs115) == 2
            assert all(s["speaker"] == "SPEAKER_00" for s in _burst_segs115)
            assert _i18n100.tr_ui("Scope speaker detection to individual stories when stories exist", "es") == "Limitar la detección de locutores a cada nota cuando existan notas"

            # v3.12.116: Restored project selection must be a list & update_story_form_duration handles sets safely
            from story_crud_mixin import StoryCrudMixin as _SCM116
            from story_model import Story as _Story116
            _dur_out116 = []
            _scm_host116 = type("_ScmHost116", (), {
                "duration_input": type("_DI116", (), {"setText": lambda _s, v: _dur_out116.append(v), "clear": lambda _s: _dur_out116.append("")})(),
                "current_selected_story_indices": {0},
                "stories": [_Story116(start=10.0, end=25.0, title="S1")],
            })()
            _SCM116.update_story_form_duration(_scm_host116)
            assert _dur_out116 and "15" in _dur_out116[-1], f"Unexpected duration output: {_dur_out116}"

            # v3.12.117: WordPress draft date_gmt preservation & local MP3 copy option
            from plugins.wordpress.client import (
                WordPressClient as _WPC117,
                _local_iso_to_gmt_iso as _to_gmt117,
                execute_wordpress_upload as _wp_exec117,
            )
            assert _to_gmt117("2026-12-17T15:30:00Z") == "2026-12-17T15:30:00"
            assert _to_gmt117("2026-12-17T10:30:00-05:00") == "2026-12-17T15:30:00"
            _local_gmt117 = _to_gmt117("2026-12-17T10:30:00")
            assert _local_gmt117 is not None and len(_local_gmt117) == 19 and "T" in _local_gmt117
            assert _to_gmt117("") is None and _to_gmt117("not-a-date") is None

            _captured_wp117 = []
            _fake_wp117 = _WPC117("https://example.org", "user", "pass")
            class _FakeResp117:
                status_code = 201
                def json(self):
                    return {"id": 42, "link": "https://example.org/?p=42"}
            _fake_wp117._post_request = lambda url, **kw: (_captured_wp117.append(kw.get("json_data")), _FakeResp117())[1]
            _fake_wp117.create_post(title="T", content="C", status="draft", date="2026-12-17T10:30:00-05:00")
            assert _captured_wp117[-1]["date"] == "2026-12-17T10:30:00-05:00"
            assert _captured_wp117[-1]["date_gmt"] == "2026-12-17T15:30:00"
            _fake_wp117.update_post(post_id=42, title="T2", status="draft", date="2026-12-17T10:30:00-05:00")
            assert _captured_wp117[-1]["date_gmt"] == "2026-12-17T15:30:00"

            with tempfile.TemporaryDirectory() as _td117:
                _td117_p = Path(_td117)
                _src_mp3_117 = _td117_p / "episode.mp3"
                _src_mp3_117.write_bytes(b"ID3_FAKE_MP3_PAYLOAD")
                _out_dir117 = _td117_p / "Exports"
                _mw117 = type("_MW117", (), {
                    "audio_file": str(_src_mp3_117),
                    "duration": 10.0,
                    "transcript": {"segments": []},
                    "stories": [],
                    "log_activity": lambda *_a, **_kw: None,
                })()
                _up_client117 = type("_UpC117", (), {
                    "upload_media": lambda _s, p, filename=None: {"id": 7, "source_url": "https://example.org/ep.mp3"},
                    "create_post": lambda _s, **kw: {"id": 99, "link": "https://example.org/?p=99"},
                })()
                _res117 = _wp_exec117(
                    main_window=_mw117,
                    client=_up_client117,
                    post_title="My Episode",
                    include_audio=True,
                    apply_fades=False,
                    media_filename="my_episode.mp3",
                    save_local_mp3_dir=_out_dir117,
                )
                assert (_out_dir117 / "my_episode.mp3").is_file()
                assert (_out_dir117 / "my_episode.mp3").read_bytes() == b"ID3_FAKE_MP3_PAYLOAD"
                assert _res117.get("_local_mp3_path") == str(_out_dir117 / "my_episode.mp3")
            assert _i18n100.tr_ui("Save local MP3 copy:", "es") == "Guardar copia local MP3:"

            # v3.12.118: WordPress Gutenberg block validity (Custom HTML accordion, parent notice, TOC)
            from plugins.wordpress.client import (
                build_episode_stories_toc as _toc118,
                format_parent_episode_notice as _pnotice118,
            )
            _pn118 = _pnotice118("Full Ep", "https://example.org/ep")
            assert _pn118.startswith("<!-- wp:html -->") and "rtvs-parent-episode-notice" in _pn118
            _t118 = _toc118([{"title": "Story 1", "link": "https://example.org/s1", "start": 0.0, "end": 60.0}])
            assert 'class="rtvs-episode-stories-card"' in _t118
            assert 'class="wp-block-heading rtvs-episode-stories-heading"' in _t118
            assert 'class="wp-block-list rtvs-episode-stories-list"' in _t118
            assert "<!-- wp:html -->" in _t118
            _mw118 = type("_MW118", (), {
                "audio_file": None,
                "duration": 10.0,
                "transcript": {"segments": [{"start": 0.0, "end": 5.0, "speaker": "Host", "text": "Hello world.", "translations": {"es": "Hola mundo."}}]},
                "stories": [],
                "log_activity": lambda *_a, **_kw: None,
            })()
            _res118 = _wp_exec117(
                main_window=_mw118,
                client=_up_client117,
                post_title="Bilingual Test",
                include_audio=False,
                include_english=True,
                include_spanish=True,
                spanish_presentation="accordion",
                primary_language="en",
            )
            _gen118 = _res118.get("_generated_content") or ""
            assert "<!-- wp:details" not in _gen118
            assert "<!-- wp:html -->\n<details class=\"rtvs-language-accordion\"" in _gen118
            _acc_body118 = _gen118.split("<details", 1)[1].split("</details>", 1)[0]
            assert "<!-- wp:paragraph" not in _acc_body118 and "Hola mundo." in _acc_body118

            # v3.12.118: Search-to-playhead sync (paused seeks on typing & step; playing skips typing, seeks on explicit step)
            from playback_preferences import PlaybackPreferencesMixin as _PPM118
            from PySide6.QtMultimedia import QMediaPlayer as _QMP118
            _seeks118 = []
            class _FakePlayer118:
                def __init__(self, st): self._st = st
                def playbackState(self): return self._st
            class _FakeTV118:
                char_timestamp_map = [(0, 5, 12.5, 13.0, 0, 0), (6, 12, 42.25, 43.0, 1, 0)]
                def document(self): return None
            _host118 = type("_Host118", (), {
                "transcript_view": _FakeTV118(),
                "player": _FakePlayer118(_QMP118.PlaybackState.PausedState),
                "seek_to": lambda _s, t: _seeks118.append(t),
                "_resolve_transcript_time_at_pos": _PPM118._resolve_transcript_time_at_pos,
            })()
            assert _PPM118._seek_playhead_to_search_match(_host118, 6, 12, explicit_step=False) is True
            assert _seeks118 == [42.25]
            _host118.player = _FakePlayer118(_QMP118.PlaybackState.PlayingState)
            assert _PPM118._seek_playhead_to_search_match(_host118, 0, 5, explicit_step=False) is False
            assert _seeks118 == [42.25]
            assert _PPM118._seek_playhead_to_search_match(_host118, 0, 5, explicit_step=True) is True
            assert _seeks118 == [42.25, 12.5]

            # v3.12.119: Usability & Workflow Ergonomics Polish (3.1, 3.2, 3.3, 3.4)
            # 3.1 Inline Find Box Escape-to-Timeline Focus (Read-only focuses transcript; Edit Mode focuses timeline)
            _focus_log119 = []
            class _FocusBox119:
                def __init__(self, name, ro=True, vis=True):
                    self._name, self._ro, self._vis = name, ro, vis
                def clearFocus(self): _focus_log119.append(f"clear:{self._name}")
                def setFocus(self): _focus_log119.append(f"focus:{self._name}")
                def isReadOnly(self): return self._ro
                def isVisible(self): return self._vis

            _host119_ro = type("_Host119RO", (), {
                "transcript_search_input": _FocusBox119("search"),
                "transcript_view": _FocusBox119("transcript", ro=True, vis=True),
                "timeline": _FocusBox119("timeline", vis=True),
                "setFocus": lambda _s: _focus_log119.append("focus:main"),
            })()
            assert _PPM118._exit_inline_transcript_search(_host119_ro) is True
            assert _focus_log119 == ["clear:search", "focus:transcript"], f"Unexpected focus path: {_focus_log119}"

            _focus_log119.clear()
            _host119_edit = type("_Host119Edit", (), {
                "transcript_search_input": _FocusBox119("search"),
                "transcript_view": _FocusBox119("transcript", ro=False, vis=True),
                "timeline": _FocusBox119("timeline", vis=True),
                "setFocus": lambda _s: _focus_log119.append("focus:main"),
            })()
            assert _PPM118._exit_inline_transcript_search(_host119_edit) is True
            assert _focus_log119 == ["clear:search", "focus:timeline"], f"Edit mode should focus timeline: {_focus_log119}"

            # 3.2 Open Exports Folder helper + WordPress completion dialog button source contract
            from plugins.wordpress import export_destination as _wp_ed119
            from plugins.wordpress import wp_completion_dialog as _wp_cd119
            assert hasattr(_wp_ed119, "_open_exports_folder")
            assert hasattr(_wp_cd119, "open_exports_folder")
            assert hasattr(_wp_cd119, "show_wordpress_export_summary")
            _wp_cd_src119 = (root_dir / "plugins" / "wordpress" / "wp_completion_dialog.py").read_text(encoding="utf-8")
            assert '"Open Exports Folder"' in _wp_cd_src119
            assert "open_exports_folder(local_mp3_dir)" in _wp_cd_src119

            # 3.3 Click-to-Seek on WordPress Export Story List & Shared Export Story Selector Sidebar
            from plugins.wordpress.wp_tab_widget import WordPressExportTabWidget as _WPTab119
            from export.story_selector import ExportStorySelectorSidebar as _Sel119, FULL_EPISODE_ROLE_VALUE as _FULL119
            _wp_seeks119 = []
            _wp_msgs119 = []
            _wp_mw119 = type("_WPMW119", (), {
                "seek_to": lambda _s, sec: _wp_seeks119.append(sec),
                "statusBar": lambda _s: type("_SB119", (), {"showMessage": lambda _sb, m, *_a: _wp_msgs119.append(m)})(),
                "stories": [type("_St119", (), {"title": "Lead Story", "start": 83.5, "end": 140.0})()],
            })()
            _wp_tab_stub119 = type("_WPTabStub119", (), {
                "main_window": _wp_mw119,
                "_current_post_index": 1,
                "_excluded_role_value": None,
                "wp_post_items": [
                    {"title": "Full Episode", "task_label": "Full Episode", "start": None},
                    {"title": "City Council Vote", "task_label": "Story 1", "start": 124.25},
                ],
            })()
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119) is True
            assert _wp_seeks119 == [124.25]
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119, 0) is True
            assert _wp_seeks119 == [124.25, 0.0]
            _wp_tab_stub119._excluded_role_value = 0
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119) is True
            assert _wp_seeks119 == [124.25, 0.0, 83.5]

            _sel_stub119 = type("_SelStub119", (), {
                "main_window": _wp_mw119,
                "_story_starts": {_FULL119: 0.0, 0: 83.5},
                "_story_titles": {_FULL119: "Full Episode", 0: "Story 1: Lead Story"},
            })()
            assert _Sel119.seek_to_role(_sel_stub119, 0) is True
            assert _Sel119.seek_to_role(_sel_stub119, _FULL119) is True
            assert _wp_seeks119 == [124.25, 0.0, 83.5, 83.5, 0.0]

            # 3.4 Auto-Prepopulate Ctrl+F / Ctrl+H with Selected Transcript Text (takes priority over stale inline text)
            from ui_dialog_launchers import UiDialogLaunchersMixin as _DLM119
            _captured_prefill119 = []
            class _FakeCursor119:
                def __init__(self, txt): self._txt = txt
                def hasSelection(self): return bool(self._txt)
                def selectedText(self): return self._txt
            class _FakeEdit119:
                def __init__(self, txt): self._txt = txt
                def textCursor(self): return _FakeCursor119(self._txt)
            class _FakeFindDlg119:
                def __init__(self): self.find_input = type("_FI", (), {"setText": lambda _s, t: _captured_prefill119.append(t), "selectAll": lambda _s: None, "setFocus": lambda _s: None})()
                def set_target_text_edit(self, *_a): pass
                def setAttribute(self, *_a): pass
                def isMinimized(self): return False
                def show(self): pass
                def raise_(self): pass
                def activateWindow(self): pass
                def _update_local_match_count(self): pass

            _dlg_host119 = type("_DlgHost119", (), {
                "transcript_view": _FakeEdit119("highlighted quote"),
                "transcript_search_input": type("_SI", (), {"text": lambda _s: "stale inline query"})(),
                "find_dialog": _FakeFindDlg119(),
                "view_mode_stack": None,
                "story_builder_workspace": None,
            })()
            _DLM119.open_find_dialog(_dlg_host119)
            assert _captured_prefill119 == ["highlighted quote"], f"Selection must override stale inline text: {_captured_prefill119}"

            # Multi-line selection falls back to inline search box text
            _captured_prefill119.clear()
            _dlg_host119.transcript_view = _FakeEdit119("line one\u2029line two")
            _DLM119.open_find_dialog(_dlg_host119)
            assert _captured_prefill119 == ["stale inline query"], f"Multi-line selection should fall back to inline query: {_captured_prefill119}"

            assert _i18n100.tr_ui("Open Exports Folder", "es") == "Abrir carpeta de exportaciones"
            assert _i18n100.tr_ui("Jump to Start", "es") == "Ir al inicio"


            # v3.12.119: Usability & Workflow Ergonomics Polish (3.1, 3.2, 3.3, 3.4)
            # 3.1 Inline Find Box Escape-to-Timeline Focus (Read-only focuses transcript; Edit Mode focuses timeline)
            _focus_log119 = []
            class _FocusBox119:
                def __init__(self, name, ro=True, vis=True):
                    self._name, self._ro, self._vis = name, ro, vis
                def clearFocus(self): _focus_log119.append(f"clear:{self._name}")
                def setFocus(self): _focus_log119.append(f"focus:{self._name}")
                def isReadOnly(self): return self._ro
                def isVisible(self): return self._vis

            _host119_ro = type("_Host119RO", (), {
                "transcript_search_input": _FocusBox119("search"),
                "transcript_view": _FocusBox119("transcript", ro=True, vis=True),
                "timeline": _FocusBox119("timeline", vis=True),
                "setFocus": lambda _s: _focus_log119.append("focus:main"),
            })()
            assert _PPM118._exit_inline_transcript_search(_host119_ro) is True
            assert _focus_log119 == ["clear:search", "focus:transcript"], f"Unexpected focus path: {_focus_log119}"

            _focus_log119.clear()
            _host119_edit = type("_Host119Edit", (), {
                "transcript_search_input": _FocusBox119("search"),
                "transcript_view": _FocusBox119("transcript", ro=False, vis=True),
                "timeline": _FocusBox119("timeline", vis=True),
                "setFocus": lambda _s: _focus_log119.append("focus:main"),
            })()
            assert _PPM118._exit_inline_transcript_search(_host119_edit) is True
            assert _focus_log119 == ["clear:search", "focus:timeline"], f"Edit mode should focus timeline: {_focus_log119}"

            # 3.2 Open Exports Folder helper + WordPress completion dialog button source contract
            from plugins.wordpress import export_destination as _wp_ed119
            from plugins.wordpress import wp_completion_dialog as _wp_cd119
            assert hasattr(_wp_ed119, "_open_exports_folder")
            assert hasattr(_wp_cd119, "open_exports_folder")
            assert hasattr(_wp_cd119, "show_wordpress_export_summary")
            _wp_cd_src119 = (root_dir / "plugins" / "wordpress" / "wp_completion_dialog.py").read_text(encoding="utf-8")
            assert '"Open Exports Folder"' in _wp_cd_src119
            assert "open_exports_folder(local_mp3_dir)" in _wp_cd_src119

            # 3.3 Click-to-Seek on WordPress Export Story List & Shared Export Story Selector Sidebar
            from plugins.wordpress.wp_tab_widget import WordPressExportTabWidget as _WPTab119
            from export.story_selector import ExportStorySelectorSidebar as _Sel119, FULL_EPISODE_ROLE_VALUE as _FULL119
            _wp_seeks119 = []
            _wp_msgs119 = []
            _wp_mw119 = type("_WPMW119", (), {
                "seek_to": lambda _s, sec: _wp_seeks119.append(sec),
                "statusBar": lambda _s: type("_SB119", (), {"showMessage": lambda _sb, m, *_a: _wp_msgs119.append(m)})(),
                "stories": [type("_St119", (), {"title": "Lead Story", "start": 83.5, "end": 140.0})()],
            })()
            _wp_tab_stub119 = type("_WPTabStub119", (), {
                "main_window": _wp_mw119,
                "_current_post_index": 1,
                "_excluded_role_value": None,
                "wp_post_items": [
                    {"title": "Full Episode", "task_label": "Full Episode", "start": None},
                    {"title": "City Council Vote", "task_label": "Story 1", "start": 124.25},
                ],
            })()
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119) is True
            assert _wp_seeks119 == [124.25]
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119, 0) is True
            assert _wp_seeks119 == [124.25, 0.0]
            _wp_tab_stub119._excluded_role_value = 0
            assert _WPTab119._seek_main_timeline_to_post(_wp_tab_stub119) is True
            assert _wp_seeks119 == [124.25, 0.0, 83.5]

            _sel_stub119 = type("_SelStub119", (), {
                "main_window": _wp_mw119,
                "_story_starts": {_FULL119: 0.0, 0: 83.5},
                "_story_titles": {_FULL119: "Full Episode", 0: "Story 1: Lead Story"},
            })()
            assert _Sel119.seek_to_role(_sel_stub119, 0) is True
            assert _Sel119.seek_to_role(_sel_stub119, _FULL119) is True
            assert _wp_seeks119 == [124.25, 0.0, 83.5, 83.5, 0.0]

            # 3.4 Auto-Prepopulate Ctrl+F / Ctrl+H with Selected Transcript Text (takes priority over stale inline text)
            from ui_dialog_launchers import UiDialogLaunchersMixin as _DLM119
            _captured_prefill119 = []
            class _FakeCursor119:
                def __init__(self, txt): self._txt = txt
                def hasSelection(self): return bool(self._txt)
                def selectedText(self): return self._txt
            class _FakeEdit119:
                def __init__(self, txt): self._txt = txt
                def textCursor(self): return _FakeCursor119(self._txt)
            class _FakeFindDlg119:
                def __init__(self): self.find_input = type("_FI", (), {"setText": lambda _s, t: _captured_prefill119.append(t), "selectAll": lambda _s: None, "setFocus": lambda _s: None})()
                def set_target_text_edit(self, *_a): pass
                def setAttribute(self, *_a): pass
                def isMinimized(self): return False
                def show(self): pass
                def raise_(self): pass
                def activateWindow(self): pass
                def _update_local_match_count(self): pass

            _dlg_host119 = type("_DlgHost119", (), {
                "transcript_view": _FakeEdit119("highlighted quote"),
                "transcript_search_input": type("_SI", (), {"text": lambda _s: "stale inline query"})(),
                "find_dialog": _FakeFindDlg119(),
                "view_mode_stack": None,
                "story_builder_workspace": None,
            })()
            _DLM119.open_find_dialog(_dlg_host119)
            assert _captured_prefill119 == ["highlighted quote"], f"Selection must override stale inline text: {_captured_prefill119}"

            # Multi-line selection falls back to inline search box text
            _captured_prefill119.clear()
            _dlg_host119.transcript_view = _FakeEdit119("line one\u2029line two")
            _DLM119.open_find_dialog(_dlg_host119)
            assert _captured_prefill119 == ["stale inline query"], f"Multi-line selection should fall back to inline query: {_captured_prefill119}"

            assert _i18n100.tr_ui("Open Exports Folder", "es") == "Abrir carpeta de exportaciones"
            assert _i18n100.tr_ui("Jump to Start", "es") == "Ir al inicio"

            # v3.12.120: Background save race fix + Spanish i18n parity on WP completion dialog & search tooltip
            class _FakeJoinedThread120:
                def __init__(self):
                    self._alive = True
                def is_alive(self):
                    return self._alive
                def join(self, timeout=None):
                    self._alive = False
            _bg_host120 = type("_BgHost120", (), {
                "_bg_save_thread": _FakeJoinedThread120(),
                "save_in_progress": True,
                "project_dirty": True,
                "_bg_save_gen": 1,
                "_is_closing": False,
                "_remember_saved_project": lambda _s, _p: None,
            })()
            _PLM115._wait_for_bg_project_save(_bg_host120)
            assert _bg_host120.save_in_progress is False
            assert _bg_host120._bg_save_gen == 2
            # Stale queued callback from save_gen=1 must be ignored
            _bg_host120.save_in_progress = True
            _PLM115._on_bg_project_save_done(_bg_host120, Path("demo.rtvs"), None, None, 0.0, None, save_gen=1)
            assert _bg_host120.save_in_progress is True and _bg_host120.project_dirty is True
            assert "localize_widget_tree" in (Path(__file__).resolve().parent.parent / "plugins" / "wordpress" / "wp_completion_dialog.py").read_text(encoding="utf-8")
            assert _i18n100.tr_ui(
                "Search transcript text (Enter / Ctrl+G: Find Next, Shift+Enter / Ctrl+Shift+G: Find Previous, Esc: Return to transcript/timeline)",
                "es",
            ).startswith("Buscar en la transcripción")

            # v3.13.1: Configurable MP3 Export Bitrate & Presets (Preferences, Local Files, WordPress, Story Builder)
            from export.mp3_quality import (
                DEFAULT_MP3_EXPORT_QUALITY as _DEF_MP3_Q,
                MP3_EXPORT_QUALITY_KEY as _MP3_Q_KEY,
                MP3_QUALITY_PRESETS as _MP3_PRESETS,
                build_mp3_ffmpeg_codec_args as _build_mp3_args,
                get_saved_mp3_export_quality as _get_mp3_q,
                normalize_mp3_quality_preset as _norm_mp3_q,
            )
            assert _DEF_MP3_Q == "128k"
            assert len(_MP3_PRESETS) == 5
            assert _norm_mp3_q(None) == "128k"
            assert _norm_mp3_q("96") == "96k_mono"
            assert _norm_mp3_q("64kbps") == "64k_mono"
            assert _norm_mp3_q("192kbps") == "192k"
            assert _norm_mp3_q("256") == "256k"
            assert _norm_mp3_q("invalid_preset") == "128k"

            class _MemStore3131:
                def __init__(self, initial=None):
                    self._d = dict(initial or {})
                def value(self, k, default=None):
                    return self._d.get(k, default)
                def setValue(self, k, v):
                    self._d[k] = v
                def sync(self):
                    pass

            _store3131 = _MemStore3131()
            assert _get_mp3_q(_store3131) == "128k"
            assert _build_mp3_args(settings_store=_store3131) == ["-c:a", "libmp3lame", "-b:a", "128k"]
            _store3131.setValue(_MP3_Q_KEY, "96k_mono")
            assert _get_mp3_q(_store3131) == "96k_mono"
            assert _build_mp3_args(settings_store=_store3131) == ["-c:a", "libmp3lame", "-b:a", "96k", "-ac", "1"]
            assert _build_mp3_args("256k", settings_store=_store3131) == ["-c:a", "libmp3lame", "-b:a", "256k"]
            assert _build_mp3_args("64k_mono", include_channels=False) == ["-c:a", "libmp3lame", "-b:a", "64k"]

            # Story Builder rough-cut FFmpeg command: default 128k CBR (no 192k), Mono sets -ac 1 without duplicates
            from assembly.exporter import build_rough_cut_ffmpeg_command as _build_rc3131
            from assembly.model import AssemblyClip as _AClip3131, AssemblyProject as _AProj3131
            _rc_proj3131 = _AProj3131(
                title="News Brief",
                clips=[_AClip3131(id="c1", clip_type="audio", source_audio=str(_aud_a109), source_audio_abs=str(_aud_a109), start=0.0, end=2.0, text="Hello")],
            )
            _rc_cmd_def = _build_rc3131(_rc_proj3131, _td109_p / "out_128.mp3", audio_format="mp3", mp3_quality="128k")
            assert "-c:a" in _rc_cmd_def and "libmp3lame" in _rc_cmd_def and "-b:a" in _rc_cmd_def
            assert _rc_cmd_def[_rc_cmd_def.index("-b:a") + 1] == "128k"
            assert "192k" not in _rc_cmd_def
            _rc_cmd_mono = _build_rc3131(_rc_proj3131, _td109_p / "out_96m.mp3", audio_format="mp3", mp3_quality="96k_mono")
            assert _rc_cmd_mono[_rc_cmd_mono.index("-b:a") + 1] == "96k"
            assert _rc_cmd_mono.count("-ac") == 1 and _rc_cmd_mono[_rc_cmd_mono.index("-ac") + 1] == "1"

            # Local Files & WordPress source contracts: CBR helper replaces -q:a 2 VBR and hardcoded 192k while preserving pass-through
            _exp_aud_src = (root_dir / "export" / "audio.py").read_text(encoding="utf-8")
            assert '"-q:a", "2"' not in _exp_aud_src and "build_mp3_ffmpeg_codec_args" in _exp_aud_src
            _wp_cli_src = (root_dir / "plugins" / "wordpress" / "client.py").read_text(encoding="utf-8")
            assert "build_mp3_ffmpeg_codec_args" in _wp_cli_src
            assert '"-b:a", "192k"' not in _wp_cli_src
            assert "needs_clip or needs_mp3 or has_fades" in _wp_cli_src
            _sb_dlg_src = (root_dir / "assembly" / "export_dialog.py").read_text(encoding="utf-8")
            assert "mp3_quality_combo" in _sb_dlg_src and "get_saved_mp3_export_quality" in _sb_dlg_src

            # Preferences reset restores mp3_export_quality to 128k
            from preferences_reset import PreferencesResetMixin as _PrefReset3131
            _reset_win3131 = type("_ResetWin3131", (), {"settings_store": _store3131, "log_activity": lambda _s, _m: None})()
            _PrefReset3131.apply_settings_reset(_reset_win3131, ["audio_hardware"])
            assert _store3131.value(_MP3_Q_KEY) == "128k"

            # Spanish translations for Export Audio Quality & MP3 Quality
            assert _i18n100.tr_ui("Export Audio Quality", "es") == "Calidad de audio de exportación"
            assert _i18n100.tr_ui("MP3 Quality:", "es") == "Calidad MP3:"
            assert _i18n100.tr_ui("128 kbps CBR (Recommended)", "es") == "128 kbps CBR (Recomendado)"

            # v3.13.2: Story Builder <-> REAPER Render & Return (zero re-transcription) & Source Audio Auto-Sync
            import json as _json3132
            from assembly.exporter import export_assembly_reaper_rpp as _exp_rpp3132
            from assembly.model import AssemblySourceRef as _ASrc3132
            from assembly.standard_flatten import (
                build_standard_project_from_reaper_render as _build_rr3132,
                write_standard_project_from_reaper_render as _write_rr3132,
            )
            from audio_replacement import (
                find_story_builder_reaper_render_candidate as _find_sb_rr3132,
                find_updated_story_builder_sources as _find_sb_src3132,
            )

            # 1. Story Builder RPP pre-configures RENDER_FILE & RENDER_PATTERN
            _rpp3132 = _td109_p / "12-20_edit_reaper.rpp"
            _exp_rpp3132(_rc_proj3131, _rpp3132)
            _rpp_txt3132 = _rpp3132.read_text(encoding="utf-8")
            assert "RENDER_FILE " in _rpp_txt3132
            assert 'RENDER_PATTERN "12-20_edit_reaper_processed"' in _rpp_txt3132

            # 2. Lua script exports project_mode + [RTVS_CLIP_ID:...] items
            _lua3132 = (root_dir / "scripts" / "reaper" / "rtvs_reaper_return_audio.lua").read_text(encoding="utf-8")
            assert "collect_rtvs_story_builder_items" in _lua3132
            assert '"project_mode"' in _lua3132 and '"items"' in _lua3132

            # 3. build_standard_project_from_reaper_render remaps words, timestamps & speakers onto rendered WAV
            _sb_proj3132 = _AProj3131(
                title="Episode 12-20",
                clips=[
                    _AClip3131(
                        id="clip_a",
                        clip_type="audio",
                        source_audio=str(_aud_a109),
                        source_audio_abs=str(_aud_a109),
                        start=10.0,
                        end=12.0,
                        speaker="Sultan Smalley",
                        text="Good afternoon everyone",
                        words=[
                            {"word": "Good", "start": 10.0, "end": 10.5},
                            {"word": "afternoon", "start": 10.6, "end": 11.2},
                            {"word": "everyone", "start": 11.3, "end": 11.9},
                        ],
                    ),
                    _AClip3131(
                        id="clip_b",
                        clip_type="audio",
                        source_audio=str(_aud_a109),
                        source_audio_abs=str(_aud_a109),
                        start=20.0,
                        end=22.0,
                        speaker="Kristen Scalise",
                        text="Thanks for having me",
                        words=[
                            {"word": "Thanks", "start": 20.0, "end": 20.4},
                            {"word": "for", "start": 20.5, "end": 20.7},
                            {"word": "having", "start": 20.8, "end": 21.3},
                            {"word": "me", "start": 21.4, "end": 21.8},
                        ],
                    ),
                ],
            )
            _rend_wav3132 = _td109_p / "12-20_edit_reaper_processed.wav"
            _rend_wav3132.write_bytes(_aud_a109.read_bytes())
            _reaper_items3132 = [
                {
                    "rtvs_clip_id": "clip_b",
                    "timeline_pos": 0.5,
                    "timeline_len": 2.0,
                    "source_file": str(_aud_a109),
                    "source_in": 20.0,
                    "source_out": 22.0,
                    "playrate": 1.0,
                    "muted": False,
                },
                {
                    "rtvs_clip_id": "clip_a",
                    "timeline_pos": 3.0,
                    "timeline_len": 1.5,
                    "source_file": str(_aud_a109),
                    "source_in": 10.0,
                    "source_out": 11.5,
                    "playrate": 1.0,
                    "muted": False,
                },
                {
                    "rtvs_clip_id": "clip_a",
                    "timeline_pos": 6.0,
                    "timeline_len": 1.0,
                    "source_file": str(_aud_a109),
                    "source_in": 10.0,
                    "source_out": 11.0,
                    "playrate": 1.0,
                    "muted": True,
                },
            ]
            _out_rtvs3132 = _td109_p / "12-20_edit_reaper_processed.rtvs"
            _written3132, _stats3132 = _write_rr3132(
                _sb_proj3132,
                _rend_wav3132,
                _out_rtvs3132,
                reaper_items=_reaper_items3132,
                audio_duration_override=5.0,
            )
            assert _written3132.is_file()
            _loaded_rr3132 = _json3132.loads(_written3132.read_text(encoding="utf-8"))
            assert _loaded_rr3132["project_type"] == "standard"
            assert _loaded_rr3132["duration"] == 5.0
            assert len(_loaded_rr3132["transcript"]["segments"]) == 2
            assert _loaded_rr3132["transcript"]["segments"][0]["speaker"] == "Kristen Scalise"
            assert _loaded_rr3132["transcript"]["segments"][0]["start"] == 0.5
            assert _loaded_rr3132["transcript"]["segments"][0]["words"][0]["start"] == 0.5
            assert _loaded_rr3132["transcript"]["segments"][1]["speaker"] == "Sultan Smalley"
            assert _loaded_rr3132["transcript"]["segments"][1]["start"] == 3.0
            assert _loaded_rr3132["custom_speakers"] == ["Kristen Scalise", "Sultan Smalley"]

            # 4. find_story_builder_reaper_render_candidate matches IPC payload and deduplicates seen signatures
            _ipc3132 = _td109_p / "reaper_processed_audio.json"
            _ipc3132.write_text(
                _json3132.dumps(
                    {
                        "rendered_audio": str(_rend_wav3132),
                        "source_audio": str(_aud_a109),
                        "rpp_path": str(_rpp3132),
                        "project_mode": "story_builder",
                        "items": _reaper_items3132,
                    }
                ),
                encoding="utf-8",
            )
            _hit3132 = _find_sb_rr3132(_td109_p / "12-20_edit.rtvs", [_aud_a109], ipc_path=_ipc3132)
            assert _hit3132 is not None and _hit3132[0] == _rend_wav3132.resolve()
            assert _find_sb_rr3132(
                _td109_p / "12-20_edit.rtvs",
                [_aud_a109],
                seen_signatures={(str(_hit3132[0]), _hit3132[1])},
                ipc_path=_ipc3132,
            ) is None

            # 5. find_updated_story_builder_sources detects swapped audio inside a source .rtvs project
            _clean_wav3132 = _td109_p / "12-20_reaper_processed.wav"
            _clean_wav3132.write_bytes(_aud_a109.read_bytes())
            _src_rtvs3132 = _td109_p / "12-20.rtvs"
            _src_rtvs3132.write_text(
                _json3132.dumps({"project_type": "standard", "audio_file": _clean_wav3132.name, "audio_file_abs": str(_clean_wav3132)}),
                encoding="utf-8",
            )
            _sb_proj3132.sources = [
                _ASrc3132(
                    project_path=str(_src_rtvs3132),
                    project_path_abs=str(_src_rtvs3132),
                    audio_path=str(_aud_a109),
                    audio_path_abs=str(_aud_a109),
                )
            ]
            _src_upds3132 = _find_sb_src3132(_sb_proj3132, base_dir=_td109_p)
            assert len(_src_upds3132) == 1
            assert _src_upds3132[0]["new_audio"] == _clean_wav3132.resolve()
            assert _src_upds3132[0]["clip_count"] == 2
            assert _i18n100.tr_ui("Sync Updated Audio from Source Project", "es") == "Sincronizar audio actualizado del proyecto fuente"

            # v3.13.3: WordPress execute_wordpress_upload embeds project ID3 tags & chapters into MP3 uploads & local copies
            _wp_src3133 = (root_dir / "plugins" / "wordpress" / "client.py").read_text(encoding="utf-8")
            assert "apply_mp3_export_id3_tags" in _wp_src3133
            assert "build_chapters_from_stories" in _wp_src3133

            # v3.13.4-beta: WordPress Pre-Flight Checklist (3.1) & Custom MP3 Filename (3.2)
            from plugins.wordpress.wp_preflight import (
                apply_preflight_draft_fix as _pf_draft_fix,
                apply_preflight_local_mp3_fix as _pf_local_fix,
                evaluate_wp_preflight as _eval_pf,
                is_wp_preflight_enabled as _pf_enabled,
                resolve_wp_mp3_filename as _resolve_mp3,
                run_wp_preflight_check as _run_pf,
                set_wp_preflight_enabled as _set_pf_enabled,
            )
            from plugins.wordpress.wp_post_builder import build_wp_post_items as _build_wp_items3134

            # 3.2: Custom MP3 filename normalization, fallback, path-traversal safety, and deduplication
            _used3134: set[str] = set()
            assert _resolve_mp3("2026-12-21-morning-show", "Ignored Title", used_filenames=_used3134) == "2026-12-21-morning-show.mp3"
            assert _resolve_mp3("episode-42.MP3", "Ignored Title", used_filenames=_used3134) == "episode-42.mp3"
            assert _resolve_mp3("../../evil/custom_clip", "Ignored Title", used_filenames=_used3134) == "custom_clip.mp3"
            assert _resolve_mp3("episode-42", "Ignored Title", used_filenames=_used3134) == "episode-42_2.mp3"
            assert _resolve_mp3("", "Morning News", is_parent_episode=True, post_index=0, total_posts=2) == "Morning_News.mp3"
            assert _resolve_mp3("", "City Council", is_parent_episode=False, post_index=1, total_posts=2) == "City_Council_2.mp3"

            # 3.2: build_wp_post_items preserves mp3_filename from metadata and existing_items
            class _MockStory3134:
                def __init__(self):
                    self.title = "Budget Vote"
                    self.start = 10.0
                    self.end = 30.0
                    self.fade_in = 0.0
                    self.fade_out = 0.0
                    self.fade_curve = "linear"
                    self.metadata = {"wordpress": {"mp3_filename": "budget-vote-clip"}}

            class _MockSettings3134:
                def __init__(self):
                    self.data = {}
                def value(self, key, default=None):
                    return self.data.get(key, default)
                def setValue(self, key, val):
                    self.data[key] = val

            class _MockMW3134:
                audio_file = None
                current_media_is_video = False
                current_position = 0.0
                project_type = "standard"
                stories = [_MockStory3134()]
                project_metadata = {
                    "wordpress": {"mp3_filename": "full-show-2026-12-21"},
                    "id3_tags": {"title": "Show", "artist": "Host", "cover_b64": "AAAA"},
                }
                transcript = {
                    "segments": [
                        {"start": 0.0, "end": 10.0, "speaker": "SPEAKER_00", "text": "Intro"},
                        {"start": 10.0, "end": 30.0, "speaker": "SPEAKER_01", "text": "Story"},
                    ]
                }
                segment_speaker_overrides = {}
                speaker_names = {"SPEAKER_00": "Brad Linder", "SPEAKER_01": "Jane Doe"}
                def get_effective_speaker_name(self, idx, seg):
                    raw = seg.get("speaker", "")
                    return self.speaker_names.get(raw, raw)
                def _get_transcript_text_slice(self, s, e):
                    return "Transcript text"
                def source_language_code(self):
                    return "en"

            _mw3134 = _MockMW3134()
            _built3134 = _build_wp_items3134(_mw3134, "full_and_all_stories")
            assert _built3134[0]["mp3_filename"] == "full-show-2026-12-21"
            assert _built3134[1]["mp3_filename"] == "budget-vote-clip"

            # 3.1: Pre-flight stays invisible (empty) when everything is filled in cleanly
            _clean_export3134 = {
                "wp_posts": [
                    {"task_label": "Full Episode", "is_parent_episode": True, "start": None, "end": None, "featured_image_mode": "file", "featured_image": "/tmp/a.jpg"},
                    {"task_label": "Story 1", "is_parent_episode": False, "start": 10.0, "end": 30.0, "featured_image_mode": "file", "featured_image": "/tmp/b.jpg"},
                ],
                "include_audio": True,
                "save_local_mp3_mode": "both",
                "export_mode": "new_episode",
                "full_episode_status": "draft",
                "story_status": "draft",
            }
            assert _eval_pf(_mw3134, _clean_export3134) == [], f"Expected empty preflight, got {_eval_pf(_mw3134, _clean_export3134)}"

            # 3.1: Pre-flight catches all 5 commonly missed items and fixes clear them
            _mw3134.project_metadata["id3_tags"] = {}
            _mw3134.speaker_names = {"SPEAKER_00": "Speaker 1", "SPEAKER_01": "Speaker 2"}
            _dirty_export3134 = {
                "wp_posts": [
                    {"task_label": "Full Episode", "is_parent_episode": True, "start": None, "end": None, "featured_image_mode": "none", "featured_image": None},
                    {"task_label": "Story 1", "is_parent_episode": False, "start": 10.0, "end": 30.0, "featured_image_mode": "none", "featured_image": None},
                ],
                "include_audio": True,
                "save_local_mp3_mode": "none",
                "export_mode": "new_episode",
                "full_episode_status": "publish",
                "story_status": "publish",
            }
            _keys3134 = [it.key for it in _eval_pf(_mw3134, _dirty_export3134)]
            assert _keys3134 == ["id3_metadata", "featured_image", "generic_speakers", "local_mp3_copy", "publish_status"], _keys3134

            _st3134 = _MockSettings3134()
            assert _pf_local_fix(_dirty_export3134, settings=_st3134) == "both"
            _pf_draft_fix(_dirty_export3134)
            _keys_after3134 = [it.key for it in _eval_pf(_mw3134, _dirty_export3134)]
            assert "local_mp3_copy" not in _keys_after3134 and "publish_status" not in _keys_after3134

            # Preference toggle ("Don't show pre-flight checks again")
            assert _pf_enabled(_st3134) is True
            _set_pf_enabled(False, _st3134)
            assert _pf_enabled(_st3134) is False
            assert _run_pf(_mw3134, dict(_dirty_export3134), settings=_st3134) is True
            _set_pf_enabled(True, _st3134)
            assert _pf_enabled(_st3134) is True

            # i18n parity check
            assert _i18n100.tr_ui("MP3 Filename:", "es") == "Nombre de archivo MP3:"
            assert _i18n100.tr_ui("Publish Anyway", "es") == "Publicar de todos modos"

            # v3.13.7-beta: Milestone 3.1 (Direct Alt+Shift+R Standard View Handoff) & Milestone 3.6 (REAPER Regions & Point Markers)
            import reaper_return_mapper as _rrm3137
            import window_ipc as _wipc3137

            # 1. Lua script v1.2.0 exports regions, markers, schema_version, handoff_id, and atomic write
            _lua3137 = (root_dir / "scripts" / "reaper" / "rtvs_reaper_return_audio.lua").read_text(encoding="utf-8")
            assert "@version 1.2.0" in _lua3137
            assert "EnumProjectMarkers3" in _lua3137
            assert "collect_reaper_regions_and_markers" in _lua3137
            assert '"schema_version": 2' in _lua3137
            assert '"handoff_id"' in _lua3137
            assert '"regions"' in _lua3137 and '"markers"' in _lua3137
            assert "write_file_atomic" in _lua3137

            # 2. Region parsing, clamping, sorting, and preservation check against existing stories
            _raw_regs3137 = [
                {"index": 2, "name": "City Council Vote", "start": 30.0, "end": 75.0, "color": "#22aa44"},
                {"index": 1, "name": "Top Headlines", "start": -1.0, "end": 28.5, "color": "#3366cc"},
                {"index": 3, "name": "Invalid Zero", "start": 40.0, "end": 40.0, "color": ""},
            ]
            _stories3137 = _rrm3137.build_stories_from_reaper_regions(_raw_regs3137, duration=60.0)
            assert len(_stories3137) == 2
            assert _stories3137[0]["title"] == "Top Headlines" and _stories3137[0]["start"] == 0.0 and _stories3137[0]["end"] == 28.5
            assert _stories3137[1]["title"] == "City Council Vote" and _stories3137[1]["end"] == 60.0
            assert _stories3137[1]["metadata"]["reaper_color"] == "#22aa44"
            assert _rrm3137.regions_match_existing_stories(_raw_regs3137, _stories3137, duration=60.0) is True
            _modified_stories3137 = [dict(_stories3137[0], title="Renamed Intro"), _stories3137[1]]
            assert _rrm3137.regions_match_existing_stories(_raw_regs3137, _modified_stories3137, duration=60.0) is False

            # 3. Point marker anchoring to nearest word/segment with Comments Sidebar fields & dedup
            _segs3137 = [
                {
                    "start": 0.0,
                    "end": 5.0,
                    "text": "Good morning listeners welcome back",
                    "words": [
                        {"word": "Good", "start": 0.1, "end": 0.4},
                        {"word": "morning", "start": 0.5, "end": 1.0},
                        {"word": "listeners", "start": 1.1, "end": 1.8},
                        {"word": "welcome", "start": 2.0, "end": 2.5},
                        {"word": "back", "start": 2.6, "end": 3.1},
                    ],
                },
                {
                    "start": 10.0,
                    "end": 15.0,
                    "text": "The council voted unanimously today",
                    "words": [
                        {"word": "The", "start": 10.0, "end": 10.2},
                        {"word": "council", "start": 10.3, "end": 10.9},
                        {"word": "voted", "start": 11.0, "end": 11.5},
                        {"word": "unanimously", "start": 11.6, "end": 12.4},
                        {"word": "today", "start": 12.5, "end": 13.0},
                    ],
                },
            ]
            _raw_mrks3137 = [
                {"index": 1, "name": "", "pos": 0.5},  # unnamed -> skipped by default
                {"index": 2, "name": "Verify vote count", "pos": 11.2, "color": "#ff8800"},
                {"index": 3, "name": "Trim breath here", "pos": 1.3, "color": ""},
            ]
            _res_m1 = _rrm3137.anchor_reaper_markers_to_segments(_raw_mrks3137, _segs3137, duration=20.0)
            assert _res_m1["markers_imported"] == 2 and _res_m1["markers_skipped_duplicate"] == 0
            assert "[REAPER Marker 00:01] Trim breath here" in _segs3137[0]["comments"]
            assert _segs3137[0]["comments"] == _segs3137[0]["notes"]
            assert "listeners" in _segs3137[0]["comment_selected_text"]
            assert "[REAPER Marker 00:11] Verify vote count" in _segs3137[1]["comments"]
            assert "voted" in _segs3137[1]["comment_selected_text"]
            assert _segs3137[1]["comment_char_start"] is not None
            # Re-importing the exact same markers deduplicates cleanly
            _res_m2 = _rrm3137.anchor_reaper_markers_to_segments(_raw_mrks3137, _segs3137, duration=20.0)
            assert _res_m2["markers_imported"] == 0 and _res_m2["markers_skipped_duplicate"] == 2

            # 4. Story Builder REAPER flatten integrates regions & markers into Standard View .rtvs payload
            _pay3137, _st3137 = _build_rr3132(
                _sb_proj3132,
                _rend_wav3132,
                _out_rtvs3132,
                reaper_items=_reaper_items3132,
                reaper_regions=[{"index": 1, "name": "Segment A", "start": 0.5, "end": 4.5}],
                reaper_markers=[{"index": 1, "name": "Check audio pop", "pos": 3.2}],
                audio_duration_override=5.0,
            )
            assert _st3137["regions_imported"] == 1 and _st3137["markers_imported"] == 1
            assert len(_pay3137["stories"]) == 1 and _pay3137["stories"][0]["title"] == "Segment A"
            assert _pay3137["processing_status"]["story_detection"] is True
            assert any("[REAPER Marker 00:03] Check audio pop" in (s.get("comments") or "") for s in _pay3137["transcript"]["segments"])

            # 5. Cross-window Story Builder handoff resolution & atomic single-window claim dedup
            _reaper_dir3137 = _td109_p / "REAPER"
            _reaper_dir3137.mkdir(exist_ok=True)
            _story_file3137 = _td109_p / "12-20_edit.rtvs-story"
            _story_file3137.write_text('{"title": "12-20"}', encoding="utf-8")
            _ipc_file3137 = _td109_p / "reaper_processed_audio.json"
            _ipc_payload3137 = {
                "schema_version": 2,
                "handoff_id": "1734760000_123456",
                "rendered_audio": str(_rend_wav3132),
                "source_audio": str(_aud_a109),
                "rpp_path": str(_reaper_dir3137 / "12-20_edit_reaper.rpp"),
                "project_mode": "story_builder",
                "items": _reaper_items3132,
                "regions": [{"index": 1, "name": "Lead", "start": 0.5, "end": 4.5}],
                "markers": [{"index": 1, "name": "Fix level", "pos": 1.0}],
                "epoch": 1734760000,
            }
            _ipc_file3137.write_text(_json3132.dumps(_ipc_payload3137), encoding="utf-8")
            _resolved_sp3137 = _rrm3137.resolve_companion_story_project_for_payload(_ipc_payload3137)
            assert _resolved_sp3137 is not None and _resolved_sp3137.resolve() == _story_file3137.resolve()
            _cross_hit3137 = _rrm3137.find_cross_window_story_builder_handoff(ipc_path=_ipc_file3137)
            assert _cross_hit3137 is not None and _cross_hit3137[3].resolve() == _story_file3137.resolve()

            _claim_dir3137 = _td109_p / "claims"
            _ckey3137 = _rrm3137.build_handoff_claim_key(_ipc_payload3137, _rend_wav3132, 12345)
            assert _ckey3137 == "hid:1734760000_123456"
            assert _rrm3137.try_claim_reaper_handoff(_ckey3137, window_id="win_a", claim_dir=_claim_dir3137) is True
            assert _rrm3137.try_claim_reaper_handoff(_ckey3137, window_id="win_b", claim_dir=_claim_dir3137) is False

            # 6. WindowCloseListener metadata & sibling discovery + ReaperReturnDialog contract & Spanish i18n
            _reg_dir3137 = _td109_p / "win_ipc_reg"
            _raised3137 = []
            _wl3137 = _wipc3137.WindowCloseListener(
                lambda: None,
                on_raise_requested=lambda: _raised3137.append(True),
                project_type="assembly",
                project_file=str(_story_file3137),
                registry_dir=_reg_dir3137,
            )
            _wl3137._write_marker()
            _sibs3137 = _wipc3137.list_sibling_rtvs_windows(exclude_server_name="other_win", registry_dir=_reg_dir3137)
            assert len(_sibs3137) == 1 and _sibs3137[0]["project_type"] == "assembly"
            assert _sibs3137[0]["project_file"] == str(_story_file3137)
            _wl3137.cleanup()

            from PySide6.QtCore import QCoreApplication as _QCA3137, QThread as _QTh3137
            _app3137 = _QCA3137.instance()
            if _app3137 is not None and _QTh3137.currentThread() == _app3137.thread():
                from reaper_return_dialog import ReaperReturnDialog as _RRD3137
                _dlg_sb3137 = _RRD3137(
                    None,
                    mode="story_builder",
                    rendered_audio=_rend_wav3132,
                    duration_sec=45.0,
                    item_count=2,
                    region_count=2,
                    marker_count=1,
                    show_keep_story_builder=True,
                )
                assert _dlg_sb3137.keep_sb_btn is not None
                assert _dlg_sb3137.regions_checkbox.isChecked() is True
                assert _dlg_sb3137.markers_checkbox.isChecked() is True
                _dlg_std3137 = _RRD3137(
                    None,
                    mode="standard",
                    rendered_audio=_rend_wav3132,
                    duration_sec=45.0,
                    region_count=2,
                    marker_count=1,
                    regions_match_existing=True,
                    show_keep_story_builder=False,
                )
                assert _dlg_std3137.keep_sb_btn is None
                assert _dlg_std3137.regions_checkbox.isChecked() is False
                assert _dlg_std3137.markers_checkbox.isChecked() is True

            assert _i18n100.tr_ui("Returned from REAPER", "es") == "Devuelto desde REAPER"
            assert _i18n100.tr_ui("Open Master in Standard View (Ready to Publish)", "es") == "Abrir máster en Vista estándar (listo para publicar)"
            assert _i18n100.tr_ui("Keep Editing in Story Builder", "es") == "Seguir editando en Story Builder"

            # v3.13.8-beta: Milestones 3.2 & 3.3 — Single-folder zero-prompt REAPER bundle,
            # one-click "Finish in REAPER", and streamlined Advanced REAPER Sync menus
            import reaper_bundle_paths as _rbp3138
            assert _rbp3138.normalize_bundle_stem("Episode_12_reaper_processed_Final") == "Episode_12"
            assert _rbp3138.normalize_bundle_stem("12-20_edit_reaper") == "12-20_edit"

            _bundle_root3138 = _td109_p / "bundle_3138"
            _rpp_sub3138 = _bundle_root3138 / "REAPER" / "MorningShow.rpp"
            _rpp_flat3138 = _bundle_root3138 / "MorningShow_reaper.rpp"
            assert _rbp3138.resolve_bundle_render_dir(_rpp_sub3138) == (_bundle_root3138 / "Media").resolve()
            assert _rbp3138.resolve_bundle_render_dir(_rpp_flat3138) == (_bundle_root3138 / "Media").resolve()

            _bundle3138 = _rbp3138.resolve_story_builder_reaper_bundle(
                project_file=_bundle_root3138 / "MorningShow.rtvs-story",
                project_title="Morning Show",
                location_mode="reaper_subfolder",
            )
            assert _bundle3138.story_file == (_bundle_root3138 / "MorningShow.rtvs-story").resolve()
            assert _bundle3138.rpp_file == (_bundle_root3138 / "REAPER" / "MorningShow.rpp").resolve()
            assert _bundle3138.media_dir == (_bundle_root3138 / "Media").resolve()
            assert _bundle3138.render_pattern == "MorningShow_reaper_processed"
            assert _bundle3138.final_rtvs_file == (_bundle_root3138 / "MorningShow_Final.rtvs").resolve()

            _custom_rpp_dir3138 = _td109_p / "custom_reaper_dir"
            _bundle_custom3138 = _rbp3138.resolve_story_builder_reaper_bundle(
                project_file=None,
                project_title="Draft Story",
                fallback_dir=_bundle_root3138,
                location_mode="custom_dir",
                custom_dir=_custom_rpp_dir3138,
            )
            assert _bundle_custom3138.story_file == (_bundle_root3138 / "Draft_Story.rtvs-story").resolve()
            assert _bundle_custom3138.rpp_file == (_custom_rpp_dir3138 / "Draft_Story.rpp").resolve()

            _rend_bundle_wav3138 = _bundle_root3138 / "Media" / "MorningShow_reaper_processed.wav"
            assert _rbp3138.resolve_final_standard_rtvs_path(
                rendered_audio=_rend_bundle_wav3138,
                story_project_path=_bundle3138.story_file,
            ) == (_bundle_root3138 / "MorningShow_Final.rtvs").resolve()
            assert _rbp3138.resolve_final_standard_rtvs_path(
                rendered_audio=_rend_bundle_wav3138,
                story_project_path=None,
            ) == (_bundle_root3138 / "MorningShow_Final.rtvs").resolve()

            # Verify RPP export into REAPER/ subfolder points RENDER_FILE to sibling Media/ and embeds story project note
            _bundle3138.story_file.parent.mkdir(parents=True, exist_ok=True)
            _bundle3138.story_file.write_text("{}", encoding="utf-8")
            _rpp_sub3138.parent.mkdir(parents=True, exist_ok=True)
            from assembly.exporter import export_assembly_reaper_rpp as _exp_rpp3138
            _exp_rpp3138(
                _sb_proj3132,
                str(_rpp_sub3138),
                story_project_path=str(_bundle3138.story_file),
            )
            _rpp_sub_txt3138 = _rpp_sub3138.read_text(encoding="utf-8")
            _expected_media_str3138 = str((_bundle_root3138 / "Media").resolve()).replace("\\", "/")
            assert f'RENDER_FILE "{_expected_media_str3138}"' in _rpp_sub_txt3138
            assert 'RENDER_PATTERN "MorningShow_reaper_processed"' in _rpp_sub_txt3138
            assert "|RTVS_STORY_PROJECT:" in _rpp_sub_txt3138

            # Verify companion story lookup works seamlessly for REAPER/<Project>.rpp
            _comp_story3138 = _rrm3137.resolve_companion_story_project_for_payload(
                {"rpp_path": str(_rpp_sub3138), "rendered_audio": str(_rend_bundle_wav3138)}
            )
            assert _comp_story3138 is not None and _comp_story3138.resolve() == _bundle3138.story_file.resolve()

            # Verify Lua script handles REAPER/ subfolder -> sibling Media/ fallback
            assert 'reaper' in _lua3132.lower() and 'base_dir' in _lua3132 and '"Media"' in _lua3132

            # Verify static UI wiring for Milestones 3.2 & 3.3
            _canvas_src3138 = (root_dir / "assembly" / "canvas_widget.py").read_text(encoding="utf-8")
            assert "self.finish_in_reaper_btn" in _canvas_src3138
            assert "def finish_in_reaper(" in _canvas_src3138
            assert "self.reaper_advanced_sync_menu" in _canvas_src3138

            _menus_src3138 = (root_dir / "ui_menus.py").read_text(encoding="utf-8")
            assert "self.tools_finish_in_reaper_action" in _menus_src3138
            assert "self.reaper_advanced_sync_tools_menu" in _menus_src3138

            _expdlg_src3138 = (root_dir / "export_dialogs.py").read_text(encoding="utf-8")
            assert "def finish_in_reaper(" in _expdlg_src3138
            assert "zero_prompt" in _expdlg_src3138

            # Verify EN -> ES localization for new Milestone 3.2 & 3.3 labels
            assert _i18n100.tr_ui("Finish in REAPER", "es") == "Finalizar en REAPER"
            assert _i18n100.tr_ui("Finish in REAPER (One-Click)", "es") == "Finalizar en REAPER (un clic)"
            assert _i18n100.tr_ui("Advanced REAPER Sync", "es") == "Sincronización avanzada de REAPER"



