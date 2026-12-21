"""Background QThread worker for publishing individual WordPress stories."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import QThread, Signal

if TYPE_CHECKING:
    from plugins.wordpress.client import WordPressClient


class WordPressPublishWorker(QThread):
    """Background thread that uploads featured media and publishes a WordPress post."""

    finished_signal = Signal(bool, str, object)

    def __init__(
        self,
        client: WordPressClient,
        title: str,
        content: str,
        excerpt: str,
        status: str,
        image_path: Optional[str],
        image_caption: str = "",
        image_alt_text: str = "",
    ):
        super().__init__()
        self.client = client
        self.title = title
        self.content = content
        self.excerpt = excerpt
        self.status = status
        self.image_path = image_path
        self.image_caption = str(image_caption or "")
        self.image_alt_text = str(image_alt_text or "")

    def run(self):
        try:
            featured_media_id = None
            if self.image_path and Path(self.image_path).exists():
                upload_res = self.client.upload_media(self.image_path)
                featured_media_id = upload_res.get("id")
                cap = self.image_caption.strip()
                alt = self.image_alt_text.strip()
                if featured_media_id and (cap or alt) and hasattr(self.client, "update_media_metadata"):
                    try:
                        self.client.update_media_metadata(
                            int(featured_media_id),
                            caption=cap or None,
                            alt_text=alt or None,
                        )
                    except Exception:
                        pass

            # Create post
            post_res = self.client.create_post(
                title=self.title,
                content=self.content,
                excerpt=self.excerpt,
                status=self.status,
            )

            # If featured media was uploaded, attach it safely via client._post_request
            if featured_media_id and post_res.get("id"):
                post_id = post_res["id"]
                url = f"{self.client.api_base}/posts/{post_id}"
                resp = self.client._post_request(url, json={"featured_media": featured_media_id}, timeout=20)
                if resp.status_code not in (200, 201):
                    raise RuntimeError(f"Failed to attach featured image (HTTP {resp.status_code}): {resp.text[:200]}")
                post_res["featured_media"] = featured_media_id

            self.finished_signal.emit(True, "Success", post_res)
        except Exception as exc:
            self.finished_signal.emit(False, str(exc), None)


class YouTubeThumbnailFetchWorker(QThread):
    """Background thread that downloads and caches a YouTube video's default thumbnail."""

    finished_signal = Signal(str, str)

    def __init__(self, video_id: str, thumbnail_url: str = "", timeout: float = 8.0, parent=None):
        super().__init__(parent)
        self.video_id = str(video_id or "").strip()
        self.thumbnail_url = str(thumbnail_url or "").strip()
        self.timeout = float(timeout)

    def run(self):
        try:
            if self.isInterruptionRequested():
                self.finished_signal.emit(self.video_id, "")
                return
            from plugins.wordpress.wp_thumbnail_defaults import ensure_youtube_thumbnail_cached

            cached = ensure_youtube_thumbnail_cached(
                self.video_id,
                thumbnail_url=self.thumbnail_url,
                timeout=self.timeout,
            )
            self.finished_signal.emit(self.video_id, str(cached) if cached else "")
        except Exception:
            self.finished_signal.emit(self.video_id, "")


