"""Background QThread worker for non-blocking YouTube thumbnail frame capture."""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class YouTubeFrameCaptureWorker(QThread):
    """Captures a single video frame via FFmpeg off the Qt GUI thread."""

    finished_signal = Signal(int, str, bool)  # gen, output_path, ok

    def __init__(self, gen: int, video_path: str, timestamp: float, output_path: str):
        super().__init__()
        self.gen = int(gen)
        self.video_path = str(video_path)
        self.timestamp = float(timestamp)
        self.output_path = str(output_path)

    def run(self):
        ok = False
        try:
            if not self.isInterruptionRequested():
                from plugins.youtube.export_destination import capture_video_frame
                ok = bool(capture_video_frame(self.video_path, self.timestamp, self.output_path))
        except Exception:
            ok = False
        if not self.isInterruptionRequested():
            self.finished_signal.emit(self.gen, self.output_path, ok)
