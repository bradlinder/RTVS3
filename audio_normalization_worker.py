"""Background QThread worker for non-blocking EBU R128 loudness probing."""

from __future__ import annotations

from pathlib import Path

from audio_normalization import (
    DEFAULT_QUIET_THRESHOLD_DBFS,
    DEFAULT_QUIET_THRESHOLD_LUFS,
    DEFAULT_TARGET_LUFS,
    probe_media_loudness,
)

try:
    from PySide6.QtCore import QObject, QThread, Signal
except ImportError:
    class QObject:  # type: ignore
        def __init__(self, parent=None):
            pass

    class QThread:  # type: ignore
        def __init__(self, parent=None):
            pass

        def start(self):
            self.run()

        def isRunning(self):
            return False

    def Signal(*args, **kwargs):  # type: ignore
        class _Sig:
            def connect(self, slot):
                pass

            def disconnect(self, slot=None):
                pass

            def emit(self, *a, **k):
                pass
        return _Sig()


class AudioLoudnessProbeWorker(QThread):
    """Background worker thread to probe audio loudness without freezing Qt GUI."""

    probed = Signal(object)  # LoudnessReport
    error = Signal(str)

    def __init__(
        self,
        media_path: str | Path,
        target_lufs: float = DEFAULT_TARGET_LUFS,
        quiet_threshold_lufs: float = DEFAULT_QUIET_THRESHOLD_LUFS,
        quiet_threshold_dbfs: float = DEFAULT_QUIET_THRESHOLD_DBFS,
        timeout: float = 15.0,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self.media_path = str(media_path)
        self.target_lufs = float(target_lufs)
        self.quiet_threshold_lufs = float(quiet_threshold_lufs)
        self.quiet_threshold_dbfs = float(quiet_threshold_dbfs)
        self.timeout = float(timeout)
        self._canceled = False

    def cancel(self):
        """Request worker cancellation."""
        self._canceled = True

    def run(self):
        """Execute non-blocking probe in background."""
        if self._canceled:
            return
        report = probe_media_loudness(
            self.media_path,
            target_lufs=self.target_lufs,
            quiet_threshold_lufs=self.quiet_threshold_lufs,
            quiet_threshold_dbfs=self.quiet_threshold_dbfs,
            timeout=self.timeout,
        )
        if self._canceled:
            return
        if report.error:
            self.error.emit(report.error)
        self.probed.emit(report)


class VideoAudioRemuxWorker(QThread):
    """Cancellable background QThread for FFmpeg `-c:v copy` video remuxing."""

    remux_succeeded = Signal(str)
    remux_failed = Signal(str)
    remux_cancelled = Signal()

    def __init__(
        self,
        original_video_path: str | Path,
        replacement_audio_path: str | Path,
        output_video_path: str | Path | None = None,
        timeout: int = 300,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        import threading

        self.original_video_path = str(original_video_path)
        self.replacement_audio_path = str(replacement_audio_path)
        self.output_video_path = str(output_video_path) if output_video_path else None
        self.timeout = int(timeout)
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        from audio_replacement import remux_video_with_processed_audio

        try:
            out_p = remux_video_with_processed_audio(
                self.original_video_path,
                self.replacement_audio_path,
                self.output_video_path,
                timeout=self.timeout,
                cancel_event=self._cancel_event,
            )
            if self._cancel_event.is_set():
                self.remux_cancelled.emit()
                return
            self.remux_succeeded.emit(str(out_p))
        except InterruptedError:
            self.remux_cancelled.emit()
        except Exception as exc:
            if self._cancel_event.is_set():
                self.remux_cancelled.emit()
            else:
                self.remux_failed.emit(str(exc))


__all__ = ["AudioLoudnessProbeWorker", "VideoAudioRemuxWorker"]
