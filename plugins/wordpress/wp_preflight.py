"""Non-blocking pre-flight checklist and MP3 filename helpers for WordPress export."""
from __future__ import annotations

import html
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from prs_shared import (
    INTERNAL_APP_ID,
    get_active_theme_mode,
    make_dialog_maximizable,
    safe_filename,
)

try:
    from ui_i18n import tr_ui as _tr
except Exception:
    def _tr(text: str, *args: Any, **kwargs: Any) -> str:
        return text


WP_PREFLIGHT_SETTING_KEY = "wp_show_preflight_checks"

_GENERIC_SPEAKER_RE = re.compile(
    r"^(?:SPEAKER[_\s-]?\d+|Speaker\s+\d+|Hablante\s+\d+)$",
    re.IGNORECASE,
)


@dataclass
class PreFlightItem:
    """Single actionable item flagged by the WordPress pre-flight checklist."""

    key: str
    title: str
    detail: str
    action_label: str = ""
    is_optional: bool = False
    target_post_index: Optional[int] = None


def is_wp_preflight_enabled(settings: Any = None) -> bool:
    """Return True if the WordPress pre-flight checklist is enabled in preferences."""
    store = settings if (settings is not None and hasattr(settings, "value")) else QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    raw = store.value("wp_show_preflight_checks", "true")
    if isinstance(raw, bool):
        return raw
    return str(raw if raw is not None else "true").strip().lower() not in ("false", "0", "no", "off")


def set_wp_preflight_enabled(enabled: bool, settings: Any = None) -> None:
    """Persist whether the WordPress pre-flight checklist should be shown."""
    store = settings if (settings is not None and hasattr(settings, "setValue")) else QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    store.setValue("wp_show_preflight_checks", "true" if enabled else "false")


def resolve_wp_mp3_filename(
    custom_filename: Optional[str],
    post_title: Optional[str],
    *,
    is_parent_episode: bool = True,
    post_index: int = 0,
    total_posts: int = 1,
    used_filenames: Optional[Set[str]] = None,
) -> str:
    """Resolve the upload & local-copy MP3 filename for a WordPress post.

    Uses ``custom_filename`` when provided (sanitized and normalized to ``.mp3``),
    otherwise falls back to the sanitized ``post_title``. If ``used_filenames`` is
    supplied, deduplicates collisions in-place so multi-post local copies never
    overwrite each other.
    """
    raw_custom = str(custom_filename or "").strip()
    base_stem = ""
    if raw_custom:
        # Strip any path separators to guard against path traversal
        leaf = Path(raw_custom.replace("\\", "/")).name
        if leaf.lower().endswith(".mp3"):
            leaf = leaf[:-4]
        cleaned = safe_filename(leaf).strip(" ._-")
        if cleaned and cleaned.lower() != "untitled":
            base_stem = cleaned

    if base_stem:
        candidate = f"{base_stem}.mp3"
    else:
        media_name = safe_filename(post_title) if (post_title and str(post_title).strip()) else "audio"
        if not is_parent_episode and total_posts > 1:
            candidate = f"{media_name}_{post_index + 1}.mp3"
        else:
            candidate = f"{media_name}.mp3"

    if used_filenames is not None:
        key = candidate.lower()
        if key in used_filenames:
            stem = candidate[:-4] if candidate.lower().endswith(".mp3") else candidate
            suffix = 2
            while f"{stem}_{suffix}.mp3".lower() in used_filenames:
                suffix += 1
            candidate = f"{stem}_{suffix}.mp3"
            key = candidate.lower()
        used_filenames.add(key)

    return candidate


def is_generic_speaker_label(label: Any) -> bool:
    """Return True if *label* looks like an unrenamed default diarization label."""
    text = str(label or "").strip()
    if not text:
        return False
    return bool(_GENERIC_SPEAKER_RE.match(text))


def _speaker_sort_key(name: str) -> tuple[int, str]:
    m = re.search(r"(\d+)", name)
    return (int(m.group(1)) if m else 999999, name.lower())


