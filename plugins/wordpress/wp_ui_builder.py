"""UI layout construction and widget setup for WordPressExportTabWidget."""
from __future__ import annotations

import html
from typing import Any, Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from prs_shared import (
    CollapsibleSection,
    get_active_theme_mode,
    get_story_vocabulary,
)


def setup_wp_tab_ui(self: Any):
    """Construct all controls, forms, sliders, list widgets, and tabbed panels for the WordPress export tab."""
    wp_page_layout = QVBoxLayout(self)
    wp_page_layout.setContentsMargins(0, 0, 0, 0)

    wp_scroll = QScrollArea()
    wp_scroll.setWidgetResizable(True)
    wp_scroll.setFrameShape(QFrame.Shape.NoFrame)
    wp_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    wp_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    wp_scroll_content = QWidget()
    wp_layout = QVBoxLayout(wp_scroll_content)
    wp_layout.setContentsMargins(2, 2, 2, 2)
    wp_layout.setSpacing(8)

    # Direct layout (no redundant outer CollapsibleSection / boilerplate summary line)
    self.wp_info_section = wp_scroll_content
    self._wp_mode_host_layout = QVBoxLayout()
    self._wp_mode_host_layout.setContentsMargins(0, 0, 0, 0)
    self._wp_mode_host_layout.setSpacing(4)
    wp_layout.addLayout(self._wp_mode_host_layout)

    # Master-Detail Container for Posts (Expandable QSplitter)
    self.wp_posts_container = QSplitter(Qt.Orientation.Horizontal)
    self.wp_posts_container.setChildrenCollapsible(False)

    # Left Nav: Post selector
    self.wp_post_nav_widget = QWidget()
    nav_layout = QVBoxLayout(self.wp_post_nav_widget)
    nav_layout.setContentsMargins(0, 0, 0, 0)
    nav_layout.setSpacing(6)
    nav_label = QLabel("<b>Posts to Export:</b>")
    self.wp_posts_list = QListWidget()
    self.wp_posts_list.setMinimumWidth(160)
    self.wp_posts_list.setToolTip("Double-click a story to jump the main timeline playhead to its start time.")
    self.wp_autofill_all_excerpts_btn = QPushButton("Auto-fill All Excerpts")
    self.wp_autofill_all_excerpts_btn.setToolTip("Auto-generate snippet (≤55 words) from transcript for every post")
    self.wp_autofill_all_excerpts_btn.clicked.connect(self._autofill_all_excerpts)

    nav_layout.addWidget(nav_label)
    nav_layout.addWidget(self.wp_posts_list, 1)
    nav_layout.addWidget(self.wp_autofill_all_excerpts_btn)
    self.wp_posts_container.addWidget(self.wp_post_nav_widget)

    # Right Pane: Detailed post editor
    self.wp_post_editor_widget = QWidget()
    editor_layout = QVBoxLayout(self.wp_post_editor_widget)
    editor_layout.setContentsMargins(0, 0, 0, 0)
    editor_layout.setSpacing(6)

    post_header_row = QHBoxLayout()
    post_header_row.setContentsMargins(0, 0, 0, 0)
    post_header_row.setSpacing(6)
    self.wp_current_post_header = QLabel("<b>Post Settings</b>", self.wp_post_editor_widget)
    self.wp_current_post_header.setStyleSheet("color: #38bdf8; font-size: 12px;")
    post_header_row.addWidget(self.wp_current_post_header, 1)
    self.wp_jump_to_start_btn = QPushButton("Jump to Start", self.wp_post_editor_widget)
    self.wp_jump_to_start_btn.setToolTip("Move the main timeline playhead to this story's start time")
    self.wp_jump_to_start_btn.setStyleSheet("padding: 2px 8px; font-size: 11px;")
    self.wp_jump_to_start_btn.clicked.connect(lambda _checked=False: self._seek_main_timeline_to_post())
    post_header_row.addWidget(self.wp_jump_to_start_btn)
    editor_layout.addLayout(post_header_row)

    self.wp_post_editor_stack = QStackedWidget()
    self.wp_editor_body_page = QWidget()
    editor_body_layout = QVBoxLayout(self.wp_editor_body_page)
    editor_body_layout.setContentsMargins(0, 0, 0, 0)
    editor_body_layout.setSpacing(6)
    self._excluded_role_value = None

    # Determine layout style preference: 'tabs' (default), 'split', or 'classic'
    layout_style = str(self.settings.value("wordpress_layout_style", "tabs") or "tabs").lower().strip()

    # Title Field
    post_title_row = QHBoxLayout()
    post_title_row.addWidget(QLabel("Post Title:"))
    self.wp_title_edit = QLineEdit()
    self.wp_title_edit.textEdited.connect(self._on_title_edited)
    post_title_row.addWidget(self.wp_title_edit, 1)

    # Excerpt Field Box: Auto-expanding QTextEdit without internal grip bar
    excerpt_box = QVBoxLayout()
    excerpt_box.setSpacing(4)
    exc_hdr = QHBoxLayout()
    exc_lbl_text = "Excerpt / Description (≤55 words):" if layout_style == "classic" else "Post Excerpt / Teaser:"
    exc_hdr.addWidget(QLabel(exc_lbl_text))
    exc_hdr.addStretch()
    self.wp_auto_excerpt_btn = QPushButton("Generate from Story")
    self.wp_auto_excerpt_btn.setToolTip("Auto-generate excerpt from the current story's transcript")
    self.wp_auto_excerpt_btn.clicked.connect(self._auto_generate_current_excerpt)
    exc_hdr.addWidget(self.wp_auto_excerpt_btn)
    self.wp_inline_autofill_all_excerpts_btn = QPushButton("Auto-fill All Excerpts")
    self.wp_inline_autofill_all_excerpts_btn.setToolTip(
        "Auto-generate snippet (≤55 words) from transcript for every selected post"
    )
    self.wp_inline_autofill_all_excerpts_btn.clicked.connect(self._autofill_all_excerpts)
    self.wp_inline_autofill_all_excerpts_btn.setVisible(False)
    exc_hdr.addWidget(self.wp_inline_autofill_all_excerpts_btn)
    excerpt_box.addLayout(exc_hdr)

    self.wp_excerpt_edit = QTextEdit()
    self.wp_excerpt_edit.setAcceptRichText(False)
    self.wp_excerpt_edit.setTabChangesFocus(True)
    self.wp_excerpt_edit.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
    self.wp_excerpt_edit.setPlaceholderText("Enter a brief description or teaser for this post...")
    self.wp_excerpt_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    if layout_style == "classic":
        self.wp_excerpt_edit.setMaximumHeight(65)
    else:
        self.wp_excerpt_edit.setMinimumHeight(90)
    self.wp_excerpt_edit.textChanged.connect(self._on_excerpt_edited)
    excerpt_box.addWidget(self.wp_excerpt_edit, 1)

    # Custom Header / Footer Notice Section
    proj_meta = getattr(getattr(self, "main_window", None), "project_metadata", {}) or {}
    wp_proj_meta = proj_meta.get("wordpress", {}) if isinstance(proj_meta, dict) and isinstance(proj_meta.get("wordpress"), dict) else {}
    def _has_setting(key: str) -> bool:
        if hasattr(self.settings, "contains"):
            return bool(self.settings.contains(key))
        return self.settings.value(key, None) is not None

    if "custom_notice" in wp_proj_meta:
        saved_notice_text = str(wp_proj_meta.get("custom_notice") or "")
    elif _has_setting("wp_custom_text"):
        saved_notice_text = str(self.settings.value("wp_custom_text", "") or "")
    else:
        saved_notice_text = str(self.settings.value("wp_custom_notice", "") or "")
    if "notice_placement" in wp_proj_meta and wp_proj_meta.get("notice_placement"):
        saved_notice_pos = str(wp_proj_meta.get("notice_placement")).lower()
    elif _has_setting("wp_custom_text_pos"):
        saved_notice_pos = str(self.settings.value("wp_custom_text_pos", "top") or "top").lower()
    else:
        saved_notice_pos = str(self.settings.value("wp_notice_placement", "top") or "top").lower()

    self.wp_custom_section = CollapsibleSection("Custom Header / Footer Notice (Optional)", self, is_expanded=bool(saved_notice_text.strip()))
    self.wp_custom_text_edit = QTextEdit()
    self.wp_custom_text_edit.setAcceptRichText(False)
    self.wp_custom_text_edit.setTabChangesFocus(True)
    self.wp_custom_text_edit.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
    if saved_notice_text:
        self.wp_custom_text_edit.setPlainText(saved_notice_text)
    self.wp_custom_text_edit.setPlaceholderText(
        "e.g. Note: The following transcript was machine-generated and may contain some spelling errors or other inaccuracies."
    )
    self.wp_custom_text_edit.setMinimumHeight(45)
    self.wp_custom_text_edit.setMaximumHeight(85)
    self.wp_custom_section.add_widget(self.wp_custom_text_edit)

    wp_pos_row = QHBoxLayout()
    self.wp_pos_button_group = QButtonGroup(self)
    self.wp_rad_pos_top = QRadioButton("Place at top of post")
    self.wp_rad_pos_bottom = QRadioButton("Place at bottom of post")
    self.wp_pos_button_group.addButton(self.wp_rad_pos_top)
    self.wp_pos_button_group.addButton(self.wp_rad_pos_bottom)
    if saved_notice_pos == "bottom":
        self.wp_rad_pos_bottom.setChecked(True)
    else:
        self.wp_rad_pos_top.setChecked(True)
    wp_pos_row.addWidget(self.wp_rad_pos_top)
    wp_pos_row.addWidget(self.wp_rad_pos_bottom)
    wp_pos_row.addStretch()
    self.wp_custom_section.add_layout(wp_pos_row)

    def _sync_custom_notice():
        txt = self.wp_custom_text_edit.toPlainText().strip()
        pos = "top" if self.wp_rad_pos_top.isChecked() else "bottom"
        self.settings.setValue("wp_custom_text", txt)
        self.settings.setValue("wp_custom_text_pos", pos)
        self.settings.setValue("wp_custom_notice", txt)
        self.settings.setValue("wp_notice_placement", pos)
        pm = getattr(getattr(self, "main_window", None), "project_metadata", None)
        if isinstance(pm, dict):
            wpm = pm.setdefault("wordpress", {})
            wpm["custom_notice"] = txt
            wpm["notice_placement"] = pos

    self.wp_custom_text_edit.textChanged.connect(_sync_custom_notice)
    self.wp_rad_pos_top.toggled.connect(lambda _: _sync_custom_notice())

    # Dual Column: Authors and Categories Checklist
    tax_container = QHBoxLayout()
    tax_container.setSpacing(10)

    # Author selection column
    author_col = QVBoxLayout()
    author_col.setSpacing(3)
    auth_hdr = QHBoxLayout()
    auth_hdr.addWidget(QLabel("Authors:"))
    auth_hdr.addStretch()
    self.wp_clear_authors_btn = QPushButton("Clear")
    self.wp_clear_authors_btn.setStyleSheet("padding: 1px 6px; font-size: 10px;")
    self.wp_clear_authors_btn.clicked.connect(self._clear_current_authors)
    auth_hdr.addWidget(self.wp_clear_authors_btn)
    author_col.addLayout(auth_hdr)

    self.wp_author_filter_edit = QLineEdit()
    self.wp_author_filter_edit.setPlaceholderText("Filter authors...")
    self.wp_author_filter_edit.textChanged.connect(self._filter_authors_list)
    author_col.addWidget(self.wp_author_filter_edit)

    self.wp_author_list = QListWidget()
    self.wp_author_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    if layout_style == "classic":
        self.wp_author_list.setMaximumHeight(95)
    else:
        self.wp_author_list.setMinimumHeight(140)
    self.wp_author_list.itemChanged.connect(self._on_author_item_changed)
    author_col.addWidget(self.wp_author_list, 1)
    tax_container.addLayout(author_col, 1)

    # Category selection column
    cat_col = QVBoxLayout()
    cat_col.setSpacing(3)
    cat_hdr = QHBoxLayout()
    cat_hdr.addWidget(QLabel("Categories:"))
    cat_hdr.addStretch()
    self.wp_clear_cats_btn = QPushButton("Clear")
    self.wp_clear_cats_btn.setStyleSheet("padding: 1px 6px; font-size: 10px;")
    self.wp_clear_cats_btn.clicked.connect(self._clear_current_categories)
    cat_hdr.addWidget(self.wp_clear_cats_btn)
    cat_col.addLayout(cat_hdr)

    self.wp_category_filter_edit = QLineEdit()
    self.wp_category_filter_edit.setPlaceholderText("Filter categories...")
    self.wp_category_filter_edit.textChanged.connect(self._filter_categories_list)
    cat_col.addWidget(self.wp_category_filter_edit)

    self.wp_category_list = QListWidget()
    self.wp_category_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    if layout_style == "classic":
        self.wp_category_list.setMaximumHeight(95)
    else:
        self.wp_category_list.setMinimumHeight(140)
    self.wp_category_list.itemChanged.connect(self._on_category_item_changed)
    cat_col.addWidget(self.wp_category_list, 1)

    self.wp_cb_cats_apply_stories = QCheckBox("Apply to all stories (excludes Full Episode)")
    self.wp_cb_cats_apply_stories.setToolTip(
        "When checked while editing a Story, any category changes automatically apply to all other Stories without altering the Full Episode's categories."
    )
    saved_cats_apply = str(self.settings.value("wp_cats_apply_all_stories", "false")).lower() in ("true", "1", "yes")
    self.wp_cb_cats_apply_stories.setChecked(saved_cats_apply)
    self.wp_cb_cats_apply_stories.toggled.connect(self._on_cats_apply_all_stories_toggled)
    cat_col.addWidget(self.wp_cb_cats_apply_stories)
    tax_container.addLayout(cat_col, 1)

    # Featured Image Section (Thumbnail)
    self.wp_thumb_section = CollapsibleSection("Featured Image (Thumbnail)", self, is_expanded=True)
    wp_thumb_layout = QHBoxLayout()
    wp_thumb_layout.setSpacing(10)

    wp_thumb_controls = QVBoxLayout()
    wp_thumb_controls.setSpacing(6)

    self.wp_rad_thumb_none = QRadioButton("None")
    self.wp_rad_thumb_youtube = QRadioButton("YouTube default thumbnail")
    self.wp_rad_thumb_youtube.setToolTip("Use the default thumbnail image from the YouTube video page")
    self.wp_rad_thumb_youtube.setVisible(False)
    self.wp_rad_thumb_grab = QRadioButton("Grab frame from video")
    self.wp_rad_thumb_file = QRadioButton("Select custom image file...")
    self.wp_rad_thumb_none.setChecked(True)

    if not self._is_video_project:
        self.wp_rad_thumb_grab.setEnabled(False)
        self.wp_rad_thumb_grab.setText("Grab frame from video (Audio-only project)")
        self.wp_rad_thumb_grab.setToolTip("Video frame capture requires video media (audio-only file loaded)")

    wp_thumb_controls.addWidget(self.wp_rad_thumb_none)
    wp_thumb_controls.addWidget(self.wp_rad_thumb_youtube)
    wp_thumb_controls.addWidget(self.wp_rad_thumb_grab)

    # In-dialog Frame Scrubber & Stepper for WordPress
    self.wp_scrub_widget = QWidget()
    wp_scrub_vbox = QVBoxLayout(self.wp_scrub_widget)
    wp_scrub_vbox.setContentsMargins(16, 2, 4, 4)
    wp_scrub_vbox.setSpacing(4)

    self.wp_scrub_slider = QSlider(Qt.Orientation.Horizontal)
    self.wp_scrub_slider.setRange(0, 10000)
    self.wp_scrub_slider.valueChanged.connect(self._on_wp_slider_value_changed)
    wp_scrub_vbox.addWidget(self.wp_scrub_slider)

    wp_stepper_row = QHBoxLayout()
    wp_stepper_row.setSpacing(4)
    self.wp_step_back_sec_btn = QPushButton("◀ -1s")
    self.wp_step_back_sec_btn.setToolTip("Step backward 1 second")
    self.wp_step_back_sec_btn.clicked.connect(lambda: self._on_wp_step(-1.0))
    self.wp_step_back_frame_btn = QPushButton("◀ -1f")
    self.wp_step_back_frame_btn.setToolTip("Step backward 1 frame (~33ms)")
    self.wp_step_back_frame_btn.clicked.connect(lambda: self._on_wp_step(-0.0333))

    self.wp_scrub_time_label = QLabel("00:00:00.000")
    self.wp_scrub_time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.wp_scrub_time_label.setStyleSheet("padding: 2px 6px; background-color: #0f172a; border: 1px solid #334155; border-radius: 4px; font-family: monospace; font-size: 11px; font-weight: bold; color: #e2e8f0;")

    self.wp_step_fwd_frame_btn = QPushButton("+1f ▶")
    self.wp_step_fwd_frame_btn.setToolTip("Step forward 1 frame (~33ms)")
    self.wp_step_fwd_frame_btn.clicked.connect(lambda: self._on_wp_step(0.0333))
    self.wp_step_fwd_sec_btn = QPushButton("+1s ▶")
    self.wp_step_fwd_sec_btn.setToolTip("Step forward 1 second")
    self.wp_step_fwd_sec_btn.clicked.connect(lambda: self._on_wp_step(1.0))
    self.wp_sync_playhead_btn = QPushButton("⟳ Playhead")
    self.wp_sync_playhead_btn.setToolTip("Sync thumbnail position to the main timeline playhead")
    self.wp_sync_playhead_btn.clicked.connect(self._on_wp_sync_playhead)

    wp_stepper_row.addWidget(self.wp_step_back_sec_btn)
    wp_stepper_row.addWidget(self.wp_step_back_frame_btn)
    wp_stepper_row.addWidget(self.wp_scrub_time_label)
    wp_stepper_row.addWidget(self.wp_step_fwd_frame_btn)
    wp_stepper_row.addWidget(self.wp_step_fwd_sec_btn)
    wp_stepper_row.addWidget(self.wp_sync_playhead_btn)
    wp_stepper_row.addStretch()
    wp_scrub_vbox.addLayout(wp_stepper_row)
    self.wp_scrub_widget.setVisible(False)
    wp_thumb_controls.addWidget(self.wp_scrub_widget)

    wp_thumb_controls.addWidget(self.wp_rad_thumb_file)

    # Custom Browse Button row
    self.wp_browse_widget = QWidget()
    wp_browse_box = QHBoxLayout(self.wp_browse_widget)
    wp_browse_box.setContentsMargins(16, 2, 4, 4)
    wp_browse_box.setSpacing(6)
    self.wp_browse_thumb_btn = QPushButton("Browse Image...")
    self.wp_browse_thumb_btn.clicked.connect(self._on_wp_browse_thumb)
    wp_browse_box.addWidget(self.wp_browse_thumb_btn)
    wp_browse_box.addStretch()
    self.wp_browse_widget.setVisible(False)
    wp_thumb_controls.addWidget(self.wp_browse_widget)

    self.wp_thumb_path_label = QLabel("No image selected")
    self.wp_thumb_path_label.setStyleSheet("color: #64748b; font-size: 11px;")
    wp_thumb_controls.addWidget(self.wp_thumb_path_label)

    wp_thumb_layout.addLayout(wp_thumb_controls, stretch=2)

    wp_mode = get_active_theme_mode("dark")

    from plugins.wordpress.wp_thumb_ui import ClickableThumbnailLabel, open_featured_image_preview

    self.wp_thumb_preview_label = ClickableThumbnailLabel("No Thumbnail")
    self.wp_thumb_preview_label.setFixedSize(160, 90)
    self.wp_thumb_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.wp_thumb_preview_label.clicked.connect(lambda: open_featured_image_preview(self))
    if wp_mode == "light":
        self.wp_thumb_preview_label.setStyleSheet("border: 1px dashed #b6bcc4; border-radius: 4px; background-color: #eaedf0; color: #78808d; font-size: 10px;")
    elif wp_mode == "high_contrast":
        self.wp_thumb_preview_label.setStyleSheet("border: 1px dashed #ffffff; border-radius: 4px; background-color: #000000; color: #ffffff; font-size: 10px;")
    else:
        self.wp_thumb_preview_label.setStyleSheet("border: 1px dashed #475569; border-radius: 4px; background-color: #0f172a; color: #64748b; font-size: 10px;")
    wp_thumb_layout.addWidget(self.wp_thumb_preview_label, stretch=1)
    self.wp_thumb_section.add_layout(wp_thumb_layout)

    self.wp_img_meta_widget = QWidget()
    wp_img_meta_form = QFormLayout(self.wp_img_meta_widget)
    wp_img_meta_form.setContentsMargins(0, 6, 0, 0)
    wp_img_meta_form.setSpacing(6)

    self.wp_thumb_caption_edit = QLineEdit()
    self.wp_thumb_caption_edit.setPlaceholderText("Optional WordPress Media Library caption (e.g. photo credit)")
    self.wp_thumb_caption_edit.setToolTip(
        "Sets the WordPress Media Library caption field for the uploaded featured image. "
        "Basic HTML (such as credit links) is supported by WordPress."
    )
    wp_img_meta_form.addRow("Caption:", self.wp_thumb_caption_edit)

    self.wp_thumb_alt_edit = QLineEdit()
    self.wp_thumb_alt_edit.setPlaceholderText("Optional accessibility alt text describing the image")
    self.wp_thumb_alt_edit.setToolTip(
        "Sets the WordPress Media Library alt_text field for screen readers and SEO."
    )
    wp_img_meta_form.addRow("Alt Text:", self.wp_thumb_alt_edit)

    self.wp_img_meta_widget.setVisible(False)
    self.wp_thumb_section.add_widget(self.wp_img_meta_widget)
    self.wp_thumb_caption_edit.textChanged.connect(self._on_wp_thumb_meta_changed)
    self.wp_thumb_alt_edit.textChanged.connect(self._on_wp_thumb_meta_changed)

    self.wp_rad_thumb_none.toggled.connect(self._on_wp_thumb_mode_changed)
    self.wp_rad_thumb_youtube.toggled.connect(self._on_wp_thumb_mode_changed)
    self.wp_rad_thumb_grab.toggled.connect(self._on_wp_thumb_mode_changed)
    self.wp_rad_thumb_file.toggled.connect(self._on_wp_thumb_mode_changed)

    # Audio & Media Attachments Section
    self.wp_media_section = CollapsibleSection("Audio & Media Attachments", self, is_expanded=True)
    media_section_layout = QVBoxLayout()
    media_section_layout.setContentsMargins(4, 4, 4, 4)
    media_section_layout.setSpacing(6)

    self.wp_cb_include_audio = QCheckBox("Include audio files in WordPress export (upload audio and embed player)")
    self.wp_cb_include_audio.setToolTip(
        "When enabled, uploads audio recordings to the WordPress Media Library and embeds an audio player in each post. "
        "When disabled, exports only transcript text (and featured images, when selected), omitting audio file uploads."
    )
    is_video_proj = bool(getattr(self, "_is_video_project", False) or getattr(self.main_window, "current_media_is_video", False))
    proj_meta = getattr(self.main_window, "project_metadata", {}) if getattr(self, "main_window", None) else {}
    wp_proj_meta = proj_meta.get("wordpress", {}) if isinstance(proj_meta, dict) and isinstance(proj_meta.get("wordpress"), dict) else {}
    remote_src = proj_meta.get("remote_media_source", {}) if isinstance(proj_meta, dict) and isinstance(proj_meta.get("remote_media_source"), dict) else {}
    is_yt_remote = str(remote_src.get("provider") or "").lower() == "youtube"
    default_inc_audio = "false" if (is_video_proj or is_yt_remote) else "true"
    saved_inc_audio = str(self.settings.value("wp_include_audio", default_inc_audio)).lower() in ("true", "1", "yes")
    if is_yt_remote and wp_proj_meta.get("include_audio") is False:
        saved_inc_audio = False
    elif is_video_proj and not self.settings.contains("wp_include_audio"):
        saved_inc_audio = False
    self.wp_cb_include_audio.setChecked(saved_inc_audio)
    self.wp_cb_include_audio.toggled.connect(self._on_wp_include_audio_toggled)
    media_section_layout.addWidget(self.wp_cb_include_audio)
    from plugins.wordpress.episode_updater import sync_wp_audio_checkbox_label
    sync_wp_audio_checkbox_label(self)

    self.wp_cb_apply_fades = QCheckBox("Apply audio fades to story clips (fade-in && fade-out)")
    self.wp_cb_apply_fades.setToolTip(
        "When enabled, renders volume fade-in and fade-out ramps into new MP3 files before uploading them to WordPress. "
        "When disabled, exports story clips without fade envelope modifications."
    )
    saved_apply_fades = str(self.settings.value("wp_apply_audio_fades", "true")).lower() in ("true", "1", "yes")
    self.wp_cb_apply_fades.setChecked(saved_apply_fades)
    self.wp_cb_apply_fades.toggled.connect(lambda chk: self.settings.setValue("wp_apply_audio_fades", chk))
    self.wp_cb_include_audio.toggled.connect(self.wp_cb_apply_fades.setEnabled)
    self.wp_cb_apply_fades.setEnabled(self.wp_cb_include_audio.isChecked())
    media_section_layout.addWidget(self.wp_cb_apply_fades)

    local_mp3_row = QHBoxLayout()
    local_mp3_row.setContentsMargins(0, 0, 0, 0)
    local_mp3_row.setSpacing(6)
    self.wp_local_mp3_label = QLabel("Save local MP3 copy:")
    self.wp_local_mp3_mode_combo = QComboBox()
    self.wp_local_mp3_mode_combo.setObjectName("wp_local_mp3_mode_combo")
    self.wp_local_mp3_mode_combo.addItem("None (upload only)", "none")
    self.wp_local_mp3_mode_combo.addItem("Full Episode only", "full_only")
    self.wp_local_mp3_mode_combo.addItem("Individual Stories only", "stories_only")
    self.wp_local_mp3_mode_combo.addItem("Full Episode & Stories", "both")
    self.wp_local_mp3_mode_combo.setToolTip(
        "Optionally save a local copy of the MP3 audio files exported to WordPress "
        "into your project's Exports folder (or the source audio folder if unsaved)."
    )
    saved_local_mp3_mode = str(self.settings.value("wp_save_local_mp3_mode", "none") or "none").strip().lower()
    idx_local_mp3 = self.wp_local_mp3_mode_combo.findData(saved_local_mp3_mode)
    if idx_local_mp3 >= 0:
        self.wp_local_mp3_mode_combo.setCurrentIndex(idx_local_mp3)
    self.wp_local_mp3_mode_combo.currentIndexChanged.connect(
        lambda _idx=0: self.settings.setValue(
            "wp_save_local_mp3_mode",
            self.wp_local_mp3_mode_combo.currentData() or "none",
        )
    )
    self.wp_cb_include_audio.toggled.connect(self.wp_local_mp3_mode_combo.setEnabled)
    self.wp_cb_include_audio.toggled.connect(self.wp_local_mp3_label.setEnabled)
    self.wp_local_mp3_mode_combo.setEnabled(self.wp_cb_include_audio.isChecked())
    self.wp_local_mp3_label.setEnabled(self.wp_cb_include_audio.isChecked())
    local_mp3_row.addWidget(self.wp_local_mp3_label)
    local_mp3_row.addWidget(self.wp_local_mp3_mode_combo, 1)
    media_section_layout.addLayout(local_mp3_row)

    mp3_name_row = QHBoxLayout()
    mp3_name_row.setContentsMargins(0, 0, 0, 0)
    mp3_name_row.setSpacing(6)
    self.wp_mp3_filename_label = QLabel("MP3 Filename:")
    self.wp_mp3_filename_edit = QLineEdit()
    self.wp_mp3_filename_edit.setObjectName("wp_mp3_filename_edit")
    self.wp_mp3_filename_edit.setPlaceholderText("Automatic (from post title, e.g. my-episode.mp3)")
    self.wp_mp3_filename_edit.setToolTip(
        "Optional custom MP3 filename for this post (used for both the WordPress Media Library upload "
        "and the local Exports/ copy). Leave blank to generate automatically from the post title."
    )
    self.wp_mp3_filename_edit.textEdited.connect(self._on_wp_mp3_filename_edited)
    self.wp_cb_include_audio.toggled.connect(self.wp_mp3_filename_edit.setEnabled)
    self.wp_cb_include_audio.toggled.connect(self.wp_mp3_filename_label.setEnabled)
    self.wp_mp3_filename_edit.setEnabled(self.wp_cb_include_audio.isChecked())
    self.wp_mp3_filename_label.setEnabled(self.wp_cb_include_audio.isChecked())
    mp3_name_row.addWidget(self.wp_mp3_filename_label)
    mp3_name_row.addWidget(self.wp_mp3_filename_edit, 1)
    media_section_layout.addLayout(mp3_name_row)

    self.wp_media_section.add_layout(media_section_layout)

    # YouTube Video Embed section container
    self.wp_youtube_container_widget = QWidget()
    youtube_wrapper_layout = QVBoxLayout(self.wp_youtube_container_widget)
    youtube_wrapper_layout.setContentsMargins(0, 0, 0, 0)
    from plugins.wordpress.youtube_embed import setup_wp_youtube_ui
    setup_wp_youtube_ui(self, youtube_wrapper_layout)

    # Castos Seriously Simple Podcasting section container
    self.wp_castos_container_widget = QWidget()
    castos_wrapper_layout = QVBoxLayout(self.wp_castos_container_widget)
    castos_wrapper_layout.setContentsMargins(0, 0, 0, 0)
    from plugins.wordpress.castos import setup_castos_ui
    setup_castos_ui(self, castos_wrapper_layout)

    # Languages & Presentation Section
    self.wp_lang_section = CollapsibleSection("Transcript Languages & Presentation", self, is_expanded=True)
    wp_lang_checks = QHBoxLayout()
    src_code = self.main_window.source_language_code() if hasattr(self.main_window, "source_language_code") else "en"
    has_translation = False
    if hasattr(self.main_window, "get_spanish_translation_item"):
        trans_item = self.main_window.get_spanish_translation_item()
        if trans_item and isinstance(trans_item, dict):
            has_translation = bool(trans_item.get("segments"))

    if src_code == "es":
        self.wp_cb_es = QCheckBox("Spanish")
        self.wp_cb_es.setChecked(True)
        self.wp_cb_es.setEnabled(True)

        self.wp_cb_en = QCheckBox("English (Translated)")
        self.wp_cb_en.setChecked(has_translation)
        self.wp_cb_en.setEnabled(has_translation)
        if not has_translation:
            self.wp_cb_en.setToolTip("English translation is not available for this project. Generate a translation first to enable.")
    else:
        self.wp_cb_en = QCheckBox("English")
        self.wp_cb_en.setChecked(True)
        self.wp_cb_en.setEnabled(True)

        self.wp_cb_es = QCheckBox("Spanish (Translated)")
        self.wp_cb_es.setChecked(has_translation)
        self.wp_cb_es.setEnabled(has_translation)
        if not has_translation:
            self.wp_cb_es.setToolTip("Spanish translation is not available for this project. Generate a translation first to enable.")

    wp_lang_checks.addWidget(self.wp_cb_en)
    wp_lang_checks.addWidget(self.wp_cb_es)
    wp_lang_checks.addStretch()
    self.wp_lang_section.add_layout(wp_lang_checks)

    # Dual language options
    self.wp_pres_container = QWidget()
    pres_layout = QVBoxLayout(self.wp_pres_container)
    pres_layout.setContentsMargins(0, 4, 0, 0)
    pres_layout.setSpacing(6)

    prim_row = QHBoxLayout()
    prim_label = QLabel("Primary Language:")
    self.wp_primary_lang_combo = QComboBox()
    self.wp_primary_lang_combo.addItem("English", "en")
    self.wp_primary_lang_combo.addItem("Spanish", "es")
    idx = self.wp_primary_lang_combo.findData(src_code)
    if idx >= 0:
        self.wp_primary_lang_combo.setCurrentIndex(idx)
    else:
        self.wp_primary_lang_combo.setCurrentIndex(0)
    prim_row.addWidget(prim_label)
    prim_row.addWidget(self.wp_primary_lang_combo)
    prim_row.addStretch()
    pres_layout.addLayout(prim_row)

    pres_row = QHBoxLayout()
    pres_label = QLabel("Placement:")
    self.wp_pres_combo = QComboBox()
    self.wp_pres_combo.addItem("Interactive language toggle (Accordion)", "accordion")
    if src_code == "es":
        self.wp_pres_combo.addItem("Spanish first, English below", "es_first")
        self.wp_pres_combo.addItem("English first, Spanish below", "en_first")
    else:
        self.wp_pres_combo.addItem("English first, Spanish below", "en_first")
        self.wp_pres_combo.addItem("Spanish first, English below", "es_first")
    pres_row.addWidget(pres_label)
    pres_row.addWidget(self.wp_pres_combo)
    pres_row.addStretch()
    pres_layout.addLayout(pres_row)

    self.wp_accordion_pos_container = QWidget()
    acc_pos_layout = QHBoxLayout(self.wp_accordion_pos_container)
    acc_pos_layout.setContentsMargins(0, 4, 0, 4)
    acc_pos_label = QLabel("Accordion Position:")
    self.wp_accordion_pos_group = QButtonGroup(self)
    self.wp_rad_acc_top = QRadioButton("Place at top (before transcript)")
    self.wp_rad_acc_bottom = QRadioButton("Place at bottom (after transcript)")
    self.wp_accordion_pos_group.addButton(self.wp_rad_acc_top)
    self.wp_accordion_pos_group.addButton(self.wp_rad_acc_bottom)

    saved_acc_pos = str(self.settings.value("wp_accordion_pos", "top") or "top").lower()
    if saved_acc_pos == "bottom":
        self.wp_rad_acc_bottom.setChecked(True)
    else:
        self.wp_rad_acc_top.setChecked(True)

    acc_pos_layout.addWidget(acc_pos_label)
    acc_pos_layout.addWidget(self.wp_rad_acc_top)
    acc_pos_layout.addWidget(self.wp_rad_acc_bottom)
    acc_pos_layout.addStretch()
    pres_layout.addWidget(self.wp_accordion_pos_container)

    def update_wp_accordion_pos_visibility():
        is_acc = self.wp_pres_combo.currentData() == "accordion"
        self.wp_accordion_pos_container.setVisible(is_acc)

    self.wp_pres_combo.currentIndexChanged.connect(update_wp_accordion_pos_visibility)

    def on_wp_primary_lang_changed():
        p_code = self.wp_primary_lang_combo.currentData()
        prev_pres = self.wp_pres_combo.currentData()
        self.wp_pres_combo.blockSignals(True)
        self.wp_pres_combo.clear()
        self.wp_pres_combo.addItem("Interactive language toggle (Accordion)", "accordion")
        if p_code == "es":
            self.wp_pres_combo.addItem("Spanish first, English below", "es_first")
            self.wp_pres_combo.addItem("English first, Spanish below", "en_first")
        else:
            self.wp_pres_combo.addItem("English first, Spanish below", "en_first")
            self.wp_pres_combo.addItem("Spanish first, English below", "es_first")
        match_idx = self.wp_pres_combo.findData(prev_pres)
        self.wp_pres_combo.setCurrentIndex(match_idx if match_idx >= 0 else 0)
        self.wp_pres_combo.blockSignals(False)
        update_wp_accordion_pos_visibility()

    self.wp_primary_lang_combo.currentIndexChanged.connect(on_wp_primary_lang_changed)
    self.wp_lang_section.add_widget(self.wp_pres_container)

    def update_wp_pres_visibility():
        both = self.wp_cb_en.isChecked() and self.wp_cb_es.isChecked()
        self.wp_pres_container.setVisible(both)
        if both:
            update_wp_accordion_pos_visibility()

    self.wp_cb_en.toggled.connect(update_wp_pres_visibility)
    self.wp_cb_es.toggled.connect(update_wp_pres_visibility)
    update_wp_pres_visibility()
    update_wp_accordion_pos_visibility()

    # Cross-Linking Section (Full Episode & Stories)
    self.wp_crosslink_section = CollapsibleSection("Episode & Story Cross-Linking (Full Episode & All Stories)", self, is_expanded=True)
    crosslink_layout = QVBoxLayout()
    crosslink_layout.setContentsMargins(4, 4, 4, 4)
    crosslink_layout.setSpacing(6)

    self.wp_cb_link_parent = QCheckBox("Add link to Full Episode post in individual story posts")
    self.wp_cb_link_parent.setToolTip("When exporting a Full Episode along with stories, automatically adds a notice linking each story back to the parent episode post.")
    saved_link_parent = str(self.settings.value("wp_link_parent_episode", "true")).lower() in ("true", "1", "yes")
    self.wp_cb_link_parent.setChecked(saved_link_parent)
    crosslink_layout.addWidget(self.wp_cb_link_parent)

    parent_pos_row = QHBoxLayout()
    self.wp_parent_pos_group = QButtonGroup(self)
    self.wp_rad_parent_top = QRadioButton("Place at top of story post")
    self.wp_rad_parent_bottom = QRadioButton("Place at bottom of story post")
    self.wp_parent_pos_group.addButton(self.wp_rad_parent_top)
    self.wp_parent_pos_group.addButton(self.wp_rad_parent_bottom)
    saved_parent_pos = str(self.settings.value("wp_parent_episode_pos", "bottom") or "bottom").lower()
    if saved_parent_pos == "top":
        self.wp_rad_parent_top.setChecked(True)
    else:
        self.wp_rad_parent_bottom.setChecked(True)
    parent_pos_row.addWidget(self.wp_rad_parent_top)
    parent_pos_row.addWidget(self.wp_rad_parent_bottom)
    parent_pos_row.addStretch()
    crosslink_layout.addLayout(parent_pos_row)

    template_row = QHBoxLayout()
    template_row.addWidget(QLabel("Notice Text:"))
    self.wp_parent_template_edit = QLineEdit()
    self.wp_parent_template_edit.setPlaceholderText("This story was broadcast as part of {episode_link}.")
    saved_template = str(self.settings.value("wp_parent_template", "This story was broadcast as part of {episode_link}.") or "")
    self.wp_parent_template_edit.setText(saved_template)
    template_row.addWidget(self.wp_parent_template_edit)
    crosslink_layout.addLayout(template_row)

    self.wp_cb_update_parent_toc = QCheckBox("Append story index (Table of Contents) with links to Full Episode post")
    self.wp_cb_update_parent_toc.setToolTip("Once all individual stories are published, automatically updates the Full Episode post with a linked table of contents of all stories.")
    saved_update_toc = str(self.settings.value("wp_update_parent_toc", "true")).lower() in ("true", "1", "yes")
    self.wp_cb_update_parent_toc.setChecked(saved_update_toc)
    crosslink_layout.addWidget(self.wp_cb_update_parent_toc)
    self.wp_crosslink_section.add_layout(crosslink_layout)

    # Legacy dummy bulk box to ensure zero regression for mock widgets and callers
    self.wp_bulk_box = QWidget()
    self.wp_bulk_box.setVisible(False)

    # High-contrast, theme-adaptive stylesheet for tabs
    if wp_mode == "light":
        p_bg, p_bd, t_bg, t_fg, s_bg, s_fg, s_bd, h_bg, h_fg = "#ffffff", "#cbd5e1", "#f1f5f9", "#475569", "#0284c7", "#ffffff", "#0284c7", "#e2e8f0", "#0f172a"
    elif wp_mode == "high_contrast":
        p_bg, p_bd, t_bg, t_fg, s_bg, s_fg, s_bd, h_bg, h_fg = "#000000", "#ffffff", "#000000", "#ffffff", "#ffffff", "#000000", "#ffffff", "#333333", "#ffffff"
    else:
        p_bg, p_bd, t_bg, t_fg, s_bg, s_fg, s_bd, h_bg, h_fg = "#0f172a", "#334155", "#1e293b", "#94a3b8", "#0284c7", "#ffffff", "#38bdf8", "#334155", "#f8fafc"

    tab_style = (
        f"QTabWidget#wp_editor_tabs::pane {{ border: 1px solid {p_bd}; border-radius: 6px; background-color: {p_bg}; top: -1px; }}\n"
        f"QTabWidget#wp_editor_tabs QTabBar::tab {{ background-color: {t_bg}; color: {t_fg}; font-size: 11px; font-weight: 600; padding: 7px 16px; margin-right: 4px; border-top-left-radius: 6px; border-top-right-radius: 6px; border: 1px solid {p_bd}; border-bottom: none; }}\n"
        f"QTabWidget#wp_editor_tabs QTabBar::tab:selected {{ background-color: {s_bg}; color: {s_fg}; font-weight: bold; border: 1px solid {s_bd}; border-bottom: none; }}\n"
        f"QTabWidget#wp_editor_tabs QTabBar::tab:hover:!selected {{ background-color: {h_bg}; color: {h_fg}; }}"
    )

    # Assemble into configured layout style (Tabs, Split, or Classic)
    if layout_style == "tabs":
        self.wp_editor_tabs = QTabWidget()
        self.wp_editor_tabs.setObjectName("wp_editor_tabs")
        self.wp_editor_tabs.setStyleSheet(tab_style)

        # Tab 1: Post Content (Title, Full Excerpt Box, Custom Notice Splitter)
        tab_content = QWidget()
        t1_layout = QVBoxLayout(tab_content)
        t1_layout.setContentsMargins(8, 8, 8, 8)
        t1_layout.setSpacing(8)
        t1_layout.addLayout(post_title_row)

        content_splitter = QSplitter(Qt.Orientation.Vertical)
        exc_container = QWidget()
        exc_cont_layout = QVBoxLayout(exc_container)
        exc_cont_layout.setContentsMargins(0, 0, 0, 0)
        exc_cont_layout.setSpacing(4)
        exc_cont_layout.addLayout(excerpt_box)
        content_splitter.addWidget(exc_container)
        content_splitter.addWidget(self.wp_custom_section)
        content_splitter.setStretchFactor(0, 3)
        content_splitter.setStretchFactor(1, 1)
        t1_layout.addWidget(content_splitter, 1)
        self.wp_editor_tabs.addTab(tab_content, "Post Content")

        # Tab 2: Authors & Taxonomy (Side-by-side lists with filter inputs)
        tab_tax = QWidget()
        t2_layout = QVBoxLayout(tab_tax)
        t2_layout.setContentsMargins(8, 8, 8, 8)
        t2_layout.setSpacing(8)
        t2_layout.addLayout(tax_container, 1)

        # Optional per-post Tags row (hidden by default unless enabled in WordPress Settings / Preferences)
        self.wp_tags_row_widget = QWidget(tab_tax)
        tags_row_layout = QHBoxLayout(self.wp_tags_row_widget)
        tags_row_layout.setContentsMargins(0, 2, 0, 0)
        tags_row_layout.setSpacing(8)
        self.wp_tags_label = QLabel("Tags:", self.wp_tags_row_widget)
        self.wp_tags_edit = QLineEdit(self.wp_tags_row_widget)
        self.wp_tags_edit.setPlaceholderText("Optional comma-separated post tags (e.g., news, city-budget)")
        self.wp_tags_edit.textChanged.connect(self._on_wp_tags_changed)
        tags_row_layout.addWidget(self.wp_tags_label)
        tags_row_layout.addWidget(self.wp_tags_edit, 1)
        t2_layout.addWidget(self.wp_tags_row_widget)
        _show_tags = str(self.settings.value("wp_show_tags_field", "false") or "false").strip().lower() in ("true", "1", "yes", "on")
        self.wp_tags_row_widget.setVisible(_show_tags)
        self.wp_editor_tabs.addTab(tab_tax, "Authors && Taxonomy")

        # Tab 3: Podcast & Media (Thumbnail frame grabber, audio attachment & Castos feeds)
        tab_media = QWidget()
        tab_media_scroll = QScrollArea()
        tab_media_scroll.setWidgetResizable(True)
        tab_media_scroll.setFrameShape(QFrame.Shape.NoFrame)
        tab_media_inner = QWidget()
        t3_layout = QVBoxLayout(tab_media_inner)
        t3_layout.setContentsMargins(8, 8, 8, 8)
        t3_layout.setSpacing(8)
        t3_layout.addWidget(self.wp_thumb_section)
        t3_layout.addWidget(self.wp_youtube_container_widget)
        t3_layout.addWidget(self.wp_media_section)
        t3_layout.addWidget(self.wp_castos_container_widget)
        t3_layout.addStretch()
        tab_media_scroll.setWidget(tab_media_inner)
        t3_outer = QVBoxLayout(tab_media)
        t3_outer.setContentsMargins(0, 0, 0, 0)
        t3_outer.addWidget(tab_media_scroll)
        self.wp_editor_tabs.addTab(tab_media, "Media")

        # Tab 4: Publishing & Formatting (Transcript languages & Episode cross-linking)
        if not getattr(self, "metadata_editor_mode", False):
            tab_pub = QWidget()
            tab_pub_scroll = QScrollArea()
            tab_pub_scroll.setWidgetResizable(True)
            tab_pub_scroll.setFrameShape(QFrame.Shape.NoFrame)
            tab_pub_inner = QWidget()
            t4_layout = QVBoxLayout(tab_pub_inner)
            t4_layout.setContentsMargins(8, 8, 8, 8)
            t4_layout.setSpacing(8)
            t4_layout.addWidget(self.wp_lang_section)
            t4_layout.addWidget(self.wp_crosslink_section)
            t4_layout.addStretch()
            tab_pub_scroll.setWidget(tab_pub_inner)
            t4_outer = QVBoxLayout(tab_pub)
            t4_outer.setContentsMargins(0, 0, 0, 0)
            t4_outer.addWidget(tab_pub_scroll)
            self.wp_editor_tabs.addTab(tab_pub, "Publishing && Formatting")

            # Tab 5: Update & Schedule (Existing Post URL, Update Scope, Replace Audio, Publication Date & Status)
            self.wp_update_schedule_tab = QWidget()
            tab_upd_scroll = QScrollArea()
            tab_upd_scroll.setWidgetResizable(True)
            tab_upd_scroll.setFrameShape(QFrame.Shape.NoFrame)
            tab_upd_inner = QWidget()
            t5_layout = QVBoxLayout(tab_upd_inner)
            t5_layout.setContentsMargins(8, 8, 8, 8)
            t5_layout.setSpacing(8)
            from plugins.wordpress.episode_updater import setup_wp_mode_and_date_ui
            setup_wp_mode_and_date_ui(self, self._wp_mode_host_layout, details_parent=t5_layout)
            t5_layout.addStretch()
            tab_upd_scroll.setWidget(tab_upd_inner)
            t5_outer = QVBoxLayout(self.wp_update_schedule_tab)
            t5_outer.setContentsMargins(0, 0, 0, 0)
            t5_outer.addWidget(tab_upd_scroll)
            self.wp_editor_tabs.addTab(self.wp_update_schedule_tab, "Update && Schedule")
        else:
            from plugins.wordpress.episode_updater import setup_wp_mode_and_date_ui
            setup_wp_mode_and_date_ui(self, self._wp_mode_host_layout)

        editor_body_layout.addWidget(self.wp_editor_tabs, 1)

    elif layout_style == "split":
        from plugins.wordpress.episode_updater import setup_wp_mode_and_date_ui
        setup_wp_mode_and_date_ui(self, self._wp_mode_host_layout)
        self.wp_split_widget = QWidget()
        split_layout = QHBoxLayout(self.wp_split_widget)
        split_layout.setContentsMargins(0, 0, 0, 0)
        split_layout.setSpacing(12)

        # Left Column: Title, Excerpt, Custom Notice, Thumbnail, YouTube, Media
        left_col = QVBoxLayout()
        left_col.setSpacing(8)
        left_col.addLayout(post_title_row)
        left_col.addLayout(excerpt_box)
        left_col.addWidget(self.wp_custom_section)
        left_col.addWidget(self.wp_thumb_section)
        left_col.addWidget(self.wp_youtube_container_widget)
        left_col.addWidget(self.wp_media_section)
        left_col.addStretch()
        split_layout.addLayout(left_col, 3)

        # Right Column: Authors, Categories, Castos Podcast, Languages, Crosslink
        right_col = QVBoxLayout()
        right_col.setSpacing(8)
        right_col.addLayout(tax_container)
        right_col.addWidget(self.wp_castos_container_widget)
        if not getattr(self, "metadata_editor_mode", False):
            right_col.addWidget(self.wp_lang_section)
            right_col.addWidget(self.wp_crosslink_section)
        right_col.addStretch()
        split_layout.addLayout(right_col, 2)

        editor_body_layout.addWidget(self.wp_split_widget, 1)

    else:
        # Classic Vertical Accordion Stack
        from plugins.wordpress.episode_updater import setup_wp_mode_and_date_ui
        setup_wp_mode_and_date_ui(self, self._wp_mode_host_layout)
        editor_body_layout.addLayout(post_title_row)
        editor_body_layout.addLayout(excerpt_box)
        editor_body_layout.addLayout(tax_container)
        editor_body_layout.addWidget(self.wp_thumb_section)
        editor_body_layout.addWidget(self.wp_youtube_container_widget)
        editor_body_layout.addWidget(self.wp_media_section)
        editor_body_layout.addWidget(self.wp_castos_container_widget)
        editor_body_layout.addWidget(self.wp_custom_section)
        if not getattr(self, "metadata_editor_mode", False):
            editor_body_layout.addWidget(self.wp_lang_section)
            editor_body_layout.addWidget(self.wp_crosslink_section)

    # Page 1: Clean placeholder shown when focusing an unchecked item in Custom Selection
    self.wp_excluded_placeholder = QWidget()
    excl_outer = QVBoxLayout(self.wp_excluded_placeholder)
    excl_outer.setContentsMargins(16, 24, 16, 24)
    excl_outer.addStretch(1)

    excl_card = QFrame()
    excl_card.setObjectName("wp_excluded_placeholder_card")
    excl_card.setFrameShape(QFrame.Shape.StyledPanel)
    excl_card.setStyleSheet(
        f"QFrame#wp_excluded_placeholder_card {{ background-color: {p_bg}; border: 1px solid {p_bd}; border-radius: 8px; }}"
    )
    excl_card_layout = QVBoxLayout(excl_card)
    excl_card_layout.setContentsMargins(24, 24, 24, 24)
    excl_card_layout.setSpacing(10)

    self.wp_excluded_title_label = QLabel("<b>Not included in this export</b>")
    self.wp_excluded_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.wp_excluded_title_label.setWordWrap(True)
    self.wp_excluded_title_label.setStyleSheet("font-size: 13px; border: none; background: transparent;")
    excl_card_layout.addWidget(self.wp_excluded_title_label)

    self.wp_excluded_desc_label = QLabel(
        "Check the box next to this item in the Items to Export sidebar (or click below) "
        "to include it in this export and configure its WordPress settings."
    )
    self.wp_excluded_desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    self.wp_excluded_desc_label.setWordWrap(True)
    self.wp_excluded_desc_label.setStyleSheet(f"color: {t_fg}; font-size: 11px; border: none; background: transparent;")
    excl_card_layout.addWidget(self.wp_excluded_desc_label)

    btn_center_row = QHBoxLayout()
    btn_center_row.addStretch()
    self.wp_include_in_export_btn = QPushButton("Include in Export")
    self.wp_include_in_export_btn.setToolTip("Check this item in the Items to Export sidebar and open its WordPress settings")
    self.wp_include_in_export_btn.clicked.connect(lambda: include_excluded_item_in_export(self))
    btn_center_row.addWidget(self.wp_include_in_export_btn)
    btn_center_row.addStretch()
    excl_card_layout.addLayout(btn_center_row)

    excl_outer.addWidget(excl_card)
    excl_outer.addStretch(2)

    self.wp_post_editor_stack.addWidget(self.wp_editor_body_page)
    self.wp_post_editor_stack.addWidget(self.wp_excluded_placeholder)
    self.wp_post_editor_stack.setCurrentWidget(self.wp_editor_body_page)
    editor_layout.addWidget(self.wp_post_editor_stack, 1)

    self.wp_posts_container.addWidget(self.wp_post_editor_widget)
    self.wp_posts_container.setSizes([260, 680])
    self.wp_posts_container.setStretchFactor(0, 0)
    self.wp_posts_container.setStretchFactor(1, 1)
    wp_layout.addWidget(self.wp_posts_container, 1)

    self.wp_posts_list.currentRowChanged.connect(self._on_wp_post_selection_changed)
    self.wp_posts_list.itemDoubleClicked.connect(self._on_wp_post_double_clicked)

    # Load cached metadata
    self._populate_wp_export_metadata(force_refresh=False)
    self.rebuild_post_items()

    # Metadata Refresh Button Row
    meta_btn_row = QHBoxLayout()
    self.wp_refresh_meta_btn = QPushButton("Refresh WordPress Metadata")
    self.wp_refresh_meta_btn.setToolTip("Fetch fresh Author and Category lists from WordPress site")
    self.wp_refresh_meta_btn.clicked.connect(self._refresh_wp_metadata)
    meta_btn_row.addStretch()
    meta_btn_row.addWidget(self.wp_refresh_meta_btn)
    wp_layout.addLayout(meta_btn_row)

    if getattr(self, "metadata_editor_mode", False):
        self.wp_lang_section.setVisible(False)
        self.wp_crosslink_section.setVisible(False)
        self.wp_media_section.setVisible(False)

    # Connection status footer
    wp_conn_layout = QHBoxLayout()
    self.wp_conn_status = QLabel("WordPress: Checking connection...")
    self.wp_conn_status.setStyleSheet("color: #94a3b8; font-size: 11px;")
    self.wp_settings_btn = QPushButton("WordPress Settings...")
    self.wp_settings_btn.clicked.connect(self._open_wp_settings)
    wp_conn_layout.addWidget(self.wp_conn_status)
    wp_conn_layout.addStretch()
    wp_conn_layout.addWidget(self.wp_settings_btn)
    wp_layout.addLayout(wp_conn_layout)

    self._update_wp_conn_status()

    # Tier 1 Offline Spellcheck on WordPress publishing metadata fields
    try:
        from spellcheck_helper import OfflineSpellChecker
        from spellcheck_widgets import attach_spellcheck

        _main_win = getattr(self, "main_window", None)
        _wp_spell = OfflineSpellChecker(main_window=_main_win)
        for _w in (
            getattr(self, "wp_title_edit", None),
            getattr(self, "wp_excerpt_edit", None),
            getattr(self, "wp_custom_text_edit", None),
            getattr(self, "wp_thumb_caption_edit", None),
            getattr(self, "wp_thumb_alt_edit", None),
        ):
            if _w is not None:
                attach_spellcheck(_w, main_window=_main_win, spellchecker=_wp_spell)
    except Exception:
        import logging
        logging.getLogger(__name__).warning("Failed to attach WordPress tab spellcheckers", exc_info=True)

    wp_scroll.setWidget(wp_scroll_content)
    wp_page_layout.addWidget(wp_scroll)


