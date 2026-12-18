"""Dialog launchers and external modal helpers for Radio & TV Story Segmenter."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from transcript_editor import FindReplaceDialog

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


class UiDialogLaunchersMixin:
    """Mixin providing dialog launcher methods for shortcuts, benchmarks, diagnostics, and plugins."""
    def open_project_dialog(self):
        """Prompt user to open a project file (*.rtvs)."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Project",
            self._dialog_directory(),
            "RadioTV Story Segmenter Projects (*.rtvs *.zip *.json);;Project Archives (*.zip);;Legacy Projects (*.json);;All Files (*.*)",
        )
        if file_path:
            try:
                directory = str(Path(file_path).resolve().parent)
                self.settings_store.setValue("last_open_directory", directory)
                self.settings_store.sync()
            except Exception:
                pass
            self.load_project_file(file_path, prompt=True, preserve_media=False)

    def open_find_dialog(self):
        """Display the Find and Replace dialog window pre-populated with search term."""
        is_sb = (
            getattr(self, "project_type", "standard") == "assembly"
            and getattr(self, "story_builder_workspace", None) is not None
        )
        ws = self.story_builder_workspace if is_sb else None
        target_edit = (
            getattr(ws, "script_editor", None)
            if is_sb
            else getattr(self, "transcript_view", None)
        )

        if not getattr(self, "find_dialog", None):
            self.find_dialog = FindReplaceDialog(target_edit, self)
        elif hasattr(self.find_dialog, "set_target_text_edit"):
            self.find_dialog.set_target_text_edit(target_edit)
        else:
            self.find_dialog.text_edit = target_edit

        search_term = ""
        if target_edit is not None:
            try:
                cursor = target_edit.textCursor()
                if cursor.hasSelection():
                    sel = str(cursor.selectedText() or "").strip()
                    if sel and "\u2029" not in sel and "\n" not in sel and "\r" not in sel and len(sel) <= 120:
                        search_term = sel
            except Exception:
                pass

        if not search_term:
            if is_sb and ws is not None:
                if hasattr(ws, "find_input") and ws.find_input is not None:
                    search_term = ws.find_input.text().strip()
            elif hasattr(self, "transcript_search_input") and self.transcript_search_input:
                search_term = self.transcript_search_input.text().strip()

        if search_term:
            self.find_dialog.find_input.setText(search_term)
            self.find_dialog.find_input.selectAll()
        else:
            self.find_dialog.find_input.selectAll()

        if hasattr(self.find_dialog, "_update_local_match_count"):
            self.find_dialog._update_local_match_count()

        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(self.find_dialog, get_ui_language(self))
        except Exception:
            pass
        if os.environ.get("RTVS_TEST_MODE"):
            self.find_dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        if self.find_dialog.isMinimized():
            self.find_dialog.showNormal()
        self.find_dialog.show()
        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                from PySide6.QtGui import QGuiApplication
                screens = QGuiApplication.screens()
                if screens and not any(s.availableGeometry().intersects(self.find_dialog.frameGeometry()) for s in screens):
                    center = self.frameGeometry().center()
                    self.find_dialog.move(
                        center.x() - self.find_dialog.width() // 2,
                        center.y() - self.find_dialog.height() // 2,
                    )
            except Exception:
                pass
            self.find_dialog.raise_()
            self.find_dialog.activateWindow()
            self.find_dialog.find_input.setFocus()

    def open_find_replace(self):
        """Display the Find and Replace dialog window (alias for open_find_dialog)."""
        return self.open_find_dialog()


    def show_shortcuts_dialog(self):
        """Display a searchable, dynamically generated reference table of all active shortcuts."""
        import html
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QLineEdit, QTextBrowser, QDialogButtonBox
        )
        from shortcuts.manager import ShortcutsManager
        from shortcuts.schema import format_sequence_display, _get_shortcuts_theme_mode

        mgr = getattr(self, "shortcuts_manager", None)
        if mgr is None:
            mgr = ShortcutsManager(getattr(self, "settings_store", None))

        dialog = QDialog(self)
        dialog.setWindowTitle("Keyboard Shortcuts Reference")
        dialog.resize(680, 580)
        dialog.setMinimumSize(540, 420)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        search_bar = QLineEdit(dialog)
        search_bar.setPlaceholderText("Search shortcuts by action name, key, or category...")
        search_bar.setClearButtonEnabled(True)
        layout.addWidget(search_bar)

        browser = QTextBrowser(dialog)
        browser.setOpenExternalLinks(False)
        layout.addWidget(browser)

        category_order = [
            "File & Project",
            "AI Pipeline & Tools",
            "Panels & Views",
            "Playback & Transport",
            "Story & Segment Editing",
            "Search & Transcript Tools",
            "Timeline & Navigation",
            "Help & Diagnostics",
        ]

        definitions = mgr.get_definitions()

        def render_html(query: str = "") -> str:
            query = query.strip().lower()
            theme_mode = _get_shortcuts_theme_mode()
            is_light = theme_mode == "light"

            bg_color = "#ffffff" if is_light else "#1e222b"
            text_color = "#1e293b" if is_light else "#e2e8f0"
            header_color = "#0969da" if is_light else "#58a6ff"
            border_color = "#e2e8f0" if is_light else "#334155"
            th_border = "#94a3b8" if is_light else "#475569"
            kbd_bg = "#f1f5f9" if is_light else "#2b303c"
            kbd_border = "#cbd5e1" if is_light else "#4f5666"
            kbd_text = "#0f172a" if is_light else "#f1f5f9"
            desc_color = "#64748b" if is_light else "#94a3b8"

            grouped = {}
            for defn in definitions:
                cur_seq = mgr.get_current_shortcut(defn.action_id)
                disp_seq = format_sequence_display(cur_seq) if (cur_seq and cur_seq != "None") else "Unassigned"

                if query:
                    searchable = f"{defn.name} {defn.category} {defn.description} {disp_seq}".lower()
                    if query not in searchable:
                        continue

                grouped.setdefault(defn.category, []).append((defn, disp_seq))

            if not grouped:
                return (
                    f"<body style='font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Arial, sans-serif; "
                    f"font-size: 13px; color: {text_color}; background-color: {bg_color}; padding: 20px; text-align: center;'>"
                    f"<p style='color: {desc_color}; margin-top: 40px; font-size: 14px;'>"
                    f"No shortcuts found matching \"<b>{html.escape(query)}</b>\".</p></body>"
                )

            html_parts = [
                f"""
                <style>
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                        font-size: 13px;
                        color: {text_color};
                        background-color: {bg_color};
                        padding: 12px;
                        margin: 0;
                    }}
                    table {{
                        width: 100%;
                        border-collapse: collapse;
                        margin-bottom: 20px;
                    }}
                    th {{
                        text-align: left;
                        padding: 6px 8px;
                        border-bottom: 2px solid {th_border};
                        font-weight: 600;
                        color: {text_color};
                    }}
                    td {{
                        padding: 6px 8px;
                        border-bottom: 1px solid {border_color};
                        vertical-align: middle;
                    }}
                    kbd {{
                        background-color: {kbd_bg};
                        border: 1px solid {kbd_border};
                        border-radius: 4px;
                        padding: 2px 7px;
                        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
                        font-size: 12px;
                        color: {kbd_text};
                        white-space: nowrap;
                    }}
                    h3 {{
                        margin-top: 14px;
                        margin-bottom: 8px;
                        color: {header_color};
                        font-size: 14px;
                        font-weight: 600;
                    }}
                    .desc {{
                        color: {desc_color};
                        font-size: 11px;
                        margin-top: 2px;
                    }}
                    .unassigned {{
                        color: {desc_color};
                        font-style: italic;
                    }}
                </style>
                <body>
                """
            ]

            all_cats = list(category_order)
            for c in grouped.keys():
                if c not in all_cats:
                    all_cats.append(c)

            for cat in all_cats:
                items = grouped.get(cat)
                if not items:
                    continue
                html_parts.append(f"<h3>{html.escape(cat)}</h3>")
                html_parts.append("<table>")
                html_parts.append("<thead><tr><th style='width: 60%;'>Action</th><th style='width: 40%;'>Shortcut</th></tr></thead>")
                html_parts.append("<tbody>")
                for defn, disp_seq in items:
                    desc_html = f"<div class='desc'>{html.escape(defn.description)}</div>" if defn.description else ""
                    if disp_seq == "Unassigned":
                        key_html = "<span class='unassigned'>Unassigned</span>"
                    else:
                        key_html = f"<kbd>{html.escape(disp_seq)}</kbd>"
                    html_parts.append(
                        f"<tr><td><b>{html.escape(defn.name)}</b>{desc_html}</td><td>{key_html}</td></tr>"
                    )
                html_parts.append("</tbody></table>")

            html_parts.append("</body>")
            return "".join(html_parts)

        browser.setHtml(render_html())
        search_bar.textChanged.connect(lambda txt: browser.setHtml(render_html(txt)))

        button_box = QDialogButtonBox(dialog)
        customize_btn = button_box.addButton("Customize Shortcuts...", QDialogButtonBox.ButtonRole.ActionRole)
        close_btn = button_box.addButton(QDialogButtonBox.StandardButton.Close)

        def _open_customize():
            dialog.accept()
            self.open_preferences_dialog(initial_category="Keyboard Shortcuts")

        customize_btn.clicked.connect(_open_customize)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(button_box)

        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(dialog, get_ui_language(self))
        except Exception:
            pass
        search_bar.setFocus()
        dialog.exec()

    def show_diagnostic_test_bench(self):
        """Open the interactive System Diagnostic Test Bench dialog."""
        try:
            from test_runner import create_diagnostic_dialog
            dlg = create_diagnostic_dialog(parent=self)
            dlg.exec()
        except Exception as exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(
                self,
                "Diagnostic Test Bench Error",
                f"Failed to launch the Diagnostic Test Bench dialog:\n\n{exc}"
            )

    def show_performance_benchmark(self):
        """Open the interactive System Performance & Speed Benchmark dialog."""
        try:
            from benchmark import create_benchmark_dialog
            dlg = create_benchmark_dialog(parent=self)
            dlg.exec()
        except Exception as exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(
                self,
                "Performance Benchmark Error",
                f"Failed to launch the Performance Benchmark dialog:\n\n{exc}"
            )

    def open_plugins_manager(self):
        """Open the Plugin Manager dialog to enable, disable, or inspect plugins."""
        if not hasattr(self, "plugin_manager"):
            return
        from plugins.manager import PluginManagerDialog
        dlg = PluginManagerDialog(self.plugin_manager, self)
        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(dlg, get_ui_language(self))
        except Exception:
            pass
        dlg.exec()
        self.refresh_plugin_menus()

    def open_id3_tag_editor(self, mp3_path: str | None = None):
        """Open the ID3 Tag Editor dialog to view and edit MP3 audio metadata."""
        try:
            from id3_editor import ID3TagEditorDialog
            dlg = ID3TagEditorDialog(parent=self, mp3_path=mp3_path)
            try:
                from ui_i18n import get_ui_language, localize_widget_tree
                localize_widget_tree(dlg, get_ui_language(self))
            except Exception:
                pass
            dlg.exec()
        except Exception as exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(
                self,
                "ID3 Tag Editor Error",
                f"Failed to launch the ID3 Tag Editor dialog:\n\n{exc}"
            )


    def open_youtube_publish_dialog(self, story=None):
        """Open the YouTube video publishing dialog or export view from the YouTube plugin."""
        if hasattr(self, "plugin_manager") and self.plugin_manager.is_plugin_enabled("youtube"):
            if hasattr(self, "open_unified_export_dialog"):
                initial_scope = "selected_stories" if story is not None else None
                self.open_unified_export_dialog(initial_scope=initial_scope, initial_dest="youtube")
                return
            plugin = self.plugin_manager.plugins.get("youtube")
            if plugin and hasattr(plugin, "open_publish_dialog"):
                plugin.open_publish_dialog()
                return
        QMessageBox.information(
            self,
            "YouTube Plugin Required",
            "The YouTube Video Publisher plugin is not enabled or not loaded.\n"
            "You can enable it under Tools > Manage Plugins & Add-ons...",
        )

    def open_wordpress_publish_dialog(self, story=None):
        """Open the WordPress direct publish dialog from the WordPress plugin."""
        if hasattr(self, "plugin_manager") and self.plugin_manager.is_plugin_enabled("wordpress"):
            plugin = self.plugin_manager.plugins.get("wordpress")
            if plugin and hasattr(plugin, "open_publish_dialog"):
                if story is None and hasattr(self, "stories") and hasattr(self, "current_selected_story_indices"):
                    sel = getattr(self, "current_selected_story_indices", [])
                    if sel and 0 <= sel[0] < len(self.stories):
                        story = self.stories[sel[0]]
                plugin.open_publish_dialog(parent=self, story=story)
                return
        QMessageBox.information(
            self,
            "WordPress Plugin Required",
            "The WordPress Publisher plugin is not enabled or not loaded.\n"
            "You can enable it under Tools > Manage Plugins & Add-ons...",
        )

    def open_loudness_normalization_dialog(self):
        """Open the Audio Loudness Normalization & Telemetry modal dialog."""
        from dialogs import AudioLoudnessNormalizationDialog
        dlg = AudioLoudnessNormalizationDialog(self)
        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(dlg, get_ui_language(self))
        except Exception:
            pass
        dlg.exec()

    def _style_word_count_status_button(self, mode: Optional[str] = None) -> None:
        """Apply subtle, theme-aware styling to the clickable status-bar word count readout."""
        btn = getattr(self, "word_count_status_btn", None)
        if btn is None:
            return
        theme = mode or getattr(self, "theme_mode", "dark") or "dark"
        if theme == "light":
            fg = "#475569"
            hover_bg = "rgba(30, 41, 59, 0.08)"
            hover_fg = "#0f172a"
        elif theme == "high_contrast":
            fg = "#ffff00"
            hover_bg = "#222222"
            hover_fg = "#ffffff"
        else:
            fg = "#9aa4b2"
            hover_bg = "rgba(255, 255, 255, 0.08)"
            hover_fg = "#f0f0f0"
        btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; color: {fg}; "
            f"padding: 1px 8px; font-size: 11px; font-weight: 500; }}"
            f"QPushButton:hover {{ background: {hover_bg}; color: {hover_fg}; border-radius: 3px; }}"
        )

    def compute_active_word_count_summary(self):
        """Compute live WordCountSummary for whichever workspace mode (Standard or Story Builder) is active."""
        from word_count_stats import (
            compute_standard_word_stats,
            compute_story_builder_word_stats,
        )

        is_sb = (
            getattr(self, "project_type", "standard") == "assembly"
            and getattr(self, "story_builder_workspace", None) is not None
        )
        if is_sb:
            ws = self.story_builder_workspace
            proj = ws.get_project() if hasattr(ws, "get_project") else getattr(self, "assembly_project", None)
            clips = list(getattr(proj, "clips", []) or []) if proj is not None else []
            wpm = float(getattr(proj, "narration_wpm", 150.0) or 150.0) if proj is not None else 150.0
            sel_runs = None
            sel_tl_range = None
            ed = getattr(ws, "script_editor", None)
            if ed is not None:
                try:
                    cur = ed.textCursor()
                    if cur.hasSelection():
                        sel_runs = ed.extract_runs_from_range(cur.selectionStart(), cur.selectionEnd())
                        if hasattr(ed, "selected_timeline_range"):
                            sel_tl_range = ed.selected_timeline_range()
                except Exception:
                    sel_runs = None
                    sel_tl_range = None
            return compute_story_builder_word_stats(
                clips,
                narration_wpm=wpm,
                selection_runs=sel_runs,
                selection_timeline_range=sel_tl_range,
            )

        # Standard View
        tv = getattr(self, "transcript_view", None)
        sel_bounds = None
        sel_text = ""
        cmap = None
        if tv is not None:
            cmap = getattr(tv, "char_timestamp_map", None)
            try:
                cur = tv.textCursor()
                if cur.hasSelection():
                    sel_bounds = (cur.selectionStart(), cur.selectionEnd())
                    sel_text = cur.selectedText() or ""
            except Exception:
                sel_bounds = None
                sel_text = ""

        active_story = None
        stories = getattr(self, "stories", None) or []
        sel_indices = getattr(self, "current_selected_story_indices", None) or []
        if sel_indices and 0 <= sel_indices[0] < len(stories):
            active_story = stories[sel_indices[0]]

        speaker_resolver = getattr(self, "get_effective_speaker_name", None)
        return compute_standard_word_stats(
            getattr(self, "transcript", None),
            speaker_resolver=speaker_resolver,
            char_timestamp_map=cmap,
            selection_bounds=sel_bounds,
            selected_plain_text=sel_text,
            active_story=active_story,
            fallback_duration=float(getattr(self, "duration", 0.0) or 0.0),
        )

    def schedule_word_count_update(self, delay_ms: int = 120) -> None:
        """Debounce status-bar word count refreshes during selection dragging or typing."""
        if getattr(self, "_is_closing", False):
            return
        if not getattr(self, "show_word_count", True):
            btn = getattr(self, "word_count_status_btn", None)
            if btn is not None and btn.isVisible():
                btn.setVisible(False)
            return
        if delay_ms <= 0:
            self.update_word_count_status_bar()
            return
        from PySide6.QtCore import QTimer
        timer = getattr(self, "_word_count_timer", None)
        if timer is None:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(self.update_word_count_status_bar)
            self._word_count_timer = timer
        timer.start(max(10, int(delay_ms)))

    def update_word_count_status_bar(self) -> None:
        """Refresh the compact clickable status-bar word count readout."""
        btn = getattr(self, "word_count_status_btn", None)
        if btn is None:
            return
        if not getattr(self, "show_word_count", True):
            btn.setVisible(False)
            return
        try:
            from word_count_stats import format_status_bar_word_count
            try:
                from ui_i18n import get_ui_language
                ui_lang = get_ui_language(self)
            except Exception:
                ui_lang = "en"
            summary = self.compute_active_word_count_summary()
            label = format_status_bar_word_count(summary, lang=ui_lang)
        except Exception:
            label = ""
        if label:
            btn.setText(label)
            btn.setVisible(True)
        else:
            btn.setText("")
            btn.setVisible(False)

    def toggle_word_count(self, checked: bool) -> None:
        """Toggle live status-bar word count visibility and persist the setting."""
        self.show_word_count = bool(checked)
        if hasattr(self, "settings_store") and self.settings_store is not None:
            self.settings_store.setValue("show_word_count", "true" if self.show_word_count else "false")
        act = getattr(self, "show_word_count_action", None)
        if act is not None and act.isChecked() != self.show_word_count:
            act.blockSignals(True)
            act.setChecked(self.show_word_count)
            act.blockSignals(False)
        self.update_word_count_status_bar()

    def open_word_count_dialog(self) -> None:
        """Open the Word Count & Timing breakdown dialog for the active mode."""
        from word_count_dialog import WordCountDialog
        summary = self.compute_active_word_count_summary()
        dlg = WordCountDialog(summary, parent=self)
        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(dlg, get_ui_language(self))
        except Exception:
            pass
        if os.environ.get("RTVS_TEST_MODE"):
            dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
            dlg.show()
            dlg.close()
            return
        dlg.exec()



