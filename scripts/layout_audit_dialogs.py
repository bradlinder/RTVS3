#!/usr/bin/env python3
"""Dialog Probe Registry & Live Offscreen Qt Probe Runner for Layout Audits.

Keeps dialog probe definitions, opening-size geometry assertions, and multi-page
tab/category iteration in a normal, importable Python module so both headless
unit tests (without PySide6) and live offscreen Qt sweeps share the exact same
specifications and evaluation logic.
"""
from __future__ import annotations

import ast
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


class DialogProbeSpec(NamedTuple):
    """Metadata describing a dialog probed during live layout audits."""

    label: str
    module: str
    symbol: str
    is_plugin: bool = False
    multi_page: str = ""  # "", "preferences", "unified_export", "tabs"


# Canonical registry of all ~39 core, Story Builder, and plugin dialogs.
# Every module & symbol is statically verified by verify_dialog_probe_registry().
DIALOG_PROBE_SPECS: Tuple[DialogProbeSpec, ...] = (
    # --- Multi-Page Core Dialogs ---
    DialogProbeSpec("PreferencesDialog", "preferences_dialog", "PreferencesDialogMixin.open_preferences_dialog", False, "preferences"),
    DialogProbeSpec("UnifiedExportDialog", "export.dialog", "UnifiedExportDialog", False, "unified_export"),
    # --- Core & Feature Dialogs ---
    DialogProbeSpec("ID3TagEditorDialog", "id3_editor", "ID3TagEditorDialog", False, "tabs"),
    DialogProbeSpec("ModelCleanupDialog", "model_cleanup_dialog", "ModelCleanupDialog"),
    DialogProbeSpec("UserGuideDialog", "user_guide_dialog", "UserGuideDialog"),
    DialogProbeSpec("SendToReaperDialog", "reaper_send_dialog", "SendToReaperDialog"),
    DialogProbeSpec("ReorderExportDestinationsDialog", "export.reorder_dialog", "ReorderExportDestinationsDialog"),
    DialogProbeSpec("AudioLoudnessNormalizationDialog", "dialogs", "AudioLoudnessNormalizationDialog"),
    DialogProbeSpec("BackupRestoreDialog", "backup_manager", "BackupRestoreDialog"),
    DialogProbeSpec("BatchProcessingDialog", "batch_dialog", "BatchProcessingDialog"),
    DialogProbeSpec("BenchmarkDialog", "benchmark_dialog", "BenchmarkDialog"),
    DialogProbeSpec("ClearCacheDialog", "cache_manager", "ClearCacheDialog"),
    DialogProbeSpec("CommentEditorDialog", "comment_widgets", "CommentEditorDialog"),
    DialogProbeSpec("GlossaryDialog", "glossary_dialog", "GlossaryDialog"),
    DialogProbeSpec("RestoreSelectedSettingsDialog", "preferences_reset", "RestoreSelectedSettingsDialog"),
    DialogProbeSpec("ProjectDataPurgeDialog", "project_data_purge_dialog", "ProjectDataPurgeDialog"),
    DialogProbeSpec("ExportDialog", "prs_shared", "ExportDialog"),
    DialogProbeSpec("ManageCachedMediaDialog", "remote_media_cache_dialog", "ManageCachedMediaDialog"),
    DialogProbeSpec("ChangeSpeakerDialog", "speaker_dialogs", "ChangeSpeakerDialog"),
    DialogProbeSpec("SpeakerManagerDialog", "speaker_dialogs", "SpeakerManagerDialog"),
    DialogProbeSpec("SpeakerNameCleanupDialog", "speaker_name_cleanup_dialog", "SpeakerNameCleanupDialog"),
    DialogProbeSpec("ManageVoiceProfilesDialog", "speaker_profiles_dialog", "ManageVoiceProfilesDialog"),
    DialogProbeSpec("DetectStoriesSettingsDialog", "story_detect_dialog", "DetectStoriesSettingsDialog"),
    DialogProbeSpec("StandaloneDetectStoriesDialog", "story_detect_dialog", "StandaloneDetectStoriesDialog"),
    DialogProbeSpec("StoryFadesDialog", "story_fades_dialog", "StoryFadesDialog"),
    DialogProbeSpec("StoryMetadataDialog", "story_metadata_dialog", "StoryMetadataDialog"),
    DialogProbeSpec("FindReplaceDialog", "transcript_editor_dialogs", "FindReplaceDialog"),
    DialogProbeSpec("CheckUpdateDialog", "updater_dialog", "CheckUpdateDialog"),
    DialogProbeSpec("VoiceProfileMatchDialog", "voice_profile_dialog", "VoiceProfileMatchDialog"),
    DialogProbeSpec("WordCountDialog", "word_count_dialog", "WordCountDialog"),
    DialogProbeSpec("ReaperReturnDialog", "reaper_return_dialog", "ReaperReturnDialog"),
    DialogProbeSpec("ReclaimWavSpaceDialog", "wav_space_reclaimer_dialog", "ReclaimWavSpaceDialog"),
    DialogProbeSpec("ShowProfileEditorDialog", "show_profile_dialog", "ShowProfileEditorDialog"),
    DialogProbeSpec("PluginManagerDialog", "plugins.manager_dialog", "PluginManagerDialog"),
    # --- Story Builder Dialogs ---
    DialogProbeSpec("StoryBuilderExportDialog", "assembly.export_dialog", "StoryBuilderExportDialog"),
    DialogProbeSpec("StoryBuilderSpeakerScopeDialog", "assembly.speaker_relabel", "StoryBuilderSpeakerScopeDialog"),
    DialogProbeSpec("SpeakerNamePickerDialog", "assembly.speaker_relabel", "SpeakerNamePickerDialog"),
    # --- Plugin Dialogs ---
    DialogProbeSpec("WordPressSettingsDialog", "plugins.wordpress.client", "WordPressSettingsDialog", True),
    DialogProbeSpec("WordPressPreFlightDialog", "plugins.wordpress.wp_preflight", "WordPressPreFlightDialog", True),
    DialogProbeSpec("WordPressPostMetadataDialog", "plugins.wordpress.export_destination", "WordPressPostMetadataDialog", True, "tabs"),
    DialogProbeSpec("YouTubeSettingsDialog", "plugins.youtube.plugin", "YouTubeSettingsDialog", True),
    DialogProbeSpec("YouTubeAssistedUploadGuideDialog", "plugins.youtube.guide_dialog", "YouTubeAssistedUploadGuideDialog", True),
    DialogProbeSpec("LoadYouTubeEpisodeDialog", "plugins.youtube.yt_import_dialog", "LoadYouTubeEpisodeDialog", True),
)

