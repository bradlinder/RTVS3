"""PySide6 Graphical Test Bench Dialog for Radio & TV Story Segmenter.

Provides a graphical user interface for running and monitoring system diagnostic tests,
inspecting hardware health, and exporting diagnostic reports.
"""

from __future__ import annotations

import inspect
import os
import time
import types
from typing import TYPE_CHECKING, Dict, Optional

if TYPE_CHECKING:
    from test_runner import DiagnosticEngine, DiagnosticItem


_MAIN_THREAD_TEST_HANDLERS: frozenset[str] = frozenset({
    "_test_wordpress_export_scope_post_builder",
    "_test_wordpress_export_content_and_transcript_formatter",
    "_test_wordpress_youtube_video_embed",
    "_test_wordpress_audio_inclusion_toggle_and_error_resilience",
    "_test_wordpress_featured_image_caption_and_alt_text",
    "_test_quick_sample_audio_preview_and_speaker_manager_dialog_invariants",
    "_test_plugin_interface_sandbox_testing",
    "_test_project_serialization_round_trip",
    "_test_project_file_integrity_and_portable_path_resolution",
    "_test_audio_loudness_preferences_and_manual_normalization_dialog",
    "_test_find_and_replace_project_synchronization_and_undo",
    "_test_in_app_user_guides_and_documentation_viewer",
    "_test_story_transcript_highlighting_and_smart_copy",
    "_test_story_duration_visibility_and_header_aggregation",
    "_test_minimum_story_length_filtering_and_preferences",
    "_test_guest_name_proper_noun_cleanup_and_preserve_case",
    "_test_station_voice_checkbox_and_threshold_normalization",
    "_test_offline_spellcheck_and_metadata_terminology_alignment",
    "_test_menu_bar_deduplication_and_escaping_integrity",
    "_test_windows_detached_update_helper_architecture",
    "_test_story_builder_script_editor_ergonomics",
    "_test_bilingual_en_es_user_guides_and_ui_localization",
    "_test_managed_remote_media_cache_and_menu_shortcut_sync",
})

_GUI_SOURCE_MARKERS = (
    "QtWidgets",
    "QtGui",
    "QApplication",
    "processEvents",
    "_ensure_qt_app",
    "QEventLoop",
    "QPixmap",
    "QImage",
    "QDialog",
    "QWidget",
    "QMainWindow",
    "QProgressDialog",
    "PluginManagerDialog",
    "WordPressExportTabWidget",
    "SpeakerManagerDialog",
    "FindReplaceDialog",
    "UserGuideDialog",
    "GlossaryDialog",
    "ManageVoiceProfilesDialog",
    "AudioLoudnessNormalizationDialog",
    "CheckUpdateDialog",
)


def _code_has_gui_markers(code_obj) -> bool:
    """Fallback GUI-marker detector using compiled bytecode when source files are absent (frozen builds)."""
    if not isinstance(code_obj, types.CodeType):
        return False
    stack = [code_obj]
    seen: set[int] = set()
    while stack:
        cur = stack.pop()
        cid = id(cur)
        if cid in seen:
            continue
        seen.add(cid)
        for name in getattr(cur, "co_names", ()):
            if any(marker in name for marker in _GUI_SOURCE_MARKERS):
                return True
        for const in getattr(cur, "co_consts", ()):
            if isinstance(const, str):
                if any(marker in const for marker in _GUI_SOURCE_MARKERS):
                    return True
            elif isinstance(const, types.CodeType):
                stack.append(const)
    return False


_DIAG_JSON_PREFIX = "__RTVS_DIAG_JSON__"


def run_stream_json_diagnostics(include_dev_tests: Optional[bool] = None) -> int:
    """Execute DiagnosticEngine inside an isolated headless child process, streaming NDJSON updates."""
    import json
    import sys
    from test_runner import DiagnosticEngine

    prev_test_mode = os.environ.get("RTVS_TEST_MODE")
    os.environ["RTVS_TEST_MODE"] = "1"
    try:
        engine = DiagnosticEngine(include_dev_tests=include_dev_tests)

        def _emit_item(it) -> None:
            payload = {
                "type": "item",
                "name": it.name,
                "category": it.category,
                "status": it.status,
                "duration_sec": float(getattr(it, "duration_sec", 0.0) or 0.0),
                "message": str(getattr(it, "message", "") or ""),
                "details": str(getattr(it, "details", "") or ""),
            }
            sys.stdout.write(_DIAG_JSON_PREFIX + json.dumps(payload, ensure_ascii=False) + "\n")
            sys.stdout.flush()

        engine.on_update = _emit_item
        engine.run_all()
        failed = sum(1 for it in engine.items if it.status == "FAIL")
        return 1 if failed > 0 else 0
    finally:
        if prev_test_mode is None:
            os.environ.pop("RTVS_TEST_MODE", None)
        else:
            os.environ["RTVS_TEST_MODE"] = prev_test_mode


