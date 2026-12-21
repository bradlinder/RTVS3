"""assembly/background_worker.py — Background QThread Workers for Story Builder.

Isolates blocking FFmpeg and export operations off the main Qt GUI thread
(signals/slots only; zero GUI widget creation).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QObject, QThread, Signal

from .exporter import (
    export_assembly_edl,
    export_assembly_fcpxml,
    export_assembly_reaper_rpp,
    export_assembly_rough_cut_audio,
    export_assembly_script_docx,
    export_assembly_script_pdf,
)
from .standard_flatten import flatten_assembly_to_standard_project
from .model import AssemblyProject
from .preview_renderer import (
    build_preview_ffmpeg_command,
    extract_clip_waveform_peaks,
)


class StoryBuilderExportWorker(QThread):
    """Background worker for all Story Builder export formats (audio, DAW/NLE, scripts)."""

    export_finished = Signal(str)  # output file path
    export_failed = Signal(str)  # error message

    def __init__(
        self,
        project: AssemblyProject,
        out_path: Path,
        ext: str,
        *,
        base_dir: Optional[Path] = None,
        ffmpeg_exe: str = "ffmpeg",
        normalize_loudness: bool = False,
        target_lufs: float = -16.0,
        embed_chapters: bool = False,
        mp3_quality: Optional[str] = None,
        reaper_prefs: Optional[dict] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._project = project
        self._out_path = Path(out_path)
        self._ext = str(ext or "").lower().strip()
        self._base_dir = base_dir
        self._ffmpeg_exe = ffmpeg_exe
        self._normalize_loudness = bool(normalize_loudness)
        self._target_lufs = float(target_lufs)
        self._embed_chapters = bool(embed_chapters)
        self._mp3_quality = mp3_quality
        self._reaper_prefs = dict(reaper_prefs) if isinstance(reaper_prefs, dict) else {}
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            ext = self._ext
            if ext in ("wav", "mp3"):
                export_assembly_rough_cut_audio(
                    self._project,
                    self._out_path,
                    base_dir=self._base_dir,
                    ffmpeg_exe=self._ffmpeg_exe,
                    audio_format=ext,
                    normalize_loudness=self._normalize_loudness,
                    target_lufs=self._target_lufs,
                    embed_chapters=self._embed_chapters,
                    mp3_quality=self._mp3_quality if ext == "mp3" else None,
                    cancel_check=lambda: self._cancelled,
                )
            elif ext == "rpp":
                rp = self._reaper_prefs
                export_assembly_reaper_rpp(
                    self._project,
                    self._out_path,
                    base_dir=self._base_dir,
                    include_notes=bool(rp.get("include_notes", True)),
                    color_items=bool(rp.get("color_items", False)),
                    include_markers=bool(rp.get("include_markers", False)),
                    marker_style=str(rp.get("marker_style", "speakers")),
                    track_layout=str(rp.get("track_layout", "per_speaker")),
                )
            elif ext == "edl":
                export_assembly_edl(self._project, self._out_path, base_dir=self._base_dir)
            elif ext == "fcpxml":
                export_assembly_fcpxml(self._project, self._out_path, base_dir=self._base_dir)
            elif ext == "docx":
                export_assembly_script_docx(self._project, self._out_path, base_dir=self._base_dir)
            elif ext in ("standard_wav", "standard_mp3"):
                audio_fmt = "mp3" if ext == "standard_mp3" else "wav"
                proj_out, _audio_out, _stats = flatten_assembly_to_standard_project(
                    self._project,
                    self._out_path,
                    audio_format=audio_fmt,
                    base_dir=self._base_dir,
                    ffmpeg_exe=self._ffmpeg_exe,
                    normalize_loudness=self._normalize_loudness,
                    target_lufs=self._target_lufs,
                    embed_chapters=(self._embed_chapters and audio_fmt == "mp3"),
                    include_narration_silence=True,
                    mp3_quality=self._mp3_quality if audio_fmt == "mp3" else None,
                )
                self.export_finished.emit(str(proj_out))
                return
            elif ext == "pdf":
                export_assembly_script_pdf(self._project, self._out_path, base_dir=self._base_dir)
            else:
                raise ValueError(f"Unsupported export format: {ext}")
            self.export_finished.emit(str(self._out_path))
        except Exception as exc:
            self.export_failed.emit(str(exc))


class ClipWaveformPeaksWorker(QThread):
    """Background worker that extracts waveform peaks for a single clip audio window."""

    peaks_ready = Signal(int, list)  # (token, peaks)

    def __init__(
        self,
        token: int,
        audio_path: Path,
        start_sec: float,
        end_sec: float,
        *,
        ffmpeg_exe: str = "ffmpeg",
        num_bins: int = 240,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._token = int(token)
        self._audio_path = Path(audio_path)
        self._start_sec = float(start_sec)
        self._end_sec = float(end_sec)
        self._ffmpeg_exe = ffmpeg_exe
        self._num_bins = int(num_bins)
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        if self._cancelled:
            return
        try:
            peaks: List[float] = extract_clip_waveform_peaks(
                self._audio_path,
                self._start_sec,
                self._end_sec,
                ffmpeg_exe=self._ffmpeg_exe,
                num_bins=self._num_bins,
            )
        except Exception:
            peaks = []
        if not self._cancelled:
            self.peaks_ready.emit(self._token, peaks)


class ClipAuditionRenderWorker(QThread):
    """Background worker that renders a trimmed clip audition WAV via FFmpeg."""

    audition_ready = Signal(int, str, float)  # (token, wav_path, eff_start)
    audition_failed = Signal(int, str)  # (token, error_msg)

    def __init__(
        self,
        token: int,
        audio_path: Path,
        eff_start: float,
        eff_end: float,
        output_wav: Path,
        *,
        ffmpeg_exe: str = "ffmpeg",
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._token = int(token)
        self._audio_path = Path(audio_path)
        self._eff_start = float(eff_start)
        self._eff_end = float(eff_end)
        self._output_wav = Path(output_wav)
        self._ffmpeg_exe = ffmpeg_exe
        self._cancelled = False
        self._proc: Optional[subprocess.Popen] = None

    def cancel(self) -> None:
        self._cancelled = True
        proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
            except Exception:
                pass

    def run(self) -> None:
        if self._cancelled:
            return
        cmd = build_preview_ffmpeg_command(
            [{"path": self._audio_path, "start": self._eff_start, "end": self._eff_end}],
            output_wav=self._output_wav,
            ffmpeg_exe=self._ffmpeg_exe,
        )
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) if os.name == "nt" else 0
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=flags,
            )
            _out, err = self._proc.communicate(timeout=60)
            rc = self._proc.returncode
            self._proc = None
            if self._cancelled:
                return
            if rc == 0 and self._output_wav.exists():
                self.audition_ready.emit(self._token, str(self._output_wav), self._eff_start)
            else:
                msg = (err or b"").decode("utf-8", errors="ignore").strip() or f"FFmpeg exited with code {rc}"
                self.audition_failed.emit(self._token, msg)
        except Exception as exc:
            if not self._cancelled:
                self.audition_failed.emit(self._token, str(exc))


class LoudnessProbeWorker(QThread):
    """Background worker that probes integrated EBU R128 loudness (LUFS) for Story Builder sources."""

    probe_finished = Signal(dict)
    probe_failed = Signal(str)

    def __init__(
        self,
        clips,
        *,
        base_dir: Optional[Path] = None,
        ffmpeg_exe: str = "ffmpeg",
        existing_cache: Optional[dict] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._clips = list(clips or [])
        self._base_dir = base_dir
        self._ffmpeg_exe = str(ffmpeg_exe or "ffmpeg")
        self._existing_cache = dict(existing_cache or {})
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        if self._cancelled:
            return
        try:
            from .audio_polish import probe_project_source_loudness

            result = probe_project_source_loudness(
                self._clips,
                base_dir=self._base_dir,
                ffmpeg_exe=self._ffmpeg_exe,
                existing_cache=self._existing_cache,
            )
            if not self._cancelled:
                self.probe_finished.emit(result)
        except Exception as exc:
            if not self._cancelled:
                self.probe_failed.emit(str(exc))


class RoomToneDecodeWorker(QThread):
    """Background worker that decodes a Story Builder room-tone sample to PCM16 off the GUI thread."""

    decode_finished = Signal(tuple, bytes)
    decode_failed = Signal(tuple, str)

    def __init__(
        self,
        spec_key: tuple,
        audio_path: Path,
        start_sec: float,
        end_sec: float,
        *,
        ffmpeg_exe: str = "ffmpeg",
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self._spec_key = tuple(spec_key)
        self._audio_path = Path(audio_path)
        self._start_sec = float(start_sec)
        self._end_sec = float(end_sec)
        self._ffmpeg_exe = str(ffmpeg_exe or "ffmpeg")
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        if self._cancelled:
            return
        try:
            from .audio_polish import decode_room_tone_sample_pcm16

            pcm = decode_room_tone_sample_pcm16(
                self._audio_path,
                self._start_sec,
                self._end_sec,
                ffmpeg_exe=self._ffmpeg_exe,
            )
            if not self._cancelled:
                self.decode_finished.emit(self._spec_key, bytes(pcm or b""))
        except Exception as exc:
            if not self._cancelled:
                self.decode_failed.emit(self._spec_key, str(exc))
