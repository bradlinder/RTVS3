"""Radio & TV Segmenter — v3.13.39-beta

This is the thin application composition root. UI/processing responsibilities
are implemented in focused mixins so future changes can target smaller files
without changing the MainWindow-facing API.
"""

import sys
import multiprocessing

# Initialize multiprocessing freeze support before anything else.
# On macOS and Windows, frozen applications or subprocesses spawned via multiprocessing
# re-execute sys.executable. freeze_support handles '--multiprocessing-fork'.
multiprocessing.freeze_support()

# In frozen PyInstaller apps on POSIX (macOS/Linux), multiprocessing and resource_tracker
# spawn helper subprocesses using: sys.executable -c "from multiprocessing.resource_tracker import main;main(fd)"
# or multiprocessing.spawn: sys.executable -c "from multiprocessing.spawn import spawn_main;..."
# Since sys.executable is the compiled standalone executable rather than python, intercept -c here.
if len(sys.argv) > 2 and sys.argv[1] == "-c":
    try:
        code_str = sys.argv[2]
        if code_str.lstrip().startswith("from multiprocessing."):
            exec(code_str, {"__name__": "__main__"})
            sys.exit(0)
    except Exception as _e:
        sys.stderr.write(f"[MULTIPROCESSING] Error executing -c in main executable: {_e}\n")
        sys.exit(1)

import os
from pathlib import Path
from bootstrap import configure_runtime_environment, ensure_sherpa_onnx_runtime, ensure_keyring_runtime

# Bootstrap writable model/cache locations and verify required runtimes before
# importing the rest of the application. Source builds can install them automatically;
# packaged builds contain them via build_installer.py.
configure_runtime_environment()
_sherpa_runtime_ready = ensure_sherpa_onnx_runtime()
_keyring_runtime_ready = ensure_keyring_runtime()

# If invoked as a background AI worker subprocess, dispatch immediately without loading the GUI.
if len(sys.argv) > 1 and sys.argv[1] in ("--prs-worker", "--worker"):
    import radio_tv_story_segmenter_worker
    raise SystemExit(radio_tv_story_segmenter_worker.main(sys.argv[2:]))

# If invoked as a headless benchmark subprocess, dispatch immediately without loading the GUI.
if len(sys.argv) > 1 and sys.argv[1] == "--benchmark-worker":
    import benchmark
    raise SystemExit(benchmark.main(sys.argv[2:]))

# If invoked to run the diagnostic test bench (CLI mode, NDJSON subprocess, or standalone GUI dialog)
if len(sys.argv) > 1 and sys.argv[1] in ("--run-diagnostics", "--test-bench", "--test-runner"):
    import test_runner
    if "--stream-json" in sys.argv:
        _diag_rc = int(test_runner.main() or 0)
        if getattr(sys, "frozen", False):
            try:
                sys.stdout.flush()
                sys.stderr.flush()
            except Exception:
                pass
            os._exit(_diag_rc)
        raise SystemExit(_diag_rc)
    elif "--gui" in sys.argv:
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication(sys.argv)
        _dlg = test_runner.create_diagnostic_dialog()
        _dlg.exec()
        raise SystemExit(0)
    else:
        raise SystemExit(test_runner.run_cli_diagnostics(verbose=True))

# If invoked to run the performance and speed benchmark engine
if len(sys.argv) > 1 and sys.argv[1] in ("--benchmark", "--bench", "--run-benchmark"):
    import benchmark
    if "--gui" in sys.argv:
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication(sys.argv)
        _dlg = benchmark.create_benchmark_dialog()
        _dlg.exec()
        raise SystemExit(0)
    else:
        _quick = "--quick" in sys.argv
        _json = "--json" in sys.argv
        raise SystemExit(benchmark.run_cli_benchmark(quick=_quick, as_json=_json))

