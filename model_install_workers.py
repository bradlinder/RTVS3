"""Radio & TV Segmenter — Model Download and Installation Background Workers.

Extracted background worker classes for AI speech models and speaker diarization weights.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

try:
    from PySide6.QtCore import QObject, Signal
except ImportError:
    class QObject:
        def __init__(self, parent=None):
            pass

    class DummySignal:
        def __init__(self, *args, **kwargs):
            pass
        def emit(self, *args, **kwargs):
            pass
        def connect(self, *args, **kwargs):
            pass

    def Signal(*args, **kwargs):
        return DummySignal()

from core_utils import get_models_storage_dir

logger = logging.getLogger(__name__)


def get_diarization_model_dir() -> Path:
    """Return canonical directory for WeSpeaker ONNX diarization models."""
    home_ws = Path.home() / ".wespeaker"
    if home_ws.is_dir() and any(f.is_file() and f.stat().st_size > 1024 for f in home_ws.rglob("*.onnx")):
        return home_ws
    storage_ws = get_models_storage_dir() / "wespeaker"
    if storage_ws.is_dir() and any(f.is_file() and f.stat().st_size > 1024 for f in storage_ws.rglob("*.onnx")):
        return storage_ws
    return home_ws


def is_diarization_model_available() -> bool:
    """Check if a valid WeSpeaker ONNX model is present in candidate directories."""
    candidates = [
        get_models_storage_dir() / "wespeaker",
        Path.home() / ".wespeaker",
    ]
    for candidate in candidates:
        if candidate.is_dir():
            for f in candidate.rglob("*.onnx"):
                if f.is_file() and f.stat().st_size > 1024:
                    return True
            for f in candidate.rglob("*.bin"):
                if f.is_file() and f.stat().st_size > 1024:
                    return True
    return False


class WhisperModelInstallWorker(QObject):
    """Background worker for downloading Whisper, Parakeet, and FastConformer models."""

    progress = Signal(int, str)
    finished = Signal(object)

    def __init__(self, model_name: str, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.model_name = str(model_name)
        self._cancelled = False

    def cancel(self):
        """Request cancellation of active download."""
        self._cancelled = True

    def run(self):
        """Execute download in background thread."""
        error = None
        try:
            model_name = self.model_name
            self.progress.emit(5, f"Preparing download for '{model_name}'...")
            if self._cancelled:
                self.finished.emit("Download cancelled")
                return

            if model_name.startswith("parakeet"):
                target_dir = get_models_storage_dir() / "parakeet_onnx"
                target_dir.mkdir(parents=True, exist_ok=True)
                from huggingface_hub import hf_hub_download
                repo_id = "csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
                files = ["encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"]
                for idx, fname in enumerate(files):
                    if self._cancelled:
                        raise RuntimeError("Download cancelled by user")
                    pct = int(10 + (idx / len(files)) * 85)
                    self.progress.emit(pct, f"Downloading {fname}...")
                    hf_hub_download(repo_id=repo_id, filename=fname, local_dir=str(target_dir))

            elif model_name == "fastconformer-es-onnx":
                target_dir = get_models_storage_dir() / "fastconformer_es_onnx"
                target_dir.mkdir(parents=True, exist_ok=True)
                from huggingface_hub import hf_hub_download
                repo_id = "csukuangfj/sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8"
                files = ["model.int8.onnx", "tokens.txt"]
                for idx, fname in enumerate(files):
                    if self._cancelled:
                        raise RuntimeError("Download cancelled by user")
                    pct = int(10 + (idx / len(files)) * 85)
                    self.progress.emit(pct, f"Downloading {fname}...")
                    hf_hub_download(repo_id=repo_id, filename=fname, local_dir=str(target_dir))

            elif model_name == "fastconformer-multilingual-onnx":
                target_dir = get_models_storage_dir() / "fastconformer_multilingual_onnx"
                target_dir.mkdir(parents=True, exist_ok=True)
                from huggingface_hub import hf_hub_download
                repo_id = "csukuangfj/sherpa-onnx-nemo-fast-conformer-ctc-be-de-en-es-fr-hr-it-pl-ru-uk-20k"
                files = ["model.onnx", "tokens.txt"]
                for idx, fname in enumerate(files):
                    if self._cancelled:
                        raise RuntimeError("Download cancelled by user")
                    pct = int(10 + (idx / len(files)) * 85)
                    self.progress.emit(pct, f"Downloading {fname}...")
                    hf_hub_download(repo_id=repo_id, filename=fname, local_dir=str(target_dir))

            else:
                if "/" in model_name:
                    resolved = model_name
                else:
                    resolved = f"Systran/faster-whisper-{model_name}"

                cache_dir = str(get_models_storage_dir() / "huggingface" / "hub")
                Path(cache_dir).mkdir(parents=True, exist_ok=True)
                self.progress.emit(25, f"Downloading Hugging Face repository '{resolved}'...")
                from huggingface_hub import snapshot_download
                snap_dir = snapshot_download(repo_id=resolved, cache_dir=cache_dir)
                if not snap_dir or not Path(snap_dir).exists() or not any(Path(snap_dir).iterdir()):
                    raise RuntimeError(f"Download completed but model files for '{model_name}' were not found on disk.")

            if self._cancelled:
                raise RuntimeError("Download cancelled by user")

            # Post-download verification for ONNX ASR models (existence + non-zero size)
            def _verify_nonempty(vdir_path: Path, req_files: Tuple[str, ...], label: str) -> None:
                missing = [
                    fn for fn in req_files
                    if not (vdir_path / fn).is_file() or (vdir_path / fn).stat().st_size <= 0
                ]
                if missing:
                    raise RuntimeError(f"{label} model files missing or empty after download: {', '.join(missing)}")

            if model_name.startswith("parakeet"):
                _verify_nonempty(
                    get_models_storage_dir() / "parakeet_onnx",
                    ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"),
                    "Parakeet ONNX",
                )
            elif model_name == "fastconformer-es-onnx":
                _verify_nonempty(
                    get_models_storage_dir() / "fastconformer_es_onnx",
                    ("model.int8.onnx", "tokens.txt"),
                    "Spanish FastConformer ONNX",
                )
            elif model_name == "fastconformer-multilingual-onnx":
                _verify_nonempty(
                    get_models_storage_dir() / "fastconformer_multilingual_onnx",
                    ("model.onnx", "tokens.txt"),
                    "Multilingual FastConformer ONNX",
                )

            self.progress.emit(100, f"Model '{model_name}' download complete.")
        except Exception as exc:
            error = str(exc)

        self.finished.emit(error)


class DiarizationModelInstallWorker(QObject):
    """Background worker for downloading WeSpeaker ResNet34/CAM++ ONNX diarization models."""

    progress = Signal(int, str)
    finished = Signal(object)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._cancelled = False

    def cancel(self):
        """Request cancellation of active download."""
        self._cancelled = True

    def run(self):
        """Execute download in background thread."""
        error = None
        try:
            self.progress.emit(10, "Preparing download for WeSpeaker ResNet34 diarization model...")
            if self._cancelled:
                self.finished.emit("Download cancelled")
                return

            target_dir = Path.home() / ".wespeaker" / "en"
            target_dir.mkdir(parents=True, exist_ok=True)
            model_path = target_dir / "model.onnx"

            if not (model_path.is_file() and model_path.stat().st_size > 1024):
                self.progress.emit(25, "Downloading WeSpeaker ResNet34 ONNX embedding model...")
                downloaded = False
                try:
                    from wespeakerruntime.hub import Hub

                    resolved = Path(Hub.get_model_by_lang("en"))
                    if resolved.is_file() and resolved.stat().st_size > 1024:
                        downloaded = True
                except Exception as hub_exc:
                    logger.warning("wespeakerruntime.hub download failed (%s); falling back to direct download", hub_exc)

                if not downloaded:
                    import urllib.request
                    from core_utils import safe_replace

                    url = "https://wespeaker-1256283475.cos.ap-shanghai.myqcloud.com/models/voxceleb/voxceleb_resnet34_LM.onnx"
                    tmp_path = model_path.with_suffix(".onnx.tmp")
                    try:
                        req = urllib.request.Request(url, headers={"User-Agent": "RadioTVStorySegmenter"})
                        with urllib.request.urlopen(req, timeout=120) as resp:
                            total = int(resp.headers.get("Content-Length") or 0)
                            read_bytes = 0
                            with open(tmp_path, "wb") as out_f:
                                while True:
                                    if self._cancelled:
                                        raise RuntimeError("Download cancelled by user")
                                    chunk = resp.read(65536)
                                    if not chunk:
                                        break
                                    out_f.write(chunk)
                                    read_bytes += len(chunk)
                                    if total > 0:
                                        pct = min(95, 25 + int((read_bytes / total) * 70))
                                        self.progress.emit(pct, f"Downloading WeSpeaker ResNet34 ({read_bytes // (1024 * 1024)} MB)...")
                                out_f.flush()
                                os.fsync(out_f.fileno())
                        if not (tmp_path.is_file() and tmp_path.stat().st_size > 1024):
                            raise RuntimeError("Downloaded WeSpeaker ONNX file is empty or incomplete.")
                        safe_replace(tmp_path, model_path)
                    finally:
                        try:
                            if tmp_path.exists():
                                tmp_path.unlink(missing_ok=True)
                        except Exception:
                            pass

            if self._cancelled:
                raise RuntimeError("Download cancelled by user")

            if not is_diarization_model_available():
                raise RuntimeError("WeSpeaker ResNet34 ONNX model file was not found on disk after download.")

            self.progress.emit(100, "Diarization model download complete.")
        except Exception as exc:
            error = str(exc)

        self.finished.emit(error)


class PathRemovalWorker(QObject):
    """Background worker that executes filesystem/runtime removal callables off the Qt GUI thread."""

    finished = Signal(list)  # list of (label, error_str_or_None)

    def __init__(self, tasks):
        super().__init__()
        # tasks: list of (label, callable)
        self._tasks = list(tasks or [])

    def run(self):
        results = []
        for label, fn in self._tasks:
            err = None
            try:
                fn()
            except Exception as exc:
                err = str(exc)
            results.append((label, err))
        self.finished.emit(results)
