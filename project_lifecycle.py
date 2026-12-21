"""Radio & TV Story Segmenter — Project Lifecycle & Persistence Management.

Encapsulates project file serialization, session state restoration, bundling,
autosave, and project closing/loading logic.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core_utils import safe_replace
from utils.constants import (
    MEDIA_INGEST_MODE_ASK,
    MEDIA_INGEST_MODE_COPY,
    MEDIA_INGEST_MODE_REFERENCE,
)

from PySide6.QtCore import QCoreApplication, QDir, QTime, QTimer, QUrl, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from prs_shared import (
    PROJECT_VERSION,
    cleanup_old_thumbnail_cache,
    format_time,
    read_rtvs_project_file,
    safe_filename,
    write_rtvs_project_file,
    write_waveform_peak_cache,
    make_dialog_maximizable,
    ProjectMetadataDict,
)
from transcript_story import Story
from assembly.model import (
    PROJECT_TYPE_ASSEMBLY,
    PROJECT_TYPE_STANDARD,
    STORY_BUILDER_NAME,
    VALID_PROJECT_TYPES,
    AssemblyProject,
    validate_assembly_payload,
)


from project_data_purge_dialog import ProjectDataPurgeDialog

RECOVERY_BACKUP_MIN_INTERVAL_SEC = 300.0


class ProjectLifecycleMixin:
    """Provides project lifecycle and persistence methods for MainWindow."""

    def close_project(self, prompt=True, confirm_if_open=False):
        is_empty = self.is_project_empty() if hasattr(self, "is_project_empty") else (
            not getattr(self, "audio_file", None) and not getattr(self, "project_file", None)
        )
        if prompt and getattr(self, "_debounced_save_pending", False) and getattr(self, "project_file", None):
            self.flush_pending_project_save()
        if prompt and not is_empty:
            if getattr(self, "project_dirty", False):
                answer = QMessageBox.question(
                    self,
                    "Close Project",
                    "You have unsaved changes in the current project. Would you like to save before closing?",
                    QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Save,
                )
                if answer == QMessageBox.StandardButton.Cancel:
                    return False
                if answer == QMessageBox.StandardButton.Save:
                    if not self.save_project(force=True):
                        return False
                self.project_dirty = False
                self.cancel_pending_project_save()
            elif confirm_if_open:
                answer = QMessageBox.question(
                    self,
                    "Close Current Project?",
                    "A project or media file is currently open. Would you like to close it and start a new project?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return False

        try:
            if hasattr(self, "stop_video_thumbnail_worker") and not self.stop_video_thumbnail_worker():
                QMessageBox.warning(
                    self,
                    "Thumbnail Worker Still Running",
                    "Video thumbnails are still being generated. Please wait a few seconds and close again.",
                )
                return False
        except Exception:
            pass

        if hasattr(self, "stop_all_processing") and not self.stop_all_processing(timeout_ms=5000):
            QMessageBox.warning(
                self,
                "Close Project",
                "A processing worker could not be stopped safely. The project was not closed.",
            )
            return False

        if hasattr(self, "_close_floating_dialogs"):
            self._close_floating_dialogs(persist_drafts=False)

        self.media_generation = getattr(self, "media_generation", 0) + 1
        self.story_job_token = getattr(self, "story_job_token", 0) + 1

        if getattr(self, "player", None):
            self.player.stop()
            self.player.setSource(QUrl())

        self.audio_file = None
        self.original_audio_file = None
        self.project_file = None
        self.transcript = None
        self.transcript_notes = ""
        self.diarization = None
        self.diarization_result = None
        self._diar_index_key = None
        self._diar_sorted_segments = None
        self._diar_speaker_labels = set()
        self.speaker_names = {}
        self.segment_speaker_overrides = {}
        self.translations = {}
        self.translation_display_mode = "en"
        self.stories = []
        self.project_metadata = ProjectMetadataDict()
        self.custom_speakers = []
        self.current_selected_story_indices = []
        self.duration = 0
        self.current_position = 0
        self.project_dirty = False
        if hasattr(self, "transcription_result_received"):
            self.transcription_result_received = False
        self.pending_diarization = False
        self.pipeline_active = False
        self.pipeline_queue = []
        self.pipeline_rerun_confirmed = False
        self.pipeline_speaker_detection_requested = False
        if hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
            for _stage_key in ("transcription", "diarization", "translation", "stories"):
                self.processing_status[_stage_key] = False
        self.cancel_pending_project_save()
        self._last_backup_project_key = None
        self._last_backup_monotonic = 0.0

        if hasattr(self, "undo_stack") and self.undo_stack:
            self.undo_stack.clear()
        if hasattr(self, "activity_snapshots") and self.activity_snapshots:
            self.activity_snapshots.clear()

        if hasattr(self, "set_tools_actions_enabled"):
            self.set_tools_actions_enabled(False)
        if hasattr(self, "save_action"):
            self.save_action.setEnabled(False)
        if hasattr(self, "save_as_action"):
            self.save_as_action.setEnabled(False)

        if hasattr(self, "play_button"):
            self.play_button.setText("▶ Play")
        if hasattr(self, "time_label"):
            self.time_label.setText("00:00.000 / 00:00.000")
        if hasattr(self, "speaker_status"):
            self.speaker_status.setText("Speaker detection has not been run.")

        if hasattr(self, "transcript_view"):
            self.transcript_view.clear()
            self.transcript_view.set_char_timestamp_map([])
        if hasattr(self, "comments_panel") and self.comments_panel:
            self.comments_panel.set_comments([])
        if hasattr(self, "transcript_search_input") and self.transcript_search_input:
            self.transcript_search_input.clear()
        if hasattr(self, "update_translation_language_selector"):
            self.update_translation_language_selector()
        if hasattr(self, "story_list"):
            self.story_list.clear()
        if hasattr(self, "activity_list"):
            self.activity_list.clear()

        if hasattr(self, "start_input"):
            self.start_input.clear()
        if hasattr(self, "end_input"):
            self.end_input.clear()
        if hasattr(self, "title_input"):
            self.title_input.clear()
        if hasattr(self, "story_boundary_container"):
            self.story_boundary_container.setVisible(False)

        if hasattr(self, "timeline") and self.timeline:
            self.timeline.set_duration(1)
            self.timeline.set_position(0)
            self.timeline.set_stories([])
            self.timeline.set_waveform_peaks([])
            self.timeline.set_zoom(1.0)
            self.timeline.scroll_offset = 0.0
            self.timeline.set_audio_filename(None)
            if hasattr(self.timeline, "set_transcript_selection_range"):
                self.timeline.set_transcript_selection_range(None, None)
            if hasattr(self.timeline, "set_video_thumbnails"):
                self.timeline.set_video_thumbnails([])
        try:
            from cache_manager import unregister_active_thumbnail_dir
            unregister_active_thumbnail_dir(self.video_thumbnail_dir)
        except Exception:
            pass
        self.video_thumbnail_dir = None
        self._loaded_thumbnail_key = None
        self._active_thumbnail_key = None
        self.project_type = PROJECT_TYPE_STANDARD
        self.assembly_project = None
        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            try:
                self.story_builder_workspace.cleanup()
            except Exception:
                pass
        if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
            self.workspace_stack.setCurrentIndex(0)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()

        if hasattr(self, "update_window_title"):
            self.update_window_title()
        try:
            cleanup_old_thumbnail_cache(24)
        except Exception:
            pass
        if hasattr(self, "log_activity"):
            self.log_activity("[FILE] Project closed.", mark_dirty=False)
        self.statusBar().showMessage("Project closed.")
        return True

    def new_project(self):
        if self.close_project(prompt=True, confirm_if_open=True):
            self.open_audio()

    def _schedule_new_story_builder_save_prompt(self, delay_ms: int = 80) -> None:
        """Schedule a Save dialog for a newly created unsaved Story Builder project."""
        if (
            os.environ.get("RTVS_TEST_MODE")
            or getattr(self, "batch_active", False)
            or getattr(self, "project_file", None)
        ):
            return

        def _prompt_if_still_unsaved() -> None:
            if (
                getattr(self, "project_type", PROJECT_TYPE_STANDARD) != PROJECT_TYPE_ASSEMBLY
                or getattr(self, "project_file", None)
                or getattr(self, "batch_active", False)
            ):
                return
            self.save_project_as(
                dialog_title=f"Save New {STORY_BUILDER_NAME} Project",
                prefer_unique_name=False,
            )

        try:
            QTimer.singleShot(max(0, int(delay_ms)), _prompt_if_still_unsaved)
        except Exception:
            _prompt_if_still_unsaved()

    def new_story_builder_project(self, prompt: bool = True, prompt_save: bool = True) -> bool:
        """Close any open project (prompting to save/close) and enter Story Builder mode."""
        if prompt:
            if not self.close_project(prompt=True, confirm_if_open=True):
                return False
        else:
            if not self.close_project(prompt=False):
                return False

        from assembly.preferences import load_story_builder_prefs
        sb_prefs = load_story_builder_prefs(getattr(self, "settings_store", None))
        self.project_type = PROJECT_TYPE_ASSEMBLY
        self.assembly_project = AssemblyProject(
            narration_wpm=float(sb_prefs["sb_default_wpm"]),
            target_lufs=float(sb_prefs.get("sb_default_target_lufs", -16.0)),
        )
        self.duration = 0.0
        self.project_dirty = False

        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            self.story_builder_workspace.set_project(self.assembly_project, base_dir=None)
        if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
            self.workspace_stack.setCurrentIndex(1)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()
        if hasattr(self, "save_action"):
            self.save_action.setEnabled(True)
        if hasattr(self, "save_as_action"):
            self.save_as_action.setEnabled(True)
        if hasattr(self, "quick_save_button"):
            self.quick_save_button.setEnabled(True)
        if hasattr(self, "set_tools_actions_enabled"):
            self.set_tools_actions_enabled(True)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()
        if hasattr(self, "update_window_title"):
            self.update_window_title()
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(f"Started new {STORY_BUILDER_NAME} project.")
        if prompt_save:
            self._schedule_new_story_builder_save_prompt(delay_ms=80)
        return True

    def edit_full_transcript_in_story_builder(
        self,
        prompt: bool = True,
        open_in_new_window: Optional[bool] = None,
        preserve_non_speech: Optional[bool] = None,
    ) -> bool:
        """Send the active standard project's complete transcript into Story Builder split by speaker turns."""
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) == PROJECT_TYPE_ASSEMBLY:
            QMessageBox.information(
                self,
                STORY_BUILDER_NAME,
                f"This window is already in {STORY_BUILDER_NAME} mode.",
            )
            return False

        audio_file = getattr(self, "audio_file", None)
        if not audio_file or not Path(audio_file).is_file():
            QMessageBox.information(
                self,
                STORY_BUILDER_NAME,
                "Open and transcribe an audio or video file first to edit its full transcript in Story Builder.",
            )
            return False

        from assembly.clipboard import extract_full_transcript_clips
        from assembly.model import AssemblySourceRef, make_portable_path
        from assembly.preferences import load_story_builder_prefs, save_story_builder_prefs
        from id3_tags import get_project_id3_tags, has_any_id3_tags, serialize_id3_tags_for_project

        sb_prefs = load_story_builder_prefs(getattr(self, "settings_store", None))
        if preserve_non_speech is None:
            eff_preserve = bool(sb_prefs.get("sb_preserve_non_speech_audio", True))
            should_prompt = bool(
                prompt
                and sb_prefs.get("sb_prompt_preserve_non_speech", True)
                and not os.environ.get("RTVS_TEST_MODE")
            )
            if should_prompt:
                from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel, QVBoxLayout

                dlg = QDialog(self)
                dlg.setWindowTitle(f"Send to {STORY_BUILDER_NAME}")
                dlg.setMinimumWidth(440)
                vbox = QVBoxLayout(dlg)
                vbox.setSpacing(10)

                info = QLabel(
                    "Choose how non-speech audio (such as leading silence, intro/outro music, "
                    "or long breaks between speakers) should be handled when opening this project in Story Builder:",
                    dlg,
                )
                info.setWordWrap(True)
                vbox.addWidget(info)

                preserve_chk = QCheckBox(
                    "Preserve intro, outro, and non-speech audio (do not truncate)",
                    dlg,
                )
                preserve_chk.setChecked(eff_preserve)
                vbox.addWidget(preserve_chk)

                dont_ask_chk = QCheckBox(
                    "Don't ask again (remember this choice as my default)",
                    dlg,
                )
                dont_ask_chk.setToolTip("You can re-enable this prompt or change the default anytime in Preferences -> Story Builder.")
                vbox.addWidget(dont_ask_chk)

                btns = QDialogButtonBox(
                    QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
                    dlg,
                )
                ok_btn = btns.button(QDialogButtonBox.StandardButton.Ok)
                if ok_btn is not None:
                    ok_btn.setText(f"Open in {STORY_BUILDER_NAME}")
                btns.accepted.connect(dlg.accept)
                btns.rejected.connect(dlg.reject)
                vbox.addWidget(btns)

                if dlg.exec() != QDialog.DialogCode.Accepted:
                    return False

                eff_preserve = bool(preserve_chk.isChecked())
                if dont_ask_chk.isChecked():
                    sb_prefs = save_story_builder_prefs(
                        {
                            "sb_preserve_non_speech_audio": eff_preserve,
                            "sb_prompt_preserve_non_speech": False,
                        },
                        settings_store=getattr(self, "settings_store", None),
                    )
        else:
            eff_preserve = bool(preserve_non_speech)

        clips = extract_full_transcript_clips(self, preserve_non_speech=eff_preserve)
        if not clips:
            QMessageBox.information(
                self,
                STORY_BUILDER_NAME,
                "No transcript segments were found. Run transcription first before sending to Story Builder.",
            )
            return False

        existing_stories = getattr(self, "stories", None) or []
        if existing_stories:
            from assembly.model import inject_story_section_dividers

            clips = inject_story_section_dividers(clips, existing_stories)

        # Snapshot metadata & paths before switching or spawning a new window
        src_audio = Path(audio_file).expanduser().resolve()
        src_proj = Path(self.project_file).expanduser().resolve() if getattr(self, "project_file", None) else None
        proj_meta = getattr(self, "project_metadata", None)
        title = (
            str(proj_meta.get("title") or "").strip()
            if isinstance(proj_meta, dict)
            else ""
        ) or src_audio.stem
        saved_id3 = get_project_id3_tags(self)
        serialized_id3 = serialize_id3_tags_for_project(saved_id3) if has_any_id3_tags(saved_id3) else {}

        sources = []
        if src_proj is not None and src_proj.exists():
            rel_p, abs_p = make_portable_path(src_proj)
            rel_a, abs_a = make_portable_path(src_audio)
            sources.append(
                AssemblySourceRef(
                    project_path=rel_p,
                    project_path_abs=abs_p,
                    audio_path=rel_a,
                    audio_path_abs=abs_a,
                    title=title,
                )
            )

        live_min_words = (
            getattr(self, "min_words_per_paragraph", None)
            or getattr(getattr(self, "transcript_view", None), "min_words_per_paragraph", None)
        )
        live_sil_thresh = getattr(self, "silence_threshold", None)
        live_lang = getattr(self, "language", None)

        new_asm_project = AssemblyProject(
            title=title,
            clips=clips,
            sources=sources,
            narration_wpm=float(sb_prefs["sb_default_wpm"]),
            id3_tags=serialized_id3,
            target_lufs=float(sb_prefs.get("sb_default_target_lufs", -16.0)),
            min_words_per_paragraph=live_min_words,
            silence_threshold=live_sil_thresh,
            transcript_language=live_lang,
        )

        use_new_win = (
            bool(sb_prefs.get("sb_full_transcript_new_window", True))
            if open_in_new_window is None
            else bool(open_in_new_window)
        )
        if use_new_win:
            import tempfile
            import uuid
            from PySide6.QtWidgets import QApplication as _QApp

            if hasattr(self, "statusBar"):
                self.statusBar().showMessage(
                    f"Opening {STORY_BUILDER_NAME} window ({len(clips)} speaker turn(s))...",
                    15000,
                )
            if not os.environ.get("RTVS_TEST_MODE"):
                try:
                    _QApp.setOverrideCursor(Qt.CursorShape.WaitCursor)
                    if hasattr(self, "progress") and self.progress is not None:
                        self.progress.setRange(0, 0)
                        self.progress.show()
                    _QApp.processEvents()
                except Exception:
                    pass

            handoff_path = Path(tempfile.gettempdir()) / f"rtvs_sb_handoff_{uuid.uuid4().hex}.json"
            handoff_payload = new_asm_project.to_dict(base_dir=None)
            handoff_path.write_text(json.dumps(handoff_payload, ensure_ascii=False), encoding="utf-8")
            launched = self.open_new_window(story_builder_handoff=str(handoff_path))
            if not launched:
                try:
                    handoff_path.unlink(missing_ok=True)
                except Exception:
                    pass
                if not os.environ.get("RTVS_TEST_MODE"):
                    try:
                        _QApp.restoreOverrideCursor()
                    except Exception:
                        pass
                    try:
                        if hasattr(self, "progress") and self.progress is not None:
                            self.progress.setRange(0, 100)
                            self.progress.hide()
                    except Exception:
                        pass
                return False

            if not os.environ.get("RTVS_TEST_MODE"):
                import time as _time_sb
                _deadline = _time_sb.monotonic() + 15.0
                _prev_poll = getattr(self, "_sb_handoff_poll_timer", None)
                if _prev_poll is not None:
                    try:
                        _prev_poll.stop()
                        _prev_poll.deleteLater()
                    except Exception:
                        pass

                _poll_timer = QTimer(self) if hasattr(self, "thread") else QTimer()
                _poll_timer.setInterval(150)
                self._sb_handoff_poll_timer = _poll_timer

                def _finish_launch_busy(timed_out: bool = False):
                    try:
                        _poll_timer.stop()
                        _poll_timer.deleteLater()
                    except Exception:
                        pass
                    if getattr(self, "_sb_handoff_poll_timer", None) is _poll_timer:
                        self._sb_handoff_poll_timer = None
                    try:
                        _QApp.restoreOverrideCursor()
                    except Exception:
                        pass
                    try:
                        if hasattr(self, "progress") and self.progress is not None:
                            self.progress.setRange(0, 100)
                            self.progress.hide()
                    except Exception:
                        pass
                    if hasattr(self, "statusBar"):
                        msg = (
                            f"Launched {STORY_BUILDER_NAME} window ({len(clips)} speaker turn(s))."
                            if timed_out
                            else f"Opened full transcript ({len(clips)} speaker turn(s)) in a new {STORY_BUILDER_NAME} window."
                        )
                        self.statusBar().showMessage(msg, 5000)

                def _poll_handoff_consumed():
                    if not handoff_path.exists():
                        _finish_launch_busy(timed_out=False)
                    elif _time_sb.monotonic() >= _deadline:
                        _finish_launch_busy(timed_out=True)

                _poll_timer.timeout.connect(_poll_handoff_consumed)
                _poll_timer.start()
            elif hasattr(self, "statusBar"):
                self.statusBar().showMessage(
                    f"Opened full transcript ({len(clips)} speaker turn(s)) in a new {STORY_BUILDER_NAME} window.",
                    5000,
                )
            return True

        if prompt:
            if not self.close_project(prompt=True, confirm_if_open=True):
                return False
        else:
            if not self.close_project(prompt=False):
                return False

        self.project_type = PROJECT_TYPE_ASSEMBLY
        self.assembly_project = new_asm_project
        self.duration = self.assembly_project.total_duration()
        self.project_dirty = True

        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            self.story_builder_workspace.set_project(self.assembly_project, base_dir=None)
        if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
            self.workspace_stack.setCurrentIndex(1)
        if hasattr(self, "save_action"):
            self.save_action.setEnabled(True)
        if hasattr(self, "save_as_action"):
            self.save_as_action.setEnabled(True)
        if hasattr(self, "quick_save_button"):
            self.quick_save_button.setEnabled(True)
        if hasattr(self, "set_tools_actions_enabled"):
            self.set_tools_actions_enabled(True)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()
        if hasattr(self, "update_window_title"):
            self.update_window_title()
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(
                f"Loaded full transcript ({len(clips)} speaker turn(s)) into {STORY_BUILDER_NAME}.",
                4500,
            )
        self._schedule_new_story_builder_save_prompt(delay_ms=100)
        return True

    def on_assembly_project_loaded(self, project_path: Path) -> None:
        """Bind a loaded AssemblyProject into the Story Builder workspace and show it."""
        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            self.story_builder_workspace.set_project(
                self.assembly_project,
                base_dir=project_path.parent if project_path else None,
            )
        if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
            self.workspace_stack.setCurrentIndex(1)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()

    def _on_story_builder_modified(self, reason: str = "") -> None:
        """Sync duration and dirty/autosave state when the Story Builder workspace changes."""
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) != PROJECT_TYPE_ASSEMBLY:
            return
        if isinstance(getattr(self, "assembly_project", None), AssemblyProject):
            self.duration = self.assembly_project.total_duration()
        if getattr(self, "project_file", None):
            self.schedule_project_save()
        elif hasattr(self, "mark_project_dirty"):
            self.mark_project_dirty(reason=reason or None)
        else:
            self.project_dirty = True
            if hasattr(self, "_sync_view_menu_for_mode"):
                self._sync_view_menu_for_mode()
            if hasattr(self, "update_window_title"):
                self.update_window_title()

    def open_source_at_timestamp(self, target_path: str, start_seconds: float = 0.0) -> bool:
        """Open a clip's source project or audio file in a new window at the given timestamp."""
        return self.open_new_window(
            story_builder=False,
            open_file=str(target_path),
            seek_seconds=max(0.0, float(start_seconds or 0.0)),
        )

    def open_story_builder_side_by_side(self) -> bool:
        """Snap current window to the left half of its screen and open Story Builder on the right."""
        from PySide6.QtGui import QGuiApplication

        screen = self.screen() if hasattr(self, "screen") else None
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            return self.open_new_window(story_builder=True)

        from PySide6.QtCore import QRect, QTimer
        from assembly.preferences import load_story_builder_prefs, side_by_side_left_fraction
        from ui_window_helpers import fit_window_outer_frame_to_rect

        sb_prefs = load_story_builder_prefs(getattr(self, "settings_store", None))
        left_frac = side_by_side_left_fraction(sb_prefs.get("sb_side_by_side_ratio"))
        avail = screen.availableGeometry()
        left_w = max(320, int(round(avail.width() * left_frac)))
        right_w = max(320, avail.width() - left_w)
        left_rect = QRect(avail.x(), avail.y(), left_w, avail.height())
        fit_window_outer_frame_to_rect(self, left_rect, avail)
        QTimer.singleShot(0, lambda r=left_rect, a=avail: fit_window_outer_frame_to_rect(self, r, a))
        QTimer.singleShot(80, lambda r=left_rect, a=avail: fit_window_outer_frame_to_rect(self, r, a))
        return self.open_new_window(
            story_builder=True,
            window_geometry=(avail.x() + left_w, avail.y(), right_w, avail.height()),
        )

    def load_story_builder_handoff(self, handoff_path: str) -> bool:
        """Load an unsaved Story Builder project handed off from another window via a temp JSON file."""
        p = Path(str(handoff_path or ""))
        if not p.is_file():
            return False
        try:
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                asm_proj = AssemblyProject.from_dict(raw)
            except Exception as exc:
                if hasattr(self, "statusBar"):
                    self.statusBar().showMessage(f"Could not load {STORY_BUILDER_NAME} handoff: {exc}", 5000)
                return False

            self.project_file = None
            self.project_type = PROJECT_TYPE_ASSEMBLY
            self.assembly_project = asm_proj
            self.duration = asm_proj.total_duration()
            self.project_dirty = True

            if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
                self.story_builder_workspace.set_project(self.assembly_project, base_dir=None)
            if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
                self.workspace_stack.setCurrentIndex(1)
            if hasattr(self, "save_action"):
                self.save_action.setEnabled(True)
            if hasattr(self, "save_as_action"):
                self.save_as_action.setEnabled(True)
            if hasattr(self, "quick_save_button"):
                self.quick_save_button.setEnabled(True)
            if hasattr(self, "set_tools_actions_enabled"):
                self.set_tools_actions_enabled(True)
            if hasattr(self, "_sync_undo_redo_actions"):
                self._sync_undo_redo_actions()
            if hasattr(self, "_sync_view_menu_for_mode"):
                self._sync_view_menu_for_mode()
        finally:
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass
        if hasattr(self, "update_window_title"):
            self.update_window_title()
        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                if self.isMinimized():
                    self.showNormal()
                self.show()
                self.raise_()
                self.activateWindow()
            except Exception:
                pass
        if hasattr(self, "log_activity"):
            self.log_activity(
                f"[STORY BUILDER] Loaded full transcript handoff ({len(asm_proj.clips)} clip(s)).",
                mark_dirty=False,
            )
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(
                f"Loaded full transcript ({len(asm_proj.clips)} speaker turn(s)) into {STORY_BUILDER_NAME}.",
                5000,
            )
        self._schedule_new_story_builder_save_prompt(delay_ms=150)
        return True

    def open_new_window(
        self,
        story_builder: bool = False,
        open_file: Optional[str] = None,
        seek_seconds: Optional[float] = None,
        window_geometry: Optional[Tuple[int, int, int, int]] = None,
        story_builder_handoff: Optional[str] = None,
    ):
        """Launch a new independent application window in a separate process."""
        import sys
        from PySide6.QtCore import QProcess
        if getattr(sys, "frozen", False):
            program = sys.executable
            args = ["--new-window"]
        else:
            program = sys.executable
            entry_script = str(Path(__file__).resolve().parent / "RadioTVSegmenter.py")
            args = [entry_script, "--new-window"]
        if story_builder_handoff:
            args.extend(["--story-builder-handoff", str(story_builder_handoff)])
        elif story_builder:
            args.append("--new-story-builder")
        if seek_seconds is not None and float(seek_seconds) > 0.0:
            args.extend(["--seek", f"{float(seek_seconds):.3f}"])
        if window_geometry is not None and len(window_geometry) == 4:
            gx, gy, gw, gh = (int(v) for v in window_geometry)
            args.extend(["--window-geometry", f"{gx},{gy},{gw},{gh}"])
        if open_file:
            args.append(str(open_file))
        work_dir = str(Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent)
        started = False
        if sys.platform == "win32":
            from process_lifecycle import spawn_independent_process
            started = spawn_independent_process([program, *args], cwd=work_dir)
        if not started:
            res = QProcess.startDetached(program, args, work_dir)
            started = bool(res[0]) if isinstance(res, tuple) else bool(res)
        if not started and hasattr(self, "statusBar"):
            self.statusBar().showMessage("Could not launch a new window.")
        return started

    def project_audio_reference(self):
        if not self.audio_file:
            return None
        try:
            if self.project_file:
                return os.path.relpath(self.audio_file, self.project_file.parent)
        except ValueError:
            pass
        return str(self.audio_file)

    def project_original_audio_reference(self) -> Optional[str]:
        orig = getattr(self, "original_audio_file", None)
        if not orig:
            return None
        try:
            if getattr(self, "project_file", None):
                return os.path.relpath(str(orig), str(self.project_file.parent))
        except ValueError:
            pass
        return str(orig)

    def project_data(self) -> Dict[str, Any]:
        project_type = str(getattr(self, "project_type", PROJECT_TYPE_STANDARD) or PROJECT_TYPE_STANDARD).strip().lower()
        if project_type not in VALID_PROJECT_TYPES:
            project_type = PROJECT_TYPE_STANDARD

        orig_audio = getattr(self, "original_audio_file", None)
        payload: Dict[str, Any] = {
            "format": "Radio & TV Story Segmenter Project",
            "version": PROJECT_VERSION,
            "project_type": project_type,
            "audio_file": self.project_audio_reference(),
            "audio_file_abs": str(Path(self.audio_file).resolve()) if self.audio_file else None,
            "original_audio_file": self.project_original_audio_reference(),
            "original_audio_file_abs": str(Path(orig_audio).resolve()) if orig_audio else None,
            "duration": self.duration,
            "transcript": self.transcript,
            "transcript_notes": getattr(self, "transcript_notes", ""),
            "diarization": self.diarization,
            "speaker_names": self.speaker_names,
            "segment_speaker_overrides": self.segment_speaker_overrides,
            "translations": getattr(self, "translations", {}),
            "translation_display_mode": getattr(self, "translation_display_mode", "off"),
            "stories": [story.to_dict() for story in getattr(self, "stories", [])],
            "project_metadata": dict(getattr(self, "project_metadata", {}) or {}),
            "custom_speakers": list(getattr(self, "custom_speakers", []) or []),
            "plugins_data": getattr(self, "plugins_project_data", {}),
            "settings": {
                "auto_save_minutes": getattr(self, "auto_save_minutes", 5),
                "skip_seconds": getattr(self, "skip_seconds", 5),
                "whisper_model": getattr(self, "whisper_model", "small"),
                "translation_model_variant": getattr(self, "translation_model_variant", "tiny"),
                "silence_threshold": getattr(self, "silence_threshold", 3.0),
                "lead_in_padding": getattr(self, "lead_in_padding", 0.5),
                "expected_speakers": getattr(self, "expected_speakers", "auto"),
                "show_speaker_labels": getattr(self, "show_speaker_labels", True),
                "show_timestamps": getattr(self, "show_timestamps", True),
                "language": getattr(self, "language", "en"),
            },
            "processing_status": dict(getattr(self, "processing_status", {})),
            "session": {
                "position": getattr(self, "current_position", 0),
                "timeline_zoom": getattr(self.timeline, "zoom_level", 1.0) if hasattr(self, "timeline") else 1.0,
                "timeline_scroll_offset": getattr(self.timeline, "scroll_offset", 0.0) if hasattr(self, "timeline") else 0.0,
                "selected_story_indices": list(getattr(self, "current_selected_story_indices", [])),
                "video_preview_visible": bool(
                    getattr(self, "video_preview_dialog", None) and self.video_preview_dialog.isVisible()
                ),
            },
        }
        if project_type == PROJECT_TYPE_ASSEMBLY:
            asm_proj = getattr(self, "assembly_project", None)
            if not isinstance(asm_proj, AssemblyProject):
                asm_proj = AssemblyProject()
            base_dir = self.project_file.parent if getattr(self, "project_file", None) else None
            payload["assembly"] = asm_proj.to_dict(base_dir=base_dir)
            payload["duration"] = asm_proj.total_duration()
        return payload

    def _write_project_file(self, file_path: str):
        """Writes project state dictionary directly to disk."""
        destination = Path(file_path).expanduser().resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        prev_project_file = getattr(self, "project_file", None)

        media_mode = str(self.settings_store.value("media_ingest_mode", "") or "").strip().lower()
        legacy_copy = str(self.settings_store.value("copy_media_to_project_folder", "false")).lower() in {"1", "true", "yes"}
        if media_mode == MEDIA_INGEST_MODE_COPY:
            copy_media = True
        elif media_mode in (MEDIA_INGEST_MODE_REFERENCE, "link", MEDIA_INGEST_MODE_ASK):
            copy_media = False
        else:
            copy_media = legacy_copy

        if media_mode == MEDIA_INGEST_MODE_ASK and self.audio_file and Path(self.audio_file).exists():
            src_media = Path(self.audio_file).resolve()
            if src_media.parent != destination.parent and src_media.parent != (destination.parent / "Media"):
                if getattr(self, "batch_active", False):
                    copy_media = False
                else:
                    res = QMessageBox.question(
                        self,
                        "Copy Media to Project Folder?",
                        f"Would you like to copy the media file ('{src_media.name}') into the project bundle folder for portability?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
                        QMessageBox.StandardButton.Yes,
                    )
                    if res == QMessageBox.StandardButton.Cancel:
                        self.project_file = prev_project_file
                        return False
                    copy_media = (res == QMessageBox.StandardButton.Yes)

        prev_audio_file = self.audio_file
        self.project_file = destination

        if copy_media and self.audio_file and Path(self.audio_file).exists():
            src_media = Path(self.audio_file).resolve()
            media_subfolder = destination.parent / "Media"
            if media_subfolder.is_dir() or str(self.settings_store.value("create_project_subfolders", "true")).lower() in {"1", "true", "yes"}:
                media_subfolder.mkdir(parents=True, exist_ok=True)
                target_media = media_subfolder / src_media.name
            else:
                target_media = destination.parent / src_media.name

            if target_media.resolve() != src_media:
                try:
                    shutil.copy2(src_media, target_media)
                    self.audio_file = target_media
                    if hasattr(self, "log_activity"):
                        self.log_activity(f"[PROJECT] Copied media file to project folder: {target_media.name}", mark_dirty=False)
                except Exception as exc:
                    if hasattr(self, "log_activity"):
                        self.log_activity(f"[WARNING] Could not copy media to project folder: {exc}", mark_dirty=False)

        if self.audio_file and getattr(self, "timeline", None) and getattr(self.timeline, "waveform_peaks", None):
            try:
                write_waveform_peak_cache(
                    self.audio_file,
                    self.timeline.waveform_peaks,
                    project_file=destination,
                    levels=getattr(self.timeline, "waveform_levels", None),
                    skip_if_exists=True,
                )
            except Exception:
                pass

        try:
            data = self.project_data()
            errors = self.validate_project_data(data)
            if errors:
                raise ValueError("Validation failed: " + "; ".join(errors))

            write_rtvs_project_file(destination, data)
        except Exception:
            self.project_file = prev_project_file
            self.audio_file = prev_audio_file
            raise
        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            self.story_builder_workspace.set_project_base_dir(destination.parent)
        self.project_dirty = False
        self._remember_saved_project(str(destination))
        if hasattr(self, "update_window_title"):
            self.update_window_title()

    def prepare_export_directories(self, target_base_dir=None, default_name=None, prompt_user=True):
        """Resolves project export subfolders (Transcripts, Media)."""
        create_bundle = str(self.settings_store.value("create_project_subfolders", "true")).lower() in {"1", "true", "yes"}

        if target_base_dir is None and self.project_file:
            active_parent = self.project_file.parent
            has_transcripts = (active_parent / "Transcripts").is_dir()
            has_media = (active_parent / "Media").is_dir()

            if has_transcripts or has_media or active_parent.name == self.project_file.stem:
                transcripts_dir = active_parent / "Transcripts"
                media_dir = active_parent / "Media"
                transcripts_dir.mkdir(parents=True, exist_ok=True)
                media_dir.mkdir(parents=True, exist_ok=True)
                return active_parent, transcripts_dir, media_dir, self.project_file.stem

        if target_base_dir is None:
            target_base_dir = self.get_default_save_directory()

        fallback_name = safe_filename(
            default_name 
            or (self.project_file.stem if self.project_file else None)
            or (self.audio_file.stem if self.audio_file else "export")
        )

        folder_name = fallback_name
        base_path = Path(target_base_dir)

        if (base_path / "Transcripts").is_dir() or (base_path / "Media").is_dir() or base_path.name == fallback_name:
            project_dir = base_path
            transcripts_dir = project_dir / "Transcripts"
            media_dir = project_dir / "Media"
            transcripts_dir.mkdir(parents=True, exist_ok=True)
            media_dir.mkdir(parents=True, exist_ok=True)
            return project_dir, transcripts_dir, media_dir, base_path.name

        if prompt_user and create_bundle:
            dialog_name, ok = QInputDialog.getText(
                self,
                "Project Folder Name",
                "Enter folder name for project and export subfolders:",
                QLineEdit.EchoMode.Normal,
                fallback_name,
            )
            if not ok:
                return None, None, None, None
            folder_name = safe_filename(dialog_name.strip()) or fallback_name

        if create_bundle:
            project_dir = base_path / folder_name
            transcripts_dir = project_dir / "Transcripts"
            media_dir = project_dir / "Media"
        else:
            project_dir = base_path
            transcripts_dir = base_path
            media_dir = base_path

        project_dir.mkdir(parents=True, exist_ok=True)
        transcripts_dir.mkdir(parents=True, exist_ok=True)
        media_dir.mkdir(parents=True, exist_ok=True)

        return project_dir, transcripts_dir, media_dir, folder_name

    def get_default_save_directory(self) -> str:
        """Returns target base directory based on preferences and loaded media."""
        save_with_media = (
            str(self.settings_store.value("save_project_with_media", "false")).lower() in {"1", "true", "yes"}
        )
        if save_with_media and self.audio_file:
            media_path = Path(self.audio_file)
            if media_path.exists():
                return str(media_path.parent)

        if getattr(self, "default_project_directory", ""):
            return str(self.default_project_directory)

        return str(Path.home())

    def validate_project_data(self, data: Dict[str, Any]) -> List[str]:
        """Return a list of structural project-data problems before saving."""
        errors = []
        if data.get("format") != "Radio & TV Story Segmenter Project":
            errors.append("Invalid project format.")
        project_type = str(data.get("project_type") or PROJECT_TYPE_STANDARD).strip().lower()
        if project_type not in VALID_PROJECT_TYPES:
            errors.append(f"Unsupported project type: {project_type}")
        elif project_type == PROJECT_TYPE_ASSEMBLY:
            errors.extend(validate_assembly_payload(data.get("assembly")))
        duration = data.get("duration", 0)
        try:
            if float(duration) < 0:
                errors.append("Media duration cannot be negative.")
        except (TypeError, ValueError):
            errors.append("Media duration is not numeric.")

        transcript = data.get("transcript")
        if transcript is not None:
            if isinstance(transcript, list):
                transcript = {"segments": transcript}
                data["transcript"] = transcript
            elif not isinstance(transcript, dict):
                transcript = {"segments": []}
                data["transcript"] = transcript

            segments = transcript.get("segments")
            if not isinstance(segments, list):
                transcript["segments"] = []
                data["transcript"] = transcript
                segments = []

            if not isinstance(segments, list):
                errors.append("Transcript segments are missing or invalid.")
            else:
                for i, seg in enumerate(segments):
                    if not isinstance(seg, dict):
                        errors.append(f"Transcript segment {i + 1} is invalid.")
                        continue
                    try:
                        if float(seg.get("start", 0)) > float(seg.get("end", 0)):
                            errors.append(f"Transcript segment {i + 1} has an invalid time range.")
                    except (TypeError, ValueError):
                        errors.append(f"Transcript segment {i + 1} has invalid timestamps.")

        stories = data.get("stories", [])
        if not isinstance(stories, list):
            errors.append("Stories data is not a list.")
        else:
            for i, story in enumerate(stories):
                try:
                    start = float(story.get("start", 0))
                    end = float(story.get("end", 0))
                    if start < 0 or end < start:
                        errors.append(f"Story {i + 1} has an invalid time range.")
                except (AttributeError, TypeError, ValueError):
                    errors.append(f"Story {i + 1} is invalid.")
        return errors

    def save_project_as(
        self,
        *,
        dialog_title: str = "Save Project As",
        prefer_unique_name: bool = False,
    ) -> bool:
        is_assembly = getattr(self, "project_type", PROJECT_TYPE_STANDARD) == PROJECT_TYPE_ASSEMBLY
        if not is_assembly and not self.audio_file and not self.transcript:
            return False

        # Determine starting folder & default filename (avoid defaulting inside the hidden AppData remote cache)
        from remote_media_cache import is_path_inside_cache

        suggested_stem = ""
        if isinstance(getattr(self, "project_metadata", None), dict):
            suggested_stem = str(self.project_metadata.get("suggested_project_stem") or "").strip()

        if is_assembly and not self.project_file:
            from assembly.preferences import load_story_builder_prefs, resolve_story_builder_default_save_path

            sb_suffix = load_story_builder_prefs(getattr(self, "settings_store", None)).get("sb_filename_suffix", "_edit")
            asm_proj = getattr(self, "assembly_project", None)
            initial_path = str(
                resolve_story_builder_default_save_path(
                    asm_proj,
                    default_dir=self.get_default_save_directory(),
                    sb_suffix=sb_suffix,
                    suggested_stem=suggested_stem,
                    audio_file=getattr(self, "audio_file", None),
                    prefer_unique_name=bool(prefer_unique_name),
                    is_cache_path_fn=is_path_inside_cache,
                )
            )
        else:
            if self.project_file and self.project_file.parent.exists():
                default_dir = str(self.project_file.parent)
            elif self.audio_file and Path(self.audio_file).parent.exists() and not is_path_inside_cache(self.audio_file):
                default_dir = str(Path(self.audio_file).parent)
            else:
                default_dir = self.get_default_save_directory()

            if self.project_file:
                default_name = self.project_file.name
                if not default_name.lower().endswith(".rtvs"):
                    default_name = f"{self.project_file.stem}.rtvs"
            elif suggested_stem:
                default_name = f"{safe_filename(suggested_stem)}.rtvs"
            elif self.audio_file:
                default_name = f"{safe_filename(Path(self.audio_file).stem)}.rtvs"
            else:
                default_name = "project.rtvs"

            initial_path = str(Path(default_dir) / default_name)

        filename, _ = QFileDialog.getSaveFileName(
            self,
            str(dialog_title or "Save Project As"),
            initial_path,
            "Radio & TV Story Segmenter Project (*.rtvs);;All Files (*)",
        )
        if not filename:
            return False

        target_path = Path(filename).expanduser().resolve()
        if target_path.suffix.lower() != ".rtvs":
            target_path = target_path.with_suffix(".rtvs")

        create_bundle = str(self.settings_store.value("create_project_subfolders", "true")).lower() in {"1", "true", "yes"}
        if create_bundle:
            (target_path.parent / "Transcripts").mkdir(parents=True, exist_ok=True)
            (target_path.parent / "Media").mkdir(parents=True, exist_ok=True)

        target_path.parent.mkdir(parents=True, exist_ok=True)
        prev_project_file = getattr(self, "project_file", None)
        self.project_file = target_path
        saved = bool(self.save_project(force=True))
        if saved and is_assembly:
            ws = getattr(self, "story_builder_workspace", None)
            if ws is not None:
                ws._project_base_dir = target_path.parent
        elif not saved:
            self.project_file = prev_project_file
        return saved

    def schedule_project_save(self, delay_ms: int = 1500):
        """Schedule a coalesced disk save after interactive micro-edits without prompting on unsaved projects."""
        if hasattr(self, "mark_project_dirty"):
            self.mark_project_dirty(reason=None)
        else:
            self.project_dirty = True
            if hasattr(self, "_sync_view_menu_for_mode"):
                self._sync_view_menu_for_mode()
            if hasattr(self, "update_window_title"):
                self.update_window_title()
        if not getattr(self, "project_file", None):
            return
        self._debounced_save_pending = True
        timer = getattr(self, "_debounced_save_timer", None)
        if timer is None:
            try:
                timer = QTimer(self)
            except TypeError:
                timer = QTimer()
            timer.setSingleShot(True)
            timer.timeout.connect(self._run_debounced_save)
            self._debounced_save_timer = timer
        timer.start(max(50, int(delay_ms)))

    def _run_debounced_save(self):
        if not getattr(self, "_debounced_save_pending", False):
            return
        self._debounced_save_pending = False
        if getattr(self, "_is_closing", False) or not getattr(self, "project_file", None):
            return
        self.save_project(force=False)

    def cancel_pending_project_save(self):
        """Cancel any queued debounced save timer without writing to disk."""
        timer = getattr(self, "_debounced_save_timer", None)
        if timer is not None and timer.isActive():
            timer.stop()
        self._debounced_save_pending = False

    def _wait_for_bg_project_save(self, timeout_sec: float = 10.0) -> None:
        """Wait for any in-flight background debounced save thread to finish before synchronous I/O or exit."""
        t = getattr(self, "_bg_save_thread", None)
        joined_cleanly = True
        if t is not None and t.is_alive():
            try:
                t.join(timeout=timeout_sec)
            except Exception:
                pass
            joined_cleanly = not t.is_alive()
        if joined_cleanly:
            self._bg_save_thread = None
            # The worker's QTimer.singleShot(0, _on_bg_project_save_done) is still queued on the
            # event loop until we return; clear save_in_progress and bump _bg_save_gen now so a
            # synchronous Ctrl+S / exit flush isn't dropped and the stale callback becomes a no-op.
            self.save_in_progress = False
            self._bg_save_gen = int(getattr(self, "_bg_save_gen", 0)) + 1

    def flush_pending_project_save(self) -> bool:
        """Immediately execute any pending debounced project save."""
        timer = getattr(self, "_debounced_save_timer", None)
        if timer is not None and timer.isActive():
            timer.stop()
        if hasattr(self, "_wait_for_bg_project_save"):
            self._wait_for_bg_project_save()
        if getattr(self, "_debounced_save_pending", False):
            self._debounced_save_pending = False
            if getattr(self, "project_file", None):
                return bool(self.save_project(force=True, prompt_ingest=False))
        return True

    def _on_bg_project_save_done(
        self,
        proj_file: Path,
        backup_name: Optional[str],
        proj_key: Optional[str],
        backup_ts: float,
        err_msg: Optional[str],
        save_gen: Optional[int] = None,
    ) -> None:
        """Finalize UI state on the GUI thread after a background debounced save completes."""
        if save_gen is not None and save_gen != getattr(self, "_bg_save_gen", save_gen):
            return
        self.save_in_progress = False
        self._bg_save_thread = None
        if getattr(self, "_is_closing", False):
            return
        if err_msg:
            if hasattr(self, "log_activity"):
                self.log_activity(f"[ERROR] Project save failed: {err_msg}", mark_dirty=False)
            return
        if backup_name and proj_key:
            self._last_backup_project_key = proj_key
            self._last_backup_monotonic = backup_ts
            if hasattr(self, "log_activity"):
                self.log_activity(f"[PROJECT] Previous project saved as recovery backup: {backup_name}", mark_dirty=False)
        if not getattr(self, "_debounced_save_pending", False):
            self.project_dirty = False
        self._remember_saved_project(str(proj_file))
        if hasattr(self, "_sync_view_menu_for_mode"):
            self._sync_view_menu_for_mode()
        if hasattr(self, "update_window_title"):
            self.update_window_title()
        saved_time = QTime.currentTime().toString("hh:mm:ss A")
        if hasattr(self, "save_state_label"):
            self.save_state_label.setText(f"✓ Saved {saved_time}")
        if getattr(self, "audio_file", None) and proj_file:
            try:
                from remote_media_cache import RemoteMediaCacheManager, is_path_inside_cache
                if is_path_inside_cache(self.audio_file):
                    RemoteMediaCacheManager().link_project(self.audio_file, proj_file)
            except Exception:
                pass
        if hasattr(self, "statusBar") and callable(self.statusBar) and self.statusBar():
            self.statusBar().showMessage(f"Project saved: {proj_file.name}")
        if getattr(self, "_debounced_save_pending", False):
            self.schedule_project_save(delay_ms=400)

    def save_project(self, force=True, *, prompt_ingest=None):
        if getattr(self, "save_in_progress", False):
            if force:
                self._wait_for_bg_project_save()
                if getattr(self, "save_in_progress", False):
                    return False
            else:
                self._debounced_save_pending = True
                return False
        self.cancel_pending_project_save()
        is_assembly = getattr(self, "project_type", PROJECT_TYPE_STANDARD) == PROJECT_TYPE_ASSEMBLY
        if not is_assembly and not self.audio_file and not self.transcript:
            return False
        if not self.project_file:
            if getattr(self, "batch_active", False):
                if hasattr(self, "_batch_save_project_file"):
                    self._batch_save_project_file()
                    return True
                return False
            return self.save_project_as()
        if not force and not getattr(self, "project_dirty", False):
            return True

        self.save_in_progress = True
        temp_file = self.project_file.with_name(self.project_file.name + ".tmp")
        backup_file = self.project_file.with_name(self.project_file.name + ".backup")
        try:
            self.project_file.parent.mkdir(parents=True, exist_ok=True)

            ingest_mode = str(self.settings_store.value("media_ingest_mode", "") or "").strip().lower()
            copy_media = str(self.settings_store.value("copy_media_to_project_folder", "false")).lower() in {"1", "true", "yes"}
            if ingest_mode == MEDIA_INGEST_MODE_COPY:
                copy_media = True
            elif ingest_mode in (MEDIA_INGEST_MODE_REFERENCE, "link", MEDIA_INGEST_MODE_ASK):
                copy_media = False
            should_prompt_ingest = bool(force) if prompt_ingest is None else bool(prompt_ingest)
            if self.audio_file and Path(self.audio_file).exists() and (
                copy_media or (ingest_mode == MEDIA_INGEST_MODE_ASK and should_prompt_ingest and not getattr(self, "batch_active", False))
            ):
                src_media = Path(self.audio_file).resolve()
                media_subfolder = self.project_file.parent / "Media"
                if media_subfolder.is_dir() or str(self.settings_store.value("create_project_subfolders", "true")).lower() in {"1", "true", "yes"}:
                    target_media = media_subfolder / src_media.name
                    needs_subfolder = True
                else:
                    target_media = self.project_file.parent / src_media.name
                    needs_subfolder = False

                already_in_project = (
                    src_media.parent == self.project_file.parent.resolve()
                    or src_media.parent == media_subfolder.resolve()
                )
                if target_media.resolve() != src_media:
                    should_copy = copy_media
                    if not should_copy and ingest_mode == MEDIA_INGEST_MODE_ASK and not already_in_project:
                        prompt_key = (str(self.project_file.resolve()), str(src_media))
                        prompted = getattr(self, "_media_ingest_prompted_keys", None)
                        if prompted is None:
                            prompted = set()
                            self._media_ingest_prompted_keys = prompted
                        if prompt_key not in prompted:
                            prompted.add(prompt_key)
                            ans = QMessageBox.question(
                                self,
                                "Copy Media to Project Folder?",
                                f"Copy '{src_media.name}' into this project folder?\n\n"
                                "• Yes: Copy media into the project folder for portability.\n"
                                "• No: Keep linking to the original media file in place.",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No,
                            )
                            should_copy = ans == QMessageBox.StandardButton.Yes
                    if should_copy:
                        try:
                            if needs_subfolder:
                                media_subfolder.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src_media, target_media)
                            self.audio_file = target_media
                            if hasattr(self, "log_activity"):
                                self.log_activity(f"[PROJECT] Copied media file to project folder: {target_media.name}", mark_dirty=False)
                        except Exception as exc:
                            if hasattr(self, "log_activity"):
                                self.log_activity(f"[WARNING] Could not copy media to project folder: {exc}", mark_dirty=False)

            if self.audio_file and getattr(self, "timeline", None) and getattr(self.timeline, "waveform_peaks", None):
                try:
                    write_waveform_peak_cache(
                        self.audio_file,
                        self.timeline.waveform_peaks,
                        project_file=self.project_file,
                        levels=getattr(self.timeline, "waveform_levels", None),
                        skip_if_exists=True,
                    )
                except Exception:
                    pass

            data = self.project_data()
            errors = self.validate_project_data(data)
            if errors:
                message = "Project validation failed:\n\n" + "\n".join(f"• {item}" for item in errors)
                if hasattr(self, "log_activity"):
                    self.log_activity(f"[ERROR] Project validation failed: {'; '.join(errors)}", mark_dirty=False)
                if not getattr(self, "batch_active", False):
                    QMessageBox.critical(self, "Project Validation Error", message)
                return False

            need_backup = False
            proj_key = None
            now_mono = time.monotonic()
            if self.project_file.exists():
                proj_key = str(self.project_file.resolve())
                last_key = getattr(self, "_last_backup_project_key", None)
                last_ts = float(getattr(self, "_last_backup_monotonic", 0.0) or 0.0)
                min_interval = float(
                    getattr(self, "recovery_backup_min_interval_sec", RECOVERY_BACKUP_MIN_INTERVAL_SEC)
                )
                need_backup = (not backup_file.exists()) or (proj_key != last_key) or ((now_mono - last_ts) >= min_interval)

            # For debounced auto-saves (force=False), run JSON serialization + disk/NAS backup off the GUI thread
            if (
                not force
                and not os.environ.get("RTVS_TEST_MODE")
                and not getattr(self, "batch_active", False)
                and QCoreApplication.instance() is not None
            ):
                import threading

                proj_file_snap = Path(self.project_file)
                backup_file_snap = Path(backup_file)
                raw_json_snap = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
                do_backup = bool(need_backup)
                bk_key = proj_key
                bk_ts = now_mono
                save_gen = int(getattr(self, "_bg_save_gen", 0)) + 1
                self._bg_save_gen = save_gen

                def _bg_save_worker() -> None:
                    err_s: Optional[str] = None
                    wrote_bk_name: Optional[str] = None
                    try:
                        if do_backup and proj_file_snap.exists():
                            bk_tmp = backup_file_snap.with_name(backup_file_snap.name + ".tmp")
                            try:
                                shutil.copy2(proj_file_snap, bk_tmp)
                                safe_replace(bk_tmp, backup_file_snap)
                                wrote_bk_name = backup_file_snap.name
                            finally:
                                bk_tmp.unlink(missing_ok=True)
                        write_rtvs_project_file(proj_file_snap, json.loads(raw_json_snap))
                        try:
                            proj_file_snap.with_suffix(proj_file_snap.suffix + ".autosave").unlink(missing_ok=True)
                        except Exception:
                            pass
                    except Exception as bg_exc:
                        err_s = str(bg_exc)
                    try:
                        QTimer.singleShot(
                            0,
                            self,
                            lambda: self._on_bg_project_save_done(
                                proj_file_snap, wrote_bk_name, bk_key, bk_ts, err_s, save_gen
                            ),
                        )
                    except Exception:
                        if getattr(self, "_bg_save_gen", save_gen) == save_gen:
                            self.save_in_progress = False

                t_save = threading.Thread(target=_bg_save_worker, name="rtvs_bg_project_save", daemon=True)
                self._bg_save_thread = t_save
                t_save.start()
                return True

            if need_backup:
                backup_tmp = backup_file.with_name(backup_file.name + ".tmp")
                try:
                    shutil.copy2(self.project_file, backup_tmp)
                    safe_replace(backup_tmp, backup_file)
                finally:
                    backup_tmp.unlink(missing_ok=True)
                self._last_backup_project_key = proj_key
                self._last_backup_monotonic = now_mono
                if hasattr(self, "log_activity"):
                    self.log_activity(f"[PROJECT] Previous project saved as recovery backup: {backup_file.name}", mark_dirty=False)

            write_rtvs_project_file(self.project_file, data)
            try:
                self.project_file.with_suffix(self.project_file.suffix + ".autosave").unlink(missing_ok=True)
            except Exception:
                pass
            self.project_dirty = False
            self._remember_saved_project(str(self.project_file))
            if hasattr(self, "_sync_view_menu_for_mode"):
                self._sync_view_menu_for_mode()
            if hasattr(self, "update_window_title"):
                self.update_window_title()
            saved_time = QTime.currentTime().toString("hh:mm:ss A")
            if hasattr(self, "save_state_label"):
                self.save_state_label.setText(f"✓ Saved {saved_time}")
            if self.audio_file and self.project_file:
                try:
                    from remote_media_cache import RemoteMediaCacheManager, is_path_inside_cache
                    if is_path_inside_cache(self.audio_file):
                        RemoteMediaCacheManager().link_project(self.audio_file, self.project_file)
                except Exception:
                    pass
            self.statusBar().showMessage(f"Project saved: {self.project_file.name}")
            return True
        except Exception as exc:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                pass
            if hasattr(self, "log_activity"):
                self.log_activity(f"[ERROR] Project save failed: {exc}", mark_dirty=False)
            if not getattr(self, "batch_active", False):
                QMessageBox.critical(self, "Save Error", str(exc))
            return False
        finally:
            if getattr(self, "_bg_save_thread", None) is None or not self._bg_save_thread.is_alive():
                self.save_in_progress = False

    def open_backup_restore_dialog(self):
        """Opens the unified Backup & Restore Center dialog."""
        try:
            from backup_manager import BackupRestoreDialog
            dlg = BackupRestoreDialog(parent=self)
            dlg.exec()
        except Exception as exc:
            QMessageBox.critical(self, "Backup & Restore Error", f"Could not open Backup & Restore Center: {exc}")

    def load_project_file(self, filename, prompt=True, preserve_media=False, preloaded_data=None):
        project_path = Path(filename).expanduser().resolve()
        if not project_path.exists():
            QMessageBox.critical(self, "Error", f"Project file not found: {filename}")
            return False

        is_empty = self.is_project_empty() if hasattr(self, "is_project_empty") else (
            not getattr(self, "audio_file", None) and not getattr(self, "project_file", None)
        )
        if not preserve_media and prompt and getattr(self, "_debounced_save_pending", False) and getattr(self, "project_file", None):
            self.flush_pending_project_save()
        if not preserve_media and prompt and getattr(self, "project_dirty", False) and not is_empty:
            answer = QMessageBox.question(
                self,
                "Open Project",
                "You have unsaved changes in the current project. Would you like to save before opening another project?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return False
            if answer == QMessageBox.StandardButton.Save:
                if not self.save_project(force=True):
                    return False
            self.project_dirty = False

        try:
            data = preloaded_data if isinstance(preloaded_data, dict) else read_rtvs_project_file(project_path)
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Could not read project file: {exc}")
            return False

        errors = self.validate_project_data(data)
        if errors:
            message = "Project file validation failed:\n\n" + "\n".join(f"• {item}" for item in errors)
            QMessageBox.critical(self, "Invalid Project", message)
            return False

        project_type = str(data.get("project_type") or PROJECT_TYPE_STANDARD).strip().lower()
        if project_type == PROJECT_TYPE_ASSEMBLY:
            if not preserve_media:
                if not self.close_project(prompt=False):
                    return False
            self.project_type = PROJECT_TYPE_ASSEMBLY
            self.project_file = project_path
            self._last_backup_project_key = None
            self._last_backup_monotonic = 0.0
            self.assembly_project = AssemblyProject.from_dict(data.get("assembly") or {})
            self.duration = self.assembly_project.total_duration()
            self.project_metadata = ProjectMetadataDict(
                data.get("project_metadata", {}) if isinstance(data.get("project_metadata"), dict) else {}
            )
            self.plugins_project_data = data.get("plugins_data", {})
            if hasattr(self, "save_action"):
                self.save_action.setEnabled(True)
            if hasattr(self, "save_as_action"):
                self.save_as_action.setEnabled(True)
            if hasattr(self, "quick_save_button"):
                self.quick_save_button.setEnabled(True)
            if hasattr(self, "set_tools_actions_enabled"):
                self.set_tools_actions_enabled(True)
            self.project_dirty = False
            if hasattr(self, "on_assembly_project_loaded"):
                self.on_assembly_project_loaded(project_path)
            if hasattr(self, "_sync_view_menu_for_mode"):
                self._sync_view_menu_for_mode()
            if hasattr(self, "update_window_title"):
                self.update_window_title()
            self._remember_saved_project(str(project_path))
            missing = self.assembly_project.find_missing_media(base_dir=project_path.parent)
            if missing:
                self.statusBar().showMessage(
                    f"{STORY_BUILDER_NAME} project loaded ({len(missing)} missing source file(s) need relinking): {project_path.name}"
                )
            else:
                self.statusBar().showMessage(f"{STORY_BUILDER_NAME} project loaded: {project_path.name}")
            return True

        ref = data.get("audio_file")
        resolved_audio = None
        if hasattr(self, "resolve_project_media"):
            resolved_audio = self.resolve_project_media(project_path, ref, data.get("audio_file_abs"))
        elif ref:
            direct_candidate = (project_path.parent / ref).resolve()
            if direct_candidate.exists():
                resolved_audio = direct_candidate
            else:
                abs_candidate = Path(ref).resolve()
                if abs_candidate.exists():
                    resolved_audio = abs_candidate

        if not preserve_media:
            if not self.close_project(prompt=False):
                return False

        self.project_type = PROJECT_TYPE_STANDARD
        self.assembly_project = None
        if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
            try:
                self.story_builder_workspace.cleanup()
            except Exception:
                pass
        if hasattr(self, "workspace_stack") and self.workspace_stack is not None:
            self.workspace_stack.setCurrentIndex(0)
        if hasattr(self, "_sync_undo_redo_actions"):
            self._sync_undo_redo_actions()

        if not preserve_media:
            if resolved_audio and resolved_audio.exists():
                self.audio_file = resolved_audio
                self.current_media_is_video = str(resolved_audio.suffix).lower() in {".mp4", ".mov", ".mkv", ".webm", ".avi"}
                self.player.setSource(QUrl.fromLocalFile(str(self.audio_file)))
                self.timeline.set_audio_filename(self.audio_file.name)
                if hasattr(self, "update_video_preview_state"):
                    self.update_video_preview_state()
        elif hasattr(self, "transcript_search_input") and self.transcript_search_input:
            self.transcript_search_input.clear()

        self.project_file = project_path
        orig_ref = data.get("original_audio_file")
        orig_abs = data.get("original_audio_file_abs")
        if orig_ref or orig_abs:
            resolved_orig = None
            if hasattr(self, "resolve_project_media"):
                resolved_orig = self.resolve_project_media(project_path, orig_ref, orig_abs)
            else:
                for cand in (orig_ref, orig_abs):
                    if not cand:
                        continue
                    p_cand = Path(cand)
                    if not p_cand.is_absolute():
                        p_cand = (project_path.parent / p_cand).resolve()
                    if p_cand.exists():
                        resolved_orig = p_cand
                        break
            self.original_audio_file = resolved_orig or (Path(orig_abs) if orig_abs else (Path(orig_ref) if orig_ref else None))
        else:
            self.original_audio_file = None
        self._last_backup_project_key = None
        self._last_backup_monotonic = 0.0
        self.duration = float(data.get("duration", 0.0) or 0.0)
        self.transcript = data.get("transcript")
        self.transcript_notes = data.get("transcript_notes", "")
        self.diarization = data.get("diarization")
        raw_spk_names = data.get("speaker_names")
        self.speaker_names = {k: str(v) for k, v in (raw_spk_names if isinstance(raw_spk_names, dict) else {}).items()}
        raw_seg_overrides = data.get("segment_speaker_overrides")
        parsed_seg_overrides = {}
        if isinstance(raw_seg_overrides, dict):
            for k, v in raw_seg_overrides.items():
                try:
                    parsed_seg_overrides[int(k)] = str(v)
                except (TypeError, ValueError):
                    continue
        self.segment_speaker_overrides = parsed_seg_overrides
        raw_translations = data.get("translations")
        self.translations = raw_translations if isinstance(raw_translations, dict) else {}
        default_lang_mode = self.source_language_code() if hasattr(self, "source_language_code") else "en"
        loaded_mode = str(data.get("translation_display_mode") or "").strip().lower()
        self.translation_display_mode = loaded_mode if loaded_mode and loaded_mode != "off" else default_lang_mode
        raw_proc_status = data.get("processing_status")
        if isinstance(raw_proc_status, dict) and hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
            self.processing_status.update(raw_proc_status)
        self.stories = []
        for s in (data.get("stories") or []):
            try:
                self.stories.append(Story.from_dict(s))
            except Exception:
                pass

        self.project_metadata = ProjectMetadataDict(data.get("project_metadata", {}) if isinstance(data.get("project_metadata"), dict) else {})
        self.custom_speakers = [str(s).strip() for s in data.get("custom_speakers", []) if str(s).strip()]
        self.plugins_project_data = data.get("plugins_data", {})

        # If media file was cleared/moved, try resolving via Managed Remote Media Cache key first
        remote_src = self.project_metadata.get("remote_media_source") if isinstance(self.project_metadata, dict) else None
        if not preserve_media and not self.audio_file and isinstance(remote_src, dict) and remote_src.get("cache_key"):
            try:
                from remote_media_cache import RemoteMediaCacheManager
                cached_hit = RemoteMediaCacheManager().get_existing_cached_file(str(remote_src["cache_key"]), touch=True)
                if cached_hit and cached_hit.exists():
                    self.audio_file = cached_hit
                    self.current_media_is_video = cached_hit.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm", ".avi"}
                    self.player.setSource(QUrl.fromLocalFile(str(self.audio_file)))
                    self.timeline.set_audio_filename(self.audio_file.name)
                    if hasattr(self, "update_video_preview_state"):
                        self.update_video_preview_state()
            except Exception:
                pass

        if hasattr(self, "redownload_remote_media_action"):
            self.redownload_remote_media_action.setEnabled(bool(isinstance(remote_src, dict) and remote_src.get("provider")))

        self.timeline.set_duration(self.duration)
        self.timeline.set_stories(self.stories)
        self.refresh_story_list()
        if hasattr(self, "comments_panel") and hasattr(self.comments_panel, "set_comments"):
            try:
                segs_for_comments = self.transcript.get("segments", []) if isinstance(self.transcript, dict) else []
                self.comments_panel.set_comments(segs_for_comments)
            except Exception:
                pass
        if hasattr(self, "update_translation_language_selector"):
            self.update_translation_language_selector()
        if hasattr(self, "render_transcript"):
            self.render_transcript()

        raw_session = data.get("session")
        session = raw_session if isinstance(raw_session, dict) else {}
        pos = float(session.get("position", 0.0) or 0.0)
        self.current_position = max(0.0, min(self.duration, pos))
        self.timeline.set_position(self.current_position)
        if hasattr(self, "time_label") and self.time_label is not None:
            try:
                self.time_label.setText(f"{format_time(self.current_position)} / {format_time(self.duration)}")
            except Exception:
                pass
        raw_sel_stories = session.get("selected_story_indices")
        if isinstance(raw_sel_stories, list):
            valid_sel = sorted({int(i) for i in raw_sel_stories if isinstance(i, int) and 0 <= i < len(self.stories)})
            if valid_sel:
                if hasattr(self, "apply_story_selection_indices"):
                    self.apply_story_selection_indices(list(valid_sel), seek=False)
                else:
                    self.current_selected_story_indices = list(valid_sel)
                self.timeline.set_stories(self.stories, self.current_selected_story_indices)
        if hasattr(self.timeline, "set_zoom"):
            self.timeline.set_zoom(float(session.get("timeline_zoom", 1.0) or 1.0))
        if hasattr(self.timeline, "scroll_offset"):
            self.timeline.scroll_offset = float(session.get("timeline_scroll_offset", 0.0) or 0.0)
            if hasattr(self.timeline, "update"):
                self.timeline.update()

        if self.audio_file and hasattr(self, "load_waveform_async"):
            self.load_waveform_async()
        if self.audio_file and getattr(self, "current_media_is_video", False) and hasattr(self, "start_video_thumbnail_generation"):
            self.start_video_thumbnail_generation()

        if hasattr(self, "save_action"):
            self.save_action.setEnabled(True)
        if hasattr(self, "save_as_action"):
            self.save_as_action.setEnabled(True)
        if hasattr(self, "quick_save_button"):
            self.quick_save_button.setEnabled(True)
        if hasattr(self, "set_tools_actions_enabled"):
            self.set_tools_actions_enabled(True)
        if hasattr(self, "update_processing_menu_status"):
            self.update_processing_menu_status()

        self.project_dirty = False
        if hasattr(self, "update_window_title"):
            self.update_window_title()
        self._remember_saved_project(str(project_path))
        if not self.audio_file and isinstance(remote_src, dict) and remote_src.get("provider"):
            self.statusBar().showMessage(
                f"Project loaded (cached media cleared — use File > Open Remote Episode > Re-download Archived Source Media): {project_path.name}"
            )
            if not os.environ.get("RTVS_TEST_MODE"):
                try:
                    from remote_media_cache_dialog import prompt_redownload_missing_remote_media
                    prompt_redownload_missing_remote_media(self, remote_src, parent=self)
                except Exception:
                    pass
        else:
            self.statusBar().showMessage(f"Project loaded: {project_path.name}")
        return True

    def load_project(self, filename=None):
        if not filename:
            filename, _ = QFileDialog.getOpenFileName(
                self, "Load Project", self._dialog_directory(),
                "RadioTV Story Segmenter Projects (*.rtvs);;Legacy Projects (*.json);;All Files (*.*)",
            )
        if filename:
            try:
                directory = str(Path(filename).resolve().parent)
                self.settings_store.setValue("last_open_directory", directory)
                self.settings_store.sync()
            except Exception:
                pass
            return self.load_project_file(filename, prompt=True, preserve_media=False)
        return False

    def open_purge_project_data_dialog(self):
        """Open the modal dialog allowing users to selectively wipe project data."""
        is_es = (getattr(self, "language", "en") == "es")
        dialog = ProjectDataPurgeDialog(self, is_es=is_es)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            options = dialog.get_purge_options()
            self.purge_project_data(
                purge_transcript=options.get("transcript", False),
                purge_translations=options.get("translations", False),
                purge_speakers=options.get("speakers", False),
                purge_stories=options.get("stories", False),
                purge_media=options.get("media", False),
            )

    def purge_project_data(
        self,
        purge_transcript: bool = False,
        purge_translations: bool = False,
        purge_speakers: bool = False,
        purge_stories: bool = False,
        purge_media: bool = False,
    ) -> bool:
        """Selectively wipe project components while preserving user undo history."""
        if not any([purge_transcript, purge_translations, purge_speakers, purge_stories, purge_media]):
            return False

        is_es = (getattr(self, "language", "en") == "es")

        # 1. Capture snapshot for Undo (Ctrl+Z)
        before_state = None
        if hasattr(self, "_capture_project_state"):
            before_state = self._capture_project_state()

        purged_items = []

        if purge_transcript:
            self.transcript = None
            self.transcript_notes = ""
            if hasattr(self, "transcription_result_received"):
                self.transcription_result_received = False
            if hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
                self.processing_status["transcription"] = False
            if hasattr(self, "transcript_view") and self.transcript_view:
                self.transcript_view.clear()
                self.transcript_view.set_char_timestamp_map([])
            if hasattr(self, "comments_panel") and self.comments_panel:
                self.comments_panel.set_comments([])
            self.pipeline_active = False
            self.pipeline_queue = []
            self.pipeline_rerun_confirmed = False
            purged_items.append("Transcripción y palabras" if is_es else "Transcript & Words")

        if purge_translations:
            self.translations = {}
            self.translation_display_mode = "en"
            if hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
                self.processing_status["translation"] = False
            if hasattr(self, "update_translation_language_selector"):
                self.update_translation_language_selector()
            purged_items.append("Traducciones" if is_es else "Translations")

        if purge_speakers:
            self.diarization = None
            self.diarization_result = None
            self.speaker_names = {}
            self.segment_speaker_overrides = {}
            self._diar_index_key = None
            self._diar_sorted_segments = None
            self._diar_speaker_labels = set()
            self.pending_diarization = False
            self.pipeline_speaker_detection_requested = False
            if hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
                self.processing_status["diarization"] = False
            if hasattr(self, "speaker_status") and self.speaker_status:
                self.speaker_status.setText("Speaker detection has not been run." if not is_es else "No se ha ejecutado la detección de hablantes.")
            # If transcript is kept, strip speaker annotations from segments
            if self.transcript and isinstance(self.transcript, dict):
                for seg in self.transcript.get("segments", []) or []:
                    if isinstance(seg, dict):
                        seg.pop("speaker", None)
            purged_items.append("Diarización de hablantes" if is_es else "Speaker Diarization")

        if purge_stories:
            self.stories = []
            self.current_selected_story_indices = []
            if hasattr(self, "processing_status") and isinstance(self.processing_status, dict):
                self.processing_status["stories"] = False
            if hasattr(self, "timeline") and self.timeline:
                self.timeline.set_stories([])
            if hasattr(self, "refresh_story_list"):
                self.refresh_story_list()
            if hasattr(self, "start_input"):
                self.start_input.clear()
            if hasattr(self, "end_input"):
                self.end_input.clear()
            if hasattr(self, "title_input"):
                self.title_input.clear()
            if hasattr(self, "story_boundary_container"):
                self.story_boundary_container.setVisible(False)
            purged_items.append("Historias y metadatos" if is_es else "Stories & Metadata")

        if purge_media:
            if getattr(self, "player", None):
                self.player.stop()
                self.player.setSource(QUrl())
            self.audio_file = None
            self.duration = 0.0
            self.current_position = 0.0
            if hasattr(self, "play_button"):
                self.play_button.setText("▶ Play")
            if hasattr(self, "time_label"):
                self.time_label.setText("00:00.000 / 00:00.000")
            if hasattr(self, "timeline") and self.timeline:
                self.timeline.set_duration(0.0)
                self.timeline.set_position(0.0)
            if hasattr(self, "waveform_view") and self.waveform_view:
                self.waveform_view.set_audio(None)
            purged_items.append("Vínculo de medios" if is_es else "Media Link")

        # Refresh UI
        if hasattr(self, "render_transcript") and self.transcript:
            self.render_transcript()

        if hasattr(self, "refresh_story_list"):
            self.refresh_story_list()

        self.project_dirty = True
        if hasattr(self, "update_window_title"):
            self.update_window_title()

        # Commit undo state
        if before_state and hasattr(self, "_commit_project_state_change"):
            self._commit_project_state_change(before_state, "Purge Project Data")

        summary = ", ".join(purged_items)
        if hasattr(self, "log_activity"):
            self.log_activity(f"[PROJECT] Purged components: {summary}")
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(
                f"Purged: {summary}. Press Ctrl+Z to undo." if not is_es
                else f"Purgado: {summary}. Presione Ctrl+Z para deshacer.",
                6000
            )
        return True

    def _swap_project_media_file(
        self,
        new_media_path: Path,
        *,
        new_duration: Optional[float] = None,
        reason: str = "Replaced project audio",
    ) -> None:
        """Release active QMediaPlayer handles, swap `self.audio_file`, and refresh waveform/UI."""
        prev_pos = float(getattr(self, "current_position", 0.0) or 0.0)
        if hasattr(self, "stop_waveform_worker"):
            try:
                self.stop_waveform_worker(timeout_ms=3000)
            except Exception:
                pass
        player = getattr(self, "player", None)
        if player is not None:
            try:
                player.stop()
                player.setSource(QUrl())
            except Exception:
                pass

        self.media_generation = getattr(self, "media_generation", 0) + 1
        self.audio_file = Path(new_media_path).expanduser().resolve()
        from audio_replacement import is_video_source_file
        self.current_media_is_video = is_video_source_file(self.audio_file)

        # Clear any stale loudness normalization sidecar pointing at the previous audio file
        proj_meta = getattr(self, "project_metadata", None)
        if isinstance(proj_meta, dict) and isinstance(proj_meta.get("audio_normalization"), dict):
            proj_meta["audio_normalization"].pop("normalized_sidecar", None)
            proj_meta["audio_normalization"]["source_media"] = str(self.audio_file)

        if new_duration is not None and float(new_duration) > 0.0:
            self.duration = float(new_duration)

        if player is not None:
            try:
                player.setSource(QUrl.fromLocalFile(str(self.audio_file)))
            except Exception:
                pass

        tl = getattr(self, "timeline", None)
        if tl is not None:
            if hasattr(tl, "set_audio_filename"):
                tl.set_audio_filename(self.audio_file.name)
            if self.duration and hasattr(tl, "set_duration"):
                tl.set_duration(self.duration)
            clamped_pos = max(0.0, min(float(self.duration or prev_pos), prev_pos))
            self.current_position = clamped_pos
            if hasattr(tl, "set_position"):
                tl.set_position(clamped_pos)

        if hasattr(self, "update_video_preview_state"):
            try:
                self.update_video_preview_state()
            except Exception:
                pass

        if hasattr(self, "load_waveform_async"):
            try:
                self.load_waveform_async(force_regenerate=True)
            except Exception:
                pass

        if hasattr(self, "set_tools_actions_enabled"):
            self.set_tools_actions_enabled(True)
        if hasattr(self, "mark_project_dirty"):
            self.mark_project_dirty(reason)
        else:
            self.project_dirty = True
            if hasattr(self, "update_window_title"):
                self.update_window_title()
        if hasattr(self, "schedule_project_save"):
            self.schedule_project_save()

    def replace_project_audio_file(
        self,
        candidate_path: Optional[str | Path] = None,
        *,
        interactive: bool = True,
        allow_drift_override: bool = True,
        skip_confirm: bool = False,
    ) -> bool:
        """Non-destructively replace the active Standard View project's audio while keeping transcript & stories."""
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) != PROJECT_TYPE_STANDARD:
            if interactive:
                QMessageBox.information(
                    self,
                    "Replace Audio File",
                    "Replacing the project audio file is available in Standard View projects.",
                )
            return False

        cur_audio = getattr(self, "audio_file", None)
        if not cur_audio or not Path(cur_audio).is_file():
            if interactive:
                QMessageBox.information(
                    self,
                    "Replace Audio File",
                    "Open an audio or video project first before replacing its audio file.",
                )
            return False

        if candidate_path is None:
            if not interactive:
                return False
            start_dir = str(Path(cur_audio).parent)
            selected, _ = QFileDialog.getOpenFileName(
                self,
                "Select Processed Audio File",
                start_dir,
                "Audio & Video Files (*.wav *.flac *.mp3 *.m4a *.aiff *.aif *.ogg *.opus *.mp4 *.mov *.mkv);;All Files (*)",
            )
            if not selected:
                return False
            candidate_path = selected

        from audio_replacement import (
            is_video_source_file,
            remux_video_with_processed_audio,
            validate_replacement_audio,
        )

        orig_dur = float(getattr(self, "duration", 0.0) or 0.0)
        val = validate_replacement_audio(candidate_path, orig_dur)
        if val.status == "error":
            if interactive:
                QMessageBox.warning(self, "Replace Audio File", val.message)
            return False

        if val.status == "warn_tail" and interactive and not skip_confirm:
            reply = QMessageBox.question(
                self,
                "Minor Duration Difference",
                f"{val.message}\n\nApply this replacement audio anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return False
        elif val.status == "drift_block":
            if not interactive or not allow_drift_override:
                if hasattr(self, "log_activity"):
                    self.log_activity(f"[AUDIO REPLACE] Blocked auto-swap: {val.message}", mark_dirty=False)
                return False
            reply = QMessageBox.warning(
                self,
                "Large Duration Drift Detected",
                f"{val.message}\n\nReplace the audio file anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return False

        cur_path = Path(cur_audio).expanduser().resolve()
        cand_path = Path(candidate_path).expanduser().resolve()
        is_video_proj = bool(getattr(self, "current_media_is_video", False) or is_video_source_file(cur_path))
        final_target = cand_path

        if is_video_proj and not is_video_source_file(cand_path):
            orig_video = (
                Path(self.original_audio_file).expanduser().resolve()
                if (getattr(self, "original_audio_file", None) and is_video_source_file(self.original_audio_file))
                else cur_path
            )
            if hasattr(self, "statusBar"):
                self.statusBar().showMessage("Muxing processed audio into video container...", 10000)
            if interactive and not os.environ.get("RTVS_TEST_MODE"):
                from PySide6.QtCore import QEventLoop
                from PySide6.QtWidgets import QProgressDialog
                from audio_normalization_worker import VideoAudioRemuxWorker

                remux_state = {"path": None, "error": None, "cancelled": False}
                prog = QProgressDialog(
                    "Muxing processed audio into video container (lossless video copy)...",
                    "Cancel",
                    0,
                    0,
                    self,
                )
                prog.setWindowTitle("Replace Audio File")
                prog.setWindowModality(Qt.WindowModality.WindowModal)
                prog.setMinimumDuration(0)
                prog.show()

                worker = VideoAudioRemuxWorker(orig_video, cand_path, parent=self)
                loop = QEventLoop(self)

                def _on_ok(out_str: str) -> None:
                    remux_state["path"] = Path(out_str)
                    loop.quit()

                def _on_err(msg: str) -> None:
                    remux_state["error"] = msg
                    loop.quit()

                def _on_cancel() -> None:
                    remux_state["cancelled"] = True
                    loop.quit()

                worker.remux_succeeded.connect(_on_ok)
                worker.remux_failed.connect(_on_err)
                worker.remux_cancelled.connect(_on_cancel)
                prog.canceled.connect(worker.cancel)
                worker.start()
                loop.exec()
                worker.wait(5000)
                worker.deleteLater()
                prog.close()

                if remux_state["cancelled"]:
                    if hasattr(self, "statusBar"):
                        self.statusBar().showMessage("Video remux cancelled.", 4000)
                    return False
                if remux_state["error"] or remux_state["path"] is None:
                    QMessageBox.critical(
                        self,
                        "Video Remux Failed",
                        f"Could not preserve video stream:\n{remux_state['error'] or 'Unknown error'}",
                    )
                    return False
                final_target = remux_state["path"]
            else:
                try:
                    final_target = remux_video_with_processed_audio(orig_video, cand_path)
                except Exception as exc:
                    if interactive:
                        QMessageBox.critical(self, "Video Remux Failed", f"Could not preserve video stream:\n{exc}")
                    return False

        if getattr(self, "original_audio_file", None) is None:
            self.original_audio_file = cur_path

        self._swap_project_media_file(
            final_target,
            new_duration=val.candidate_duration,
            reason=f"Replaced audio with {final_target.name}",
        )
        if hasattr(self, "log_activity"):
            self.log_activity(f"[AUDIO REPLACE] Swapped active media to {final_target.name} (original preserved: {Path(self.original_audio_file).name}).", mark_dirty=False)
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(f"Audio replaced with {final_target.name} (transcript & stories preserved).", 6000)
        return True

    def revert_to_original_audio_file(self, *, interactive: bool = True) -> bool:
        """Restore the original pre-replacement media file while keeping transcript & stories."""
        orig = getattr(self, "original_audio_file", None)
        if not orig:
            if interactive:
                QMessageBox.information(self, "Revert to Original Audio", "No original audio file is recorded for this project.")
            return False
        orig_p = Path(orig).expanduser().resolve()
        if not orig_p.is_file():
            if interactive:
                QMessageBox.warning(self, "Revert to Original Audio", f"Original media file could not be found:\n{orig_p}")
            return False

        prev_audio_p: Optional[Path] = None
        cur_audio_raw = getattr(self, "audio_file", None)
        if cur_audio_raw:
            try:
                prev_audio_p = Path(cur_audio_raw).expanduser().resolve()
            except Exception:
                prev_audio_p = None

        from audio_replacement import probe_media_streams_and_duration
        orig_dur, _ha, _hv, _err = probe_media_streams_and_duration(orig_p)
        self.original_audio_file = None
        self._swap_project_media_file(
            orig_p,
            new_duration=orig_dur,
            reason=f"Reverted to original audio ({orig_p.name})",
        )
        if hasattr(self, "log_activity"):
            self.log_activity(f"[AUDIO REPLACE] Reverted active media to original file: {orig_p.name}.", mark_dirty=False)
        if hasattr(self, "statusBar"):
            self.statusBar().showMessage(f"Reverted to original audio: {orig_p.name}.", 5000)

        if (
            interactive
            and not os.environ.get("RTVS_TEST_MODE")
            and prev_audio_p is not None
            and prev_audio_p != orig_p
            and prev_audio_p.is_file()
            and "_reaper_processed" in prev_audio_p.stem.lower()
        ):
            try:
                size_mb = prev_audio_p.stat().st_size / (1024.0 * 1024.0)
                del_reply = QMessageBox.question(
                    self,
                    "Delete Unused Processed Render?",
                    f"Reverted to original audio ({orig_p.name}).\n\n"
                    f"Delete the unused REAPER render ({prev_audio_p.name}, {size_mb:.1f} MB) to free disk space?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if del_reply == QMessageBox.StandardButton.Yes:
                    prev_audio_p.unlink()
                    if hasattr(self, "log_activity"):
                        self.log_activity(f"[AUDIO REPLACE] Deleted unused REAPER render: {prev_audio_p.name}.", mark_dirty=False)
            except Exception:
                pass
        return True

    def open_reclaim_wav_space_dialog(self) -> None:
        """Open the Reclaim Project WAV Space cleanup & FLAC conversion dialog."""
        from wav_space_reclaimer_dialog import ReclaimWavSpaceDialog

        proj_file = getattr(self, "project_file", None)
        cur_audio = getattr(self, "audio_file", None)
        init_dir = None
        if proj_file:
            init_dir = Path(str(proj_file)).expanduser().resolve().parent
        elif cur_audio:
            init_dir = Path(str(cur_audio)).expanduser().resolve().parent
        active_paths = [Path(str(cur_audio))] if cur_audio else []
        dlg = ReclaimWavSpaceDialog(self, initial_dir=init_dir, active_audio_paths=active_paths)
        dlg.exec()
        if dlg.relinked_audio_map and cur_audio:
            cur_key = str(Path(str(cur_audio)).expanduser().resolve()).lower()
            new_flac = dlg.relinked_audio_map.get(cur_key)
            if new_flac and new_flac.is_file() and hasattr(self, "_swap_project_media_file"):
                from audio_replacement import probe_media_streams_and_duration
                new_dur, _ha, _hv, _err = probe_media_streams_and_duration(new_flac)
                self._swap_project_media_file(new_flac, new_duration=new_dur, reason=f"Converted master WAV to {new_flac.name}")

    def _sync_window_ipc_metadata(self) -> None:
        """Keep this window's IPC discovery marker synchronized with active project mode/file."""
        listener = getattr(self, "_window_close_listener", None)
        if listener is not None and hasattr(listener, "update_metadata"):
            try:
                listener.update_metadata(
                    project_type=str(getattr(self, "project_type", PROJECT_TYPE_STANDARD) or PROJECT_TYPE_STANDARD),
                    project_file=str(getattr(self, "project_file", "") or ""),
                )
            except Exception:
                pass

    def _auto_refresh_reaper_lua_scripts_on_startup(self) -> None:
        """Silently keep already-installed REAPER Lua scripts synced with the running RTVS3 version."""
        if getattr(self, "_is_closing", False) or os.environ.get("RTVS_TEST_MODE"):
            return
        try:
            from daw_launcher import is_reaper_ui_enabled
            from reaper_bridge import auto_refresh_installed_reaper_scripts_if_outdated

            if not is_reaper_ui_enabled(getattr(self, "settings_store", None)):
                return
            refreshed, dest_dir = auto_refresh_installed_reaper_scripts_if_outdated()
            if refreshed > 0 and hasattr(self, "log_activity"):
                self.log_activity(
                    f"[REAPER] Auto-refreshed {refreshed} bundled REAPER Lua script(s) in {dest_dir}.",
                    mark_dirty=False,
                )
        except Exception:
            pass

    def _poll_reaper_handoff_ipc(self) -> None:
        """Lightweight mtime poll on REAPER IPC files to catch Alt+Shift+R and Alt+Shift+B automatically."""
        if getattr(self, "_is_closing", False) or os.environ.get("RTVS_TEST_MODE"):
            return
        self._sync_window_ipc_metadata()
        if getattr(self, "_reaper_processed_prompt_open", False) or getattr(self, "_reaper_processed_scan_active", False):
            return
        try:
            from audio_replacement import get_reaper_processed_ipc_path

            ipc_p = get_reaper_processed_ipc_path()
            if ipc_p.is_file():
                st = ipc_p.stat()
                mtime_ns = int(st.st_mtime_ns)
                last_seen = getattr(self, "_last_reaper_ipc_mtime_ns", None)
                if last_seen is None:
                    # Seed baseline on first poll unless the handoff was just written (< 20s ago).
                    import time as _t

                    if (_t.time() - float(st.st_mtime)) > 20.0:
                        self._last_reaper_ipc_mtime_ns = mtime_ns
                    else:
                        self._last_reaper_ipc_mtime_ns = mtime_ns
                        self.schedule_reaper_processed_audio_check(from_ipc_poll=True)
                        return
                elif mtime_ns > last_seen:
                    self._last_reaper_ipc_mtime_ns = mtime_ns
                    self.schedule_reaper_processed_audio_check(from_ipc_poll=True)
                    return
        except Exception:
            pass

        # Auto-raise & pull standalone Alt+Shift+B clip edits when Story Builder is open
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) == PROJECT_TYPE_ASSEMBLY:
            self._poll_reaper_editorial_pull_ipc()

    def _poll_reaper_editorial_pull_ipc(self) -> None:
        """Auto-detect fresh standalone Alt+Shift+B pulls in Story Builder, raise RTVS, and import."""
        if getattr(self, "_is_closing", False) or getattr(self, "_reaper_processed_prompt_open", False):
            return
        asm = getattr(self, "assembly_project", None)
        sb_ws = getattr(self, "story_builder_workspace", None)
        if asm is None or sb_ws is None or not hasattr(sb_ws, "pull_editorial_from_reaper"):
            return
        try:
            import time as _t
            from assembly.reaper_sync import (
                get_newest_editorial_pull_mtime,
                has_matching_reaper_clip_ids,
                load_editorial_pull_payload,
            )

            newest_mt = float(get_newest_editorial_pull_mtime() or 0.0)
            if newest_mt <= 0.0:
                return
            last_seen = getattr(self, "_last_reaper_editorial_pull_mtime", None)
            if last_seen is None:
                if (_t.time() - newest_mt) > 20.0:
                    self._last_reaper_editorial_pull_mtime = newest_mt
                    return
            elif newest_mt <= last_seen:
                return
            self._last_reaper_editorial_pull_mtime = newest_mt

            payload, _pull_path, _err = load_editorial_pull_payload()
            if not isinstance(payload, dict):
                return
            proj_file = getattr(self, "project_file", None)
            base_dir = Path(str(proj_file)).parent if proj_file else None
            if not has_matching_reaper_clip_ids(asm, payload, base_dir=base_dir):
                return

            from window_ipc import bring_window_to_front

            self._reaper_processed_prompt_open = True
            try:
                bring_window_to_front(self)
                sb_ws.pull_editorial_from_reaper()
            finally:
                self._reaper_processed_prompt_open = False
        except Exception:
            pass

    def schedule_reaper_processed_audio_check(self, *, from_ipc_poll: bool = False) -> None:
        """Schedule a non-blocking check for newly rendered REAPER audio on focus or IPC update."""
        if getattr(self, "_is_closing", False) or os.environ.get("RTVS_TEST_MODE"):
            return
        ptype = getattr(self, "project_type", PROJECT_TYPE_STANDARD)
        if ptype == PROJECT_TYPE_ASSEMBLY:
            asm = getattr(self, "assembly_project", None)
            if asm is None or (not getattr(asm, "clips", None) and not getattr(asm, "sources", None)):
                return
        elif ptype != PROJECT_TYPE_STANDARD:
            return
        if getattr(self, "_reaper_processed_check_pending", False) or getattr(self, "_reaper_processed_prompt_open", False):
            return
        self._reaper_processed_check_pending = True
        self._reaper_check_from_ipc_poll = bool(from_ipc_poll)
        delay_ms = 50 if from_ipc_poll else 150
        QTimer.singleShot(delay_ms, self._check_for_reaper_processed_audio)

    def _apply_reaper_regions_and_markers(
        self,
        raw_regions: Any,
        raw_markers: Any,
        *,
        import_regions: bool = False,
        import_markers: bool = False,
    ) -> tuple[int, int]:
        """Apply imported REAPER regions (as Stories) and point markers (as Editorial Comments) with undo."""
        from reaper_return_mapper import (
            anchor_reaper_markers_to_segments,
            build_stories_from_reaper_regions,
        )

        dur = float(getattr(self, "duration", 0.0) or 0.0) or None
        new_story_dicts = (
            build_stories_from_reaper_regions(raw_regions, duration=dur)
            if import_regions and raw_regions
            else []
        )
        segments = (
            self.transcript.get("segments")
            if isinstance(getattr(self, "transcript", None), dict)
            else None
        )
        has_markers_to_apply = bool(import_markers and raw_markers and isinstance(segments, list) and segments)
        if not new_story_dicts and not has_markers_to_apply:
            return (0, 0)

        before_state = self._capture_project_state() if hasattr(self, "_capture_project_state") else None
        regions_count = 0
        markers_count = 0

        if new_story_dicts:
            from story_model import Story

            self.stories = [
                Story(
                    start=float(d["start"]),
                    end=float(d["end"]),
                    title=str(d.get("title") or ""),
                    metadata=dict(d.get("metadata") or {}),
                )
                for d in new_story_dicts
            ]
            regions_count = len(self.stories)
            self.current_selected_story_indices = []
            if hasattr(self, "timeline") and self.timeline is not None:
                self.timeline.set_stories(self.stories)
            if hasattr(self, "refresh_story_list"):
                self.refresh_story_list()

        if has_markers_to_apply and isinstance(segments, list):
            res = anchor_reaper_markers_to_segments(raw_markers, segments, duration=dur)
            markers_count = int(res.get("markers_imported", 0) or 0)
            if markers_count > 0:
                if hasattr(self, "transcript_view") and hasattr(self.transcript_view, "update_extra_selections"):
                    self.transcript_view.update_extra_selections()
                if hasattr(self, "comments_panel") and self.comments_panel is not None:
                    self.comments_panel.set_comments(segments)
                    if not self.comments_panel.isVisible():
                        if hasattr(self, "toggle_comments_action") and self.toggle_comments_action is not None:
                            self.toggle_comments_action.setChecked(True)
                        else:
                            self.comments_panel.setVisible(True)
                if hasattr(self, "render_transcript"):
                    self.render_transcript()

        if regions_count > 0 or markers_count > 0:
            if hasattr(self, "mark_project_dirty"):
                self.mark_project_dirty()
            if before_state and hasattr(self, "_commit_project_state_change"):
                self._commit_project_state_change(before_state, "Import REAPER Regions and Markers")

        return (regions_count, markers_count)

    def _check_for_reaper_processed_audio(self) -> None:
        """Detect an unseen processed REAPER render off the GUI thread and prompt on the GUI thread."""
        self._reaper_processed_check_pending = False
        from_ipc_poll = bool(getattr(self, "_reaper_check_from_ipc_poll", False))
        self._reaper_check_from_ipc_poll = False
        if getattr(self, "_is_closing", False) or os.environ.get("RTVS_TEST_MODE"):
            return
        if getattr(self, "_reaper_processed_prompt_open", False) or getattr(self, "_reaper_processed_scan_active", False):
            return
        ptype = getattr(self, "project_type", PROJECT_TYPE_STANDARD)
        if ptype == PROJECT_TYPE_ASSEMBLY:
            self._check_for_story_builder_reaper_updates(from_ipc_poll=from_ipc_poll)
            return
        if ptype != PROJECT_TYPE_STANDARD:
            return
        cur_audio = getattr(self, "audio_file", None)

        seen = getattr(self, "_seen_reaper_processed_renders", None)
        if seen is None:
            seen = set()
            self._seen_reaper_processed_renders = seen

        import threading

        proj_file_snap = getattr(self, "project_file", None)
        orig_audio_snap = getattr(self, "original_audio_file", None)
        orig_dur = float(getattr(self, "duration", 0.0) or 0.0)
        seen_snap = set(seen)
        listener = getattr(self, "_window_close_listener", None)
        my_server_name = getattr(listener, "server_name", None)
        self._reaper_processed_scan_active = True

        def _scan_worker() -> None:
            found_payload = None
            cross_sb_payload = None
            try:
                from audio_replacement import (
                    find_reaper_processed_audio_candidate,
                    probe_media_streams_and_duration,
                    validate_replacement_audio,
                )
                from reaper_return_mapper import (
                    find_cross_window_story_builder_handoff,
                    read_reaper_ipc_payload_if_matches,
                )

                if cur_audio:
                    found = find_reaper_processed_audio_candidate(
                        proj_file_snap,
                        cur_audio,
                        orig_audio_snap,
                        seen_signatures=seen_snap,
                    )
                    if found:
                        cand_path, mtime_ns, _source_kind = found
                        val = validate_replacement_audio(cand_path, orig_dur)
                        ipc_meta = read_reaper_ipc_payload_if_matches(cand_path)
                        found_payload = (cand_path, int(mtime_ns), val, ipc_meta)

                if found_payload is None:
                    sb_hit = find_cross_window_story_builder_handoff(seen_signatures=seen_snap)
                    if sb_hit:
                        cand_path, mtime_ns, raw_ipc, story_proj_path = sb_hit
                        # If a live sibling Story Builder window owns this exact sequence,
                        # raise that sibling window instead of stealing its handoff.
                        sibling_owner_srv = None
                        try:
                            from window_ipc import list_sibling_rtvs_windows

                            target_norm = str(story_proj_path.resolve()).lower() if story_proj_path else ""
                            for sib in list_sibling_rtvs_windows(exclude_server_name=my_server_name):
                                if sib.get("project_type") == PROJECT_TYPE_ASSEMBLY:
                                    sib_pf = str(sib.get("project_file") or "").strip()
                                    if sib_pf and target_norm:
                                        try:
                                            if str(Path(sib_pf).resolve()).lower() == target_norm:
                                                sibling_owner_srv = sib.get("server_name")
                                                break
                                        except OSError:
                                            pass
                        except Exception:
                            sibling_owner_srv = None

                        if sibling_owner_srv:
                            cross_sb_payload = ("defer_to_sibling", sibling_owner_srv, cand_path, int(mtime_ns))
                        else:
                            dur, has_audio, _has_video, _err = probe_media_streams_and_duration(cand_path)
                            if has_audio and dur and dur > 0.0:
                                cross_sb_payload = (
                                    "handle_here",
                                    cand_path,
                                    int(mtime_ns),
                                    raw_ipc,
                                    story_proj_path,
                                    float(dur),
                                )
            except Exception:
                found_payload = None
                cross_sb_payload = None
            try:
                QTimer.singleShot(
                    0,
                    self,
                    lambda: self._on_reaper_processed_scan_done(
                        cur_audio,
                        found_payload,
                        cross_sb_payload=cross_sb_payload,
                        from_ipc_poll=from_ipc_poll,
                    ),
                )
            except Exception:
                self._reaper_processed_scan_active = False

        threading.Thread(target=_scan_worker, name="rtvs_reaper_focus_scan", daemon=True).start()

    def _on_reaper_processed_scan_done(
        self,
        expected_audio: Any,
        found_payload: Any,
        *,
        cross_sb_payload: Any = None,
        from_ipc_poll: bool = False,
    ) -> None:
        self._reaper_processed_scan_active = False
        if getattr(self, "_is_closing", False) or getattr(self, "_reaper_processed_prompt_open", False):
            return
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) != PROJECT_TYPE_STANDARD:
            return

        seen = getattr(self, "_seen_reaper_processed_renders", None)
        if seen is None:
            seen = set()
            self._seen_reaper_processed_renders = seen

        # Cross-window Story Builder handoff caught directly by Standard View (Milestone 3.1)
        if found_payload is None and cross_sb_payload:
            kind = cross_sb_payload[0]
            if kind == "defer_to_sibling":
                _, sib_srv, cand_path, mtime_ns = cross_sb_payload
                seen.add((str(cand_path), int(mtime_ns)))
                try:
                    from window_ipc import raise_sibling_rtvs_window

                    raise_sibling_rtvs_window(sib_srv)
                except Exception:
                    pass
                return
            if kind == "handle_here":
                _, cand_path, mtime_ns, raw_ipc, story_proj_path, probed_dur = cross_sb_payload
                self._handle_cross_window_story_builder_return(
                    cand_path,
                    mtime_ns,
                    raw_ipc,
                    story_proj_path,
                    probed_dur,
                    from_ipc_poll=from_ipc_poll,
                )
                return

        if not found_payload or getattr(self, "audio_file", None) != expected_audio:
            return

        if len(found_payload) == 4:
            cand_path, mtime_ns, val, ipc_meta = found_payload
        else:
            cand_path, mtime_ns, val = found_payload
            ipc_meta = None

        if (str(cand_path), int(mtime_ns)) in seen:
            return
        if val.status == "error":
            # Do NOT add to `seen` yet: REAPER may still be flushing the render to disk.
            if hasattr(self, "log_activity"):
                self.log_activity(f"[AUDIO REPLACE] Ignored unreadable/in-progress REAPER render {cand_path.name}: {val.message}", mark_dirty=False)
            return

        from reaper_return_mapper import (
            build_handoff_claim_key,
            parse_reaper_point_markers,
            parse_reaper_regions,
            regions_match_existing_stories,
            try_claim_reaper_handoff,
        )

        listener = getattr(self, "_window_close_listener", None)
        win_id = str(getattr(listener, "server_name", "") or "")
        claim_key = build_handoff_claim_key(ipc_meta, cand_path, mtime_ns)
        if not try_claim_reaper_handoff(claim_key, window_id=win_id):
            seen.add((str(cand_path), int(mtime_ns)))
            return

        # Record once readable & claimed so declining or switching windows never prompts repeatedly.
        seen.add((str(cand_path), int(mtime_ns)))

        if from_ipc_poll:
            from window_ipc import bring_window_to_front

            bring_window_to_front(self)

        self._reaper_processed_prompt_open = True
        try:
            if val.status == "drift_block":
                QMessageBox.warning(
                    self,
                    "Processed REAPER Audio Duration Drift",
                    f"Detected processed audio from REAPER ({cand_path.name}), but automatic swap was blocked:\n\n"
                    f"{val.message}\n\n"
                    "If you still want to inspect or apply this file manually, use File > Replace Audio File...",
                )
                return

            raw_regions = ipc_meta.get("regions") if isinstance(ipc_meta, dict) else None
            raw_markers = ipc_meta.get("markers") if isinstance(ipc_meta, dict) else None
            dur_val = float(val.candidate_duration or getattr(self, "duration", 0.0) or 0.0)
            parsed_regions = parse_reaper_regions(raw_regions, duration=dur_val or None)
            parsed_markers = parse_reaper_point_markers(raw_markers, duration=dur_val or None)
            same_regions = regions_match_existing_stories(
                raw_regions,
                getattr(self, "stories", None) or [],
                duration=dur_val or None,
            )

            from reaper_return_dialog import ReaperReturnDialog

            dlg = ReaperReturnDialog(
                self,
                mode="standard",
                rendered_audio=cand_path,
                duration_sec=dur_val,
                region_count=len(parsed_regions),
                marker_count=len(parsed_markers),
                regions_match_existing=same_regions,
                extra_note=val.message if val.status == "warn_tail" else "",
                show_keep_story_builder=False,
                language=getattr(self, "language", "en"),
            )
            if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_action == ReaperReturnDialog.ACTION_APPLY_STANDARD:
                ok_swap = self.replace_project_audio_file(
                    cand_path,
                    interactive=True,
                    allow_drift_override=False,
                    skip_confirm=True,
                )
                if ok_swap and (dlg.import_regions or dlg.import_markers):
                    reg_n, mrk_n = self._apply_reaper_regions_and_markers(
                        raw_regions,
                        raw_markers,
                        import_regions=dlg.import_regions,
                        import_markers=dlg.import_markers,
                    )
                    if (reg_n > 0 or mrk_n > 0) and hasattr(self, "log_activity"):
                        self.log_activity(
                            f"[REAPER] Imported {reg_n} region(s) and {mrk_n} point marker(s) from {cand_path.name}.",
                            mark_dirty=False,
                        )
        finally:
            self._reaper_processed_prompt_open = False

    def _handle_cross_window_story_builder_return(
        self,
        cand_path: Path,
        mtime_ns: int,
        raw_ipc: Dict[str, Any],
        story_proj_path: Optional[Path],
        probed_dur: float,
        *,
        from_ipc_poll: bool = False,
    ) -> None:
        """Catch a Story Builder Alt+Shift+R render directly in Standard View (Milestone 3.1)."""
        seen = getattr(self, "_seen_reaper_processed_renders", None)
        if seen is None:
            seen = set()
            self._seen_reaper_processed_renders = seen
        sig = (str(cand_path), int(mtime_ns))
        if sig in seen or story_proj_path is None:
            return

        from reaper_return_mapper import (
            build_handoff_claim_key,
            compute_reaper_return_drift_note,
            parse_reaper_point_markers,
            parse_reaper_regions,
            try_claim_reaper_handoff,
        )

        listener = getattr(self, "_window_close_listener", None)
        win_id = str(getattr(listener, "server_name", "") or "")
        claim_key = build_handoff_claim_key(raw_ipc, cand_path, mtime_ns)
        if not try_claim_reaper_handoff(claim_key, window_id=win_id):
            seen.add(sig)
            return

        seen.add(sig)
        if from_ipc_poll:
            from window_ipc import bring_window_to_front

            bring_window_to_front(self)

        items = raw_ipc.get("items") if isinstance(raw_ipc, dict) else None
        raw_regions = raw_ipc.get("regions") if isinstance(raw_ipc, dict) else None
        raw_markers = raw_ipc.get("markers") if isinstance(raw_ipc, dict) else None
        item_count = len([it for it in (items or []) if isinstance(it, dict) and not it.get("muted")])
        parsed_regions = parse_reaper_regions(raw_regions, duration=probed_dur or None)
        parsed_markers = parse_reaper_point_markers(raw_markers, duration=probed_dur or None)

        self._reaper_processed_prompt_open = True
        try:
            from reaper_return_dialog import ReaperReturnDialog

            drift_note = compute_reaper_return_drift_note(
                None,
                probed_dur,
                items if isinstance(items, list) else None,
                language=getattr(self, "language", "en"),
            )
            dlg = ReaperReturnDialog(
                self,
                mode="story_builder",
                rendered_audio=cand_path,
                duration_sec=probed_dur,
                item_count=item_count,
                region_count=len(parsed_regions),
                marker_count=len(parsed_markers),
                extra_note=drift_note,
                show_keep_story_builder=False,
                language=getattr(self, "language", "en"),
            )
            if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_action == ReaperReturnDialog.ACTION_OPEN_STANDARD:
                try:
                    from assembly.model import AssemblyProject
                    from assembly.standard_flatten import write_standard_project_from_reaper_render
                    from reaper_bundle_paths import resolve_final_standard_rtvs_path

                    asm = AssemblyProject.load(story_proj_path)
                    out_rtvs = resolve_final_standard_rtvs_path(
                        rendered_audio=cand_path,
                        story_project_path=story_proj_path,
                        project_title=getattr(asm, "title", "") or "",
                    )
                    written_rtvs, stats = write_standard_project_from_reaper_render(
                        asm,
                        cand_path,
                        out_rtvs,
                        reaper_items=items if isinstance(items, list) else None,
                        reaper_regions=raw_regions if (dlg.import_regions and isinstance(raw_regions, list)) else None,
                        reaper_markers=raw_markers if (dlg.import_markers and isinstance(raw_markers, list)) else None,
                        base_dir=story_proj_path.parent,
                        audio_duration_override=probed_dur,
                    )
                    if hasattr(self, "log_activity"):
                        self.log_activity(
                            f"[REAPER] Direct handoff created {written_rtvs.name} "
                            f"({stats.get('segments_count', 0)} segments, "
                            f"{stats.get('regions_imported', 0)} region(s), "
                            f"{stats.get('markers_imported', 0)} marker(s)) from {cand_path.name}.",
                            mark_dirty=False,
                        )
                    can_load_in_place = (
                        not getattr(self, "audio_file", None)
                        and not getattr(self, "project_dirty", False)
                        and hasattr(self, "load_project_file")
                    )
                    if can_load_in_place:
                        self.load_project_file(str(written_rtvs), prompt=False)
                    elif hasattr(self, "open_new_window"):
                        self.open_new_window(open_file=str(written_rtvs))
                except Exception as exc:
                    QMessageBox.warning(
                        self,
                        "REAPER Return Error",
                        f"Could not create processed project from {cand_path.name}:\n{exc}",
                    )
        finally:
            self._reaper_processed_prompt_open = False

    def _check_for_story_builder_reaper_updates(self, *, from_ipc_poll: bool = False) -> None:
        """Off-thread check for Story Builder REAPER Render & Return or updated source `.rtvs` audio."""
        asm = getattr(self, "assembly_project", None)
        if asm is None:
            return
        seen_renders = getattr(self, "_seen_reaper_processed_renders", None)
        if seen_renders is None:
            seen_renders = set()
            self._seen_reaper_processed_renders = seen_renders
        seen_sources = getattr(self, "_seen_sb_source_audio_updates", None)
        if seen_sources is None:
            seen_sources = set()
            self._seen_sb_source_audio_updates = seen_sources

        import threading

        proj_file_snap = getattr(self, "project_file", None)
        base_dir_snap = Path(str(proj_file_snap)).parent if proj_file_snap else None
        src_audio_paths: list[str] = []
        for s in getattr(asm, "sources", None) or []:
            p = s.resolve_audio_path(base_dir=base_dir_snap)
            if p is not None:
                src_audio_paths.append(str(p))
            elif getattr(s, "audio_path_abs", ""):
                src_audio_paths.append(str(s.audio_path_abs))
        for c in getattr(asm, "clips", None) or []:
            if getattr(c, "is_audio", False):
                p = c.resolve_audio_path(base_dir=base_dir_snap)
                if p is not None:
                    src_audio_paths.append(str(p))
                elif getattr(c, "source_audio_abs", ""):
                    src_audio_paths.append(str(c.source_audio_abs))

        seen_renders_snap = set(seen_renders)
        seen_sources_snap = set(seen_sources)
        self._reaper_processed_scan_active = True

        def _sb_scan_worker() -> None:
            sb_render_payload = None
            src_updates: list[dict[str, Any]] = []
            try:
                from audio_replacement import (
                    find_story_builder_reaper_render_candidate,
                    find_updated_story_builder_sources,
                    probe_media_streams_and_duration,
                )

                found = find_story_builder_reaper_render_candidate(
                    proj_file_snap,
                    src_audio_paths,
                    seen_signatures=seen_renders_snap,
                )
                if found:
                    cand_path, mtime_ns, payload = found
                    dur, has_audio, _has_video, _err = probe_media_streams_and_duration(cand_path)
                    if has_audio and dur and dur > 0.0:
                        sb_render_payload = (cand_path, int(mtime_ns), payload, float(dur))
                src_updates = find_updated_story_builder_sources(
                    asm,
                    base_dir=base_dir_snap,
                    seen_signatures=seen_sources_snap,
                )
            except Exception:
                sb_render_payload = None
                src_updates = []
            try:
                QTimer.singleShot(
                    0,
                    self,
                    lambda: self._on_story_builder_reaper_scan_done(
                        sb_render_payload,
                        src_updates,
                        from_ipc_poll=from_ipc_poll,
                    ),
                )
            except Exception:
                self._reaper_processed_scan_active = False

        threading.Thread(target=_sb_scan_worker, name="rtvs_sb_reaper_focus_scan", daemon=True).start()

    def _on_story_builder_reaper_scan_done(
        self,
        sb_render_payload: Any,
        src_updates: list[dict[str, Any]],
        *,
        from_ipc_poll: bool = False,
    ) -> None:
        self._reaper_processed_scan_active = False
        if getattr(self, "_is_closing", False) or getattr(self, "_reaper_processed_prompt_open", False):
            return
        if getattr(self, "project_type", PROJECT_TYPE_STANDARD) != PROJECT_TYPE_ASSEMBLY:
            return
        asm = getattr(self, "assembly_project", None)
        if asm is None:
            return

        self._reaper_processed_prompt_open = True
        try:
            # 1. Story Builder Render & Return (direct Standard View handoff with regions/markers)
            if sb_render_payload:
                cand_path, mtime_ns, payload, probed_dur = sb_render_payload
                seen_renders = getattr(self, "_seen_reaper_processed_renders", set())
                sig = (str(cand_path), int(mtime_ns))
                if sig not in seen_renders:
                    from reaper_return_mapper import (
                        build_handoff_claim_key,
                        compute_reaper_return_drift_note,
                        parse_reaper_point_markers,
                        parse_reaper_regions,
                        try_claim_reaper_handoff,
                    )

                    listener = getattr(self, "_window_close_listener", None)
                    win_id = str(getattr(listener, "server_name", "") or "")
                    claim_key = build_handoff_claim_key(payload, cand_path, mtime_ns)
                    if not try_claim_reaper_handoff(claim_key, window_id=win_id):
                        seen_renders.add(sig)
                        return

                    seen_renders.add(sig)
                    if from_ipc_poll:
                        from window_ipc import bring_window_to_front

                        bring_window_to_front(self)

                    items = payload.get("items") if isinstance(payload, dict) else None
                    raw_regions = payload.get("regions") if isinstance(payload, dict) else None
                    raw_markers = payload.get("markers") if isinstance(payload, dict) else None
                    item_count = len([it for it in (items or []) if isinstance(it, dict) and not it.get("muted")])
                    parsed_regions = parse_reaper_regions(raw_regions, duration=probed_dur or None)
                    parsed_markers = parse_reaper_point_markers(raw_markers, duration=probed_dur or None)

                    from reaper_return_dialog import ReaperReturnDialog

                    drift_note = compute_reaper_return_drift_note(
                        asm,
                        probed_dur,
                        items if isinstance(items, list) else None,
                        language=getattr(self, "language", "en"),
                    )
                    dlg = ReaperReturnDialog(
                        self,
                        mode="story_builder",
                        rendered_audio=cand_path,
                        duration_sec=probed_dur,
                        item_count=item_count,
                        region_count=len(parsed_regions),
                        marker_count=len(parsed_markers),
                        extra_note=drift_note,
                        show_keep_story_builder=True,
                        language=getattr(self, "language", "en"),
                    )
                    if dlg.exec() == QDialog.DialogCode.Accepted:
                        if dlg.selected_action == ReaperReturnDialog.ACTION_OPEN_STANDARD:
                            try:
                                from assembly.standard_flatten import write_standard_project_from_reaper_render
                                from reaper_bundle_paths import resolve_final_standard_rtvs_path

                                proj_file = getattr(self, "project_file", None)
                                base_dir = Path(str(proj_file)).parent if proj_file else cand_path.parent
                                out_rtvs = resolve_final_standard_rtvs_path(
                                    rendered_audio=cand_path,
                                    story_project_path=proj_file,
                                    project_title=getattr(asm, "title", "") or "",
                                )
                                written_rtvs, stats = write_standard_project_from_reaper_render(
                                    asm,
                                    cand_path,
                                    out_rtvs,
                                    reaper_items=items if isinstance(items, list) else None,
                                    reaper_regions=raw_regions if (dlg.import_regions and isinstance(raw_regions, list)) else None,
                                    reaper_markers=raw_markers if (dlg.import_markers and isinstance(raw_markers, list)) else None,
                                    base_dir=base_dir,
                                    audio_duration_override=probed_dur,
                                )
                                if hasattr(self, "log_activity"):
                                    self.log_activity(
                                        f"[REAPER] Created processed Standard project {written_rtvs.name} "
                                        f"({stats.get('segments_count', 0)} segments, {item_count} REAPER item(s), "
                                        f"{stats.get('regions_imported', 0)} region(s), "
                                        f"{stats.get('markers_imported', 0)} marker(s)) from {cand_path.name}.",
                                        mark_dirty=False,
                                    )
                                if hasattr(self, "statusBar"):
                                    self.statusBar().showMessage(
                                        f"Created {written_rtvs.name} aligned to {cand_path.name} (zero re-transcription).",
                                        6000,
                                    )
                                if hasattr(self, "open_new_window"):
                                    self.open_new_window(open_file=str(written_rtvs))
                            except Exception as exc:
                                QMessageBox.warning(
                                    self,
                                    "REAPER Return Error",
                                    f"Could not create processed project from {cand_path.name}:\n{exc}",
                                )
                        elif dlg.selected_action == ReaperReturnDialog.ACTION_KEEP_STORY_BUILDER:
                            if hasattr(self, "statusBar"):
                                self.statusBar().showMessage(
                                    f"Continuing in Story Builder (REAPER render saved at {cand_path.name}).",
                                    5000,
                                )
                    return

            # 2. Story Builder Source Audio Auto-Sync (e.g. source .rtvs swapped via Standard View Render & Return)
            if src_updates:
                seen_sources = getattr(self, "_seen_sb_source_audio_updates", set())
                fresh = [u for u in src_updates if u.get("signature") not in seen_sources]
                if fresh:
                    for u in fresh:
                        seen_sources.add(u["signature"])
                    summary_lines = [
                        f"• {u['source_project'].name} → {u['new_audio'].name} ({u['clip_count']} clip(s))"
                        for u in fresh
                    ]
                    reply = QMessageBox.question(
                        self,
                        "Updated Source Audio Detected",
                        "One or more source projects used in Story Builder now point to updated/processed audio:\n\n"
                        + "\n".join(summary_lines)
                        + "\n\nRelink Story Builder clips to use the updated audio now? "
                        "(Your edits, cuts, speakers, and notes will be preserved and can be undone with Ctrl+Z.)",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.Yes,
                    )
                    if reply == QMessageBox.StandardButton.Yes:
                        ws = getattr(self, "story_builder_workspace", None)
                        if ws is not None and hasattr(ws, "apply_source_audio_relink"):
                            total_relinked = 0
                            for u in fresh:
                                total_relinked += ws.apply_source_audio_relink(
                                    u["old_audio"],
                                    u["new_audio"],
                                    description=f"Sync source audio to {u['new_audio'].name}",
                                )
                            if hasattr(self, "log_activity"):
                                self.log_activity(
                                    f"[STORY BUILDER] Auto-synced {total_relinked} clip(s) to updated source audio.",
                                    mark_dirty=False,
                                )
        finally:
            self._reaper_processed_prompt_open = False


__all__ = ["ProjectLifecycleMixin", "ProjectDataPurgeDialog"]
