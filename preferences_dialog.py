"""Radio & TV Story Segmenter — Preferences Modal Dialog.

Provides the multi-category Preferences dialog shell, navigation list,
custom defaults saving, category reset wiring, and settings persistence.
"""

import logging
import os
from typing import Optional
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QStackedWidget, QPushButton, QDialogButtonBox, QMessageBox, QLabel,
    QLineEdit, QWidget, QComboBox, QTableWidget, QScrollArea, QFrame
)

from prs_shared import APP_DISPLAY_NAME, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, set_models_storage_dir
from core_utils import make_dialog_maximizable, apply_window_titlebar_theme, get_active_theme_mode
from preferences_reset import RestoreSelectedSettingsDialog, PreferencesResetMixin
from preferences_tabs_core import (
    build_general_tab, build_shortcuts_tab, build_audio_hardware_tab,
    build_updates_tab, build_ai_models_tab, build_gpu_tab
)
from preferences_tabs_media import (
    build_playback_timeline_tab, build_detection_tab, build_batch_tab,
    build_cleanup_tab, build_youtube_tab
)
from preferences_tab_daw import build_external_editors_tab
from preferences_tab_story_builder import build_story_builder_tab
from preferences_tab_show_profiles import build_show_profiles_tab

logger = logging.getLogger(__name__)


