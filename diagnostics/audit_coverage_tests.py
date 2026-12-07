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
        build_src = (root_dir / "build_installer.py").read_text(encoding="utf-8")
        for req_mod in ("qt_compat.py", "worker_ipc.py", "worker_asr_engines.py", "worker_diarization_engine.py"):
            assert req_mod in build_src, f"P0-3: build_installer.py missing frozen worker dependency {req_mod}"
        gpu_src = (root_dir / "gpu_acceleration.py").read_text(encoding="utf-8")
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
        try:
            _dp_mod.QInputDialog.getItem = lambda *a, **k: ("", False)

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

