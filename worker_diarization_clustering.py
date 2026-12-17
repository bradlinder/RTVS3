"""worker_diarization_clustering.py - Speaker Clustering, Centroid Matching & Math Helpers.

Provides:
- O(N^2) Agglomerative Hierarchical Clustering (AHC) on unit hypersphere
- Cosine distance sensitivity thresholding from environment / user settings
- Short-utterance (< 0.8s) centroid assignment with audio context padding
- Interval embedding aggregation and spherical normalization
- Global patches for SpectralClustering to prevent O(N^3) scaling stalls
- Speaker label normalization to playback order
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple, Union

SHORT_FRAGMENT_MERGE_THRESHOLD = 0.7
EMBEDDING_GATED_ISLAND_MAX_DURATION = 1.5
EMBEDDING_GATED_ISLAND_MAX_MARGIN = 0.08
EMBEDDING_GATED_ISLAND_MIN_SURROUND_SIM = 0.45
EMBEDDING_GATED_ISLAND_MAX_GAP = 2.0


def _normalize_expected_speakers(value: Any) -> str:
    """Map a CLI/UI expected-speakers hint to one of 'auto', '1', '2', '3+'."""
    text = str(value).strip().lower()
    if text in ("1", "solo"):
        return "1"
    if text == "2":
        return "2"
    if text in ("3+", "3", "panel", "group"):
        return "3+"
    return "auto"


def _normalize_speaker_labels(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Relabel raw diarize-package speaker ids to 'Speaker 1', 'Speaker 2',
    etc, in order of first appearance so the numbering matches playback
    order rather than internal alphabetical ids.
    """
    order = []
    for seg in segments:
        raw = seg.get("speaker")
        if raw not in order:
            order.append(raw)
    label_map = {raw: f"Speaker {i + 1}" for i, raw in enumerate(order)}
    for seg in segments:
        seg["speaker"] = label_map.get(seg["speaker"], seg["speaker"])
    return segments


def _sensitivity_distance_threshold(sensitivity: Optional[str] = None) -> float:
    """Cosine-distance clustering threshold derived from PRS_DIARIZATION_SENSITIVITY.
    Shared by fast_cluster_ahc() and diarize(), so the sensitivity setting means
    the same thing regardless of which code path runs the clustering.
    """
    raw = sensitivity if sensitivity else os.environ.get("PRS_DIARIZATION_SENSITIVITY", "normal")
    sens_env = str(raw).strip().lower()
    sens_map = {"low": 0.78, "normal": 0.68, "high": 0.58, "very_high": 0.48, "ultra": 0.38}
    return sens_map.get(sens_env, 0.68)


def _sensitivity_centroid_merge_threshold(sensitivity: Optional[str] = None) -> float:
    """Post-clustering centroid cosine-distance threshold calibrated for WeSpeaker embeddings."""
    raw = sensitivity if sensitivity else os.environ.get("PRS_DIARIZATION_SENSITIVITY", "normal")
    sens_env = str(raw).strip().lower()
    sens_map = {"low": 0.40, "normal": 0.36, "high": 0.32, "very_high": 0.26, "ultra": 0.20}
    return sens_map.get(sens_env, 0.36)