def find_generic_speakers_in_posts(
    main_window: Any,
    posts: Sequence[Dict[str, Any]],
) -> List[str]:
    """Return sorted list of unrenamed generic speaker labels present in exported posts."""
    if main_window is None:
        return []
    transcript = getattr(main_window, "transcript", None)
    segments = transcript.get("segments", []) if isinstance(transcript, dict) else []
    if not segments:
        return []

    has_full = any(
        bool(p.get("is_parent_episode")) or (p.get("start") is None and p.get("end") is None)
        for p in posts
    )
    ranges: List[tuple[float, float]] = []
    if not has_full:
        for p in posts:
            s_val = p.get("start")
            e_val = p.get("end")
            if s_val is not None:
                ranges.append((float(s_val), float(e_val) if e_val is not None else float("inf")))

    overrides = getattr(main_window, "segment_speaker_overrides", None)
    if not isinstance(overrides, dict):
        overrides = {}
    speaker_names = getattr(main_window, "speaker_names", None)
    if not isinstance(speaker_names, dict):
        speaker_names = {}
    get_eff = getattr(main_window, "get_effective_speaker_name", None)

    found: Set[str] = set()
    for idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            continue
        if ranges:
            seg_s = float(seg.get("start", 0.0) or 0.0)
            seg_e = float(seg.get("end", seg_s) or seg_s)
            if not any(seg_e > r_s and seg_s < r_e for r_s, r_e in ranges):
                continue

        # Only inspect segments that actually have speaker info (ignore undiarized transcripts)
        raw_seg_spk = overrides.get(idx) or seg.get("speaker")
        eff_name = ""
        if callable(get_eff):
            try:
                eff_name = str(get_eff(idx, seg) or "").strip()
            except Exception:
                eff_name = ""
        elif raw_seg_spk:
            raw_str = str(raw_seg_spk).strip()
            eff_name = str(speaker_names.get(raw_str, raw_str) or "").strip()

        if is_generic_speaker_label(eff_name):
            found.add(eff_name)

    return sorted(found, key=_speaker_sort_key)


def _post_has_featured_image(post: Dict[str, Any]) -> bool:
    mode = str(post.get("featured_image_mode") or "none").strip().lower()
    if mode in ("grab", "file", "youtube"):
        return True
    return bool(str(post.get("featured_image") or "").strip())


def _will_upload_audio(export_data: Dict[str, Any], posts: Sequence[Dict[str, Any]]) -> bool:
    if not bool(export_data.get("include_audio", True)):
        return False
    for post in posts:
        is_updating = bool(post.get("existing_post_id") or post.get("existing_post_url"))
        if not is_updating or bool(post.get("replace_existing_audio", False)):
            return True
    return False


def _get_effective_id3_tags(main_window: Any) -> Dict[str, Any]:
    """Return project ID3 tags, falling back to existing tags on a source .mp3 file."""
    try:
        from id3_tags import empty_id3_tags, get_project_id3_tags, has_any_id3_tags, read_id3_tags
    except Exception:
        return {}

    proj_id3 = get_project_id3_tags(main_window)
    if has_any_id3_tags(proj_id3):
        return proj_id3

    audio_file = getattr(main_window, "audio_file", None)
    if audio_file:
        p = Path(str(audio_file))
        if p.suffix.lower() == ".mp3" and p.is_file():
            try:
                file_tags = read_id3_tags(str(p))
                if has_any_id3_tags(file_tags):
                    return file_tags
            except Exception:
                pass
    return empty_id3_tags()


