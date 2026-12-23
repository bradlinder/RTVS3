# Radio & TV Story Segmenter — Completed Roadmap Milestones Archive

This document preserves completed milestones archived out of `roadmap.txt` under the N-1 sliding-window and file-budget hygiene policy. Full release-by-release histories also live in `CHANGELOG.md` and `CHANGELOG_ARCHIVE.md`.

---

## Milestone 3.1 — WordPress Async UI & Upload Refactor (`v3.12.67-beta`)

- **Status:** `[x] COMPLETED in v3.12.67-beta`
- **Files:** `plugins/wordpress/wp_tab_widget.py`, `plugins/wordpress/wp_publish_dialog.py`, `plugins/wordpress/client.py`, `plugins/wordpress/export_destination.py`, `plugins/wordpress/wp_workers.py`
- **Summary:**
  - Routed video frame-grab controls and publish dialog frame capture through `WPVideoFrameCaptureWorker`.
  - Moved `_discover_canonical_base()` out of `WordPressClient.__init__()`.
  - Offloaded `_test_connection()` and `execute_export()` (MP3 encode + multipart upload) onto cancellable `QThread` workers with offscreen latency/cancel tests.

*(Note: Milestone 3.2's first two deliverables — incremental `WaveformWorker` `progress_chunk` updates, zero-copy memory-mapped WAV slicing in `transcribe_parakeet_onnx()`, and two-stage centroid pre-clustering in `fast_cluster_ahc()` — were completed in `v3.12.73-beta`. Only the optional remaining 3.2 tail stays active in `roadmap.txt`.)*

---

## Milestone 4 — Story Builder Transcript Parity, Rich Copy/Paste, Source Indicators & Independent Windows (`v3.12.90-beta` – `v3.12.92-beta`)

- **Status:** `[x] COMPLETED in v3.12.92-beta`
- **Purpose:** Align Story Builder's full-transcript paragraph breaks and Word/Google Docs copy/paste formatting with Standard View, add Preferences-driven clipboard controls and a `Show Source File Names` Display toggle, and break spawned Story Builder windows out of the parent's Windows Job Object so they stay open when the parent Standard window closes.
- **Files:** `assembly/clipboard.py`, `assembly/cut_pause_ops.py`, `assembly/script_editor.py`, `assembly/canvas_widget.py`, `assembly/preferences.py`, `assembly/model.py`, `preferences_tab_story_builder.py`, `preferences_dialog.py`, `preferences_reset.py`, `project_lifecycle.py`, `process_lifecycle.py`, `transcript_story.py`, `transcript_editor.py`
- **Completed Deliverables:**
  - **4.1 Carry Standard View Manual Paragraph Breaks & Speaker Turn Rules (`v3.12.90-beta`):**
    - Forwarded segment `manual_paragraph_break` flags into Story Builder clips/words during *Edit Full Transcript in Story Builder* and preserved them through `AssemblyClip` serialization and trim reconciliation.
    - Matched Standard View's speaker attribution (`get_effective_speaker_name` / empty-speaker inheritance across unassigned segments) and added `text.split()` fallback for segments lacking word-level timestamps.
    - Preserved unbroken speaker turns across unassigned segments so `[Non-Speech Audio]` gaps only appear between distinct speaker turns or intro/outro.
  - **4.2 Live Project Thresholds, Language & Contiguous-Turn Lookahead (`v3.12.90-beta`):**
    - Persisted and forwarded live/project `min_words_per_paragraph`, `silence_threshold`, and `transcript_language` into `compute_auto_paragraph_break_indices()` with language-aware `is_sentence_end()`.
    - Computed orphan-sentence remaining-word lookahead (`< 25` words) across contiguous same-speaker inline-continuation clips and evaluated paragraph breaks cleanly at clip seams (`i == 0`).
  - **4.3 Rich HTML Copy/Paste Parity with Standard Mode (`v3.12.92-beta`):**
    - Emitted dark-mode-cleaned `text/html` alongside `text/plain` and `application/x-rtvs-clip+json` in `createMimeDataFromSelection()` via `format_clips_for_clipboard()`, matching Standard Mode's speaker label weight/color/visibility, muted timestamp styling, and bold/italic/underline/highlight/strikethrough formatting for Word and Google Docs.
  - **4.4 Clipboard Preferences & Multi-Source File Indicators (`v3.12.90-beta` – `v3.12.92-beta`):**
    - Added Story Builder preferences for: (a) **Copied deleted (soft-cut) text**, (b) **Copied timestamp basis**, and (c) **Source file indicators default**, plus reset/dialog/EN+ES i18n wiring.
    - Added **Show Source File Names** session toggle inside Story Builder's `Display` menu, auto-enabled on multi-source stories under `Auto`, painted with middle-elision and theme-aware contrast in transcript headers, and reflected in copied/pasted text.
  - **4.5 Independent Story Builder Window Lifecycle (`v3.12.92-beta`):**
    - Added `spawn_independent_process()` using Windows `CREATE_BREAKAWAY_FROM_JOB` (with `WinError 5` fallback) in `open_new_window()` so closing the parent Standard window no longer terminates open Story Builder or secondary windows; live-verified on Windows.

---

## Milestone 5 — Story Builder NLE/DAW Editing Ergonomics, Shortcuts & Auto-Crossfades (`v3.12.93-beta` – `v3.12.102-beta`)

- **Status:** `[x] COMPLETED in v3.12.102-beta`
- **Purpose:** Make Story Builder feel consistent with Standard View and familiar DAW/NLE workflows — separating text correction from audio cutting, clarifying paragraph breaks vs. clip splits, adding true `Ctrl+X` cut/reorder, consistent `Delete`/`Shift+Delete` and Mute Clip, mirrored text/waveform selection, DAW timeline navigation (`Prev/Next Cut`, `Loop Selection`, `Home`/`End`, `Ctrl+0`), and default-on automatic short crossfades (configurable in Preferences). Per-clip gain trim was intentionally excluded.
- **Files:** `assembly/script_editor.py`, `assembly/canvas_widget.py`, `assembly/model.py`, `assembly/trim_engine.py`, `assembly/streaming_player.py`, `assembly/audio_polish.py`, `assembly/preferences.py`, `preferences_tab_story_builder.py`, `shortcuts/schema.py`, `timeline_widgets.py`, `timeline_painter.py`, `docs/guides/`, `embedded_guides.py`
- **Completed Deliverables:**
  - **5.1 Separate "Correct Word(s)" Text Fix & Manual Paragraph Break vs. Audio Split (`v3.12.96-beta`):**
    - Added dedicated **Correct Word(s)...** action (`Alt+W` + context menu, `correct_clip_word_span()`) updating displayed transcript text without splitting or disturbing audio timing.
    - Separated **Manual Paragraph Break** (`Enter` / `Shift+Enter`, preserving `manual_paragraph_break` without splitting the clip) from explicit **Split Audio Clip / Insert Narration Break** (`Ctrl+Enter` / `sb_split_audio_narration`).
  - **5.2 True Cut Clip (`Ctrl+X`), Reorder Shortcuts & Timeline Drag-to-Reorder (`v3.12.101-beta` – `v3.12.102-beta`):**
    - Wired `Ctrl+X` (`sb_cut_clip`) and context-menu **Cut / Cut Clip** across script editor and timeline to copy the full dual-format clip payload (`text/plain` + light-mode `text/html` + `application/x-rtvs-clip+json`) and cleanly soft-cut audio or remove narration/silence with unified single-step Undo/Redo.
    - Added pure headless `move_clip_in_sequence()` (skipping hidden soft-cuts and clearing `inline_continuation`) plus editable **Move Clip Earlier / Later** shortcuts (`Alt+Up` / `Alt+Down`, `sb_move_clip_earlier` / `sb_move_clip_later`) and context-menu actions across script editor and timeline.
    - Added direct **timeline clip drag-to-reorder** (`reorder_clip_to_slot()`, header-strip and `Alt+drag` interaction, vertical blue insertion indicator, `Esc` cancel, edge-trim priority, and live interactive PySide6 hitbox tests).
  - **5.3 Consistent Ripple Delete vs. Replace-with-Silence & Non-Destructive Mute Clip (`v3.12.93-beta`):**
    - Standardized **Delete** (ripple / soft-cut) and **Shift+Delete** (`Ctrl+Shift+Delete` globally, replace with silence) across both the script editor and timeline, with editable shortcuts.
    - Added non-destructive **Mute Clip** (`is_muted` on `AssemblyClip`, context menu + `Alt+M` / `M` shortcut) that silences the clip during preview and export while preserving its timeline slot with dimmed `[Muted]` styling.
  - **5.4 Live Text-to-Waveform Selection Mirroring (`v3.12.94-beta`):**
    - Mirrored selected word ranges in `StoryScriptDocumentEdit` as a shaded range on the waveform timeline (`selected_timeline_range()`), and mirrored waveform drag selections as theme-aware non-mutating `ExtraSelection` word highlights (`set_waveform_mirrored_range()`) with re-entrancy guards.
  - **5.5 DAW Timeline Navigation & Playback Shortcuts (`v3.12.93-beta`):**
    - Added editable shortcuts for **Jump to Previous / Next Edit Point** (`Alt+Left` / `Alt+Right`), **Toggle Loop Playback** (`Ctrl+L`), **Jump to Story Start / End** (`Ctrl+Home` / `Ctrl+End` + timeline `Home` / `End`), and **Zoom Timeline to Fit Story** (`Ctrl+Shift+0` + timeline `0`).
  - **5.6 Automatic Short Crossfades at Cuts — Enabled by Default (`v3.12.93-beta`):**
    - Upgraded boundary micro-fades to smooth equal-power curves (`sin`/`cos`) and added an **Apply automatic short crossfades at cuts** toggle (enabled by default at 15 ms) in *Preferences → Story Builder* with EN/ES localization and Reset support.
  - **5.7 Editable Shortcut Registry & Bilingual EN/ES User Guides Sync (`v3.12.102-beta`):**
    - Registered all Milestone 5 Story Builder actions in `shortcuts/schema.py` and `apply_shortcuts()` so every action is discoverable and customizable in **Customize Keyboard Shortcuts**.
    - Updated English and Spanish User Guides (`docs/guides/story_builder_workflow.md`, `docs/guides/es/story_builder_workflow.md`, `docs/guides/getting_started_and_workflow.md`, `docs/guides/es/getting_started_and_workflow.md`) and synced `embedded_guides.py` via `scripts/sync_embedded_guides.py`.

---

## Milestone 6 — REAPER Processed Audio Round-Trip & Non-Destructive Audio Replacement (`v3.12.107-beta` – `v3.12.108-beta`)

- **Status:** `[x] COMPLETED in v3.12.108-beta`
- **Purpose:** Enable a seamless "Send to REAPER -> apply EQ/compression/noise reduction -> return processed audio to RTVS" workflow without losing transcripts, speaker labels, comments, stories, or video streams. Defaults to lossless WAV (or optional FLAC) for the intermediate REAPER render so final MP3 encoding occurs once during RTVS/WordPress export.
- **Files:** `audio_replacement.py`, `reaper_launcher.py`, `reaper_bridge.py`, `reaper_kb_sync.py`, `export/rpp_writer.py`, `export/timeline.py`, `scripts/reaper/rtvs_reaper_return_audio.lua`, `scripts/reaper/rtvs_reaper_dock.lua`, `project_lifecycle.py`, `RadioTVSegmenter.py`, `ui_menus.py`, `processing.py`, `ui_i18n.py`
- **Completed Deliverables:**
  - **6.1 Non-Destructive Replace Audio File (Keep Transcript & Stories) & Revert to Original Audio (`v3.12.107-beta`):**
    - Swapped `audio_file` to a processed audio render while preserving transcript words, speakers, comments, stories, and metadata; persisted optional `original_audio_file` in `.rtvs` (defaulting cleanly to `None` when absent in existing projects) for one-click revert and undo safety.
    - Released active `QMediaPlayer` handles cleanly before swapping and regenerated waveform peak caches asynchronously.
    - Video-source protection: preserved the video stream by remuxing via FFmpeg `-c:v copy` into a new sibling video file (upgraded to cancellable `VideoAudioRemuxWorker` with `-map 0:V:0` in `v3.12.109-beta`), keeping preview, thumbnails, frame grabs, and WordPress/YouTube exports working through a single `audio_file`.
  - **6.2 Pre-Configured `.rpp` Render Target & Extension-Agnostic Auto-Detect (`v3.12.108-beta`):**
    - Pre-populated REAPER's `<RENDER_CFG` / `RENDER_FILE` / `RENDER_PATTERN` / `RENDER_BOUNDSFLAG` inside companion `.rpp` files (defaulting to lossless 24-bit WAV in `<project>/Media/<stem>_reaper_processed` across exact `0:00` → original duration bounds).
    - Watched for `<stem>_reaper_processed.*` (`.wav`, `.flac`, `.mp3`, `.m4a`, `.aiff`, `.ogg`, `.opus`) and IPC handoff payloads (`reaper_processed_audio.json`) on non-blocking window activation (`QTimer.singleShot(150)`), short-circuiting immediately when no project/media is active and remembering seen/dismissed `(path, mtime_ns)` pairs.
  - **6.3 Optional One-Click REAPER Action, Dock Button & Safe Shortcut Registration (`v3.12.108-beta`):**
    - Added a **Render & Return Audio to RTVS** button to the `RTVS3` Dock panel and a zero-extension bundled ReaScript (`rtvs_reaper_return_audio.lua`) for REAPER's Actions list without modifying `reaper-menu.ini`.
    - Added safe `reaper-kb.ini` registration and non-overwriting `Alt+Shift+<Letter>` default shortcuts (`Alt+Shift+R/T/V/P/U/L`) with `.rtvs3.bak` backup and running-REAPER detection.
  - **6.4 Timing Alignment, Identity & File-Lock Safeguards (`v3.12.108-beta`):**
    - Validated rendered file readability/duration via FFprobe: applied seamlessly within ~0.15s tolerance, warned on small reverb/limiter tails (~0.15–2.0s), and blocked auto-swap with a drift warning if duration/start shifted by >2.0s.
    - Matched project/source identity and timestamp in IPC handoff JSON so stale or cross-project renders are never misapplied; scoped automatic 1-to-1 replacement to Standard View.

---

## Milestone 7 — Streamlined REAPER Round-Trip UX & Single-Folder Workflow (`v3.13.7-beta` – `v3.13.29-beta`)

- **Status:** `[x] COMPLETED in v3.13.14-beta` *(follow-on polish & guides completed through `v3.13.29-beta`)*
- **Purpose:** Collapse the multi-hop Standard View → Story Builder → REAPER → Story Builder → Standard View round-trip into an intuitive 3-step linear workflow (*Transcribe & Rough Cut → 1-Click Send to REAPER / `Alt+Shift+R` → Publish*) with lossless 24-bit FLAC default rendering, single-folder project organization, and automatic REAPER Regions & Point Markers import.
- **Files:** `scripts/reaper/rtvs_reaper_return_audio.lua`, `reaper_bundle_paths.py`, `reaper_return_mapper.py`, `reaper_return_dialog.py`, `reaper_send_dialog.py`, `reaper_kb_sync.py`, `window_ipc.py`, `project_lifecycle.py`, `assembly/canvas_widget.py`, `assembly/standard_flatten.py`, `audio_replacement.py`, `wav_space_reclaimer.py`, `wav_space_reclaimer_dialog.py`, `ui_menus.py`, `ui_i18n.py`, `docs/guides/reaper_and_daw_integration.md`, `docs/guides/es/reaper_and_daw_integration.md`, `embedded_guides.py`
- **Completed Deliverables:**
  - **7.1 Direct `Alt+Shift+R` Handoff to Standard View & Auto-Raise (`v3.13.7-beta`):** Enabled either open RTVS window (Standard View or Story Builder) to catch `Alt+Shift+R` processed renders via lightweight IPC mtime watching and atomic single-window claiming, raise RTVS automatically, and present the unified EN/ES **"Returned from REAPER"** confirmation defaulting to **Open Master in Standard View (Ready to Publish)**.
  - **7.2 Single-Folder Zero-Prompt Handoff & Unified "Send to REAPER" (`v3.13.8-beta`, `v3.13.16-beta`):** Kept `<Project>.rtvs-story`, `REAPER/<Project>.rpp`, `Media/<Project>_reaper_processed.flac`, and `<Project>_Final.rtvs` organized inside one project bundle folder without Save-As friction, unified toolbar/menu actions under **Send to REAPER** (zero-prompt when prompting is disabled) + **Send to REAPER with Options...**, and fixed `REAPER/` subfolder sibling `Media/` paths in Python and Lua.
  - **7.3 Unified `Alt+Shift+R` Default Workflow & Explicit Action Labels (`v3.13.8-beta`, `v3.13.17-beta`):** Streamlined `Tools > REAPER Sync` and Story Builder's `DAW / NLE` menu around `Alt+Shift+R`, tucked standalone Push/Pull editorial sync into **Advanced REAPER Sync**, and clarified Action List labels (`Render Processed Audio & Return to RTVS` vs. `Return Clip Edits Only to Story Builder (No Audio Render)`).
  - **7.4 Direct-to-Story-Builder Entry (`v3.13.13-beta`, `v3.13.15-beta`):** Added **File → Open → Media in Story Builder...** and **Start Rough Cut in Story Builder when done** in Run Processing with live waveform/progress view switching during transcription.
  - **7.5 Intermediate WAV Cleanup, Lossless 24-bit FLAC Default & Revert Prompt (`v3.13.14-beta`, `v3.13.18-beta`):** Switched default REAPER render target to lossless 24-bit FLAC (~50% smaller, with 24-bit WAV selectable in Preferences), added **Tools → Media & Cache Maintenance → Reclaim Project WAV Space...**, and added an optional unused-file cleanup prompt on **Revert to Original Audio**.
  - **7.6 Return REAPER Regions & Point Markers (`v3.13.7-beta`, `v3.13.16-beta`, `v3.13.18-beta`):** Upgraded `rtvs_reaper_return_audio.lua` (`schema_version: 2`) to export REAPER Regions (imported as Standard View stories without disturbing unchanged stories) and named Point Markers (`M`, anchored to the nearest word as undoable Editorial Comments and auto-opening the Comments Sidebar).
  - **7.7 Follow-On Polish (`v3.13.20-beta` – `v3.13.29-beta`):** Updated EN/ES REAPER and Story Builder guides with 4 live PySide6 screenshots, added automatic startup Lua script refresh, automatic `Alt+Shift+B` pull, Story Builder Section Dividers, and automatic ID3 cover-art optimization (`id3_artwork.py`).

---

## Milestone 8 — Dialog Auto-Fit Safeguard & Multi-Dialog Layout Audit Sweep (`v3.13.5-beta` – `v3.13.12-beta`)

- **Status:** `[x] COMPLETED in v3.13.12-beta` *(self-updating audit guards added in `v3.13.20-beta` – `v3.13.21-beta`)*
- **Purpose:** Guarantee that no dialog opens with controls clipped or overflowing past its default starting window dimensions across English and Spanish and both 100% and 150% display scaling.
- **Files:** `ui_window_helpers.py`, `core_utils.py`, `RadioTVSegmenter.py`, `scripts/layout_audit.py`, `scripts/layout_audit_dialogs.py`, `scripts/dev_check.py`, `scripts/perf_reliability_audit_playbook.md`
- **Completed Deliverables:**
  - **8.1 Central Runtime Dialog Auto-Fit Safeguard (`v3.13.5-beta`):** Upgraded `make_dialog_maximizable()` and installed an application-wide `QDialog` first-show auto-fit safeguard (`install_global_dialog_autofit()`) that expands undersized dialogs to their real `sizeHint()` / `heightForWidth()`, clamps cleanly to ~90% of active monitor work area, keeps outer window frames on-screen, and auto-wraps tall overflowing `QVBoxLayout` bodies inside a borderless `QScrollArea` with pinned bottom buttons.
  - **8.2 Hardened Multi-Dialog Layout Audit & Overflow Sweep (`v3.13.6-beta`, `v3.13.12-beta`):** Expanded the automated layout audit from 6 to all 42 core, Story Builder, and plugin dialogs with zero silent skips, multi-page tab/category iteration, pre-autofit opening-size checks, and `--matrix` (EN/ES × 100%/150% DPI), then resolved every flagged clipping/overflow issue live under real Windows `Segoe UI` metrics.
  - **8.3 Self-Updating Audit Discovery Guards (`v3.13.20-beta` – `v3.13.21-beta`):** Added an AST guard flagging any unregistered production `QDialog`, an **Embedded User Guides (EN/ES) Sync** pre-flight gate in `scripts/dev_check.py`, and Stage 1 `unassigned_audit_files` + `destructive_file_ops` probes in `scripts/perf_reliability_audit_playbook.md`.

---

## Milestone 9 — REAPER Sidecar Pruning, Superseded Render Cleanup & Episode Archive Mode (`v3.13.19-beta`)

- **Status:** `[x] COMPLETED in v3.13.19-beta`
- **Purpose:** Keep multi-round RTVS ↔ REAPER project folders lean and tidy after publishing without sacrificing stereo fidelity or breaking saved `.rtvs`, `.rtvs-story`, or `.rpp` media links.
- **Files:** `wav_space_reclaimer.py`, `wav_space_reclaimer_dialog.py`, `ui_i18n.py`, `diagnostics/reaper_sync_tests.py`
- **Completed Deliverables:**
  - **9.1 REAPER Sidecars & Superseded Render Detection (`v3.13.19-beta`):** Expanded **Reclaim Project WAV Space...** with opt-in previewed pruning for regenerable `.reapeaks`, `.rpp-bak`, and `.rpp-undo` files plus automatic detection of superseded `*_reaper_processed.wav` renders when a newer lossless `.flac` render is already linked.
  - **9.2 One-Click "Archive Finished Episode" Cleanup Mode (`v3.13.19-beta`):** Added a post-publish cleanup flow that converts remaining raw `.wav` masters to lossless stereo `.flac` (safely rewriting `.rtvs`, `.rtvs-story`, and `.rpp` `<SOURCE FLAC` references), removes unreferenced/superseded WAVs and REAPER sidecars, and preserves `.rtvs`, `.rpp`, lossless `.flac`, and final `.mp3` files.

---

## Milestone 10 — Unified Show Profiles for Multi-Show Producers (`v3.13.36-beta` – `v3.13.37-beta`)

- **Status:** `[x] COMPLETED in v3.13.36-beta` *(audit fixes, localization & packaging polish completed in `v3.13.37-beta`)*
- **Purpose:** Let multi-show producers switch between recurring shows (e.g., daily news brief vs. weekly feature show) in one click using sparse, rotating-host-safe defaults where every field except the profile name is optional (`(Leave unchanged)` / blank never overwrites episode-specific metadata).
- **Files:** `show_profiles.py`, `show_profile_dialog.py`, `preferences_tab_show_profiles.py`, `preferences_dialog.py`, `export/show_profile_bar.py`, `export/dialog.py`, `plugin_base.py`, `plugins/wordpress/wp_show_profile.py`, `plugins/wordpress/export_destination.py`, `installer/build_tools/config.py`, `ui_i18n.py`, `diagnostics/show_profiles_tests.py`
- **Completed Deliverables:**
  - **10.1 Core Show Profile Storage & Sparse Application (`v3.13.36-beta`):** Added atomic `show_profiles.json` CRUD (`show_profiles.py`), optional MP3 bitrate/channel preset, optional MP3 chapter embedding toggle, optional linked ID3 Show Preset (merging show-wide tags & cover art without overwriting rotating-host/episode fields), and optional default startup Show Profile (`only_if_empty=True`).
  - **10.2 Preferences & Unified Export Center Integration (`v3.13.36-beta`):** Added **Preferences → Show Profiles** (`preferences_tab_show_profiles.py`, `show_profile_dialog.py`) and an inline **Show Profile** selector + **Manage...** bar (`export/show_profile_bar.py`) inside `UnifiedExportDialog`, plus decoupled `apply_show_profile()` hook on `ExportDestination` (`plugins/wordpress/wp_show_profile.py`).
  - **10.3 Audit Fixes, Spanish Localization & Installer Registration (`v3.13.37-beta`):** Registered Show Profile modules in `HIDDEN_IMPORTS`, fixed case-insensitive save/delete key collisions, propagated dirty state on profile apply without spurious dirties on `only_if_empty=True`, preserved uncached WordPress IDs on edit, synced open Export Center on project/scope switch, and localized `ShowProfileEditorDialog` and dynamic dropdown items in Spanish.

---

## Milestone 11 — Multi-Show & Export UX Polish (`v3.13.39-beta` – `v3.13.41-beta`)

- **Status:** `[x] COMPLETED in v3.13.41-beta`
- **Purpose:** Streamline multi-show workflows across dialogs—reducing confusion between ID3 Show Presets and Show Profiles, bringing Show Profile selection into Story Builder Export and Batch Processing, adding optional per-show output folder/prefix defaults, completing WordPress default tags REST API publishing (+ optional per-post Tags field), and syncing EN/ES user guides.
- **Files:** `plugins/wordpress/client.py`, `plugins/wordpress/export_destination.py`, `plugins/wordpress/wp_tab_widget.py`, `show_profiles.py`, `show_profile_dialog.py`, `export/show_profile_bar.py`, `assembly/export_dialog.py`, `batch_dialog.py`, `docs/guides/`, `embedded_guides.py`, `scripts/modular_audit.py`
- **Completed Deliverables:**
  - **11.1 WordPress Default Tags REST API Publishing (`v3.13.39-beta`, `v3.13.41-beta`):** Resolved/created Show Profile default tags via `/wp/v2/tags` and attached `tags` IDs on create and full update (`v3.13.39-beta`), and added an opt-in per-post **Tags:** UI row in WordPress Export (`v3.13.41-beta`).
  - **11.2 Clarify "ID3 Show Presets" vs. "Show Profiles" (`v3.13.40-beta`):** Added a compact read-only preview of the linked ID3 preset's fields and artwork plus a direct **New / Edit ID3 Preset...** button inside `ShowProfileEditorDialog`.
  - **11.3 Show Profile Parity in Story Builder Export & Batch Processing (`v3.13.41-beta`):** Added Show Profile selectors in Story Builder Export and Batch Processing for one-click MP3 quality, chapters, ID3 presets, folder, and prefix defaults.
  - **11.4 Optional Per-Show Export Folder & Filename Prefix (`v3.13.40-beta`):** Allowed Show Profiles to optionally specify a default output folder and/or filename prefix (blank = unchanged) with clean prefix swapping across profile switches.
  - **11.5 EN/ES User Guides Sync & Modular Budget Alignment (`v3.13.39-beta`):** Refreshed English and Spanish user guides (`embedded_guides.py` synced) and aligned `scripts/modular_audit.py` budget checks.