_DETACHED_DIAGNOSTIC_THREADS: set = set()


def create_diagnostic_dialog(parent=None, include_dev_tests: Optional[bool] = None):
    """Builds the Diagnostic Test Bench Qt Dialog."""
    from PySide6.QtCore import Qt, QThread, Signal, QObject
    from PySide6.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
        QTreeWidget, QTreeWidgetItem, QProgressBar, QTextEdit,
        QHeaderView, QMessageBox, QFrame
    )
    from PySide6.QtGui import QColor, QFont, QIcon

    from test_runner import DiagnosticEngine, DiagnosticItem, generate_diagnostic_report
    from diagnostic_editor_tests import DiagnosticEditorTestsMixin

    class TestRunnerWorker(QObject):
        item_updated = Signal(object)
        finished = Signal()

        def __init__(self, engine: DiagnosticEngine, include_dev_tests: Optional[bool] = None):
            super().__init__()
            self.engine = engine
            self._include_dev_tests = include_dev_tests
            self._is_stopped = False
            self._proc = None

        def stop(self):
            self._is_stopped = True
            proc = self._proc
            if proc is not None:
                try:
                    proc.terminate()
                except Exception:
                    pass

        def run(self):
            import collections
            import json
            import subprocess
            import sys
            from pathlib import Path

            if getattr(sys, "frozen", False):
                cmd = [sys.executable, "--run-diagnostics", "--stream-json"]
            else:
                cmd = [sys.executable, str(Path(__file__).resolve().with_name("test_runner.py")), "--stream-json"]
            if self._include_dev_tests is True:
                cmd.append("--include-dev-tests")
            elif self._include_dev_tests is False:
                cmd.append("--no-dev-tests")

            env = os.environ.copy()
            env["QT_QPA_PLATFORM"] = "offscreen"
            env["RTVS_TEST_MODE"] = "1"
            env["PYTHONUNBUFFERED"] = "1"

            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            item_map = {it.name: it for it in self.engine.items}
            tail_lines = collections.deque(maxlen=20)
            proc = None
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    env=env,
                    creationflags=flags,
                )
                self._proc = proc
                assert proc.stdout is not None
                for raw_line in proc.stdout:
                    if self._is_stopped:
                        break
                    if not raw_line.startswith(_DIAG_JSON_PREFIX):
                        stripped = raw_line.strip()
                        if stripped:
                            tail_lines.append(stripped)
                        continue
                    try:
                        payload = json.loads(raw_line[len(_DIAG_JSON_PREFIX):].strip())
                    except Exception:
                        continue
                    if payload.get("type") == "item":
                        target = item_map.get(payload.get("name"))
                        if target is not None:
                            target.status = str(payload.get("status") or target.status)
                            target.duration_sec = float(payload.get("duration_sec") or 0.0)
                            target.message = str(payload.get("message") or "")
                            target.details = str(payload.get("details") or "")
                            self.item_updated.emit(target)
                if self._is_stopped and proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=2)
                    except Exception:
                        proc.kill()
                else:
                    rc = proc.wait(timeout=10)
                    pending_items = [it for it in self.engine.items if it.status in ("Pending", "RUNNING")]
                    if not self._is_stopped and (rc not in (0, 1) or pending_items):
                        err_tail = " | ".join(list(tail_lines)[-5:]) if tail_lines else f"exit code {rc}"
                        for it in pending_items:
                            it.status = "FAIL"
                            it.message = f"Diagnostic subprocess exited abnormally (rc={rc}): {err_tail}"
                            self.item_updated.emit(it)
            except Exception as exc:
                if not self._is_stopped:
                    for it in self.engine.items:
                        if it.status in ("Pending", "RUNNING"):
                            it.status = "FAIL"
                            it.message = f"Diagnostic subprocess error: {exc}"
                            self.item_updated.emit(it)
            finally:
                if proc is not None and proc.poll() is None:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                self._proc = None
                if self._is_stopped:
                    for it in self.engine.items:
                        if it.status in ("Pending", "RUNNING"):
                            it.status = "SKIP"
                            it.message = "Cancelled by user"
                            self.item_updated.emit(it)
                self.finished.emit()

    class DiagnosticDialog(QDialog):
        def __init__(self, parent=None, include_dev_tests: Optional[bool] = None):
            super().__init__(parent)
            self.setWindowTitle("System Diagnostic Test Bench & Hardware Health")
            self.resize(880, 620)
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
            self.engine = DiagnosticEngine(include_dev_tests=include_dev_tests)
            self.worker_thread: Optional[QThread] = None
            self.worker: Optional[TestRunnerWorker] = None

            layout = QVBoxLayout(self)
            layout.setContentsMargins(16, 16, 16, 16)
            layout.setSpacing(12)

            # Top Header Card
            header_layout = QVBoxLayout()
            title_lbl = QLabel("System Diagnostic Test Bench")
            title_font = QFont()
            title_font.setPointSize(14)
            title_font.setBold(True)
            title_lbl.setFont(title_font)
            header_layout.addWidget(title_lbl)

            subtitle_lbl = QLabel(
                "Executes comprehensive health checks across audio engines, subtitle formatters, "
                "AI runtime frameworks, model storage pipelines, and boundary detectors."
            )
            subtitle_lbl.setWordWrap(True)
            subtitle_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
            header_layout.addWidget(subtitle_lbl)
            layout.addLayout(header_layout)

            # Progress Bar
            self.progress_bar = QProgressBar()
            self.progress_bar.setRange(0, len(self.engine.items))
            self.progress_bar.setValue(0)
            self.progress_bar.setTextVisible(True)
            self.progress_bar.setFormat("%v / %m Tests Completed")
            layout.addWidget(self.progress_bar)

            # Category / Test Tree
            self.tree = QTreeWidget()
            self.tree.setHeaderLabels(["Test Name", "Status", "Duration", "Result Summary"])
            self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
            self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
            self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
            self.tree.setAlternatingRowColors(True)
            layout.addWidget(self.tree, 1)

            # Populate Tree Categories
            self.category_nodes: Dict[str, QTreeWidgetItem] = {}
            self.item_nodes: Dict[str, QTreeWidgetItem] = {}

            for cat in self.engine.CATEGORIES:
                cat_node = QTreeWidgetItem(self.tree, [cat, "", "", ""])
                f = cat_node.font(0)
                f.setBold(True)
                cat_node.setFont(0, f)
                cat_node.setExpanded(True)
                self.category_nodes[cat] = cat_node

            for it in self.engine.items:
                cat_node = self.category_nodes.get(it.category, self.tree.invisibleRootItem())
                node = QTreeWidgetItem(cat_node, [it.name, "Ready", "—", it.description])
                self.item_nodes[it.name] = node

            # Bottom Controls & Buttons
            bottom_layout = QHBoxLayout()

            self.status_lbl = QLabel("Ready to run diagnostics.")
            self.status_lbl.setStyleSheet("color: #94a3b8; font-size: 11px;")
            bottom_layout.addWidget(self.status_lbl)
            bottom_layout.addStretch()

            self.run_btn = QPushButton("▶ Run All Diagnostics")
            self.run_btn.setMinimumHeight(32)
            self.run_btn.clicked.connect(self.start_diagnostics)
            bottom_layout.addWidget(self.run_btn)

            self.stop_btn = QPushButton("Stop")
            self.stop_btn.setEnabled(False)
            self.stop_btn.clicked.connect(self.stop_diagnostics)
            bottom_layout.addWidget(self.stop_btn)

            self.export_btn = QPushButton("Copy Report")
            self.export_btn.clicked.connect(self.copy_report)
            bottom_layout.addWidget(self.export_btn)

            self.save_btn = QPushButton("Save Report to File...")
            self.save_btn.clicked.connect(self.save_report)
            bottom_layout.addWidget(self.save_btn)

            self.close_btn = QPushButton("Close")
            self.close_btn.clicked.connect(self.accept)
            bottom_layout.addWidget(self.close_btn)

            layout.addLayout(bottom_layout)

        def start_diagnostics(self):
            if self.worker_thread is not None:
                try:
                    if self.worker_thread.isRunning():
                        return
                except RuntimeError:
                    self.worker_thread = None

            self.run_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.progress_bar.setValue(0)
            self.status_lbl.setText("Running diagnostic tests...")

            # Reset tree display
            for it in self.engine.items:
                node = self.item_nodes.get(it.name)
                if node:
                    node.setText(1, "Pending")
                    node.setText(2, "—")
                    node.setForeground(1, QColor("#94a3b8"))

            self.worker_thread = QThread(self)
            self.worker = TestRunnerWorker(self.engine, include_dev_tests=include_dev_tests)
            self.worker.moveToThread(self.worker_thread)

            self.worker_thread.started.connect(self.worker.run)
            self.worker.item_updated.connect(self.on_item_updated)
            self.worker.finished.connect(self.worker_thread.quit)
            self.worker.finished.connect(self.worker.deleteLater)
            self.worker_thread.finished.connect(self.on_diagnostics_finished)
            self.worker_thread.finished.connect(self.worker_thread.deleteLater)

            self.worker_thread.start()

        def stop_diagnostics(self):
            if self.worker is not None:
                try:
                    self.worker.stop()
                except RuntimeError:
                    self.worker = None
                self.status_lbl.setText("Stopping tests...")
                self.stop_btn.setEnabled(False)

        def on_item_updated(self, item: DiagnosticItem):
            node = self.item_nodes.get(item.name)
            if not node:
                return

            node.setText(0, item.name)
            node.setText(1, item.status)
            node.setText(2, f"{item.duration_sec:.2f}s" if item.duration_sec > 0 else "—")
            node.setText(3, item.message or item.description)

            # Status Colors
            if item.status == "PASS":
                node.setForeground(1, QColor("#10b981"))  # Green
            elif item.status == "FAIL":
                node.setForeground(1, QColor("#ef4444"))  # Red
            elif item.status == "WARNING":
                node.setForeground(1, QColor("#f59e0b"))  # Amber
            elif item.status == "RUNNING":
                node.setForeground(1, QColor("#38bdf8"))  # Cyan/Blue
            else:
                node.setForeground(1, QColor("#94a3b8"))  # Slate Gray

            # Update overall progress
            completed_count = sum(1 for it in self.engine.items if it.status in ("PASS", "FAIL", "WARNING", "SKIP"))
            self.progress_bar.setValue(completed_count)

        def on_diagnostics_finished(self):
            self.run_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            passed = sum(1 for it in self.engine.items if it.status == "PASS")
            failed = sum(1 for it in self.engine.items if it.status == "FAIL")
            warn = sum(1 for it in self.engine.items if it.status == "WARNING")
            self.status_lbl.setText(f"Diagnostics complete: {passed} passed, {failed} failed, {warn} warnings.")
            self.worker = None
            self.worker_thread = None

        def copy_report(self):
            from PySide6.QtGui import QGuiApplication
            report_text = generate_diagnostic_report(self.engine)
            QGuiApplication.clipboard().setText(report_text)
            QMessageBox.information(
                self,
                "Report Copied",
                "The comprehensive system, pipeline, and diagnostic report has been copied to your clipboard.\n\n"
                "It includes host environment specifications, out-of-process worker status, and actionable troubleshooting guidance."
            )

        def save_report(self):
            from PySide6.QtWidgets import QFileDialog
            report_text = generate_diagnostic_report(self.engine)
            default_name = f"RTVS_Diagnostic_Report_{time.strftime('%Y%m%d_%H%M%S')}.txt"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Diagnostic Report",
                default_name,
                "Text Files (*.txt);;All Files (*)"
            )
            if file_path:
                try:
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(report_text)
                    QMessageBox.information(
                        self,
                        "Report Saved",
                        f"Diagnostic report successfully saved to:\n{file_path}"
                    )
                except Exception as exc:
                    QMessageBox.critical(
                        self,
                        "Error Saving Report",
                        f"Could not write diagnostic report to file:\n{exc}"
                    )

        def _cleanup_worker_thread(self):
            try:
                if self.worker is not None:
                    sig = getattr(self.worker, "item_updated", None)
                    if sig is not None:
                        try:
                            sig.disconnect(self.on_item_updated)
                        except Exception:
                            pass
                if self.worker_thread is not None:
                    sig_fin = getattr(self.worker_thread, "finished", None)
                    if sig_fin is not None:
                        try:
                            sig_fin.disconnect(self.on_diagnostics_finished)
                        except Exception:
                            pass
                    is_running = False
                    try:
                        is_running = self.worker_thread.isRunning()
                    except RuntimeError:
                        is_running = False

                    if is_running:
                        if self.worker is not None:
                            try:
                                self.worker.stop()
                            except RuntimeError:
                                pass
                        self.worker_thread.quit()
                        if not self.worker_thread.wait(2000):
                            wt = self.worker_thread
                            wk = self.worker
                            wt.setParent(None)
                            entry = (wt, wk)
                            _DETACHED_DIAGNOSTIC_THREADS.add(entry)
                            wt.finished.connect(lambda *_, e=entry: _DETACHED_DIAGNOSTIC_THREADS.discard(e))
                            wt.finished.connect(wt.deleteLater)
            except Exception:
                pass
            finally:
                self.worker = None
                self.worker_thread = None

        def done(self, result):
            self._cleanup_worker_thread()
            super().done(result)

        def reject(self):
            self._cleanup_worker_thread()
            super().reject()

        def closeEvent(self, event):
            self._cleanup_worker_thread()
            event.accept()

    return DiagnosticDialog(parent, include_dev_tests=include_dev_tests)
