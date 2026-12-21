"""Radio & TV Story Segmenter — Export Dialogs & Scope Selection Interface.

Provides dialog UI classes, export format selection modals, export scope routing
(Full Episode, Selected Stories, All Stories), and export completion alerts.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, QUrl, QSettings
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core_utils import safe_filename, INTERNAL_APP_ID
from export.dialog import UnifiedExportDialog


def show_export_completion_dialog(parent, title: str, message: str, export_path: str = ""):
    """Displays export completion with an actionable 'Open Folder' button (Milestone 3.11)."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    box.setIcon(QMessageBox.Icon.Information)

    open_btn = box.addButton("Open Folder", QMessageBox.ButtonRole.ActionRole)
    close_btn = box.addButton("Close", QMessageBox.ButtonRole.AcceptRole)
    box.setDefaultButton(close_btn)

    box.exec()
    if box.clickedButton() == open_btn and export_path:
        folder_to_open = Path(export_path)
        if folder_to_open.is_file():
            folder_to_open = folder_to_open.parent
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder_to_open)))


class ExportDialogsMixin:
    """Provides dialog launchers, format selectors, and destination routing for MainWindow."""

    def trigger_export(self):
        """Standard trigger for Export (File menu Ctrl+E / toolbar)."""
        self.open_unified_export_dialog()

    def export_full_transcript(self):
        """Triggered from the Export Transcript button above the transcript view."""
        self.open_unified_export_dialog(initial_scope="full")

    def open_export_scope_dialog(self):
        """Standard trigger for the main toolbar Export button."""
        self.open_unified_export_dialog()

    def finish_in_reaper(self):
        """One-click zero-prompt handoff: auto-save bundle, export REAPER/<Project>.rpp, and launch REAPER."""
        return self.open_in_reaper(zero_prompt=True, bundle_reaper_subfolder=True)

    def open_in_reaper(
        self,
        *,
        zero_prompt: bool = False,
        bundle_reaper_subfolder: bool = False,
        force_options: bool = False,
    ):
        """Export a companion .rpp project and send it directly to Cockos REAPER."""
        import sys as _sys
        from reaper_bundle_paths import resolve_story_builder_reaper_bundle
        from reaper_launcher import (
            _read_reaper_export_prefs,
            build_versioned_rpp_path,
            export_and_launch_in_reaper,
            infer_assembly_fallback_dir,
            launch_reaper_with_project,
            resolve_companion_rpp_path,
        )

        if hasattr(self, "flush_pending_transcript_undo"):
            try:
                self.flush_pending_transcript_undo()
            except Exception:
                pass

        prefs = _read_reaper_export_prefs(self)
        eff_zero_prompt = bool(zero_prompt or (not force_options and not prefs.get("prompt_before_send", True)))
        loc_mode = str(prefs.get("rpp_location_mode", "project_dir"))
        loc_custom = prefs.get("rpp_custom_dir", "")

        # Pre-check media availability before showing options dialog
        project_type = str(getattr(self, "project_type", "standard") or "standard").strip().lower()
        if project_type == "assembly":
            ws = getattr(self, "story_builder_workspace", None)
            proj = getattr(ws, "project", None) or getattr(ws, "_project", None)
            clips = list(getattr(proj, "clips", None) or []) if proj is not None else []
            if not any(getattr(c, "clip_type", "") == "audio" for c in clips):
                QMessageBox.information(
                    self,
                    "Finish in REAPER" if zero_prompt else "Send to REAPER",
                    "Add at least one audio clip to the Story Builder before sending to REAPER.",
                )
                return {"ok": False, "error": "no_audio_clips"}
            sb_fallback_dir = infer_assembly_fallback_dir(
                proj,
                base_dir=getattr(ws, "_project_base_dir", None),
            )
            eff_sb_loc_mode = (
                "custom_dir"
                if (bundle_reaper_subfolder and loc_mode == "custom_dir" and str(loc_custom or "").strip())
                else ("reaper_subfolder" if bundle_reaper_subfolder else loc_mode)
            )
            bundle = resolve_story_builder_reaper_bundle(
                project_file=getattr(self, "project_file", None),
                project_title=getattr(proj, "title", "") or "Story_Builder",
                fallback_dir=sb_fallback_dir,
                location_mode=eff_sb_loc_mode,
                custom_dir=loc_custom,
            )
            if eff_zero_prompt:
                # Single-folder zero-prompt handoff (Milestone 3.2): keep .rtvs-story saved inside
                # the bundle root automatically so Alt+Shift+R always finds it on return.
                try:
                    bundle.bundle_dir.mkdir(parents=True, exist_ok=True)
                    bundle.media_dir.mkdir(parents=True, exist_ok=True)
                    cur_pf = getattr(self, "project_file", None)
                    need_save = (cur_pf is None) or bool(getattr(self, "project_dirty", False))
                    if need_save and hasattr(proj, "save"):
                        proj.save(bundle.story_file, base_dir=bundle.bundle_dir)
                        self.project_file = bundle.story_file
                        if ws is not None:
                            ws._project_base_dir = bundle.bundle_dir
                        if hasattr(self, "project_dirty"):
                            self.project_dirty = False
                        if hasattr(self, "update_window_title"):
                            self.update_window_title()
                        if hasattr(self, "_sync_window_ipc_metadata"):
                            self._sync_window_ipc_metadata()
                except Exception:
                    pass
                default_rpp = bundle.rpp_file
            else:
                default_rpp = resolve_companion_rpp_path(
                    project_file=getattr(self, "project_file", None),
                    project_title=getattr(proj, "title", "") or "Story_Builder",
                    fallback_dir=sb_fallback_dir,
                    location_mode=eff_sb_loc_mode,
                    custom_dir=loc_custom,
                )
        else:
            audio_file = getattr(self, "audio_file", None)
            if not audio_file or not str(audio_file).strip():
                QMessageBox.information(
                    self,
                    "Finish in REAPER" if zero_prompt else "Send to REAPER",
                    "Open an audio or video file before sending the project to REAPER.",
                )
                return {"ok": False, "error": "no_media"}
            eff_std_loc_mode = (
                "custom_dir"
                if (bundle_reaper_subfolder and loc_mode == "custom_dir" and str(loc_custom or "").strip())
                else ("reaper_subfolder" if bundle_reaper_subfolder else loc_mode)
            )
            default_rpp = resolve_companion_rpp_path(
                project_file=getattr(self, "project_file", None),
                media_file=audio_file,
                project_title=Path(str(audio_file)).stem,
                location_mode=eff_std_loc_mode,
                custom_dir=loc_custom,
            )

        export_options = None
        if force_options or (not eff_zero_prompt and prefs.get("prompt_before_send", True)):
            from reaper_send_dialog import SendToReaperDialog

            dlg = SendToReaperDialog(self, parent=self, default_rpp_path=default_rpp)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return {"ok": False, "error": "cancelled"}
            dlg.persist_defaults_if_requested()
            export_options = dlg.get_export_options()
            chosen_out = str(export_options.get("output_path") or "").strip()
            if chosen_out:
                default_rpp = Path(chosen_out)

        target_output_path = default_rpp
        if not eff_zero_prompt and default_rpp.exists():
            eff_opts = export_options or prefs
            suggested_mod = ""
            if str(eff_opts.get("track_layout", "single")) == "per_speaker":
                suggested_mod = "per_speaker"
            elif str(eff_opts.get("track_layout", "single")) == "per_story":
                suggested_mod = "per_story"
            elif str(eff_opts.get("scope", "full")) == "selected_stories":
                suggested_mod = "selected"
            elif str(eff_opts.get("scope", "full")) == "all_stories":
                suggested_mod = "stories"
            preview_ver = build_versioned_rpp_path(default_rpp, suggested_mod)

            exist_box = QMessageBox(self)
            exist_box.setWindowTitle("REAPER Project Already Exists")
            exist_box.setIcon(QMessageBox.Icon.Question)
            exist_box.setText(
                f"'{default_rpp.name}' already exists (and may already be open in REAPER).\n\n"
                "If it is already open, REAPER keeps the existing tab instead of reloading the same filename.\n"
                f"Create a new versioned file (such as '{preview_ver.name}') so REAPER opens it in a new tab?"
            )
            new_ver_btn = exist_box.addButton("Create New Version...", QMessageBox.ButtonRole.AcceptRole)
            overwrite_btn = exist_box.addButton("Overwrite Existing", QMessageBox.ButtonRole.DestructiveRole)
            exist_box.addButton(QMessageBox.StandardButton.Cancel)
            exist_box.setDefaultButton(new_ver_btn)
            exist_box.exec()
            clicked = exist_box.clickedButton()
            if clicked == new_ver_btn:
                from PySide6.QtWidgets import QInputDialog

                default_suffix = suggested_mod or preview_ver.stem[len(default_rpp.stem) + 1:]
                mod_text, ok_mod = QInputDialog.getText(
                    self,
                    "New REAPER Project Version",
                    f"Suffix to append to '{default_rpp.stem}' (leave blank for automatic _v2, _v3...):",
                    text=default_suffix,
                )
                if not ok_mod:
                    return {"ok": False, "error": "cancelled"}
                target_output_path = build_versioned_rpp_path(default_rpp, mod_text)
            elif clicked == overwrite_btn:
                target_output_path = default_rpp
            else:
                return {"ok": False, "error": "cancelled"}

        res = export_and_launch_in_reaper(
            self,
            output_path=target_output_path,
            export_options=export_options,
        )
        if res.get("ok"):
            rpp_p = res.get("rpp_path")
            if zero_prompt and rpp_p:
                msg = f"Opened {rpp_p.name} in REAPER — press Alt+Shift+R in REAPER when finished to return to Standard View."
            else:
                msg = f"Sent {rpp_p.name} to REAPER" if rpp_p else "Sent project to REAPER"
            if hasattr(self, "statusBar") and self.statusBar():
                self.statusBar().showMessage(msg, 7000)
            if hasattr(self, "log_activity"):
                try:
                    self.log_activity(f"[REAPER] {msg}", mark_dirty=False)
                except Exception:
                    pass
            return res

        err = res.get("error", "")
        if err == "no_media":
            QMessageBox.information(
                self,
                "Send to REAPER",
                "Open an audio or video file before sending the project to REAPER.",
            )
            return res
        if err == "no_audio_clips":
            QMessageBox.information(
                self,
                "Send to REAPER",
                "Add at least one audio clip to the Story Builder before sending to REAPER.",
            )
            return res
        if err == "reaper_not_found":
            rpp_p = res.get("rpp_path")
            box = QMessageBox(self)
            box.setWindowTitle("REAPER Not Found")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(
                f"Saved companion REAPER project ({rpp_p.name}), but REAPER could not be found automatically.\n\n"
                "Choose Locate REAPER... to point to your REAPER installation (saved for future launches), "
                "or open the folder containing the exported .rpp file."
            )
            locate_btn = box.addButton("Locate REAPER...", QMessageBox.ButtonRole.ActionRole)
            folder_btn = box.addButton("Open Folder", QMessageBox.ButtonRole.ActionRole)
            close_btn = box.addButton("Close", QMessageBox.ButtonRole.AcceptRole)
            box.setDefaultButton(locate_btn)
            box.exec()
            if box.clickedButton() == locate_btn and rpp_p:
                if _sys.platform == "win32":
                    f_filter = "REAPER Executable (reaper.exe);;Executables (*.exe);;All Files (*)"
                elif _sys.platform == "darwin":
                    f_filter = "REAPER Application (*.app);;All Files (*)"
                else:
                    f_filter = "All Files (*)"
                chosen, _ = QFileDialog.getOpenFileName(self, "Select REAPER Executable", "", f_filter)
                if chosen:
                    settings = getattr(self, "settings_store", None) or QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                    settings.setValue("reaper_executable_path", chosen)
                    launched, l_msg, _exe = launch_reaper_with_project(rpp_p, custom_path=chosen)
                    if launched:
                        if hasattr(self, "statusBar") and self.statusBar():
                            self.statusBar().showMessage(f"Sent {rpp_p.name} to REAPER", 6000)
                        return {"ok": True, "error": "", "message": l_msg, "rpp_path": rpp_p, "reaper_path": _exe}
                    QMessageBox.warning(self, "Send to REAPER", l_msg)
            elif box.clickedButton() == folder_btn and rpp_p:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(rpp_p).parent)))
            return res

        QMessageBox.warning(self, "Send to REAPER", str(res.get("message") or "Could not send project to REAPER."))
        return res

    def open_unified_export_dialog(self, initial_scope: Optional[str] = None, initial_dest: Optional[str] = None, modal: bool = False):
        """Unified Export Dialog entry point for local file exports, WordPress publishing,
        and YouTube Studio assisted exports. Opens as a non-modal floating window by default
        so users can continue editing the transcript side-by-side.
        """
        if not getattr(self, "transcript", None) and not getattr(self, "audio_file", None):
            QMessageBox.warning(self, "Nothing to Export", "There is no transcript or media available to export.")
            return None

        if hasattr(self, "flush_pending_transcript_undo"):
            try:
                self.flush_pending_transcript_undo()
            except Exception:
                pass

        valid_scopes = ("selected_stories", "all_stories", "full", "full_and_all_stories")
        if not isinstance(initial_scope, str) or initial_scope not in valid_scopes:
            initial_scope = None
        if not isinstance(initial_dest, str) or not initial_dest.strip():
            initial_dest = None

        if initial_scope is None:
            proj_meta = getattr(self, "project_metadata", None)
            saved_proj_scope = proj_meta.get("last_export_scope") if isinstance(proj_meta, dict) else None
            
            # Tier 1: Project session memory (if active for current project)
            if saved_proj_scope in valid_scopes:
                initial_scope = saved_proj_scope
            else:
                # Tier 2: User saved application default from "Save Options as Default"
                settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                saved_default_scope = str(settings.value("export_opt_default_scope", "") or "").strip()
                if saved_default_scope in valid_scopes:
                    initial_scope = saved_default_scope
                else:
                    # Tier 3: Dynamic fallback based on active selection and timeline
                    sel = getattr(self, "current_selected_story_indices", [])
                    if sel:
                        initial_scope = "selected_stories"
                    elif getattr(self, "stories", []):
                        initial_scope = "all_stories"
                    else:
                        initial_scope = "full"

        if not initial_dest:
            proj_meta = getattr(self, "project_metadata", None)
            if isinstance(proj_meta, dict):
                saved_proj_dest = proj_meta.get("last_export_dest")
                if isinstance(saved_proj_dest, str) and saved_proj_dest.strip():
                    initial_dest = saved_proj_dest.strip()
            if not initial_dest:
                settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                saved_default_dest = str(settings.value("export_opt_default_dest", "") or "").strip()
                if saved_default_dest:
                    initial_dest = saved_default_dest

        existing = getattr(self, "_active_export_dialog", None)
        if existing is not None and existing.isVisible():
            existing.set_scope_and_destination(scope=initial_scope, dest_id=initial_dest)
            existing.refresh_from_main_window()
            try:
                from ui_i18n import get_ui_language, localize_widget_tree
                localize_widget_tree(existing, get_ui_language(self))
            except Exception:
                pass
            if existing.isMinimized():
                existing.showNormal()
            existing.raise_()
            existing.activateWindow()
            return existing

        dialog = UnifiedExportDialog(self, initial_scope=initial_scope, initial_dest=initial_dest)
        self._active_export_dialog = dialog
        try:
            from ui_i18n import get_ui_language, localize_widget_tree
            localize_widget_tree(dialog, get_ui_language(self))
        except Exception:
            pass

        def _on_accepted():
            res = dialog.get_result()
            self._dispatch_unified_export_result(res)

        def _on_finished(_code: int):
            if getattr(self, "_active_export_dialog", None) is dialog:
                self._active_export_dialog = None

        dialog.accepted.connect(_on_accepted)
        dialog.finished.connect(_on_finished)

        if modal:
            dialog.exec()
            return dialog

        dialog.setWindowModality(Qt.WindowModality.NonModal)
        if os.environ.get("RTVS_TEST_MODE"):
            dialog.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        dialog.show()
        if not os.environ.get("RTVS_TEST_MODE"):
            dialog.raise_()
            dialog.activateWindow()
        return dialog

    def _dispatch_unified_export_result(self, result: dict):
        """Execute the selected export operation after UnifiedExportDialog is accepted."""
        dest = result.get("destination", "local")
        scope = result.get("scope", "full")

        proj_meta = getattr(self, "project_metadata", None)
        if isinstance(proj_meta, dict):
            proj_meta["last_export_scope"] = scope
            proj_meta["last_export_dest"] = dest

        if dest == "local":
            formats = result.get("formats", {})
            base = result.get("base", "")
            options = result.get("options", {})
            export_dir = result.get("export_dir")
            is_custom = bool(export_dir and os.path.isdir(export_dir))

            # Check if user explicitly chose a custom export directory
            if is_custom:
                project_dir = Path(export_dir)
                chosen_name = base
            # Otherwise check if project already lives in an existing folder containing Transcripts/Media
            elif getattr(self, "project_file", None) and (
                (self.project_file.parent / "Transcripts").is_dir()
                or (self.project_file.parent / "Media").is_dir()
            ):
                project_dir, trans_dir, media_dir, chosen_name = self.prepare_export_directories()
            else:
                parent_dir = QFileDialog.getExistingDirectory(
                    self,
                    "Choose Export Location",
                    self._dialog_directory() if hasattr(self, "_dialog_directory") else str(Path.home()),
                )
                if not parent_dir:
                    return
                project_dir, trans_dir, media_dir, chosen_name = self.prepare_export_directories(
                    parent_dir, default_name=base, prompt_user=True
                )

            if not project_dir:
                return

            # Keep project session file saved in project folder, NOT in custom export directory
            if not is_custom:
                if getattr(self, "audio_file", None) or getattr(self, "transcript", None):
                    self._write_project_file(str(project_dir / f"{chosen_name}.rtvs"))
            else:
                if getattr(self, "project_file", None) and (
                    getattr(self, "audio_file", None) or getattr(self, "transcript", None)
                ):
                    self._write_project_file(str(self.project_file))

            # Route exports directly to project_dir
            if scope == "full":
                self.export_full_episode(
                    custom_formats=formats,
                    custom_base=chosen_name,
                    custom_options=options,
                    directory=str(project_dir),
                    is_custom_location=is_custom,
                )
            elif scope == "selected_stories":
                include_full = bool(result.get("include_full_episode", False))
                sel_indices = list(getattr(self, "current_selected_story_indices", []) or [])
                if include_full and sel_indices:
                    self.export_full_and_all_stories(
                        custom_formats=formats,
                        custom_base=chosen_name,
                        custom_options=options,
                        directory=str(project_dir),
                        is_custom_location=is_custom,
                        story_indices=sel_indices,
                    )
                elif include_full:
                    self.export_full_episode(
                        custom_formats=formats,
                        custom_base=chosen_name,
                        custom_options=options,
                        directory=str(project_dir),
                        is_custom_location=is_custom,
                    )
                else:
                    self.export_selected_stories(
                        custom_formats=formats,
                        custom_base=chosen_name,
                        custom_options=options,
                        directory=str(project_dir),
                        is_custom_location=is_custom,
                    )
            elif scope == "all_stories":
                self.export_all_stories(
                    custom_formats=formats,
                    custom_base=chosen_name,
                    custom_options=options,
                    directory=str(project_dir),
                    is_custom_location=is_custom,
                )
            elif scope == "full_and_all_stories":
                self.export_full_and_all_stories(
                    custom_formats=formats,
                    custom_base=chosen_name,
                    custom_options=options,
                    directory=str(project_dir),
                    is_custom_location=is_custom,
                )
        elif dest == "timeline":
            formats = result.get("formats", {})
            base = result.get("base", "")
            options = result.get("options", {})
            export_dir = result.get("export_dir")
            is_custom = bool(export_dir and os.path.isdir(export_dir))

            if is_custom:
                project_dir = Path(export_dir)
                chosen_name = base
            elif getattr(self, "project_file", None) and (
                (self.project_file.parent / "Transcripts").is_dir()
                or (self.project_file.parent / "Media").is_dir()
            ):
                project_dir, trans_dir, media_dir, chosen_name = self.prepare_export_directories()
            else:
                parent_dir = QFileDialog.getExistingDirectory(
                    self,
                    "Choose Export Location",
                    self._dialog_directory() if hasattr(self, "_dialog_directory") else str(Path.home()),
                )
                if not parent_dir:
                    return
                project_dir, trans_dir, media_dir, chosen_name = self.prepare_export_directories(
                    parent_dir, default_name=base, prompt_user=True
                )

            if not project_dir:
                return

            tl_scope = (
                "full"
                if bool(result.get("include_full_episode", False))
                else scope
            )
            self.export_timeline_interchange(
                formats=formats,
                base=chosen_name or base,
                options=options,
                directory=str(project_dir),
                scope=tl_scope,
                is_custom_location=is_custom,
            )
        else:
            handled = False
            if hasattr(self, "plugin_manager") and self.plugin_manager:
                for d in self.plugin_manager.get_export_destinations():
                    if getattr(d, "id", None) == dest and hasattr(d, "execute_export"):
                        d.execute_export(self, result)
                        handled = True
                        break
            if not handled and dest == "youtube":
                if hasattr(self, "_handle_youtube_export_result"):
                    self._handle_youtube_export_result(result)
                handled = True
            elif not handled and getattr(self, "log_activity", None):
                self.log_activity(f"[EXPORT] No handler available for export destination '{dest}'")

    def _choose_export_formats(self, title: str = "Export", allow_media: bool = True):
        """Modal dialog to choose formats and transcript options for classic export flows."""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumWidth(380)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose the formats to export."))

        audio_file = getattr(self, "audio_file", None)
        project_file = getattr(self, "project_file", None)

        txt = QCheckBox("Text (.txt)")
        docx = QCheckBox("DOCX (.docx)")
        pdf = QCheckBox("PDF document (.pdf)")
        srt = QCheckBox("SubRip subtitles (.srt)")
        vtt = QCheckBox("WebVTT subtitles (.vtt)")
        media = QCheckBox(f"Media ({audio_file.suffix.lower() if audio_file else 'source format'})", dialog)
        media_available = allow_media and audio_file is not None

        txt.setChecked(True)
        docx.setChecked(True)
        pdf.setChecked(True)
        media.setChecked(media_available)

        layout.addWidget(txt)
        layout.addWidget(docx)
        layout.addWidget(pdf)
        layout.addWidget(srt)
        layout.addWidget(vtt)
        if allow_media:
            layout.addWidget(media)
            media.setVisible(media_available)

        default = safe_filename(
            project_file.stem if project_file else (audio_file.stem if audio_file else "export")
        )
        name = QLineEdit(default)
        form = QFormLayout()
        form.addRow("File Name:", name)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        ok = QPushButton("Next")
        cancel = QPushButton("Cancel")
        buttons.addStretch()
        buttons.addWidget(ok)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

        cancel.clicked.connect(dialog.reject)
        ok.clicked.connect(dialog.accept)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None

        formats = {
            "txt": txt.isChecked(),
            "docx": docx.isChecked(),
            "pdf": pdf.isChecked(),
            "srt": srt.isChecked(),
            "vtt": vtt.isChecked(),
            "media": media.isChecked() if allow_media else False,
        }
        if not any(formats.values()):
            QMessageBox.warning(self, "Export", "Select at least one export format.")
            return None

        base = safe_filename(name.text().strip() or default)

        opt_dialog = QDialog(self)
        opt_dialog.setWindowTitle("Transcript Content Options")
        opt_dialog.setMinimumWidth(360)
        opt_layout = QVBoxLayout(opt_dialog)
        opt_layout.addWidget(QLabel("Configure content elements for text exports:"))

        include_speakers_cb = QCheckBox("Include Speaker Labels")
        include_speakers_cb.setChecked(True)

        include_timestamps_cb = QCheckBox("Include Timestamps")
        include_timestamps_cb.setChecked(False)

        opt_layout.addWidget(include_speakers_cb)
        opt_layout.addWidget(include_timestamps_cb)

        opt_layout.addSpacing(6)
        opt_layout.addWidget(QLabel("<b>Language Tracks:</b>"))

        src_code = self.source_language_code() if hasattr(self, "source_language_code") else "en"
        has_translation = False
        if hasattr(self, "get_spanish_translation_item"):
            trans_item = self.get_spanish_translation_item()
            if trans_item and isinstance(trans_item, dict):
                has_translation = bool(trans_item.get("segments"))

        if src_code == "es":
            include_spanish_cb = QCheckBox("Include Spanish Transcript")
            include_spanish_cb.setChecked(True)
            include_spanish_cb.setEnabled(True)

            include_english_cb = QCheckBox("Include English Transcript (Translated)")
            include_english_cb.setChecked(has_translation)
            include_english_cb.setEnabled(has_translation)
            if not has_translation:
                include_english_cb.setToolTip("English translation is not available or up to date for this project.")
        else:
            include_english_cb = QCheckBox("Include English Transcript")
            include_english_cb.setChecked(True)
            include_english_cb.setEnabled(True)

            include_spanish_cb = QCheckBox("Include Spanish Transcript (Translated)")
            include_spanish_cb.setChecked(has_translation)
            include_spanish_cb.setEnabled(has_translation)
            if not has_translation:
                include_spanish_cb.setToolTip("Spanish translation is not available or up to date for this project.")

        opt_layout.addWidget(include_english_cb)
        opt_layout.addWidget(include_spanish_cb)

        opt_buttons = QHBoxLayout()
        opt_ok = QPushButton("Export")
        opt_cancel = QPushButton("Cancel")
        opt_buttons.addStretch()
        opt_buttons.addWidget(opt_ok)
        opt_buttons.addWidget(opt_cancel)
        opt_layout.addLayout(opt_buttons)

        opt_cancel.clicked.connect(opt_dialog.reject)
        opt_ok.clicked.connect(opt_dialog.accept)

        if opt_dialog.exec() != QDialog.DialogCode.Accepted:
            return None

        if (
            (formats["txt"] or formats["docx"])
            and not include_english_cb.isChecked()
            and not include_spanish_cb.isChecked()
        ):
            QMessageBox.warning(
                self,
                "Export Options",
                "Please select at least one language track (English or Spanish) to export text content.",
            )
            return None

        options = {
            "include_speakers": include_speakers_cb.isChecked(),
            "include_timestamps": include_timestamps_cb.isChecked(),
            "include_english": include_english_cb.isChecked(),
            "include_spanish": include_spanish_cb.isChecked(),
        }

        return formats, base, options