class WordPressMetadataWorker(QThread):
    """Background thread that fetches WordPress categories, authors, and podcast feeds."""

    finished_signal = Signal(bool, str, dict)

    def __init__(self, client, test_conn: bool = False, feeds_only: bool = False):
        super().__init__()
        self.client = client
        self.test_conn = bool(test_conn)
        self.feeds_only = bool(feeds_only)

    def run(self):
        try:
            if self.isInterruptionRequested():
                return
            if self.test_conn and hasattr(self.client, "test_connection"):
                ok, msg = self.client.test_connection()
                if not ok:
                    self.finished_signal.emit(False, str(msg or "Connection failed"), {})
                    return
            if self.feeds_only:
                feeds = self.client.get_podcast_feeds() if hasattr(self.client, "get_podcast_feeds") else []
                self.finished_signal.emit(True, "", {"podcast_feeds": feeds or []})
                return
            cats = self.client.get_categories() if hasattr(self.client, "get_categories") else []
            if self.isInterruptionRequested():
                return
            auths = self.client.get_authors() if hasattr(self.client, "get_authors") else []
            if self.isInterruptionRequested():
                return
            feeds = self.client.get_podcast_feeds() if hasattr(self.client, "get_podcast_feeds") else []
            self.finished_signal.emit(True, "", {"categories": cats or [], "authors": auths or [], "podcast_feeds": feeds or []})
        except Exception as exc:
            self.finished_signal.emit(False, str(exc), {})


class WPVideoFrameCaptureWorker(QThread):
    """Background thread that grabs a single video thumbnail frame via FFmpeg."""

    finished_signal = Signal(int, int, float, str, bool)

    def __init__(self, gen: int, post_index: int, media_file: str, pos: float, out_path: str, parent=None):
        super().__init__(parent)
        self.gen = int(gen)
        self.post_index = int(post_index)
        self.media_file = str(media_file)
        self.pos = float(pos)
        self.out_path = str(out_path)

    def run(self):
        ok = False
        try:
            if not self.isInterruptionRequested():
                from plugins.wordpress.wp_post_builder import capture_video_frame
                ok = bool(capture_video_frame(self.media_file, self.pos, self.out_path, timeout=12.0))
        except Exception:
            ok = False
        if not self.isInterruptionRequested():
            self.finished_signal.emit(self.gen, self.post_index, self.pos, self.out_path, ok)


class WordPressCallableWorker(QThread):
    """Generic background QThread worker for WordPress REST lookups and MP3 downloads."""

    finished_signal = Signal(object)
    error_signal = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            if self.isInterruptionRequested():
                return
            result = self._fn()
            if not self.isInterruptionRequested():
                self.finished_signal.emit(result)
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.error_signal.emit(str(exc))


class WordPressConnectionTestWorker(QThread):
    """Background QThread worker for testing WordPress site credentials off the GUI thread."""

    finished_signal = Signal(bool, str)

    def __init__(self, url: str, username: str, password: str, parent=None):
        super().__init__(parent)
        self._url = str(url or "")
        self._username = str(username or "")
        self._password = str(password or "")

    def run(self):
        try:
            if self.isInterruptionRequested():
                return
            from plugins.wordpress.client import WordPressClient
            client = WordPressClient(self._url, self._username, self._password)
            ok, msg = client.test_connection()
            if not self.isInterruptionRequested():
                self.finished_signal.emit(bool(ok), str(msg or ""))
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.finished_signal.emit(False, str(exc))


class WordPressExportTaskWorker(QThread):
    """Cancellable background QThread worker for blocking WordPress HTTP/FFmpeg export tasks."""

    progress_signal = Signal(int, int, str)
    finished_signal = Signal(bool, object, str)

    def __init__(self, task_fn, parent=None):
        super().__init__(parent)
        self._task_fn = task_fn
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True
        self.requestInterruption()

    def is_cancelled(self) -> bool:
        return bool(self._cancelled or self.isInterruptionRequested())

    def run(self):
        try:
            if self.is_cancelled():
                self.finished_signal.emit(False, None, "Export cancelled by user.")
                return

            def _emit_progress(step: int, step_total: int, description: str) -> None:
                if not self.is_cancelled():
                    self.progress_signal.emit(int(step), int(max(1, step_total)), str(description or ""))

            result = self._task_fn(_emit_progress, self.is_cancelled)
            if self.is_cancelled():
                self.finished_signal.emit(False, None, "Export cancelled by user.")
            else:
                self.finished_signal.emit(True, result, "")
        except Exception as exc:
            self.finished_signal.emit(False, None, str(exc))