def evaluate_wp_preflight(
    main_window: Any,
    export_data: Dict[str, Any],
    ordered_posts: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[PreFlightItem]:
    """Evaluate WordPress export settings and return only missed/notable checklist items.

    Returns an empty list when everything is already configured cleanly so the
    pre-flight dialog stays completely invisible.
    """
    posts = list(ordered_posts) if ordered_posts is not None else list(export_data.get("wp_posts") or [])
    if not posts:
        return []

    items: List[PreFlightItem] = []
    uploading_audio = _will_upload_audio(export_data, posts)

    # 1. Missing ID3 metadata / Show Preset or cover art (only when uploading audio)
    if uploading_audio:
        try:
            from id3_tags import has_any_id3_tags
            eff_id3 = _get_effective_id3_tags(main_window)
            has_any = has_any_id3_tags(eff_id3)
            has_cover = bool(eff_id3.get("cover_bytes") or eff_id3.get("cover_b64"))
        except Exception:
            has_any = True
            has_cover = True

        if not has_any:
            items.append(
                PreFlightItem(
                    key="id3_metadata",
                    title=_tr("MP3 ID3 Metadata / Show Preset"),
                    detail=_tr(
                        "No ID3 tags or Show Preset are set for your exported MP3s (title, artist/show, artwork)."
                    ),
                    action_label=_tr("Edit ID3 Tags..."),
                )
            )
        elif not has_cover:
            items.append(
                PreFlightItem(
                    key="id3_metadata",
                    title=_tr("MP3 ID3 Cover Art"),
                    detail=_tr(
                        "ID3 metadata is configured, but no embedded cover art image is attached to your MP3s."
                    ),
                    action_label=_tr("Edit ID3 Tags..."),
                    is_optional=True,
                )
            )

    # 2. Optional Featured / post images (softly worded, non-mandatory)
    missing_img_indices = [i for i, p in enumerate(posts) if not _post_has_featured_image(p)]
    if missing_img_indices:
        if len(posts) == 1:
            img_detail = _tr(
                "Optional: No featured image is selected for this post. Featured images are not required—you can publish as-is or pick one in the Media tab."
            )
        else:
            img_detail = _tr(
                "Optional: {missing} of {total} posts do not have a featured image selected. Featured images are not required—you can publish as-is or add them in the Media tab."
            ).format(missing=len(missing_img_indices), total=len(posts))
        items.append(
            PreFlightItem(
                key="featured_image",
                title=_tr("Featured Image (Optional)"),
                detail=img_detail,
                action_label=_tr("Go to Media Tab"),
                is_optional=True,
                target_post_index=missing_img_indices[0],
            )
        )

    # 3. Unrenamed generic speaker labels (Speaker 1, Speaker 2, etc.)
    generic_speakers = find_generic_speakers_in_posts(main_window, posts)
    if generic_speakers:
        shown = ", ".join(generic_speakers[:4])
        if len(generic_speakers) > 4:
            shown = f"{shown}, +{len(generic_speakers) - 4}"
        items.append(
            PreFlightItem(
                key="generic_speakers",
                title=_tr("Generic Speaker Labels"),
                detail=_tr(
                    "Unrenamed speaker labels still appear in this transcript ({labels}). Rename them for cleaner published transcripts."
                ).format(labels=shown),
                action_label=_tr("Rename Speakers..."),
            )
        )

    # 4. Save local MP3 copy left on None (upload only) when uploading audio
    save_local_mode = str(export_data.get("save_local_mp3_mode") or "none").strip().lower()
    if uploading_audio and save_local_mode == "none":
        items.append(
            PreFlightItem(
                key="local_mp3_copy",
                title=_tr("Local MP3 Archive Copy"),
                detail=_tr(
                    "'Save local MP3 copy' is currently set to 'None (upload only)'. Enable it to also save exported MP3s in your project's Exports folder."
                ),
                action_label=_tr("Save Local Copy"),
                is_optional=True,
            )
        )

    # 5. Immediate-publish vs. Draft sanity check (for newly published posts)
    export_mode = str(export_data.get("export_mode") or "new_episode").strip().lower()
    full_status = str(export_data.get("full_episode_status") or "draft").strip().lower()
    story_status = str(export_data.get("story_status") or "draft").strip().lower()
    has_parent = any(
        bool(p.get("is_parent_episode")) or p.get("task_label") == "Full Episode" or p.get("start") is None
        for p in posts
    )
    has_stories = any(
        not (bool(p.get("is_parent_episode")) or p.get("task_label") == "Full Episode" or p.get("start") is None)
        for p in posts
    )
    live_parts: List[str] = []
    if has_parent and export_mode != "update_existing" and full_status == "publish":
        live_parts.append(_tr("Full Episode"))
    if has_stories and story_status == "publish":
        live_parts.append(_tr("Individual Stories"))
    if live_parts:
        items.append(
            PreFlightItem(
                key="publish_status",
                title=_tr("Immediate Publish Status"),
                detail=_tr(
                    "{targets} set to Publish Immediately instead of Draft. Switch to Draft if you want to review in WordPress before going live."
                ).format(targets=" & ".join(live_parts)),
                action_label=_tr("Switch to Draft"),
            )
        )

    return items


def apply_preflight_local_mp3_fix(
    export_data: Dict[str, Any],
    *,
    tab_widget: Any = None,
    settings: Any = None,
) -> str:
    """Switch 'Save local MP3 copy' from 'none' to the best matching scope mode."""
    posts = list(export_data.get("wp_posts") or [])
    has_parent = any(
        bool(p.get("is_parent_episode")) or p.get("task_label") == "Full Episode" or p.get("start") is None
        for p in posts
    )
    has_stories = any(
        not (bool(p.get("is_parent_episode")) or p.get("task_label") == "Full Episode" or p.get("start") is None)
        for p in posts
    )
    if has_parent and has_stories:
        new_mode = "both"
    elif has_parent:
        new_mode = "full_only"
    else:
        new_mode = "stories_only"

    export_data["save_local_mp3_mode"] = new_mode
    store = settings if (settings is not None and hasattr(settings, "setValue")) else QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    store.setValue("wp_save_local_mp3_mode", new_mode)
    if tab_widget is not None and hasattr(tab_widget, "wp_local_mp3_mode_combo"):
        combo = tab_widget.wp_local_mp3_mode_combo
        idx = combo.findData(new_mode)
        if idx >= 0:
            combo.setCurrentIndex(idx)
    return new_mode


def apply_preflight_draft_fix(
    export_data: Dict[str, Any],
    *,
    tab_widget: Any = None,
) -> None:
    """Switch newly published WordPress targets back to Draft status."""
    export_mode = str(export_data.get("export_mode") or "new_episode").strip().lower()
    if export_mode != "update_existing" and str(export_data.get("full_episode_status") or "").lower() == "publish":
        export_data["full_episode_status"] = "draft"
        if tab_widget is not None and hasattr(tab_widget, "wp_full_status_combo"):
            idx = tab_widget.wp_full_status_combo.findData("draft")
            if idx >= 0:
                tab_widget.wp_full_status_combo.setCurrentIndex(idx)
    if str(export_data.get("story_status") or "").lower() == "publish":
        export_data["story_status"] = "draft"
        if tab_widget is not None and hasattr(tab_widget, "wp_story_status_combo"):
            idx = tab_widget.wp_story_status_combo.findData("draft")
            if idx >= 0:
                tab_widget.wp_story_status_combo.setCurrentIndex(idx)


class WordPressPreFlightDialog(QDialog):
    """Compact non-blocking pre-flight checklist shown before WordPress upload."""

    def __init__(
        self,
        items: Sequence[PreFlightItem],
        *,
        on_fix_action: Callable[[PreFlightItem], str],
        on_refresh: Callable[[], List[PreFlightItem]],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._items: List[PreFlightItem] = list(items)
        self._on_fix_action = on_fix_action
        self._on_refresh = on_refresh
        self.setObjectName("wp_preflight_dialog")
        self.setWindowTitle(_tr("WordPress Pre-Flight Checklist"))
        self.setMinimumWidth(520)
        self.resize(580, 420)
        make_dialog_maximizable(self)

        mode = get_active_theme_mode("dark")
        if mode == "light":
            self._card_bg, self._card_bd, self._title_fg, self._detail_fg = "#f8fafc", "#cbd5e1", "#0f172a", "#475569"
        elif mode == "high_contrast":
            self._card_bg, self._card_bd, self._title_fg, self._detail_fg = "#000000", "#ffffff", "#ffffff", "#e2e8f0"
        else:
            self._card_bg, self._card_bd, self._title_fg, self._detail_fg = "#1e293b", "#334155", "#f8fafc", "#cbd5e1"

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        self.intro_label = QLabel(
            _tr(
                "A few optional or commonly missed items were spotted before uploading to WordPress. "
                "You can fix any of them right here or continue publishing as-is."
            ),
            self,
        )
        self.intro_label.setWordWrap(True)
        root.addWidget(self.intro_label)

        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._list_host = QWidget(self._scroll)
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 2, 4, 2)
        self._list_layout.setSpacing(8)
        self._scroll.setWidget(self._list_host)
        root.addWidget(self._scroll, 1)

        self.dont_show_cb = QCheckBox(_tr("Don't show pre-flight checks again"), self)
        self.dont_show_cb.setToolTip(
            _tr("You can re-enable WordPress pre-flight checks anytime in WordPress Settings.")
        )
        root.addWidget(self.dont_show_cb)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.back_btn = QPushButton(_tr("Back to Export"), self)
        self.back_btn.clicked.connect(self.reject)
        self.publish_btn = QPushButton(_tr("Publish Anyway"), self)
        self.publish_btn.setObjectName("wp_preflight_publish_btn")
        self.publish_btn.setDefault(True)
        self.publish_btn.setStyleSheet(
            "QPushButton { background-color: #0284c7; color: #ffffff; font-weight: bold; "
            "padding: 6px 16px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #0369a1; }"
        )
        self.publish_btn.clicked.connect(self.accept)

        btn_row.addStretch()
        btn_row.addWidget(self.back_btn)
        btn_row.addWidget(self.publish_btn)
        root.addLayout(btn_row)

        self._rebuild_cards()

    def _rebuild_cards(self) -> None:
        while self._list_layout.count():
            child = self._list_layout.takeAt(0)
            w = child.widget()
            if w is not None:
                w.deleteLater()

        if not self._items:
            ok_lbl = QLabel(
                _tr("All pre-flight checks passed. Ready to upload to WordPress."),
                self._list_host,
            )
            ok_lbl.setWordWrap(True)
            ok_lbl.setStyleSheet("font-weight: bold; padding: 12px;")
            self._list_layout.addWidget(ok_lbl)
            self._list_layout.addStretch()
            self.publish_btn.setText(_tr("Continue Export"))
            return

        self.publish_btn.setText(_tr("Publish Anyway"))
        for item in self._items:
            card = QFrame(self._list_host)
            card.setFrameShape(QFrame.Shape.StyledPanel)
            card.setStyleSheet(
                f"QFrame {{ background-color: {self._card_bg}; border: 1px solid {self._card_bd}; border-radius: 6px; }}"
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(12, 10, 12, 10)
            row.setSpacing(10)

            text_col = QVBoxLayout()
            text_col.setSpacing(3)
            title_lbl = QLabel(f"<b>{html.escape(item.title)}</b>", card)
            title_lbl.setWordWrap(True)
            title_lbl.setStyleSheet(f"border: none; background: transparent; color: {self._title_fg};")
            detail_lbl = QLabel(item.detail, card)
            detail_lbl.setWordWrap(True)
            detail_lbl.setStyleSheet(f"border: none; background: transparent; color: {self._detail_fg}; font-size: 11px;")
            text_col.addWidget(title_lbl)
            text_col.addWidget(detail_lbl)
            row.addLayout(text_col, 1)

            if item.action_label:
                fix_btn = QPushButton(item.action_label, card)
                fix_btn.clicked.connect(lambda _chk=False, it=item: self._handle_fix(it))
                row.addWidget(fix_btn, 0, Qt.AlignmentFlag.AlignVCenter)

            self._list_layout.addWidget(card)
        self._list_layout.addStretch()

    def _handle_fix(self, item: PreFlightItem) -> None:
        outcome = self._on_fix_action(item)
        if outcome == "close_to_editor":
            self.reject()
            return
        self._items = list(self._on_refresh())
        self._rebuild_cards()


def run_wp_preflight_check(
    main_window: Any,
    export_data: Dict[str, Any],
    *,
    tab_widget: Any = None,
    parent: Optional[QWidget] = None,
    settings: Any = None,
) -> bool:
    """Run the non-blocking WordPress pre-flight check.

    Returns True to proceed with upload, or False to return to the export dialog.
    Stays completely invisible if disabled in settings or if no issues are detected.
    """
    if export_data.get("skip_preflight") or export_data.get("_preflight_completed"):
        return True
    if not is_wp_preflight_enabled(settings=settings):
        export_data["_preflight_completed"] = True
        return True

    items = evaluate_wp_preflight(main_window, export_data)
    if not items:
        export_data["_preflight_completed"] = True
        return True

    def _refresh() -> List[PreFlightItem]:
        if tab_widget is not None and hasattr(tab_widget, "wp_local_mp3_mode_combo"):
            export_data["save_local_mp3_mode"] = tab_widget.wp_local_mp3_mode_combo.currentData() or "none"
        if tab_widget is not None and hasattr(tab_widget, "wp_full_status_combo"):
            export_data["full_episode_status"] = tab_widget.wp_full_status_combo.currentData() or export_data.get("full_episode_status", "draft")
        if tab_widget is not None and hasattr(tab_widget, "wp_story_status_combo"):
            export_data["story_status"] = tab_widget.wp_story_status_combo.currentData() or export_data.get("story_status", "draft")
        return evaluate_wp_preflight(main_window, export_data)

    def _apply_fix(item: PreFlightItem) -> str:
        if item.key == "id3_metadata":
            if main_window is not None and callable(getattr(main_window, "open_id3_tag_editor", None)):
                main_window.open_id3_tag_editor()
            else:
                try:
                    from id3_editor import ID3TagEditorDialog
                    id3_dlg = ID3TagEditorDialog(parent=parent or main_window)
                    id3_dlg.exec()
                except Exception:
                    pass
            return "refresh"

        if item.key == "generic_speakers":
            if main_window is not None and callable(getattr(main_window, "open_speaker_manager_dialog", None)):
                main_window.open_speaker_manager_dialog(modal=True)
            return "refresh"

        if item.key == "local_mp3_copy":
            apply_preflight_local_mp3_fix(export_data, tab_widget=tab_widget, settings=settings)
            return "refresh"

        if item.key == "publish_status":
            apply_preflight_draft_fix(export_data, tab_widget=tab_widget)
            return "refresh"

        if item.key == "featured_image":
            if tab_widget is not None:
                target_idx = item.target_post_index
                if (
                    target_idx is not None
                    and hasattr(tab_widget, "wp_posts_list")
                    and 0 <= target_idx < tab_widget.wp_posts_list.count()
                ):
                    tab_widget.wp_posts_list.setCurrentRow(target_idx)
                if hasattr(tab_widget, "wp_editor_tabs") and tab_widget.wp_editor_tabs is not None:
                    # Media tab is index 2 in tabbed layout
                    if tab_widget.wp_editor_tabs.count() > 2:
                        tab_widget.wp_editor_tabs.setCurrentIndex(2)
            return "close_to_editor"

        return "refresh"

    dlg = WordPressPreFlightDialog(
        items,
        on_fix_action=_apply_fix,
        on_refresh=_refresh,
        parent=parent,
    )
    accepted = dlg.exec() == QDialog.DialogCode.Accepted
    if dlg.dont_show_cb.isChecked():
        set_wp_preflight_enabled(False, settings=settings)
    if accepted:
        export_data["_preflight_completed"] = True
    return accepted