# Legitimate internal, live-network, lightbox, or facade-duplicate QDialogs
# intentionally omitted from offline DIALOG_PROBE_SPECS.
EXEMPT_INTERNAL_DIALOGS: Dict[Tuple[str, str], str] = {
    ("assembly.trim_dialog", "ClipTrimDialog"): "Requires an active Story Builder clip and audio buffer",
    ("plugins.github_dialog", "GitHubPluginsDialog"): "Fetches live GitHub release catalog over network",
    ("plugins.wordpress.episode_updater_ui", "LoadWordPressEpisodeDialog"): "Requires live WordPress REST API connection",
    ("plugins.wordpress.wp_publish_dialog", "WordPressPublishDialog"): "Live multi-step WordPress upload progress modal",
    ("plugins.wordpress.wp_thumb_ui", "FeaturedImageLightboxDialog"): "Full-size featured image lightbox overlay",
    ("preferences_reset_dialog", "RestoreSelectedSettingsDialog"): "Already probed via facade preferences_reset.RestoreSelectedSettingsDialog",
}

_DIALOG_SCAN_SKIP_DIRS = {
    ".git", ".archive", ".snapshots", "__pycache__", "build", "dist",
    "node_modules", "diagnostics", "scripts", "tests", ".venv", "venv", "installer",
}
_DIALOG_SCAN_SKIP_PREFIXES = (
    "test_", "diagnostic", "bump_", "sync", "preview_", "snapshot_", "build_", "roadmap_",
)


def _resolve_module_path(root_dir: Path, module_name: str) -> Optional[Path]:
    parts = module_name.split(".")
    py_file = root_dir.joinpath(*parts).with_suffix(".py")
    if py_file.is_file():
        return py_file
    pkg_init = root_dir.joinpath(*parts, "__init__.py")
    if pkg_init.is_file():
        return pkg_init
    return None


def _find_unregistered_dialogs(
    root_dir: Path,
    specs: Sequence[DialogProbeSpec],
    exempt: Dict[Tuple[str, str], str] = EXEMPT_INTERNAL_DIALOGS,
) -> List[Dict[str, Any]]:
    """Auto-discover production QDialog subclasses missing from DIALOG_PROBE_SPECS."""
    registered = {(spec.module, spec.symbol.split(".")[0]) for spec in specs}
    findings: List[Dict[str, Any]] = []
    for py_path in sorted(root_dir.rglob("*.py")):
        if any(part in _DIALOG_SCAN_SKIP_DIRS for part in py_path.parts):
            continue
        if py_path.name.startswith(_DIALOG_SCAN_SKIP_PREFIXES):
            continue
        rel_posix = py_path.relative_to(root_dir).as_posix()
        mod_name = py_path.relative_to(root_dir).with_suffix("").as_posix().replace("/", ".")
        if mod_name.endswith(".__init__"):
            mod_name = mod_name[: -len(".__init__")]
        try:
            tree = ast.parse(py_path.read_text(encoding="utf-8", errors="ignore"), filename=str(py_path))
        except SyntaxError:
            continue
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or node.name.startswith("_"):
                continue
            bases = [ast.unparse(b) for b in node.bases]
            if not any("QDialog" in b for b in bases):
                continue
            key = (mod_name, node.name)
            if key in registered or key in exempt:
                continue
            findings.append({
                "file": rel_posix,
                "line": getattr(node, "lineno", 1),
                "kind": "unregistered_dialog_spec",
                "severity": "P1",
                "detail": (
                    f"{mod_name}.{node.name} inherits QDialog but is not registered in "
                    "scripts/layout_audit_dialogs.py (add to DIALOG_PROBE_SPECS or EXEMPT_INTERNAL_DIALOGS)"
                ),
            })
    return findings


