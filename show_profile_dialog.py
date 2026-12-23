"""Show Profile Editor Dialog for Unified Show Profiles.

Pure UI presentation module: edits a single named Show Profile where every
field other than the profile name is optional (blank/unset fields are skipped
when applied so rotating hosts and episode-specific metadata stay untouched).
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QFrame,
)

from core_utils import apply_window_titlebar_theme, make_dialog_maximizable
from export.mp3_quality import MP3_QUALITY_PRESETS
from id3_tags import load_id3_presets
from show_profiles import normalize_show_profile, read_cached_wp_metadata


class ShowProfileEditorDialog(QDialog):
    """Modal dialog for creating or editing a Unified Show Profile."""

    def __init__(
        self,
        profile: Optional[Dict[str, Any]] = None,
        *,
        existing_names: Optional[List[str]] = None,
        settings_store: Any = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        if os.environ.get("RTVS_TEST_MODE"):
            self.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)

        self._initial_profile = normalize_show_profile(profile)
        self._original_name = self._initial_profile["name"]
        self._existing_names = {
            str(n).strip().casefold()
            for n in (existing_names or [])
            if str(n).strip() and str(n).strip().casefold() != self._original_name.casefold()
        }
        self._settings_store = settings_store
        self._result_profile: Optional[Dict[str, Any]] = None

        is_edit = bool(self._original_name)
        self.setWindowTitle(
            f"Edit Show Profile — {self._original_name}" if is_edit else "New Show Profile"
        )
        self.setMinimumSize(540, 520)
        self.resize(620, 640)
        make_dialog_maximizable(self)
        apply_window_titlebar_theme(self)

        self._build_ui()
        self._populate_from_profile(self._initial_profile)
        try:
            from ui_i18n import get_ui_language, localize_widget_tree

            localize_widget_tree(self, get_ui_language(parent))
        except Exception:
            pass

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(14, 14, 14, 14)
        root_layout.setSpacing(10)

        hint_lbl = QLabel(
            "Bundle recurring show defaults under one profile. Only <b>Profile Name</b> is required — "
            "leave any other field blank or set to <i>(Leave unchanged)</i> to preserve per-episode values "
            "(for example, shows with rotating hosts or episode-specific tags).",
            self,
        )
        hint_lbl.setWordWrap(True)
        root_layout.addWidget(hint_lbl)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        body = QWidget(scroll)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(2, 2, 6, 2)
        body_layout.setSpacing(12)

        # 1. Profile Identity
        name_row = QHBoxLayout()
        name_lbl = QLabel("Profile Name:", body)
        self.name_edit = QLineEdit(body)
        self.name_edit.setPlaceholderText("e.g., Morning News Brief, Weekly Feature Show")
        name_row.addWidget(name_lbl)
        name_row.addWidget(self.name_edit, 1)
        body_layout.addLayout(name_row)

        # 2. MP3 Export Defaults
        mp3_box = QGroupBox("MP3 Export Defaults (Optional)", body)
        mp3_form = QFormLayout(mp3_box)
        mp3_form.setSpacing(8)

        self.mp3_quality_combo = QComboBox(mp3_box)
        self.mp3_quality_combo.addItem("(Leave unchanged)", "")
        for pid, label, _bitrate, _channels in MP3_QUALITY_PRESETS:
            self.mp3_quality_combo.addItem(label, pid)
        self.mp3_quality_combo.setToolTip(
            "Default MP3 bitrate and channel mode applied when switching to this Show Profile."
        )
        mp3_form.addRow("MP3 Quality Preset:", self.mp3_quality_combo)

        self.mp3_chapters_combo = QComboBox(mp3_box)
        self.mp3_chapters_combo.addItem("(Leave unchanged)", None)
        self.mp3_chapters_combo.addItem("Embed MP3 Chapters (On)", True)
        self.mp3_chapters_combo.addItem("Do Not Embed Chapters (Off)", False)
        self.mp3_chapters_combo.setToolTip(
            "Optionally toggle ID3v2.3 chapter markers for full-episode MP3 exports."
        )
        mp3_form.addRow("MP3 Chapters:", self.mp3_chapters_combo)

        body_layout.addWidget(mp3_box)

        # 2b. Export Location & Filename Prefix (Optional)
        loc_box = QGroupBox("Export Location && Naming (Optional)", body)
        loc_form = QFormLayout(loc_box)
        loc_form.setSpacing(8)

        dir_row = QHBoxLayout()
        self.export_dir_edit = QLineEdit(loc_box)
        self.export_dir_edit.setPlaceholderText("Leave blank to use project / default export folder")
        self.export_dir_browse_btn = QPushButton("Browse...", loc_box)
        self.export_dir_browse_btn.clicked.connect(lambda _checked=False: self._browse_export_dir())
        self.export_dir_clear_btn = QPushButton("Clear", loc_box)
        self.export_dir_clear_btn.clicked.connect(lambda _checked=False: self.export_dir_edit.clear())
        dir_row.addWidget(self.export_dir_edit, 1)
        dir_row.addWidget(self.export_dir_browse_btn)
        dir_row.addWidget(self.export_dir_clear_btn)
        loc_form.addRow("Default Output Folder:", dir_row)

        self.filename_prefix_edit = QLineEdit(loc_box)
        self.filename_prefix_edit.setPlaceholderText("e.g., MorningBrief_ (optional, blank = unchanged)")
        loc_form.addRow("Filename Prefix:", self.filename_prefix_edit)

        body_layout.addWidget(loc_box)

        # 3. ID3 Show Preset & Artwork
        id3_box = QGroupBox("ID3 Metadata && Cover Art (Optional)", body)
        id3_layout = QVBoxLayout(id3_box)
        id3_layout.setSpacing(6)

        id3_row = QHBoxLayout()
        id3_lbl = QLabel("ID3 Show Preset:", id3_box)
        self.id3_preset_combo = QComboBox(id3_box)
        self.id3_preset_combo.setToolTip(
            "Select a saved ID3 Show Preset (album, genre, publisher, cover art, etc.). "
            "Episode title, year, track, and any blank preset fields are always preserved."
        )
        self.id3_preset_combo.currentIndexChanged.connect(lambda _idx: self._update_id3_preset_preview())
        self.edit_id3_presets_btn = QPushButton("New / Edit ID3 Preset...", id3_box)
        self.edit_id3_presets_btn.setToolTip("Open the ID3 Tag Editor to create or update ID3 Show Presets.")
        self.edit_id3_presets_btn.clicked.connect(lambda _checked=False: self._open_id3_presets_editor())

        id3_row.addWidget(id3_lbl)
        id3_row.addWidget(self.id3_preset_combo, 1)
        id3_row.addWidget(self.edit_id3_presets_btn)
        id3_layout.addLayout(id3_row)

        # Inline read-only preview of linked ID3 Show Preset fields & cover artwork
        self.id3_preview_frame = QFrame(id3_box)
        self.id3_preview_frame.setFrameShape(QFrame.Shape.StyledPanel)
        self.id3_preview_frame.setStyleSheet(
            "QFrame { background-color: rgba(148, 163, 184, 0.08); "
            "border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 4px; }"
        )
        preview_layout = QHBoxLayout(self.id3_preview_frame)
        preview_layout.setContentsMargins(8, 6, 8, 6)
        preview_layout.setSpacing(10)

        try:
            from theme_tokens import get_active_theme_mode
            _theme_mode = get_active_theme_mode("dark")
        except Exception:
            _theme_mode = "dark"
        if _theme_mode == "light":
            _preview_fg, _thumb_fg = "#334155", "#475569"
        elif _theme_mode == "high_contrast":
            _preview_fg, _thumb_fg = "#ffffff", "#e2e8f0"
        else:
            _preview_fg, _thumb_fg = "#cbd5e1", "#94a3b8"

        self.id3_cover_thumb_lbl = QLabel("No art", self.id3_preview_frame)
        self.id3_cover_thumb_lbl.setMinimumSize(48, 48)
        self.id3_cover_thumb_lbl.setMaximumSize(64, 64)
        self.id3_cover_thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.id3_cover_thumb_lbl.setStyleSheet(
            f"color: {_thumb_fg}; font-size: 10px; border: 1px solid rgba(148, 163, 184, 0.28); border-radius: 3px;"
        )
        preview_layout.addWidget(self.id3_cover_thumb_lbl)

        self.id3_preview_lbl = QLabel(
            "No ID3 Show Preset linked — project ID3 tags stay per-episode.",
            self.id3_preview_frame,
        )
        self.id3_preview_lbl.setWordWrap(True)
        self.id3_preview_lbl.setStyleSheet(f"color: {_preview_fg}; font-size: 11px; border: none; background: transparent;")
        preview_layout.addWidget(self.id3_preview_lbl, 1)
        id3_layout.addWidget(self.id3_preview_frame)

        id3_note = QLabel(
            "Tip: For shows with rotating hosts, leave Artist blank in the ID3 Show Preset so only "
            "Album/Show, Genre, Publisher, and Cover Art are pre-filled.",
            id3_box,
        )
        id3_note.setWordWrap(True)
        id3_note.setStyleSheet("color: #94a3b8; font-size: 11px;")
        id3_layout.addWidget(id3_note)

        body_layout.addWidget(id3_box)

        # 4. WordPress Publishing Defaults (Optional; reads QSettings cache only — no plugins/ import)
        wp_box = QGroupBox("WordPress Publishing Defaults (Optional)", body)
        wp_layout = QVBoxLayout(wp_box)
        wp_layout.setSpacing(8)

        cached_wp = read_cached_wp_metadata(self._settings_store)
        self._cached_wp_categories: List[Dict[str, Any]] = cached_wp["categories"]
        self._cached_wp_authors: List[Dict[str, Any]] = cached_wp["authors"]
        self._cached_wp_feeds: List[Dict[str, Any]] = cached_wp["podcast_feeds"]

        # Categories
        cat_lbl = QLabel("Default Categories (leave all unchecked to leave per-episode):", wp_box)
        wp_layout.addWidget(cat_lbl)
        self.wp_cat_list = QListWidget(wp_box)
        self.wp_cat_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.wp_cat_list.setMaximumHeight(105)
        self.wp_cat_list.setMinimumHeight(72)
        for cat in self._cached_wp_categories:
            cid = cat.get("id")
            cname = str(cat.get("name") or "").strip()
            if not cname:
                continue
            item = QListWidgetItem(cname)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, {"id": cid, "name": cname})
            self.wp_cat_list.addItem(item)
        wp_layout.addWidget(self.wp_cat_list)

        self.wp_cat_fallback_edit = QLineEdit(wp_box)
        self.wp_cat_fallback_edit.setPlaceholderText(
            "Optional category names (comma-separated) if WordPress categories are not cached yet"
        )
        wp_layout.addWidget(self.wp_cat_fallback_edit)
        if self._cached_wp_categories:
            self.wp_cat_fallback_edit.setVisible(False)
        else:
            self.wp_cat_list.setVisible(False)

        # Authors
        auth_lbl = QLabel("Default Authors (leave unchecked for shows with rotating hosts):", wp_box)
        wp_layout.addWidget(auth_lbl)
        self.wp_author_list = QListWidget(wp_box)
        self.wp_author_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.wp_author_list.setMaximumHeight(95)
        self.wp_author_list.setMinimumHeight(68)
        for auth in self._cached_wp_authors:
            aname = str(auth.get("name") or auth.get("display_name") or "").strip()
            if not aname:
                continue
            item = QListWidgetItem(aname)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, dict(auth))
            self.wp_author_list.addItem(item)
        wp_layout.addWidget(self.wp_author_list)

        self.wp_author_fallback_edit = QLineEdit(wp_box)
        self.wp_author_fallback_edit.setPlaceholderText(
            "Optional author names (comma-separated, leave blank for rotating hosts)"
        )
        wp_layout.addWidget(self.wp_author_fallback_edit)
        if self._cached_wp_authors:
            self.wp_author_fallback_edit.setVisible(False)
        else:
            self.wp_author_list.setVisible(False)

        # Tags & Podcast Series
        wp_form = QFormLayout()
        wp_form.setSpacing(6)

        self.wp_tags_edit = QLineEdit(wp_box)
        self.wp_tags_edit.setPlaceholderText("e.g., news, daily-brief (optional, comma-separated)")
        wp_form.addRow("Default Tags:", self.wp_tags_edit)

        self.wp_podcast_mode_combo = QComboBox(wp_box)
        self.wp_podcast_mode_combo.addItem("(Leave unchanged)", None)
        self.wp_podcast_mode_combo.addItem("Mark as Podcast Episode", True)
        self.wp_podcast_mode_combo.addItem("Not a Podcast Episode", False)
        self.wp_podcast_mode_combo.currentIndexChanged.connect(lambda _idx: self._sync_podcast_feed_enabled())
        wp_form.addRow("Podcast Episode:", self.wp_podcast_mode_combo)

        self.wp_podcast_feed_combo = QComboBox(wp_box)
        self.wp_podcast_feed_combo.addItem("(Leave unchanged)", None)
        for feed in self._cached_wp_feeds:
            fname = str(feed.get("name") or "").strip()
            fslug = str(feed.get("slug") or "").strip()
            fid = feed.get("id")
            if fname or fslug:
                self.wp_podcast_feed_combo.addItem(
                    fname or fslug,
                    {"id": fid, "slug": fslug, "name": fname or fslug},
                )
        wp_form.addRow("Podcast Series / Feed:", self.wp_podcast_feed_combo)

        wp_layout.addLayout(wp_form)

        if not (self._cached_wp_categories or self._cached_wp_authors or self._cached_wp_feeds):
            cache_note = QLabel(
                "Tip: Open Export Center > WordPress and refresh WordPress metadata once to pick "
                "categories, authors, and podcast feeds from checkboxes here.",
                wp_box,
            )
            cache_note.setWordWrap(True)
            cache_note.setStyleSheet("color: #94a3b8; font-size: 11px;")
            wp_layout.addWidget(cache_note)

        body_layout.addWidget(wp_box)
        body_layout.addStretch()

        scroll.setWidget(body)
        root_layout.addWidget(scroll, 1)

        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        btn_box.accepted.connect(self._on_accept)
        btn_box.rejected.connect(self.reject)
        root_layout.addWidget(btn_box)

        self._refresh_id3_presets_combo()

    def _refresh_id3_presets_combo(self, select_name: str = "") -> None:
        current = select_name or str(self.id3_preset_combo.currentData() or "")
        presets = load_id3_presets()
        self.id3_preset_combo.blockSignals(True)
        self.id3_preset_combo.clear()
        self.id3_preset_combo.addItem("(Leave unchanged)", "")
        for name in presets.keys():
            self.id3_preset_combo.addItem(name, name)
        if current:
            idx = self.id3_preset_combo.findData(current)
            if idx < 0:
                self.id3_preset_combo.addItem(f"{current} (missing preset)", current)
                idx = self.id3_preset_combo.count() - 1
            self.id3_preset_combo.setCurrentIndex(idx)
        self.id3_preset_combo.blockSignals(False)
        self._update_id3_preset_preview()

    def _browse_export_dir(self) -> None:
        start_dir = self.export_dir_edit.text().strip() or os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(self, "Select Default Output Folder", start_dir)
        if chosen:
            self.export_dir_edit.setText(chosen)

    def _sync_podcast_feed_enabled(self) -> None:
        if not hasattr(self, "wp_podcast_feed_combo") or not hasattr(self, "wp_podcast_mode_combo"):
            return
        is_not_podcast = self.wp_podcast_mode_combo.currentData() is False
        self.wp_podcast_feed_combo.setEnabled(not is_not_podcast)

    def _update_id3_preset_preview(self) -> None:
        if not hasattr(self, "id3_preview_lbl") or not hasattr(self, "id3_cover_thumb_lbl"):
            return
        preset_name = str(self.id3_preset_combo.currentData() or "").strip()
        if hasattr(self, "edit_id3_presets_btn"):
            btn_lbl = "Edit ID3 Preset..." if preset_name else "New ID3 Preset..."
            try:
                from ui_i18n import get_ui_language, tr_ui

                btn_lbl = tr_ui(btn_lbl, get_ui_language(self.parent()))
            except Exception:
                pass
            self.edit_id3_presets_btn.setText(btn_lbl)
        self.id3_cover_thumb_lbl.setPixmap(QPixmap())
        self.id3_cover_thumb_lbl.setText("No art")
        if not preset_name:
            self.id3_preview_lbl.setText("No ID3 Show Preset linked — project ID3 tags stay per-episode.")
            return
        presets = load_id3_presets()
        preset = presets.get(preset_name)
        if preset is None:
            cf = preset_name.casefold()
            for k, v in presets.items():
                if k.casefold() == cf:
                    preset = v
                    break
        if preset is None:
            self.id3_preview_lbl.setText(
                f"Linked ID3 Show Preset '{preset_name}' was not found. Click 'New / Edit ID3 Preset...' to recreate it."
            )
            return
        field_bits: List[str] = []
        for key, label in (
            ("album", "Album"),
            ("artist", "Artist"),
            ("genre", "Genre"),
            ("publisher", "Publisher"),
            ("composer", "Composer"),
            ("comment", "Comment"),
        ):
            val = str(preset.get(key) or "").strip()
            if val:
                shown = val if len(val) <= 38 else val[:35] + "..."
                field_bits.append(f"{label}: {shown}")
            elif key == "artist":
                field_bits.append("Artist: (per-episode)")
        cover_bytes = preset.get("cover_bytes")
        if cover_bytes:
            pix = QPixmap()
            if pix.loadFromData(bytes(cover_bytes)):
                scaled = pix.scaled(
                    44,
                    44,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.id3_cover_thumb_lbl.setText("")
                self.id3_cover_thumb_lbl.setPixmap(scaled)
                field_bits.append("Cover art embedded")
        self.id3_preview_lbl.setText(
            " · ".join(field_bits) if field_bits else "This ID3 Show Preset has no fields populated yet."
        )

    def _open_id3_presets_editor(self) -> None:
        try:
            from id3_editor import ID3TagEditorDialog

            dlg = ID3TagEditorDialog(
                parent=self,
                suggested_preset_name=self.name_edit.text().strip(),
                preset_mode=True,
                initial_preset_name=str(self.id3_preset_combo.currentData() or "").strip(),
            )
            dlg.exec()
            self._refresh_id3_presets_combo(select_name=getattr(dlg, "last_saved_preset_name", ""))
        except Exception as exc:
            QMessageBox.warning(self, "ID3 Editor Error", f"Could not open ID3 Tag Editor:\n{exc}")

    def _populate_from_profile(self, profile: Dict[str, Any]) -> None:
        norm = normalize_show_profile(profile)
        self.name_edit.setText(norm["name"])

        mp3_idx = self.mp3_quality_combo.findData(norm["mp3_quality"])
        if mp3_idx >= 0:
            self.mp3_quality_combo.setCurrentIndex(mp3_idx)

        ch_val = norm["embed_mp3_chapters"]
        for i in range(self.mp3_chapters_combo.count()):
            if self.mp3_chapters_combo.itemData(i) is ch_val:
                self.mp3_chapters_combo.setCurrentIndex(i)
                break

        self.export_dir_edit.setText(norm["export_dir"])
        self.filename_prefix_edit.setText(norm["filename_prefix"])
        self._refresh_id3_presets_combo(select_name=norm["id3_preset_name"])

        wp = norm["wordpress"]
        # Categories
        cat_ids = set(wp.get("category_ids") or [])
        cat_names_cf = {n.casefold() for n in (wp.get("category_names") or [])}
        if self._cached_wp_categories:
            for i in range(self.wp_cat_list.count()):
                item = self.wp_cat_list.item(i)
                data = item.data(Qt.ItemDataRole.UserRole) or {}
                cid = data.get("id")
                cname = str(data.get("name") or "")
                matched = (cid is not None and int(cid) in cat_ids) or (cname.casefold() in cat_names_cf)
                item.setCheckState(Qt.CheckState.Checked if matched else Qt.CheckState.Unchecked)
        else:
            self.wp_cat_fallback_edit.setText(", ".join(wp.get("category_names") or []))

        # Authors
        auth_ids = set(wp.get("author_ids") or [])
        auth_tids = set(wp.get("author_term_ids") or [])
        auth_names_cf = {n.casefold() for n in (wp.get("author_names") or [])}
        if self._cached_wp_authors:
            for i in range(self.wp_author_list.count()):
                item = self.wp_author_list.item(i)
                data = item.data(Qt.ItemDataRole.UserRole) or {}
                aid = data.get("id")
                tid = data.get("term_id")
                aname = str(data.get("name") or data.get("display_name") or "")
                matched = (
                    (aid is not None and int(aid) in auth_ids)
                    or (tid is not None and int(tid) in auth_tids)
                    or (aname.casefold() in auth_names_cf)
                )
                item.setCheckState(Qt.CheckState.Checked if matched else Qt.CheckState.Unchecked)
        else:
            self.wp_author_fallback_edit.setText(", ".join(wp.get("author_names") or []))

        # Tags
        self.wp_tags_edit.setText(", ".join(wp.get("tags") or []))

        # Podcast episode toggle
        is_pod = wp.get("is_podcast")
        for i in range(self.wp_podcast_mode_combo.count()):
            if self.wp_podcast_mode_combo.itemData(i) is is_pod:
                self.wp_podcast_mode_combo.setCurrentIndex(i)
                break

        # Podcast feed
        saved_fids = set(wp.get("podcast_feed_ids") or [])
        saved_fslugs = {s.casefold() for s in (wp.get("podcast_feeds") or [])}
        saved_fnames = {s.casefold() for s in (wp.get("podcast_feed_names") or [])}
        matched_feed_idx = 0
        for i in range(1, self.wp_podcast_feed_combo.count()):
            fd = self.wp_podcast_feed_combo.itemData(i)
            if not isinstance(fd, dict):
                continue
            fid = fd.get("id")
            fslug = str(fd.get("slug") or "").casefold()
            fname = str(fd.get("name") or "").casefold()
            if (
                (fid is not None and int(fid) in saved_fids)
                or (fslug and fslug in saved_fslugs)
                or (fname and fname in saved_fnames)
            ):
                matched_feed_idx = i
                break
        if matched_feed_idx == 0 and (saved_fslugs or saved_fnames or saved_fids):
            fallback_label = (
                (wp.get("podcast_feed_names") or [""])[0]
                or (wp.get("podcast_feeds") or [""])[0]
                or f"Feed #{(wp.get('podcast_feed_ids') or [0])[0]}"
            )
            self.wp_podcast_feed_combo.addItem(
                fallback_label,
                {
                    "id": (wp.get("podcast_feed_ids") or [None])[0],
                    "slug": (wp.get("podcast_feeds") or [""])[0],
                    "name": fallback_label,
                },
            )
            matched_feed_idx = self.wp_podcast_feed_combo.count() - 1
        self.wp_podcast_feed_combo.setCurrentIndex(matched_feed_idx)
        self._sync_podcast_feed_enabled()

    def collect_profile(self) -> Dict[str, Any]:
        """Collect current form fields into a normalized Show Profile dict."""
        cat_ids: List[int] = []
        cat_names: List[str] = []
        if self._cached_wp_categories:
            for i in range(self.wp_cat_list.count()):
                item = self.wp_cat_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    data = item.data(Qt.ItemDataRole.UserRole) or {}
                    if data.get("id") is not None:
                        try:
                            cat_ids.append(int(data["id"]))
                        except (TypeError, ValueError):
                            pass
                    if data.get("name"):
                        cat_names.append(str(data["name"]))
        else:
            raw_cats = self.wp_cat_fallback_edit.text().strip()
            if raw_cats:
                cat_names = [c.strip() for c in raw_cats.split(",") if c.strip()]
            init_wp = self._initial_profile.get("wordpress") or {}
            init_cat_names_cf = [str(n).strip().casefold() for n in (init_wp.get("category_names") or []) if str(n).strip()]
            cur_cat_names_cf = [str(n).strip().casefold() for n in cat_names if str(n).strip()]
            if init_cat_names_cf and cur_cat_names_cf == init_cat_names_cf:
                cat_ids = list(init_wp.get("category_ids") or [])

        author_ids: List[int] = []
        author_term_ids: List[int] = []
        author_names: List[str] = []
        if self._cached_wp_authors:
            for i in range(self.wp_author_list.count()):
                item = self.wp_author_list.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    data = item.data(Qt.ItemDataRole.UserRole) or {}
                    if data.get("id") is not None:
                        try:
                            aid = int(data["id"])
                            if aid > 0:
                                author_ids.append(aid)
                        except (TypeError, ValueError):
                            pass
                    if data.get("term_id") is not None:
                        try:
                            tid = int(data["term_id"])
                            if tid > 0:
                                author_term_ids.append(tid)
                        except (TypeError, ValueError):
                            pass
                    aname = str(data.get("name") or data.get("display_name") or "").strip()
                    if aname:
                        author_names.append(aname)
        else:
            raw_auths = self.wp_author_fallback_edit.text().strip()
            if raw_auths:
                author_names = [a.strip() for a in raw_auths.split(",") if a.strip()]
            init_wp = self._initial_profile.get("wordpress") or {}
            init_auth_names_cf = [str(n).strip().casefold() for n in (init_wp.get("author_names") or []) if str(n).strip()]
            cur_auth_names_cf = [str(n).strip().casefold() for n in author_names if str(n).strip()]
            if init_auth_names_cf and cur_auth_names_cf == init_auth_names_cf:
                author_ids = list(init_wp.get("author_ids") or [])
                author_term_ids = list(init_wp.get("author_term_ids") or [])

        tags = [t.strip() for t in self.wp_tags_edit.text().split(",") if t.strip()]

        podcast_feed_ids: List[int] = []
        podcast_feeds: List[str] = []
        podcast_feed_names: List[str] = []
        feed_data = self.wp_podcast_feed_combo.currentData()
        if isinstance(feed_data, dict):
            fid = feed_data.get("id")
            if fid is not None:
                try:
                    if int(fid) > 0:
                        podcast_feed_ids.append(int(fid))
                except (TypeError, ValueError):
                    pass
            fslug = str(feed_data.get("slug") or "").strip()
            if fslug:
                podcast_feeds.append(fslug)
            fname = str(feed_data.get("name") or "").strip()
            if fname:
                podcast_feed_names.append(fname)

        return normalize_show_profile(
            {
                "name": self.name_edit.text().strip(),
                "mp3_quality": str(self.mp3_quality_combo.currentData() or ""),
                "embed_mp3_chapters": self.mp3_chapters_combo.currentData(),
                "export_dir": self.export_dir_edit.text().strip(),
                "filename_prefix": self.filename_prefix_edit.text().strip(),
                "id3_preset_name": str(self.id3_preset_combo.currentData() or ""),
                "wordpress": {
                    "category_ids": cat_ids,
                    "category_names": cat_names,
                    "tags": tags,
                    "author_ids": author_ids,
                    "author_term_ids": author_term_ids,
                    "author_names": author_names,
                    "is_podcast": self.wp_podcast_mode_combo.currentData(),
                    "podcast_feed_ids": podcast_feed_ids,
                    "podcast_feeds": podcast_feeds,
                    "podcast_feed_names": podcast_feed_names,
                },
            }
        )

    def _on_accept(self) -> None:
        profile = self.collect_profile()
        if not profile["name"]:
            QMessageBox.warning(self, "Profile Name Required", "Please enter a name for this Show Profile.")
            self.name_edit.setFocus()
            return
        if profile["name"].casefold() in self._existing_names:
            QMessageBox.warning(
                self,
                "Duplicate Profile Name",
                f"A Show Profile named '{profile['name']}' already exists. Please choose a different name.",
            )
            self.name_edit.setFocus()
            return
        self._result_profile = profile
        self.accept()

    def get_profile(self) -> Optional[Dict[str, Any]]:
        """Return the accepted normalized Show Profile, or None if cancelled."""
        return dict(self._result_profile) if self._result_profile is not None else None


__all__ = ["ShowProfileEditorDialog"]
