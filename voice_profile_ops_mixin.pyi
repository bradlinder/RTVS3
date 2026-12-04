# voice_profile_ops_mixin.pyi — Typing and Interface Stub for voice_profile_ops_mixin
from __future__ import annotations
from __future__ import annotations
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from core_utils import INTERNAL_APP_ID, safe_process_events
from speaker_identity import centroid, compare_against_profiles, cosine_similarity, is_confident_match, robust_reference_profile
from voice_profile_dialog import VoiceProfileMatchDialog

class VoiceProfileOpsMixin:

    def get_segment_embedding(self, seg_idx: int) -> Optional[List[float]]:
        ...

    def get_composite_embedding(self, seg_indices: List[int]) -> Optional[List[float]]:
        ...

    def _build_voice_profile_candidates(self, ref_indices: List[int], parent_widget: Optional[QWidget]=...) -> Tuple[List[Tuple[int, List[float]]], bool]:
        ...

    def find_matching_voice_turns(self, ref_seg_idx: int, threshold: float=..., scope_cluster_only: bool=..., ref_seg_indices: Optional[List[int]]=..., target_name: Optional[str]=..., cached_candidates: Optional[List[Tuple[int, List[float]]]]=...) -> List[dict]:
        ...

    def match_acoustic_voice_profile(self, ref_seg_idx: int, target_speaker: str, threshold: float=..., scope_cluster_only: bool=..., selected_indices: Optional[List[int]]=..., ref_seg_indices: Optional[List[int]]=...) -> int:
        ...

    def teach_voice_profile_dialog(self, seg_idx: int=..., raw_speaker: str=..., prompt_new_speaker: bool=...):
        ...

    def _get_station_voice_store(self):
        ...

    def is_speaker_saved_to_station_voices(self, speaker_name: str) -> bool:
        ...

    def _collect_speaker_segment_indices(self, speaker_name: str) -> List[int]:
        ...

    def has_speaker_voice_embedding_source(self, speaker_name: str, seg_indices: Optional[List[int]]=...) -> bool:
        ...

    def save_speaker_to_station_voices(self, speaker_name: str, seg_indices: Optional[List[int]]=..., allow_extract: bool=...):
        ...

    def remove_speaker_from_station_voices(self, speaker_name: str) -> bool:
        ...

    def assign_saved_voice_profile_to_speaker(self, seg_idx: int, raw_speaker: str, profile_id: str):
        ...

    def open_manage_voice_profiles_dialog(self):
        ...