def verify_dialog_probe_registry(
    root_dir: Path = ROOT_DIR,
    specs: Sequence[DialogProbeSpec] = DIALOG_PROBE_SPECS,
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Statically verify every dialog spec resolves cleanly and no new QDialog was left unregistered."""
    findings: List[Dict[str, Any]] = []
    seen_labels: set[str] = set()
    ast_cache: Dict[Path, ast.AST] = {}

    for spec in specs:
        if spec.label in seen_labels:
            findings.append({
                "file": "scripts/layout_audit_dialogs.py",
                "line": 1,
                "kind": "duplicate_dialog_spec",
                "severity": "P1",
                "detail": f"Duplicate dialog probe label: {spec.label}",
            })
        seen_labels.add(spec.label)

        mod_path = _resolve_module_path(root_dir, spec.module)
        if mod_path is None:
            findings.append({
                "file": "scripts/layout_audit_dialogs.py",
                "line": 1,
                "kind": "missing_dialog_module",
                "severity": "P1",
                "detail": f"{spec.label}: module '{spec.module}' not found",
            })
            continue

        tree = ast_cache.get(mod_path)
        if tree is None:
            try:
                tree = ast.parse(mod_path.read_text(encoding="utf-8", errors="ignore"), filename=str(mod_path))
                ast_cache[mod_path] = tree
            except SyntaxError as exc:
                findings.append({
                    "file": mod_path.relative_to(root_dir).as_posix(),
                    "line": exc.lineno or 1,
                    "kind": "dialog_module_syntax_error",
                    "severity": "P0",
                    "detail": f"{spec.label}: SyntaxError in {spec.module}: {exc}",
                })
                continue

        sym_parts = spec.symbol.split(".")
        cls_name = sym_parts[0]
        method_name = sym_parts[1] if len(sym_parts) > 1 else None

        found_cls: Optional[ast.ClassDef] = None
        found_top = False
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == cls_name:
                found_cls = node
                found_top = True
                break
            if method_name is None and isinstance(node, ast.FunctionDef) and node.name == cls_name:
                found_top = True
                break

        if not found_top:
            findings.append({
                "file": mod_path.relative_to(root_dir).as_posix(),
                "line": 1,
                "kind": "missing_dialog_symbol",
                "severity": "P1",
                "detail": f"{spec.label}: symbol '{spec.symbol}' not found in '{spec.module}'",
            })
            continue

        if method_name and found_cls is not None:
            has_method = any(
                isinstance(child, ast.FunctionDef) and child.name == method_name
                for child in found_cls.body
            )
            if not has_method:
                findings.append({
                    "file": mod_path.relative_to(root_dir).as_posix(),
                    "line": getattr(found_cls, "lineno", 1),
                    "kind": "missing_dialog_method",
                    "severity": "P1",
                    "detail": f"{spec.label}: method '{method_name}' not found on '{cls_name}' in '{spec.module}'",
                })

    findings.extend(_find_unregistered_dialogs(root_dir, specs))

    if not findings:
        return True, f"All {len(specs)} dialog probe specs verified against source AST (0 unregistered QDialogs)", []
    return False, f"{len(findings)} dialog probe registry error(s)", findings


def evaluate_dialog_geometry_issues(
    label: str,
    viewport: str,
    *,
    init_size: Tuple[int, int],
    shown_size: Tuple[int, int],
    size_hint: Tuple[int, int],
    min_size_hint: Tuple[int, int],
    has_explicit_init_size: bool,
    has_scroll_area: bool,
    tall_threshold: int = 680,
    tolerance: int = 6,
) -> List[Dict[str, Any]]:
    """Pure-Python evaluator checking a dialog's default start size and post-show geometry.

    Flags:
    - ``dialog_initial_size_below_hint``: explicit ``resize(w, h)`` in ``__init__`` was
      smaller than the dialog's actual ``sizeHint()`` before runtime auto-fit ran.
    - ``dialog_tall_no_scroll``: dialog ``sizeHint().height()`` exceeds ``tall_threshold``
      without any ``QScrollArea`` (risks vertical clipping on 720p / 150% DPI displays).
    - ``dialog_shown_below_min_hint``: after ``show()``, the dialog's actual dimensions are
      still smaller than ``minimumSizeHint()`` without a ``QScrollArea``.
    """
    issues: List[Dict[str, Any]] = []
    init_w, init_h = int(init_size[0]), int(init_size[1])
    shown_w, shown_h = int(shown_size[0]), int(shown_size[1])
    sh_w, sh_h = int(size_hint[0]), int(size_hint[1])
    msh_w, msh_h = int(min_size_hint[0]), int(min_size_hint[1])

    if has_explicit_init_size and (sh_w > 0 or sh_h > 0):
        # For non-scrolling dialogs, compare full sizeHint; for scrolling dialogs,
        # compare horizontal sizeHint (or minimumSizeHint) so scrollable height is not penalized.
        req_w = max(sh_w, msh_w)
        req_h = msh_h if has_scroll_area else max(sh_h, msh_h)
        w_short = req_w > 0 and init_w > 0 and (init_w + tolerance < req_w)
        h_short = req_h > 0 and init_h > 0 and (init_h + tolerance < req_h)
        if w_short or h_short:
            issues.append({
                "context": label,
                "viewport": viewport,
                "kind": "dialog_initial_size_below_hint",
                "widget": label,
                "detail": (
                    f"Initial resize({init_w}x{init_h}) is smaller than required "
                    f"hint ({req_w}x{req_h}; sizeHint={sh_w}x{sh_h}, minHint={msh_w}x{msh_h})"
                ),
            })

    if sh_h > tall_threshold and not has_scroll_area:
        issues.append({
            "context": label,
            "viewport": viewport,
            "kind": "dialog_tall_no_scroll",
            "widget": label,
            "detail": f"Dialog sizeHint height {sh_h}px > {tall_threshold}px without a QScrollArea",
        })

    if not has_scroll_area:
        if (msh_w > 0 and shown_w > 0 and shown_w + tolerance < msh_w) or (
            msh_h > 0 and shown_h > 0 and shown_h + tolerance < msh_h
        ):
            issues.append({
                "context": label,
                "viewport": viewport,
                "kind": "dialog_shown_below_min_hint",
                "widget": label,
                "detail": (
                    f"Shown dialog size {shown_w}x{shown_h} is smaller than "
                    f"minimumSizeHint {msh_w}x{msh_h} without a QScrollArea"
                ),
            })

    return issues


def _instantiate_dialog(spec: DialogProbeSpec, win: Any, lang: str) -> Any:
    """Instantiate a dialog from ``DIALOG_PROBE_SPECS`` with lightweight offline fixtures."""
    is_es = str(lang or "en").strip().lower().startswith("es")
    lbl = spec.label

    if lbl == "PreferencesDialog":
        return win.open_preferences_dialog(initial_category="General", modal=False)
    if lbl == "UnifiedExportDialog":
        from export.dialog import UnifiedExportDialog
        return UnifiedExportDialog(win)
    if lbl == "ReorderExportDestinationsDialog":
        from export.reorder_dialog import ReorderExportDestinationsDialog
        return ReorderExportDestinationsDialog(
            win,
            available_dests=[("local", "Local Files"), ("wordpress", "WordPress"), ("youtube", "YouTube")],
        )
    if lbl == "ID3TagEditorDialog":
        from id3_editor import ID3TagEditorDialog
        return ID3TagEditorDialog(win)
    if lbl == "ModelCleanupDialog":
        from model_cleanup_dialog import ModelCleanupDialog
        return ModelCleanupDialog(win)
    if lbl == "UserGuideDialog":
        from user_guide_dialog import UserGuideDialog
        return UserGuideDialog(win, language="es" if is_es else "en")
    if lbl == "SendToReaperDialog":
        from reaper_send_dialog import SendToReaperDialog
        return SendToReaperDialog(win, parent=win)
    if lbl == "AudioLoudnessNormalizationDialog":
        from dialogs import AudioLoudnessNormalizationDialog
        return AudioLoudnessNormalizationDialog(win, auto_probe=False)
    if lbl == "BackupRestoreDialog":
        from backup_manager import BackupRestoreDialog
        return BackupRestoreDialog(win)
    if lbl == "BatchProcessingDialog":
        from batch_dialog import BatchProcessingDialog
        return BatchProcessingDialog(win)
    if lbl == "BenchmarkDialog":
        from benchmark_dialog import create_benchmark_dialog
        return create_benchmark_dialog(win)
    if lbl == "ClearCacheDialog":
        from cache_manager import ClearCacheDialog
        return ClearCacheDialog(win, language="es" if is_es else "en", auto_refresh=False)
    if lbl == "CommentEditorDialog":
        from comment_widgets import CommentEditorDialog
        return CommentEditorDialog(win, comment_text="Sample broadcast editorial note")
    if lbl == "GlossaryDialog":
        from glossary_dialog import GlossaryDialog
        return GlossaryDialog(win)
    if lbl == "RestoreSelectedSettingsDialog":
        from preferences_reset import RestoreSelectedSettingsDialog
        return RestoreSelectedSettingsDialog(win)
    if lbl == "ProjectDataPurgeDialog":
        from project_data_purge_dialog import ProjectDataPurgeDialog
        return ProjectDataPurgeDialog(win, is_es=is_es)
    if lbl == "ExportDialog":
        from prs_shared import ExportDialog
        return ExportDialog(win, has_media=True, default_name="episode_sample")
    if lbl == "ManageCachedMediaDialog":
        from remote_media_cache_dialog import ManageCachedMediaDialog
        return ManageCachedMediaDialog(win, main_window=win)
    if lbl == "ChangeSpeakerDialog":
        from speaker_dialogs import ChangeSpeakerDialog
        return ChangeSpeakerDialog(
            "Speaker 1", "Jane Reporter", seg_idx=0, parent=win, show_save_voice_profile=True
        )
    if lbl == "SpeakerManagerDialog":
        from speaker_dialogs import SpeakerManagerDialog
        return SpeakerManagerDialog(win)
    if lbl == "SpeakerNameCleanupDialog":
        from speaker_name_cleanup_dialog import SpeakerNameCleanupDialog
        return SpeakerNameCleanupDialog(win, parent=win)
    if lbl == "ManageVoiceProfilesDialog":
        from speaker_profiles_dialog import ManageVoiceProfilesDialog
        return ManageVoiceProfilesDialog(win, main_win=win)
    if lbl == "DetectStoriesSettingsDialog":
        from story_detect_dialog import DetectStoriesSettingsDialog
        return DetectStoriesSettingsDialog(win, is_es=is_es)
    if lbl == "StandaloneDetectStoriesDialog":
        from story_detect_dialog import StandaloneDetectStoriesDialog
        return StandaloneDetectStoriesDialog(win, existing_count=2, is_es=is_es)
    if lbl == "StoryFadesDialog":
        from story_fades_dialog import StoryFadesDialog
        return StoryFadesDialog(win, story=None, story_index=0)
    if lbl == "StoryMetadataDialog":
        from story_metadata_dialog import StoryMetadataDialog
        return StoryMetadataDialog(win, main_window=win, target_story_index=None)
    if lbl == "FindReplaceDialog":
        from transcript_editor_dialogs import FindReplaceDialog
        return FindReplaceDialog(getattr(win, "transcript_editor", None), parent=win)
    if lbl == "CheckUpdateDialog":
        from updater_dialog import CheckUpdateDialog
        return CheckUpdateDialog(win, auto_start=False)
    if lbl == "VoiceProfileMatchDialog":
        from voice_profile_dialog import VoiceProfileMatchDialog
        return VoiceProfileMatchDialog(0, "Speaker 1", target_speaker="Host", parent=win)
    if lbl == "WordCountDialog":
        from word_count_dialog import WordCountDialog
        from word_count_stats import SpeakerWordStat, WordCountSummary
        summary = WordCountSummary(
            mode="standard",
            total_words=1420,
            total_characters=8210,
            total_paragraphs=18,
            total_duration_sec=540.0,
            speaker_breakdown=[
                SpeakerWordStat("Host", 820, 310.0),
                SpeakerWordStat("Guest", 600, 230.0),
            ],
        )
        return WordCountDialog(summary, parent=win)
    if lbl == "ShowProfileEditorDialog":
        from show_profile_dialog import ShowProfileEditorDialog
        return ShowProfileEditorDialog(
            profile={"name": "Morning Brief", "mp3_quality": "96k_mono"},
            parent=win,
        )
    if lbl == "PluginManagerDialog":
        from plugins.manager_dialog import PluginManagerDialog
        return PluginManagerDialog(getattr(win, "plugin_manager", None), parent=win)
    if lbl == "StoryBuilderExportDialog":
        from assembly.export_dialog import StoryBuilderExportDialog
        from assembly.model import AssemblyProject
        return StoryBuilderExportDialog(AssemblyProject(title="Sample Broadcast Story"), parent=win)
    if lbl == "StoryBuilderSpeakerScopeDialog":
        from assembly.speaker_relabel import StoryBuilderSpeakerScopeDialog
        return StoryBuilderSpeakerScopeDialog(
            "Speaker 1",
            "Jane Reporter",
            source_filename="interview_01.wav",
            source_match_count=4,
            total_match_count=7,
            source_count=2,
            parent=win,
        )
    if lbl == "SpeakerNamePickerDialog":
        from assembly.speaker_relabel import SpeakerNamePickerDialog
        return SpeakerNamePickerDialog("Speaker 1", ["Jane Reporter", "John Host"], parent=win)
    if lbl == "ReaperReturnDialog":
        from reaper_return_dialog import ReaperReturnDialog
        return ReaperReturnDialog(
            win,
            mode="story_builder",
            rendered_audio="episode_reaper_processed.wav",
            duration_sec=185.0,
            item_count=5,
            region_count=3,
            marker_count=2,
            show_keep_story_builder=True,
        )
    if lbl == "ReclaimWavSpaceDialog":
        import tempfile
        from wav_space_reclaimer_dialog import ReclaimWavSpaceDialog
        empty_probe_dir = Path(tempfile.gettempdir()) / "rtvs_layout_audit_empty"
        empty_probe_dir.mkdir(parents=True, exist_ok=True)
        return ReclaimWavSpaceDialog(win, initial_dir=empty_probe_dir)
    if lbl == "WordPressSettingsDialog":
        from plugins.wordpress.client import WordPressSettingsDialog
        return WordPressSettingsDialog(win)
    if lbl == "WordPressPreFlightDialog":
        from plugins.wordpress.wp_preflight import PreFlightItem, WordPressPreFlightDialog
        sample_items = [
            PreFlightItem("id3_missing", "MP3 ID3 metadata / Show Preset not set", "Edit ID3 Tags...", "id3", "warning"),
            PreFlightItem("generic_speakers", "Generic speaker labels detected (Speaker 1)", "Rename Speakers...", "speakers", "warning"),
            PreFlightItem("publish_live", "1 new post set to Publish Immediately", "Switch to Draft", "draft", "info"),
        ]
        return WordPressPreFlightDialog(
            sample_items,
            on_fix_action=lambda _item: "",
            on_refresh=lambda: sample_items,
            parent=win,
        )
    if lbl == "WordPressPostMetadataDialog":
        from plugins.wordpress.export_destination import WordPressPostMetadataDialog
        return WordPressPostMetadataDialog(win, win, target_story_index=None)
    if lbl == "YouTubeSettingsDialog":
        from plugins.youtube.plugin import YouTubeSettingsDialog
        return YouTubeSettingsDialog(win)
    if lbl == "YouTubeAssistedUploadGuideDialog":
        from plugins.youtube.guide_dialog import YouTubeAssistedUploadGuideDialog
        return YouTubeAssistedUploadGuideDialog(
            win,
            {"video": "/tmp/sample.mp4", "srt": "/tmp/sample.srt"},
            {"title": "Sample Broadcast Episode", "description": "Sample description", "tags": "news,radio"},
        )
    if lbl == "LoadYouTubeEpisodeDialog":
        from plugins.youtube.yt_import_dialog import LoadYouTubeEpisodeDialog
        return LoadYouTubeEpisodeDialog(win, parent=win)

    raise KeyError(f"No dialog factory registered for '{lbl}'")


def run_live_offscreen_probe() -> None:
    """Execute the live offscreen PySide6 multi-viewport & multi-dialog geometry audit."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import (
        QAbstractScrollArea,
        QApplication,
        QCheckBox,
        QComboBox,
        QLabel,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QTabBar,
        QTabWidget,
        QToolButton,
        QWidget,
    )
    from RadioTVSegmenter import MainWindow

    viewports = json.loads(os.environ.get("RTVS_LAYOUT_VIEWPORTS", "[[1280,720],[1366,768]]"))
    scale_label = os.environ.get("QT_SCALE_FACTOR", "1.0")
    audit_lang = os.environ.get("RTVS_LAYOUT_LANG", "en").strip().lower()
    dialog_filter = os.environ.get("RTVS_LAYOUT_DIALOG_FILTER", "").strip().lower()

    sys.argv = ["RadioTVSegmenter.py", "--new-window"]
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    win = MainWindow()
    win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    win.show()
    app.processEvents()
    if audit_lang.startswith("es") and hasattr(win, "set_language"):
        win.set_language("es", persist=False)
        app.processEvents()

    issues: List[Dict[str, Any]] = []
    probed_dialogs: List[str] = []

    def _clean_label(txt: str) -> str:
        return str(txt or "").replace("&&", "\x00").replace("&", "").replace("\x00", "&").strip()

    def _in_scroll_area(w: QWidget) -> bool:
        p = w.parentWidget()
        while p is not None:
            if isinstance(p, QAbstractScrollArea):
                return True
            p = p.parentWidget()
        return False

    def _audit_widget_tree(root: QWidget, context_name: str, vp_label: str) -> None:
        app.processEvents()
        # 1. MenuBar overflow / wrapping check
        if hasattr(root, "menuBar") and callable(root.menuBar):
            mb = root.menuBar()
            if mb is not None and mb.isVisible():
                mb_rect = mb.rect()
                for act in mb.actions():
                    if not act.isVisible() or not act.text():
                        continue
                    geom = mb.actionGeometry(act)
                    if geom.isEmpty() or geom.right() > mb_rect.right() + 2 or geom.bottom() > mb_rect.bottom() + 2:
                        issues.append({
                            "context": context_name,
                            "viewport": vp_label,
                            "kind": "menubar_overflow",
                            "widget": f"QMenuBar/{_clean_label(act.text())}",
                            "detail": f"Menu item rect {geom.width()}x{geom.height()}@{geom.x()},{geom.y()} exceeds menu bar {mb_rect.width()}x{mb_rect.height()}",
                        })

        # 2. Visible text controls & tab bars
        for w in root.findChildren(QWidget):
            if not w.isVisible() or w.width() <= 0 or w.height() <= 0:
                continue
            cls_name = type(w).__name__
            w_id = w.objectName() or cls_name

            if isinstance(w, QTabBar):
                fm = QFontMetrics(w.font())
                for i in range(w.count()):
                    if hasattr(w, "isTabVisible") and not w.isTabVisible(i):
                        continue
                    tab_txt = _clean_label(w.tabText(i))
                    if not tab_txt:
                        continue
                    t_rect = w.tabRect(i)
                    needed_w = fm.horizontalAdvance(tab_txt)
                    if t_rect.width() > 0 and needed_w > t_rect.width() + 2:
                        issues.append({
                            "context": context_name,
                            "viewport": vp_label,
                            "kind": "tab_text_clipped",
                            "widget": f"{w_id}[{i}] ({tab_txt!r})",
                            "detail": f"Tab text needs {needed_w}px, tab width is {t_rect.width()}px",
                        })
                continue

            if isinstance(w, (QPushButton, QToolButton, QCheckBox, QRadioButton, QLabel, QComboBox)):
                if isinstance(w, QLabel) and w.wordWrap():
                    continue
                if isinstance(w, QComboBox):
                    txt = _clean_label(w.currentText())
                    pad = 24
                else:
                    txt = _clean_label(w.text() if hasattr(w, "text") else "")
                    pad = 16 if isinstance(w, (QCheckBox, QRadioButton)) else 8
                if not txt or "\n" in txt or len(txt) <= 1:
                    continue
                fm = QFontMetrics(w.font())
                needed_w = fm.horizontalAdvance(txt) + pad
                needed_h = fm.height()
                avail_w = w.contentsRect().width()
                avail_h = w.contentsRect().height()
                if avail_w > 0 and needed_w > avail_w + 6 and not _in_scroll_area(w):
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "text_width_clipped",
                        "widget": f"{cls_name}:{w_id} ({txt[:40]!r})",
                        "detail": f"Needs ~{needed_w}px width, available {avail_w}px",
                    })
                elif avail_h > 0 and needed_h > avail_h + 4:
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "text_height_squashed",
                        "widget": f"{cls_name}:{w_id} ({txt[:40]!r})",
                        "detail": f"Font height {needed_h}px exceeds available {avail_h}px",
                    })

            if isinstance(w, (QPushButton, QComboBox, QCheckBox, QRadioButton)) and not _in_scroll_area(w):
                msh = w.minimumSizeHint()
                if msh.isValid() and 0 < msh.width() <= 400 and w.width() < msh.width() - 6:
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "widget_squashed",
                        "widget": f"{cls_name}:{w_id}",
                        "detail": f"Actual width {w.width()}px < minimumSizeHint {msh.width()}px",
                    })

        # 3. Unmanaged child widgets & overlapping visible siblings
        from PySide6.QtWidgets import (
            QAbstractScrollArea, QGroupBox, QLineEdit, QListWidget, QMenuBar,
            QPlainTextEdit, QSplitter, QStackedWidget, QStatusBar, QTableWidget,
            QTextEdit, QToolBar, QTreeWidget,
        )
        _skip_containers = (
            QScrollArea, QTabWidget, QStackedWidget, QSplitter,
            QAbstractScrollArea, QComboBox, QToolBar, QMenuBar, QStatusBar,
        )
        _check_child_types = (
            QPushButton, QToolButton, QCheckBox, QRadioButton, QLabel,
            QLineEdit, QComboBox, QGroupBox, QTextEdit, QPlainTextEdit,
            QListWidget, QTableWidget, QTreeWidget,
        )
        _overlap_types = (QPushButton, QLabel, QCheckBox, QRadioButton, QLineEdit, QComboBox)

        def _collect_layout_widgets(lay, out_set):
            if lay is None:
                return
            for idx in range(lay.count()):
                it = lay.itemAt(idx)
                if it is None:
                    continue
                iw = it.widget()
                if iw is not None:
                    out_set.add(iw)
                sub_l = it.layout()
                if sub_l is not None:
                    _collect_layout_widgets(sub_l, out_set)

        for container in [root] + root.findChildren(QWidget):
            if not container.isVisible() or isinstance(container, _skip_containers):
                continue
            lay = container.layout()
            if lay is None:
                continue
            managed: set = set()
            _collect_layout_widgets(lay, managed)
            overlap_candidates = []
            for ch in container.children():
                if not isinstance(ch, QWidget) or ch.parentWidget() is not container:
                    continue
                if not ch.isVisible() or ch.objectName().startswith("qt_"):
                    continue
                if getattr(ch, "_rtvs_floating_overlay", False):
                    continue
                if isinstance(ch, _check_child_types) and ch not in managed:
                    ch_id = ch.objectName() or type(ch).__name__
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "unmanaged_child_widget",
                        "widget": f"{type(ch).__name__}:{ch_id}",
                        "detail": (
                            f"Visible child widget at ({ch.x()},{ch.y()}) is not managed by "
                            f"parent {type(container).__name__}'s layout (likely duplicate _setup_ui or missing addWidget)"
                        ),
                    })
                if isinstance(ch, _overlap_types) and ch.width() >= 10 and ch.height() >= 10:
                    overlap_candidates.append(ch)
            for i in range(len(overlap_candidates)):
                w1 = overlap_candidates[i]
                r1 = w1.geometry()
                a1 = r1.width() * r1.height()
                for j in range(i + 1, len(overlap_candidates)):
                    w2 = overlap_candidates[j]
                    r2 = w2.geometry()
                    inter = r1.intersected(r2)
                    if inter.isEmpty() or inter.width() < 10 or inter.height() < 10:
                        continue
                    min_area = min(a1, r2.width() * r2.height())
                    if min_area > 0 and (inter.width() * inter.height()) / min_area >= 0.60:
                        issues.append({
                            "context": context_name,
                            "viewport": vp_label,
                            "kind": "overlapping_sibling_widgets",
                            "widget": f"{type(w1).__name__} vs {type(w2).__name__}",
                            "detail": (
                                f"Siblings overlap {inter.width()}x{inter.height()}px inside "
                                f"{type(container).__name__} ({r1.x()},{r1.y()},{r1.width()}x{r1.height()} "
                                f"vs {r2.x()},{r2.y()},{r2.width()}x{r2.height()})"
                            ),
                        })

    def _audit_tab_widgets(root: QWidget, base_context: str, vp_label: str) -> None:
        for tw in root.findChildren(QTabWidget):
            if not tw.isVisible() or tw.count() <= 1:
                continue
            orig_idx = tw.currentIndex()
            for idx in range(tw.count()):
                if hasattr(tw, "isTabVisible") and not tw.isTabVisible(idx):
                    continue
                tw.setCurrentIndex(idx)
                app.processEvents()
                tab_name = _clean_label(tw.tabText(idx)) or f"Tab{idx}"
                _audit_widget_tree(tw.currentWidget() or tw, f"{base_context}/{tab_name}", vp_label)
            if 0 <= orig_idx < tw.count():
                tw.setCurrentIndex(orig_idx)
                app.processEvents()

    # 1. MainWindow viewports (Standard View & Story Builder)
    for vw, vh in viewports:
        vp_lbl = f"{vw}x{vh}@{scale_label}x/{audit_lang}"
        win.resize(vw, vh)
        app.processEvents()
        if hasattr(win, "workspace_stack"):
            win.workspace_stack.setCurrentIndex(0)
            app.processEvents()
        if win.width() > vw + 12:
            issues.append({
                "context": "MainWindow/StandardView",
                "viewport": vp_lbl,
                "kind": "window_min_width_exceeded",
                "widget": "MainWindow",
                "detail": f"Window refused to shrink to {vw}px (actual width {win.width()}px)",
            })
        _audit_widget_tree(win, "MainWindow/StandardView", vp_lbl)

        if hasattr(win, "workspace_stack") and win.workspace_stack.count() > 1:
            win.workspace_stack.setCurrentIndex(1)
            app.processEvents()
            if win.width() > vw + 12:
                issues.append({
                    "context": "MainWindow/StoryBuilder",
                    "viewport": vp_lbl,
                    "kind": "window_min_width_exceeded",
                    "widget": "MainWindow",
                    "detail": f"Window refused to shrink to {vw}px (actual width {win.width()}px)",
                })
            _audit_widget_tree(win, "MainWindow/StoryBuilder", vp_lbl)
            win.workspace_stack.setCurrentIndex(0)
            app.processEvents()

    # 2. Comprehensive Multi-Dialog & Multi-Page Audit (zero silent skips)
    dlg_vp = f"1280x720@{scale_label}x/{audit_lang}"
    for spec in DIALOG_PROBE_SPECS:
        if dialog_filter and dialog_filter not in spec.label.lower():
            continue
        dlg = None
        try:
            dlg = _instantiate_dialog(spec, win, audit_lang)
            if dlg is None:
                raise RuntimeError(f"Factory returned None for {spec.label}")

            # Capture pre-show explicit resize vs layout sizeHint BEFORE auto-fit runs
            if dlg.layout() is not None:
                dlg.layout().activate()
            pre_metrics = getattr(dlg, "_rtvs_pre_autofit_metrics", None)
            if isinstance(pre_metrics, dict):
                has_explicit_init = bool(pre_metrics.get("has_explicit_size", True))
                init_w, init_h = pre_metrics.get("init_size", (dlg.width(), dlg.height()))
            else:
                has_explicit_init = bool(dlg.testAttribute(Qt.WidgetAttribute.WA_Resized))
                init_w, init_h = dlg.width(), dlg.height()

            if not dlg.isVisible():
                dlg.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
                dlg.show()
            app.processEvents()

            sh = dlg.sizeHint()
            msh = dlg.minimumSizeHint()
            sh_pair = (sh.width() if sh.isValid() else 0, sh.height() if sh.isValid() else 0)
            msh_pair = (msh.width() if msh.isValid() else 0, msh.height() if msh.isValid() else 0)
            if isinstance(pre_metrics, dict):
                pre_sh = pre_metrics.get("pre_autofit_size_hint")
                pre_msh = pre_metrics.get("pre_autofit_min_hint")
                if isinstance(pre_sh, tuple) and pre_sh[0] > 0 and pre_sh[1] > 0:
                    sh_pair = pre_sh
                if isinstance(pre_msh, tuple) and pre_msh[0] > 0 and pre_msh[1] > 0:
                    msh_pair = pre_msh

            has_scroll = bool(dlg.findChildren(QScrollArea))
            issues.extend(
                evaluate_dialog_geometry_issues(
                    spec.label,
                    dlg_vp,
                    init_size=(init_w, init_h),
                    shown_size=(dlg.width(), dlg.height()),
                    size_hint=sh_pair,
                    min_size_hint=msh_pair,
                    has_explicit_init_size=has_explicit_init,
                    has_scroll_area=has_scroll,
                )
            )

            # Audit at default shown size AND constrained 720p viewport
            _audit_widget_tree(dlg, spec.label, dlg_vp)
            if spec.multi_page == "preferences" and hasattr(dlg, "cat_list"):
                cat_list = dlg.cat_list
                for row in range(cat_list.count()):
                    cat_item = cat_list.item(row)
                    cat_name = _clean_label(cat_item.text()) if cat_item else f"Page{row}"
                    cat_list.setCurrentRow(row)
                    app.processEvents()
                    _audit_widget_tree(dlg, f"{spec.label}/{cat_name}", dlg_vp)
            elif spec.multi_page == "unified_export" and hasattr(dlg, "_dest_entries"):
                for entry in list(getattr(dlg, "_dest_entries", []) or []):
                    radio = entry.get("radio")
                    dest_title = _clean_label(entry.get("clean_title") or entry.get("id") or "Dest")
                    if radio is not None and hasattr(radio, "setChecked"):
                        radio.setChecked(True)
                        app.processEvents()
                    _audit_widget_tree(dlg, f"{spec.label}/{dest_title}", dlg_vp)
                    _audit_tab_widgets(dlg, f"{spec.label}/{dest_title}", dlg_vp)
            elif spec.multi_page == "tabs":
                _audit_tab_widgets(dlg, spec.label, dlg_vp)

            dlg.resize(min(dlg.width(), 1200), min(dlg.height(), 680))
            app.processEvents()
            _audit_widget_tree(dlg, f"{spec.label}@720p", dlg_vp)
            probed_dialogs.append(spec.label)
        except Exception as exc:
            issues.append({
                "context": spec.label,
                "viewport": dlg_vp,
                "kind": "dialog_probe_error",
                "widget": spec.label,
                "detail": f"{type(exc).__name__}: {exc}",
            })
        finally:
            if dlg is not None:
                try:
                    dlg.close()
                    dlg.deleteLater()
                    app.processEvents()
                except Exception:
                    pass

    print(
        "LAYOUT_AUDIT_JSON:"
        + json.dumps({
            "issues": issues,
            "probed_dialogs": probed_dialogs,
            "total_specs": len(DIALOG_PROBE_SPECS),
            "lang": audit_lang,
            "scale": scale_label,
        }),
        flush=True,
    )
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    run_live_offscreen_probe()
