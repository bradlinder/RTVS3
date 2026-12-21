"""Completion and error summary dialogs for WordPress exports."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import QMessageBox, QWidget

from plugins.wordpress.client import WordPressSettingsDialog, is_wp_auth_error


def open_exports_folder(folder_path: Path) -> bool:
    """Open the local Exports directory in the system file manager."""
    target = Path(folder_path)
    if target.is_file():
        target = target.parent
    try:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        return bool(QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))))
    except Exception:
        return False


def show_wordpress_export_summary(
    parent_widget: QWidget,
    main_window: Any,
    tab_widget: Any,
    site_url: str,
    created_posts: List[Dict[str, Any]],
    failed_posts: List[Dict[str, Any]],
    total_posts: int,
    saved_local_mp3_paths: List[str],
    local_mp3_dir: Optional[Path],
    cached_entry: Optional[Dict[str, Any]],
) -> None:
    """Display WordPress export completion, partial-error, or failure dialogs."""
    if created_posts and not failed_posts:
        if len(created_posts) == 1:
            p = created_posts[0]
            action_txt = "updated" if p.get("updated_existing") else "created"
            status_txt = str(p.get("status") or "draft").capitalize()
            summary_text = (
                f"Post {action_txt} successfully on {site_url}!\n\n"
                f"Post Title: {p['title']}\n"
                f"Post ID: {p['id']}\n"
                f"Status: {status_txt}\n"
                f"Link: {p['link']}"
            )
        else:
            posts_summary = "\n".join([
                f"  #{p['id']} ({'Updated' if p.get('updated_existing') else 'Created'}, "
                f"{str(p.get('status') or 'draft').capitalize()}): {p['title']}"
                for p in created_posts
            ])
            summary_text = (
                f"Completed {len(created_posts)} WordPress posts on {site_url}!\n\n"
                f"Posts:\n{posts_summary}"
            )
        if saved_local_mp3_paths and local_mp3_dir is not None:
            mp3_word = "copy" if len(saved_local_mp3_paths) == 1 else "copies"
            summary_text += (
                f"\n\nSaved {len(saved_local_mp3_paths)} local MP3 {mp3_word} to:\n"
                f"{local_mp3_dir}"
            )

        has_cached_media = bool(cached_entry and cached_entry.get("cache_key"))
        has_local_mp3s = bool(saved_local_mp3_paths and local_mp3_dir is not None)

        if has_cached_media or has_local_mp3s:
            box = QMessageBox(parent_widget)
            box.setIcon(QMessageBox.Icon.Information)
            box.setWindowTitle("WordPress Export Complete")
            box.setText(summary_text)
            free_btn = None
            open_exports_btn = None
            if has_cached_media and cached_entry is not None:
                from remote_media_cache import RemoteMediaCacheManager, format_bytes_human
                sz_str = format_bytes_human(cached_entry.get("size_bytes", 0))
                box.setInformativeText(
                    f"This episode's downloaded source media ({sz_str}) is stored in the Managed Remote Media Cache. "
                    "You can keep it cached for quick edits or free the disk space now "
                    "(re-downloadable later when reopening the .rtvs project)."
                )
                free_btn = box.addButton(f"Free Cached Media ({sz_str})", QMessageBox.ButtonRole.ActionRole)
            if has_local_mp3s:
                open_exports_btn = box.addButton("Open Exports Folder", QMessageBox.ButtonRole.ActionRole)
            ok_btn = box.addButton(QMessageBox.StandardButton.Ok)
            box.setDefaultButton(ok_btn)
            try:
                import ui_i18n
                ui_i18n.localize_widget_tree(box, ui_i18n.get_ui_language(main_window or parent_widget))
            except Exception:
                pass
            box.exec()
            clicked = box.clickedButton()
            if open_exports_btn is not None and clicked == open_exports_btn and local_mp3_dir is not None:
                open_exports_folder(local_mp3_dir)
            elif free_btn is not None and clicked == free_btn and cached_entry is not None:
                try:
                    from remote_media_cache import RemoteMediaCacheManager, format_bytes_human
                    if hasattr(main_window, "player") and hasattr(main_window.player, "stop"):
                        main_window.player.stop()
                    if hasattr(main_window, "player") and hasattr(main_window.player, "setSource"):
                        from PySide6.QtCore import QUrl
                        main_window.player.setSource(QUrl())
                    ok_del, freed_b, del_err = RemoteMediaCacheManager().delete_entry(cached_entry["cache_key"])
                    if ok_del:
                        main_window.audio_file = None
                        if hasattr(main_window, "statusBar"):
                            main_window.statusBar().showMessage(
                                f"Freed cached source media ({format_bytes_human(freed_b)})."
                            )
                    elif del_err:
                        QMessageBox.warning(parent_widget, "Could Not Free Cached Media", del_err)
                except Exception as free_exc:
                    QMessageBox.warning(parent_widget, "Could Not Free Cached Media", str(free_exc))
        else:
            QMessageBox.information(parent_widget, "WordPress Export Complete", summary_text)
    elif created_posts and failed_posts:
        success_summary = "\n".join([f"  #{p['id']}: {p['title']}" for p in created_posts])
        fail_summary = "\n".join([f"  {f['title']}: {f['error']}" for f in failed_posts])
        warn_text = (
            f"Completed {len(created_posts)} of {total_posts} draft posts.\n\n"
            f"Created Posts:\n{success_summary}\n\n"
            f"Failed Posts:\n{fail_summary}"
        )
        if saved_local_mp3_paths and local_mp3_dir is not None:
            mp3_word = "copy" if len(saved_local_mp3_paths) == 1 else "copies"
            warn_text += (
                f"\n\nSaved {len(saved_local_mp3_paths)} local MP3 {mp3_word} to:\n"
                f"{local_mp3_dir}"
            )
            box = QMessageBox(parent_widget)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("WordPress Export Finished with Errors")
            box.setText(warn_text)
            open_exports_btn = box.addButton("Open Exports Folder", QMessageBox.ButtonRole.ActionRole)
            ok_btn = box.addButton(QMessageBox.StandardButton.Ok)
            box.setDefaultButton(ok_btn)
            try:
                import ui_i18n
                ui_i18n.localize_widget_tree(box, ui_i18n.get_ui_language(main_window or parent_widget))
            except Exception:
                pass
            box.exec()
            if box.clickedButton() == open_exports_btn:
                open_exports_folder(local_mp3_dir)
        else:
            QMessageBox.warning(parent_widget, "WordPress Export Finished with Errors", warn_text)
    elif failed_posts:
        fail_summary = "\n".join([f"  {f['title']}: {f['error']}" for f in failed_posts])
        has_auth_err = any(is_wp_auth_error(f.get("error", "")) for f in failed_posts)
        if has_auth_err:
            reply = QMessageBox.question(
                parent_widget,
                "WordPress Credentials Required",
                f"WordPress export failed due to invalid or expired credentials:\n\n{fail_summary}\n\n"
                "Would you like to enter or correct your website URL and login details now?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                dlg = WordPressSettingsDialog(parent=parent_widget)
                if dlg.exec():
                    if tab_widget:
                        tab_widget._update_wp_conn_status()
                        tab_widget._populate_wp_export_metadata(force_refresh=True)
        else:
            QMessageBox.critical(
                parent_widget,
                "WordPress Export Failed",
                f"None of the {len(failed_posts)} posts could be exported to WordPress.\n\n"
                f"Errors:\n{fail_summary}",
            )