def _format_excluded_role_label(tab_widget: Any, role_value: Optional[int]) -> str:
    """Return a clean human-readable name for a sidebar role value (-1 or story index)."""
    if role_value is None:
        return ""
    mw = getattr(tab_widget, "main_window", None)
    if int(role_value) < 0:
        return "Full Episode"
    vocab = get_story_vocabulary(mw)
    stories = getattr(mw, "stories", []) or []
    idx = int(role_value)
    prefix = f"{vocab.singular} {idx + 1}"
    if 0 <= idx < len(stories):
        raw_title = str(getattr(stories[idx], "title", "") or "").strip()
        if raw_title and raw_title.lower() != prefix.lower():
            return f"{prefix}: {raw_title}"
    return prefix


def show_wp_excluded_placeholder(tab_widget: Any, role_value: Optional[int]) -> None:
    """Hide per-post metadata controls and explain that the focused item is unchecked for export."""
    if not hasattr(tab_widget, "wp_post_editor_stack") or not hasattr(tab_widget, "wp_excluded_placeholder"):
        return
    tab_widget._excluded_role_value = int(role_value) if role_value is not None else None
    item_label = _format_excluded_role_label(tab_widget, tab_widget._excluded_role_value)
    if item_label:
        esc = html.escape(item_label)
        if hasattr(tab_widget, "wp_current_post_header"):
            tab_widget.wp_current_post_header.setText(f"<b>{esc} — Not Included in Export</b>")
        tab_widget.wp_excluded_title_label.setText(f"<b>{esc} is not included in this export.</b>")
        tab_widget.wp_excluded_desc_label.setText(
            "Check the box next to this item in the Items to Export sidebar (or click below) "
            "to include it in this export and configure its WordPress settings."
        )
        tab_widget.wp_include_in_export_btn.setVisible(True)
    else:
        if hasattr(tab_widget, "wp_current_post_header"):
            tab_widget.wp_current_post_header.setText("<b>Post Settings — No Items Selected</b>")
        tab_widget.wp_excluded_title_label.setText("<b>No items are selected for export.</b>")
        tab_widget.wp_excluded_desc_label.setText(
            "Check one or more items in the Items to Export sidebar to include them "
            "and configure their WordPress settings."
        )
        tab_widget.wp_include_in_export_btn.setVisible(False)
    tab_widget.wp_post_editor_stack.setCurrentWidget(tab_widget.wp_excluded_placeholder)