def consolidate_speaker_clusters(
    embeddings,
    labels,
    min_fraction: float = 0.02,
    max_min_cluster: int = 25,
    centroid_merge_dist: Optional[float] = None,
):
    """Absorb noisy micro-clusters into nearest major speakers and merge redundant centroids."""
    import numpy as np

    labels_arr = np.array(labels, dtype=int).copy()
    n = len(embeddings)
    if n < 2:
        return labels_arr

    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    Xn = embeddings / norms

    if n >= 20:
        uniq, counts = np.unique(labels_arr, return_counts=True)
        eff_min = min(max(3, int(round(n * min_fraction))), int(max_min_cluster))
        major = [int(u) for u, c in zip(uniq, counts) if int(c) >= eff_min]
        if not major:
            major = [int(uniq[int(np.argmax(counts))])]

        if len(major) < len(uniq):
            mc = np.vstack([Xn[labels_arr == m].mean(axis=0) for m in major])
            mc /= np.maximum(1e-9, np.linalg.norm(mc, axis=1, keepdims=True))
            major_set = set(major)
            for i in range(n):
                if int(labels_arr[i]) not in major_set:
                    labels_arr[i] = major[int(np.argmax(Xn[i] @ mc.T))]

        cm_dist = float(centroid_merge_dist) if centroid_merge_dist is not None else _sensitivity_centroid_merge_threshold()
        while True:
            uniq_cur = sorted(int(u) for u in np.unique(labels_arr))
            if len(uniq_cur) <= 1:
                break
            cents = np.vstack([Xn[labels_arr == u].mean(axis=0) for u in uniq_cur])
            cents /= np.maximum(1e-9, np.linalg.norm(cents, axis=1, keepdims=True))
            dists = 1.0 - (cents @ cents.T)
            np.fill_diagonal(dists, 2.0)
            i, j = divmod(int(np.argmin(dists)), len(uniq_cur))
            if dists[i, j] < cm_dist:
                labels_arr[labels_arr == uniq_cur[j]] = uniq_cur[i]
            else:
                break

        uniq_cur = sorted(int(u) for u in np.unique(labels_arr))
        if len(uniq_cur) > 1:
            cents = np.vstack([Xn[labels_arr == u].mean(axis=0) for u in uniq_cur])
            cents /= np.maximum(1e-9, np.linalg.norm(cents, axis=1, keepdims=True))
            labels_arr = np.array([uniq_cur[idx] for idx in np.argmax(Xn @ cents.T, axis=1)], dtype=int)

    _, inv = np.unique(labels_arr, return_inverse=True)
    return inv


def merge_adjacent_diarization_segments(segments, max_gap: float = SHORT_FRAGMENT_MERGE_THRESHOLD):
    """Merge consecutive diarization segments from the same speaker separated by < max_gap seconds."""
    if not segments:
        return []
    ordered = sorted(segments, key=lambda s: float(s.start))
    merged = [[float(ordered[0].start), float(ordered[0].end), str(ordered[0].speaker)]]
    for seg in ordered[1:]:
        s_start = float(seg.start)
        s_end = float(seg.end)
        s_spk = str(seg.speaker)
        prev = merged[-1]
        if s_spk == prev[2] and (s_start - prev[1]) < max_gap:
            prev[1] = max(prev[1], s_end)
        else:
            merged.append([s_start, s_end, s_spk])

    try:
        from diarize.utils import Segment
        return [Segment(start=st, end=en, speaker=spk) for st, en, spk in merged]
    except Exception:
        from types import SimpleNamespace
        return [SimpleNamespace(start=st, end=en, speaker=spk) for st, en, spk in merged]


