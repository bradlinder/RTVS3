"""worker_diarization_engine.py - Speaker Diarization, Neural VAD & Embedding Pipeline.

Provides:
- FFmpeg 16 kHz mono audio normalization with highpass/lowpass conditioning
- Silero Neural VAD with Two-Pass Pause Bridging (< 100ms)
- Batched WeSpeaker ResNet34-LM ONNX embedding extraction (256-d vectors)
- Solo fast-path speaker detection (1-2s in-memory execution)
- Fast transcript-guided speaker assignment
- Multi-speaker AHC clustering with duration smoothing and micro-fragment merging
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

# Pre-import torch ONCE at module load time before onnxruntime or diarize
# to prevent C++ symbol/DLL collisions and duplicate TORCH_LIBRARY("prims", "DEF")
# registration errors if a lazy import inside a function fails or retries.
try:
    import torch as _GLOBAL_TORCH
except Exception as _torch_init_err:
    _GLOBAL_TORCH = None

from sentence_boundaries import is_non_terminal_abbreviation
from worker_diarization_clustering import (
    SHORT_FRAGMENT_MERGE_THRESHOLD,
    _calculate_embedding_for_interval,
    _normalize_expected_speakers,
    _normalize_speaker_labels,
    _sensitivity_distance_threshold,
    apply_clustering_patches,
    assign_short_segments_to_centroids,
    cluster_embeddings_story_scoped,
    cluster_speakers_ahc,
    fast_cluster_ahc,
    merge_adjacent_diarization_segments,
    prepare_transcript_speech_segments,
    smooth_short_speaker_islands,
)

# Callback for IPC message emission; default to stdout JSON
_EMIT_FN: Optional[Callable[..., None]] = None


def set_emit_callback(fn: Callable[..., None]):
    """Set custom IPC emitter function."""
    global _EMIT_FN
    _EMIT_FN = fn


_EMIT_LOCK = threading.Lock()


def _emit(message_type: str, **payload):
    if _EMIT_FN is not None:
        with _EMIT_LOCK:
            _EMIT_FN(message_type, **payload)
    else:
        message = {"type": message_type, **payload}
        encoded = (json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8")
        with _EMIT_LOCK:
            sys.stdout.buffer.write(encoded)
            sys.stdout.buffer.flush()


def _safe_tensor_from_numpy(arr):
    """Safely convert a numpy float32 array into a PyTorch tensor."""
    import torch
    import numpy as np
    try:
        if isinstance(arr, np.ndarray):
            if not arr.flags.writeable or not arr.flags.c_contiguous:
                arr = np.ascontiguousarray(arr, dtype=np.float32).copy()
        return torch.from_numpy(arr)
    except (RuntimeError, UserWarning, AttributeError, Exception):
        pass
    try:
        return torch.as_tensor(arr, dtype=torch.float32)
    except (RuntimeError, UserWarning, AttributeError, Exception):
        pass
    return torch.tensor(arr.tolist(), dtype=torch.float32)


def normalize_audio_for_diarization(source_path, apply_bandpass: bool = True):
    """Extract a normalized 16 kHz mono WAV using the local FFmpeg binary."""
    ffmpeg = None
    filename = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    candidates = [
        Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "runtime" / "bin" / filename,
        Path(sys.executable).resolve().parent / "runtime" / "bin" / filename,
        Path(__file__).resolve().parent / "runtime" / "bin" / filename,
    ]
    for candidate in candidates:
        if candidate.is_file():
            ffmpeg = str(candidate)
            break
    if ffmpeg is None:
        ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg could not be found on PATH. Speaker Detection requires the "
            "local FFmpeg installation to decode this media file."
        )

    source = Path(source_path).resolve()
    temp_dir = tempfile.TemporaryDirectory(prefix="prs_diarization_")
    wav_path = Path(temp_dir.name) / "audio_16khz_mono.wav"

    _emit("progress", percent=18, message="Extracting and normalizing audio with local FFmpeg...")
    command = [
        ffmpeg,
        "-y",
        "-v", "error",
        "-i", str(source),
        "-vn", "-sn", "-dn",
        "-map", "0:a:0?",
    ]
    if apply_bandpass:
        command.extend(["-af", "highpass=f=85,lowpass=f=7500"])
    command.extend([
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(wav_path),
    ])
    try:
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
            creationflags=creationflags,
        )
    except subprocess.TimeoutExpired as exc:
        temp_dir.cleanup()
        raise RuntimeError("FFmpeg audio normalization timed out after 15 minutes.") from exc
    if result.returncode != 0 or not wav_path.exists() or wav_path.stat().st_size == 0:
        detail = result.stderr.strip() or "FFmpeg did not produce an audio file."
        temp_dir.cleanup()
        raise RuntimeError(f"FFmpeg could not extract an audio stream: {detail}")

    _emit("progress", percent=32, message="Audio extracted and normalized to 16 kHz mono WAV.")
    return temp_dir, wav_path


def configure_optimal_pytorch_threads():
    """Clamp torch's intra-op/inter-op thread pools to match the
    OMP/ORT clamp set at module import time, for the torch-based Silero VAD step.
    """
    try:
        import torch
        threads = max(1, min(int(os.environ.get("OMP_NUM_THREADS", "4")), 8))
        torch.set_num_threads(threads)
        try:
            torch.set_num_interop_threads(threads)
        except RuntimeError:
            pass
    except Exception:
        pass


def _diarize_solo_fast_path(audio_file, transcript_file=None):
    """Solo fast-path: a single expected speaker means there is nothing to
    embed or cluster. If an existing transcript is provided, map segments
    directly in memory. Otherwise run Silero VAD alone, tag every detected
    speech block as 'Speaker 1', and return in ~1-2s.
    """
    if transcript_file and os.path.exists(transcript_file):
        try:
            with open(transcript_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            t_segs = data.get("segments", [])
            if t_segs:
                segments = [
                    {
                        "start": float(seg["start"]),
                        "end": float(seg["end"]),
                        "speaker": "Speaker 1",
                    }
                    for seg in t_segs
                    if "start" in seg and "end" in seg and float(seg["end"]) > float(seg["start"])
                ]
                if segments:
                    last_end = max(s["end"] for s in segments)
                    output = {
                        "num_speakers": 1,
                        "speakers": ["Speaker 1"],
                        "audio_duration": float(last_end),
                        "segments": segments,
                    }
                    _emit("progress", percent=95, message="Transcript-guided solo assignment complete.")
                    _emit("finished", result=output)
                    return 0
        except Exception:
            pass

    configure_optimal_pytorch_threads()
    temp_dir = None
    try:
        _emit("progress", percent=5, message="Local Speaker Detection helper initialized (solo fast-path).")
        temp_dir, normalized_wav = normalize_audio_for_diarization(audio_file)
        _emit("progress", percent=45, message="Detecting speech regions (solo fast-path, no clustering needed)...")

        import torch
        import soundfile as sf
        from silero_vad import load_silero_vad, get_speech_timestamps

        data, sample_rate = sf.read(str(normalized_wav), dtype="float32")
        wav = _safe_tensor_from_numpy(data)
        if wav.ndim > 1:
            wav = wav.mean(dim=-1)

        model = load_silero_vad()
        timestamps = get_speech_timestamps(wav, model, sampling_rate=sample_rate, return_seconds=True)

        segments = [
            {"start": float(ts["start"]), "end": float(ts["end"]), "speaker": "Speaker 1"}
            for ts in timestamps
        ]
        audio_duration = float(len(wav)) / float(sample_rate) if sample_rate else 0.0

        output = {
            "num_speakers": 1 if segments else 0,
            "speakers": ["Speaker 1"] if segments else [],
            "audio_duration": audio_duration,
            "segments": segments,
        }
        _emit("progress", percent=95, message="Speech regions detected; single speaker assigned.")
        _emit("finished", result=output)
        return 0
    except Exception as exc:
        _emit("error", message=f"{type(exc).__name__}: {exc}\n\n{traceback.format_exc()}")
        return 4
    finally:
        if temp_dir is not None:
            temp_dir.cleanup()


_LAST_EXTRACTED_EMBEDDINGS = None
_WESPEAKER_MODEL_SINGLETON = None
_WESPEAKER_MODEL_LOCK = threading.Lock()


def _get_wespeaker_model():
    """Retrieve or initialize the cached WeSpeaker ONNX model instance."""
    global _WESPEAKER_MODEL_SINGLETON
    if _WESPEAKER_MODEL_SINGLETON is None:
        with _WESPEAKER_MODEL_LOCK:
            if _WESPEAKER_MODEL_SINGLETON is None:
                import wespeakerruntime as wespeaker_rt
                _WESPEAKER_MODEL_SINGLETON = wespeaker_rt.Speaker(lang="en")
    return _WESPEAKER_MODEL_SINGLETON


def extract_embeddings_batched(
    audio_path,
    speech_segments,
    batch_size=32,
    min_segment_duration=0.4,
    embedding_window=1.2,
    embedding_step=0.6,
    progress_callback=None,
):
    """Extract 256-dim speaker embeddings using WeSpeaker ResNet34-LM (ONNX)
    with in-memory Fbank computation and batched ONNX session inference (batch size 16-32).
    """
    import numpy as np
    import soundfile as sf
    import torch
    import torchaudio.compliance.kaldi as kaldi
    from diarize.utils import SubSegment

    model = _get_wespeaker_model()
    session = model.session

    audio_data, sr = sf.read(str(audio_path), dtype="float32")
    if audio_data.ndim > 1:
        audio_data = audio_data.mean(axis=1)

    if sr != 16000:
        import torchaudio
        resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=16000)
        base_tensor = _safe_tensor_from_numpy(audio_data).unsqueeze(0)
        audio_tensor = resampler(base_tensor).squeeze(0)
        audio_data = audio_tensor.detach().cpu().numpy()
        sr = 16000
    else:
        audio_tensor = _safe_tensor_from_numpy(audio_data)

    window_slices = []
    total_samples = len(audio_tensor)
    full_window_samples = int(round(embedding_window * sr))
    min_full_tail = min(embedding_window, max(min_segment_duration, 1.0))

    for idx, seg in enumerate(speech_segments):
        seg_start = float(seg.start)
        seg_end = float(seg.end)
        seg_duration = getattr(seg, "duration", seg_end - seg_start)
        if seg_duration < min_segment_duration:
            continue

        if seg_duration <= embedding_window * 1.5:
            windows = [(seg_start, seg_end, seg_start, seg_end)]
        else:
            windows = []
            win_start = seg_start
            while win_start + min_segment_duration < seg_end:
                win_end = min(win_start + embedding_window, seg_end)
                tail_dur = win_end - win_start
                if tail_dur < min_full_tail:
                    # Right-align the audio slice for short (<1.0s) trailing stubs so WeSpeaker
                    # receives a full acoustic window while keeping the subsegment boundary crisp.
                    audio_start = max(seg_start, seg_end - embedding_window)
                    audio_end = seg_end
                else:
                    audio_start = win_start
                    audio_end = win_end
                windows.append((win_start, win_end, audio_start, audio_end))
                if win_end >= seg_end:
                    break
                win_start += embedding_step

        for win_start, win_end, audio_start, audio_end in windows:
            start_sample = max(0, int(round(audio_start * sr)))
            if abs((audio_end - audio_start) - embedding_window) < 1e-6:
                end_sample = min(total_samples, start_sample + full_window_samples)
            else:
                end_sample = min(total_samples, int(round(audio_end * sr)))
            if end_sample <= start_sample:
                continue
            window_slices.append((win_start, win_end, start_sample, end_sample, idx))

    if not window_slices:
        return np.empty((0, 256), dtype=np.float32), []

    all_feats = []
    valid_subsegments = []

    for win_start, win_end, start_samp, end_samp, parent_idx in window_slices:
        chunk = audio_tensor[start_samp:end_samp]
        if len(chunk) < int(0.1 * sr):
            continue
        try:
            chunk_wave = chunk.unsqueeze(0) * (1 << 15)
            mat = kaldi.fbank(
                chunk_wave,
                num_mel_bins=80,
                frame_length=25,
                frame_shift=10,
                dither=0.0,
                sample_frequency=sr,
                window_type="hamming",
                use_energy=False,
            )
            mat = mat.numpy()
            mat = mat - np.mean(mat, axis=0)
            all_feats.append(mat)
            valid_subsegments.append(SubSegment(start=win_start, end=win_end, parent_idx=parent_idx))
        except Exception:
            continue

    if not all_feats:
        return np.empty((0, 256), dtype=np.float32), []

    # Bucket windows by exact frame length so batched ONNX inference uses ZERO zero-padding
    # (WeSpeaker ResNet34-LM lacks a length mask; zero-padded frames corrupt temporal pooling)
    # while preserving exact 1-to-1 ordering with valid_subsegments.
    from collections import defaultdict

    total_feats = len(all_feats)
    length_buckets: Dict[int, List[int]] = defaultdict(list)
    for orig_idx, feat in enumerate(all_feats):
        length_buckets[int(feat.shape[0])].append(orig_idx)

    embeddings: List[Any] = [None] * total_feats
    done_count = 0
    ordered_buckets = sorted(length_buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))

    for _frame_len, bucket_indices in ordered_buckets:
        for b_start in range(0, len(bucket_indices), batch_size):
            chunk_idxs = bucket_indices[b_start : b_start + batch_size]
            batch_feats = np.stack([all_feats[i] for i in chunk_idxs], axis=0).astype(np.float32, copy=False)
            try:
                embs = session.run(output_names=["embs"], input_feed={"feats": batch_feats})[0]
                for orig_i, emb in zip(chunk_idxs, embs):
                    embeddings[orig_i] = emb
            except Exception:
                for orig_i in chunk_idxs:
                    single_in = np.expand_dims(all_feats[orig_i], 0).astype(np.float32, copy=False)
                    embeddings[orig_i] = session.run(output_names=["embs"], input_feed={"feats": single_in})[0][0]

            done_count += len(chunk_idxs)
            if progress_callback:
                progress_callback(done_count, total_feats)

    X = np.stack(embeddings)
    global _LAST_EXTRACTED_EMBEDDINGS
    _LAST_EXTRACTED_EMBEDDINGS = (valid_subsegments, X)
    return X, valid_subsegments


def run_vad_two_pass(
    audio_path,
    threshold=0.60,
    min_speech_duration_ms=250,
    min_silence_duration_ms=300,
    speech_pad_ms=10,
    bridge_pause_threshold_sec=0.10,
):
    """Silero VAD with Pass 1 Pause Bridging (< 100ms)."""
    import soundfile as sf
    import torch
    from silero_vad import get_speech_timestamps, load_silero_vad
    from diarize.utils import SpeechSegment

    data, sample_rate = sf.read(str(audio_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=-1)

    if sample_rate != 16000:
        try:
            from scipy.signal import resample_poly
            from math import gcd
            g = gcd(sample_rate, 16000)
            data = resample_poly(data, 16000 // g, sample_rate // g).astype("float32")
            sample_rate = 16000
        except Exception:
            try:
                import torchaudio
                t_wav = _safe_tensor_from_numpy(data)
                resampler = torchaudio.transforms.Resample(orig_freq=sample_rate, new_freq=16000)
                data = resampler(t_wav).detach().cpu().numpy()
                sample_rate = 16000
            except Exception:
                pass

    wav = _safe_tensor_from_numpy(data)

    try:
        vad_model = load_silero_vad(onnx=True)
    except Exception:
        vad_model = load_silero_vad()
    speech_timestamps = get_speech_timestamps(
        wav,
        vad_model,
        sampling_rate=16000,
        threshold=threshold,
        min_speech_duration_ms=min_speech_duration_ms,
        min_silence_duration_ms=min_silence_duration_ms,
        speech_pad_ms=speech_pad_ms,
        return_seconds=True,
    )

    if not speech_timestamps:
        return []

    speech_timestamps.sort(key=lambda ts: float(ts["start"]))

    merged_timestamps = [
        {"start": float(speech_timestamps[0]["start"]), "end": float(speech_timestamps[0]["end"])}
    ]
    for ts in speech_timestamps[1:]:
        curr_start = float(ts["start"])
        curr_end = float(ts["end"])
        prev = merged_timestamps[-1]
        gap = curr_start - prev["end"]
        if gap < bridge_pause_threshold_sec:
            prev["end"] = max(prev["end"], curr_end)
        else:
            merged_timestamps.append({"start": curr_start, "end": curr_end})

    return [SpeechSegment(start=ts["start"], end=ts["end"]) for ts in merged_timestamps]


def run_transcript_guided_diarization(
    normalized_wav,
    transcript_file,
    expected_speakers="auto",
    sensitivity=None,
    progress_callback=None,
):
    """Execute transcript-guided speaker diarization directly from sentence boundaries."""
    import json
    import numpy as np
    from diarize.utils import SpeechSegment
    from diarize import _RawSegment, DiarizeResult, _build_diarization_segments

    if sensitivity:
        os.environ["PRS_DIARIZATION_SENSITIVITY"] = str(sensitivity)

    with open(transcript_file, "r", encoding="utf-8") as f:
        t_data = json.load(f)
    raw_transcript_segments = t_data.get("segments", [])
    raw_story_ranges = t_data.get("story_ranges") or []
    story_ranges = []
    for sr in raw_story_ranges:
        if isinstance(sr, (list, tuple)) and len(sr) >= 2:
            try:
                sa, sb = float(sr[0]), float(sr[1])
                if sb > sa:
                    story_ranges.append((sa, sb))
            except (TypeError, ValueError):
                pass

    valid_segments = []
    for s in raw_transcript_segments:
        if "start" in s and "end" in s:
            st = float(s["start"])
            en = float(s["end"])
            if en - st > 0.05:
                valid_segments.append({"start": st, "end": en, "text": s.get("text", "")})

    valid_segments.sort(key=lambda x: x["start"])
    if not valid_segments:
        return None

    glued_segments = []
    for cur in valid_segments:
        if glued_segments:
            prev = glued_segments[-1]
            cur_words = str(cur.get("text") or "").strip().split()
            nxt_w = cur_words[0] if cur_words else None
            if (cur["start"] - prev["end"]) < 0.45 and is_non_terminal_abbreviation(prev["text"], next_word=nxt_w):
                prev["end"] = max(prev["end"], cur["end"])
                prev["text"] = (prev["text"] + " " + cur["text"]).strip()
                continue
        glued_segments.append(cur)
    valid_segments = glued_segments

    if progress_callback:
        progress_callback(38, "Trimming transcript pauses with neural VAD...")

    vad_segments = None
    try:
        vad_segments = run_vad_two_pass(normalized_wav)
    except Exception:
        vad_segments = None

    primary_speech_segments, short_speech_segments = prepare_transcript_speech_segments(
        valid_segments,
        vad_segments=vad_segments,
        speech_segment_cls=SpeechSegment,
    )

    if progress_callback:
        progress_callback(45, "Extracting acoustic embeddings from transcript boundaries...")

    _last_emb_report = [0.0]

    def _emb_progress(done: int, total: int):
        if not progress_callback or not total:
            return
        now_t = time.monotonic()
        if done < total and (now_t - _last_emb_report[0]) < 0.5:
            return
        _last_emb_report[0] = now_t
        pct = 45 + int(31.0 * min(1.0, float(done) / float(total)))
        progress_callback(min(76, pct), f"Extracting speaker signatures ({done}/{total} windows)...")

    embeddings, subsegments = extract_embeddings_batched(
        normalized_wav,
        primary_speech_segments,
        batch_size=32,
        min_segment_duration=0.4,
        embedding_window=1.5,
        embedding_step=0.75,
        progress_callback=_emb_progress if progress_callback else None,
    )

    if len(embeddings) == 0:
        raw_segments = [_RawSegment(start=s["start"], end=s["end"], speaker="SPEAKER_00") for s in valid_segments]
        merged = merge_adjacent_diarization_segments(raw_segments)
        return DiarizeResult(
            segments=merged,
            audio_path=str(normalized_wav),
            audio_duration=valid_segments[-1]["end"],
            estimation_details=None,
        )

    cluster_kwargs = {}
    if expected_speakers == "2":
        cluster_kwargs["num_speakers"] = 2
    elif expected_speakers == "3+":
        cluster_kwargs["min_speakers"] = 3

    if len(story_ranges) >= 2:
        if progress_callback:
            progress_callback(78, f"Clustering speaker signatures per story ({len(story_ranges)} stories)...")
        labels, estimation_details = cluster_embeddings_story_scoped(
            subsegments,
            embeddings,
            story_ranges,
            distance_threshold=_sensitivity_distance_threshold(sensitivity),
            sensitivity=sensitivity,
            cluster_kwargs=cluster_kwargs,
        )
    else:
        if progress_callback:
            progress_callback(78, "Clustering speaker signatures (fast AHC)...")
        labels, estimation_details = cluster_speakers_ahc(
            embeddings,
            distance_threshold=_sensitivity_distance_threshold(sensitivity),
            sensitivity=sensitivity,
            **cluster_kwargs,
        )

    unique_labels = sorted(np.unique(labels))
    centroids_list = []
    label_values = []

    for l_val in unique_labels:
        cluster_embs = embeddings[labels == l_val]
        mean_emb = np.mean(cluster_embs, axis=0)
        norm = np.linalg.norm(mean_emb)
        if norm > 0:
            mean_emb = mean_emb / norm
        centroids_list.append(mean_emb)
        label_values.append(int(l_val))

    centroids = np.array(centroids_list)

    raw_segments = _build_diarization_segments(primary_speech_segments, subsegments, labels)

    if short_speech_segments:
        short_assigned = assign_short_segments_to_centroids(
            short_speech_segments,
            normalized_wav,
            centroids,
            label_values,
            raw_segments=raw_segments,
            get_wespeaker_model_fn=_get_wespeaker_model,
            safe_tensor_fn=_safe_tensor_from_numpy,
        )
        raw_segments.extend(short_assigned)
        raw_segments.sort(key=lambda s: s.start)

    merged = merge_adjacent_diarization_segments(raw_segments)
    audio_dur = max((s.end for s in merged), default=valid_segments[-1]["end"])

    pydantic_details = None if isinstance(estimation_details, dict) else estimation_details
    return DiarizeResult(
        segments=merged,
        audio_path=str(normalized_wav),
        audio_duration=audio_dur,
        estimation_details=pydantic_details,
    )


def diarize(audio_file, expected_speakers="auto", transcript_file=None, sensitivity="normal"):
    """Execute complete speaker diarization pipeline on an audio media file."""
    expected_speakers = _normalize_expected_speakers(expected_speakers)
    if sensitivity:
        os.environ["PRS_DIARIZATION_SENSITIVITY"] = str(sensitivity)

    if expected_speakers == "1":
        return _diarize_solo_fast_path(audio_file, transcript_file=transcript_file)

    configure_optimal_pytorch_threads()

    try:
        import torch
        import soundfile as sf
        import torchaudio

        def safe_torchaudio_load(filepath, *args, **kwargs):
            data, sample_rate = sf.read(str(filepath), dtype="float32")
            tensor = _safe_tensor_from_numpy(data)
            if tensor.ndim == 1:
                tensor = tensor.unsqueeze(0)
            else:
                tensor = tensor.T
            return tensor, sample_rate

        torchaudio.load = safe_torchaudio_load

        try:
            import silero_vad.utils_vad as silero_utils
            def safe_silero_read_audio(path: str, sampling_rate: int = 16000):
                data, sr = sf.read(str(path), dtype="float32")
                wav = _safe_tensor_from_numpy(data)
                if wav.ndim > 1:
                    wav = wav.mean(dim=-1)
                if sr != sampling_rate:
                    transform = torchaudio.transforms.Resample(orig_freq=sr, new_freq=sampling_rate)
                    wav = transform(wav)
                return wav

            silero_utils.read_audio = safe_silero_read_audio
        except Exception:
            pass

    except Exception as exc:
        _emit("warning", message=f"Could not patch torchaudio.load: {exc}")

    try:
        import diarize
        import diarize.embeddings
        import diarize.vad
        from diarize import diarize as diarize_fn

        apply_clustering_patches()
        diarize.embeddings.extract_embeddings = extract_embeddings_batched
        diarize.extract_embeddings = extract_embeddings_batched
        diarize.vad.run_vad = run_vad_two_pass
        diarize.run_vad = run_vad_two_pass
        if hasattr(diarize_fn, "__globals__"):
            diarize_fn.__globals__["run_vad"] = run_vad_two_pass
            diarize_fn.__globals__["extract_embeddings"] = extract_embeddings_batched
    except Exception as exc:
        _emit("error", message=f"Could not load the local diarization package: {type(exc).__name__}: {exc}")
        return 3

    diarization_start_time = time.time()
    global_last_tqdm_time = [0.0]
    global_tqdm_completed = [False]

    def _format_elapsed(start_epoch):
        elapsed = time.time() - start_epoch
        mins, secs = divmod(int(elapsed), 60)
        return f"{mins:02d}m {secs:02d}s"

    try:
        import tqdm
        class ProgressTqdm(tqdm.tqdm):
            def update(self, n=1):
                super().update(n)
                now = time.time()
                global_last_tqdm_time[0] = now
                if self.total and self.total > 0:
                    frac = min(1.0, max(0.0, float(self.n) / float(self.total)))
                    pct = int(42 + frac * 32)
                    if frac >= 0.99:
                        global_tqdm_completed[0] = True
                    elapsed_str = _format_elapsed(diarization_start_time)
                    _emit(
                        "progress",
                        percent=pct,
                        message=f"Extracting speaker signatures ({elapsed_str} elapsed - {pct}%)..."
                    )
        tqdm.tqdm = ProgressTqdm
        if hasattr(tqdm, "auto"):
            tqdm.auto.tqdm = ProgressTqdm
    except Exception:
        pass

    temp_dir = None
    try:
        _emit("progress", percent=5, message="Local Speaker Detection helper initialized.")
        _emit("progress", percent=12, message="Loading local VAD and speaker-embedding models...")
        temp_dir, normalized_wav = normalize_audio_for_diarization(audio_file)

        import wave
        with wave.open(str(normalized_wav), "rb") as wf:
            total_audio_sec = wf.getnframes() / float(wf.getframerate())
        total_audio_min = total_audio_sec / 60.0

        is_transcript_guided = bool(transcript_file and os.path.exists(transcript_file))
        if is_transcript_guided:
            _emit(
                "progress",
                percent=36,
                message=f"Transcript-guided analysis ({total_audio_min:.1f}m audio, bypassing raw VAD)..."
            )
        else:
            _emit(
                "progress",
                percent=36,
                message=f"Analyzing speech regions with Two-Pass VAD ({total_audio_min:.1f}m audio)..."
            )

        _emit("progress", percent=42, message="Extracting batched speaker acoustic embeddings...")

        stop_ticker = threading.Event()
        diar_stage = ["extracting"]
        last_real_progress = [0.0]

        def _tg_progress(p, msg):
            last_real_progress[0] = time.time()
            if "clustering" in str(msg).lower():
                diar_stage[0] = "clustering"
            _emit("progress", percent=p, message=msg)

        def ticker():
            clustering_start_t = None
            curr_pct = 42

            while not stop_ticker.wait(1.5):
                now = time.time()
                if (now - last_real_progress[0]) < 3.0:
                    continue
                elapsed_str = _format_elapsed(diarization_start_time)
                is_clustering = (diar_stage[0] == "clustering") or global_tqdm_completed[0]

                if is_clustering:
                    if clustering_start_t is None:
                        clustering_start_t = now

                    c_elapsed = now - clustering_start_t
                    asymptotic_target = 78 + int(16.0 * (1.0 - math.exp(-c_elapsed / 120.0)))
                    curr_pct = max(curr_pct, min(94, asymptotic_target))

                    _emit(
                        "progress",
                        percent=curr_pct,
                        message=f"Clustering speaker signatures (AHC - {elapsed_str} elapsed)..."
                    )
                else:
                    if curr_pct < 74:
                        curr_pct = min(74, curr_pct + 1)
                    _emit(
                        "progress",
                        percent=curr_pct,
                        message=f"Extracting speaker signatures ({elapsed_str} elapsed)..."
                    )

        ticker_thread = threading.Thread(target=ticker, daemon=True)
        ticker_thread.start()

        try:
            result = None
            if is_transcript_guided:
                try:
                    result = run_transcript_guided_diarization(
                        normalized_wav,
                        transcript_file,
                        expected_speakers=expected_speakers,
                        sensitivity=sensitivity,
                        progress_callback=_tg_progress,
                    )
                except Exception as tg_exc:
                    _emit(
                        "warning",
                        message=f"Transcript-guided diarization fallback to standalone VAD: {tg_exc}"
                    )
                    result = None

            if result is None:
                if sensitivity:
                    os.environ["PRS_DIARIZATION_SENSITIVITY"] = str(sensitivity)
                diar_stage[0] = "extracting"
                kwargs = {}
                if expected_speakers == "2":
                    kwargs["num_speakers"] = 2
                elif expected_speakers == "3+":
                    kwargs["min_speakers"] = 3

                import inspect
                try:
                    sig = inspect.signature(diarize_fn)
                    accepts_distance_threshold = (
                        "distance_threshold" in sig.parameters
                        or any(
                            p.kind == inspect.Parameter.VAR_KEYWORD
                            for p in sig.parameters.values()
                        )
                    )
                except Exception:
                    accepts_distance_threshold = False

                call_kwargs = dict(kwargs)
                if accepts_distance_threshold:
                    call_kwargs["distance_threshold"] = _sensitivity_distance_threshold(sensitivity)

                _last_vad_emb = [0.0]

                def _vad_emb_progress(done: int, total: int):
                    if not total:
                        return
                    now_t = time.monotonic()
                    if done < total and (now_t - _last_vad_emb[0]) < 0.5:
                        return
                    _last_vad_emb[0] = now_t
                    pct = 42 + int(32.0 * min(1.0, float(done) / float(total)))
                    _tg_progress(min(74, pct), f"Extracting speaker signatures ({done}/{total} windows)...")
                    if done >= total:
                        diar_stage[0] = "clustering"

                def _tracked_extract_embeddings(audio_path, speech_segments, *args, **ek_kwargs):
                    if "progress_callback" not in ek_kwargs or ek_kwargs["progress_callback"] is None:
                        ek_kwargs["progress_callback"] = _vad_emb_progress
                    return extract_embeddings_batched(audio_path, speech_segments, *args, **ek_kwargs)

                diarize.embeddings.extract_embeddings = _tracked_extract_embeddings
                diarize.extract_embeddings = _tracked_extract_embeddings
                if hasattr(diarize_fn, "__globals__"):
                    diarize_fn.__globals__["extract_embeddings"] = _tracked_extract_embeddings
                try:
                    result = diarize_fn(str(normalized_wav), **call_kwargs)
                finally:
                    diarize.embeddings.extract_embeddings = extract_embeddings_batched
                    diarize.extract_embeddings = extract_embeddings_batched
                    if hasattr(diarize_fn, "__globals__"):
                        diarize_fn.__globals__["extract_embeddings"] = extract_embeddings_batched
        finally:
            stop_ticker.set()
            ticker_thread.join(timeout=1.0)

        _emit("progress", percent=89, message="Post-processing and smoothing speaker transitions...")

        global _LAST_EXTRACTED_EMBEDDINGS
        last_subsegs, last_embs = (None, None)
        if _LAST_EXTRACTED_EMBEDDINGS is not None:
            last_subsegs, last_embs = _LAST_EXTRACTED_EMBEDDINGS

        segments = []
        for segment in result.segments:
            seg_dict = {
                "start": float(segment.start),
                "end": float(segment.end),
                "speaker": str(segment.speaker),
            }
            if last_subsegs is not None and last_embs is not None and len(last_embs) > 0:
                calc_emb = _calculate_embedding_for_interval(segment.start, segment.end, last_subsegs, last_embs)
                if calc_emb is not None:
                    seg_dict["embedding"] = calc_emb
            segments.append(seg_dict)

        merged_count = smooth_short_speaker_islands(segments)

        merged_segments = []
        for segment in segments:
            if (
                merged_segments
                and merged_segments[-1]["speaker"] == segment["speaker"]
                and segment["start"] <= merged_segments[-1]["end"] + SHORT_FRAGMENT_MERGE_THRESHOLD
            ):
                merged_segments[-1]["end"] = max(merged_segments[-1]["end"], segment["end"])
                e1 = merged_segments[-1].get("embedding")
                e2 = segment.get("embedding")
                if e1 is not None and e2 is not None:
                    try:
                        import numpy as np
                        v1 = np.array(e1, dtype=np.float32)
                        v2 = np.array(e2, dtype=np.float32)
                        v_mean = (v1 + v2) / 2.0
                        norm = np.linalg.norm(v_mean)
                        if norm > 0:
                            v_mean = v_mean / norm
                        merged_segments[-1]["embedding"] = [round(float(x), 6) for x in v_mean.tolist()]
                    except Exception:
                        pass
                elif e2 is not None and e1 is None:
                    merged_segments[-1]["embedding"] = e2
            else:
                merged_segments.append(segment)
        segments = merged_segments
        segments = _normalize_speaker_labels(segments)

        speakers = sorted({seg["speaker"] for seg in segments if seg.get("speaker")})
        _emit(
            "progress",
            percent=93,
            message=f"Detected {len(speakers)} speaker(s); merged {merged_count} short fragment(s).",
        )

        window_embeddings = []
        if last_subsegs is not None and last_embs is not None and len(last_embs) > 0:
            try:
                import numpy as np
                for s_item, e_vec in zip(last_subsegs, last_embs):
                    norm_v = np.array(e_vec, dtype=np.float32)
                    norm_val = np.linalg.norm(norm_v)
                    if norm_val > 0:
                        norm_v = norm_v / norm_val
                    window_embeddings.append({
                        "start": float(s_item.start),
                        "end": float(s_item.end),
                        "embedding": [round(float(x), 6) for x in norm_v.tolist()],
                    })
            except Exception:
                window_embeddings = []

        output = {
            "num_speakers": len(speakers),
            "speakers": speakers,
            "audio_duration": float(result.audio_duration),
            "segments": segments,
            "window_embeddings": window_embeddings,
            "embeddings": {
                str(i): seg["embedding"]
                for i, seg in enumerate(segments)
                if "embedding" in seg
            },
        }
        _emit("progress", percent=97, message="Aligning speaker boundaries with timeline...")
        _emit("finished", result=output)
        return 0
    except Exception as exc:
        _emit("error", message=f"{type(exc).__name__}: {exc}\n\n{traceback.format_exc()}")
        return 4
    finally:
        if temp_dir is not None:
            temp_dir.cleanup()
