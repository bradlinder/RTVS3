"""assembly/model.py — Headless Story Builder / Assembly Project Data Model.

100% headless data structures, portable path helpers, missing-media relink
logic, and `.rtvs` serialization/validation for `"project_type": "assembly"`.
Zero PySide6/Qt GUI dependencies.
"""
from __future__ import annotations

import os
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# Centralized user-facing display name so renaming the feature is a one-line change.
# Internal `.rtvs` schema (`project_type: "assembly"`) remains stable across renames.
STORY_BUILDER_NAME = "Story Builder"

PROJECT_TYPE_STANDARD = "standard"
PROJECT_TYPE_ASSEMBLY = "assembly"
VALID_PROJECT_TYPES = (PROJECT_TYPE_STANDARD, PROJECT_TYPE_ASSEMBLY)

TRACK_ROLE_NARRATION = "Narration"
TRACK_ROLE_INTERVIEW = "Interview"
TRACK_ROLE_NAT_SOUND = "Nat Sound"
VALID_TRACK_ROLES = (TRACK_ROLE_NARRATION, TRACK_ROLE_INTERVIEW, TRACK_ROLE_NAT_SOUND)

CLIP_TYPE_AUDIO = "audio"
CLIP_TYPE_NARRATION = "narration"
CLIP_TYPE_SILENCE = "silence"
CLIP_TYPE_SECTION = "section"
VALID_CLIP_TYPES = (CLIP_TYPE_AUDIO, CLIP_TYPE_NARRATION, CLIP_TYPE_SILENCE, CLIP_TYPE_SECTION)

DEFAULT_NARRATION_WPM = 150.0
DEFAULT_CROSSFADE_MS = 15
_MIN_NARRATION_DURATION = 0.5
MIN_SILENCE_DURATION = 0.05
MAX_SILENCE_DURATION = 60.0
DEFAULT_SILENCE_DURATION = 0.5
SILENCE_DURATION_PRESETS = (0.25, 0.5, 0.75, 1.0)


def story_builder_title_tag() -> str:
    """Return the bracketed window-title indicator for Story Builder mode."""
    return f"[{STORY_BUILDER_NAME}]"


def _new_clip_id() -> str:
    return uuid.uuid4().hex[:12]


def _normalize_track_role(role: Any, default: str = TRACK_ROLE_INTERVIEW) -> str:
    raw = str(role or "").strip()
    if not raw:
        return default
    lowered = raw.lower()
    for canonical in VALID_TRACK_ROLES:
        if lowered == canonical.lower():
            return canonical
    if lowered in {"nat", "nats", "nat_sound", "ambient", "ambience", "sfx"}:
        return TRACK_ROLE_NAT_SOUND
    if lowered in {"host", "reporter", "vo", "voiceover", "voice-over", "script"}:
        return TRACK_ROLE_NARRATION
    if lowered in {"actuality", "sot", "bite", "soundbite", "clip", "guest"}:
        return TRACK_ROLE_INTERVIEW
    return default


def _normalize_path_key(path_str: str) -> str:
    """Return a normalized comparison key for matching source paths on relink."""
    text = str(path_str or "").strip()
    if not text:
        return ""
    norm = os.path.normpath(text)
    if os.name == "nt":
        return norm.lower()
    return norm


def make_portable_path(path_value: Optional[str | Path], base_dir: Optional[Path] = None) -> Tuple[str, str]:
    """Return `(portable_rel_or_abs, resolved_abs)` for a file path.

    Safely handles Windows cross-drive `os.path.relpath()` ValueErrors by
    falling back to the absolute string path.
    """
    if not path_value:
        return ("", "")
    raw_str = str(path_value).strip()
    if not raw_str:
        return ("", "")
    try:
        resolved = Path(raw_str).expanduser().resolve()
        abs_str = str(resolved)
    except Exception:
        abs_str = raw_str

    if base_dir is not None:
        try:
            base_resolved = Path(base_dir).expanduser().resolve()
            rel_str = os.path.relpath(abs_str, str(base_resolved))
            return (rel_str, abs_str)
        except (ValueError, OSError):
            pass
    return (abs_str, abs_str)