def smooth_short_speaker_islands(
    segments: List[Dict[str, Any]],
    unconditional_threshold: float = SHORT_FRAGMENT_MERGE_THRESHOLD,
    gated_max_duration: float = EMBEDDING_GATED_ISLAND_MAX_DURATION,
    max_foreign_margin: float = EMBEDDING_GATED_ISLAND_MAX_MARGIN,
    min_surround_sim: float = EMBEDDING_GATED_ISLAND_MIN_SURROUND_SIM,
    max_gap: float = EMBEDDING_GATED_ISLAND_MAX_GAP,
) -> int:
    """Smooth brief A -> B -> A mid-turn speaker islands in place.

    - Islands with duration <= unconditional_threshold (0.7s) are smoothed unconditionally.
    - Islands with unconditional_threshold < duration <= gated_max_duration (1.5s) are
      smoothed ONLY when tightly embedded between adjacent A turns (gap <= max_gap) AND
      their acoustic embedding is close to Speaker A rather than decisively matching Speaker B,
      preserving genuine 1-second interjections from distinct speakers.
    """
    if len(segments) <= 2:
        return 0

    import numpy as np

    starts = np.array([float(s.get("start", 0.0)) for s in segments], dtype=np.float64)
    ends = np.array([float(s.get("end", 0.0)) for s in segments], dtype=np.float64)
    durations = np.maximum(0.0, ends - starts)
    speakers = [str(s.get("speaker", "")) for s in segments]

    # Build duration-weighted unit-normalized centroids per speaker from reliable turns
    long_acc: Dict[str, Tuple[Any, float]] = {}
    all_acc: Dict[str, Tuple[Any, float]] = {}
    for seg, spk, dur in zip(segments, speakers, durations):
        emb = seg.get("embedding")
        if not spk or emb is None:
            continue
        try:
            vec = np.asarray(emb, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            if norm <= 1e-9:
                continue
            vec = vec / norm
        except Exception:
            continue
        w = max(0.05, float(dur))
        if spk in all_acc:
            all_acc[spk] = (all_acc[spk][0] + vec * w, all_acc[spk][1] + w)
        else:
            all_acc[spk] = (vec * w, w)
        if dur > unconditional_threshold:
            if spk in long_acc:
                long_acc[spk] = (long_acc[spk][0] + vec * w, long_acc[spk][1] + w)
            else:
                long_acc[spk] = (vec * w, w)

    centroids: Dict[str, Any] = {}
    for spk in all_acc:
        acc_vec, _ = long_acc.get(spk, all_acc[spk])
        norm = float(np.linalg.norm(acc_vec))
        if norm > 1e-9:
            centroids[spk] = acc_vec / norm

    merged_count = 0
    for i in range(1, len(segments) - 1):
        surround_spk = speakers[i - 1]
        island_spk = speakers[i]
        if surround_spk != speakers[i + 1] or island_spk == surround_spk:
            continue

        dur = float(durations[i])
        if dur <= unconditional_threshold:
            segments[i]["speaker"] = surround_spk
            speakers[i] = surround_spk
            merged_count += 1
            continue

        if dur > gated_max_duration:
            continue

        left_gap = max(0.0, float(starts[i] - ends[i - 1]))
        right_gap = max(0.0, float(starts[i + 1] - ends[i]))
        if left_gap > max_gap or right_gap > max_gap:
            continue

        emb = segments[i].get("embedding")
        c_surround = centroids.get(surround_spk)
        c_island = centroids.get(island_spk)
        if emb is None or c_surround is None or c_island is None:
            continue

        try:
            vec = np.asarray(emb, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            if norm <= 1e-9:
                continue
            vec = vec / norm
            if vec.shape != c_surround.shape or vec.shape != c_island.shape:
                continue
            sim_surround = float(np.dot(vec, c_surround))
            sim_island = float(np.dot(vec, c_island))
        except Exception:
            continue

        if sim_surround >= min_surround_sim and (sim_island - sim_surround) <= max_foreign_margin:
            segments[i]["speaker"] = surround_spk
            speakers[i] = surround_spk
            merged_count += 1

    # Second pass: smooth 2-fragment ambient/SFX bursts (A -> B -> C -> A) where both
    # interior turns are brief (<= gated_max_duration) and tightly embedded between Speaker A.
    for i in range(1, len(segments) - 2):
        surround_spk = speakers[i - 1]
        if not surround_spk or speakers[i + 2] != surround_spk:
            continue
        spk_b = speakers[i]
        spk_c = speakers[i + 1]
        if spk_b == surround_spk and spk_c == surround_spk:
            continue
        if durations[i] > gated_max_duration or durations[i + 1] > gated_max_duration:
            continue
        if (
            max(0.0, float(starts[i] - ends[i - 1])) > max_gap
            or max(0.0, float(starts[i + 1] - ends[i])) > max_gap
            or max(0.0, float(starts[i + 2] - ends[i + 1])) > max_gap
        ):
            continue
        c_surround = centroids.get(surround_spk)
        if c_surround is None:
            continue
        ok_both = True
        for idx_j in (i, i + 1):
            if durations[idx_j] <= unconditional_threshold:
                continue
            emb = segments[idx_j].get("embedding")
            c_for = centroids.get(speakers[idx_j])
            if emb is None or c_for is None:
                ok_both = False
                break
            try:
                vec = np.asarray(emb, dtype=np.float32)
                nrm = float(np.linalg.norm(vec))
                if nrm <= 1e-9:
                    ok_both = False
                    break
                vec = vec / nrm
                sim_s = float(np.dot(vec, c_surround))
                sim_f = float(np.dot(vec, c_for))
                if not (sim_s >= min_surround_sim and (sim_f - sim_s) <= max_foreign_margin):
                    ok_both = False
                    break
            except Exception:
                ok_both = False
                break
        if ok_both:
            if speakers[i] != surround_spk:
                segments[i]["speaker"] = surround_spk
                speakers[i] = surround_spk
                merged_count += 1
            if speakers[i + 1] != surround_spk:
                segments[i + 1]["speaker"] = surround_spk
                speakers[i + 1] = surround_spk
                merged_count += 1

    return merged_count


def cluster_embeddings_story_scoped(
    subsegments: List[Any],
    embeddings: Any,
    story_ranges: List[Tuple[float, float]],
    *,
    distance_threshold: float,
    sensitivity: str = "normal",
    cluster_kwargs: Optional[Dict[str, Any]] = None,
    cross_story_link_threshold: float = 0.78,
) -> Tuple[Any, Dict[str, Any]]:
    """Cluster speaker embeddings independently per story range to prevent cross-story bleed.

    Windows are bucketed by midpoint into their owning story range (plus an optional
    'outside' bucket for intros/outros outside story boundaries). Each bucket runs
    `cluster_speakers_ahc()` independently, then recurring show hosts whose cluster
    centroids match an earlier story's centroid with cosine similarity >= `cross_story_link_threshold`
    are linked to the same global speaker ID.
    """
    import numpy as np

    n_total = len(embeddings)
    if n_total == 0:
        return np.array([], dtype=int), {"story_scoped": True, "buckets": 0}

    clean_ranges = sorted(
        [(float(a), float(b)) for a, b in story_ranges if float(b) > float(a)],
        key=lambda r: r[0],
    )
    if len(clean_ranges) < 2 or len(subsegments) != n_total:
        labels, details = cluster_speakers_ahc(
            embeddings,
            distance_threshold=distance_threshold,
            sensitivity=sensitivity,
            **(cluster_kwargs or {}),
        )
        return labels, details

    buckets: Dict[int, List[int]] = {}
    for idx, seg in enumerate(subsegments):
        st = float(getattr(seg, "start", seg.get("start", 0.0) if isinstance(seg, dict) else 0.0))
        en = float(getattr(seg, "end", seg.get("end", st) if isinstance(seg, dict) else st))
        mid = 0.5 * (st + en)
        b_id = -1
        for r_idx, (r_start, r_end) in enumerate(clean_ranges):
            if r_start <= mid <= r_end:
                b_id = r_idx
                break
        buckets.setdefault(b_id, []).append(idx)

    global_labels = np.zeros(n_total, dtype=int)
    global_centroids: List[Tuple[int, Any]] = []  # (global_id, unit_centroid)
    next_global_id = 0
    base_kwargs = dict(cluster_kwargs or {})

    for b_id in sorted(buckets.keys()):
        idxs = buckets[b_id]
        if not idxs:
            continue
        sub_embs = embeddings[idxs]
        if len(idxs) == 1:
            local_labels = np.array([0], dtype=int)
        else:
            local_kw = dict(base_kwargs)
            if "num_speakers" in local_kw and local_kw["num_speakers"] > len(idxs):
                local_kw["num_speakers"] = len(idxs)
            if "min_speakers" in local_kw and local_kw["min_speakers"] > len(idxs):
                local_kw["min_speakers"] = max(1, len(idxs))
            local_labels, _ = cluster_speakers_ahc(
                sub_embs,
                distance_threshold=distance_threshold,
                sensitivity=sensitivity,
                **local_kw,
            )

        # Map each local cluster to a global speaker ID (linking recurring hosts >= cross_story_link_threshold)
        local_to_global: Dict[int, int] = {}
        used_globals_in_bucket: set[int] = set()
        for loc_lbl in sorted(int(x) for x in np.unique(local_labels)):
            mask = (local_labels == loc_lbl)
            c_embs = sub_embs[mask]
            mean_v = np.mean(c_embs, axis=0)
            nrm = float(np.linalg.norm(mean_v))
            if nrm > 1e-9:
                mean_v = mean_v / nrm
            best_gid = None
            best_sim = -1.0
            if nrm > 1e-9 and global_centroids:
                for gid, g_vec in global_centroids:
                    if gid in used_globals_in_bucket:
                        continue
                    sim = float(np.dot(mean_v, g_vec))
                    if sim >= cross_story_link_threshold and sim > best_sim:
                        best_sim = sim
                        best_gid = gid
            if best_gid is not None:
                local_to_global[loc_lbl] = best_gid
                used_globals_in_bucket.add(best_gid)
            else:
                gid = next_global_id
                next_global_id += 1
                local_to_global[loc_lbl] = gid
                used_globals_in_bucket.add(gid)
                if nrm > 1e-9:
                    global_centroids.append((gid, mean_v))

        for pos_in_bucket, orig_idx in enumerate(idxs):
            global_labels[orig_idx] = local_to_global[int(local_labels[pos_in_bucket])]

    return global_labels, {
        "story_scoped": True,
        "buckets": len(buckets),
        "story_ranges": len(clean_ranges),
        "global_speakers": next_global_id,
    }


def prepare_transcript_speech_segments(
    valid_segments: List[Dict[str, Any]],
    vad_segments: Optional[List[Any]] = None,
    speech_segment_cls: Any = None,
    min_primary_duration: float = 0.8,
    min_vad_span: float = 0.15,
    vad_bridge_gap: float = 0.30,
    min_total_vad_coverage: float = 0.15,
) -> Tuple[List[Any], List[Any]]:
    """Split transcript segments into primary (>= min_primary_duration) and short segments,
    optionally trimming non-speech silence/breath padding using Silero VAD spans.

    When vad_segments is supplied, each transcript segment is intersected with active
    VAD speech spans so WeSpeaker never extracts embeddings from Whisper-padded silence
    or room tone (which otherwise clusters across an episode into a phantom speaker).
    If VAD detects too little speech (e.g. very quiet audio or synthetic test tones),
    gracefully falls back to the untrimmed transcript boundaries.
    """
    if speech_segment_cls is None:
        try:
            from diarize.utils import SpeechSegment as speech_segment_cls
        except Exception:
            from types import SimpleNamespace
            speech_segment_cls = lambda start, end: SimpleNamespace(start=start, end=end, duration=end - start)

    def _raw_split():
        prim, shrt = [], []
        for s in valid_segments:
            st, en = float(s["start"]), float(s["end"])
            if (en - st) < min_primary_duration:
                shrt.append(speech_segment_cls(start=st, end=en))
            else:
                prim.append(speech_segment_cls(start=st, end=en))
        if len(prim) < 2 and shrt:
            prim.extend(shrt)
            shrt = []
        return prim, shrt

    if not vad_segments:
        return _raw_split()

    ordered_vad = sorted(vad_segments, key=lambda v: float(v.start))
    vad_primary: List[Any] = []
    vad_short: List[Any] = []
    total_tr_dur = 0.0
    total_vad_dur = 0.0
    v_idx = 0
    n_vad = len(ordered_vad)

    for s in valid_segments:
        st, en = float(s["start"]), float(s["end"])
        seg_dur = max(0.0, en - st)
        total_tr_dur += seg_dur

        while v_idx < n_vad and float(ordered_vad[v_idx].end) <= st:
            v_idx += 1

        j = v_idx
        sub_spans: List[List[float]] = []
        while j < n_vad and float(ordered_vad[j].start) < en:
            ov_st = max(st, float(ordered_vad[j].start))
            ov_en = min(en, float(ordered_vad[j].end))
            if (ov_en - ov_st) >= min_vad_span:
                if sub_spans and (ov_st - sub_spans[-1][1]) <= vad_bridge_gap:
                    sub_spans[-1][1] = max(sub_spans[-1][1], ov_en)
                else:
                    sub_spans.append([ov_st, ov_en])
            j += 1

        if not sub_spans:
            # Keep silent/unvoiced transcript turns via short fallback so no turn is dropped
            vad_short.append(speech_segment_cls(start=st, end=en))
            continue

        for sp_st, sp_en in sub_spans:
            sp_dur = sp_en - sp_st
            total_vad_dur += sp_dur
            if sp_dur >= min_primary_duration:
                vad_primary.append(speech_segment_cls(start=sp_st, end=sp_en))
            else:
                vad_short.append(speech_segment_cls(start=sp_st, end=sp_en))

    if len(vad_primary) >= 2 and total_tr_dur > 0.0 and (total_vad_dur / total_tr_dur) >= min_total_vad_coverage:
        return vad_primary, vad_short

    return _raw_split()


def cluster_speakers_ahc(
    embeddings,
    min_speakers: int = 1,
    max_speakers: int = 20,
    num_speakers: Optional[int] = None,
    distance_threshold: Optional[float] = None,
    sensitivity: Optional[str] = None,
):
    """Cluster speaker embeddings with O(N^2) cosine AHC, honoring sensitivity and speaker bounds."""
    import numpy as np

    n = len(embeddings)
    if n == 0:
        return np.array([], dtype=int), None
    if n == 1:
        return np.zeros(1, dtype=int), None

    if num_speakers is not None:
        return fast_cluster_ahc(embeddings, k=int(num_speakers)), None

    thresh = float(distance_threshold) if distance_threshold is not None else _sensitivity_distance_threshold(sensitivity)
    labels = fast_cluster_ahc(embeddings, k=None, distance_threshold=thresh)
    labels = consolidate_speaker_clusters(
        embeddings,
        labels,
        centroid_merge_dist=_sensitivity_centroid_merge_threshold(sensitivity),
    )
    k_found = int(len(np.unique(labels)))
    if min_speakers and k_found < int(min_speakers) and n >= int(min_speakers):
        labels = fast_cluster_ahc(embeddings, k=int(min_speakers))
    elif max_speakers and k_found > int(max_speakers):
        labels = fast_cluster_ahc(embeddings, k=int(max_speakers))
    return labels, None


def fast_cluster_ahc(embeddings, k=None, distance_threshold=None):
    """Agglomerative Hierarchical Clustering with cosine metric and average linkage (O(N^2)).
    Supports distance threshold sensitivity control for AHC on unit hypersphere.
    """
    import numpy as np
    n = len(embeddings)
    if n == 0:
        return np.array([], dtype=int)

    clean_emb = np.nan_to_num(np.asarray(embeddings, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    norms = np.linalg.norm(clean_emb, axis=1, keepdims=True)
    zero_mask = (norms[:, 0] <= 1e-12)
    if np.any(zero_mask) and clean_emb.ndim == 2 and clean_emb.shape[1] > 0:
        clean_emb = clean_emb.copy()
        clean_emb[zero_mask, 0] = 1.0
        norms = np.linalg.norm(clean_emb, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    norm_emb = clean_emb / norms

    from sklearn.cluster import AgglomerativeClustering

    if distance_threshold is None:
        distance_threshold = _sensitivity_distance_threshold()

    use_fixed_k = False
    if k is not None and not isinstance(k, str) and int(k) >= 1:
        use_fixed_k = True
        k_val = max(1, min(int(k), n))
    elif isinstance(k, str) and k.isdigit() and int(k) >= 1:
        use_fixed_k = True
        k_val = max(1, min(int(k), n))

    if use_fixed_k:
        if k_val == 1:
            return np.zeros(n, dtype=int)
        try:
            clusterer = AgglomerativeClustering(n_clusters=k_val, metric="cosine", linkage="average")
        except TypeError:
            clusterer = AgglomerativeClustering(n_clusters=k_val, affinity="cosine", linkage="average")
    else:
        try:
            clusterer = AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=float(distance_threshold),
                metric="cosine",
                linkage="average",
            )
        except TypeError:
            clusterer = AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=float(distance_threshold),
                affinity="cosine",
                linkage="average",
            )

    _MAX_DIRECT_AHC_POINTS = 4000
    _PRECLUSTER_CENTROIDS = 2000

    if n > _MAX_DIRECT_AHC_POINTS:
        # Two-stage centroid pre-clustering caps the O(N^2) AHC distance matrix to <= 2000x2000 (~32 MB)
        # for 3-5+ hour recordings while preserving cosine AHC speaker grouping quality.
        try:
            from sklearn.cluster import MiniBatchKMeans
            n_pre = min(_PRECLUSTER_CENTROIDS, max(k_val if use_fixed_k else 2, n // 4))
            mbk = MiniBatchKMeans(
                n_clusters=n_pre,
                random_state=42,
                batch_size=1024,
                n_init=3,
            )
            pre_labels = mbk.fit_predict(norm_emb)
            centroids = mbk.cluster_centers_
            c_norms = np.linalg.norm(centroids, axis=1, keepdims=True)
            c_norms[c_norms == 0] = 1.0
            norm_centroids = centroids / c_norms
            if use_fixed_k and k_val >= len(norm_centroids):
                labels = pre_labels
            else:
                centroid_labels = clusterer.fit_predict(norm_centroids)
                labels = centroid_labels[pre_labels]
        except Exception:
            labels = clusterer.fit_predict(norm_emb)
    else:
        labels = clusterer.fit_predict(norm_emb)

    try:
        from diarize.clustering import _refine_labels_spherical
        labels = _refine_labels_spherical(embeddings, labels)
    except Exception:
        pass
    return labels


def apply_clustering_patches():
    """Globally monkey-patch SpectralClustering and diarize.clustering to use O(N^2) AHC."""
    try:
        import sklearn.cluster

        class PatchedSpectralClustering:
            def __init__(self, n_clusters=2, *args, **kwargs):
                self.n_clusters = n_clusters
                self.labels_ = None
                self.affinity = kwargs.get("affinity", "cosine")

            def fit(self, X, y=None):
                self.labels_ = fast_cluster_ahc(X, self.n_clusters)
                return self

            def fit_predict(self, X, y=None):
                self.fit(X, y)
                return self.labels_

        sklearn.cluster.SpectralClustering = PatchedSpectralClustering
    except Exception:
        pass

    try:
        import diarize.clustering
        diarize.clustering.cluster_spectral = fast_cluster_ahc
        diarize.clustering.cluster_speakers = cluster_speakers_ahc
    except Exception:
        pass

    try:
        import diarize
        diarize.cluster_spectral = fast_cluster_ahc
        diarize.cluster_speakers = cluster_speakers_ahc
        if hasattr(diarize, "diarize") and hasattr(diarize.diarize, "__globals__"):
            diarize.diarize.__globals__["cluster_speakers"] = cluster_speakers_ahc
    except Exception:
        pass


def assign_short_segments_to_centroids(
    short_segments,
    audio_path,
    centroids,
    label_values,
    raw_segments=None,
    min_confidence=0.45,
    get_wespeaker_model_fn=None,
    safe_tensor_fn=None,
):
    """Extract acoustic embeddings for short segments (< 0.8s) with symmetric context padding,
    and assign them to the nearest speaker centroid via cosine similarity.
    """
    import numpy as np
    import soundfile as sf
    import torch
    import torchaudio.compliance.kaldi as kaldi

    if len(centroids) == 0:
        return []

    if get_wespeaker_model_fn is not None:
        model = get_wespeaker_model_fn()
    else:
        import wespeakerruntime as wespeaker_rt
        model = wespeaker_rt.Speaker(lang="en")
    session = model.session

    def _to_tensor(arr):
        if safe_tensor_fn:
            return safe_tensor_fn(arr)
        if isinstance(arr, np.ndarray) and (not arr.flags.writeable or not arr.flags.c_contiguous):
            arr = np.ascontiguousarray(arr, dtype=np.float32).copy()
        try:
            return torch.from_numpy(arr)
        except Exception:
            return torch.as_tensor(arr, dtype=torch.float32)

    audio_data, sr = sf.read(str(audio_path), dtype="float32")
    if audio_data.ndim > 1:
        audio_data = audio_data.mean(axis=1)

    if sr != 16000:
        import torchaudio
        resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=16000)
        base_tensor = _to_tensor(audio_data).unsqueeze(0)
        audio_tensor = resampler(base_tensor).squeeze(0)
        sr = 16000
    else:
        audio_tensor = _to_tensor(audio_data)

    total_samples = len(audio_tensor)
    assigned = []

    for seg in short_segments:
        start_sec = float(seg.start if hasattr(seg, "start") else seg["start"])
        end_sec = float(seg.end if hasattr(seg, "end") else seg["end"])
        duration = end_sec - start_sec

        target_dur = max(0.4, duration)
        pad_needed = min(0.05, max(0.0, target_dur - duration) / 2.0)
        pad_start = max(0.0, start_sec - pad_needed)
        pad_end = min(float(total_samples) / float(sr), end_sec + pad_needed)

        start_samp = int(pad_start * sr)
        end_samp = int(pad_end * sr)
        chunk = audio_tensor[start_samp:end_samp]

        emb = None
        if len(chunk) >= int(0.15 * sr):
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
                single_in = np.expand_dims(mat, 0).astype(np.float32)
                emb = session.run(output_names=["embs"], input_feed={"feats": single_in})[0][0]
            except Exception:
                emb = None

        chosen_speaker = None
        if emb is not None:
            norm = np.linalg.norm(emb)
            if norm > 0:
                norm_emb = emb / norm
                sims = norm_emb @ centroids.T
                best_idx = int(np.argmax(sims))
                if sims[best_idx] >= min_confidence or len(label_values) == 1:
                    chosen_speaker = f"SPEAKER_{label_values[best_idx]:02d}"

        if not chosen_speaker and raw_segments:
            seg_mid = (start_sec + end_sec) / 2.0
            best_key = (float("inf"), float("inf"))
            for raw in raw_segments:
                if end_sec < raw.start:
                    edge_gap = raw.start - end_sec
                elif start_sec > raw.end:
                    edge_gap = start_sec - raw.end
                else:
                    edge_gap = 0.0
                mid_dist = abs(seg_mid - (raw.start + raw.end) / 2.0)
                key = (edge_gap, mid_dist)
                if key < best_key:
                    best_key = key
                    chosen_speaker = raw.speaker

        if not chosen_speaker:
            chosen_speaker = f"SPEAKER_{label_values[0]:02d}" if len(label_values) > 0 else "SPEAKER_00"

        from diarize import _RawSegment
        seg_obj = _RawSegment(start=start_sec, end=end_sec, speaker=chosen_speaker)
        assigned.append(seg_obj)

    return assigned


def _calculate_embedding_for_interval(start, end, subsegments, embeddings):
    """Compute unit-normalized 256-dimensional embedding vector for an interval [start, end]."""
    if embeddings is None or len(embeddings) == 0 or not subsegments:
        return None
    try:
        import numpy as np
        sub_starts = np.array([float(s.start) for s in subsegments])
        sub_ends = np.array([float(s.end) for s in subsegments])
        s_st = float(start)
        s_en = float(end)
        overlap_mask = (sub_ends >= s_st - 0.05) & (sub_starts <= s_en + 0.05)
        if np.any(overlap_mask):
            matched = embeddings[overlap_mask]
            mean_emb = np.mean(matched, axis=0)
        else:
            sub_mids = (sub_starts + sub_ends) / 2.0
            seg_mid = (s_st + s_en) / 2.0
            closest_idx = int(np.argmin(np.abs(sub_mids - seg_mid)))
            mean_emb = embeddings[closest_idx]

        norm = np.linalg.norm(mean_emb)
        if norm > 0:
            mean_emb = mean_emb / norm
        return [round(float(x), 6) for x in mean_emb.tolist()]
    except Exception:
        return None