class PreferencesDialogMixin(PreferencesResetMixin):
    """Provides the main open_preferences_dialog method and settings persistence."""

    def open_preferences_dialog(self, initial_category="General", modal=False):
        """Open the multi-category Preferences dialog as a non-modal floating inspector."""
        if not isinstance(initial_category, str):
            initial_category = "General"

        existing = getattr(self, "_active_preferences_dialog", None)
        if existing is not None and existing.isVisible():
            if hasattr(existing, "_select_category"):
                existing._select_category(initial_category)
            if existing.isMinimized():
                existing.showNormal()
            if not os.environ.get("RTVS_TEST_MODE"):
                existing.raise_()
                existing.activateWindow()
            return existing

        dialog = QDialog(self)
        if os.environ.get("RTVS_TEST_MODE"):
            dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        dialog.setWindowTitle(f"Preferences — {APP_DISPLAY_NAME}")
        dialog.resize(1060, 660)
        dialog.setMinimumSize(720, 480)
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        dialog.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        dialog._stay_on_top = False
        make_dialog_maximizable(dialog)
        apply_window_titlebar_theme(dialog)

        main_layout = QVBoxLayout(dialog)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # Header bar with description and Pin on Top toggle
        hdr_row = QHBoxLayout()
        hdr_row.setContentsMargins(0, 0, 0, 0)
        hdr_row.setSpacing(8)

        desc = QLabel(
            "<b>Preferences</b> — Configure application appearance, audio hardware, shortcuts, and processing models."
        )
        desc.setWordWrap(True)
        hdr_row.addWidget(desc, 1)

        theme_mode = get_active_theme_mode("dark")
        if theme_mode == "light":
            b_bg, b_fg, b_bd, h_bg, h_fg = "#e3e6ea", "#2e74b5", "#2e74b5", "#2e74b5", "#ffffff"
        elif theme_mode == "high_contrast":
            b_bg, b_fg, b_bd, h_bg, h_fg = "#000000", "#ffff00", "#ffff00", "#ffff00", "#000000"
        else:
            b_bg, b_fg, b_bd, h_bg, h_fg = "#1e293b", "#38bdf8", "#0284c7", "#0284c7", "#ffffff"

        hdr_btn_qss = (
            f"QPushButton {{ background-color: {b_bg}; color: {b_fg}; border: 1px solid {b_bd}; border-radius: 4px; padding: 3px 10px; font-size: 11px; font-weight: 500; }}\n"
            f"QPushButton:hover {{ background-color: {h_bg}; color: {h_fg}; }}\n"
            f"QPushButton:checked {{ background-color: {h_bg}; color: {h_fg}; font-weight: bold; }}"
        )

        float_btn = QPushButton("Pin on Top", dialog)
        float_btn.setCheckable(True)
        float_btn.setToolTip(
            "This window is non-modal so you can freely interact with the main window and edit transcripts. "
            "Toggle 'Pin on Top' to keep this window above the main window while adjusting settings."
        )
        float_btn.setStyleSheet(hdr_btn_qss)

        def toggle_float_mode(pinned: Optional[bool] = None):
            if pinned is None:
                pinned = not getattr(dialog, "_stay_on_top", False)
            dialog._stay_on_top = bool(pinned)
            float_btn.blockSignals(True)
            float_btn.setChecked(dialog._stay_on_top)
            float_btn.setText("Pinned on Top" if dialog._stay_on_top else "Pin on Top")
            float_btn.blockSignals(False)
            was_visible = dialog.isVisible()
            dialog.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, dialog._stay_on_top)
            if was_visible:
                dialog.show()
                apply_window_titlebar_theme(dialog)
                if not os.environ.get("RTVS_TEST_MODE"):
                    dialog.raise_()
                    dialog.activateWindow()

        float_btn.toggled.connect(toggle_float_mode)
        hdr_row.addWidget(float_btn)
        main_layout.addLayout(hdr_row)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        # Left navigation column with real-time settings search filter
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(6)

        search_input = QLineEdit(dialog)
        search_input.setPlaceholderText("Search settings...")
        search_input.setClearButtonEnabled(True)
        search_input.setMinimumWidth(220)
        search_input.setMaximumWidth(250)
        search_input.setToolTip("Type to search settings and filter category tabs.")

        cat_list = QListWidget(dialog)
        cat_list.setMinimumWidth(220)
        cat_list.setMaximumWidth(250)
        categories = [
            "General", "Show Profiles", "Keyboard Shortcuts", "Audio Settings", "Updates & GitHub",
            "AI Models", "GPU Acceleration", "Playback & Timeline", "Story Builder",
            "External Audio & Video Editors", "Detection", "Batch Processing", "Cleanup Data"
        ]
        show_wp = hasattr(self, "plugin_manager") and self.plugin_manager and self.plugin_manager.is_plugin_enabled("wordpress")
        show_yt = hasattr(self, "plugin_manager") and self.plugin_manager and self.plugin_manager.is_plugin_enabled("youtube")
        if show_wp:
            categories.append("WordPress")
        if show_yt:
            categories.append("YouTube")

        for cat in categories:
            cat_list.addItem(QListWidgetItem(cat))

        left_col.addWidget(search_input)
        left_col.addWidget(cat_list, 1)
        content_layout.addLayout(left_col)

        dialog.search_input = search_input
        dialog.cat_list = cat_list

        # Right stacked pages
        stack = QStackedWidget(dialog)
        live_widgets = {}

        def _add_custom_defaults_btn(layout, cat_title, cat_ids=None):
            row = QHBoxLayout()
            btn = QPushButton("Save as Custom Defaults")
            btn.setToolTip(f"Save current {cat_title} settings as your custom defaults.")
            def _save_custom():
                _save_preferences(close_dialog=False)
                QMessageBox.information(dialog, "Custom Defaults Saved", f"Current {cat_title} settings have been saved as your custom defaults.")
            btn.clicked.connect(_save_custom)
            row.addWidget(btn)

            if cat_ids:
                rst_btn = QPushButton("Restore Category Defaults")
                rst_btn.setToolTip(f"Reset {cat_title} settings back to system factory defaults.")
                def _restore_cat():
                    self.apply_settings_reset(cat_ids, live_widgets=live_widgets)
                    self.settings_store.sync()
                    QMessageBox.information(dialog, "Category Defaults Restored", f"Default settings for {cat_title} have been restored.")
                rst_btn.clicked.connect(_restore_cat)
                row.addWidget(rst_btn)

            row.addStretch()
            layout.addLayout(row)

        def _wrap_page_scroll(page: QWidget) -> QWidget:
            """Wrap vertical form preference pages in a borderless scroll area so no controls clip at minimum size."""
            if page is None or isinstance(page, QScrollArea):
                return page
            scroll = QScrollArea(dialog)
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            scroll.setWidget(page)
            return scroll

        # Build Core Tabs (Shortcuts keeps its own full-height self-scrolling QTableWidget)
        stack.addWidget(_wrap_page_scroll(build_general_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_show_profiles_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(build_shortcuts_tab(self, dialog, live_widgets))
        stack.addWidget(_wrap_page_scroll(build_audio_hardware_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_updates_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_ai_models_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_gpu_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))

        # Build Media & Processing Tabs
        stack.addWidget(_wrap_page_scroll(build_playback_timeline_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_story_builder_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_external_editors_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_detection_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_batch_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))
        stack.addWidget(_wrap_page_scroll(build_cleanup_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))

        # Build Plugin Tabs
        page_wp = None
        if show_wp and hasattr(self, "plugin_manager") and self.plugin_manager:
            wp_plugin = self.plugin_manager.plugins.get("wordpress")
            if wp_plugin and hasattr(wp_plugin, "get_preferences_widget"):
                page_wp = wp_plugin.get_preferences_widget(dialog)
                if page_wp and page_wp.layout():
                    _add_custom_defaults_btn(page_wp.layout(), "WordPress Connection")
                stack.addWidget(_wrap_page_scroll(page_wp))

        if show_yt:
            stack.addWidget(_wrap_page_scroll(build_youtube_tab(self, dialog, live_widgets, _add_custom_defaults_btn)))

        content_layout.addWidget(stack, 1)
        main_layout.addLayout(content_layout)

        # Real-time search indexing and filtering across category pages
        category_search_cache = {}

        def _build_search_cache():
            for idx in range(len(categories)):
                cat_name = categories[idx]
                page_widget = stack.widget(idx) if idx < stack.count() else None
                tokens = [cat_name]
                if page_widget is not None:
                    for w in page_widget.findChildren(QWidget):
                        if hasattr(w, "text") and callable(w.text):
                            try:
                                t = w.text()
                                if t and len(t) < 300:
                                    tokens.append(t)
                            except Exception:
                                pass
                        if hasattr(w, "title") and callable(w.title):
                            try:
                                t = w.title()
                                if t:
                                    tokens.append(t)
                            except Exception:
                                pass
                        if hasattr(w, "toolTip") and callable(w.toolTip):
                            try:
                                tt = w.toolTip()
                                if tt and len(tt) < 300:
                                    tokens.append(tt)
                            except Exception:
                                pass
                        if isinstance(w, QComboBox):
                            try:
                                for j in range(w.count()):
                                    tokens.append(w.itemText(j))
                            except Exception:
                                pass
                        if isinstance(w, QTableWidget):
                            try:
                                for r in range(min(w.rowCount(), 100)):
                                    for c in range(w.columnCount()):
                                        it = w.item(r, c)
                                        if it and it.text():
                                            tokens.append(it.text())
                            except Exception:
                                pass
                        if isinstance(w, QLineEdit):
                            try:
                                ph = w.placeholderText()
                                if ph:
                                    tokens.append(ph)
                            except Exception:
                                pass
                category_search_cache[idx] = " ".join(tokens).lower()

        _build_search_cache()

        def _on_search_text_changed(text: str):
            query = text.strip().lower()
            first_match_idx = None
            for idx in range(cat_list.count()):
                item = cat_list.item(idx)
                orig_name = categories[idx]
                if not query:
                    item.setHidden(False)
                    item.setText(orig_name)
                    continue

                cache_text = category_search_cache.get(idx, orig_name.lower())
                match_count = cache_text.count(query)
                if match_count > 0:
                    item.setHidden(False)
                    item.setText(f"{orig_name} ({match_count})")
                    if first_match_idx is None:
                        first_match_idx = idx
                else:
                    item.setHidden(True)
                    item.setText(orig_name)

            if query:
                current_idx = cat_list.currentRow()
                curr_item = cat_list.item(current_idx) if current_idx >= 0 else None
                if curr_item is None or curr_item.isHidden():
                    if first_match_idx is not None:
                        cat_list.setCurrentRow(first_match_idx)
            else:
                current_idx = cat_list.currentRow()
                if current_idx < 0:
                    cat_list.setCurrentRow(0)

        search_input.textChanged.connect(_on_search_text_changed)

        orig_search_key_press = search_input.keyPressEvent
        def _search_key_press(event):
            if event.key() == Qt.Key.Key_Escape and search_input.text():
                search_input.clear()
                event.accept()
                return
            if event.key() == Qt.Key.Key_Down:
                cat_list.setFocus()
                event.accept()
                return
            orig_search_key_press(event)
        search_input.keyPressEvent = _search_key_press

        # Switch page on category selection
        cat_list.currentRowChanged.connect(stack.setCurrentIndex)
        aliases = {
            "general": "general",
            "show": "show profiles",
            "shows": "show profiles",
            "profile": "show profiles",
            "profiles": "show profiles",
            "show profile": "show profiles",
            "show profiles": "show profiles",
            "shortcuts": "keyboard shortcuts",
            "shortcut": "keyboard shortcuts",
            "keyboard": "keyboard shortcuts",
            "keys": "keyboard shortcuts",
            "hotkeys": "keyboard shortcuts",
            "key": "keyboard shortcuts",
            "keyboard shortcuts": "keyboard shortcuts",
            "audio": "audio settings",
            "sound": "audio settings",
            "audio hardware": "audio settings",
            "updates": "updates & github",
            "github": "updates & github",
            "models": "ai models",
            "ai": "ai models",
            "ai models": "ai models",
            "gpu": "gpu acceleration",
            "cuda": "gpu acceleration",
            "gpu acceleration": "gpu acceleration",
            "playback": "playback & timeline",
            "timeline": "playback & timeline",
            "external": "external audio & video editors",
            "editors": "external audio & video editors",
            "daw": "external audio & video editors",
            "reaper": "external audio & video editors",
            "nle": "external audio & video editors",
            "external audio & video editors": "external audio & video editors",
            "detection": "detection",
            "detect": "detection",
            "batch": "batch processing",
            "cleanup": "cleanup data",
            "cleanup data": "cleanup data",
            "purge": "cleanup data",
            "clear": "cleanup data",
            "cache": "cleanup data",
            "wordpress": "wordpress",
            "youtube": "youtube",
        }
        def _select_category_in_list(cat_name: str):
            requested = str(cat_name).strip().lower() if cat_name else "general"
            target = aliases.get(requested, requested)
            for i, c in enumerate(categories):
                if c.lower() == target or c.lower().startswith(target):
                    if search_input.text():
                        search_input.clear()
                    cat_list.setCurrentRow(i)
                    return True
            return False

        dialog._select_category = _select_category_in_list
        _select_category_in_list(initial_category)

        # Dialog bottom bar
        bottom_bar = QHBoxLayout()
        restore_sel_btn = QPushButton("Restore System Defaults…")
        restore_sel_btn.setToolTip("Select specific settings and categories to restore to system factory defaults.")
        bottom_bar.addWidget(restore_sel_btn)
        bottom_bar.addStretch()

        btn_box = QDialogButtonBox(dialog)
        save_btn = btn_box.addButton("Save", QDialogButtonBox.ButtonRole.AcceptRole)
        apply_btn = btn_box.addButton("Apply", QDialogButtonBox.ButtonRole.ApplyRole)
        close_btn = btn_box.addButton("Close", QDialogButtonBox.ButtonRole.RejectRole)
        bottom_bar.addWidget(btn_box)
        main_layout.addLayout(bottom_bar)

        def _open_restore_selected_dialog():
            sel_dlg = RestoreSelectedSettingsDialog(
                parent=dialog,
                on_restore_selected=lambda chosen_ids: (
                    self.apply_settings_reset(chosen_ids, live_widgets=live_widgets),
                    self.settings_store.sync()
                )
            )
            sel_dlg.exec()

        restore_sel_btn.clicked.connect(_open_restore_selected_dialog)

        def _save_preferences(*args, close_dialog=True):
            # Save Keyboard Shortcuts
            page_shortcuts = live_widgets.get("page_shortcuts")
            if page_shortcuts is not None:
                page_shortcuts.save_shortcuts()
                if hasattr(self, "shortcuts_manager") and self.shortcuts_manager:
                    self.shortcuts_manager.apply_to_window(self)

            # Save General
            theme_combo = live_widgets.get("theme_combo")
            if theme_combo:
                new_theme = theme_combo.currentText()
                self.settings_store.setValue("theme_mode", new_theme)
                self.set_theme(new_theme)
                apply_window_titlebar_theme(dialog)

            font_scale_spin = live_widgets.get("font_scale_spin")
            if font_scale_spin:
                new_scale = float(font_scale_spin.value()) / 100.0
                if hasattr(self, "_apply_transcript_font_scale"):
                    self._apply_transcript_font_scale(new_scale, persist=True)
                else:
                    self.transcript_font_scale = new_scale
                    self.settings_store.setValue("transcript_font_scale", new_scale)

            lang_combo = live_widgets.get("lang_combo")
            if lang_combo:
                new_lang = lang_combo.currentData()
                if new_lang and new_lang != getattr(self, "language", "en"):
                    self.set_language(new_lang, persist=True)
            startup_combo = live_widgets.get("startup_combo")
            if startup_combo:
                new_startup = startup_combo.currentData()
                if hasattr(self, "set_startup_project_mode"):
                    self.set_startup_project_mode(new_startup)
                else:
                    self.startup_project_mode = new_startup
                    self.settings_store.setValue("startup_project_mode", new_startup)

            proj_dir_edit = live_widgets.get("proj_dir_edit")
            if proj_dir_edit:
                self.default_project_directory = proj_dir_edit.text().strip()
                self.settings_store.setValue("default_project_directory", self.default_project_directory)

            save_with_media_chk = live_widgets.get("save_with_media_chk")
            if save_with_media_chk:
                self.settings_store.setValue("save_project_with_media", "true" if save_with_media_chk.isChecked() else "false")

            bundle_folder_chk = live_widgets.get("bundle_folder_chk")
            if bundle_folder_chk:
                self.settings_store.setValue("create_project_subfolders", "true" if bundle_folder_chk.isChecked() else "false")

            ingest_mode_combo = live_widgets.get("ingest_mode_combo")
            if ingest_mode_combo:
                chosen_ingest_mode = ingest_mode_combo.currentData()
                self.settings_store.setValue("media_ingest_mode", chosen_ingest_mode)
                self.settings_store.setValue("copy_media_to_project_folder", "true" if chosen_ingest_mode == "copy" else "false")

            single_instance_combo = live_widgets.get("single_instance_combo")
            if single_instance_combo:
                self.settings_store.setValue("single_instance_mode", single_instance_combo.currentData())

            autosave_spin = live_widgets.get("autosave_spin")
            if autosave_spin:
                self.auto_save_minutes = autosave_spin.value()
                self.settings_store.setValue("auto_save_minutes", self.auto_save_minutes)
                self.update_auto_save_timer()

            open_comments_chk = live_widgets.get("open_comments_chk")
            if open_comments_chk:
                self.settings_store.setValue("open_comments_on_launch", "true" if open_comments_chk.isChecked() else "false")

            show_highlights_chk = live_widgets.get("show_highlights_chk")
            if show_highlights_chk:
                new_show_hl = show_highlights_chk.isChecked()
                self.settings_store.setValue("show_comment_highlights", "true" if new_show_hl else "false")
                if hasattr(self, "toggle_comment_highlights"):
                    self.toggle_comment_highlights(new_show_hl)

            show_speaker_chk = live_widgets.get("show_speaker_chk")
            if show_speaker_chk:
                new_show_spk = show_speaker_chk.isChecked()
                self.settings_store.setValue("show_speaker_labels", "true" if new_show_spk else "false")
                self.show_speaker_labels = new_show_spk
                if hasattr(self, "show_speaker_labels_action"):
                    self.show_speaker_labels_action.setChecked(new_show_spk)

            colorize_speakers_chk = live_widgets.get("colorize_speakers_chk")
            if colorize_speakers_chk:
                new_col_spk = colorize_speakers_chk.isChecked()
                self.settings_store.setValue("colorize_speaker_labels", "true" if new_col_spk else "false")
                self.colorize_speaker_labels = new_col_spk
                if hasattr(self, "colorize_speaker_labels_action"):
                    self.colorize_speaker_labels_action.setChecked(new_col_spk)

            show_timestamps_chk = live_widgets.get("show_timestamps_chk")
            if show_timestamps_chk:
                new_show_ts = show_timestamps_chk.isChecked()
                self.settings_store.setValue("show_timestamps", "true" if new_show_ts else "false")
                self.show_timestamps = new_show_ts
                if hasattr(self, "show_timestamps_action"):
                    self.show_timestamps_action.setChecked(new_show_ts)

            show_millis_chk = live_widgets.get("show_millis_chk")
            if show_millis_chk:
                new_show_ms = show_millis_chk.isChecked()
                self.settings_store.setValue("show_milliseconds", "true" if new_show_ms else "false")
                self.show_milliseconds = new_show_ms
                if hasattr(self, "show_milliseconds_action"):
                    self.show_milliseconds_action.setChecked(new_show_ms)

            min_words_spin = live_widgets.get("min_words_spin")
            if min_words_spin:
                new_min_words = min_words_spin.value()
                self.settings_store.setValue("min_words_per_paragraph", new_min_words)
                self.min_words_per_paragraph = new_min_words

            if hasattr(self, "render_transcript"):
                self.render_transcript()

            # Save Audio Hardware with stream safety guard
            audio_dev_combo = live_widgets.get("audio_dev_combo")
            vol_slider = live_widgets.get("vol_slider")
            if audio_dev_combo and vol_slider:
                new_dev = audio_dev_combo.currentText()
                new_vol = vol_slider.value()
                self.settings_store.setValue("audio_output_device", new_dev)
                self.settings_store.setValue("audio_output_volume", new_vol)
                if hasattr(self, "apply_audio_output_device"):
                    try:
                        self.apply_audio_output_device(new_dev, new_vol / 100.0)
                    except Exception as dev_err:
                        logger.warning(f"Error applying audio output device '{new_dev}': {dev_err}")

            # Save Audio Loudness Normalization & Auto-Boost
            auto_norm_chk = live_widgets.get("auto_norm_chk")
            if auto_norm_chk is not None:
                self.settings_store.setValue("auto_loudness_normalization", "true" if auto_norm_chk.isChecked() else "false")
            target_standard_combo = live_widgets.get("target_standard_combo")
            if target_standard_combo is not None:
                data = target_standard_combo.currentData()
                if isinstance(data, dict):
                    self.settings_store.setValue("target_standard", data.get("code", "broadcast"))
            target_lufs_spin = live_widgets.get("target_lufs_spin")
            if target_lufs_spin is not None:
                self.settings_store.setValue("target_lufs", float(target_lufs_spin.value()))
            max_true_peak_spin = live_widgets.get("max_true_peak_spin")
            if max_true_peak_spin is not None:
                self.settings_store.setValue("max_true_peak", float(max_true_peak_spin.value()))
            quiet_threshold_lufs_spin = live_widgets.get("quiet_threshold_lufs_spin")
            if quiet_threshold_lufs_spin is not None:
                self.settings_store.setValue("quiet_threshold_lufs", float(quiet_threshold_lufs_spin.value()))
            quiet_threshold_dbfs_spin = live_widgets.get("quiet_threshold_dbfs_spin")
            if quiet_threshold_dbfs_spin is not None:
                self.settings_store.setValue("quiet_threshold_dbfs", float(quiet_threshold_dbfs_spin.value()))
            apply_boost_playback_chk = live_widgets.get("apply_boost_playback_chk")
            if apply_boost_playback_chk is not None:
                self.settings_store.setValue("apply_boost_playback", "true" if apply_boost_playback_chk.isChecked() else "false")
            mp3_quality_combo = live_widgets.get("mp3_quality_combo")
            if mp3_quality_combo is not None:
                from export.mp3_quality import MP3_EXPORT_QUALITY_KEY, normalize_mp3_quality_preset
                self.settings_store.setValue(
                    MP3_EXPORT_QUALITY_KEY,
                    normalize_mp3_quality_preset(mp3_quality_combo.currentData()),
                )

            # Save Default Show Profile
            default_show_profile_combo = live_widgets.get("default_show_profile_combo")
            if default_show_profile_combo is not None:
                from show_profiles import set_default_show_profile_name
                set_default_show_profile_name(
                    str(default_show_profile_combo.currentData() or ""),
                    settings_store=self.settings_store,
                    main_window=self,
                )

            # Save Updates
            auto_update_chk = live_widgets.get("auto_update_chk")
            update_channel_combo = live_widgets.get("update_channel_combo")
            repo_edit = live_widgets.get("repo_edit")
            if auto_update_chk:
                self.settings_store.setValue("auto_check_updates", str(auto_update_chk.isChecked()).lower())
            if update_channel_combo:
                new_chan = update_channel_combo.currentData() or "stable"
                self.settings_store.setValue("update_channel", new_chan)
            if repo_edit:
                new_repo = repo_edit.text().strip()
                if new_repo:
                    if new_repo.lower() in ("bradlinder/rtvs", "bradlinder/radiotvstorysegmenter", "radiotvstorysegmenter"):
                        new_repo = DEFAULT_GITHUB_REPO
                    self.settings_store.setValue("github_repo", new_repo)

            # Save Models dir & selections with active pipeline guard
            model_dir_edit = live_widgets.get("model_dir_edit")
            if model_dir_edit:
                new_model_dir = model_dir_edit.text().strip()
                if new_model_dir:
                    set_models_storage_dir(new_model_dir)

            pref_whisper_combo = live_widgets.get("pref_whisper_combo")
            if pref_whisper_combo:
                new_whisper = pref_whisper_combo.currentData()
                if new_whisper:
                    is_transcribing = (
                        getattr(self, "pipeline_active", False)
                        or (isinstance(getattr(self, "processing_status", None), dict)
                            and self.processing_status.get("transcription", False))
                    )
                    self.whisper_model = str(new_whisper)
                    self.settings_store.setValue("whisper_model", self.whisper_model)
                    if hasattr(self, "refresh_whisper_model_chooser"):
                        self.refresh_whisper_model_chooser()
                    if is_transcribing:
                        logger.info("Active transcription running; new Whisper model will take effect on next job.")

            pref_auto_lang_chk = live_widgets.get("pref_auto_lang_chk")
            if pref_auto_lang_chk:
                self.settings_store.setValue("auto_detect_fallback_whisper", str(pref_auto_lang_chk.isChecked()).lower())

            pref_beam_combo = live_widgets.get("pref_beam_combo")
            if pref_beam_combo:
                new_beam = pref_beam_combo.currentData()
                if new_beam is not None:
                    self.whisper_beam_size = int(new_beam)
                    self.settings_store.setValue("whisper_beam_size", self.whisper_beam_size)

            pref_trans_combo = live_widgets.get("pref_trans_combo")
            if pref_trans_combo:
                new_trans = pref_trans_combo.currentData()
                if new_trans:
                    self.translation_model_variant = str(new_trans)
                    self.settings_store.setValue("translation_model_variant", self.translation_model_variant)
                    if hasattr(self, "refresh_translation_model_chooser"):
                        self.refresh_translation_model_chooser()

            # Save Playback
            skip_spin = live_widgets.get("skip_spin")
            if skip_spin:
                self.skip_seconds = skip_spin.value()
                self.settings_store.setValue("skip_seconds", self.skip_seconds)
                if hasattr(self, "timeline"):
                    self.timeline.set_skip_seconds(self.skip_seconds)

            play_rate_combo = live_widgets.get("play_rate_combo")
            if play_rate_combo:
                new_rate = float(play_rate_combo.currentData() or 1.0)
                self.playback_rate = new_rate
                self.settings_store.setValue("playback_rate", new_rate)
                if hasattr(self, "set_playback_rate"):
                    self.set_playback_rate(new_rate)

            preroll_spin = live_widgets.get("preroll_spin")
            if preroll_spin:
                self.speed_listening_preroll_seconds = preroll_spin.value()
                self.settings_store.setValue("speed_listening_preroll_seconds", self.speed_listening_preroll_seconds)

            wave_chk = live_widgets.get("wave_chk")
            if wave_chk:
                self.timeline_show_waveform = wave_chk.isChecked()
                self.settings_store.setValue("timeline_show_waveform", str(self.timeline_show_waveform).lower())

            thumb_chk = live_widgets.get("thumb_chk")
            if thumb_chk:
                self.timeline_show_thumbnails = thumb_chk.isChecked()
                self.settings_store.setValue("timeline_show_thumbnails", str(self.timeline_show_thumbnails).lower())

            thumb_pos_combo = live_widgets.get("thumb_pos_combo")
            if thumb_pos_combo:
                new_thumb_pos = thumb_pos_combo.currentData() or "below"
                self.timeline_thumbnail_position = new_thumb_pos
                self.settings_store.setValue("timeline_thumbnail_position", new_thumb_pos)

            thumb_density_combo = live_widgets.get("thumb_density_combo")
            thumb_density_changed = False
            if thumb_density_combo:
                from background_workers import normalize_thumbnail_density
                old_thumb_density = normalize_thumbnail_density(getattr(self, "timeline_thumbnail_density", "standard"))
                new_thumb_density = normalize_thumbnail_density(thumb_density_combo.currentData() or "standard")
                self.timeline_thumbnail_density = new_thumb_density
                self.settings_store.setValue("timeline_thumbnail_density", new_thumb_density)
                thumb_density_changed = (new_thumb_density != old_thumb_density)

            if hasattr(self, "timeline"):
                self.timeline.set_timeline_views(getattr(self, "timeline_show_waveform", True), getattr(self, "timeline_show_thumbnails", True))
                if hasattr(self.timeline, "set_thumbnail_position"):
                    self.timeline.set_thumbnail_position(getattr(self, "timeline_thumbnail_position", "below"))

            if thumb_density_changed and getattr(self, "current_media_is_video", False) and getattr(self, "audio_file", None):
                if hasattr(self, "start_video_thumbnail_generation"):
                    self.start_video_thumbnail_generation(force_regenerate=False)

            # Save Selection Mode
            sel_mode_combo = live_widgets.get("sel_mode_combo")
            if sel_mode_combo:
                new_sel_mode = sel_mode_combo.currentData() or "replace"
                self.transcript_selection_mode = new_sel_mode
                self.settings_store.setValue("transcript_selection_mode", new_sel_mode)
                if hasattr(self, "transcript_view") and hasattr(self.transcript_view, "set_selection_mode"):
                    self.transcript_view.set_selection_mode(new_sel_mode)

            # Save Transcript Auto-Scroll Preference
            transcript_auto_scroll_chk = live_widgets.get("transcript_auto_scroll_chk")
            if transcript_auto_scroll_chk:
                self.transcript_auto_scroll = transcript_auto_scroll_chk.isChecked()
                self.settings_store.setValue("transcript_auto_scroll", "true" if self.transcript_auto_scroll else "false")
                if hasattr(self, "transcript_auto_scroll_action"):
                    self.transcript_auto_scroll_action.setChecked(self.transcript_auto_scroll)
                if hasattr(self, "transcript_view"):
                    self.transcript_view.transcript_auto_scroll = self.transcript_auto_scroll

            # Save Floating Selection Toolbar Preference
            floating_toolbar_chk = live_widgets.get("floating_toolbar_chk")
            if floating_toolbar_chk:
                self.show_floating_selection_toolbar = floating_toolbar_chk.isChecked()
                self.settings_store.setValue("show_floating_selection_toolbar", str(self.show_floating_selection_toolbar).lower())
                if hasattr(self, "transcript_view"):
                    self.transcript_view.show_floating_selection_toolbar = self.show_floating_selection_toolbar
                    if hasattr(self.transcript_view, "selection_bubble") and not self.show_floating_selection_toolbar:
                        self.transcript_view.selection_bubble.hide()

            # Save Audio Fades Preferences
            enable_fades_chk = live_widgets.get("enable_fades_chk")
            preview_fades_chk = live_widgets.get("preview_fades_chk")
            fade_in_spin = live_widgets.get("fade_in_spin")
            fade_out_spin = live_widgets.get("fade_out_spin")
            fade_curve_combo = live_widgets.get("fade_curve_combo")
            if enable_fades_chk:
                self.enable_audio_fades = enable_fades_chk.isChecked()
                self.settings_store.setValue("enable_audio_fades", "true" if self.enable_audio_fades else "false")
            if preview_fades_chk:
                self.preview_audio_fades = preview_fades_chk.isChecked()
                self.settings_store.setValue("preview_audio_fades", "true" if self.preview_audio_fades else "false")
            if fade_in_spin:
                self.settings_store.setValue("default_fade_in_duration", fade_in_spin.value())
            if fade_out_spin:
                self.settings_store.setValue("default_fade_out_duration", fade_out_spin.value())
            if fade_curve_combo:
                self.settings_store.setValue("default_fade_curve", fade_curve_combo.currentData() or "linear")
            if hasattr(self, "timeline") and hasattr(self.timeline, "canvas"):
                self.timeline.canvas.show_audio_fades = getattr(self, "enable_audio_fades", False)
                self.timeline.canvas.update()
            if hasattr(self, "story_list"):
                self.story_list.viewport().update()

            # Save DAW & REAPER Companion Integration
            show_reaper_chk = live_widgets.get("show_reaper_integration_chk")
            if show_reaper_chk:
                self.settings_store.setValue(
                    "show_reaper_integration",
                    "true" if show_reaper_chk.isChecked() else "false",
                )
            reaper_auto_sidecar_chk = live_widgets.get("reaper_auto_sidecar_chk")
            reaper_include_notes_chk = live_widgets.get("reaper_include_notes_chk")
            reaper_color_items_chk = live_widgets.get("reaper_color_items_chk")
            reaper_auto_sync_chk = live_widgets.get("reaper_auto_sync_chk")
            reaper_marker_style_combo = live_widgets.get("reaper_marker_style_combo")
            daw_wav_clipboard_chk = live_widgets.get("daw_wav_clipboard_chk")
            if reaper_auto_sidecar_chk:
                self.settings_store.setValue("reaper_auto_sidecar", "true" if reaper_auto_sidecar_chk.isChecked() else "false")
            if reaper_include_notes_chk:
                self.settings_store.setValue("reaper_include_notes", "true" if reaper_include_notes_chk.isChecked() else "false")
            if reaper_color_items_chk:
                self.settings_store.setValue("reaper_color_items", "true" if reaper_color_items_chk.isChecked() else "false")
            if reaper_auto_sync_chk:
                self.settings_store.setValue("reaper_auto_sync", "true" if reaper_auto_sync_chk.isChecked() else "false")
            if reaper_marker_style_combo:
                style_val = str(reaper_marker_style_combo.currentData() or "speakers")
                self.settings_store.setValue("reaper_marker_style", style_val)
                # Keep legacy setting synchronized for backward compatibility
                self.settings_store.setValue("reaper_include_word_markers", "true" if style_val == "sentences" else "false")
            if daw_wav_clipboard_chk:
                self.settings_store.setValue("daw_wav_clipboard", "true" if daw_wav_clipboard_chk.isChecked() else "false")
            reaper_exe_edit = live_widgets.get("reaper_executable_path_edit")
            if reaper_exe_edit:
                self.settings_store.setValue("reaper_executable_path", reaper_exe_edit.text().strip())
            reaper_prompt_chk = live_widgets.get("reaper_prompt_before_send_chk")
            if reaper_prompt_chk:
                self.settings_store.setValue(
                    "reaper_prompt_before_send",
                    "true" if reaper_prompt_chk.isChecked() else "false",
                )
            reaper_scope_combo = live_widgets.get("reaper_default_scope_combo")
            if reaper_scope_combo:
                self.settings_store.setValue(
                    "reaper_default_scope",
                    str(reaper_scope_combo.currentData() or "full"),
                )
            reaper_unsel_combo = live_widgets.get("reaper_unselected_audio_mode_combo")
            if reaper_unsel_combo:
                self.settings_store.setValue(
                    "reaper_unselected_audio_mode",
                    str(reaper_unsel_combo.currentData() or "split"),
                )
            reaper_layout_combo = live_widgets.get("reaper_track_layout_combo")
            if reaper_layout_combo:
                self.settings_store.setValue(
                    "reaper_track_layout",
                    str(reaper_layout_combo.currentData() or "single"),
                )
            reaper_rfmt_combo = live_widgets.get("reaper_render_format_combo")
            if reaper_rfmt_combo:
                self.settings_store.setValue(
                    "reaper_render_format",
                    str(reaper_rfmt_combo.currentData() or "flac"),
                )
            reaper_rpp_mode_combo = live_widgets.get("reaper_rpp_location_mode_combo")
            if reaper_rpp_mode_combo:
                self.settings_store.setValue(
                    "reaper_rpp_location_mode",
                    str(reaper_rpp_mode_combo.currentData() or "project_dir"),
                )
            reaper_rpp_custom_edit = live_widgets.get("reaper_rpp_custom_dir_edit")
            if reaper_rpp_custom_edit:
                self.settings_store.setValue(
                    "reaper_rpp_custom_dir",
                    reaper_rpp_custom_edit.text().strip(),
                )
            reaper_regions_chk = live_widgets.get("reaper_include_regions_chk")
            if reaper_regions_chk:
                self.settings_store.setValue(
                    "reaper_include_regions",
                    "true" if reaper_regions_chk.isChecked() else "false",
                )
            reaper_story_colors_chk = live_widgets.get("reaper_apply_story_colors_chk")
            if reaper_story_colors_chk:
                self.settings_store.setValue(
                    "reaper_apply_story_colors",
                    "true" if reaper_story_colors_chk.isChecked() else "false",
                )

            # Save Story Builder preferences
            if "sb_enable_split_delete_chk" in live_widgets:
                from assembly.preferences import save_story_builder_prefs
                sb_payload = {
                    "sb_enable_split_delete": live_widgets["sb_enable_split_delete_chk"].isChecked(),
                    "sb_drag_cut_mode": str(live_widgets["sb_drag_cut_mode_combo"].currentData() or "safer"),
                    "sb_enable_edge_drag": live_widgets["sb_enable_edge_drag_chk"].isChecked(),
                    "sb_confirm_clip_delete": live_widgets["sb_confirm_clip_delete_chk"].isChecked(),
                    "sb_auto_crossfade_cuts": (
                        live_widgets["sb_auto_crossfade_cuts_chk"].isChecked()
                        if "sb_auto_crossfade_cuts_chk" in live_widgets
                        else True
                    ),
                    "sb_micro_fade_ms": int(live_widgets["sb_micro_fade_ms_spin"].value()),
                    "sb_auto_recover_text": live_widgets["sb_auto_recover_text_chk"].isChecked(),
                    "sb_waveform_pps": int(live_widgets["sb_waveform_pps_combo"].currentData() or 160),
                    "sb_default_wpm": int(live_widgets["sb_default_wpm_spin"].value()),
                    "sb_default_show_source_times": live_widgets["sb_default_show_source_times_chk"].isChecked(),
                    "sb_side_by_side_ratio": str(live_widgets["sb_side_by_side_ratio_combo"].currentData() or "50_50"),
                    "sb_filename_suffix": str(live_widgets["sb_filename_suffix_combo"].currentText() or "").strip() if "sb_filename_suffix_combo" in live_widgets else "_edit",
                }
                if "sb_default_silence_sec_spin" in live_widgets:
                    sb_payload["sb_default_silence_sec"] = round(
                        float(live_widgets["sb_default_silence_sec_spin"].value()), 3
                    )
                if "sb_delete_replace_with_silence_chk" in live_widgets:
                    sb_payload["sb_delete_replace_with_silence"] = live_widgets[
                        "sb_delete_replace_with_silence_chk"
                    ].isChecked()
                if "sb_show_silence_markers_chk" in live_widgets:
                    sb_payload["sb_show_silence_markers"] = live_widgets["sb_show_silence_markers_chk"].isChecked()
                if "sb_ruler_only_seek_chk" in live_widgets:
                    sb_payload["sb_ruler_only_seek"] = live_widgets["sb_ruler_only_seek_chk"].isChecked()
                if "sb_show_deleted_cuts_chk" in live_widgets:
                    sb_payload["sb_show_deleted_cuts"] = live_widgets["sb_show_deleted_cuts_chk"].isChecked()
                if "sb_show_long_pauses_chk" in live_widgets:
                    sb_payload["sb_show_long_pauses"] = live_widgets["sb_show_long_pauses_chk"].isChecked()
                if "sb_long_pause_threshold_sec_spin" in live_widgets:
                    sb_payload["sb_long_pause_threshold_sec"] = round(
                        float(live_widgets["sb_long_pause_threshold_sec_spin"].value()), 3
                    )
                if "sb_long_pause_target_sec_spin" in live_widgets:
                    sb_payload["sb_long_pause_target_sec"] = round(
                        float(live_widgets["sb_long_pause_target_sec_spin"].value()), 3
                    )
                if "sb_full_transcript_new_window_chk" in live_widgets:
                    sb_payload["sb_full_transcript_new_window"] = live_widgets[
                        "sb_full_transcript_new_window_chk"
                    ].isChecked()
                if "sb_preserve_non_speech_audio_chk" in live_widgets:
                    sb_payload["sb_preserve_non_speech_audio"] = live_widgets[
                        "sb_preserve_non_speech_audio_chk"
                    ].isChecked()
                if "sb_prompt_preserve_non_speech_chk" in live_widgets:
                    sb_payload["sb_prompt_preserve_non_speech"] = live_widgets[
                        "sb_prompt_preserve_non_speech_chk"
                    ].isChecked()
                if "sb_default_target_lufs_spin" in live_widgets:
                    sb_payload["sb_default_target_lufs"] = round(
                        float(live_widgets["sb_default_target_lufs_spin"].value()), 1
                    )
                if "sb_follow_playhead_chk" in live_widgets:
                    sb_payload["sb_follow_playhead"] = live_widgets["sb_follow_playhead_chk"].isChecked()
                if "sb_copy_deleted_cuts_mode_combo" in live_widgets:
                    sb_payload["sb_copy_deleted_cuts_mode"] = str(
                        live_widgets["sb_copy_deleted_cuts_mode_combo"].currentData() or "omit"
                    )
                if "sb_copy_timestamp_mode_combo" in live_widgets:
                    sb_payload["sb_copy_timestamp_mode"] = str(
                        live_widgets["sb_copy_timestamp_mode_combo"].currentData() or "follow_view"
                    )
                if "sb_source_file_indicator_mode_combo" in live_widgets:
                    sb_payload["sb_source_file_indicator_mode"] = str(
                        live_widgets["sb_source_file_indicator_mode_combo"].currentData() or "auto"
                    )
                save_story_builder_prefs(sb_payload, settings_store=self.settings_store)
                if hasattr(self, "story_builder_workspace") and self.story_builder_workspace is not None:
                    if hasattr(self.story_builder_workspace, "apply_preferences"):
                        self.story_builder_workspace.apply_preferences()
            if hasattr(self, "_sync_reaper_integration_visibility"):
                self._sync_reaper_integration_visibility()

            # Save Detection
            det_mode_combo = live_widgets.get("det_mode_combo")
            gap_spin = live_widgets.get("gap_spin")
            pad_spin = live_widgets.get("pad_spin")
            min_story_spin = live_widgets.get("min_story_spin")
            expected_speakers_combo = live_widgets.get("expected_speakers_combo")
            sensitivity_combo = live_widgets.get("sensitivity_combo")
            ask_speakers_chk = live_widgets.get("ask_speakers_chk")
            voice_profiles_chk = live_widgets.get("voice_profiles_chk")
            voice_match_thresh_spin = live_widgets.get("voice_match_thresh_spin")
            sample_dur_spin = live_widgets.get("sample_dur_spin")

            if det_mode_combo:
                self.story_detection_mode = str(det_mode_combo.currentData() or "voice")
                self.settings_store.setValue("story_detection_mode", self.story_detection_mode)
                if hasattr(self, "update_story_segment_terminology"):
                    self.update_story_segment_terminology()
            if gap_spin:
                self.silence_threshold = gap_spin.value()
                self.settings_store.setValue("silence_threshold", self.silence_threshold)
            if pad_spin:
                self.lead_in_padding = pad_spin.value()
                self.settings_store.setValue("lead_in_padding", self.lead_in_padding)
            if min_story_spin:
                self.min_story_duration = float(min_story_spin.value())
                self.settings_store.setValue("min_story_duration", self.min_story_duration)
            if expected_speakers_combo:
                self.expected_speakers = str(expected_speakers_combo.currentData() or "auto")
                self.settings_store.setValue("default_expected_speakers", self.expected_speakers)
            if sensitivity_combo:
                self.diarization_sensitivity = str(sensitivity_combo.currentData() or "normal")
                self.settings_store.setValue("diarization_sensitivity", self.diarization_sensitivity)
            if ask_speakers_chk:
                self.settings_store.setValue("ask_expected_speakers", ask_speakers_chk.isChecked())
            story_scoped_chk = live_widgets.get("story_scoped_diarization_chk")
            if story_scoped_chk:
                self.settings_store.setValue(
                    "story_scoped_diarization",
                    "true" if story_scoped_chk.isChecked() else "false",
                )
            if voice_profiles_chk:
                self.enable_voice_profiles = voice_profiles_chk.isChecked()
                self.settings_store.setValue("enable_voice_profiles", "true" if self.enable_voice_profiles else "false")
            if voice_match_thresh_spin:
                self.voice_profile_auto_match_threshold = voice_match_thresh_spin.value() / 100.0
                self.settings_store.setValue("voice_profile_auto_match_threshold", voice_match_thresh_spin.value())
            if sample_dur_spin:
                self.speaker_sample_duration = sample_dur_spin.value()
                self.settings_store.setValue("speaker_sample_duration", self.speaker_sample_duration)

            # Save Batch Processing
            batch_dir_edit = live_widgets.get("batch_dir_edit")
            if batch_dir_edit:
                self.settings_store.setValue("batch_custom_output_dir", batch_dir_edit.text().strip())
            for chk_key in [
                "batch_transcribe_chk", "batch_diarize_chk", "batch_stories_chk", "batch_translate_chk",
                "batch_save_proj_chk", "batch_skip_exist_chk", "batch_proj_only_chk", "batch_txt_chk",
                "batch_docx_chk", "batch_srt_chk", "batch_vtt_chk", "batch_spk_chk", "batch_time_chk"
            ]:
                widget = live_widgets.get(chk_key)
                if widget:
                    pref_name = {
                        "batch_transcribe_chk": "batch_opt_proc_transcribe",
                        "batch_diarize_chk": "batch_opt_proc_diarize",
                        "batch_stories_chk": "batch_opt_proc_stories",
                        "batch_translate_chk": "batch_opt_proc_translate",
                        "batch_save_proj_chk": "batch_opt_save_project",
                        "batch_skip_exist_chk": "batch_opt_skip_existing",
                        "batch_proj_only_chk": "batch_opt_save_project_only",
                        "batch_txt_chk": "batch_opt_fmt_txt",
                        "batch_docx_chk": "batch_opt_fmt_docx",
                        "batch_srt_chk": "batch_opt_fmt_srt",
                        "batch_vtt_chk": "batch_opt_fmt_vtt",
                        "batch_spk_chk": "batch_opt_include_speakers",
                        "batch_time_chk": "batch_opt_include_times",
                    }[chk_key]
                    self.settings_store.setValue(pref_name, widget.isChecked())

            # Save GPU Acceleration
            global_gpu_chk = live_widgets.get("global_gpu_chk")
            gpu_trans_chk = live_widgets.get("gpu_trans_chk")
            gpu_translate_chk = live_widgets.get("gpu_translate_chk")
            gpu_diarize_chk = live_widgets.get("gpu_diarize_chk")
            if global_gpu_chk:
                self.settings_store.setValue("gpu_acceleration_enabled", "true" if global_gpu_chk.isChecked() else "false")
            if gpu_trans_chk:
                self.settings_store.setValue("gpu_transcription_enabled", "true" if gpu_trans_chk.isChecked() else "false")
            if gpu_translate_chk:
                self.settings_store.setValue("gpu_translation_enabled", "true" if gpu_translate_chk.isChecked() else "false")
            if gpu_diarize_chk:
                self.settings_store.setValue("gpu_diarization_enabled", "true" if gpu_diarize_chk.isChecked() else "false")

            # Save WordPress preferences if plugin page was loaded and active
            if show_wp and page_wp and hasattr(page_wp, "save_preferences"):
                page_wp.save_preferences(dialog)

            # Save YouTube preferences
            if show_yt:
                try:
                    yt_settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                    yt_cat_combo = live_widgets.get("yt_cat_combo")
                    yt_priv_combo = live_widgets.get("yt_priv_combo")
                    yt_tags_input = live_widgets.get("yt_tags_input")
                    yt_cb_copy_input = live_widgets.get("yt_cb_copy_input")
                    yt_cb_browser_input = live_widgets.get("yt_cb_browser_input")
                    yt_cb_subs_input = live_widgets.get("yt_cb_subs_input")
                    yt_cb_folder_input = live_widgets.get("yt_cb_folder_input")

                    if yt_cat_combo and yt_cat_combo.currentData():
                        yt_settings.setValue("export_yt_category", yt_cat_combo.currentData())
                    if yt_priv_combo and yt_priv_combo.currentData():
                        yt_settings.setValue("export_yt_privacy", yt_priv_combo.currentData())
                    if yt_tags_input:
                        yt_settings.setValue("export_yt_tags", yt_tags_input.text().strip())
                    if yt_cb_copy_input:
                        yt_settings.setValue("export_yt_copy_clipboard", yt_cb_copy_input.isChecked())
                    if yt_cb_browser_input:
                        yt_settings.setValue("export_yt_open_browser", yt_cb_browser_input.isChecked())
                    if yt_cb_subs_input:
                        yt_settings.setValue("export_yt_subtitles", yt_cb_subs_input.isChecked())
                    if yt_cb_folder_input:
                        yt_settings.setValue("export_yt_open_folder", yt_cb_folder_input.isChecked())
                    yt_settings.sync()
                except Exception as exc:
                    logger.warning(f"Failed to save YouTube settings: {exc}")

            try:
                self.settings_store.sync()
            except Exception:
                pass

            self.log_activity("[SETTINGS] Preferences updated.")
            if hasattr(self, "statusBar") and self.statusBar():
                self.statusBar().showMessage("Preferences updated.", 3000)
            if close_dialog:
                dialog.accept()

        btn_box.accepted.connect(lambda: _save_preferences(close_dialog=True))
        btn_box.rejected.connect(dialog.close)
        apply_btn.clicked.connect(lambda: _save_preferences(close_dialog=False))

        self._active_preferences_dialog = dialog
        dialog.save_preferences = lambda: _save_preferences(close_dialog=False)

        def _on_finished(_code: int = 0):
            if getattr(self, "_active_preferences_dialog", None) is dialog:
                self._active_preferences_dialog = None
            for idx_p in range(stack.count()):
                page = stack.widget(idx_p)
                inner = page.widget() if isinstance(page, QScrollArea) else page
                if inner is None:
                    continue
                if hasattr(inner, "cleanup") and callable(inner.cleanup):
                    inner.cleanup()
                if inner is page_wp and hasattr(inner, "close"):
                    inner.close()

        dialog.finished.connect(_on_finished)

        try:
            from ui_i18n import get_ui_language, localize_widget_tree, tr_ui
            active_lang = get_ui_language(self)
            localize_widget_tree(dialog, active_lang)
            for idx in range(cat_list.count()):
                it = cat_list.item(idx)
                if it is not None:
                    it.setText(tr_ui(it.text(), active_lang))
        except Exception:
            pass

        if modal:
            dialog.exec()
            return dialog

        dialog.show()
        if not os.environ.get("RTVS_TEST_MODE"):
            dialog.raise_()
            dialog.activateWindow()
        return dialog