_DETACHED_WP_TASK_WORKERS: set = set()


def run_cancellable_wp_task(
    task_fn,
    *,
    main_window=None,
    on_progress=None,
    progress_dialog=None,
):
    """Run ``task_fn(progress_cb, cancel_check)`` off the Qt GUI thread while keeping UI responsive.

    In ``RTVS_TEST_MODE`` (unless ``RTVS_FORCE_WP_ASYNC=1`` is set), runs synchronously so
    fast mock-based unit tests keep sub-second execution without spawning extra QThreads.
    """
    import os
    from PySide6.QtCore import QEventLoop
    from PySide6.QtWidgets import QApplication

    force_async = os.environ.get("RTVS_FORCE_WP_ASYNC") == "1"
    if (os.environ.get("RTVS_TEST_MODE") and not force_async) or QApplication.instance() is None:
        def _sync_progress(step: int, step_total: int, desc: str) -> None:
            if callable(on_progress):
                on_progress(step, step_total, desc)

        def _sync_cancel() -> bool:
            return bool(getattr(main_window, "export_cancelled", False))

        return task_fn(_sync_progress, _sync_cancel)

    worker = WordPressExportTaskWorker(task_fn)
    loop = QEventLoop()
    outcome = {"done": False, "ok": False, "result": None, "error": ""}

    def _on_prog(step: int, step_total: int, desc: str) -> None:
        if callable(on_progress):
            on_progress(step, step_total, desc)

    def _on_done(ok: bool, result: object, err: str) -> None:
        outcome["done"] = True
        outcome["ok"] = ok
        outcome["result"] = result
        outcome["error"] = err
        if loop.isRunning():
            loop.quit()

    def _on_cancel_requested() -> None:
        if main_window is not None:
            main_window.export_cancelled = True
        worker.cancel()

    worker.progress_signal.connect(_on_prog)
    worker.finished_signal.connect(_on_done)
    worker.finished.connect(loop.quit)

    cancel_conns = []
    if progress_dialog is not None and hasattr(progress_dialog, "canceled"):
        try:
            progress_dialog.canceled.connect(_on_cancel_requested)
            cancel_conns.append((progress_dialog.canceled, _on_cancel_requested))
        except Exception:
            pass
    cancel_btn = getattr(main_window, "cancel_button", None) if main_window is not None else None
    if cancel_btn is not None and hasattr(cancel_btn, "clicked"):
        try:
            cancel_btn.clicked.connect(_on_cancel_requested)
            cancel_conns.append((cancel_btn.clicked, _on_cancel_requested))
        except Exception:
            pass

    worker.start()
    try:
        if not outcome["done"]:
            loop.exec()
        if not outcome["done"]:
            QApplication.processEvents()
    finally:
        for sig, slot in cancel_conns:
            try:
                sig.disconnect(slot)
            except Exception:
                pass
        if worker.isRunning():
            worker.cancel()
            worker.wait(250)
        if worker.isRunning():
            _DETACHED_WP_TASK_WORKERS.add(worker)
            worker.finished.connect(lambda *_, w=worker: _DETACHED_WP_TASK_WORKERS.discard(w))
            worker.finished.connect(worker.deleteLater)
        else:
            worker.deleteLater()

    if not outcome["ok"]:
        err_msg = outcome["error"] or "WordPress operation failed."
        if "cancelled" in err_msg.lower():
            if main_window is not None:
                main_window.export_cancelled = True
            raise InterruptedError(err_msg)
        raise RuntimeError(err_msg)
    return outcome["result"]


__all__ = [
    "WordPressPublishWorker",
    "YouTubeThumbnailFetchWorker",
    "WordPressMetadataWorker",
    "WPVideoFrameCaptureWorker",
    "WordPressCallableWorker",
    "WordPressConnectionTestWorker",
    "WordPressExportTaskWorker",
    "run_cancellable_wp_task",
]