def hide_wp_excluded_placeholder(tab_widget: Any) -> None:
    """Restore the active WordPress post metadata editor controls."""
    if not hasattr(tab_widget, "wp_post_editor_stack") or not hasattr(tab_widget, "wp_editor_body_page"):
        return
    tab_widget._excluded_role_value = None
    tab_widget.wp_post_editor_stack.setCurrentWidget(tab_widget.wp_editor_body_page)


def include_excluded_item_in_export(tab_widget: Any) -> bool:
    """Check the currently focused excluded item in ExportStorySelectorSidebar and open its editor."""
    role_val = getattr(tab_widget, "_excluded_role_value", None)
    if role_val is None:
        return False
    dlg = tab_widget.window() if callable(getattr(tab_widget, "window", None)) else None
    sidebar = getattr(dlg, "story_selector_sidebar", None)
    if sidebar is None:
        return False
    if int(role_val) < 0:
        sidebar.set_include_full_episode(True, emit=True)
        if hasattr(tab_widget, "select_full_episode"):
            tab_widget.select_full_episode()
        return True
    existing = sidebar.get_selected_indices()
    updated = sorted(set(existing) | {int(role_val)})
    sidebar.set_selected_indices(updated, emit=True)
    if hasattr(tab_widget, "select_story_index"):
        tab_widget.select_story_index(int(role_val))
    return True