# Build-time/runtime smoke test. This runs before Qt is imported so the frozen
# executable can prove that its own native ML stack is loadable.
if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
    failures = []
    checks = []
    def _check(label, fn):
        try:
            value = fn()
            checks.append(f"[SELF-TEST] {label}: PASS" + (f" ({value})" if value else ""))
        except Exception as exc:
            failures.append((label, exc))
            checks.append(f"[SELF-TEST] {label}: FAIL: {type(exc).__name__}: {exc}")
    def _torch_location_diagnostic():
        import importlib.util
        spec = importlib.util.find_spec("torch._C")
        return str(spec.origin if spec and spec.origin else "not-found")
    _check("PyTorch _C module discovery", _torch_location_diagnostic)
    _check("PyTorch", lambda: __import__("torch").__version__)
    _check("PyTorch C extension", lambda: str(__import__("torch")._C))
    _check("CTranslate2", lambda: __import__("ctranslate2").__version__)
    _check("Silero VAD", lambda: __import__("silero_vad").__name__)
    try:
        import transformers
        checks.append(f"[SELF-TEST] Transformers (Optional/Plugin): PASS ({transformers.__version__})")
    except ImportError:
        checks.append("[SELF-TEST] Transformers (Optional/Plugin): Skipped (Isolated in translation plugin runtime)")
    # Windowed PyInstaller builds may have no stdout/stderr or may be running in
    # write-protected Program Files directories. Print to console and persist the
    # diagnostic report to a writable path (%LOCALAPPDATA% or %TEMP%) as well as
    # beside the executable when permitted.
    output_text = "\n".join(checks) + "\n"
    try:
        print(output_text, flush=True)
    except Exception:
        pass

    target_paths = []
    if getattr(sys, "frozen", False):
        exe_dir_file = Path(sys.executable).resolve().parent / "ai_self_test.txt"
        target_paths.append(exe_dir_file)
        if sys.platform == "win32":
            local_app_data = os.environ.get("LOCALAPPDATA")
            if local_app_data:
                app_dir = Path(local_app_data) / "RadioTVStorySegmenter"
                try:
                    app_dir.mkdir(parents=True, exist_ok=True)
                    target_paths.append(app_dir / "ai_self_test.txt")
                except Exception:
                    pass
        import tempfile
        target_paths.append(Path(tempfile.gettempdir()) / "ai_self_test.txt")
    else:
        target_paths.append(Path("ai_self_test.txt"))

    written = False
    for path in target_paths:
        try:
            path.write_text(output_text, encoding="utf-8")
            written = True
            try:
                print(f"[SELF-TEST] Diagnostic log saved to: {path}", flush=True)
            except Exception:
                pass
            break
        except Exception:
            continue

    raise SystemExit(1 if failures else 0)

from prs_shared import *
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QUrl
from PySide6.QtGui import QAction, QShortcut, QKeySequence, QUndoStack
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from runtime_manager import RuntimeManager
from model_management import ModelManagementMixin
from media_batch import MediaBatchMixin
from playback_preferences import PlaybackPreferencesMixin
from ui_layout import UiLayoutMixin
from processing import ProcessingMixin
from translation import TranslationMixin
from transcript_story import TranscriptStoryMixin
from project_export import ProjectExportMixin
from gpu_acceleration import GpuAccelerationMixin
from theme_tokens import ThemeTokens
from theme_qss import TARGETED_QSS