def resolve_portable_path(
    rel_or_abs: Optional[str],
    abs_fallback: Optional[str] = None,
    base_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Resolve a stored relative/absolute path pair to an existing filesystem Path."""
    candidates: List[Path] = []
    rel_clean = str(rel_or_abs or "").strip()
    abs_clean = str(abs_fallback or "").strip()

    if rel_clean:
        rel_path = Path(rel_clean)
        if not rel_path.is_absolute() and base_dir is not None:
            try:
                candidates.append((Path(base_dir).expanduser().resolve() / rel_path).resolve())
            except Exception:
                pass
        try:
            candidates.append(rel_path.expanduser().resolve())
        except Exception:
            pass

    if abs_clean:
        try:
            candidates.append(Path(abs_clean).expanduser().resolve())
        except Exception:
            pass

    seen: set[str] = set()
    for candidate in candidates:
        key = _normalize_path_key(str(candidate))
        if key in seen:
            continue
        seen.add(key)
        try:
            if candidate.exists() and candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def estimate_reading_duration(text: str, wpm: float = DEFAULT_NARRATION_WPM) -> float:
    """Estimate spoken broadcast reading duration in seconds from script text."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return 0.0
    words = re.findall(r"\S+", cleaned)
    if not words:
        return 0.0
    rate = max(30.0, float(wpm or DEFAULT_NARRATION_WPM))
    return round(max(_MIN_NARRATION_DURATION, (len(words) / rate) * 60.0), 3)


def _sanitize_words(words: Any) -> List[Dict[str, Any]]:
    """Normalize word-level timing entries for reliable serialization and trimming."""
    if not isinstance(words, list):
        return []
    cleaned: List[Dict[str, Any]] = []
    for item in words:
        if not isinstance(item, dict):
            continue
        word_text = str(item.get("word") if item.get("word") is not None else item.get("text", "")).strip()
        if not word_text:
            continue
        entry: Dict[str, Any] = {"word": word_text}
        try:
            start_val = float(item["start"]) if item.get("start") is not None else None
            end_val = float(item["end"]) if item.get("end") is not None else None
            if start_val is not None:
                entry["start"] = max(0.0, start_val)
            if end_val is not None:
                entry["end"] = max(entry.get("start", 0.0), end_val)
        except (TypeError, ValueError):
            pass
        if item.get("speaker"):
            entry["speaker"] = str(item["speaker"])
        if item.get("manual_paragraph_break"):
            entry["manual_paragraph_break"] = True
        cleaned.append(entry)
    return cleaned


@dataclass
class AssemblyClip:
    """A single clip or Narration/Script card stored by value in an Assembly project."""

    id: str = field(default_factory=_new_clip_id)
    clip_type: str = CLIP_TYPE_AUDIO
    source_audio: str = ""
    source_audio_abs: str = ""
    source_project: str = ""
    source_project_abs: str = ""
    start: float = 0.0
    end: float = 0.0
    speaker: str = ""
    text: str = ""
    words: List[Dict[str, Any]] = field(default_factory=list)
    track_role: str = TRACK_ROLE_INTERVIEW
    pad_in: float = 0.0
    pad_out: float = 0.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    fade_curve: str = "linear"
    estimated_duration: Optional[float] = None
    notes: str = ""
    is_soft_cut: bool = False
    is_muted: bool = False
    inline_continuation: bool = False
    comments: List[Dict[str, Any]] = field(default_factory=list)
    formatting: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not str(self.id or "").strip():
            self.id = _new_clip_id()
        ctype = str(self.clip_type or CLIP_TYPE_AUDIO).strip().lower()
        self.clip_type = ctype if ctype in VALID_CLIP_TYPES else CLIP_TYPE_AUDIO
        if self.clip_type == CLIP_TYPE_SECTION:
            self.start = 0.0
            self.end = 0.0
            self.estimated_duration = 0.0
            self.pad_in = 0.0
            self.pad_out = 0.0
            self.fade_in = 0.0
            self.fade_out = 0.0
            self.source_audio = ""
            self.source_audio_abs = ""
            self.source_project = ""
            self.source_project_abs = ""
            self.speaker = "Section"
            self.text = str(self.text or "").strip() or "Untitled Section"
            self.words = []
            self.notes = str(self.notes or "")
            return
        if self.clip_type == CLIP_TYPE_SILENCE:
            default_role = TRACK_ROLE_NAT_SOUND
        elif self.clip_type == CLIP_TYPE_NARRATION:
            default_role = TRACK_ROLE_NARRATION
        else:
            default_role = TRACK_ROLE_INTERVIEW
        self.track_role = _normalize_track_role(self.track_role, default=default_role)
        self.start = max(0.0, float(self.start or 0.0))
        self.fade_in = max(0.0, float(self.fade_in or 0.0))
        self.fade_out = max(0.0, float(self.fade_out or 0.0))
        fc = str(self.fade_curve or "linear").strip().lower()
        self.fade_curve = fc if fc in ("linear", "exponential", "logarithmic", "s_curve") else "linear"
        self.end = max(self.start, float(self.end or 0.0))
        if self.clip_type == CLIP_TYPE_SECTION:
            self.start = 0.0
            self.end = 0.0
            self.estimated_duration = 0.0
            self.pad_in = 0.0
            self.pad_out = 0.0
            self.fade_in = 0.0
            self.fade_out = 0.0
            self.source_audio = ""
            self.source_audio_abs = ""
            self.source_project = ""
            self.source_project_abs = ""
            self.speaker = "Section"
            self.text = str(self.text or "").strip() or "Untitled Section"
            self.words = []
            self.notes = str(self.notes or "")
            return
        if self.clip_type == CLIP_TYPE_SILENCE:
            raw_dur = self.end - self.start
            if raw_dur <= 0.0 and self.estimated_duration is not None:
                try:
                    raw_dur = float(self.estimated_duration)
                except (TypeError, ValueError):
                    raw_dur = DEFAULT_SILENCE_DURATION
            clamped = round(max(MIN_SILENCE_DURATION, min(MAX_SILENCE_DURATION, raw_dur or DEFAULT_SILENCE_DURATION)), 3)
            self.start = 0.0
            self.end = clamped
            self.estimated_duration = clamped
            self.pad_in = 0.0
            self.pad_out = 0.0
            self.source_audio = ""
            self.source_audio_abs = ""
            self.source_project = ""
            self.source_project_abs = ""
            self.speaker = str(self.speaker or "Silence").strip() or "Silence"
            self.text = ""
            self.words = []
            self.notes = str(self.notes or "")
            return
        self.pad_in = max(-60.0, min(30.0, float(self.pad_in or 0.0)))
        self.pad_out = max(-60.0, min(30.0, float(self.pad_out or 0.0)))
        self.source_audio = str(self.source_audio or "").strip()
        self.source_audio_abs = str(self.source_audio_abs or "").strip()
        self.source_project = str(self.source_project or "").strip()
        self.source_project_abs = str(self.source_project_abs or "").strip()
        self.speaker = str(self.speaker or "").strip()
        self.text = str(self.text or "")
        self.notes = str(self.notes or "")
        self.words = _sanitize_words(self.words)
        self.comments = [dict(c) for c in self.comments if isinstance(c, dict)] if isinstance(self.comments, list) else []
        self.formatting = [dict(f) for f in self.formatting if isinstance(f, dict)] if isinstance(self.formatting, list) else []
        if self.estimated_duration is not None:
            try:
                self.estimated_duration = max(0.0, float(self.estimated_duration))
            except (TypeError, ValueError):
                self.estimated_duration = None

    @classmethod
    def make_silence(
        cls,
        duration_sec: float = DEFAULT_SILENCE_DURATION,
        *,
        clip_id: Optional[str] = None,
    ) -> "AssemblyClip":
        """Create a first-class silence clip with the requested duration in seconds."""
        dur = round(
            max(MIN_SILENCE_DURATION, min(MAX_SILENCE_DURATION, float(duration_sec or DEFAULT_SILENCE_DURATION))),
            3,
        )
        return cls(
            id=clip_id or _new_clip_id(),
            clip_type=CLIP_TYPE_SILENCE,
            start=0.0,
            end=dur,
            speaker="Silence",
            text="",
            track_role=TRACK_ROLE_NAT_SOUND,
            estimated_duration=dur,
        )

    @classmethod
    def make_section(
        cls,
        title: str = "New Section",
        *,
        clip_id: Optional[str] = None,
    ) -> "AssemblyClip":
        """Create a zero-duration Story / Section Divider heading for grouping clips."""
        clean_title = str(title or "").strip() or "New Section"
        return cls(
            id=clip_id or _new_clip_id(),
            clip_type=CLIP_TYPE_SECTION,
            start=0.0,
            end=0.0,
            speaker="Section",
            text=clean_title,
            track_role=TRACK_ROLE_NARRATION,
            estimated_duration=0.0,
        )

    @property
    def is_audio(self) -> bool:
        """True when this clip references playable source audio."""
        return self.clip_type == CLIP_TYPE_AUDIO and bool(self.source_audio or self.source_audio_abs)

    @property
    def is_silence(self) -> bool:
        """True when this clip represents an intentional silence/pause gap."""
        return self.clip_type == CLIP_TYPE_SILENCE

    @property
    def is_section_divider(self) -> bool:
        """True when this clip is a zero-duration Story / Section Divider heading."""
        return self.clip_type == CLIP_TYPE_SECTION

    @property
    def is_narration_placeholder(self) -> bool:
        """True when this item is an unrecorded Narration / Script text card."""
        return not self.is_audio and not self.is_silence and not self.is_section_divider

    @property
    def effective_start(self) -> float:
        """Start time in source media including lead-in trim/padding (negative trims inward)."""
        return max(0.0, min(self.end, self.start - self.pad_in))

    @property
    def effective_end(self) -> float:
        """End time in source media including lead-out trim/padding (negative trims inward)."""
        if self.end <= self.start:
            return self.effective_start
        return max(self.effective_start + 0.02, self.end + self.pad_out)

    def duration(self, narration_wpm: float = DEFAULT_NARRATION_WPM) -> float:
        """Return this clip's broadcast duration in seconds."""
        if self.is_soft_cut or self.is_section_divider:
            return 0.0
        if self.is_silence:
            return round(max(MIN_SILENCE_DURATION, self.end - self.start), 3)
        if self.is_audio:
            return round(max(0.0, self.effective_end - self.effective_start), 3)
        if self.estimated_duration is not None:
            return round(max(0.0, self.estimated_duration), 3)
        return estimate_reading_duration(self.text, wpm=narration_wpm)

    def resolve_audio_path(self, base_dir: Optional[Path] = None) -> Optional[Path]:
        """Resolve this clip's source audio file to an existing Path, or None if missing."""
        if not self.is_audio:
            return None
        return resolve_portable_path(self.source_audio, self.source_audio_abs, base_dir=base_dir)

    def resolve_project_path(self, base_dir: Optional[Path] = None) -> Optional[Path]:
        """Resolve this clip's optional source `.rtvs` project path."""
        if not (self.source_project or self.source_project_abs):
            return None
        return resolve_portable_path(self.source_project, self.source_project_abs, base_dir=base_dir)

    def to_dict(self, base_dir: Optional[Path] = None) -> Dict[str, Any]:
        """Serialize clip by value with portable relative + absolute paths."""
        if base_dir is None:
            rel_audio = str(self.source_audio or "")
            abs_audio = str(self.source_audio_abs or "")
            rel_proj = str(self.source_project or "")
            abs_proj = str(self.source_project_abs or "")
        else:
            audio_input = self.source_audio_abs or self.source_audio
            if audio_input:
                rel_audio, abs_audio = make_portable_path(audio_input, base_dir=base_dir)
            else:
                rel_audio, abs_audio = "", ""

            proj_input = self.source_project_abs or self.source_project
            if proj_input:
                rel_proj, abs_proj = make_portable_path(proj_input, base_dir=base_dir)
            else:
                rel_proj, abs_proj = "", ""

        payload: Dict[str, Any] = {
            "id": self.id,
            "clip_type": self.clip_type,
            "source_audio": rel_audio,
            "source_audio_abs": abs_audio,
            "source_project": rel_proj,
            "source_project_abs": abs_proj,
            "start": round(self.start, 4),
            "end": round(self.end, 4),
            "speaker": self.speaker,
            "text": self.text,
            "words": [dict(w) for w in self.words],
            "track_role": self.track_role,
            "pad_in": round(self.pad_in, 4),
            "pad_out": round(self.pad_out, 4),
            "estimated_duration": self.estimated_duration,
            "notes": self.notes,
            "is_soft_cut": bool(self.is_soft_cut),
            "is_muted": bool(self.is_muted),
            "inline_continuation": bool(self.inline_continuation),
        }
        if self.fade_in > 0.0:
            payload["fade_in"] = round(self.fade_in, 3)
        if self.fade_out > 0.0:
            payload["fade_out"] = round(self.fade_out, 3)
        if self.fade_curve and self.fade_curve != "linear":
            payload["fade_curve"] = self.fade_curve
        if self.comments:
            payload["comments"] = [dict(c) for c in self.comments]
        if self.formatting:
            payload["formatting"] = [dict(f) for f in self.formatting]
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AssemblyClip":
        """Deserialize an AssemblyClip from a dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Clip payload must be a dictionary.")
        raw_audio = str(data.get("source_audio") or "").strip()
        raw_audio_abs = str(data.get("source_audio_abs") or "").strip()
        inferred_type = CLIP_TYPE_AUDIO if (raw_audio or raw_audio_abs) else CLIP_TYPE_NARRATION
        clip_type = str(data.get("clip_type") or inferred_type).strip().lower()
        return cls(
            id=str(data.get("id") or _new_clip_id()),
            clip_type=clip_type,
            source_audio=raw_audio,
            source_audio_abs=raw_audio_abs,
            source_project=str(data.get("source_project") or "").strip(),
            source_project_abs=str(data.get("source_project_abs") or "").strip(),
            start=float(data.get("start", 0.0) or 0.0),
            end=float(data.get("end", 0.0) or 0.0),
            speaker=str(data.get("speaker") or ""),
            text=str(data.get("text") or ""),
            words=data.get("words") if isinstance(data.get("words"), list) else [],
            track_role=data.get("track_role") or (
                TRACK_ROLE_NARRATION if clip_type == CLIP_TYPE_NARRATION else TRACK_ROLE_INTERVIEW
            ),
            pad_in=float(data.get("pad_in", 0.0) or 0.0),
            pad_out=float(data.get("pad_out", 0.0) or 0.0),
            fade_in=float(data.get("fade_in", 0.0) or 0.0),
            fade_out=float(data.get("fade_out", 0.0) or 0.0),
            fade_curve=str(data.get("fade_curve") or "linear"),
            estimated_duration=data.get("estimated_duration"),
            notes=str(data.get("notes") or ""),
            is_soft_cut=bool(data.get("is_soft_cut", False)),
            is_muted=bool(data.get("is_muted", False)),
            inline_continuation=bool(data.get("inline_continuation", False)),
            comments=data.get("comments") if isinstance(data.get("comments"), list) else [],
            formatting=data.get("formatting") if isinstance(data.get("formatting"), list) else [],
        )


@dataclass
class AssemblySourceRef:
    """Reference to a source `.rtvs` project or media file attached to the Source Bin."""

    project_path: str = ""
    project_path_abs: str = ""
    audio_path: str = ""
    audio_path_abs: str = ""
    title: str = ""

    def resolve_project_path(self, base_dir: Optional[Path] = None) -> Optional[Path]:
        return resolve_portable_path(self.project_path, self.project_path_abs, base_dir=base_dir)

    def resolve_audio_path(self, base_dir: Optional[Path] = None) -> Optional[Path]:
        return resolve_portable_path(self.audio_path, self.audio_path_abs, base_dir=base_dir)

    def to_dict(self, base_dir: Optional[Path] = None) -> Dict[str, Any]:
        if base_dir is None:
            rel_proj = str(self.project_path or "")
            abs_proj = str(self.project_path_abs or "")
            rel_audio = str(self.audio_path or "")
            abs_audio = str(self.audio_path_abs or "")
        else:
            rel_proj, abs_proj = make_portable_path(self.project_path_abs or self.project_path, base_dir=base_dir)
            rel_audio, abs_audio = make_portable_path(self.audio_path_abs or self.audio_path, base_dir=base_dir)
        return {
            "project_path": rel_proj,
            "project_path_abs": abs_proj,
            "audio_path": rel_audio,
            "audio_path_abs": abs_audio,
            "title": str(self.title or "").strip(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AssemblySourceRef":
        if not isinstance(data, dict):
            raise ValueError("Source reference must be a dictionary.")
        return cls(
            project_path=str(data.get("project_path") or "").strip(),
            project_path_abs=str(data.get("project_path_abs") or "").strip(),
            audio_path=str(data.get("audio_path") or "").strip(),
            audio_path_abs=str(data.get("audio_path_abs") or "").strip(),
            title=str(data.get("title") or "").strip(),
        )


@dataclass
class AssemblyProject:
    """Container for a Story Builder (`"project_type": "assembly"`) project."""

    title: str = ""
    clips: List[AssemblyClip] = field(default_factory=list)
    sources: List[AssemblySourceRef] = field(default_factory=list)
    narration_wpm: float = DEFAULT_NARRATION_WPM
    default_crossfade_ms: int = DEFAULT_CROSSFADE_MS
    notes: str = ""
    id3_tags: Dict[str, Any] = field(default_factory=dict)
    room_tone: Dict[str, Any] = field(default_factory=dict)
    preview_normalize_loudness: bool = False
    target_lufs: float = -16.0
    clip_lufs_cache: Dict[str, float] = field(default_factory=dict)
    min_words_per_paragraph: Optional[int] = None
    silence_threshold: Optional[float] = None
    transcript_language: Optional[str] = None

    def __post_init__(self) -> None:
        self.title = str(self.title or "").strip()
        self.narration_wpm = max(30.0, float(self.narration_wpm or DEFAULT_NARRATION_WPM))
        self.default_crossfade_ms = max(0, int(self.default_crossfade_ms if self.default_crossfade_ms is not None else DEFAULT_CROSSFADE_MS))
        self.notes = str(self.notes or "")
        self.id3_tags = dict(self.id3_tags) if isinstance(self.id3_tags, dict) else {}
        self.room_tone = dict(self.room_tone) if isinstance(self.room_tone, dict) else {}
        self.preview_normalize_loudness = bool(self.preview_normalize_loudness)
        try:
            self.target_lufs = round(max(-30.0, min(-8.0, float(self.target_lufs if self.target_lufs is not None else -16.0))), 1)
        except (TypeError, ValueError):
            self.target_lufs = -16.0
        self.clip_lufs_cache = dict(self.clip_lufs_cache) if isinstance(self.clip_lufs_cache, dict) else {}
        if self.min_words_per_paragraph is not None:
            try:
                self.min_words_per_paragraph = max(10, int(self.min_words_per_paragraph))
            except (TypeError, ValueError):
                self.min_words_per_paragraph = None
        if self.silence_threshold is not None:
            try:
                self.silence_threshold = max(0.5, float(self.silence_threshold))
            except (TypeError, ValueError):
                self.silence_threshold = None
        if self.transcript_language is not None:
            lang_clean = str(self.transcript_language).strip()
            self.transcript_language = lang_clean if lang_clean else None

    def total_duration(self) -> float:
        """Compute total broadcast runtime in seconds across all clips and placeholders."""
        return round(sum(c.duration(narration_wpm=self.narration_wpm) for c in self.clips), 3)

    def insert_clips(self, clips: Iterable[AssemblyClip], index: Optional[int] = None) -> List[AssemblyClip]:
        """Insert one or more clips at `index` (or append if None) and return inserted list."""
        items = list(clips)
        if not items:
            return []
        if index is None or index < 0 or index >= len(self.clips):
            self.clips.extend(items)
        else:
            for offset, clip in enumerate(items):
                self.clips.insert(index + offset, clip)
        return items

    def find_missing_media(self, base_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
        """Return unique missing audio media references across all audio clips."""
        grouped: Dict[str, Dict[str, Any]] = {}
        resolved_cache: Dict[tuple, Optional[Path]] = {}
        for clip in self.clips:
            if not clip.is_audio:
                continue
            cache_key = (clip.source_audio, clip.source_audio_abs)
            if cache_key not in resolved_cache:
                resolved_cache[cache_key] = clip.resolve_audio_path(base_dir=base_dir)
            if resolved_cache[cache_key] is not None:
                continue
            canonical_ref = clip.source_audio_abs or clip.source_audio
            key = _normalize_path_key(canonical_ref)
            if key not in grouped:
                grouped[key] = {
                    "source_audio": clip.source_audio,
                    "source_audio_abs": clip.source_audio_abs,
                    "filename": Path(canonical_ref).name if canonical_ref else "",
                    "clip_ids": [],
                    "clip_count": 0,
                }
            grouped[key]["clip_ids"].append(clip.id)
            grouped[key]["clip_count"] += 1
        return list(grouped.values())

    def relink_media(
        self,
        old_path: str,
        new_path: str | Path,
        base_dir: Optional[Path] = None,
    ) -> int:
        """Relink all clips and source references matching `old_path` to `new_path`.

        Returns the number of clips updated.
        """
        old_key = _normalize_path_key(old_path)
        if not old_key:
            return 0
        rel_new, abs_new = make_portable_path(new_path, base_dir=base_dir)
        if not abs_new:
            return 0

        updated = 0
        for clip in self.clips:
            if not clip.is_audio:
                continue
            if (
                _normalize_path_key(clip.source_audio) == old_key
                or _normalize_path_key(clip.source_audio_abs) == old_key
            ):
                clip.source_audio = rel_new
                clip.source_audio_abs = abs_new
                updated += 1

        for src in self.sources:
            if (
                _normalize_path_key(src.audio_path) == old_key
                or _normalize_path_key(src.audio_path_abs) == old_key
            ):
                src.audio_path = rel_new
                src.audio_path_abs = abs_new

        return updated

    def relink_media_in_directory(
        self,
        search_dir: str | Path,
        base_dir: Optional[Path] = None,
    ) -> int:
        """Attempt to auto-relink missing media files by matching filename in `search_dir`."""
        root = Path(search_dir).expanduser()
        if not root.exists() or not root.is_dir():
            return 0

        by_name: Dict[str, Path] = {}
        try:
            for entry in root.iterdir():
                if entry.is_file():
                    by_name[entry.name.lower()] = entry.resolve()
        except OSError:
            return 0

        total_relinked = 0
        for missing in self.find_missing_media(base_dir=base_dir):
            fname = str(missing.get("filename") or "").lower()
            if not fname:
                continue
            match = by_name.get(fname)
            if match is not None:
                old_ref = missing.get("source_audio_abs") or missing.get("source_audio") or ""
                total_relinked += self.relink_media(old_ref, match, base_dir=base_dir)
        return total_relinked

    def to_dict(self, base_dir: Optional[Path] = None) -> Dict[str, Any]:
        """Serialize the assembly project payload for embedding in `.rtvs`."""
        payload: Dict[str, Any] = {
            "title": self.title,
            "narration_wpm": self.narration_wpm,
            "default_crossfade_ms": self.default_crossfade_ms,
            "notes": self.notes,
            "sources": [src.to_dict(base_dir=base_dir) for src in self.sources],
            "clips": [clip.to_dict(base_dir=base_dir) for clip in self.clips],
        }
        if self.id3_tags:
            payload["id3_tags"] = dict(self.id3_tags)
        if self.room_tone:
            rt = dict(self.room_tone)
            rt_audio = str(rt.get("source_audio_abs") or rt.get("source_audio") or "").strip()
            if rt_audio:
                rel_rt, abs_rt = make_portable_path(rt_audio, base_dir=base_dir)
                rt["source_audio"] = rel_rt
                rt["source_audio_abs"] = abs_rt
            payload["room_tone"] = rt
        if self.preview_normalize_loudness:
            payload["preview_normalize_loudness"] = True
        if abs(self.target_lufs - (-16.0)) > 1e-3 or self.preview_normalize_loudness:
            payload["target_lufs"] = self.target_lufs
        if self.clip_lufs_cache:
            payload["clip_lufs_cache"] = {str(k): round(float(v), 2) for k, v in self.clip_lufs_cache.items()}
        if self.min_words_per_paragraph is not None:
            payload["min_words_per_paragraph"] = int(self.min_words_per_paragraph)
        if self.silence_threshold is not None:
            payload["silence_threshold"] = round(float(self.silence_threshold), 3)
        if self.transcript_language:
            payload["transcript_language"] = str(self.transcript_language)
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AssemblyProject":
        """Deserialize an AssemblyProject from an `.rtvs` `"assembly"` dictionary."""
        if not isinstance(data, dict):
            return cls()
        clips: List[AssemblyClip] = []
        for raw_clip in data.get("clips") or []:
            if isinstance(raw_clip, dict):
                clips.append(AssemblyClip.from_dict(raw_clip))
        sources: List[AssemblySourceRef] = []
        for raw_src in data.get("sources") or []:
            if isinstance(raw_src, dict):
                sources.append(AssemblySourceRef.from_dict(raw_src))
        return cls(
            title=str(data.get("title") or ""),
            clips=clips,
            sources=sources,
            narration_wpm=float(data.get("narration_wpm", DEFAULT_NARRATION_WPM) or DEFAULT_NARRATION_WPM),
            default_crossfade_ms=int(
                data.get("default_crossfade_ms", DEFAULT_CROSSFADE_MS)
                if data.get("default_crossfade_ms") is not None
                else DEFAULT_CROSSFADE_MS
            ),
            notes=str(data.get("notes") or ""),
            id3_tags=dict(data.get("id3_tags")) if isinstance(data.get("id3_tags"), dict) else {},
            room_tone=dict(data.get("room_tone")) if isinstance(data.get("room_tone"), dict) else {},
            preview_normalize_loudness=bool(data.get("preview_normalize_loudness", False)),
            target_lufs=float(data.get("target_lufs", -16.0) if data.get("target_lufs") is not None else -16.0),
            clip_lufs_cache=dict(data.get("clip_lufs_cache")) if isinstance(data.get("clip_lufs_cache"), dict) else {},
            min_words_per_paragraph=data.get("min_words_per_paragraph"),
            silence_threshold=data.get("silence_threshold"),
            transcript_language=data.get("transcript_language"),
        )


def validate_assembly_payload(payload: Any) -> List[str]:
    """Validate an `"assembly"` dictionary inside an `.rtvs` project before save/load."""
    errors: List[str] = []
    if not isinstance(payload, dict):
        return ["Assembly project data is missing or invalid."]

    clips = payload.get("clips", [])
    if not isinstance(clips, list):
        errors.append("Assembly clips data must be a list.")
    else:
        for idx, clip in enumerate(clips):
            if not isinstance(clip, dict):
                errors.append(f"Assembly clip {idx + 1} is invalid.")
                continue
            try:
                start = float(clip.get("start", 0.0) or 0.0)
                end = float(clip.get("end", 0.0) or 0.0)
                if start < 0 or end < start:
                    errors.append(f"Assembly clip {idx + 1} has an invalid time range.")
            except (TypeError, ValueError):
                errors.append(f"Assembly clip {idx + 1} has non-numeric timestamps.")

            try:
                pad_in = float(clip.get("pad_in", 0.0) or 0.0)
                pad_out = float(clip.get("pad_out", 0.0) or 0.0)
                if abs(pad_in) > 600.0 or abs(pad_out) > 600.0:
                    errors.append(f"Assembly clip {idx + 1} has out-of-range padding.")
            except (TypeError, ValueError):
                errors.append(f"Assembly clip {idx + 1} has invalid padding values.")

            clip_type = str(clip.get("clip_type") or CLIP_TYPE_AUDIO).strip().lower()
            if clip_type not in VALID_CLIP_TYPES:
                errors.append(f"Assembly clip {idx + 1} has unsupported clip_type '{clip_type}'.")

    sources = payload.get("sources", [])
    if sources is not None and not isinstance(sources, list):
        errors.append("Assembly sources data must be a list.")

    return errors


def extract_section_spans(
    project: Any,
    *,
    base_dir: Optional[Path] = None,
    include_narration_silence: bool = True,
) -> List[Dict[str, Any]]:
    """Convert Story / Section Divider headings in `project.clips` into timeline spans.

    Each section divider starts a span at the current timeline cursor and ends where
    the next section divider begins (or at the end of the timeline). Empty spans
    (zero duration) are omitted.
    """
    _ = base_dir
    clips = list(getattr(project, "clips", None) or [])
    if not clips:
        return []
    narration_wpm = float(getattr(project, "narration_wpm", DEFAULT_NARRATION_WPM) or DEFAULT_NARRATION_WPM)
    spans: List[Dict[str, Any]] = []
    active: Optional[Dict[str, Any]] = None
    cursor = 0.0

    for clip in clips:
        if getattr(clip, "is_soft_cut", False):
            continue
        if getattr(clip, "is_section_divider", False):
            if active is not None:
                active["end"] = round(cursor, 3)
                if active["end"] > active["start"] + 0.01:
                    spans.append(active)
            sec_title = str(getattr(clip, "text", "") or "").strip() or f"Story {len(spans) + 1}"
            active = {
                "title": sec_title,
                "start": round(cursor, 3),
                "end": round(cursor, 3),
                "clip_id": str(getattr(clip, "id", "") or ""),
            }
            continue
        if getattr(clip, "is_narration_placeholder", False) and not include_narration_silence:
            continue
        dur_fn = getattr(clip, "duration", None)
        dur = float(dur_fn(narration_wpm=narration_wpm) if callable(dur_fn) else 0.0)
        if dur > 0.0:
            cursor += dur

    if active is not None:
        active["end"] = round(cursor, 3)
        if active["end"] > active["start"] + 0.01:
            spans.append(active)
    return spans


def inject_story_section_dividers(
    clips: List[AssemblyClip],
    stories: Any,
) -> List[AssemblyClip]:
    """Insert Story / Section Divider headings before the first clip of each Standard View Story."""
    if not clips or not stories:
        return list(clips)

    parsed_stories: List[Tuple[float, float, str]] = []
    for idx, st in enumerate(stories, 1):
        if isinstance(st, dict):
            s_t = float(st.get("start_time", st.get("start", 0.0)) or 0.0)
            e_t = float(st.get("end_time", st.get("end", 0.0)) or 0.0)
            title = str(st.get("title") or st.get("suggestion") or f"Story {idx}").strip()
        else:
            s_t = float(getattr(st, "start_time", getattr(st, "start", 0.0)) or 0.0)
            e_t = float(getattr(st, "end_time", getattr(st, "end", 0.0)) or 0.0)
            title = str(getattr(st, "title", "") or getattr(st, "suggestion", "") or f"Story {idx}").strip()
        if e_t > s_t + 0.05:
            parsed_stories.append((s_t, e_t, title or f"Story {idx}"))

    if not parsed_stories:
        return list(clips)
    parsed_stories.sort(key=lambda item: item[0])

    # Map each story to the earliest audio clip index that overlaps its time range
    dividers_before_idx: Dict[int, List[AssemblyClip]] = {}
    search_from = 0
    for s_t, e_t, title in parsed_stories:
        target_idx: Optional[int] = None
        for ci in range(search_from, len(clips)):
            c = clips[ci]
            if not getattr(c, "is_audio", False):
                continue
            c_start = float(c.effective_start)
            c_end = float(c.effective_end)
            c_mid = 0.5 * (c_start + c_end)
            if (c_mid >= s_t - 0.15 and c_start < e_t) or (c_end > s_t + 0.15 and c_start < e_t):
                target_idx = ci
                break
        if target_idx is not None:
            dividers_before_idx.setdefault(target_idx, []).append(AssemblyClip.make_section(title))
            search_from = target_idx + 1

    if not dividers_before_idx:
        return list(clips)

    out: List[AssemblyClip] = []
    for ci, c in enumerate(clips):
        if ci in dividers_before_idx:
            out.extend(dividers_before_idx[ci])
        out.append(c)
    return out