def sync_wp_excluded_state_for_sidebar(
    tab_widget: Any,
    ext_sidebar: bool,
    fallback_row: int = 0,
) -> Optional[int]:
    """Return the wp_post_items row to display, or None if the Not Included placeholder was shown."""
    if not ext_sidebar:
        hide_wp_excluded_placeholder(tab_widget)
        return fallback_row
    dlg = tab_widget.window() if callable(getattr(tab_widget, "window", None)) else None
    sidebar = getattr(dlg, "story_selector_sidebar", None)
    active_role = sidebar.get_active_role_value() if (sidebar is not None and hasattr(sidebar, "get_active_role_value")) else None
    items = getattr(tab_widget, "wp_post_items", None) or []

    if not items:
        show_wp_excluded_placeholder(tab_widget, active_role)
        return None
    if active_role is not None and sidebar is not None and hasattr(sidebar, "is_role_checked"):
        if not sidebar.is_role_checked(active_role):
            show_wp_excluded_placeholder(tab_widget, active_role)
            return None
        # Match active checked row so including/clicking stays locked to the focused sidebar item
        for idx, post in enumerate(items):
            is_full = bool(
                post.get("is_parent_episode")
                or post.get("task_label") == "Full Episode"
                or post.get("story_index") is None
            )
            if (active_role < 0 and is_full) or (active_role >= 0 and post.get("story_index") == active_role):
                hide_wp_excluded_placeholder(tab_widget)
                return idx
    hide_wp_excluded_placeholder(tab_widget)
    return fallback_row
