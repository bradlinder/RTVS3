# Changelog

## v3.11.12
- **Default Translation Model Switched to `OPUS-MT` (`standard`) (`RadioTVSegmenter.py`, `translation.py`, `preferences_tabs_core.py`, `preferences_reset.py`, `preferences_reset_dialog.py`, `model_cleanup_dialog.py`, `plugins/translation/runtime_entry.py`, `plugins/translation/manifest.json`)**:
  - Updated the default/recommended translation model variant from `tiny` to `standard` (`Helsinki-NLP/opus-mt-en-es` / `es-en`) for higher broadcast/podcast translation accuracy while preserving `OPUS-MT-tiny (Fast / Lightweight)` in Preferences and Manage Models (and respecting any user's already-saved preference).

## v3.11.11
- **Fix Manage Models Controls Staying Disabled After Translation Model Download (`translation.py`, `model_management.py`)**:
  - Cleared `self.translation_process`, `self.translation_thread`, and `self.translation_worker` **before** invoking `proc._rtvs_callback(...)` in `_launch_translation_process()`'s `finished` handler so `ModelCleanupDialog.refresh_models()` immediately sees `busy == False` and re-enables all model action buttons and `Remove` checkboxes after an OPUS-MT download finishes.
  - Added fallback callback notification when `_launch_translation_process()` fails to start after async environment setup, immediate busy-state refresh on translation model install start/failure, and proper `stop_translation_worker()` cleanup when cancelling a translation model download in `cancel_model_installation()`.

## v3.11.10
- **Fix WeSpeaker ResNet34 Diarization Model Install & Manage Models Detection (`model_install_workers.py`)**:
  - Replaced the broken HuggingFace download + silent `except Exception: pass` in `DiarizationModelInstallWorker.run()` with the real WeSpeaker ResNet34 ONNX download (`wespeakerruntime.hub.Hub.get_model_by_lang("en")` with streaming atomic fallback to `~/.wespeaker/en/model.onnx`) and post-download `is_diarization_model_available()` verification so **Manage Models** never reports *"Model Ready"* when the `.onnx` file is missing.
  - Updated `get_diarization_model_dir()` to prefer `~/.wespeaker` when present so **Manage Models** accurately displays the installed status, path, and disk size on macOS, Windows, and Linux.

## v3.11.9
- **Stable Maintenance Backports & ID3/MP3 Export Enhancements (`export/timeline.py`, `export/audio.py`, `ui_window_helpers.py`, `transcript_editor.py`, `comment_widgets.py`, `id3_tags.py`, `id3_editor.py`, `export/dialog.py`, `export_story_pipeline.py`, `ui_menus.py`)**:
  - **REAPER `.rpp` Non-WAV/MP3 Source Decoding (`export/timeline.py`)**: Mapped `.m4a`, `.mp4`, `.aac`, `.m4v`, `.mov`, `.mkv`, `.webm`, `.avi`, and `.wma` to `<SOURCE VIDEO`, `.opus` to `<SOURCE OPUS`, and `.ogg`/`.oga` to `<SOURCE VORBIS` so REAPER decodes non-WAV/MP3 exports cleanly.
  - **Audio Export Container-Mismatch Guard (`export/audio.py`)**: Guarded the FFmpeg `-c copy` fast path in `export_audio_track()` so stream-copy only runs when the output container matches the source and not exporting video to an audio-only extension.
  - **High-Contrast Adaptive Transcript I-Beam Cursor (`ui_window_helpers.py`, `transcript_editor.py`)**: Added `get_adaptive_ibeam_cursor()` so the transcript I-beam cursor renders with a bright off-white (Dark Mode) or vivid yellow (High Contrast) core and dark outline while preserving the native I-beam in Light Mode.
  - **Comments Sidebar Transient Card Overlap Fix (`comment_widgets.py`)**: Called `w.hide()` and `w.setParent(None)` immediately before `w.deleteLater()` in `CommentsPanel.set_comments()`.
  - **Project-Level ID3 Tag Editor, MP3 Export Transcode, Show Presets & MP3 Chapters (`id3_tags.py`, `id3_editor.py`, `export/dialog.py`, `export_story_pipeline.py`, `ui_menus.py`)**: Enabled project-level ID3v2 tag editing and persistence for non-MP3 sources, added `Original` / `MP3 (.mp3)` export format selection with automatic ID3 embedding on full-episode MP3 exports, added reusable `id3_presets.json` show presets, and added optional **Embed MP3 Chapters** (`CHAP`/`CTOC`) markers on full-episode MP3 exports.

## v3.11.8
- **Clear Transcript Search on Media & Project Load (`media_batch.py`, `project_lifecycle.py`)**:
  - Cleared `transcript_search_input` (along with its match badge and search highlights) inside `load_media_file()` and `load_project_file(..., preserve_media=True)` so previous search terms never persist when loading new media or starting a new project.

## v3.11.7
- **Concurrent AI Job Warning & Find Button Styling (`ai_job_guard.py`, `transcription_processing.py`, `diarization_processing.py`, `processing.py`, `ui_layout.py`, `theme_qss.py`)**:
  - **Cross-Window Concurrent AI Job Guard (`ai_job_guard.py`)**: Added PID-based active AI job tracking and a non-blocking confirmation warning when starting Transcription, Speaker Detection, or Multi-Stage Processing while another RTVS window is already running an AI job.
  - **Find Prev / Next Arrow Visibility (`ui_layout.py`, `theme_qss.py`)**: Switched Find Prev / Find Next buttons to `▲` / `▼` and overrode the `14px` horizontal QSS padding on `#find_prev_btn` / `#find_next_btn` so the arrows render crisply inside the `28px` buttons.

## v3.11.6
- **Blank Workspace on `File → New Window` (`RadioTVSegmenter.py`)**:
  - Skipped `restore_last_opened()` on startup when `--new-window` is passed so opening a second window starts with a clean, blank project instead of reopening the active project from the first window.

## v3.11.5
- **File → New Window (`ui_menus.py`, `project_lifecycle.py`, `RadioTVSegmenter.py`)**:
  - Added **File → New Window** (`Ctrl+Shift+N`) to launch a new independent application window in a separate process via `QProcess.startDetached(...)` with `--new-window`, bypassing single-instance handoff when explicitly requested.

## v3.11.4
- **Voice Profile Workflow & Modeless Manager Improvements (`voice_profile_ops_mixin.py`, `story_crud_mixin.py`, `processing.py`, `speaker_profiles_dialog.py`, `transcript_context_menu_mixin.py`)**:
  - **Modeless Voice Profiles Manager**: Switched `ManageVoiceProfilesDialog` to a non-blocking floating dialog registered in `_close_floating_dialogs()`, allowing audio playback and transcript inspection while managing profiles.
  - **Auto-Match Option in `Process Audio...`**: Added an `Auto-match saved voice profiles` checkbox directly under `Detect Speakers` in the Multi-Stage Processing dialog whenever saved profiles exist.
  - **2-Tier Match Review & Profile Strengthening**: Upgraded `_on_match_project()` to show both Confident (≥75%, pre-checked) and Possible (55%–74%) matches, added a manual speaker-group assignment dropdown for any detected speaker, and added an option to blend matched audio embeddings into the saved voice profile.
  - **Transcript Right-Click Profile Assignment**: Added an `Assign Saved Voice Profile` submenu (with live similarity percentages) when right-clicking a speaker label in the transcript, with optional profile sample blending.

## v3.11.3
- **Main Toolbar & Transcript Control Bar Polish (`ui_layout.py`, `processing.py`, `comment_widgets.py`)**:
  - **Quick `Process Audio...` Button**: Added a `Process Audio...` button next to `Save Project` in the top controls bar that opens the Multi-Stage Processing check-box dialog (`Ctrl+R`) and automatically enables/disables with media state.
  - **Compact Find Navigation (`‹` / `›`)**: Consolidated `Find Prev` and `Find Next` into compact chevron buttons in the transcript search bar to reduce horizontal crowding on narrower windows.
  - **Live Comments Count Badge**: Updated the `Comments` toggle button to display a live count badge (`Comments (N)` / `Comentarios (N)`) whenever comments exist and reset cleanly when comments are cleared.

## v3.11.2
- **Project Close Cleanup & Diagnostic Test Fix (`project_lifecycle.py`, `media_batch.py`, `transcription_processing.py`, `diagnostics/editor_guides_and_daw_tests.py`)**:
  - **Comments & Project State Cleanup on Close (`project_lifecycle.py`, `media_batch.py`, `transcription_processing.py`)**: Cleared `comments_panel` when closing a project, importing a new audio file, or starting transcription so comments from a previous project do not linger; also reset `translations`, `translation_display_mode`, `transcript_search_input`, timeline transcript selection range, `processing_status`, diarization caches, and pipeline flags in `close_project()`.
  - **User Guide Build Test Assertion (`diagnostics/editor_guides_and_daw_tests.py`)**: Updated the `build_installer.py` `docs` copytree assertion to match `dirs_exist_ok=True, ignore=docs_ignore`.

## v3.11.1
- **Streamlined GitHub README, Hero Screenshot & User Guide Cleanup (`README.md`, `docs/images/hero_screenshot.jpg`, `docs/guides/*.md`, `embedded_guides.py`, `diagnostics/youtube_import_cache_tests.py`)**:
  - **Installer-First GitHub `README.md` & Hero Screenshot**: Simplified `README.md` into a concise ~85-line overview featuring `docs/images/hero_screenshot.jpg`, a prominent GitHub Releases download link, a collapsible developer source-install block, scannable feature/workflow highlights, and direct links to `docs/guides/`, `LICENSE`, and `NOTICES.txt`.
  - **Plain-Language User Guides & Embedded Help Sync (`docs/guides/*.md`, `embedded_guides.py`)**: Removed Mermaid flowcharts (which rendered as raw text in Qt's `QTextBrowser` Help viewer), "Architectural Overview" headings, raw Gutenberg HTML snippets, outdated macOS `AVPlayer` engineering history, and internal API/clipboard jargon across all 6 user guides; updated `getting_started_and_workflow.md` for the Parakeet ONNX default and live selection duration readouts; and resynchronized `embedded_guides.py`.
  - **Documentation Parity Guard (`diagnostics/youtube_import_cache_tests.py`)**: Updated Test #78 to verify remote-episode shortcut and cache documentation inside the built-in user guides alongside guide and notice links in the streamlined `README.md`.
  - **Retired Local-AI Dev Files (`docs/README.md`, `README.md`, `AGENTS.md`)**: Deleted obsolete `docs/VERSION_CONTROL_GUIDE.md` and orphaned `scripts/setup_local_ai.pyi` and cleaned up all references to them.

## v3.11.0
- **Stable Release v3.11.0 — Consolidated Highlights & Release Packaging (`build_installer.py`, `plugins/wordpress/manifest.json`, `plugins/youtube/manifest.json`)**:
  - **Remote Episode Import & Managed Media Cache**: Import back-catalog episodes directly from YouTube (`File > Open Remote Episode > From YouTube Video...`, `Ctrl+Alt+Y`, via auto-managed SHA-256-verified `yt-dlp`) or existing WordPress posts into an LRU-managed cache with path-jail safety and active-file protection.
  - **Transcript & Timeline Selection Ergonomics**: Added live duration + start/end readouts (`Transcript selection: <duration> [<start> – <end>]`, including merged non-overlapping multi-selection totals) to the bottom status bar and timeline hover tooltips over transcript selections; added configurable video **Thumbnail Density** presets and zoomed thumbnail scaling cache.
  - **Speech, Diarization & Editorial Workflow Polish**: Defaulted English transcription to fast **NVIDIA Parakeet ONNX (`parakeet-onnx`)** with automatic non-English fallback to Whisper; added offline spellcheck with Glossary allowlisting, media-only **Batch Processing**, standalone **Detect Segments...** one-time overrides, and asynchronous **Tools > Clear Temporary Cache...** with fast `os.scandir()` scanning and cancellation.
  - **Phase 1 Performance, Reliability & Security Hardening**: Eliminated `QAction.triggered(bool)` / `clicked(bool)` signal traps, dual-pipe `stdout`/`stderr` subprocess deadlocks, stale worker races, `QThread` teardown freezes, and null-`QPixmap` / offscreen diagnostic flashes; added TarSlip archive guards, atomic file writes, cached-installer SHA-256 verification, and permanent `scripts/dev_check.py` static verification gates.
  - **Release Packaging & Licensing Sync**: Excluded internal `docs/audit/` developer reports from packaged installers (`build_installer.py`), promoted `wordpress` and `youtube` plugins and `.rtvs-addon` archives to `3.11.0` stable, bundled `LICENSE` alongside `NOTICES.txt` in the Windows installer, and synchronized `NOTICES.txt` (including NVIDIA Parakeet CC-BY-4.0 attribution and `yt-dlp`) and `README.md`.
