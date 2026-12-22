#!/usr/bin/env python3
"""Radio & TV Story Segmenter — Test Runner & Diagnostic Test Bench.

Executes zero-dependency automated unit and integration tests, hardware checks,
and AI model validation for transcription, diarization, translation, and story detection.

Can be run:
  1. Headless CLI mode: python test_runner.py [--verbose] [--all]
  2. Standalone PySide6 GUI Dialog: python test_runner.py --gui
  3. Integrated inside RadioTVSegmenter: Help -> Run Diagnostic Test Bench...
  4. Bundled Windows executable: RadioTVSegmenter.exe --run-diagnostics
"""

from __future__ import annotations

import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Headless PySide6 Fallback Engine (Centralized in qt_compat.py)
# ---------------------------------------------------------------------------

_ROOT_DIR = str(Path(__file__).resolve().parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from qt_compat import _ensure_pyside6_fallback

_HAS_REAL_PYSIDE6 = bool(_ensure_pyside6_fallback())

# External third-party desktop packages that are expected in Antigravity / local desktop
# builds, but absent in headless cloud containers (AI Studio). Missing internal project
# imports are NEVER in this set and still fail loudly everywhere.
DESKTOP_ONLY_THIRD_PARTY_MODULES = frozenset(
    {
        "PySide6",
        "requests",
        "numpy",
        "torch",
        "torchaudio",
        "ctranslate2",
        "onnxruntime",
        "sherpa_onnx",
        "wespeakerruntime",
        "faster_whisper",
        "docx",
        "reportlab",
        "mutagen",
        "PIL",
        "scipy",
        "librosa",
        "yt_dlp",
    }
)


class DesktopRuntimeRequired(RuntimeError):
    """Raised by desktop-only integration tests when run without real PySide6/FFmpeg."""


def _maybe_skip_missing_desktop_dep(item: Any, exc: BaseException) -> bool:
    """Convert missing third-party desktop deps into clean SKIP in headless sandboxes only."""
    if isinstance(exc, DesktopRuntimeRequired):
        item.status = "SKIP"
        item.message = f"Desktop-only test skipped ({exc}; run in Antigravity/local desktop)"
        return True
    if not _HAS_REAL_PYSIDE6 and isinstance(exc, ModuleNotFoundError):
        top_pkg = (getattr(exc, "name", "") or "").split(".")[0]
        if top_pkg in DESKTOP_ONLY_THIRD_PARTY_MODULES:
            item.status = "SKIP"
            item.message = (
                f"Desktop-only test skipped in headless sandbox "
                f"(requires '{top_pkg}'; run in Antigravity/local desktop)"
            )
            return True
    return False


from diagnostic_helpers import (
    generate_synthetic_wav,
    DiagnosticItem,
    _resolve_export_subtitles_module,
    _resolve_export_daw_module,
)
from diagnostic_core_tests import DiagnosticCoreTestsMixin
from diagnostic_export_tests import DiagnosticExportTestsMixin
from diagnostic_batch_tests import DiagnosticBatchTestsMixin
from diagnostic_cloud_and_system_tests import DiagnosticCloudAndSystemTestsMixin
from diagnostic_loudness_tests import DiagnosticLoudnessTestsMixin
from diagnostic_editor_tests import DiagnosticEditorTestsMixin
from diagnostic_speaker_cleanup_tests import DiagnosticSpeakerCleanupTestsMixin
from diagnostic_wordpress_tests import DiagnosticWordPressTestsMixin
from diagnostics.youtube_import_cache_tests import DiagnosticYouTubeImportCacheTestsMixin
from diagnostics.assembly_model_clipboard_tests import DiagnosticAssemblyModelClipboardTestsMixin
from diagnostics.story_builder_ergonomics_tests import DiagnosticStoryBuilderErgonomicsTestsMixin
from diagnostics.audit_coverage_tests import DiagnosticAuditCoverageTestsMixin
from diagnostics.desktop_runtime_tests import DiagnosticDesktopRuntimeTestsMixin
from diagnostics.reaper_sync_tests import DiagnosticReaperSyncTestsMixin
from diagnostics.show_profiles_tests import DiagnosticShowProfilesTestsMixin


# ---------------------------------------------------------------------------
# Core Diagnostic Test Bench Engine
# ---------------------------------------------------------------------------

class DiagnosticEngine(
    DiagnosticCoreTestsMixin,
    DiagnosticExportTestsMixin,
    DiagnosticBatchTestsMixin,
    DiagnosticCloudAndSystemTestsMixin,
    DiagnosticLoudnessTestsMixin,
    DiagnosticEditorTestsMixin,
    DiagnosticSpeakerCleanupTestsMixin,
    DiagnosticWordPressTestsMixin,
    DiagnosticYouTubeImportCacheTestsMixin,
    DiagnosticAssemblyModelClipboardTestsMixin,
    DiagnosticStoryBuilderErgonomicsTestsMixin,
    DiagnosticAuditCoverageTestsMixin,
    DiagnosticDesktopRuntimeTestsMixin,
    DiagnosticReaperSyncTestsMixin,
    DiagnosticShowProfilesTestsMixin,
):
    """Executes tests across Core File Formats, Subtitle Generators, AI Runtimes,
    and Download Pipelines with optional progress reporting.
    """

    CATEGORIES = [
        "Core Logic & File I/O",
        "Subtitles & Export Formats",
        "AI Runtimes & Inference Stack",
        "Model Download & Provisioning",
        "Story & Boundary Detection",
        "Audio Diarization & VAD",
        "Translation & Bilingual Engine",
        "Transcript & Speaker Management",
        "Export & Packaging Engines",
        "Timeline & Audio Performance",
        "Plugin Architecture & Sandboxing",
    ]

    MUSIC_TOKEN_RE = re.compile(
        r"^([♪♫♬\s]+|\[(?:music|applause|laughter|cheering|sound|singing|theme)\]|\((?:music|applause|laughter|singing)\))$",
        re.IGNORECASE
    )

    def __init__(
        self,
        on_update_callback: Optional[Callable[[DiagnosticItem], None]] = None,
        include_dev_tests: Optional[bool] = None,
    ):
        self.on_update = on_update_callback
        if include_dev_tests is None:
            is_frozen = getattr(sys, "frozen", False)
            has_dev_flag = (
                os.environ.get("RTVS_DEV_MODE") == "1"
                or "--developer-mode" in sys.argv
                or "--dev" in sys.argv
                or "--all" in sys.argv
            )
            self.include_dev_tests = (not is_frozen) or has_dev_flag
        else:
            self.include_dev_tests = include_dev_tests

        self.items: List[DiagnosticItem] = []
        self._init_item_registry()
        if not self.include_dev_tests:
            self.items = [it for it in self.items if not it.dev_only]

    def _init_item_registry(self):
        self.items = [
            # 1. Core Logic & File I/O
            DiagnosticItem(
                "Time Parsing & Formatting",
                "Core Logic & File I/O",
                "Verifies timestamp formatting and parsing across edge cases (zero, minutes, hours, and fractional seconds)",
            ),
            DiagnosticItem(
                "Project Serialization Round-Trip",
                "Core Logic & File I/O",
                "Tests saving and reloading .rtvs project files while preserving word timestamps and story metadata",
            ),
            DiagnosticItem(
                "Waveform Peak Cache Generator",
                "Core Logic & File I/O",
                "Generates a waveform peak cache (.peaks) from sample audio and verifies its file header",
            ),
            DiagnosticItem(
                "Background Process Tracking and Cleanup",
                "Core Logic & File I/O",
                "Verifies safe tracking and cleanup of active background helper processes",
            ),

            # 2. Subtitles & Export Formats
            DiagnosticItem(
                "SubRip (.srt) Timestamp Formatting",
                "Subtitles & Export Formats",
                "Verifies .srt subtitle millisecond rounding and cue sequence ordering",
            ),
            DiagnosticItem(
                "WebVTT (.vtt) Formatting",
                "Subtitles & Export Formats",
                "Verifies .vtt subtitle header markers and cue timestamp formatting",
            ),
            DiagnosticItem(
                "Red Book CUE Sheet Generation",
                "Subtitles & Export Formats",
                "Verifies audio CD CUE sheet frame calculations and track index formatting",
            ),
            DiagnosticItem(
                "YouTube Chapter Markers",
                "Subtitles & Export Formats",
                "Verifies YouTube chapter list 00:00 start enforcement and timestamp alignment",
            ),
            DiagnosticItem(
                "Cockos REAPER Project (.rpp) Generator",
                "Subtitles & Export Formats",
                "Verifies REAPER .rpp project tracks, clip bounds, fades, and region markers",
            ),
            DiagnosticItem(
                "Magix Samplitude EDL (v1.5) Export",
                "Subtitles & Export Formats",
                "Verifies Samplitude EDL header structure, timecodes, and track entries",
            ),

            # 3. AI Runtimes & Inference Stack
            DiagnosticItem(
                "PyTorch & Torch Native Extensions",
                "AI Runtimes & Inference Stack",
                "Checks PyTorch version, _C C-extension loadability, and TorchScript runtime availability",
            ),
            DiagnosticItem(
                "CTranslate2 Acceleration Engine",
                "AI Runtimes & Inference Stack",
                "Verifies CTranslate2 library presence and CPU/GPU compute types",
            ),
            DiagnosticItem(
                "Sherpa-ONNX & ONNX Runtime Engine",
                "AI Runtimes & Inference Stack",
                "Validates ONNX Runtime and Sherpa-ONNX execution providers",
            ),
            DiagnosticItem(
                "GPU Acceleration & Device Detection",
                "AI Runtimes & Inference Stack",
                "Detects available GPU acceleration devices (NVIDIA CUDA) or CPU fallback on current host",
            ),

            # 4. Model Download & Provisioning
            DiagnosticItem(
                "Hugging Face & CDN Connectivity",
                "Model Download & Provisioning",
                "Verifies network connectivity to Hugging Face, GitHub CDN, and download mirror endpoints",
            ),
            DiagnosticItem(
                "Model Directory Storage & Permissions",
                "Model Download & Provisioning",
                "Validates read/write/delete permissions across default and custom model storage directories",
            ),
            DiagnosticItem(
                "Safe Archive Extraction Sandbox",
                "Model Download & Provisioning",
                "Tests zip/tar extraction safety against malicious path-traversal slips and corrupted archives",
            ),

            # 5. Story & Boundary Detection
            DiagnosticItem(
                "Story Boundary Detection Pipeline",
                "Story & Boundary Detection",
                "Tests vocal and acoustic energy boundary detector against synthetic segmented speech",
            ),
            DiagnosticItem(
                "Music vs. Voice Mode Filtering",
                "Story & Boundary Detection",
                "Verifies filtering of non-speech audio cues such as music, applause, and laughter",
            ),

            # 6. Audio Diarization & VAD
            DiagnosticItem(
                "Silero Neural VAD Initialization",
                "Audio Diarization & VAD",
                "Checks Silero voice activity detection availability and speech timestamp detection",
            ),
            DiagnosticItem(
                "WeSpeaker Diarization Architecture",
                "Audio Diarization & VAD",
                "Verifies the WeSpeaker speaker-identification engine and clustering components",
            ),
            DiagnosticItem(
                "Translation Plugin Architecture Invariants",
                "Audio Diarization & VAD",
                "Verifies that translation modules remain isolated inside the translation plugin package",
                dev_only=True,
            ),
            DiagnosticItem(
                "Speaker Reassignment Contiguous Turn Logic",
                "Transcript & Speaker Management",
                "Verifies that reassigning a speaker label applies across all contiguous turn segments until the next speaker change",
            ),
            DiagnosticItem(
                "DAW Timeline Interchange and Gap Handling",
                "Export & Packaging Engines",
                "Validates multi-format DAW timeline clip generation, gap detection, split and muted unselected audio modes across REAPER, Samplitude EDL, Audacity, Audition XML, and CSV",
            ),
            DiagnosticItem(
                "WordPress Export Scope Post Builder",
                "Subtitles & Export Formats",
                "Validates WordPress export post items rebuilding across selected stories, all stories, full episode, and full episode + all stories scope modes",
            ),
            DiagnosticItem(
                "WordPress Export Content & Transcript Formatter",
                "Subtitles & Export Formats",
                "Validates WordPress upload post content generation, dict transcript extraction, range filtering, Spanish translation integration, and robust media guid resolution",
            ),
            DiagnosticItem(
                "WordPress YouTube Video Embed",
                "Subtitles & Export Formats",
                "Validates YouTube video URL parsing across all variants, responsive Gutenberg HTML iframe block creation, video project defaults, and top/bottom placement",
            ),
            DiagnosticItem(
                "Multi-Format Line Break & Paragraph Parity",
                "Subtitles & Export Formats",
                "Validates line break frequency and paragraph structure consistency between in-app transcript view and export formats (WordPress, DOCX, TXT, Subtitles)",
            ),
            DiagnosticItem(
                "WordPress Multi-Story Upload & UI Pluralization",
                "Subtitles & Export Formats",
                "Validates multi-story export upload execution loop and dynamic export button label pluralization ('Export to WordPress Draft' vs 'Export to WordPress Drafts...')",
            ),
            DiagnosticItem(
                "Gutenberg HTML Structural Hygiene Audit",
                "Subtitles & Export Formats",
                "Validates balanced <!-- wp:paragraph --> and <!-- wp:audio --> comment blocks, escaping, and no double-nested paragraph tags",
            ),
            DiagnosticItem(
                "Export Scope Delta & Gap Integrity Audit",
                "Export & Packaging Engines",
                "Validates transcript slice extraction and speaker block grouping across unselected timeline gaps and multi-story boundaries",
            ),
            DiagnosticItem(
                "Export Plugin Compatibility",
                "Plugin Architecture & Sandboxing",
                "Verifies that installed export plugins expose valid names, formats, and export handlers",
            ),
            DiagnosticItem(
                "Multi-Story Media Payload Disambiguation Test",
                "Subtitles & Export Formats",
                "Verifies unique audio and video filenames across multi-story uploads so media files do not overwrite each other",
            ),
            DiagnosticItem(
                "WordPress Audio Inclusion Toggle & Error Resilience",
                "Subtitles & Export Formats",
                "Verifies text-only WordPress exports, optional audio player embedding, and error recovery across multi-story uploads",
            ),
            DiagnosticItem(
                "Multi-Scope Story and Full Episode Export Pipeline",
                "Export & Packaging Engines",
                "Verifies end-to-end Full Episode, Selected Stories, and All Stories exports in TXT, DOCX, and PDF formats",
            ),
            DiagnosticItem(
                "Audio Export Non-Blocking and Cancellation Pipeline",
                "Export & Packaging Engines",
                "Verifies responsive background audio export, process tracking, and clean cancellation",
            ),
            DiagnosticItem(
                "Dialog Window Sizing and Maximize Controls",
                "UI & Application Lifecycle",
                "Verifies resizable and maximizable window controls across Batch Processing, Export, ID3 Tag Editor, Preferences, and Project dialogs",
            ),
            DiagnosticItem(
                "Batch Unified Transcripts Directory Export",
                "Export & Packaging Engines",
                "Verifies batch transcript folder organization, project session isolation, and skip-existing checks",
            ),
            DiagnosticItem(
                "Batch Drag and Drop Ingestion and Event Handling",
                "UI & Application Lifecycle",
                "Verifies dragging and dropping audio/video files and folders into Batch Processing with duplicate filtering",
            ),
            DiagnosticItem(
                "Unified Export Destinations and YouTube Auth Integrity",
                "Export & Packaging Engines",
                "Verifies YouTube manual export packaging, export destination error handling, and clean WordPress panel separation",
            ),
            DiagnosticItem(
                "PDF Transcript Export and Bold Speaker Labels",
                "Export & Packaging Engines",
                "Verifies PDF transcript export with bold speaker labels, timestamps, comments, highlights, and line wrapping",
            ),
            DiagnosticItem(
                "Fade Curve Tables and Auditioning State",
                "Timeline & Audio Performance",
                "Verifies audio fade curves, smooth transitions, and dialog cancel rollback behavior",
            ),
            DiagnosticItem(
                "Translation Language Routing and Priority",
                "Translation & Bilingual Engine",
                "Verifies source language detection and automatic selection of the active translation track",
            ),
            DiagnosticItem(
                "Symmetrical Translation Editing State Test",
                "Translation & Bilingual Engine",
                "Verifies editing translated lines updates project state and flags outdated translations after source edits",
            ),
            DiagnosticItem(
                "Interactive Change Speaker Dialogue Flow Test",
                "Transcript & Speaker Management",
                "Verifies speaker rename options (all occurrences, single turn, following turns, and cancel)",
            ),
            DiagnosticItem(
                "Story Boundary Validation & Overlap Test",
                "Story & Boundary Detection",
                "Verifies non-overlapping story boundaries, duration limits, and fade curve saving",
            ),
            DiagnosticItem(
                "Audio / Subtitle Sync Drift Test",
                "Subtitles & Export Formats",
                "Verifies millisecond timestamp accuracy across SRT, WebVTT, YouTube chapters, and CUE sheets",
            ),
            DiagnosticItem(
                "Interactive Transcript Editing and Split/Join",
                "Transcript & Speaker Management",
                "Verifies splitting and merging transcript paragraphs while keeping word timings and speaker assignments aligned",
            ),
            DiagnosticItem(
                "Speaker Manager Sample Preview",
                "Transcript & Speaker Management",
                "Verifies representative voice clip selection, inline audio preview playback, and safe dialog closing in the Speaker Manager",
            ),
            DiagnosticItem(
                "DAW Project Export Structure",
                "Export & Packaging Engines",
                "Verifies well-formed project files for REAPER (.rpp), Samplitude (.edl), and Audition / Final Cut Pro XML",
            ),
            DiagnosticItem(
                "Plugin System and Safety Checks",
                "Plugin Architecture & Sandboxing",
                "Verifies plugin manifest validation, safe lifecycle hooks, and export destination registration",
            ),
            DiagnosticItem(
                "Project File Integrity & Portable Path Resolution",
                "Core Logic & File I/O",
                "Verifies graceful handling of damaged project files and portable relative/absolute media path lookup",
            ),
            DiagnosticItem(
                "Acoustic Voice Profile Matcher",
                "Audio Diarization & VAD",
                "Verifies saved voice profile storage, similarity matching, confidence thresholds, and speaker matching accuracy",
            ),
            DiagnosticItem(
                "Automatic Update Installer",
                "Core Logic & File I/O",
                "Verifies Windows update installer handoff, app exit waiting, permission elevation fallback, and update logging",
            ),
            DiagnosticItem(
                "Temporary Cache Management and Storage Inspection",
                "Project & Filesystem Lifecycle",
                "Verifies temporary cache size calculation, file inspection, and safe cache cleanup",
            ),
            DiagnosticItem(
                "YouTube Upload Package & Metadata Export",
                "Subtitles & Export Formats",
                "Verifies YouTube export packaging (MP4 video, thumbnail, .srt captions, and description with chapters and speakers)",
            ),
            DiagnosticItem(
                "Packaged App Multiprocessing Startup",
                "Core Logic & File I/O",
                "Verifies background worker process startup in packaged desktop builds",
            ),
            DiagnosticItem(
                "AI Worker Subprocess Execution and IPC Handshake",
                "AI Runtimes & Inference Stack",
                "Launches the local AI worker process to verify execution permissions, library loading, and communication",
            ),
            DiagnosticItem(
                "AI Worker Multiprocessing Startup",
                "AI Runtimes & Inference Stack",
                "Verifies child process spawning and resource handling inside the AI worker runtime",
            ),
            DiagnosticItem(
                "Settings Backup and Restore Engine",
                "Core Logic & File I/O",
                "Verifies backing up and restoring preferences, shortcuts, glossary, and plugins with file integrity checks",
            ),
            DiagnosticItem(
                "UI Theme Palettes and Clipboard Rich Text Formatting",
                "Core Logic & File I/O",
                "Verifies light and dark UI color palettes and readable rich-text styling when copying transcripts",
            ),
            DiagnosticItem(
                "Windows CI Build and Packaging Optimization Invariants",
                "CI & Packaging",
                "Validates Inno Setup LZMA2 multi-threading and compression parameters, PyInstaller Stage 3 dedicated worker wheel omission and PySide6 exclusion, and CI curl download resilience",
                dev_only=True,
            ),
            DiagnosticItem(
                "Roadmap N-1 Sliding Window and Status Integrity",
                "Release Engineering & Documentation",
                "Validates roadmap.txt N-1 sliding window retention, social digest status indicator compliance ([x], [-], [ ]), and synchronization with prs_shared.py PROJECT_VERSION via roadmap_manager",
                dev_only=True,
            ),
            DiagnosticItem(
                "Source File Modularity and 1000-Line Budget Invariant",
                "Release Engineering & Documentation",
                "Scans production source modules against modularity thresholds (target <=800 lines, ceiling <=1,000 lines) using scripts/modular_audit.py AST analyzer",
                dev_only=True,
            ),
            DiagnosticItem(
                "Station Voice Profiles Store and Matching Engine",
                "Audio Diarization & VAD",
                "Verifies saving, matching, importing, and exporting recurring Station Voice profiles",
            ),
            DiagnosticItem(
                "Multi-Tier Mipmapped Waveform Peak Cache Serialization",
                "Timeline & Audio Performance",
                "Verifies multi-resolution waveform peak cache saving, loading, and automatic upgrade from older cache files",
            ),
            DiagnosticItem(
                "Speed-Listening Proofreading Rate and Context Controls",
                "Timeline & Audio Performance",
                "Verifies variable playback speeds (0.75x to 2.0x), pitch preservation, and proofreading pre-roll settings",
            ),
            DiagnosticItem(
                "Smart Hybrid Audio Loudness Probing",
                "Timeline & Audio Performance",
                "Verifies fast EBU R128 loudness and peak level analysis across sample audio",
            ),
            DiagnosticItem(
                "Two-Tier Hybrid Audio Loudness Normalization",
                "Timeline & Audio Performance",
                "Verifies automatic loudness normalization, peak limiting, and dynamic leveling",
            ),
            DiagnosticItem(
                "Audio Loudness Preferences and Manual Normalization Dialog",
                "Timeline & Audio Performance",
                "Verifies loudness preferences saving, broadcast/podcast target presets, and the manual normalization dialog",
            ),
            DiagnosticItem(
                "Find and Replace Project Synchronization and Undo",
                "Core Logic & File I/O",
                "Verifies Find & Replace updates transcript text, word timings, speaker names, and undo history consistently",
            ),
            DiagnosticItem(
                "In-App User Guides and Documentation Viewer",
                "Core Logic & File I/O",
                "Verifies built-in user guide loading, offline fallback guides, and documentation packaging",
            ),
            DiagnosticItem(
                "Story Highlighting, Smart Copy & Glossary Engine",
                "Transcript & Speaker Management",
                "Verifies story selection highlighting in the transcript, time-range accuracy, and smart clipboard copy",
            ),
            DiagnosticItem(
                "Story Duration Visibility & Header Aggregation",
                "Story & Boundary Detection",
                "Verifies duration formatting, sidebar story duration labels, and multi-selection total duration",
            ),
            DiagnosticItem(
                "REAPER DAW Companion and Universal Clipboard Pipeline",
                "Project & Export Formats",
                "Verifies REAPER clip cue generation, edit-preserving companion Lua scripts, clipboard formatting, and one-click script installation",
            ),
            DiagnosticItem(
                "Minimum Story Length Filtering and Preferences",
                "Story & Boundary Detection",
                "Verifies minimum story duration filtering, single-story fallback, and Story Detection preferences",
            ),
            DiagnosticItem(
                "Guest Name Proper-Noun Cleanup and Preserve Case",
                "Transcript & Speaker Management",
                "Verifies phonetic speaker-name cleanup, stopword protection, Preserve Case, Glossary sync, and grouped Undo",
            ),
            DiagnosticItem(
                "Station Voice Checkbox and Threshold Normalization",
                "Audio Diarization & VAD",
                "Verifies voice profile match threshold settings, Save to Station Voices checkboxes, and profile management",
            ),
            DiagnosticItem(
                "Offline Spellcheck and Metadata Terminology Alignment",
                "Transcript & Speaker Management",
                "Verifies offline spellcheck detection, Glossary and speaker allowlisting, case-preserving suggestions, and Add to Glossary sync",
            ),
            DiagnosticItem(
                "WordPress PublishPress Author Mapping and Update Semantics",
                "Export & Packaging Engines",
                "Verifies WordPress user and PublishPress guest author mapping, existing-post author loading, and post updates",
            ),
            DiagnosticItem(
                "Menu Bar Layout and Shortcuts",
                "Transcript & Speaker Management",
                "Verifies menu bar layout, theme menu state, keyboard shortcuts, and built-in shortcut help",
                dev_only=True,
            ),
            DiagnosticItem(
                "Sentence Boundaries and Long-Audio Recovery",
                "Transcript & Speaker Management",
                "Verifies English/Spanish abbreviation handling, long-audio speech recovery, speaker gap fallback, and WordPress paragraphing",
            ),
            DiagnosticItem(
                "YouTube Episode Import and yt-dlp Provisioning",
                "Plugin Architecture & Sandboxing",
                "Verifies YouTube URL validation, 1080p download presets, file verification, chapter import, error recovery, and WordPress embed pre-fill",
            ),
            DiagnosticItem(
                "Managed Remote Media Cache and Menu Shortcut Sync",
                "Core Logic & File I/O",
                "Verifies remote media cache safety, automatic cache cleanup, active-file protection, shortcuts, and user guide coverage",
            ),
            DiagnosticItem(
                "Speaker Detection Accuracy and Labeling",
                "Audio Diarization & VAD",
                "Verifies speaker embedding accuracy, short-segment handling, pause trimming, speaker smoothing, and 1-based speaker numbering",
            ),
            DiagnosticItem(
                "Story Builder Projects and Clipboard",
                "Core Logic & File I/O",
                "Verifies Story Builder project saving/loading, portable media paths, missing-media relinking, and smart clipboard paste",
            ),
            DiagnosticItem(
                "Story Builder Script Editor Ergonomics",
                "Transcript & Speaker Management",
                "Verifies Story Builder offline spellcheck, timing-preserving Find & Replace, Follow Playhead, and Font Size scaling",
            ),
            DiagnosticItem(
                "Export Accuracy, MP3 Tagging, and Packaging",
                "Export & Packaging Engines",
                "Verifies per-story DOCX comment isolation, story MP3 ID3 tags, clipped subtitles, DAW export safety, backup stability, and plugin safety",
            ),
            DiagnosticItem(
                "Bilingual EN/ES User Guides and UI Localization",
                "Core Logic & File I/O",
                "Verifies English/Spanish user guide coverage, offline Spanish guides, UI language switching, and independence from transcription defaults",
            ),
            DiagnosticItem(
                "Preferences Reset and Static Wiring Contracts",
                "Core Logic & File I/O",
                "Verifies QSettings key parity, worker/dialog constructor call signatures, and scoped Preferences factory-reset behavior",
                dev_only=True,
            ),
            DiagnosticItem(
                "AI Benchmark Engine and Hardware Estimation Models",
                "Timeline & Audio Performance",
                "Verifies BenchmarkEngine pure-Python benchmark kernels, composite scoring, and hardware processing time estimates",
            ),
            DiagnosticItem(
                "Worker Constructors and Dialog Launcher Contracts",
                "Core Logic & File I/O",
                "Verifies instantiation contracts across Story Builder, WordPress, YouTube, and plugin installer QThread workers plus dialog launchers",
                dev_only=True,
            ),
            DiagnosticItem(
                "Video Frame Capture (8-Bit and 10-Bit)",
                "Subtitles & Export Formats",
                "Verifies real FFmpeg 8-bit and 10-bit video frame extraction and background thumbnail capture workers",
            ),
            DiagnosticItem(
                "Background Worker Threads and Signals",
                "UI & Application Lifecycle",
                "Verifies live background worker thread execution and signal delivery for Story Builder, WordPress, and YouTube tasks",
            ),
            DiagnosticItem(
                "Desktop Dialogs and Playback Sync",
                "UI & Application Lifecycle",
                "Verifies desktop dialog rendering, waveform overview bar, and live transcript-to-timeline playback synchronization",
            ),
            DiagnosticItem(
                "REAPER Scoped Editorial Round-Trip Sync",
                "Subtitles & Export Formats",
                "Verifies bundled REAPER Lua round-trip scripts, scoped dialogue push/pull reconciliation, silence gaps, and divergence warnings",
            ),
            DiagnosticItem(
                "Unified Show Profiles and Sparse Defaults",
                "Export & Packaging Engines",
                "Verifies Show Profile CRUD, atomic persistence, sparse rotating-host defaults, WordPress resolution, and core/plugin decoupling",
            ),
        ]

    def run_all(self, stop_requested_fn: Optional[Callable[[], bool]] = None) -> List[DiagnosticItem]:
        """Executes all diagnostics sequentially, updating status and duration."""
        for item in self.items:
            if stop_requested_fn and stop_requested_fn():
                item.status = "SKIP"
                item.message = "Cancelled by user"
                if self.on_update:
                    self.on_update(item)
                continue

            item.status = "RUNNING"
            item.message = "Running diagnostic test..."
            if self.on_update:
                self.on_update(item)

            start_t = time.perf_counter()
            try:
                self._dispatch_test(item)
            except Exception as exc:
                if not _maybe_skip_missing_desktop_dep(item, exc):
                    item.status = "FAIL"
                    item.message = f"{type(exc).__name__}: {exc}"
                    item.details = str(exc)
            finally:
                item.duration_sec = time.perf_counter() - start_t
                if self.on_update:
                    self.on_update(item)

        return self.items

    _TEST_METHOD_ALIASES = {
        "_test_ui_theme_palettes_and_clipboard_rich_text_formatting": "_test_option_c_muted_silver_fog_light_theme_and_dark_mode_clipboard_formatting",
        "_test_story_highlighting_smart_copy_and_glossary_engine": "_test_story_transcript_highlighting_and_smart_copy",
        "_test_background_process_tracking_and_cleanup": "_test_process_lifecycle_and_subprocess_lock",
        "_test_dialog_window_sizing_and_maximize_controls": "_test_modal_dialog_maximizable_import_integrity",
        "_test_translation_language_routing_and_priority": "_test_translation_routing_and_key_priority_unit_test",
        "_test_interactive_transcript_editing_and_split_join": "_test_interactive_transcript_editing_and_split_join_unit_tests",
        "_test_speaker_manager_sample_preview": "_test_quick_sample_audio_preview_and_speaker_manager_dialog_invariants",
        "_test_daw_project_export_structure": "_test_exporter_structure_invariant_tests",
        "_test_export_plugin_compatibility": "_test_export_destination_interface_contract_verification",
        "_test_plugin_system_and_safety_checks": "_test_plugin_interface_sandbox_testing",
        "_test_automatic_update_installer": "_test_windows_detached_update_helper_architecture",
        "_test_packaged_app_multiprocessing_startup": "_test_multiprocessing_freeze_support_and_spawn_intercept",
        "_test_ai_worker_multiprocessing_startup": "_test_frozen_subprocess_multiprocessing_spawn_protocol",
        "_test_menu_bar_layout_and_shortcuts": "_test_menu_bar_deduplication_and_escaping_integrity",
        "_test_sentence_boundaries_and_long_audio_recovery": "_test_abbreviation_sentence_boundaries_and_parakeet_rescue",
        "_test_speaker_detection_accuracy_and_labeling": "_test_diarization_zero_padding_vad_trimming_and_speaker_labels",
        "_test_story_builder_projects_and_clipboard": "_test_story_builder_model_dual_format_clipboard_and_rtvs_serialization",
        "_test_export_accuracy_mp3_tagging_and_packaging": "_test_export_accuracy_id3_utf_16_and_packaging_hygiene",
        "_test_video_frame_capture_8_bit_and_10_bit": "_test_real_ffmpeg_video_frame_capture_8bit_and_10bit",
        "_test_background_worker_threads_and_signals": "_test_real_qthread_worker_lifecycle_and_signals",
        "_test_desktop_dialogs_and_playback_sync": "_test_real_pyside6_dialogs_and_playback_sync_smoke",
        "_test_gpu_acceleration_and_device_detection": "_test_directml_and_gpu_device_enumeration",
        "_test_settings_backup_and_restore_engine": "_test_comprehensive_local_and_cloud_backup_and_restore_engine",
        "_test_youtube_upload_package_and_metadata_export": "_test_youtube_data_api_and_direct_video_upload_engine",
    }

    def _normalize_name(self, name: str) -> str:
        s = name.lower()
        s = s.replace("&", "and")
        for ch in [",", " ", "(", ")", ".", "-", "/"]:
            s = s.replace(ch, "_")
        while "__" in s:
            s = s.replace("__", "_")
        return s.strip("_")

    def resolve_test_method_name(self, item_or_name: Any) -> str:
        """Resolve a DiagnosticItem or test name to its `_test_*` handler name."""
        raw_name = item_or_name.name if hasattr(item_or_name, "name") else str(item_or_name)
        clean_name = self._normalize_name(raw_name)
        method_name = f"_test_{clean_name}"
        return self._TEST_METHOD_ALIASES.get(method_name, method_name)

    def _dispatch_test(self, item: DiagnosticItem):
        clean_name = self._normalize_name(item.name)
        method_name = f"_test_{clean_name}"
        target_name = self.resolve_test_method_name(item)
        handler = getattr(self, target_name, None)
        if handler:
            handler(item)
        else:
            item.status = "SKIP"
            item.message = f"Test handler '{method_name}' not implemented"

    # --- Test Implementations ---

def generate_diagnostic_report(engine: DiagnosticEngine) -> str:
    """Compiles a complete system, runtime, and diagnostic test report with root-cause analysis."""
    import platform
    import multiprocessing

    now = time.strftime('%Y-%m-%d %H:%M:%S')
    lines = [
        "=" * 78,
        "RADIO & TV STORY SEGMENTER — SYSTEM & PIPELINE DIAGNOSTIC REPORT",
        "=" * 78,
        f"Generated:           {now}",
        f"Operating System:    {platform.system()} {platform.release()} ({platform.version()})",
        f"Platform Machine:    {platform.machine()} ({'Apple Silicon arm64' if platform.machine() == 'arm64' and platform.system() == 'Darwin' else 'Intel/AMD x86_64' if 'x86' in platform.machine() or 'amd64' in platform.machine().lower() else platform.machine()})",
        f"Python Version:      {platform.python_version()} ({platform.python_implementation()})",
        f"Executable Path:     {sys.executable}",
        f"PyInstaller Frozen:  {getattr(sys, 'frozen', False)}",
        f"Multiprocessing:     {multiprocessing.get_start_method(allow_none=True) or 'default'} (spawn mode on macOS/Windows)",
    ]

    models_dir = os.environ.get("PRS_MODELS_DIR", "")
    hf_home = os.environ.get("HF_HOME", "")
    lines.append(f"Models Directory:    {models_dir or 'Default Application Support / AppData'}")
    lines.append(f"HuggingFace Cache:   {hf_home or 'Default (~/.cache/huggingface)'}")

    try:
        worker_exe, worker_args = engine._resolve_worker_cmd()
        lines.append(f"Resolved AI Worker:  {worker_exe} {' '.join(worker_args)}".strip())
    except Exception as exc:
        lines.append(f"Resolved AI Worker:  [Resolution Error: {exc}]")

    lines.append("")
    lines.append("-" * 78)
    lines.append("DIAGNOSTIC TEST RESULTS")
    lines.append("-" * 78)

    passed = [it for it in engine.items if it.status == "PASS"]
    failed = [it for it in engine.items if it.status == "FAIL"]
    warnings = [it for it in engine.items if it.status == "WARNING"]
    skipped = [it for it in engine.items if it.status == "SKIP"]

    lines.append(f"Summary: {len(passed)} Passed, {len(failed)} Failed, {len(warnings)} Warnings, {len(skipped)} Skipped (Total: {len(engine.items)})")
    lines.append("")

    for it in engine.items:
        badge = f"[{it.status}]"
        lines.append(f"{badge:<10} {it.category} > {it.name}")
        lines.append(f"           Duration: {it.duration_sec:.3f}s")
        lines.append(f"           Message:  {it.message or it.description}")
        if it.details and it.details.strip() and it.details.strip() != (it.message or "").strip():
            for detail_line in it.details.strip().splitlines()[:10]:
                lines.append(f"           | {detail_line}")
        lines.append("")

    lines.append("-" * 78)
    lines.append("ACTIONABLE TROUBLESHOOTING & RECOMMENDATIONS")
    lines.append("-" * 78)

    if not failed and not warnings:
        lines.append("✓ All core file formats, AI runtime frameworks, out-of-process worker spawns,")
        lines.append("  and export engines are fully operational. No issues detected.")
    else:
        for it in failed + warnings:
            lines.append(f"• [{it.status}] {it.name}:")
            lines.append(f"  Issue: {it.message}")
            if "Multiprocessing" in it.name or "Spawn" in it.name:
                lines.append("  Root Cause: Python multiprocessing on macOS/POSIX spawned a child process via -c.")
                lines.append("  Solution: Ensure freeze_support() and -c handling are active at top of entry points.")
            elif "Worker Subprocess" in it.name or "IPC" in it.name:
                lines.append("  Root Cause: Background AI worker executable failed to launch or communicate.")
                lines.append("  Solution: Check file execution permissions (chmod +x prs_worker on macOS),")
                lines.append("            verify required shared dynamic libraries, or inspect captured stderr above.")
            elif "Model" in it.name or "Storage" in it.name:
                lines.append("  Root Cause: AI model storage directory permissions or disk space issue.")
                lines.append("  Solution: Check write permissions on the models folder in Settings > Preferences.")
            else:
                lines.append("  Troubleshooting: Review detailed traceback and logs above.")
            lines.append("")

    lines.append("=" * 78)
    return "\n".join(lines)






# ---------------------------------------------------------------------------
# Standalone PySide6 Graphical Test Bench Dialog
# ---------------------------------------------------------------------------

from diagnostic_dialog import create_diagnostic_dialog


# ---------------------------------------------------------------------------
# CLI Test Runner Entrypoint
# ---------------------------------------------------------------------------

def run_cli_diagnostics(
    verbose: bool = True,
    quiet: bool = False,
    include_dev_tests: Optional[bool] = None,
    filter_expr: str = "",
    changed_only: bool = False,
) -> int:
    """Executes the diagnostic engine in headless console mode with human-readable or quiet output."""
    engine = DiagnosticEngine(include_dev_tests=include_dev_tests)
    if filter_expr or changed_only:
        from diagnostic_selector import select_diagnostic_items
        engine.items = select_diagnostic_items(engine, engine.items, filter_expr=filter_expr, changed_only=changed_only)
    total_tests = len(engine.items)
    passed_count = 0
    failed_count = 0
    warn_count = 0
    skipped_count = 0
    failed_items = []

    if not quiet:
        print("=" * 65)
        print(" Radio & TV Story Segmenter — System Diagnostic Test Bench")
        print("=" * 65)

    suite_start = time.perf_counter()
    for i, item in enumerate(engine.items, 1):
        start_t = time.perf_counter()
        try:
            engine._dispatch_test(item)
        except Exception as e:
            if not _maybe_skip_missing_desktop_dep(item, e):
                item.status = "FAIL"
                item.message = str(e)
        finally:
            item.duration_sec = time.perf_counter() - start_t

        badge = f"[{item.status}]"
        if item.status == "PASS":
            passed_count += 1
        elif item.status == "FAIL":
            failed_count += 1
            failed_items.append((i, item))
        elif item.status == "WARNING":
            warn_count += 1
        elif item.status == "SKIP":
            skipped_count += 1

        if not quiet:
            print(f"{i:02d}/{total_tests:02d} {badge:<9} {item.name:<38} ({item.duration_sec:.2f}s)")
            if verbose and item.message:
                print(f"       -> {item.message}")

    total_duration = time.perf_counter() - suite_start

    skip_note = f", {skipped_count} desktop-only skipped" if skipped_count else ""
    if quiet:
        if failed_count == 0:
            print(f"[PASS] {passed_count}/{total_tests} diagnostic tests passed in {total_duration:.2f}s ({warn_count} warnings{skip_note}).")
        else:
            print("=" * 65)
            print(f"[FAIL] Diagnostic Test Failures ({failed_count}/{total_tests} failed in {total_duration:.2f}s):")
            print("=" * 65)
            for i, item in failed_items:
                print(f"{i:02d}/{total_tests:02d} [{item.status}] {item.name} ({item.duration_sec:.2f}s)")
                if item.message:
                    print(f"       -> {item.message}")
            print("=" * 65)
    else:
        print("=" * 65)
        print(f"Diagnostic Summary: {passed_count} Passed, {failed_count} Failed, {warn_count} Warnings, {skipped_count} Skipped in {total_duration:.2f}s.")
        print("=" * 65)

    if "--report" in sys.argv or "-r" in sys.argv or failed_count > 0:
        print("\n" + generate_diagnostic_report(engine) + "\n")

    return 1 if failed_count > 0 else 0


def main():
    if "--gui" not in sys.argv:
        os.environ["RTVS_TEST_MODE"] = "1"
    if "--stream-json" in sys.argv:
        from diagnostic_dialog import run_stream_json_diagnostics
        inc_dev = True if "--include-dev-tests" in sys.argv else (False if "--no-dev-tests" in sys.argv else None)
        return run_stream_json_diagnostics(include_dev_tests=inc_dev)
    if "--gui" in sys.argv:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication(sys.argv)
        dlg = create_diagnostic_dialog()
        dlg.exec()
        return 0
    else:
        quiet = "--quiet" in sys.argv or "-q" in sys.argv
        verbose = "-v" in sys.argv or "--verbose" in sys.argv or not quiet
        run_all = "--all" in sys.argv
        changed_only = "--changed" in sys.argv or "--smart" in sys.argv
        filter_expr = ""
        for idx, arg in enumerate(sys.argv[1:], 1):
            if arg in ("--filter", "-k") and idx < len(sys.argv) - 1:
                filter_expr = sys.argv[idx + 1]
            elif arg.startswith("--filter="):
                filter_expr = arg.split("=", 1)[1]

        # 3-Tier Hierarchy Smart Default:
        # If neither --filter nor -k is passed, and --all is not passed,
        # and --changed is not explicitly passed:
        # Default to change-aware diagnostics (Tier 2) whenever there are modified git files.
        if not run_all and not filter_expr and not changed_only:
            from diagnostic_selector import has_git_changes
            if has_git_changes():
                changed_only = True
                if not quiet:
                    print("[TEST] Smart-selected diagnostic tests matching modified files (use --all to run full suite).")

        return run_cli_diagnostics(
            verbose=verbose,
            quiet=quiet,
            filter_expr=filter_expr,
            changed_only=changed_only,
        )


if __name__ == "__main__":
    code = main()
    if "PySide6.QtWidgets" in sys.modules:
        try:
            from PySide6.QtCore import QEvent
            from PySide6.QtWidgets import QApplication
            _app = QApplication.instance()
            if _app is not None:
                for _w in list(_app.topLevelWidgets()):
                    try:
                        _w.close()
                        _w.deleteLater()
                    except Exception:
                        pass
                _app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                _app.processEvents()
        except Exception:
            pass
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
