"""Unified Export Dialog for Radio & TV Story Segmenter.

Dynamically discovers export destinations from enabled plugins via PluginManager.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PySide6.QtCore import Qt, QSettings, QEvent
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDialog,
        QFileDialog,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QMessageBox,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QSpinBox,
        QSplitter,
        QStackedWidget,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False
    Qt = None
    QSettings = None
    QDialog = object

from prs_shared import (
    INTERNAL_APP_ID,
    CollapsibleSection,
    format_time,
    safe_filename,
    make_dialog_maximizable,
    get_story_vocabulary,
)
from core_utils import apply_window_titlebar_theme, get_active_theme_mode
from plugin_base import ExportDestination
from export.reorder_dialog import (
    DEFAULT_EXPORT_DESTINATIONS_ORDER,
    _get_export_theme_mode,
    get_export_destinations_order,
    save_export_destinations_order,
    ReorderExportDestinationsDialog,
)
from export.story_selector import ExportStorySelectorSidebar
from export.show_profile_bar import (
    apply_default_show_profile_on_open,
    attach_show_profile_controls,
    refresh_show_profiles_combo,
    select_show_profile_in_dialog,
)


class UnifiedExportDialog(QDialog):
    """Unified Export Center supporting Local Files and dynamic plugin destinations."""

    def __init__(self, main_window: Any, initial_scope: Optional[str] = None, initial_dest: Optional[str] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.main_window = main_window
        self._is_floating = True
        self._stay_on_top = False
        self._syncing_from_main = False
        self.setWindowTitle("Export")
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        # Avoid QSizeGrip on top-level windows: Qt6 + qdarktheme size-grip rules can occlude lower-right buttons when unmaximized
        self.setSizeGripEnabled(False)
        self.setMinimumWidth(860)
        self.setMinimumHeight(560)
        self.resize(960, 700)
        apply_window_titlebar_theme(self)

        self._dest_entries: List[Dict[str, Any]] = []
        self._plugin_destinations: List[Tuple[QRadioButton, ExportDestination, QWidget]] = []

        theme_mode = _get_export_theme_mode()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # Header bar with Sync, Float/Pin, Expand/Collapse All, and Maximize/Restore controls
        hdr_row = QHBoxLayout()
        hdr_row.setContentsMargins(2, 0, 2, 0)
        hdr_row.setSpacing(6)
        hdr_label = QLabel("<b>Unified Export Center</b>")
        hdr_label.setWordWrap(False)
        if theme_mode == "light":
            hdr_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #22262c;")
            b_bg, b_fg, b_bd, h_bg, h_fg, a_bg, a_fg = "#e3e6ea", "#22262c", "#b6bcc4", "#d0d4d9", "#22262c", "#0284c7", "#ffffff"
        elif theme_mode == "high_contrast":
            hdr_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #ffffff;")
            b_bg, b_fg, b_bd, h_bg, h_fg, a_bg, a_fg = "#000000", "#ffffff", "#ffffff", "#1a1a1a", "#ffff00", "#ffffff", "#000000"
        else:
            hdr_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #f1f5f9;")
            b_bg, b_fg, b_bd, h_bg, h_fg, a_bg, a_fg = "#1e293b", "#94a3b8", "#334155", "#334155", "#f1f5f9", "#0284c7", "#ffffff"

        hdr_btn_qss = (
            f"QPushButton {{ background-color: {b_bg}; color: {b_fg}; border: 1px solid {b_bd}; border-radius: 4px; padding: 3px 10px; font-size: 11px; font-weight: 500; }}\n"
            f"QPushButton:hover {{ background-color: {h_bg}; color: {h_fg}; }}\n"
            f"QPushButton:checked {{ background-color: {a_bg}; color: {a_fg}; border-color: {a_bg}; font-weight: bold; }}"
        )
        max_btn_qss = (
            f"QPushButton {{ background-color: {b_bg}; color: {b_fg}; border: 1px solid {b_bd}; border-radius: 4px; padding: 0px; font-size: 13px; font-weight: bold; }}\n"
            f"QPushButton:hover {{ background-color: {h_bg}; color: {h_fg}; }}"
        )

        self.refresh_btn = QPushButton("Sync Transcript", self)
        self.refresh_btn.setToolTip("Refresh story excerpts and transcript changes from the main window")
        self.refresh_btn.setStyleSheet(hdr_btn_qss)
        self.refresh_btn.clicked.connect(self.refresh_from_main_window)

        self.float_btn = QPushButton("Pin on Top", self)
        self.float_btn.setCheckable(True)
        self.float_btn.setToolTip(
            "This window is non-modal so you can freely edit the transcript in the main window. "
            "Toggle 'Pin on Top' to keep this window above the main window while co-editing."
        )
        self.float_btn.setStyleSheet(hdr_btn_qss)
        self.float_btn.toggled.connect(self.toggle_float_mode)

        self.toggle_all_btn = QPushButton("▾ Collapse All")
        self.toggle_all_btn.setToolTip("Toggle expand/collapse for all sections on the current page")
        self.toggle_all_btn.setStyleSheet(hdr_btn_qss)
        self.toggle_all_btn.clicked.connect(self._toggle_all_sections)

        self.maximize_btn = QPushButton("⛶", self)
        self.maximize_btn.setToolTip("Maximize Export window")
        self.maximize_btn.setFixedSize(28, 24)
        self.maximize_btn.setStyleSheet(max_btn_qss)
        self.maximize_btn.clicked.connect(self._toggle_maximize)

        hdr_row.addWidget(hdr_label)
        hdr_row.addStretch()
        hdr_row.addWidget(self.refresh_btn)
        hdr_row.addWidget(self.float_btn)
        hdr_row.addWidget(self.toggle_all_btn)
        hdr_row.addWidget(self.maximize_btn)
        layout.addLayout(hdr_row)

        # Compact, prominent single-row Export Destination segmented bar
        self.dest_bar_widget = QWidget(self)
        self.dest_bar_layout = QHBoxLayout(self.dest_bar_widget)
        self.dest_bar_layout.setContentsMargins(0, 2, 0, 2)
        self.dest_bar_layout.setSpacing(6)
        self.dest_bar_label = QLabel("<b>Export To:</b>", self.dest_bar_widget)
        self.dest_bar_layout.addWidget(self.dest_bar_label)
        self.dest_content_layout = QHBoxLayout()
        self.dest_content_layout.setContentsMargins(0, 0, 0, 0)
        self.dest_content_layout.setSpacing(6)
        self.dest_bar_layout.addLayout(self.dest_content_layout, 1)
        self.dest_section = self.dest_bar_widget
        self.dest_button_group = QButtonGroup(self)
        self.dest_button_group.setExclusive(True)

        # Compact inline Export Scope row
        vocab = get_story_vocabulary(self.main_window)
        term_plural = vocab.plural
        self.scope_bar_widget = QWidget(self)
        scope_bar_layout = QHBoxLayout(self.scope_bar_widget)
        scope_bar_layout.setContentsMargins(0, 0, 0, 2)
        scope_bar_layout.setSpacing(8)
        scope_lbl = QLabel("<b>Export Scope:</b>", self.scope_bar_widget)
        scope_bar_layout.addWidget(scope_lbl)
        self.scope_section = self.scope_bar_widget
        self.scope_combo = QComboBox(self.scope_bar_widget)
        self.scope_combo.addItem("Custom Selection", "selected_stories")
        self.scope_combo.addItem(f"All {term_plural}", "all_stories")
        self.scope_combo.addItem("Full Episode", "full")
        self.scope_combo.addItem(f"Full Episode & All {term_plural}", "full_and_all_stories")

        valid_scopes = ("selected_stories", "all_stories", "full", "full_and_all_stories")
        if not isinstance(initial_scope, str) or initial_scope not in valid_scopes:
            initial_scope = None

        if not initial_scope:
            proj_meta = getattr(self.main_window, "project_metadata", None)
            saved_proj_scope = proj_meta.get("last_export_scope") if isinstance(proj_meta, dict) else None
            if saved_proj_scope in valid_scopes:
                initial_scope = saved_proj_scope
            else:
                settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
                saved_default_scope = str(settings.value("export_opt_default_scope", "") or "").strip()
                if saved_default_scope in valid_scopes:
                    initial_scope = saved_default_scope

        idx = self.scope_combo.findData(initial_scope) if initial_scope else -1
        if idx >= 0:
            self.scope_combo.setCurrentIndex(idx)
        else:
            selected_rows = getattr(self.main_window, "current_selected_story_indices", [])
            if selected_rows:
                self.scope_combo.setCurrentIndex(0)
            elif getattr(self.main_window, "stories", []):
                self.scope_combo.setCurrentIndex(1)
            else:
                self.scope_combo.setCurrentIndex(2)

        scope_bar_layout.addWidget(self.scope_combo, 1)
        attach_show_profile_controls(
            self,
            self.scope_bar_widget,
            scope_bar_layout,
            btn_qss=hdr_btn_qss,
        )
        layout.addWidget(self.dest_bar_widget)
        layout.addWidget(self.scope_bar_widget)

        # Stacked Widget for Destinations paired with checkable Selected-Stories Sidebar
        self.export_body_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.export_body_splitter.setChildrenCollapsible(False)
        self.story_selector_sidebar = ExportStorySelectorSidebar(self.main_window, parent=self)
        self.story_selector_sidebar.setVisible(False)
        self.story_selector_sidebar.selection_changed.connect(self._on_export_story_selection_changed)
        self.story_selector_sidebar.full_episode_toggled.connect(self._on_export_full_episode_toggled)
        self.story_selector_sidebar.story_activated.connect(self._on_export_story_activated)
        self.stacked_widget = QStackedWidget()
        self.export_body_splitter.addWidget(self.story_selector_sidebar)
        self.export_body_splitter.addWidget(self.stacked_widget)
        self.export_body_splitter.setStretchFactor(0, 0)
        self.export_body_splitter.setStretchFactor(1, 1)
        self.export_body_splitter.setSizes([230, 680])

        # Bottom Buttons & Actions initialized early to prevent AttributeError during destination setup
        self.export_btn = QPushButton("Export Files...")
        self.export_btn.setDefault(True)
        self.save_defaults_btn = QPushButton("Save Options as Default")
        self.save_defaults_btn.setToolTip("Save the current export options as the default for future exports.")
        self.cancel_btn = QPushButton("Cancel")

        # Build Destination Toggle Buttons and Pages
        self.radio_local = QPushButton("Local Files (Media && Transcripts)")
        self.radio_local.setCheckable(True)
        self.local_page = self._create_local_page()
        self.stacked_widget.addWidget(self.local_page)

        self.radio_timeline = QPushButton("Timeline && DAW Interchange")
        self.radio_timeline.setCheckable(True)
        self.timeline_page = self._create_timeline_page()
        self.stacked_widget.addWidget(self.timeline_page)

        self._build_destinations_layout()

        layout.addWidget(self.export_body_splitter, 1)

        self.scope_combo.currentIndexChanged.connect(self._on_scope_changed)
        self._on_scope_changed()

        # Bottom Buttons layout
        btns = QHBoxLayout()
        btns.addWidget(self.save_defaults_btn)
        btns.addStretch()
        btns.addWidget(self.export_btn)
        btns.addWidget(self.cancel_btn)
        layout.addLayout(btns)

        self.save_defaults_btn.clicked.connect(lambda: self.save_options_to_settings(as_default=True))
        self.cancel_btn.clicked.connect(self.reject)
        self.export_btn.clicked.connect(self._handle_accept)

        self._load_saved_options()

        # Handle initial_dest routing
        proj_meta = getattr(self.main_window, "project_metadata", None)
        if not initial_dest and isinstance(proj_meta, dict):
            initial_dest = proj_meta.get("last_export_dest")
        if not initial_dest:
            settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
            saved_default_dest = str(settings.value("export_opt_default_dest", "") or "").strip()
            if saved_default_dest:
                initial_dest = saved_default_dest
        if initial_dest:
            for entry in self._dest_entries:
                if entry["id"] == initial_dest:
                    entry["radio"].setChecked(True)
                    break

        self._on_dest_changed()
        apply_default_show_profile_on_open(self)

    def refresh_show_profiles(self, select_name: Optional[str] = None) -> None:
        """Refresh the Show Profile selector dropdown from disk."""
        refresh_show_profiles_combo(self, select_name=select_name, apply_if_default=False)

    def select_show_profile(self, profile_name: str, *, apply_defaults: bool = True) -> Dict[str, Any]:
        """Select (and optionally apply) a named Show Profile in the Export Center."""
        return select_show_profile_in_dialog(self, profile_name, apply_defaults=apply_defaults)

    def showEvent(self, event):
        super().showEvent(event)
        apply_window_titlebar_theme(self)

    def _build_destinations_layout(self):
        """Construct destination radio buttons in customized user order."""
        # Clear existing buttons in dest_content_layout
        while self.dest_content_layout.count():
            item = self.dest_content_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        # Discover plugin destinations
        plugin_mgr = getattr(self.main_window, "plugin_manager", None)
        registered_dests: List[ExportDestination] = []
        if plugin_mgr and hasattr(plugin_mgr, "get_export_destinations"):
            registered_dests = plugin_mgr.get_export_destinations()

        # Prepare registry of all available destinations
        # Format: {"id": str, "title": str, "radio": QRadioButton, "page": QWidget, "dest_obj": Optional[ExportDestination]}
        raw_entries = []
        
        # Local
        raw_entries.append({
            "id": "local",
            "title": "Local Files (Media && Transcripts)",
            "clean_title": "Local Files (Media & Transcripts)",
            "radio": self.radio_local,
            "page": self.local_page,
            "dest_obj": None,
        })

        # Timeline & DAW Interchange
        raw_entries.append({
            "id": "timeline",
            "title": "Timeline && DAW Interchange",
            "clean_title": "Timeline & DAW Interchange",
            "radio": self.radio_timeline,
            "page": self.timeline_page,
            "dest_obj": None,
        })

        # Plugin destinations
        self._plugin_destinations = []
        for dest in registered_dests:
            # Check if page already exists or create new
            page = None
            dest_obj = dest
            for entry in getattr(self, "_dest_entries", []):
                if entry["id"] == dest.id:
                    if entry.get("page"):
                        page = entry["page"]
                    if entry.get("dest_obj"):
                        dest_obj = entry["dest_obj"]
                    break

            if page is None:
                try:
                    page = dest.create_widget(self.stacked_widget, self.main_window)
                    if page is not None:
                        self.stacked_widget.addWidget(page)
                    else:
                        continue
                except Exception as exc:
                    print(f"[EXPORT] Warning: Failed to initialize export destination '{getattr(dest_obj, 'id', 'unknown')}': {exc}")
                    continue
            else:
                # Guarantee destination instance references the existing page
                if hasattr(dest_obj, "tab_widget") and dest_obj.tab_widget is None:
                    dest_obj.tab_widget = page
                if hasattr(dest, "tab_widget") and dest.tab_widget is None:
                    dest.tab_widget = page
                if hasattr(dest_obj, "widget") and getattr(dest_obj, "widget", None) is None:
                    try:
                        dest_obj.widget = page
                    except Exception:
                        pass
                if hasattr(dest, "widget") and getattr(dest, "widget", None) is None:
                    try:
                        dest.widget = page
                    except Exception:
                        pass

            clean_t = dest_obj.title.replace("&&", "&")
            radio = QPushButton(clean_t.replace("&", "&&"))
            radio.setCheckable(True)
            raw_entries.append({
                "id": dest_obj.id,
                "title": clean_t,
                "clean_title": clean_t,
                "radio": radio,
                "page": page,
                "dest_obj": dest_obj,
            })
            self._plugin_destinations.append((radio, dest_obj, page))

        # Order entries according to user preferences
        order = get_export_destinations_order()
        order_index_map = {d_id: i for i, d_id in enumerate(order)}

        def _sort_key(e):
            return order_index_map.get(e["id"], 999)

        sorted_entries = sorted(raw_entries, key=_sort_key)
        self._dest_entries = sorted_entries

        # Add styled segmented toggle buttons to single top row
        dest_theme_mode = _get_export_theme_mode()
        if dest_theme_mode == "light":
            seg_qss = (
                "QPushButton { background-color: #e3e6ea; color: #22262c; border: 1px solid #b6bcc4; "
                "border-radius: 5px; padding: 6px 12px; font-size: 11px; font-weight: 600; }\n"
                "QPushButton:hover { background-color: #d0d4d9; }\n"
                "QPushButton:checked { background-color: #0284c7; color: #ffffff; border-color: #0284c7; }"
            )
        elif dest_theme_mode == "high_contrast":
            seg_qss = (
                "QPushButton { background-color: #000000; color: #ffffff; border: 1px solid #ffffff; "
                "border-radius: 5px; padding: 6px 12px; font-size: 11px; font-weight: 600; }\n"
                "QPushButton:hover { background-color: #1a1a1a; color: #ffff00; }\n"
                "QPushButton:checked { background-color: #ffff00; color: #000000; border-color: #ffff00; }"
            )
        else:
            seg_qss = (
                "QPushButton { background-color: #1e293b; color: #cbd5e1; border: 1px solid #334155; "
                "border-radius: 5px; padding: 6px 12px; font-size: 11px; font-weight: 600; }\n"
                "QPushButton:hover { background-color: #334155; color: #f8fafc; }\n"
                "QPushButton:checked { background-color: #0284c7; color: #ffffff; border-color: #38bdf8; }"
            )
        for entry in sorted_entries:
            radio = entry["radio"]
            radio.setStyleSheet(seg_qss)
            self.dest_button_group.addButton(radio)
            self.dest_content_layout.addWidget(radio)
            radio.toggled.connect(self._on_dest_changed)
        self.dest_content_layout.addStretch(1)

        # Add Reorder Button
        self.reorder_dests_btn = QPushButton("⇅ Reorder…")
        self.reorder_dests_btn.setToolTip("Customize the display order of export destinations")
        if dest_theme_mode == "light":
            self.reorder_dests_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #2e74b5;
                    border: 1px solid #2e74b5;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #2e74b5;
                    color: #ffffff;
                }
            """)
        elif dest_theme_mode == "high_contrast":
            self.reorder_dests_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #ffff00;
                    border: 1px solid #ffff00;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #ffff00;
                    color: #000000;
                }
            """)
        else:
            self.reorder_dests_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #0284c7;
                    border: 1px solid #0284c7;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #0284c7;
                    color: #ffffff;
                }
            """)
        self.reorder_dests_btn.clicked.connect(self._on_reorder_destinations)
        self.dest_content_layout.addWidget(
            self.reorder_dests_btn, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        # Select first destination if none selected
        if not any(e["radio"].isChecked() for e in sorted_entries):
            sorted_entries[0]["radio"].setChecked(True)

    def _on_reorder_destinations(self):
        """Open reorder dialog and rebuild layout on change."""
        available = [(e["id"], e["clean_title"]) for e in self._dest_entries]
        dlg = ReorderExportDestinationsDialog(self, available_dests=available)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            # Remember currently checked ID
            current_id = "local"
            for e in self._dest_entries:
                if e["radio"].isChecked():
                    current_id = e["id"]
                    break

            self._build_destinations_layout()

            # Restore checked ID
            for e in self._dest_entries:
                if e["id"] == current_id:
                    e["radio"].setChecked(True)
                    break
            self._on_dest_changed()

    def _create_local_page(self) -> QWidget:
        local_page = QWidget()
        local_page_layout = QVBoxLayout(local_page)
        local_page_layout.setContentsMargins(0, 0, 0, 0)

        local_scroll = QScrollArea()
        local_scroll.setWidgetResizable(True)
        local_scroll.setFrameShape(QFrame.Shape.NoFrame)
        local_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        local_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        local_scroll_content = QWidget()
        local_layout = QVBoxLayout(local_scroll_content)
        local_layout.setContentsMargins(2, 2, 2, 2)
        local_layout.setSpacing(10)

        self.formats_section = CollapsibleSection("Export Formats", self, is_expanded=True, subtitle="TXT, DOCX, PDF, Media...")
        self.cb_txt = QCheckBox("Text transcript (.txt)")
        self.cb_docx = QCheckBox("Word document (.docx)")
        self.cb_pdf = QCheckBox("PDF document (.pdf)")
        self.cb_srt = QCheckBox("SubRip subtitles (.srt)")
        self.cb_vtt = QCheckBox("WebVTT subtitles (.vtt)")
        self.cb_cue = QCheckBox("CUE sheet (.cue)")
        self.cb_tracklist = QCheckBox("Tracklist / YouTube Chapters (.txt)")
        self.cb_rpp = QCheckBox("Cockos REAPER project (.rpp)")
        self.cb_edl = QCheckBox("Samplitude EDL v1.5 (.edl)")
        self.cb_audacity = QCheckBox("Audacity label track (.txt)")
        self.cb_audition_xml = QCheckBox("Adobe Audition / FCP XML (.xml)")
        self.cb_daw_csv = QCheckBox("Universal DAW marker list (.csv)")

        audio_file = getattr(self.main_window, "audio_file", None)
        media_ext = Path(audio_file).suffix.lower() if audio_file else "media"
        self.cb_media = QCheckBox(f"Media clip ({media_ext})")

        self.cb_apply_fades = QCheckBox("Apply audio fade-in && fade-out")
        self.cb_apply_fades.setToolTip("Renders smooth audio fade ramps at start and end of exported story media clips.")
        settings = QSettings("RadioTVStorySegmenter", "RadioTVStorySegmenter")
        self.cb_apply_fades.setChecked(str(settings.value("export_apply_audio_fades", "true")).lower() in {"1", "true", "yes"})

        is_music_mode = getattr(self.main_window, "story_detection_mode", "") == "music"
        self.cb_txt.setChecked(not is_music_mode)
        self.cb_docx.setChecked(not is_music_mode)
        self.cb_pdf.setChecked(not is_music_mode)
        self.cb_cue.setChecked(is_music_mode)
        self.cb_tracklist.setChecked(is_music_mode)
        self.cb_rpp.setChecked(False)
        self.cb_edl.setChecked(False)
        self.cb_audacity.setChecked(False)
        self.cb_audition_xml.setChecked(False)
        self.cb_daw_csv.setChecked(False)
        self.cb_media.setChecked(audio_file is not None)
        self.cb_media.setEnabled(audio_file is not None)
        self.cb_apply_fades.setEnabled(audio_file is not None and self.cb_media.isChecked())

        self._source_media_ext = media_ext
        self.media_format_combo = QComboBox(self)
        self.media_format_combo.addItem(f"Original ({media_ext})", "original")
        if media_ext != ".mp3":
            self.media_format_combo.addItem("MP3 (.mp3)", "mp3")
        self.media_format_combo.setToolTip("Choose whether to export media in its original format or transcode to MP3 with ID3 tags.")
        self.media_format_combo.setEnabled(audio_file is not None and self.cb_media.isChecked())
        self.cb_mp3_chapters = QCheckBox("Embed MP3 Chapters", self)
        self.cb_mp3_chapters.setToolTip("Embed ID3v2.3 chapter markers (CHAP/CTOC) from story boundaries into full-episode MP3 exports")

        from export.mp3_quality import MP3_QUALITY_PRESETS, get_saved_mp3_export_quality

        self.mp3_quality_label = QLabel("MP3 Quality:", self)
        self.mp3_quality_combo = QComboBox(self)
        for _pid, _label, _bitrate, _channels in MP3_QUALITY_PRESETS:
            self.mp3_quality_combo.addItem(_label, _pid)
        _saved_mp3_q = get_saved_mp3_export_quality()
        _mp3_q_idx = self.mp3_quality_combo.findData(_saved_mp3_q)
        self.mp3_quality_combo.setCurrentIndex(_mp3_q_idx if _mp3_q_idx >= 0 else 2)
        self.mp3_quality_combo.setToolTip(
            "CBR bitrate and channel preset for MP3 exports (synced with Preferences and Show Profiles)."
        )
        self.mp3_quality_combo.currentIndexChanged.connect(
            lambda _idx: QSettings("RadioTVStorySegmenter", "RadioTVStorySegmenter").setValue(
                "mp3_export_quality", str(self.mp3_quality_combo.currentData() or "128k")
            )
        )

        def _sync_media_controls(_checked=None):
            media_on = bool(self.cb_media.isEnabled() and self.cb_media.isChecked())
            self.cb_apply_fades.setEnabled(media_on)
            self.media_format_combo.setEnabled(media_on)
            is_mp3 = (self.media_format_combo.currentData() == "mp3") or (self._source_media_ext == ".mp3")
            self.cb_mp3_chapters.setEnabled(media_on and is_mp3)
            self.mp3_quality_label.setEnabled(media_on and is_mp3)
            self.mp3_quality_combo.setEnabled(media_on and is_mp3)

        self._sync_media_controls = _sync_media_controls
        self.cb_media.toggled.connect(_sync_media_controls)
        self.media_format_combo.currentIndexChanged.connect(_sync_media_controls)
        _sync_media_controls()

        self.formats_section.add_widget(self.cb_txt)
        self.formats_section.add_widget(self.cb_docx)
        self.formats_section.add_widget(self.cb_pdf)
        self.formats_section.add_widget(self.cb_srt)
        self.formats_section.add_widget(self.cb_vtt)
        self.formats_section.add_widget(self.cb_cue)

        local_theme_mode = _get_export_theme_mode()

        tracklist_row = QHBoxLayout()
        tracklist_row.addWidget(self.cb_tracklist)
        self.copy_yt_btn = QPushButton("Copy Chapters")
        self.copy_yt_btn.setToolTip("Copy formatted YouTube chapter markers to clipboard immediately")
        if local_theme_mode == "light":
            self.copy_yt_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e3e6ea;
                    color: #2e74b5;
                    border: 1px solid #2e74b5;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #2e74b5;
                    color: #ffffff;
                }
            """)
        elif local_theme_mode == "high_contrast":
            self.copy_yt_btn.setStyleSheet("""
                QPushButton {
                    background-color: #000000;
                    color: #ffff00;
                    border: 1px solid #ffff00;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #ffff00;
                    color: #000000;
                }
            """)
        else:
            self.copy_yt_btn.setStyleSheet("""
                QPushButton {
                    background-color: #1e293b;
                    color: #38bdf8;
                    border: 1px solid #0284c7;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #0369a1;
                    color: #ffffff;
                }
            """)
        self.copy_yt_btn.clicked.connect(self._copy_youtube_chapters)
        tracklist_row.addWidget(self.copy_yt_btn)
        tracklist_row.addStretch()
        self.formats_section.add_layout(tracklist_row)

        self.formats_section.add_widget(self.cb_rpp)
        self.formats_section.add_widget(self.cb_edl)
        self.formats_section.add_widget(self.cb_audacity)
        self.formats_section.add_widget(self.cb_audition_xml)
        self.formats_section.add_widget(self.cb_daw_csv)

        unselected_row = QHBoxLayout()
        unselected_row.setSpacing(8)
        lbl_unsel = QLabel("Unselected Audio Mode:")
        if local_theme_mode == "light":
            lbl_unsel.setStyleSheet("color: #545b66; font-size: 12px; font-weight: 500;")
        elif local_theme_mode == "high_contrast":
            lbl_unsel.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 500;")
        else:
            lbl_unsel.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        unselected_row.addWidget(lbl_unsel)
        self.unselected_audio_combo = QComboBox()
        self.unselected_audio_combo.addItem("Exclude unselected audio", "exclude")
        self.unselected_audio_combo.addItem("Include unselected audio (Split Clips)", "split")
        self.unselected_audio_combo.addItem("Include unselected audio (Muted Clips)", "muted")
        self.unselected_audio_combo.setToolTip("Controls how unselected audio gaps between story segments are handled in DAW timeline exports.")
        if local_theme_mode == "light":
            self.unselected_audio_combo.setStyleSheet("""
                QComboBox {
                    background-color: #eaedf0;
                    color: #22262c;
                    border: 1px solid #b6bcc4;
                    border-radius: 4px;
                    padding: 3px 8px;
                    font-size: 12px;
                }
                QComboBox QAbstractItemView {
                    background-color: #ffffff;
                    color: #22262c;
                    selection-background-color: #2e74b5;
                    selection-color: #ffffff;
                }
            """)
        elif local_theme_mode == "high_contrast":
            self.unselected_audio_combo.setStyleSheet("""
                QComboBox {
                    background-color: #000000;
                    color: #ffffff;
                    border: 1px solid #ffffff;
                    border-radius: 4px;
                    padding: 3px 8px;
                    font-size: 12px;
                }
                QComboBox QAbstractItemView {
                    background-color: #000000;
                    color: #ffffff;
                    selection-background-color: #ffffff;
                    selection-color: #000000;
                }
            """)
        else:
            self.unselected_audio_combo.setStyleSheet("""
                QComboBox {
                    background-color: #0f172a;
                    color: #e2e8f0;
                    border: 1px solid #334155;
                    border-radius: 4px;
                    padding: 3px 8px;
                    font-size: 12px;
                }
                QComboBox QAbstractItemView {
                    background-color: #1e293b;
                    color: #e2e8f0;
                    selection-background-color: #0284c7;
                }
            """)
        unselected_row.addWidget(self.unselected_audio_combo)
        unselected_row.addStretch()
        self.formats_section.add_layout(unselected_row)

        media_row = QHBoxLayout()
        media_row.setSpacing(10)
        media_row.addWidget(self.cb_media)
        self.media_format_combo.setStyleSheet(self.unselected_audio_combo.styleSheet())
        self.mp3_quality_combo.setStyleSheet(self.unselected_audio_combo.styleSheet())
        media_row.addWidget(self.media_format_combo)
        media_row.addWidget(self.cb_apply_fades)
        media_row.addStretch()

        self.edit_id3_btn = QPushButton("Edit ID3 Tags")
        self.edit_id3_btn.setToolTip("Edit ID3 metadata tags (applied automatically to full-episode MP3 exports)")
        if local_theme_mode == "light":
            self.edit_id3_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e3e6ea;
                    color: #2e74b5;
                    border: 1px solid #2e74b5;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #2e74b5;
                    color: #ffffff;
                }
            """)
        elif local_theme_mode == "high_contrast":
            self.edit_id3_btn.setStyleSheet("""
                QPushButton {
                    background-color: #000000;
                    color: #ffff00;
                    border: 1px solid #ffff00;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #ffff00;
                    color: #000000;
                }
            """)
        else:
            self.edit_id3_btn.setStyleSheet("""
                QPushButton {
                    background-color: #1e293b;
                    color: #38bdf8;
                    border: 1px solid #0284c7;
                    border-radius: 4px;
                    padding: 2px 8px;
                    font-size: 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #0369a1;
                    color: #ffffff;
                }
            """)
        self.edit_id3_btn.clicked.connect(self._open_id3_editor)
        self.formats_section.add_layout(media_row)

        mp3_opts_row = QHBoxLayout()
        mp3_opts_row.setSpacing(10)
        mp3_opts_row.addWidget(self.edit_id3_btn)
        mp3_opts_row.addWidget(self.cb_mp3_chapters)
        mp3_opts_row.addWidget(self.mp3_quality_label)
        mp3_opts_row.addWidget(self.mp3_quality_combo)
        mp3_opts_row.addStretch()
        self.formats_section.add_layout(mp3_opts_row)
        local_layout.addWidget(self.formats_section)

        # Content & Language options
        self.content_section = CollapsibleSection("Content & Language Options", self, is_expanded=True, subtitle="Speakers, Timestamps, Comments")
        self.cb_speakers = QCheckBox("Include Speaker Labels")
        self.cb_speakers.setChecked(True)
        self.cb_color_speakers = QCheckBox("Colorize Speaker Labels")
        self.cb_color_speakers.setToolTip("Apply distinct, accessible colors to each speaker label in DOCX and PDF exports.")
        self.cb_color_speakers.setChecked(False)
        self.cb_color_speakers.setEnabled(self.cb_speakers.isChecked())
        self.cb_speakers.toggled.connect(lambda checked: self.cb_color_speakers.setEnabled(checked))
        self.cb_timestamps = QCheckBox("Include Timestamps")
        self.cb_timestamps.setChecked(False)
        self.cb_milliseconds = QCheckBox("Show Milliseconds in Timestamps")
        self.cb_milliseconds.setToolTip("Include millisecond precision (.xxx) in text document timestamps (TXT, DOCX, PDF). Uncheck for clean MM:SS formatting.")
        self.cb_milliseconds.setChecked(getattr(self.main_window, "show_milliseconds", False))
        self.cb_milliseconds.setEnabled(self.cb_timestamps.isChecked())
        self.cb_timestamps.toggled.connect(lambda checked: self.cb_milliseconds.setEnabled(checked))
        self.cb_notes = QCheckBox("Include Comments")
        self.cb_notes.setToolTip("Include transcript comments in exported DOCX and PDF documents")
        self.cb_notes.setChecked(True)
        self.cb_highlights = QCheckBox("Include Comment Highlights")
        self.cb_highlights.setToolTip("Apply visual highlights to commented sections in exported DOCX and PDF documents")
        self.cb_highlights.setChecked(True)

        src_code = self.main_window.source_language_code() if hasattr(self.main_window, "source_language_code") else "en"
        has_translation = False
        if hasattr(self.main_window, "get_spanish_translation_item"):
            trans_item = self.main_window.get_spanish_translation_item()
            if trans_item and isinstance(trans_item, dict):
                has_translation = bool(trans_item.get("segments"))

        if src_code == "es":
            self.cb_es = QCheckBox("Spanish")
            self.cb_es.setChecked(True)
            self.cb_es.setEnabled(True)

            self.cb_en = QCheckBox("English (Translated)")
            self.cb_en.setChecked(has_translation)
            self.cb_en.setEnabled(has_translation)
            if not has_translation:
                self.cb_en.setToolTip("English translation is not available for this project. Generate a translation first to enable.")
        else:
            self.cb_en = QCheckBox("English")
            self.cb_en.setChecked(True)
            self.cb_en.setEnabled(True)

            self.cb_es = QCheckBox("Spanish (Translated)")
            self.cb_es.setChecked(has_translation)
            self.cb_es.setEnabled(has_translation)
            if not has_translation:
                self.cb_es.setToolTip("Spanish translation is not available for this project. Generate a translation first to enable.")

        self.content_section.add_widget(self.cb_speakers)
        self.content_section.add_widget(self.cb_color_speakers)
        self.content_section.add_widget(self.cb_timestamps)
        self.content_section.add_widget(self.cb_milliseconds)
        self.content_section.add_widget(self.cb_notes)
        self.content_section.add_widget(self.cb_highlights)

        lang_layout = QHBoxLayout()
        lang_layout.addWidget(self.cb_en)
        lang_layout.addWidget(self.cb_es)
        lang_layout.addStretch()
        self.content_section.add_layout(lang_layout)
        local_layout.addWidget(self.content_section)

        # Location & Filename Section
        self.loc_section = CollapsibleSection("Export Location & Filename", self, is_expanded=True)
        fn_row = QHBoxLayout()
        fn_row.addWidget(QLabel("Base Filename:"))
        default_name = Path(audio_file).stem if audio_file else "export"
        self.filename_edit = QLineEdit(default_name)
        fn_row.addWidget(self.filename_edit)
        self.loc_section.add_layout(fn_row)

        self.loc_group = QButtonGroup(self)
        self.loc_radio_default = QRadioButton("Project Folder (or prompt on export)")
        self.loc_radio_custom = QRadioButton("Custom Folder:")
        self.loc_radio_default.setChecked(True)
        self.loc_group.addButton(self.loc_radio_default)
        self.loc_group.addButton(self.loc_radio_custom)
        self.loc_section.add_widget(self.loc_radio_default)

        custom_row = QHBoxLayout()
        custom_row.addWidget(self.loc_radio_custom)
        self.loc_custom_path_edit = QLineEdit()
        self.loc_custom_path_edit.setEnabled(False)
        custom_row.addWidget(self.loc_custom_path_edit, 1)
        self.loc_browse_btn = QPushButton("Browse...")
        self.loc_browse_btn.setEnabled(False)
        self.loc_browse_btn.clicked.connect(self._browse_custom_export_location)
        custom_row.addWidget(self.loc_browse_btn)
        self.loc_section.add_layout(custom_row)

        self.loc_radio_default.toggled.connect(self._on_location_radio_toggled)
        self.loc_radio_custom.toggled.connect(self._on_location_radio_toggled)
        local_layout.addWidget(self.loc_section)

        local_layout.addStretch()
        local_scroll.setWidget(local_scroll_content)
        local_page_layout.addWidget(local_scroll)
        return local_page

    def _on_location_radio_toggled(self):
        use_custom = self.loc_radio_custom.isChecked()
        self.loc_custom_path_edit.setEnabled(use_custom)
        self.loc_browse_btn.setEnabled(use_custom)

    def _browse_custom_export_location(self):
        initial = self.loc_custom_path_edit.text().strip() or str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Select Export Location", initial)
        if folder:
            self.loc_custom_path_edit.setText(folder)
            self.loc_radio_custom.setChecked(True)

    def _create_timeline_page(self) -> QWidget:
        timeline_page = QWidget()
        timeline_page_layout = QVBoxLayout(timeline_page)
        timeline_page_layout.setContentsMargins(0, 0, 0, 0)

        tl_scroll = QScrollArea()
        tl_scroll.setWidgetResizable(True)
        tl_scroll.setFrameShape(QFrame.Shape.NoFrame)
        tl_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        tl_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        tl_scroll_content = QWidget()
        tl_layout = QVBoxLayout(tl_scroll_content)
        tl_layout.setContentsMargins(2, 2, 2, 2)
        tl_layout.setSpacing(10)

        tl_theme_mode = _get_export_theme_mode()

        # 1. Timeline Formats Section
        self.tl_formats_section = CollapsibleSection(
            "Timeline & DAW Formats",
            self,
            is_expanded=True,
            subtitle="RPP, EDL, FCPXML, AAF, NHX, Audacity, CUE, CSV",
        )
        self.tl_cb_rpp = QCheckBox("Cockos REAPER project (.rpp)")
        self.tl_cb_edl = QCheckBox("Magix Samplitude EDL v1.5 (.edl)")
        self.tl_cb_fcp7_xml = QCheckBox("Final Cut Pro 7 XML (.xml) / Adobe Premiere && Audition")
        self.tl_cb_fcpxml = QCheckBox("Final Cut Pro X XML (.fcpxml) / DaVinci Resolve")
        self.tl_cb_aaf = QCheckBox("Universal AAF Interchange (.aaf) / Avid Media Composer")
        self.tl_cb_hindenburg = QCheckBox("Hindenburg Broadcast Session (.nhx)")
        self.tl_cb_audacity = QCheckBox("Audacity label track (.txt)")
        self.tl_cb_cue = QCheckBox("Red Book Audio CD CUE sheet (.cue)")
        self.tl_cb_daw_csv = QCheckBox("Universal DAW marker list (.csv)")

        self.tl_cb_rpp.setChecked(True)
        self.tl_cb_edl.setChecked(True)
        self.tl_cb_fcp7_xml.setChecked(True)
        self.tl_cb_fcpxml.setChecked(False)
        self.tl_cb_aaf.setChecked(False)
        self.tl_cb_hindenburg.setChecked(False)
        self.tl_cb_audacity.setChecked(False)
        self.tl_cb_cue.setChecked(False)
        self.tl_cb_daw_csv.setChecked(False)

        self.tl_formats_section.add_widget(self.tl_cb_rpp)
        self.tl_formats_section.add_widget(self.tl_cb_edl)
        self.tl_formats_section.add_widget(self.tl_cb_fcp7_xml)
        self.tl_formats_section.add_widget(self.tl_cb_fcpxml)
        self.tl_formats_section.add_widget(self.tl_cb_aaf)
        self.tl_formats_section.add_widget(self.tl_cb_hindenburg)
        self.tl_formats_section.add_widget(self.tl_cb_audacity)
        self.tl_formats_section.add_widget(self.tl_cb_cue)
        self.tl_formats_section.add_widget(self.tl_cb_daw_csv)

        tl_layout.addWidget(self.tl_formats_section)

        # 2. Track & Session Parameters Section
        self.tl_params_section = CollapsibleSection(
            "Track & Session Parameters",
            self,
            is_expanded=True,
            subtitle="Track Label, Sampling Rate, Gaps, Fades",
        )

        track_row = QHBoxLayout()
        track_row.setSpacing(8)
        lbl_track = QLabel("Primary Track Name:")
        if tl_theme_mode == "light":
            lbl_track.setStyleSheet("color: #545b66; font-size: 12px; font-weight: 500;")
        elif tl_theme_mode == "high_contrast":
            lbl_track.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 500;")
        else:
            lbl_track.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        track_row.addWidget(lbl_track)
        self.tl_track_name_edit = QLineEdit("Segmented Stories")
        self.tl_track_name_edit.setToolTip("Name assigned to the audio timeline track in exported project files.")
        track_row.addWidget(self.tl_track_name_edit)
        self.tl_params_section.add_layout(track_row)

        sr_row = QHBoxLayout()
        sr_row.setSpacing(8)
        lbl_sr = QLabel("Timeline Sampling Rate:")
        if tl_theme_mode == "light":
            lbl_sr.setStyleSheet("color: #545b66; font-size: 12px; font-weight: 500;")
        elif tl_theme_mode == "high_contrast":
            lbl_sr.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 500;")
        else:
            lbl_sr.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        sr_row.addWidget(lbl_sr)
        self.tl_sample_rate_combo = QComboBox()
        self.tl_sample_rate_combo.addItem("48,000 Hz (Broadcast / TV Standard - 48 kHz)", 48000)
        self.tl_sample_rate_combo.addItem("44,100 Hz (CD Audio Standard - 44.1 kHz)", 44100)
        self.tl_sample_rate_combo.addItem("96,000 Hz (High-Resolution Studio - 96 kHz)", 96000)
        self.tl_sample_rate_combo.addItem("192,000 Hz (Mastering - 192 kHz)", 192000)
        self.tl_sample_rate_combo.setToolTip("Target audio sampling rate written into project sequence headers.")
        sr_row.addWidget(self.tl_sample_rate_combo)
        sr_row.addStretch()
        self.tl_params_section.add_layout(sr_row)

        unsel_row = QHBoxLayout()
        unsel_row.setSpacing(8)
        lbl_unsel = QLabel("Unselected Audio Mode:")
        if tl_theme_mode == "light":
            lbl_unsel.setStyleSheet("color: #545b66; font-size: 12px; font-weight: 500;")
        elif tl_theme_mode == "high_contrast":
            lbl_unsel.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 500;")
        else:
            lbl_unsel.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        unsel_row.addWidget(lbl_unsel)
        self.tl_unselected_combo = QComboBox()
        self.tl_unselected_combo.addItem("Exclude unselected audio", "exclude")
        self.tl_unselected_combo.addItem("Include unselected audio (Split Clips)", "split")
        self.tl_unselected_combo.addItem("Include unselected audio (Muted Clips)", "muted")
        self.tl_unselected_combo.setToolTip("Controls how unselected audio gaps between story segments are placed on the DAW timeline.")
        unsel_row.addWidget(self.tl_unselected_combo)
        unsel_row.addStretch()
        self.tl_params_section.add_layout(unsel_row)

        self.tl_cb_apply_fades = QCheckBox("Apply audio fade-in && fade-out to timeline clips")
        self.tl_cb_apply_fades.setToolTip("Embeds fade ramp parameters directly into clip items across supported DAW projects.")
        self.tl_cb_apply_fades.setChecked(True)
        self.tl_params_section.add_widget(self.tl_cb_apply_fades)

        tl_layout.addWidget(self.tl_params_section)

        # 3. Cockos REAPER Options Section
        self.tl_reaper_section = CollapsibleSection(
            "Cockos REAPER (.rpp) Options",
            self,
            is_expanded=True,
            subtitle="Take Notes, Take Markers, Speaker Colors",
        )
        self.tl_cb_reaper_notes = QCheckBox("Include formatted transcript as Item Notes")
        self.tl_cb_reaper_notes.setToolTip("Embed formatted speaker paragraphs and timestamps directly into REAPER item notes (<NOTES).")
        self.tl_cb_reaper_notes.setChecked(False)

        self.tl_cb_reaper_markers = QCheckBox("Include Take Markers on timeline clips")
        self.tl_cb_reaper_markers.setToolTip("Embed take markers directly on clip takes in the REAPER project file.")
        self.tl_cb_reaper_markers.setChecked(False)

        mk_row = QHBoxLayout()
        mk_row.setSpacing(8)
        lbl_mk = QLabel("Take Marker Detail:")
        if tl_theme_mode == "light":
            lbl_mk.setStyleSheet("color: #545b66; font-size: 12px; font-weight: 500;")
        elif tl_theme_mode == "high_contrast":
            lbl_mk.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 500;")
        else:
            lbl_mk.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 500;")
        mk_row.addWidget(lbl_mk)
        self.tl_reaper_marker_style_combo = QComboBox()
        self.tl_reaper_marker_style_combo.addItem("Speaker Changes Only", "speakers")
        self.tl_reaper_marker_style_combo.addItem("Speaker Changes + Sentence Cues", "sentences")
        self.tl_reaper_marker_style_combo.setToolTip("Choose whether REAPER take markers mark only speaker turns or individual sentences.")
        self.tl_reaper_marker_style_combo.setEnabled(False)
        mk_row.addWidget(self.tl_reaper_marker_style_combo)
        mk_row.addStretch()

        self.tl_cb_reaper_markers.toggled.connect(self.tl_reaper_marker_style_combo.setEnabled)

        self.tl_cb_reaper_speaker_colors = QCheckBox("Apply speaker color coding to items and markers")
        self.tl_cb_reaper_speaker_colors.setToolTip("Tint REAPER timeline items and take markers using voice profile colors instead of story track colors.")
        self.tl_cb_reaper_speaker_colors.setChecked(False)

        lay_row = QHBoxLayout()
        lay_row.addWidget(QLabel("Track Layout:"))
        self.tl_reaper_track_layout_combo = QComboBox()
        self.tl_reaper_track_layout_combo.addItem("Single Track", "single")
        self.tl_reaper_track_layout_combo.addItem("Separate Track per Story / Segment", "per_story")
        self.tl_reaper_track_layout_combo.addItem("Separate Track per Speaker", "per_speaker")
        lay_row.addWidget(self.tl_reaper_track_layout_combo)
        lay_row.addStretch()

        self.tl_reaper_section.add_widget(self.tl_cb_reaper_notes)
        self.tl_reaper_section.add_widget(self.tl_cb_reaper_markers)
        self.tl_reaper_section.add_layout(mk_row)
        self.tl_reaper_section.add_widget(self.tl_cb_reaper_speaker_colors)
        self.tl_reaper_section.add_layout(lay_row)

        self.tl_cb_rpp.toggled.connect(self.tl_reaper_section.setEnabled)
        self.tl_reaper_section.setEnabled(self.tl_cb_rpp.isChecked())

        tl_layout.addWidget(self.tl_reaper_section)

        # 4. Location & Filename Section
        self.tl_loc_section = CollapsibleSection("Export Location & Base Filename", self, is_expanded=True)
        fn_row = QHBoxLayout()
        fn_row.addWidget(QLabel("Base Filename:"))
        audio_file = getattr(self.main_window, "audio_file", None)
        default_name = Path(audio_file).stem if audio_file else "timeline_export"
        self.tl_filename_edit = QLineEdit(default_name)
        fn_row.addWidget(self.tl_filename_edit)
        self.tl_loc_section.add_layout(fn_row)

        self.tl_loc_group = QButtonGroup(self)
        self.tl_loc_radio_default = QRadioButton("Project Folder (or prompt on export)")
        self.tl_loc_radio_custom = QRadioButton("Custom Folder:")
        self.tl_loc_radio_default.setChecked(True)
        self.tl_loc_group.addButton(self.tl_loc_radio_default)
        self.tl_loc_group.addButton(self.tl_loc_radio_custom)
        self.tl_loc_section.add_widget(self.tl_loc_radio_default)

        custom_row = QHBoxLayout()
        custom_row.addWidget(self.tl_loc_radio_custom)
        self.tl_custom_path_edit = QLineEdit()
        self.tl_custom_path_edit.setEnabled(False)
        custom_row.addWidget(self.tl_custom_path_edit, 1)
        self.tl_browse_btn = QPushButton("Browse...")
        self.tl_browse_btn.setEnabled(False)
        self.tl_browse_btn.clicked.connect(self._browse_custom_timeline_location)
        custom_row.addWidget(self.tl_browse_btn)
        self.tl_loc_section.add_layout(custom_row)

        self.tl_loc_radio_default.toggled.connect(self._on_timeline_location_radio_toggled)
        self.tl_loc_radio_custom.toggled.connect(self._on_timeline_location_radio_toggled)
        tl_layout.addWidget(self.tl_loc_section)

        tl_layout.addStretch()
        tl_scroll.setWidget(tl_scroll_content)
        timeline_page_layout.addWidget(tl_scroll)
        return timeline_page

    def _on_timeline_location_radio_toggled(self):
        use_custom = self.tl_loc_radio_custom.isChecked()
        self.tl_custom_path_edit.setEnabled(use_custom)
        self.tl_browse_btn.setEnabled(use_custom)

    def _browse_custom_timeline_location(self):
        initial = self.tl_custom_path_edit.text().strip() or str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Select Export Location", initial)
        if folder:
            self.tl_custom_path_edit.setText(folder)
            self.tl_loc_radio_custom.setChecked(True)

    def _toggle_all_sections(self):
        all_sections = [self.dest_section, self.scope_section]
        curr_widget = self.stacked_widget.currentWidget()
        if curr_widget:
            child_sections = curr_widget.findChildren(CollapsibleSection)
            all_sections.extend(child_sections)

        active_sections = [s for s in all_sections if s is not None and s.isVisible()]
        if not active_sections:
            return
        any_expanded = any(s.is_expanded() for s in active_sections)
        new_state = not any_expanded
        for s in active_sections:
            s.set_expanded(new_state)
        self.toggle_all_btn.setText("▾ Collapse All" if new_state else "▸ Expand All")

    def _update_export_button_label(self):
        if not hasattr(self, "export_btn") or not self.export_btn:
            return
        base_lbl = None
        for entry in self._dest_entries:
            if entry["radio"].isChecked():
                if entry["id"] == "local":
                    base_lbl = "Export Files..."
                elif entry["id"] == "timeline":
                    base_lbl = "Export Timeline / DAW..."
                else:
                    dest = entry.get("dest_obj")
                    base_lbl = getattr(dest, "button_label", None) or f"Export to {getattr(dest, 'title', 'Destination')}..."
                break
        if not base_lbl:
            return
        if self.is_story_selector_visible():
            checked_count = len(self.story_selector_sidebar.get_selected_indices()) + (
                1 if self.story_selector_sidebar.is_full_episode_included() else 0
            )
            if checked_count > 0:
                if base_lbl.endswith("..."):
                    base_lbl = f"{base_lbl[:-3]} ({checked_count})..."
                else:
                    base_lbl = f"{base_lbl} ({checked_count})"
        self.export_btn.setText(base_lbl)

    def _sync_sidebar_decorations(self) -> None:
        """Mirror destination-specific badges/tooltips (e.g. WordPress) onto checked sidebar rows."""
        if not hasattr(self, "story_selector_sidebar") or not self.story_selector_sidebar:
            return
        if not self.is_story_selector_visible():
            self.story_selector_sidebar.clear_item_decorations()
            return
        active_page = None
        active_dest = None
        for entry in self._dest_entries:
            if entry["radio"].isChecked():
                active_page = entry.get("page")
                active_dest = entry.get("dest_obj")
                break
        tab = getattr(active_dest, "tab_widget", None) or active_page
        if tab is not None and callable(getattr(tab, "get_sidebar_decorations", None)):
            try:
                decs = tab.get_sidebar_decorations() or {}
                self.story_selector_sidebar.set_item_decorations(decs)
                return
            except Exception:
                pass
        self.story_selector_sidebar.clear_item_decorations()

    def _on_dest_changed(self):
        for entry in self._dest_entries:
            if entry["radio"].isChecked():
                self.stacked_widget.setCurrentWidget(entry["page"])
                self._sync_sidebar_decorations()
                self._update_export_button_label()
                proj_meta = getattr(self.main_window, "project_metadata", None)
                if isinstance(proj_meta, dict):
                    proj_meta["last_export_dest"] = entry["id"]
                break

    def is_story_selector_visible(self) -> bool:
        """Return True when the Export Dialog's left selected-stories sidebar is active."""
        stories = getattr(self.main_window, "stories", []) or []
        return bool(
            hasattr(self, "story_selector_sidebar")
            and self.scope_combo.currentData() == "selected_stories"
            and len(stories) > 0
        )

    def get_selected_story_indices(self) -> List[int]:
        """Return the currently checked 0-based story indices."""
        if self.is_story_selector_visible():
            return self.story_selector_sidebar.get_selected_indices()
        return list(getattr(self.main_window, "current_selected_story_indices", []) or [])

    def is_full_episode_selected(self) -> bool:
        """Return True when Full Episode is checked in the Custom Selection sidebar."""
        if self.is_story_selector_visible():
            return bool(self.story_selector_sidebar.is_full_episode_included())
        return False

    def _sync_story_selector_visibility(self) -> None:
        if not hasattr(self, "story_selector_sidebar"):
            return
        stories = getattr(self.main_window, "stories", []) or []
        show_sidebar = self.scope_combo.currentData() == "selected_stories" and len(stories) > 0
        if show_sidebar:
            selected = list(getattr(self.main_window, "current_selected_story_indices", []) or [])
            self.story_selector_sidebar.populate(stories, selected)
        self.story_selector_sidebar.setVisible(show_sidebar)

    def _on_export_full_episode_toggled(self, include_full: bool) -> None:
        stories = getattr(self.main_window, "stories", []) or []
        scope = self.scope_combo.currentData()
        for _, dest, _ in self._plugin_destinations:
            try:
                dest.on_scope_changed(scope, stories)
            except Exception as exc:
                print(f"[EXPORT] Warning: Plugin destination on_scope_changed failed for '{getattr(dest, 'id', 'unknown')}': {exc}")
        self._sync_sidebar_decorations()
        self._update_export_button_label()

    def _on_export_story_selection_changed(self, indices: List[int]) -> None:
        clean_indices = sorted({int(i) for i in (indices or [])})
        if hasattr(self.main_window, "apply_story_selection_indices"):
            try:
                self.main_window.apply_story_selection_indices(clean_indices, seek=False)
            except TypeError:
                self.main_window.current_selected_story_indices = list(clean_indices)
            except Exception:
                self.main_window.current_selected_story_indices = list(clean_indices)
        else:
            self.main_window.current_selected_story_indices = list(clean_indices)

        stories = getattr(self.main_window, "stories", []) or []
        scope = self.scope_combo.currentData()
        for _, dest, _ in self._plugin_destinations:
            try:
                dest.on_scope_changed(scope, stories)
            except Exception as exc:
                print(f"[EXPORT] Warning: Plugin destination on_scope_changed failed for '{getattr(dest, 'id', 'unknown')}': {exc}")
        self._sync_sidebar_decorations()
        self._update_export_button_label()

    def _on_export_story_activated(self, story_idx: int) -> None:
        for _, dest, page in self._plugin_destinations:
            tab = getattr(dest, "tab_widget", None) or page
            if not tab:
                continue
            if int(story_idx) < 0:
                if hasattr(tab, "select_full_episode") and callable(tab.select_full_episode):
                    try:
                        tab.select_full_episode()
                    except Exception:
                        pass
            elif hasattr(tab, "select_story_index") and callable(tab.select_story_index):
                try:
                    tab.select_story_index(int(story_idx))
                except Exception:
                    pass

    def _on_scope_changed(self):
        scope = self.scope_combo.currentData()
        proj_meta = getattr(self.main_window, "project_metadata", None)
        if isinstance(proj_meta, dict) and scope:
            proj_meta["last_export_scope"] = scope
        self._sync_story_selector_visibility()
        stories = getattr(self.main_window, "stories", []) or []
        for _, dest, _ in self._plugin_destinations:
            try:
                dest.on_scope_changed(scope, stories)
            except Exception as exc:
                print(f"[EXPORT] Warning: Plugin destination on_scope_changed failed for '{getattr(dest, 'id', 'unknown')}': {exc}")
        self._sync_sidebar_decorations()
        self._update_export_button_label()

    def _open_id3_editor(self):
        """Open the ID3 Tag Editor for MP3 files."""
        if hasattr(self.main_window, "open_id3_tag_editor"):
            self.main_window.open_id3_tag_editor()
        else:
            try:
                from id3_editor import ID3TagEditorDialog
                dlg = ID3TagEditorDialog(parent=self.main_window or self)
                dlg.exec()
            except Exception as exc:
                QMessageBox.critical(self, "ID3 Editor Error", f"Failed to launch ID3 Tag Editor:\n\n{exc}")

    def _copy_youtube_chapters(self):
        if hasattr(self.main_window, "copy_youtube_chapters_to_clipboard"):
            copied = self.main_window.copy_youtube_chapters_to_clipboard()
            if copied:
                QMessageBox.information(self, "Chapters Copied", "YouTube chapter markers copied to clipboard!")
        else:
            from export.subtitles import generate_youtube_chapters
            stories = getattr(self.main_window, "stories", [])
            if not stories:
                QMessageBox.warning(self, "No Stories", "No stories available to generate chapters.")
                return
            chapters = generate_youtube_chapters(stories)
            from PySide6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            if clipboard:
                clipboard.setText(chapters)
                QMessageBox.information(self, "Chapters Copied", "YouTube chapter markers copied to clipboard!")

    def _load_saved_options(self):
        settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        self.cb_txt.setChecked(str(settings.value("export_opt_fmt_txt", "true")).lower() in {"1", "true", "yes"})
        self.cb_docx.setChecked(str(settings.value("export_opt_fmt_docx", "true")).lower() in {"1", "true", "yes"})
        self.cb_pdf.setChecked(str(settings.value("export_opt_fmt_pdf", "true")).lower() in {"1", "true", "yes"})
        self.cb_srt.setChecked(str(settings.value("export_opt_fmt_srt", "false")).lower() in {"1", "true", "yes"})
        self.cb_vtt.setChecked(str(settings.value("export_opt_fmt_vtt", "false")).lower() in {"1", "true", "yes"})
        self.cb_cue.setChecked(str(settings.value("export_opt_fmt_cue", "false")).lower() in {"1", "true", "yes"})
        self.cb_tracklist.setChecked(str(settings.value("export_opt_fmt_tracklist", "false")).lower() in {"1", "true", "yes"})
        self.cb_rpp.setChecked(str(settings.value("export_opt_fmt_rpp", "false")).lower() in {"1", "true", "yes"})
        self.cb_edl.setChecked(str(settings.value("export_opt_fmt_edl", "false")).lower() in {"1", "true", "yes"})
        self.cb_audacity.setChecked(str(settings.value("export_opt_fmt_audacity", "false")).lower() in {"1", "true", "yes"})
        self.cb_audition_xml.setChecked(str(settings.value("export_opt_fmt_audition_xml", "false")).lower() in {"1", "true", "yes"})
        self.cb_daw_csv.setChecked(str(settings.value("export_opt_fmt_daw_csv", "false")).lower() in {"1", "true", "yes"})

        unsel_mode = str(settings.value("export_opt_unselected_audio_mode", "exclude")).lower().strip()
        idx = self.unselected_audio_combo.findData(unsel_mode)
        if idx >= 0:
            self.unselected_audio_combo.setCurrentIndex(idx)

        if self.cb_media.isEnabled():
            self.cb_media.setChecked(str(settings.value("export_opt_fmt_media", "false")).lower() in {"1", "true", "yes"})
        saved_media_fmt = str(settings.value("export_opt_media_format", "original")).lower().strip()
        mf_idx = self.media_format_combo.findData(saved_media_fmt)
        if mf_idx >= 0:
            self.media_format_combo.setCurrentIndex(mf_idx)
        self.cb_mp3_chapters.setChecked(str(settings.value("export_opt_mp3_chapters", "false")).lower() in {"1", "true", "yes"})
        self._sync_media_controls()

        self.cb_speakers.setChecked(str(settings.value("export_opt_include_speakers", "true")).lower() in {"1", "true", "yes"})
        self.cb_color_speakers.setChecked(str(settings.value("export_opt_color_speakers", "false")).lower() in {"1", "true", "yes"})
        self.cb_color_speakers.setEnabled(self.cb_speakers.isChecked())
        self.cb_timestamps.setChecked(str(settings.value("export_opt_include_timestamps", "false")).lower() in {"1", "true", "yes"})
        self.cb_milliseconds.setChecked(str(settings.value("export_opt_include_milliseconds", str(getattr(self.main_window, "show_milliseconds", False)))).lower() in {"1", "true", "yes"})
        self.cb_milliseconds.setEnabled(self.cb_timestamps.isChecked())
        self.cb_notes.setChecked(str(settings.value("export_opt_include_notes", "true")).lower() in {"1", "true", "yes"})
        if hasattr(self, "cb_highlights") and self.cb_highlights is not None:
            self.cb_highlights.setChecked(str(settings.value("export_opt_include_highlights", "true")).lower() in {"1", "true", "yes"})
        src_code = self.main_window.source_language_code() if hasattr(self.main_window, "source_language_code") else "en"
        if src_code == "es":
            if self.cb_es.isEnabled():
                self.cb_es.setChecked(str(settings.value("export_opt_include_es", "true")).lower() in {"1", "true", "yes"})
            if self.cb_en.isEnabled():
                self.cb_en.setChecked(str(settings.value("export_opt_include_en", "true")).lower() in {"1", "true", "yes"})
        else:
            if self.cb_en.isEnabled():
                self.cb_en.setChecked(str(settings.value("export_opt_include_en", "true")).lower() in {"1", "true", "yes"})
            if self.cb_es.isEnabled():
                self.cb_es.setChecked(str(settings.value("export_opt_include_es", "false")).lower() in {"1", "true", "yes"})

        use_custom_loc = str(settings.value("export_opt_custom_loc_enabled", "false")).lower() in {"1", "true", "yes"}
        saved_custom_dir = str(settings.value("export_opt_custom_dir", "") or "").strip()
        if saved_custom_dir and os.path.isdir(saved_custom_dir):
            self.loc_custom_path_edit.setText(saved_custom_dir)
            if use_custom_loc:
                self.loc_radio_custom.setChecked(True)
        self._on_location_radio_toggled()

        # Timeline & DAW Options
        self.tl_cb_rpp.setChecked(str(settings.value("export_opt_tl_rpp", "true")).lower() in {"1", "true", "yes"})
        self.tl_cb_edl.setChecked(str(settings.value("export_opt_tl_edl", "true")).lower() in {"1", "true", "yes"})
        self.tl_cb_fcp7_xml.setChecked(str(settings.value("export_opt_tl_fcp7_xml", "true")).lower() in {"1", "true", "yes"})
        self.tl_cb_fcpxml.setChecked(str(settings.value("export_opt_tl_fcpxml", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_aaf.setChecked(str(settings.value("export_opt_tl_aaf", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_hindenburg.setChecked(str(settings.value("export_opt_tl_hindenburg", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_audacity.setChecked(str(settings.value("export_opt_tl_audacity", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_cue.setChecked(str(settings.value("export_opt_tl_cue", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_daw_csv.setChecked(str(settings.value("export_opt_tl_daw_csv", "false")).lower() in {"1", "true", "yes"})
        self.tl_track_name_edit.setText(str(settings.value("export_opt_tl_track_name", "Segmented Stories")))

        try:
            tl_sr = int(settings.value("export_opt_tl_sample_rate", 48000))
        except (TypeError, ValueError):
            tl_sr = 48000
        idx_sr = self.tl_sample_rate_combo.findData(tl_sr)
        if idx_sr >= 0:
            self.tl_sample_rate_combo.setCurrentIndex(idx_sr)

        tl_unsel = str(settings.value("export_opt_tl_unselected_mode", "exclude")).lower().strip()
        idx_unsel = self.tl_unselected_combo.findData(tl_unsel)
        if idx_unsel >= 0:
            self.tl_unselected_combo.setCurrentIndex(idx_unsel)

        self.tl_cb_apply_fades.setChecked(str(settings.value("export_opt_tl_apply_fades", "true")).lower() in {"1", "true", "yes"})
        self.tl_cb_reaper_notes.setChecked(str(settings.value("export_opt_tl_reaper_include_notes", "false")).lower() in {"1", "true", "yes"})
        self.tl_cb_reaper_markers.setChecked(str(settings.value("export_opt_tl_reaper_include_markers", "false")).lower() in {"1", "true", "yes"})
        tl_mk_style = str(settings.value("export_opt_tl_reaper_marker_style", "speakers")).lower().strip()
        idx_mk_style = self.tl_reaper_marker_style_combo.findData(tl_mk_style)
        if idx_mk_style >= 0:
            self.tl_reaper_marker_style_combo.setCurrentIndex(idx_mk_style)
        self.tl_reaper_marker_style_combo.setEnabled(self.tl_cb_reaper_markers.isChecked())
        self.tl_cb_reaper_speaker_colors.setChecked(str(settings.value("export_opt_tl_reaper_speaker_colors", "false")).lower() in {"1", "true", "yes"})
        tl_lay = str(settings.value("export_opt_tl_reaper_track_layout", "single") or "single").lower().strip()
        idx_lay = self.tl_reaper_track_layout_combo.findData(tl_lay)
        if idx_lay >= 0:
            self.tl_reaper_track_layout_combo.setCurrentIndex(idx_lay)
        self.tl_reaper_section.setEnabled(self.tl_cb_rpp.isChecked())

        use_tl_custom = str(settings.value("export_opt_tl_custom_loc_enabled", "false")).lower() in {"1", "true", "yes"}
        saved_tl_custom_dir = str(settings.value("export_opt_tl_custom_dir", "") or "").strip()
        if saved_tl_custom_dir and os.path.isdir(saved_tl_custom_dir):
            self.tl_custom_path_edit.setText(saved_tl_custom_dir)
            if use_tl_custom:
                self.tl_loc_radio_custom.setChecked(True)
        self._on_timeline_location_radio_toggled()

    def save_options_to_settings(self, as_default: bool = False):
        settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        settings.setValue("export_opt_fmt_txt", self.cb_txt.isChecked())
        settings.setValue("export_opt_fmt_docx", self.cb_docx.isChecked())
        settings.setValue("export_opt_fmt_pdf", self.cb_pdf.isChecked())
        settings.setValue("export_opt_fmt_srt", self.cb_srt.isChecked())
        settings.setValue("export_opt_fmt_vtt", self.cb_vtt.isChecked())
        settings.setValue("export_opt_fmt_cue", self.cb_cue.isChecked())
        settings.setValue("export_opt_fmt_tracklist", self.cb_tracklist.isChecked())
        settings.setValue("export_opt_fmt_rpp", self.cb_rpp.isChecked())
        settings.setValue("export_opt_fmt_edl", self.cb_edl.isChecked())
        settings.setValue("export_opt_fmt_audacity", self.cb_audacity.isChecked())
        settings.setValue("export_opt_fmt_audition_xml", self.cb_audition_xml.isChecked())
        settings.setValue("export_opt_fmt_daw_csv", self.cb_daw_csv.isChecked())
        settings.setValue("export_opt_unselected_audio_mode", self.unselected_audio_combo.currentData())
        settings.setValue("export_opt_fmt_media", self.cb_media.isChecked())
        settings.setValue("export_opt_media_format", self.media_format_combo.currentData() or "original")
        settings.setValue("export_opt_mp3_chapters", self.cb_mp3_chapters.isChecked())
        if hasattr(self, "mp3_quality_combo"):
            settings.setValue("mp3_export_quality", str(self.mp3_quality_combo.currentData() or "128k"))

        settings.setValue("export_opt_include_speakers", self.cb_speakers.isChecked())
        settings.setValue("export_opt_color_speakers", self.cb_color_speakers.isChecked())
        settings.setValue("export_opt_include_timestamps", self.cb_timestamps.isChecked())
        settings.setValue("export_opt_include_milliseconds", self.cb_milliseconds.isChecked())
        settings.setValue("export_opt_include_notes", self.cb_notes.isChecked())
        if hasattr(self, "cb_highlights") and self.cb_highlights is not None:
            settings.setValue("export_opt_include_highlights", self.cb_highlights.isChecked())
        settings.setValue("export_opt_include_en", self.cb_en.isChecked())
        settings.setValue("export_opt_include_es", self.cb_es.isChecked())

        settings.setValue("export_opt_custom_loc_enabled", self.loc_radio_custom.isChecked())
        custom_dir = self.loc_custom_path_edit.text().strip()
        if custom_dir:
            settings.setValue("export_opt_custom_dir", custom_dir)

        # Timeline options
        settings.setValue("export_opt_tl_rpp", self.tl_cb_rpp.isChecked())
        settings.setValue("export_opt_tl_edl", self.tl_cb_edl.isChecked())
        settings.setValue("export_opt_tl_fcp7_xml", self.tl_cb_fcp7_xml.isChecked())
        settings.setValue("export_opt_tl_fcpxml", self.tl_cb_fcpxml.isChecked())
        settings.setValue("export_opt_tl_aaf", self.tl_cb_aaf.isChecked())
        settings.setValue("export_opt_tl_hindenburg", self.tl_cb_hindenburg.isChecked())
        settings.setValue("export_opt_tl_audacity", self.tl_cb_audacity.isChecked())
        settings.setValue("export_opt_tl_cue", self.tl_cb_cue.isChecked())
        settings.setValue("export_opt_tl_daw_csv", self.tl_cb_daw_csv.isChecked())
        settings.setValue("export_opt_tl_track_name", self.tl_track_name_edit.text().strip())
        settings.setValue("export_opt_tl_sample_rate", self.tl_sample_rate_combo.currentData())
        settings.setValue("export_opt_tl_unselected_mode", self.tl_unselected_combo.currentData())
        settings.setValue("export_opt_tl_apply_fades", self.tl_cb_apply_fades.isChecked())
        settings.setValue("export_opt_tl_reaper_include_notes", self.tl_cb_reaper_notes.isChecked())
        settings.setValue("export_opt_tl_reaper_include_markers", self.tl_cb_reaper_markers.isChecked())
        settings.setValue("export_opt_tl_reaper_marker_style", self.tl_reaper_marker_style_combo.currentData())
        settings.setValue("export_opt_tl_reaper_speaker_colors", self.tl_cb_reaper_speaker_colors.isChecked())
        settings.setValue("export_opt_tl_reaper_track_layout", self.tl_reaper_track_layout_combo.currentData())
        settings.setValue("export_opt_tl_custom_loc_enabled", self.tl_loc_radio_custom.isChecked())
        tl_custom_dir = self.tl_custom_path_edit.text().strip()
        if tl_custom_dir:
            settings.setValue("export_opt_tl_custom_dir", tl_custom_dir)

        # Export Scope & Active Destination
        scope_data = self.scope_combo.currentData()
        if scope_data:
            settings.setValue("export_opt_default_scope", str(scope_data))
            proj_meta = getattr(self.main_window, "project_metadata", None)
            if isinstance(proj_meta, dict):
                proj_meta["last_export_scope"] = str(scope_data)

        for entry in getattr(self, "_dest_entries", []):
            if entry.get("radio") and entry["radio"].isChecked():
                dest_id = str(entry.get("id", ""))
                settings.setValue("export_opt_default_dest", dest_id)
                proj_meta = getattr(self.main_window, "project_metadata", None)
                if isinstance(proj_meta, dict):
                    proj_meta["last_export_dest"] = dest_id
                break

        settings.sync()
        if as_default:
            QMessageBox.information(self, "Export Options", "Current export options have been saved as defaults.")

    def _handle_accept(self):
        if hasattr(self.main_window, "flush_pending_transcript_undo"):
            try:
                self.main_window.flush_pending_transcript_undo()
            except Exception:
                pass
        if self.scope_combo.currentData() == "selected_stories":
            stories = getattr(self.main_window, "stories", []) or []
            if stories and not self.get_selected_story_indices() and not self.is_full_episode_selected():
                vocab = get_story_vocabulary(self.main_window)
                QMessageBox.warning(
                    self,
                    "Export",
                    f"Please select the Full Episode or at least one {vocab.singular.lower()} to export.",
                )
                return
        if self.radio_local.isChecked():
            if self.loc_radio_custom.isChecked():
                custom_path = self.loc_custom_path_edit.text().strip()
                if not custom_path or not os.path.isdir(custom_path):
                    QMessageBox.warning(self, "Export Location", "Please select a valid directory for the custom export location.")
                    return

            formats = {
                "txt": self.cb_txt.isChecked(),
                "docx": self.cb_docx.isChecked(),
                "pdf": self.cb_pdf.isChecked(),
                "srt": self.cb_srt.isChecked(),
                "vtt": self.cb_vtt.isChecked(),
                "media": self.cb_media.isChecked(),
                "cue": self.cb_cue.isChecked(),
                "tracklist": self.cb_tracklist.isChecked(),
                "rpp": self.cb_rpp.isChecked(),
                "edl": self.cb_edl.isChecked(),
                "audacity": self.cb_audacity.isChecked(),
                "audition_xml": self.cb_audition_xml.isChecked(),
                "daw_csv": self.cb_daw_csv.isChecked(),
            }
            if not any(formats.values()):
                QMessageBox.warning(self, "Export", "Please select at least one format to export.")
                return

            if (formats["txt"] or formats["docx"] or formats["pdf"]) and not self.cb_en.isChecked() and not self.cb_es.isChecked():
                QMessageBox.warning(self, "Export", "Please select at least one language track (English or Spanish).")
                return
        elif self.radio_timeline.isChecked():
            if self.tl_loc_radio_custom.isChecked():
                custom_path = self.tl_custom_path_edit.text().strip()
                if not custom_path or not os.path.isdir(custom_path):
                    QMessageBox.warning(self, "Export Location", "Please select a valid directory for the custom export location.")
                    return

            tl_formats = {
                "rpp": self.tl_cb_rpp.isChecked(),
                "edl": self.tl_cb_edl.isChecked(),
                "fcp7_xml": self.tl_cb_fcp7_xml.isChecked(),
                "fcpxml": self.tl_cb_fcpxml.isChecked(),
                "aaf": self.tl_cb_aaf.isChecked(),
                "hindenburg": self.tl_cb_hindenburg.isChecked(),
                "audacity": self.tl_cb_audacity.isChecked(),
                "cue": self.tl_cb_cue.isChecked(),
                "daw_csv": self.tl_cb_daw_csv.isChecked(),
            }
            if not any(tl_formats.values()):
                QMessageBox.warning(self, "Export", "Please select at least one Timeline / DAW format to export.")
                return
        else:
            for radio, dest, _ in self._plugin_destinations:
                if radio.isChecked():
                    try:
                        valid, err = dest.validate()
                    except Exception as exc:
                        valid, err = False, f"Destination validation failed: {exc}"
                    if not valid:
                        QMessageBox.warning(self, "Export", err or "Export validation failed.")
                        return
                    preflight_fn = getattr(dest, "run_preflight", None)
                    if callable(preflight_fn):
                        try:
                            if not preflight_fn(self):
                                return
                        except Exception as exc:
                            QMessageBox.warning(self, "Export", f"Pre-flight check failed: {exc}")
                            return
                    break

        self.accept()

    def get_result(self) -> Dict[str, Any]:
        scope = self.scope_combo.currentData()
        include_full_episode = bool(scope == "selected_stories" and self.is_full_episode_selected())
        if self.radio_local.isChecked():
            formats = {
                "txt": self.cb_txt.isChecked(),
                "docx": self.cb_docx.isChecked(),
                "pdf": self.cb_pdf.isChecked(),
                "srt": self.cb_srt.isChecked(),
                "vtt": self.cb_vtt.isChecked(),
                "media": self.cb_media.isChecked(),
                "cue": self.cb_cue.isChecked(),
                "tracklist": self.cb_tracklist.isChecked(),
                "rpp": self.cb_rpp.isChecked(),
                "edl": self.cb_edl.isChecked(),
                "audacity": self.cb_audacity.isChecked(),
                "audition_xml": self.cb_audition_xml.isChecked(),
                "daw_csv": self.cb_daw_csv.isChecked(),
            }
            apply_fades = self.cb_apply_fades.isChecked()
            unselected_mode = self.unselected_audio_combo.currentData() or "exclude"
            media_export_fmt = self.media_format_combo.currentData() or "original"
            embed_mp3_chapters = bool(self.cb_mp3_chapters.isEnabled() and self.cb_mp3_chapters.isChecked())
            settings = QSettings("RadioTVStorySegmenter", "RadioTVStorySegmenter")
            settings.setValue("export_apply_audio_fades", "true" if apply_fades else "false")
            settings.setValue("export_opt_unselected_audio_mode", unselected_mode)
            settings.setValue("export_opt_media_format", media_export_fmt)
            settings.setValue("export_opt_mp3_chapters", embed_mp3_chapters)
            if hasattr(self, "mp3_quality_combo"):
                settings.setValue("mp3_export_quality", str(self.mp3_quality_combo.currentData() or "128k"))

            options = {
                "include_speakers": self.cb_speakers.isChecked(),
                "color_speakers": self.cb_color_speakers.isChecked() if hasattr(self, "cb_color_speakers") else False,
                "colorize_speakers": self.cb_color_speakers.isChecked() if hasattr(self, "cb_color_speakers") else False,
                "include_timestamps": self.cb_timestamps.isChecked(),
                "include_milliseconds": self.cb_milliseconds.isChecked(),
                "show_milliseconds": self.cb_milliseconds.isChecked(),
                "include_comments": self.cb_notes.isChecked(),
                "include_notes": self.cb_notes.isChecked(),
                "include_highlights": self.cb_highlights.isChecked(),
                "include_english": self.cb_en.isChecked(),
                "include_spanish": self.cb_es.isChecked(),
                "apply_audio_fades": apply_fades,
                "media_export_format": media_export_fmt,
                "embed_mp3_chapters": embed_mp3_chapters,
                "unselected_audio_mode": unselected_mode,
                "sample_rate": 44100,
                "track_name": "Segmented Stories",
            }
            base = safe_filename(self.filename_edit.text().strip() or "export")
            export_dir = None
            if self.loc_radio_custom.isChecked() and self.loc_custom_path_edit.text().strip():
                export_dir = self.loc_custom_path_edit.text().strip()
            return {
                "destination": "local",
                "scope": scope,
                "include_full_episode": include_full_episode,
                "formats": formats,
                "options": options,
                "base": base,
                "export_dir": export_dir,
            }

        elif self.radio_timeline.isChecked():
            formats = {
                "rpp": self.tl_cb_rpp.isChecked(),
                "edl": self.tl_cb_edl.isChecked(),
                "fcp7_xml": self.tl_cb_fcp7_xml.isChecked(),
                "audition_xml": self.tl_cb_fcp7_xml.isChecked(),
                "fcpxml": self.tl_cb_fcpxml.isChecked(),
                "aaf": self.tl_cb_aaf.isChecked(),
                "hindenburg": self.tl_cb_hindenburg.isChecked(),
                "audacity": self.tl_cb_audacity.isChecked(),
                "cue": self.tl_cb_cue.isChecked(),
                "daw_csv": self.tl_cb_daw_csv.isChecked(),
            }
            apply_fades = self.tl_cb_apply_fades.isChecked()
            unsel_mode = self.tl_unselected_combo.currentData() or "exclude"
            sample_rate = int(self.tl_sample_rate_combo.currentData() or 48000)
            track_name = self.tl_track_name_edit.text().strip() or "Segmented Stories"

            options = {
                "track_name": track_name,
                "sample_rate": sample_rate,
                "apply_audio_fades": apply_fades,
                "unselected_audio_mode": unsel_mode,
                "reaper_include_notes": self.tl_cb_reaper_notes.isChecked(),
                "reaper_include_markers": self.tl_cb_reaper_markers.isChecked(),
                "reaper_marker_style": self.tl_reaper_marker_style_combo.currentData() or "speakers",
                "reaper_speaker_colors": self.tl_cb_reaper_speaker_colors.isChecked(),
                "reaper_track_layout": self.tl_reaper_track_layout_combo.currentData() or "single",
            }
            base = safe_filename(self.tl_filename_edit.text().strip() or "timeline_export")
            export_dir = None
            if self.tl_loc_radio_custom.isChecked() and self.tl_custom_path_edit.text().strip():
                export_dir = self.tl_custom_path_edit.text().strip()
            return {
                "destination": "timeline",
                "scope": scope,
                "include_full_episode": include_full_episode,
                "formats": formats,
                "options": options,
                "base": base,
                "export_dir": export_dir,
            }

        for radio, dest, _ in self._plugin_destinations:
            if radio.isChecked():
                try:
                    data = dest.get_export_data()
                except Exception as exc:
                    print(f"[EXPORT] Warning: get_export_data failed for '{getattr(dest, 'id', 'unknown')}': {exc}")
                    data = {}
                return {
                    "destination": dest.id,
                    "scope": scope,
                    "include_full_episode": include_full_episode,
                    **data,
                }

        return {"destination": "local", "scope": scope, "include_full_episode": include_full_episode}

    def _persist_plugin_draft_states(self):
        """Persist any unsaved plugin destination edits (such as WordPress post drafts) back to the project."""
        for _, dest, page in getattr(self, "_plugin_destinations", []):
            tab = getattr(dest, "tab_widget", None) or page
            if tab and hasattr(tab, "save_all_posts_to_project") and callable(tab.save_all_posts_to_project):
                try:
                    tab.save_all_posts_to_project()
                except Exception as exc:
                    print(f"[EXPORT] Warning: Failed to save plugin draft state for '{getattr(dest, 'id', 'unknown')}': {exc}")

    def toggle_float_mode(self, pinned: Optional[bool] = None):
        """Toggle whether the non-modal floating window stays pinned on top of other windows."""
        if pinned is None:
            pinned = not getattr(self, "_stay_on_top", False)
        self._stay_on_top = bool(pinned)
        if hasattr(self, "float_btn"):
            self.float_btn.blockSignals(True)
            self.float_btn.setChecked(self._stay_on_top)
            self.float_btn.setText("Pinned on Top" if self._stay_on_top else "Pin on Top")
            self.float_btn.blockSignals(False)
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self._stay_on_top)
        if was_visible:
            self.show()
            apply_window_titlebar_theme(self)
            self.raise_()
            self.activateWindow()

    def set_scope_and_destination(self, scope: Optional[str] = None, dest_id: Optional[str] = None):
        """Update export scope and active destination tab on an open modeless export window."""
        if scope:
            idx = self.scope_combo.findData(scope)
            if idx >= 0:
                self.scope_combo.setCurrentIndex(idx)
        if dest_id:
            for entry in getattr(self, "_dest_entries", []):
                if entry.get("id") == dest_id and entry.get("radio"):
                    entry["radio"].setChecked(True)
                    break
            self._on_dest_changed()

    def refresh_from_main_window(self):
        """Synchronize post items, excerpts, and story lists from the main window without losing draft edits."""
        if getattr(self, "_syncing_from_main", False):
            return
        self._syncing_from_main = True
        try:
            if hasattr(self.main_window, "flush_pending_transcript_undo"):
                try:
                    self.main_window.flush_pending_transcript_undo()
                except Exception:
                    pass
            self._persist_plugin_draft_states()
            self._sync_story_selector_visibility()
            if hasattr(self, "refresh_show_profiles") and callable(self.refresh_show_profiles):
                self.refresh_show_profiles()
            for _, dest, page in getattr(self, "_plugin_destinations", []):
                tab = getattr(dest, "tab_widget", None) or page
                if tab and hasattr(tab, "rebuild_post_items") and callable(tab.rebuild_post_items):
                    cur_row = tab.wp_posts_list.currentRow() if hasattr(tab, "wp_posts_list") else 0
                    tab.rebuild_post_items()
                    if hasattr(tab, "wp_posts_list") and 0 <= cur_row < tab.wp_posts_list.count():
                        tab.wp_posts_list.setCurrentRow(cur_row)
            if hasattr(self, "_update_export_button_label"):
                self._update_export_button_label()
        finally:
            self._syncing_from_main = False

    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self.maximize_btn.setText("⛶")
            self.maximize_btn.setToolTip("Maximize Export window")
        else:
            self.showMaximized()
            self.maximize_btn.setText("❐")
            self.maximize_btn.setToolTip("Restore normal size")

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            if hasattr(self, "maximize_btn"):
                if self.isMaximized():
                    self.maximize_btn.setText("❐")
                    self.maximize_btn.setToolTip("Restore normal size")
                else:
                    self.maximize_btn.setText("⛶")
                    self.maximize_btn.setToolTip("Maximize Export window")
        elif event.type() == QEvent.Type.WindowActivate:
            self.refresh_from_main_window()

    def _cleanup_embedded_plugin_tabs(self):
        """Persist draft edits and clean up embedded plugin tabs (timers/workers/temp files)."""
        try:
            self._persist_plugin_draft_states()
        except Exception:
            pass
        closed_widgets = set()
        for _, dest, page in getattr(self, "_plugin_destinations", []):
            for widget in (getattr(dest, "tab_widget", None), page):
                if widget is None or id(widget) in closed_widgets:
                    continue
                closed_widgets.add(id(widget))
                try:
                    if hasattr(widget, "cleanup") and callable(widget.cleanup):
                        widget.cleanup()
                    if hasattr(widget, "close"):
                        widget.close()
                except Exception:
                    pass

    def done(self, r: int):
        self._persist_plugin_draft_states()
        super().done(r)
        self._cleanup_embedded_plugin_tabs()

    def closeEvent(self, event):
        """Persist draft edits and propagate close to embedded plugin tabs so workers/temp files clean up."""
        self._cleanup_embedded_plugin_tabs()
        super().closeEvent(event)
