# worker_diarization_clustering.pyi — Typing and Interface Stub for worker_diarization_clustering
from __future__ import annotations
from __future__ import annotations
import os
from typing import Any, Dict, List, Optional, Tuple, Union

def _normalize_expected_speakers(value: Any) -> str:
    ...

def _normalize_speaker_labels(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ...

def _sensitivity_distance_threshold(sensitivity: Optional[str]=...) -> float:
    ...

def _sensitivity_centroid_merge_threshold(sensitivity: Optional[str]=...) -> float:
    ...

def consolidate_speaker_clusters(embeddings, labels, min_fraction: float=..., max_min_cluster: int=..., centroid_merge_dist: Optional[float]=...):
    ...

def merge_adjacent_diarization_segments(segments, max_gap: float=...):
    ...

def smooth_short_speaker_islands(segments: List[Dict[str, Any]], unconditional_threshold: float=..., gated_max_duration: float=..., max_foreign_margin: float=..., min_surround_sim: float=..., max_gap: float=...) -> int:
    ...

def cluster_embeddings_story_scoped(subsegments: List[Any], embeddings: Any, story_ranges: List[Tuple[float, float]], *, distance_threshold: float, sensitivity: str=..., cluster_kwargs: Optional[Dict[str, Any]]=..., cross_story_link_threshold: float=...) -> Tuple[Any, Dict[str, Any]]:
    ...

def prepare_transcript_speech_segments(valid_segments: List[Dict[str, Any]], vad_segments: Optional[List[Any]]=..., speech_segment_cls: Any=..., min_primary_duration: float=..., min_vad_span: float=..., vad_bridge_gap: float=..., min_total_vad_coverage: float=...) -> Tuple[List[Any], List[Any]]:
    ...

def cluster_speakers_ahc(embeddings, min_speakers: int=..., max_speakers: int=..., num_speakers: Optional[int]=..., distance_threshold: Optional[float]=..., sensitivity: Optional[str]=...):
    ...

def fast_cluster_ahc(embeddings, k=..., distance_threshold=...):
    ...

def apply_clustering_patches():
    ...

def assign_short_segments_to_centroids(short_segments, audio_path, centroids, label_values, raw_segments=..., min_confidence=..., get_wespeaker_model_fn=..., safe_tensor_fn=...):
    ...

def _calculate_embedding_for_interval(start, end, subsegments, embeddings):
    ...
