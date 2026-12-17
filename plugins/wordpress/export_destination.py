"""WordPress Export Destination for UnifiedExportDialog."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prs_shared import (
    INTERNAL_APP_ID,
    safe_filename,
    safe_process_events,
)
from plugins.base import ExportDestination
from plugins.wordpress.client import (
    WordPressClient,
    WordPressSettingsDialog,
    execute_wordpress_upload,
    _get_wp_password,
    build_episode_stories_toc,
    format_parent_episode_notice,
    is_wp_auth_error,
)
from plugins.wordpress.authors import expand_legacy_author_term_ids
from plugins.wordpress.wp_post_builder import capture_video_frame, build_wp_post_items
from plugins.wordpress.wp_tab_widget import WordPressExportTabWidget

class WordPressExportDestination(ExportDestination):
    """Export destination handler for WordPress REST API Draft Posts."""

    def __init__(self, plugin: Any = None):
        self.plugin = plugin
        self.tab_widget: Optional[WordPressExportTabWidget] = None
        super().__init__(
            id="wordpress",
            title="WordPress Draft Post",
            description="Extracts audio and publishes formatted draft posts directly to your WordPress site.",
            icon="wordpress",
        )

    @property
    def button_label(self) -> str:
        tab = getattr(self, "tab_widget", None) or self._ensure_tab_widget()
        if tab and hasattr(tab, "wp_post_items") and tab.wp_post_items:
            count = len(tab.wp_post_items)
            is_upd = (hasattr(tab, "wp_rad_mode_update") and tab.wp_rad_mode_update.isChecked()) or any(
                p.get("existing_post_id") or p.get("existing_post_url") for p in tab.wp_post_items
            )
            if is_upd:
                return "Update Episode & Export Story Drafts..." if count > 1 else "Update Existing WordPress Post"
            return "Export to WordPress Drafts..." if count > 1 else "Export to WordPress Draft"
        return "Export to WordPress Draft"

    @button_label.setter
    def button_label(self, val: Any) -> None:
        self._button_label_override = val

    def get_export_button_label(self) -> str:
        return self.button_label

    @property
    def widget(self) -> Any:
        return self.tab_widget

    @widget.setter
    def widget(self, val: Any) -> None:
        self.tab_widget = val

    def create_widget(self, parent: Any, main_window: Any) -> Any:
        self.tab_widget = WordPressExportTabWidget(parent, main_window)
        return self.tab_widget

    def _ensure_tab_widget(self) -> Optional[WordPressExportTabWidget]:
        """Defensive resolver to bind tab_widget from cached dialog entries if unlinked."""
        tab = getattr(self, "tab_widget", None)
        if tab:
            return tab
        tab = getattr(self, "widget", None)
        if tab and hasattr(tab, "wp_cb_en"):
            self.tab_widget = tab
            return self.tab_widget
        if hasattr(self, "plugin") and getattr(self.plugin, "app", None):
            active_dlg = getattr(self.plugin.app, "_active_export_dialog", None)
            if active_dlg and hasattr(active_dlg, "_dest_entries"):
                for entry in active_dlg._dest_entries:
                    if entry.get("id") == "wordpress" and entry.get("page"):
                        self.tab_widget = entry["page"]
                        return self.tab_widget
        return self.tab_widget

    def on_scope_changed(self, scope: str, stories: list) -> None:
        tab = self._ensure_tab_widget()
        if tab:
            tab.rebuild_post_items(scope=scope)

    def validate(self) -> Tuple[bool, str]:
        if not self._ensure_tab_widget():
            return False, "WordPress tab not initialized."
        w = self.tab_widget
        settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        url = str(settings.value("wp_site_url", "") or "").strip()
        user = str(settings.value("wp_username", "") or "").strip()
        pwd = _get_wp_password(user) if user else ""
        if not (url and user and pwd):
            return False, "WordPress is not configured. Please enter your Site URL, Username, and Application Password in Settings before exporting."
        if url in ("https://example.com", "http://example.com", "example.com") and not os.environ.get("RTVS_TEST_MODE"):
            return False, f"WordPress Site URL '{url}' is set to the default example.com placeholder. Please enter your actual website URL in WordPress Settings."
        if not w.wp_cb_en.isChecked() and not w.wp_cb_es.isChecked():
            return False, "Please select at least one language for WordPress export (English or Spanish)."
        if not w.wp_post_items:
            return False, "No posts configured for WordPress export."
        if hasattr(w, "wp_pub_date_edit"):
            pub_raw = w.wp_pub_date_edit.text().strip()
            if pub_raw:
                from plugins.wordpress.episode_updater import normalize_wp_iso_date
                try:
                    normalize_wp_iso_date(pub_raw)
                except ValueError as date_exc:
                    return False, str(date_exc)
        if hasattr(w, "wp_rad_mode_update") and w.wp_rad_mode_update.isChecked():
            ui_url = w.wp_existing_url_edit.text().strip() if hasattr(w, "wp_existing_url_edit") else ""
            has_parent = any(
                (p.get("task_label") == "Full Episode" or p.get("start") is None)
                for p in w.wp_post_items
            )
            has_target = bool(ui_url) or any(
                p.get("existing_post_url") or p.get("existing_post_id")
                for p in w.wp_post_items
            )
            if has_parent and not has_target:
                return False, "Please enter the Existing Post URL to update (or switch Workflow Mode to 'Create New Episode & Stories')."
        return True, ""

    def get_export_data(self) -> Dict[str, Any]:
        if not self._ensure_tab_widget():
            return {}
        w = self.tab_widget
        is_upd = hasattr(w, "wp_rad_mode_update") and w.wp_rad_mode_update.isChecked()
        dlg = w.window() if hasattr(w, "window") else None
        inc_full = bool(
            dlg is not None
            and callable(getattr(dlg, "is_full_episode_selected", None))
            and dlg.is_full_episode_selected()
        )
        return {
            "wp_posts": list(w.wp_post_items),
            "include_full_episode": inc_full,
            "include_english": w.wp_cb_en.isChecked(),
            "include_spanish": w.wp_cb_es.isChecked(),
            "spanish_presentation": w.wp_pres_combo.currentData(),
            "accordion_pos": "bottom" if (hasattr(w, "wp_rad_acc_bottom") and w.wp_rad_acc_bottom.isChecked()) else "top",
            "primary_language": w.wp_primary_lang_combo.currentData(),
            "custom_notice": w.wp_custom_text_edit.toPlainText().strip(),
            "notice_placement": "top" if w.wp_rad_pos_top.isChecked() else "bottom",
            "link_parent_episode": w.wp_cb_link_parent.isChecked() if hasattr(w, "wp_cb_link_parent") else True,
            "parent_episode_pos": ("bottom" if w.wp_rad_parent_bottom.isChecked() else "top") if hasattr(w, "wp_rad_parent_bottom") else "bottom",
            "parent_episode_template": w.wp_parent_template_edit.text().strip() if hasattr(w, "wp_parent_template_edit") else "",
            "update_parent_toc": w.wp_cb_update_parent_toc.isChecked() if hasattr(w, "wp_cb_update_parent_toc") else True,
            "include_audio": w.wp_cb_include_audio.isChecked() if hasattr(w, "wp_cb_include_audio") else True,
            "apply_audio_fades": w.wp_cb_apply_fades.isChecked() if hasattr(w, "wp_cb_apply_fades") else True,
            "save_local_mp3_mode": (w.wp_local_mp3_mode_combo.currentData() or "none") if hasattr(w, "wp_local_mp3_mode_combo") else "none",
            "export_mode": "update_existing" if is_upd else "new_episode",
            "publication_date": w.wp_pub_date_edit.text().strip() if hasattr(w, "wp_pub_date_edit") else "",
            "full_episode_status": (w.wp_full_status_combo.currentData() or ("publish" if is_upd else "draft")) if hasattr(w, "wp_full_status_combo") else ("publish" if is_upd else "draft"),
            "story_status": (w.wp_story_status_combo.currentData() or "draft") if hasattr(w, "wp_story_status_combo") else "draft",
            "replace_existing_audio": w.wp_cb_replace_existing_audio.isChecked() if hasattr(w, "wp_cb_replace_existing_audio") else False,
            "existing_post_url": w.wp_existing_url_edit.text().strip() if hasattr(w, "wp_existing_url_edit") else "",
        }

    def execute_export(self, main_window: Any, export_data: Dict[str, Any], progress_dialog: Any = None) -> bool:
        settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        url = str(settings.value("wp_site_url", "") or "").strip()
        user = str(settings.value("wp_username", "") or "").strip()
        pwd = _get_wp_password(user) if user else ""
        parent_widget = main_window if isinstance(main_window, QWidget) else (self.tab_widget if isinstance(getattr(self, "tab_widget", None), QWidget) else None)
        show_summary_dialog = bool(export_data.get("show_completion_dialog", True))

        def prompt_configure_credentials(reason_text: str) -> bool:
            reply = QMessageBox.question(
                parent_widget,
                "WordPress Credentials Required",
                f"{reason_text}\n\nWould you like to enter or correct your website URL and login details now?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                dlg = WordPressSettingsDialog(parent=parent_widget)
                if dlg.exec():
                    if self.tab_widget:
                        self.tab_widget._update_wp_conn_status()
                        self.tab_widget._populate_wp_export_metadata(force_refresh=True)
                    return True
            return False

        if not (url and user and pwd):
            if show_summary_dialog:
                if prompt_configure_credentials("WordPress site connection is not configured or missing login credentials."):
                    url = str(settings.value("wp_site_url", "") or "").strip()
                    user = str(settings.value("wp_username", "") or "").strip()
                    pwd = _get_wp_password(user) if user else ""
            if not (url and user and pwd):
                return False

        if url in ("https://example.com", "http://example.com", "example.com") and not os.environ.get("RTVS_TEST_MODE"):
            if show_summary_dialog:
                if prompt_configure_credentials(f"The WordPress Site URL in your settings ('{url}') is set to 'example.com'."):
                    url = str(settings.value("wp_site_url", "") or "").strip()
                    user = str(settings.value("wp_username", "") or "").strip()
                    pwd = _get_wp_password(user) if user else ""
            if url in ("https://example.com", "http://example.com", "example.com") and not os.environ.get("RTVS_TEST_MODE"):
                return False

        from plugins.wordpress.wp_workers import run_cancellable_wp_task

        client = WordPressClient(url, user, pwd)

        if not os.environ.get("RTVS_TEST_MODE"):
            try:
                ok, conn_msg = run_cancellable_wp_task(
                    lambda _p, _c: client.test_connection(),
                    main_window=main_window,
                    progress_dialog=progress_dialog,
                )
            except Exception as conn_exc:
                ok, conn_msg = False, str(conn_exc)
            if not ok:
                if show_summary_dialog:
                    if prompt_configure_credentials(f"Could not connect to WordPress site:\n{conn_msg}"):
                        url = str(settings.value("wp_site_url", "") or "").strip()
                        user = str(settings.value("wp_username", "") or "").strip()
                        pwd = _get_wp_password(user) if user else ""
                        if not (url and user and pwd):
                            return False
                        client = WordPressClient(url, user, pwd)
                        try:
                            ok, conn_msg = run_cancellable_wp_task(
                                lambda _p, _c: client.test_connection(),
                                main_window=main_window,
                                progress_dialog=progress_dialog,
                            )
                        except Exception as conn_exc:
                            ok, conn_msg = False, str(conn_exc)
                        if not ok:
                            QMessageBox.critical(parent_widget, "Connection Failed", conn_msg)
                            return False
                    else:
                        return False
                else:
                    return False

        wp_posts = export_data.get("wp_posts", [])
        if not wp_posts:
            if show_summary_dialog:
                QMessageBox.warning(parent_widget, "No Posts", "No posts were configured for export.")
            return False

        # Save user preferences
        settings.setValue("wp_link_parent_episode", export_data.get("link_parent_episode", True))
        settings.setValue("wp_parent_episode_pos", export_data.get("parent_episode_pos", "bottom"))
        settings.setValue("wp_parent_template", export_data.get("parent_episode_template", "This story was broadcast as part of {episode_link}."))
        settings.setValue("wp_update_parent_toc", export_data.get("update_parent_toc", True))
        inc_audio = export_data.get("include_audio", True)
        settings.setValue("wp_include_audio", inc_audio)
        apply_audio_fades = export_data.get("apply_audio_fades", True)
        settings.setValue("wp_apply_audio_fades", apply_audio_fades)
        save_local_mp3_mode = str(export_data.get("save_local_mp3_mode") or "none").strip().lower()
        settings.setValue("wp_save_local_mp3_mode", save_local_mp3_mode)
        local_mp3_dir: Optional[Path] = None
        if save_local_mp3_mode != "none":
            proj_path = getattr(main_window, "project_file", None)
            audio_path = getattr(main_window, "audio_file", None)
            if proj_path:
                local_mp3_dir = Path(proj_path).parent / "Exports"
            elif audio_path:
                local_mp3_dir = Path(audio_path).parent / "Exports"
        saved_local_mp3_paths: list[str] = []
        acc_pos = export_data.get("accordion_pos", "top")
        settings.setValue("wp_accordion_pos", acc_pos)
        custom_notice_val = export_data.get("custom_notice")
        notice_placement_val = export_data.get("notice_placement")
        if custom_notice_val is not None:
            clean_notice = str(custom_notice_val).strip()
            settings.setValue("wp_custom_text", clean_notice)
            settings.setValue("wp_custom_notice", clean_notice)
        if notice_placement_val is not None:
            clean_notice_pos = str(notice_placement_val or "top").strip().lower()
            settings.setValue("wp_custom_text_pos", clean_notice_pos)
            settings.setValue("wp_notice_placement", clean_notice_pos)

        inc_en = export_data.get("include_english", True)
        inc_es = export_data.get("include_spanish", False)
        pres = export_data.get("spanish_presentation", "accordion")
        primary = export_data.get("primary_language", "en")
        link_parent = export_data.get("link_parent_episode", True)
        parent_pos = export_data.get("parent_episode_pos", "bottom")
        parent_template = export_data.get("parent_episode_template", "")
        update_toc = export_data.get("update_parent_toc", True)

        main_window.export_cancelled = False
        if hasattr(main_window, "cancel_button"):
            main_window.cancel_button.show()

        created_posts = []
        failed_posts = []
        parent_episode_info = export_data.get("parent_episode_info")
        parent_episode_post_id = parent_episode_info.get("id") if isinstance(parent_episode_info, dict) else None
        parent_episode_content = None
        story_posts = []

        # Check if project metadata already contains a previously exported full episode post info
        proj_meta = getattr(main_window, "project_metadata", {}) or {}
        wp_meta = proj_meta.get("wordpress", {}) if isinstance(proj_meta, dict) else {}
        if not parent_episode_info and (wp_meta.get("parent_episode") or wp_meta.get("full_episode_link") or wp_meta.get("link")):
            existing_parent = wp_meta.get("parent_episode")
            if isinstance(existing_parent, dict) and (existing_parent.get("link") or existing_parent.get("url")):
                parent_episode_info = dict(existing_parent)
                parent_episode_post_id = existing_parent.get("id")
            elif wp_meta.get("full_episode_link") or wp_meta.get("link"):
                parent_episode_info = {
                    "id": wp_meta.get("full_episode_post_id") or wp_meta.get("id"),
                    "title": wp_meta.get("full_episode_title") or wp_meta.get("title") or "Full Episode",
                    "link": wp_meta.get("full_episode_link") or wp_meta.get("link"),
                }
                parent_episode_post_id = parent_episode_info.get("id")

        # Function to determine if a post is the parent Full Episode
        def _is_parent(p: Dict[str, Any], p_idx: int) -> bool:
            if p.get("is_parent_episode") is not None:
                return bool(p.get("is_parent_episode"))
            t_lbl = p.get("task_label") or p.get("title") or ""
            return (t_lbl == "Full Episode") or (p_idx == 0 and p.get("start") is None and p.get("end") is None and len(wp_posts) > 1)

        # Sort posts into parent and child posts
        parent_posts = [p for i, p in enumerate(wp_posts) if _is_parent(p, i)]
        child_posts = [p for i, p in enumerate(wp_posts) if not _is_parent(p, i)]

        # Strict scope enforcement: Ensure ordered_wp_posts strictly honors the export scope
        raw_scope = export_data.get("scope")
        scope = str(raw_scope).lower() if raw_scope else None
        if scope == "full":
            chosen = dict(parent_posts[0] if parent_posts else wp_posts[0])
            ordered_wp_posts = [chosen]
            parent_posts = [chosen]
            child_posts = []
        elif scope == "selected_stories" and export_data.get("include_full_episode"):
            ordered_wp_posts = parent_posts + child_posts
        elif scope in ("all_stories", "selected_stories"):
            ordered_wp_posts = [p for p in child_posts if p]
            if not ordered_wp_posts and wp_posts:
                ordered_wp_posts = [wp_posts[0]]
            parent_posts = []
            child_posts = list(ordered_wp_posts)
        else:
            ordered_wp_posts = parent_posts + child_posts

        # Deduplication safeguard: drop any duplicate posts sharing identical boundaries and title
        deduped = []
        seen_keys = set()
        for p in ordered_wp_posts:
            norm_title = str(p.get("title", "")).strip().lower()
            p_start = p.get("start")
            p_end = p.get("end")
            post_key = (norm_title, p_start, p_end)
            if post_key in seen_keys:
                continue
            seen_keys.add(post_key)
            deduped.append(p)
        ordered_wp_posts = deduped
        total_posts = len(ordered_wp_posts)

        from plugins.wordpress.episode_updater import build_story_slug, resolve_wp_post_from_url

        export_mode = str(export_data.get("export_mode") or wp_meta.get("export_mode") or "new_episode").strip()
        pub_date_raw = str(export_data.get("publication_date") or wp_meta.get("publication_date") or "").strip()
        explicit_full_status = export_data.get("full_episode_status")
        full_status = str(explicit_full_status or wp_meta.get("full_episode_status") or ("publish" if export_mode == "update_existing" else "draft")).strip()
        story_status = str(export_data.get("story_status") or wp_meta.get("story_status") or "draft").strip()
        fallback_existing_url = str(export_data.get("existing_post_url") or wp_meta.get("existing_post_url") or "").strip()

        # Auto-resolve any existing WordPress post URLs prior to exporting
        unresolved_targets = []
        for idx_p, post in enumerate(ordered_wp_posts):
            is_par = (post in parent_posts) if parent_posts else _is_parent(post, idx_p)
            if is_par and export_mode == "update_existing" and not post.get("existing_post_url") and fallback_existing_url:
                post["existing_post_url"] = fallback_existing_url
            ex_url = str(post.get("existing_post_url") or "").strip()
            if ex_url and not post.get("existing_post_id"):
                try:
                    resolved = run_cancellable_wp_task(
                        lambda _p, _c, _u=ex_url: resolve_wp_post_from_url(client, _u),
                        main_window=main_window,
                        progress_dialog=progress_dialog,
                    )
                    post["existing_post_id"] = resolved["id"]
                    post["existing_post_url"] = resolved["url"]
                    post["existing_post_slug"] = resolved["slug"]
                    post["existing_post_status"] = resolved["status"]
                    post["existing_post_date"] = resolved["date_display"]
                    if not pub_date_raw and resolved.get("date_display"):
                        pub_date_raw = resolved["date_display"]
                    if not post.get("title") and resolved.get("title"):
                        post["title"] = resolved["title"]
                    # Option B: preserve original post body text in Excerpt unless manually overridden
                    if resolved.get("excerpt") and not post.get("_excerpt_user_edited") and not post.get("excerpt_from_existing"):
                        post["excerpt"] = resolved["excerpt"]
                        post["excerpt_from_existing"] = True
                    if not post.get("author_ids") and not post.get("author_term_ids"):
                        if resolved.get("author_ids"):
                            post["author_ids"] = list(resolved["author_ids"])
                        if resolved.get("author_term_ids"):
                            post["author_term_ids"] = list(resolved["author_term_ids"])
                    if not post.get("category_ids") and resolved.get("category_ids"):
                        post["category_ids"] = list(resolved["category_ids"])
                    if is_par:
                        parent_episode_info = {
                            "id": resolved["id"],
                            "title": post.get("title") or resolved.get("title") or "Full Episode",
                            "link": resolved["url"],
                        }
                        parent_episode_post_id = resolved["id"]
                        if not explicit_full_status and resolved.get("status"):
                            full_status = resolved["status"]
                except Exception as res_exc:
                    unresolved_targets.append((post, str(res_exc)))

        if unresolved_targets:
            for failed_p, err_str in unresolved_targets:
                failed_posts.append({
                    "title": failed_p.get("title") or "Existing WordPress Post",
                    "error": f"Could not resolve existing post URL '{failed_p.get('existing_post_url')}': {err_str}",
                })
            failed_set = {id(fp) for fp, _ in unresolved_targets}
            ordered_wp_posts = [p for p in ordered_wp_posts if id(p) not in failed_set]
            total_posts = len(ordered_wp_posts)

        # Check if any post requiring a new audio upload is designated as a podcast episode while audio inclusion is disabled
        has_podcast_posts = any(
            p.get("is_podcast") and not (p.get("existing_post_id") and not p.get("replace_existing_audio", False))
            for p in ordered_wp_posts
        )
        if has_podcast_posts and not inc_audio:
            reply = QMessageBox.question(
                parent_widget or main_window,
                "Podcast Audio File Required",
                "One or more posts are designated as Podcast Episodes, but 'Include audio files in WordPress export' is currently unchecked.\n\n"
                "Seriously Simple Podcasting requires an audio file upload to populate the episode file field and RSS feed.\n\n"
                "Would you like to automatically enable audio file uploads for this export?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                inc_audio = True
                settings.setValue("wp_include_audio", True)
                if hasattr(getattr(self, "tab_widget", None), "wp_cb_include_audio"):
                    self.tab_widget.wp_cb_include_audio.setChecked(True)

        cached_authors = list(getattr(getattr(self, "tab_widget", None), "wp_cached_authors_data", None) or [])
        if not cached_authors:
            try:
                import json
                cached_authors = json.loads(settings.value("wp_cached_authors", "") or "[]")
                if not isinstance(cached_authors, list):
                    cached_authors = []
            except Exception:
                cached_authors = []

        export_temp_thumbs: set[str] = set()
        from plugins.wordpress.wp_thumbnail_defaults import (
            materialize_post_featured_image,
            resolve_inherited_youtube_embed,
        )

        try:
            for idx, post in enumerate(ordered_wp_posts):
                if getattr(main_window, "export_cancelled", False):
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity("[WORDPRESS] Export canceled by user.")
                    break

                post_title = post.get("title") or "Untitled Post"
                task_label = post.get("task_label") or post_title
                media_name = safe_filename(post_title) if post_title else "audio"
                is_parent_episode = (post in parent_posts) if parent_posts else _is_parent(post, idx)
                if not is_parent_episode and len(ordered_wp_posts) > 1:
                    media_filename = f"{media_name}_{idx + 1}.mp3"
                else:
                    media_filename = f"{media_name}.mp3"

                pct = int((idx / max(1, total_posts)) * 100)
                if hasattr(main_window, "set_processing_stage"):
                    main_window.set_processing_stage("WordPress Publishing", f"Post {idx + 1} of {total_posts}: '{post_title}'")
                if hasattr(main_window, "update_processing_progress"):
                    main_window.update_processing_progress(pct, f"Starting WordPress export for '{post_title}'…")
                safe_process_events()

                def wp_progress(step, step_total, description, _idx=idx, _title=post_title):
                    fraction = max(0.0, min(1.0, ((step - 1) / step_total)))
                    overall = ((_idx + fraction) / max(1, total_posts)) * 100
                    if hasattr(main_window, "update_processing_progress"):
                        main_window.update_processing_progress(int(overall), description)
                    safe_process_events()

                # Resolve story fades
                st_fade_in = float(post.get("fade_in", 0.0) or 0.0)
                st_fade_out = float(post.get("fade_out", 0.0) or 0.0)
                st_fade_curve = str(post.get("fade_curve", "linear") or "linear")
                if st_fade_in == 0.0 and st_fade_out == 0.0 and hasattr(main_window, "stories") and main_window.stories:
                    st_idx = post.get("story_index")
                    matching_st = None
                    if st_idx is not None and isinstance(st_idx, int) and 0 <= st_idx < len(main_window.stories):
                        matching_st = main_window.stories[st_idx]
                    elif post.get("start") is not None and post.get("end") is not None:
                        p_start = float(post.get("start"))
                        p_end = float(post.get("end"))
                        for candidate in main_window.stories:
                            if abs(float(getattr(candidate, "start", -999)) - p_start) < 0.05 and abs(float(getattr(candidate, "end", -999)) - p_end) < 0.05:
                                matching_st = candidate
                                break
                    if matching_st:
                        st_fade_in = float(getattr(matching_st, "fade_in", 0.0) or 0.0)
                        st_fade_out = float(getattr(matching_st, "fade_out", 0.0) or 0.0)
                        st_fade_curve = str(getattr(matching_st, "fade_curve", "linear") or "linear")

                try:
                    post_existing_id = post.get("existing_post_id")
                    is_updating_post = bool(post_existing_id and int(post_existing_id) > 0)
                    post_replace_audio = bool(post.get("replace_existing_audio", False)) if is_updating_post else True
                    effective_inc_audio = (inc_audio and post_replace_audio) if is_updating_post else inc_audio
                    target_status = full_status if is_parent_episode else story_status
                    if is_updating_post and is_parent_episode and not explicit_full_status and post.get("existing_post_status"):
                        target_status = str(post.get("existing_post_status"))
                    target_slug = build_story_slug(post_title) if (not is_parent_episode and not is_updating_post) else None

                    eff_author_ids, eff_author_term_ids = expand_legacy_author_term_ids(
                        post.get("author_ids", []),
                        post.get("author_term_ids", []),
                        cached_authors,
                    )

                    # Materialize YouTube default thumbnails / segment frames and run FFmpeg + HTTP upload off the GUI thread
                    def _run_post_upload(progress_cb, cancel_chk):
                        if cancel_chk():
                            raise InterruptedError("Export cancelled by user.")
                        eff_thumb = materialize_post_featured_image(
                            post,
                            main_window,
                            post_index=idx,
                            temp_files_out=export_temp_thumbs,
                            allow_network=True,
                        )
                        if cancel_chk():
                            raise InterruptedError("Export cancelled by user.")
                        eff_yt_u = str(post.get("youtube_url") or "").strip()
                        eff_yt_st = bool(post.get("youtube_use_story_time", True))
                        eff_yt_stop = bool(post.get("youtube_stop_at_end", False))
                        eff_yt_pl = str(post.get("youtube_placement") or "top")
                        if not eff_yt_u and not post.get("youtube_explicitly_cleared"):
                            inherited_yt = resolve_inherited_youtube_embed(main_window, post)
                            if inherited_yt.get("youtube_url"):
                                eff_yt_u = inherited_yt["youtube_url"]
                                eff_yt_st = bool(post.get("youtube_use_story_time", inherited_yt["youtube_use_story_time"]))
                                eff_yt_stop = bool(post.get("youtube_stop_at_end", inherited_yt["youtube_stop_at_end"]))
                                eff_yt_pl = str(post.get("youtube_placement") or inherited_yt["youtube_placement"] or "top")
                        want_local_mp3 = bool(
                            local_mp3_dir is not None
                            and effective_inc_audio
                            and (
                                save_local_mp3_mode == "both"
                                or (save_local_mp3_mode == "full_only" and is_parent_episode)
                                or (save_local_mp3_mode == "stories_only" and not is_parent_episode)
                            )
                        )
                        return execute_wordpress_upload(
                            main_window=main_window,
                            client=client,
                            post_title=post_title,
                            post_excerpt=post.get("excerpt", ""),
                            start=post.get("start"),
                            end=post.get("end"),
                            task_label=task_label,
                            include_english=inc_en,
                            include_spanish=inc_es,
                            spanish_presentation=pres,
                            primary_language=primary,
                            author_ids=eff_author_ids,
                            author_term_ids=eff_author_term_ids,
                            category_ids=post.get("category_ids", []),
                            show_completion_dialog=False,
                            media_filename=media_filename,
                            featured_image_path=eff_thumb,
                            featured_image_caption=str(post.get("featured_image_caption") or ""),
                            featured_image_alt_text=str(post.get("featured_image_alt_text") or ""),
                            progress_callback=progress_cb,
                            parent_episode_info=parent_episode_info if not is_parent_episode else None,
                            link_parent_episode=link_parent if not is_parent_episode else False,
                            parent_episode_template=parent_template,
                            parent_episode_pos=parent_pos,
                            include_audio=effective_inc_audio,
                            fade_in=st_fade_in,
                            fade_out=st_fade_out,
                            fade_curve=st_fade_curve,
                            apply_fades=bool(apply_audio_fades),
                            accordion_pos=acc_pos,
                            is_podcast=bool(post.get("is_podcast", False)),
                            podcast_feed=str(post.get("podcast_feed") or "default"),
                            podcast_feed_id=post.get("podcast_feed_id"),
                            podcast_feed_ids=post.get("podcast_feed_ids"),
                            podcast_feeds=post.get("podcast_feeds"),
                            podcast_episode_type=str(post.get("podcast_episode_type") or "full"),
                            podcast_season=post.get("podcast_season"),
                            podcast_episode_number=post.get("podcast_episode_number"),
                            youtube_url=eff_yt_u,
                            youtube_stop_at_end=eff_yt_stop,
                            youtube_placement=eff_yt_pl,
                            youtube_use_story_time=eff_yt_st,
                            existing_post_id=post_existing_id,
                            replace_existing_audio_and_podcast=post_replace_audio,
                            post_status=target_status,
                            publication_date=pub_date_raw,
                            post_slug=target_slug,
                            custom_notice=custom_notice_val,
                            notice_placement=notice_placement_val,
                            save_local_mp3_dir=(local_mp3_dir if want_local_mp3 else None),
                        )

                    post_data = run_cancellable_wp_task(
                        _run_post_upload,
                        main_window=main_window,
                        on_progress=wp_progress,
                        progress_dialog=progress_dialog,
                    )
                    if post_data and isinstance(post_data, dict):
                        if hasattr(main_window, "update_processing_progress"):
                            main_window.update_processing_progress(int(((idx + 1) / max(1, total_posts)) * 100), f"Finished '{post_title}'.")
                        safe_process_events()
                        post_id = post_data.get("id", "Draft")
                        post_link = post_data.get("link") or f"{client.site_url}/?p={post_id}"
                        created_posts.append({
                            "title": post_title,
                            "id": post_id,
                            "link": post_link,
                            "is_podcast": bool(post.get("is_podcast", False)),
                            "updated_existing": is_updating_post,
                            "status": post_data.get("_status") or target_status,
                        })
                        if post_data.get("_local_mp3_path"):
                            saved_local_mp3_paths.append(str(post_data["_local_mp3_path"]))

                        if is_parent_episode:
                            parent_episode_info = {
                                "id": post_id,
                                "title": post_title,
                                "link": post_link,
                            }
                            parent_episode_post_id = post_id
                            parent_episode_content = post_data.get("_generated_content") or (post_data.get("content", {}).get("raw", "") if isinstance(post_data.get("content"), dict) else "")
                            if hasattr(main_window, "project_metadata") and isinstance(getattr(main_window, "project_metadata", None), dict):
                                main_window.project_metadata.setdefault("wordpress", {})["parent_episode"] = dict(parent_episode_info)
                                main_window.project_metadata["wordpress"]["full_episode_link"] = post_link
                                main_window.project_metadata["wordpress"]["full_episode_post_id"] = post_id
                                main_window.project_metadata["wordpress"]["full_episode_title"] = post_title
                                if post.get("is_podcast"):
                                    main_window.project_metadata["wordpress"]["is_podcast"] = True
                                    main_window.project_metadata["wordpress"]["podcast_feed"] = post.get("podcast_feed", "default")
                                    main_window.project_metadata["wordpress"]["podcast_episode_type"] = post.get("podcast_episode_type", "full")
                        elif not is_parent_episode:
                            toc_link = post_link
                            story_slug_res = post_data.get("slug") or target_slug
                            if ("?p=" in toc_link or "&p=" in toc_link) and story_slug_res and full_status == "publish":
                                toc_link = f"{client.site_url.rstrip('/')}/{story_slug_res}/"
                            story_posts.append({
                                "id": post_id,
                                "title": post_title,
                                "link": toc_link,
                                "start": post.get("start"),
                                "end": post.get("end"),
                            })
                except InterruptedError:
                    main_window.export_cancelled = True
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity("[WORDPRESS] Export cancelled by user.")
                    break
                except Exception as exc:
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity(f"[WORDPRESS ERROR] Failed to export '{post_title}': {exc}")
                    failed_posts.append({
                        "title": post_title,
                        "error": str(exc),
                    })

            # Append Table of Contents to Full Episode post if requested (skip if cancelled)
            if not getattr(main_window, "export_cancelled", False) and parent_episode_post_id and story_posts and update_toc:
                try:
                    toc_html = build_episode_stories_toc(story_posts)
                    if toc_html and parent_episode_content:
                        updated_content = f"{parent_episode_content}\n\n{toc_html}"
                        run_cancellable_wp_task(
                            lambda _p, _c: client.update_post(parent_episode_post_id, content=updated_content),
                            main_window=main_window,
                            progress_dialog=progress_dialog,
                        )
                        if hasattr(main_window, "log_activity"):
                            main_window.log_activity(f"[WORDPRESS] Appended story index table of contents to Full Episode Post #{parent_episode_post_id}.")
                except Exception as toc_exc:
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity(f"[WORDPRESS WARNING] Failed to append story index to Full Episode post #{parent_episode_post_id}: {toc_exc}")

        finally:
            for tmp_thumb in list(export_temp_thumbs):
                try:
                    if tmp_thumb and Path(tmp_thumb).exists():
                        Path(tmp_thumb).unlink(missing_ok=True)
                except Exception:
                    pass
            if hasattr(main_window, "set_processing_stage"):
                main_window.set_processing_stage(None)
            if hasattr(main_window, "cancel_button"):
                main_window.cancel_button.hide()

        # Mark managed cached remote media as exported for LRU eviction priority
        cached_entry = None
        if created_posts and getattr(main_window, "audio_file", None):
            try:
                from remote_media_cache import RemoteMediaCacheManager
                cache_mgr = RemoteMediaCacheManager()
                found = cache_mgr.find_entry_by_path(main_window.audio_file)
                if found:
                    cache_mgr.mark_exported(found["cache_key"], export_target="wordpress")
                    cached_entry = cache_mgr.get_entry(found["cache_key"])
            except Exception:
                cached_entry = None

        # Final summaries
        if show_summary_dialog and parent_widget is not None:
            if created_posts and not failed_posts:
                if len(created_posts) == 1:
                    p = created_posts[0]
                    action_txt = "updated" if p.get("updated_existing") else "created"
                    status_txt = str(p.get("status") or "draft").capitalize()
                    summary_text = (
                        f"Post {action_txt} successfully on {client.site_url}!\n\n"
                        f"Post Title: {p['title']}\n"
                        f"Post ID: {p['id']}\n"
                        f"Status: {status_txt}\n"
                        f"Link: {p['link']}"
                    )
                else:
                    posts_summary = "\n".join([
                        f"  #{p['id']} ({'Updated' if p.get('updated_existing') else 'Created'}, {str(p.get('status') or 'draft').capitalize()}): {p['title']}"
                        for p in created_posts
                    ])
                    summary_text = (
                        f"Completed {len(created_posts)} WordPress posts on {client.site_url}!\n\n"
                        f"Posts:\n{posts_summary}"
                    )
                if saved_local_mp3_paths and local_mp3_dir is not None:
                    mp3_word = "copy" if len(saved_local_mp3_paths) == 1 else "copies"
                    summary_text += (
                        f"\n\nSaved {len(saved_local_mp3_paths)} local MP3 {mp3_word} to:\n"
                        f"{local_mp3_dir}"
                    )

                if cached_entry and cached_entry.get("cache_key"):
                    from remote_media_cache import RemoteMediaCacheManager, format_bytes_human
                    sz_str = format_bytes_human(cached_entry.get("size_bytes", 0))
                    box = QMessageBox(parent_widget)
                    box.setIcon(QMessageBox.Icon.Information)
                    box.setWindowTitle("WordPress Export Complete")
                    box.setText(summary_text)
                    box.setInformativeText(
                        f"This episode's downloaded source media ({sz_str}) is stored in the Managed Remote Media Cache. "
                        "You can keep it cached for quick edits or free the disk space now (re-downloadable later when reopening the .rtvs project)."
                    )
                    free_btn = box.addButton(f"Free Cached Media ({sz_str})", QMessageBox.ButtonRole.ActionRole)
                    ok_btn = box.addButton(QMessageBox.StandardButton.Ok)
                    box.setDefaultButton(ok_btn)
                    box.exec()
                    if box.clickedButton() == free_btn:
                        try:
                            if hasattr(main_window, "player") and hasattr(main_window.player, "stop"):
                                main_window.player.stop()
                            if hasattr(main_window, "player") and hasattr(main_window.player, "setSource"):
                                from PySide6.QtCore import QUrl
                                main_window.player.setSource(QUrl())
                            ok_del, freed_b, del_err = RemoteMediaCacheManager().delete_entry(cached_entry["cache_key"])
                            if ok_del:
                                main_window.audio_file = None
                                if hasattr(main_window, "statusBar"):
                                    main_window.statusBar().showMessage(f"Freed cached source media ({format_bytes_human(freed_b)}).")
                            elif del_err:
                                QMessageBox.warning(parent_widget, "Could Not Free Cached Media", del_err)
                        except Exception as free_exc:
                            QMessageBox.warning(parent_widget, "Could Not Free Cached Media", str(free_exc))
                else:
                    QMessageBox.information(parent_widget, "WordPress Export Complete", summary_text)
            elif created_posts and failed_posts:
                success_summary = "\n".join([f"  #{p['id']}: {p['title']}" for p in created_posts])
                fail_summary = "\n".join([f"  {f['title']}: {f['error']}" for f in failed_posts])
                QMessageBox.warning(
                    parent_widget,
                    "WordPress Export Finished with Errors",
                    f"Completed {len(created_posts)} of {total_posts} draft posts.\n\n"
                    f"Created Posts:\n{success_summary}\n\n"
                    f"Failed Posts:\n{fail_summary}",
                )
            elif failed_posts:
                fail_summary = "\n".join([f"  {f['title']}: {f['error']}" for f in failed_posts])
                has_auth_err = any(is_wp_auth_error(f.get("error", "")) for f in failed_posts)
                if has_auth_err:
                    reply = QMessageBox.question(
                        parent_widget,
                        "WordPress Credentials Required",
                        f"WordPress export failed due to invalid or expired credentials:\n\n{fail_summary}\n\nWould you like to enter or correct your website URL and login details now?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.Yes,
                    )
                    if reply == QMessageBox.StandardButton.Yes:
                        dlg = WordPressSettingsDialog(parent=parent_widget)
                        if dlg.exec():
                            if self.tab_widget:
                                self.tab_widget._update_wp_conn_status()
                                self.tab_widget._populate_wp_export_metadata(force_refresh=True)
                else:
                    QMessageBox.critical(
                        parent_widget,
                        "WordPress Export Failed",
                        f"None of the {len(failed_posts)} posts could be exported to WordPress.\n\n"
                        f"Errors:\n{fail_summary}",
                    )
        return len(created_posts) > 0


class WordPressPostMetadataDialog(QDialog):
    """Full-featured WordPress post & story metadata editor dialog."""

    def __init__(self, parent: Optional[QWidget], main_window: Any, target_story_index: Optional[int] = None):
        super().__init__(parent)
        self.main_window = main_window
        self.target_story_index = target_story_index
        self.setObjectName("wordpress_post_metadata_dialog")
        self.setWindowTitle("WordPress Post Metadata & Story Settings")
        self.resize(920, 600)
        self.setMinimumSize(720, 480)
        from PySide6.QtCore import Qt
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        self.tab_widget = WordPressExportTabWidget(self, self.main_window, metadata_editor_mode=False)
        layout.addWidget(self.tab_widget, 1)

        # Bottom buttons: Save and Close in bottom right
        btn_box = QHBoxLayout()
        btn_box.setSpacing(8)

        self.save_btn = QPushButton("Save", self)
        self.save_btn.setObjectName("wp_save_btn")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 18px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.save_btn.clicked.connect(self._on_save_clicked)

        self.close_btn = QPushButton("Close", self)
        self.close_btn.setObjectName("wp_close_btn")
        self.close_btn.setStyleSheet("QPushButton { padding: 6px 14px; border-radius: 4px; }")
        self.close_btn.clicked.connect(self._on_close_clicked)

        # Backward compatibility alias
        self.save_close_btn = self.close_btn

        btn_box.addStretch()
        btn_box.addWidget(self.save_btn)
        btn_box.addWidget(self.close_btn)
        layout.addLayout(btn_box)

        # Select target story if specified
        if self.target_story_index is not None and hasattr(self.tab_widget, "wp_posts_list"):
            # index 0 is Full Episode, index 1..N are stories
            post_idx = self.target_story_index + 1
            if 0 <= post_idx < self.tab_widget.wp_posts_list.count():
                self.tab_widget.wp_posts_list.setCurrentRow(post_idx)

    def _on_save_clicked(self):
        self.tab_widget.save_all_posts_to_project()
        orig = self.save_btn.text()
        self.save_btn.setText("Saved ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: self.save_btn.setText(orig) if not self.isHidden() else None)

    def _on_close_clicked(self):
        self.tab_widget.save_all_posts_to_project()
        self.accept()

    def _on_save_and_close(self):
        self._on_close_clicked()

    def done(self, r: int):
        try:
            self.tab_widget.save_all_posts_to_project()
        except Exception:
            pass
        try:
            if hasattr(self.tab_widget, "cleanup") and callable(self.tab_widget.cleanup):
                self.tab_widget.cleanup()
        except Exception:
            pass
        super().done(r)

    def closeEvent(self, event):
        try:
            self.tab_widget.save_all_posts_to_project()
        except Exception:
            pass
        try:
            if hasattr(self.tab_widget, "cleanup") and callable(self.tab_widget.cleanup):
                self.tab_widget.cleanup()
        except Exception:
            pass
        super().closeEvent(event)


from plugins.wordpress.castos import (
    SS_PODCAST_AUDIO_FILE,
    SS_PODCAST_AUDIO_FILE_ID,
    SS_PODCAST_DURATION,
    SS_PODCAST_FILESIZE,
    SS_PODCAST_FEED,
    SS_PODCAST_EPISODE_TYPE,
    CASTOS_SHORTCODE,
    CASTOS_PLAYER_BLOCK,
    build_castos_post_meta,
    format_castos_duration,
    fetch_castos_feeds,
)


__all__ = [
    "WordPressExportDestination",
    "WordPressExportTabWidget",
    "WordPressPostMetadataDialog",
    "capture_video_frame",
    "build_wp_post_items",
    "build_episode_stories_toc",
    "format_parent_episode_notice",
    "is_wp_auth_error",
    "SS_PODCAST_AUDIO_FILE",
    "SS_PODCAST_AUDIO_FILE_ID",
    "SS_PODCAST_DURATION",
    "SS_PODCAST_FILESIZE",
    "SS_PODCAST_FEED",
    "SS_PODCAST_EPISODE_TYPE",
    "CASTOS_SHORTCODE",
    "CASTOS_PLAYER_BLOCK",
    "build_castos_post_meta",
    "format_castos_duration",
    "fetch_castos_feeds",
]
