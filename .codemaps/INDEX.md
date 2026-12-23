# Repository Symbol Index & API Map

> Generated: 2026-12-23 20:52:47 | Total Files: 276
> Use `python scripts/generate_symbol_index.py --outline <file>` for exact line numbers.

## Modules Overview

| Module | Lines | Summary | Primary Classes / Functions |
| :--- | :---: | :--- | :--- |
| `RadioTVSegmenter.py` | 871 | Radio & TV Segmenter — v3.14.1 | `MainWindow`, `main()` |
| `ai_job_guard.py` | 122 | ai_job_guard.py — Cross-process active AI job registry an... | `register_active_ai_job()`, `unregister_active_ai_job()`, `get_other_active_ai_jobs()`, `confirm_concurrent_ai_job()` |
| `assembly/__init__.py` | 87 | assembly — Multi-Window Paper-Edit & Story Builder Projec... | - |
| `assembly/audio_polish.py` | 400 | assembly/audio_polish.py — Headless Room Tone Fill & EBU ... | `normalize_source_key()`, `resolve_room_tone_spec()`, `decode_room_tone_sample_pcm16()`, `synthesize_room_tone_loop_pcm16()` *(+6 more)* |
| `assembly/background_worker.py` | 326 | assembly/background_worker.py — Background QThread Worker... | `StoryBuilderExportWorker`, `ClipWaveformPeaksWorker`, `ClipAuditionRenderWorker`, `LoudnessProbeWorker` *(+1 more)* |
| `assembly/canvas_widget.py` | 4849 | assembly/canvas_widget.py — Single-Document Word-Processo... | `StoryBuilderWorkspace`, `compute_adjacent_edit_point()`, `format_broadcast_runtime()` |
| `assembly/clipboard.py` | 931 | assembly/clipboard.py — Dual-Format OS Clipboard & Smart ... | `build_clip_from_transcript_selection()`, `extract_clips_from_main_window()`, `extract_clip_from_main_window()`, `extract_full_transcript_clips()` *(+7 more)* |
| `assembly/cut_pause_ops.py` | 439 | assembly/cut_pause_ops.py — Headless Soft-Cut & Long-Paus... | `count_soft_cuts()`, `capture_hidden_soft_cut_anchors()`, `reinterleave_hidden_soft_cuts()`, `soft_cut_clip_by_id()` *(+9 more)* |
| `assembly/export_dialog.py` | 584 | assembly/export_dialog.py — Story Builder Export Dialog. | `StoryBuilderExportDialog` |
| `assembly/exporter.py` | 908 | assembly/exporter.py — Headless Story Builder Multi-Track... | `build_rough_cut_ffmpeg_command()`, `export_assembly_rough_cut_audio()`, `export_assembly_reaper_rpp()`, `export_assembly_edl()` *(+4 more)* |
| `assembly/model.py` | 918 | assembly/model.py — Headless Story Builder / Assembly Pro... | `AssemblyClip`, `AssemblySourceRef`, `AssemblyProject`, `story_builder_title_tag()` *(+6 more)* |
| `assembly/peak_slicer.py` | 215 | assembly/peak_slicer.py — Headless Source-File Waveform P... | `SourcePeakCache`, `slice_assembly_peaks_from_sources()` |
| `assembly/preferences.py` | 486 | assembly/preferences.py — Headless Story Builder Preferen... | `sanitize_filename_suffix()`, `apply_story_builder_filename_suffix()`, `resolve_story_builder_default_save_path()`, `parse_silence_duration_input()` *(+7 more)* |
| `assembly/preview_renderer.py` | 704 | assembly/preview_renderer.py — Background FFmpeg Stitched... | `AssemblyPreviewSession`, `AssemblyPreviewRenderWorker`, `recommended_preview_peak_bins()`, `resolve_playable_preview_segments()` *(+4 more)* |
| `assembly/reaper_sync.py` | 1050 | assembly/reaper_sync.py — Headless Scoped Editorial Round... | `DivergenceWarning`, `EditorialReconcileResult`, `get_reaper_editorial_push_paths()`, `get_reaper_editorial_pull_paths()` *(+12 more)* |
| `assembly/script_editor.py` | 3441 | assembly/script_editor.py — Descript-Style Single-Documen... | `StoryScriptSpellHighlighter`, `StoryScriptDocumentEdit`, `format_narration_estimate()` |
| `assembly/script_ergonomics.py` | 526 | assembly/script_ergonomics.py — Headless Script Editor Er... | `clamp_font_scale_pct()`, `font_pt_for_scale()`, `format_font_scale_label()`, `parse_font_scale_label()` *(+8 more)* |
| `assembly/script_formatting.py` | 463 | assembly/script_formatting.py — Headless Broadcast Script... | `sanitize_highlight_name()`, `normalize_format_spans()`, `split_text_into_styled_runs()`, `toggle_format_on_spans()` *(+5 more)* |
| `assembly/silence_ops.py` | 261 | assembly/silence_ops.py — Headless Story Builder Silence ... | `format_silence_duration()`, `format_silence_marker()`, `insert_silence_at_timeline_time()`, `replace_time_range_with_silence()` *(+4 more)* |
| `assembly/source_bin.py` | 289 | assembly/source_bin.py — Headless Source Bin .rtvs Projec... | `extract_transcript_snippet()`, `build_source_ref_from_rtvs()`, `extract_marked_clips_from_source()`, `extract_full_transcript_clips_from_source()` |
| `assembly/speaker_relabel.py` | 295 | assembly/speaker_relabel.py — Speaker Picker & Source-Awa... | `StoryBuilderSpeakerScopeDialog`, `SpeakerNamePickerDialog`, `apply_speaker_relabel()`, `prompt_relabel_story_speaker()` |
| `assembly/standard_flatten.py` | 695 | assembly/standard_flatten.py — Headless Story Builder → S... | `build_standard_project_from_assembly()`, `flatten_assembly_to_standard_project()`, `build_standard_project_from_reaper_render()`, `write_standard_project_from_reaper_render()` |
| `assembly/streaming_player.py` | 995 | assembly/streaming_player.py — On-Demand Streaming PCM Pl... | `StreamingTimelineBuffer`, `StoryBuilderStreamPlayer`, `build_atempo_filter_chain()`, `synthesize_silence_pcm16()` *(+4 more)* |
| `assembly/trim_dialog.py` | 424 | assembly/trim_dialog.py — Visual Mini-Waveform Trimmer Di... | `_TrimWaveformCanvas`, `ClipTrimDialog` |
| `assembly/trim_engine.py` | 1293 | assembly/trim_engine.py — Headless Word-Level Trimming, C... | `ensure_clip_words()`, `trim_or_split_clip_by_word_indices()`, `split_clip_at_word_index()`, `reconcile_runs_to_clips()` *(+11 more)* |
| `assembly/undo_stack.py` | 88 | assembly/undo_stack.py — Dedicated Snapshot-Based Undo/Re... | `StoryBuilderClipsCommand`, `compress_clips_snapshot()`, `decompress_clips_snapshot()`, `serialize_clips_snapshot()` *(+1 more)* |
| `audio_normalization.py` | 526 | Radio & TV Story Segmenter — Audio Loudness Probing & Nor... | `LoudnessReport`, `parse_ebur128_summary()`, `probe_media_duration_seconds()`, `probe_media_loudness()` *(+2 more)* |
| `audio_normalization_worker.py` | 140 | Background QThread worker for non-blocking EBU R128 loudn... | `AudioLoudnessProbeWorker`, `VideoAudioRemuxWorker` |
| `audio_replacement.py` | 760 | Headless audio replacement validation, video-stream remux... | `AudioReplacementValidation`, `is_video_source_file()`, `probe_media_streams_and_duration()`, `validate_replacement_audio()` *(+6 more)* |
| `background_workers.py` | 987 | Radio & TV Story Segmenter — Background Worker Threads & ... | `StoryAutoDetectWorker`, `WaveformWorker`, `get_waveform_peak_cache_path()`, `read_waveform_peak_cache()` *(+2 more)* |
| `backup_manager.py` | 852 | Unified State Serialization & Local Backup & Restore Engine. | `serialize_user_data_stores()`, `compute_data_checksum()`, `serialize_preferences()`, `serialize_keyboard_shortcuts()` *(+8 more)* |
| `batch_dialog.py` | 979 | Radio & TV Story Segmenter — Batch Processing Dialog & Dr... | `BatchFileListWidget`, `BatchProcessingDialog`, `is_supported_batch_media()`, `collect_batch_media_paths()` *(+1 more)* |
| `benchmark.py` | 248 | Radio & TV Story Segmenter — Performance & Speed Benchmar... | `run_stream_json_benchmark()`, `run_cli_benchmark()`, `main()` |
| `benchmark_dialog.py` | 804 | benchmark_dialog.py - PySide6 Graphical Benchmark Dialog ... | `create_benchmark_dialog()` |
| `benchmark_engine.py` | 913 | benchmark_engine.py - Core High-Precision Performance Ben... | `BenchmarkEngine` |
| `benchmark_models.py` | 465 | benchmark_models.py - Benchmark Data Models, Audio Genera... | `BenchmarkMetric`, `ProcessingEstimates`, `get_app_data_dir()`, `get_candidate_sample_audio_paths()` *(+9 more)* |
| `bootstrap.py` | 379 | Install-safe startup environment configuration for Radio ... | `NullWriter`, `init_null_streams_and_hf_env()`, `patch_av_open()`, `app_data_dir()` *(+7 more)* |
| `build_installer.py` | 505 | Build the installable Radio & TV Segmenter application wi... | `find_tool()`, `run()`, `provision_optional_runtime_tools()`, `sync_installer_scripts()` *(+3 more)* |
| `bump_version.py` | 520 | bump_version.py — Automated Version Synchronization Engine | `normalize_version()`, `get_current_version()`, `compute_bump()`, `detect_modified_plugins()` *(+3 more)* |
| `cache_manager.py` | 974 | Radio & TV Segmenter — Cache management, disk usage scann... | `ClearCacheDialog`, `register_active_thumbnail_dir()`, `unregister_active_thumbnail_dir()`, `get_active_thumbnail_dirs()` *(+4 more)* |
| `cache_workers.py` | 146 | Radio & TV Segmenter — Background QThread workers for Cle... | `CacheScanWorker`, `CachePurgeWorker`, `detach_cache_worker()` |
| `comment_widgets.py` | 368 | comment_widgets.py - Range-Anchored Comments Panel & Comm... | `CommentEditorDialog`, `CommentCardWidget`, `CommentsPanel` |
| `core_utils.py` | 817 | Radio & TV Segmenter — Core filesystem, path, timing, and... | `StoryVocabulary`, `safe_process_events()`, `get_active_theme_mode()`, `apply_window_titlebar_theme()` *(+28 more)* |
| `diagnostic_batch_tests.py` | 19 | Diagnostic batch and editing workflow test bench facade. | `DiagnosticBatchTestsMixin` |
| `diagnostic_cloud_and_system_tests.py` | 22 | Diagnostic cloud, voice, and system runtime test bench fa... | `DiagnosticCloudAndSystemTestsMixin` |
| `diagnostic_core_tests.py` | 980 | Diagnostic test bench suite component. | `DiagnosticCoreTestsMixin` |
| `diagnostic_dialog.py` | 535 | PySide6 Graphical Test Bench Dialog for Radio & TV Story ... | `run_stream_json_diagnostics()`, `create_diagnostic_dialog()` |
| `diagnostic_editor_tests.py` | 19 | Diagnostic editor and find-replace test bench facade. | `DiagnosticEditorTestsMixin` |
| `diagnostic_export_tests.py` | 25 | Diagnostic export test bench facade aggregating modular t... | `DiagnosticExportTestsMixin` |
| `diagnostic_helpers.py` | 155 | Helper fixtures, module resolvers, and DiagnosticItem for... | `DiagnosticItem`, `generate_synthetic_wav()` |
| `diagnostic_loudness_tests.py` | 411 | Radio & TV Story Segmenter — Diagnostic Loudness Normaliz... | `DiagnosticLoudnessTestsMixin` |
| `diagnostic_selector.py` | 202 | Smart Diagnostic Test Selector for Radio & TV Story Segme... | `get_modified_files()`, `has_git_changes()`, `detect_changed_tokens()`, `select_diagnostic_items()` |
| `diagnostic_speaker_cleanup_tests.py` | 1049 | Diagnostic tests for Phase 2 features: minimum story leng... | `DiagnosticSpeakerCleanupTestsMixin` |
| `diagnostic_wordpress_tests.py` | 109 | Diagnostic tests for WordPress PublishPress Author mappin... | `DiagnosticWordPressTestsMixin` |
| `diagnostics/__init__.py` | 28 | Modular diagnostic test mixin components for the RTVS Tes... | - |
| `diagnostics/assembly_model_clipboard_tests.py` | 1536 | Diagnostic tests for Milestone 4.1: Story Builder Model, ... | `_MockMimeData`, `_MockClipboard`, `_StubStatusBar`, `DiagnosticAssemblyModelClipboardTestsMixin` |
| `diagnostics/audit_coverage_tests.py` | 3829 | Headless diagnostic coverage tests for static wiring audi... | `_InMemorySettingsStore`, `DiagnosticAuditCoverageTestsMixin` |
| `diagnostics/batch_export_tests.py` | 559 | Batch processing, drag-and-drop ingestion, PDF, and DAW e... | `DiagnosticBatchExportTestsMixin` |
| `diagnostics/cloud_storage_tests.py` | 736 | Plugin interface, project persistence, cache management, ... | `DiagnosticCloudStorageTestsMixin` |
| `diagnostics/desktop_runtime_tests.py` | 443 | Desktop-runtime diagnostic tests requiring real PySide6, ... | `DiagnosticDesktopRuntimeTestsMixin` |
| `diagnostics/editing_workflow_tests.py` | 590 | Fades, translation routing, speaker dialog flow, story bo... | `DiagnosticEditingWorkflowTestsMixin` |
| `diagnostics/editor_guides_and_daw_tests.py` | 901 | Find-replace, user guides viewer, and REAPER DAW companio... | `DiagnosticEditorGuidesAndDawTestsMixin` |
| `diagnostics/editor_story_ui_tests.py` | 909 | Story transcript highlighting, smart copy, duration & hea... | `DiagnosticEditorStoryUiTestsMixin` |
| `diagnostics/export_pipeline.py` | 931 | Multi-format export pipeline, scope slicing, and audio ca... | `DiagnosticExportPipelineMixin` |
| `diagnostics/export_wordpress_core.py` | 854 | WordPress export scope, content formatting, and YouTube e... | `DiagnosticExportWordPressCoreMixin` |
| `diagnostics/export_wordpress_media.py` | 896 | WordPress featured image metadata and Castos podcast diag... | `DiagnosticExportWordPressMediaMixin` |
| `diagnostics/export_wordpress_upload.py` | 685 | WordPress multi-story upload, Gutenberg hygiene, and audi... | `DiagnosticExportWordPressUploadMixin` |
| `diagnostics/reaper_sync_tests.py` | 607 | diagnostics/reaper_sync_tests.py — Scoped REAPER Editoria... | `DiagnosticReaperSyncTestsMixin` |
| `diagnostics/show_profiles_tests.py` | 791 | Diagnostic unit tests for Unified Show Profiles (Mileston... | `_DictSettingsStore`, `DiagnosticShowProfilesTestsMixin` |
| `diagnostics/story_builder_ergonomics_tests.py` | 327 | diagnostics/story_builder_ergonomics_tests.py — Headless ... | `_MemSettings`, `DiagnosticStoryBuilderErgonomicsTestsMixin` |
| `diagnostics/system_runtime_tests.py` | 609 | System runtime, updater, theme, packaging, roadmap, and m... | `DiagnosticSystemRuntimeTestsMixin` |
| `diagnostics/voice_and_media_tests.py` | 708 | Voice profile matching, waveform peak cache, and playback... | `DiagnosticVoiceAndMediaTestsMixin` |
| `diagnostics/youtube_import_cache_tests.py` | 383 | Diagnostic tests for YouTube Episode Import, yt-dlp runne... | `DiagnosticYouTubeImportCacheTestsMixin` |
| `dialogs.py` | 440 | Radio & TV Story Segmenter — Audio Loudness Normalization... | `AudioLoudnessNormalizationDialog` |
| `diarization_processing.py` | 951 | Speaker diarization process management for Radio & TV Sto... | `DiarizationProcessingMixin` |
| `embedded_guides.py` | 38 | Auto-generated offline fallback user guides synchronized ... | `get_embedded_guide()`, `get_all_embedded_guide_ids()` |
| `export/__init__.py` | 67 | Export package for Radio & TV Story Segmenter. | - |
| `export/audio.py` | 337 | Radio & TV Story Segmenter — Broadcast Audio Rendering & ... | `build_audio_fade_filter()`, `export_audio_track()`, `extract_audio_clip()` |
| `export/daw.py` | 37 | DAW and NLE timeline interchange formatters for Radio & T... | - |
| `export/dialog.py` | 1909 | Unified Export Dialog for Radio & TV Story Segmenter. | `UnifiedExportDialog` |
| `export/docx.py` | 584 | Word (.docx) export formatter for Radio & TV Story Segmen... | `inject_native_comments_to_docx()`, `create_story_docx()`, `filter_story_source_segments()` |
| `export/mp3_quality.py` | 123 | Headless MP3 export quality presets and FFmpeg codec argu... | `normalize_mp3_quality_preset()`, `get_mp3_quality_spec()`, `get_saved_mp3_export_quality()`, `build_mp3_ffmpeg_codec_args()` |
| `export/pdf.py` | 477 | PDF export formatter for Radio & TV Story Segmenter. | `TranscriptPdfWriter` |
| `export/reorder_dialog.py` | 255 | export/reorder_dialog.py — Dialog for customizing the dis... | `ReorderExportDestinationsDialog`, `get_export_destinations_order()`, `save_export_destinations_order()` |
| `export/rpp_writer.py` | 210 | export/rpp_writer.py — Shared Headless Cockos REAPER (.rp... | `sanitize_rpp_token()`, `sanitize_rpp_path()`, `sanitize_rpp_note_line()`, `reaper_source_type()` *(+4 more)* |
| `export/show_profile_bar.py` | 323 | Compact Show Profile selector bar & wiring helper for Uni... | `attach_show_profile_controls()`, `refresh_show_profiles_combo()`, `apply_selected_show_profile()`, `apply_default_show_profile_on_open()` *(+1 more)* |
| `export/story_selector.py` | 471 | Checkable story/segment selection sidebar for UnifiedExpo... | `ExportStorySelectorSidebar` |
| `export/subtitles.py` | 277 | Subtitle and timeline formatters for Radio & TV Story Seg... | `format_subtitle_timestamp()`, `format_srt_timestamp()`, `format_vtt_timestamp()`, `format_cue_timestamp()` *(+9 more)* |
| `export/timeline.py` | 1016 | Multi-Platform Timeline and DAW Interchange Engine for Ra... | `reaper_color_from_hex()`, `format_edl_timestamp()`, `build_timeline_clips()`, `generate_reaper_project()` *(+8 more)* |
| `export_dialogs.py` | 733 | Radio & TV Story Segmenter — Export Dialogs & Scope Selec... | `ExportDialogsMixin`, `show_export_completion_dialog()` |
| `export_documents.py` | 817 | Radio & TV Story Segmenter — Document, Transcript & Timel... | `ExportDocumentsMixin` |
| `export_media_clipper.py` | 434 | Radio & TV Story Segmenter — Media Clipper & Audio Track ... | `ExportMediaClipperMixin` |
| `export_story_pipeline.py` | 1054 | Radio & TV Story Segmenter — Story & Full Episode Export ... | `ExportStoryPipelineMixin` |
| `glossary_dialog.py` | 498 | Custom Vocabulary & Glossary Dialog. | `GlossaryDialog` |
| `gpu_acceleration.py` | 336 | Radio & TV Segmenter v1.1.1 — optional GPU acceleration r... | `GpuAccelerationInstallWorker`, `GpuAccelerationMixin` |
| `id3_artwork.py` | 151 | id3_artwork.py — Automatic ID3 Embedded Cover-Art Optimiz... | `optimize_id3_cover_art()` |
| `id3_editor.py` | 789 | ID3 Tag Editor module for Radio & TV Segmenter. | `ID3TagEditorDialog` |
| `id3_tags.py` | 991 | Headless ID3v2 tag reader, writer, and project-metadata h... | `empty_id3_tags()`, `has_any_id3_tags()`, `serialize_id3_tags_for_project()`, `deserialize_id3_tags_from_project()` *(+15 more)* |
| `installer/build_tools/__init__.py` | 50 | Modular build utilities for Radio & TV Segmenter PyInstal... | - |
| `installer/build_tools/config.py` | 251 | Build configuration constants and CLI argument parser. | `parse_build_args()` |
| `installer/build_tools/env_checks.py` | 188 | Environment validation, external tool resolution, and sub... | `exe_name()`, `find_tool()`, `check_cpu_only_torch()`, `torch_windows_binary_flags()` *(+1 more)* |
| `installer/build_tools/packaging.py` | 387 | Bundle pruning, plugin archive packaging, runtime tools, ... | `provision_optional_runtime_tools()`, `prune_unneeded_bundled_files()`, `sync_installer_scripts()`, `compile_windows_installer()` *(+1 more)* |
| `installer/pyinstaller/torch_dll_hook.py` | 70 | PyInstaller runtime hook for Windows ML/native DLL resolu... | - |
| `media_batch.py` | 1970 | Radio & TV Segmenter v1.1.1 — media batch responsibilities. | `MediaBatchMixin` |
| `model_cleanup_dialog.py` | 595 | Manage Models dialog and shared runtime cleanup helpers f... | `ModelCleanupDialog`, `format_directory_size()` |
| `model_install_workers.py` | 286 | Radio & TV Segmenter — Model Download and Installation Ba... | `WhisperModelInstallWorker`, `DiarizationModelInstallWorker`, `PathRemovalWorker`, `get_diarization_model_dir()` *(+1 more)* |
| `model_management.py` | 695 | Radio & TV Segmenter v1.1.1 — model management responsibi... | `_DummyTranslationWorker`, `ModelManagementMixin` |
| `playback_controller.py` | 761 | Radio & TV Story Segmenter — Media Player Transport & Pla... | `PlaybackControllerMixin` |
| `playback_preferences.py` | 1042 | Radio & TV Story Segmenter — Playback Preferences & Appli... | `PlaybackPreferencesMixin` |
| `plugin_base.py` | 235 | Radio & TV Segmenter — Plugin Base Interfaces and Manifest. | `PluginManifest`, `BasePlugin`, `ExportDestination` |
| `plugins/__init__.py` | 6 | Radio & TV Segmenter — Plugin Architecture Package. | - |
| `plugins/base.py` | 6 | Radio & TV Segmenter — Plugin Base Interfaces and Manifes... | - |
| `plugins/github_dialog.py` | 641 | GitHub plugins browser and installer dialog with multi-se... | `GitHubPluginsDialog` |
| `plugins/installer_workers.py` | 326 | Background QThread workers for querying, downloading, and... | `GitHubPluginsWorker`, `GitHubDownloadWorker`, `GitHubBatchDownloadWorker`, `get_official_plugins_catalog()` |
| `plugins/manager.py` | 728 | Radio & TV Segmenter — Plugin Manager and Discovery Engine. | `PluginManager`, `is_valid_plugin_id()`, `parse_plugin_version_tuple()`, `is_newer_plugin_version()` |
| `plugins/manager_dialog.py` | 630 | Plugin and Add-On Manager Dialog for inspecting, enabling... | `PluginManagerDialog` |
| `plugins/translation/__init__.py` | 9 | Language Translation Plugin for Radio & TV Segmenter. | - |
| `plugins/translation/plugin.py` | 58 | Language Translation Plugin for Radio & TV Segmenter. | `Plugin` |
| `plugins/translation/runtime_entry.py` | 49 | CLI entry point for the isolated translation runtime. | `emit()`, `main()` |
| `plugins/translation/support.py` | 173 | Small dependency-light helpers shared by the translation ... | `configure_ssl_certificates()`, `get_app_data_dir()`, `get_legacy_models_storage_dirs()`, `get_models_storage_dir()` *(+2 more)* |
| `plugins/translation/worker.py` | 698 | Translation plugin worker. | `TranslationWorker` |
| `plugins/version_utils.py` | 30 | Version parsing and semantic comparison utilities for the... | `parse_plugin_version_tuple()`, `is_newer_plugin_version()` |
| `plugins/wordpress/__init__.py` | 6 | WordPress Publisher Plugin for Radio & TV Segmenter. | - |
| `plugins/wordpress/authors.py` | 143 | Pure-Python helpers for WordPress user and PublishPress A... | `extract_checked_author_ids()`, `is_author_item_selected()`, `resolve_selected_author_names()`, `count_selected_authors()` *(+1 more)* |
| `plugins/wordpress/castos.py` | 725 | Seriously Simple Podcasting (Castos) integration for Word... | `format_castos_duration()`, `build_castos_post_meta()`, `copy_podcast_meta()`, `fetch_castos_feeds()` *(+5 more)* |
| `plugins/wordpress/client.py` | 2705 | WordPress Plugin — Client, Credential Storage, and Upload... | `WordPressClient`, `WordPressSettingsDialog`, `WordPressPreferencesPage`, `format_rich_text_to_html()` *(+6 more)* |
| `plugins/wordpress/episode_lookup.py` | 623 | Headless WordPress episode lookup, REST parsing, slug/dat... | `splice_wp_transcript_into_content()`, `replace_wp_audio_in_content()`, `extract_slug_or_id_from_url()`, `clean_html_to_plain_excerpt()` *(+5 more)* |
| `plugins/wordpress/episode_updater.py` | 66 | Backward-compatible facade for WordPress Existing Episode... | - |
| `plugins/wordpress/episode_updater_ui.py` | 880 | Qt UI panels and dialog for WordPress existing episode lo... | `LoadWordPressEpisodeDialog`, `sync_wp_audio_checkbox_label()`, `load_episode_updater_from_post()`, `apply_fetched_post_to_tab()` *(+2 more)* |
| `plugins/wordpress/export_destination.py` | 977 | WordPress Export Destination for UnifiedExportDialog. | `WordPressExportDestination`, `WordPressPostMetadataDialog` |
| `plugins/wordpress/plugin.py` | 105 | WordPress Publisher Plugin for Radio & TV Segmenter. | `Plugin` |
| `plugins/wordpress/pub_date_picker.py` | 341 | Non-focus-stealing click-to-drop-down calendar & time pic... | `_PublicationDatePickerPopup`, `PublicationDateLineEdit` |
| `plugins/wordpress/wordpress_dialog.py` | 28 | Backward-compatible facade for legacy WordPress dialog im... | `generate_wp_excerpt()` |
| `plugins/wordpress/wp_completion_dialog.py` | 175 | Completion and error summary dialogs for WordPress exports. | `open_exports_folder()`, `show_wordpress_export_summary()` |
| `plugins/wordpress/wp_metadata_ui.py` | 43 | UI helper for populating WordPress author, category, and ... | `apply_wp_metadata_lists()` |
| `plugins/wordpress/wp_post_builder.py` | 480 | Post item builder, transcript slicing, and video frame ex... | `capture_video_frame()`, `get_primary_text_slice()`, `build_wp_post_items()`, `sync_featured_image_meta()` |
| `plugins/wordpress/wp_preflight.py` | 656 | Non-blocking pre-flight checklist and MP3 filename helper... | `PreFlightItem`, `WordPressPreFlightDialog`, `is_wp_preflight_enabled()`, `set_wp_preflight_enabled()` *(+7 more)* |
| `plugins/wordpress/wp_publish_dialog.py` | 638 | WordPress single-story publish dialog with featured image... | `WordPressPublishDialog` |
| `plugins/wordpress/wp_show_profile.py` | 292 | WordPress Show Profile sparse default resolution and appl... | `resolve_wp_category_ids()`, `resolve_wp_author_ids()`, `resolve_wp_podcast_feeds()`, `apply_wp_show_profile_to_posts()` *(+1 more)* |
| `plugins/wordpress/wp_tab_widget.py` | 1159 | WordPress export tab configuration widget and preview con... | `WordPressExportTabWidget` |
| `plugins/wordpress/wp_thumb_ui.py` | 414 | UI presentation controller for WordPress Featured Image c... | `ClickableThumbnailLabel`, `FeaturedImageLightboxDialog`, `set_preview_pixmap()`, `clear_preview_pixmap()` *(+4 more)* |
| `plugins/wordpress/wp_thumbnail_defaults.py` | 445 | Headless YouTube-source featured image defaults, thumbnai... | `extract_youtube_id_headless()`, `get_youtube_thumbnail_cache_path()`, `get_youtube_source_info()`, `resolve_post_youtube_video_id()` *(+6 more)* |
| `plugins/wordpress/wp_ui_builder.py` | 1044 | UI layout construction and widget setup for WordPressExpo... | `setup_wp_tab_ui()`, `show_wp_excluded_placeholder()`, `hide_wp_excluded_placeholder()`, `include_excluded_item_in_export()` *(+1 more)* |
| `plugins/wordpress/wp_workers.py` | 363 | Background QThread worker for publishing individual WordP... | `WordPressPublishWorker`, `YouTubeThumbnailFetchWorker`, `WordPressMetadataWorker`, `WPVideoFrameCaptureWorker` *(+4 more)* |
| `plugins/wordpress/youtube_embed.py` | 672 | YouTube Video Embed helpers, Gutenberg iframe generator, ... | `extract_youtube_video_id()`, `build_youtube_embed_block()`, `setup_wp_youtube_ui()`, `update_youtube_status_label()` *(+4 more)* |
| `plugins/youtube/__init__.py` | 9 | YouTube Video Publisher Plugin for Radio & TV Segmenter. | - |
| `plugins/youtube/export_destination.py` | 691 | YouTube Export Destination for UnifiedExportDialog with Z... | `YouTubeExportTabWidget`, `YouTubeExportDestination`, `capture_video_frame()` |
| `plugins/youtube/frame_worker.py` | 28 | Background QThread worker for non-blocking YouTube thumbn... | `YouTubeFrameCaptureWorker` |
| `plugins/youtube/guide_dialog.py` | 147 | Interactive Assisted Upload Guide Dialog for YouTube Studio. | `YouTubeAssistedUploadGuideDialog` |
| `plugins/youtube/plugin.py` | 289 | YouTube Video Publisher Plugin for Radio & TV Segmenter. | `YouTubeSettingsDialog`, `Plugin`, `capture_video_frame()` |
| `plugins/youtube/yt_dlp_runner.py` | 902 | Headless yt-dlp runtime provisioner, URL parser, metadata... | `extract_youtube_id_strict()`, `normalize_quality_preset()`, `normalize_cookie_browser()`, `get_format_selector_for_preset()` *(+18 more)* |
| `plugins/youtube/yt_import_dialog.py` | 829 | Qt Dialogs for importing existing YouTube videos, re-down... | `LoadYouTubeEpisodeDialog`, `populate_project_from_youtube_import()`, `open_yt_dlp_updater_dialog()`, `prompt_load_youtube_episode_dialog()` *(+1 more)* |
| `plugins/youtube/yt_import_workers.py` | 269 | Background QThread workers for yt-dlp provisioning, YouTu... | `YtDlpInstallWorker`, `YouTubeProbeWorker`, `YouTubeDownloadWorker`, `YtDlpVersionWorker` |
| `preferences_dialog.py` | 1121 | Radio & TV Story Segmenter — Preferences Modal Dialog. | `PreferencesDialogMixin` |
| `preferences_reset.py` | 832 | Radio & TV Story Segmenter — Preferences Reset & Factory ... | `RestoreSelectedSettingsDialog`, `PreferencesResetMixin` |
| `preferences_reset_dialog.py` | 661 | Radio & TV Segmenter — Preferences reset and factory defa... | `RestoreSelectedSettingsDialog`, `PreferencesResetMixin` |
| `preferences_tab_daw.py` | 344 | preferences_tab_daw.py — External Audio & Video Editors P... | `build_external_editors_tab()` |
| `preferences_tab_show_profiles.py` | 291 | preferences_tab_show_profiles.py — Show Profiles Preferen... | `build_show_profiles_tab()` |
| `preferences_tab_story_builder.py` | 450 | preferences_tab_story_builder.py — Story Builder Preferen... | `build_story_builder_tab()` |
| `preferences_tabs_core.py` | 691 | Radio & TV Story Segmenter — Preferences Modal Core Tab B... | `build_general_tab()`, `build_shortcuts_tab()`, `build_audio_hardware_tab()`, `build_updates_tab()` *(+2 more)* |
| `preferences_tabs_media.py` | 742 | Radio & TV Story Segmenter — Preferences Modal Media & Wo... | `build_playback_timeline_tab()`, `build_detection_tab()`, `build_batch_tab()`, `build_cleanup_tab()` *(+1 more)* |
| `preview_manager.py` | 270 | AI Studio Web Preview Manager for Radio & TV Story Segmen... | `get_project_version()`, `restore_preview()`, `sync_version()`, `main()` |
| `process_lifecycle.py` | 256 | Radio & TV Segmenter — Subprocess tracking and OS-level j... | `init_child_process_job_isolation()`, `bind_subprocess_to_job()`, `register_process()`, `unregister_process()` *(+3 more)* |
| `processing.py` | 1398 | Radio & TV Segmenter v3.3.29 — processing responsibilities. | `RuntimeSetupWorker`, `ProcessingMixin` |
| `project_data_purge_dialog.py` | 169 | Modal dialog allowing users to selectively clear/purge pr... | `ProjectDataPurgeDialog` |
| `project_export.py` | 524 | Radio & TV Story Segmenter — Unified Project & Media Expo... | `ProjectExportMixin` |
| `project_lifecycle.py` | 3103 | Radio & TV Story Segmenter — Project Lifecycle & Persiste... | `ProjectLifecycleMixin` |
| `project_serialization.py` | 126 | Radio & TV Segmenter — Project file serialization and saf... | `sanitize_project_data_for_storage()`, `serialize_rtvs_project()`, `deserialize_rtvs_project()`, `read_rtvs_project_file()` *(+1 more)* |
| `project_state_mixin.py` | 375 | Radio & TV Story Segmenter — Project State, Undo/Redo & P... | `ProjectStateMixin` |
| `prs_shared.py` | 1542 |  | `ProjectMetadataDict`, `ResizableTextEdit`, `CollapsibleSection`, `ExportDialog` *(+9 more)* |
| `qt_compat.py` | 961 | Radio & TV Segmenter — Headless Qt / PySide6 Compatibilit... | `MockClassMeta`, `DynamicMock`, `MockModule`, `_DummyQtMeta` *(+23 more)* |
| `radio_tv_story_segmenter_worker.py` | 226 | Radio & TV Story Segmenter — AI Background Subprocess Wor... | `main()` |
| `reaper_bridge.py` | 1218 | reaper_bridge.py — REAPER DAW Companion Bridge & Inter-Pr... | `get_reaper_ipc_paths()`, `reaper_color_from_hex()`, `get_reaper_clip_notes_and_markers()`, `build_reaper_cue_payload()` *(+13 more)* |
| `reaper_bundle_paths.py` | 160 | reaper_bundle_paths.py — Single-Folder REAPER Round-Trip ... | `ReaperProjectBundle`, `normalize_bundle_stem()`, `resolve_bundle_render_dir()`, `resolve_final_standard_rtvs_path()` *(+1 more)* |
| `reaper_kb_sync.py` | 378 | Safe REAPER action registration and non-overwriting short... | `ReaperScriptSpec`, `ReaperKbRegistrationResult`, `is_reaper_running()`, `resolve_reaper_kb_ini_path()` *(+2 more)* |
| `reaper_launcher.py` | 708 | Radio & TV Story Segmenter — One-Click "Open in REAPER" E... | `format_rtvs_clip_id_tag()`, `extract_rtvs_clip_id_from_notes()`, `is_valid_reaper_executable()`, `get_default_reaper_candidate_paths()` *(+8 more)* |
| `reaper_return_dialog.py` | 241 | reaper_return_dialog.py — Unified "Returned from REAPER" ... | `ReaperReturnDialog` |
| `reaper_return_mapper.py` | 678 | reaper_return_mapper.py — Headless REAPER Return Region/M... | `ReaperRegion`, `ReaperPointMarker`, `parse_reaper_regions()`, `parse_reaper_point_markers()` *(+9 more)* |
| `reaper_send_dialog.py` | 278 | reaper_send_dialog.py — Compact "Send to REAPER" Options ... | `SendToReaperDialog` |
| `remote_media_cache.py` | 641 | Headless Managed Remote Media Cache for YouTube and WordP... | `RemoteMediaCacheManager`, `format_bytes_human()`, `get_remote_media_cache_dir()`, `is_path_inside_cache()` *(+2 more)* |
| `remote_media_cache_dialog.py` | 447 | Qt Dialog for inspecting and managing the Managed Remote ... | `ManageCachedMediaDialog`, `get_configured_cache_cap_gb()`, `find_redownload_provider()`, `reattach_downloaded_media_to_project()` *(+1 more)* |
| `roadmap_manager.py` | 260 | roadmap_manager.py — Automated Roadmap & N-1 Sliding-Wind... | `RoadmapManager`, `get_current_app_version()`, `main()` |
| `runtime_manager.py` | 1009 |  | `RuntimeManager`, `register_process()`, `unregister_process()`, `kill_all_subprocesses()` *(+1 more)* |
| `scripts/capture_guide_screenshots.py` | 152 | Programmatic headless screenshot generator for RTVS3 user... | `MockCaptureMainWindow`, `capture_widget()`, `main()` |
| `scripts/dev_check.py` | 901 | scripts/dev_check.py - Ultra-Fast Pre-Flight Development ... | `check_syntax()`, `check_typing_stubs()`, `check_preview_sync()`, `check_modular_budget()` *(+15 more)* |
| `scripts/generate_pyi_stubs.py` | 214 | generate_pyi_stubs.py — Automated Interface Typing Stub (... | `StubTransformer`, `generate_stub_source()`, `get_large_modules()`, `generate_stub_file()` *(+1 more)* |
| `scripts/generate_symbol_index.py` | 380 | generate_symbol_index.py — Fast AST Symbol Indexer & Repo... | `parse_function_signature()`, `analyze_file()`, `scan_repository()`, `generate_index_markdown()` *(+4 more)* |
| `scripts/layout_audit.py` | 440 | Responsive Layout, DPI Scaling & Text-Clipping Audit Engi... | `check_responsive_layout_static()`, `check_live_responsive_layout_e2e()`, `check_live_responsive_layout_matrix()`, `main()` |
| `scripts/layout_audit_dialogs.py` | 905 | Dialog Probe Registry & Live Offscreen Qt Probe Runner fo... | `DialogProbeSpec`, `verify_dialog_probe_registry()`, `evaluate_dialog_geometry_issues()`, `run_live_offscreen_probe()` |
| `scripts/log_summary.py` | 150 | log_summary.py — Compact Error & Exception Extraction Engine | `is_project_frame()`, `extract_log_summary()`, `main()` |
| `scripts/modular_audit.py` | 851 | scripts/modular_audit.py — AST Decomposition Suggester & ... | `ModuleStructure`, `DecompositionPlan`, `scan_repository()`, `print_audit_report()` *(+4 more)* |
| `scripts/static_audit_rules_ext.py` | 425 | Extended static reliability & security AST gates for scri... | `check_packaging_pyside6_and_lazy_imports()`, `check_bare_worker_finished_disconnect()`, `check_wordpress_safe_redirect_requests()`, `check_embedded_cleanup_propagation()` *(+7 more)* |
| `scripts/static_wiring_audits.py` | 996 | scripts/static_wiring_audits.py - High-signal AST static ... | `check_qsettings_key_parity()`, `check_worker_and_dialog_call_signatures()`, `check_mainwindow_getattr_contracts()`, `check_static_reliability_invariants()` *(+7 more)* |
| `scripts/sync_embedded_guides.py` | 102 | Synchronize embedded_guides.py from docs/guides/*.md (Eng... | `build_embedded_guides_source()`, `main()` |
| `sentence_boundaries.py` | 140 | Context-aware sentence-boundary and abbreviation detectio... | `is_ambiguous_abbreviation()`, `is_non_terminal_abbreviation()`, `is_sentence_end()` |
| `shortcuts/__init__.py` | 26 | shortcuts package — Modular Keyboard Shortcuts Management... | - |
| `shortcuts/definitions.py` | 22 | shortcuts/definitions.py — Shortcut definitions and schem... | - |
| `shortcuts/dialogs.py` | 623 | shortcuts/dialogs.py — Preferences page for keyboard shor... | `KeyboardShortcutsPage` |
| `shortcuts/manager.py` | 243 | shortcuts/manager.py — Core ShortcutsManager coordinator ... | `ShortcutsManager` |
| `shortcuts/schema.py` | 1289 | shortcuts/schema.py — Shortcut definitions, dataclass mod... | `ShortcutDef`, `get_platform_default()`, `format_sequence_display()`, `normalize_sequence_string()` |
| `shortcuts/widgets.py` | 151 | shortcuts/widgets.py — Interactive Key Sequence Recorder ... | `KeySequenceRecorderEdit` |
| `shortcuts_manager.py` | 30 | Shortcuts Manager for Radio & TV Story Segmenter (Compati... | - |
| `show_profile_dialog.py` | 698 | Show Profile Editor Dialog for Unified Show Profiles. | `ShowProfileEditorDialog` |
| `show_profiles.py` | 602 | Headless Unified Show Profiles storage, normalization, an... | `get_show_profiles_path()`, `normalize_show_profile()`, `apply_filename_prefix()`, `load_show_profiles()` *(+11 more)* |
| `snapshot_manager.py` | 276 | Snapshot Manager for Radio & TV Story Segmenter | `load_manifest()`, `save_manifest()`, `get_current_project_version()`, `ensure_git_repo()` *(+4 more)* |
| `speaker_dialog_refinement_mixin.py` | 560 | Radio & TV Story Segmenter — Speaker Dialog Refinement & ... | `SpeakerDialogRefinementMixin` |
| `speaker_dialogs.py` | 931 | speaker_dialogs.py — Dialogs for speaker renaming, turn a... | `ChangeSpeakerDialog`, `SpeakerNameDelegate`, `SpeakerManagerDialog` |
| `speaker_editing_mixin.py` | 648 | Radio & TV Story Segmenter — Speaker Label, Renaming & Se... | `SpeakerEditingMixin` |
| `speaker_identity.py` | 260 | Radio & TV Segmenter | `VoiceMatch`, `cosine_similarity()`, `normalize_vector()`, `centroid()` *(+3 more)* |
| `speaker_name_cleanup_dialog.py` | 295 | speaker_name_cleanup_dialog.py — Modal review dialog for ... | `SpeakerNameCleanupDialog` |
| `speaker_name_matcher.py` | 583 | speaker_name_matcher.py — Headless phonetic and fuzzy cle... | `SpeakerNameCandidate`, `is_generic_speaker_label()`, `is_generic_role_label()`, `preserve_case_replace()` *(+7 more)* |
| `speaker_palette.py` | 148 | Accessible adaptive speaker color palette for Radio & TV ... | `SpeakerColor`, `SpeakerColorAssigner`, `get_speaker_index()`, `get_speaker_color()` *(+3 more)* |
| `speaker_profiles.py` | 249 | speaker_profiles.py — Persistent Station Voice Profile Ma... | `StationVoiceProfile`, `StationVoiceProfileStore` |
| `speaker_profiles_dialog.py` | 531 | speaker_profiles_dialog.py — UI management dialog for per... | `ManageVoiceProfilesDialog` |
| `spellcheck_helper.py` | 780 | spellcheck_helper.py — Headless Tier 1 Offline Spellcheck... | `SpellIssue`, `OfflineSpellChecker`, `is_pyspellchecker_available()`, `match_case()` *(+5 more)* |
| `spellcheck_widgets.py` | 733 | spellcheck_widgets.py — Inline Qt Spellcheck Highlighting... | `SpellCheckHighlighter`, `_LineEditSpellOverlay`, `SpellCheckController`, `add_word_to_glossary()` *(+3 more)* |
| `story_crud_mixin.py` | 937 | Radio & TV Story Segmenter — Story CRUD & Timeline Select... | `StoryCrudMixin` |
| `story_detect_dialog.py` | 333 | Lightweight two-step confirmation and threshold-override ... | `DetectStoriesSettingsDialog`, `StandaloneDetectStoriesDialog` |
| `story_detection_processing.py` | 325 | Story boundary detection processing mixin for Radio & TV ... | `StoryDetectionProcessingMixin` |
| `story_fades_dialog.py` | 215 | story_fades_dialog.py — Dialog for fine-grained audio fad... | `StoryFadesDialog` |
| `story_metadata_dialog.py` | 336 | Radio & TV Story Segmenter — Universal Story & Post Metad... | `StoryMetadataDialog`, `generate_story_excerpt()` |
| `story_model.py` | 285 | Radio & TV Story Segmenter — Story Model, Boundaries & Un... | `Story`, `SetStoriesCommand`, `StoryBoundaryChangeCommand`, `SelectStoriesCommand` *(+3 more)* |
| `story_widgets.py` | 594 | Radio & TV Story Segmenter — Story Sidebar Widgets, Item ... | `FadeCurveVisualSelector`, `StoryFadesChangeCommand`, `SetStoriesCommand`, `StoryBoundaryChangeCommand` *(+3 more)* |
| `sync.py` | 161 | 2-Way Synchronization Engine for Radio & TV Story Segmenter. | `get_current_version()`, `run_cmd()`, `cmd_status()`, `cmd_pull()` *(+2 more)* |
| `terminology.py` | 882 | Model-independent terminology and glossary support. | `split_source_variants()`, `format_source_variants()`, `parse_glossary()`, `expand_glossary_rules()` *(+11 more)* |
| `theme_preferences.py` | 610 | Radio & TV Story Segmenter — Theme Preferences & Styling ... | `ThemePreferencesMixin` |
| `theme_qss.py` | 343 | Targeted QSS for the Radio & TV Segmenter visual design s... | - |
| `theme_tokens.py` | 307 | Theme Tokens for Radio & TV Story Segmenter. | `ThemeTokens`, `theme_tokens_for_mode()` |
| `thumbnail_workers.py` | 531 | Video thumbnail cache helpers, network-share detection, a... | `VideoThumbnailCacheLoader`, `VideoThumbnailWorker`, `is_network_path()`, `normalize_thumbnail_density()` *(+6 more)* |
| `timeline_context_menus.py` | 197 | Context menu builders and event handlers for the timeline... | `show_timeline_context_menu()`, `show_selection_context_menu()` |
| `timeline_overview.py` | 351 | Timeline Resize Handle and Overview Navigation Bar widgets. | `TimelineResizeHandle`, `TimelineOverviewBar` |
| `timeline_overview_widget.py` | 374 | Timeline overview bar, mini-map navigator, and resize han... | `TimelineResizeHandle`, `TimelineOverviewBar` |
| `timeline_painter.py` | 820 | Timeline canvas rendering engine, waveform drawing, and p... | `resolve_story_builder_clip_label()`, `render_waveform_buffer()`, `paint_timeline_canvas()` |
| `timeline_snap.py` | 206 | Timeline snapping algorithms, edge detection, and collisi... | `snap_time()`, `find_edge_at_pos()`, `find_fade_handle_at_pos()`, `find_story_at_time()` *(+4 more)* |
| `timeline_widgets.py` | 1630 | Radio & TV Story Segmenter — Timeline Ruler, Track Views,... | `TimelineCanvas`, `TimelineWidget` |
| `transcript_cleaner.py` | 216 | Radio & TV Segmenter — Transcript cleaning, loop collapsi... | `collapse_repeating_ngrams()`, `strip_hallucination_phrases()`, `trim_trailing_degenerate_tail()`, `scrub_transcript_segments()` *(+1 more)* |
| `transcript_context_menu_mixin.py` | 785 | Radio & TV Story Segmenter — Interactive Transcript Conte... | `TranscriptContextMenuMixin` |
| `transcript_editor.py` | 998 | transcript_editor.py - Interactive Transcript Editor & Vi... | `InteractiveTranscriptEdit` |
| `transcript_editor_dialogs.py` | 1284 | transcript_editor_dialogs.py - Dialog and floating toolba... | `FindReplaceDialog`, `TranscriptSelectionBubble` |
| `transcript_formatting_mixin.py` | 576 | Radio & TV Story Segmenter — Interactive Transcript Forma... | `TranscriptFormattingMixin` |
| `transcript_navigation_mixin.py` | 300 | transcript_navigation_mixin.py - Timestamp discovery, car... | `TranscriptNavigationMixin` |
| `transcript_playback_highlight_mixin.py` | 277 | Radio & TV Story Segmenter — Interactive Transcript Playb... | `TranscriptPlaybackHighlightMixin` |
| `transcript_selection_mixin.py` | 519 | transcript_selection_mixin.py - Multi-selection, timeline... | `TranscriptSelectionMixin` |
| `transcript_story.py` | 990 | Radio & TV Segmenter v3.14.1 — transcript story responsib... | `TranscriptStoryMixin` |
| `transcript_styles.py` | 104 | transcript_styles.py - Transcript view stylesheets and da... | `transcript_text_view_stylesheet()`, `clean_dark_mode_clipboard_html()` |
| `transcript_timeline_sync_mixin.py` | 672 | Radio & TV Story Segmenter — Transcript Timeline & Playba... | `TranscriptTimelineSyncMixin` |
| `transcription_processing.py` | 602 | Transcription background process management for Radio & T... | `TranscriptionProcessingMixin` |
| `translation.py` | 1032 | Radio & TV Segmenter — Local Translation Mixin. | `TranslationEnvSetupWorker`, `TranslationMixin` |
| `ui_dialog_launchers.py` | 589 | Dialog launchers and external modal helpers for Radio & T... | `UiDialogLaunchersMixin` |
| `ui_i18n.py` | 779 | Centralized bidirectional English / Spanish UI localizati... | `normalize_ui_language()`, `get_ui_language()`, `tr_ui()`, `localize_widget_tree()` |
| `ui_layout.py` | 1322 | Radio & TV Segmenter — UI Layout & Menu Construction Mixin. | `_LeftWordCountStatusBar`, `UiLayoutMixin` |
| `ui_menus.py` | 1624 | Main application menu bar and action assembly for Radio &... | `PersistentMenu`, `UiMenusMixin` |
| `ui_responsive.py` | 135 | Responsive Qt layout utilities (FlowLayout & narrow-windo... | `FlowLayout` |
| `ui_window_helpers.py` | 774 | ui_window_helpers.py — Reusable Qt UI cursor and screen-s... | `DialogAutoFitResult`, `clear_adaptive_cursor_cache()`, `get_adaptive_ibeam_cursor()`, `compute_inner_geometry_for_outer_rect()` *(+7 more)* |
| `updater.py` | 80 | Update manager and GitHub release installer facade for Ra... | - |
| `updater_core.py` | 821 | Headless GitHub release metadata, semantic versioning, ch... | `parse_version_tuple()`, `is_version_newer()`, `is_version_older()`, `format_byte_size()` *(+5 more)* |
| `updater_dialog.py` | 847 | Qt UI dialog and main-window mixin for checking, download... | `CheckUpdateDialog`, `UpdaterMixin` |
| `updater_workers.py` | 201 | Background QThread workers for GitHub release checking an... | `CheckUpdateWorker`, `DownloadUpdateWorker` |
| `user_guide_dialog.py` | 971 | Radio & TV Story Segmenter — In-App User Guide & Document... | `ResponsiveTextBrowser`, `UserGuideDialog` |
| `utils/__init__.py` | 36 | Utility modules for Radio & TV Story Segmenter. | - |
| `utils/constants.py` | 54 | Application constants and environment configuration. | - |
| `utils/time_format.py` | 19 | Time formatting and parsing utilities. | - |
| `voice_profile_dialog.py` | 1033 | voice_profile_dialog.py — Dialog for finding and reassign... | `VoiceProfileMatchDialog` |
| `voice_profile_ops_mixin.py` | 802 | Radio & TV Story Segmenter — Voice Profile Matching & Emb... | `VoiceProfileOpsMixin` |
| `wav_space_reclaimer.py` | 579 | wav_space_reclaimer.py — Headless Intermediate WAV Cleanu... | `scan_project_wav_candidates()`, `delete_unreferenced_wavs()`, `delete_reaper_sidecars()`, `convert_wav_to_flac_and_relink()` *(+1 more)* |
| `wav_space_reclaimer_dialog.py` | 465 | wav_space_reclaimer_dialog.py — Reclaim Project WAV Space... | `ReclaimWavSpaceDialog` |
| `waveform_envelope.py` | 61 | Waveform envelope data structures, downsampling pyramids,... | `WaveformEnvelope`, `build_waveform_pyramid()` |
| `window_ipc.py` | 405 | Cross-window graceful Close All Windows IPC using Qt QLoc... | `WindowCloseListener`, `get_window_registry_dir()`, `list_sibling_rtvs_windows()`, `has_other_open_windows()` *(+4 more)* |
| `word_count_dialog.py` | 264 | Word Count & Timing dialog for Standard View and Story Bu... | `WordCountDialog`, `build_plain_text_stats_report()` |
| `word_count_stats.py` | 560 | Headless Word Count & Timing statistics engine for Standa... | `SpeakerWordStat`, `SelectionStats`, `WordCountSummary`, `count_words_in_text()` *(+6 more)* |
| `worker_asr_engines.py` | 1015 | worker_asr_engines.py - Faster-Whisper, CTranslate2 & She... | `set_emit_callback()`, `get_optimal_transcription_threads()`, `get_app_data_dir_pure()`, `get_models_storage_dir_pure()` *(+4 more)* |
| `worker_clustering.py` | 457 | worker_clustering.py - Acoustic clustering, VAD pause bri... | `normalize_audio_for_diarization()`, `configure_optimal_pytorch_threads()`, `fast_cluster_ahc()`, `apply_clustering_patches()` *(+2 more)* |
| `worker_diarization_clustering.py` | 839 | worker_diarization_clustering.py - Speaker Clustering, Ce... | `consolidate_speaker_clusters()`, `merge_adjacent_diarization_segments()`, `smooth_short_speaker_islands()`, `cluster_embeddings_story_scoped()` *(+5 more)* |
| `worker_diarization_engine.py` | 1008 | worker_diarization_engine.py - Speaker Diarization, Neura... | `set_emit_callback()`, `normalize_audio_for_diarization()`, `configure_optimal_pytorch_threads()`, `extract_embeddings_batched()` *(+3 more)* |
| `worker_ipc.py` | 216 | worker_ipc.py - Subprocess IPC protocol, environment setu... | `emit()`, `emit_hello()` |
| `worker_story_engine.py` | 396 | worker_story_engine.py - Acoustic & Lexical Story Boundar... | `is_real_speech()`, `detect_story_boundaries()` |

## Detailed Symbol Catalog

### `RadioTVSegmenter.py` (871 lines)
*Radio & TV Segmenter — v3.14.1*
- **class `MainWindow(ModelManagementMixin, MediaBatchMixin, PlaybackPreferencesMixin, UiLayoutMixin, ProcessingMixin, TranslationMixin, TranscriptStoryMixin, ProjectExportMixin, GpuAccelerationMixin, QMainWindow)`** (lines 175–721):
  *Main application window for Radio & TV Segmenter.*
  - `__init__(self)` [L193-L436]
  - `_setup_shortcuts_and_actions(self)` [L438-L504] — *Register customizable QShortcut and QAction objects on MainWindow.*
  - `handle_external_open_request(self, file_path)` [L506-L531] — *Called when another instance attempts to open a project file in single-instance mode.*
  - `load_persistent_settings(self)` [L533-L629] — *Loads all persistent user preferences from QSettings into MainWindow attributes.*
  - `toggle_transcript_auto_scroll(self, checked)` [L631-L641] — *Toggle transcript auto-scrolling during playback and persist setting.*
  - `_on_external_close_requested(self)` [L643-L653] — *Handle a graceful Close All Windows broadcast from a sibling RTVS3 window.*
  - `_on_external_raise_requested(self)` [L655-L666] — *Bring this RTVS3 window to the foreground when requested by IPC/REAPER handoff.*
  - `close_all_windows(self)` [L668-L675] — *Gracefully close all open RTVS3 windows (each runs its own unsaved-changes check).*
  - `changeEvent(self, event)` [L677-L687] — *Handle window state and activation changes safely.*
  - `dragEnterEvent(self, event)` [L689-L696]
  - `dragMoveEvent(self, event)` [L698-L705]
  - `dropEvent(self, event)` [L707-L721]
- **Functions**:
  - `main()` [L724-L867]

### `ai_job_guard.py` (122 lines)
*ai_job_guard.py — Cross-process active AI job registry and contention warning.*
- **Functions**:
  - `_is_pid_alive(pid)` [L16-L44] — *Return True if a process with the given PID is currently running.*
  - `register_active_ai_job(stage, pid)` [L47-L56] — *Record an active AI job for the current process.*
  - `unregister_active_ai_job(pid)` [L59-L67] — *Remove the active AI job marker for the current process.*
  - `get_other_active_ai_jobs(current_pid)` [L70-L96] — *Return active (pid, stage) pairs for other running RTVS windows, pruning stale entries.*
  - `confirm_concurrent_ai_job(parent, requested_stage)` [L99-L122] — *Warn if another RTVS window is already running an AI job. Returns True to proceed.*

### `assembly/__init__.py` (87 lines)
*assembly — Multi-Window Paper-Edit & Story Builder Project Subsystem.*
- **Public Exports (`__all__`)**: STORY_BUILDER_NAME, PROJECT_TYPE_STANDARD, PROJECT_TYPE_ASSEMBLY, VALID_PROJECT_TYPES, TRACK_ROLE_NARRATION, TRACK_ROLE_INTERVIEW, TRACK_ROLE_NAT_SOUND, VALID_TRACK_ROLES, VALID_CLIP_TYPES, DEFAULT_NARRATION_WPM, DEFAULT_CROSSFADE_MS, AssemblyClip, AssemblySourceRef, AssemblyProject, story_builder_title_tag, estimate_reading_duration, make_portable_path, resolve_portable_path, validate_assembly_payload, RTVS_CLIP_MIME_TYPE, CLIPBOARD_SCHEMA_VERSION, build_clip_from_transcript_selection, extract_clip_from_main_window, format_clips_as_plain_text, serialize_clips_payload, deserialize_clips_payload, parse_clipboard_content, copy_clips_to_clipboard, paste_clips_from_clipboard, cut_time_range_from_clips, ensure_clip_words, extend_or_trim_clip_edge, trim_or_split_clip_by_word_indices, split_clip_at_word_index, reconcile_runs_to_clips

### `assembly/audio_polish.py` (400 lines)
*assembly/audio_polish.py — Headless Room Tone Fill & EBU R128 Loudness Leveling Engine.*
- **Public Exports (`__all__`)**: MIN_ROOM_TONE_SEC, MAX_ROOM_TONE_SEC, DEFAULT_ROOM_TONE_CROSSFADE_MS, LUFS_PRESETS, normalize_source_key, resolve_room_tone_spec, decode_room_tone_sample_pcm16, synthesize_room_tone_loop_pcm16, build_room_tone_ffmpeg_filter, probe_segment_lufs, compute_clip_gain_db, apply_gain_db_pcm16, probe_project_source_loudness, build_per_file_gain_map
- **Functions**:
  - `normalize_source_key(path)` [L39-L47] — *Canonical lowercase key for matching audio paths in loudness caches.*
  - `resolve_room_tone_spec(room_tone, *, base_dir)` [L53-L88] — *Resolve a persisted `AssemblyProject.room_tone` dict into an active playable spec.*
  - `decode_room_tone_sample_pcm16(audio_path, start_sec, end_sec, *, ffmpeg_exe, sample_rate, channels, timeout)` [L91-L139] — *Decode the captured room-tone window into interleaved signed 16-bit PCM bytes.*
  - `synthesize_room_tone_loop_pcm16(sample_pcm, duration_sec, *, sample_rate, channels, crossfade_ms, boundary_fade_ms)` [L142-L221] — *Loop a PCM16 room-tone sample seamlessly to `duration_sec` with crossfaded seams.*
  - `build_room_tone_ffmpeg_filter(input_idx, rt_start, rt_end, target_dur, *, sample_rate, channels, fade_ms, out_label)` [L224-L257] — *Build an FFmpeg filtergraph segment that loops a room-tone sample to `target_dur`.*
  - `probe_segment_lufs(audio_path, *, start_sec, end_sec, ffmpeg_exe, timeout)` [L263-L302] — *Measure integrated EBU R128 loudness (LUFS) of an audio file or slice via FFmpeg.*
  - `compute_clip_gain_db(measured_lufs, target_lufs, *, max_boost_db, max_cut_db)` [L305-L323] — *Return clamped gain offset (dB) needed to match `measured_lufs` to `target_lufs`.*
  - `apply_gain_db_pcm16(pcm_bytes, gain_db)` [L326-L343] — *Apply linear dB gain scaling to interleaved PCM16 audio with int16 saturation guard.*
  - `probe_project_source_loudness(clips, *, base_dir, ffmpeg_exe, existing_cache)` [L346-L367] — *Measure integrated LUFS for each unique active audio source file in `clips`.*
  - `build_per_file_gain_map(source_lufs_cache, target_lufs)` [L370-L382] — *Convert `{source_key: measured_lufs}` into `{source_key: gain_db}` for leveling.*

### `assembly/background_worker.py` (326 lines)
*assembly/background_worker.py — Background QThread Workers for Story Builder.*
- **class `StoryBuilderExportWorker(QThread)`** (lines 31–124):
  *Background worker for all Story Builder export formats (audio, DAW/NLE, scripts).*
  - `__init__(self, project, out_path, ext, *, base_dir, ffmpeg_exe, normalize_loudness, target_lufs, embed_chapters, mp3_quality, reaper_prefs, parent)` [L37-L63]
  - `cancel(self)` [L65-L66]
  - `run(self)` [L68-L124]
- **class `ClipWaveformPeaksWorker(QThread)`** (lines 127–169):
  *Background worker that extracts waveform peaks for a single clip audio window.*
  - `__init__(self, token, audio_path, start_sec, end_sec, *, ffmpeg_exe, num_bins, parent)` [L132-L150]
  - `cancel(self)` [L152-L153]
  - `run(self)` [L155-L169]
- **class `ClipAuditionRenderWorker(QThread)`** (lines 172–236):
  *Background worker that renders a trimmed clip audition WAV via FFmpeg.*
  - `__init__(self, token, audio_path, eff_start, eff_end, output_wav, *, ffmpeg_exe, parent)` [L178-L197]
  - `cancel(self)` [L199-L206]
  - `run(self)` [L208-L236]
- **class `LoudnessProbeWorker(QThread)`** (lines 239–280):
  *Background worker that probes integrated EBU R128 loudness (LUFS) for Story Builder sources.*
  - `__init__(self, clips, *, base_dir, ffmpeg_exe, existing_cache, parent)` [L245-L259]
  - `cancel(self)` [L261-L262]
  - `run(self)` [L264-L280]
- **class `RoomToneDecodeWorker(QThread)`** (lines 283–326):
  *Background worker that decodes a Story Builder room-tone sample to PCM16 off the GUI thread.*
  - `__init__(self, spec_key, audio_path, start_sec, end_sec, *, ffmpeg_exe, parent)` [L289-L305]
  - `cancel(self)` [L307-L308]
  - `run(self)` [L310-L326]

### `assembly/canvas_widget.py` (4849 lines)
*assembly/canvas_widget.py — Single-Document Word-Processor Story Builder Workspace.*
- **class `StoryBuilderWorkspace(QWidget)`** (lines 184–4849):
  *Single-document Word-processor Story Builder workspace inside MainWindow.*
  - `__init__(self, parent)` [L191-L265]
  - `_build_ui(self)` [L270-L844]
  - `_setup_shortcuts(self)` [L846-L993]
  - `_shortcut_label(self, action_id, default_label)` [L995-L999]
  - `_shortcut_suffix(self, action_id, default_label)` [L1001-L1003]
  - `apply_shortcuts(self, shortcuts_mgr)` [L1005-L1081] — *Synchronize Story Builder QShortcuts and tooltips to the user's current shortcut bindings.*
  - `_on_workspace_paste_shortcut(self)` [L1083-L1091]
  - `_on_workspace_cut_shortcut(self)` [L1093-L1102]
  - `block_count(self)` [L1108-L1109]
  - `_audio_signature(self, clips)` [L1111-L1130]
  - `set_project(self, project, base_dir)` [L1132-L1205]
  - `_set_loading_indicator(self, active, status_text)` [L1207-L1213] — *Show or hide the slim indeterminate loading progress bar in the preview transport bar.*
  - `get_project(self)` [L1215-L1216]
  - `set_project_base_dir(self, base_dir)` [L1218-L1221]
  - `cleanup(self)` [L1223-L1247]
  - `apply_audio_output_device(self, audio_device, *, device_name, volume)` [L1249-L1269] — *Apply hot-swapped or user-selected audio output device to Story Builder players.*
  - `_on_toggle_source_bin(self, visible)` [L1271-L1272]
  - `get_view_panel_states(self)` [L1274-L1286] — *Return current visibility states for all toggleable Story Builder UI panels.*
  - `set_view_panel_visible(self, panel_key, visible, *, persist)` [L1288-L1344] — *Show or hide a Story Builder panel (`timeline`, `transport`, `inspector`, `source_bin`, `waveform`, `silence_markers`, `deleted_cuts`, `long_pauses`, `follow_playhead`).*
  - `_apply_saved_view_panel_states(self)` [L1346-L1364]
  - `_on_title_edited(self, text)` [L1366-L1370]
  - `apply_preferences(self, re_render)` [L1372-L1426] — *Reload Story Builder preferences from QSettings and apply live to timeline and renderer.*
  - `_apply_reaper_integration_visibility(self)` [L1428-L1457] — *Show or hide REAPER-specific items inside the DAW / NLE menu based on Preferences.*
  - `refresh_transcript_display(self)` [L1459-L1468] — *Reload Story Builder script headers/margins when transcript display flags change.*
  - `has_pending_text_undo(self)` [L1473-L1476]
  - `_sync_undo_buttons(self)` [L1478-L1488]
  - `flush_pending_text_undo(self, description)` [L1490-L1505]
  - `commit_clips_edit(self, new_clips, description, *, reload_editor, immediate_render)` [L1507-L1558] — *Atomically commit a clip-list mutation onto the dedicated Story Builder QUndoStack.*
  - `_apply_undo_snapshot(self, clips)` [L1560-L1587]
  - `undo(self)` [L1589-L1594]
  - `redo(self)` [L1596-L1600]
  - `_on_document_reconciled(self, clips)` [L1602-L1622]
  - `_on_active_clip_changed(self, info)` [L1624-L1695]
  - `_on_ctx_role_changed(self, role)` [L1697-L1700]
  - `_on_clip_role_change_requested(self, clip_id, role)` [L1702-L1714]
  - `_on_ctx_speaker_changed(self, text)` [L1716-L1727]
  - `_flush_ctx_speaker_change(self)` [L1729-L1737]
  - `_on_ctx_padding_changed(self, _val)` [L1739-L1755]
  - `_on_ctx_fades_changed(self)` [L1757-L1779]
  - `_on_ctx_open_source(self)` [L1781-L1783]
  - `_on_ctx_rename_speaker(self)` [L1785-L1787]
  - `_on_speaker_relabel_requested(self, clip_id, current_speaker, preset_new)` [L1789-L1816]
  - `refresh_spellcheck(self)` [L1818-L1831] — *Synchronize Story Builder title and script offline spellcheckers with Glossary & project speakers.*
  - `open_find_bar(self)` [L1833-L1844]
  - `set_script_search_query(self, query, *, case_sensitive, whole_word, preserve_index, sync_find_input, allowed_speakers, emit_seek)` [L1846-L1876]
  - `_on_search_text_changed(self, text)` [L1878-L1885]
  - `_on_search_return_pressed(self)` [L1887-L1897] — *Seek to active search match, exit the search box on Enter, and focus the timeline so Space toggles play/pause.*
  - `find_in_script(self, forward)` [L1899-L1909]
  - `replace_current_in_script(self, query, replacement, *, case_sensitive, whole_word, preserve_case, occurrence_index, allowed_speakers)` [L1911-L1964] — *Replace a single script match via atomic QUndoStack commit while preserving timing.*
  - `replace_all_in_script(self, query, replacement, *, case_sensitive, whole_word, preserve_case, include_speakers, allowed_speakers)` [L1966-L2005] — *Replace all script matches across active clips in one atomic QUndoStack step.*
  - `handle_copy_action(self)` [L2007-L2013]
  - `handle_escape_action(self)` [L2015-L2028]
  - `set_follow_playhead(self, enabled, *, persist)` [L2030-L2031]
  - `set_script_font_scale_pct(self, scale_pct, *, persist)` [L2033-L2046]
  - `_on_font_size_combo_changed(self, label)` [L2048-L2050]
  - `adjust_script_font_size(self, delta)` [L2052-L2055]
  - `reset_script_font_size(self)` [L2057-L2058]
  - `_on_editor_open_source(self, clip_id, word_start)` [L2060-L2074]
  - `_update_runtime_and_missing_indicators(self, *, check_media)` [L2076-L2097]
  - `paste_from_clipboard(self, clipboard)` [L2102-L2115]
  - `add_narration_card(self, text)` [L2117-L2125]
  - `add_section_divider(self, title)` [L2127-L2135] — *Insert a Story / Section Divider heading at the script cursor (prompts if title is empty).*
  - `open_export_dialog(self, *, initial_format)` [L2137-L2152]
  - `open_as_standard_project_dialog(self)` [L2154-L2169]
  - `_open_flattened_standard_project(self, project_path)` [L2171-L2174]
  - `finish_in_reaper(self)` [L2176-L2213] — *One-click zero-prompt handoff into REAPER/<Project>.rpp inside the project bundle folder.*
  - `open_in_reaper(self, *, force_options)` [L2215-L2237]
  - `push_dialogue_to_reaper(self)` [L2239-L2273] — *Write a scoped dialogue-only push payload for REAPER's Lua sync script.*
  - `pull_editorial_from_reaper(self)` [L2275-L2347] — *Import a scoped dialogue editorial cut from REAPER into Story Builder (undoable).*
  - `install_reaper_lua_scripts(self)` [L2349-L2353] — *Install or refresh all bundled RTVS3 REAPER Lua ReaScripts.*
  - `toggle_reaper_live_sync(self, enabled)` [L2355-L2382] — *Enable or disable read-only Live Playhead Sync & word-click mirroring with REAPER.*
  - `_emit_reaper_seek_for_timeline_pos(self, seek_sec)` [L2384-L2397] — *Emit a read-only seek command to REAPER matching `seek_sec` in Story Builder.*
  - `_poll_reaper_live_playhead(self)` [L2399-L2448] — *Poll REAPER's live playhead snapshot and highlight the matching word in Story Builder.*
  - `_refresh_source_list(self)` [L2453-L2460]
  - `_on_source_selection_changed(self, row)` [L2462-L2463]
  - `add_source_project_dialog(self)` [L2465-L2477]
  - `add_source_project_path(self, proj_path)` [L2479-L2490]
  - `import_marked_segments_from_selected_source(self)` [L2492-L2496]
  - `import_marked_segments_from_source(self, source_ref)` [L2498-L2508]
  - `import_full_transcript_from_source(self, source_ref)` [L2510-L2529]
  - `_show_source_context_menu(self, pos)` [L2531-L2556]
  - `apply_source_audio_relink(self, old_audio_path, new_audio_path, *, description)` [L2558-L2596] — *Relink clips/sources from `old_audio_path` to `new_audio_path` with full undo & preview refresh.*
  - `sync_updated_source_audio(self, src, *, interactive)` [L2598-L2636] — *Check source `.rtvs` project(s) for swapped/processed audio and relink clips.*
  - `_open_source_ref(self, src)` [L2638-L2643]
  - `_remove_source_row(self, row)` [L2645-L2649]
  - `prompt_relink_missing_media(self)` [L2651-L2686]
  - `schedule_preview_render(self, delay_ms)` [L2691-L2697]
  - `_cancel_active_render(self, *, wait_ms)` [L2699-L2717]
  - `_start_preview_render(self)` [L2719-L2835]
  - `_sync_narration_markers(self, offsets)` [L2837-L2847]
  - `_on_toggle_source_times(self, checked)` [L2849-L2850]
  - `_on_toggle_source_file_names(self, checked)` [L2852-L2854]
  - `_sync_source_file_names_visibility(self)` [L2856-L2873]
  - `_on_gutter_clip_clicked(self, _clip_id, preview_start)` [L2875-L2876]
  - `_can_play_preview(self)` [L2878-L2881]
  - `_active_playback_duration_sec(self)` [L2883-L2888]
  - `_on_timeline_position_clicked(self, seek_sec)` [L2890-L2900] — *Seek playback from a timeline click and recenter the Script Editor on the matching section or word.*
  - `_on_word_clicked(self, seek_sec)` [L2902-L2925]
  - `_nudge_playhead(self, delta_sec)` [L2927-L2937]
  - `_current_playhead_sec(self)` [L2939-L2944]
  - `jump_to_previous_edit_point(self)` [L2946-L2950]
  - `jump_to_next_edit_point(self)` [L2952-L2956]
  - `jump_to_story_start(self)` [L2958-L2959]
  - `jump_to_story_end(self)` [L2961-L2964]
  - `zoom_timeline_to_fit(self)` [L2966-L2974]
  - `toggle_loop_playback(self)` [L2976-L2982]
  - `_clear_timeline_selection(self)` [L2984-L2990]
  - `_on_speed_changed(self, text)` [L2992-L2998]
  - `_on_script_selection_changed(self)` [L3000-L3020]
  - `_on_waveform_selection_changed(self, sel_s, sel_e)` [L3022-L3051]
  - `_flush_waveform_mirror_selection(self)` [L3053-L3061]
  - `_on_timeline_story_clicked(self, story_idx)` [L3063-L3074]
  - `_on_timeline_delete_key(self)` [L3076-L3102]
  - `split_clip_at_playhead(self, split_time_sec)` [L3104-L3124] — *Split the audio clip under the playhead (or `split_time_sec`) into two editable clips.*
  - `toggle_mute_selected_clip(self, clip_id)` [L3126-L3145] — *Non-destructively mute or unmute the selected audio clip while keeping its timeline slot.*
  - `replace_selected_with_silence(self)` [L3147-L3161] — *Replace the active script text selection or selected timeline clip/range with silence.*
  - `delete_selected_timeline_clip(self, clip_id)` [L3163-L3197] — *Delete the currently selected clip from the timeline (with optional confirmation).*
  - `cut_selected_clip(self, clip_id)` [L3199-L3230] — *Cut the active selection or clip to clipboard (dual-format payload) with single-step Undo/Redo.*
  - `move_selected_clip(self, direction, clip_id)` [L3232-L3251] — *Reorder the selected or active clip one active slot earlier (`-1`) or later (`+1`).*
  - `move_selected_clip_earlier(self)` [L3253-L3254]
  - `move_selected_clip_later(self)` [L3256-L3257]
  - `_on_timeline_clip_reorder_hover(self, src_idx, target_slot)` [L3259-L3294] — *Mirror an active timeline clip reorder drag as a paint-only seam preview in the transcript.*
  - `_on_timeline_clip_reordered(self, src_idx, target_slot)` [L3296-L3322] — *Commit a direct timeline clip drag-to-reorder operation as a single undo step.*
  - `restore_soft_cut(self, clip_id)` [L3324-L3330] — *Restore a single non-destructive soft-cut clip back into active playback.*
  - `permanently_remove_soft_cut(self, clip_id)` [L3332-L3337] — *Permanently remove a single soft-cut clip from the project.*
  - `trim_long_pause(self, clip_id, gap_start, gap_end)` [L3339-L3352] — *One-click trim an inline long inter-word pause down to the configured target duration.*
  - `shorten_all_long_pauses(self)` [L3354-L3369] — *Batch-shorten all inter-word pauses above the configured threshold in one undoable step.*
  - `heal_split_at(self, left_clip_id, right_clip_id)` [L3371-L3377] — *Non-destructively merge two contiguous same-source split clips back into one clip.*
  - `_on_editor_silence_clips_committed(self, new_clips, description)` [L3379-L3384]
  - `_prompt_custom_silence_duration(self, initial_sec, title)` [L3386-L3396]
  - `insert_silence_at_timeline(self, insert_time_sec, duration_sec)` [L3398-L3411]
  - `replace_timeline_selection_with_silence(self, sel_start, sel_end)` [L3413-L3429]
  - `replace_timeline_clip_with_silence(self, clip_id)` [L3431-L3446]
  - `resize_silence_clip_prompt(self, clip_id)` [L3448-L3471]
  - `_show_timeline_context_menu(self, global_pos, click_time, clip_idx)` [L3473-L3633]
  - `_cancel_loudness_probe_worker(self)` [L3638-L3662]
  - `_cancel_room_tone_decode_worker(self)` [L3664-L3693]
  - `_on_room_tone_decoded(self, spec_key, pcm)` [L3695-L3709]
  - `_sync_audio_polish_to_player(self)` [L3711-L3757] — *Apply current project Room Tone PCM and Target LUFS gain map to live playback.*
  - `capture_room_tone_from_timeline(self, anchor_sec)` [L3759-L3810] — *Capture a 0.2s–10.0s room-tone sample from the highlighted timeline range or playhead.*
  - `set_room_tone_enabled(self, enabled)` [L3812-L3818]
  - `clear_room_tone(self)` [L3820-L3827]
  - `set_preview_loudness_enabled(self, enabled)` [L3829-L3836]
  - `set_target_lufs(self, lufs)` [L3838-L3841]
  - `prompt_custom_target_lufs(self)` [L3843-L3857]
  - `measure_project_loudness(self, *, force)` [L3859-L3875]
  - `_on_loudness_probe_finished(self, lufs_map)` [L3877-L3887]
  - `_on_loudness_probe_failed(self, err)` [L3889-L3891]
  - `_show_audio_polish_menu(self)` [L3893-L3947]
  - `set_comments_panel_visible(self, visible)` [L3952-L3960]
  - `_refresh_comments_panel(self)` [L3962-L3968]
  - `add_comment_from_selection(self)` [L3970-L3997] — *Open Standard View's CommentEditorDialog to attach a range-anchored Producer Note.*
  - `add_comment_to_clip(self, clip_id, comment_text, *, selected_text, start_char, end_char, author)` [L3999-L4039] — *Attach a range-anchored comment to the matching clip in one undoable step.*
  - `_on_comment_card_clicked(self, start_sec, item_idx)` [L4041-L4048]
  - `_edit_comment_by_panel_index(self, item_idx)` [L4050-L4084]
  - `_delete_comment_by_panel_index(self, item_idx)` [L4086-L4107]
  - `_build_colored_timeline_stories(self, clips, offsets)` [L4109-L4162]
  - `_open_story_builder_preferences(self)` [L4164-L4167]
  - `_apply_optimistic_timeline_update(self, new_clips, *, removed_range, zeroed_range, inserted_silence, edge_edit, zero_extend, reordered)` [L4169-L4309] — *Immediately update timeline blocks and splice local waveform peaks so edits feel instant.*
  - `_on_cut_selection_btn_clicked(self)` [L4311-L4317]
  - `_on_waveform_cut_selection(self, sel_start, sel_end)` [L4319-L4327]
  - `_on_timeline_story_double_clicked(self, story_idx)` [L4329-L4338]
  - `_cancel_edge_peaks_worker(self)` [L4340-L4351]
  - `_on_edge_peaks_ready(self, token, peaks)` [L4353-L4372]
  - `_on_timeline_edge_drag_started(self, clip_idx, edge_side)` [L4374-L4449]
  - `_on_timeline_edge_trimmed(self, clip_idx, edge_side, delta_sec)` [L4451-L4509]
  - `play_active_clip(self)` [L4511-L4527]
  - `play_around_edit(self, anchor_sec)` [L4529-L4558] — *Audition ~1.75s before and after the current edit boundary or playhead (`Shift+Space`).*
  - `open_trim_dialog(self)` [L4560-L4590]
  - `_on_preview_render_finished(self, token, wav_path, offsets, peaks)` [L4592-L4684]
  - `_on_preview_media_status_changed(self, status)` [L4686-L4704]
  - `_on_preview_render_failed(self, token, error_msg)` [L4706-L4710]
  - `toggle_preview_playback(self)` [L4712-L4742]
  - `pause_preview_playback(self)` [L4744-L4749]
  - `seek_preview_relative(self, delta_sec)` [L4751-L4760]
  - `stop_preview_playback(self)` [L4762-L4764]
  - `_on_stream_fallback_requested(self, reason)` [L4766-L4771]
  - `_on_stream_state_changed(self, is_playing)` [L4773-L4777]
  - `_on_stream_duration_changed(self, duration_ms)` [L4779-L4786]
  - `_on_stream_position_changed(self, position_ms)` [L4788-L4791]
  - `_on_preview_state_changed(self, state)` [L4793-L4801]
  - `_on_preview_duration_changed(self, duration_ms)` [L4803-L4810]
  - `_on_preview_position_changed(self, position_ms)` [L4812-L4822]
  - `_sync_ui_to_playback_position(self, position_ms, duration_ms)` [L4824-L4849]
- **Functions**:
  - `compute_adjacent_edit_point(offsets, current_sec, direction, *, epsilon)` [L148-L170] — *Return the previous (`direction < 0`) or next (`direction > 0`) clip boundary / edit point.*
  - `format_broadcast_runtime(seconds)` [L173-L181] — *Format duration in seconds as MM:SS.d or HH:MM:SS.d.*

### `assembly/clipboard.py` (931 lines)
*assembly/clipboard.py — Dual-Format OS Clipboard & Smart Paste Engine.*
- **Functions**:
  - `_format_timestamp_short(seconds)` [L32-L39]
  - `build_clip_from_transcript_selection(*, source_audio, start, end, text, speaker, words, source_project, track_role, pad_in, pad_out)` [L42-L74] — *Create a self-contained AssemblyClip from a standard project's transcript selection.*
  - `_norm_tok(tok)` [L77-L78]
  - `_align_words_to_plain_text(candidate_words, plain_text, st, en)` [L81-L133] — *Align `candidate_words` strictly to the user's highlighted `plain_text`.*
  - `_resolve_segment_speaker(main_win, seg_idx, seg, start_sec, end_sec)` [L136-L173] — *Resolve display speaker label for a transcript segment or time range.*
  - `_group_speaker_turns_into_clips(turns, *, source_audio, source_project, track_role)` [L176-L241] — *Merge contiguous same-speaker segments into one AssemblyClip per speaker turn.*
  - `extract_clips_from_main_window(main_win, start_sec, end_sec, plain_text)` [L244-L370] — *Build one or more AssemblyClips from a standard-project selection, preserving speaker turns.*
  - `extract_clip_from_main_window(main_win, start_sec, end_sec, plain_text)` [L373-L381] — *Build an AssemblyClip from a standard-project selection (single-clip compatibility wrapper).*
  - `_make_non_speech_audio_clip(source_audio, source_project, start_sec, end_sec, label)` [L384-L405]
  - `extract_full_transcript_clips(main_win, *, preserve_non_speech)` [L408-L528] — *Convert the entire active transcript into contiguous speaker-turn AssemblyClips.*
  - `_format_clipboard_ts(seconds, *, include_millis)` [L531-L542]
  - `_render_formatted_clip_text_html(text, formatting)` [L545-L600] — *Render clip text with inline bold/italic/underline/highlight spans as clean light-mode HTML.*
  - `_format_narration_est_short(seconds)` [L603-L611]
  - `format_clips_for_clipboard(clips, *, show_timestamps, show_millis, show_speakers, colorize_speakers, show_source_times, show_source_file_names, show_deleted_cuts, copy_deleted_cuts_mode, copy_timestamp_mode, preview_offset_map, narration_wpm)` [L614-L775] — *Format Story Builder clips as `(plain_text, rich_html)` matching Standard Mode clipboard rules.*
  - `format_clips_as_plain_text(clips)` [L778-L792] — *Format clips as clean plain text for pasting into external editors.*
  - `serialize_clips_payload(clips)` [L795-L802] — *Serialize one or more AssemblyClip objects into UTF-8 JSON bytes for the custom MIME type.*
  - `deserialize_clips_payload(raw)` [L805-L839] — *Parse UTF-8 JSON bytes/string from `application/x-rtvs-clip+json` into AssemblyClip list.*
  - `parse_clipboard_content(mime_bytes, plain_text, default_wpm)` [L842-L871] — *Smart-paste resolver returning `(clips, source_kind)`.*
  - `copy_clips_to_clipboard(clips, clipboard)` [L874-L894] — *Write clips to the OS clipboard in both `text/plain` and `application/x-rtvs-clip+json`.*
  - `paste_clips_from_clipboard(clipboard, default_wpm)` [L897-L931] — *Read clips from the OS clipboard using Smart Paste.*

### `assembly/cut_pause_ops.py` (439 lines)
*assembly/cut_pause_ops.py — Headless Soft-Cut & Long-Pause Pacing Operations.*
- **Public Exports (`__all__`)**: DEFAULT_LONG_PAUSE_THRESHOLD_SEC, DEFAULT_LONG_PAUSE_TARGET_SEC, MIN_LONG_PAUSE_THRESHOLD_SEC, MAX_LONG_PAUSE_THRESHOLD_SEC, MIN_LONG_PAUSE_TARGET_SEC, MAX_LONG_PAUSE_TARGET_SEC, count_soft_cuts, capture_hidden_soft_cut_anchors, reinterleave_hidden_soft_cuts, soft_cut_clip_by_id, restore_soft_cut_clip, permanently_remove_soft_cut_clip, purge_all_soft_cuts, format_pause_badge, detect_long_pauses_in_clip, detect_all_long_pauses, trim_single_pause_in_clips, shorten_all_long_pauses_in_clips, compute_auto_paragraph_break_indices
- **Functions**:
  - `_clone_clip(clip, **overrides)` [L31-L34]
  - `count_soft_cuts(clips)` [L40-L42] — *Return the number of non-destructive soft-cut clips in the story.*
  - `capture_hidden_soft_cut_anchors(clips)` [L45-L64] — *Capture soft-cut clips anchored to their preceding visible clip ID.*
  - `reinterleave_hidden_soft_cuts(visible_clips, anchors)` [L67-L100] — *Re-insert previously captured hidden soft-cut clips into reconciled visible clips.*
  - `soft_cut_clip_by_id(clips, clip_id)` [L103-L117] — *Mark the clip matching `clip_id` as a non-destructive soft-cut (`is_soft_cut=True`).*
  - `restore_soft_cut_clip(clips, clip_id, *, auto_heal)` [L120-L157] — *Restore a soft-cut clip back into active playback and optionally heal adjacent splits.*
  - `permanently_remove_soft_cut_clip(clips, clip_id)` [L160-L166] — *Permanently remove a single soft-cut clip from the project.*
  - `purge_all_soft_cuts(clips)` [L169-L171] — *Permanently remove all soft-cut clips from the project.*
  - `format_pause_badge(duration_sec)` [L177-L180] — *Format an inline long-pause indicator pill label, e.g. '[1.8s]'.*
  - `detect_long_pauses_in_clip(clip, threshold_sec)` [L183-L213] — *Deterministically detect inter-word pauses >= `threshold_sec` inside an audio clip.*
  - `detect_all_long_pauses(clips, threshold_sec)` [L216-L224] — *Detect all long pauses across all active audio clips in the story.*
  - `trim_single_pause_in_clips(clips, clip_id, gap_start, gap_end, target_sec)` [L227-L302] — *Shorten a single inter-word pause `[gap_start, gap_end]` down to `target_sec`.*
  - `shorten_all_long_pauses_in_clips(clips, threshold_sec, target_sec)` [L305-L344] — *Batch-shorten all detected long pauses >= `threshold_sec` down to `target_sec`.*
  - `compute_auto_paragraph_break_indices(words, *, min_words, silence_threshold, initial_word_count, language, trailing_same_speaker_words, prev_word)` [L350-L416] — *Return word indices where a new visual paragraph should begin within a same-speaker turn.*

### `assembly/export_dialog.py` (584 lines)
*assembly/export_dialog.py — Story Builder Export Dialog.*
- **class `StoryBuilderExportDialog(QDialog)`** (lines 48–584):
  *Clean modal dialog for exporting a Story Builder project.*
  - `__init__(self, project, *, base_dir, initial_format, parent)` [L51-L87]
  - `_build_ui(self)` [L89-L247]
  - `_on_format_changed(self, idx)` [L249-L277]
  - `_open_id3_editor(self)` [L279-L296]
  - `_update_elapsed_status(self)` [L298-L303]
  - `_populate_show_profiles_combo(self)` [L305-L337]
  - `_open_show_profiles_manager(self)` [L339-L361]
  - `_on_show_profile_changed(self)` [L363-L408]
  - `_set_busy(self, busy, message)` [L410-L432]
  - `done(self, result)` [L434-L436]
  - `_suggest_standard_project_stem(self, default_dir)` [L438-L459] — *Build a distinct default `.rtvs` filename stem that never collides with the open Story Builder file.*
  - `_run_export(self)` [L461-L516]
  - `_load_reaper_export_prefs(settings)` [L519-L542] — *Read REAPER export preferences from QSettings for Story Builder .rpp exports.*
  - `_on_export_finished(self, out_path_str)` [L544-L552]
  - `_on_export_failed(self, error_msg)` [L554-L558]
  - `accept(self)` [L560-L563]
  - `reject(self)` [L565-L573]
  - `closeEvent(self, event)` [L575-L584]

### `assembly/exporter.py` (908 lines)
*assembly/exporter.py — Headless Story Builder Multi-Track DAW, Rough-Cut Audio & Script Exporter.*
- **Functions**:
  - `_format_tc_smpte(seconds, fps)` [L35-L46] — *Format seconds as HH:MM:SS:FF SMPTE timecode for EDL.*
  - `_format_runtime_hms(seconds)` [L49-L56]
  - `_build_timeline_entries(project, base_dir)` [L59-L84] — *Compute sequential timeline positions for every clip and narration placeholder.*
  - `build_rough_cut_ffmpeg_command(project, output_path, *, base_dir, ffmpeg_exe, audio_format, normalize_loudness, target_lufs, filter_script_path, include_narration_silence, mp3_quality)` [L90-L178] — *Build an FFmpeg command for stitched rough-cut WAV or MP3 export.*
  - `export_assembly_rough_cut_audio(project, output_path, *, base_dir, ffmpeg_exe, audio_format, normalize_loudness, target_lufs, embed_chapters, include_narration_silence, mp3_quality, timeout, cancel_check)` [L181-L301] — *Render a stitched rough-cut WAV or MP3 file from all playable clips.*
  - `_rpp_escape(text)` [L307-L308]
  - `_reaper_source_type(src_path)` [L311-L326] — *Map audio/video file extension to Cockos REAPER `<SOURCE ...>` block type.*
  - `_speaker_track_name(clip)` [L329-L334] — *Return the DAW/NLE track name for a clip: Nat Sound, speaker name, or track role.*
  - `export_assembly_reaper_rpp(project, output_path, *, base_dir, embed_clip_ids, include_notes, color_items, include_markers, marker_style, track_layout, story_project_path)` [L337-L549] — *Export a non-destructive REAPER `.rpp` using the shared `export.rpp_writer` emitter.*
  - `export_assembly_edl(project, output_path, *, base_dir)` [L555-L600] — *Export a CMX 3600 `.edl` referencing full original source media.*
  - `export_assembly_fcpxml(project, output_path, *, base_dir)` [L606-L683] — *Export a non-destructive multi-track FCPXML 1.9 timeline grouped by Track Role.*
  - `format_broadcast_script_lines(project, base_dir)` [L689-L712] — *Build clean broadcast script lines for printable DOCX/PDF/TXT export.*
  - `export_assembly_script_docx(project, output_path, *, base_dir)` [L715-L834] — *Export a formatted printable broadcast script `.docx` with emphasis formatting and native Word comments.*
  - `export_assembly_script_pdf(project, output_path, *, base_dir)` [L837-L908] — *Export a formatted printable broadcast script `.pdf` preserving emphasis formatting and producer notes.*

### `assembly/model.py` (918 lines)
*assembly/model.py — Headless Story Builder / Assembly Project Data Model.*
- **class `AssemblyClip`** (lines 192–500):
  *A single clip or Narration/Script card stored by value in an Assembly project.*
  - `__post_init__(self)` [L220-L310]
  - `make_silence(cls, duration_sec, *, clip_id)` [L313-L333] — *Create a first-class silence clip with the requested duration in seconds.*
  - `make_section(cls, title, *, clip_id)` [L336-L353] — *Create a zero-duration Story / Section Divider heading for grouping clips.*
  - `is_audio(self)` [L356-L358] — *True when this clip references playable source audio.*
  - `is_silence(self)` [L361-L363] — *True when this clip represents an intentional silence/pause gap.*
  - `is_section_divider(self)` [L366-L368] — *True when this clip is a zero-duration Story / Section Divider heading.*
  - `is_narration_placeholder(self)` [L371-L373] — *True when this item is an unrecorded Narration / Script text card.*
  - `effective_start(self)` [L376-L378] — *Start time in source media including lead-in trim/padding (negative trims inward).*
  - `effective_end(self)` [L381-L385] — *End time in source media including lead-out trim/padding (negative trims inward).*
  - `duration(self, narration_wpm)` [L387-L397] — *Return this clip's broadcast duration in seconds.*
  - `resolve_audio_path(self, base_dir)` [L399-L403] — *Resolve this clip's source audio file to an existing Path, or None if missing.*
  - `resolve_project_path(self, base_dir)` [L405-L409] — *Resolve this clip's optional source `.rtvs` project path.*
  - `to_dict(self, base_dir)` [L411-L462] — *Serialize clip by value with portable relative + absolute paths.*
  - `from_dict(cls, data)` [L465-L500] — *Deserialize an AssemblyClip from a dictionary.*
- **class `AssemblySourceRef`** (lines 504–546):
  *Reference to a source `.rtvs` project or media file attached to the Source Bin.*
  - `resolve_project_path(self, base_dir)` [L513-L514]
  - `resolve_audio_path(self, base_dir)` [L516-L517]
  - `to_dict(self, base_dir)` [L519-L534]
  - `from_dict(cls, data)` [L537-L546]
- **class `AssemblyProject`** (lines 550–771):
  *Container for a Story Builder (`"project_type": "assembly"`) project.*
  - `__post_init__(self)` [L568-L593]
  - `total_duration(self)` [L595-L597] — *Compute total broadcast runtime in seconds across all clips and placeholders.*
  - `insert_clips(self, clips, index)` [L599-L609] — *Insert one or more clips at `index` (or append if None) and return inserted list.*
  - `find_missing_media(self, base_dir)` [L611-L635] — *Return unique missing audio media references across all audio clips.*
  - `relink_media(self, old_path, new_path, base_dir)` [L637-L674] — *Relink all clips and source references matching `old_path` to `new_path`.*
  - `relink_media_in_directory(self, search_dir, base_dir)` [L676-L703] — *Attempt to auto-relink missing media files by matching filename in `search_dir`.*
  - `to_dict(self, base_dir)` [L705-L737] — *Serialize the assembly project payload for embedding in `.rtvs`.*
  - `from_dict(cls, data)` [L740-L771] — *Deserialize an AssemblyProject from an `.rtvs` `"assembly"` dictionary.*
- **Functions**:
  - `story_builder_title_tag()` [L44-L46] — *Return the bracketed window-title indicator for Story Builder mode.*
  - `_new_clip_id()` [L49-L50]
  - `_normalize_track_role(role, default)` [L53-L67]
  - `_normalize_path_key(path_str)` [L70-L78] — *Return a normalized comparison key for matching source paths on relink.*
  - `make_portable_path(path_value, base_dir)` [L81-L105] — *Return `(portable_rel_or_abs, resolved_abs)` for a file path.*
  - `resolve_portable_path(rel_or_abs, abs_fallback, base_dir)` [L108-L147] — *Resolve a stored relative/absolute path pair to an existing filesystem Path.*
  - `estimate_reading_duration(text, wpm)` [L150-L159] — *Estimate spoken broadcast reading duration in seconds from script text.*
  - `_sanitize_words(words)` [L162-L188] — *Normalize word-level timing entries for reliable serialization and trimming.*
  - `validate_assembly_payload(payload)` [L774-L812] — *Validate an `"assembly"` dictionary inside an `.rtvs` project before save/load.*
  - `extract_section_spans(project, *, base_dir, include_narration_silence)` [L815-L863] — *Convert Story / Section Divider headings in `project.clips` into timeline spans.*
  - `inject_story_section_dividers(clips, stories)` [L866-L918] — *Insert Story / Section Divider headings before the first clip of each Standard View Story.*

### `assembly/peak_slicer.py` (215 lines)
*assembly/peak_slicer.py — Headless Source-File Waveform Peak Slicer for Story Builder.*
- **Public Exports (`__all__`)**: SourcePeakCache, slice_assembly_peaks_from_sources
- **class `SourcePeakCache`** (lines 46–114):
  *Bounded in-memory LRU cache of source-file `.peaks` envelopes.*
  - `__init__(self, max_entries, reader)` [L49-L56]
  - `_load_from_disk(self, audio_path, project_path)` [L58-L87]
  - `get(self, audio_path, project_path)` [L89-L111]
  - `clear(self)` [L113-L114]
- **Functions**:
  - `_resample_peaks(peaks, target_bins)` [L23-L43] — *Downsample or upsample a peak sequence into `target_bins` via max-pooling / nearest-neighbor.*
  - `slice_assembly_peaks_from_sources(clips, *, base_dir, peak_cache, target_bins, precomputed_segments, precomputed_offsets)` [L117-L209] — *Build Story Builder timeline peaks directly by slicing cached source `.peaks` envelopes.*

### `assembly/preferences.py` (486 lines)
*assembly/preferences.py — Headless Story Builder Preferences Store & Defaults.*
- **Public Exports (`__all__`)**: STORY_BUILDER_PREF_DEFAULTS, VALID_DRAG_CUT_MODES, VALID_WAVEFORM_PPS, VALID_SIDE_BY_SIDE_RATIOS, VALID_COPY_DELETED_CUTS_MODES, VALID_COPY_TIMESTAMP_MODES, VALID_SOURCE_FILE_INDICATOR_MODES, parse_silence_duration_input, resolve_story_builder_default_save_path, load_story_builder_prefs, save_story_builder_prefs, reset_story_builder_prefs, effective_story_builder_cut_fade_ms, set_story_builder_view_pref, set_story_builder_font_scale_pct, side_by_side_left_fraction
- **Functions**:
  - `sanitize_filename_suffix(raw)` [L64-L72] — *Sanitize a configurable Story Builder filename suffix (empty string disables suffixing).*
  - `apply_story_builder_filename_suffix(stem, suffix)` [L75-L83] — *Append `suffix` to `stem` if non-empty and not already present (case-insensitive).*
  - `resolve_story_builder_default_save_path(asm_project, *, default_dir, sb_suffix, suggested_stem, audio_file, prefer_unique_name, is_cache_path_fn)` [L86-L210] — *Resolve the pre-filled Save dialog path for a new or unsaved Story Builder project.*
  - `_to_bool(val, default)` [L213-L223]
  - `_to_int(val, default, lo, hi)` [L226-L230]
  - `_to_float(val, default, lo, hi)` [L233-L237]
  - `parse_silence_duration_input(raw_text)` [L240-L260] — *Parse user-entered silence duration in seconds or milliseconds (e.g. '0.5', '0.75s', '250ms').*
  - `_get_store(settings_store)` [L263-L266]
  - `load_story_builder_prefs(settings_store)` [L269-L392] — *Read and validate all Story Builder preferences from QSettings.*
  - `save_story_builder_prefs(prefs, settings_store)` [L395-L410] — *Validate and persist Story Builder preferences to QSettings.*
  - `effective_story_builder_cut_fade_ms(prefs)` [L413-L418] — *Return effective automatic cut crossfade duration in ms (0 when disabled).*
  - `reset_story_builder_prefs(settings_store)` [L421-L423] — *Restore all Story Builder preferences to factory defaults.*
  - `set_story_builder_view_pref(key, visible, settings_store)` [L426-L446] — *Persist a single Story Builder panel or toggle flag to QSettings.*
  - `set_story_builder_font_scale_pct(scale_pct, settings_store)` [L449-L456] — *Validate and persist the Story Builder script font scale percentage.*
  - `side_by_side_left_fraction(ratio_key)` [L459-L466] — *Return the left-window width fraction for Story Builder Side-by-Side tiling.*

### `assembly/preview_renderer.py` (704 lines)
*assembly/preview_renderer.py — Background FFmpeg Stitched Audio Preview Worker.*
- **class `AssemblyPreviewSession`** (lines 261–338):
  *Manages alternating temp WAV outputs (`preview_a.wav` / `preview_b.wav`) and per-clip PCM cache.*
  - `__init__(self, temp_root, max_cache_entries, max_cache_bytes)` [L264-L282]
  - `directory(self)` [L285-L286]
  - `next_output_path(self)` [L288-L293] — *Return the alternating temp WAV path for the next preview render.*
  - `get_cached_pcm(self, key)` [L295-L300]
  - `put_cached_pcm(self, key, data)` [L302-L316]
  - `clear_cache(self)` [L318-L321]
  - `cleanup(self)` [L323-L338] — *Remove temporary preview WAV files, PCM cache, and owned session directory.*
- **class `AssemblyPreviewRenderWorker(QThread)`** (lines 506–661):
  *Background QThread that runs FFmpeg to stitch an Assembly preview WAV.*
  - `__init__(self, *, token, segments, clip_offsets, output_wav, ffmpeg_exe, session, fade_ms, peaks_per_sec, parent)` [L512-L535]
  - `cancel(self)` [L537-L544]
  - `_run_cached_pcm_stitch(self)` [L546-L596] — *Stitch clips using per-clip fast-seek PCM cache; returns peaks or None to fallback.*
  - `run(self)` [L598-L661]
- **Functions**:
  - `recommended_preview_peak_bins(duration_sec, peaks_per_sec)` [L33-L43] — *Return a duration-scaled waveform bin count (clamped safely).*
  - `resolve_playable_preview_segments(clips, base_dir, *, include_narration_silence, narration_wpm)` [L46-L132] — *Resolve playable audio clips into FFmpeg segment descriptors and timeline offsets.*
  - `build_preview_ffmpeg_command(segments, output_wav, ffmpeg_exe, sample_rate, channels, fade_ms, room_tone, per_file_gain_db)` [L135-L258] — *Build a safe list-vector FFmpeg command that normalizes and concatenates clips and silence.*
  - `decode_segment_to_pcm16(segment, *, ffmpeg_exe, sample_rate, channels, fade_ms, on_proc_created)` [L341-L414] — *Fast-seek decode a single clip segment into uniform 16-bit PCM bytes via FFmpeg pipe.*
  - `_pcm16_bytes_to_peaks(raw, n_channels, bins)` [L417-L462] — *Convert raw 16-bit signed little-endian PCM bytes into normalized `[0.0..1.0]` peaks.*
  - `compute_wav_peaks(wav_path, num_bins)` [L465-L503] — *Read a 16-bit PCM WAV file into normalized `[0.0..1.0]` peak amplitudes.*
  - `extract_clip_waveform_peaks(audio_path, window_start, window_end, ffmpeg_exe, num_bins)` [L664-L704] — *Decode a short audio window via FFmpeg into normalized `[0.0..1.0]` peak amplitudes.*

### `assembly/reaper_sync.py` (1050 lines)
*assembly/reaper_sync.py — Headless Scoped Editorial Round-Trip Sync for REAPER.*
- **class `DivergenceWarning`** (lines 70–78):
  *Describes a REAPER dialogue item that diverged from raw source alignment.*
- **class `EditorialReconcileResult`** (lines 82–94):
  *Structured outcome of reconciling a REAPER editorial pull into Story Builder.*
- **Functions**:
  - `_audio_lossless_stem_key(path_str)` [L58-L66] — *Return lowercase filename stem for lossless `.wav`/`.flac` paths (for post-conversion sibling matching).*
  - `get_reaper_editorial_push_paths()` [L97-L110] — *Return primary AppData and temp fallback IPC paths for RTVS -> REAPER dialogue push.*
  - `get_reaper_editorial_pull_paths()` [L113-L126] — *Return primary AppData and temp fallback IPC paths for REAPER -> RTVS editorial pull.*
  - `build_dialogue_push_payload(project, *, base_dir, project_path)` [L129-L188] — *Build a scoped dialogue-only JSON push payload for REAPER Lua ReaScript sync.*
  - `write_dialogue_push_payload(project, *, base_dir, project_path, custom_paths)` [L191-L216] — *Atomically write the scoped dialogue push payload to the REAPER IPC folder.*
  - `load_editorial_pull_payload(custom_paths)` [L219-L251] — *Load the newest valid REAPER -> RTVS editorial pull JSON payload from disk.*
  - `_detect_item_divergences(raw_item, orig_clip, base_dir)` [L254-L315] — *Detect REAPER edits that break 1:1 raw source timestamp alignment.*
  - `_recover_transcript_for_range(orig_clip, source_project_path, new_start, new_end, *, project_cache)` [L318-L381] — *Re-sync spoken text, word timestamps, and speaker label to `[new_start, new_end]` in source time.*
  - `_find_best_overlapping_clip(candidates, start_sec, end_sec)` [L384-L401] — *Return `(best_clip, has_time_overlap)` for candidates sharing a source audio file.*
  - `_count_reordered_ids(original_order, new_order)` [L404-L417] — *Count surviving clip IDs whose relative sequence changed vs. original_order.*
  - `_format_divergence_note(reasons)` [L420-L428]
  - `reconcile_reaper_editorial_pull(project, pull_payload, *, base_dir, silence_gap_threshold_sec, project_cache)` [L431-L775] — *Reconcile a scoped REAPER editorial pull into a new Story Builder clip list.*
  - `get_reaper_live_playhead_paths()` [L782-L795] — *Return IPC paths for REAPER -> RTVS live playhead/selection snapshots.*
  - `get_reaper_seek_command_paths()` [L798-L811] — *Return IPC paths for RTVS -> REAPER edit-cursor seek commands.*
  - `write_reaper_seek_command(timeline_pos, *, clip_id, source_sec, seq, custom_paths)` [L814-L849] — *Atomically emit a read-only cursor seek command from RTVS to REAPER.*
  - `load_reaper_live_playhead(custom_paths, *, max_age_sec, since_mtime)` [L852-L888] — *Load the newest REAPER live playhead snapshot, or None if unavailable/stale/unchanged.*
  - `resolve_live_playhead_target(project, playhead_payload, preview_offsets)` [L891-L966] — *Map a REAPER live playhead payload to `(clip_id, source_sec, timeline_sec)` without mutating state.*
  - `build_next_version_project_path(project_file)` [L972-L989] — *Return the next non-existing versioned `.rtvs` path (`_v2`, `_v3`, ...) next to `project_file`.*
  - `has_matching_reaper_clip_ids(project, pull_payload, *, base_dir)` [L992-L1034] — *Return True if `pull_payload` matches `project` by RTVS clip ID or shared source audio (including WAV<->FLAC siblings).*
  - `get_newest_editorial_pull_mtime()` [L1037-L1048] — *Return the newest mtime across candidate `reaper_editorial_pull.json` files, or 0.0.*

### `assembly/script_editor.py` (3441 lines)
*assembly/script_editor.py — Descript-Style Single-Document Word-Processor Editor.*
- **class `StoryScriptSpellHighlighter(SpellCheckHighlighter)`** (lines 319–351):
  *Offline spellcheck highlighter that skips soft-cut, silence, and pause-badge spans.*
  - `highlightBlock(self, text)` [L322-L351]
- **class `StoryScriptDocumentEdit(QTextEdit)`** (lines 354–3441):
  *Single-document Word-processor editor with inline painted [timestamp] Speaker headers.*
  - `__init__(self, parent)` [L379-L434]
  - `_apply_root_frame_margins(self)` [L436-L443]
  - `_gutter_entries(self)` [L446-L448] — *Backward-compatible alias for tests inspecting header entries.*
  - `set_paragraph_rules(self, *, min_words, silence_threshold, language)` [L453-L464] — *Configure live/project paragraph-break thresholds and language to match Standard View.*
  - `_resolve_paragraph_settings(self)` [L466-L503] — *Resolve effective (min_words, silence_threshold, language) preferring project/window over QSettings.*
  - `_resolve_display_flags(self)` [L505-L544] — *Resolve Standard View transcript display flags (timestamps, millis, speaker labels, colorize).*
  - `set_show_source_times(self, enabled)` [L546-L549]
  - `set_show_source_file_names(self, enabled)` [L551-L553]
  - `set_clipboard_preferences(self, *, copy_deleted_cuts_mode, copy_timestamp_mode)` [L555-L564]
  - `count_distinct_source_files(clips)` [L567-L575] — *Count distinct audio source files referenced by active (non-soft-cut) clips.*
  - `set_silence_preferences(self, *, default_silence_sec, delete_replace_with_silence)` [L577-L586]
  - `set_show_silence_markers(self, enabled)` [L588-L594]
  - `set_show_deleted_cuts(self, enabled)` [L596-L602]
  - `set_show_long_pauses(self, enabled)` [L604-L610]
  - `set_long_pause_preferences(self, *, threshold_sec, target_sec)` [L612-L628]
  - `set_narration_wpm(self, wpm)` [L630-L633]
  - `set_follow_playhead(self, enabled)` [L635-L636]
  - `set_font_scale_pct(self, scale_pct)` [L638-L645]
  - `get_font_scale_pct(self)` [L647-L648]
  - `_init_spellchecker(self)` [L650-L657]
  - `refresh_spellcheck(self, main_window, clips, added_word)` [L659-L696]
  - `_is_non_editable_marker_pos(self, pos)` [L698-L706]
  - `_replace_spell_issue(self, block_pos, issue, replacement)` [L708-L721]
  - `active_search_match_index(self)` [L723-L724]
  - `set_preview_offsets(self, offsets)` [L726-L739]
  - `set_playing_clip_id(self, clip_id)` [L741-L745]
  - `_refresh_extra_selections(self)` [L747-L755]
  - `set_reorder_drop_preview(self, src_clip_id, anchor_clip_id, *, place_after, src_label, is_noop, auto_scroll)` [L757-L855] — *Show or clear a paint-only reorder drop preview (dimmed source + horizontal seam bar).*
  - `selected_timeline_range(self)` [L857-L899] — *Map the currently selected audio words in the script editor to `(timeline_start, timeline_end)`.*
  - `set_waveform_mirrored_range(self, tl_start, tl_end, *, auto_scroll)` [L901-L985] — *Highlight script words matching a waveform time selection using non-mutating ExtraSelections.*
  - `ensure_unique_clip_ids(clips)` [L988-L1004] — *Guarantee every clip in `clips` carries a distinct ID (preventing dict overwrites on split/soft-cut).*
  - `sync_clip_eff_starts(self, clips)` [L1006-L1011] — *Keep per-clip effective start map aligned with active clips after text edits.*
  - `_seek_time_for_doc_pos(self, pos)` [L1013-L1025]
  - `_apply_active_search_match(self, *, emit_seek)` [L1027-L1061]
  - `_position_speaker_key(self, pos)` [L1063-L1075] — *Return normalized lowercase speaker name owning document position `pos`.*
  - `set_search_query(self, query, *, case_sensitive, whole_word, preserve_index, allowed_speakers, emit_seek)` [L1077-L1115]
  - `step_search_match(self, delta)` [L1117-L1122]
  - `clear_search(self)` [L1124-L1128]
  - `highlight_playing_word(self, clip_id, source_sec, *, auto_scroll)` [L1130-L1202] — *Highlight the currently spoken word during playback using a non-mutating ExtraSelection.*
  - `_rebuild_header_entries(self, clips)` [L1204-L1386]
  - `paintEvent(self, event)` [L1388-L1621]
  - `_hit_test_header(self, pt)` [L1623-L1648] — *Return `(block_num, entry, zone)` where zone is `'speaker'`, `'timestamp'`, or `'header'`.*
  - `enterEvent(self, event)` [L1650-L1652]
  - `mouseMoveEvent(self, event)` [L1654-L1664]
  - `mousePressEvent(self, event)` [L1666-L1686]
  - `mouseReleaseEvent(self, event)` [L1688-L1726]
  - `_register_clip_meta(self, clip, words)` [L1731-L1756]
  - `_insert_clips_into_cursor(self, cursor, clips)` [L1758-L1995]
  - `load_clips(self, clips, *, preserve_cursor_scroll, target_pos)` [L1997-L2068]
  - `insert_clips_at_cursor(self, clips, cursor)` [L2070-L2081]
  - `replace_clips_undoable(self, clips)` [L2083-L2102] — *Replace the document contents in a single undoable edit block (for waveform cuts).*
  - `extract_runs_from_range(self, start_pos, end_pos)` [L2107-L2191]
  - `reconcile_to_clips(self)` [L2193-L2202]
  - `_on_contents_changed(self)` [L2204-L2210]
  - `_char_format_at(self, pos)` [L2215-L2225]
  - `_is_cursor_inside_audio(self, cur)` [L2227-L2247]
  - `insert_manual_paragraph_break_at_cursor(self)` [L2249-L2311] — *Insert a visual manual paragraph break at the cursor without splitting the audio clip.*
  - `correct_selected_words(self, replacement_text)` [L2313-L2379] — *Correct misspelled words or punctuation in-place without disturbing audio timing.*
  - `split_audio_at_cursor(self)` [L2381-L2394]
  - `undo(self)` [L2396-L2400]
  - `redo(self)` [L2402-L2406]
  - `selected_audio_duration(self)` [L2408-L2421] — *Compute the exact audio duration (in seconds) of the currently selected words.*
  - `insert_section_divider_at_cursor(self, title)` [L2423-L2460] — *Insert a zero-duration Story / Section Divider heading at the current cursor position.*
  - `_prompt_and_insert_section_divider(self)` [L2462-L2472]
  - `insert_silence_at_cursor(self, duration_sec)` [L2474-L2514] — *Insert a silence block of `duration_sec` at the current script cursor position.*
  - `delete_selection_replace_with_silence(self)` [L2516-L2524] — *Delete the selected words/phrases and replace them with exact-duration silence.*
  - `delete_selection_as_soft_cut(self, desc)` [L2526-L2569] — *Convert selected active audio words into non-destructive soft-cuts (`is_soft_cut=True`).*
  - `_merge_selection_emphasis(self, fmt, desc)` [L2574-L2587]
  - `toggle_selection_bold(self)` [L2589-L2595]
  - `toggle_selection_italic(self)` [L2597-L2602]
  - `toggle_selection_underline(self)` [L2604-L2609]
  - `apply_selection_highlight(self, color_name)` [L2611-L2624]
  - `clear_selection_formatting(self)` [L2626-L2634] — *Clear bold, italic, underline, and highlight formatting on the active selection.*
  - `get_selection_comment_anchor(self)` [L2636-L2670] — *Return `{clip_id, selected_text, start_char, end_char}` for the active selection or cursor block.*
  - `_center_cursor_in_viewport(self)` [L2672-L2681] — *Scroll the viewport so the current text cursor sits vertically centered.*
  - `scroll_to_clip_id(self, clip_id)` [L2683-L2701] — *Move the cursor and recenter the viewport on the first fragment belonging to `clip_id`.*
  - `scroll_to_timeline_time(self, timeline_sec, preview_offsets)` [L2703-L2764] — *Jump cursor and recenter the viewport on the word/clip matching `timeline_sec`.*
  - `_prompt_custom_silence_and_insert(self)` [L2766-L2777]
  - `keyPressEvent(self, event)` [L2779-L2870]
  - `build_mime_data_for_clips(self, clips, *, fallback_plain, force_clip_mime)` [L2875-L2922] — *Build dual-format clipboard payload (`text/plain`, light-mode `text/html`, and RTVS clip JSON).*
  - `createMimeDataFromSelection(self)` [L2924-L2932]
  - `cut_selection_to_clipboard(self)` [L2934-L2957] — *Copy dual-format clip payload (plain + HTML + RTVS audio clip JSON) and cleanly remove/soft-cut selection.*
  - `cut(self)` [L2959-L2962] — *Override QTextEdit.cut() so both Ctrl+X and context-menu Cut preserve dual-format clip payloads.*
  - `insertFromMimeData(self, source)` [L2964-L2985]
  - `active_audio_info(self)` [L2990-L3021]
  - `_on_cursor_position_changed(self)` [L3023-L3024]
  - `update_clip_metadata(self, clip_id, *, track_role, speaker, pad_in, pad_out)` [L3026-L3048]
  - `rename_speaker_all(self, old_speaker, new_speaker)` [L3050-L3064] — *Rename all audio clips matching `old_speaker` (or active clip if blank) to `new_speaker`.*
  - `_prompt_rename_speaker(self, clip_id, current_speaker)` [L3066-L3077]
  - `contextMenuEvent(self, event)` [L3079-L3441]
- **Functions**:
  - `_fmt_ts(seconds, *, include_millis)` [L117-L118]
  - `format_narration_estimate(seconds)` [L121-L130] — *Format an estimated narration duration as a compact human-readable badge (e.g. '~14s', '~1:25').*
  - `_narration_text_color(theme_mode)` [L133-L139] — *Return a theme-aware, WCAG-readable foreground color for unrecorded narration text.*
  - `_plain_narration_format(clip_id)` [L142-L148]
  - `_apply_emphasis_to_char_format(fmt, *, bold, italic, underline, highlight)` [L151-L171]
  - `_audio_word_format(clip_id, word_idx, word_start, word_end, *, manual_paragraph_break)` [L174-L190]
  - `_header_block_format()` [L193-L197]
  - `_continuation_block_format()` [L200-L204]
  - `_auto_paragraph_block_format(show_timestamps)` [L207-L211]
  - `_load_standard_paragraph_settings()` [L214-L231] — *Read Standard Window's paragraph-break thresholds from QSettings (with safe defaults).*
  - `_silence_marker_format(clip_id, duration_sec)` [L234-L248]
  - `_silence_block_format()` [L251-L255]
  - `_section_divider_format(clip_id)` [L258-L271]
  - `_section_block_format()` [L274-L278]
  - `_soft_cut_word_format(clip_id, word_idx, word_start, word_end)` [L281-L297]
  - `_pause_badge_format(clip_id, gap_start, gap_end)` [L300-L316]

### `assembly/script_ergonomics.py` (526 lines)
*assembly/script_ergonomics.py — Headless Script Editor Ergonomics Helpers.*
- **Public Exports (`__all__`)**: BASE_SCRIPT_FONT_PT, MIN_SCRIPT_FONT_PT, MAX_SCRIPT_FONT_PT, MIN_FONT_SCALE_PCT, MAX_FONT_SCALE_PCT, DEFAULT_FONT_SCALE_PCT, FONT_SCALE_PRESETS, clamp_font_scale_pct, font_pt_for_scale, format_font_scale_label, parse_font_scale_label, step_font_scale_pct, collect_story_builder_allowlist_words, find_matches_in_text, replace_clip_text_preserve_timing, count_matches_in_clips, replace_occurrence_in_clips, replace_all_in_clips
- **Functions**:
  - `clamp_font_scale_pct(scale_pct, default)` [L35-L41] — *Clamp a script font scale percentage to `[MIN_FONT_SCALE_PCT, MAX_FONT_SCALE_PCT]`.*
  - `font_pt_for_scale(scale_pct, base_pt)` [L44-L48] — *Convert a percentage scale (e.g. `130`) into a clamped Qt font point size.*
  - `format_font_scale_label(scale_pct)` [L51-L53] — *Format a scale percentage as a clean UI combobox label (e.g. `'100%'`).*
  - `parse_font_scale_label(label, default)` [L56-L59] — *Parse a combobox label such as `'130%'` or numeric value into a clamped percentage.*
  - `step_font_scale_pct(current_pct, delta)` [L62-L76] — *Step the script font scale up (`delta > 0`) or down (`delta < 0`) along presets.*
  - `collect_story_builder_allowlist_words(clips, extra_speakers)` [L79-L111] — *Collect confirmed non-generic speaker names from Story Builder clips.*
  - `_compile_search_regex(query, *, case_sensitive, whole_word)` [L117-L130]
  - `find_matches_in_text(text, query, *, case_sensitive, whole_word)` [L133-L146] — *Return all non-overlapping `(start, end)` character spans matching `query`.*
  - `_join_words_with_spans(words)` [L149-L165] — *Join word dicts with single spaces and return `(joined_text, [(start, end), ...])`.*
  - `_build_timed_tokens(tokens, t_start, t_end, speaker)` [L168-L210] — *Distribute `[t_start, t_end]` proportionally across `tokens` by character length.*
  - `_apply_span_replacements_to_words(words, spans_to_replace, replacement, *, preserve_case)` [L213-L291] — *Apply character-range replacements to timed word dicts while preserving timing.*
  - `replace_clip_text_preserve_timing(clip, query, replacement, *, match_index, case_sensitive, whole_word, preserve_case, include_speakers)` [L294-L377] — *Replace matching text in a single active `AssemblyClip` while preserving audio timing.*
  - `count_matches_in_clips(clips, query, *, case_sensitive, whole_word)` [L380-L401] — *Count total active-clip matches (excluding silence and soft-cut clips).*
  - `_normalize_speaker_filter(allowed_speakers)` [L404-L409] — *Return lowercase stripped speaker set when filtering, or None when unfiltered.*
  - `clip_matches_speaker_filter(clip, allowed_speakers)` [L412-L420] — *Return True if `clip` belongs to one of `allowed_speakers` (or when no filter is active).*
  - `replace_occurrence_in_clips(clips, query, replacement, occurrence_index, *, case_sensitive, whole_word, preserve_case, allowed_speakers)` [L423-L467] — *Replace the `occurrence_index`-th match (0-based) across active clips.*
  - `replace_all_in_clips(clips, query, replacement, *, case_sensitive, whole_word, preserve_case, include_speakers, allowed_speakers)` [L470-L504] — *Replace every match of `query` across all active clips, returning `(new_clips, count)`.*

### `assembly/script_formatting.py` (463 lines)
*assembly/script_formatting.py — Headless Broadcast Script Formatting & Producer Notes Engine.*
- **Public Exports (`__all__`)**: VALID_HIGHLIGHT_COLORS, HIGHLIGHT_PALETTE, sanitize_highlight_name, normalize_format_spans, split_text_into_styled_runs, toggle_format_on_spans, new_comment_id, normalize_clip_comments, build_comments_panel_items, preserve_clip_annotations, merge_clip_annotations
- **Functions**:
  - `sanitize_highlight_name(name)` [L56-L58]
  - `_style_key(span)` [L64-L70]
  - `_is_plain_style(key)` [L73-L74]
  - `normalize_format_spans(spans, text_len)` [L77-L149] — *Clamp, sort, deduplicate, and merge adjacent identical formatting spans.*
  - `split_text_into_styled_runs(text, spans)` [L152-L187] — *Split `text` into contiguous styled runs covering `[0, len(text))`.*
  - `toggle_format_on_spans(spans, start, end, text_len, *, bold, italic, underline, highlight)` [L190-L237] — *Apply or clear formatting attributes on character range `[start, end)`.*
  - `new_comment_id()` [L243-L244]
  - `normalize_clip_comments(comments)` [L247-L275] — *Validate and normalize range-anchored comment entries on an AssemblyClip.*
  - `build_comments_panel_items(clips, offsets, *, narration_wpm)` [L278-L317] — *Build segment-like dicts compatible with Standard View's `CommentsPanel.set_comments()`.*
  - `preserve_clip_annotations(clip, new_text, *, char_offset, keep_unanchored_comments)` [L320-L391] — *Preserve and remap range-anchored comments and formatting spans across trim/split/pad edits.*
  - `merge_clip_annotations(left, right, merged_text)` [L394-L448] — *Combine and shift comments and formatting spans when healing two contiguous split clips.*

### `assembly/silence_ops.py` (261 lines)
*assembly/silence_ops.py — Headless Story Builder Silence Insert, Replace & Resize Engine.*
- **Functions**:
  - `format_silence_duration(seconds)` [L24-L28] — *Format a silence duration compactly (e.g. '0.25s', '0.5s', '1s', '1.35s').*
  - `format_silence_marker(seconds)` [L31-L33] — *Return the inline Script Editor marker string for a silence block.*
  - `insert_silence_at_timeline_time(clips, preview_offsets, insert_time_sec, duration_sec)` [L36-L91] — *Insert a silence clip of `duration_sec` at `insert_time_sec` on the preview timeline.*
  - `replace_time_range_with_silence(clips, preview_offsets, sel_start, sel_end)` [L94-L166] — *Replace `[sel_start, sel_end]` on the preview timeline with an exact-duration silence clip.*
  - `replace_clip_with_silence(clips, clip_id, *, narration_wpm)` [L169-L186] — *Replace the clip matching `clip_id` with an exact-duration silence clip.*
  - `resize_silence_clip(clip, edge_side, delta_sec)` [L189-L201] — *Resize a silence clip by dragging either its `'start'` or `'end'` edge.*
  - `capture_hidden_silence_anchors(clips)` [L204-L225] — *Record positional anchors for every silence clip so they survive script edits while hidden.*
  - `reinterleave_hidden_silences(visible_clips, hidden_anchors)` [L228-L261] — *Re-insert preserved hidden silence clips into reconciled visible clips in exact order.*

### `assembly/source_bin.py` (289 lines)
*assembly/source_bin.py — Headless Source Bin .rtvs Project Inspection & Segment Importer.*
- **Functions**:
  - `_resolve_diarization_speaker(diarization, start, end)` [L23-L40] — *Return the speaker with greatest overlap in `diarization` for `[start, end]`.*
  - `_resolve_display_speaker(raw_speaker, speaker_names)` [L43-L54]
  - `extract_transcript_snippet(transcript, start, end, *, speaker_names, segment_speaker_overrides, diarization)` [L57-L114] — *Extract concatenated text, primary speaker, and words overlapping [start, end].*
  - `build_source_ref_from_rtvs(proj_path, base_dir)` [L117-L148] — *Read a source `.rtvs` file and return an `AssemblySourceRef`.*
  - `extract_marked_clips_from_source(source_ref, base_dir)` [L151-L217] — *Load marked `stories` from a source `.rtvs` project as `AssemblyClip` items.*
  - `extract_full_transcript_clips_from_source(source_ref, base_dir)` [L220-L288] — *Load the entire transcript from a source `.rtvs` project split by contiguous speaker turns.*

### `assembly/speaker_relabel.py` (295 lines)
*assembly/speaker_relabel.py — Speaker Picker & Source-Aware Relabel Dialog for Story Builder.*
- **Public Exports (`__all__`)**: StoryBuilderSpeakerScopeDialog, SpeakerNamePickerDialog, apply_speaker_relabel, prompt_relabel_story_speaker
- **class `StoryBuilderSpeakerScopeDialog(QDialog)`** (lines 47–125):
  *Multi-source speaker scope dialog offering This Source, All Sources, or This Clip Only.*
  - `__init__(self, current_name, target_name, *, source_filename, source_match_count, total_match_count, source_count, prefer_source_scope, parent)` [L50-L121]
  - `_pick(self, choice)` [L123-L125]
- **class `SpeakerNamePickerDialog(QDialog)`** (lines 128–174):
  *Editable combobox picker listing existing story speakers and saved Station Voice Profiles.*
  - `__init__(self, current_speaker, suggestions, parent)` [L131-L171]
  - `selected_name(self)` [L173-L174]
- **Functions**:
  - `_clip_source_key(clip)` [L32-L39]
  - `_clip_source_name(clip)` [L42-L44]
  - `apply_speaker_relabel(clips, target_clip_id, new_speaker, scope)` [L177-L219] — *Pure headless helper: return `(updated_clips, changed_count)` for scope in {'single','source','all'}.*
  - `prompt_relabel_story_speaker(parent, clips, target_clip_id, current_speaker, *, preset_new_speaker, voice_profile_names)` [L222-L287] — *Interactive picker + source-aware scope prompt returning `(new_clips, undo_description)` or None.*

### `assembly/standard_flatten.py` (695 lines)
*assembly/standard_flatten.py — Headless Story Builder → Standard Project Flattener.*
- **Public Exports (`__all__`)**: build_standard_project_from_assembly, build_standard_project_from_reaper_render, flatten_assembly_to_standard_project, write_standard_project_from_reaper_render
- **Functions**:
  - `_section_stories_from_assembly(project, *, base_dir, include_narration_silence)` [L24-L38] — *Extract non-empty section divider spans from Story Builder for Standard View stories.*
  - `_apply_formatting_spans_to_words(text, words, formatting)` [L41-L83] — *Map Story Builder character-offset formatting spans onto Standard View word dicts.*
  - `_extract_clip_comment_text(clip)` [L86-L99] — *Combine producer comments and notes attached to an AssemblyClip into a clean string.*
  - `build_standard_project_from_assembly(project, rendered_audio_path, output_project_path, *, base_dir, include_narration_silence)` [L102-L296] — *Build a valid Standard `.rtvs` project dict aligned to `rendered_audio_path`.*
  - `flatten_assembly_to_standard_project(project, output_project_path, *, audio_format, base_dir, ffmpeg_exe, normalize_loudness, target_lufs, embed_chapters, include_narration_silence, mp3_quality, timeout, cancel_check)` [L299-L359] — *Render stitched master audio and write a matching Standard `.rtvs` project atomically.*
  - `_apply_reaper_regions_and_markers_to_payload(payload, stats, *, reaper_regions, reaper_markers)` [L362-L395] — *Apply optional REAPER regions (as Standard View stories) and point markers (as comments).*
  - `build_standard_project_from_reaper_render(project, rendered_audio_path, output_project_path, *, reaper_items, reaper_regions, reaper_markers, base_dir, include_narration_silence, audio_duration_override)` [L398-L640] — *Build a Standard `.rtvs` project aligned to a REAPER-rendered Story Builder WAV.*
  - `write_standard_project_from_reaper_render(project, rendered_audio_path, output_project_path, *, reaper_items, reaper_regions, reaper_markers, base_dir, include_narration_silence, audio_duration_override)` [L643-L687] — *Atomically write a Standard `.rtvs` project aligned to a REAPER-rendered WAV.*

### `assembly/streaming_player.py` (995 lines)
*assembly/streaming_player.py — On-Demand Streaming PCM Playback Engine for Story Builder.*
- **Public Exports (`__all__`)**: DEFAULT_EDIT_AUDITION_PREROLL_SEC, DEFAULT_EDIT_AUDITION_POSTROLL_SEC, build_atempo_filter_chain, synthesize_silence_pcm16, apply_boundary_fades_pcm16, compute_play_around_edit_window, decode_window_slice_pcm16, StreamingTimelineBuffer, StoryBuilderStreamPlayer
- **class `StreamingTimelineBuffer(QIODevice)`** (lines 360–621):
  *Thread-safe pull-mode `QIODevice` streaming on-demand decoded Story Builder PCM.*
  - `__init__(self, segments, offsets, *, start_sec, stop_at_sec, speed, fade_ms, ffmpeg_exe, session, sample_rate, channels, room_tone_pcm, per_file_gain_db, parent)` [L363-L405]
  - `isSequential(self)` [L407-L408]
  - `bytesAvailable(self)` [L410-L412]
  - `is_drained(self)` [L414-L416]
  - `padded_seconds(self)` [L418-L421] — *Total seconds of startup/underrun silence padding emitted to QAudioSink.*
  - `start_prefetch(self)` [L423-L430]
  - `cancel(self, *, close_device)` [L432-L449]
  - `_push_pcm(self, data)` [L451-L460]
  - `_prefetch_loop(self)` [L462-L585]
  - `readData(self, maxlen)` [L587-L621]
- **class `StoryBuilderStreamPlayer(QObject)`** (lines 641–982):
  *Streaming PCM playback coordinator for Story Builder with automatic fallback.*
  - `__init__(self, parent)` [L649-L676]
  - `_probe_audio_sink_support()` [L679-L694]
  - `_resolve_output_device(self)` [L696-L704]
  - `set_output_device(self, device_name, *, volume)` [L706-L719] — *Update preferred output device/volume and hot-swap active streaming playback if playing.*
  - `is_available(self)` [L721-L722]
  - `is_playing(self)` [L724-L725]
  - `duration(self)` [L727-L728]
  - `position(self)` [L730-L731]
  - `playbackRate(self)` [L733-L734]
  - `is_loop_enabled(self)` [L736-L737]
  - `set_loop_enabled(self, enabled)` [L739-L740]
  - `set_audio_polish(self, *, room_tone_pcm, per_file_gain_db)` [L742-L754] — *Update live room-tone fill PCM and per-source LUFS gain map (takes effect immediately).*
  - `set_timeline(self, segments, offsets, *, session, fade_ms, ffmpeg_exe)` [L756-L785]
  - `setPlaybackRate(self, rate)` [L787-L798]
  - `setPosition(self, pos_ms)` [L800-L808]
  - `play(self, start_sec, stop_at_sec)` [L810-L893]
  - `pause(self)` [L895-L910]
  - `stop(self)` [L912-L916]
  - `_update_position_from_sink(self)` [L918-L928]
  - `_on_tick(self)` [L930-L954]
  - `_teardown_sink(self, *, emit_state)` [L956-L979]
  - `cleanup(self)` [L981-L982]
- **Functions**:
  - `build_atempo_filter_chain(speed)` [L50-L73] — *Return an FFmpeg `atempo` filter chain for `speed` (empty string if ~1.0x).*
  - `synthesize_silence_pcm16(duration_sec, *, sample_rate, channels)` [L76-L89] — *Generate exact frame-aligned 16-bit PCM silence bytes for `duration_sec`.*
  - `apply_boundary_fades_pcm16(pcm, *, sample_rate, channels, fade_in_ms, fade_out_ms)` [L92-L151] — *Apply smooth in-memory leading/trailing micro-fades to s16le PCM bytes.*
  - `apply_clip_fade_envelope_pcm16(pcm, *, chunk_start_sec, chunk_end_sec, seg_dur, fade_in_sec, fade_out_sec, fade_curve, sample_rate, channels)` [L154-L220] — *Apply an arbitrary-length per-clip fade-in/fade-out envelope across a streaming PCM chunk.*
  - `compute_play_around_edit_window(anchor_sec, total_duration, *, preroll_sec, postroll_sec)` [L223-L242] — *Compute `[start_sec, end_sec]` audition bounds centered around an edit boundary or cursor.*
  - `decode_window_slice_pcm16(segment, slice_offset_in_seg, slice_duration, *, ffmpeg_exe, sample_rate, channels, speed, fade_in_ms, fade_out_ms, room_tone_pcm, gain_db, on_proc_created)` [L245-L354] — *Decode only `[seg.start + slice_offset, seg.start + slice_offset + slice_duration]` into s16le PCM.*
  - `_is_audio_sink_error(err)` [L627-L638] — *Return True only when a QAudioSink/QtAudio error enum represents an actual error.*

### `assembly/trim_dialog.py` (424 lines)
*assembly/trim_dialog.py — Visual Mini-Waveform Trimmer Dialog for Story Builder.*
- **class `_TrimWaveformCanvas(QWidget)`** (lines 31–146):
  *Interactive waveform canvas with draggable Start/End trim handles.*
  - `__init__(self, peaks, win_start, win_end, clip_start, clip_end, pad_in, pad_out, parent)` [L36-L58]
  - `set_peaks(self, peaks)` [L60-L62]
  - `set_padding(self, pad_in, pad_out)` [L64-L67]
  - `set_playhead(self, sec)` [L69-L71]
  - `_eff_start(self)` [L73-L74]
  - `_eff_end(self)` [L76-L77]
  - `_sec_to_x(self, sec)` [L79-L81]
  - `_x_to_sec(self, x)` [L83-L86]
  - `paintEvent(self, event)` [L88-L120]
  - `mousePressEvent(self, event)` [L122-L128]
  - `mouseMoveEvent(self, event)` [L130-L132]
  - `mouseReleaseEvent(self, event)` [L134-L135]
  - `_update_drag(self, x)` [L137-L146]
- **class `ClipTrimDialog(QDialog)`** (lines 149–424):
  *Modal mini-waveform trimmer dialog returning `(pad_in, pad_out)` on Accept.*
  - `__init__(self, clip, audio_path, *, base_dir, parent)` [L152-L192]
  - `_build_ui(self)` [L194-L267]
  - `_on_canvas_handles(self, pad_in, pad_out)` [L269-L278]
  - `_on_spin_changed(self, _v)` [L280-L284]
  - `_update_text_preview(self)` [L286-L306]
  - `_reset_trims(self)` [L308-L310]
  - `_start_peaks_load(self)` [L312-L325]
  - `_cancel_peaks_worker(self)` [L327-L337]
  - `_on_peaks_ready(self, token, peaks)` [L339-L344]
  - `_cancel_audition_worker(self)` [L346-L356]
  - `_play_trimmed(self)` [L358-L380]
  - `_on_audition_ready(self, token, wav_path, eff_start)` [L382-L390]
  - `_on_audition_failed(self, token, _error_msg)` [L392-L397]
  - `_on_pos_changed(self, pos_ms)` [L399-L401]
  - `_on_state_changed(self, state)` [L403-L405]
  - `result_padding(self)` [L407-L408]
  - `done(self, result)` [L410-L416]
  - `closeEvent(self, event)` [L418-L424]

### `assembly/trim_engine.py` (1293 lines)
*assembly/trim_engine.py — Headless Word-Level Trimming, Clip Splitting & Document Reconciler.*
- **Functions**:
  - `_new_id()` [L30-L31]
  - `ensure_clip_words(clip)` [L34-L83] — *Return a clean list of per-word timing dicts covering `clip.text` within `[start, end]`.*
  - `trim_or_split_clip_by_word_indices(clip, kept_indices)` [L86-L155] — *Return 0, 1 (edge-trimmed), or N (mid-split) AssemblyClips for the surviving word indices.*
  - `split_clip_at_word_index(clip, split_index)` [L158-L171] — *Split an audio clip into `(left_clip, right_clip)` at `split_index`.*
  - `reconcile_runs_to_clips(runs, clip_meta_registry)` [L174-L442] — *Compile flat document runs from `QTextDocument` into an ordered `List[AssemblyClip]`.*
  - `cut_time_range_from_clips(clips, preview_offsets, cut_start, cut_end)` [L445-L647] — *Remove a highlighted `[cut_start, cut_end]` span on the stitched preview waveform.*
  - `extend_or_trim_clip_edge(clip, edge_side, delta_sec, *, base_dir, min_source_start, max_source_duration, recover_text)` [L650-L737] — *Trim inward or extend outward a clip's `start` or `end` edge non-destructively.*
  - `apply_trim_padding_to_clip(clip, pad_in, pad_out, *, base_dir, recover_text)` [L740-L813] — *Apply `pad_in` / `pad_out` from the visual Trim Audio dialog and synchronize script text/words.*
  - `split_clip_at_timeline_time(clips, preview_offsets, split_time_sec)` [L816-L924] — *Split the audio clip spanning `split_time_sec` on the stitched preview timeline into two clips.*
  - `delete_clip_by_id(clips, clip_id)` [L927-L932] — *Return a new clip list with the clip matching `clip_id` removed.*
  - `_normalized_audio_key(clip)` [L935-L942]
  - `are_contiguous_split_clips(left, right, tol_sec)` [L945-L956] — *Return True when two audio clips come from the same source and meet with no deleted gap.*
  - `adjacent_same_source_extend_limit(clips, preview_offsets, clip_idx, edge_side)` [L959-L997] — *Return max safe outward extension (in seconds) before overlapping an adjacent same-source clip.*
  - `heal_split_between_clips(clips, left_clip_id, right_clip_id, *, tol_sec)` [L1000-L1053] — *Non-destructively merge two adjacent contiguous split clips back into a single clip.*
  - `correct_clip_word_span(clip, start_word_idx, end_word_idx, replacement_text)` [L1056-L1158] — *Update displayed transcript text for `words[start_word_idx..end_word_idx]` without disturbing audio timing.*
  - `move_clip_in_sequence(clips, clip_id, direction)` [L1161-L1212] — *Move an active (non-soft-cut) clip one active slot earlier (`direction < 0`) or later (`direction > 0`).*
  - `reorder_clip_to_slot(clips, clip_id, target_timeline_slot, timeline_clip_ids)` [L1215-L1291] — *Reorder an active clip to a specific 0..N insertion slot among timeline clips.*

### `assembly/undo_stack.py` (88 lines)
*assembly/undo_stack.py — Dedicated Snapshot-Based Undo/Redo Stack for Story Builder.*
- **Public Exports (`__all__`)**: StoryBuilderClipsCommand, compress_clips_snapshot, decompress_clips_snapshot, serialize_clips_snapshot, deserialize_clips_snapshot
- **class `StoryBuilderClipsCommand(QUndoCommand)`** (lines 50–79):
  *Atomic snapshot command that restores exact Story Builder clips on undo/redo.*
  - `__init__(self, before_snapshot, after_snapshot, apply_callback, description, *, already_applied)` [L57-L70]
  - `undo(self)` [L72-L73]
  - `redo(self)` [L75-L79]
- **Functions**:
  - `compress_clips_snapshot(snapshot)` [L21-L26] — *Serialize and zlib-compress a clip snapshot list into compact immutable bytes.*
  - `decompress_clips_snapshot(blob)` [L29-L36] — *Decode either a zlib-compressed snapshot blob or a plain dict sequence.*
  - `serialize_clips_snapshot(clips)` [L39-L41] — *Deep-serialize an ordered sequence of AssemblyClips into plain JSON-safe dicts.*
  - `deserialize_clips_snapshot(snapshot)` [L44-L47] — *Reconstruct a fresh list of AssemblyClips from a serialized or compressed snapshot.*

### `audio_normalization.py` (526 lines)
*Radio & TV Story Segmenter — Audio Loudness Probing & Normalization Engine.*
- **class `LoudnessReport`** (lines 31–44):
  *Telemetry report representing measured loudness and peak metrics for an audio file.*
  - `to_dict(self)` [L43-L44]
- **Functions**:
  - `_safe_float(val_str, default)` [L47-L62] — *Parse string to float with safe handling for -inf, inf, nan.*
  - `parse_ebur128_summary(stderr_text)` [L65-L95] — *Parse FFmpeg ebur128 filter output to extract I (LUFS), LRA (LU), and Peak (dBTP/dBFS).*
  - `probe_media_duration_seconds(media_path, timeout)` [L98-L141] — *Fast probe of total media duration in seconds via ffprobe.*
  - `probe_media_loudness(media_path, target_lufs, quiet_threshold_lufs, quiet_threshold_dbfs, timeout)` [L144-L284] — *Measure loudness (LUFS), dynamic range (LRA), and peak (dBTP) of an audio/video file.*
  - `normalize_audio_sidecar(media_path, report, target_lufs, max_true_peak, quiet_threshold_lufs, quiet_threshold_dbfs, timeout, cache_dir_override)` [L287-L413] — *Non-destructively generate a normalized 16 kHz mono WAV sidecar.*
  - `get_effective_audio_for_processing(media_path, settings_store, project_metadata, cache_dir_override)` [L416-L519] — *Return the audio path to feed into ASR or diarization.*
  - `__getattr__(name)` [L522-L526]

### `audio_normalization_worker.py` (140 lines)
*Background QThread worker for non-blocking EBU R128 loudness probing.*
- **Public Exports (`__all__`)**: AudioLoudnessProbeWorker, VideoAudioRemuxWorker
- **class `AudioLoudnessProbeWorker(QThread)`** (lines 44–86):
  *Background worker thread to probe audio loudness without freezing Qt GUI.*
  - `__init__(self, media_path, target_lufs, quiet_threshold_lufs, quiet_threshold_dbfs, timeout, parent)` [L50-L65]
  - `cancel(self)` [L67-L69] — *Request worker cancellation.*
  - `run(self)` [L71-L86] — *Execute non-blocking probe in background.*
- **class `VideoAudioRemuxWorker(QThread)`** (lines 89–137):
  *Cancellable background QThread for FFmpeg `-c:v copy` video remuxing.*
  - `__init__(self, original_video_path, replacement_audio_path, output_video_path, timeout, parent)` [L96-L111]
  - `cancel(self)` [L113-L114]
  - `run(self)` [L116-L137]

### `audio_replacement.py` (760 lines)
*Headless audio replacement validation, video-stream remuxing, and REAPER render detection.*
- **class `AudioReplacementValidation`** (lines 42–53):
  *Result of probing and validating a candidate replacement audio file.*
- **Functions**:
  - `is_video_source_file(path)` [L56-L60] — *Return True if `path` has a video container extension.*
  - `probe_media_streams_and_duration(media_path, *, ffprobe_bin, timeout)` [L63-L138] — *Return `(duration_sec, has_audio, has_video, error_msg)` via FFprobe.*
  - `validate_replacement_audio(candidate_path, original_duration, *, ffprobe_bin, seamless_tol_sec, warn_tol_sec)` [L141-L220] — *Validate a candidate replacement audio file against the project's original duration.*
  - `build_remuxed_video_output_path(original_video_path, replacement_audio_path)` [L223-L241] — *Return a non-destructive sibling video path next to `original_video_path`.*
  - `remux_video_with_processed_audio(original_video_path, replacement_audio_path, output_video_path, *, ffmpeg_bin, timeout, cancel_event)` [L244-L364] — *Mux `original_video_path`'s video stream (`-c:v copy`) with `replacement_audio_path` into a new file.*
  - `get_reaper_processed_ipc_path()` [L367-L371] — *Return the IPC handoff JSON path written by `rtvs_reaper_return_audio.lua`.*
  - `_strip_processed_stem_suffix(stem)` [L374-L379]
  - `_ipc_payload_matches_project(payload, project_file, audio_file, original_audio_file)` [L382-L431] — *Return True if a REAPER return-audio IPC payload belongs to the active project.*
  - `find_reaper_processed_audio_candidate(project_file, audio_file, original_audio_file, *, seen_signatures, ipc_path)` [L434-L553] — *Locate an unseen processed REAPER render matching the active Standard View project.*
  - `_strip_reaper_stem_suffix(stem)` [L556-L560]
  - `find_story_builder_reaper_render_candidate(project_file, source_audio_paths, *, seen_signatures, ipc_path)` [L563-L653] — *Detect an unseen REAPER Render & Return payload for a Story Builder sequence.*
  - `_read_rtvs_audio_file_ref(rtvs_path)` [L656-L681] — *Read `audio_file` / `audio_file_abs` from a `.rtvs` project (plain JSON or gzip).*
  - `find_updated_story_builder_sources(project, *, base_dir, seen_signatures)` [L684-L760] — *Detect Story Builder source `.rtvs` projects whose active audio file changed on disk.*

### `background_workers.py` (987 lines)
*Radio & TV Story Segmenter — Background Worker Threads & Waveform Cache Helpers.*
- **class `StoryAutoDetectWorker(QObject)`** (lines 94–482):
  - `__init__(self, audio_file, silence_threshold, lead_in_padding, audio_duration, transcript_segments, whisper_model, detection_mode, min_story_duration, **kwargs)` [L105-L129]
  - `cancel(self)` [L131-L132]
  - `_emit_progress(self, message, percent)` [L134-L148]
  - `_is_real_speech(self, text)` [L150-L156]
  - `run(self)` [L158-L482]
- **class `WaveformWorker(QObject)`** (lines 727–954):
  - `__init__(self, audio_file, points_per_second, project_file)` [L732-L740]
  - `cancel(self)` [L742-L751] — *Thread-safe cancellation request; also stops the FFmpeg child process.*
  - `run(self)` [L753-L954] — *Build a compact peak envelope without loading the whole recording into RAM.*
- **Functions**:
  - `get_waveform_peak_cache_path(audio_file, project_file)` [L506-L566] — *Return local project or appdata path for waveform peak binary cache file.*
  - `read_waveform_peak_cache(audio_file, points_per_second, project_file)` [L571-L650] — *Read cached waveform peak envelope from binary cache.*
  - `_pack_f32(values)` [L652-L656]
  - `write_waveform_peak_cache(audio_file, peaks, points_per_second, project_file, levels, skip_if_exists)` [L659-L701] — *Write waveform peak envelope and multi-resolution mipmapped levels to binary cache with atomic rename.*
  - `invalidate_waveform_peak_cache(audio_file, project_file)` [L704-L724] — *Delete any cached waveform peak binary file for audio_file, including legacy paths.*

### `backup_manager.py` (852 lines)
*Unified State Serialization & Local Backup & Restore Engine.*
- **Functions**:
  - `_is_excluded_credential_pref_key(key)` [L82-L89] — *Return True if *key* stores login credentials that must never enter backups.*
  - `_resolve_app_data_dir(app_data_dir)` [L92-L99]
  - `_write_json_atomic(path, payload)` [L102-L123]
  - `_count_store_entries(store_key, raw_obj)` [L126-L139]
  - `serialize_user_data_stores(app_data_dir)` [L142-L156] — *Read all registered persistent user-data JSON stores from app data dir.*
  - `compute_data_checksum(data)` [L159-L162] — *Computes a deterministic SHA-256 checksum over normalized JSON serialization of data.*
  - `serialize_preferences(settings_store)` [L165-L191] — *Extracts all persistent preferences from QSettings while safely coercing values.*
  - `serialize_keyboard_shortcuts(settings_store, shortcuts_mgr)` [L194-L221] — *Extracts custom keyboard shortcut keybindings from ShortcutsManager or QSettings.*
  - `serialize_glossary(settings_store)` [L224-L230] — *Extracts shared terminology glossary entries.*
  - `serialize_models_inventory(models_dir_override)` [L233-L280] — *Extracts installed local model metadata.*
  - `serialize_plugin_states(settings_store)` [L283-L300] — *Extracts enabled states for installed plugins.*
  - `create_backup_payload(settings_store, shortcuts_mgr, main_window, app_data_dir)` [L303-L329] — *Creates a unified, cryptographically verified state backup payload dictionary.*
  - `verify_backup_payload(payload_raw)` [L332-L370] — *Validates structure, format identifier, and SHA-256 cryptographic checksum.*
  - `apply_backup_payload(payload, main_window, settings_store, shortcuts_mgr, app_data_dir)` [L373-L570] — *Applies a verified backup payload to system settings, shortcuts, glossary, and user data stores.*
  - `export_local_backup(target_path, settings_store, shortcuts_mgr, main_window)` [L573-L603] — *Writes a verified state backup archive to a local file atomically.*
  - `restore_local_backup(source_path, main_window, settings_store, shortcuts_mgr)` [L606-L631] — *Restores settings and configurations from a local backup file.*

### `batch_dialog.py` (979 lines)
*Radio & TV Story Segmenter — Batch Processing Dialog & Droppable File List.*
- **class `BatchFileListWidget(QListWidget)`** (lines 137–243):
  - `__init__(self, parent)` [L140-L147]
  - `dragEnterEvent(self, event)` [L149-L158]
  - `dragMoveEvent(self, event)` [L160-L168]
  - `dragLeaveEvent(self, event)` [L170-L173]
  - `dropEvent(self, event)` [L175-L185]
  - `paintEvent(self, event)` [L187-L243]
- **class `BatchProcessingDialog(QDialog)`** (lines 245–967):
  - `__init__(self, parent)` [L246-L600]
  - `eventFilter(self, watched, event)` [L602-L618]
  - `_load_saved_options(self)` [L620-L684]
  - `save_options_to_settings(self, as_default, *, save_paths)` [L686-L724]
  - `reset_options_to_defaults(self)` [L726-L768]
  - `_on_start_clicked(self)` [L770-L772]
  - `dragEnterEvent(self, event)` [L774-L781]
  - `dragMoveEvent(self, event)` [L783-L790]
  - `dropEvent(self, event)` [L792-L800]
  - `add_paths(self, paths)` [L802-L814]
  - `_update_resolved_paths_preview(self, *_args)` [L816-L850] — *Show a live preview of where projects (.rtvs) and exports/transcripts will be saved.*
  - `add_files(self)` [L852-L865]
  - `choose_output(self)` [L867-L872]
  - `choose_transcripts_output(self)` [L874-L884]
  - `_populate_show_profiles_combo(self)` [L886-L913]
  - `_open_show_profiles_manager(self)` [L915-L935]
  - `_on_show_profile_changed(self)` [L937-L958]
  - `auto_detect_options(self)` [L960-L967] — *Ensure media batch export options remain enabled for supported media queues.*
- **Functions**:
  - `is_supported_batch_media(path)` [L53-L55] — *Return True if *path* has a supported audio/video media extension.*
  - `collect_batch_media_paths(paths, existing_paths)` [L58-L90] — *Expand files/folders into deduplicated media paths and count skipped non-media files.*
  - `resolve_batch_save_paths(output_dir, *, unified_transcripts, transcripts_output, media_file, default_save_dir)` [L93-L134] — *Resolve ``(base_dir, projects_dir, exports_dir)`` consistently for batch processing.*

### `benchmark.py` (248 lines)
*Radio & TV Story Segmenter — Performance & Speed Benchmark Engine.*
- **Public Exports (`__all__`)**: BenchmarkMetric, ProcessingEstimates, get_app_data_dir, get_candidate_sample_audio_paths, find_available_sample_audio, get_sample_audio_target_path, delete_sample_audio_files, download_sample_audio, decode_audio_file_pcm, _get_seed_speech_pcm, generate_benchmark_audio, get_system_hardware_profile, is_translation_plugin_installed, format_duration_estimate, BenchmarkEngine, create_benchmark_dialog, run_cli_benchmark, main
- **Functions**:
  - `run_stream_json_benchmark(duration_mode, use_sample, custom_file)` [L70-L96] — *Run BenchmarkEngine in an isolated subprocess, streaming NDJSON updates to stdout.*
  - `run_cli_benchmark(quick, duration_mode, as_json, use_sample, custom_file)` [L99-L185] — *Run performance benchmarks and print formatted terminal report.*
  - `main(argv)` [L188-L244]

### `benchmark_dialog.py` (804 lines)
*benchmark_dialog.py - PySide6 Graphical Benchmark Dialog & Workers.*
- **Functions**:
  - `create_benchmark_dialog(parent)` [L33-L804] — *Factory creating the native PySide6 Benchmark Dialog.*

### `benchmark_engine.py` (913 lines)
*benchmark_engine.py - Core High-Precision Performance Benchmark Runner.*
- **class `BenchmarkEngine`** (lines 39–913):
  *Executes high-precision performance throughput benchmarks.*
  - `__init__(self, quick, duration_mode, audio_source_mode, custom_audio_path)` [L85-L173]
  - `_get_target_audio_seconds(self)` [L175-L178] — *Returns the target audio window in seconds based on active duration mode.*
  - `_prepare_audio_source(self)` [L180-L220] — *Loads and prepares the configured audio stream (synthetic or real file).*
  - `run_all(self, stop_requested_fn)` [L222-L265]
  - `_compute_composite_score(self)` [L267-L301] — *Computes aggregate RTVS Hardware Performance Score normalized to baseline reference.*
  - `compute_processing_estimates(self, audio_duration_minutes)` [L303-L390] — *Computes realistic estimated execution times for a standard broadcast file.*
  - `_bench_waveform_peak_extraction(self, metric)` [L393-L438]
  - `_bench_audio_stft_and_mel_filterbank(self, metric)` [L441-L488]
  - `_bench_multi_core_speech_segmentation(self, metric)` [L491-L536]
  - `_bench_speaker_diarization_vector_search(self, metric)` [L539-L581]
  - `_bench_project_serialization_and_indexing(self, metric)` [L584-L642]
  - `_bench_transcript_formatting_and_search(self, metric)` [L645-L706]
  - `_bench_multi_format_export_generation_throughput(self, metric)` [L709-L784]
  - `_bench_transformer_self_attention_kernel(self, metric)` [L787-L836]
  - `_bench_ai_background_worker_and_ipc_handshake(self, metric)` [L839-L881]
  - `_bench_model_cache_storage_and_cdn_connectivity(self, metric)` [L884-L913]

### `benchmark_models.py` (465 lines)
*benchmark_models.py - Benchmark Data Models, Audio Generators & Hardware Profiler.*
- **class `BenchmarkMetric`** (lines 386–398):
- **class `ProcessingEstimates`** (lines 402–420):
  *Estimated processing times for a standard 30-minute broadcast file.*
- **Functions**:
  - `get_app_data_dir()` [L46-L58] — *Returns application data directory consistent across platforms.*
  - `get_candidate_sample_audio_paths()` [L61-L80] — *Returns ordered list of file paths where sample audio may reside.*
  - `find_available_sample_audio()` [L83-L91] — *Finds the first existing valid sample audio file on disk.*
  - `get_sample_audio_target_path()` [L94-L106] — *Returns the primary target path for downloading the sample audio file.*
  - `delete_sample_audio_files()` [L109-L132] — *Deletes all sample audio files across candidate locations to free disk space.*
  - `download_sample_audio(progress_callback, cancel_check)` [L135-L195] — *Downloads the benchmark sample audio file with progress notifications.*
  - `decode_audio_file_pcm(file_path, max_duration_seconds)` [L202-L256] — *Decodes media file to 16kHz mono 16-bit PCM using FFmpeg.*
  - `_get_seed_speech_pcm(sample_rate)` [L266-L288] — *Generates a 5-second realistic speech-modulated PCM audio seed in memory.*
  - `generate_benchmark_audio(duration_seconds, sample_rate)` [L291-L310] — *Generates mono 16-bit 16kHz speech-like PCM WAV audio in memory via seed tiling.*
  - `get_system_hardware_profile()` [L317-L378] — *Inspects CPU, RAM, OS, and GPU environment.*
  - `is_translation_plugin_installed()` [L423-L453] — *Checks if the local neural translation plugin/runtime is installed and available.*
  - `format_duration_estimate(seconds)` [L456-L465] — *Formats seconds into a clear human-readable duration.*

### `bootstrap.py` (379 lines)
*Install-safe startup environment configuration for Radio & TV Segmenter.*
- **class `NullWriter`** (lines 18–25):
  *Safe no-op stream object for windowed GUI executables where stdout/stderr are None.*
  - `write(self, *args, **kwargs)` [L20-L21]
  - `flush(self, *args, **kwargs)` [L22-L23]
  - `isatty(self)` [L24-L25]
- **Functions**:
  - `init_null_streams_and_hf_env()` [L28-L39] — *Ensure sys.stdout/sys.stderr are not None and suppress HF/tqdm console noise.*
  - `patch_av_open()` [L42-L58] — *Monkey-patch PyAV's av.open to strip 'metadata_errors' if passed.*
  - `app_data_dir()` [L66-L76]
  - `setup_windows_dll_directories()` [L82-L194] — *Register native DLL directories (PyTorch, CTranslate2, ONNX Runtime, etc.)*
  - `setup_macos_path_environment()` [L197-L229] — *Ensure standard CLI tool paths (Homebrew, MacPorts, ~/.local/bin) are*
  - `configure_ssl_certificates()` [L232-L258] — *Ensure HTTPS certificate verification works seamlessly across macOS, Linux, and Windows.*
  - `configure_runtime_environment()` [L261-L284] — *Prepare writable user data and model-cache locations before imports.*
  - `ensure_sherpa_onnx_runtime()` [L287-L343] — *Make sure the Parakeet runtime is importable before the GUI starts.*
  - `ensure_keyring_runtime()` [L345-L371] — *Ensure keyring (and pywin32-ctypes on Windows) is installed for secure credential storage.*
  - `check_and_install_core()` [L373-L376] — *Backward-compatible startup dependency check.*

### `build_installer.py` (505 lines)
*Build the installable Radio & TV Segmenter application with PyInstaller.*
- **Functions**:
  - `find_tool(name)` [L88-L89]
  - `run(cmd)` [L92-L93]
  - `provision_optional_runtime_tools(app_root)` [L96-L102]
  - `sync_installer_scripts(project_version)` [L105-L106]
  - `compile_windows_installer(project_version)` [L109-L110]
  - `package_plugins(app_root, include_wp, include_yt, include_tr)` [L113-L130] — *Package plugins into standalone .zip release artifacts in dist/plugins/*
  - `main()` [L133-L501]

### `bump_version.py` (520 lines)
*bump_version.py — Automated Version Synchronization Engine*
- **Functions**:
  - `normalize_version(ver)` [L26-L30] — *Normalize version string: strip leading 'v', collapse double dots, trim.*
  - `get_current_version()` [L32-L46] — *Extract active version from core_utils.py or prs_shared.py.*
  - `compute_bump(current_version, bump_type)` [L48-L66] — *Calculate next semantic version (patch, minor, major) preserving any suffix (e.g. -beta, -stable).*
  - `detect_modified_plugins()` [L69-L92] — *Auto-detect plugins with uncommitted changes via git status for Lazy Catch-Up Policy.*
  - `check_all_versions()` [L94-L197] — *Inspect and report the version strings currently set across all files.*
  - `bump_all(new_version, dry_run, plugins)` [L199-L471] — *Execute synchronous version updates across all checklist targets.*
  - `main()` [L473-L517]

### `cache_manager.py` (974 lines)
*Radio & TV Segmenter — Cache management, disk usage scanning, and purging utilities.*
- **class `ClearCacheDialog(QDialog)`** (lines 675–974):
  *Dialog for inspecting disk cache sizes and clearing temporary data.*
  - `__init__(self, parent, language, project_dirs, auto_refresh, include_global_caches, include_settings_dirs)` [L678-L703]
  - `_init_ui(self)` [L705-L795]
  - `_build_scan_dirs(self)` [L797-L801]
  - `_set_busy_state(self, busy, status_text, is_error)` [L803-L816]
  - `_apply_stats(self, stats)` [L818-L841]
  - `_start_worker(self, worker)` [L843-L851]
  - `refresh_stats(self)` [L853-L876]
  - `_on_scan_finished(self, stats, gen)` [L878-L883]
  - `_on_purge_finished(self, files_deleted, bytes_freed, stats, gen)` [L885-L896]
  - `_on_worker_error(self, error_msg, gen)` [L898-L903]
  - `_cleanup_workers(self)` [L905-L915]
  - `accept(self)` [L917-L919]
  - `reject(self)` [L921-L923]
  - `closeEvent(self, event)` [L925-L927]
  - `_on_clear_all(self)` [L929-L933]
  - `_on_clear_selected(self)` [L935-L946]
  - `_do_purge(self, clear_thumbs, clear_waves, clear_audio)` [L948-L974]
- **Functions**:
  - `register_active_thumbnail_dir(path)` [L50-L59] — *Register an active thumbnail directory so cache cleanup routines will never touch it.*
  - `unregister_active_thumbnail_dir(path)` [L62-L71] — *Unregister an active thumbnail directory when the project or session closes.*
  - `get_active_thumbnail_dirs()` [L74-L77] — *Return a copy of currently registered active thumbnail directories.*
  - `cleanup_old_thumbnail_cache(max_age_hours, active_dir, exclude_dirs, blocking, base_dir)` [L81-L211] — *Purge temporary thumbnail directories older than max_age_hours in a background thread.*
  - `_is_temp_audio_workfile(name)` [L222-L227] — *Return True if *name* matches any temporary audio/translation/wp scratch file pattern.*
  - `_is_network_path(path)` [L230-L254] — *Return True if *path* points to a UNC share or mapped network drive.*
  - `_norm_dedup_key(path_str)` [L257-L258]
  - `_resolve_local_search_dirs(raw_dirs, skip_network, cancel_check)` [L261-L293] — *Deduplicate and resolve candidate project directories without touching network shares.*
  - `_walk_cache_tree(root_dir, suffix, recursive, seen, delete, remove_root, cancel_check, skip_dirs)` [L296-L357] — *Iterative os.scandir() walker that counts or deletes matching files, returning (count, bytes).*
  - `collect_settings_project_dirs()` [L360-L382] — *Collect candidate project directories from QSettings on the GUI thread.*
  - `get_cache_disk_usage(project_dirs, include_global_caches, include_settings_dirs, cancel_check, skip_network_dirs)` [L385-L543] — *Scan and compute disk usage for all temporary cache stores across appdata, temp dirs, and project folders.*
  - `purge_caches(clear_thumbnails, clear_waveforms, clear_audio_extracts, project_dirs, include_global_caches, cancel_check, skip_network_dirs)` [L546-L672] — *Purge requested cache stores safely from disk.*

### `cache_workers.py` (146 lines)
*Radio & TV Segmenter — Background QThread workers for ClearCacheDialog.*
- **class `CacheScanWorker(QThread)`** (lines 61–93):
  *Background worker that scans temporary cache disk usage.*
  - `__init__(self, project_dirs, include_global_caches, include_settings_dirs, parent)` [L67-L77]
  - `run(self)` [L79-L93]
- **class `CachePurgeWorker(QThread)`** (lines 96–146):
  *Background worker that purges selected caches and rescans remaining disk usage.*
  - `__init__(self, clear_thumbnails, clear_waveforms, clear_audio_extracts, purge_project_dirs, scan_project_dirs, include_global_caches, include_settings_dirs, parent)` [L102-L120]
  - `run(self)` [L122-L146]
- **Functions**:
  - `detach_cache_worker(worker, wait_ms)` [L15-L58] — *Safely interrupt, disconnect, and wait/detach an active cache worker thread.*

### `comment_widgets.py` (368 lines)
*comment_widgets.py - Range-Anchored Comments Panel & Comment Editor Widgets*
- **class `CommentEditorDialog(QDialog)`** (lines 35–97):
  *Multi-line document-style comment editor supporting spaces, line breaks, and paragraph breaks.*
  - `__init__(self, parent, comment_text, title, prompt)` [L37-L75]
  - `keyPressEvent(self, event)` [L77-L82]
  - `_on_delete(self)` [L84-L86]
  - `get_comment_text(self)` [L88-L91]
  - `get_note_text(self)` [L93-L94]
  - `is_deleted(self)` [L96-L97]
- **class `CommentCardWidget(QFrame)`** (lines 104–221):
  *Card representing a single range-anchored comment in the Comments side panel.*
  - `__init__(self, seg_idx, start_time, end_time, comment_text, quote_text, parent)` [L110-L159]
  - `set_selected(self, is_selected, theme)` [L161-L213] — *Apply distinct active/selected visual indication to card.*
  - `mousePressEvent(self, event)` [L215-L221]
- **class `CommentsPanel(QWidget)`** (lines 224–368):
  *Collapsible docked Comments Sidebar / Pane sitting beside the transcript view.*
  - `__init__(self, parent)` [L232-L285]
  - `_on_add_clicked(self)` [L287-L298]
  - `_on_close_clicked(self)` [L300-L308]
  - `set_comments(self, segments)` [L310-L352] — *Populate the comment cards from transcript segments.*
  - `highlight_segment(self, target_seg_idx)` [L354-L368] — *Visually flash/highlight a specific comment card.*

### `core_utils.py` (817 lines)
*Radio & TV Segmenter — Core filesystem, path, timing, and hash utilities.*
- **class `StoryVocabulary(NamedTuple)`** (lines 739–752):
- **Functions**:
  - `safe_process_events()` [L38-L47] — *Safely process pending Qt GUI events only when called from the main GUI thread.*
  - `get_active_theme_mode(default)` [L50-L84] — *Retrieve active theme mode ('light', 'dark', or 'high_contrast') with universal multi-scope resolution.*
  - `_apply_dwm_titlebar_hwnd(hwnd, theme_mode)` [L87-L140] — *Low-level Windows DWM call applying caption and text colors to a window HWND.*
  - `apply_window_titlebar_theme(widget, theme_mode)` [L143-L183] — *Configures Windows DWM title bar caption colors matching active theme mode.*
  - `_deferred_titlebar_theme(widget, theme_mode)` [L186-L200] — *Deferred callback ensuring DWM attributes persist after Qt window frame initialization.*
  - `make_dialog_maximizable(dialog, *, auto_fit)` [L203-L213] — *Enforce standard OS window maximize controls, title-bar theme, and first-show auto-fit.*
  - `fit_dialog_to_contents(dialog, **kwargs)` [L216-L219] — *Expand a dialog on first show to fit sizeHint() within monitor bounds.*
  - `install_dialog_autofit(dialog, **kwargs)` [L222-L225] — *Attach the idempotent first-show auto-fit event filter to a dialog.*
  - `install_global_dialog_autofit(app, **kwargs)` [L228-L231] — *Install the idempotent application-wide first-show QDialog auto-fit safeguard.*
  - `wrap_widget_in_scroll_area(content, parent, **kwargs)` [L234-L237] — *Wrap a tall dialog section/page in a borderless resizable QScrollArea.*
  - `extract_dropped_file_paths(mime_data)` [L240-L291] — *Robustly extracts local filesystem paths from QMimeData supporting URLs, URIs, and raw text.*
  - `_ensure_runtime_bin_on_path()` [L294-L313] — *Ensure bundled runtime/bin (ffmpeg/ffprobe) is on PATH in frozen builds.*
  - `compute_file_sha256(file_path, chunk_size)` [L319-L325] — *Compute the SHA-256 hexadecimal digest of a file.*
  - `verify_file_sha256(file_path, expected_sha256)` [L328-L336] — *Verify that a file matches the expected SHA-256 checksum (case-insensitive).*
  - `safe_extract_zip(zip_source, dest_dir)` [L339-L357] — *Safely extracts a ZIP archive to a destination directory, guarding against path traversal (Zip Slip).*
  - `safe_extract_tar(tar_source, dest_dir)` [L360-L392] — *Safely extracts a TAR archive to a destination directory, guarding against path traversal.*
  - `safe_replace(src, dest)` [L395-L433] — *Safely and atomically replace dest with src, handling file locks, permissions,*
  - `get_github_repo()` [L436-L453] — *Return the configured GitHub repository owner/repo string.*
  - `get_update_channel()` [L456-L471] — *Return the configured software update release channel: 'stable' or 'beta'.*
  - `get_app_data_dir()` [L474-L489] — *Return the per-user writable application-data directory.*
  - `get_models_storage_dir()` [L492-L510] — *Return the directory configured for storing downloaded models.*
  - `set_models_storage_dir(new_path)` [L513-L534] — *Set and persist a custom models storage directory.*
  - `get_bundled_runtime_dir()` [L537-L549] — *Locate the installed/bundled runtime resource directory.*
  - `find_bundled_executable(name)` [L552-L574] — *Find a bundled executable first, then fall back to PATH and common macOS locations.*
  - `ffmpeg_path()` [L577-L578]
  - `ffprobe_path()` [L581-L582]
  - `format_byte_size(num_bytes)` [L585-L608] — *Format byte quantities into human-readable strings.*
  - `format_time(seconds, include_millis)` [L611-L628]
  - `format_clock_duration(seconds, include_millis)` [L631-L654] — *Format duration in seconds as clock time string (e.g. '02:30' or '02:30.5').*
  - `parse_time(value)` [L657-L673]
  - `safe_filename(text)` [L676-L692]
  - `calculate_fade_curve_factor(u, fcurve)` [L702-L713] — *Calculate normalized fade-in multiplier (0.0 to 1.0) given progress `u` in [0, 1].*
  - `calculate_fade_out_factor(u, fcurve)` [L716-L736] — *Calculate normalized fade-out multiplier (1.0 to 0.0) given progress `u` from 0.0 (fade start) to 1.0 (silence).*
  - `get_story_vocabulary(win_or_settings, language)` [L755-L816] — *Resolve active UI vocabulary nouns and action labels for timeline segments.*

### `diagnostic_batch_tests.py` (19 lines)
*Diagnostic batch and editing workflow test bench facade.*
- **Public Exports (`__all__`)**: DiagnosticBatchTestsMixin, DiagnosticBatchExportTestsMixin, DiagnosticEditingWorkflowTestsMixin
- **class `DiagnosticBatchTestsMixin(DiagnosticBatchExportTestsMixin, DiagnosticEditingWorkflowTestsMixin)`** (lines 8–12):
  *Backward-compatible facade for batch and editing workflow diagnostic tests.*

### `diagnostic_cloud_and_system_tests.py` (22 lines)
*Diagnostic cloud, voice, and system runtime test bench facade.*
- **Public Exports (`__all__`)**: DiagnosticCloudAndSystemTestsMixin, DiagnosticCloudStorageTestsMixin, DiagnosticVoiceAndMediaTestsMixin, DiagnosticSystemRuntimeTestsMixin
- **class `DiagnosticCloudAndSystemTestsMixin(DiagnosticCloudStorageTestsMixin, DiagnosticVoiceAndMediaTestsMixin, DiagnosticSystemRuntimeTestsMixin)`** (lines 9–14):
  *Backward-compatible facade for cloud, voice, and system runtime diagnostic tests.*

### `diagnostic_core_tests.py` (980 lines)
*Diagnostic test bench suite component.*
- **class `DiagnosticCoreTestsMixin`** (lines 26–979):
  - `_test_time_parsing_and_formatting(self, item)` [L27-L65]
  - `_test_project_serialization_round_trip(self, item)` [L67-L138]
  - `_test_waveform_peak_cache_generator(self, item)` [L140-L165]
  - `_test_process_lifecycle_and_subprocess_lock(self, item)` [L167-L173]
  - `_test_subrip_srt_timestamp_formatting(self, item)` [L175-L185]
  - `_test_webvtt_vtt_formatting(self, item)` [L187-L195]
  - `_test_red_book_cue_sheet_generation(self, item)` [L197-L213]
  - `_test_youtube_chapter_markers(self, item)` [L215-L231]
  - `_test_cockos_reaper_project_rpp_generator(self, item)` [L233-L315]
  - `_test_magix_samplitude_edl_v1_5_export(self, item)` [L317-L346]
  - `_test_pytorch_and_torch_native_extensions(self, item)` [L348-L357]
  - `_test_ctranslate2_acceleration_engine(self, item)` [L359-L368]
  - `_test_sherpa_onnx_and_onnx_runtime_engine(self, item)` [L370-L379]
  - `_test_directml_and_gpu_device_enumeration(self, item)` [L381-L405]
  - `_test_hugging_face_and_cdn_connectivity(self, item)` [L407-L424]
  - `_test_model_directory_storage_and_permissions(self, item)` [L426-L436]
  - `_test_safe_archive_extraction_sandbox(self, item)` [L438-L458]
  - `_test_story_boundary_detection_pipeline(self, item)` [L460-L491]
  - `_test_music_vs_voice_mode_filtering(self, item)` [L493-L505]
  - `_test_silero_neural_vad_initialization(self, item)` [L507-L515]
  - `_test_wespeaker_diarization_architecture(self, item)` [L517-L575]
  - `_test_translation_plugin_architecture_invariants(self, item)` [L577-L589]
  - `_test_speaker_reassignment_contiguous_turn_logic(self, item)` [L591-L643]
  - `_test_daw_timeline_interchange_and_gap_handling(self, item)` [L645-L761]
  - `_test_quick_sample_audio_preview_and_speaker_manager_dialog_invariants(self, item)` [L763-L979]

### `diagnostic_dialog.py` (535 lines)
*PySide6 Graphical Test Bench Dialog for Radio & TV Story Segmenter.*
- **Functions**:
  - `_code_has_gui_markers(code_obj)` [L70-L91] — *Fallback GUI-marker detector using compiled bytecode when source files are absent (frozen builds).*
  - `run_stream_json_diagnostics(include_dev_tests)` [L97-L129] — *Execute DiagnosticEngine inside an isolated headless child process, streaming NDJSON updates.*
  - `create_diagnostic_dialog(parent, include_dev_tests)` [L135-L535] — *Builds the Diagnostic Test Bench Qt Dialog.*

### `diagnostic_editor_tests.py` (19 lines)
*Diagnostic editor and find-replace test bench facade.*
- **Public Exports (`__all__`)**: DiagnosticEditorTestsMixin, DiagnosticEditorGuidesAndDawTestsMixin, DiagnosticEditorStoryUiTestsMixin
- **class `DiagnosticEditorTestsMixin(DiagnosticEditorGuidesAndDawTestsMixin, DiagnosticEditorStoryUiTestsMixin)`** (lines 8–12):
  *Backward-compatible facade for editor, guides, and REAPER DAW diagnostic tests.*

### `diagnostic_export_tests.py` (25 lines)
*Diagnostic export test bench facade aggregating modular test mixins.*
- **Public Exports (`__all__`)**: DiagnosticExportTestsMixin, DiagnosticExportWordPressCoreMixin, DiagnosticExportWordPressUploadMixin, DiagnosticExportWordPressMediaMixin, DiagnosticExportPipelineMixin
- **class `DiagnosticExportTestsMixin(DiagnosticExportWordPressCoreMixin, DiagnosticExportWordPressUploadMixin, DiagnosticExportWordPressMediaMixin, DiagnosticExportPipelineMixin)`** (lines 10–16):
  *Backward-compatible facade for export & WordPress diagnostic tests.*

### `diagnostic_helpers.py` (155 lines)
*Helper fixtures, module resolvers, and DiagnosticItem for test runner.*
- **Public Exports (`__all__`)**: PROJECT_ROOT, generate_synthetic_wav, DiagnosticItem, _resolve_export_subtitles_module, _resolve_export_daw_module
- **class `DiagnosticItem`** (lines 70–93):
  *Represents the execution outcome of an individual test or diagnostic probe.*
  - `__init__(self, name, category, description, dev_only)` [L73-L81]
  - `to_dict(self)` [L83-L93]
- **Functions**:
  - `generate_synthetic_wav(duration_seconds, sample_rate, frequencies, output_path)` [L21-L66] — *Generates a multi-frequency synthetic 16kHz mono WAV file in memory or on disk.*
  - `_resolve_export_subtitles_module()` [L98-L120] — *Resolves export.subtitles whether running from source, package, or frozen binary.*
  - `_resolve_export_daw_module()` [L123-L145] — *Resolves export.daw whether running from source, package, or frozen binary.*

### `diagnostic_loudness_tests.py` (411 lines)
*Radio & TV Story Segmenter — Diagnostic Loudness Normalization & Auto-Boost Test Suite.*
- **class `DiagnosticLoudnessTestsMixin`** (lines 16–410):
  *Diagnostic tests for Smart Hybrid Audio Loudness Probing & Normalization.*
  - `_test_smart_hybrid_audio_loudness_probing(self, item)` [L19-L102] — *Validates fast multi-window EBU R128 loudness & peak probing across synthetic test media.*
  - `_test_two_tier_hybrid_audio_loudness_normalization(self, item)` [L104-L199] — *Validates conditional bypass, Tier 1 linear gain + limiter, Tier 2 leveler, and integration.*
  - `_test_audio_loudness_preferences_and_manual_normalization_dialog(self, item)` [L201-L410] — *Validates Preferences persistence and manual normalization dialog telemetry.*

### `diagnostic_selector.py` (202 lines)
*Smart Diagnostic Test Selector for Radio & TV Story Segmenter.*
- **Functions**:
  - `get_modified_files(root_dir)` [L29-L56] — *Return relative paths of modified or uncommitted files via git status.*
  - `has_git_changes(root_dir)` [L59-L61] — *Return True if there are modified or uncommitted python or plugin files in git.*
  - `detect_changed_tokens(root_dir)` [L64-L141] — *Return a set of lowercase module stems and plugin names from the most recently edited files.*
  - `select_diagnostic_items(engine, items, filter_expr, changed_only)` [L144-L202] — *Filter diagnostic items by explicit `--filter` keywords and/or `--changed` git diff analysis.*

### `diagnostic_speaker_cleanup_tests.py` (1049 lines)
*Diagnostic tests for Phase 2 features: minimum story length, guest-name cleanup, and Station Voices.*
- **class `DiagnosticSpeakerCleanupTestsMixin`** (lines 13–1049):
  *Mixin for Phase 2 regression diagnostics (story length, name cleanup, Station Voices).*
  - `_ensure_qt_app(self)` [L16-L21]
  - `_test_minimum_story_length_filtering_and_preferences(self, item)` [L23-L124]
  - `_test_guest_name_proper_noun_cleanup_and_preserve_case(self, item)` [L126-L258]
  - `_test_station_voice_checkbox_and_threshold_normalization(self, item)` [L260-L397]
  - `_test_offline_spellcheck_and_metadata_terminology_alignment(self, item)` [L399-L643]
  - `_test_menu_bar_deduplication_and_escaping_integrity(self, item)` [L645-L923] — *Validates main menu bar deduplication, Qt && escaping, checkable theme menu state, and shortcut metadata.*
  - `_test_abbreviation_sentence_boundaries_and_parakeet_rescue(self, item)` [L925-L1049] — *Validates EN/ES title abbreviations, Parakeet chunk grouping & uncovered-speech tail rescue, diarization gap fallback, and WordPress paragraphing.*

### `diagnostic_wordpress_tests.py` (109 lines)
*Diagnostic tests for WordPress PublishPress Author mapping and update semantics.*
- **class `DiagnosticWordPressTestsMixin`** (lines 7–109):
  *Mixin for WordPress & PublishPress Author mapping regression diagnostics.*
  - `_test_wordpress_publishpress_author_mapping_and_update_semantics(self, item)` [L10-L109]

### `diagnostics/__init__.py` (28 lines)
*Modular diagnostic test mixin components for the RTVS Test Runner.*
- **Public Exports (`__all__`)**: DiagnosticExportWordPressCoreMixin, DiagnosticExportWordPressUploadMixin, DiagnosticExportWordPressMediaMixin, DiagnosticExportPipelineMixin, DiagnosticCloudStorageTestsMixin, DiagnosticVoiceAndMediaTestsMixin, DiagnosticSystemRuntimeTestsMixin, DiagnosticBatchExportTestsMixin, DiagnosticEditingWorkflowTestsMixin, DiagnosticEditorGuidesAndDawTestsMixin, DiagnosticEditorStoryUiTestsMixin

### `diagnostics/assembly_model_clipboard_tests.py` (1536 lines)
*Diagnostic tests for Milestone 4.1: Story Builder Model, Clipboard & .rtvs Serialization.*
- **class `_MockMimeData`** (lines 10–31):
  - `__init__(self)` [L11-L13]
  - `setText(self, text)` [L15-L16]
  - `text(self)` [L18-L19]
  - `hasText(self)` [L21-L22]
  - `setData(self, mime_type, data)` [L24-L25]
  - `hasFormat(self, mime_type)` [L27-L28]
  - `data(self, mime_type)` [L30-L31]
- **class `_MockClipboard`** (lines 34–42):
  - `__init__(self)` [L35-L36]
  - `setMimeData(self, mime)` [L38-L39]
  - `mimeData(self)` [L41-L42]
- **class `_StubStatusBar`** (lines 45–50):
  - `__init__(self)` [L46-L47]
  - `showMessage(self, msg, *_args)` [L49-L50]
- **class `DiagnosticAssemblyModelClipboardTestsMixin`** (lines 53–1536):
  *Validates Milestone 4.1 headless model, clipboard, and .rtvs serialization.*
  - `_test_story_builder_model_dual_format_clipboard_and_rtvs_serialization(self, item)` [L56-L1536]

### `diagnostics/audit_coverage_tests.py` (3829 lines)
*Headless diagnostic coverage tests for static wiring audits, preferences reset, benchmark engine, and workers.*
- **class `_InMemorySettingsStore`** (lines 12–38):
  *Minimal QSettings-compatible in-memory store for headless Preferences reset verification.*
  - `__init__(self, initial)` [L15-L16]
  - `value(self, key, default, type)` [L18-L29]
  - `setValue(self, key, val)` [L31-L32]
  - `contains(self, key)` [L34-L35]
  - `remove(self, key)` [L37-L38]
- **class `DiagnosticAuditCoverageTestsMixin`** (lines 41–3826):
  *Headless audit tests covering static wiring guards, Preferences Reset, Benchmark Engine, and Worker contracts.*
  - `_test_preferences_reset_and_static_wiring_contracts(self, item)` [L44-L408] — *Verify Tier 1 QSettings/worker static audits and PreferencesResetMixin scoped category resets.*
  - `_test_ai_benchmark_engine_and_hardware_estimation_models(self, item)` [L410-L456] — *Verify BenchmarkEngine pure-Python metrics, composite scoring, and hardware estimation models.*
  - `_test_worker_constructors_and_dialog_launcher_contracts(self, item)` [L458-L539] — *Verify previously-untested QThread worker constructors and dialog launcher module imports cleanly.*
  - `_verify_wave1_p0_hotfix_regressions(self)` [L541-L3826] — *Regression suite verifying all 11 Wave 1 P0 hotfixes (v3.12.58-beta).*

### `diagnostics/batch_export_tests.py` (559 lines)
*Batch processing, drag-and-drop ingestion, PDF, and DAW export structure tests.*
- **class `DiagnosticBatchExportTestsMixin`** (lines 15–559):
  - `_test_batch_unified_transcripts_directory_export(self, item)` [L16-L217]
  - `_test_batch_drag_and_drop_ingestion_and_event_handling(self, item)` [L219-L390]
  - `_test_unified_export_destinations_and_youtube_auth_integrity(self, item)` [L392-L459]
  - `_test_pdf_transcript_export_and_bold_speaker_labels(self, item)` [L461-L516]
  - `_test_exporter_structure_invariant_tests(self, item)` [L518-L559]

### `diagnostics/cloud_storage_tests.py` (736 lines)
*Plugin interface, project persistence, cache management, YouTube & backup diagnostic tests.*
- **class `DiagnosticCloudStorageTestsMixin`** (lines 15–736):
  - `_test_plugin_interface_sandbox_testing(self, item)` [L16-L235]
  - `_test_project_file_integrity_and_portable_path_resolution(self, item)` [L237-L341]
  - `_test_temporary_cache_management_and_storage_inspection(self, item)` [L343-L546] — *Validates cache usage stats calculation, preview categorization, and cache purging.*
  - `_test_youtube_data_api_and_direct_video_upload_engine(self, item)` [L548-L623] — *Validates YouTube Zero-Auth manual export packaging (MP4, thumbnail, SRT, metadata .txt with chapters & speakers).*
  - `_test_comprehensive_local_and_cloud_backup_and_restore_engine(self, item)` [L625-L736] — *Validates state serialization, SHA-256 verification, local backup roundtrip, and cloud payload integrity.*

### `diagnostics/desktop_runtime_tests.py` (443 lines)
*Desktop-runtime diagnostic tests requiring real PySide6, QThread, and FFmpeg.*
- **class `DiagnosticDesktopRuntimeTestsMixin`** (lines 70–443):
  *Desktop-runtime tests for real FFmpeg frame capture, QThread workers, dialogs, and playback sync.*
  - `_test_real_ffmpeg_video_frame_capture_8bit_and_10bit(self, item)` [L73-L160] — *Exercise real FFmpeg 8-bit and 10-bit video frame capture directly and via Qt workers.*
  - `_test_real_qthread_worker_lifecycle_and_signals(self, item)` [L162-L303] — *Exercise real QThread worker lifecycles and signal delivery offline.*
  - `_test_real_pyside6_dialogs_and_playback_sync_smoke(self, item)` [L305-L443] — *Smoke-test real PySide6 dialogs and live Transcript <-> Timeline playback sync mixins.*
- **Functions**:
  - `_require_desktop_runtime(*, need_ffmpeg)` [L21-L46] — *Ensure real PySide6 (and optionally FFmpeg) are available, or raise DesktopRuntimeRequired.*
  - `_run_ffmpeg_quiet(cmd, timeout)` [L49-L60] — *Invoke FFmpeg silently without console window flashes on Windows.*
  - `_assert_valid_jpeg(path, label)` [L63-L67]

### `diagnostics/editing_workflow_tests.py` (590 lines)
*Fades, translation routing, speaker dialog flow, story bounds, sync, and split/join tests.*
- **class `DiagnosticEditingWorkflowTestsMixin`** (lines 10–590):
  - `_test_fade_curve_tables_and_auditioning_state(self, item)` [L11-L92]
  - `_test_translation_routing_and_key_priority_unit_test(self, item)` [L94-L207]
  - `_test_symmetrical_translation_editing_state_test(self, item)` [L209-L290]
  - `_test_interactive_change_speaker_dialogue_flow_test(self, item)` [L292-L357]
  - `_test_story_boundary_validation_and_overlap_test(self, item)` [L359-L436]
  - `_test_audio_subtitle_sync_drift_test(self, item)` [L438-L481]
  - `_test_interactive_transcript_editing_and_split_join_unit_tests(self, item)` [L483-L590]

### `diagnostics/editor_guides_and_daw_tests.py` (901 lines)
*Find-replace, user guides viewer, and REAPER DAW companion diagnostic tests.*
- **class `DiagnosticEditorGuidesAndDawTestsMixin`** (lines 13–901):
  - `_test_find_and_replace_project_synchronization_and_undo(self, item)` [L14-L208] — *Validates that Find & Replace updates segments, word timings, speaker aliases,*
  - `_test_in_app_user_guides_and_documentation_viewer(self, item)` [L210-L301] — *Validates in-app user guide resolution, fallback to embedded content, and bundling invariants.*
  - `_test_bilingual_en_es_user_guides_and_ui_localization(self, item)` [L303-L421] — *Validates EN/ES user guide parity, image links, embedded fallbacks, reader switching,*
  - `_test_reaper_daw_companion_and_universal_clipboard_pipeline(self, item)` [L423-L901] — *Validates REAPER DAW clip cue JSON schema, sidecar emission, Lua script syntax,*

### `diagnostics/editor_story_ui_tests.py` (909 lines)
*Story transcript highlighting, smart copy, duration & header diagnostic tests.*
- **class `DiagnosticEditorStoryUiTestsMixin`** (lines 10–909):
  - `_test_story_transcript_highlighting_and_smart_copy(self, item)` [L11-L701] — *Validates story selection synchronization with transcript highlight overlay and smart clipboard copying.*
  - `_test_story_duration_visibility_and_header_aggregation(self, item)` [L703-L909] — *Validates story clock duration formatting, 2-line sidebar item format, and multi-selection header aggregation.*

### `diagnostics/export_pipeline.py` (931 lines)
*Multi-format export pipeline, scope slicing, and audio cancellation tests.*
- **class `DiagnosticExportPipelineMixin`** (lines 13–931):
  - `_test_multi_format_line_break_and_paragraph_parity(self, item)` [L14-L119]
  - `_test_export_scope_delta_and_gap_integrity_audit(self, item)` [L121-L172]
  - `_test_export_destination_interface_contract_verification(self, item)` [L174-L210]
  - `_test_multi_story_media_payload_disambiguation_test(self, item)` [L212-L249]
  - `_test_multi_scope_story_and_full_episode_export_pipeline(self, item)` [L251-L332]
  - `_test_audio_export_non_blocking_and_cancellation_pipeline(self, item)` [L334-L601]
  - `_test_modal_dialog_maximizable_import_integrity(self, item)` [L603-L643]
  - `_test_export_accuracy_id3_utf_16_and_packaging_hygiene(self, item)` [L645-L931]

### `diagnostics/export_wordpress_core.py` (854 lines)
*WordPress export scope, content formatting, and YouTube embed diagnostic tests.*
- **class `DiagnosticExportWordPressCoreMixin`** (lines 9–854):
  - `_test_wordpress_export_scope_post_builder(self, item)` [L10-L302]
  - `_test_wordpress_export_content_and_transcript_formatter(self, item)` [L304-L514]
  - `_test_wordpress_youtube_video_embed(self, item)` [L516-L854] — *Verify YouTube URL parsing, iframe block generation, video project defaults, and Gutenberg placement.*

### `diagnostics/export_wordpress_media.py` (896 lines)
*WordPress featured image metadata and Castos podcast diagnostic tests.*
- **class `DiagnosticExportWordPressMediaMixin`** (lines 10–896):
  - `_test_wordpress_featured_image_caption_and_alt_text(self, item)` [L11-L408] — *Verify Featured Image caption & alt_text across WordPressClient, post builder, tab UI, and PublishWorker.*
  - `_test_wordpress_castos_podcast_integration(self, item)` [L410-L896]

### `diagnostics/export_wordpress_upload.py` (685 lines)
*WordPress multi-story upload, Gutenberg hygiene, and audio toggle diagnostic tests.*
- **class `DiagnosticExportWordPressUploadMixin`** (lines 11–685):
  - `_test_wordpress_multi_story_upload_and_ui_pluralization(self, item)` [L12-L313]
  - `_test_gutenberg_html_structural_hygiene_audit(self, item)` [L315-L351]
  - `_test_wordpress_audio_inclusion_toggle_and_error_resilience(self, item)` [L353-L685]

### `diagnostics/reaper_sync_tests.py` (607 lines)
*diagnostics/reaper_sync_tests.py — Scoped REAPER Editorial Round-Trip Sync Tests.*
- **class `DiagnosticReaperSyncTestsMixin`** (lines 11–607):
  *Tests for Story Builder <-> REAPER scoped dialogue-only round-trip sync.*
  - `_test_reaper_scoped_editorial_round_trip_sync(self, item)` [L14-L607]

### `diagnostics/show_profiles_tests.py` (791 lines)
*Diagnostic unit tests for Unified Show Profiles (Milestone 3.1).*
- **class `_DictSettingsStore`** (lines 13–44):
  *In-memory QSettings stand-in for headless Show Profile tests.*
  - `__init__(self, initial)` [L16-L17]
  - `value(self, key, default)` [L19-L20]
  - `setValue(self, key, value)` [L22-L23]
  - `contains(self, key)` [L25-L26]
  - `allKeys(self)` [L28-L32]
  - `remove(self, key)` [L34-L35]
  - `beginGroup(self, prefix)` [L37-L38]
  - `endGroup(self)` [L40-L41]
  - `sync(self)` [L43-L44]
- **class `DiagnosticShowProfilesTestsMixin`** (lines 47–791):
  *Tests headless CRUD, sparse/rotating-host invariants, WordPress resolution, and decoupling.*
  - `_test_unified_show_profiles_and_sparse_defaults(self, item)` [L50-L791]

### `diagnostics/story_builder_ergonomics_tests.py` (327 lines)
*diagnostics/story_builder_ergonomics_tests.py — Headless Milestone 4.10 Tests.*
- **class `_MemSettings`** (lines 15–26):
  - `__init__(self)` [L16-L17]
  - `value(self, key, default)` [L19-L20]
  - `setValue(self, key, val)` [L22-L23]
  - `sync(self)` [L25-L26]
- **class `DiagnosticStoryBuilderErgonomicsTestsMixin`** (lines 29–326):
  *Headless diagnostics for Story Builder Milestone 4.10 Script Editor Ergonomics.*
  - `_test_story_builder_script_editor_ergonomics(self, item)` [L32-L326]

### `diagnostics/system_runtime_tests.py` (609 lines)
*System runtime, updater, theme, packaging, roadmap, and modularity diagnostic tests.*
- **class `DiagnosticSystemRuntimeTestsMixin`** (lines 14–609):
  - `_test_windows_detached_update_helper_architecture(self, item)` [L15-L262] — *Validates update helper architecture: helper script generation, exit polling, and logging.*
  - `_test_multiprocessing_freeze_support_and_spawn_intercept(self, item)` [L264-L285] — *Validates that frozen process spawn intercepts -c invocations from resource_tracker and multiprocessing.*
  - `_resolve_worker_cmd(self)` [L287-L301] — *Resolves the executable and arguments to launch the AI background worker.*
  - `_test_ai_worker_subprocess_execution_and_ipc_handshake(self, item)` [L303-L369] — *Spawns the AI worker binary in an isolated subprocess, verifying IPC hello handshake and self-test.*
  - `_test_frozen_subprocess_multiprocessing_spawn_protocol(self, item)` [L371-L409] — *Spawns the AI worker executable with Python -c to verify multiprocessing resource tracker interception.*
  - `_test_option_c_muted_silver_fog_light_theme_and_dark_mode_clipboard_formatting(self, item)` [L411-L464] — *Validates Option C muted low-contrast silver/fog palette and dark-mode clipboard rich styling.*
  - `_test_windows_ci_build_and_packaging_optimization_invariants(self, item)` [L466-L498] — *Validates Inno Setup compression parameters, Stage 3 PyInstaller optimizations, and CI settings.*
  - `_test_roadmap_n_1_sliding_window_and_status_integrity(self, item)` [L500-L519] — *Validates roadmap.txt N-1 sliding window retention, status indicator syntax, and version sync.*
  - `_test_source_file_modularity_and_1000_line_budget_invariant(self, item)` [L521-L609] — *Validates that recently decomposed modules adhere to the 1,000-line modular budget,*

### `diagnostics/voice_and_media_tests.py` (708 lines)
*Voice profile matching, waveform peak cache, and playback rate diagnostic tests.*
- **class `DiagnosticVoiceAndMediaTestsMixin`** (lines 13–708):
  - `_test_acoustic_voice_profile_matcher(self, item)` [L14-L273]
  - `_test_station_voice_profiles_store_and_matching_engine(self, item)` [L275-L388] — *Validates StationVoiceProfileStore persistence, vector normalization, profile addition, matching logic, and JSON export/import.*
  - `_test_multi_tier_mipmapped_waveform_peak_cache_serialization(self, item)` [L390-L425] — *Validates Version 2 .peaks binary cache read/write with 4x/16x/64x LOD pyramid levels and transparent Version 1 upgrade.*
  - `_test_speed_listening_proofreading_rate_and_context_controls(self, item)` [L427-L438] — *Validates playback speed rates (0.75x to 2.0x), WSOLA pitch preservation parameters, and proofreading pre-roll configuration.*
  - `_test_diarization_zero_padding_vad_trimming_and_speaker_labels(self, item)` [L440-L708] — *Validates exact-length zero-padding-free WeSpeaker batching, <1.0s tail right-alignment,*

### `diagnostics/youtube_import_cache_tests.py` (383 lines)
*Diagnostic tests for YouTube Episode Import, yt-dlp runner, Managed Remote Media Cache, and Shortcut/Guide sync.*
- **Public Exports (`__all__`)**: DiagnosticYouTubeImportCacheTestsMixin
- **class `DiagnosticYouTubeImportCacheTestsMixin`** (lines 10–380):
  *Automated verification mixin for YouTube import & Managed Remote Media Cache.*
  - `_test_youtube_episode_import_and_yt_dlp_provisioning(self, item)` [L13-L247]
  - `_test_managed_remote_media_cache_and_menu_shortcut_sync(self, item)` [L249-L380]

### `dialogs.py` (440 lines)
*Radio & TV Story Segmenter — Audio Loudness Normalization & Telemetry Dialog.*
- **Public Exports (`__all__`)**: AudioLoudnessNormalizationDialog
- **class `AudioLoudnessNormalizationDialog(QDialog)`** (lines 44–440):
  *Dedicated modal dialog for inspecting media loudness metrics and manually normalizing.*
  - `__init__(self, parent, auto_probe)` [L47-L59]
  - `_stop_probe_worker(self)` [L61-L83]
  - `closeEvent(self, event)` [L85-L87]
  - `reject(self)` [L89-L91]
  - `accept(self)` [L93-L95]
  - `_build_ui(self)` [L97-L191]
  - `_load_current_data(self)` [L193-L244]
  - `_on_standard_changed(self, index)` [L246-L251]
  - `reanalyze(self)` [L253-L277]
  - `_on_probe_finished(self, report)` [L279-L284]
  - `_on_probe_error(self, err_msg)` [L286-L290]
  - `_display_report(self, report)` [L292-L318]
  - `_update_gain_preview(self)` [L320-L341]
  - `apply_normalization(self)` [L343-L416]
  - `reset_to_original(self)` [L418-L440]

### `diarization_processing.py` (951 lines)
*Speaker diarization process management for Radio & TV Story Segmenter.*
- **class `DiarizationProcessingMixin`** (lines 24–951):
  - `on_diarization_process_error(self, error)` [L25-L85] — *Handles QProcess execution errors for the diarization process.*
  - `start_diarization(self)` [L87-L106]
  - `_start_diarization_body(self)` [L108-L333]
  - `on_diarization_output(self, force_flush)` [L335-L446]
  - `on_diarization_stderr(self)` [L448-L467] — *Route the worker's stderr straight to the log, separate from the*
  - `on_diarization_process_finished(self, exit_code, exit_status)` [L469-L498]
  - `cleanup_diarization_process(self)` [L500-L536]
  - `diarization_progress(self, message, percent)` [L538-L539]
  - `diarization_finished(self, result)` [L541-L580]
  - `_apply_diarization_result(self, result)` [L582-L815]
  - `diarization_error(self, message)` [L817-L871]
  - `_diar_segments_cache_key(self)` [L874-L878]
  - `_ensure_diar_speaker_index(self)` [L880-L910]
  - `speaker_at_time(self, start, end)` [L912-L945]
  - `get_effective_speaker_name(self, seg_idx, segment)` [L947-L951]

### `embedded_guides.py` (38 lines)
*Auto-generated offline fallback user guides synchronized from docs/guides/*.md and docs/guides/es/*.md.*
- **Functions**:
  - `get_embedded_guide(guide_id, lang)` [L26-L34] — *Return embedded Markdown fallback for a guide in English or Spanish (falls back to English).*
  - `get_all_embedded_guide_ids()` [L37-L38]

### `export/__init__.py` (67 lines)
*Export package for Radio & TV Story Segmenter.*
- **Public Exports (`__all__`)**: UnifiedExportDialog, TranscriptPdfWriter, format_srt_timestamp, format_vtt_timestamp, format_cue_timestamp, format_youtube_timestamp, format_edl_timestamp, generate_srt_content, generate_vtt_content, generate_cue_content, generate_youtube_chapters, build_timeline_clips, generate_reaper_project, generate_samplitude_edl, generate_fcp7_xml, generate_audition_xml, generate_fcpxml, generate_aaf_interchange, generate_hindenburg_session, generate_audacity_labels, generate_cue_sheet, generate_daw_marker_csv, create_story_docx

### `export/audio.py` (337 lines)
*Radio & TV Story Segmenter — Broadcast Audio Rendering & Stem Processing.*
- **Functions**:
  - `build_audio_fade_filter(duration, fade_in, fade_out, fade_curve)` [L28-L54] — *Build FFmpeg audio filter strings for fade in and fade out.*
  - `_run_ffmpeg_export(command, timeout_sec, cancel_check, output_file)` [L57-L177] — *Run an FFmpeg command non-blockingly with cancellation checks and event processing.*
  - `export_audio_track(source_media, output_file, start, end, fade_in, fade_out, fade_curve, fades_enabled, is_video, timeout_sec, cancel_check, **kwargs)` [L180-L297] — *Render a segmented audio or video track with optional audio fades.*
  - `extract_audio_clip(source_media, start, end, output_file, timeout_sec, cancel_check, mp3_quality, settings_store)` [L300-L337] — *Extract an audio clip without filtering (fast helper).*

### `export/daw.py` (37 lines)
*DAW and NLE timeline interchange formatters for Radio & TV Story Segmenter.*
- **Public Exports (`__all__`)**: format_edl_timestamp, build_timeline_clips, generate_reaper_project, generate_samplitude_edl, generate_fcp7_xml, generate_audition_xml, generate_fcpxml, generate_aaf_interchange, generate_hindenburg_session, generate_audacity_labels, generate_cue_sheet, generate_daw_marker_csv

### `export/dialog.py` (1909 lines)
*Unified Export Dialog for Radio & TV Story Segmenter.*
- **class `UnifiedExportDialog(QDialog)`** (lines 71–1909):
  *Unified Export Center supporting Local Files and dynamic plugin destinations.*
  - `__init__(self, main_window, initial_scope, initial_dest, parent)` [L74-L302]
  - `refresh_show_profiles(self, select_name)` [L304-L306] — *Refresh the Show Profile selector dropdown from disk.*
  - `select_show_profile(self, profile_name, *, apply_defaults)` [L308-L310] — *Select (and optionally apply) a named Show Profile in the Export Center.*
  - `showEvent(self, event)` [L312-L314]
  - `_build_destinations_layout(self)` [L316-L507] — *Construct destination radio buttons in customized user order.*
  - `_on_reorder_destinations(self)` [L509-L528] — *Open reorder dialog and rebuild layout on change.*
  - `_create_local_page(self)` [L530-L939]
  - `_on_location_radio_toggled(self)` [L941-L944]
  - `_browse_custom_export_location(self)` [L946-L951]
  - `_create_timeline_page(self)` [L953-L1174]
  - `_on_timeline_location_radio_toggled(self)` [L1176-L1179]
  - `_browse_custom_timeline_location(self)` [L1181-L1186]
  - `_toggle_all_sections(self)` [L1188-L1202]
  - `_update_export_button_label(self)` [L1204-L1229]
  - `_sync_sidebar_decorations(self)` [L1231-L1253] — *Mirror destination-specific badges/tooltips (e.g. WordPress) onto checked sidebar rows.*
  - `_on_dest_changed(self)` [L1255-L1264]
  - `is_story_selector_visible(self)` [L1266-L1273] — *Return True when the Export Dialog's left selected-stories sidebar is active.*
  - `get_selected_story_indices(self)` [L1275-L1279] — *Return the currently checked 0-based story indices.*
  - `is_full_episode_selected(self)` [L1281-L1285] — *Return True when Full Episode is checked in the Custom Selection sidebar.*
  - `_sync_story_selector_visibility(self)` [L1287-L1295]
  - `_on_export_full_episode_toggled(self, include_full)` [L1297-L1306]
  - `_on_export_story_selection_changed(self, indices)` [L1308-L1328]
  - `_on_export_story_activated(self, story_idx)` [L1330-L1345]
  - `_on_scope_changed(self)` [L1347-L1360]
  - `_open_id3_editor(self)` [L1362-L1372] — *Open the ID3 Tag Editor for MP3 files.*
  - `_copy_youtube_chapters(self)` [L1374-L1390]
  - `_load_saved_options(self)` [L1392-L1496]
  - `save_options_to_settings(self, as_default)` [L1498-L1577]
  - `_handle_accept(self)` [L1579-L1665]
  - `get_result(self)` [L1667-L1788]
  - `_persist_plugin_draft_states(self)` [L1790-L1798] — *Persist any unsaved plugin destination edits (such as WordPress post drafts) back to the project.*
  - `toggle_float_mode(self, pinned)` [L1800-L1816] — *Toggle whether the non-modal floating window stays pinned on top of other windows.*
  - `set_scope_and_destination(self, scope, dest_id)` [L1818-L1829] — *Update export scope and active destination tab on an open modeless export window.*
  - `refresh_from_main_window(self)` [L1831-L1856] — *Synchronize post items, excerpts, and story lists from the main window without losing draft edits.*
  - `_toggle_maximize(self)` [L1858-L1866]
  - `changeEvent(self, event)` [L1868-L1879]
  - `_cleanup_embedded_plugin_tabs(self)` [L1881-L1899] — *Persist draft edits and clean up embedded plugin tabs (timers/workers/temp files).*
  - `done(self, r)` [L1901-L1904]
  - `closeEvent(self, event)` [L1906-L1909] — *Persist draft edits and propagate close to embedded plugin tabs so workers/temp files clean up.*

### `export/docx.py` (584 lines)
*Word (.docx) export formatter for Radio & TV Story Segmenter.*
- **Functions**:
  - `_add_formatted_text_to_paragraph(p, text, words, block_fmt, include_highlights)` [L47-L128] — *Applies word-level or block-level rich text formatting (bold, italic, underline, strike, highlight) to DOCX runs.*
  - `inject_native_comments_to_docx(docx_bytes, comments_map, author, initials)` [L131-L377] — *Injects native OpenXML comment structures into a .docx ZIP archive.*
  - `create_story_docx(title, blocks, output_path, media_name, start_time, end_time, include_speakers, include_timestamps, include_milliseconds, include_comments, include_highlights, lang_code, source_segments, color_speakers)` [L380-L546] — *Creates a formatted Word (.docx) document with native OpenXML comments from story blocks and metadata.*
  - `filter_story_source_segments(all_source_segs, segments, blocks, start_time, end_time)` [L549-L583] — *Return an index-preserving masked copy of `all_source_segs` containing only segments belonging to the story.*

### `export/mp3_quality.py` (123 lines)
*Headless MP3 export quality presets and FFmpeg codec argument builder.*
- **Public Exports (`__all__`)**: DEFAULT_MP3_EXPORT_QUALITY, MP3_EXPORT_QUALITY_KEY, MP3_QUALITY_PRESETS, build_mp3_ffmpeg_codec_args, get_mp3_quality_spec, get_saved_mp3_export_quality, normalize_mp3_quality_preset
- **Functions**:
  - `normalize_mp3_quality_preset(preset_id)` [L59-L68] — *Normalize a preset identifier or bitrate string to a valid canonical preset ID.*
  - `get_mp3_quality_spec(preset_id)` [L71-L74] — *Return the normalized preset metadata dict (id, label, bitrate, channels).*
  - `get_saved_mp3_export_quality(settings_store)` [L77-L93] — *Read the saved global MP3 export quality preset from QSettings (default: 128k).*
  - `build_mp3_ffmpeg_codec_args(preset_id, *, settings_store, include_channels)` [L96-L112] — *Build FFmpeg libmp3lame CBR codec arguments for the requested or saved MP3 preset.*

### `export/pdf.py` (477 lines)
*PDF export formatter for Radio & TV Story Segmenter.*
- **class `TranscriptPdfWriter`** (lines 62–477):
  *Lightweight, self-contained PDF 1.4 vector generator for transcript documents.*
  - `__init__(self, doc_title, page_width, page_height, margin)` [L67-L83]
  - `_escape_pdf(self, s)` [L85-L100]
  - `_flush_page(self)` [L102-L115]
  - `check_space(self, needed_pt)` [L117-L119]
  - `add_header(self, title, subtitle)` [L121-L136]
  - `_string_width(self, text, font_name, size)` [L138-L149] — *Calculate the precise rendered width in points using standard Helvetica font metrics.*
  - `_approx_char_width(self, font_name, size)` [L151-L153] — *Approximate average character width in points for legacy/backward compatibility.*
  - `_wrap_text(self, text, max_width, font_name, size)` [L155-L176]
  - `_wrap_paragraph_text(self, text, first_line_width, rest_line_width, font_name, size, has_prefix)` [L178-L216]
  - `add_paragraph(self, text, speaker, timestamp, comment, highlight, speaker_rgb)` [L218-L293]
  - `_draw_comment_box(self, comment)` [L295-L319]
  - `add_styled_paragraph(self, runs, *, comment, font_size, text_rgb, narration_card)` [L321-L423] — *Render a paragraph with inline Bold, Italic, Bold-Italic, Underline, and Highlight spans.*
  - `finish(self)` [L425-L474]
  - `get_pdf_bytes(self)` [L476-L477]

### `export/reorder_dialog.py` (255 lines)
*export/reorder_dialog.py — Dialog for customizing the display order of export destinations.*
- **class `ReorderExportDestinationsDialog(QDialog)`** (lines 52–255):
  *Dialog allowing the user to reorder export destinations via drag-and-drop or Move Up/Down.*
  - `__init__(self, parent, available_dests)` [L55-L218]
  - `_move_up(self)` [L220-L225]
  - `_move_down(self)` [L227-L232]
  - `_reset_default(self)` [L234-L246]
  - `_save_and_accept(self)` [L248-L255]
- **Functions**:
  - `_get_export_theme_mode()` [L25-L27] — *Retrieve active theme mode ('light', 'dark', or 'high_contrast').*
  - `get_export_destinations_order()` [L30-L41] — *Retrieve user-configured export destination ordering.*
  - `save_export_destinations_order(order)` [L44-L49] — *Persist user-configured export destination ordering.*

### `export/rpp_writer.py` (210 lines)
*export/rpp_writer.py — Shared Headless Cockos REAPER (.rpp) Track & Item Writer.*
- **Functions**:
  - `sanitize_rpp_token(text)` [L17-L21] — *Escape double quotes and collapse control characters for REAPER single-line tokens.*
  - `sanitize_rpp_path(path_text)` [L24-L27] — *Sanitize a media file path for REAPER FILE tokens without collapsing consecutive spaces.*
  - `sanitize_rpp_note_line(line)` [L30-L32] — *Sanitize a single line inside a REAPER `<NOTES` block against control characters.*
  - `reaper_source_type(path_str)` [L35-L50] — *Return the REAPER `<SOURCE ...>` type token for an audio/video file extension.*
  - `build_rpp_item_lines(*, position, length, source_offset, title, source_file, source_type, fade_in, fade_out, fade_in_curve, fade_out_curve, is_muted, color_val, take_markers, clip_id, notes_text, include_notes)` [L53-L137] — *Serialize a single REAPER `<ITEM ...>` block with unified metadata and safety guards.*
  - `build_rpp_track_lines(track_name, item_line_blocks)` [L140-L152] — *Wrap one or more serialized `<ITEM>` line blocks inside a REAPER `<TRACK>`.*
  - `resolve_reaper_render_target(project_file, media_file)` [L164-L183] — *Return `(render_dir, render_pattern)` for a companion REAPER processed-audio render.*
  - `build_rpp_render_target_lines(render_dir, render_pattern, render_end_sec, *, render_format, sample_rate)` [L186-L210] — *Build REAPER project-level render settings (`RENDER_FILE`, `RENDER_PATTERN`, bounds & `<RENDER_CFG`).*

### `export/show_profile_bar.py` (323 lines)
*Compact Show Profile selector bar & wiring helper for UnifiedExportDialog.*
- **Public Exports (`__all__`)**: apply_default_show_profile_on_open, apply_selected_show_profile, attach_show_profile_controls, refresh_show_profiles_combo, select_show_profile_in_dialog
- **Functions**:
  - `attach_show_profile_controls(dialog, parent_widget, target_layout, *, btn_qss)` [L28-L64] — *Attach the inline Show Profile dropdown + Manage button to `UnifiedExportDialog`.*
  - `_get_settings_store(dialog)` [L67-L72]
  - `refresh_show_profiles_combo(dialog, *, select_name, apply_if_default)` [L75-L119] — *Repopulate `dialog.show_profile_combo` from `show_profiles.json`.*
  - `_update_combo_tooltip(combo, profiles)` [L122-L134]
  - `apply_selected_show_profile(dialog, profile_name, *, only_if_empty)` [L137-L248] — *Apply a named Show Profile across Local Files UI and all plugin export destinations.*
  - `apply_default_show_profile_on_open(dialog)` [L251-L266] — *If the project has no Show Profile assigned yet and a default exists, gently apply it.*
  - `select_show_profile_in_dialog(dialog, profile_name, *, apply_defaults)` [L269-L279] — *Programmatically select a Show Profile in `UnifiedExportDialog`.*
  - `_on_show_profile_combo_changed(dialog)` [L282-L289]
  - `_open_show_profiles_manager(dialog)` [L292-L314]

### `export/story_selector.py` (471 lines)
*Checkable story/segment selection sidebar for UnifiedExportDialog.*
- **Public Exports (`__all__`)**: ExportStorySelectorSidebar, FULL_EPISODE_ROLE_VALUE
- **class `ExportStorySelectorSidebar(QWidget)`** (lines 47–468):
  *Left sidebar with checkable Full Episode and story/segment items plus Select All / Clear.*
  - `__init__(self, main_window, parent)` [L54-L108]
  - `_resolve_full_episode_title(self)` [L110-L121]
  - `populate(self, stories, selected_indices, include_full_episode)` [L123-L223] — *Rebuild the checkable list with Full Episode at top followed by project stories.*
  - `is_full_episode_included(self)` [L225-L231] — *Return True if the Full Episode row is checked.*
  - `_apply_item_visual_state(self, item)` [L233-L258] — *Apply destination badges/tooltips to checked rows and visually mute unchecked rows.*
  - `set_item_decorations(self, decorations)` [L260-L277] — *Apply destination-specific (label, tooltip) overrides onto checked sidebar rows.*
  - `clear_item_decorations(self)` [L279-L282] — *Clear destination-specific badges/tooltips and restore default labels.*
  - `set_include_full_episode(self, checked, emit)` [L284-L302] — *Programmatically check or uncheck the Full Episode row.*
  - `get_selected_indices(self)` [L304-L313] — *Return sorted 0-based indices of all checked story items (excluding Full Episode).*
  - `has_any_selection(self)` [L315-L317] — *Return True if Full Episode or at least one story/segment is checked.*
  - `get_active_role_value(self)` [L319-L328] — *Return UserRole value (-1 for Full Episode, 0..N-1 for story) of the currently highlighted row.*
  - `is_role_checked(self, role_val)` [L330-L334] — *Return True if the row matching *role_val* (-1 or 0..N-1) is checked.*
  - `set_selected_indices(self, selected_indices, emit)` [L336-L356] — *Update story item check states without altering the Full Episode item.*
  - `select_all(self)` [L358-L362]
  - `clear_selection(self)` [L364-L368]
  - `update_count_label(self)` [L370-L373]
  - `_sync_current_item_quietly(self, item)` [L375-L382]
  - `_on_item_changed(self, item)` [L384-L407]
  - `_on_item_clicked(self, item)` [L409-L414]
  - `seek_to_role(self, role_val)` [L416-L451] — *Move the main window timeline playhead to the start of *role_val* (-1 = Full Episode).*
  - `_on_item_double_clicked(self, item)` [L453-L458]
  - `_on_current_row_changed(self, row)` [L460-L468]

### `export/subtitles.py` (277 lines)
*Subtitle and timeline formatters for Radio & TV Story Segmenter.*
- **Functions**:
  - `format_subtitle_timestamp(seconds, vtt)` [L16-L34] — *Format seconds into SRT (HH:MM:SS,mmm) or VTT (HH:MM:SS.mmm) timestamp.*
  - `format_srt_timestamp(seconds)` [L37-L39] — *Format seconds into SRT (HH:MM:SS,mmm) timestamp.*
  - `format_vtt_timestamp(seconds)` [L42-L44] — *Format seconds into WebVTT (HH:MM:SS.mmm) timestamp.*
  - `format_cue_timestamp(seconds)` [L47-L49] — *Format seconds into standard CUE sheet MM:SS:FF (75 frames per second).*
  - `format_youtube_timestamp(seconds)` [L52-L60] — *Format seconds into YouTube chapter timestamp (e.g. 03:45 or 01:23:45).*
  - `seconds_to_cue_time(seconds)` [L63-L75] — *Format seconds into standard CUE sheet MM:SS:FF (75 frames per second).*
  - `_sanitize_cue_token(text, fallback)` [L78-L82] — *Sanitize a quoted single-line CUE sheet token against control chars, newlines, and quotes.*
  - `_get_story_start(story)` [L85-L88]
  - `_get_story_title(story, default_lbl)` [L91-L96]
  - `generate_cue_sheet(stories, media_filename, album_title, project_title, total_duration)` [L99-L126] — *Generate a standard red-book compatible .cue sheet from story segments.*
  - `generate_cue_content(stories, media_filename, album_title, project_title, total_duration)` [L129-L143] — *Generate CUE sheet content from story segments (alias for generate_cue_sheet).*
  - `generate_youtube_chapters(stories, ensure_zero_start)` [L146-L171] — *Generate YouTube chapter markers / tracklist (e.g. 00:00 - Intro, 03:45 - Track 1).*
  - `format_subtitles(blocks, fmt, include_speakers, clean_text_fn, time_offset)` [L174-L225] — *Format a list of story/transcript blocks into an SRT or WebVTT formatted string.*
  - `write_subtitles_file(blocks, path, fmt, include_speakers, clean_text_fn, time_offset)` [L228-L244] — *Writes formatted subtitles (SRT or VTT) to a destination path.*
  - `generate_srt_content(blocks, include_speakers, clean_text_fn, time_offset)` [L247-L260] — *Generate SubRip (.srt) subtitle content from blocks.*
  - `generate_vtt_content(blocks, include_speakers, clean_text_fn, time_offset)` [L263-L276] — *Generate WebVTT (.vtt) subtitle content from blocks.*

### `export/timeline.py` (1016 lines)
*Multi-Platform Timeline and DAW Interchange Engine for Radio & TV Story Segmenter.*
- **Functions**:
  - `_sanitize_line_token(text)` [L25-L28] — *Sanitize a single-line DAW label for quoted .rpp/.edl tokens.*
  - `_sanitize_path_token(text)` [L31-L34] — *Sanitize a media file path for .rpp/.edl FILE tokens without collapsing consecutive spaces.*
  - `_sanitize_rpp_note_line(line)` [L37-L39] — *Sanitize a single line inside a REAPER <NOTES block against control characters.*
  - `_file_uri(media_filename)` [L42-L51] — *Build a percent-encoded RFC 3986 file:/// URI for XML/AAF interchange.*
  - `_xml_escape(text)` [L54-L69] — *Escape special XML characters and strip illegal XML 1.0 control chars.*
  - `reaper_color_from_hex(hex_str)` [L85-L96] — *Convert #RRGGBB hex color to Cockos REAPER custom color integer (0x1000000 | 0x1RRGGBB).*
  - `_reaper_fade_curve_index(curve_name)` [L99-L108] — *Map RTVS fade curve name to Cockos REAPER native curve shape index.*
  - `format_edl_timestamp(seconds)` [L111-L127] — *Format seconds into standard Samplitude EDL timecode (HH:MM:SS:mmm).*
  - `_get_story_start(s)` [L130-L135]
  - `_get_story_end(s, start_val)` [L138-L143]
  - `build_timeline_clips(stories, total_duration, unselected_audio_mode, apply_fades, scope, all_stories)` [L146-L277] — *Build an ordered list of timeline clips, supporting Full Episode continuous splits and story cuts.*
  - `_build_reaper_track_block(track_name, clips, source_type, media_name_only, main_win, reaper_include_notes, reaper_include_markers, reaper_marker_style, reaper_speaker_colors, reaper_apply_story_colors, precomputed_sentences, embed_clip_ids)` [L280-L409] — *Generate a clean Cockos REAPER <TRACK block with media items, fades, colors, notes, markers, and source offsets.*
  - `generate_reaper_project(stories, media_filename, project_title, apply_fades, sample_rate, total_duration, unselected_audio_mode, track_name, scope, all_stories, main_win, reaper_include_notes, reaper_include_markers, reaper_marker_style, reaper_speaker_colors, use_absolute_media_path, embed_clip_ids, reaper_track_layout, reaper_include_regions, reaper_apply_story_colors, render_target_dir, render_pattern, render_format)` [L412-L596] — *Generate a clean, warning-free Cockos REAPER project file (.rpp) with scope-aware tracks, fades, and regions.*
  - `generate_samplitude_edl(stories, media_filename, project_title, sample_rate, apply_fades, total_duration, unselected_audio_mode, track_name, scope, all_stories)` [L599-L650] — *Generate a standard Magix Samplitude EDL (v1.5) broadcast edit decision list.*
  - `generate_fcp7_xml(stories, media_filename, project_title, sample_rate, total_duration, unselected_audio_mode, track_name, scope, all_stories)` [L653-L745] — *Generate Final Cut Pro 7 XML (xmeml v5) interchange format for Premiere Pro and Audition.*
  - `generate_fcpxml(stories, media_filename, project_title, sample_rate, total_duration, unselected_audio_mode, track_name, scope, all_stories)` [L752-L808] — *Generate Apple Final Cut Pro X XML (.fcpxml) format for FCPX, DaVinci Resolve, and Logic Pro.*
  - `generate_aaf_interchange(stories, media_filename, project_title, sample_rate, total_duration, unselected_audio_mode, track_name, scope, all_stories)` [L811-L881] — *Generate Universal AAF XML Interchange format (.aaf) for Avid Media Composer and Pro Tools.*
  - `generate_hindenburg_session(stories, media_filename, project_title, sample_rate, total_duration, unselected_audio_mode, track_name, apply_fades, scope, all_stories)` [L884-L961] — *Generate a Hindenburg Broadcast Session (.nhx) for Hindenburg Journalist and Broadcaster.*
  - `generate_audacity_labels(stories, total_duration, unselected_audio_mode, scope, all_stories)` [L964-L977] — *Generate an Audacity Label Track (.txt) import file.*
  - `generate_cue_sheet(stories, media_filename, project_title, total_duration)` [L980-L991] — *Generate a standard Red Book Audio CD CUE sheet (.cue).*
  - `generate_daw_marker_csv(stories, total_duration, unselected_audio_mode, scope, all_stories)` [L994-L1016] — *Generate a Universal DAW & NLE Marker List (.csv) format.*

### `export_dialogs.py` (733 lines)
*Radio & TV Story Segmenter — Export Dialogs & Scope Selection Interface.*
- **class `ExportDialogsMixin`** (lines 53–733):
  *Provides dialog launchers, format selectors, and destination routing for MainWindow.*
  - `trigger_export(self)` [L56-L58] — *Standard trigger for Export (File menu Ctrl+E / toolbar).*
  - `export_full_transcript(self)` [L60-L62] — *Triggered from the Export Transcript button above the transcript view.*
  - `open_export_scope_dialog(self)` [L64-L66] — *Standard trigger for the main toolbar Export button.*
  - `finish_in_reaper(self)` [L68-L70] — *One-click zero-prompt handoff: auto-save bundle, export REAPER/<Project>.rpp, and launch REAPER.*
  - `open_in_reaper(self, *, zero_prompt, bundle_reaper_subfolder, force_options)` [L72-L314] — *Export a companion .rpp project and send it directly to Cockos REAPER.*
  - `open_unified_export_dialog(self, initial_scope, initial_dest, modal)` [L316-L417] — *Unified Export Dialog entry point for local file exports, WordPress publishing,*
  - `_dispatch_unified_export_result(self, result)` [L419-L580] — *Execute the selected export operation after UnifiedExportDialog is accepted.*
  - `_choose_export_formats(self, title, allow_media)` [L582-L733] — *Modal dialog to choose formats and transcript options for classic export flows.*
- **Functions**:
  - `show_export_completion_dialog(parent, title, message, export_path)` [L34-L50] — *Displays export completion with an actionable 'Open Folder' button (Milestone 3.11).*

### `export_documents.py` (817 lines)
*Radio & TV Story Segmenter — Document, Transcript & Timeline Interchange Exporter.*
- **class `ExportDocumentsMixin`** (lines 49–817):
  *Provides document formatting, subtitle generation, and DAW interchange exports.*
  - `_subtitle_timestamp(self, seconds, vtt)` [L52-L68]
  - `write_subtitles(self, blocks, path, fmt, include_speakers, time_offset)` [L70-L98]
  - `transcript_for_range(self, start, end)` [L100-L118]
  - `speaker_for_segment(self, segment)` [L120-L129]
  - `clean_export_text(self, text, current_speaker)` [L131-L164]
  - `build_story_blocks(self, segments)` [L166-L290]
  - `story_text(self, segments)` [L292-L308]
  - `add_story_to_docx(self, document, segments)` [L310-L324]
  - `_get_transcript_text_slice(self, start, end)` [L326-L333]
  - `export_cue_sheet(self, destination_path)` [L335-L367] — *Export story/song segments to a standard .cue sheet.*
  - `export_tracklist(self, destination_path)` [L369-L399] — *Export story/song segments as YouTube chapters / tracklist formatted text.*
  - `_get_unselected_audio_mode_pref(self)` [L401-L406]
  - `export_reaper_project(self, destination_path, unselected_audio_mode)` [L408-L453] — *Export story segments as a Cockos REAPER project file (.rpp).*
  - `export_samplitude_edl(self, destination_path, unselected_audio_mode)` [L455-L488] — *Export story segments as a Magix Samplitude EDL (v1.5) broadcast edit decision list.*
  - `export_audacity_labels(self, destination_path, unselected_audio_mode)` [L490-L522] — *Export story segments as an Audacity Label Track (.txt).*
  - `export_audition_xml(self, destination_path, unselected_audio_mode)` [L524-L557] — *Export story segments as Adobe Audition / Final Cut Pro XML (.xml).*
  - `export_daw_marker_csv(self, destination_path, unselected_audio_mode)` [L559-L591] — *Export story segments as a Universal DAW Marker List (.csv).*
  - `copy_youtube_chapters_to_clipboard(self)` [L593-L610] — *Format story segments as YouTube chapters and copy them directly to the system clipboard.*
  - `export_timeline_interchange(self, formats, base, options, directory, scope, is_custom_location)` [L612-L817] — *Export multi-platform timeline and DAW interchange project files.*

### `export_media_clipper.py` (434 lines)
*Radio & TV Story Segmenter — Media Clipper & Audio Track Renderer.*
- **class `ExportMediaClipperMixin`** (lines 26–434):
  *Provides audio/video track rendering, story clip extraction, and YouTube media handling.*
  - `_run_ffmpeg_responsive(cmd, timeout, creationflags)` [L30-L88] — *Run an FFmpeg subprocess while draining stderr and pumping Qt events.*
  - `cancel_export(self)` [L90-L95] — *Flag the running export operation to halt at the next iteration.*
  - `extract_media(self, start, end, output_file, fade_in, fade_out, fade_curve, apply_fades, cancel_check)` [L97-L130] — *Export a media range using the same container/format as the imported file,*
  - `extract_audio(self, start, end, output_file)` [L132-L138] — *Backward-compatible helper for older project/export code.*
  - `_generate_broadcast_slate_thumbnail(self, title, output_path)` [L140-L174] — *Render a clean 1280x720 dark broadcast slate image for audio-only YouTube exports.*
  - `_handle_youtube_export_result(self, result)` [L176-L434]

### `export_story_pipeline.py` (1054 lines)
*Radio & TV Story Segmenter — Story & Full Episode Export Pipeline.*
- **class `ExportStoryPipelineMixin`** (lines 36–1054):
  *Provides story batch export and full episode export orchestration.*
  - `_export_story_files(self, stories_with_indices, formats, base, options, directory, start_idx, total_batch, is_custom_location, export_daw)` [L39-L72]
  - `_do_export_story_files(self, stories_with_indices, formats, base, options, directory, start_idx, total_batch, is_custom_location, export_daw)` [L74-L391]
  - `_export_daw_interchange_files(self, formats, stories, base, transcripts_out, audio_file, options, default_track, default_scope)` [L393-L456]
  - `export_selected_stories(self, custom_formats, custom_base, custom_options, directory, is_custom_location)` [L458-L523]
  - `export_all_stories(self, custom_formats, custom_base, custom_options, directory, is_custom_location)` [L525-L586]
  - `export_full_and_all_stories(self, custom_formats, custom_base, custom_options, directory, is_custom_location, story_indices)` [L588-L686]
  - `export_full_episode(self, custom_formats, custom_base, custom_options, directory, show_completion, progress_dialog, progress_value, is_custom_location)` [L688-L1019]
  - `perform_stories_export(self, target_stories, custom_formats, custom_base, custom_options, directory, show_completion, is_custom_location)` [L1021-L1048]
  - `export_youtube_manual_package(self, export_data)` [L1050-L1054] — *Render and package zero-auth manual YouTube export (MP4, thumbnail, SRT, metadata .txt).*

### `glossary_dialog.py` (498 lines)
*Custom Vocabulary & Glossary Dialog.*
- **class `GlossaryDialog(QDialog)`** (lines 47–498):
  *Dialog for editing persistent terminology, proper nouns, and alternate spellings.*
  - `__init__(self, parent)` [L50-L55]
  - `_init_ui(self)` [L57-L187]
  - `_populate_table(self, entries)` [L189-L195]
  - `_insert_entry_row(self, entry, row_idx)` [L197-L219]
  - `add_row(self, source_val, preferred_val, dnt_val, mc_val)` [L221-L234]
  - `remove_rows(self)` [L236-L243]
  - `_apply_filter(self, query)` [L245-L256]
  - `_on_sort_changed(self, index)` [L258-L262]
  - `_show_context_menu(self, pos)` [L264-L323]
  - `get_current_table_entries(self)` [L325-L357] — *Collect all table rows including hidden ones without data loss.*
  - `_apply_to_current_transcript(self)` [L359-L378]
  - `save_glossary(self)` [L380-L400]
  - `export_glossary_file(self)` [L402-L444]
  - `import_glossary_file(self)` [L446-L498]

### `gpu_acceleration.py` (336 lines)
*Radio & TV Segmenter v1.1.1 — optional GPU acceleration responsibilities.*
- **class `GpuAccelerationInstallWorker(QObject)`** (lines 19–47):
  - `__init__(self, force_rebuild)` [L23-L25]
  - `run(self)` [L27-L47]
- **class `GpuAccelerationMixin`** (lines 50–336):
  - `gpu_acceleration_settings_key(self)` [L51-L52]
  - `is_gpu_acceleration_enabled(self)` [L54-L58]
  - `is_gpu_transcription_enabled(self)` [L60-L64]
  - `is_gpu_translation_enabled(self)` [L66-L70]
  - `is_gpu_diarization_enabled(self)` [L72-L76]
  - `is_gpu_acceleration_installed(self)` [L78-L82]
  - `gpu_worker_launch_info(self)` [L84-L136] — *If GPU acceleration is installed and enabled, returns*
  - `is_diarization_gpu_enabled(self)` [L138-L139]
  - `open_gpu_acceleration_settings(self)` [L141-L275]
  - `_start_gpu_acceleration_install(self, parent_dialog)` [L277-L300]
  - `_on_gpu_install_progress(self, percent_or_msg, message)` [L302-L311]
  - `_on_gpu_install_finished(self, error)` [L313-L314]
  - `_gpu_install_thread_cleanup(self)` [L316-L336]

### `id3_artwork.py` (151 lines)
*id3_artwork.py — Automatic ID3 Embedded Cover-Art Optimization.*
- **Public Exports (`__all__`)**: DEFAULT_ID3_ARTWORK_MAX_DIM, DEFAULT_ID3_ARTWORK_QUALITY, DEFAULT_ID3_ARTWORK_MAX_BYTES, optimize_id3_cover_art
- **Functions**:
  - `_optimize_with_pillow(raw_bytes, raw_mime, max_dim, jpeg_quality, max_bytes)` [L18-L62]
  - `_optimize_with_qimage(raw_bytes, raw_mime, max_dim, jpeg_quality, max_bytes)` [L65-L115]
  - `optimize_id3_cover_art(cover_bytes, cover_mime, *, max_dim, jpeg_quality, max_bytes)` [L118-L143] — *Optimize raw image bytes for embedded MP3 ID3 cover art without mutating any file on disk.*

### `id3_editor.py` (789 lines)
*ID3 Tag Editor module for Radio & TV Segmenter.*
- **class `ID3TagEditorDialog(QDialog)`** (lines 59–789):
  *PySide6 GUI Dialog for viewing, editing, auto-filling, and saving ID3 tags for MP3 files and WAV/project exports.*
  - `__init__(self, parent, mp3_path, *, assembly_project, suggested_preset_name, preset_mode, initial_preset_name)` [L62-L137]
  - `_build_ui(self)` [L139-L381]
  - `_sync_mode_ui(self)` [L383-L394]
  - `_apply_tags_to_form(self, tags)` [L396-L417]
  - `_collect_tags_from_form(self)` [L419-L432]
  - `_enter_project_export_mode(self)` [L434-L466] — *Load project-level ID3 tags for non-MP3 sources (e.g. WAV) or Story Builder exports.*
  - `_browse_mp3(self)` [L468-L480]
  - `_load_active_audio(self)` [L482-L495]
  - `_refresh_presets_combo(self, select_name)` [L497-L514]
  - `_sync_preset_buttons(self)` [L516-L519]
  - `_on_preset_combo_changed(self)` [L521-L524]
  - `_apply_selected_preset(self)` [L526-L544]
  - `_save_current_as_preset(self)` [L546-L572]
  - `_delete_selected_preset(self)` [L574-L589]
  - `load_tags_from_file(self)` [L591-L601]
  - `_update_art_preview(self)` [L603-L616]
  - `_browse_cover_art(self)` [L618-L649]
  - `_clear_cover_art(self)` [L651-L654]
  - `_autofill_from_project(self, silent)` [L656-L732]
  - `save_tags(self)` [L734-L789]

### `id3_tags.py` (991 lines)
*Headless ID3v2 tag reader, writer, and project-metadata helpers.*
- **Functions**:
  - `_encode_synchsafe(size)` [L71-L77] — *Encode an integer as a 4-byte ID3v2 synchsafe integer (7 bits per byte).*
  - `_decode_synchsafe(data)` [L80-L84] — *Decode a 4-byte synchsafe integer.*
  - `empty_id3_tags()` [L87-L101] — *Return a blank ID3 tag dictionary.*
  - `has_any_id3_tags(tags)` [L104-L113] — *Return True if any text field or cover art is populated in `tags`.*
  - `serialize_id3_tags_for_project(tags)` [L116-L132] — *Convert an ID3 tag dict (with optional `cover_bytes`) to JSON-safe `.rtvs` metadata.*
  - `deserialize_id3_tags_from_project(raw)` [L135-L153] — *Restore an ID3 tag dict (decoding `cover_b64` -> `cover_bytes`) from `.rtvs` metadata.*
  - `is_story_builder_active(main_window)` [L156-L160] — *Return True if `main_window` is currently in Story Builder (assembly) mode.*
  - `get_project_id3_tags(main_window)` [L163-L179] — *Read stored project-level ID3 tags from the active workspace (Standard or Story Builder).*
  - `set_project_id3_tags(main_window, tags, *, assembly_project)` [L182-L223] — *Persist JSON-safe ID3 tags onto the active project (Standard and/or Story Builder).*
  - `build_mp3_export_id3_tags(project_tags, *, fallback_title, fallback_artist, fallback_album, fallback_track, fallback_year, fallback_composer, is_story_clip)` [L226-L267] — *Merge saved project ID3 tags with export fallbacks for MP3 tagging.*
  - `get_id3_presets_path()` [L273-L280] — *Return the canonical path to the user's `id3_presets.json` file.*
  - `_read_raw_presets_file(path)` [L283-L297]
  - `_write_raw_presets_file(path, data)` [L300-L319]
  - `load_id3_presets(presets_path)` [L322-L329] — *Load saved ID3 Show Presets as `{preset_name: deserialized_tags}` sorted by name.*
  - `save_id3_preset(name, tags, presets_path, *, include_episode_fields)` [L332-L362] — *Save recurring show-level ID3 metadata + cover artwork as a named Show Preset.*
  - `delete_id3_preset(name, presets_path)` [L365-L376] — *Delete a saved ID3 Show Preset by name. Returns True if removed.*
  - `apply_id3_preset_to_tags(current_tags, preset_tags)` [L379-L394] — *Apply a Show Preset onto `current_tags` while preserving episode-specific title/year/track.*
  - `normalize_id3_chapters(chapters, total_duration_sec)` [L400-L449] — *Normalize chapter descriptors to sorted `[{title, start_ms, end_ms}]` dicts.*
  - `build_chapters_from_stories(stories, total_duration_sec)` [L452-L476] — *Build normalized MP3 chapter markers from Standard View `stories`.*
  - `build_chapters_from_assembly_project(project)` [L479-L538] — *Build normalized MP3 chapter markers aligned to a Story Builder mixdown export.*
  - `_decode_id3_text_payload(frame_payload)` [L541-L552]
  - `_parse_pure_python_chap_frame(frame_payload, version_major)` [L555-L584]
  - `read_id3_tags(file_path)` [L587-L758] — *Reads ID3 tag metadata from an MP3 file.*
  - `write_id3_tags(file_path, tags, *, chapters)` [L761-L943] — *Writes or updates ID3v2.3 tags (and optional CHAP/CTOC chapter markers) in an MP3 file.*
  - `apply_mp3_export_id3_tags(media_file, project_or_tags, *, fallback_title, fallback_artist, fallback_album, fallback_track, fallback_composer, is_story_clip, default_empty_title, chapters, log_cb)` [L946-L990] — *Merge project ID3 tags with export fallbacks (and optional MP3 chapters) when ``media_file`` is an MP3.*

### `installer/build_tools/__init__.py` (50 lines)
*Modular build utilities for Radio & TV Segmenter PyInstaller & installer packaging.*
- **Public Exports (`__all__`)**: UV_VERSION, UV_URLS, PYSIDE6_USED_SUBMODULES, PYSIDE6_EXCLUDES, TEST_AND_BENCHMARK_EXCLUDES, COLLECT_ALL_PACKAGES, COPY_METADATA_PACKAGES, HIDDEN_IMPORTS, parse_build_args, exe_name, find_tool, check_cpu_only_torch, torch_windows_binary_flags, run, provision_optional_runtime_tools, prune_unneeded_bundled_files, sync_installer_scripts, compile_windows_installer, package_plugins

### `installer/build_tools/config.py` (251 lines)
*Build configuration constants and CLI argument parser.*
- **Functions**:
  - `parse_build_args()` [L176-L251] — *Parse build target, plugin selection, installer, and version CLI flags.*

### `installer/build_tools/env_checks.py` (188 lines)
*Environment validation, external tool resolution, and subprocess execution helpers.*
- **Functions**:
  - `exe_name(base)` [L15-L17] — *Return platform-appropriate executable filename.*
  - `find_tool(name, root_dir)` [L20-L84] — *Locate required media runtime tools such as ffmpeg or ffprobe.*
  - `check_cpu_only_torch()` [L87-L128] — *Verify the build environment uses CPU-only PyTorch unless explicitly bypassed.*
  - `torch_windows_binary_flags()` [L131-L159] — *Collect explicit Windows PyTorch DLL binary flags for PyInstaller.*
  - `run(cmd, cwd)` [L162-L188] — *Execute a build subprocess streaming output line-by-line.*

### `installer/build_tools/packaging.py` (387 lines)
*Bundle pruning, plugin archive packaging, runtime tools, and Windows Inno Setup helpers.*
- **Functions**:
  - `provision_optional_runtime_tools(app_root, build_dir, uv_version, uv_urls)` [L23-L106] — *Bundle standalone uv binary into optional_runtime/ when explicitly requested.*
  - `prune_unneeded_bundled_files(app_root)` [L109-L252] — *Strip CUDA leftovers, development headers, test suites, and software OpenGL bloat.*
  - `sync_installer_scripts(project_version, root_dir)` [L255-L267] — *Ensure Inno Setup and other installer packaging scripts match PROJECT_VERSION.*
  - `compile_windows_installer(project_version, root_dir)` [L270-L305] — *Compile the Windows Inno Setup installer executable if ISCC is installed.*
  - `package_plugins(app_root, include_wp, include_yt, include_tr, root_dir, dist_dir, project_version)` [L308-L387] — *Package plugins into standalone .zip release artifacts in dist/plugins/*

### `installer/pyinstaller/torch_dll_hook.py` (70 lines)
*PyInstaller runtime hook for Windows ML/native DLL resolution.*

### `media_batch.py` (1970 lines)
*Radio & TV Segmenter v1.1.1 — media batch responsibilities.*
- **class `MediaBatchMixin`** (lines 25–1970):
  - `probe_media_duration(self, path)` [L26-L40] — *Probe duration locally so video timelines can be populated immediately.*
  - `_track_worker_thread(self, thread)` [L42-L54] — *Keep a strong reference to active worker threads so Python GC never destroys them while executing.*
  - `stop_waveform_worker(self, timeout_ms)` [L56-L87] — *Stop the current waveform worker completely before replacing it or closing.*
  - `_effective_thumbnail_density(self, density)` [L89-L96]
  - `start_video_thumbnail_generation(self, force_regenerate, density)` [L98-L254]
  - `_video_thumbnail_progress(self, pct)` [L256-L264]
  - `_video_thumbnail_thread_finished(self)` [L266-L274]
  - `_cached_thumbnails_loaded(self, items, req_key, eff_density, expected_count)` [L276-L294]
  - `_video_thumbnails_finished(self, items, req_key)` [L296-L313]
  - `stop_video_thumbnail_worker(self, timeout_ms)` [L315-L347]
  - `regenerate_waveform(self)` [L349-L370] — *Force recalculation of waveform peaks by clearing disk cache and restarting generation.*
  - `regenerate_video_thumbnails(self, density)` [L372-L409] — *Force regeneration of video filmstrip thumbnails (optionally updating density preset).*
  - `load_waveform_async(self, force_regenerate)` [L411-L472]
  - `_waveform_progress_chunk(self, delta_peaks, pps, pct)` [L474-L486]
  - `_waveform_progress(self, partial_peaks, pps, pct)` [L488-L496]
  - `_waveform_finished(self, peaks, cancelled)` [L498-L519]
  - `_waveform_thread_finished(self)` [L521-L525]
  - `open_batch_processing_dialog(self)` [L527-L630]
  - `_batch_next_media(self)` [L632-L754]
  - `_load_user_preferences(self)` [L756-L839]
  - `set_thumbnail_position(self, position)` [L841-L845]
  - `_remember_saved_project(self, path)` [L847-L878] — *Remember only projects that have actually been saved.*
  - `_dialog_directory(self, fallback)` [L880-L892]
  - `_remember_open_directory(self, path)` [L894-L901]
  - `_sync_startup_project_actions(self)` [L903-L909] — *Synchronize the Project Settings startup radio/check actions.*
  - `set_startup_project_mode(self, mode)` [L911-L917] — *Set the startup project policy.*
  - `restore_last_opened(self)` [L919-L1059] — *Apply startup policy and offer recovery from a newer autosave snapshot.*
  - `_sync_story_builder_transcript_display(self)` [L1061-L1064]
  - `toggle_speaker_labels(self, checked)` [L1066-L1072]
  - `toggle_colorize_speaker_labels(self, checked)` [L1074-L1082]
  - `toggle_timestamps(self, checked)` [L1084-L1092]
  - `toggle_milliseconds(self, checked)` [L1094-L1102]
  - `toggle_waveform_view(self, checked)` [L1104-L1113]
  - `toggle_thumbnail_view(self, checked)` [L1115-L1119]
  - `choose_default_project_directory(self)` [L1121-L1136]
  - `open_document_path(self, path)` [L1138-L1227]
  - `open_clear_cache_dialog(self)` [L1229-L1242]
  - `open_manage_cached_media_dialog(self)` [L1244-L1247]
  - `redownload_current_project_remote_media(self)` [L1249-L1260]
  - `open_glossary_dialog(self)` [L1262-L1266] — *Edit persistent terminology used by every ASR and translation backend.*
  - `_save_glossary(self)` [L1268-L1275]
  - `apply_glossary_to_current_transcript(self, entries)` [L1277-L1309] — *Apply glossary rules and contextual name resolution to the active transcript with Undo support.*
  - `add_to_glossary(self, text)` [L1311-L1331]
  - `prompt_add_alternate_spelling(self, alternate_text)` [L1333-L1376] — *Prompt user for the preferred glossary spelling that `alternate_text` should map to.*
  - `apply_glossary_to_whisper_context(self)` [L1378-L1389]
  - `add_custom_speaker_to_glossary(self, name)` [L1391-L1393]
  - `set_language(self, language, persist)` [L1395-L1416]
  - `_apply_localization(self)` [L1418-L1442]
  - `update_story_segment_terminology(self)` [L1444-L1531] — *Update all user-facing labels and tooltips using active vocabulary settings.*
  - `open_document(self)` [L1533-L1558]
  - `export_text_file(self)` [L1560-L1568]
  - `open_media(self)` [L1570-L1579]
  - `open_media_in_story_builder(self, filename)` [L1581-L1606] — *Open a raw media file directly into a transcribe -> Story Builder rough-cut flow.*
  - `prepare_for_new_media(self)` [L1608-L1641] — *Checks for unsaved changes before loading new media.*
  - `_batch_media_error(self, message)` [L1643-L1665]
  - `_get_batch_project_target_path(self, base_name)` [L1667-L1688] — *Determines consistent target .rtvs project file path during batch processing.*
  - `_batch_save_project_file(self)` [L1690-L1705] — *Saves project .rtvs to dedicated directory structure during batch processing.*
  - `_batch_export_current(self)` [L1707-L1794] — *Handles automatic export or project saving during batch processing.*
  - `load_media_file(self, filename, source, restore_adjacent_project)` [L1796-L1927]
  - `update_active_media_source(self)` [L1929-L1964] — *Update media player source and refresh waveform when normalization state changes.*
  - `open_audio(self)` [L1966-L1967]
  - `handle_media_drop(self, filename)` [L1969-L1970]

### `model_cleanup_dialog.py` (595 lines)
*Manage Models dialog and shared runtime cleanup helpers for Radio & TV Segmenter.*
- **Public Exports (`__all__`)**: WHISPER_MODEL_CATALOG, ModelCleanupDialog, format_directory_size, _stop_and_remove_runtime_env
- **class `ModelCleanupDialog(QDialog)`** (lines 86–587):
  *Unified local model manager dialog for ASR, diarization, translation, and cache.*
  - `__init__(self, owner, translation_worker_cls_fn, translation_plugin_installed_fn)` [L89-L106]
  - `_get_translation_worker_cls(self)` [L108-L111]
  - `_is_translation_active(self)` [L113-L116]
  - `_build_ui(self)` [L118-L361]
  - `update_install_progress(self, pct, msg)` [L363-L366]
  - `hide_install_progress(self)` [L368-L369]
  - `refresh_models(self)` [L371-L413]
  - `_cleanup_remove_thread(self)` [L415-L444]
  - `closeEvent(self, event)` [L446-L448]
  - `accept(self)` [L450-L452]
  - `reject(self)` [L454-L456]
  - `remove_selected(self)` [L458-L587]
- **Functions**:
  - `_scandir_dir_size(path)` [L41-L55]
  - `format_directory_size(path)` [L58-L67] — *Return total size in MB for files under path, or a fallback string.*
  - `_stop_and_remove_runtime_env(owner, *env_names)` [L70-L83] — *Stop tracked subprocesses and remove one or more isolated runtime environments.*

### `model_install_workers.py` (286 lines)
*Radio & TV Segmenter — Model Download and Installation Background Workers.*
- **class `WhisperModelInstallWorker(QObject)`** (lines 64–177):
  *Background worker for downloading Whisper, Parakeet, and FastConformer models.*
  - `__init__(self, model_name, parent)` [L70-L73]
  - `cancel(self)` [L75-L77] — *Request cancellation of active download.*
  - `run(self)` [L79-L177] — *Execute download in background thread.*
- **class `DiarizationModelInstallWorker(QObject)`** (lines 180–264):
  *Background worker for downloading WeSpeaker ResNet34/CAM++ ONNX diarization models.*
  - `__init__(self, parent)` [L186-L188]
  - `cancel(self)` [L190-L192] — *Request cancellation of active download.*
  - `run(self)` [L194-L264] — *Execute download in background thread.*
- **class `PathRemovalWorker(QObject)`** (lines 267–286):
  *Background worker that executes filesystem/runtime removal callables off the Qt GUI thread.*
  - `__init__(self, tasks)` [L272-L275]
  - `run(self)` [L277-L286]
- **Functions**:
  - `get_diarization_model_dir()` [L36-L44] — *Return canonical directory for WeSpeaker ONNX diarization models.*
  - `is_diarization_model_available()` [L47-L61] — *Check if a valid WeSpeaker ONNX model is present in candidate directories.*

### `model_management.py` (695 lines)
*Radio & TV Segmenter v1.1.1 — model management responsibilities.*
- **class `_DummyTranslationWorker`** (lines 27–40):
  - `model_root(cls, variant)` [L29-L31]
  - `model_dir(cls, from_code, to_code, variant)` [L34-L35]
  - `model_is_installed(cls, from_code, to_code, variant)` [L38-L40]
- **class `ModelManagementMixin`** (lines 77–695):
  - `model_cache_candidates(self, model_name)` [L78-L165] — *Return all potential candidate directories where model weights might be stored.*
  - `model_cache_path(self, model_name)` [L167-L179]
  - `is_whisper_model_available(self, model_name)` [L181-L201]
  - `refresh_whisper_model_chooser(self)` [L203-L217]
  - `current_whisper_model(self)` [L219-L224]
  - `update_whisper_model_tooltip(self)` [L226-L232]
  - `set_whisper_model_from_ui(self, index)` [L234-L248]
  - `translation_model_display_name(self, variant)` [L250-L252]
  - `translation_model_root(self, variant)` [L254-L255]
  - `refresh_translation_model_chooser(self)` [L257-L267]
  - `set_translation_model_from_ui(self, index)` [L269-L278]
  - `prompt_translation_model(self)` [L280-L288]
  - `open_model_cleanup_dialog(self)` [L290-L302] — *Unified local model manager for Whisper and OPUS-MT models.*
  - `purge_all_data_action(self, parent_widget, on_complete)` [L304-L411] — *Purge all downloaded AI models, log files, updater cache, and translation runtimes.*
  - `open_translation_model_manager(self)` [L413-L415]
  - `install_whisper_model_for_manager(self, model_name, dialog)` [L417-L445]
  - `cancel_model_installation(self)` [L447-L461]
  - `_on_model_install_progress(self, percent, message)` [L463-L473]
  - `_install_whisper_model_background(self, model_name)` [L475-L513]
  - `_model_install_finished(self, error)` [L515-L516]
  - `_model_install_thread_finished(self)` [L518-L572]
  - `_poll_model_install(self, dialog)` [L574-L576]
  - `install_diarization_model_for_manager(self, dialog)` [L578-L606] — *Install or repair the WeSpeaker ResNet34 ONNX diarization voice embedding model.*
  - `install_translation_models_for_manager(self, from_code, to_code, variant, dialog)` [L608-L669] — *Install an OPUS-MT model through the translation plugin's isolated runtime.*
  - `_translation_manager_install_finished(self, from_code, to_code, variant, dialog)` [L672-L685]
  - `_translation_manager_install_error(self, message, dialog)` [L687-L695]
- **Functions**:
  - `_translation_worker_class()` [L43-L53] — *Load translation implementation dynamically without hard-importing from plugins.*
  - `_translation_plugin_installed(self)` [L55-L61]

### `playback_controller.py` (761 lines)
*Radio & TV Story Segmenter — Media Player Transport & Playback Controller.*
- **class `PlaybackControllerMixin`** (lines 25–761):
  *Provides audio/video media player transport, scrubbing, and fade controls.*
  - `is_video_file(self, path)` [L28-L33]
  - `_ensure_video_preview_dialog(self)` [L35-L64] — *Lazily initialize the floating video preview dialog and video sink widget.*
  - `update_video_preview_state(self)` [L66-L77]
  - `toggle_video_preview(self, checked)` [L79-L105]
  - `handle_scrub_position(self, seconds)` [L107-L110]
  - `execute_scrub_seek(self)` [L112-L119]
  - `eventFilter(self, watched, event)` [L121-L414]
  - `_is_text_entry_focused(self)` [L416-L431] — *Return True if a text entry widget or editable transcript currently has focus.*
  - `_matches_shortcut(self, event, action_id, default_seq)` [L433-L482] — *Return True if key event matches user configured shortcut for action_id.*
  - `_toggle_follow_playhead(self)` [L484-L502] — *Toggle automatic timeline/script scrolling following the audio playhead.*
  - `mark_story_start_point(self)` [L504-L518] — *Mark start point at current playhead position.*
  - `mark_story_end_point(self)` [L520-L537] — *Mark end point at current playhead position and create story if valid range.*
  - `get_segment_index_at_time(self, target_time)` [L539-L547] — *Find transcript segment index active at target_time.*
  - `split_current_segment_at_playhead(self)` [L549-L554] — *Split the transcript segment active at current playhead position.*
  - `merge_current_segment_with_next(self)` [L556-L563] — *Merge the transcript segment active at current playhead with following segment.*
  - `set_skip_seconds_from_ui(self, value)` [L565-L575]
  - `set_playback_rate(self, rate)` [L577-L589]
  - `toggle_play(self)` [L591-L620]
  - `stop_audio(self)` [L622-L632]
  - `seek_to(self, seconds)` [L634-L648]
  - `seek_relative(self, delta_seconds)` [L650-L656]
  - `audio_position_changed(self, position)` [L658-L665]
  - `get_fade_volume_factor_at_time(self, t)` [L667-L710] — *Calculate the real-time audio volume fade factor [0.0, 1.0] for position `t`.*
  - `update_realtime_fade_volume(self)` [L712-L751] — *Modulate QAudioOutput volume in real-time according to story fade envelopes.*
  - `_on_fade_timer_tick(self)` [L753-L755]
  - `audio_duration_changed(self, duration)` [L757-L761]

### `playback_preferences.py` (1042 lines)
*Radio & TV Story Segmenter — Playback Preferences & Application Facade.*
- **Public Exports (`__all__`)**: PlaybackPreferencesMixin, RestoreSelectedSettingsDialog, ThemePreferencesMixin, PlaybackControllerMixin, PreferencesDialogMixin, PreferencesResetMixin, ProjectStateMixin
- **class `PlaybackPreferencesMixin(ThemePreferencesMixin, PlaybackControllerMixin, PreferencesDialogMixin, ProjectStateMixin)`** (lines 52–1042):
  *Aggregates all playback, preferences, styling, and application lifecycle mixins.*
  - `_install_diagnostic_logging(self)` [L55-L182] — *Install startup-safe diagnostics that never depend on the GUI widgets.*
  - `export_activity_log(self)` [L184-L217] — *Export session activity log entries to a timestamped plain-text file.*
  - `log_activity(self, action_text, mark_dirty)` [L219-L266]
  - `handle_activity_click(self, item)` [L268-L271]
  - `restore_snapshot(self, index)` [L273-L312]
  - `clear_activity_log(self)` [L314-L317]
  - `_find_all_transcript_matches(self, query)` [L319-L345]
  - `_on_transcript_search_text_changed(self, text)` [L347-L388] — *Update auto-highlights and match count badge in real time as search query changes.*
  - `_resolve_transcript_time_at_pos(self, sel_start, sel_end)` [L390-L426] — *Resolve the audio timestamp (seconds) corresponding to a transcript char span.*
  - `_seek_playhead_to_search_match(self, sel_start, sel_end, *, explicit_step)` [L428-L449] — *Move timeline playhead to a search match without auto-starting playback.*
  - `_sync_search_match_ui(self, scroll_to_match, explicit_step)` [L451-L491]
  - `trigger_find_next(self)` [L493-L523] — *Find Next shortcut (Ctrl+G) handler: advances to next search match in transcript.*
  - `trigger_find_prev(self)` [L525-L555] — *Find Previous shortcut (Ctrl+Shift+G) handler: retreats to previous search match in transcript.*
  - `_exit_inline_transcript_search(self)` [L557-L604] — *Exit focus from Standard View's inline transcript search box back to the transcript/timeline.*
  - `open_diagnostic_log_folder(self)` [L606-L621]
  - `open_user_documentation(self, guide_id)` [L623-L642] — *Display the in-app User Guides & Documentation dialog.*
  - `show_about_dialog(self)` [L644-L702]
  - `check_for_updates(self, interactive)` [L704-L715] — *Open the Check for Updates dialog to query GitHub releases and install updates.*
  - `trigger_silent_update_check(self)` [L717-L744] — *Perform a background update check without showing UI unless an update is found.*
  - `setup_audio_device_monitor(self)` [L746-L764] — *Watch OS audio output device changes (e.g. plugging in headphones) and hot-swap cleanly.*
  - `_on_system_audio_outputs_changed(self)` [L766-L774] — *Debounce rapid OS audio device connect/disconnect notifications before re-binding.*
  - `_apply_debounced_audio_output_change(self)` [L776-L797]
  - `apply_audio_output_device(self, device_name, volume)` [L799-L835] — *Apply selected audio output device and volume to Standard View and Story Builder players.*
  - `show_licenses_dialog(self)` [L837-L876]
  - `on_expected_speakers_changed(self, value)` [L878-L889] — *Kept as a public hook in case a future toolbar control adjusts the expected-speakers hint directly.*
  - `on_diarization_sensitivity_changed(self, value)` [L891-L902] — *Public hook for adjusting speaker separation sensitivity.*
  - `update_auto_save_timer(self)` [L904-L908]
  - `prompt_set_whisper_model(self)` [L910-L913]
  - `prompt_set_skip_seconds(self)` [L915-L929]
  - `prompt_set_auto_detect_thresholds(self)` [L931-L998]
  - `prompt_set_auto_save(self)` [L1000-L1018]
  - `trigger_auto_save(self)` [L1020-L1042]

### `plugin_base.py` (235 lines)
*Radio & TV Segmenter — Plugin Base Interfaces and Manifest.*
- **class `PluginManifest`** (lines 11–63):
  *Metadata describing a plugin, parsed from manifest.json.*
  - `from_dict(cls, data)` [L33-L53]
  - `from_file(cls, path)` [L56-L63]
- **class `BasePlugin`** (lines 66–186):
  *Base class for all Radio & TV Segmenter plugins.*
  - `__init__(self, manifest, app)` [L77-L80]
  - `id(self)` [L83-L84]
  - `name(self)` [L87-L88]
  - `version(self)` [L91-L92]
  - `is_enabled(self)` [L95-L96]
  - `get_enabled(self)` [L98-L99]
  - `set_enabled(self, enabled)` [L101-L108]
  - `on_load(self)` [L110-L114] — *Called immediately after the plugin module is loaded.*
  - `on_unload(self)` [L116-L118] — *Called when plugin is about to be unloaded or application closes.*
  - `on_enable(self)` [L120-L122] — *Called when the user enables the plugin.*
  - `on_disable(self)` [L124-L126] — *Called when the user disables the plugin.*
  - `get_file_open_actions(self)` [L128-L130] — *Return list of (Action Label, callback_function) for top Media Input section of File menu.*
  - `get_remote_open_actions(self)` [L132-L134] — *Return list of (Action Label, callback_function) for File > Open Remote Episode submenu.*
  - `get_cache_maintenance_actions(self)` [L136-L138] — *Return list of (Button Label, callback(parent_dialog)) for Manage Cached Remote Media dialog.*
  - `can_redownload_remote_source(self, source_meta)` [L140-L142] — *Return True if this plugin can re-download the given remote_media_source record.*
  - `redownload_remote_source(self, source_meta, parent)` [L144-L146] — *Re-download an archived remote media source and return its local Path, or None if cancelled.*
  - `get_export_actions(self)` [L148-L150] — *Return list of (Action Label, callback_function) for Export menu.*
  - `get_export_destinations(self)` [L152-L154] — *Return list of ExportDestination providers to embed into UnifiedExportDialog.*
  - `get_tools_actions(self)` [L156-L158] — *Return list of (Action Label, callback_function) for Tools menu.*
  - `get_story_actions(self, story)` [L160-L162] — *Return list of (Action Label, callback_function) for story context menu.*
  - `create_story_metadata_widget(self, parent)` [L164-L166] — *Return a QWidget to be embedded into the Stories panel for metadata editing, or None.*
  - `on_story_selected(self, story)` [L168-L170] — *Called when active story selection changes in the main editor.*
  - `get_preferences_widget(self, parent)` [L172-L174] — *Return a QWidget to be embedded into the Preferences dialog, or None.*
  - `save_preferences(self, widget)` [L176-L178] — *Called when the user saves the Preferences dialog.*
  - `on_project_loaded(self, project_data)` [L180-L182] — *Called when an .rtvs project is loaded. Allows reading plugin metadata.*
  - `on_project_saving(self, project_data)` [L184-L186] — *Called before an .rtvs project is saved. Allows injecting plugin metadata.*
- **class `ExportDestination`** (lines 189–235):
  *Base class for plugin-provided export destinations in UnifiedExportDialog.*
  - `__init__(self, id, title, description, icon, button_label)` [L192-L205]
  - `create_widget(self, parent, main_window)` [L207-L209] — *Create the configuration and preview widget embedded into the destination tab.*
  - `on_scope_changed(self, scope, stories)` [L211-L213] — *Called when export scope changes in the dialog (full, selected, all).*
  - `apply_show_profile(self, profile, *, only_if_empty)` [L215-L223] — *Apply optional show-level defaults from a Unified Show Profile.*
  - `validate(self)` [L225-L227] — *Validate destination settings before export begins. Returns (ok, error_msg).*
  - `get_export_data(self)` [L229-L231] — *Collect export parameters to include in the final dialog result.*
  - `execute_export(self, main_window, export_data, progress_dialog)` [L233-L235] — *Execute the export action for this destination.*

### `plugins/__init__.py` (6 lines)
*Radio & TV Segmenter — Plugin Architecture Package.*
- **Public Exports (`__all__`)**: BasePlugin, PluginManifest

### `plugins/base.py` (6 lines)
*Radio & TV Segmenter — Plugin Base Interfaces and Manifest (Facade).*
- **Public Exports (`__all__`)**: PluginManifest, BasePlugin, ExportDestination

### `plugins/github_dialog.py` (641 lines)
*GitHub plugins browser and installer dialog with multi-selection.*
- **class `GitHubPluginsDialog(QDialog)`** (lines 41–638):
  *Browses, downloads, installs, and manages add-ons directly from GitHub releases with multi-selection.*
  - `__init__(self, manager, parent)` [L44-L60]
  - `setup_ui(self)` [L62-L165]
  - `_has_active_worker(self)` [L167-L176]
  - `fetch_plugins(self)` [L178-L186]
  - `on_plugins_fetched(self, success, catalog, note)` [L188-L195]
  - `render_table(self)` [L197-L295]
  - `update_all_available_plugins(self)` [L297-L332] — *Finds all installed plugins with available updates and updates them in batch.*
  - `select_all_plugins(self)` [L334-L337]
  - `deselect_all_plugins(self)` [L339-L342]
  - `get_selected_items(self)` [L344-L362] — *Returns list of plugin items that are either checked or part of extended row selection.*
  - `on_selection_changed(self)` [L364-L388]
  - `download_and_install_plugin(self, item)` [L390-L413]
  - `download_selected_plugins(self)` [L415-L447]
  - `on_batch_download_finished(self, succeeded, failed, errors)` [L449-L476]
  - `enable_selected_plugins(self)` [L478-L495]
  - `disable_selected_plugins(self)` [L497-L514]
  - `uninstall_selected_plugins(self)` [L516-L536]
  - `on_download_progress(self, percent, msg)` [L538-L540]
  - `on_download_finished(self, success, file_path, error_msg, plugin_name, plugin_id)` [L542-L576]
  - `toggle_plugin(self, plugin_id, enable)` [L578-L586]
  - `uninstall_plugin(self, plugin_id, plugin_name)` [L588-L600]
  - `_cleanup_workers(self)` [L602-L626]
  - `accept(self)` [L628-L630]
  - `reject(self)` [L632-L634]
  - `closeEvent(self, event)` [L636-L638]

### `plugins/installer_workers.py` (326 lines)
*Background QThread workers for querying, downloading, and batch installing official plugins.*
- **class `GitHubPluginsWorker(QThread)`** (lines 91–151):
  *Fetches list of available plugins from GitHub release assets and official catalog.*
  - `__init__(self, repo, parent)` [L95-L97]
  - `run(self)` [L99-L151]
- **class `GitHubDownloadWorker(QThread)`** (lines 154–216):
  *Downloads an add-on package in background with progress updates.*
  - `__init__(self, download_url, local_dest, fallback_local_addon, parent)` [L159-L164]
  - `cancel(self)` [L166-L167]
  - `run(self)` [L169-L216]
- **class `GitHubBatchDownloadWorker(QThread)`** (lines 219–326):
  *Downloads and installs a batch of add-on packages in sequence with progress updates.*
  - `__init__(self, items, manager, enable_after, parent)` [L224-L229]
  - `cancel(self)` [L231-L232]
  - `run(self)` [L234-L326]
- **Functions**:
  - `_bundled_plugin_version(plugin_id)` [L24-L38] — *Resolve the actual manifest version of a bundled official plugin (Lazy Catch-Up compatible).*
  - `_parse_asset_version(asset_name, fallback_tag)` [L41-L46] — *Extract the plugin-specific version embedded in an asset filename, falling back to the release tag.*
  - `get_official_plugins_catalog(repo)` [L49-L88] — *Returns the base catalog of official plugins for the repository using each plugin's manifest version.*

### `plugins/manager.py` (728 lines)
*Radio & TV Segmenter — Plugin Manager and Discovery Engine.*
- **Public Exports (`__all__`)**: PluginManager, PluginManagerDialog, GitHubPluginsDialog, GitHubPluginsWorker, GitHubDownloadWorker, GitHubBatchDownloadWorker, parse_plugin_version_tuple, is_newer_plugin_version
- **class `PluginManager`** (lines 93–709):
  *Manages discovery, lifecycle, settings, and GUI injection of plugins.*
  - `__init__(self, app)` [L96-L101]
  - `get_user_plugins_dir(cls)` [L104-L114] — *Returns the user-writable plugins folder.*
  - `get_bundled_plugins_dir(cls)` [L117-L128] — *Returns the application installation plugins folder.*
  - `discover_plugins(self)` [L130-L192] — *Scans plugin directories (bundled/repository and user folder) and loads manifests of available plugins.*
  - `sync_bundled_updates(self)` [L194-L285] — *Automatically updates installed plugins in the user directory if a newer version is bundled with an app update,*
  - `ensure_packaged_addons(self)` [L287-L317] — *Ensures that all bundled directory-based plugins have up-to-date .rtvs-addon files created.*
  - `get_bundled_addons(cls)` [L320-L336] — *Returns a map of plugin_id -> Path of bundled .rtvs-addon packages.*
  - `_is_uninstalled(self, plugin_id)` [L338-L342]
  - `is_plugin_installed(self, plugin_id)` [L344-L348] — *Checks whether the plugin is installed in the system.*
  - `is_plugin_enabled(self, plugin_id)` [L350-L358]
  - `plugin_runtime(self, plugin_id)` [L360-L364]
  - `set_plugin_enabled(self, plugin_id, enabled)` [L366-L378]
  - `load_all_plugins(self)` [L380-L385] — *Discovers and instantiates all enabled plugins.*
  - `load_plugin(self, plugin_id)` [L387-L493]
  - `unload_plugin(self, plugin_id)` [L495-L502]
  - `get_export_destinations(self)` [L504-L514] — *Returns all ExportDestination objects contributed by currently enabled plugins.*
  - `uninstall_plugin(self, plugin_id)` [L517-L614] — *Uninstalls and removes a plugin completely from the system.*
  - `install_addon(self, package_path, enable, expected_sha256, load_ui)` [L616-L685] — *Installs a .rtvs-addon or .zip package into the user plugins directory.*
  - `package_addon(cls, plugin_folder, output_zip)` [L688-L709] — *Zips a plugin directory into an .rtvs-addon file.*
- **Functions**:
  - `is_valid_plugin_id(plugin_id)` [L28-L30] — *Validate that a plugin manifest ID is a safe single path segment / module identifier.*
  - `_safe_child_path(base_dir, child_name)` [L33-L44] — *Return resolved direct child path inside base_dir, or None if traversal/escape is detected.*
  - `parse_plugin_version_tuple(version_str)` [L47-L62] — *Parse plugin version string into comparable numerical components and a stability weight.*
  - `is_newer_plugin_version(new_version, current_version)` [L65-L69] — *Returns True if new_version is strictly newer than current_version.*

### `plugins/manager_dialog.py` (630 lines)
*Plugin and Add-On Manager Dialog for inspecting, enabling, and installing add-ons.*
- **class `PluginManagerDialog(QDialog)`** (lines 41–627):
  *GUI Dialog for viewing, managing, enabling, installing, and removing plugins with multi-selection.*
  - `__init__(self, manager, parent)` [L44-L52]
  - `setup_ui(self)` [L54-L165]
  - `on_download_github(self)` [L167-L178]
  - `select_all_plugins(self)` [L180-L181]
  - `deselect_all_plugins(self)` [L183-L184]
  - `get_selected_plugin_ids(self)` [L186-L199] — *Returns the list of plugin_ids selected via multi-row selection.*
  - `refresh_list(self)` [L201-L246]
  - `on_toggle_plugin(self, plugin_id, state)` [L248-L256]
  - `on_selection_changed(self)` [L258-L284]
  - `configure_selected_plugin(self)` [L286-L307]
  - `enable_selected_plugins(self)` [L309-L322]
  - `disable_selected_plugins(self)` [L324-L337]
  - `uninstall_selected_plugins(self)` [L339-L363]
  - `on_install_addon(self)` [L365-L402]
  - `check_for_plugin_updates(self)` [L404-L511] — *Checks GitHub for newer versions of installed plugins without updating the core app.*
  - `run_batch_plugin_updates(self, update_items)` [L513-L577] — *Downloads and installs a batch of plugin updates.*
  - `on_open_folder(self)` [L579-L589]
  - `_cleanup_workers(self)` [L591-L615]
  - `accept(self)` [L617-L619]
  - `reject(self)` [L621-L623]
  - `closeEvent(self, event)` [L625-L627]

### `plugins/translation/__init__.py` (9 lines)
*Language Translation Plugin for Radio & TV Segmenter.*

### `plugins/translation/plugin.py` (58 lines)
*Language Translation Plugin for Radio & TV Segmenter.*
- **class `Plugin(BasePlugin)`** (lines 14–58):
  *Translation plugin providing local language translation capabilities.*
  - `on_load(self)` [L17-L18]
  - `on_enable(self)` [L20-L30]
  - `on_disable(self)` [L32-L42]
  - `get_tools_actions(self)` [L44-L47]
  - `get_preferences_widget(self, parent)` [L49-L58]

### `plugins/translation/runtime_entry.py` (49 lines)
*CLI entry point for the isolated translation runtime.*
- **Functions**:
  - `emit(obj)` [L16-L18]
  - `main()` [L20-L46]

### `plugins/translation/support.py` (173 lines)
*Small dependency-light helpers shared by the translation plugin runtime.*
- **Functions**:
  - `configure_ssl_certificates()` [L7-L35] — *Ensure HTTPS certificate verification works seamlessly across macOS, Linux, and Windows.*
  - `get_app_data_dir()` [L43-L53]
  - `get_legacy_models_storage_dirs()` [L55-L72] — *Return historical fallback model storage directories to recognize previously downloaded models.*
  - `get_models_storage_dir()` [L74-L104]
  - `_has_required_model_files(model_dir)` [L106-L111]
  - `model_is_installed(from_code, to_code, variant)` [L113-L139] — *Check if an OPUS-MT translation model is installed on disk without loading ML libraries.*
  - `setup_runtime_environment()` [L141-L171]

### `plugins/translation/worker.py` (698 lines)
*Translation plugin worker.*
- **class `TranslationWorker(QObject)`** (lines 62–698):
  *Local OPUS-MT translation/model-management worker.*
  - `__init__(self, segments, from_code, to_code, install_if_missing, installation_only, resume_results, model_variant, status_only, status_pairs, parent, transcript, variant, device, glossary, **kwargs)` [L90-L148]
  - `model_root(cls, variant)` [L151-L152]
  - `model_dir(cls, from_code, to_code, variant)` [L155-L167]
  - `_has_required_model_files(cls, directory)` [L170-L178]
  - `_model_is_installed_in_dir(cls, directory)` [L181-L193]
  - `model_is_installed(cls, from_code, to_code, variant)` [L196-L197]
  - `model_repo(cls, from_code, to_code, variant)` [L200-L201]
  - `cancel(self)` [L203-L204]
  - `_download_file(self, repo, filename, destination, progress_start, progress_end, label, revision)` [L206-L275]
  - `_ensure_model_installed(self)` [L277-L387] — *Download a complete Hugging Face snapshot into a staging directory and publish atomically.*
  - `_get_optimal_cpu_threads(self)` [L389-L397] — *Compute optimal thread count for translation on CPU (capped to 4-8).*
  - `_ensure_ctranslate2_model(self, model_dir)` [L399-L436] — *Ensure an INT8-quantized CTranslate2 model exists in model_dir / 'ct2_int8'.*
  - `_load_local_translation(self)` [L438-L481]
  - `_translate_batches(self, engine_type, tokenizer, model_or_translator)` [L483-L657]
  - `run(self)` [L659-L698]

### `plugins/version_utils.py` (30 lines)
*Version parsing and semantic comparison utilities for the plugin system.*
- **Functions**:
  - `parse_plugin_version_tuple(version_str)` [L8-L23] — *Parse plugin version string into comparable numerical components and a stability weight.*
  - `is_newer_plugin_version(new_version, current_version)` [L26-L30] — *Returns True if new_version is strictly newer than current_version.*

### `plugins/wordpress/__init__.py` (6 lines)
*WordPress Publisher Plugin for Radio & TV Segmenter.*
- **Public Exports (`__all__`)**: Plugin

### `plugins/wordpress/authors.py` (143 lines)
*Pure-Python helpers for WordPress user and PublishPress Author ID mapping.*
- **Public Exports (`__all__`)**: count_selected_authors, expand_legacy_author_term_ids, extract_checked_author_ids, is_author_item_selected, resolve_selected_author_names
- **Functions**:
  - `_pos_int(val)` [L15-L20]
  - `_dedupe_pos_ints(values)` [L23-L31]
  - `extract_checked_author_ids(checked_authors)` [L34-L65] — *Split checked author entries into WordPress ``author_ids`` and PublishPress ``author_term_ids``.*
  - `is_author_item_selected(author, author_ids, author_term_ids)` [L68-L91] — *Return True if an author item matches the post's selected user/PublishPress term IDs.*
  - `resolve_selected_author_names(cached_authors, author_ids, author_term_ids)` [L94-L109] — *Return display names for cached author entries selected on a post.*
  - `count_selected_authors(author_ids, author_term_ids)` [L112-L117] — *Return distinct selected author count without double-counting mapped WP/PublishPress users.*
  - `expand_legacy_author_term_ids(author_ids, author_term_ids, cached_authors)` [L120-L143] — *Backfill PublishPress ``term_id`` entries when legacy project data only stored ``author_ids``.*

### `plugins/wordpress/castos.py` (725 lines)
*Seriously Simple Podcasting (Castos) integration for WordPress export.*
- **Public Exports (`__all__`)**: SS_PODCAST_AUDIO_FILE, SS_PODCAST_AUDIO_FILE_ID, SS_PODCAST_DURATION, SS_PODCAST_FILESIZE, SS_PODCAST_FEED, SS_PODCAST_EPISODE_TYPE, SS_PODCAST_SEASON, SS_PODCAST_EPISODE_NUMBER, CASTOS_META_AUDIO_FILE, CASTOS_META_AUDIO_FILE_ID, CASTOS_META_DURATION, CASTOS_META_FILESIZE, CASTOS_META_EPISODE_TYPE, CASTOS_META_SEASON, CASTOS_META_EPISODE_NUMBER, CASTOS_TAXONOMY_SERIES, CASTOS_TAXONOMY_SERIES_FALLBACK, CASTOS_SHORTCODE, CASTOS_PLAYER_BLOCK, DEFAULT_FEED_SLUG, DEFAULT_FEED_NAME, format_castos_duration, build_castos_post_meta, copy_podcast_meta, fetch_castos_feeds, sanitize_castos_feeds, setup_castos_ui, populate_castos_feeds_combo, sync_castos_to_post, load_castos_from_post
- **Functions**:
  - `format_castos_duration(seconds)` [L61-L72] — *Format duration in seconds into HH:MM:SS for podcast RSS metadata.*
  - `build_castos_post_meta(audio_url, attachment_id, duration_seconds, filesize_bytes, feed_slug, episode_type, season, episode_number)` [L75-L143] — *Build the dictionary of Seriously Simple Podcasting post meta keys.*
  - `copy_podcast_meta(target, src)` [L146-L161] — *Copy Seriously Simple Podcasting metadata fields from src to target dictionary.*
  - `fetch_castos_feeds(client)` [L164-L310] — *Query WordPress REST API for Seriously Simple Podcasting series/feeds.*
  - `sanitize_castos_feeds(feeds)` [L313-L327] — *Filter out non-podcast/author items and ensure valid feed structures.*
  - `setup_castos_ui(tab_widget, editor_layout)` [L330-L506] — *Build and insert the Castos Seriously Simple Podcasting section into the post editor layout.*
  - `populate_castos_feeds_combo(tab_widget, feeds)` [L509-L546] — *Populate the podcast feed list and combo with discovered series/feeds.*
  - `sync_castos_to_post(tab_widget, post)` [L549-L612] — *Extract Castos UI state and write into post dictionary.*
  - `load_castos_from_post(tab_widget, post)` [L615-L691] — *Set Castos UI controls from post dictionary.*

### `plugins/wordpress/client.py` (2705 lines)
*WordPress Plugin — Client, Credential Storage, and Upload Engine.*
- **class `WordPressClient`** (lines 380–1232):
  *Client for WordPress REST API using Application Passwords.*
  - `__init__(self, site_url, username, password)` [L383-L395]
  - `is_configured(self)` [L397-L404] — *Return True if site_url, username, and password are all non-empty and non-placeholder.*
  - `_get_auth(self)` [L406-L407]
  - `_ensure_canonical_base(self)` [L409-L413] — *Lazily run canonical base discovery once on the first network call (never in __init__).*
  - `_discover_canonical_base(self)` [L415-L442] — *Pre-detect canonical site URL and REST base to prevent redirect failures without leaking credentials.*
  - `_is_safe_redirect(self, current_url, next_url)` [L444-L453] — *Verify redirect does not cross domains or downgrade from HTTPS to HTTP.*
  - `_get_request(self, url, params, headers, timeout)` [L455-L487] — *Issue an HTTP GET with manual redirect protection and authentication.*
  - `_post_request(self, url, json_data, headers, timeout)` [L489-L517] — *Issue an HTTP POST with manual redirect protection to keep POST method & Auth header.*
  - `_post_multipart(self, url, path, upload_filename, mime_type, timeout)` [L519-L545] — *Issue a multipart file POST with manual redirect protection.*
  - `test_connection(self)` [L547-L571] — *Test credentials against /wp/v2/users/me or /wp/v2/posts.*
  - `get_categories(self)` [L573-L590] — *Fetch post categories from WordPress.*
  - `resolve_or_create_tag_ids(self, tags)` [L592-L713] — *Resolve tag names or integer IDs to WordPress term IDs via /wp/v2/tags.*
  - `get_authors(self)` [L715-L812] — *Fetch PublishPress Authors profiles, including guest authors without users.*
  - `upload_media(self, file_path, filename, caption, alt_text)` [L814-L903] — *Upload media using WordPress's standard multipart API, with raw fallback.*
  - `update_media_metadata(self, media_id, caption, alt_text)` [L905-L935] — *Update caption and alt_text fields on an existing WordPress Media Library attachment.*
  - `get_podcast_feeds(self)` [L937-L940] — *Fetch Seriously Simple Podcasting feeds/series or return default feed.*
  - `create_post(self, title, content, excerpt, status, category_ids, author_ids, author_term_ids, featured_media_id, meta, podcast_series, date, slug, tag_ids)` [L942-L1130] — *Create a post in WordPress.*
  - `update_post(self, post_id, content, title, excerpt, status, category_ids, featured_media_id, meta, podcast_series, author_ids, author_term_ids, date, slug, tag_ids)` [L1132-L1232] — *Update an existing post in WordPress.*
- **class `WordPressSettingsDialog(QDialog)`** (lines 1235–1514):
  *Dialog for entering and testing WordPress site credentials.*
  - `__init__(self, parent)` [L1238-L1405]
  - `_test_connection(self)` [L1407-L1437]
  - `_on_test_connection_done(self, ok, msg)` [L1439-L1450]
  - `_cleanup_workers(self)` [L1452-L1468]
  - `accept(self)` [L1470-L1472]
  - `reject(self)` [L1474-L1476]
  - `closeEvent(self, event)` [L1478-L1480]
  - `_save_settings(self)` [L1482-L1514]
- **class `WordPressPreferencesPage(QWidget)`** (lines 1531–1777):
  *Preferences page widget for WordPress integration inside the application Preferences dialog.*
  - `__init__(self, parent, app)` [L1534-L1538]
  - `setup_ui(self)` [L1540-L1678]
  - `_test_connection(self)` [L1680-L1706]
  - `_on_test_connection_done(self, ok, msg)` [L1708-L1719]
  - `_cleanup_workers(self)` [L1721-L1737]
  - `closeEvent(self, event)` [L1739-L1741]
  - `save_preferences(self, dialog)` [L1743-L1777]
- **Functions**:
  - `_get_keyring()` [L51-L57] — *Safely return keyring module if available.*
  - `_local_iso_to_gmt_iso(date_str)` [L60-L78] — *Convert an ISO-8601 local (or timezone-aware) timestamp to UTC ISO-8601.*
  - `_get_wp_fallback_cipher()` [L81-L95] — *Best-effort symmetric cipher bound to this machine, used only for*
  - `_get_wp_password(username)` [L98-L123] — *Retrieve the stored WordPress application password.*
  - `_set_wp_password(username, password)` [L126-L160] — *Store the WordPress application password securely.*
  - `format_rich_text_to_html(text, auto_link_urls, main_window)` [L163-L263] — *Format rich text, Markdown hyperlinks, and URLs into safe HTML for WordPress posts.*
  - `format_parent_episode_notice(episode_title, episode_url, template)` [L266-L304] — *Format the parent episode notice block to inject into a story post.*
  - `build_episode_stories_toc(stories)` [L307-L352] — *Build a soft card Gutenberg Table of Contents block listing all stories in the episode.*
  - `generate_wp_excerpt(text, max_words)` [L355-L365] — *Generate a clean WordPress-style post excerpt from text (standard 55 words).*
  - `is_wp_auth_error(err)` [L368-L377] — *Check if an error string or exception indicates an authentication or credential failure.*
  - `get_wp_client()` [L1520-L1528] — *Instantiate WordPressClient from stored settings if configured.*
  - `_group_segments_into_paragraphs(segments, min_words)` [L1780-L1842] — *Group consecutive segments with same speaker into natural paragraph blocks.*
  - `_build_audio_fade_filter(duration, fade_in, fade_out, fade_curve)` [L1845-L1873] — *Construct FFmpeg afade audio filter chain for story clips.*
  - `execute_wordpress_upload(main_window, client, post_title, post_excerpt, start, end, task_label, include_english, include_spanish, spanish_presentation, primary_language, author_ids, author_term_ids, category_ids, show_completion_dialog, media_filename, progress_callback, featured_image_path, parent_episode_info, link_parent_episode, parent_episode_template, parent_episode_pos, include_audio, fade_in, fade_out, fade_curve, apply_fades, accordion_pos, is_podcast, podcast_feed, podcast_feed_id, podcast_feed_ids, podcast_feeds, podcast_episode_type, podcast_season, podcast_episode_number, youtube_url, youtube_stop_at_end, youtube_placement, youtube_use_story_time, existing_post_id, replace_existing_audio_and_podcast, update_scope, post_status, publication_date, post_slug, featured_image_caption, featured_image_alt_text, custom_notice, notice_placement, save_local_mp3_dir, mp3_quality, tags, tag_ids)` [L1876-L2705] — *Extract media clip, upload to WordPress media library, and create or update a post.*

### `plugins/wordpress/episode_lookup.py` (623 lines)
*Headless WordPress episode lookup, REST parsing, slug/date helpers, and MP3 download.*
- **Public Exports (`__all__`)**: MODE_NEW_EPISODE, MODE_UPDATE_EXISTING, UPDATE_SCOPE_FULL, UPDATE_SCOPE_TRANSCRIPT_ONLY, UPDATE_SCOPE_AUDIO_ONLY, splice_wp_transcript_into_content, replace_wp_audio_in_content, extract_slug_or_id_from_url, clean_html_to_plain_excerpt, build_story_slug, normalize_wp_iso_date, format_wp_date_for_input, resolve_wp_post_from_url, download_wp_episode_audio
- **Functions**:
  - `splice_wp_transcript_into_content(existing_html, new_transcript_html)` [L28-L89] — *Replace only the transcript section of an existing WordPress post body.*
  - `replace_wp_audio_in_content(existing_html, new_media_url, new_audio_block)` [L92-L140] — *Replace only the audio source URL inside an existing WordPress post body.*
  - `extract_slug_or_id_from_url(url_or_id)` [L143-L173] — *Parse a WordPress post URL, query URL, numeric ID, or slug into (post_id, slug).*
  - `clean_html_to_plain_excerpt(raw_html)` [L176-L193] — *Convert WordPress HTML/block content into clean plain text for post excerpts.*
  - `build_story_slug(title)` [L196-L202] — *Build a clean URL-safe WordPress slug from a post title.*
  - `normalize_wp_iso_date(date_str)` [L205-L240] — *Normalize a user-entered date/time string into WordPress ISO-8601 format (YYYY-MM-DDTHH:MM:SS).*
  - `format_wp_date_for_input(iso_date)` [L243-L254] — *Format a WordPress ISO-8601 date string for compact UI display (YYYY-MM-DD HH:MM).*
  - `_extract_audio_url_from_post_payload(post, html_fallback)` [L257-L296] — *Locate the episode MP3 URL from WordPress REST metadata, enclosures, or rendered HTML.*
  - `_parse_wp_post_json(post, client, fallback_url)` [L299-L379] — *Normalize a WordPress REST post dictionary and extract Option B excerpt & audio URL.*
  - `resolve_wp_post_from_url(client, url_or_id)` [L382-L441] — *Fetch an existing WordPress post by URL, slug, or ID via the WordPress REST API.*
  - `_resolve_download_dir(main_window, target_dir)` [L444-L464] — *Choose a writable directory for downloaded WordPress episode audio files.*
  - `download_wp_episode_audio(post_info, main_window, target_dir)` [L467-L540] — *Download the MP3 file associated with an existing WordPress episode post.*
  - `_copy_fetched_post_fields(target, post_info)` [L543-L560] — *Apply normalized WordPress post metadata onto a post item or project wp_meta dict.*
  - `_populate_project_from_fetched_post(main_window, post_info)` [L563-L605] — *Store fetched WordPress post details into main_window.project_metadata for Update mode.*

### `plugins/wordpress/episode_updater.py` (66 lines)
*Backward-compatible facade for WordPress Existing Episode Lookup, Backfill Mode & MP3 Import.*
- **Public Exports (`__all__`)**: MODE_NEW_EPISODE, MODE_UPDATE_EXISTING, UPDATE_SCOPE_FULL, UPDATE_SCOPE_TRANSCRIPT_ONLY, UPDATE_SCOPE_AUDIO_ONLY, splice_wp_transcript_into_content, replace_wp_audio_in_content, extract_slug_or_id_from_url, clean_html_to_plain_excerpt, build_story_slug, normalize_wp_iso_date, format_wp_date_for_input, resolve_wp_post_from_url, download_wp_episode_audio, apply_fetched_post_to_tab, load_episode_updater_from_post, setup_wp_mode_and_date_ui, PublicationDateLineEdit, LoadWordPressEpisodeDialog, prompt_load_existing_wp_episode_dialog

### `plugins/wordpress/episode_updater_ui.py` (880 lines)
*Qt UI panels and dialog for WordPress existing episode lookup and backfill workflow.*
- **Public Exports (`__all__`)**: PublicationDateLineEdit, sync_wp_audio_checkbox_label, load_episode_updater_from_post, apply_fetched_post_to_tab, setup_wp_mode_and_date_ui, LoadWordPressEpisodeDialog, prompt_load_existing_wp_episode_dialog
- **class `LoadWordPressEpisodeDialog(QDialog)`** (lines 615–860):
  *Dialog for starting or updating a project from an existing WordPress/podcast episode URL.*
  - `__init__(self, main_window, parent)` [L618-L676]
  - `_sync_local_row_enabled(self)` [L678-L681]
  - `_on_browse_local(self)` [L683-L692]
  - `_resolve_target(self, url)` [L694-L707]
  - `_start_bg_worker(self, work_fn, on_ok, on_err)` [L709-L726]
  - `_cleanup_bg_workers(self)` [L728-L743]
  - `accept(self)` [L745-L747]
  - `reject(self)` [L749-L751]
  - `closeEvent(self, event)` [L753-L755]
  - `_resolve_target_with_client(self, url, client)` [L757-L769]
  - `_on_fetch_clicked(self)` [L771-L805]
  - `_on_load_clicked(self)` [L807-L860]
- **Functions**:
  - `_refresh_dialog_export_button(tab_widget)` [L27-L30]
  - `_is_update_mode(tab_widget)` [L33-L35]
  - `_get_current_tab_post(tab_widget)` [L38-L43]
  - `sync_wp_audio_checkbox_label(tab_widget)` [L46-L60] — *Update the Media tab audio checkbox wording so Update mode clarifies that only new Story clips upload audio.*
  - `_sync_update_scope_controls(tab_widget)` [L63-L82] — *Keep the Replace Audio checkbox aligned with the selected Update Scope.*
  - `_sync_mode_visibility(tab_widget)` [L85-L109] — *Update visibility of the Existing Episode panel and default status dropdowns.*
  - `load_episode_updater_from_post(tab_widget, post)` [L112-L156] — *Synchronize mode, URL, publication date, and status controls from project and post data.*
  - `_refresh_mode_summary_pill(tab_widget, post)` [L159-L189]
  - `_update_existing_status_label(tab_widget, post)` [L192-L210]
  - `apply_fetched_post_to_tab(tab_widget, post_info, target_idx)` [L213-L241] — *Populate tab_widget's target post (default: current or Full Episode) with fetched WP post data.*
  - `_get_configured_client(parent_widget)` [L244-L260]
  - `_attach_widget_to_target(target, widget)` [L263-L269]
  - `setup_wp_mode_and_date_ui(tab_widget, parent_section, details_parent)` [L272-L612] — *Build workflow mode toggle, existing post URL lookup, publication date, and status controls.*
  - `prompt_load_existing_wp_episode_dialog(main_window, parent)` [L866-L869] — *Launch the Load Existing WordPress Episode dialog and return True if accepted.*

### `plugins/wordpress/export_destination.py` (977 lines)
*WordPress Export Destination for UnifiedExportDialog.*
- **Public Exports (`__all__`)**: WordPressExportDestination, WordPressExportTabWidget, WordPressPostMetadataDialog, capture_video_frame, build_wp_post_items, build_episode_stories_toc, format_parent_episode_notice, is_wp_auth_error, SS_PODCAST_AUDIO_FILE, SS_PODCAST_AUDIO_FILE_ID, SS_PODCAST_DURATION, SS_PODCAST_FILESIZE, SS_PODCAST_FEED, SS_PODCAST_EPISODE_TYPE, CASTOS_SHORTCODE, CASTOS_PLAYER_BLOCK, build_castos_post_meta, format_castos_duration, fetch_castos_feeds
- **class `WordPressExportDestination(ExportDestination)`** (lines 46–839):
  *Export destination handler for WordPress REST API Draft Posts.*
  - `__init__(self, plugin)` [L49-L58]
  - `button_label(self)` [L61-L71]
  - `button_label(self, val)` [L74-L75]
  - `get_export_button_label(self)` [L77-L78]
  - `widget(self)` [L81-L82]
  - `widget(self, val)` [L85-L86]
  - `create_widget(self, parent, main_window)` [L88-L90]
  - `_ensure_tab_widget(self)` [L92-L108] — *Defensive resolver to bind tab_widget from cached dialog entries if unlinked.*
  - `on_scope_changed(self, scope, stories)` [L110-L117]
  - `apply_show_profile(self, profile, *, only_if_empty)` [L119-L126]
  - `validate(self)` [L128-L164]
  - `get_export_data(self)` [L166-L201]
  - `run_preflight(self, parent)` [L203-L223] — *Run the non-blocking pre-flight checklist before closing the export dialog.*
  - `execute_export(self, main_window, export_data, progress_dialog)` [L225-L839]
- **class `WordPressPostMetadataDialog(QDialog)`** (lines 842–939):
  *Full-featured WordPress post & story metadata editor dialog.*
  - `__init__(self, parent, main_window, target_story_index)` [L845-L901]
  - `_on_save_clicked(self)` [L903-L908]
  - `_on_close_clicked(self)` [L910-L912]
  - `_on_save_and_close(self)` [L914-L915]
  - `done(self, r)` [L917-L927]
  - `closeEvent(self, event)` [L929-L939]

### `plugins/wordpress/plugin.py` (105 lines)
*WordPress Publisher Plugin for Radio & TV Segmenter.*
- **Public Exports (`__all__`)**: Plugin, WordPressPublishDialog, WordPressPublishWorker, capture_video_frame
- **class `Plugin(BasePlugin)`** (lines 17–97):
  *WordPress Plugin implementation hooking into RTVS.*
  - `__init__(self, manifest, app)` [L20-L21]
  - `on_load(self)` [L23-L24]
  - `get_export_destinations(self)` [L26-L28]
  - `get_file_open_actions(self)` [L30-L33]
  - `get_remote_open_actions(self)` [L35-L38]
  - `can_redownload_remote_source(self, source_meta)` [L40-L41]
  - `redownload_remote_source(self, source_meta, parent)` [L43-L56]
  - `get_export_actions(self)` [L58-L61]
  - `open_load_existing_episode_dialog(self)` [L63-L65]
  - `get_story_actions(self, story)` [L67-L71]
  - `create_story_metadata_widget(self, parent)` [L73-L75]
  - `on_story_selected(self, story)` [L77-L78]
  - `get_preferences_widget(self, parent)` [L80-L82]
  - `open_publish_dialog(self, parent, story)` [L84-L86]
  - `open_post_metadata_dialog(self, parent, story)` [L88-L97]

### `plugins/wordpress/pub_date_picker.py` (341 lines)
*Non-focus-stealing click-to-drop-down calendar & time picker for WordPress publication dates.*
- **Public Exports (`__all__`)**: PublicationDateLineEdit
- **class `_PublicationDatePickerPopup(QFrame)`** (lines 50–274):
  *Frameless, non-focus-stealing calendar and 24-hour time dropdown for PublicationDateLineEdit.*
  - `__init__(self, anchor, parent)` [L53-L110]
  - `sync_from_text(self, raw_text)` [L112-L129] — *Align calendar and time widgets to `raw_text`, or today's date/time when blank.*
  - `_apply_selected_datetime(self)` [L131-L142]
  - `_on_date_clicked(self, qdate)` [L144-L151]
  - `_on_date_activated(self, qdate)` [L153-L155]
  - `_on_time_changed(self, *_args)` [L157-L159]
  - `_on_now_clicked(self)` [L161-L169]
  - `_on_clear_clicked(self)` [L171-L175]
  - `_on_done_clicked(self)` [L177-L180]
  - `_install_filters(self)` [L182-L192]
  - `_remove_filters(self)` [L194-L209]
  - `show_for_anchor(self)` [L211-L238] — *Position below (or above if needed) the anchor QLineEdit without stealing focus.*
  - `hideEvent(self, event)` [L240-L242]
  - `keyPressEvent(self, event)` [L244-L251]
  - `eventFilter(self, obj, event)` [L253-L274]
- **class `PublicationDateLineEdit(QLineEdit)`** (lines 277–338):
  *Editable QLineEdit that opens a non-intrusive calendar/time dropdown on click.*
  - `__init__(self, parent)` [L280-L291]
  - `_ensure_popup(self)` [L293-L296]
  - `open_picker(self)` [L298-L304] — *Open the calendar/time dropdown anchored to this input without stealing focus.*
  - `close_picker(self)` [L306-L309] — *Close the dropdown if currently open.*
  - `_on_text_edited_sync_popup(self, text)` [L311-L313]
  - `mousePressEvent(self, event)` [L315-L318]
  - `keyPressEvent(self, event)` [L320-L338]
- **Functions**:
  - `_is_qt_valid(obj)` [L23-L32] — *Return False when `obj` is None or its underlying C++ Qt object was deleted.*
  - `_is_widget_or_descendant(candidate, ancestor)` [L35-L47] — *Return True if `candidate` is `ancestor` or nested beneath it in the widget tree.*

### `plugins/wordpress/wordpress_dialog.py` (28 lines)
*Backward-compatible facade for legacy WordPress dialog imports.*
- **Public Exports (`__all__`)**: WordPressExportTabWidget, WordPressPostMetadataDialog, capture_video_frame, generate_wp_excerpt
- **Functions**:
  - `generate_wp_excerpt(transcript_words, start_t, end_t)` [L15-L20] — *Legacy wrapper preserving the historical `(transcript_words, start_t, end_t)` signature.*

### `plugins/wordpress/wp_completion_dialog.py` (175 lines)
*Completion and error summary dialogs for WordPress exports.*
- **Functions**:
  - `open_exports_folder(folder_path)` [L12-L22] — *Open the local Exports directory in the system file manager.*
  - `show_wordpress_export_summary(parent_widget, main_window, tab_widget, site_url, created_posts, failed_posts, total_posts, saved_local_mp3_paths, local_mp3_dir, cached_entry)` [L25-L175] — *Display WordPress export completion, partial-error, or failure dialogs.*

### `plugins/wordpress/wp_metadata_ui.py` (43 lines)
*UI helper for populating WordPress author, category, and podcast feed lists.*
- **Functions**:
  - `apply_wp_metadata_lists(tab, categories, authors, podcast_feeds)` [L10-L43] — *Populate author, category, and Castos feed widgets from metadata dicts.*

### `plugins/wordpress/wp_post_builder.py` (480 lines)
*Post item builder, transcript slicing, and video frame extraction for WordPress export.*
- **Functions**:
  - `capture_video_frame(video_path, timestamp, output_path, timeout)` [L19-L62] — *Capture a single frame from video at timestamp using ffmpeg.*
  - `get_primary_text_slice(main_window, primary_lang, st_start, st_end)` [L65-L94] — *Extract transcript or translated text for the specified time slice.*
  - `build_wp_post_items(main_window, scope, primary_lang, existing_items, include_full_episode)` [L97-L455] — *Build the list of WordPress post definitions according to the export scope.*
  - `sync_featured_image_meta(wp_meta, post, container_meta)` [L458-L480] — *Persist featured image path, mode, user-set flag, caption, alt text, and frame position.*

### `plugins/wordpress/wp_preflight.py` (656 lines)
*Non-blocking pre-flight checklist and MP3 filename helpers for WordPress export.*
- **class `PreFlightItem`** (lines 47–55):
  *Single actionable item flagged by the WordPress pre-flight checklist.*
- **class `WordPressPreFlightDialog(QDialog)`** (lines 430–566):
  *Compact non-blocking pre-flight checklist shown before WordPress upload.*
  - `__init__(self, items, *, on_fix_action, on_refresh, parent)` [L433-L508]
  - `_rebuild_cards(self)` [L510-L558]
  - `_handle_fix(self, item)` [L560-L566]
- **Functions**:
  - `is_wp_preflight_enabled(settings)` [L58-L64] — *Return True if the WordPress pre-flight checklist is enabled in preferences.*
  - `set_wp_preflight_enabled(enabled, settings)` [L67-L70] — *Persist whether the WordPress pre-flight checklist should be shown.*
  - `resolve_wp_mp3_filename(custom_filename, post_title, *, is_parent_episode, post_index, total_posts, used_filenames)` [L73-L120] — *Resolve the upload & local-copy MP3 filename for a WordPress post.*
  - `is_generic_speaker_label(label)` [L123-L128] — *Return True if *label* looks like an unrenamed default diarization label.*
  - `_speaker_sort_key(name)` [L131-L133]
  - `find_generic_speakers_in_posts(main_window, posts)` [L136-L193] — *Return sorted list of unrenamed generic speaker labels present in exported posts.*
  - `_post_has_featured_image(post)` [L196-L200]
  - `_will_upload_audio(export_data, posts)` [L203-L210]
  - `_get_effective_id3_tags(main_window)` [L213-L234] — *Return project ID3 tags, falling back to existing tags on a source .mp3 file.*
  - `evaluate_wp_preflight(main_window, export_data, ordered_posts)` [L237-L372] — *Evaluate WordPress export settings and return only missed/notable checklist items.*
  - `apply_preflight_local_mp3_fix(export_data, *, tab_widget, settings)` [L375-L406] — *Switch 'Save local MP3 copy' from 'none' to the best matching scope mode.*
  - `apply_preflight_draft_fix(export_data, *, tab_widget)` [L409-L427] — *Switch newly published WordPress targets back to Draft status.*
  - `run_wp_preflight_check(main_window, export_data, *, tab_widget, parent, settings)` [L569-L656] — *Run the non-blocking WordPress pre-flight check.*

### `plugins/wordpress/wp_publish_dialog.py` (638 lines)
*WordPress single-story publish dialog with featured image and notice options.*
- **Public Exports (`__all__`)**: WordPressPublishDialog
- **class `WordPressPublishDialog(QDialog)`** (lines 46–632):
  *Publish a story or project to WordPress with featured image selection.*
  - `__init__(self, plugin, parent, story)` [L49-L64]
  - `_resolve_spellcheck_context(self)` [L66-L69]
  - `setup_ui(self)` [L71-L286]
  - `load_custom_text_settings(self)` [L288-L301] — *Load persistent custom text defaults from application settings.*
  - `save_custom_text_defaults(self)` [L303-L309] — *Save active custom text, placement, and exclusion settings as persistent defaults.*
  - `load_metadata(self)` [L311-L348]
  - `_set_preview_image(self, image_path)` [L350-L358]
  - `do_capture_frame(self)` [L360-L388]
  - `_on_publish_frame_captured(self, gen, _idx, pos, out_path, ok)` [L390-L401]
  - `on_image_mode_changed(self)` [L403-L419]
  - `on_browse_image(self)` [L421-L431]
  - `on_configure_credentials(self)` [L433-L438]
  - `on_publish(self)` [L440-L535]
  - `on_publish_finished(self, success, msg, post_data)` [L537-L572]
  - `_cleanup_workers(self)` [L574-L620]
  - `accept(self)` [L622-L624]
  - `reject(self)` [L626-L628]
  - `closeEvent(self, event)` [L630-L632]

### `plugins/wordpress/wp_show_profile.py` (292 lines)
*WordPress Show Profile sparse default resolution and application helpers.*
- **Public Exports (`__all__`)**: apply_wp_show_profile_to_posts, apply_wp_show_profile_to_tab, resolve_wp_author_ids, resolve_wp_category_ids, resolve_wp_podcast_feeds
- **Functions**:
  - `resolve_wp_category_ids(wp_cfg, cached_categories)` [L13-L51] — *Resolve WordPress category IDs from profile IDs and/or category names.*
  - `resolve_wp_author_ids(wp_cfg, cached_authors)` [L54-L105] — *Resolve WordPress `(author_ids, author_term_ids)` from profile IDs and/or names.*
  - `resolve_wp_podcast_feeds(wp_cfg, cached_feeds)` [L108-L157] — *Resolve `(podcast_feed_ids, podcast_feeds_slugs)` from profile config.*
  - `apply_wp_show_profile_to_posts(post_items, profile, *, cached_categories, cached_authors, cached_feeds, only_if_empty)` [L160-L252] — *Sparsely apply WordPress defaults from `profile` onto `post_items` in place.*
  - `apply_wp_show_profile_to_tab(tab_widget, profile, *, only_if_empty)` [L255-L283] — *Apply Show Profile WordPress defaults to a live `WordPressExportTabWidget`.*

### `plugins/wordpress/wp_tab_widget.py` (1159 lines)
*WordPress export tab configuration widget and preview controller.*
- **class `WordPressExportTabWidget(QWidget)`** (lines 43–1158):
  *Configuration and preview panel for WordPress Draft Posts.*
  - `__init__(self, parent, main_window, metadata_editor_mode)` [L55-L76]
  - `_setup_ui(self)` [L78-L79]
  - `_on_wp_include_audio_toggled(self, checked)` [L81-L118]
  - `_update_wp_conn_status(self)` [L120-L128]
  - `_open_wp_settings(self)` [L130-L134]
  - `_filter_authors_list(self, text)` [L136-L140]
  - `_filter_categories_list(self, text)` [L142-L146]
  - `_sync_to_proj(self, idx)` [L148-L150]
  - `_on_title_edited(self, text)` [L152-L165]
  - `_on_excerpt_edited(self)` [L167-L172]
  - `_on_wp_mp3_filename_edited(self, text)` [L174-L178]
  - `_auto_generate_current_excerpt(self)` [L180-L188]
  - `_autofill_all_excerpts(self)` [L190-L201]
  - `_on_author_item_changed(self, item)` [L203-L211]
  - `_sync_categories_to_all_stories(self, cat_ids)` [L213-L220] — *Copy category_ids to every Story item in wp_post_items without altering Full Episode.*
  - `_on_cats_apply_all_stories_toggled(self, checked)` [L222-L229]
  - `_on_category_item_changed(self, item)` [L231-L240]
  - `_clear_current_authors(self)` [L242-L248]
  - `_clear_current_categories(self)` [L250-L258]
  - `_get_selected_story_indices(self)` [L260-L264]
  - `_apply_authors_to_selected_stories(self)` [L266-L267]
  - `_apply_categories_to_selected_stories(self)` [L269-L270]
  - `_apply_thumbnails_to_selected_stories(self)` [L272-L273]
  - `_bulk_apply_to_selected(self, *keys)` [L275-L307]
  - `_apply_authors_to_all_posts(self)` [L309-L310]
  - `_apply_categories_to_all_posts(self)` [L312-L313]
  - `_apply_thumbnails_to_all_posts(self)` [L315-L316]
  - `_bulk_apply_to_all(self, *keys)` [L318-L337]
  - `_apply_podcast_to_selected_stories(self)` [L339-L369]
  - `_apply_podcast_to_all_posts(self)` [L371-L386]
  - `_sync_post_to_project(self, idx, log_reason)` [L388-L488]
  - `save_all_posts_to_project(self)` [L490-L523] — *Persist all post metadata and export options back into stories and project_metadata.*
  - `get_sidebar_decorations(self)` [L525-L527]
  - `_notify_export_sidebar_decorations(self)` [L529-L534]
  - `_update_post_list_item_label(self, idx)` [L536-L546]
  - `_on_wp_post_selection_changed(self, row)` [L548-L551]
  - `_seek_main_timeline_to_post(self, post_index)` [L553-L596] — *Move the main timeline playhead to the selected story's start time without starting playback.*
  - `_on_wp_post_double_clicked(self, item)` [L598-L603]
  - `_get_editor_checked_authors(self)` [L605-L613]
  - `_set_editor_checked_authors(self, author_ids, author_term_ids)` [L615-L622]
  - `_get_editor_checked_categories(self)` [L624-L632]
  - `_set_editor_checked_categories(self, cat_ids)` [L634-L642]
  - `_get_wp_post_bounds(self, post_index)` [L644-L653]
  - `_sync_wp_slider_to_pos(self, pos)` [L655-L665]
  - `_on_wp_slider_value_changed(self, val)` [L667-L676]
  - `_on_wp_scrub_timer_timeout(self)` [L678-L696]
  - `_on_wp_frame_captured_async(self, gen, idx, pos, out_path, ok)` [L698-L712]
  - `_on_wp_step(self, delta_secs)` [L714-L722]
  - `_on_wp_sync_playhead(self)` [L724-L731]
  - `_load_post_editor_state(self, index)` [L733-L774]
  - `_on_wp_tags_changed(self, text)` [L776-L787]
  - `_on_wp_thumb_mode_changed(self)` [L789-L790]
  - `_on_wp_thumb_meta_changed(self)` [L792-L799]
  - `_capture_wp_frame(self, pos, user_initiated)` [L801-L858]
  - `_on_wp_browse_thumb(self)` [L860-L882]
  - `_cleanup_temp_files(self)` [L884-L893] — *Purge temporary frame grabs and preview images.*
  - `_detach_running_worker(self, worker)` [L895-L912] — *Keep a still-running QThread alive after widget teardown until OS exit.*
  - `_stop_bg_worker(self, attr, wait_ms)` [L914-L936]
  - `cleanup(self)` [L938-L972] — *Stop timers, background thumbnail/metadata workers, and clean up temp files.*
  - `closeEvent(self, event)` [L974-L976]
  - `select_full_episode(self)` [L978-L987]
  - `select_story_index(self, story_idx)` [L989-L998]
  - `rebuild_post_items(self, scope)` [L1000-L1072]
  - `_apply_wp_metadata_lists(self, categories, authors, podcast_feeds)` [L1074-L1076]
  - `_start_wp_metadata_fetch(self, client, test_conn, feeds_only, notify)` [L1078-L1117]
  - `_populate_wp_export_metadata(self, force_refresh)` [L1119-L1139]
  - `_prompt_wp_credentials(self, title, message)` [L1141-L1144]
  - `_refresh_castos_feeds(self)` [L1146-L1151]
  - `_refresh_wp_metadata(self)` [L1153-L1158]

### `plugins/wordpress/wp_thumb_ui.py` (414 lines)
*UI presentation controller for WordPress Featured Image controls and preview.*
- **Public Exports (`__all__`)**: ClickableThumbnailLabel, FeaturedImageLightboxDialog, set_preview_pixmap, clear_preview_pixmap, open_featured_image_preview, load_featured_image_from_post, on_featured_image_mode_changed, on_youtube_thumbnail_fetched
- **class `ClickableThumbnailLabel(QLabel)`** (lines 21–59):
  *QLabel preview that opens a full-size preview dialog when clicked.*
  - `__init__(self, text, parent)` [L26-L29]
  - `set_full_image(self, image_path, source_description)` [L31-L38]
  - `clear_full_image(self)` [L40-L44]
  - `full_image_path(self)` [L46-L47]
  - `mousePressEvent(self, event)` [L49-L59]
- **class `FeaturedImageLightboxDialog(QDialog)`** (lines 62–134):
  *Lightweight resizable modal lightbox displaying a full-resolution featured image.*
  - `__init__(self, image_path, source_description, parent)` [L65-L115]
  - `_update_scaled_pixmap(self)` [L117-L130]
  - `resizeEvent(self, event)` [L132-L134]
- **Functions**:
  - `set_preview_pixmap(tab_widget, image_path, source_description)` [L137-L156] — *Display scaled preview thumbnail and enable click-to-enlarge for *image_path*.*
  - `clear_preview_pixmap(tab_widget, placeholder_text)` [L159-L167] — *Clear preview pixmap, disable click-to-enlarge, and show *placeholder_text*.*
  - `open_featured_image_preview(tab_widget)` [L170-L180] — *Open the full-resolution lightbox preview for the current WordPress featured image.*
  - `_set_preview_pixmap(tab_widget, image_path, source_description)` [L183-L184]
  - `_start_youtube_thumbnail_fetch(tab_widget, video_id, thumbnail_url)` [L187-L215] — *Kick off a non-blocking background QThread fetch for a YouTube default thumbnail.*
  - `on_youtube_thumbnail_fetched(tab_widget, video_id, local_path)` [L218-L250] — *Apply downloaded YouTube thumbnail preview on the Qt main thread if still relevant.*
  - `load_featured_image_from_post(tab_widget, index, post)` [L253-L331] — *Populate Featured Image radio buttons, scrubber, and preview from a post dict.*
  - `on_featured_image_mode_changed(tab_widget)` [L334-L402] — *Handle user selection of Featured Image radio buttons.*

### `plugins/wordpress/wp_thumbnail_defaults.py` (445 lines)
*Headless YouTube-source featured image defaults, thumbnail caching, and embed inheritance.*
- **Public Exports (`__all__`)**: extract_youtube_id_headless, get_youtube_thumbnail_cache_path, get_youtube_source_info, resolve_post_youtube_video_id, resolve_inherited_youtube_embed, compute_default_segment_frame_pos, should_apply_youtube_featured_default, build_youtube_thumbnail_candidates, ensure_youtube_thumbnail_cached, materialize_post_featured_image
- **Functions**:
  - `extract_youtube_id_headless(url_or_id)` [L35-L68] — *Extract a validated 11-character YouTube video ID without Qt dependencies.*
  - `get_youtube_thumbnail_cache_path(video_id, cache_dir)` [L71-L81] — *Return the deterministic local cache path for a YouTube video's default thumbnail.*
  - `get_youtube_source_info(main_window, cache_dir)` [L84-L131] — *Inspect project metadata to determine whether the active source media is from YouTube.*
  - `resolve_post_youtube_video_id(post, main_window)` [L134-L141] — *Resolve the active 11-character YouTube video ID for a post or YouTube-source project.*
  - `resolve_inherited_youtube_embed(main_window, story_wp_meta)` [L144-L199] — *Resolve episode-level YouTube embed settings that individual stories should inherit.*
  - `compute_default_segment_frame_pos(start, end, fallback)` [L202-L219] — *Compute a representative video timestamp strictly inside ``[start, end]``.*
  - `should_apply_youtube_featured_default(wp_meta, container_meta)` [L222-L244] — *Return True when no explicit featured image preference has been chosen yet.*
  - `build_youtube_thumbnail_candidates(video_id, thumbnail_url)` [L247-L269] — *Return ordered HTTPS YouTube thumbnail candidate URLs preferring high-res JPEG.*
  - `_normalize_thumbnail_bytes_to_jpeg(raw)` [L272-L300] — *Validate downloaded thumbnail bytes and normalize PNG/WEBP payloads to JPEG.*
  - `_default_http_fetch(url, timeout)` [L303-L312]
  - `ensure_youtube_thumbnail_cached(video_id, thumbnail_url, timeout, cache_dir, fetcher)` [L315-L346] — *Download (if needed) and atomically cache a YouTube video's default thumbnail.*
  - `materialize_post_featured_image(post, main_window, post_index, temp_files_out, allow_network, cache_dir, fetcher, frame_capturer)` [L349-L431] — *Ensure a post's configured featured image exists on disk and return its path.*

### `plugins/wordpress/wp_ui_builder.py` (1044 lines)
*UI layout construction and widget setup for WordPressExportTabWidget.*
- **Functions**:
  - `setup_wp_tab_ui(self)` [L39-L933] — *Construct all controls, forms, sliders, list widgets, and tabbed panels for the WordPress export tab.*
  - `_format_excluded_role_label(tab_widget, role_value)` [L936-L951] — *Return a clean human-readable name for a sidebar role value (-1 or story index).*
  - `show_wp_excluded_placeholder(tab_widget, role_value)` [L954-L979] — *Hide per-post metadata controls and explain that the focused item is unchecked for export.*
  - `hide_wp_excluded_placeholder(tab_widget)` [L982-L987] — *Restore the active WordPress post metadata editor controls.*
  - `include_excluded_item_in_export(tab_widget)` [L990-L1009] — *Check the currently focused excluded item in ExportStorySelectorSidebar and open its editor.*
  - `sync_wp_excluded_state_for_sidebar(tab_widget, ext_sidebar, fallback_row)` [L1012-L1044] — *Return the wp_post_items row to display, or None if the Not Included placeholder was shown.*

### `plugins/wordpress/wp_workers.py` (363 lines)
*Background QThread worker for publishing individual WordPress stories.*
- **Public Exports (`__all__`)**: WordPressPublishWorker, YouTubeThumbnailFetchWorker, WordPressMetadataWorker, WPVideoFrameCaptureWorker, WordPressCallableWorker, WordPressConnectionTestWorker, WordPressExportTaskWorker, run_cancellable_wp_task
- **class `WordPressPublishWorker(QThread)`** (lines 13–76):
  *Background thread that uploads featured media and publishes a WordPress post.*
  - `__init__(self, client, title, content, excerpt, status, image_path, image_caption, image_alt_text)` [L18-L37]
  - `run(self)` [L39-L76]
- **class `YouTubeThumbnailFetchWorker(QThread)`** (lines 79–104):
  *Background thread that downloads and caches a YouTube video's default thumbnail.*
  - `__init__(self, video_id, thumbnail_url, timeout, parent)` [L84-L88]
  - `run(self)` [L90-L104]
- **class `WordPressMetadataWorker(QThread)`** (lines 107–140):
  *Background thread that fetches WordPress categories, authors, and podcast feeds.*
  - `__init__(self, client, test_conn, feeds_only)` [L112-L116]
  - `run(self)` [L118-L140]
- **class `WPVideoFrameCaptureWorker(QThread)`** (lines 143–165):
  *Background thread that grabs a single video thumbnail frame via FFmpeg.*
  - `__init__(self, gen, post_index, media_file, pos, out_path, parent)` [L148-L154]
  - `run(self)` [L156-L165]
- **class `WordPressCallableWorker(QThread)`** (lines 168–187):
  *Generic background QThread worker for WordPress REST lookups and MP3 downloads.*
  - `__init__(self, fn, parent)` [L174-L176]
  - `run(self)` [L178-L187]
- **class `WordPressConnectionTestWorker(QThread)`** (lines 190–212):
  *Background QThread worker for testing WordPress site credentials off the GUI thread.*
  - `__init__(self, url, username, password, parent)` [L195-L199]
  - `run(self)` [L201-L212]
- **class `WordPressExportTaskWorker(QThread)`** (lines 215–249):
  *Cancellable background QThread worker for blocking WordPress HTTP/FFmpeg export tasks.*
  - `__init__(self, task_fn, parent)` [L221-L224]
  - `cancel(self)` [L226-L228]
  - `is_cancelled(self)` [L230-L231]
  - `run(self)` [L233-L249]
- **Functions**:
  - `run_cancellable_wp_task(task_fn, *, main_window, on_progress, progress_dialog)` [L255-L351] — *Run ``task_fn(progress_cb, cancel_check)`` off the Qt GUI thread while keeping UI responsive.*

### `plugins/wordpress/youtube_embed.py` (672 lines)
*YouTube Video Embed helpers, Gutenberg iframe generator, and UI setup for WordPress export.*
- **Functions**:
  - `extract_youtube_video_id(url_or_id)` [L29-L142] — *Extract the clean 11-character YouTube Video ID and optional start timestamp (seconds).*
  - `build_youtube_embed_block(video_id, start_sec, end_sec, stop_at_end)` [L145-L188] — *Generate a responsive Gutenberg HTML embed block for a YouTube video.*
  - `setup_wp_youtube_ui(tab_widget, parent_layout)` [L191-L273] — *Construct the 'YouTube Video Embed' CollapsibleSection inside the Media tab.*
  - `_get_current_post(tab_widget)` [L276-L282]
  - `_set_youtube_controls_enabled(tab_widget, enabled)` [L285-L322] — *Enable or disable YouTube embed options based on whether a valid video URL is present.*
  - `update_youtube_status_label(tab_widget)` [L325-L382] — *Refresh the dynamic status preview line below the YouTube URL input.*
  - `load_youtube_from_post(tab_widget, post)` [L385-L442] — *Populate YouTube controls from the given post dictionary.*
  - `sync_youtube_to_meta(target_meta, post)` [L445-L454] — *Sync YouTube embed settings from post to target_meta dictionary.*
  - `_on_youtube_url_changed(tab_widget, text)` [L457-L510]
  - `_on_youtube_apply_all_toggled(tab_widget, checked)` [L513-L522]
  - `_on_youtube_use_story_time_toggled(tab_widget, checked)` [L525-L535]
  - `_on_youtube_stop_at_end_toggled(tab_widget, checked)` [L538-L548]
  - `_on_youtube_placement_toggled(tab_widget, placement)` [L551-L561]
  - `format_post_list_label_and_tooltip(tab_widget, idx)` [L564-L654] — *Return formatted label text and rich multi-line tooltip for an item in wp_posts_list.*
  - `build_wp_sidebar_decorations(tab_widget)` [L657-L672] — *Build {role_value: (label_text, tooltip_text)} map for ExportStorySelectorSidebar.*

### `plugins/youtube/__init__.py` (9 lines)
*YouTube Video Publisher Plugin for Radio & TV Segmenter.*

### `plugins/youtube/export_destination.py` (691 lines)
*YouTube Export Destination for UnifiedExportDialog with Zero-Auth Manual Publishing.*
- **class `YouTubeExportTabWidget(QWidget)`** (lines 87–607):
  *Configuration and preview panel for YouTube Zero-Auth Manual Publishing.*
  - `__init__(self, parent, main_window)` [L90-L103]
  - `_setup_ui(self)` [L105-L350]
  - `_get_yt_bounds(self)` [L352-L378]
  - `_on_yt_thumb_mode_changed(self)` [L380-L397]
  - `_update_yt_scrub_slider_range(self)` [L399-L408]
  - `_on_yt_slider_value_changed(self, value)` [L410-L416]
  - `_on_yt_step(self, delta_sec)` [L418-L423]
  - `_on_yt_sync_playhead(self)` [L425-L430]
  - `_schedule_yt_frame_preview(self)` [L432-L435]
  - `_on_yt_scrub_timer_timeout(self)` [L437-L482]
  - `_on_yt_browse_thumb(self)` [L484-L495]
  - `_cleanup_temp_files(self)` [L497-L506] — *Purge temporary thumbnail frame grabs.*
  - `_detach_running_yt_worker(self, worker)` [L508-L525] — *Keep a still-running QThread alive after widget teardown until OS exit.*
  - `cleanup(self)` [L527-L556] — *Stop scrub timer, background frame worker, and purge temporary thumbnail frame grabs.*
  - `closeEvent(self, event)` [L558-L561] — *Clean up temporary thumbnail files and timers on closure.*
  - `populate_metadata(self)` [L563-L607] — *Builds default title, description, chapter timestamps, and speaker credits from current stories.*
- **class `YouTubeExportDestination(ExportDestination)`** (lines 610–691):
  *Export destination handler for YouTube Zero-Auth Manual Publishing.*
  - `__init__(self, plugin)` [L613-L621]
  - `create_widget(self, parent, main_window)` [L623-L625]
  - `_ensure_tab_widget(self)` [L627-L643] — *Defensive resolver to bind tab_widget from cached dialog entries if unlinked.*
  - `on_scope_changed(self, scope, stories)` [L645-L648]
  - `validate(self)` [L650-L656]
  - `get_export_data(self)` [L658-L685]
  - `execute_export(self, main_window, export_data, progress_dialog)` [L687-L691]
- **Functions**:
  - `capture_video_frame(video_path, timestamp, output_path)` [L69-L84]

### `plugins/youtube/frame_worker.py` (28 lines)
*Background QThread worker for non-blocking YouTube thumbnail frame capture.*
- **class `YouTubeFrameCaptureWorker(QThread)`** (lines 7–28):
  *Captures a single video frame via FFmpeg off the Qt GUI thread.*
  - `__init__(self, gen, video_path, timestamp, output_path)` [L12-L17]
  - `run(self)` [L19-L28]

### `plugins/youtube/guide_dialog.py` (147 lines)
*Interactive Assisted Upload Guide Dialog for YouTube Studio.*
- **class `YouTubeAssistedUploadGuideDialog(QDialog)`** (lines 24–147):
  *Post-export interactive guide dialog for YouTube Studio Assisted Publishing.*
  - `__init__(self, parent, files_dict, metadata)` [L27-L123]
  - `_copy_description(self)` [L125-L127]
  - `_copy_title(self)` [L129-L131]
  - `_copy_tags(self)` [L133-L135]
  - `_open_youtube_studio(self)` [L137-L138]
  - `_open_folder(self)` [L140-L147]

### `plugins/youtube/plugin.py` (289 lines)
*YouTube Video Publisher Plugin for Radio & TV Segmenter.*
- **class `YouTubeSettingsDialog(QDialog)`** (lines 63–223):
  *Preferences dialog for YouTube Publishing (Zero-Auth Assisted Upload defaults).*
  - `__init__(self, parent)` [L66-L73]
  - `setup_ui(self)` [L75-L208]
  - `on_save(self)` [L210-L223]
- **class `Plugin(BasePlugin)`** (lines 226–289):
  *YouTube Video Publisher plugin hooking into RTVS.*
  - `on_load(self)` [L229-L230]
  - `get_export_destinations(self)` [L232-L234]
  - `get_remote_open_actions(self)` [L236-L239]
  - `get_cache_maintenance_actions(self)` [L241-L245]
  - `can_redownload_remote_source(self, source_meta)` [L247-L248]
  - `redownload_remote_source(self, source_meta, parent)` [L250-L252]
  - `get_export_actions(self)` [L254-L256]
  - `get_preferences_widget(self, parent)` [L258-L281]
  - `open_load_youtube_video_dialog(self)` [L283-L285]
  - `open_publish_dialog(self)` [L287-L289]
- **Functions**:
  - `capture_video_frame(video_path, timestamp, output_path)` [L45-L60]

### `plugins/youtube/yt_dlp_runner.py` (902 lines)
*Headless yt-dlp runtime provisioner, URL parser, metadata prober, and downloader.*
- **Public Exports (`__all__`)**: DEFAULT_YOUTUBE_QUALITY, YOUTUBE_QUALITY_PRESETS, ALLOWED_COOKIE_BROWSERS, extract_youtube_id_strict, normalize_quality_preset, normalize_cookie_browser, get_format_selector_for_preset, get_yt_dlp_tools_dir, get_platform_yt_dlp_asset_name, get_managed_yt_dlp_path, find_yt_dlp_binary, get_yt_dlp_version, parse_sha256_sums, install_or_update_yt_dlp, format_upload_date, build_youtube_project_stem, estimate_preset_size_bytes, parse_youtube_chapters, parse_yt_dlp_metadata_json, classify_yt_dlp_error, parse_yt_dlp_progress_line, build_yt_dlp_probe_command, probe_youtube_video, build_yt_dlp_download_command, download_youtube_video
- **Functions**:
  - `_subprocess_creation_flags()` [L64-L65]
  - `_resolve_app_data_root()` [L68-L77]
  - `_resolve_ffmpeg_location()` [L80-L95] — *Return the bundled/configured FFmpeg path or directory if available.*
  - `extract_youtube_id_strict(url_or_id)` [L98-L149] — *Validate a YouTube URL or raw 11-char ID and return (video_id, canonical_url).*
  - `normalize_quality_preset(preset)` [L152-L155]
  - `normalize_cookie_browser(browser)` [L158-L160]
  - `get_format_selector_for_preset(preset)` [L163-L190] — *Return (yt-dlp -f format selector, target output extension) for a quality preset.*
  - `get_yt_dlp_tools_dir(base_dir)` [L193-L196]
  - `get_platform_yt_dlp_asset_name(platform_name)` [L199-L205]
  - `get_managed_yt_dlp_path(base_dir, platform_name)` [L208-L211]
  - `find_yt_dlp_binary(base_dir, allow_system_fallback)` [L214-L226] — *Locate the managed yt-dlp binary, optionally falling back to system PATH.*
  - `get_yt_dlp_version(binary_path)` [L229-L247] — *Return the version string reported by `yt-dlp --version`, or empty string.*
  - `parse_sha256_sums(sums_text, asset_name)` [L250-L262] — *Extract the expected lowercase SHA-256 hex digest for ``asset_name`` from SHA2-256SUMS.*
  - `_sha256_file(path)` [L265-L273]
  - `install_or_update_yt_dlp(base_dir, progress_callback, cancel_check, platform_name)` [L276-L365] — *Download, SHA-256 verify, and install the latest official standalone yt-dlp binary.*
  - `format_upload_date(raw_yyyymmdd)` [L368-L373] — *Convert yt-dlp upload_date ('20260412') into '2026-04-12'.*
  - `build_youtube_project_stem(title, upload_date, video_id)` [L376-L389] — *Build a clean, readable default .rtvs project stem from title + upload date.*
  - `estimate_preset_size_bytes(info, preset)` [L392-L454] — *Estimate download size in bytes for a quality preset from yt-dlp metadata.*
  - `parse_youtube_chapters(info)` [L457-L480] — *Normalize yt-dlp chapters list into [{title, start, end}].*
  - `parse_yt_dlp_metadata_json(raw_info, fallback_url)` [L483-L506] — *Normalize raw `yt-dlp --dump-single-json` output into a clean metadata dict.*
  - `classify_yt_dlp_error(stderr_text)` [L509-L587] — *Translate raw yt-dlp error stderr into actionable user-facing guidance.*
  - `parse_yt_dlp_progress_line(line)` [L597-L638] — *Parse a yt-dlp stdout line into structured download/merge progress.*
  - `build_yt_dlp_probe_command(yt_dlp_bin, canonical_url, cookies_browser)` [L641-L657]
  - `probe_youtube_video(url_or_id, yt_dlp_bin, cookies_browser, timeout)` [L660-L700] — *Fetch normalized metadata, chapters, and size estimates for a YouTube video.*
  - `build_yt_dlp_download_command(yt_dlp_bin, canonical_url, output_base_path, quality_preset, cookies_browser, ffmpeg_location)` [L703-L733] — *Construct a safe argument list for yt-dlp video/audio download.*
  - `download_youtube_video(url_or_id, output_dir, filename_stem, quality_preset, yt_dlp_bin, cookies_browser, progress_callback, cancel_check, process_callback)` [L736-L873] — *Download and remux a YouTube video into ``output_dir`` with streaming progress.*

### `plugins/youtube/yt_import_dialog.py` (829 lines)
*Qt Dialogs for importing existing YouTube videos, re-downloading archived sources, and updating yt-dlp.*
- **Public Exports (`__all__`)**: populate_project_from_youtube_import, LoadYouTubeEpisodeDialog, open_yt_dlp_updater_dialog, prompt_load_youtube_episode_dialog, redownload_youtube_source_dialog
- **class `LoadYouTubeEpisodeDialog(QDialog)`** (lines 187–680):
  *Dialog for fetching, configuring, downloading, and opening an existing YouTube video.*
  - `__init__(self, main_window, parent, initial_url, initial_quality, redownload_mode)` [L190-L220]
  - `_build_ui(self, initial_url, initial_quality)` [L222-L377]
  - `_refresh_yt_dlp_status(self)` [L379-L409]
  - `_set_busy(self, busy)` [L411-L420]
  - `_refresh_quality_estimate_and_cache(self)` [L422-L444]
  - `_render_meta_summary(self)` [L446-L460]
  - `_start_probe(self)` [L462-L484]
  - `_on_probe_finished(self, meta)` [L486-L501]
  - `_start_download(self)` [L503-L566]
  - `_on_download_finished(self, result)` [L568-L574]
  - `_on_worker_progress(self, pct, msg)` [L576-L578]
  - `_on_worker_failed(self, msg, err_meta)` [L580-L595]
  - `_start_yt_dlp_update(self, retry_after)` [L597-L627]
  - `_on_retry_with_cookies(self)` [L629-L640]
  - `_cancel_active_workers(self, detach)` [L642-L660]
  - `_on_cancel_clicked(self)` [L662-L668]
  - `accept(self)` [L670-L672]
  - `reject(self)` [L674-L676]
  - `closeEvent(self, event)` [L678-L680]
- **Functions**:
  - `_trim_youtube_description_for_excerpt(description, max_chars)` [L60-L70] — *Extract a clean short summary from a YouTube description for the project excerpt.*
  - `populate_project_from_youtube_import(main_window, video_meta, file_path, quality_preset, cache_key, import_chapters, existing_wp_url)` [L73-L184] — *Populate project metadata, WordPress YouTube embed state, and optional chapters.*
  - `_detach_or_wait_yt_worker(worker, wait_ms)` [L686-L708] — *Cancel a YouTube/yt-dlp QThread and detach it if still winding down so Qt never aborts on dialog teardown.*
  - `open_yt_dlp_updater_dialog(parent)` [L711-L756] — *Quick standalone updater dialog triggered from Cache Manager or Preferences.*
  - `prompt_load_youtube_episode_dialog(main_window, parent)` [L759-L797] — *Launch the YouTube import dialog, respect unsaved-project guard, and load downloaded media.*
  - `redownload_youtube_source_dialog(main_window, source_meta, parent)` [L800-L820] — *Re-download an archived YouTube source for an existing .rtvs project.*

### `plugins/youtube/yt_import_workers.py` (269 lines)
*Background QThread workers for yt-dlp provisioning, YouTube metadata probing, and video downloads.*
- **Public Exports (`__all__`)**: YtDlpInstallWorker, YtDlpVersionWorker, YouTubeProbeWorker, YouTubeDownloadWorker
- **class `YtDlpInstallWorker(QThread)`** (lines 30–56):
  *Background worker that installs or updates the managed yt-dlp binary.*
  - `__init__(self, parent, base_dir)` [L37-L40]
  - `cancel(self)` [L42-L43]
  - `run(self)` [L45-L56]
- **class `YouTubeProbeWorker(QThread)`** (lines 59–109):
  *Background worker that ensures yt-dlp is installed and probes YouTube video metadata.*
  - `__init__(self, url_or_id, cookies_browser, parent)` [L66-L75]
  - `cancel(self)` [L77-L78]
  - `run(self)` [L80-L109]
- **class `YouTubeDownloadWorker(QThread)`** (lines 112–243):
  *Background worker that downloads a YouTube video into the Managed Remote Media Cache.*
  - `__init__(self, url_or_id, video_meta, quality_preset, cookies_browser, force_redownload, cache_cap_gb, protected_paths, parent)` [L119-L139]
  - `cancel(self)` [L141-L148]
  - `_set_active_proc(self, proc)` [L150-L151]
  - `run(self)` [L153-L243]
- **class `YtDlpVersionWorker(QThread)`** (lines 246–261):
  *Lightweight background worker that queries `yt-dlp --version` off the Qt GUI thread.*
  - `__init__(self, bin_path, parent)` [L251-L253]
  - `run(self)` [L255-L261]

### `preferences_dialog.py` (1121 lines)
*Radio & TV Story Segmenter — Preferences Modal Dialog.*
- **class `PreferencesDialogMixin(PreferencesResetMixin)`** (lines 35–1121):
  *Provides the main open_preferences_dialog method and settings persistence.*
  - `open_preferences_dialog(self, initial_category, modal)` [L38-L1121] — *Open the multi-category Preferences dialog as a non-modal floating inspector.*

### `preferences_reset.py` (832 lines)
*Radio & TV Story Segmenter — Preferences Reset & Factory Defaults Engine.*
- **class `RestoreSelectedSettingsDialog(QDialog)`** (lines 21–167):
  *Presents users with a list of customizable settings that can be restored to defaults.*
  - `__init__(self, parent, on_restore_selected)` [L45-L128]
  - `_select_all(self)` [L130-L132]
  - `_deselect_all(self)` [L134-L136]
  - `_handle_reset(self)` [L138-L167]
- **class `PreferencesResetMixin`** (lines 170–832):
  *Provides methods for resetting settings to defaults across all app categories.*
  - `apply_settings_reset(self, selected_ids, live_widgets)` [L173-L821] — *Apply factory default settings to the requested categories and update live widgets if present.*
  - `open_restore_system_defaults_dialog(self)` [L823-L832] — *Open the Restore System Defaults dialog directly from Settings menu or Backup & Restore Center.*

### `preferences_reset_dialog.py` (661 lines)
*Radio & TV Segmenter — Preferences reset and factory default restore engine.*
- **class `RestoreSelectedSettingsDialog(QDialog)`** (lines 20–164):
  *Presents users with a list of customizable settings that can be restored to defaults.*
  - `__init__(self, parent, on_restore_selected)` [L42-L125]
  - `_select_all(self)` [L127-L129]
  - `_deselect_all(self)` [L131-L133]
  - `_handle_reset(self)` [L135-L164]
- **class `PreferencesResetMixin`** (lines 167–660):
  *Mixin providing settings reset and restore dialog actions.*
  - `apply_settings_reset(self, selected_ids, live_widgets)` [L170-L649] — *Apply factory default settings to the requested categories and update live widgets if present.*
  - `open_restore_system_defaults_dialog(self)` [L651-L660] — *Open the Restore System Defaults dialog directly from Settings menu or Backup & Restore Center.*

### `preferences_tab_daw.py` (344 lines)
*preferences_tab_daw.py — External Audio & Video Editors Preferences Tab.*
- **Functions**:
  - `build_external_editors_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L26-L344] — *Construct the External Audio & Video Editors preferences tab.*

### `preferences_tab_show_profiles.py` (291 lines)
*preferences_tab_show_profiles.py — Show Profiles Preferences Tab.*
- **Public Exports (`__all__`)**: build_show_profiles_tab
- **Functions**:
  - `build_show_profiles_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L39-L288] — *Construct the Show Profiles management tab for the Preferences dialog.*

### `preferences_tab_story_builder.py` (450 lines)
*preferences_tab_story_builder.py — Story Builder Preferences Tab.*
- **Functions**:
  - `_shortcut_suffix(win, action_id)` [L28-L37] — *Return ' (Key)' for the user's currently assigned shortcut, or '' if unbound.*
  - `build_story_builder_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L40-L450] — *Construct the Story Builder preferences tab.*

### `preferences_tabs_core.py` (691 lines)
*Radio & TV Story Segmenter — Preferences Modal Core Tab Builders.*
- **Functions**:
  - `build_general_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L26-L193]
  - `build_shortcuts_tab(win, dialog, live_widgets)` [L196-L204]
  - `build_audio_hardware_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L207-L370]
  - `build_updates_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L373-L412]
  - `build_ai_models_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L415-L541]
  - `build_gpu_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L544-L691]

### `preferences_tabs_media.py` (742 lines)
*Radio & TV Story Segmenter — Preferences Modal Media & Workflow Tab Builders.*
- **Functions**:
  - `build_playback_timeline_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L22-L182]
  - `build_detection_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L185-L321]
  - `build_batch_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L324-L447]
  - `build_cleanup_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L450-L657]
  - `build_youtube_tab(win, dialog, live_widgets, add_custom_defaults_btn)` [L660-L742]

### `preview_manager.py` (270 lines)
*AI Studio Web Preview Manager for Radio & TV Story Segmenter.*
- **Functions**:
  - `get_project_version()` [L178-L187] — *Extract PROJECT_VERSION from prs_shared.py.*
  - `restore_preview(force)` [L190-L217] — *Ensure all preview scaffolding files exist with up-to-date version strings.*
  - `sync_version(version)` [L220-L252] — *Synchronize the application version into package.json, metadata.json, and index.html.*
  - `main()` [L255-L266]

### `process_lifecycle.py` (256 lines)
*Radio & TV Segmenter — Subprocess tracking and OS-level job object lifecycle isolation.*
- **Functions**:
  - `init_child_process_job_isolation()` [L20-L102] — *Initialize OS-level guarantees that child processes terminate when parent exits.*
  - `bind_subprocess_to_job(proc)` [L105-L137] — *Assign an individual process (by HANDLE or PID) to the Windows Job Object if needed.*
  - `register_process(proc)` [L140-L144] — *Register a QProcess or subprocess.Popen instance to track its lifecycle.*
  - `unregister_process(proc)` [L147-L149] — *Unregister a process when it exits naturally or is cleaned up.*
  - `get_registered_processes()` [L152-L154] — *Return a snapshot list of currently registered processes.*
  - `terminate_all_registered_processes()` [L160-L184] — *Terminate and wait on all active child processes upon application close.*
  - `spawn_independent_process(cmd, cwd)` [L187-L249] — *Spawn a detached, independent GUI/application process that outlives the parent window.*

### `processing.py` (1398 lines)
*Radio & TV Segmenter v3.3.29 — processing responsibilities.*
- **class `RuntimeSetupWorker(QThread)`** (lines 56–85):
  *Runs runtime_manager.ensure_environment() off the GUI thread, so that*
  - `__init__(self, runtime_mgr, feature, parent, ensure_kwargs)` [L64-L69]
  - `cancel(self)` [L71-L72]
  - `run(self)` [L74-L85]
- **class `ProcessingMixin(TranscriptionProcessingMixin, DiarizationProcessingMixin, StoryDetectionProcessingMixin)`** (lines 92–1397):
  - `_ensure_runtime_environment_responsive(self, feature, **ensure_kwargs)` [L103-L193] — *Make sure the isolated venv for `feature` is ready before*
  - `cancel_current_process(self)` [L195-L329]
  - `update_skip_stage_button_visibility(self)` [L331-L341] — *Show or hide the 'Skip Stage' button based on active pipeline state.*
  - `skip_current_pipeline_stage(self)` [L343-L391] — *Cancel the active pipeline stage and advance directly to the next queued stage.*
  - `commit_story_change(self, old_stories, new_stories, description)` [L393-L411]
  - `apply_story_selection_indices(self, selected_rows, seek)` [L413-L504]
  - `on_timeline_story_clicked(self, index)` [L506-L516] — *Handle user clicking a story region directly on the timeline canvas.*
  - `story_selection_changed(self)` [L518-L535]
  - `handle_timeline_multi_selection(self, selected_indices)` [L537-L548]
  - `set_tools_actions_enabled(self, enabled)` [L550-L603]
  - `stop_story_detection_worker(self, timeout_ms)` [L605-L628] — *Cancel Story Detection and wait for its QThread to finish.*
  - `stop_all_processing(self, timeout_ms)` [L630-L650] — *Stop every local processing job before changing media/projects or exiting.*
  - `confirm_stop_processing_for_media_change(self)` [L652-L680]
  - `worker_thread_finished(self)` [L682-L684]
  - `_get_pipeline_stage_default(self, key, model_installed)` [L686-L701] — *Return remembered Run Processing checkbox state for a stage.*
  - `_save_pipeline_stage_prefs(self, stage_states)` [L703-L710] — *Persist user-chosen Run Processing checkbox defaults without clobbering already-complete stages.*
  - `start_full_auto_pipeline(self)` [L712-L919] — *Open a chooser for the processing stages to run, then run them in order.*
  - `_confirm_pipeline_rerun_if_needed(self, stages, parent)` [L921-L990] — *Look ahead at stages about to run in a pipeline. If any have already*
  - `_run_next_selected_processing(self)` [L992-L1095]
  - `start_direct_story_builder_pipeline(self)` [L1097-L1121] — *Start Transcription (+ Speaker Detection if default-enabled) and open Story Builder on completion.*
  - `start_transcribe_and_diarize(self)` [L1123-L1142]
  - `_processing_choice(self, kind)` [L1144-L1183] — *Return: run, continue, start_over, or cancel based on current state.*
  - `_worker_command(self, args)` [L1185-L1204] — *Return (executable, args, env_overrides) for the local AI worker,*
  - `_resolve_worker_command(self, args)` [L1206-L1253] — *Return (executable, args, env_overrides) for the local AI worker.*
  - `_apply_worker_env_overrides(self, process, env_overrides)` [L1256-L1292] — *Applies extra environment variables (e.g. GPU device selection, SSL certs,*
  - `_download_model_and_continue_transcription(self, model_name, label)` [L1294-L1327] — *Asynchronously download a missing model with responsive in-dialog progress and auto-resume.*
  - `_on_transcription_dl_progress(self, pct, msg)` [L1329-L1339]
  - `_on_transcription_dl_cancel(self)` [L1341-L1348]
  - `_on_transcription_dl_finished(self, err)` [L1350-L1383]
  - `_on_transcription_dl_thread_cleanup(self)` [L1385-L1397]

### `project_data_purge_dialog.py` (169 lines)
*Modal dialog allowing users to selectively clear/purge project components.*
- **class `ProjectDataPurgeDialog(QDialog)`** (lines 20–168):
  *Modal dialog allowing users to selectively clear/purge project components.*
  - `__init__(self, parent, is_es)` [L23-L30]
  - `_init_ui(self)` [L32-L149]
  - `_set_all_checked(self, checked)` [L151-L153]
  - `_update_purge_button_state(self)` [L155-L159]
  - `get_purge_options(self)` [L161-L168]

### `project_export.py` (524 lines)
*Radio & TV Story Segmenter — Unified Project & Media Export Facade.*
- **class `ProjectExportMixin(ExportDialogsMixin, ExportMediaClipperMixin, ExportDocumentsMixin, ExportStoryPipelineMixin, ProjectLifecycleMixin)`** (lines 87–524):
  *Unified application export mixin composed of focused export sub-mixins.*
  - `export_project_archive(self, destination_zip)` [L104-L178] — *Export current project state, transcripts, and media into a self-contained portable .zip archive.*
  - `ensure_project_for_processing_pipeline(self)` [L180-L203] — *Ensures a project file is established on disk before running multi-stage*
  - `resolve_project_media(self, project_file, audio_reference, audio_file_abs)` [L205-L263] — *Resolves portable or absolute project media reference with security extension validation.*
  - `closeEvent(self, event)` [L265-L524] — *MainWindow close event handling shutdown, worker cancellation, and QSettings sync.*

### `project_lifecycle.py` (3103 lines)
*Radio & TV Story Segmenter — Project Lifecycle & Persistence Management.*
- **Public Exports (`__all__`)**: ProjectLifecycleMixin, ProjectDataPurgeDialog
- **class `ProjectLifecycleMixin`** (lines 65–3100):
  *Provides project lifecycle and persistence methods for MainWindow.*
  - `close_project(self, prompt, confirm_if_open)` [L68-L248]
  - `new_project(self)` [L250-L252]
  - `_schedule_new_story_builder_save_prompt(self, delay_ms)` [L254-L278] — *Schedule a Save dialog for a newly created unsaved Story Builder project.*
  - `new_story_builder_project(self, prompt, prompt_save)` [L280-L321] — *Close any open project (prompting to save/close) and enter Story Builder mode.*
  - `edit_full_transcript_in_story_builder(self, prompt, open_in_new_window, preserve_non_speech)` [L323-L614] — *Send the active standard project's complete transcript into Story Builder split by speaker turns.*
  - `on_assembly_project_loaded(self, project_path)` [L616-L626] — *Bind a loaded AssemblyProject into the Story Builder workspace and show it.*
  - `_on_story_builder_modified(self, reason)` [L628-L643] — *Sync duration and dirty/autosave state when the Story Builder workspace changes.*
  - `open_source_at_timestamp(self, target_path, start_seconds)` [L645-L651] — *Open a clip's source project or audio file in a new window at the given timestamp.*
  - `open_story_builder_side_by_side(self)` [L653-L679] — *Snap current window to the left half of its screen and open Story Builder on the right.*
  - `load_story_builder_handoff(self, handoff_path)` [L681-L744] — *Load an unsaved Story Builder project handed off from another window via a temp JSON file.*
  - `open_new_window(self, story_builder, open_file, seek_seconds, window_geometry, story_builder_handoff)` [L746-L785] — *Launch a new independent application window in a separate process.*
  - `project_audio_reference(self)` [L787-L795]
  - `project_original_audio_reference(self)` [L797-L806]
  - `project_data(self)` [L808-L864]
  - `_write_project_file(self, file_path)` [L866-L949] — *Writes project state dictionary directly to disk.*
  - `prepare_export_directories(self, target_base_dir, default_name, prompt_user)` [L951-L1012] — *Resolves project export subfolders (Transcripts, Media).*
  - `get_default_save_directory(self)` [L1014-L1027] — *Returns target base directory based on preferences and loaded media.*
  - `validate_project_data(self, data)` [L1029-L1086] — *Return a list of structural project-data problems before saving.*
  - `save_project_as(self, *, dialog_title, prefer_unique_name)` [L1088-L1170]
  - `schedule_project_save(self, delay_ms)` [L1172-L1194] — *Schedule a coalesced disk save after interactive micro-edits without prompting on unsaved projects.*
  - `_run_debounced_save(self)` [L1196-L1202]
  - `cancel_pending_project_save(self)` [L1204-L1209] — *Cancel any queued debounced save timer without writing to disk.*
  - `_wait_for_bg_project_save(self, timeout_sec)` [L1211-L1227] — *Wait for any in-flight background debounced save thread to finish before synchronous I/O or exit.*
  - `flush_pending_project_save(self)` [L1229-L1240] — *Immediately execute any pending debounced project save.*
  - `_on_bg_project_save_done(self, proj_file, backup_name, proj_key, backup_ts, err_msg, save_gen)` [L1242-L1287] — *Finalize UI state on the GUI thread after a background debounced save completes.*
  - `save_project(self, force, *, prompt_ingest)` [L1289-L1509]
  - `open_backup_restore_dialog(self)` [L1511-L1518] — *Opens the unified Backup & Restore Center dialog.*
  - `load_project_file(self, filename, prompt, preserve_media, preloaded_data)` [L1520-L1785]
  - `load_project(self, filename)` [L1787-L1801]
  - `open_purge_project_data_dialog(self)` [L1803-L1815] — *Open the modal dialog allowing users to selectively wipe project data.*
  - `purge_project_data(self, purge_transcript, purge_translations, purge_speakers, purge_stories, purge_media)` [L1817-L1946] — *Selectively wipe project components while preserving user undo history.*
  - `_swap_project_media_file(self, new_media_path, *, new_duration, reason)` [L1948-L2022] — *Release active QMediaPlayer handles, swap `self.audio_file`, and refresh waveform/UI.*
  - `replace_project_audio_file(self, candidate_path, *, interactive, allow_drift_override, skip_confirm)` [L2024-L2192] — *Non-destructively replace the active Standard View project's audio while keeping transcript & stories.*
  - `revert_to_original_audio_file(self, *, interactive)` [L2194-L2252] — *Restore the original pre-replacement media file while keeping transcript & stories.*
  - `open_reclaim_wav_space_dialog(self)` [L2254-L2274] — *Open the Reclaim Project WAV Space cleanup & FLAC conversion dialog.*
  - `_sync_window_ipc_metadata(self)` [L2276-L2286] — *Keep this window's IPC discovery marker synchronized with active project mode/file.*
  - `_auto_refresh_reaper_lua_scripts_on_startup(self)` [L2288-L2305] — *Silently keep already-installed REAPER Lua scripts synced with the running RTVS3 version.*
  - `_poll_reaper_handoff_ipc(self)` [L2307-L2341] — *Lightweight mtime poll on REAPER IPC files to catch Alt+Shift+R and Alt+Shift+B automatically.*
  - `_poll_reaper_editorial_pull_ipc(self)` [L2343-L2388] — *Auto-detect fresh standalone Alt+Shift+B pulls in Story Builder, raise RTVS, and import.*
  - `schedule_reaper_processed_audio_check(self, *, from_ipc_poll)` [L2390-L2406] — *Schedule a non-blocking check for newly rendered REAPER audio on focus or IPC update.*
  - `_apply_reaper_regions_and_markers(self, raw_regions, raw_markers, *, import_regions, import_markers)` [L2408-L2482] — *Apply imported REAPER regions (as Stories) and point markers (as Editorial Comments) with undo.*
  - `_check_for_reaper_processed_audio(self)` [L2484-L2597] — *Detect an unseen processed REAPER render off the GUI thread and prompt on the GUI thread.*
  - `_on_reaper_processed_scan_done(self, expected_audio, found_payload, *, cross_sb_payload, from_ipc_poll)` [L2599-L2740]
  - `_handle_cross_window_story_builder_return(self, cand_path, mtime_ns, raw_ipc, story_proj_path, probed_dur, *, from_ipc_poll)` [L2742-L2857] — *Catch a Story Builder Alt+Shift+R render directly in Standard View (Milestone 3.1).*
  - `_check_for_story_builder_reaper_updates(self, *, from_ipc_poll)` [L2859-L2937] — *Off-thread check for Story Builder REAPER Render & Return or updated source `.rtvs` audio.*
  - `_on_story_builder_reaper_scan_done(self, sb_render_payload, src_updates, *, from_ipc_poll)` [L2939-L3100]

### `project_serialization.py` (126 lines)
*Radio & TV Segmenter — Project file serialization and safe decompression.*
- **Functions**:
  - `sanitize_project_data_for_storage(data, parent_key)` [L21-L51] — *Recursively optimize project data before serialization:*
  - `serialize_rtvs_project(data)` [L54-L58] — *Serialize project dictionary into a transparently gzip-compressed payload.*
  - `_decompress_gzip_bounded(raw_bytes, max_bytes)` [L61-L79] — *Decompress a gzip payload in chunks, stopping with a clear error the*
  - `deserialize_rtvs_project(raw_bytes)` [L82-L98] — *Deserialize project payload, transparently handling both gzip-compressed (.rtvs)*
  - `read_rtvs_project_file(file_path)` [L101-L113] — *Transparently read an .rtvs or .json project file from disk (compressed or uncompressed).*
  - `write_rtvs_project_file(file_path, data)` [L116-L126] — *Safely and atomically write a gzip-compressed .rtvs project file.*

### `project_state_mixin.py` (375 lines)
*Radio & TV Story Segmenter — Project State, Undo/Redo & Processing Progress Mixin.*
- **class `ProjectStateMixin`** (lines 18–375):
  *Provides project state snapshotting, undo/redo state restoration, and progress tracking.*
  - `_format_elapsed_time(self, seconds)` [L21-L27]
  - `_format_time_remaining(self, seconds)` [L29-L39]
  - `_get_stage_estimated_duration(self, stage_key)` [L41-L52]
  - `calculate_processing_eta(self, percent)` [L54-L71]
  - `set_processing_stage(self, stage, detail)` [L73-L138]
  - `_on_progress_timer_tick(self)` [L140-L143]
  - `update_processing_progress(self, percent, message)` [L145-L219]
  - `update_processing_stage_summary(self)` [L221-L234]
  - `_clone_transcript_state(transcript)` [L237-L240]
  - `_capture_project_state(self)` [L242-L253] — *Capture all editable project data for the application undo stack.*
  - `get_project_state(self)` [L255-L257] — *Public alias for _capture_project_state for undo history capture.*
  - `_restore_project_state_for_undo(self, state)` [L259-L309] — *Restore a complete editable project state without creating another undo entry.*
  - `_commit_project_state_change(self, before_state, description)` [L311-L321] — *Push a complete project-state undo command after a mutation.*
  - `flush_pending_transcript_undo(self)` [L323-L331] — *Commit a pending grouped text edit before another project action or Ctrl+Z.*
  - `mark_project_dirty(self, reason)` [L333-L346] — *Mark the current project as needing a save and refresh the UI state.*
  - `update_window_title(self)` [L348-L362]
  - `is_project_empty(self)` [L364-L375] — *Returns True if the current workspace has no loaded audio, project file, transcript text, or stories.*

### `prs_shared.py` (1542 lines)
- **class `ProjectMetadataDict(dict)`** (lines 30–45):
  *Dictionary subclass supporting both dict key access and attribute access for project metadata.*
  - `__getattr__(self, name)` [L32-L36]
  - `__setattr__(self, name, value)` [L38-L39]
  - `__delattr__(self, name)` [L41-L45]
- **class `ResizableTextEdit(QWidget)`** (lines 494–641):
  *Multi-line text editor defaulted to ~2 lines of height with a drag handle for vertical expansion.*
  - `__init__(self, text, parent)` [L497-L536]
  - `_grip_press(self, event)` [L538-L546]
  - `_grip_move(self, event)` [L548-L566]
  - `_grip_release(self, event)` [L568-L570]
  - `sizeHint(self)` [L572-L573]
  - `minimumSizeHint(self)` [L575-L576]
  - `toPlainText(self)` [L578-L579]
  - `setPlainText(self, text)` [L581-L582]
  - `setText(self, text)` [L584-L585]
  - `text(self)` [L587-L588]
  - `clear(self)` [L590-L591]
  - `setPlaceholderText(self, text)` [L593-L594]
  - `placeholderText(self)` [L596-L597]
  - `setToolTip(self, tip)` [L599-L600]
  - `setAcceptRichText(self, accept)` [L602-L603]
  - `setTabChangesFocus(self, tab)` [L605-L606]
  - `setEnabled(self, enabled)` [L608-L611]
  - `setReadOnly(self, ro)` [L613-L614]
  - `isReadOnly(self)` [L616-L617]
  - `setFocus(self, *args, **kwargs)` [L619-L620]
  - `hasFocus(self)` [L622-L623]
  - `document(self)` [L625-L626]
  - `textCursor(self)` [L628-L629]
  - `setTextCursor(self, cursor)` [L631-L632]
  - `__getattr__(self, name)` [L634-L637]
  - `textChanged(self)` [L640-L641]
- **class `CollapsibleSection(QWidget)`** (lines 644–812):
  *A clean, collapsible and expandable section widget with a styled toggle button,*
  - `__init__(self, title, parent, is_expanded, subtitle)` [L651-L681]
  - `_update_ui(self)` [L683-L781]
  - `refresh_theme(self)` [L783-L785] — *Re-render header and container styling when application theme changes.*
  - `_on_btn_clicked(self)` [L787-L788]
  - `set_expanded(self, expanded)` [L790-L795]
  - `is_expanded(self)` [L797-L798]
  - `set_title(self, title)` [L800-L802]
  - `set_subtitle(self, subtitle)` [L804-L806]
  - `add_widget(self, widget)` [L808-L809]
  - `add_layout(self, layout)` [L811-L812]
- **class `ExportDialog(QDialog)`** (lines 922–1011):
  - `__init__(self, parent, has_media, default_name)` [L923-L931]
  - `init_ui(self)` [L933-L999]
  - `get_settings(self)` [L1001-L1011]
- **class `Story`** (lines 1172–1250):
  - `__init__(self, start, end, title, suggestion, metadata, fade_in, fade_out, fade_curve)` [L1173-L1218]
  - `to_dict(self)` [L1220-L1232]
  - `from_dict(cls, data)` [L1235-L1250]
- **class `ProjectStateCommand(QUndoCommand)`** (lines 1260–1284):
  *Undo/redo a complete editable project state.*
  - `__init__(self, main_window, before_state, after_state, description)` [L1267-L1275]
  - `undo(self)` [L1277-L1278]
  - `redo(self)` [L1280-L1284]
- **Functions**:
  - `_ensure_runtime_bin_on_path()` [L49-L68] — *Ensure bundled runtime/bin (ffmpeg/ffprobe) is on PATH in frozen builds.*
  - `platform_seq(key_str)` [L837-L846] — *Return a QKeySequence adapted for macOS vs Windows/Linux.*
  - `get_app_icon()` [L848-L894] — *Return the application QIcon loaded from bundled resources or fallback to empty.*
  - `get_license_file_path(filename)` [L896-L914] — *Return the path to a licensing or notice file, checking bundle and source paths.*
  - `create_fade_curve_pixmap(curve_type, width, height, is_selected, accent_color, bg_color)` [L1055-L1147] — *Render a high-DPI visual curve representation showing the volume attenuation shape.*
  - `create_fade_curve_icon(curve_type, width, height)` [L1150-L1165] — *Return a QIcon containing visual render of the specified audio fade curve.*
  - `is_pdf_reading_available()` [L1322-L1332] — *Return True if at least one supported PDF extraction package is importable.*
  - `read_document_text(path)` [L1335-L1431]
  - `__getattr__(name)` [L1518-L1535] — *Lazy resolver for extracted UI and worker components to eliminate circular import chains.*

### `qt_compat.py` (961 lines)
*Radio & TV Segmenter — Headless Qt / PySide6 Compatibility Engine.*
- **Public Exports (`__all__`)**: MockModule, DummyQt, DummyQSettings, DummyQMessageBox, DummyQApplication, DummyQTimer, DummyQHeaderView, DummyQAbstractItemView, DummyQLineEdit, DummyQLabel, DummyQListWidgetItem, DummyQListWidget, DummyQTextEdit, DummyQComboBox, DummyQDoubleSpinBox, DummyQSpinBox, _ensure_pyside6_fallback
- **class `MockClassMeta(type)`** (lines 17–23):
  *Metaclass allowing class-level attributes, static methods, and constructor calls to mock gracefully.*
  - `__getattr__(cls, attr)` [L20-L23]
- **class `DynamicMock`** (lines 26–310):
  - `__init__(self, *args, **kwargs)` [L27-L36]
  - `column(self)` [L38-L39]
  - `row(self)` [L41-L42]
  - `__call__(self, *args, **kwargs)` [L44-L45]
  - `connect(self, *a, **k)` [L47-L48]
  - `disconnect(self, *a, **k)` [L50-L51]
  - `emit(self, *a, **k)` [L53-L54]
  - `__getattr__(self, attr)` [L56-L57]
  - `isEnabled(self)` [L59-L60]
  - `setEnabled(self, val)` [L62-L63]
  - `isChecked(self)` [L65-L66]
  - `setChecked(self, val)` [L68-L69]
  - `isVisible(self)` [L71-L72]
  - `setVisible(self, val)` [L74-L75]
  - `show(self)` [L77-L78]
  - `hide(self)` [L80-L81]
  - `setWindowModality(self, modality)` [L83-L84]
  - `windowModality(self)` [L86-L87]
  - `setWindowTitle(self, title)` [L89-L90]
  - `windowTitle(self)` [L92-L93]
  - `accept(self)` [L95-L96]
  - `reject(self)` [L98-L99]
  - `exec_(self)` [L101-L102]
  - `exec(self)` [L104-L105]
  - `__int__(self)` [L107-L108]
  - `__index__(self)` [L110-L111]
  - `__float__(self)` [L113-L114]
  - `__or__(self, other)` [L116-L122]
  - `__ror__(self, other)` [L124-L125]
  - `__and__(self, other)` [L127-L133]
  - `__rand__(self, other)` [L135-L136]
  - `__invert__(self)` [L138-L139]
  - `__xor__(self, other)` [L141-L142]
  - `__contains__(self, item)` [L144-L145]
  - `count(self, *a, **k)` [L147-L148]
  - `__ge__(self, other)` [L150-L154]
  - `__gt__(self, other)` [L156-L160]
  - `__le__(self, other)` [L162-L166]
  - `__lt__(self, other)` [L168-L172]
  - `__iter__(self)` [L174-L175]
  - `__setitem__(self, key, val)` [L177-L180]
  - `__getitem__(self, key)` [L182-L186]
  - `setFlags(self, flags)` [L188-L189]
  - `flags(self)` [L191-L192]
  - `setRowCount(self, count)` [L194-L195]
  - `rowCount(self, *a, **k)` [L197-L198]
  - `setText(self, val)` [L200-L204]
  - `text(self, *a, **k)` [L206-L207]
  - `setData(self, role, val)` [L209-L212]
  - `data(self, role)` [L214-L215]
  - `setItem(self, row, col, item)` [L217-L224]
  - `item(self, row, col)` [L226-L230]
  - `setCurrentCell(self, row, col)` [L232-L234]
  - `currentRow(self)` [L236-L237]
  - `currentColumn(self)` [L239-L240]
  - `setItemDelegateForColumn(self, col, delegate)` [L242-L252]
  - `itemDelegateForColumn(self, col)` [L254-L255]
  - `addTab(self, widget, label)` [L257-L262]
  - `editItem(self, item)` [L264-L283]
  - `findChild(self, cls, *args, **kwargs)` [L285-L292]
  - `installEventFilter(self, filter_obj)` [L294-L297]
  - `removeEventFilter(self, filter_obj)` [L299-L301]
  - `value(self, *args, **kwargs)` [L303-L310]
- **class `MockModule(ModuleType)`** (lines 313–333):
  *Dynamic mock module that automatically manufactures nested mock classes and attributes.*
  - `__init__(self, name)` [L316-L321]
  - `__getattr__(self, name)` [L323-L333]
- **class `_DummyQtMeta(type)`** (lines 336–338):
  - `__getattr__(cls, name)` [L337-L338]
- **class `DummyQt`** (lines 341–374):
  *Mock Qt namespace constants.*
- **class `DummyQEvent(DynamicMock)`** (lines 377–388):
  - `__init__(self, *args, **kwargs)` [L383-L385]
  - `type(self)` [L387-L388]
- **class `DummyQKeyEvent(DynamicMock)`** (lines 391–401):
  - `__init__(self, *args, **kwargs)` [L392-L395]
  - `type(self)` [L397-L398]
  - `key(self)` [L400-L401]
- **class `DummyQSettings`** (lines 404–430):
  *In-memory dictionary-backed QSettings fallback.*
  - `__init__(self, *a, **k)` [L408-L409]
  - `value(self, k, d)` [L411-L412]
  - `setValue(self, k, v)` [L414-L415]
  - `remove(self, k)` [L417-L418]
  - `clear(self)` [L420-L421]
  - `sync(self)` [L423-L424]
  - `beginGroup(self, *a)` [L426-L427]
  - `endGroup(self)` [L429-L430]
- **class `DummyQMessageBox`** (lines 433–451):
  *Non-blocking headless QMessageBox stub.*
  - `information(*args, **kwargs)` [L438-L439]
  - `warning(*args, **kwargs)` [L442-L443]
  - `critical(*args, **kwargs)` [L446-L447]
  - `question(*args, **kwargs)` [L450-L451]
- **class `DummyQApplication`** (lines 454–496):
  *Headless QApplication stub.*
  - `__init__(self, *args, **kwargs)` [L458-L459]
  - `processEvents(cls)` [L462-L469]
  - `sendEvent(cls, receiver, event)` [L472-L480]
  - `instance()` [L483-L484]
  - `topLevelWidgets()` [L487-L488]
  - `thread()` [L491-L492]
  - `clipboard()` [L495-L496]
- **class `DummyQMimeData(DynamicMock)`** (lines 499–515):
  - `__init__(self, *args, **kwargs)` [L500-L503]
  - `setText(self, val)` [L505-L506]
  - `text(self)` [L508-L509]
  - `setHtml(self, val)` [L511-L512]
  - `html(self)` [L514-L515]
- **class `DummyClipboard(DynamicMock)`** (lines 518–532):
  - `setText(self, val)` [L521-L522]
  - `text(self)` [L524-L525]
  - `setMimeData(self, mime)` [L527-L532]
- **class `DummyQTimer(DynamicMock)`** (lines 535–548):
  - `__init__(self, *args, **kwargs)` [L536-L538]
  - `start(self, *a, **k)` [L540-L541]
  - `stop(self)` [L543-L544]
  - `singleShot(ms, callback)` [L547-L548]
- **class `DummyQHeaderView`** (lines 551–552):
- **class `DummyQAbstractItemView`** (lines 555–559):
- **class `DummyQStyledItemDelegate(DynamicMock)`** (lines 562–568):
  - `__init__(self, *args, **kwargs)` [L565-L568]
- **class `DummyQLineEdit(DynamicMock)`** (lines 571–585):
  - `__init__(self, *args, **kwargs)` [L574-L576]
  - `setText(self, val)` [L578-L579]
  - `text(self, *a, **k)` [L581-L582]
  - `selectAll(self)` [L584-L585]
- **class `DummyQLabel(DynamicMock)`** (lines 588–604):
  - `__init__(self, *args, **kwargs)` [L589-L592]
  - `setText(self, val)` [L594-L595]
  - `text(self, *a, **k)` [L597-L598]
  - `setToolTip(self, val)` [L600-L601]
  - `toolTip(self, *a, **k)` [L603-L604]
- **class `DummyQListWidgetItem(DynamicMock)`** (lines 607–630):
  - `__init__(self, *args, **kwargs)` [L608-L612]
  - `setText(self, val)` [L614-L615]
  - `text(self, *a, **k)` [L617-L618]
  - `setToolTip(self, val)` [L620-L621]
  - `toolTip(self, *a, **k)` [L623-L624]
  - `setData(self, role, val)` [L626-L627]
  - `data(self, role)` [L629-L630]
- **class `DummyQListWidget(DynamicMock)`** (lines 633–652):
  - `__init__(self, *args, **kwargs)` [L634-L636]
  - `addItem(self, item)` [L638-L641]
  - `count(self)` [L643-L644]
  - `item(self, idx)` [L646-L649]
  - `clear(self)` [L651-L652]
- **class `DummyQTextEdit(DynamicMock)`** (lines 655–673):
  - `__init__(self, *args, **kwargs)` [L656-L658]
  - `setPlainText(self, val)` [L660-L661]
  - `toPlainText(self)` [L663-L664]
  - `setText(self, val)` [L666-L667]
  - `toHtml(self)` [L669-L670]
  - `setHtml(self, val)` [L672-L673]
- **class `DummyQFont`** (lines 676–680):
  - `__init__(self, *args, **kwargs)` [L679-L680]
- **class `DummySignal`** (lines 683–702):
  - `__init__(self, *args, **kwargs)` [L684-L685]
  - `connect(self, callback)` [L687-L689]
  - `disconnect(self, callback)` [L691-L695]
  - `emit(self, *args, **kwargs)` [L697-L702]
- **class `DummyQComboBox(DynamicMock)`** (lines 705–769):
  - `__init__(self, *args, **kwargs)` [L706-L710]
  - `addItem(self, text, userData)` [L712-L713]
  - `addItems(self, texts)` [L715-L717]
  - `count(self)` [L719-L720]
  - `itemData(self, index, role)` [L722-L725]
  - `itemText(self, index)` [L727-L730]
  - `currentIndex(self)` [L732-L733]
  - `setCurrentIndex(self, index)` [L735-L736]
  - `findData(self, data, role)` [L738-L742]
  - `findText(self, text)` [L744-L748]
  - `currentText(self)` [L750-L752]
  - `currentData(self, role)` [L754-L756]
  - `clear(self)` [L758-L760]
  - `setEnabled(self, val)` [L762-L763]
  - `isEnabled(self)` [L765-L766]
  - `setStyleSheet(self, val)` [L768-L769]
- **class `DummyQDoubleSpinBox`** (lines 772–814):
  - `__init__(self, *args, **kwargs)` [L773-L777]
  - `value(self)` [L779-L780]
  - `setValue(self, v)` [L782-L784]
  - `setRange(self, mn, mx)` [L786-L787]
  - `setSingleStep(self, s)` [L789-L790]
  - `setDecimals(self, prec)` [L792-L793]
  - `decimals(self)` [L795-L796]
  - `setSuffix(self, s)` [L798-L799]
  - `setToolTip(self, tip)` [L801-L802]
  - `toolTip(self)` [L804-L805]
  - `setEnabled(self, val)` [L807-L808]
  - `isEnabled(self)` [L810-L811]
  - `setStyleSheet(self, val)` [L813-L814]
- **class `DummyQSpinBox`** (lines 817–852):
  - `__init__(self, *args, **kwargs)` [L818-L821]
  - `value(self)` [L823-L824]
  - `setValue(self, v)` [L826-L828]
  - `setRange(self, mn, mx)` [L830-L831]
  - `setSingleStep(self, s)` [L833-L834]
  - `setSuffix(self, s)` [L836-L837]
  - `setToolTip(self, tip)` [L839-L840]
  - `toolTip(self)` [L842-L843]
  - `setEnabled(self, val)` [L845-L846]
  - `isEnabled(self)` [L848-L849]
  - `setStyleSheet(self, val)` [L851-L852]
- **class `DummyQFormLayout(DynamicMock)`** (lines 855–875):
  - `__init__(self, *args, **kwargs)` [L856-L858]
  - `addRow(self, label_or_widget, field)` [L860-L869]
  - `labelForField(self, field)` [L871-L875]
- **Functions**:
  - `_ensure_pyside6_fallback(force)` [L878-L940] — *Ensures PySide6 modules are importable, installing the zero-dependency mock shim if unavailable.*

### `radio_tv_story_segmenter_worker.py` (226 lines)
*Radio & TV Story Segmenter — AI Background Subprocess Worker Facade.*
- **Public Exports (`__all__`)**: emit, emit_hello, _patch_av_open, _clamp_diarization_thread_env, _setup_windows_dll_directories, _safe_tensor_from_numpy, get_optimal_transcription_threads, get_app_data_dir_pure, get_models_storage_dir_pure, is_onnx_model_available, transcribe_parakeet_onnx, probe_audio_language, transcribe, normalize_audio_for_diarization, configure_optimal_pytorch_threads, _normalize_expected_speakers, _normalize_speaker_labels, _sensitivity_distance_threshold, fast_cluster_ahc, apply_clustering_patches, run_vad_two_pass, assign_short_segments_to_centroids, _calculate_embedding_for_interval, _diarize_solo_fast_path, _get_wespeaker_model, extract_embeddings_batched, run_transcript_guided_diarization, diarize, is_real_speech, detect_story_boundaries, main
- **Functions**:
  - `main(argv)` [L117-L222]

### `reaper_bridge.py` (1218 lines)
*reaper_bridge.py — REAPER DAW Companion Bridge & Inter-Process Cue Emitter.*
- **Functions**:
  - `get_reaper_ipc_paths()` [L27-L47] — *Return the list of standard sidecar IPC file destinations.*
  - `reaper_color_from_hex(hex_str)` [L50-L61] — *Convert #RRGGBB hex color to Cockos REAPER custom color integer (0x1000000 | 0x1RRGGBB).*
  - `_fmt_clock(secs)` [L64-L68] — *Format seconds into MM:SS.S clock timecode.*
  - `_hex_to_rgb(hex_str)` [L71-L79] — *Convert hex color (#RRGGBB) to (R, G, B) tuple.*
  - `_is_sentence_terminator(text, next_word)` [L82-L85] — *Check whether a text fragment ends with terminal sentence punctuation (., ?, !, ...).*
  - `_build_phrase_preview(text, fallback_spk)` [L88-L99] — *Build a concise, readable 6-word phrase preview for REAPER take markers.*
  - `_extract_formatted_transcript_sentences(main_win)` [L103-L293] — *Build formatted grammatical sentences (with word timings and paragraph flags) matching RTVS transcript view.*
  - `get_reaper_clip_notes_and_markers(main_win, start_sec, end_sec, marker_style, apply_speaker_color, include_notes, include_markers, precomputed_sentences)` [L296-L397] — *Extract formatted transcript notes, take markers, and colors for a clip in an exported REAPER project.*
  - `build_reaper_cue_payload(main_win, start_sec, end_sec, plain_text, title, clip_type, story_obj, include_word_cues, rendered_wav_path, marker_style, include_notes, auto_sync_on_trim)` [L400-L571] — *Construct a standardized cross-language cue dictionary conforming to the 1.0 schema.*
  - `get_reaper_index_paths()` [L574-L588] — *Return IPC file paths for the full transcript and stories index used by the ReaImGui Dock.*
  - `write_reaper_transcript_index(main_win, precomputed_sentences, include_notes)` [L591-L670] — *Emit the formatted project stories and sentence-level transcript index for REAPER companion scripts.*
  - `write_reaper_transcript_index_for_assembly(project, *, project_file, include_notes)` [L673-L775] — *Emit a transcript index for a Story Builder assembly project so the REAPER Dock populates immediately.*
  - `write_reaper_sidecar_cue(payload)` [L778-L797] — *Atomically write the cue payload JSON to all IPC sidecar locations.*
  - `attach_reaper_cue_to_mimedata(mime_data, payload)` [L800-L811] — *Encode cue payload as UTF-8 JSON into QMimeData and write atomic IPC sidecar.*
  - `get_default_reaper_scripts_dir()` [L814-L828] — *Return the standard platform-specific default REAPER Scripts/RTVS3 directory.*
  - `get_bundled_lua_scripts()` [L831-L861] — *Find the bundled RTVS3 ReaScript Lua files across source and frozen bundles.*
  - `resolve_reaper_scripts_target_dir(selected_dir)` [L864-L872] — *Resolve a user-chosen REAPER resource or Scripts directory into the final RTVS3 script folder.*
  - `auto_refresh_installed_reaper_scripts_if_outdated(target_dir)` [L875-L909] — *Silently refresh already-installed RTVS3 REAPER Lua scripts when bundled versions changed.*
  - `install_reaper_scripts_to_resource_path(parent_widget, target_dir)` [L912-L1034] — *Copy the RTVS3 ReaScript companion and dock scripts to the REAPER Scripts directory.*
  - `render_temp_daw_wav_clip(main_win, start_sec, end_sec, title)` [L1037-L1081] — *Render a temporary uncompressed WAV slice of the selected range for universal DAW clipboard paste.*
  - `copy_selection_as_daw_wav_clip(main_win, start_sec, end_sec, plain_text, html_text, title, story_obj)` [L1084-L1141] — *Render a temp WAV audio slice and attach it to the OS file clipboard (CF_HDROP / URLs)*
  - `populate_unified_copy_mimedata(main_win, mime_data, start_sec, end_sec, plain_text, title, clip_type, story_obj)` [L1144-L1204] — *Populates QMimeData with REAPER JSON cue payloads and optional WAV file attachments*

### `reaper_bundle_paths.py` (160 lines)
*reaper_bundle_paths.py — Single-Folder REAPER Round-Trip Bundle Path Resolver.*
- **Public Exports (`__all__`)**: ReaperProjectBundle, normalize_bundle_stem, resolve_bundle_render_dir, resolve_final_standard_rtvs_path, resolve_story_builder_reaper_bundle
- **class `ReaperProjectBundle`** (lines 31–41):
  *Canonical single-folder layout for a Story Builder / REAPER / Standard View round-trip.*
- **Functions**:
  - `normalize_bundle_stem(raw_stem, fallback)` [L44-L52] — *Strip repeated round-trip suffixes (`_reaper`, `_reaper_processed`, `_Final`) safely.*
  - `resolve_bundle_render_dir(rpp_path)` [L55-L66] — *Return `<bundle_dir>/Media` for a companion `.rpp` file.*
  - `resolve_final_standard_rtvs_path(*, rendered_audio, story_project_path, project_title)` [L69-L93] — *Resolve `<bundle_dir>/<Project>_Final.rtvs` for a flattened REAPER master render.*
  - `resolve_story_builder_reaper_bundle(*, project_file, project_title, fallback_dir, location_mode, custom_dir)` [L96-L151] — *Compute the complete single-folder bundle paths for Story Builder -> REAPER handoff.*

### `reaper_kb_sync.py` (378 lines)
*Safe REAPER action registration and non-overwriting shortcut sync (`reaper-kb.ini`).*
- **class `ReaperScriptSpec`** (lines 28–48):
  *Metadata and optional default shortcut for a bundled RTVS3 ReaScript.*
  - `default_shortcut_label(self)` [L39-L42]
  - `default_vk_code(self)` [L45-L48]
- **class `ReaperKbRegistrationResult`** (lines 135–147):
  *Summary of registering RTVS3 Lua scripts and shortcuts in `reaper-kb.ini`.*
- **Functions**:
  - `is_reaper_running()` [L150-L178] — *Return True if a REAPER desktop process is currently running.*
  - `resolve_reaper_kb_ini_path(scripts_dest_dir)` [L181-L196] — *Derive the REAPER resource root `reaper-kb.ini` path from a Scripts destination folder.*
  - `_normalize_script_rel_path(raw_path)` [L199-L200]
  - `register_reaper_scripts_in_kb_ini(scripts_dest_dir, installed_filenames, *, assign_default_shortcuts, check_running_reaper, kb_ini_path)` [L203-L342] — *Register installed RTVS3 Lua scripts in `reaper-kb.ini` without overwriting existing shortcuts.*
  - `format_kb_registration_summary(res)` [L345-L378] — *Format a plain-language summary of `reaper-kb.ini` registration and shortcut results.*

### `reaper_launcher.py` (708 lines)
*Radio & TV Story Segmenter — One-Click "Open in REAPER" Export & Launch.*
- **Functions**:
  - `format_rtvs_clip_id_tag(clip_id)` [L31-L36] — *Format a stable RTVS clip identifier tag for REAPER item notes.*
  - `extract_rtvs_clip_id_from_notes(notes_text)` [L39-L44] — *Extract the embedded RTVS clip ID from a REAPER item notes string, if present.*
  - `_normalize_platform(platform_name)` [L47-L53]
  - `_clean_user_path(raw_path)` [L56-L67]
  - `is_valid_reaper_executable(path, platform_name)` [L70-L80] — *Return True if ``path`` points to an existing REAPER executable or macOS .app bundle.*
  - `get_default_reaper_candidate_paths(platform_name, env, home_dir)` [L83-L132] — *Return ordered default OS installation paths for Cockos REAPER.*
  - `detect_reaper_executable(custom_path, platform_name, env, which_fn, home_dir)` [L135-L177] — *Locate the Cockos REAPER executable or macOS .app bundle.*
  - `_extract_macos_app_bundle(path)` [L180-L186] — *If ``path`` is a macOS ``.app`` bundle or points inside one, return the ``.app`` Path.*
  - `build_reaper_launch_command(reaper_path, rpp_path, platform_name)` [L189-L210] — *Build the subprocess argv vector to open ``rpp_path`` in REAPER.*
  - `infer_assembly_fallback_dir(project, base_dir)` [L213-L272] — *Infer a sensible local folder for an unsaved Story Builder project.*
  - `resolve_companion_rpp_path(project_file, media_file, project_title, fallback_dir, location_mode, custom_dir)` [L275-L310] — *Resolve the companion ``.rpp`` destination path respecting user save-location preferences.*
  - `build_versioned_rpp_path(rpp_path, modifier)` [L313-L346] — *Return a non-colliding `.rpp` path with a suffix modifier (e.g. `_v2` or `_per_speaker`).*
  - `launch_reaper_with_project(rpp_path, custom_path, popen_fn, platform_name, env, which_fn, home_dir)` [L349-L384] — *Launch REAPER with ``rpp_path`` using auto-detection or custom executable override.*
  - `_read_reaper_export_prefs(main_win)` [L387-L429] — *Read REAPER preferences safely from ``main_win.settings_store``.*
  - `export_companion_rpp_for_window(main_win, output_path, export_options)` [L432-L643] — *Write a companion ``.rpp`` project for the active Standard View or Story Builder session.*
  - `export_and_launch_in_reaper(main_win, custom_reaper_path, output_path, launch, popen_fn, platform_name, env, which_fn, home_dir, export_options)` [L646-L708] — *Generate the companion ``.rpp`` project and open it directly in REAPER.*

### `reaper_return_dialog.py` (241 lines)
*reaper_return_dialog.py — Unified "Returned from REAPER" Confirmation Dialog.*
- **Public Exports (`__all__`)**: ReaperReturnDialog
- **class `ReaperReturnDialog(QDialog)`** (lines 33–238):
  *Unified confirmation dialog for processed audio returned from REAPER.*
  - `__init__(self, parent, *, mode, rendered_audio, duration_sec, item_count, region_count, marker_count, regions_match_existing, extra_note, show_keep_story_builder, language)` [L41-L204]
  - `apply_language(self, lang)` [L206-L214]
  - `import_regions(self)` [L217-L218]
  - `import_markers(self)` [L221-L222]
  - `_on_primary(self)` [L224-L230]
  - `_on_keep_story_builder(self)` [L232-L234]
  - `_on_cancel(self)` [L236-L238]

### `reaper_return_mapper.py` (678 lines)
*reaper_return_mapper.py — Headless REAPER Return Region/Marker Mapping & Cross-Window Handoff.*
- **Public Exports (`__all__`)**: ReaperRegion, ReaperPointMarker, parse_reaper_regions, parse_reaper_point_markers, build_stories_from_reaper_regions, regions_match_existing_stories, anchor_reaper_markers_to_segments, resolve_companion_story_project_for_payload, find_cross_window_story_builder_handoff, build_handoff_claim_key, try_claim_reaper_handoff, read_reaper_ipc_payload_if_matches, compute_reaper_return_drift_note
- **class `ReaperRegion`** (lines 28–35):
  *Normalized REAPER timeline region ready for Standard View segment import.*
- **class `ReaperPointMarker`** (lines 39–45):
  *Normalized REAPER point marker (`M`) ready for editorial comment anchoring.*
- **Functions**:
  - `_safe_float(value, default)` [L48-L55]
  - `_safe_int(value, default)` [L58-L62]
  - `_clamp_time(sec, duration)` [L65-L69]
  - `_format_marker_timestamp(sec)` [L72-L80] — *Format a timestamp cleanly as MM:SS or H:MM:SS for editorial comment prefixes.*
  - `parse_reaper_regions(raw_regions, *, duration)` [L83-L104] — *Parse, clamp, filter, and chronologically sort REAPER regions from IPC JSON.*
  - `parse_reaper_point_markers(raw_markers, *, duration, include_unnamed)` [L107-L132] — *Parse, clamp, filter, and chronologically sort REAPER point markers (`M`).*
  - `build_stories_from_reaper_regions(raw_regions, *, duration)` [L135-L156] — *Convert REAPER regions into canonical Standard View `.rtvs` story dicts.*
  - `_extract_story_tuple(story_obj)` [L159-L170]
  - `regions_match_existing_stories(raw_regions, existing_stories, *, tolerance_sec, duration)` [L173-L204] — *Return True when parsed REAPER regions match existing Standard View stories.*
  - `_segment_distance(seg, pos)` [L207-L215] — *Return `(tier, dist)` where tier=0 means `pos` falls inside `[start, end]`.*
  - `_nearest_word_context(seg, pos)` [L218-L268] — *Find nearest word/phrase in `seg` to `pos` and return quote + time/char span.*
  - `anchor_reaper_markers_to_segments(raw_markers, segments, *, duration)` [L271-L341] — *Anchor named REAPER point markers onto the nearest transcript segments in-place.*
  - `_strip_reaper_suffix(stem)` [L344-L350]
  - `resolve_companion_story_project_for_payload(payload)` [L353-L411] — *Locate the companion `.rtvs-story` file for a Story Builder REAPER IPC payload.*
  - `find_cross_window_story_builder_handoff(*, seen_signatures, max_age_sec, ipc_path)` [L414-L471] — *Check `reaper_processed_audio.json` for a fresh Story Builder render from any RTVS window.*
  - `build_handoff_claim_key(payload, cand_path, mtime_ns)` [L474-L487] — *Build a stable dedup key for a REAPER `Alt+Shift+R` handoff event.*
  - `try_claim_reaper_handoff(claim_key, *, window_id, claim_dir, stale_sec)` [L490-L546] — *Atomically claim a REAPER handoff across open RTVS windows.*
  - `read_reaper_ipc_payload_if_matches(cand_path, *, ipc_path)` [L549-L576] — *Return the parsed `reaper_processed_audio.json` dict if it refers to `cand_path`.*
  - `compute_reaper_return_drift_note(asm_project, probed_dur, reaper_items, *, language)` [L579-L661] — *Return a concise user-facing warning if a returned REAPER render may have shifted word timestamps.*

### `reaper_send_dialog.py` (278 lines)
*reaper_send_dialog.py — Compact "Send to REAPER" Options Dialog.*
- **class `SendToReaperDialog(QDialog)`** (lines 36–278):
  *Compact options picker shown before exporting & launching a REAPER companion project.*
  - `__init__(self, main_win, parent, default_rpp_path)` [L39-L204]
  - `_sync_unselected_enabled(self)` [L206-L210]
  - `_on_browse_output_path(self)` [L212-L223]
  - `get_export_options(self)` [L225-L245] — *Return the selected REAPER export options dict.*
  - `persist_defaults_if_requested(self)` [L247-L278] — *Persist chosen options as defaults and/or disable future prompts as checked.*

### `remote_media_cache.py` (641 lines)
*Headless Managed Remote Media Cache for YouTube and WordPress episode downloads.*
- **Public Exports (`__all__`)**: DEFAULT_CACHE_CAP_GB, CACHE_CAP_SETTING_KEY, CACHE_INDEX_FILENAME, format_bytes_human, get_remote_media_cache_dir, is_path_inside_cache, make_cache_key, build_remote_media_source_record, RemoteMediaCacheManager
- **class `RemoteMediaCacheManager`** (lines 152–628):
  *Manages cached YouTube and WordPress remote downloads with LRU size limits.*
  - `__init__(self, cache_dir)` [L155-L160]
  - `get_provider_dir(self, provider)` [L162-L169] — *Return a safe subdirectory inside the cache root for a specific provider.*
  - `load_index(self)` [L171-L222] — *Load and reconcile index.json against actual files on disk.*
  - `save_index(self)` [L224-L248] — *Atomically persist index.json using temp-file + fsync + safe_replace.*
  - `_normalize_protected_set(self, protected_paths)` [L250-L259]
  - `get_entry(self, cache_key)` [L261-L265]
  - `find_entry_by_path(self, file_path)` [L267-L279]
  - `get_existing_cached_file(self, cache_key, touch)` [L281-L294] — *Return the existing cached Path for ``cache_key`` (instant cache-hit reuse).*
  - `register_download(self, cache_key, file_path, provider, source_url, source_id, quality_preset, title, upload_date, project_path)` [L296-L344] — *Register (or update) a downloaded remote file inside the managed cache.*
  - `mark_accessed(self, file_path_or_key)` [L346-L360] — *Refresh ``last_accessed_at`` for an entry matched by key or path.*
  - `mark_exported(self, file_path_or_key, export_target)` [L362-L382] — *Mark a cached media entry as exported so LRU eviction prefers it first.*
  - `link_project(self, file_path_or_key, project_path)` [L384-L404] — *Associate a saved `.rtvs` project path with a cached media entry.*
  - `list_entries(self)` [L406-L412] — *Return all cached entries sorted newest-accessed first.*
  - `get_total_size_bytes(self)` [L414-L417]
  - `get_stats(self, cap_gb)` [L419-L438]
  - `check_disk_space(self, estimated_bytes, cap_gb)` [L440-L473] — *Check free disk space and cache cap before starting a large download.*
  - `delete_entry(self, cache_key, protected_paths)` [L475-L507] — *Safely delete a single cached file by key, respecting path-jail and active-file guards.*
  - `enforce_size_cap(self, cap_gb, protected_paths)` [L509-L584] — *Evict cached files when total size exceeds ``cap_gb`` (0 or negative = Unlimited).*
  - `clear_cache(self, exported_only, protected_paths)` [L586-L628] — *Manually clear exported-only or all non-open cached remote media files.*
- **Functions**:
  - `_utc_now_iso()` [L28-L29]
  - `_parse_iso_ts(val)` [L32-L41]
  - `format_bytes_human(num_bytes)` [L44-L53] — *Format a byte count as a readable size string (e.g. '1.42 GB', '312.5 MB').*
  - `_resolve_app_data_root()` [L56-L66] — *Resolve the writable application data directory without importing Qt.*
  - `get_remote_media_cache_dir(base_dir)` [L69-L83] — *Return (and create if needed) the managed remote media cache root directory.*
  - `is_path_inside_cache(file_path, cache_dir)` [L86-L98] — *Strictly verify that ``file_path`` resides inside the managed cache directory.*
  - `make_cache_key(provider, source_id, quality_preset)` [L101-L108] — *Build a deterministic cache key for a remote source item.*
  - `build_remote_media_source_record(provider, source_url, source_id, quality_preset, cached_filename, cache_key, title, upload_date, estimated_size_bytes, extra)` [L111-L149] — *Create a portable `.rtvs` `remote_media_source` metadata dictionary.*

### `remote_media_cache_dialog.py` (447 lines)
*Qt Dialog for inspecting and managing the Managed Remote Media Cache (YouTube & WordPress).*
- **Public Exports (`__all__`)**: CACHE_CAP_OPTIONS, get_configured_cache_cap_gb, ManageCachedMediaDialog, find_redownload_provider, reattach_downloaded_media_to_project, prompt_redownload_missing_remote_media
- **class `ManageCachedMediaDialog(QDialog)`** (lines 52–338):
  *Inspect, cap, and manually prune cached YouTube and WordPress remote downloads.*
  - `__init__(self, parent, main_window, cache_manager)` [L55-L72]
  - `_active_protected_paths(self)` [L74-L82]
  - `_build_ui(self)` [L84-L172]
  - `_collect_plugin_maintenance_actions(self)` [L174-L190]
  - `refresh_table(self)` [L192-L242]
  - `_on_cap_changed(self)` [L244-L257]
  - `_on_delete_selected(self)` [L259-L300]
  - `_on_clear_exported(self)` [L302-L319]
  - `_on_clear_all(self)` [L321-L338]
- **Functions**:
  - `get_configured_cache_cap_gb(settings_store)` [L41-L49] — *Read the user's configured Remote Media Cache limit in GB (0.0 = Unlimited).*
  - `find_redownload_provider(main_window, source_meta)` [L341-L357] — *Locate an enabled plugin capable of re-downloading ``source_meta`` (decoupled from plugins/).*
  - `reattach_downloaded_media_to_project(main_window, media_path)` [L360-L391] — *Bind a newly re-downloaded remote media file onto an already-loaded .rtvs project.*
  - `prompt_redownload_missing_remote_media(main_window, source_meta, parent)` [L394-L437] — *Offer 1-click re-download when an opened .rtvs project's cached remote media is missing.*

### `roadmap_manager.py` (260 lines)
*roadmap_manager.py — Automated Roadmap & N-1 Sliding-Window Management Engine*
- **class `RoadmapManager`** (lines 45–206):
  - `__init__(self, roadmap_path)` [L46-L49]
  - `load(self)` [L51-L54]
  - `save(self)` [L56-L57]
  - `get_sections_info(self)` [L59-L102] — *Parse TOC and identify release sections.*
  - `audit(self)` [L104-L149] — *Audit roadmap.txt against N-1 sliding window and status tracking invariants.*
  - `set_item_status(self, item_num, status)` [L151-L174] — *Synchronously update the status checkbox for an item (e.g. '2.1', '3.2') to [x], [-], or [ ].*
  - `sync_current_version(self, target_version)` [L176-L198] — *Synchronize the current release version in roadmap.txt to target_version or prs_shared.py.*
  - `count_item_statuses(self)` [L200-L206] — *Count completed, in-progress, and planned items in the roadmap.*
- **Functions**:
  - `get_current_app_version()` [L23-L43] — *Extract PROJECT_VERSION from core_utils.py or prs_shared.py.*
  - `main()` [L208-L257]

### `runtime_manager.py` (1009 lines)
- **class `RuntimeManager`** (lines 367–1009):
  *Manages isolated Python virtual environments for ML features with auto-upgrade support.*
  - `__init__(self, base_dir)` [L370-L381]
  - `get_last_error(self)` [L383-L385] — *Returns the most recent detailed error message from environment setup or execution.*
  - `get_env_dir(self, feature_name)` [L387-L388]
  - `get_manifest_path(self, feature_name)` [L390-L391]
  - `_get_raw_executable(self, feature_name)` [L393-L397]
  - `get_executable(self, feature_name)` [L399-L405] — *Returns the path to the python executable inside the target feature environment if valid.*
  - `resolve_target_python(self, target_version)` [L407-L439] — *Finds a matching Python binary on the host system for building the environment.*
  - `bundled_uv_path(self)` [L442-L470] — *Return the uv binary shipped with the application across Windows, macOS, and Linux, or None if unavailable.*
  - `ensure_uv(self, progress_cb)` [L472-L548] — *Locates bundled or system uv, or automatically downloads standalone uv for the active OS/arch.*
  - `_get_uv_env(self)` [L550-L564] — *Constructs environment dictionary with managed Python directory for uv.*
  - `_find_extracted_python(self, target_version)` [L566-L596] — *Scan managed python directory for a working extracted python binary.*
  - `_download_standalone_python(self, target_version, progress_cb)` [L598-L635] — *Directly download and extract standalone CPython distribution without symlinks.*
  - `ensure_managed_python(self, target_version, progress_cb)` [L637-L693] — *Provision a private Python runtime with uv when the host has no matching Python.*
  - `kill_all_subprocesses(self)` [L695-L697] — *Force terminate any lingering isolated worker subprocesses.*
  - `remove_environment(self, feature_name)` [L699-L739] — *Remove an isolated feature environment without touching its models.*
  - `prune_cuda_artifacts(env_dir)` [L742-L750] — *No-op safeguard retained for backward compatibility with callers.*
  - `get_runtime_executable(self, feature_name, progress_cb)` [L752-L756] — *Ensure and return the executable for an isolated feature runtime.*
  - `get_plugin_requirements(self, feature_name, plugin_dir)` [L758-L787] — *Read requirements-runtime.txt from plugin directory if available, fallback to ENV_CONFIGS.*
  - `is_env_up_to_date(self, feature_name)` [L789-L812] — *Verifies if environment exists and matches current config version and specs.*
  - `write_manifest(self, feature_name, python_used, packages)` [L814-L834] — *Writes configuration metadata upon successful environment creation.*
  - `ensure_environment(self, feature_name, force_rebuild, progress_cb, plugin_dir, cancel_event)` [L836-L1009] — *Creates or upgrades an isolated feature environment.*
- **Functions**:
  - `register_process(proc)` [L41-L49] — *Register an active Popen process for teardown monitoring.*
  - `unregister_process(proc)` [L52-L60] — *Remove completed process from tracking.*
  - `kill_all_subprocesses()` [L63-L78] — *Force terminate any lingering isolated worker subprocesses.*
  - `_robust_urlretrieve(url, destination, timeout)` [L81-L127] — *Download url to destination with explicit timeout, SSL certificate verification, and atomic write.*
  - `_emit_progress(progress_cb, percent, message)` [L130-L143] — *Safely emit progress supporting both 1-argument (message) and 2-argument (percent, message) callbacks.*
  - `_run_pip_with_progress(cmd, feature_name, packages, progress_cb, env, creationflags, start_pct, end_pct, cancel_event)` [L146-L261] — *Execute pip or uv pip with real-time output monitoring and progress reporting.*
  - `detect_nvidia_gpu()` [L333-L347] — *Best-effort check for a usable NVIDIA GPU on this machine, so the*
  - `_remove_macos_quarantine(target_path)` [L350-L364] — *Strip Gatekeeper com.apple.quarantine attribute on macOS for standalone executables.*

### `scripts/capture_guide_screenshots.py` (152 lines)
*Programmatic headless screenshot generator for RTVS3 user guides.*
- **class `MockCaptureMainWindow`** (lines 24–69):
  *Mock main window providing realistic project data for guide screenshots.*
  - `__init__(self)` [L26-L63]
  - `_get_transcript_text_slice(self, start, end)` [L65-L66]
  - `get_effective_story_author_and_category_ids(self, story_idx)` [L68-L69]
- **Functions**:
  - `capture_widget(widget, output_path, size)` [L72-L87] — *Render a QWidget to a high-resolution PNG image file capped at max 850px width.*
  - `main()` [L90-L148]

### `scripts/dev_check.py` (901 lines)
*scripts/dev_check.py - Ultra-Fast Pre-Flight Development & AI Safety Gate*
- **Functions**:
  - `check_syntax()` [L31-L42] — *Compiles all tracked python files in root and scripts.*
  - `check_typing_stubs()` [L45-L51] — *Verifies interface stubs for modules exceeding 800 lines.*
  - `check_preview_sync()` [L54-L60] — *Ensures zero-dependency preview files match prs_shared.py.*
  - `check_modular_budget()` [L63-L97] — *Guards against new monolithic files exceeding the 1,000 line ceiling.*
  - `_ctor_has_explicit_parent(call_node, cname)` [L110-L127] — *Return True if a Qt widget constructor call passes an explicit parent argument.*
  - `_is_literal_false_visibility(call_node, attr)` [L130-L135]
  - `_iter_direct_nodes(stmts)` [L138-L150] — *Yield AST nodes inside *stmts* without descending into nested def/class definitions.*
  - `check_qt_orphan_widget_flashes(root_dir)` [L153-L278] — *Static AST guard: flag setVisible(non-False) / setRowVisible(..., non-False) on unparented*
  - `_iter_prod_py_files(root_dir)` [L281-L290]
  - `check_mainwindow_contracts(root_dir)` [L293-L357] — *Static contract guard: verify MainWindow mixin self.<method>() and main_window/app/owner calls exist.*
  - `check_qt_safety_hygiene(root_dir)` [L360-L410] — *Static guard: QDialog QThread teardown, QPixmap.scaled, QWidget reject/done, and triggered(bool) traps.*
  - `check_security_and_pipe_hygiene(root_dir)` [L413-L437] — *Static guard: tarfile extraction link/filter safety and subprocess dual-pipe deadlock checks.*
  - `check_windows_and_frozen_hygiene(root_dir)` [L440-L481] — *Static guard: Windows subprocess CREATE_NO_WINDOW flags and frozen-safe diagnostic tests.*
  - `check_shortcut_and_class_hygiene(root_dir)` [L484-L518] — *Verify shortcut alias disjointness and zero duplicate method definitions in classes.*
  - `check_async_and_import_hygiene(root_dir)` [L521-L653] — *Static guard: missing stdlib imports (os/json/re/etc.) and callback-before-state-clear in finished handlers.*
  - `check_live_shortcut_and_handoff_e2e(root_dir)` [L656-L792] — *Run an isolated offscreen Qt E2E probe verifying live shortcut dispatch and Story Builder handoff.*
  - `check_responsive_layout_audit(root_dir)` [L795-L801] — *Run static fixed-size AST check and (when PySide6 is available) live offscreen multi-resolution layout audit.*
  - `check_qsettings_parity(root_dir)` [L804-L808] — *Verify QSettings keys written in Preferences/UI match keys read across production code.*
  - `check_worker_dialog_signatures(root_dir)` [L811-L815] — *Verify QThread/Worker/QDialog instantiations match their __init__ signatures.*
  - `check_reliability_invariants(root_dir)` [L818-L822] — *Verify undefined common imports, invalid Qt APIs, shortcut IDs, trim metadata, and packaging parity.*
  - `check_embedded_guides_sync(root_dir)` [L825-L832] — *Verify embedded_guides.py matches all EN and ES markdown guides in docs/guides/.*
  - `check_regression_tests()` [L835-L843] — *Executes change-aware Tier 2 diagnostic test suite.*
  - `main()` [L846-L897]

### `scripts/generate_pyi_stubs.py` (214 lines)
*generate_pyi_stubs.py — Automated Interface Typing Stub (.pyi) Generator.*
- **class `StubTransformer(ast.NodeTransformer)`** (lines 48–87):
  *AST transformer that strips function bodies and replaces defaults with Ellipsis.*
  - `visit_FunctionDef(self, node)` [L51-L57]
  - `visit_AsyncFunctionDef(self, node)` [L59-L65]
  - `visit_ClassDef(self, node)` [L67-L87]
- **Functions**:
  - `generate_stub_source(py_path)` [L90-L128] — *Generate clean .pyi stub content from a Python source file using AST.*
  - `get_large_modules(root, line_threshold)` [L131-L146] — *Find all application Python modules exceeding the line threshold.*
  - `generate_stub_file(py_path)` [L149-L154] — *Generate and write a .pyi stub next to the source file.*
  - `main()` [L157-L210]

### `scripts/generate_symbol_index.py` (380 lines)
*generate_symbol_index.py — Fast AST Symbol Indexer & Repository Map Engine.*
- **Functions**:
  - `parse_function_signature(node)` [L48-L77] — *Format function name and parameter names into a compact signature string.*
  - `analyze_file(filepath)` [L80-L157] — *Parse a single Python file with AST and extract structural outline and symbols.*
  - `scan_repository()` [L160-L184] — *Scan all Python modules across the repository and build index data.*
  - `generate_index_markdown(index_data)` [L187-L258] — *Generate a clean, token-dense markdown catalog of all files and their symbols.*
  - `print_file_outline(filepath, index_data)` [L261-L293] — *Print a compact, high-density outline of a single file with line numbers.*
  - `search_symbols(query, index_data)` [L296-L319] — *Search for symbols across all indexed files.*
  - `build_and_save_index()` [L322-L342] — *Build the symbol index and save both JSON and Markdown into .codemaps/.*
  - `main()` [L345-L376]

### `scripts/layout_audit.py` (440 lines)
*Responsive Layout, DPI Scaling & Text-Clipping Audit Engine for Radio & TV Story Segmenter.*
- **Functions**:
  - `_iter_prod_py_files(root_dir)` [L52-L60]
  - `_const_str(node)` [L63-L66]
  - `_const_num(node)` [L69-L72]
  - `_is_meaningful_label(text)` [L75-L80] — *Return True if text is a real word/label (not an icon-only glyph or 1-2 char symbol).*
  - `_target_name(node)` [L83-L88]
  - `_call_class_name(node)` [L91-L96]
  - `_scan_file_static(path, root_dir)` [L99-L243]
  - `check_responsive_layout_static(root_dir, strict)` [L246-L272] — *Run static AST scan for brittle fixed-size patterns and dialog probe registry integrity.*
  - `check_live_responsive_layout_e2e(root_dir, viewports, scale_factor, lang, strict, dialog_filter)` [L275-L340] — *Run an offscreen Qt multi-resolution, multi-dialog responsive layout & clipping probe.*
  - `check_live_responsive_layout_matrix(root_dir, scales, langs, strict, dialog_filter)` [L343-L376] — *Sweep all languages x DPI scale factors (default EN/ES at 100% and 150% DPI).*
  - `main()` [L379-L435]

### `scripts/layout_audit_dialogs.py` (905 lines)
*Dialog Probe Registry & Live Offscreen Qt Probe Runner for Layout Audits.*
- **class `DialogProbeSpec(NamedTuple)`** (lines 23–30):
  *Metadata describing a dialog probed during live layout audits.*
- **Functions**:
  - `_resolve_module_path(root_dir, module_name)` [L105-L113]
  - `_find_unregistered_dialogs(root_dir, specs, exempt)` [L116-L156] — *Auto-discover production QDialog subclasses missing from DIALOG_PROBE_SPECS.*
  - `verify_dialog_probe_registry(root_dir, specs)` [L159-L248] — *Statically verify every dialog spec resolves cleanly and no new QDialog was left unregistered.*
  - `evaluate_dialog_geometry_issues(label, viewport, *, init_size, shown_size, size_hint, min_size_hint, has_explicit_init_size, has_scroll_area, tall_threshold, tolerance)` [L251-L323] — *Pure-Python evaluator checking a dialog's default start size and post-show geometry.*
  - `_instantiate_dialog(spec, win, lang)` [L326-L515] — *Instantiate a dialog from ``DIALOG_PROBE_SPECS`` with lightweight offline fixtures.*
  - `run_live_offscreen_probe()` [L518-L901] — *Execute the live offscreen PySide6 multi-viewport & multi-dialog geometry audit.*

### `scripts/log_summary.py` (150 lines)
*log_summary.py — Compact Error & Exception Extraction Engine*
- **Functions**:
  - `is_project_frame(filepath)` [L35-L40] — *Determine if a file path belongs to the application rather than external/standard libraries.*
  - `extract_log_summary(raw_log)` [L42-L128] — *Extract a high-density summary from a raw log or traceback string.*
  - `main()` [L130-L147]

### `scripts/modular_audit.py` (851 lines)
*scripts/modular_audit.py — AST Decomposition Suggester & Modular Budget Guard.*
- **class `ModuleStructure`** (lines 109–282):
  *Detailed structural metrics extracted from a Python module.*
  - `__init__(self, file_path)` [L112-L129]
  - `_analyze(self)` [L131-L205]
  - `_extract_class_info(self, node, lines)` [L207-L235]
  - `_extract_func_info(self, node, lines)` [L237-L246]
  - `_classify_domain(name, bases, method_names)` [L249-L282] — *Classifies a class or function into a logical domain based on naming and signatures.*
- **class `DecompositionPlan`** (lines 289–451):
  *Proposed modular decomposition plan for a monolithic source file.*
  - `__init__(self, structure)` [L292-L300]
  - `_classify_method_domain(m_name)` [L303-L313]
  - `_build_plan(self)` [L315-L418]
  - `render_markdown_blueprint(self)` [L420-L451]
- **Functions**:
  - `_is_grandfathered_legacy(structure)` [L84-L90]
  - `_is_test_or_diagnostic_module(structure)` [L93-L102]
  - `scan_repository(root_dir)` [L458-L470] — *Scans all Python modules in the repository, excluding build/venv directories.*
  - `print_audit_report(structures, warn_threshold, hard_ceiling, sort_by)` [L473-L514] — *Prints a formatted terminal table showing modularity compliance.*
  - `check_budget_guard(structures, hard_ceiling, warn_threshold, exempt_paths, strict, cohesive_ceiling)` [L517-L587] — *Programmatic budget check aligned with AGENTS.md Section 10.*
  - `check_single_responsibility(structure, strict)` [L590-L673] — *Analyzes AST domain classification to verify Single Responsibility & Domain Separation.*
  - `print_srp_report(results, strict)` [L676-L720] — *Prints a structured terminal report for Single Responsibility & Domain Separation.*
  - `main()` [L723-L847]

### `scripts/static_audit_rules_ext.py` (425 lines)
*Extended static reliability & security AST gates for scripts/static_wiring_audits.py.*
- **Functions**:
  - `check_packaging_pyside6_and_lazy_imports(root_dir, trees)` [L21-L81] — *Verify every PySide6.Qt* import and lazily imported local UI module is registered for frozen builds.*
  - `check_bare_worker_finished_disconnect(root_dir, trees)` [L84-L116] — *Catch bare worker.finished.disconnect() in files that also wire worker.finished -> thread.quit.*
  - `check_wordpress_safe_redirect_requests(root_dir)` [L119-L140] — *Ensure WordPressClient uses _get_request/_post_request/_post_multipart instead of bare requests.get/post.*
  - `check_embedded_cleanup_propagation(root_dir)` [L143-L158] — *Verify known dialogs hosting embedded WordPress tabs/pages propagate .cleanup() on close/done.*
  - `check_story_builder_muted_exporter_parity(root_dir)` [L161-L182] — *Verify every Story Builder exporter in assembly/exporter.py handles clip.is_muted.*
  - `check_close_event_is_closing_reset(root_dir, trees)` [L185-L204] — *Verify closeEvent() resets self._is_closing = False before any event.ignore() after setting it True.*
  - `check_aligned_pcm_frombuffer(root_dir, trees)` [L207-L221] — *Verify np.frombuffer(raw, dtype=np.int16|float32) in worker pipe loops has sample-width alignment.*
  - `check_app_data_store_registry(root_dir, trees)` [L224-L270] — *Ensure every *.json file under get_app_data_dir() is registered in backup_manager.*
  - `check_show_profile_wp_field_consumption(root_dir, trees)` [L273-L361] — *Verify every WordPress post dict key written by wp_show_profile.py is consumed during export.*
  - `check_preferences_terminal_consumption(root_dir, trees)` [L364-L408] — *Flag QSettings keys written in Preferences tabs that are never read by any runtime module.*
  - `run_extended_static_audit_rules(root_dir, trees)` [L411-L425] — *Run all 10 extended static audit rules and return a list of violation strings (empty = all pass).*

### `scripts/static_wiring_audits.py` (996 lines)
*scripts/static_wiring_audits.py - High-signal AST static wiring audits for Tier 1 pre-flight checks.*
- **Functions**:
  - `_iter_prod_files(root_dir)` [L32-L56] — *Return all production Python source files (excluding tests, scripts, caches, builds).*
  - `_parse_prod_trees(root_dir)` [L59-L66]
  - `check_qsettings_key_parity(root_dir)` [L69-L121] — *Audit literal QSettings keys across production modules for write-only or read-only drift.*
  - `_extract_init_signature(cls_node, rel_path)` [L124-L149]
  - `check_worker_and_dialog_call_signatures(root_dir)` [L152-L229] — *Verify every QThread/Worker/QDialog/QMainWindow instantiation matches its __init__ signature.*
  - `_is_mainwin_expr(node)` [L256-L266]
  - `check_mainwindow_getattr_contracts(root_dir)` [L269-L322] — *Flag `getattr(main_win, '<literal>', ...)` calls referencing attributes never defined on MainWindow/mixins.*
  - `check_static_reliability_invariants(root_dir)` [L342-L506] — *Deterministic checks for recurring reliability regressions:*
  - `check_class_self_getattr_contracts(root_dir)` [L509-L617] — *Flag `getattr(self, '_attr', ...)` on concrete non-mixin classes when `_attr` is never assigned.*
  - `check_dialog_qthread_teardown(root_dir)` [L620-L722] — *Verify every QDialog that owns QThread worker attributes cleans up all of them across close/reject/accept.*
  - `check_menu_button_double_arrows(root_dir)` [L725-L757] — *Flag widgets that attach a QMenu via setMenu() while also embedding a literal dropdown arrow glyph (▾/▼/⌄) in setText().*
  - `check_qthread_signal_shadow_and_gui_gil(root_dir)` [L760-L818] — *Flag QThread subclasses that shadow QThread.finished with `finished = Signal(...)`,*
  - `check_function_scope_undefined_names(root_dir)` [L821-L958] — *Use Python's stdlib symtable to detect undefined names inside functions/methods*
  - `check_assembly_clip_reconcile_parity(root_dir)` [L961-L971] — *Verify persisted AssemblyClip fields stay synced between _register_clip_meta and reconcile_runs_to_clips.*
  - `check_signal_bool_signature_traps(root_dir, trees)` [L974-L993] — *Catch .triggered.connect(self.m) / .clicked.connect(self.m) bindings passing Qt bool into non-bool first args.*

### `scripts/sync_embedded_guides.py` (102 lines)
*Synchronize embedded_guides.py from docs/guides/*.md (English) and docs/guides/es/*.md (Spanish).*
- **Functions**:
  - `_load_guides(base_dir)` [L28-L35]
  - `build_embedded_guides_source()` [L38-L77]
  - `main(argv)` [L80-L98]

### `sentence_boundaries.py` (140 lines)
*Context-aware sentence-boundary and abbreviation detection for Radio & TV Segmenter.*
- **Public Exports (`__all__`)**: ALWAYS_PRE_NOUN_TITLES, CAPITALIZED_PRE_NOUN_TITLES, MID_CLAUSE_CONNECTORS, MONTH_ABBREVS, NUMBER_PREFIX_ABBREVS, AMBIGUOUS_ABBREVS, is_ambiguous_abbreviation, is_non_terminal_abbreviation, is_sentence_end
- **Functions**:
  - `_extract_last_word(text)` [L57-L64]
  - `is_ambiguous_abbreviation(text)` [L67-L75] — *Return True when text ends with a multi-dot acronym or sentence-finalizable abbreviation.*
  - `is_non_terminal_abbreviation(text, next_word, language)` [L78-L109] — *Return True when a trailing period belongs to a non-terminal abbreviation rather than sentence end.*
  - `is_sentence_end(text, next_word, language)` [L112-L127] — *Return True if text terminates a sentence, honoring non-terminal abbreviations and titles.*

### `shortcuts/__init__.py` (26 lines)
*shortcuts package — Modular Keyboard Shortcuts Management Subsystem.*
- **Public Exports (`__all__`)**: ShortcutDef, SHORTCUT_DEFINITIONS, get_platform_default, format_sequence_display, normalize_sequence_string, _get_shortcuts_theme_mode, ShortcutsManager, KeySequenceRecorderEdit, KeyboardShortcutsPage

### `shortcuts/definitions.py` (22 lines)
*shortcuts/definitions.py — Shortcut definitions and schema re-exports for keyboard shortcut management.*
- **Public Exports (`__all__`)**: ShortcutDef, SHORTCUT_DEFINITIONS, ACTION_ALIASES, get_platform_default, format_sequence_display, normalize_sequence_string, _get_shortcuts_theme_mode

### `shortcuts/dialogs.py` (623 lines)
*shortcuts/dialogs.py — Preferences page for keyboard shortcuts configuration.*
- **class `KeyboardShortcutsPage(QWidget)`** (lines 34–623):
  *Preferences page that provides a searchable table of all customizable shortcuts,*
  - `__init__(self, shortcuts_manager, parent_window, parent)` [L38-L53]
  - `_init_ui(self)` [L55-L281]
  - `_sort_by_action_name(self)` [L283-L289] — *Arrange table alphabetically by Action Name (Column 0).*
  - `_sort_by_category(self)` [L291-L297] — *Arrange table grouped by Category (Column 1).*
  - `_on_header_section_clicked(self, logical_index)` [L299-L316] — *Handle header column click to sort and update arrange toggle buttons.*
  - `_sort_table(self)` [L318-L321] — *Sort table rows by active sort column and order.*
  - `_on_lookup_sequence_changed(self, candidate_seq)` [L323-L378] — *Lookup action bound to candidate key sequence and update UI card.*
  - `_clear_lookup(self)` [L380-L385] — *Reset lookup tool state.*
  - `_on_lookup_jump_clicked(self)` [L387-L402] — *Scroll to and select the matched action in the table.*
  - `_populate_table(self)` [L404-L442]
  - `_update_status_item(self, item, action_id)` [L444-L472]
  - `_filter_table(self)` [L474-L493]
  - `_on_row_selected(self)` [L495-L528]
  - `_on_new_sequence_recorded(self, new_seq)` [L530-L533]
  - `_reset_selected_to_default(self)` [L535-L539]
  - `_apply_pending_change(self, action_id, new_seq)` [L541-L556]
  - `_check_conflict(self, candidate_seq, excluding_action_id)` [L558-L584]
  - `_reassign_conflict(self)` [L586-L591] — *Remove shortcut from conflicting action and assign to current selected action.*
  - `_confirm_reset_all(self)` [L593-L606]
  - `_on_save_clicked(self)` [L608-L615]
  - `save_shortcuts(self)` [L617-L623] — *Commit all pending shortcut changes to QSettings and apply to the MainWindow.*

### `shortcuts/manager.py` (243 lines)
*shortcuts/manager.py — Core ShortcutsManager coordinator and QSettings integration.*
- **class `ShortcutsManager(QObject)`** (lines 19–243):
  *Central repository and coordinator for all configurable application shortcuts.*
  - `__init__(self, settings_store)` [L24-L30]
  - `load(self)` [L32-L51] — *Read customized shortcut overrides from QSettings.*
  - `get_definitions(self)` [L53-L54]
  - `get_definition(self, action_id)` [L56-L61]
  - `get_default_shortcut(self, action_id)` [L63-L68]
  - `get_current_shortcut(self, action_id)` [L70-L76]
  - `is_customized(self, action_id)` [L78-L84]
  - `set_shortcut(self, action_id, new_seq)` [L86-L101] — *Set a shortcut override for action_id. Passing empty string or None sets to None.*
  - `reset_shortcut(self, action_id)` [L103-L109] — *Reset a single shortcut back to its platform default.*
  - `reset_all(self)` [L111-L113] — *Reset all shortcuts back to application defaults.*
  - `save(self)` [L115-L126] — *Persist all overrides to QSettings and emit notification signal.*
  - `find_conflict(self, candidate_seq, excluding_action_id)` [L128-L144] — *Check if candidate_seq is already bound to another action.*
  - `apply_to_window(self, window)` [L146-L243] — *Update shortcuts on all QAction and QShortcut objects on MainWindow,*

### `shortcuts/schema.py` (1289 lines)
*shortcuts/schema.py — Shortcut definitions, dataclass models, and string helpers.*
- **class `ShortcutDef`** (lines 13–22):
- **Functions**:
  - `_get_shortcuts_theme_mode()` [L25-L27] — *Retrieve active theme mode ('light', 'dark', or 'high_contrast').*
  - `get_platform_default(defn)` [L30-L37] — *Return the platform-adapted default shortcut string for a definition.*
  - `format_sequence_display(seq_str)` [L40-L49] — *Format key sequence into clean user-readable text for current OS.*
  - `normalize_sequence_string(seq_str)` [L52-L59] — *Return portable normalized representation of a shortcut string.*

### `shortcuts/widgets.py` (151 lines)
*shortcuts/widgets.py — Interactive Key Sequence Recorder and Input widgets.*
- **class `KeySequenceRecorderEdit(QLineEdit)`** (lines 11–151):
  *Interactive input widget that captures key presses and formats them into a shortcut sequence.*
  - `__init__(self, parent)` [L16-L24]
  - `set_sequence(self, seq_str)` [L26-L28]
  - `get_sequence(self)` [L30-L31]
  - `start_recording(self)` [L33-L52]
  - `stop_recording(self)` [L54-L69]
  - `mousePressEvent(self, event)` [L71-L74]
  - `focusInEvent(self, event)` [L76-L79]
  - `focusOutEvent(self, event)` [L81-L84]
  - `keyPressEvent(self, event)` [L86-L151]

### `shortcuts_manager.py` (30 lines)
*Shortcuts Manager for Radio & TV Story Segmenter (Compatibility Façade).*
- **Public Exports (`__all__`)**: ShortcutDef, SHORTCUT_DEFINITIONS, get_platform_default, format_sequence_display, normalize_sequence_string, _get_shortcuts_theme_mode, ShortcutsManager, KeySequenceRecorderEdit, KeyboardShortcutsPage

### `show_profile_dialog.py` (698 lines)
*Show Profile Editor Dialog for Unified Show Profiles.*
- **Public Exports (`__all__`)**: ShowProfileEditorDialog
- **class `ShowProfileEditorDialog(QDialog)`** (lines 41–695):
  *Modal dialog for creating or editing a Unified Show Profile.*
  - `__init__(self, profile, *, existing_names, settings_store, parent)` [L44-L82]
  - `_build_ui(self)` [L84-L361]
  - `_refresh_id3_presets_combo(self, select_name)` [L363-L378]
  - `_browse_export_dir(self)` [L380-L384]
  - `_sync_podcast_feed_enabled(self)` [L386-L390]
  - `_update_id3_preset_preview(self)` [L392-L453]
  - `_open_id3_presets_editor(self)` [L455-L468]
  - `_populate_from_profile(self, profile)` [L470-L568]
  - `collect_profile(self)` [L570-L674] — *Collect current form fields into a normalized Show Profile dict.*
  - `_on_accept(self)` [L676-L691]
  - `get_profile(self)` [L693-L695] — *Return the accepted normalized Show Profile, or None if cancelled.*

### `show_profiles.py` (602 lines)
*Headless Unified Show Profiles storage, normalization, and sparse application.*
- **Public Exports (`__all__`)**: ACTIVE_SHOW_PROFILE_KEY, DEFAULT_SHOW_PROFILE_KEY, apply_filename_prefix, apply_show_profile_core, delete_show_profile, duplicate_show_profile, format_profile_summary, get_active_show_profile_name, get_default_show_profile_name, get_show_profile, get_show_profiles_path, load_show_profiles, normalize_show_profile, read_cached_wp_metadata, save_show_profile, set_active_show_profile_name, set_default_show_profile_name
- **Functions**:
  - `get_show_profiles_path()` [L44-L51] — *Return the canonical path to the user's `show_profiles.json` file.*
  - `_coerce_int_list(values)` [L54-L67]
  - `_coerce_str_list(values)` [L70-L86]
  - `_coerce_optional_bool(value)` [L89-L101]
  - `_normalize_wordpress_section(raw_wp)` [L104-L117]
  - `normalize_show_profile(data, name_override)` [L120-L141] — *Normalize a raw Show Profile dictionary into canonical sparse form.*
  - `apply_filename_prefix(base_name, new_prefix, previous_prefix)` [L144-L164] — *Apply or swap a Show Profile filename prefix cleanly without duplicating it.*
  - `_read_raw_profiles_file(path)` [L167-L183]
  - `_write_raw_profiles_file(path, data)` [L186-L203]
  - `load_show_profiles(profiles_path)` [L206-L210] — *Load all saved Show Profiles sorted case-insensitively by name.*
  - `get_show_profile(name, profiles_path)` [L213-L225] — *Retrieve a single Show Profile by exact or case-insensitive name.*
  - `save_show_profile(profile, profiles_path, *, previous_name)` [L228-L249] — *Create or update a Show Profile (supporting rename via `previous_name`).*
  - `delete_show_profile(name, profiles_path)` [L252-L270] — *Delete a Show Profile by exact or case-insensitive name. Returns True if removed.*
  - `duplicate_show_profile(source_name, new_name, profiles_path)` [L273-L286] — *Clone an existing Show Profile under `new_name`.*
  - `_resolve_settings_store(settings_store, main_window)` [L289-L300]
  - `get_default_show_profile_name(settings_store, main_window)` [L303-L311] — *Return the user's configured default Show Profile name (or '').*
  - `set_default_show_profile_name(name, settings_store, main_window)` [L314-L323] — *Persist the user's default Show Profile name in QSettings.*
  - `get_active_show_profile_name(main_window, settings_store)` [L326-L342] — *Resolve the active Show Profile for the current project, falling back to default.*
  - `set_active_show_profile_name(name, main_window, settings_store)` [L345-L360] — *Record the active Show Profile name on the project metadata and QSettings.*
  - `apply_show_profile_core(profile, *, main_window, settings_store, id3_presets_path, only_if_empty)` [L363-L491] — *Apply core (non-plugin) Show Profile defaults sparsely.*
  - `format_profile_summary(profile)` [L494-L550] — *Build a compact plain-text summary of populated defaults in a Show Profile.*
  - `read_cached_wp_metadata(settings_store)` [L553-L581] — *Read cached WordPress categories, authors, and podcast feeds from QSettings.*

### `snapshot_manager.py` (276 lines)
*Snapshot Manager for Radio & TV Story Segmenter*
- **Functions**:
  - `load_manifest()` [L50-L57]
  - `save_manifest(data)` [L60-L63]
  - `get_current_project_version()` [L66-L85]
  - `ensure_git_repo()` [L88-L94] — *Ensure git repo is initialized with standard identity.*
  - `create_snapshot(name, is_stable, is_verified_stable)` [L97-L165]
  - `list_snapshots()` [L168-L190]
  - `restore_snapshot(name)` [L193-L247]
  - `main()` [L250-L272]

### `speaker_dialog_refinement_mixin.py` (560 lines)
*Radio & TV Story Segmenter — Speaker Dialog Refinement & Turn Merging Mixin.*
- **class `SpeakerDialogRefinementMixin`** (lines 46–560):
  *Mixin for competitive speaker run refinement, word synchronization, and turn merging.*
  - `refine_speaker_run_between_confirmed_anchors(self, start_idx, end_idx, spk_a, spk_b)` [L49-L132]
  - `prompt_refine_speaker_run(self, start_idx, end_idx)` [L134-L306]
  - `sync_segment_words(self, segment, new_text, word_formats)` [L308-L400]
  - `merge_speakers(self, source_speaker, target_speaker)` [L402-L472]
  - `open_speaker_manager_dialog(self, modal)` [L474-L504]
  - `merge_contiguous_speaker_segments(self)` [L506-L560]

### `speaker_dialogs.py` (931 lines)
*speaker_dialogs.py — Dialogs for speaker renaming, turn assignment, and cluster management.*
- **Public Exports (`__all__`)**: ChangeSpeakerDialog, SpeakerManagerDialog, SpeakerNameDelegate
- **class `ChangeSpeakerDialog(QDialog)`** (lines 25–111):
  *Dialog prompting whether to apply a speaker name change to all instances or a single turn.*
  - `__init__(self, current_name, target_name, seg_idx, parent, show_save_voice_profile, already_saved_voice_profile)` [L28-L95]
  - `_on_all(self)` [L97-L99]
  - `_on_subsequent(self)` [L101-L103]
  - `_on_single(self)` [L105-L107]
  - `save_to_station_voices(self)` [L110-L111]
- **class `SpeakerNameDelegate(QStyledItemDelegate)`** (lines 135–202):
  *Delegate for inline double-click editing of speaker names with Tab progression.*
  - `__init__(self, dialog)` [L138-L140]
  - `createEditor(self, parent, option, index)` [L142-L167]
  - `eventFilter(self, editor, event)` [L169-L202]
- **class `SpeakerManagerDialog(QDialog)`** (lines 205–931):
  *Manager dialog for inspecting, aliasing, and merging detected speaker clusters.*
  - `__init__(self, parent)` [L208-L261]
  - `_is_gui_thread(self)` [L263-L271] — *Check whether execution is on the main Qt GUI thread.*
  - `_get_audio_source_url(self)` [L273-L288]
  - `_get_sample_duration(self)` [L290-L298] — *Retrieve the configured speaker sample preview duration in seconds (default 3.0s).*
  - `_find_speaker_sample_range(self, speaker_name)` [L300-L328] — *Resolve a clean representative utterance (start_s, duration_s) for the speaker cluster.*
  - `_play_speaker_sample(self, speaker_name)` [L330-L373] — *Play a non-blocking 3-second sample for the specified speaker without altering timeline state.*
  - `_stop_sample_playback(self)` [L375-L389] — *Cease any active sample audio playback and reset UI button text.*
  - `_on_preview_playback_state_changed(self, state)` [L391-L394]
  - `_on_preview_media_status_changed(self, status)` [L396-L402]
  - `_init_ui(self)` [L404-L501]
  - `_schedule_debounced_save(self)` [L503-L507] — *Schedule a debounced full-project save 500ms after the last speaker rename.*
  - `cancel_debounced_save(self)` [L509-L513] — *Cancel any pending debounced project save (e.g. when the user discards changes on exit).*
  - `_flush_debounced_save(self)` [L515-L526] — *Immediately execute any pending debounced project save.*
  - `_populate(self)` [L528-L680]
  - `_start_inline_edit_on_row(self, row)` [L682-L690]
  - `_on_table_item_changed(self, item)` [L692-L714]
  - `_rename_speaker(self, current_name, raw_id)` [L716-L724]
  - `_apply_speaker_rename(self, current_name, target, raw_id)` [L726-L776]
  - `_merge_speaker_into(self, source_name)` [L778-L805]
  - `_on_quick_merge(self)` [L807-L832]
  - `_on_toggle_station_voice(self, speaker_name, checked, checkbox)` [L834-L859]
  - `_on_fix_speaker_names(self)` [L861-L868]
  - `_on_open_voice_profiles(self)` [L870-L874]
  - `_release_sample_player(self)` [L876-L888] — *Stop sample playback and clear QMediaPlayer source so Windows file handles are released.*
  - `reject(self)` [L890-L893]
  - `accept(self)` [L895-L898]
  - `closeEvent(self, event)` [L900-L903]
  - `toggle_float_mode(self, pinned)` [L905-L921] — *Toggle whether the non-modal floating window stays pinned on top of other windows.*
  - `changeEvent(self, event)` [L923-L931]
- **Functions**:
  - `_is_gui_thread()` [L114-L122] — *Check whether execution is on the main Qt GUI thread.*
  - `_should_init_audio_preview()` [L125-L132]

### `speaker_editing_mixin.py` (648 lines)
*Radio & TV Story Segmenter — Speaker Label, Renaming & Segment Editing Mixin.*
- **class `SpeakerEditingMixin(SpeakerDialogRefinementMixin)`** (lines 54–648):
  *Mixin for speaker labeling, splitting, renaming, and dialog turn refinement.*
  - `handle_insert_speaker_request(self, seg_idx, split_time, speaker_name)` [L57-L61]
  - `add_speaker_label_at(self, seg_idx, split_time, name)` [L63-L180]
  - `split_segment_at_time(self, seg_idx, split_time, new_speaker_name)` [L182-L295]
  - `prompt_rename_custom_speaker(self, old_name)` [L297-L318]
  - `display_speaker(self, speaker)` [L320-L336]
  - `get_all_known_speakers(self)` [L338-L368]
  - `execute_speaker_rename(self, seg_idx, raw_speaker, target_name)` [L370-L527]
  - `prompt_rename_speaker(self, seg_idx, speaker)` [L529-L530]
  - `remove_speaker_label_at_segment(self, seg_idx)` [L532-L615]
  - `register_confirmed_speaker_turn(self, seg_idx, speaker_name)` [L617-L645]
  - `register_confirmed_speaker_sample(self, seg_idx, speaker_name)` [L647-L648]

### `speaker_identity.py` (260 lines)
*Radio & TV Segmenter*
- **class `VoiceMatch`** (lines 44–48):
- **Functions**:
  - `_as_vector(value)` [L51-L67]
  - `cosine_similarity(a, b)` [L70-L88] — *Cosine similarity for already-normalized or arbitrary vectors.*
  - `normalize_vector(vector)` [L91-L92]
  - `centroid(vectors)` [L95-L117] — *Calculate a normalized centroid from valid embeddings.*
  - `robust_reference_profile(seed_vectors, candidate_vectors, *, max_samples, min_samples, seed_similarity)` [L120-L210] — *Build a speaker profile without blindly averaging an existing cluster.*
  - `compare_against_profiles(vector, target_profile, competitor_profiles)` [L213-L239] — *Compare a candidate against the target speaker and all competing profiles.*
  - `is_confident_match(result, *, threshold, margin, has_competitors)` [L242-L260] — *Require both:*

### `speaker_name_cleanup_dialog.py` (295 lines)
*speaker_name_cleanup_dialog.py — Modal review dialog for bulk speaker/guest name cleanup.*
- **Public Exports (`__all__`)**: SpeakerNameCleanupDialog
- **class `SpeakerNameCleanupDialog(QDialog)`** (lines 53–295):
  *Review and apply misspelled guest/host name fixes against confirmed speakers.*
  - `__init__(self, main_win, parent)` [L56-L137]
  - `_set_all_checked(self, checked)` [L139-L141]
  - `rescan(self)` [L143-L214]
  - `_apply_selected(self)` [L216-L295]

### `speaker_name_matcher.py` (583 lines)
*speaker_name_matcher.py — Headless phonetic and fuzzy cleanup for guest and speaker names.*
- **Public Exports (`__all__`)**: SpeakerNameCandidate, apply_bulk_text_replacements, consonant_skeleton, extract_confirmed_speaker_names, find_misspelled_speaker_names, is_generic_role_label, is_generic_speaker_label, name_similarity, phonetic_norm, phonetic_soundex, preserve_case_replace
- **class `SpeakerNameCandidate`** (lines 108–115):
- **Functions**:
  - `is_generic_speaker_label(name)` [L118-L126] — *Return True if a speaker label is empty, numeric, or an auto-generated placeholder.*
  - `is_generic_role_label(name)` [L129-L133] — *Return True for placeholder speaker IDs or generic role words like 'Host' or 'Guest'.*
  - `preserve_case_replace(matched, replacement)` [L136-L155] — *Preserve uppercase/title-case style when replacing matched text with a proper noun.*
  - `_ascii_letters_lower(text)` [L158-L161]
  - `phonetic_norm(token)` [L164-L187] — *Normalize English/broadcast ASR consonant & vowel spellings to a canonical phonetic key.*
  - `_voice_neutral(pnorm)` [L190-L192] — *Map voiced consonants to their unvoiced counterparts for final-stop resilience (e.g. Fahad/fahat).*
  - `consonant_skeleton(token)` [L195-L202] — *Keep initial letter plus non-vowel skeleton after phonetic normalization.*
  - `phonetic_soundex(token)` [L205-L223] — *Compute Soundex over phonetic_norm(token) so C/K/Q and PH/F share buckets.*
  - `name_similarity(candidate, target)` [L226-L259] — *Return [0.0, 1.0] similarity blending spelling, phonetic folding, consonant skeleton, and Soundex.*
  - `extract_confirmed_speaker_names(main_win)` [L262-L293] — *Collect confirmed non-generic speaker display names from a project window or state object.*
  - `_split_name_parts(name)` [L296-L297]
  - `_make_context_snippet(text, start, end, radius)` [L300-L308]
  - `_span_overlaps(span, covered)` [L311-L313]
  - `_needs_case_or_spelling_fix(found_phrase, target_name)` [L316-L322]
  - `_phrase_similarity(found_words, target_parts)` [L325-L339]
  - `find_misspelled_speaker_names(segments, confirmed_names, min_score)` [L342-L502] — *Scan transcript segments for likely ASR misspellings of confirmed speaker names.*
  - `apply_bulk_text_replacements(segments, replacements, preserve_case, sync_words_cb, transcript, translations)` [L505-L583] — *Apply whole-word replacements across transcript segments, full text, and translations.*

### `speaker_palette.py` (148 lines)
*Accessible adaptive speaker color palette for Radio & TV Story Segmenter.*
- **class `SpeakerColor`** (lines 16–23):
- **class `SpeakerColorAssigner`** (lines 118–148):
  *Maintains sequential appearance-order color assignments for a document/project.*
  - `__init__(self)` [L121-L123]
  - `get_index(self, speaker)` [L125-L132]
  - `get_color(self, speaker)` [L134-L136]
  - `get_hex(self, speaker, dark_mode, high_contrast)` [L138-L140]
  - `get_rgb(self, speaker, dark_mode)` [L142-L144]
  - `get_pdf_rgb(self, speaker)` [L146-L148]
- **Functions**:
  - `_hex_to_rgb(hex_str)` [L26-L30]
  - `_rgb_to_pdf(rgb)` [L33-L34]
  - `_make_speaker_color(name, light_hex, dark_hex, hc_hex)` [L37-L49]
  - `get_speaker_index(speaker, index)` [L65-L89] — *Derive a deterministic 0..7 index from an explicit index, speaker label, or hash.*
  - `get_speaker_color(speaker, index)` [L92-L95] — *Return the SpeakerColor dataclass instance for the given speaker name/index.*
  - `get_speaker_hex(speaker, dark_mode, high_contrast, index)` [L98-L103] — *Return hex color code ('#RRGGBB') adapted to the current display theme or export mode.*
  - `get_speaker_rgb(speaker, dark_mode, index)` [L106-L109] — *Return (R, G, B) integer tuple in 0..255 range.*
  - `get_speaker_pdf_rgb(speaker, index)` [L112-L115] — *Return (r, g, b) float tuple in 0.0..1.0 range suitable for PDF content streams.*

### `speaker_profiles.py` (249 lines)
*speaker_profiles.py — Persistent Station Voice Profile Manager & Storage Engine.*
- **Public Exports (`__all__`)**: StationVoiceProfile, StationVoiceProfileStore, ManageVoiceProfilesDialog
- **class `StationVoiceProfile`** (lines 34–63):
  - `to_dict(self)` [L44-L45]
  - `from_dict(cls, data)` [L48-L63]
- **class `StationVoiceProfileStore`** (lines 66–241):
  *Persistent storage manager for recurring station voice acoustic profiles.*
  - `__init__(self, storage_dir)` [L69-L76]
  - `get_profiles_file_path(self)` [L78-L79]
  - `load(self)` [L81-L99]
  - `save(self)` [L101-L117]
  - `list_profiles(self)` [L119-L120]
  - `get_profile(self, profile_id)` [L122-L123]
  - `find_profile_by_name(self, name)` [L125-L130]
  - `add_or_update_profile(self, name, vector, sample_count, notes, source_media, profile_id)` [L132-L191]
  - `remove_profile(self, profile_id)` [L193-L198]
  - `clear(self)` [L200-L202]
  - `match_vector(self, vector, threshold, min_margin)` [L204-L241] — *Compare an unknown candidate vector against all saved voice profiles.*
- **Functions**:
  - `__getattr__(name)` [L245-L249]

### `speaker_profiles_dialog.py` (531 lines)
*speaker_profiles_dialog.py — UI management dialog for persistent Station Voice Profiles.*
- **Public Exports (`__all__`)**: ManageVoiceProfilesDialog
- **class `ManageVoiceProfilesDialog(QDialog)`** (lines 62–531):
  *Management dialog for inspecting, auditing, adding, or deleting persistent station voice profiles.*
  - `__init__(self, parent, store, main_win)` [L65-L76]
  - `_init_ui(self)` [L78-L135]
  - `_populate_table(self)` [L137-L212]
  - `_on_rename(self, profile_id, old_name)` [L214-L227]
  - `_on_delete(self, profile_id, name)` [L229-L239]
  - `_on_match_project(self, prof)` [L241-L404]
  - `_on_add_from_active_turn(self)` [L406-L471]
  - `_on_export(self)` [L473-L501]
  - `_on_import(self)` [L503-L531]

### `spellcheck_helper.py` (780 lines)
*spellcheck_helper.py — Headless Tier 1 Offline Spellcheck Engine.*
- **Public Exports (`__all__`)**: SpellIssue, OfflineSpellChecker, is_pyspellchecker_available, collect_allowlist_words, iter_checkable_words, match_case, ignore_word_for_session, get_session_ignored_words, clear_session_ignored_words
- **class `SpellIssue`** (lines 35–40):
  *Represents a single misspelled word span in a text string.*
- **class `OfflineSpellChecker`** (lines 582–767):
  *Lightweight offline spellchecker seeded with Glossary + Speaker allowlists.*
  - `__init__(self, custom_words, main_window, use_pyspellchecker)` [L585-L603]
  - `backend_name(self)` [L606-L608] — *Return active backend name: `'pyspellchecker'` or `'fallback'`.*
  - `refresh_from_window(self, main_window)` [L610-L617] — *Reload Glossary terms and confirmed speaker names from `main_window`.*
  - `add_words(self, words)` [L619-L624] — *Add one or more words/phrases to this instance's explicit allowlist.*
  - `is_word_known(self, word)` [L626-L661] — *Return True if `word` is valid English or present in allowlist / session ignores.*
  - `find_misspelled_spans(self, text)` [L663-L681] — *Return all misspelled word spans in `text` in left-to-right order.*
  - `find_issue_at(self, text, char_index)` [L683-L690] — *Return the `SpellIssue` covering `char_index` (inclusive of boundaries), if any.*
  - `get_suggestions(self, word, max_suggestions)` [L692-L767] — *Return up to `max_suggestions` spelling suggestions preserving input case.*
- **Functions**:
  - `is_pyspellchecker_available()` [L315-L317] — *Return True if the `pyspellchecker` library is importable.*
  - `_get_base_pyspellchecker()` [L320-L331] — *Return a cached read-only `pyspellchecker.SpellChecker` instance if available.*
  - `_normalize_apostrophe(word)` [L334-L335]
  - `_extract_word_tokens(text)` [L338-L354] — *Extract lowercase alphabetic tokens (plus full hyphenated form) from a phrase.*
  - `match_case(source_word, suggestion)` [L357-L365] — *Apply the capitalization pattern of `source_word` onto `suggestion`.*
  - `ignore_word_for_session(word)` [L368-L374] — *Add `word` to the process-wide session ignore list.*
  - `get_session_ignored_words()` [L377-L380] — *Return a copy of the session-ignored lowercase words.*
  - `clear_session_ignored_words()` [L383-L386] — *Clear the process-wide session ignore list (primarily for tests).*
  - `collect_allowlist_words(main_window, glossary, speaker_names, extra_words)` [L389-L484] — *Build a lowercase word allowlist from custom Glossary preferred terms*
  - `_edits1(word)` [L487-L495] — *All strings one Levenshtein edit away from `word`.*
  - `_fallback_stem_matches(word, vocab)` [L498-L529] — *Check regular English inflections against the fallback vocabulary.*
  - `_is_camel_or_mixed_brand(token)` [L532-L538] — *Skip internal-capital identifiers like WordPress, YouTube, iPhone, PySide.*
  - `iter_checkable_words(text)` [L541-L579] — *Yield `(word, start, end)` spans in `text` that should be spellchecked.*

### `spellcheck_widgets.py` (733 lines)
*spellcheck_widgets.py — Inline Qt Spellcheck Highlighting & Context Menu UI.*
- **Public Exports (`__all__`)**: SpellCheckHighlighter, SpellCheckController, attach_spellcheck, register_spellcheck_refresh_hook, refresh_all_spellcheckers, add_word_to_glossary
- **class `SpellCheckHighlighter(QSyntaxHighlighter)`** (lines 176–193):
  *QSyntaxHighlighter drawing red spellcheck underlines in QTextEdit / QPlainTextEdit.*
  - `__init__(self, document, spellchecker)` [L179-L182]
  - `refresh_format(self)` [L184-L185]
  - `highlightBlock(self, text)` [L187-L193]
- **class `_LineEditSpellOverlay(QWidget)`** (lines 226–306):
  *Mouse-transparent overlay painting wavy red underlines onto a QLineEdit.*
  - `__init__(self, line_edit, controller)` [L229-L237]
  - `paintEvent(self, event)` [L239-L306]
- **class `SpellCheckController(QObject)`** (lines 309–632):
  *Coordinates inline spellcheck highlighting and context menus on a text widget.*
  - `__init__(self, widget, main_window, spellchecker)` [L312-L329]
  - `is_alive(self)` [L331-L333] — *Return True when both this controller and its attached widget remain valid.*
  - `dispose(self)` [L335-L351] — *Unregister this controller and break cyclic references after widget teardown.*
  - `_detect_line_edit(widget)` [L354-L357]
  - `_install(self)` [L359-L397]
  - `eventFilter(self, obj, event)` [L399-L413]
  - `_on_line_edit_changed(self, *_args)` [L415-L421]
  - `_on_line_edit_cursor_changed(self, *_args)` [L423-L428]
  - `_recompute_line_edit_issues(self)` [L430-L437]
  - `_get_widget_text(self)` [L439-L454]
  - `get_issues(self)` [L456-L461] — *Return current misspelled `SpellIssue` spans for the attached widget.*
  - `refresh(self, main_window, added_word)` [L463-L485] — *Refresh allowlist from Glossary/speakers and re-run inline highlighting.*
  - `apply_suggestion(self, issue, replacement, block_offset)` [L487-L544] — *Replace the misspelled `issue` span with `replacement` in the attached widget.*
  - `_locate_issue_at_point(self, pos)` [L546-L569] — *Return `(SpellIssue, block_start_offset)` for a widget-local click position.*
  - `_on_context_menu_requested(self, pos)` [L571-L627]
  - `ignore_word(self, word)` [L629-L632] — *Ignore `word` for the remainder of the session and refresh all editors.*
- **Functions**:
  - `_is_qt_object_alive(obj)` [L63-L72] — *Return False when `obj` is None or its underlying C++ Qt object was deleted.*
  - `_make_destroyed_cleanup_callback(ctrl_ref)` [L75-L81]
  - `_is_real_qt_widget(widget)` [L84-L89] — *Return True when running under real PySide6 rather than qt_compat mocks.*
  - `_spell_underline_color()` [L92-L104] — *Select an accessible red underline color for the active application theme.*
  - `_make_misspelled_char_format()` [L107-L116]
  - `add_word_to_glossary(word, main_window)` [L119-L173] — *Persist `word` to the application's custom Glossary and refresh spellcheckers.*
  - `_compute_line_edit_scroll_offset(line_edit, text, font_metrics, contents_rect, inner_left)` [L196-L223] — *Compute horizontal pixel scroll offset for a single-line QLineEdit.*
  - `attach_spellcheck(widget, main_window, spellchecker)` [L635-L675] — *Attach Tier 1 offline spellchecking to a QLineEdit, QTextEdit, QPlainTextEdit,*
  - `register_spellcheck_refresh_hook(callback)` [L678-L691] — *Register a weakref-backed refresh callback invoked by `refresh_all_spellcheckers()`.*
  - `refresh_all_spellcheckers(main_window, added_word)` [L694-L723] — *Re-sync Glossary/speaker allowlists and re-highlight every attached editor.*

### `story_crud_mixin.py` (937 lines)
*Radio & TV Story Segmenter — Story CRUD & Timeline Selection Mixin.*
- **class `StoryCrudMixin`** (lines 47–937):
  *Mixin providing story list UI management, CRUD operations, and fade handling.*
  - `update_stories_header(self)` [L50-L90] — *Update Stories section header label and tooltip with selection count and duration.*
  - `update_story_form_duration(self)` [L92-L106] — *Update Duration field in the story edit form below Range.*
  - `refresh_story_list(self)` [L108-L165]
  - `handle_new_story_started(self, start_time, end_time)` [L167-L177]
  - `handle_new_story_updated(self, start_time, end_time)` [L179-L195]
  - `handle_drag_story_region(self, index, start_time, end_time)` [L197-L213]
  - `audition_story(self, index)` [L215-L238]
  - `handle_drag_finished(self)` [L240-L272]
  - `update_selected_story(self)` [L274-L332]
  - `delete_selected_story(self)` [L334-L365]
  - `get_current_interaction_time(self, for_boundary)` [L367-L385]
  - `set_selected_story_start(self)` [L387-L435]
  - `set_selected_story_end(self)` [L437-L485]
  - `add_selection_to_story(self)` [L487-L598]
  - `play_transcript_selection(self)` [L600-L619]
  - `select_all_stories(self)` [L621-L628]
  - `handle_timeline_selection_range_changed(self, start_time, end_time)` [L630-L692]
  - `add_story_from_range(self, start_time, end_time)` [L694-L728]
  - `add_story_from_active_selection(self)` [L730-L747]
  - `open_story_fades_dialog(self, story_index)` [L749-L795]
  - `apply_fades_to_selected_stories(self, fade_in, fade_out, fade_curve)` [L797-L833]
  - `remove_fades_from_selected_stories(self)` [L835-L836]
  - `set_fade_curve_for_selected_stories(self, curve_type)` [L838-L864]
  - `open_story_metadata_dialog(self, target_story_index, modal)` [L866-L903]
  - `_notify_floating_dialogs(self)` [L905-L919] — *Refresh any open non-modal export, metadata, or speaker management floating windows after main window edits.*
  - `_close_floating_dialogs(self, persist_drafts)` [L921-L937] — *Persist drafts and close any active non-modal floating windows on project close or shutdown.*

### `story_detect_dialog.py` (333 lines)
*Lightweight two-step confirmation and threshold-override dialogs for standalone Story/Segment Detection.*
- **Public Exports (`__all__`)**: DetectStoriesSettingsDialog, StandaloneDetectStoriesDialog
- **class `DetectStoriesSettingsDialog(QDialog)`** (lines 22–168):
  *Dedicated dialog for adjusting silence/length detection thresholds for a run or as new defaults.*
  - `__init__(self, parent, *, silence_threshold, min_story_duration, detection_mode, lead_in_padding, save_as_defaults, default_silence, default_min_story, default_mode, default_padding, is_es)` [L25-L150]
  - `reset_to_defaults(self)` [L152-L159] — *Restore all fields to the saved Preferences defaults.*
  - `get_values(self)` [L161-L168]
- **class `StandaloneDetectStoriesDialog(QDialog)`** (lines 171–330):
  *Simple confirmation dialog for standalone detection with an Adjust Settings... button.*
  - `__init__(self, parent, *, existing_count, silence_threshold, min_story_duration, detection_mode, lead_in_padding, is_es, term, term_plural)` [L174-L262]
  - `_is_modified(self)` [L264-L270]
  - `_refresh_summary_label(self)` [L272-L292]
  - `create_settings_dialog(self)` [L294-L308] — *Build the secondary Detection Settings dialog pre-filled with the active staged values.*
  - `apply_settings_values(self, values)` [L310-L319] — *Apply confirmed threshold values from DetectStoriesSettingsDialog and refresh summary.*
  - `open_settings_dialog(self)` [L321-L327] — *Open the dedicated Detection Settings dialog and return to this confirmation dialog on Apply.*
  - `get_values(self)` [L329-L330]

### `story_detection_processing.py` (325 lines)
*Story boundary detection processing mixin for Radio & TV Story Segmenter.*
- **class `StoryDetectionProcessingMixin`** (lines 22–324):
  - `start_auto_detect_stories(self, overrides)` [L23-L154]
  - `_persist_story_detect_defaults(self, detection_mode, silence_threshold, lead_in_padding, min_story_duration)` [L156-L174]
  - `_is_stale_story_worker(self)` [L176-L208] — *Return True if the signal originates from a superseded or mismatched story worker.*
  - `auto_detect_progress(self, message, percent)` [L210-L213]
  - `auto_detect_finished(self, new_stories)` [L215-L276]
  - `auto_detect_error(self, message)` [L278-L324]

### `story_fades_dialog.py` (215 lines)
*story_fades_dialog.py — Dialog for fine-grained audio fade-in, fade-out, and curve adjustment.*
- **Public Exports (`__all__`)**: StoryFadesDialog
- **class `StoryFadesDialog(QDialog)`** (lines 18–213):
  *Dialog for fine-grained numerical adjustment of audio fade-in and fade-out durations.*
  - `__init__(self, parent, story, story_index)` [L21-L38]
  - `_init_ui(self)` [L40-L129]
  - `_on_enable_fades_toggled(self, checked)` [L131-L140]
  - `_sync_fades_preference(self)` [L142-L152]
  - `apply_current(self)` [L154-L177]
  - `accept(self)` [L179-L181]
  - `reject(self)` [L183-L205]
  - `_restore_defaults(self)` [L207-L210]
  - `get_fades(self)` [L212-L213]

### `story_metadata_dialog.py` (336 lines)
*Radio & TV Story Segmenter — Universal Story & Post Metadata Architecture.*
- **class `StoryMetadataDialog(QDialog)`** (lines 66–336):
  *Universal non-modal dialog for inspecting and editing post and story metadata across the project.*
  - `__init__(self, parent, main_window, target_story_index)` [L69-L105]
  - `_init_ui(self)` [L107-L207]
  - `targets_list(self)` [L210-L212] — *Alias returning the post selector list widget for caller backward compatibility.*
  - `target_items(self)` [L215-L217] — *Alias returning the post items list for caller backward compatibility.*
  - `save_all_to_project(self)` [L219-L240] — *Commit all configured metadata into Project/Story data structures and sync UI.*
  - `rebuild_target_items(self)` [L242-L245] — *Rebuild post items in tab widget.*
  - `_on_save_clicked(self)` [L247-L251]
  - `_on_close_clicked(self)` [L253-L255]
  - `_on_save_and_close(self)` [L257-L258]
  - `toggle_float_mode(self, pinned)` [L260-L276] — *Toggle whether the non-modal floating window stays pinned on top of other windows.*
  - `refresh_from_main_window(self, target_story_index)` [L278-L304] — *Synchronize stories, excerpts, and transcript changes from the main window.*
  - `changeEvent(self, event)` [L306-L309]
  - `_cleanup_tab_widget(self)` [L311-L318]
  - `done(self, r)` [L320-L329]
  - `closeEvent(self, event)` [L331-L336]
- **Functions**:
  - `_get_metadata_theme_mode()` [L47-L49] — *Retrieve active theme mode ('light', 'dark', or 'high_contrast').*
  - `generate_story_excerpt(text, max_words)` [L52-L63] — *Generate a clean, readable excerpt of up to max_words from transcript text.*

### `story_model.py` (285 lines)
*Radio & TV Story Segmenter — Story Model, Boundaries & Undo Commands.*
- **class `Story`** (lines 67–162):
  *Represents a segmented radio or TV news/broadcast story with boundaries and fade metadata.*
  - `__init__(self, start, end, title, suggestion, metadata, fade_in, fade_out, fade_curve)` [L70-L123]
  - `duration(self)` [L126-L127]
  - `to_dict(self)` [L129-L141]
  - `from_dict(cls, data)` [L144-L159]
  - `__repr__(self)` [L161-L162]
- **class `SetStoriesCommand(QUndoCommand)`** (lines 190–225):
  *Undo/redo command for wholesale updates to the project's story list.*
  - `__init__(self, main_window, old_stories, new_stories, description)` [L193-L197]
  - `_apply_stories_state(self, stories_snapshot, reason)` [L199-L219]
  - `undo(self)` [L221-L222]
  - `redo(self)` [L224-L225]
- **class `StoryBoundaryChangeCommand(QUndoCommand)`** (lines 228–267):
  *Discrete undo/redo command for story boundary adjustments (start/end times).*
  - `__init__(self, main_window, story_index, old_start, old_end, new_start, new_end, description)` [L231-L238]
  - `undo(self)` [L240-L244]
  - `redo(self)` [L246-L250]
  - `_sync_ui(self, start, end)` [L252-L267]
- **class `SelectStoriesCommand(QUndoCommand)`** (lines 270–285):
  *Undo/redo command for active story selection index changes.*
  - `__init__(self, main_window, old_selection, new_selection, description)` [L273-L277]
  - `undo(self)` [L279-L281]
  - `redo(self)` [L283-L285]
- **Functions**:
  - `get_fade_curve_factors(progress, curve)` [L54-L64] — *Calculate gain factor (0.0 to 1.0) given normalized fade progress (0.0 to 1.0).*
  - `validate_story_boundaries(start, end, media_duration)` [L165-L174] — *Clamp and ensure start < end within [0.0, media_duration].*
  - `check_story_overlap(stories)` [L177-L187] — *Return pairs of story indices that temporally overlap.*

### `story_widgets.py` (594 lines)
*Radio & TV Story Segmenter — Story Sidebar Widgets, Item Delegates, and Undo Commands.*
- **class `FadeCurveVisualSelector(QWidget)`** (lines 61–178):
  *Visual selector widget providing interactive card buttons for audio fade curves.*
  - `__init__(self, parent, button_width, button_height, columns)` [L66-L134]
  - `_on_button_toggled(self, checked)` [L136-L145]
  - `currentData(self)` [L147-L148]
  - `setCurrentData(self, curve_type)` [L150-L161]
  - `findData(self, curve_type)` [L163-L168]
  - `currentIndex(self)` [L170-L174]
  - `setCurrentIndex(self, idx)` [L176-L178]
- **class `StoryFadesChangeCommand(QUndoCommand)`** (lines 195–231):
  *Discrete undo/redo command for story audio fade-in, fade-out, and curve adjustments.*
  - `__init__(self, main_window, story_index, old_in, old_out, new_in, new_out, old_curve, new_curve, description)` [L198-L207]
  - `undo(self)` [L209-L214]
  - `redo(self)` [L216-L221]
  - `_sync_ui(self)` [L223-L231]
- **class `SetStoriesCommand(QUndoCommand)`** (lines 234–258):
  - `__init__(self, main_window, old_stories, new_stories, description)` [L235-L240]
  - `undo(self)` [L242-L249]
  - `redo(self)` [L251-L258]
- **class `StoryBoundaryChangeCommand(QUndoCommand)`** (lines 261–296):
  *Discrete undo/redo command for story boundary adjustments (start/end times).*
  - `__init__(self, main_window, story_index, old_start, old_end, new_start, new_end, description)` [L264-L271]
  - `undo(self)` [L273-L277]
  - `redo(self)` [L279-L283]
  - `_sync_ui(self, start, end)` [L285-L296]
- **class `SelectStoriesCommand(QUndoCommand)`** (lines 299–310):
  - `__init__(self, main_window, old_selection, new_selection, description)` [L300-L304]
  - `undo(self)` [L306-L307]
  - `redo(self)` [L309-L310]
- **class `StoryCardDelegate(QStyledItemDelegate)`** (lines 317–444):
  *Renders story items as clean cards with color-coded accent bars, pill badges, and time metadata.*
  - `__init__(self, parent)` [L319-L320]
  - `sizeHint(self, option, index)` [L322-L324]
  - `paint(self, painter, option, index)` [L326-L444]
- **class `StoryListWidget(QListWidget)`** (lines 451–594):
  *QListWidget subclass for story segmentation list with right-click context menu and drag-drop support.*
  - `__init__(self, parent)` [L458-L462]
  - `dragEnterEvent(self, event)` [L464-L468]
  - `dragMoveEvent(self, event)` [L470-L474]
  - `dropEvent(self, event)` [L476-L483]
  - `keyPressEvent(self, event)` [L485-L517]
  - `_show_context_menu(self, pos)` [L519-L583]
  - `adjust_height_to_contents(self, min_h, max_h)` [L585-L594] — *Dynamically size the list widget to only fit the number of stories.*
- **Functions**:
  - `_get_fade_curve_profiles()` [L47-L49]
  - `_get_fade_curve_icon(cid, width, height)` [L52-L54]
  - `_trigger_project_save(main_window)` [L185-L192] — *Queue a debounced save when supported, falling back to immediate save.*

### `sync.py` (161 lines)
*2-Way Synchronization Engine for Radio & TV Story Segmenter.*
- **Functions**:
  - `get_current_version()` [L25-L34] — *Read PROJECT_VERSION from core_utils.py.*
  - `run_cmd(cmd, check)` [L37-L39] — *Run a subprocess command and stream output.*
  - `cmd_status()` [L42-L71] — *Display current git branch status and unpushed/unpulled commits.*
  - `cmd_pull()` [L74-L99] — *Pull latest changes from GitHub, then sync preview and symbol index.*
  - `cmd_push(commit_msg)` [L102-L137] — *Stage all changes, commit, and push to GitHub.*
  - `main()` [L140-L157]

### `terminology.py` (882 lines)
*Model-independent terminology and glossary support.*
- **Functions**:
  - `split_source_variants(source_raw, preferred, match_case)` [L35-L65] — *Split a source field (comma/semicolon separated or list) into unique variants.*
  - `format_source_variants(variants, match_case)` [L68-L74] — *Format a sequence of source variants into a clean comma-separated string.*
  - `parse_glossary(raw)` [L77-L138] — *Return normalized glossary entries while accepting legacy list strings.*
  - `expand_glossary_rules(glossary)` [L141-L181] — *Expand multi-variant glossary entries into atomic replacement rules (longest source first).*
  - `sort_glossary_entries(entries, mode)` [L184-L227] — *Return glossary entries sorted for UI presentation without mutating replacement order.*
  - `add_alternate_spelling(raw_glossary, preferred_term, alternate_spelling, do_not_translate, match_case)` [L230-L278] — *Add one or more alternate spellings for a preferred glossary term.*
  - `load_glossary(settings_store)` [L281-L289] — *Load the shared glossary from the application's QSettings object.*
  - `_replace_term(text, source, preferred, match_case)` [L292-L306]
  - `normalize_text(text, glossary)` [L309-L322] — *Canonicalize glossary terms without changing surrounding punctuation.*
  - `_phonetic_name_skeleton(token)` [L325-L349] — *Compute a normalized phonetic skeleton for English/Latin proper-noun comparison.*
  - `_name_token_similarity(a, b)` [L352-L374] — *Return orthographic + phonetic similarity [0.0, 1.0] between two name tokens.*
  - `_split_word_affixes(raw_word)` [L377-L387] — *Split a timed word token into (leading_punct_and_space, core_word, trailing_punct).*
  - `_has_sentence_break(trail)` [L390-L392] — *Return True if trailing punctuation marks a clause/sentence boundary.*
  - `_discover_project_contextual_rules(segments, base_entries, expanded_rules)` [L395-L585] — *Two-pass project-scoped proper-noun discovery and single-word co-reference resolution.*
  - `_normalize_timed_words(words, rules)` [L588-L658] — *Apply both multi-word and single-word glossary rules across timed word dicts.*
  - `normalize_transcript(transcript, glossary)` [L661-L713] — *Normalize transcript text and word labels for every ASR backend.*
  - `translation_rules(glossary)` [L716-L719] — *Return only entries explicitly marked as protected for translation.*
  - `replace_term(text, source, preferred, match_case)` [L722-L729] — *Public replacement helper for translation workers.*
  - `split_protected_text(text, glossary)` [L732-L782] — *Split text into translatable and protected pieces.*
  - `export_glossary_to_json(glossary)` [L785-L788] — *Serialize glossary entries to formatted JSON string.*
  - `export_glossary_to_csv(glossary)` [L791-L807] — *Serialize glossary entries to standard CSV string.*
  - `import_glossary_from_text(raw_text)` [L810-L882] — *Parse glossary entries from JSON, CSV, TSV, or plain text lines.*

### `theme_preferences.py` (610 lines)
*Radio & TV Story Segmenter — Theme Preferences & Styling Engine.*
- **class `ThemePreferencesMixin`** (lines 19–610):
  *Provides application theme switching and styling methods.*
  - `set_theme(self, mode)` [L22-L610]

### `theme_qss.py` (343 lines)
*Targeted QSS for the Radio & TV Segmenter visual design system.*

### `theme_tokens.py` (307 lines)
*Theme Tokens for Radio & TV Story Segmenter.*
- **class `ThemeTokens`** (lines 27–195):
  *Centralized color and style tokens for custom QPainter drawing & QSS.*
  - `card_bg(self)` [L91-L93] — *Alias for bg_card for backwards compatibility.*
  - `btn_hover_bg(self)` [L96-L98] — *Alias for bg_surface / hover background.*
  - `color(self, hex_or_name, alpha)` [L100-L105] — *Return a QColor instance with an optional alpha channel (0-255).*
  - `pen(self, hex_or_name, width, style, alpha)` [L107-L121] — *Return a configured QPen with color, width, style, and alpha.*
  - `brush(self, hex_or_name, alpha, style)` [L123-L135] — *Return a configured QBrush with color, style, and alpha.*
  - `waveform_brush(self, opacity)` [L141-L144] — *Return QBrush for the waveform envelope with specified opacity (0.0 - 1.0).*
  - `playhead_pen(self, width)` [L146-L148] — *Return QPen for the active timeline playhead line.*
  - `ruler_background_color(self)` [L150-L152] — *Return QColor for the timeline ruler background strip.*
  - `ruler_tick_pen(self)` [L154-L156] — *Return QPen for ruler division tick marks and text labels.*
  - `ruler_divider_pen(self)` [L158-L160] — *Return QPen for the border line between ruler and waveform canvas.*
  - `selection_rect_brush(self, is_transcript)` [L162-L166] — *Return QBrush for timeline/transcript selection overlays.*
  - `selection_rect_pen(self)` [L168-L170] — *Return QPen for selection range bounding border.*
  - `selection_handle_brush(self)` [L172-L174] — *Return QBrush for dragging edge handles.*
  - `story_segment_brush(self, index, is_selected)` [L176-L180] — *Return QBrush for story region with index-based palette and selection alpha.*
  - `story_segment_color(self, index, is_selected, alpha)` [L182-L187] — *Return QColor for story region with index-based palette and selection alpha.*
  - `story_segment_pen(self, index, is_selected)` [L189-L195] — *Return QPen for story region boundary line.*
- **Functions**:
  - `theme_tokens_for_mode(mode)` [L297-L307] — *Return the ThemeTokens preset matching a Preferences theme_mode value*

### `thumbnail_workers.py` (531 lines)
*Video thumbnail cache helpers, network-share detection, and background thumbnail workers.*
- **Public Exports (`__all__`)**: TIMELINE_THUMBNAIL_DENSITY_SPECS, TIMELINE_THUMBNAIL_DENSITY_PRESETS, DEFAULT_TIMELINE_THUMBNAIL_DENSITY, MAX_TIMELINE_THUMBNAIL_COUNT, _LEGACY_DEFAULT_THUMBNAIL_COUNT, is_network_path, normalize_thumbnail_density, get_thumbnail_count_for_density, should_use_keyframe_skip, parse_ffmpeg_progress_seconds, get_video_thumbnail_cache_dir, read_video_thumbnail_cache, invalidate_video_thumbnail_cache, VideoThumbnailCacheLoader, VideoThumbnailWorker
- **class `VideoThumbnailCacheLoader(QObject)`** (lines 293–336):
  *Decode cached JPEG thumbnails into thread-safe QImages on a background QThread.*
  - `__init__(self, items, media_path, target_count, density)` [L299-L305]
  - `cancel(self)` [L307-L308]
  - `run(self)` [L310-L336]
- **class `VideoThumbnailWorker(QObject)`** (lines 339–512):
  *Background FFmpeg video thumbnail extractor with keyframe acceleration and live progress.*
  - `__init__(self, media_path, duration, output_dir, count, density, use_keyframe_skip)` [L346-L367]
  - `build_ffmpeg_command(self, keyframe_skip)` [L369-L388] — *Construct the FFmpeg command vector for thumbnail extraction.*
  - `cancel(self)` [L390-L398]
  - `_run_ffmpeg_pass(self, keyframe_skip)` [L400-L462]
  - `run(self)` [L464-L512]
- **Functions**:
  - `is_network_path(path)` [L47-L73] — *Return True if *path* points to a UNC network share or Windows mapped network drive.*
  - `normalize_thumbnail_density(density)` [L76-L79] — *Normalize a timeline thumbnail density setting to 'standard', 'detailed', 'high', or 'extra_high'.*
  - `get_thumbnail_count_for_density(density, duration)` [L82-L87] — *Return the duration-scaled, memory-bounded thumbnail count for a density preset.*
  - `should_use_keyframe_skip(duration, count, density)` [L90-L108] — *Return True when FFmpeg `-skip_frame nokey` can safely accelerate thumbnail extraction.*
  - `parse_ffmpeg_progress_seconds(line)` [L111-L135] — *Parse elapsed media seconds from an FFmpeg `-progress pipe:1` key=value line.*
  - `get_video_thumbnail_cache_dir(media_file, project_file, target_count)` [L138-L197] — *Return the deterministic thumbnail cache directory for a media file.*
  - `read_video_thumbnail_cache(media_file, duration, project_file, target_count)` [L200-L258] — *Read pre-extracted video thumbnail items [(timestamp, image_path), ...] from disk cache.*
  - `invalidate_video_thumbnail_cache(media_file, project_file, target_count)` [L261-L290] — *Delete the thumbnail cache directory for a given media file.*

### `timeline_context_menus.py` (197 lines)
*Context menu builders and event handlers for the timeline canvas.*
- **Functions**:
  - `show_timeline_context_menu(canvas, global_pos, pos_x, exec_menu)` [L12-L161] — *Display the primary right-click context menu on the timeline canvas.*
  - `show_selection_context_menu(canvas, global_pos, exec_menu)` [L164-L197] — *Display the range selection context menu on the timeline canvas.*

### `timeline_overview.py` (351 lines)
*Timeline Resize Handle and Overview Navigation Bar widgets.*
- **class `TimelineResizeHandle(QWidget)`** (lines 12–71):
  *Visual drag-handle at the bottom of the timeline allowing vertical resizing.*
  - `__init__(self, target_widget, parent)` [L14-L22]
  - `paintEvent(self, event)` [L24-L38]
  - `mousePressEvent(self, event)` [L40-L47]
  - `mouseMoveEvent(self, event)` [L49-L58]
  - `mouseReleaseEvent(self, event)` [L60-L71]
- **class `TimelineOverviewBar(QWidget)`** (lines 74–351):
  *Interactive navigation overview pill below the timeline with drag-to-zoom edge handles.*
  - `__init__(self, canvas, parent, tokens)` [L81-L99]
  - `get_pill_rect(self)` [L101-L112]
  - `_hit_test(self, pos_x)` [L114-L124]
  - `paintEvent(self, event)` [L126-L197]
  - `mousePressEvent(self, event)` [L199-L250]
  - `mouseMoveEvent(self, event)` [L252-L318]
  - `mouseReleaseEvent(self, event)` [L320-L334]
  - `leaveEvent(self, event)` [L336-L339]
  - `setRange(self, min_val, max_val)` [L341-L342]
  - `setPageStep(self, step)` [L344-L345]
  - `setSingleStep(self, step)` [L347-L348]
  - `setValue(self, val)` [L350-L351]

### `timeline_overview_widget.py` (374 lines)
*Timeline overview bar, mini-map navigator, and resize handle widgets.*
- **class `TimelineResizeHandle(QWidget)`** (lines 13–73):
  *Visual drag-handle at the bottom of the timeline allowing vertical resizing.*
  - `__init__(self, target_widget, parent)` [L16-L24]
  - `paintEvent(self, event)` [L26-L40]
  - `mousePressEvent(self, event)` [L42-L49]
  - `mouseMoveEvent(self, event)` [L51-L60]
  - `mouseReleaseEvent(self, event)` [L62-L73]
- **class `TimelineOverviewBar(QWidget)`** (lines 76–374):
  *Interactive navigation overview pill below the timeline with drag-to-zoom edge handles.*
  - `__init__(self, canvas, parent, tokens)` [L83-L101]
  - `get_pill_rect(self)` [L103-L111]
  - `_hit_test(self, pos_x)` [L113-L124]
  - `paintEvent(self, event)` [L126-L195]
  - `mousePressEvent(self, event)` [L197-L243]
  - `mouseMoveEvent(self, event)` [L245-L306]
  - `mouseReleaseEvent(self, event)` [L308-L325]
  - `leaveEvent(self, event)` [L327-L330]
  - `dragEnterEvent(self, event)` [L332-L339]
  - `dragMoveEvent(self, event)` [L341-L348]
  - `dragLeaveEvent(self, event)` [L350-L351]
  - `dropEvent(self, event)` [L353-L362]
  - `setRange(self, min_val, max_val)` [L364-L365]
  - `setPageStep(self, step)` [L367-L368]
  - `setSingleStep(self, step)` [L370-L371]
  - `setValue(self, val)` [L373-L374]

### `timeline_painter.py` (820 lines)
*Timeline canvas rendering engine, waveform drawing, and paint pipeline.*
- **Functions**:
  - `resolve_story_builder_clip_label(story)` [L32-L34] — *Return the compact inline speaker/clip label shown on Story Builder timeline blocks.*
  - `render_waveform_buffer(canvas, width, height)` [L37-L235] — *Render background waveform peaks and video thumbnail strip onto an offscreen QPixmap.*
  - `paint_timeline_canvas(canvas, painter, event)` [L238-L820] — *Execute full timeline paint pipeline onto the canvas QPainter.*

### `timeline_snap.py` (206 lines)
*Timeline snapping algorithms, edge detection, and collision hit-testing.*
- **Functions**:
  - `snap_time(canvas, raw_time, exclude_story_idx, width, pixel_threshold)` [L9-L60] — *Snap raw_time to nearby story boundaries, playhead, or selection anchors if within pixel_threshold pixels.*
  - `find_edge_at_pos(canvas, pos_x, width)` [L63-L73] — *Determine if pos_x is hovering over a story segment start or end boundary edge.*
  - `find_fade_handle_at_pos(canvas, pos_x, pos_y, width)` [L76-L103] — *Hit-test tactile fade-in and fade-out envelope handles near the top edge of story blocks.*
  - `find_story_at_time(canvas, time)` [L106-L115] — *Return the index of the story enclosing `time`, picking the most specific (shortest) if overlapping.*
  - `is_near_playhead(canvas, pos_x, width)` [L118-L121] — *Check if pos_x is within grab distance of the active playhead cursor.*
  - `get_timeline_hover_info(canvas, pos_x, pos_y, width)` [L124-L185] — *Calculate tooltip and status bar readout for canvas hover interactions.*
  - `format_selection_drag_info(start, end)` [L188-L196] — *Format tooltip and status bar readout for live selection dragging.*
  - `format_edge_drag_info(story, edge_type, current_time)` [L199-L206] — *Format tooltip and status bar readout for live edge dragging.*

### `timeline_widgets.py` (1630 lines)
*Radio & TV Story Segmenter — Timeline Ruler, Track Views, Playhead, Overview & Canvas Widgets.*
- **class `TimelineCanvas(QWidget)`** (lines 71–1467):
  - `__init__(self, parent, tokens)` [L98-L219]
  - `set_is_video(self, is_video)` [L221-L224]
  - `set_background_generation_active(self, task_name, active)` [L226-L247] — *Set generation state for 'waveform' or 'thumbnails'.*
  - `_activate_background_banner(self)` [L249-L254]
  - `set_thumbnail_progress(self, pct)` [L256-L261] — *Update live percentage progress (1-99) for background video thumbnail extraction.*
  - `_update_background_status_text(self)` [L263-L282]
  - `set_sb_edge_preview_data(self, peaks, span_sec, segments, eff_start, eff_end, max_extend_sec)` [L284-L300] — *Store decoded handle peaks, source segments, and optional same-source outward clamp.*
  - `_sb_find_clip_edge(self, pos_x, width)` [L302-L339] — *Disambiguate clip edge hitboxes, prioritizing the currently selected clip's edges.*
  - `_sb_find_clip_reorder_target(self, pos_x, pos_y, width, *, force_alt)` [L341-L364] — *Return the Story Builder clip index eligible for drag-to-reorder at `(pos_x, pos_y)`.*
  - `_sb_compute_reorder_slot(self, pos_x, width)` [L366-L374] — *Compute the nearest 0..N insertion boundary slot for `pos_x` using clip midpoints.*
  - `_sb_format_reorder_tooltip(self, src_idx, target_slot)` [L376-L386] — *Build a concise user-facing tooltip for an active clip reorder drag.*
  - `_update_sb_reorder_autoscroll(self, pos_x, width)` [L388-L407] — *Start or stop gentle horizontal edge auto-scroll when dragging a clip on a zoomed timeline.*
  - `_on_sb_reorder_autoscroll_tick(self)` [L409-L427] — *Advance viewport scroll smoothly while dragging a clip near the left/right edge.*
  - `cancel_sb_reorder_drag(self)` [L429-L447] — *Cancel any active or pending Story Builder clip reorder drag and reset visual state.*
  - `cancel_active_drags(self)` [L449-L471] — *Cancel any active timeline drag/pan/trim/reorder state safely (e.g. on focus loss or hide).*
  - `focusOutEvent(self, event)` [L473-L475]
  - `hideEvent(self, event)` [L477-L479]
  - `leaveEvent(self, event)` [L481-L487]
  - `mouseDoubleClickEvent(self, event)` [L489-L497]
  - `dragEnterEvent(self, event)` [L499-L499]
  - `dragMoveEvent(self, event)` [L500-L500]
  - `dragLeaveEvent(self, event)` [L501-L501]
  - `dropEvent(self, event)` [L502-L502]
  - `set_audio_filename(self, filename)` [L504-L507]
  - `set_duration(self, duration)` [L509-L517]
  - `set_position(self, position)` [L519-L522]
  - `set_playing_state(self, is_playing)` [L524-L525]
  - `ensure_position_visible(self, target_time)` [L527-L562]
  - `clear_selection_range(self)` [L564-L569] — *Clear active timeline drag selection range without affecting committed stories.*
  - `set_transcript_selection_range(self, start, end)` [L571-L573]
  - `set_stories(self, stories, selected_indices)` [L575-L579]
  - `set_waveform_peaks(self, peaks, levels)` [L581-L592]
  - `set_progressive_waveform_peaks(self, peaks, pps, pct)` [L594-L601]
  - `set_timeline_views(self, show_waveform, show_thumbnails)` [L603-L607]
  - `set_video_thumbnails(self, thumbnails)` [L609-L623]
  - `set_skip_seconds(self, seconds)` [L625-L626]
  - `visible_duration(self)` [L628-L629]
  - `clamp_scroll_offset(self)` [L631-L634]
  - `time_to_x(self, time_val, width)` [L636-L639]
  - `x_to_time(self, x_val, width)` [L641-L643]
  - `snap_time(self, raw_time, exclude_story_idx, width, pixel_threshold)` [L645-L646]
  - `find_edge_at_pos(self, pos_x, width)` [L650-L651]
  - `find_fade_handle_at_pos(self, pos_x, pos_y, width)` [L653-L654]
  - `find_story_at_time(self, time)` [L656-L657]
  - `is_near_playhead(self, pos_x, width)` [L659-L660]
  - `set_zoom(self, new_zoom, center_x, focus_time)` [L662-L688]
  - `_on_resize_debounce_timeout(self)` [L690-L693]
  - `resizeEvent(self, event)` [L695-L701]
  - `wheelEvent(self, event)` [L703-L753]
  - `mousePressEvent(self, event)` [L755-L892]
  - `mouseMoveEvent(self, event)` [L894-L1172]
  - `mouseReleaseEvent(self, event)` [L1174-L1308]
  - `_check_right_drag(self, pos_x)` [L1310-L1315]
  - `_show_timeline_context_menu(self, global_pos, pos_x)` [L1317-L1318]
  - `_show_selection_context_menu(self, global_pos)` [L1320-L1321]
  - `keyPressEvent(self, event)` [L1323-L1448]
  - `set_thumbnail_position(self, position)` [L1450-L1454]
  - `render_waveform_buffer(self, width, height)` [L1456-L1457]
  - `paintEvent(self, event)` [L1459-L1467]
- **class `TimelineWidget(QWidget)`** (lines 1470–1629):
  - `__init__(self, parent, tokens)` [L1473-L1513]
  - `set_is_video(self, is_video)` [L1515-L1517]
  - `set_background_generation_active(self, task_name, active)` [L1519-L1521]
  - `set_sb_edge_preview_data(self, peaks, span_sec, segments, eff_start, eff_end, max_extend_sec)` [L1523-L1541] — *Forward decoded handle peaks, source segments, and outward clamp to the inner TimelineCanvas.*
  - `_sb_find_clip_edge(self, pos_x, width)` [L1543-L1580] — *Disambiguate clip edge hitboxes, prioritizing the currently selected clip's edges.*
  - `mouseDoubleClickEvent(self, event)` [L1582-L1590]
  - `dragEnterEvent(self, event)` [L1592-L1592]
  - `dragMoveEvent(self, event)` [L1593-L1593]
  - `dragLeaveEvent(self, event)` [L1594-L1594]
  - `dropEvent(self, event)` [L1595-L1595]
  - `update_scrollbar_range(self)` [L1597-L1606]
  - `update_scrollbar_from_canvas(self, offset)` [L1608-L1615]
  - `update_canvas_from_scrollbar(self, val)` [L1617-L1626]
  - `__getattr__(self, name)` [L1628-L1629]
- **Functions**:
  - `_handle_media_drag_event(event, drop_signal)` [L59-L68]

### `transcript_cleaner.py` (216 lines)
*Radio & TV Segmenter — Transcript cleaning, loop collapsing, and hallucination scrubbing.*
- **Functions**:
  - `collapse_repeating_ngrams(text, max_n, min_repeats)` [L36-L87] — *Detect and collapse degenerate repeating word/token loops in transcription text.*
  - `strip_hallucination_phrases(text)` [L90-L106] — *Filter out standard Whisper hallucination phrases and repetitive acoustic tags.*
  - `trim_trailing_degenerate_tail(segments, min_tail_repeats)` [L109-L121] — *Inspect the trailing segments of a transcript and truncate degenerate infinite loops at the end.*
  - `scrub_transcript_segments(segments, collapse_loops)` [L124-L202] — *Comprehensive scrubber for transcript segment lists:*
  - `scrub_transcript(transcript)` [L205-L216] — *Clean and sanitize a complete transcript payload dictionary.*

### `transcript_context_menu_mixin.py` (785 lines)
*Radio & TV Story Segmenter — Interactive Transcript Context Menu & Bubble Actions Mixin.*
- **class `TranscriptContextMenuMixin`** (lines 51–784):
  *Mixin for context menu construction and selection bubble quick-actions.*
  - `_on_bubble_play(self)` [L54-L59]
  - `_on_bubble_story(self)` [L61-L66]
  - `_on_bubble_note(self)` [L68-L81]
  - `_on_bubble_cut(self)` [L83-L88]
  - `_on_bubble_export(self)` [L90-L95]
  - `show_context_menu(self, position)` [L97-L526]
  - `copy_highlighted_selection(self)` [L528-L667] — *Copy the active story or timeline selection span to clipboard when no cursor text is selected.*
  - `copy_selection_for_reaper(self)` [L669-L734] — *Explicitly build and copy REAPER DAW clip cue payload for the active text or story selection.*
  - `copy_selection_as_daw_wav(self)` [L736-L784] — *Render temporary WAV audio clip and copy it to the OS clipboard (CF_HDROP) for any DAW.*

### `transcript_editor.py` (998 lines)
*transcript_editor.py - Interactive Transcript Editor & Viewer Components*
- **Public Exports (`__all__`)**: FindReplaceDialog, TranscriptSelectionBubble, transcript_text_view_stylesheet, clean_dark_mode_clipboard_html, InteractiveTranscriptEdit
- **class `InteractiveTranscriptEdit(TranscriptContextMenuMixin, TranscriptFormattingMixin, TranscriptTimelineSyncMixin, QTextEdit)`** (lines 117–998):
  - `__init__(self, parent)` [L130-L192]
  - `clear(self)` [L194-L209] — *Clear document text and reset all word maps, anchors, and extra selections.*
  - `lock_scroll_position(self, v_val, h_val, duration_ms)` [L211-L232] — *Pin vertical and horizontal scrollbars to exact pixel values during layout reflows.*
  - `_release_scroll_lock(self)` [L234-L237]
  - `_on_v_range_changed(self, min_val, max_val)` [L239-L243]
  - `focusInEvent(self, event)` [L245-L261]
  - `_enforce_scroll_after_focus(self, target_v, target_h)` [L263-L269]
  - `createMimeDataFromSelection(self)` [L271-L316] — *Clean dark-mode white/light plain text colors to black (#000000) and attach REAPER cues when copying.*
  - `wheelEvent(self, event)` [L317-L323]
  - `event(self, e)` [L325-L374]
  - `paintEvent(self, event)` [L376-L439]
  - `dragEnterEvent(self, event)` [L441-L445]
  - `dragMoveEvent(self, event)` [L447-L451]
  - `dropEvent(self, event)` [L453-L463]
  - `_apply_adaptive_text_cursor(self)` [L465-L468]
  - `apply_theme_style(self, mode)` [L470-L474]
  - `set_font_scale(self, scale)` [L476-L486] — *Set transcript font scale without affecting the rest of the UI.*
  - `set_editing_mode(self, enabled)` [L488-L505]
  - `mousePressEvent(self, event)` [L507-L547]
  - `mouseMoveEvent(self, event)` [L549-L600]
  - `leaveEvent(self, event)` [L602-L606]
  - `mouseReleaseEvent(self, event)` [L608-L694]
  - `keyPressEvent(self, event)` [L696-L971]
  - `move_cursor_to_time(self, timestamp, transcript)` [L973-L998] — *Move the text cursor to the word/segment matching `timestamp` (for View-mode arrow navigation).*

### `transcript_editor_dialogs.py` (1284 lines)
*transcript_editor_dialogs.py - Dialog and floating toolbar components for transcript editing.*
- **class `FindReplaceDialog(QDialog)`** (lines 55–1200):
  *Modeless find-and-replace dialog for QTextEdit / InteractiveTranscriptEdit.*
  - `__init__(self, text_edit, parent)` [L58-L205]
  - `keyPressEvent(self, event)` [L207-L233]
  - `_story_builder_workspace(self)` [L235-L243]
  - `_is_story_builder_mode(self)` [L245-L249]
  - `showEvent(self, event)` [L251-L253]
  - `set_target_text_edit(self, text_edit)` [L255-L266]
  - `selected_speakers(self)` [L268-L272] — *Return list of selected lowercase speaker names, or None for All Speakers.*
  - `_collect_project_speakers(self)` [L274-L307] — *Collect unique display speaker labels in appearance order for the active project.*
  - `_segment_speaker_label(main_win, seg_idx, seg)` [L310-L324]
  - `refresh_speaker_filter_choices(self)` [L326-L351]
  - `_set_all_speakers_filter(self)` [L353-L356]
  - `_toggle_speaker_filter(self, speaker_key, checked)` [L358-L364]
  - `_update_speaker_filter_button_text(self, speakers)` [L366-L377]
  - `_on_speaker_filter_changed(self)` [L379-L388]
  - `_position_matches_speaker_filter(self, sel_start, sel_end)` [L390-L429] — *Return True if a Standard View document match [sel_start, sel_end) belongs to selected speakers.*
  - `_on_search_option_toggled(self, *_args)` [L431-L435]
  - `_on_find_text_changed(self, text)` [L437-L441]
  - `_update_replace_field_helpers(self, *_args)` [L443-L453]
  - `_on_trim_replace_text(self)` [L455-L456]
  - `_on_add_to_glossary(self)` [L458-L492]
  - `_on_open_fix_speaker_names(self)` [L494-L501]
  - `_format_replacement(self, matched_text, replacement)` [L503-L506]
  - `_trigger_project_save(self, main_win)` [L508-L512]
  - `_update_local_match_count(self)` [L514-L529]
  - `_sync_parent_search(self, target)` [L531-L546]
  - `main_window(self)` [L549-L557]
  - `get_flags(self)` [L559-L565]
  - `find_next(self)` [L567-L655]
  - `find_prev(self)` [L657-L746]
  - `replace(self)` [L748-L982]
  - `replace_all(self)` [L984-L1170]
  - `_fallback_widget_replace(self, replacement)` [L1172-L1176]
  - `_fallback_widget_replace_all(self, target, replacement)` [L1178-L1200]
- **class `TranscriptSelectionBubble(QFrame)`** (lines 1203–1284):
  *Floating quick-action toolbar on transcript selection (Milestone 3.12).*
  - `__init__(self, parent)` [L1212-L1279]
  - `_emit_comment(self)` [L1281-L1284]

### `transcript_formatting_mixin.py` (576 lines)
*Radio & TV Story Segmenter — Interactive Transcript Formatting Mixin.*
- **class `TranscriptFormattingMixin`** (lines 33–576):
  *Mixin for text formatting actions (bold, italic, underline, highlight, clear).*
  - `_apply_style_toggle(self, fmt, word_key, enabled, undo_label)` [L36-L89]
  - `toggle_bold(self)` [L91-L95]
  - `toggle_italic(self)` [L97-L101]
  - `toggle_underline(self)` [L103-L107]
  - `toggle_strikethrough(self)` [L109-L113]
  - `_get_target_word_indices_for_selection_or_cursor(self, flat_words)` [L115-L211]
  - `_norm_highlight_color(word_dict)` [L214-L220]
  - `_expand_contiguous_highlight_span(cls, flat_words, seed_indices, match_same_color)` [L223-L254] — *Expand seed word indices to cover the full contiguous highlighted span(s) they touch.*
  - `_apply_format_to_word_indices(self, fmt, flat_words, targeted)` [L256-L333] — *Apply char format directly across the document ranges of targeted words (preserving cursor).*
  - `toggle_highlight(self, color_name, force_apply)` [L335-L429]
  - `remove_highlight(self)` [L431-L499]
  - `clear_formatting(self)` [L501-L564]
  - `get_current_formatting(self)` [L566-L576]

### `transcript_navigation_mixin.py` (300 lines)
*transcript_navigation_mixin.py - Timestamp discovery, caret positioning, anchor indexing, and playback highlighting.*
- **class `TranscriptNavigationMixin`** (lines 34–300):
  *Mixin managing time anchor indexing, cursor timestamp discovery, and live playback highlighting.*
  - `_nearest_word_anchor(self, cursor)` [L37-L70] — *Return the word anchor nearest the actual QTextDocument cursor.*
  - `get_timestamp_at_cursor(self, cursor)` [L72-L92]
  - `get_block_start_timestamp(self, cursor)` [L94-L109]
  - `get_block_end_timestamp(self, cursor)` [L111-L129]
  - `get_segment_index_at_cursor(self, cursor)` [L131-L151]
  - `move_cursor_to_segment_start(self, seg_idx)` [L153-L171] — *Best-effort: places the caret at the first word of seg_idx after*
  - `rebuild_anchor_index(self)` [L173-L220] — *Index transcript anchors once so playback highlighting is O(1) lookup,*
  - `set_time_anchor_index(self, entries)` [L222-L224]
  - `clear_highlight(self)` [L226-L233]
  - `highlight_word_at_time(self, seconds, transcript_data, auto_scroll)` [L235-L300]

### `transcript_playback_highlight_mixin.py` (277 lines)
*Radio & TV Story Segmenter — Interactive Transcript Playback Highlighting Mixin.*
- **class `TranscriptPlaybackHighlightMixin`** (lines 24–277):
  *Mixin managing real-time audio playback word synchronization and time anchors.*
  - `_nearest_word_anchor(self, cursor)` [L27-L59] — *Return the word anchor nearest the actual QTextDocument cursor.*
  - `get_timestamp_at_cursor(self, cursor)` [L61-L80]
  - `get_block_start_timestamp(self, cursor)` [L82-L97]
  - `get_block_end_timestamp(self, cursor)` [L99-L117]
  - `get_segment_index_at_cursor(self, cursor)` [L119-L138]
  - `move_cursor_to_segment_start(self, seg_idx)` [L140-L156] — *Best-effort: places the caret at the first word of seg_idx after*
  - `rebuild_anchor_index(self)` [L158-L205] — *Index transcript anchors once so playback highlighting is O(1) lookup,*
  - `set_time_anchor_index(self, entries)` [L207-L209]
  - `clear_highlight(self)` [L211-L217]
  - `highlight_word_at_time(self, seconds, transcript_data, auto_scroll)` [L219-L277]

### `transcript_selection_mixin.py` (519 lines)
*transcript_selection_mixin.py - Multi-selection, timeline spans, comment ranges, and bubble actions.*
- **class `TranscriptSelectionMixin`** (lines 31–519):
  *Mixin managing selection state, multi-select accumulation, comment highlights,*
  - `set_selection_mode(self, mode)` [L35-L39]
  - `set_char_timestamp_map(self, mapping)` [L41-L42]
  - `has_active_selection(self)` [L44-L50]
  - `clear_all_selections(self)` [L52-L65]
  - `get_time_range_for_char_span(self, start_pos, end_pos)` [L67-L83]
  - `get_selected_time_range(self)` [L85-L98]
  - `get_all_selected_story_ranges(self)` [L100-L121] — *Returns a list of dicts: [{'start_time': float, 'end_time': float, 'text': str, ...}, ...]*
  - `select_comment_range(self, seg_idx)` [L123-L168] — *Navigate and select the exact comment text range in the transcript view.*
  - `update_extra_selections(self)` [L170-L302]
  - `set_search_highlights(self, ranges, active_idx)` [L304-L340] — *Highlight all search matches across transcript with prominent active match.*
  - `clear_search_highlights(self)` [L342-L345] — *Clear all search match highlights from transcript.*
  - `set_timeline_selection_span(self, start_char, end_char)` [L347-L352]
  - `format_selection_status(start_t, end_t)` [L355-L360] — *Format single transcript selection readout matching timeline Selection format.*
  - `format_multi_selection_status(selections)` [L363-L388] — *Format multi-selection readout with merged non-overlapping total duration and span.*
  - `_on_selection_completed(self, cursor)` [L390-L476]
  - `_on_bubble_play(self)` [L478-L483]
  - `_on_bubble_story(self)` [L485-L490]
  - `_on_bubble_note(self)` [L492-L505]
  - `_on_bubble_cut(self)` [L507-L512]
  - `_on_bubble_export(self)` [L514-L519]

### `transcript_story.py` (990 lines)
*Radio & TV Segmenter v3.14.1 — transcript story responsibilities.*
- **Public Exports (`__all__`)**: TranscriptStoryMixin, Story, SetStoriesCommand, SelectStoriesCommand, StoryBoundaryChangeCommand, StoryCrudMixin, SpeakerEditingMixin, VoiceProfileOpsMixin, ChangeSpeakerDialog, VoiceProfileMatchDialog, StoryFadesDialog, SpeakerManagerDialog, FADE_CURVE_TABLES, get_fade_curve_factors
- **class `TranscriptStoryMixin(StoryCrudMixin, SpeakerEditingMixin, VoiceProfileOpsMixin)`** (lines 63–989):
  - `render_transcript(self)` [L64-L497]
  - `on_transcript_selection_changed(self)` [L499-L543]
  - `on_transcript_text_changed(self)` [L545-L794]
  - `transcript_clicked(self, url)` [L796-L812]
  - `edit_segment_comment_dialog(self, seg_idx, sel_text, start_char, end_char, t_range, covered_indices)` [L814-L897]
  - `add_comment_from_selection(self)` [L901-L944]
  - `delete_segment_comment(self, seg_idx)` [L946-L968]
  - `toggle_comments_panel(self)` [L970-L973]
  - `toggle_show_comments(self, checked)` [L975-L981]
  - `toggle_comment_highlights(self, checked)` [L985-L989]

### `transcript_styles.py` (104 lines)
*transcript_styles.py - Transcript view stylesheets and dark-mode clipboard styling normalizers.*
- **Functions**:
  - `transcript_text_view_stylesheet(mode, font_size)` [L19-L62] — *Shared visual treatment for transcript-style views.*
  - `clean_dark_mode_clipboard_html(raw_html)` [L65-L104] — *Normalize plain text font colors to black (#000000) for external pasting.*

### `transcript_timeline_sync_mixin.py` (672 lines)
*Radio & TV Story Segmenter — Transcript Timeline & Playback Synchronization Mixin.*
- **class `TranscriptTimelineSyncMixin`** (lines 34–672):
  *Mixin for audio timecode synchronization, anchor indexing, and playback highlighting.*
  - `set_selection_mode(self, mode)` [L37-L41]
  - `set_char_timestamp_map(self, mapping)` [L43-L44]
  - `has_active_selection(self)` [L46-L52]
  - `clear_all_selections(self)` [L54-L67]
  - `get_time_range_for_char_span(self, start_pos, end_pos)` [L69-L85]
  - `get_selected_time_range(self)` [L87-L100]
  - `get_all_selected_story_ranges(self)` [L102-L122]
  - `select_comment_range(self, seg_idx)` [L124-L168]
  - `update_extra_selections(self)` [L170-L315]
  - `set_search_highlights(self, ranges, active_idx)` [L317-L353] — *Highlight all search matches across transcript with prominent active match.*
  - `clear_search_highlights(self)` [L355-L358] — *Clear all search match highlights from transcript.*
  - `set_timeline_selection_span(self, start_char, end_char)` [L360-L365]
  - `_on_selection_completed(self, cursor)` [L367-L399]
  - `_nearest_word_anchor(self, cursor)` [L401-L432]
  - `get_timestamp_at_cursor(self, cursor)` [L434-L453]
  - `get_block_start_timestamp(self, cursor)` [L455-L470]
  - `get_block_end_timestamp(self, cursor)` [L472-L490]
  - `get_segment_index_at_cursor(self, cursor)` [L492-L511]
  - `move_cursor_to_segment_start(self, seg_idx)` [L513-L528]
  - `rebuild_anchor_index(self)` [L530-L575]
  - `set_time_anchor_index(self, entries)` [L577-L579]
  - `clear_highlight(self)` [L581-L587]
  - `highlight_word_at_time(self, seconds, transcript_data, auto_scroll)` [L589-L672]

### `transcription_processing.py` (602 lines)
*Transcription background process management for Radio & TV Story Segmenter.*
- **class `TranscriptionProcessingMixin`** (lines 32–601):
  - `start_transcription(self)` [L33-L222]
  - `on_transcription_output(self, force_flush)` [L224-L308]
  - `on_transcription_stderr(self)` [L310-L333] — *Route the worker's stderr (third-party library warnings, C-level*
  - `_handle_live_streaming_segment(self, segment)` [L335-L374] — *Append an incoming live transcript chunk directly to the view without rebuilding the map.*
  - `on_transcription_process_finished(self, exit_code, exit_status)` [L376-L399]
  - `on_transcription_process_error(self, error)` [L401-L408]
  - `cleanup_transcription_process(self)` [L410-L431]
  - `transcription_progress(self, message, percent)` [L433-L434]
  - `transcription_finished(self, transcript)` [L436-L552]
  - `transcription_error(self, message)` [L554-L601]

### `translation.py` (1032 lines)
*Radio & TV Segmenter — Local Translation Mixin.*
- **class `TranslationEnvSetupWorker(QObject)`** (lines 35–92):
  *Background worker that sets up the isolated translation runtime environment.*
  - `__init__(self, plugin_dir, runtime_mgr)` [L40-L45]
  - `cancel(self)` [L47-L49]
  - `run(self)` [L51-L92]
- **class `TranslationMixin`** (lines 132–1032):
  *Mixin class managing transcript translation, language toggling, and worker lifecycle.*
  - `source_language_code(self)` [L135-L168] — *Return the source language code for translation.*
  - `target_language_code(self)` [L170-L178] — *Return the target language code for translation (see source_language_code).*
  - `translation_key(self, from_code, to_code)` [L180-L182] — *Generate standardized dictionary key for language translation pair.*
  - `get_translation_item(self, from_code, to_code)` [L184-L193] — *Return a current translation for an explicit language pair.*
  - `translation_export_spec(self, options)` [L195-L208] — *Return (source, target, suffix) for batch translation exports.*
  - `translation_is_current(self, key)` [L210-L224] — *Check if translation for the given key exists, has content, and is not stale.*
  - `has_spanish_translation(self)` [L226-L232] — *Check if an English-to-Spanish translation is available.*
  - `get_spanish_translation_item(self)` [L234-L254] — *Return the translation dictionary for en-es or es-en if present.*
  - `mark_stale_translations(self)` [L256-L263] — *Mark all existing translations as stale when transcript text changes.*
  - `update_translation_language_selector(self)` [L265-L326] — *Update translation UI selector states (tabs / combobox / actions).*
  - `change_translation_display(self, mode)` [L328-L346] — *Change the active translation display mode ('en', 'es', or 'split').*
  - `render_translation_view(self)` [L348-L350] — *Re-render transcript or translation view based on current display settings.*
  - `check_translation_models_async(self)` [L352-L367] — *Asynchronously verify if required translation models are installed.*
  - `_cleanup_translation_env_thread(self)` [L369-L395]
  - `_on_translation_env_progress(self, percent_or_msg, message)` [L397-L410]
  - `stop_translation_worker(self, timeout_ms)` [L412-L465]
  - `_start_translation_runtime_request(self, request, on_finished)` [L467-L553] — *Run translation code in the plugin-owned isolated Python environment.*
  - `_on_translation_env_setup_finished(self, error)` [L555-L605]
  - `_launch_translation_process(self, request, on_finished, python_exe, entry)` [L607-L792]
  - `start_translation(self, from_code, to_code, install_if_missing)` [L794-L868] — *Start local translation in the translation plugin's isolated runtime.*
  - `_is_stale_translation_sender(self)` [L870-L889] — *Return True if the Qt signal sender belongs to an obsolete translation worker/process.*
  - `_on_translation_progress(self, percent, message)` [L891-L903] — *Handle progress updates from _translation_worker_class().*
  - `_on_translation_finished(self, translated_transcript, translation_key)` [L905-L959] — *Handle successful translation results.*
  - `_on_translation_cancelled(self, results, translation_key)` [L961-L975] — *Handle translation worker cancellation.*
  - `_on_translation_error(self, error_message)` [L977-L1019] — *Handle translation worker failures.*
  - `_on_translation_thread_finished(self)` [L1021-L1028] — *Clean up thread reference.*
  - `_translation_thread_finished(self)` [L1030-L1032] — *Alias for _on_translation_thread_finished.*
- **Functions**:
  - `_translation_worker_class()` [L22-L25] — *Load the translation worker only when the translation plugin is installed.*
  - `_translation_runtime_entry_path(app)` [L95-L121]
  - `_translation_runtime_manager(app)` [L123-L130]

### `ui_dialog_launchers.py` (589 lines)
*Dialog launchers and external modal helpers for Radio & TV Story Segmenter.*
- **class `UiDialogLaunchersMixin`** (lines 25–586):
  *Mixin providing dialog launcher methods for shortcuts, benchmarks, diagnostics, and plugins.*
  - `open_project_dialog(self)` [L27-L42] — *Prompt user to open a project file (*.rtvs).*
  - `open_find_dialog(self)` [L44-L115] — *Display the Find and Replace dialog window pre-populated with search term.*
  - `open_find_replace(self)` [L117-L119] — *Display the Find and Replace dialog window (alias for open_find_dialog).*
  - `show_shortcuts_dialog(self)` [L122-L308] — *Display a searchable, dynamically generated reference table of all active shortcuts.*
  - `show_diagnostic_test_bench(self)` [L310-L322] — *Open the interactive System Diagnostic Test Bench dialog.*
  - `show_performance_benchmark(self)` [L324-L336] — *Open the interactive System Performance & Speed Benchmark dialog.*
  - `open_plugins_manager(self)` [L338-L350] — *Open the Plugin Manager dialog to enable, disable, or inspect plugins.*
  - `open_id3_tag_editor(self, mp3_path)` [L352-L369] — *Open the ID3 Tag Editor dialog to view and edit MP3 audio metadata.*
  - `open_youtube_publish_dialog(self, story)` [L372-L388] — *Open the YouTube video publishing dialog or export view from the YouTube plugin.*
  - `open_wordpress_publish_dialog(self, story)` [L390-L406] — *Open the WordPress direct publish dialog from the WordPress plugin.*
  - `open_loudness_normalization_dialog(self)` [L408-L417] — *Open the Audio Loudness Normalization & Telemetry modal dialog.*
  - `_style_word_count_status_button(self, mode)` [L419-L441] — *Apply subtle, theme-aware styling to the clickable status-bar word count readout.*
  - `compute_active_word_count_summary(self)` [L443-L510] — *Compute live WordCountSummary for whichever workspace mode (Standard or Story Builder) is active.*
  - `schedule_word_count_update(self, delay_ms)` [L512-L531] — *Debounce status-bar word count refreshes during selection dragging or typing.*
  - `update_word_count_status_bar(self)` [L533-L557] — *Refresh the compact clickable status-bar word count readout.*
  - `toggle_word_count(self, checked)` [L559-L569] — *Toggle live status-bar word count visibility and persist the setting.*
  - `open_word_count_dialog(self)` [L571-L586] — *Open the Word Count & Timing breakdown dialog for the active mode.*

### `ui_i18n.py` (779 lines)
*Centralized bidirectional English / Spanish UI localization for Radio & TV Segmenter.*
- **Functions**:
  - `normalize_ui_language(lang)` [L623-L626] — *Normalize any UI language code to 'en' or 'es'.*
  - `get_ui_language(obj)` [L629-L646] — *Resolve active UI language ('en' or 'es') from widget ancestry or QSettings.*
  - `tr_ui(text, lang)` [L649-L661] — *Translate a known UI string into the target UI language ('en' or 'es').*
  - `localize_widget_tree(root, lang)` [L664-L779] — *Idempotently translate all matching UI widgets under `root` to `lang` ('en' or 'es').*

### `ui_layout.py` (1322 lines)
*Radio & TV Segmenter — UI Layout & Menu Construction Mixin.*
- **class `_LeftWordCountStatusBar(QStatusBar)`** (lines 61–93):
  *QStatusBar that pins the clickable word-count readout on the far left*
  - `__init__(self, word_count_btn, parent)` [L66-L76]
  - `showMessage(self, text, timeout)` [L78-L84]
  - `clearMessage(self)` [L86-L90]
  - `currentMessage(self)` [L92-L93]
- **class `UiLayoutMixin(UiMenusMixin, UiDialogLaunchersMixin)`** (lines 96–1318):
  *Mixin class providing UI construction, menu assembly, and UI event binding.*
  - `build_ui(self)` [L98-L920] — *Build and assemble all central widgets, layouts, and panels.*
  - `_apply_responsive_window_layout(self, width)` [L922-L952] — *Auto-stack/collapse secondary side panels when snapped to narrow (<900px) widths.*
  - `resizeEvent(self, event)` [L954-L959]
  - `filter_transcript_search(self, target)` [L961-L978] — *Highlight and focus next occurrence of search term in transcript text view.*
  - `toggle_transcript_editing_mode(self, *args, **kwargs)` [L980-L1002] — *Toggle between Viewing Mode (navigation/click-to-seek) and Editing Mode (text editing).*
  - `_on_transcript_editing_mode_changed(self, is_editing)` [L1004-L1039] — *Respond to changes in transcript edit vs view mode.*
  - `_sync_format_toolbar_buttons(self)` [L1041-L1061]
  - `_on_toolbar_split_speaker(self)` [L1063-L1072]
  - `_apply_transcript_font_scale(self, scale, persist)` [L1074-L1098] — *Apply a transcript-only font scale and optionally persist it.*
  - `_on_font_size_combo_changed(self, index)` [L1100-L1104]
  - `adjust_transcript_font_size(self, direction)` [L1106-L1108] — *Increase or decrease transcript font size by one 5% step.*
  - `reset_transcript_font_size(self)` [L1110-L1112] — *Restore the default transcript font size.*
  - `update_story_list_height(self)` [L1114-L1129] — *Size the story list to fit the current number of stories, leaving space for metadata and export fields.*
  - `auto_generate_selected_story_excerpt(self)` [L1131-L1177] — *Auto-generate an excerpt from the story transcript text for the currently selected story.*
  - `_flush_story_excerpt_undo(self)` [L1179-L1190] — *Commit any pending debounced story-excerpt undo snapshot.*
  - `_on_story_excerpt_text_changed(self)` [L1192-L1229] — *Synchronize excerpt edits from the inline editor into story metadata (debounced undo).*
  - `toggle_maximize_stories_panel(self)` [L1231-L1284] — *Toggle maximize/restore of the stories panel across the full application window.*
  - `setup_plugin_story_extensions(self)` [L1286-L1308] — *Populate plugin-provided widgets in the story panel.*
  - `notify_story_selection_to_plugins(self, selected_story)` [L1310-L1318] — *Notify all enabled plugins when the active story selection changes.*

### `ui_menus.py` (1624 lines)
*Main application menu bar and action assembly for Radio & TV Story Segmenter.*
- **class `PersistentMenu(QMenu)`** (lines 51–74):
  *A QMenu subclass that stays open when checkable toggle options are activated,*
  - `addMenu(self, *args, **kwargs)` [L55-L60]
  - `mouseReleaseEvent(self, event)` [L62-L74]
- **class `UiMenusMixin`** (lines 79–1623):
  *Mixin providing menu construction, action shortcut wiring, and menu synchronization.*
  - `_is_assembly_mode(self)` [L82-L86]
  - `_sync_undo_redo_actions(self)` [L88-L119]
  - `_sync_file_menu_window_actions(self)` [L121-L137] — *Show 'Close Window' and 'Exit (Close All Windows)' only when 2+ RTVS3 windows are open.*
  - `_restore_close_window_shortcut_visibility(self)` [L139-L145] — *Keep Ctrl+Shift+W active while the File menu is closed even in single-window mode.*
  - `_toggle_view_panel_1(self, checked)` [L147-L151]
  - `_toggle_view_panel_2(self, checked)` [L153-L157]
  - `_toggle_view_panel_3(self, checked)` [L159-L163]
  - `_toggle_view_panel_4(self, checked)` [L165-L169]
  - `_sync_view_menu_for_mode(self)` [L171-L293]
  - `_delegate_to_focused_widget(self, method_name, *, allow_main_editors)` [L295-L314] — *If focus is inside a floating dialog or inline text/spinbox field, delegate undo/redo/copy there.*
  - `_trigger_undo(self)` [L316-L327]
  - `_trigger_redo(self)` [L329-L340]
  - `_trigger_copy(self)` [L342-L348]
  - `_trigger_add_comment(self)` [L350-L354]
  - `_trigger_deselect_all(self)` [L356-L360]
  - `_trigger_find(self)` [L362-L363]
  - `_trigger_replace(self)` [L365-L366]
  - `_trigger_find_next(self)` [L368-L376]
  - `_trigger_find_prev(self)` [L378-L386]
  - `build_menus(self)` [L388-L1342] — *Construct the main application menu bar and associated keyboard shortcuts.*
  - `apply_user_shortcuts(self)` [L1344-L1349] — *Rebind all menu actions and application shortcuts according to user preferences.*
  - `_refresh_recent_projects_menu(self)` [L1351-L1379] — *Update recent projects submenu items based on user settings store.*
  - `_check_external_dependencies(self)` [L1381-L1395] — *Check bundled media tools and record actionable diagnostics.*
  - `_remember_directory(self, path)` [L1397-L1407] — *Persist directory of chosen file to improve user file dialog experience.*
  - `update_processing_menu_status(self)` [L1410-L1426] — *Update label annotations on Tools actions reflecting pipeline stage completion.*
  - `refresh_plugin_menus(self)` [L1429-L1549] — *Dynamically populate plugin export actions, tools menu actions, and core UI controls.*
  - `trigger_smart_copy(self)` [L1551-L1571] — *Smart copy routing: active text cursor selection -> focused widget -> highlighted story transcript.*
  - `trigger_deselect_all(self)` [L1573-L1589] — *Clear all active selections across stories, timeline range, and transcript.*
  - `_invoke_sb_reaper_sync_action(self, method_name, *args)` [L1591-L1596] — *Delegate a Tools > REAPER Sync action to the active Story Builder workspace.*
  - `_install_reaper_scripts_from_tools_menu(self)` [L1598-L1602] — *Install or refresh the bundled REAPER Companion Lua scripts from Tools > REAPER Sync.*
  - `_sync_reaper_integration_visibility(self)` [L1604-L1623] — *Show or hide REAPER-specific menu items based on the 'show_reaper_integration' preference.*

### `ui_responsive.py` (135 lines)
*Responsive Qt layout utilities (FlowLayout & narrow-window breakpoint helpers).*
- **class `FlowLayout(QLayout)`** (lines 19–135):
  *Standard Qt wrapping flow layout with proper height-for-width geometry.*
  - `__init__(self, parent, margin, h_spacing, v_spacing)` [L22-L34]
  - `__del__(self)` [L36-L39]
  - `addItem(self, item)` [L41-L42]
  - `horizontalSpacing(self)` [L44-L47]
  - `verticalSpacing(self)` [L49-L52]
  - `count(self)` [L54-L55]
  - `itemAt(self, index)` [L57-L60]
  - `takeAt(self, index)` [L62-L65]
  - `expandingDirections(self)` [L67-L68]
  - `hasHeightForWidth(self)` [L70-L71]
  - `heightForWidth(self, width)` [L73-L74]
  - `setGeometry(self, rect)` [L76-L78]
  - `sizeHint(self)` [L80-L81]
  - `minimumSize(self)` [L83-L92]
  - `_do_layout(self, rect, *, test_only)` [L94-L127]
  - `_smart_spacing(self, pm)` [L129-L135]

### `ui_window_helpers.py` (774 lines)
*ui_window_helpers.py — Reusable Qt UI cursor and screen-safe window frame helpers.*
- **class `DialogAutoFitResult(NamedTuple)`** (lines 259–270):
  *Structured sizing decision returned by ``compute_autofit_dialog_size``.*
- **Functions**:
  - `clear_adaptive_cursor_cache()` [L30-L32] — *Reset cached adaptive cursor instances (primarily for tests).*
  - `get_adaptive_ibeam_cursor(theme_mode)` [L35-L83] — *Return a high-contrast I-beam QCursor suited to the active theme.*
  - `_unpack_rect(rect_like)` [L86-L95] — *Accept a QRect or 4-tuple (x, y, w, h) and return integer (x, y, w, h).*
  - `compute_inner_geometry_for_outer_rect(target_rect, frame_margins, avail_rect, min_width, min_height)` [L98-L146] — *Convert desired outer window frame rect into client-area ``setGeometry`` coords.*
  - `measure_window_frame_margins(window)` [L149-L189] — *Measure OS title-bar and border margins ``(left, top, right, bottom)`` for a window.*
  - `fit_window_outer_frame_to_rect(window, target_rect, avail_rect, min_width, min_height)` [L192-L238] — *Position ``window`` so its outer OS frame fits cleanly inside ``target_rect``.*
  - `_safe_int(val, default)` [L273-L278]
  - `compute_autofit_dialog_size(current_size, size_hint, min_size_hint, min_size, avail_size, *, has_explicit_size, height_for_width, max_screen_ratio, extra_pad)` [L281-L374] — *Compute screen-safe initial dimensions for a dialog without shrinking intentional sizes.*
  - `wrap_widget_in_scroll_area(content, parent, *, horizontal_as_needed)` [L377-L404] — *Wrap a tall dialog section or page in a borderless, resizable ``QScrollArea``.*
  - `_is_button_footer_item(layout_item)` [L407-L432] — *Return True if a trailing QVBoxLayout item is a dialog action button row.*
  - `_ensure_dialog_scroll_fallback(dialog)` [L435-L488] — *Wrap an overflowing non-scrolling ``QVBoxLayout`` dialog body in a ``QScrollArea``.*
  - `_resolve_dialog_screen_available_rect(dialog)` [L491-L516] — *Return ``(x, y, w, h)`` for the active monitor's available work area, or None.*
  - `_is_system_dialog(dialog)` [L519-L523]
  - `fit_dialog_to_contents(dialog, *, max_screen_ratio, allow_scroll_fallback, force)` [L526-L667] — *Expand a dialog on first show if its initial size is smaller than ``sizeHint()``.*
  - `_get_autofit_filter_classes()` [L673-L726] — *Lazily create QObject event filter subclasses so module stays headless-safe.*
  - `install_dialog_autofit(dialog, *, max_screen_ratio)` [L729-L749] — *Attach a first-show auto-fit event filter to a single dialog (idempotent).*
  - `install_global_dialog_autofit(app, *, max_screen_ratio)` [L752-L773] — *Install an application-wide first-show auto-fit safeguard for all QDialogs (idempotent).*

### `updater.py` (80 lines)
*Update manager and GitHub release installer facade for Radio & TV Segmenter.*
- **Public Exports (`__all__`)**: APP_DISPLAY_NAME, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, PROJECT_VERSION, get_app_data_dir, get_github_repo, get_update_channel, get_app_icon, parse_version_tuple, is_version_newer, is_version_older, format_byte_size, _is_trusted_download_url, _find_release_checksum, select_best_asset_for_platform, fetch_releases, fetch_latest_release, _write_update_log, launch_and_install, cleanup_old_installers, CheckUpdateWorker, DownloadUpdateWorker, CheckUpdateDialog, UpdaterMixin

### `updater_core.py` (821 lines)
*Headless GitHub release metadata, semantic versioning, checksum verification,*
- **Public Exports (`__all__`)**: APP_DISPLAY_NAME, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, PROJECT_VERSION, get_app_data_dir, get_github_repo, get_update_channel, parse_version_tuple, is_version_newer, is_version_older, format_byte_size, _is_trusted_download_url, _find_release_checksum, select_best_asset_for_platform, fetch_releases, fetch_latest_release, _write_update_log, launch_and_install, cleanup_old_installers
- **Functions**:
  - `_show_install_error(parent, title, message)` [L75-L83] — *Lazy Qt error dialog helper invoked only when a GUI parent widget is provided.*
  - `parse_version_tuple(version_str)` [L86-L119] — *Parse version string into comparable numerical components and a pre-release weight tuple.*
  - `is_version_newer(remote_version_str, current_version_str)` [L122-L129] — *Return True if remote_version_str is strictly newer than current_version_str.*
  - `is_version_older(remote_version_str, current_version_str)` [L132-L139] — *Return True if remote_version_str is strictly older than current_version_str.*
  - `format_byte_size(num_bytes)` [L142-L149]
  - `_is_trusted_download_url(url)` [L152-L161]
  - `_find_release_checksum(release_info, asset_name)` [L164-L203]
  - `select_best_asset_for_platform(assets, target_version, repo)` [L206-L276] — *Select the most suitable release asset dictionary for the current operating system,*
  - `fetch_releases(repo, max_releases, channel)` [L279-L322] — *Query GitHub API for published releases, sorted semantically by version number.*
  - `fetch_latest_release(repo)` [L325-L330] — *Query GitHub API for the most recent release (backward-compatibility wrapper).*
  - `_write_update_log(msg, log_dir_override)` [L333-L343] — *Append timestamped message to the update helper log in LocalAppData.*
  - `_is_windows_store_python_stub(exe_path)` [L346-L361] — *Return True if *exe_path* points to a Microsoft Store WindowsApps python stub.*
  - `_find_usable_python_executable()` [L364-L382] — *Locate a real Python interpreter (skipping Windows Store App Execution Alias stubs).*
  - `_spawn_detached_windows_helper(cmd, cwd, creationflags, label)` [L385-L424] — *Spawn a detached Windows update supervisor, retrying without CREATE_BREAKAWAY_FROM_JOB if denied.*
  - `launch_and_install(file_path, parent)` [L427-L736]
  - `cleanup_old_installers(max_to_keep, force_all)` [L739-L798] — *Clean up old downloaded application update installers from AppData/updates directory.*

### `updater_dialog.py` (847 lines)
*Qt UI dialog and main-window mixin for checking, downloading, and installing updates.*
- **Public Exports (`__all__`)**: get_app_icon, CheckUpdateDialog, UpdaterMixin
- **class `CheckUpdateDialog(QDialog)`** (lines 78–801):
  - `__init__(self, parent, auto_start)` [L79-L109]
  - `_build_ui(self)` [L111-L246]
  - `_on_channel_changed(self, index)` [L248-L255]
  - `_stop_check_worker(self)` [L257-L275]
  - `start_check(self)` [L277-L298]
  - `_on_releases_loaded(self, releases)` [L300-L335]
  - `_on_version_selected(self, index)` [L337-L341]
  - `_display_release(self, release_info)` [L343-L455]
  - `_on_up_to_date(self, current_ver, remote_tag)` [L457-L469]
  - `_on_update_available(self, release_info, asset_info, is_newer)` [L471-L472]
  - `_on_check_error(self, message)` [L474-L480]
  - `_handle_primary_action(self)` [L482-L496]
  - `_confirm_downgrade(self, target_version)` [L498-L513] — *Modal Warning Dialog when selecting a version lower than installed PROJECT_VERSION.*
  - `start_download(self)` [L515-L545]
  - `_on_download_progress(self, percent, downloaded, total, speed_str)` [L547-L551]
  - `_on_download_finished(self, file_path)` [L553-L560]
  - `_on_download_error(self, message)` [L562-L601]
  - `_install_and_restart(self)` [L603-L718]
  - `_open_github_release(self)` [L720-L722]
  - `_cleanup_workers(self)` [L724-L785]
  - `_handle_close(self)` [L787-L789]
  - `accept(self)` [L791-L793]
  - `reject(self)` [L795-L797]
  - `closeEvent(self, event)` [L799-L801]
- **class `UpdaterMixin`** (lines 807–840):
  - `check_for_updates(self, interactive)` [L808-L814]
  - `trigger_silent_update_check(self)` [L816-L840]

### `updater_workers.py` (201 lines)
*Background QThread workers for GitHub release checking and installer downloads.*
- **Public Exports (`__all__`)**: CheckUpdateWorker, DownloadUpdateWorker
- **class `CheckUpdateWorker(QThread)`** (lines 37–95):
  - `__init__(self, repo, parent, channel)` [L43-L49]
  - `run(self)` [L51-L95]
- **class `DownloadUpdateWorker(QThread)`** (lines 98–195):
  - `__init__(self, download_url, file_name, parent, release_info)` [L103-L108]
  - `cancel(self)` [L110-L111]
  - `run(self)` [L113-L195]

### `user_guide_dialog.py` (971 lines)
*Radio & TV Story Segmenter — In-App User Guide & Documentation Viewer Dialog.*
- **class `ResponsiveTextBrowser(QTextBrowser)`** (lines 51–111):
  *QTextBrowser subclass that responsively scales embedded images to viewport width.*
  - `__init__(self, parent)` [L54-L56]
  - `resizeEvent(self, event)` [L58-L60]
  - `scale_images_to_viewport(self)` [L62-L111]
- **class `UserGuideDialog(QDialog)`** (lines 114–971):
  *In-app reader dialog displaying rich user guides with inline screenshots.*
  - `_normalize_language(lang)` [L169-L171]
  - `_detect_ui_language(cls, parent)` [L174-L186]
  - `_guide_title(self, guide)` [L188-L191]
  - `_find_docs_dir()` [L194-L228] — *Locate the docs directory across frozen executables, installed dirs, and dev trees.*
  - `__init__(self, parent, initial_guide_id, language)` [L230-L259]
  - `_setup_ui(self)` [L261-L416]
  - `_apply_browser_stylesheet(self)` [L418-L462]
  - `_resolve_image_urls(self, markdown_text)` [L464-L480] — *Replace relative image paths in markdown with absolute file URIs for instant rendering.*
  - `_update_browser_search_paths(self)` [L482-L491]
  - `_apply_ui_language(self)` [L493-L536]
  - `set_language(self, lang)` [L538-L549] — *Switch reader language ('en' or 'es') and reload the active guide.*
  - `_on_language_combo_changed(self, _index)` [L551-L553]
  - `_resolve_guide_candidates(self, guide, lang)` [L555-L570]
  - `_load_guide_by_id(self, guide_id)` [L572-L612]
  - `_on_topic_selected(self, row)` [L614-L618]
  - `_focus_search(self)` [L620-L622]
  - `_get_guide_raw_text(self, guide_id)` [L624-L653]
  - `_update_cross_topic_badges(self, query)` [L655-L695]
  - `_on_search_query_changed(self, text)` [L697-L700]
  - `_execute_in_doc_search(self, query, other_matches_count)` [L702-L741]
  - `_update_match_label(self)` [L743-L752]
  - `_highlight_matches(self, scroll)` [L754-L781]
  - `_find_next_match(self)` [L783-L804]
  - `_find_prev_match(self)` [L806-L827]
  - `keyPressEvent(self, event)` [L829-L836]
  - `_zoom_in(self)` [L838-L841]
  - `_zoom_out(self)` [L843-L846]
  - `_reset_zoom(self)` [L848-L852]
  - `_open_in_external_browser(self)` [L854-L891] — *Export the current guide as a self-contained styled HTML file and launch the system web browser.*
  - `_build_dynamic_shortcuts_guide(self)` [L893-L971] — *Build complete keyboard shortcut documentation dynamically from active schema & user bindings.*

### `utils/__init__.py` (36 lines)
*Utility modules for Radio & TV Story Segmenter.*
- **Public Exports (`__all__`)**: APP_DISPLAY_NAME, PROJECT_VERSION, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, HELPER_PROTOCOL_VERSION, WAVEFORM_ANALYSIS_RATE, WAVEFORM_POINTS_PER_SECOND, MIN_WORDS_PER_PARAGRAPH, MAX_ACTIVITY_SNAPSHOTS, get_github_repo, format_time, parse_time, safe_filename, is_sentence_end

### `utils/constants.py` (54 lines)
*Application constants and environment configuration.*
- **Public Exports (`__all__`)**: APP_DISPLAY_NAME, PROJECT_VERSION, DEFAULT_GITHUB_REPO, INTERNAL_APP_ID, HELPER_PROTOCOL_VERSION, WAVEFORM_ANALYSIS_RATE, WAVEFORM_POINTS_PER_SECOND, MIN_WORDS_PER_PARAGRAPH, MAX_ACTIVITY_SNAPSHOTS, MEDIA_INGEST_MODE_REFERENCE, MEDIA_INGEST_MODE_COPY, MEDIA_INGEST_MODE_ASK, MEDIA_INGEST_MODES, get_github_repo

### `utils/time_format.py` (19 lines)
*Time formatting and parsing utilities.*
- **Public Exports (`__all__`)**: format_time, parse_time, safe_filename, is_sentence_end

### `voice_profile_dialog.py` (1033 lines)
*voice_profile_dialog.py — Dialog for finding and reassigning matching speaker turns using acoustic voice profiles.*
- **Public Exports (`__all__`)**: VoiceProfileMatchDialog
- **class `VoiceProfileMatchDialog(QDialog)`** (lines 29–1031):
  *Dialog for finding and reassigning matching speaker turns using a 256-dimensional acoustic voice profile.*
  - `__init__(self, ref_seg_idx, current_speaker, target_speaker, prompt_new_speaker, ref_seg_indices, parent)` [L32-L677]
  - `_on_playback_state_changed(self, state)` [L679-L684]
  - `_toggle_hints(self)` [L686-L694]
  - `_on_slider_changed(self, val)` [L696-L705]
  - `get_active_ref_indices(self)` [L707-L712]
  - `_on_controls_changed(self)` [L714-L717]
  - `_update_matches(self)` [L719-L790]
  - `_select_all_matches(self)` [L792-L804]
  - `_deselect_all_matches(self)` [L806-L818]
  - `_toggle_master_checkbox(self, checked)` [L820-L837] — *Batch toggle every row checkbox to match the master checkbox state.*
  - `_on_table_item_changed(self, item)` [L839-L847]
  - `_get_selected_segment_indices(self)` [L849-L857]
  - `_update_action_summary(self)` [L859-L889]
  - `_cleanup_resources(self)` [L891-L901]
  - `_on_apply(self)` [L903-L917]
  - `reject(self)` [L919-L921]
  - `closeEvent(self, event)` [L923-L925]
  - `_seek_to_time(self, seconds)` [L927-L932]
  - `_is_playing(self)` [L934-L941]
  - `_stop_playback(self)` [L943-L952]
  - `_toggle_playback(self)` [L954-L967]
  - `_toggle_audition_button(self)` [L969-L978]
  - `_on_table_selection_changed(self)` [L980-L987]
  - `_on_table_cell_double_clicked(self, row, col)` [L989-L995]
  - `eventFilter(self, watched, event)` [L997-L1015] — *Intercept Spacebar on the table widget for playback and Return/Enter/X for checkbox toggling.*
  - `keyPressEvent(self, event)` [L1017-L1031]

### `voice_profile_ops_mixin.py` (802 lines)
*Radio & TV Story Segmenter — Voice Profile Matching & Embedding Extraction Mixin.*
- **class `VoiceProfileOpsMixin`** (lines 47–802):
  *Mixin for acoustic voice profile matching, WeSpeaker embeddings, and voice training.*
  - `get_segment_embedding(self, seg_idx)` [L50-L166] — *Retrieve a genuine 256-dimensional acoustic embedding for this segment.*
  - `get_composite_embedding(self, seg_indices)` [L168-L181]
  - `_build_voice_profile_candidates(self, ref_indices, parent_widget)` [L183-L255] — *Precompute candidate acoustic vectors across transcript segments.*
  - `find_matching_voice_turns(self, ref_seg_idx, threshold, scope_cluster_only, ref_seg_indices, target_name, cached_candidates)` [L257-L407] — *Find transcript turns acoustically matching a verified voice.*
  - `match_acoustic_voice_profile(self, ref_seg_idx, target_speaker, threshold, scope_cluster_only, selected_indices, ref_seg_indices)` [L409-L503]
  - `teach_voice_profile_dialog(self, seg_idx, raw_speaker, prompt_new_speaker)` [L505-L585]
  - `_get_station_voice_store(self)` [L587-L593]
  - `is_speaker_saved_to_station_voices(self, speaker_name)` [L595-L601]
  - `_collect_speaker_segment_indices(self, speaker_name)` [L603-L616]
  - `has_speaker_voice_embedding_source(self, speaker_name, seg_indices)` [L618-L638]
  - `save_speaker_to_station_voices(self, speaker_name, seg_indices, allow_extract)` [L640-L714]
  - `remove_speaker_from_station_voices(self, speaker_name)` [L716-L730]
  - `assign_saved_voice_profile_to_speaker(self, seg_idx, raw_speaker, profile_id)` [L732-L781] — *Assign a saved station voice profile to a speaker and optionally strengthen the profile.*
  - `open_manage_voice_profiles_dialog(self)` [L783-L802]

### `wav_space_reclaimer.py` (579 lines)
*wav_space_reclaimer.py — Headless Intermediate WAV Cleanup, REAPER Sidecar Pruning & Episode Archive Engine.*
- **Public Exports (`__all__`)**: archive_finished_episode, convert_wav_to_flac_and_relink, delete_reaper_sidecars, delete_unreferenced_wavs, scan_project_wav_candidates
- **Functions**:
  - `_norm_key(p)` [L39-L43]
  - `_read_json_or_gzip(path)` [L46-L56]
  - `_write_rtvs_preserving_format(path, data)` [L59-L84] — *Atomically write updated `.rtvs` preserving gzip vs plain JSON encoding.*
  - `_collect_rtvs_audio_refs(proj_path)` [L87-L120] — *Return normalized audio path keys referenced by a `.rtvs` or `.rtvs-story` file.*
  - `_collect_rpp_audio_refs(rpp_path)` [L123-L138] — *Return normalized audio path keys referenced by a REAPER `.rpp` project.*
  - `_relink_rpp_wav_to_flac(rpp_path, src_wav, dest_flac)` [L141-L205] — *Atomically relink `src_wav` -> `dest_flac` inside a REAPER `.rpp` file (including `<SOURCE WAVE` -> `<SOURCE FLAC`).*
  - `_relink_rtvs_dict_audio(data, proj_parent, old_key, dest_flac)` [L208-L244] — *Update matching audio references in an `.rtvs` or `.rtvs-story` JSON dict in place.*
  - `scan_project_wav_candidates(project_dir, *, active_audio_paths)` [L247-L405] — *Scan `project_dir` (and `Media/`, `Exports/`, `REAPER/` subfolders) for WAV & REAPER sidecar cleanup candidates.*
  - `delete_unreferenced_wavs(paths)` [L408-L424] — *Safely delete selected unreferenced `.wav` files. Returns `(deleted_count, bytes_reclaimed, errors)`.*
  - `delete_reaper_sidecars(paths)` [L427-L443] — *Safely delete selected REAPER sidecar files (`.reapeaks`, `.rpp-bak`, `.rpp-undo`).*
  - `convert_wav_to_flac_and_relink(wav_path, rtvs_files, *, rpp_files, ffmpeg_exe)` [L446-L505] — *Convert `wav_path` to lossless FLAC, verify on disk, relink `.rtvs`/`.rtvs-story`/`.rpp` files, then delete `.wav`.*
  - `archive_finished_episode(project_dir, *, active_audio_paths, ffmpeg_exe, progress_callback)` [L508-L570] — *One-click post-publish cleanup for a finished episode folder.*

### `wav_space_reclaimer_dialog.py` (465 lines)
*wav_space_reclaimer_dialog.py — Reclaim Project WAV Space & Episode Archive dialog.*
- **Public Exports (`__all__`)**: ReclaimWavSpaceDialog
- **class `ReclaimWavSpaceDialog(QDialog)`** (lines 42–462):
  *Dialog to delete unreferenced/superseded WAVs, prune REAPER sidecars, convert masters to FLAC, or archive an episode.*
  - `__init__(self, parent, *, initial_dir, active_audio_paths)` [L45-L75]
  - `_build_ui(self)` [L77-L173]
  - `_choose_folder(self)` [L175-L180]
  - `_refresh_scan(self)` [L182-L279]
  - `_on_select_all_sidecars(self)` [L281-L292]
  - `_on_delete_unreferenced(self)` [L294-L320]
  - `_on_delete_sidecars(self)` [L322-L350]
  - `_on_convert_to_flac(self)` [L352-L398]
  - `_on_archive_finished_episode(self)` [L400-L462]
- **Functions**:
  - `_fmt_mb(num_bytes)` [L35-L39]

### `waveform_envelope.py` (61 lines)
*Waveform envelope data structures, downsampling pyramids, and cache helpers.*
- **class `WaveformEnvelope(list)`** (lines 14–25):
  *Subclass of list holding waveform peaks and precomputed multi-resolution pyramid levels.*
  - `__init__(self, iterable, levels, points_per_second)` [L17-L25]
- **Functions**:
  - `build_waveform_pyramid(peaks)` [L28-L61] — *Generate a multi-resolution downsampling pyramid for peaks using vectorized operations.*

### `window_ipc.py` (405 lines)
*Cross-window graceful Close All Windows IPC using Qt QLocalServer / QLocalSocket.*
- **Public Exports (`__all__`)**: WindowCloseListener, bring_window_to_front, broadcast_graceful_close, close_all_rtvs_windows, get_window_registry_dir, has_other_open_windows, list_sibling_rtvs_windows, raise_sibling_rtvs_window
- **class `WindowCloseListener(QObject)`** (lines 38–173):
  *Per-window QLocalServer listening for graceful cross-window close and raise requests.*
  - `__init__(self, on_close_requested, *, on_raise_requested, project_type, project_file, registry_dir, parent)` [L41-L61]
  - `_write_marker(self)` [L63-L79]
  - `update_metadata(self, *, project_type, project_file)` [L81-L93] — *Update the window's registered workspace mode and open project file path.*
  - `start(self)` [L95-L111] — *Start listening for peer close/raise commands and write the discovery marker.*
  - `_invoke_gui_callback(self, callback)` [L113-L125]
  - `_handle_connection(self)` [L127-L153]
  - `cleanup(self)` [L155-L173] — *Stop the local IPC server and remove its discovery marker.*
- **Functions**:
  - `get_window_registry_dir()` [L33-L35] — *Return the directory storing active RTVS3 window IPC endpoint markers.*
  - `_is_pid_running(pid)` [L176-L209] — *Return True if a process with `pid` is currently alive.*
  - `list_sibling_rtvs_windows(*, exclude_server_name, registry_dir)` [L212-L257] — *Return live sibling RTVS3 window metadata dicts, pruning stale markers.*
  - `has_other_open_windows(*, exclude_server_name, registry_dir)` [L260-L271] — *Return True if at least one other live RTVS3 window is registered.*
  - `raise_sibling_rtvs_window(server_name, *, timeout_ms)` [L274-L299] — *Send a `RAISE` command to a specific sibling RTVS3 window.*
  - `bring_window_to_front(window)` [L302-L315] — *Safely unminimize, raise, and activate an RTVS3 MainWindow.*
  - `broadcast_graceful_close(*, exclude_server_name, registry_dir, timeout_ms)` [L318-L376] — *Send a graceful `CLOSE` command to every sibling RTVS3 window and prune stale markers.*
  - `close_all_rtvs_windows(current_window, *, registry_dir)` [L379-L393] — *Gracefully close all sibling RTVS3 windows (each running its own closeEvent) and `current_window`.*

### `word_count_dialog.py` (264 lines)
*Word Count & Timing dialog for Standard View and Story Builder.*
- **class `WordCountDialog(QDialog)`** (lines 95–264):
  *Modal dialog displaying word counts, selection timing, and speaker breakdown.*
  - `__init__(self, summary, parent)` [L98-L253]
  - `_copy_summary(self)` [L255-L264]
- **Functions**:
  - `build_plain_text_stats_report(summary)` [L28-L92] — *Build a clean plain-text summary suitable for copying to the clipboard.*

### `word_count_stats.py` (560 lines)
*Headless Word Count & Timing statistics engine for Standard View and Story Builder.*
- **class `SpeakerWordStat`** (lines 23–26):
- **class `SelectionStats`** (lines 30–36):
- **class `WordCountSummary`** (lines 40–62):
- **Functions**:
  - `count_words_in_text(text)` [L65-L75] — *Count spoken/written words, ignoring pure punctuation and timing markers.*
  - `count_characters_in_text(text)` [L78-L84] — *Count visible non-newline characters in cleaned text.*
  - `estimate_read_seconds(word_count, wpm)` [L87-L92] — *Estimate broadcast narration reading duration in seconds.*
  - `format_short_duration(seconds, *, include_tenths)` [L95-L119] — *Format duration compactly as M:SS.d (or H:MM:SS) for readouts and dialogs.*
  - `_clean_plain_selection_text(raw_text)` [L122-L132] — *Strip optional leading timestamps from plain selected transcript lines.*
  - `_is_non_speech_placeholder(text)` [L135-L136]
  - `compute_standard_word_stats(transcript, *, speaker_resolver, char_timestamp_map, selection_bounds, selected_plain_text, active_story, narration_wpm, fallback_duration)` [L139-L341] — *Compute word count, duration, active segment, selection, and speaker stats for Standard View.*
  - `compute_story_builder_word_stats(clips, *, narration_wpm, selection_runs, selection_timeline_range)` [L344-L534] — *Compute Story Builder active word counts, timing breakdown, soft-cut savings, and selection stats.*
  - `format_status_bar_word_count(summary, *, lang)` [L537-L560] — *Format compact, non-redundant status bar text (words at rest; words + duration when selected).*

### `worker_asr_engines.py` (1015 lines)
*worker_asr_engines.py - Faster-Whisper, CTranslate2 & Sherpa-ONNX ASR Engines.*
- **Functions**:
  - `set_emit_callback(fn)` [L35-L38] — *Set custom IPC emitter function.*
  - `_has_speech_energy(audio_slice, sr, rms_db_thresh, peak_db_thresh)` [L41-L65] — *Return True when >=2 half-second sub-windows show active audio above silence.*
  - `_decode_onnx_chunk_with_rescue(recognizer, samples, c_start, c_end, duration_sec, is_word_boundary_fn)` [L68-L182] — *Decode one acoustic chunk and rescue uncovered speech tails/heads from premature blanking.*
  - `_group_onnx_words_into_segments(chunk_words, duration_sec, language)` [L185-L228] — *Group word timestamps into readable transcript segments without splitting titles/abbreviations.*
  - `_emit(message_type, **payload)` [L231-L237]
  - `_patch_av_open()` [L240-L254] — *Monkey-patch PyAV's av.open to strip 'metadata_errors' if passed.*
  - `get_optimal_transcription_threads()` [L257-L276] — *Calculate optimal CPU threads for faster-whisper / CTranslate2 / ONNX.*
  - `get_app_data_dir_pure()` [L279-L297] — *Return platform-specific app data directory in pure Python without PySide6.*
  - `get_models_storage_dir_pure()` [L300-L310] — *Return models storage directory in pure Python without PySide6.*
  - `is_onnx_model_available(model_name)` [L313-L370] — *Check if sherpa-onnx runtime and target model files exist on disk.*
  - `transcribe_parakeet_onnx(audio_file, model_name, detected_lang, detected_confidence, initial_prompt, beam_size)` [L373-L681] — *Run installed ONNX models (Parakeet TDT, Spanish FastConformer, Multilingual FastConformer) through sherpa-onnx.*
  - `probe_audio_language(audio_file, sample_duration, preferred_model)` [L684-L785] — *Run a fast language detection probe using faster-whisper's mel feature extractor.*
  - `transcribe(audio_file, model_name, initial_prompt, beam_size)` [L788-L1015] — *Transcribe media file using either Sherpa-ONNX or Faster-Whisper.*

### `worker_clustering.py` (457 lines)
*worker_clustering.py - Acoustic clustering, VAD pause bridging, and centroid assignments.*
- **Functions**:
  - `normalize_audio_for_diarization(source_path, apply_bandpass)` [L29-L92] — *Extract a normalized 16 kHz mono WAV using the local FFmpeg binary.*
  - `configure_optimal_pytorch_threads()` [L95-L109] — *Clamp torch's intra-op/inter-op thread pools to match the*
  - `_normalize_expected_speakers(value)` [L112-L121] — *Map a CLI/UI expected-speakers hint to one of 'auto', '1', '2', '3+'.*
  - `_normalize_speaker_labels(segments)` [L124-L137] — *Relabel raw diarize-package speaker ids to 'Speaker 1', 'Speaker 2',*
  - `_sensitivity_distance_threshold()` [L140-L146] — *Cosine-distance clustering threshold derived from PRS_DIARIZATION_SENSITIVITY.*
  - `fast_cluster_ahc(embeddings, k, distance_threshold)` [L149-L205] — *Agglomerative Hierarchical Clustering with cosine metric and average linkage (O(N^2)).*
  - `apply_clustering_patches()` [L208-L241] — *Globally monkey-patch SpectralClustering and diarize.clustering to use O(N^2) AHC.*
  - `run_vad_two_pass(audio_path, threshold, min_speech_duration_ms, min_silence_duration_ms, speech_pad_ms, bridge_pause_threshold_sec)` [L244-L317] — *Silero VAD with Pass 1 Pause Bridging (< 100ms).*
  - `assign_short_segments_to_centroids(short_segments, audio_path, centroids, label_values, raw_segments, min_confidence, model)` [L320-L429] — *Extract acoustic embeddings for short segments (< 0.8s) with symmetric audio context padding,*
  - `_calculate_embedding_for_interval(start, end, subsegments, embeddings)` [L432-L457] — *Compute unit-normalized 256-dimensional embedding vector for an interval [start, end].*

### `worker_diarization_clustering.py` (839 lines)
*worker_diarization_clustering.py - Speaker Clustering, Centroid Matching & Math Helpers.*
- **Functions**:
  - `_normalize_expected_speakers(value)` [L24-L33] — *Map a CLI/UI expected-speakers hint to one of 'auto', '1', '2', '3+'.*
  - `_normalize_speaker_labels(segments)` [L36-L49] — *Relabel raw diarize-package speaker ids to 'Speaker 1', 'Speaker 2',*
  - `_sensitivity_distance_threshold(sensitivity)` [L52-L60] — *Cosine-distance clustering threshold derived from PRS_DIARIZATION_SENSITIVITY.*
  - `_sensitivity_centroid_merge_threshold(sensitivity)` [L63-L68] — *Post-clustering centroid cosine-distance threshold calibrated for WeSpeaker embeddings.*
  - `consolidate_speaker_clusters(embeddings, labels, min_fraction, max_min_cluster, centroid_merge_dist)` [L71-L127] — *Absorb noisy micro-clusters into nearest major speakers and merge redundant centroids.*
  - `merge_adjacent_diarization_segments(segments, max_gap)` [L130-L151] — *Merge consecutive diarization segments from the same speaker separated by < max_gap seconds.*
  - `smooth_short_speaker_islands(segments, unconditional_threshold, gated_max_duration, max_foreign_margin, min_surround_sim, max_gap)` [L154-L314] — *Smooth brief A -> B -> A mid-turn speaker islands in place.*
  - `cluster_embeddings_story_scoped(subsegments, embeddings, story_ranges, *, distance_threshold, sensitivity, cluster_kwargs, cross_story_link_threshold)` [L317-L430] — *Cluster speaker embeddings independently per story range to prevent cross-story bleed.*
  - `prepare_transcript_speech_segments(valid_segments, vad_segments, speech_segment_cls, min_primary_duration, min_vad_span, vad_bridge_gap, min_total_vad_coverage)` [L433-L518] — *Split transcript segments into primary (>= min_primary_duration) and short segments,*
  - `cluster_speakers_ahc(embeddings, min_speakers, max_speakers, num_speakers, distance_threshold, sensitivity)` [L521-L553] — *Cluster speaker embeddings with O(N^2) cosine AHC, honoring sensitivity and speaker bounds.*
  - `fast_cluster_ahc(embeddings, k, distance_threshold)` [L556-L646] — *Agglomerative Hierarchical Clustering with cosine metric and average linkage (O(N^2)).*
  - `apply_clustering_patches()` [L649-L686] — *Globally monkey-patch SpectralClustering and diarize.clustering to use O(N^2) AHC.*
  - `assign_short_segments_to_centroids(short_segments, audio_path, centroids, label_values, raw_segments, min_confidence, get_wespeaker_model_fn, safe_tensor_fn)` [L689-L811] — *Extract acoustic embeddings for short segments (< 0.8s) with symmetric context padding,*
  - `_calculate_embedding_for_interval(start, end, subsegments, embeddings)` [L814-L839] — *Compute unit-normalized 256-dimensional embedding vector for an interval [start, end].*

### `worker_diarization_engine.py` (1008 lines)
*worker_diarization_engine.py - Speaker Diarization, Neural VAD & Embedding Pipeline.*
- **Functions**:
  - `set_emit_callback(fn)` [L56-L59] — *Set custom IPC emitter function.*
  - `_emit(message_type, **payload)` [L65-L74]
  - `_safe_tensor_from_numpy(arr)` [L77-L92] — *Safely convert a numpy float32 array into a PyTorch tensor.*
  - `normalize_audio_for_diarization(source_path, apply_bandpass)` [L95-L158] — *Extract a normalized 16 kHz mono WAV using the local FFmpeg binary.*
  - `configure_optimal_pytorch_threads()` [L161-L174] — *Clamp torch's intra-op/inter-op thread pools to match the*
  - `_diarize_solo_fast_path(audio_file, transcript_file)` [L177-L251] — *Solo fast-path: a single expected speaker means there is nothing to*
  - `_get_wespeaker_model()` [L259-L267] — *Retrieve or initialize the cached WeSpeaker ONNX model instance.*
  - `extract_embeddings_batched(audio_path, speech_segments, batch_size, min_segment_duration, embedding_window, embedding_step, progress_callback)` [L270-L414] — *Extract 256-dim speaker embeddings using WeSpeaker ResNet34-LM (ONNX)*
  - `run_vad_two_pass(audio_path, threshold, min_speech_duration_ms, min_silence_duration_ms, speech_pad_ms, bridge_pause_threshold_sec)` [L417-L487] — *Silero VAD with Pass 1 Pause Bridging (< 100ms).*
  - `run_transcript_guided_diarization(normalized_wav, transcript_file, expected_speakers, sensitivity, progress_callback)` [L490-L661] — *Execute transcript-guided speaker diarization directly from sentence boundaries.*
  - `diarize(audio_file, expected_speakers, transcript_file, sensitivity)` [L664-L1008] — *Execute complete speaker diarization pipeline on an audio media file.*

### `worker_ipc.py` (216 lines)
*worker_ipc.py - Subprocess IPC protocol, environment setup, and DLL initialization.*
- **Functions**:
  - `emit(message_type, **payload)` [L24-L28] — *Serialize and send structured JSON message to parent process over stdout.*
  - `emit_hello()` [L31-L33] — *Emit startup handshake message identifying protocol version and worker capabilities.*
  - `_patch_av_open()` [L36-L54] — *Monkey-patch PyAV's av.open to strip 'metadata_errors' if passed.*
  - `_clamp_diarization_thread_env()` [L57-L82] — *Cap OMP/ONNX Runtime/BLAS thread pools before onnxruntime, torch, or the*
  - `_setup_windows_dll_directories()` [L85-L195] — *Register native DLL directories (PyTorch, CTranslate2, ONNX Runtime, etc.)*
  - `_safe_tensor_from_numpy(arr)` [L198-L216] — *Safely convert a numpy float32 array into a PyTorch tensor.*

### `worker_story_engine.py` (396 lines)
*worker_story_engine.py - Acoustic & Lexical Story Boundary Detection Engine.*
- **Functions**:
  - `is_real_speech(text)` [L41-L48] — *Return True if text represents actual spoken words rather than music/sound tokens.*
  - `detect_story_boundaries(audio_file, silence_threshold, lead_in_padding, audio_duration, transcript_segments, whisper_model, detection_mode, min_story_duration, is_cancelled_fn, progress_callback)` [L51-L396] — *Execute acoustic and lexical story boundary detection on an audio file.*

