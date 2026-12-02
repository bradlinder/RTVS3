"""assembly/trim_dialog.py — Visual Mini-Waveform Trimmer Dialog for Story Builder.

Lets users see the actual audio waveform (including 2-second handles before/after
the clip), drag Start/End trim handles to cut trailing silence or crosstalk,
and audition the trimmed slice with a live playhead.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from prs_shared import ffmpeg_path
from .background_worker import ClipAuditionRenderWorker, ClipWaveformPeaksWorker
from .model import AssemblyClip
from .preview_renderer import AssemblyPreviewSession


class _TrimWaveformCanvas(QWidget):
    """Interactive waveform canvas with draggable Start/End trim handles."""

    handles_changed = Signal(float, float)  # (pad_in, pad_out)

    def __init__(
        self,
        peaks: List[float],
        win_start: float,
        win_end: float,
        clip_start: float,
        clip_end: float,
        pad_in: float,
        pad_out: float,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._peaks = peaks or [0.0] * 120
        self._win_start = win_start
        self._win_end = max(win_start + 0.1, win_end)
        self._clip_start = clip_start
        self._clip_end = clip_end
        self._pad_in = pad_in
        self._pad_out = pad_out
        self._playhead_sec: Optional[float] = None
        self._dragging: Optional[str] = None
        self.setMinimumHeight(110)
        self.setCursor(Qt.CursorShape.SplitHCursor)

    def set_peaks(self, peaks: List[float]) -> None:
        self._peaks = list(peaks) if peaks else [0.0] * 120
        self.update()

    def set_padding(self, pad_in: float, pad_out: float) -> None:
        self._pad_in = pad_in
        self._pad_out = pad_out
        self.update()

    def set_playhead(self, sec: Optional[float]) -> None:
        self._playhead_sec = sec
        self.update()

    def _eff_start(self) -> float:
        return max(self._win_start, min(self._clip_end, self._clip_start - self._pad_in))

    def _eff_end(self) -> float:
        return max(self._eff_start() + 0.05, min(self._win_end, self._clip_end + self._pad_out))

    def _sec_to_x(self, sec: float) -> float:
        span = self._win_end - self._win_start
        return ((sec - self._win_start) / span) * max(1, self.width())

    def _x_to_sec(self, x: float) -> float:
        span = self._win_end - self._win_start
        ratio = max(0.0, min(1.0, x / max(1, self.width())))
        return self._win_start + ratio * span

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        w, h = self.width(), self.height()
        painter.fillRect(0, 0, w, h, QColor(24, 26, 32))

        x_in = self._sec_to_x(self._eff_start())
        x_out = self._sec_to_x(self._eff_end())
        painter.fillRect(int(x_in), 0, max(2, int(x_out - x_in)), h, QColor(74, 144, 226, 28))

        n = len(self._peaks)
        mid_y = h / 2.0
        bar_w = max(1.0, w / max(1, n))
        for i, amp in enumerate(self._peaks):
            bx = i * bar_w
            bh = max(2.0, amp * (h * 0.84))
            inside = x_in <= bx <= x_out
            painter.fillRect(
                int(bx),
                int(mid_y - bh / 2.0),
                max(1, int(bar_w - 0.5)),
                int(bh),
                QColor("#58a6ff") if inside else QColor("#4a505c"),
            )

        painter.setPen(QPen(QColor("#50B87A"), 2))
        painter.drawLine(int(x_in), 0, int(x_in), h)
        painter.setPen(QPen(QColor("#E06C75"), 2))
        painter.drawLine(int(x_out), 0, int(x_out), h)

        if self._playhead_sec is not None:
            px = self._sec_to_x(self._playhead_sec)
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawLine(int(px), 0, int(px), h)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            x = event.position().x()
            x_in = self._sec_to_x(self._eff_start())
            x_out = self._sec_to_x(self._eff_end())
            self._dragging = "in" if abs(x - x_in) <= abs(x - x_out) else "out"
            self._update_drag(x)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            self._update_drag(event.position().x())

    def mouseReleaseEvent(self, event) -> None:
        self._dragging = None

    def _update_drag(self, x: float) -> None:
        sec = self._x_to_sec(x)
        if self._dragging == "in":
            sec = min(sec, self._eff_end() - 0.05)
            self._pad_in = round(self._clip_start - sec, 2)
        elif self._dragging == "out":
            sec = max(sec, self._eff_start() + 0.05)
            self._pad_out = round(sec - self._clip_end, 2)
        self.update()
        self.handles_changed.emit(self._pad_in, self._pad_out)


class ClipTrimDialog(QDialog):
    """Modal mini-waveform trimmer dialog returning `(pad_in, pad_out)` on Accept."""

    def __init__(
        self,
        clip: AssemblyClip,
        audio_path: Path,
        *,
        base_dir: Optional[Path] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._clip = clip
        self._audio_path = audio_path
        self._base_dir = base_dir
        self._pad_in = clip.pad_in
        self._pad_out = clip.pad_out
        self._win_start = max(0.0, clip.start - 2.0)
        self._win_end = clip.end + 2.0
        self._peaks_token = 0
        self._peaks_worker: Optional[ClipWaveformPeaksWorker] = None
        self._audition_token = 0
        self._audition_worker: Optional[ClipAuditionRenderWorker] = None
        self._source_transcript = None
        try:
            proj_p = clip.resolve_project_path(base_dir=base_dir)
            if proj_p is not None and proj_p.exists():
                from prs_shared import read_rtvs_project_file
                data = read_rtvs_project_file(proj_p)
                if isinstance(data, dict):
                    self._source_transcript = data.get("transcript")
        except Exception:
            self._source_transcript = None
        self._session = AssemblyPreviewSession()
        self._player = QMediaPlayer(self)
        self._audio_out = QAudioOutput(self)
        self._player.setAudioOutput(self._audio_out)
        self._player.positionChanged.connect(self._on_pos_changed)
        self._player.playbackStateChanged.connect(self._on_state_changed)

        self.setWindowTitle("Trim Audio Clip")
        self.setMinimumWidth(560)
        self._build_ui()
        self._start_peaks_load()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        info = QLabel(
            f"{self._clip.speaker or 'Speaker'} — {self._audio_path.name}  "
            f"(drag green Start / red End handles, or adjust spinboxes)",
            self,
        )
        layout.addWidget(info)

        self.canvas = _TrimWaveformCanvas(
            [],
            self._win_start,
            self._win_end,
            self._clip.start,
            self._clip.end,
            self._pad_in,
            self._pad_out,
            parent=self,
        )
        self.canvas.handles_changed.connect(self._on_canvas_handles)
        layout.addWidget(self.canvas)

        self.text_preview_label = QLabel("", self)
        self.text_preview_label.setWordWrap(True)
        self.text_preview_label.setStyleSheet(
            "background: #181a20; border: 1px solid #2e3340; border-radius: 4px; padding: 6px 8px; color: #c9d1d9;"
        )
        layout.addWidget(self.text_preview_label)
        self._update_text_preview()

        ctrl_row = QHBoxLayout()
        ctrl_row.addWidget(QLabel("Trim In (s):", self))
        self.in_spin = QDoubleSpinBox(self)
        self.in_spin.setRange(-30.0, 10.0)
        self.in_spin.setSingleStep(0.05)
        self.in_spin.setDecimals(2)
        self.in_spin.setValue(self._pad_in)
        self.in_spin.valueChanged.connect(self._on_spin_changed)
        ctrl_row.addWidget(self.in_spin)

        ctrl_row.addWidget(QLabel("Trim Out (s):", self))
        self.out_spin = QDoubleSpinBox(self)
        self.out_spin.setRange(-30.0, 10.0)
        self.out_spin.setSingleStep(0.05)
        self.out_spin.setDecimals(2)
        self.out_spin.setValue(self._pad_out)
        self.out_spin.valueChanged.connect(self._on_spin_changed)
        ctrl_row.addWidget(self.out_spin)

        self.play_btn = QPushButton("Play Trimmed Clip", self)
        self.play_btn.clicked.connect(self._play_trimmed)
        ctrl_row.addWidget(self.play_btn)

        stop_btn = QPushButton("Stop", self)
        stop_btn.clicked.connect(self._player.stop)
        ctrl_row.addWidget(stop_btn)

        reset_btn = QPushButton("Reset", self)
        reset_btn.clicked.connect(self._reset_trims)
        ctrl_row.addWidget(reset_btn)
        layout.addLayout(ctrl_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton("Cancel", self)
        cancel_btn.clicked.connect(self.reject)
        apply_btn = QPushButton("Apply", self)
        apply_btn.setDefault(True)
        apply_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(apply_btn)
        layout.addLayout(btn_row)

    def _on_canvas_handles(self, pad_in: float, pad_out: float) -> None:
        self._pad_in = pad_in
        self._pad_out = pad_out
        self.in_spin.blockSignals(True)
        self.out_spin.blockSignals(True)
        self.in_spin.setValue(pad_in)
        self.out_spin.setValue(pad_out)
        self.in_spin.blockSignals(False)
        self.out_spin.blockSignals(False)
        self._update_text_preview()

    def _on_spin_changed(self, _v: float) -> None:
        self._pad_in = self.in_spin.value()
        self._pad_out = self.out_spin.value()
        self.canvas.set_padding(self._pad_in, self._pad_out)
        self._update_text_preview()

    def _update_text_preview(self) -> None:
        eff_s = max(0.0, min(self._clip.end, self._clip.start - self._pad_in))
        eff_e = max(eff_s + 0.05, self._clip.end + self._pad_out)
        preview_txt = ""
        if self._source_transcript:
            try:
                from .source_bin import extract_transcript_snippet
                snip, _spk, _w = extract_transcript_snippet(self._source_transcript, eff_s, eff_e)
                preview_txt = snip
            except Exception:
                preview_txt = ""
        if not preview_txt and self._clip.words:
            kept = [
                str(w.get("word") or "").strip()
                for w in self._clip.words
                if float(w.get("end", 0.0) or 0.0) > eff_s + 0.02 and float(w.get("start", 0.0) or 0.0) < eff_e - 0.02
            ]
            preview_txt = " ".join(w for w in kept if w)
        if not preview_txt:
            preview_txt = self._clip.text or "(audio)"
        self.text_preview_label.setText(f"Text in range ({eff_s:.2f}s - {eff_e:.2f}s): {preview_txt}")

    def _reset_trims(self) -> None:
        self.in_spin.setValue(0.0)
        self.out_spin.setValue(0.0)

    def _start_peaks_load(self) -> None:
        self._cancel_peaks_worker()
        token = self._peaks_token
        worker = ClipWaveformPeaksWorker(
            token=token,
            audio_path=self._audio_path,
            start_sec=self._win_start,
            end_sec=self._win_end,
            ffmpeg_exe=ffmpeg_path(),
            parent=self,
        )
        worker.peaks_ready.connect(self._on_peaks_ready)
        self._peaks_worker = worker
        worker.start()

    def _cancel_peaks_worker(self) -> None:
        self._peaks_token += 1
        worker = self._peaks_worker
        if worker is not None:
            try:
                worker.cancel()
                if worker.isRunning():
                    worker.wait(500)
            except Exception:
                pass
            self._peaks_worker = None

    def _on_peaks_ready(self, token: int, peaks: list) -> None:
        if token != self._peaks_token:
            return
        self._peaks_worker = None
        if peaks:
            self.canvas.set_peaks(list(peaks))

    def _cancel_audition_worker(self) -> None:
        self._audition_token += 1
        worker = self._audition_worker
        if worker is not None:
            try:
                worker.cancel()
                if worker.isRunning():
                    worker.wait(500)
            except Exception:
                pass
            self._audition_worker = None

    def _play_trimmed(self) -> None:
        eff_start = max(0.0, min(self._clip.end, self._clip.start - self._pad_in))
        eff_end = max(eff_start + 0.05, self._clip.end + self._pad_out)
        out_wav = self._session.next_output_path()
        self._player.stop()
        self._player.setSource(QUrl())
        self._cancel_audition_worker()
        token = self._audition_token
        self.play_btn.setEnabled(False)
        self.play_btn.setText("Preparing...")
        worker = ClipAuditionRenderWorker(
            token=token,
            audio_path=self._audio_path,
            eff_start=eff_start,
            eff_end=eff_end,
            output_wav=out_wav,
            ffmpeg_exe=ffmpeg_path(),
            parent=self,
        )
        worker.audition_ready.connect(self._on_audition_ready)
        worker.audition_failed.connect(self._on_audition_failed)
        self._audition_worker = worker
        worker.start()

    def _on_audition_ready(self, token: int, wav_path: str, eff_start: float) -> None:
        if token != self._audition_token:
            return
        self._audition_worker = None
        self.play_btn.setEnabled(True)
        self.play_btn.setText("Play Trimmed Clip")
        self._play_eff_start = eff_start
        self._player.setSource(QUrl.fromLocalFile(wav_path))
        self._player.play()

    def _on_audition_failed(self, token: int, _error_msg: str) -> None:
        if token != self._audition_token:
            return
        self._audition_worker = None
        self.play_btn.setEnabled(True)
        self.play_btn.setText("Play Trimmed Clip")

    def _on_pos_changed(self, pos_ms: int) -> None:
        eff_s = getattr(self, "_play_eff_start", self._clip.start)
        self.canvas.set_playhead(eff_s + pos_ms / 1000.0)

    def _on_state_changed(self, state) -> None:
        if state != QMediaPlayer.PlaybackState.PlayingState:
            self.canvas.set_playhead(None)

    def result_padding(self) -> tuple[float, float]:
        return (self._pad_in, self._pad_out)

    def done(self, result: int) -> None:
        self._cancel_peaks_worker()
        self._cancel_audition_worker()
        self._player.stop()
        self._player.setSource(QUrl())
        self._session.cleanup()
        super().done(result)

    def closeEvent(self, event) -> None:
        self._cancel_peaks_worker()
        self._cancel_audition_worker()
        self._player.stop()
        self._player.setSource(QUrl())
        self._session.cleanup()
        super().closeEvent(event)
