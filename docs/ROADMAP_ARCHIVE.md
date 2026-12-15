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