class MainWindow(
    ModelManagementMixin,
    MediaBatchMixin,
    PlaybackPreferencesMixin,
    UiLayoutMixin,
    ProcessingMixin,
    TranslationMixin,
    TranscriptStoryMixin,
    ProjectExportMixin,
    GpuAccelerationMixin,
    QMainWindow,
):
    """Main application window for Radio & TV Segmenter.

    The constructor remains here because it defines the shared application
    state and Qt object graph. Feature methods live in focused mixins.
    """

    def __init__(self):
        super().__init__()
        
        self.tokens = ThemeTokens()

        from core_utils import apply_window_titlebar_theme, install_global_dialog_autofit
        apply_window_titlebar_theme(self)
        install_global_dialog_autofit()
        self.setAcceptDrops(True)

        self.runtime_mgr = RuntimeManager()
        self.audio_file = None
        self.project_file = None
        self.project_type = "standard"
        self.assembly_project = None
        self.project_dirty = False

        self.transcript = None
        self.diarization = None
        # Lazy, self-invalidating index for fast speaker_at_time() lookups.
        # self.diarization is always replaced wholesale (never mutated in
        # place) elsewhere in this file, so keying the cache on the identity
        # of the segments list is safe and needs no manual invalidation.
        self._diar_index_key = None
        self._diar_sorted_segments = []
        self._diar_sorted_orig_idx = []
        self._diar_sorted_starts = []
        self._diar_max_end_prefix = []
        self._diar_speaker_labels = set()
        self.processing_status = {"transcription": False, "diarization": False, "stories": False}
        self.pipeline_active = False
        self.pipeline_queue = []
        self.pipeline_rerun_confirmed = False
        self.speaker_names = {}
        self.custom_speakers_glossary = []
        self.segment_speaker_overrides = {}
        self.translations = {}
        self.translation_display_mode = "en"
        self.translation_thread = None
        self.translation_worker = None
        self.translation_installing = False
        self.translation_install_key = None
        self.translation_model_status_cache = {}
        self.translation_model_variant = "standard"
        self.translation_status_threads = []
        self.current_operation = None

        self.stories = []
        self.project_metadata = ProjectMetadataDict()
        self.custom_speakers = []
        self.current_selected_story_indices = []
        self.pre_drag_stories_snapshot = []

        self.duration = 0
        self.current_position = 0
        self.skip_seconds = 5
        self.whisper_model = "parakeet-onnx"
        self.silence_threshold = 3.0
        self.lead_in_padding = 0.5
        self.expected_speakers = "auto"
        self.translation_direction = "auto"
        self.min_words_per_paragraph = 65

        self.pending_diarization = False
        self.pending_auto_detect_stories = False
        self.pipeline_speaker_detection_requested = False
        self.is_updating_transcript_view = False
        self.is_updating_selection = False

        self.activity_snapshots = []
        self.is_restoring_snapshot = False

        self.undo_stack = QUndoStack(self)
        self.undo_stack.setUndoLimit(100)
        self.is_restoring_undo = False
        self._pending_transcript_edit_before = None
        self._transcript_undo_timer = QTimer(self)
        self._transcript_undo_timer.setSingleShot(True)
        self._transcript_undo_timer.setInterval(700)
        self._transcript_undo_timer.timeout.connect(self.flush_pending_transcript_undo)

        self.thread = None
        self.worker = None
        self.story_job_token = 0
        self.media_generation = 0
        self.save_in_progress = False
        self.translation_save_threads = []
        self.translation_save_lock = threading.Lock()
       # self.project_save_finished.connect(self._translation_background_save_finished)

        # Speaker detection runs in a separate local process so a stuck or
        # long-running model call can always be terminated cleanly.
        # Speaker Detection uses a dedicated helper process launched with
        # QProcess. The helper imports only the diarization backend, avoiding
        # multiprocessing/spawn re-imports of the full Qt application.
        self.diarization_process = None
        self.diarization_output_buffer = ""
        self.transcription_process = None
        self.transcription_output_buffer = ""
        self.transcription_helper_ready = False
        self.transcription_result_received = False
        self.diarization_helper_ready = False
        self.diarization_result_received = False

        self.auto_save_minutes = 5
        self.auto_save_timer = QTimer(self)
        self.auto_save_timer.timeout.connect(self.trigger_auto_save)
        self.update_auto_save_timer()

        self.scrub_timer = QTimer(self)
        self.scrub_timer.setSingleShot(True)
        self.pending_scrub_target = None
        self.scrub_timer.timeout.connect(self.execute_scrub_seek)

        self.find_dialog = None

        self._window_close_listener = None
        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                from window_ipc import WindowCloseListener

                self._window_close_listener = WindowCloseListener(
                    self._on_external_close_requested,
                    on_raise_requested=self._on_external_raise_requested,
                    project_type=getattr(self, "project_type", "standard"),
                    project_file=str(getattr(self, "project_file", "") or ""),
                    parent=self,
                )
                self._window_close_listener.start()
            except Exception:
                self._window_close_listener = None

        self._reaper_ipc_poll_timer = None
        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                self._reaper_ipc_poll_timer = QTimer(self)
                self._reaper_ipc_poll_timer.setInterval(1800)
                self._reaper_ipc_poll_timer.timeout.connect(self._poll_reaper_handoff_ipc)
                self._reaper_ipc_poll_timer.start()
                QTimer.singleShot(1500, self, self._auto_refresh_reaper_lua_scripts_on_startup)
            except Exception:
                self._reaper_ipc_poll_timer = None

        QApplication.instance().installEventFilter(self)

        # Initialize persistent settings before any component that reads them.
        self.settings_store = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        from shortcuts_manager import ShortcutsManager
        self.shortcuts_manager = ShortcutsManager(self.settings_store)
        self.load_persistent_settings()
        self._audition_story_index = None

        self.audio_output = QAudioOutput()
        self.audio_output.setVolume(self.master_volume)

        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio_output)
        if hasattr(self, "apply_audio_output_device"):
            self.apply_audio_output_device()
        if hasattr(self, "setup_audio_device_monitor"):
            self.setup_audio_device_monitor()
        self.player.positionChanged.connect(self.audio_position_changed)
        self.player.durationChanged.connect(self.audio_duration_changed)

        self.fade_preview_timer = QTimer(self)
        self.fade_preview_timer.setInterval(25)
        self.fade_preview_timer.timeout.connect(self._on_fade_timer_tick)

        self.video_preview_dialog = None
        self.video_preview_widget = None
        self.video_preview_action = None
        self.current_media_is_video = False
        if hasattr(self, "_ensure_video_preview_dialog"):
            try:
                self._ensure_video_preview_dialog()
            except Exception:
                pass
        self.video_thumbnail_thread = None
        self.video_thumbnail_worker = None
        self.video_thumbnail_dir = None
        self._active_worker_threads = set()
        self.glossary = []
        self.language = "en"
        self.batch_active = False
        self.batch_queue = []
        self.batch_settings = {}
        self.batch_current = None
        self._install_diagnostic_logging()

        from plugins.manager import PluginManager
        self.plugin_manager = PluginManager(self)
        self.plugins_project_data = {}

        self.build_ui()
        self.build_menus()
        self.plugin_manager.load_all_plugins()
        self.refresh_plugin_menus()
        self._check_external_dependencies()

        self.update_window_title()
        self._load_user_preferences()
        cli_args = list(sys.argv[1:])
        handoff_file = None
        if "--story-builder-handoff" in cli_args:
            h_idx = cli_args.index("--story-builder-handoff")
            if h_idx + 1 < len(cli_args):
                handoff_file = cli_args[h_idx + 1]
        if handoff_file:
            QTimer.singleShot(50, lambda p=handoff_file: self.load_story_builder_handoff(p))
        elif "--new-story-builder" in cli_args:
            QTimer.singleShot(50, lambda: self.new_story_builder_project(prompt=False))
        elif "--new-window" not in cli_args:
            QTimer.singleShot(150, self.restore_last_opened)
        else:
            # Handle optional file + --seek passed by Story Builder's "Open Source at Timestamp"
            seek_sec = None
            open_target = None
            idx = 0
            while idx < len(cli_args):
                arg = cli_args[idx]
                if arg == "--seek" and idx + 1 < len(cli_args):
                    try:
                        seek_sec = max(0.0, float(cli_args[idx + 1]))
                    except (TypeError, ValueError):
                        seek_sec = None
                    idx += 2
                    continue
                if not arg.startswith("-") and Path(arg).exists():
                    open_target = str(Path(arg).resolve())
                idx += 1
            if open_target:
                def _open_and_seek(_p=open_target, _s=seek_sec):
                    if hasattr(self, "handle_external_open_request"):
                        self.handle_external_open_request(_p)
                    if _s is not None and _s > 0.0:
                        QTimer.singleShot(350, lambda: self.seek_to(_s) if hasattr(self, "seek_to") else None)
                QTimer.singleShot(150, _open_and_seek)

        self._setup_shortcuts_and_actions()

        self.log_activity("[SYSTEM] Application initialized.")
        self.statusBar().showMessage("Open a media file or create a new project to begin.")
        QTimer.singleShot(0, lambda: self.check_translation_models_async())
        QTimer.singleShot(3000, lambda: self.trigger_silent_update_check())

    def _setup_shortcuts_and_actions(self):
        """Register customizable QShortcut and QAction objects on MainWindow."""
        # Configurable QShortcuts
        # Configurable QShortcuts / QActions (find_next and find_prev are managed via find_next_action / find_prev_action)
        self.shortcut_find_next = None
        self.shortcut_find_prev = None
        font_up_key = self.shortcuts_manager.get_current_shortcut("transcript_font_up")
        self.shortcut_transcript_font_up = QShortcut(platform_seq(font_up_key), self)
        self.shortcut_transcript_font_up.activated.connect(
            lambda: (
                self.story_builder_workspace.adjust_script_font_size(1)
                if getattr(self, "project_type", "standard") == "assembly" and getattr(self, "story_builder_workspace", None) is not None
                else getattr(self, "adjust_transcript_font_size", lambda d: None)(1)
            )
        )

        font_down_key = self.shortcuts_manager.get_current_shortcut("transcript_font_down")
        self.shortcut_transcript_font_down = QShortcut(platform_seq(font_down_key), self)
        self.shortcut_transcript_font_down.activated.connect(
            lambda: (
                self.story_builder_workspace.adjust_script_font_size(-1)
                if getattr(self, "project_type", "standard") == "assembly" and getattr(self, "story_builder_workspace", None) is not None
                else getattr(self, "adjust_transcript_font_size", lambda d: None)(-1)
            )
        )

        font_reset_key = self.shortcuts_manager.get_current_shortcut("transcript_font_reset")
        self.shortcut_transcript_font_reset = QShortcut(platform_seq(font_reset_key), self)
        self.shortcut_transcript_font_reset.activated.connect(
            lambda: (
                self.story_builder_workspace.reset_script_font_size()
                if getattr(self, "project_type", "standard") == "assembly" and getattr(self, "story_builder_workspace", None) is not None
                else getattr(self, "reset_transcript_font_size", lambda: None)()
            )
        )

        # Register QActions for custom event shortcuts so they can be inspected, bound, and listed
        action_bindings = {
            "play_pause_action": ("Play / Pause", self.toggle_play),
            "jump_back_short_action": ("Jump Back Short", lambda: self.seek_relative(-getattr(self, "skip_seconds", 5))),
            "jump_forward_short_action": ("Jump Forward Short", lambda: self.seek_relative(getattr(self, "skip_seconds", 5))),
            "jump_back_medium_action": ("Jump Back Medium", lambda: self.seek_relative(-15)),
            "jump_forward_medium_action": ("Jump Forward Medium", lambda: self.seek_relative(15)),
            "jump_back_long_action": ("Jump Back Long", lambda: self.seek_relative(-30)),
            "jump_forward_long_action": ("Jump Forward Long", lambda: self.seek_relative(30)),
            "jump_to_start_action": ("Jump to Start", lambda: self.seek_to(0)),
            "jump_to_end_action": ("Jump to End", lambda: self.seek_to(getattr(self, "duration", 0))),
            "play_current_story_action": ("Play Current Segment", lambda: self.audition_story(list(self.current_selected_story_indices)[0]) if getattr(self, "current_selected_story_indices", None) and hasattr(self, "audition_story") else None),
            "toggle_follow_playhead_action": ("Toggle Follow Playhead", self._toggle_follow_playhead),
            "mark_story_start_action": ("Mark Segment Start", self.mark_story_start_point),
            "mark_story_end_action": ("Mark Segment End", self.mark_story_end_point),
            "delete_story_action": ("Delete Segment", self.delete_selected_story),
            "split_segment_action": ("Split Block", self.split_current_segment_at_playhead),
            "merge_segments_action": ("Merge Blocks", self.merge_current_segment_with_next),
            "zoom_in_action": ("Timeline Zoom In", lambda: getattr(getattr(self, "timeline", None), "canvas", None) and self.timeline.canvas.set_zoom(self.timeline.canvas.zoom_level * 1.2)),
            "zoom_out_action": ("Timeline Zoom Out", lambda: getattr(getattr(self, "timeline", None), "canvas", None) and self.timeline.canvas.set_zoom(self.timeline.canvas.zoom_level / 1.2)),
            "copy_audio_clip_action": ("Copy Selection as Audio Clip", lambda: getattr(getattr(self, "transcript_view", None), "copy_selection_as_daw_wav", lambda: None)()),
        }

        for attr, (label, handler) in action_bindings.items():
            if not hasattr(self, attr):
                act = QAction(label, self)
                act.triggered.connect(handler)
                setattr(self, attr, act)

        # Apply shortcuts configuration to all registered actions and shortcuts
        self.apply_user_shortcuts()

    def handle_external_open_request(self, file_path: str):
        """Called when another instance attempts to open a project file in single-instance mode."""
        self.raise_()
        self.activateWindow()
        p = Path(file_path).resolve()
        if self.project_file and self.project_file.resolve() == p:
            return  # Same project already open

        curr_name = self.project_file.name if self.project_file else "Current Project"
        res = QMessageBox.question(
            self,
            "Open Requested Project",
            f"A request was received to open project file:\n'{p.name}'\n\nWould you like to save '{curr_name}' before opening?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes,
        )
        if res == QMessageBox.StandardButton.Cancel:
            return
        if res == QMessageBox.StandardButton.Yes:
            if not self.save_project():
                return

        if p.suffix.lower() in {".rtvs", ".json", ".zip"}:
            self.load_project_file(str(p))
        else:
            self.load_media_file(str(p), source="command line / file association")

    def load_persistent_settings(self):
        """Loads all persistent user preferences from QSettings into MainWindow attributes."""
        s = getattr(self, "settings_store", None)
        if s is None:
            return
        self.default_project_directory = str(s.value("default_project_directory", "") or "")
        self.timeline_show_waveform = str(s.value("timeline_show_waveform", "true")).lower() in {"1", "true", "yes"}
        self.timeline_show_thumbnails = str(s.value("timeline_show_thumbnails", "true")).lower() in {"1", "true", "yes"}
        self.timeline_thumbnail_position = str(s.value("timeline_thumbnail_position", "below")).lower()
        if self.timeline_thumbnail_position not in ("above", "below"):
            self.timeline_thumbnail_position = "below"
        from background_workers import normalize_thumbnail_density
        self.timeline_thumbnail_density = normalize_thumbnail_density(s.value("timeline_thumbnail_density", "standard"))
        self.transcript_selection_mode = str(s.value("transcript_selection_mode", "replace") or "replace")
        self.transcript_auto_scroll = str(s.value("transcript_auto_scroll", "true")).lower() in {"1", "true", "yes"}
        if hasattr(self, "transcript_view"):
            self.transcript_view.transcript_auto_scroll = self.transcript_auto_scroll
        if hasattr(self, "transcript_auto_scroll_action"):
            self.transcript_auto_scroll_action.setChecked(self.transcript_auto_scroll)
        self.show_floating_selection_toolbar = str(s.value("show_floating_selection_toolbar", "true")).lower() in {"1", "true", "yes"}
        try:
            self.transcript_font_scale = max(0.80, min(1.80, float(s.value("transcript_font_scale", 1.0))))
        except (TypeError, ValueError):
            self.transcript_font_scale = 1.0
        self.enable_audio_fades = str(s.value("enable_audio_fades", "false")).lower() in {"1", "true", "yes"}
        self.preview_audio_fades = str(s.value("preview_audio_fades", "true")).lower() in {"1", "true", "yes"}
        try:
            self.master_volume = float(s.value("audio_output_volume", 100) or 100) / 100.0
        except Exception:
            self.master_volume = 1.0
        self.silence_threshold = float(s.value("silence_threshold", 3.0) or 3.0)
        self.lead_in_padding = float(s.value("lead_in_padding", 0.5) or 0.5)
        try:
            raw_min_story = s.value("min_story_duration", 3.0)
            self.min_story_duration = max(0.0, min(600.0, float(raw_min_story if raw_min_story is not None else 3.0)))
        except (TypeError, ValueError):
            self.min_story_duration = 3.0
        self.story_detection_mode = str(s.value("story_detection_mode", "voice") or "voice")
        self.ui_vocabulary_mode = "segments"
        self.expected_speakers = str(s.value("default_expected_speakers", "auto") or "auto")
        self.diarization_sensitivity = str(s.value("diarization_sensitivity", "normal") or "normal")
        try:
            self.skip_seconds = int(float(s.value("skip_seconds", 5) or 5))
        except Exception:
            self.skip_seconds = 5
        try:
            self.auto_save_minutes = int(float(s.value("auto_save_minutes", 5) or 5))
        except Exception:
            self.auto_save_minutes = 5
        self.whisper_model = str(s.value("whisper_model", "parakeet-onnx") or "parakeet-onnx")
        try:
            self.whisper_beam_size = int(s.value("whisper_beam_size", 5) or 5)
        except Exception:
            self.whisper_beam_size = 5
        self.translation_model_variant = str(s.value("translation_model_variant", "standard") or "standard")
        self.show_timestamps = str(s.value("show_timestamps", "true")).lower() in {"1", "true", "yes"}
        self.show_milliseconds = str(s.value("show_milliseconds", "false")).lower() in {"1", "true", "yes"}
        self.show_speaker_labels = str(s.value("show_speaker_labels", "true")).lower() in {"1", "true", "yes"}
        self.colorize_speaker_labels = str(s.value("colorize_speaker_labels", "true")).lower() in {"1", "true", "yes"}
        self.show_comment_highlights = str(s.value("show_comment_highlights", "true")).lower() in {"1", "true", "yes"}
        self.show_word_count = str(s.value("show_word_count", "true")).lower() in {"1", "true", "yes"}
        try:
            self.min_words_per_paragraph = int(s.value("min_words_per_paragraph", 65) or 65)
        except Exception:
            self.min_words_per_paragraph = 65
        self.startup_project_mode = str(s.value("startup_project_mode", "last") or "last")
        self.enable_voice_profiles = str(s.value("enable_voice_profiles", "true")).lower() in {"1", "true", "yes"}
        try:
            raw_vp_thresh = float(s.value("voice_profile_auto_match_threshold", 0.78))
            if raw_vp_thresh > 1.0:
                raw_vp_thresh /= 100.0
            self.voice_profile_auto_match_threshold = max(0.50, min(0.99, raw_vp_thresh))
        except Exception:
            self.voice_profile_auto_match_threshold = 0.78
        try:
            self.playback_rate = max(0.5, min(3.0, float(s.value("playback_rate", 1.0))))
        except Exception:
            self.playback_rate = 1.0
        try:
            self.speed_listening_preroll_seconds = max(0.0, min(5.0, float(s.value("speed_listening_preroll_seconds", 0.5))))
        except Exception:
            self.speed_listening_preroll_seconds = 0.5

        from speaker_profiles import StationVoiceProfileStore
        self.voice_profile_store = StationVoiceProfileStore()

        # Scrub deprecated Google Docs export keys from QSettings
        for deprecated_key in ("plugin_enabled_gdocs", "plugins/gdocs/enabled", "plugins/gdocs/uninstalled"):
            s.remove(deprecated_key)
        if str(s.value("export_opt_default_dest", "") or "").strip().lower() == "gdocs":
            s.setValue("export_opt_default_dest", "local")
        raw_order = s.value("export_destinations_order", None)
        if isinstance(raw_order, list) and any(str(x).strip().lower() == "gdocs" for x in raw_order):
            s.setValue("export_destinations_order", [str(x) for x in raw_order if str(x).strip().lower() != "gdocs"])
        elif isinstance(raw_order, str) and "gdocs" in raw_order.lower():
            cleaned = [x.strip() for x in raw_order.split(",") if x.strip() and x.strip().lower() != "gdocs"]
            s.setValue("export_destinations_order", cleaned)

    def toggle_transcript_auto_scroll(self, checked: bool):
        """Toggle transcript auto-scrolling during playback and persist setting."""
        self.transcript_auto_scroll = bool(checked)
        if hasattr(self, "settings_store") and self.settings_store:
            self.settings_store.setValue("transcript_auto_scroll", "true" if self.transcript_auto_scroll else "false")
        if hasattr(self, "transcript_auto_scroll_action") and self.transcript_auto_scroll_action.isChecked() != self.transcript_auto_scroll:
            self.transcript_auto_scroll_action.setChecked(self.transcript_auto_scroll)
        if hasattr(self, "transcript_view"):
            self.transcript_view.transcript_auto_scroll = self.transcript_auto_scroll
        if hasattr(self, "statusBar") and self.statusBar():
            self.statusBar().showMessage(f"Transcript Auto-Scroll: {'On' if self.transcript_auto_scroll else 'Off'}", 2000)

    def _on_external_close_requested(self):
        """Handle a graceful Close All Windows broadcast from a sibling RTVS3 window."""
        if getattr(self, "_is_closing", False):
            return
        try:
            if getattr(self, "project_dirty", False):
                self.raise_()
                self.activateWindow()
        except Exception:
            pass
        self.close()

    def _on_external_raise_requested(self):
        """Bring this RTVS3 window to the foreground when requested by IPC/REAPER handoff."""
        if getattr(self, "_is_closing", False):
            return
        try:
            from window_ipc import bring_window_to_front

            bring_window_to_front(self)
            if hasattr(self, "schedule_reaper_processed_audio_check"):
                self.schedule_reaper_processed_audio_check(from_ipc_poll=True)
        except Exception:
            pass

    def close_all_windows(self):
        """Gracefully close all open RTVS3 windows (each runs its own unsaved-changes check)."""
        try:
            from window_ipc import close_all_rtvs_windows

            close_all_rtvs_windows(self)
        except Exception:
            self.close()

    def changeEvent(self, event):
        """Handle window state and activation changes safely."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            if not self.isMinimized():
                if hasattr(self, "timeline") and hasattr(self.timeline, "canvas"):
                    self.timeline.canvas.pixmap_dirty = True
                    self.timeline.canvas.update()
        elif event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            if hasattr(self, "schedule_reaper_processed_audio_check"):
                self.schedule_reaper_processed_audio_check()

    def dragEnterEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event):
        paths = extract_dropped_file_paths(event.mimeData())
        if paths:
            first_path = paths[0]
            if first_path.lower().endswith((".rtvs", ".rtvs3")):
                if hasattr(self, "load_project_file"):
                    self.load_project_file(first_path)
            else:
                if hasattr(self, "load_media_file"):
                    self.load_media_file(first_path)
            event.setDropAction(Qt.DropAction.CopyAction)
            event.acceptProposedAction()
            event.accept()
            return
        super().dropEvent(event)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            app_id = f"radiotvsegmenter.radiotvstorysegmenter.app.{PROJECT_VERSION}"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass

    server_name = "RadioTVStorySegmenter_IPC_Server"
    settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    single_instance_mode = str(settings.value("single_instance_mode", "single")).strip().lower()
    force_new_window = "--new-window" in sys.argv[1:]

    if single_instance_mode == "single" and not force_new_window:
        socket = QLocalSocket()
        socket.connectToServer(server_name)
        if socket.waitForConnected(500):
            file_to_open = ""
            for arg in sys.argv[1:]:
                if not arg.startswith("-") and Path(arg).exists():
                    file_to_open = str(Path(arg).resolve())
                    break
            msg = file_to_open if file_to_open else "ACTIVATE"
            socket.write(msg.encode("utf-8"))
            socket.flush()
            socket.disconnectFromServer()
            return 0

    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_DISPLAY_NAME} v{PROJECT_VERSION}")
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    try:
        from core_utils import install_global_dialog_autofit
        install_global_dialog_autofit(app)
    except Exception:
        pass

    try:
        import qdarktheme
        if hasattr(qdarktheme, "setup_theme"):
            qdarktheme.setup_theme("dark", corner_shape="rounded", additional_qss=TARGETED_QSS)
        elif hasattr(qdarktheme, "load_stylesheet"):
            app.setStyleSheet(qdarktheme.load_stylesheet("dark") + "\n" + TARGETED_QSS)
        else:
            app.setStyleSheet(TARGETED_QSS)
    except ImportError:
        print("[THEME] Note: 'pyqtdarktheme' is not installed in this environment. Run 'pip install pyqtdarktheme pywinstyles' to enable modern dark theme styling.")
    except Exception as e:
        print(f"[THEME] Warning: Could not initialize qdarktheme: {e}")

    icon = get_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    window = MainWindow()
    if not icon.isNull():
        window.setWindowIcon(icon)

    window.ipc_server = None
    window._pending_ipc_sockets = set()
    is_secondary_window = force_new_window or ("--story-builder-handoff" in sys.argv[1:])
    if not is_secondary_window:
        # Only claim the single-instance IPC socket if no live primary instance owns it
        probe_sock = QLocalSocket()
        probe_sock.connectToServer(server_name)
        existing_live_server = probe_sock.waitForConnected(200)
        if existing_live_server:
            probe_sock.disconnectFromServer()
        else:
            ipc_server = QLocalServer()
            QLocalServer.removeServer(server_name)
            if ipc_server.listen(server_name):
                window.ipc_server = ipc_server
    if window.ipc_server is not None:
        ipc_server = window.ipc_server
        def _handle_ipc_connection():
            if getattr(window, "_is_closing", False):
                return
            client_socket = ipc_server.nextPendingConnection()
            if not client_socket:
                return

            window._pending_ipc_sockets.add(client_socket)

            def _on_ready_read():
                try:
                    data = client_socket.readAll().data().decode("utf-8", errors="ignore").strip()
                    if getattr(window, "_is_closing", False):
                        return
                    if data and data != "ACTIVATE" and Path(data).exists():
                        window.handle_external_open_request(data)
                    else:
                        window.raise_()
                        window.activateWindow()
                except Exception as exc:
                    print(f"[IPC] Warning: Failed to process incoming IPC payload: {exc}")
                finally:
                    client_socket.disconnectFromServer()

            def _on_disconnected():
                window._pending_ipc_sockets.discard(client_socket)
                client_socket.deleteLater()

            client_socket.readyRead.connect(_on_ready_read)
            client_socket.disconnected.connect(_on_disconnected)

            # If data was already buffered before signal connection, handle immediately
            if client_socket.bytesAvailable() > 0:
                _on_ready_read()

        ipc_server.newConnection.connect(_handle_ipc_connection)

    pending_outer_rect = None
    if "--window-geometry" in sys.argv[1:]:
        try:
            g_idx = sys.argv.index("--window-geometry")
            if g_idx + 1 < len(sys.argv):
                gx, gy, gw, gh = (int(v) for v in sys.argv[g_idx + 1].split(","))
                from PySide6.QtCore import QRect
                from PySide6.QtGui import QGuiApplication
                from ui_window_helpers import fit_window_outer_frame_to_rect

                target_rect = QRect(gx, gy, max(320, gw), max(240, gh))
                if any(s.availableGeometry().intersects(target_rect) for s in QGuiApplication.screens()):
                    pending_outer_rect = target_rect
                    fit_window_outer_frame_to_rect(window, target_rect)
        except Exception:
            pass

    window.show()
    if "--new-window" in sys.argv[1:] or "--story-builder-handoff" in sys.argv[1:]:
        window.raise_()
        window.activateWindow()
    if pending_outer_rect is not None:
        try:
            from PySide6.QtCore import QTimer
            from ui_window_helpers import fit_window_outer_frame_to_rect

            QTimer.singleShot(0, lambda r=pending_outer_rect: fit_window_outer_frame_to_rect(window, r))
            QTimer.singleShot(100, lambda r=pending_outer_rect: fit_window_outer_frame_to_rect(window, r))
        except Exception:
            pass
    sys.exit(app.exec())


if __name__ == "__main__":
    raise SystemExit(main())
