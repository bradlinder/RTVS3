# Changelog

## v3.14.1
- **Improved — Safer Settings Backups (WordPress Login Exclusion)**:
  - **WordPress Credentials Excluded from Backups**: Settings backups (`.rtvs-settings`) now exclude your WordPress username and any fallback password entries while keeping your WordPress Site URL so backup files are safe to store or share across station computers.
  - **Safe Legacy Restore**: Restoring an older `.rtvs-settings` backup file also ignores any WordPress username or fallback password entries it may contain so existing local logins are never overwritten.

## v3.14.0
- **Stable Release (`verified-stable`) — Graduating the `v3.13.x` Feature Cycle**:
  - **Unified Show Profiles & ID3 Show Preset Editor**: One-click Show Profiles across Unified Export Center, Story Builder Export, and Batch Processing (MP3 quality, chapters, optional output folder & filename prefix, ID3 Show Presets with embedded cover art, and WordPress defaults), plus the dedicated ID3 Show Preset Editor.
  - **Complete Settings Backup & Restore (`3.9.0`)**: `.rtvs-settings` backups now include Station Voice Profiles, ID3 Show Presets (with embedded cover art), and Show Profiles alongside Preferences, Keyboard Shortcuts, Glossary Rules, and Plugin States.
  - **WordPress Publishing & Preferences Polish**: Default Tags REST API publishing (`/wp/v2/tags`), optional per-post Tags field, single canonical 5-tab WordPress export layout, and cleaned-up Preferences & Backup UI.
  - **Bilingual EN/ES UI & Guides**: Full English/Spanish localization across Show Profiles, ID3 Tag Editor, Backup & Restore, and synchronized EN/ES user guides.
  - **Reliability & Stability Guards**: Expanded static reliability invariants, App-Data Store Registry guard, Dead-Preference terminal consumption guard, and narrow-window layout fixes.

## v3.13.43-beta
- **Improved — Clearer Show Profiles, ID3 Tag Editor & Export Dialogs**:
  - **ID3 Show Preset Editor**: Hidden per-episode fields (**Title**, **Year**, and **Track / No.**) when editing a Show Preset and added a brief note explaining they remain per-episode so nothing entered disappears on save.
  - **Instant Preset Selection**: Selecting a Show Preset from the dropdown in the ID3 Tag Editor now populates its fields immediately (the **Apply** button remains available to re-apply after edits).
  - **Show Profile Editor Polish**: Disabled **Podcast Series / Feed** when **Podcast Episode** is set to **Not a Podcast Episode**, and updated the ID3 preset button label dynamically between **New ID3 Preset...** and **Edit ID3 Preset...**.
  - **Visible MP3 Quality in Unified Export Center**: Added an **MP3 Quality** dropdown right next to **Embed MP3 Chapters** in **Local Files** (synced with Preferences and applied Show Profiles).
  - **Show Profile Management Everywhere**: Added a **Manage...** button next to **Show Profile** in both **Export Story Builder** and **Batch Processing**.
  - **Narrow-Window & Dialog Fit Fixes**: Combined Story Builder's clip context bar into a single wrapping row to prevent overlap in narrow Spanish windows, added a scroll container to **Export Story Builder**, and tightened verbose labels in **Export Story Builder** and **Batch Processing** (moving full details into tooltips).

## v3.13.42-beta
- **Improved — Preferences Cleanup, WordPress Settings Fit & ID3 Show Preset Workflow**:
  - **WordPress Preferences & Single Canonical Layout**: Removed the obsolete `View Layout:` switcher and outdated `Split`/`Classic` layout branches so the WordPress tab always uses the current 5-tab layout; renamed **Export Configuration View Layout** to **Export Options**; and stacked the YouTube embed placement radio buttons below their label to eliminate right-edge clipping in Preferences.
  - **Fixed Batch Processing Custom Output Directory**: Preferences → **Batch Processing → Custom Output Directory** now properly syncs with the **Batch Processing** dialog.
  - **Removed Dead Controls**: Removed the unused **Enable WAV audio clip rendering** checkbox from **External Audio & Video Editors** (keeping the informational note for `Ctrl+Shift+C` vs. `Ctrl+C`) and cleaned up an unused legacy YouTube mode write.
  - **Easier ID3 Show Preset Creation**: Opening **New / Edit ID3 Preset...** from a Show Profile now launches a dedicated **ID3 Show Preset Editor** mode that hides the project/MP3 file target row, adds a **Preset Name** field pre-filled with the Show Profile name, replaces the bottom-right button with **Save Show Preset** (saving, closing, and immediately linking/previewing in one click), and opens taller so **Cover Art** is visible without scrolling. Also improved the empty-state message when no ID3 presets exist yet.
  - **Automated Dead-Preference Guard & Plugin Packaging**: Added an automated pre-flight check ensuring every Preferences setting is consumed by runtime code, updated contributor audit rules, and repackaged `wordpress.rtvs-addon` and `youtube.rtvs-addon` (`3.13.42-beta`).

## v3.13.41-beta
- **Added — Show Profiles in Story Builder Export & Batch Processing + Optional WordPress Tags Field**:
  - **Story Builder Export & Batch Processing**: Added a compact **Show Profile** selector to both **Export Story Builder** and **Batch Processing** so producers can apply recurring MP3 quality, chapters, ID3 Show Presets, default output folders, and filename prefixes across every export flow.
  - **Optional Per-Post WordPress Tags Field**: Added a **Show per-post Tags field in WordPress Export** option inside WordPress Settings (off by default to keep the interface clean). When enabled, a comma-separated **Tags:** field appears under **Authors & Taxonomy**, pre-filled from any applied Show Profile and editable per post.
  - **Bilingual EN/ES Support & Packaging**: Added Spanish translations for the new controls and repackaged `wordpress.rtvs-addon` (`3.13.41-beta`).

## v3.13.40-beta
- **Improved — Show Profile ID3 Preview, Output Folder & Filename Prefix**:
  - **Clearer ID3 Show Preset Preview**: Added a compact read-only preview card inside the Show Profile editor showing the linked ID3 Show Preset's populated fields (Album, Artist, Genre, Publisher, Composer, Comment) and a cover-art thumbnail, and renamed the editor button to **New / Edit ID3 Preset...** to clarify how Show Profiles link to reusable ID3 presets.
  - **Optional Per-Show Export Folder & Filename Prefix**: Show Profiles can now optionally specify a default output folder and/or filename prefix (leaving either blank preserves your current folder and filename). Switching between Show Profiles in the Unified Export Center automatically swaps prefixes cleanly without duplicating them.
  - **Bilingual EN/ES Support**: Added Spanish translations for all new Show Profile editor controls.

## v3.13.39-beta
- **Fixed & Improved — WordPress Default Tags Publishing & Updated User Guides**:
  - **WordPress Default Tags Publishing**: Default Tags configured in a **Show Profile** are now matched automatically against your WordPress site's existing tags (creating missing tags when your account has permission) and attached when creating or updating posts, with caching across multi-post exports and graceful handling if tag creation is restricted.
  - **Updated Bilingual EN/ES User Guides**: Refreshed both the English and Spanish in-app and offline user guides to cover **Unified Show Profiles**, **Story Builder Section Dividers** and two-way timeline/script navigation, and the expanded **Backup Settings** and **Restore System Defaults** workflows.

## v3.13.38-beta
- **Improved — Complete Settings Backup & Restore, Cache Cleanup & Reset Defaults**:
  - **Backup & Restore Center (Schema `3.9.0`)**: Settings backups (`.rtvs-settings`) now include **Station Voice Profiles**, **ID3 Show Presets** (with embedded cover art), and **Show Profiles** alongside Preferences, Keyboard Shortcuts, Glossary Rules, and Plugin States. Restoring onto another computer automatically skips missing local folder/file paths and stays backward-compatible with older `3.8.0` backup files.
  - **Cache Management**: Normalized audio cache files (`cache/normalized`) are now scanned and cleared alongside temporary audio workfiles.
  - **Restore System Defaults**: Now clears cached WordPress podcast feeds, resets UI language to English under Theme & Startup Mode, and offers a dedicated **Show Profiles (Default Selection)** option without deleting saved profiles or presets.
  - **App-Data Store Registry Guard**: Added an automated pre-flight check ensuring every new persistent app-data JSON store is registered in Backup & Restore (or explicitly marked ephemeral).
  - **Backup & Restore UI & Copy Cleanup**: Removed the unused single-tab "Local Archive" wrapper, simplified wording to **Backup Settings...** / **Restore from Backup...**, fixed line breaks in the **Active System State Summary**, added Spanish UI localization, and updated outdated AI model, GPU acceleration, and diagnostic descriptions to match current behavior.

## v3.13.37-beta
- **Fixed & Improved — Show Profiles Reliability, Spanish Localization, Packaging & Documentation**:
  - **Spanish UI Support for Show Profiles**: Localized the Show Profile editor dialog, the Export Center Show Profile label, and refreshed dropdown entries so switching to Spanish translates all Show Profile controls consistently.
  - **Safer Project Saving & Metadata Preservation**: Applying a Show Profile now properly marks the project as modified (so assigned profiles and merged ID3 settings prompt to save on close), avoids redundant dirty marks when nothing changed, preserves existing WordPress category/author IDs when editing a profile before WordPress metadata is cached, and keeps the open Export Center Show Profile selector in sync when switching projects or export scopes.
  - **Case-Insensitive Profile Handling & Packaging**: Eliminated case-variant duplicate keys when saving or deleting Show Profiles programmatically, and registered Show Profile modules for frozen desktop installers.
  - **Third-Party Notices & README Refresh**: Added missing license notices for Pillow, PyAV, `python-build-standalone`, and the optional on-demand GPU runtime, added Pillow to `installer/requirements.txt`, clarified the app icon attribution reference, and updated `README.md` to highlight Bilingual EN/ES UI & guides, Unified Show Profiles, Story Builder section dividers & direct entry, REAPER lossless FLAC round-trips, WordPress Update & Schedule, and project media cleanup/archiving.

## v3.13.36-beta
- **Added — Unified Show Profiles for Multi-Show Producers**:
  - **One-Click Show Switching (`Unified Export Center`)**: Added a compact inline **Show Profile** selector and **Manage...** button directly in the Export Center top bar so producers can switch between recurring shows in one click.
  - **Sparse / Rotating-Host Safe Defaults (`show_profiles.py`, `show_profile_dialog.py`)**: Only the profile name is required—every other field (MP3 quality preset, MP3 chapter embedding, linked ID3 Show Preset & cover art, and optional WordPress categories, tags, authors, and podcast episode/series feed) is completely optional. Blank or `(Leave unchanged)` fields are skipped when applied, so shows with rotating hosts or per-episode tags never have episode-specific metadata overwritten.
  - **Preferences Management (`Preferences → Show Profiles`)**: Added a dedicated **Show Profiles** category in Preferences to create, edit, duplicate, rename, delete, apply to the current project, and configure an optional default startup Show Profile (which gently fills empty fields on fresh projects without clobbering manual edits).
  - **WordPress Plugin & Localization**: Added `ExportDestination.apply_show_profile()` and `plugins/wordpress/wp_show_profile.py` (keeping core 100% decoupled from `plugins/`), added EN/ES UI translations in `ui_i18n.py`, registered `ShowProfileEditorDialog` in `scripts/layout_audit_dialogs.py`, added headless tests in `diagnostics/show_profiles_tests.py`, and repackaged `wordpress.rtvs-addon` (`3.13.36-beta`).

## v3.13.35-beta
- **Improved — Compact Unified Export Center & WordPress Update & Schedule Tab**:
  - **Compact Top Bar**: Replaced the tall stacked **Export Destination** and **Export Scope** collapsible panels with a prominent single-row destination toggle bar and a compact inline scope dropdown, keeping **Unified Export Center** on one line and reclaiming roughly 300px of vertical space for the post editor at default window size.
  - **Dedicated `Update & Schedule` Tab (WordPress)**: Removed the redundant outer WordPress configuration wrapper and boilerplate summary line, keeping a slim one-line **Workflow Mode** bar with a live status pill (e.g., `Post #2596 · Transcript Only`). Moved **Existing Post URL**, **Fetch Post Info**, **Download & Load Episode MP3**, **Update Scope**, **Replace Audio**, **Publication Date**, and **Full Episode / Stories** status controls into a dedicated **Update & Schedule** tab. Switching to **Update Existing** without a URL automatically focuses that tab.
  - **Button Label Fix**: Fixed the missing `&` in **Update Episode & Export Story Drafts...**.
- **Improved — Softer Card Styling for WordPress Footer Links & Notices**:
  - Redesigned the **Stories in this Episode** table of contents, the **Full Episode** back-link strip on story pages, and the machine-generated transcript notice using subtle neutral card backgrounds, thin borders, monospace timestamp pills, and a clean outlined **Listen to Full Episode** button (safe for both light and dark themes, and automatically preserved by **Update Transcript Only**).

## v3.13.34-beta
- **Added — Update Transcript Only & Update Audio Only for Existing WordPress Posts**:
  - When updating an existing WordPress post in **Export… → WordPress**, a new **Update Scope** dropdown lets you choose between:
    - **Full Post (Content, Title & Metadata)** — existing behavior.
    - **Update Transcript Only (Keep Title, Audio & Metadata)** — replaces only the transcript section of the live post while keeping its title, excerpt, categories, authors, featured image, publication date, slug, and embedded audio player untouched.
    - **Update Audio Only (Keep Title, Transcript & Metadata)** — uploads a replacement audio file, swaps the audio player URL inside the existing post (plus podcast metadata when marked as a podcast episode), and leaves the title, transcript text, and other metadata untouched.

## v3.13.33-beta
- **Fixed & Improved — Speaker Detection & Station Voice Profile Accuracy**:
  - **Cluster-Level Station Voice Matching**: Recurring station voices are now matched to each speaker group as a whole (using a duration-weighted voiceprint) instead of per individual transcript snippet. Short sentence endings and brief trailing phrases inside an unbroken turn now consistently inherit the speaker's name instead of reverting to generic `Speaker 1` / `Speaker 3` labels. If a single speaker group clearly mixes two different saved voices, matching safely falls back to per-turn labeling for that group.
  - **Fixed Story-Scoped Speaker Detection Crash & Slow Fallback**: Resolved a result-validation error that caused transcript-guided, story-scoped speaker detection to abort and silently fall back to slower standalone detection on multi-story shows.
  - **Cleaner Re-Runs & Better Visibility**: Re-running Speaker Detection now clears stale automatic speaker labels while preserving custom names (fully undoable with `Ctrl+Z`), refreshes speaker label filters immediately, logs cluster match confidence in the Activity Log, and surfaces any speaker detection fallback warnings in the Activity Log.

## v3.13.32-beta
- **Improved — Bidirectional Story Builder Timeline & Script Navigation**:
  - Clicking a **Story / Section Divider pill badge**, a **clip**, or any **waveform point** on the Story Builder timeline now jumps and vertically centers the matching section or word in the Script Editor.
  - Clicking a **Story / Section Divider heading** in the Story Builder script editor now seeks the timeline playhead to that section's start.
  - Opening or loading a Story Builder project now starts scrolled cleanly at the top of the script (`00:00`) instead of leaving the view scrolled to the bottom.
  - Jumping between **Search script...** matches in Story Builder now vertically centers the active match in the viewport.

## v3.13.31-beta
- **Fixed & Improved — Story Builder Section Divider Display**:
  - Fixed Story / Section Divider headings in the Story Builder script editor so they no longer display a false **Narration (Unrecorded)** label above them.
  - Added visual **Story / Section Divider flags** (vertical dashed cyan marker lines and top pill badges) directly on the Story Builder waveform timeline so story boundaries are visible at a glance without scrolling the script.

## v3.13.30-beta
- **Added — Auto-Import Standard View Stories as Story Builder Section Dividers**:
  - Opening a Standard project in Story Builder (**Edit in Story Builder**) now automatically inserts a **Story / Section Divider** heading at the start of each existing Story so story boundaries carry cleanly through Story Builder, REAPER Regions, MP3 Chapters, and back into Standard View.

## v3.13.29-beta
- **Added — Story Builder Section Dividers & Automatic ID3 Cover-Art Optimization**:
  - **Story / Section Dividers in Story Builder**: Added **Add Section...** in the Story Builder toolbar (and **Insert Story / Section Divider...** in the script right-click menu) to place bold heading dividers that group clips into stories. Section dividers automatically carry forward into **REAPER Regions**, **MP3 Chapters**, and **Standard View Stories** on flatten or REAPER return, and are preserved across `Alt+Shift+B` clip-edit pulls.
  - **Automatic ID3 Cover-Art Optimization**: Oversized PNG/JPEG cover images are now automatically scaled (up to `1400×1400`) and compressed to podcast-friendly JPEG exclusively inside embedded MP3 ID3 tags, keeping MP3 file sizes lean while leaving your full-resolution original image untouched for WordPress featured images.

## v3.13.28-beta
- **Improved — Seamless REAPER Round-Trip Automation & Alignment Safeguards**:
  - **Auto-Refresh Bundled REAPER Scripts**: On startup, RTVS automatically refreshes already-installed REAPER Lua companion scripts whenever a new app version updates them, without touching your custom REAPER keyboard shortcuts.
  - **Automatic `Alt+Shift+B` Pull in Story Builder**: Pressing `Alt+Shift+B` in REAPER now automatically raises the matching open Story Builder window and imports your dialogue clip edits (undoable with `Ctrl+Z`) — no manual menu hunting required.
  - **Cleaner Episode Project Folders**: Standardized Story Builder handoff save defaults and REAPER bundle naming so repeated round-trips reuse your canonical episode filenames instead of creating `_edit_2` / `_Final_edit` duplicates.
  - **Timestamp Drift Guard on `Alt+Shift+R`**: The **Returned from REAPER** dialog now displays a clear bilingual warning when a returned mixdown includes glued/time-stretched items or a >3-second unmapped duration shift (such as an added intro bed), with guidance to re-align if needed.

## v3.13.27-beta
- **Fixed — Speaker Labels Preserved When Pulling Clip Edits from REAPER**:
  - Fixed **Return Clip Edits Only from REAPER (No Audio Render)** (`Alt+Shift+B`) so imported clips preserve each speaker's name and dialogue role instead of inheriting the intro audio/music clip's label when matched by source audio.

## v3.13.26-beta
- **Improved — Media Cleanup Naming, REAPER Clip-Edit Return Matching & In-App Diagnostic Stability**:
  - Renamed **Reclaim Project WAV Space...** to **Clean Up & Archive Project Media...** across the menu, dialog, Spanish localization, and EN/ES user guides, and added a clear *"All linked project audio is already compressed (FLAC/MP3) — nothing left to convert"* status note when all linked masters are already compressed.
  - Unified the **Return Clip Edits Only from REAPER (No Audio Render)** (`Alt+Shift+B`) label across the **Tools → REAPER Sync** menu, Story Builder toolbar, keyboard shortcuts, and REAPER Lua script popup.
  - Fixed **Return Clip Edits Only from REAPER** so clip edits sent via `Alt+Shift+B` match Story Builder projects even when the REAPER session originated from Standard View or after master `.wav` files have been converted to lossless `.flac`.
  - Fixed a main-thread event-loop race in the **Worker Constructors and Dialog Launcher Contracts** diagnostic check so it passes reliably inside the in-app **System Diagnostic Test Bench** as well as the CLI test runner.

## v3.13.25-beta
- **Fixed — Export Dialog & Window Focus After Running the In-App Diagnostic Test Bench**:
  - Fixed a process-environment leak where opening **Tools → System Diagnostic Test Bench** left test-mode suppression active in the live desktop app, causing **File → Export & Publish... (`Ctrl+E`)** to open invisibly off-screen and disabling automatic foreground focus until restart.
  - Added an automated audit check to catch any module-import or helper-level environment leaks in future audits.

## v3.13.24-beta
- **Improved — Download Integrity, Redirect Safety, Story Slice Clamping & UI Polish**:
  - Added strict download completeness (`Content-Length`) checks and atomic file replacement to app updates, runtime downloads, and benchmark sample downloads so truncated files are rejected cleanly.
  - Hardened WordPress publishing to refuse unsafe HTTP-downgrade or cross-host redirects on POST and media uploads instead of forwarding content or files.
  - Clamped per-story word and translated segment timestamps to each story's boundaries so Story 2+ subtitles never overrun exported clip durations.
  - Preserved Story Builder narration estimated duration, inline continuation, and REAPER fade curves across script round-trips and `.rpp` exports, defaulted the REAPER render target helper to lossless 24-bit FLAC, made cross-window IPC marker writes atomic, and fixed missing ampersands (`&`) in the **Reclaim Project WAV Space** dialog.

## v3.13.23-beta
- **Fixed — Timeline Undo, Project Load Sync, Export Cancellation, DAW Path & Memory Stability**:
  - Fixed timeline story-edge dragging so `Ctrl+Z` reverts cleanly to the original pre-drag boundary instead of the first mouse-move position.
  - Preserved manually assigned speaker labels on both halves when splitting a paragraph (`Shift+Enter` / `Ctrl+K`), and synced Comments Sidebar, story selection, and timeline zoom/scroll when loading saved projects.
  - Made Story Builder audio exports cleanly cancelable via the **Cancel Export** button or closing the dialog, and stopped all Story Builder debounce timers and retired preview workers cleanly on teardown.
  - Deferred YouTube re-download startup until the dialog event loop opens so fast or cached downloads never hang the modal.
  - Fixed exported DAW timeline files (`.rpp`, `.edl`, `.xml`) so they reference the full media path and preserve consecutive spaces in filenames, and escaped control characters in REAPER Lua return scripts so handoffs never fail JSON parsing.
  - Guarded symlinked paths outside the project folder in **Reclaim Project WAV Space...**, cleared pipeline state cleanly when Speaker Detection is the final stage, released the temporary Parakeet ONNX probe session before loading the recognizer (saving ~600 MB–1.2 GB peak RAM), and fixed model-removal thread cleanup timing.

## v3.13.22-beta
- **Fixed — Critical Processing Pipeline, Story Builder, REAPER & WordPress Reliability Fixes**:
  - Restored queued processing dispatch so **Run Processing**, **Transcribe & Detect Speakers**, **Batch Processing**, and **Open Media in Story Builder** reliably advance through every selected stage.
  - Fixed automatic story detection on video and compressed audio containers (MP4, M4A, AAC, MKV) where the FFmpeg decode fallback could abort early.
  - Eliminated a potential pipe deadlock when remuxing processed REAPER audio back into video files.
  - Preserved clip fades, fade curves, mute state, and inline continuation across all Story Builder trims, splits, pause cuts, and heals.
  - Fixed transcript Edit Mode so pressing Enter keeps manual speaker overrides aligned on subsequent paragraphs and Backspace paragraph merges persist across redraws.
  - Routed WordPress featured-image attachment through the redirect-safe authenticated client with HTTP status checking, and prevented uninstalling a bundled plugin from deleting bundled installation files.
  - Fixed Spanish localization in the **Returned from REAPER**, **WordPress Pre-Flight Checklist**, and **WordPress Export Complete** dialogs, and hardened dialog auto-fit and ID3 auto-fill wiring.

## v3.13.21-beta
- **Improved — Self-Updating Audit Discovery Guards (`scripts/layout_audit_dialogs.py`, `scripts/perf_reliability_audit_playbook.md`)**:
  - Added an automated AST guard to `scripts/layout_audit_dialogs.py` (enforced by `scripts/layout_audit.py --static` and `scripts/dev_check.py`) that flags any new production `QDialog` class not yet registered in `DIALOG_PROBE_SPECS` (with a documented allowlist for internal/live-network/lightbox modals).
  - Consolidated Stage 2 of `scripts/perf_reliability_audit_playbook.md` onto clean directory/prefix globs covering 100% of production `.py` and REAPER `.lua` files, paired with a Stage 1 `unassigned_audit_files` auto-detector that flags any brand-new module outside existing globs automatically.

## v3.13.20-beta
- **Improved — Updated English & Spanish REAPER and Story Builder User Guides (With Real App Screenshots)**:
  - Updated the English and Spanish **REAPER & DAW Live Bridge** user guides (and synchronized offline in-app Help guides) to match the latest workflow: default lossless **24-bit FLAC** render target, **Direct-to-Story-Builder** media entry, single-folder project bundle & unified **Send to REAPER**, direct `Alt+Shift+R` auto-raise & **Returned from REAPER** confirmation, REAPER **Regions** & named **Point Markers** (auto-opening the Comments Sidebar), explicit `Alt+Shift+R` / `Alt+Shift+B` action labels & **Advanced REAPER Sync**, and **Reclaim Project WAV Space...** / **Archive Finished Episode...**.
  - Added 4 real PySide6 dialog screenshots (**Send to REAPER**, **Returned from REAPER**, **External Audio & Video Editors Preferences**, and **Reclaim Project WAV Space**) and aligned Story Builder guides with **Audio Mixdown (WAV / MP3)** and the updated REAPER workflow.
- **Improved — Expanded Full & Partial Audit Coverage for `v3.13.x` Subsystems**:
  - Updated the 4-stage deep audit playbook to run the full EN/ES × 100%/150% DPI layout matrix and embedded-guide parity check, added a destructive-file-ops probe, and expanded all 6 audit scopes to explicitly cover recent REAPER round-trip, WAV space-reclaimer/archive, cross-window handoff, dialog auto-fit, and audio hot-swap modules.
  - Registered the **Reclaim Project WAV Space** dialog in the automated layout audit (42 dialogs) and added an automated **Embedded User Guides (EN/ES) Sync** pre-flight gate.

## v3.13.19-beta
- **Added — REAPER Sidecar Pruning, Superseded Render Detection & One-Click Episode Archive**:
  - Expanded **Tools → Media & Cache Maintenance → Reclaim Project WAV Space...** with opt-in, previewed cleanup for regenerable REAPER sidecars and backups (`.reapeaks`, `.rpp-bak`, `.rpp-undo`) and automatic detection of superseded `*_reaper_processed.wav` files when a newer lossless `.flac` render is already in place.
  - Added **Archive Finished Episode...** inside the space reclaimer dialog: converts any remaining referenced master WAVs to lossless stereo FLAC (safely relinking `.rtvs`, `.rtvs-story`, and REAPER `.rpp` projects), removes unreferenced/superseded WAVs and REAPER sidecars, and preserves your `.rtvs`, `.rpp`, `.flac`, and final `.mp3` files.
  - Localized all new cleanup and archive controls in English and Spanish.

## v3.13.18-beta
- **Improved — Lossless 24-bit FLAC Default for REAPER Renders & Auto-Open Comments on Imported Markers**:
  - Switched the default **REAPER Render Target** to **24-bit FLAC (Lossless, ~50% smaller)** so `Alt+Shift+R` round-trips stay bit-for-bit lossless for re-editing while cutting file sizes roughly in half (24-bit WAV remains one click away in **Settings → Preferences → External Audio & Video Editors**).
  - Automatically opens the **Comments Sidebar** when REAPER point markers are imported so newly returned markers are immediately visible.
  - Cleaned up static subprocess and window-contract hygiene items.

## v3.13.17-beta
- **Improved — Explicit REAPER Action & Menu Labels (`Alt+Shift+R` vs. `Alt+Shift+B`)**:
  - Updated REAPER Action List descriptions and RTVS menus to distinguish **`Render Processed Audio & Return to RTVS` (`Alt+Shift+R`)** from **`Return Clip Edits Only to Story Builder (No Audio Render)` (`Alt+Shift+B`)**, while preserving all existing REAPER command IDs and user shortcuts (localized in English and Spanish).

## v3.13.16-beta
- **Fixed — REAPER Point Markers & Regions Dropped on Return**:
  - Fixed a dialog state bug in the **Returned from REAPER** confirmation dialog where checking checkbox visibility after the dialog closed caused both REAPER Regions and named Point Markers to be silently skipped; imported point markers now appear cleanly in the Comments Sidebar and regions import as Standard View stories.
- **Improved — Unified "Send to REAPER" Naming Across Standard View & Story Builder**:
  - Unified the Story Builder toolbar button and `Tools > REAPER Sync` / `DAW / NLE` menu labels under **Send to REAPER** (following your *Prompt before sending to REAPER* preference—one-click single-folder handoff when disabled, options dialog when enabled—plus **Send to REAPER with Options...** whenever you want to override settings on demand).

## v3.13.15-beta
- **Fixed — Visible Processing Progress When Opening Raw Media From Story Builder**:
  - Opening a raw audio or video file (via **File → Open → Media in Story Builder...** or **File → Open → Media File...**) while Story Builder is active now switches to the waveform/processing view so the live transcription and speaker detection progress bar and Cancel button are immediately visible, then automatically transitions into Story Builder once processing completes.

## v3.13.14-beta
- **Added — Intermediate WAV Cleanup, Optional Lossless FLAC REAPER Renders & Space Reclaimer**:
  - **Reclaim Project WAV Space...** (**Tools → Media & Cache Maintenance**): Scans your project folder (`Media/`, `Exports/`, `REAPER/`) to safely delete unreferenced intermediate WAV files or convert referenced master WAVs to lossless 24-bit FLAC (~50% smaller), verifying the FLAC output before relinking `.rtvs` projects and removing the large WAV.
  - **Optional Lossless FLAC REAPER Render Target**: Added **Default REAPER Render Target** (`24-bit WAV` or `24-bit FLAC (Lossless, ~50% smaller)`) under **Settings → Preferences → External Audio & Video Editors**, applied automatically to both Standard View and Story Builder REAPER `.rpp` exports.
  - **Revert to Original Audio Cleanup Prompt**: Reverting from a processed REAPER render back to the original audio now optionally offers to delete the unused `_reaper_processed` file (defaulting to **No** for safety).

## v3.13.13-beta
- **Added — Direct-to-Story-Builder Media Entry & Post-Transcription Handoff**:
  - Added **File → Open → Media in Story Builder...** so you can open a raw audio or video file, automatically run transcription (and speaker detection when enabled), and jump straight into Story Builder for rough-cut editing without stopping in Standard View first.
  - Added a **Start Rough Cut in Story Builder when done** option inside the **Run Processing** dialog (plus a `Ctrl+Alt+E` status hint when normal processing finishes), localized in English and Spanish.

## v3.13.12-beta
- **Improved — Multi-Dialog Layout Audit & Overflow Sweep (EN/ES × 100%/150% DPI)**:
  - Audited all 40 application dialogs live across English and Spanish at 100% and 150% display scaling and resolved every clipping and overflow issue:
    - Added scrollable bodies with pinned bottom action buttons to **WordPress Connection Settings** and **Acoustic Voice Profile Matcher** so controls never squash on 720p screens.
    - Enabled word wrapping on long headers/summaries in **Plugin Manager** and **Backup & Restore Center**.
    - Right-sized initial window dimensions for **Preferences**, **Send to REAPER**, **Backup & Restore Center**, **Clear / Purge Project Data**, **Audio Fades**, and **System Performance Benchmark** so every dialog opens cleanly without truncation.
  - Synchronized embedded offline User Guides (EN & ES) with the latest REAPER integration documentation.

## v3.13.11-beta
- **Fixed — Automatic Audio Output Hot-Swap When Headphones or System Default Changes**:
  - RTVS now monitors system audio output changes while open (with a brief debounce to absorb rapid USB/Bluetooth connect events) and automatically switches playback in both Standard View and Story Builder whenever your Windows/OS default output changes—no restart required.
  - If a specific named audio output device is unplugged, RTVS now falls back cleanly to your current System Default and automatically re-binds when that device is reconnected.

## v3.13.10-beta
- **Improved — Story Builder Export Progress Indicator & "Audio Mixdown" Labels**:
  - Added an animated progress bar and live elapsed-time indicator inside the Story Builder Export dialog so long audio renders clearly show progress while encoding.
  - Renamed Story Builder's direct audio exports from `"Rough-Cut Audio"` to **`Audio Mixdown (WAV)`** and **`Audio Mixdown (MP3)`** (with English/Spanish translations and a clearer description explaining that all Story Builder cuts, fades, room tone, and audio polish are rendered into the exported file).

## v3.13.9-beta
- **Fixed — Boundary Echo Words & Duplicate Lines After REAPER Round-Trip**:
  - Switched Story Builder and REAPER clip word-slicing from loose edge-overlap matching to strict word-midpoint containment so small REAPER fade handles and exact cut boundaries no longer pull ghost echo words from adjacent sentences (such as trailing words repeating at the start of the next speaker turn).
  - Fixed REAPER `Render & Return` clip matching so split or extended REAPER items that inherit an adjacent clip tag match the actual overlapping source timestamps instead of repeating the previous clip's text.

## v3.13.8-beta
- **Added — Single-Folder Zero-Prompt REAPER Handoff & One-Click "Finish in REAPER" (`reaper_bundle_paths.py`, `assembly/canvas_widget.py`, `assembly/exporter.py`, `export_dialogs.py`, `reaper_launcher.py`, `project_lifecycle.py`, `scripts/reaper/rtvs_reaper_return_audio.lua`)**:
  - Kept Story Builder sequences (`<Project>.rtvs-story`), companion REAPER sessions (`REAPER/<Project>.rpp`), processed renders (`Media/<Project>_reaper_processed.wav`), and flattened Standard View masters (`<Project>_Final.rtvs`) automatically organized inside a single project bundle folder without repeated Save-As prompts—fixing `RENDER_FILE` and Lua fallback paths so `REAPER/` sessions always render cleanly into sibling `Media/`.
  - Added a dedicated one-click **Finish in REAPER** toolbar button in Story Builder (plus **Finish in REAPER (One-Click)** in Story Builder's `DAW / NLE` menu and `Tools > REAPER Sync`) that auto-saves unsaved or modified `.rtvs-story` projects in the bundle folder, exports `REAPER/<Project>.rpp`, and launches REAPER immediately with zero modal popups.
- **Improved — Unified "Finish & Return (`Alt+Shift+R`)" Default Workflow (`ui_menus.py`, `assembly/canvas_widget.py`, `ui_i18n.py`)**:
  - Streamlined both `Tools > REAPER Sync` and Story Builder's `DAW / NLE` menu around one-click **Finish in REAPER** → `Alt+Shift+R` as the primary workflow, moving standalone **Push Dialogue Update (`Alt+Shift+U`)** and **Pull Editorial Cut (`Alt+Shift+B`)** into an **Advanced REAPER Sync** submenu (localized in English and Spanish).

## v3.13.7-beta
- **Added — Direct `Alt+Shift+R` Handoff to Standard View & Auto-Raise (`reaper_return_dialog.py`, `reaper_return_mapper.py`, `window_ipc.py`, `project_lifecycle.py`, `RadioTVSegmenter.py`)**:
  - Either open RTVS window (Standard View or Story Builder) can now catch a REAPER `Alt+Shift+R` processed render automatically via lightweight IPC mtime monitoring and cross-window handoff claim deduplication, bringing RTVS to the foreground automatically when REAPER finishes rendering.
  - Replaced plain `QMessageBox` return prompts with a unified **"Returned from REAPER"** confirmation dialog (`ReaperReturnDialog`, localized in English and Spanish) defaulting to **Open Master in Standard View (Ready to Publish)** (with **Keep Editing in Story Builder** as a secondary option when returning to Story Builder).
- **Added — Return REAPER Regions & Point Markers to RTVS (`scripts/reaper/rtvs_reaper_return_audio.lua` v1.2.0, `reaper_return_mapper.py`, `assembly/standard_flatten.py`, `project_lifecycle.py`)**:
  - Upgraded `rtvs_reaper_return_audio.lua` to export REAPER project **Regions** and **Point Markers (`M`)** atomically in `reaper_processed_audio.json` (`schema_version: 2`).
  - REAPER Regions now import cleanly as Standard View **Segments/Stories** (preserving existing Standard View segments untouched when REAPER regions already match, unless explicitly opted in), and named REAPER Point Markers anchor automatically to the nearest transcript word and segment as timestamped **Editorial Comments** in the Comments Sidebar (fully undoable with `Ctrl+Z` and deduplicated across re-imports).

## v3.13.6-beta
- **Improved — Hardened Multi-Dialog Layout Audit Engine (`scripts/layout_audit.py`, `scripts/layout_audit_dialogs.py`, `ui_window_helpers.py`)**:
  - Removed silent `except Exception: pass` skips during dialog probing so any broken import or constructor failure is surfaced explicitly as a `dialog_probe_error`, and fixed the broken `PreferencesDialog` probe to invoke `PreferencesDialogMixin.open_preferences_dialog()`.
  - Expanded dialog coverage from 6 dialogs to all 40 core, Story Builder, and plugin dialogs (`DIALOG_PROBE_SPECS`), added AST-backed registry verification directly into `--static`, added multi-page iteration across all **Preferences** categories, **Unified Export** destinations, and nested `QTabWidget` pages, added `--matrix` (EN/ES at 100% & 150% DPI) and `--dialog` CLI filters, and recorded pre-autofit initial dimensions (`_rtvs_pre_autofit_metrics`) so the probe flags any dialog whose hardcoded `resize(w, h)` starts smaller than its `sizeHint()`.

## v3.13.5-beta
- **Added — Central Runtime Dialog Auto-Fit Safeguard (`ui_window_helpers.py`, `core_utils.py`, `RadioTVSegmenter.py`)**:
  - Upgraded `make_dialog_maximizable()` and installed an application-wide `QDialog` first-show safeguard (`install_global_dialog_autofit()`) so dialogs across both core and plugins automatically expand on first show whenever their initial `resize(w, h)` is smaller than their real `sizeHint()` (or wrapped `heightForWidth()`), without shrinking intentionally larger dialogs or bloating compact unresized dialogs.
  - Clamps expanded dialogs cleanly to 90% of the active monitor's available work area, relaxes oversized `minimumSize()` constraints on 720p/150% DPI screens, keeps outer window frames inside monitor bounds so title bars and edges stay reachable, and automatically wraps tall overflowing non-scrolling `QVBoxLayout` dialog bodies in a borderless `QScrollArea` (keeping OK/Cancel button rows pinned at the bottom).

## v3.13.4-beta
- **Added — Non-Blocking WordPress Pre-Flight Checklist (`plugins/wordpress/wp_preflight.py`)**:
  - Runs a fast check before WordPress uploads that stays completely invisible when everything is already configured, and only prompts when commonly missed items are detected: missing MP3 ID3 tags / Show Preset or cover art, optional featured images (softly worded and non-mandatory), unrenamed generic speaker labels (`Speaker 1`, `Speaker 2`), `Save local MP3 copy` left on `None (upload only)` when uploading audio, and newly created posts set to **Publish Immediately** instead of **Draft**.
  - Includes one-click fix buttons (**Edit ID3 Tags...**, **Go to Media Tab**, **Rename Speakers...**, **Save Local Copy**, **Switch to Draft**), a **Publish Anyway** button, and a **Don't show pre-flight checks again** option (toggleable anytime in **WordPress Settings**), fully localized in English and Spanish.
- **Added — Optional Custom MP3 Filename for WordPress Uploads & Local Copies**:
  - Added an optional per-post **MP3 Filename** field under **Media → Audio & Media Attachments** in the WordPress export tab (leave blank to generate automatically from the post title). Applies consistently to both the WordPress Media Library upload and the saved local `Exports/` MP3 copy, with automatic `.mp3` normalization, path-traversal sanitization, and batch collision deduplication.

## v3.13.3
- **Fixed — WordPress MP3 Uploads & Local Copies Now Embed Project ID3 Tags, Artwork & Chapters**:
  - WordPress audio exports now embed your project's ID3 metadata (title, artist, show/album, year, genre, cover art) and full-episode ID3v2.3 chapter markers into prepared `.mp3` files before saving local `Exports/` copies and uploading to WordPress—including lossless pass-through `.mp3` uploads (via a temporary copy so your original source file on disk is never modified).

## v3.13.2
- **Added — Story Builder ↔ REAPER Processed Audio Round-Trip (No Re-Transcription)**:
  - **Story Builder Render & Return (`Alt+Shift+R`)**: Exporting a Story Builder sequence to REAPER now pre-configures the render destination (`Media/<project>_reaper_processed`), and running **Render & Return Audio to RTVS** (`Alt+Shift+R`) in REAPER exports your processed mix along with every dialogue clip's timeline position. Switching back to Story Builder automatically detects the render and offers to create and open a Standard View project backed by the processed audio with all transcript text, word-level timestamps, and speaker labels already aligned—no re-transcription or speaker re-labeling needed.
  - **Story Builder Source Audio Auto-Sync**: If you process a full-length source recording in REAPER via Standard View's **Render & Return** (noise reduction, EQ, compression), Story Builder now automatically detects that the underlying source project's audio changed and offers a one-click, undoable relink so all Story Builder clips immediately use the cleaned audio. Also available on demand via right-click → **Sync Updated Audio from Source Project** in the Source Bin.

## v3.13.1
- **Added — Configurable MP3 Export Bitrate & Presets (`Preferences → Audio Settings` & Story Builder)**:
  - **Global Default MP3 Export Quality (128 kbps CBR)**: Added an **Export Audio Quality** section under **Settings → Preferences... → Audio Settings** defaulting to **128 kbps CBR (Recommended)**, with presets covering spoken-word and broadcast music needs (`64 kbps CBR (Mono - Voice)`, `96 kbps CBR (Mono - News / Talk)`, `128 kbps CBR (Recommended)`, `192 kbps CBR (High / Music)`, and `256 kbps CBR (Broadcast Master)`), wired into **Save as Custom Defaults** and **Restore Defaults**.
  - **Unified Podcast-Safe CBR Across All Exporters**: Routed Local Files MP3 exports (replacing `-q:a 2` VBR with podcast-safe CBR to prevent player scrubbing drift), WordPress audio exports (replacing hardcoded `192k` while keeping lossless pass-through for unmodified Full Episode `.mp3` uploads with no fades/clipping), and Story Builder MP3 exports through a shared MP3 codec helper (`export/mp3_quality.py`).
  - **Story Builder Per-Export MP3 Quality Picker**: Added a compact **MP3 Quality** dropdown inside Story Builder's **Export Story** dialog (pre-filled from your Preferences default and shown only when exporting to MP3 or Standard Project MP3), complete with English/Spanish UI localization.

## v3.13.0
- **Stable Release — Major Broadcast Workflow, Story Builder, REAPER & WordPress Milestone**: Promotes the `v3.12.x` beta cycle (including Story Builder narration timing/styling, generic DAW/NLE exports & optional REAPER integration, REAPER Ripple Editing & word-level Dock highlighting, speaker-filtered Find & Replace, search-to-playhead sync, story-scoped speaker detection, background auto-saves, WordPress draft date preservation, local MP3 export copies, and Gutenberg-valid WordPress blocks) to **v3.13.0 Stable**.
- **Fixed — Manual Save & Exit Flush Reliability During Background Auto-Save**: Fixed a race condition where pressing `Ctrl+S` or closing the app while a background auto-save was still finishing could silently skip the forced save; waiting for the background save now clears the in-progress lock cleanly and ignores stale completion callbacks.
- **Fixed — Spanish UI Localization on WordPress Export Summary & Search Tooltip**: Localized the **Open Exports Folder** WordPress export completion dialogs and aligned the Spanish translation for the inline transcript search box tooltip.

## v3.12.119-beta
- **Improved — Usability & Workflow Ergonomics Polish**:
  - **Inline Find Box `Esc`-to-Timeline Focus (Standard View)**: Pressing `Esc` in Standard View's inline transcript search box now cleanly clears focus and returns you to the transcript (or timeline while in Edit Mode) so pressing `Space` immediately toggles playback instead of typing into the search box.
  - **One-Click "Open Exports Folder" on WordPress Export Completion**: Whenever local MP3 copies are saved during a WordPress export, the completion dialog now includes an **Open Exports Folder** button for instant access to `<project>/Exports/`.
  - **Click-to-Seek on WordPress Export Story List**: Double-clicking a story in the WordPress export list (or in the shared Unified Export story selector sidebar) or clicking the new **Jump to Start** button moves the main timeline playhead directly to that story's start time for fast spot-checks before publishing.
  - **Auto-Prepopulate `Ctrl+F` / `Ctrl+H` with Selected Transcript Text**: Highlighting text in Standard View or Story Builder and opening **Find and Replace** (or Story Builder's inline find bar) now pre-fills the **Find** field with your active selection, taking priority over stale inline search text.

## v3.12.118-beta
- **Fixed — WordPress "Unexpected or Invalid Content" Block Warning**: Wrapped the blue **Leer en Español / Read in English** expandable accordion and parent-episode notice in WordPress Custom HTML blocks (and updated episode table-of-contents headings and lists to match modern WordPress block markup), preserving the exact visual styling while eliminating the *"Block contains unexpected or invalid content"* warning in the WordPress Block Editor.
- **Improved — Search-to-Playhead Sync (`Ctrl+F` & Inline Find Box)**: Navigating transcript search matches in Standard View and Story Builder now moves the timeline playhead and time readout to the matched word's timestamp without auto-starting playback—syncing immediately while paused, and skipping per-keystroke seeks during active playback until you explicitly step with **Enter**, **Find Next**, or **Find Prev**.

## v3.12.117-beta
- **Fixed — WordPress Draft Publication Date Preservation**: WordPress exports now send the matching UTC timestamp alongside the local publication date when creating or updating drafts, so publishing a draft in WordPress keeps the date you assigned instead of resetting it to the current date and time.
- **Added — Save Local MP3 Copy During WordPress Export**: Added a **Save local MP3 copy** dropdown (`None (upload only)`, `Full Episode only`, `Individual Stories only`, or `Full Episode & Stories`) under the WordPress export audio options. When enabled, RTVS3 saves copies of the exported MP3 files directly into your project's `Exports` folder without re-encoding.

## v3.12.116-beta
- **Fixed — Crash & Freeze When Editing Story Titles After Reopening a Project**: Fixed an error where restoring a saved project's selected story stored the selection as a set instead of a list, causing a crash-recovery snapshot write on every keystroke when editing a story title in the WordPress tab (or updating story duration, fades, metadata, or excerpts) before clicking a story in the list.

## v3.12.115-beta
- **Improved — UI Responsiveness, Faster Spacebar Playback & Background Auto-Saves**:
  - **Non-Blocking Auto-Saves & Recovery Backups**: Moved debounced project saves (gzip compression, disk writes, and `.rtvs.backup` copies) off the main UI thread so adjusting story boundaries on large or translated episodes stays completely responsive while still flushing synchronously on manual Save (`Ctrl+S`) and app exit.
  - **Snappier Spacebar Play/Pause**: Story Builder now suspends and instantly resumes its audio stream on Spacebar pause/play (with a smaller ~100ms audio buffer for faster seeks), and Standard View skips redundant playback-rate resets when the speed hasn't changed.
  - **Smooth Window Resizing**: Debounced timeline waveform buffer rebuilds (smoothly stretching the cached waveform while dragging and sharpening right after you release) so dragging window edges no longer stutters.
  - **Non-Blocking Focus Return & Faster Story Builder Painting**: Moved the REAPER processed-audio folder scan off the UI thread when switching back to RTVS3 (preventing stalls on network drives) and limited Story Builder script repaint loops strictly to visible on-screen paragraphs.
- **Added — Story-Scoped Speaker Detection & Ambient Burst Smoothing**:
  - **Story-Scoped Speaker Clustering (Default On)**: When stories are present (or when both **Detect Stories** and **Detect Speakers** are selected in **Run Processing**, which now automatically runs story detection first), speaker clustering runs independently within each story so guests from earlier stories cannot bleed into noisy or ambient-sound stories—while still automatically linking recurring show hosts across stories.
  - **Full-File Fallback & Adjustable Preference**: If you transcribe and detect speakers without segmenting stories, speaker detection runs across the entire audio file as usual. You can toggle **Scope speaker detection to individual stories when stories exist** anytime under **Settings → Preferences... → Detection & Speakers**.
  - **2-Fragment Ambient Burst Smoothing**: Added a second smoothing pass to absorb brief (`<= 1.5s`) two-fragment mid-sentence speaker flips caused by background music swells or SFX.

## v3.12.114-beta
- **Added — Speaker-Filtered Find & Replace (Standard View & Story Builder)**:
  - Added a checkable **Speaker** dropdown (`All Speakers` plus all detected/renamed speakers in the project) inside **Find and Replace** (`Ctrl+F` / `Ctrl+H`).
  - Select one or multiple speakers to scope **Find Next**, **Find Prev**, live match counts/highlights, **Replace**, and **Replace All** strictly to words spoken by those speakers—while leaving other speakers' dialogue and speaker header labels untouched.

## v3.12.113-beta
- **Improved — REAPER Ripple Editing Support for Pasting Clips (`Alt+Shift+V`)**: Pasting a copied clip from RTVS3 into REAPER (via `Alt+Shift+V` or the REAPER Transcript & Story Companion Dock) now respects REAPER's active Ripple Editing mode:
  - **Ripple Off**: Places the clip at the edit cursor without shifting existing items.
  - **Ripple Editing Per-Track**: Splits any item under the edit cursor on the target track and shifts downstream items on that track forward by the clip's duration.
  - **Ripple Editing All-Tracks**: Splits any straddling items and shifts downstream items across all tracks—plus project markers and regions—forward by the clip's duration, all wrapped in a single REAPER undo step (`Ctrl+Z`).
  - *(Note: Re-run **Install REAPER Lua Scripts...** once after updating so REAPER receives the updated companion script.)*

## v3.12.112-beta
- **Added — Unrecorded Narration Timing & Visual Styling (Story Builder)**:
  - **Live Estimated Duration & Word Count**: Every unrecorded narration section in Story Builder now displays its estimated spoken length and word count inline on the header (e.g., `Narration (Unrecorded) · ~14s (35 words @ 150 WPM)`), updates live in the Clip Inspector bar while typing, and shows a recorded-audio vs. estimated-narration breakdown in the **Total Runtime** tooltip.
  - **Distinct Visual Styling (Editor, Copy/Paste, `.docx` & `.pdf` Export)**: Unrecorded narration blocks are styled with a subtle tinted card, a solid left accent bar, and a readable green text color across Story Builder (Dark, Light, and High-Contrast themes), rich-text clipboard copy/paste into Google Docs or Microsoft Word, and `.docx` / `.pdf` broadcast script exports (including `[NARRATION — UNRECORDED]` headers with estimated duration and word count) — while leaving **Bold**, **Italic**, and **Highlights** free for vocal emphasis cues.
  - **Fixed — Spanish User Guide Header Button Width**: Fixed minor text clipping on the *Abrir en navegador web* button in the Spanish User Guide dialog.
  - **Adjustable Reading Pace in Preferences**: Refined **Narration reading pace (WPM)** under **Preferences → Story Builder** (60–300 WPM, default 150 WPM) so changing your reading pace immediately recalculates all narration estimates and total story runtime.
- **Improved — Generic `DAW / NLE` Menu & Optional REAPER Integration**:
  - Renamed Story Builder's header dropdown from **REAPER** to **DAW / NLE**, adding direct **Export FCPXML (DaVinci Resolve / Final Cut)...** and **Export EDL (Premiere / Audition / Pro Tools)...** shortcuts alongside the REAPER round-trip actions.
  - Added **Show REAPER integration in menus and toolbars** under **Preferences → External Audio & Video Editors** (enabled by default) so non-REAPER users can cleanly hide REAPER-specific commands across Standard View and Story Builder while keeping `.fcpxml` and `.edl` timeline exports accessible.
  - Updated the English and Spanish **Story Builder** and **REAPER & DAW Integration** User Guides (including offline embedded guides).

## v3.12.111-beta
- **Added — Context-Aware Multi-Window Exit (`Close Window` & `Exit (Close All Windows)`)**:
  - When a single RTVS3 window is open, the **File** menu stays clean with **Exit** (`Ctrl+Q`).
  - When two or more RTVS3 windows are open, the **File** menu automatically shows **Close Window** (`Ctrl+Shift+W`, closing only the active window) right above **Exit (Close All Windows)** (`Ctrl+Q`, gracefully closing every open window while letting each window bring itself forward to prompt for unsaved changes or active jobs).
  - Rebound **Regenerate Waveform** to `Ctrl+Alt+Shift+W` so `Ctrl+Shift+W` matches standard desktop conventions for closing a window (all shortcuts remain customizable in **Customize Keyboard Shortcuts**, localized in English and Spanish).

## v3.12.110-beta
- **Improved — Streamlined Story Builder Header Bar**: Consolidated the top bar into clean **Export** (*Export Story...*, *Export to Standard Project...*) and **REAPER** (*Send to REAPER*, *Push*, *Pull*, *Live Playhead Sync*, *Install REAPER Lua Scripts...*) dropdown menus, removed the redundant *Paste Clip* button, and auto-hid *Relink Media...* unless media files are actually missing so the bar stays on a single clean row even when tiled side-by-side.
- **Added — Real-Time Word-Level Highlighting, Spacebar Transport & Follow Playhead in REAPER Transcript Dock**: Added live word-by-word highlighting on the active spoken segment, a **Follow Playhead** auto-scroll toggle, Spacebar Play/Pause while the Dock is focused (preserving Space in the search box), and immediate playback seeking when clicking **Jump** during active REAPER playback (working on both full episodes and rearranged Story Builder cuts).
- **Fixed — In-App Diagnostics Hygiene**: Marked the internal menu-bar structural check as developer-only so end users only see runtime system diagnostics, and fixed its mock-window word-count flag.

## v3.12.109-beta
- **Added — Tools → REAPER Sync Menu, Editable Shortcuts & Pull Polish**:
  - **Tools → REAPER Sync Submenu**: Added **REAPER Sync** under the main **Tools** menu so you can toggle Live Playhead Sync, push/pull dialogue cuts in Story Builder, or install/update the REAPER Lua scripts directly from either Standard View or Story Builder.
  - **Editable Shortcuts for New Features**: Added customizable keyboard shortcuts in **Customize Keyboard Shortcuts** for **Replace Audio File (`Alt+Shift+A`)**, **Revert to Original Audio (`Alt+Shift+O`)**, **Push Dialogue Update to REAPER (`Alt+Shift+U`)**, **Pull Editorial Cut from REAPER (`Alt+Shift+B`)**, and **Toggle Live Playhead Sync (`Alt+Shift+L`)**.
  - **Clear ON/OFF Sync Indicators**: Highlighted Story Builder's **REAPER Sync** button in green when Live Playhead Sync is active, and added native toolbar toggle state plus brief ON/OFF cursor tooltips in REAPER's `Alt+Shift+L` script.
  - **Faster & Cleaner Editorial Pull**: Cached source project transcripts in memory across explicit pulls, added a wait cursor and deferred preview rendering so network-share projects stay responsive, preserved clip fades and mute states across pulls, prevented pulling cuts from a different REAPER project tab, and marked adjacent same-speaker split clips as inline continuations so deleting words in REAPER no longer introduces spurious paragraph line breaks.
  - **Fixed — Reliability & Stability Sweep**: Fixed FFmpeg fallback decoding in automatic story detection for video/container files, preserved video preview playback on quiet normalized videos, fixed Discard/Cancel exit handling when the Speaker Manager window is open, fixed Story Builder transcript index export for the REAPER Dock, fixed `Alt+Shift+5` strikethrough routing and first-word comment preservation in Story Builder, fixed dialog worker disconnect/teardown races in Manage AI Models, Diagnostics, and Updater, prevented false translation errors on teardown, and hardened batch translation handling, audio normalization temp files, and speaker clustering against invalid embeddings.

## v3.12.108-beta
- **Added — REAPER Processed Audio Round-Trip & Safe Default Shortcuts**:
  - **Pre-Configured REAPER Render Target**: Sending a Standard View project to REAPER now pre-configures the companion `.rpp` project to render 24-bit WAV audio directly into your project's `Media/` folder (`<stem>_reaper_processed`) across the exact source duration, so REAPER's **File → Render...** works out of the box.
  - **One-Click Return to RTVS**: Added a **Render & Return Audio to RTVS** button to the REAPER Transcript Dock and a standalone REAPER script action (no REAPER extensions required) that renders your processed audio and notifies RTVS3 automatically.
  - **Automatic Non-Blocking Detection on Return**: Switching back to RTVS3 automatically detects newly rendered REAPER audio matching the open project and offers a one-click non-destructive swap (keeping your transcript, timestamps, speaker labels, and stories intact) with duration-drift protection and project identity verification so stale or other-project renders are never misapplied.
  - **Automatic REAPER Action Registration & Non-Overwriting Shortcuts**: Installing the REAPER Companion Scripts now backs up your REAPER keymap, registers the scripts in REAPER's Action List, and assigns intuitive `Alt+Shift+<Letter>` shortcuts (`Alt+Shift+R`, `D`, `V`, `B`, `U`, `L`) strictly without overwriting any REAPER factory defaults or custom user bindings—leaving conflicts unassigned and summarizing them clearly.
  - **Updated Bilingual User Guides**: Updated the English and Spanish REAPER & DAW Integration guides (and embedded offline guides) covering processed audio round-trip workflows, non-destructive audio replacement, and safe shortcut setup.

## v3.12.107-beta
- **Added — Non-Destructive Replace Audio File & Revert to Original Audio (Standard View)**:
  - Added **Tools → Replace Audio File (Keep Transcript & Stories)...** and **Tools → Revert to Original Audio** so you can swap a project's audio with a processed render (e.g., from REAPER, Audition, iZotope RX, or Audacity) while keeping all transcript words, speaker labels, comments, stories, and metadata intact.
  - Preserves a link to your original media file inside the `.rtvs` project for one-click revert, releases active media player handles cleanly before swapping, and regenerates the waveform automatically.
  - **Video-Source Protection**: When replacing audio on a video project (`.mp4`, `.mov`, `.mkv`, etc.), RTVS3 automatically muxes your processed audio with the original video stream (lossless video stream copy) into a new sibling video file so video preview, thumbnails, frame grabs, and YouTube/WordPress exports continue working seamlessly.
  - **Duration & Readability Safeguards**: Validates candidate files before swapping—applying seamlessly within `0.15 s` tolerance, warning on minor `0.15–2.0 s` reverb/limiter tails, and flagging large `> 2.0 s` timing drifts before modifying the project—with full English and Spanish menu localization.

## v3.12.106-beta
- **Improved — Left-Aligned Status-Bar Word Count Readout**: Moved the clickable live word count readout to the left side of the bottom status bar (directly beneath the transcript in Standard View and script in Story Builder), with status messages displayed cleanly to its right so the readout stays visible at all times.

## v3.12.105-beta
- **Improved — Story Builder Selection-Aware Clip Seam Priority**: When a clip is selected on the Story Builder timeline, dragging its left or right border now prioritizes that clip's own edges across the seam so extending a clip leftward never accidentally trims the preceding clip, with a softer translucent extension preview overlay.
- **Improved — Media, Waveform & Speaker Detection Performance & Thread Safety**:
  - Added odd-byte alignment carryover and clean pipe/thread teardown on cancellation in waveform generation so partial pipe reads never abort waveform rendering.
  - Cached compliant loudness-probe results so media that does not need normalization is not repeatedly re-probed during load, waveform refresh, and speaker detection.
  - Replaced the quadratic transcript-to-window embedding assignment loop after speaker detection with a linear sorted-window sweep for much faster completion on multi-hour episodes, added a re-entrancy guard against accidental double-clicks when starting speaker detection, and synchronized worker JSON progress output under a thread lock.
  - Updated automatic story detection to use the bundled FFmpeg binary and honor cancellation, and prevented stale thumbnail workers from painting onto document-only sessions.
- **Fixed — Cache Protection, Model Cleanup, Glossary, Backup & Plugin Dialog Teardown**:
  - Protected actively open video project thumbnail caches during **Clear Temporary Cache...** and included legacy top-level waveform peak cache files in cleanup.
  - Fixed closing **Manage AI Models** during model removal so background cleanup threads exit promptly without freezing or leaking.
  - Fixed **Backup & Restore** to update the in-memory glossary immediately on restore; fixed **Custom Vocabulary / Glossary** new-row editing under active sorting, atomic export writes, and case-sensitive import deduplication.
  - Ensured **Plugins Manager** and **Browse GitHub Plugins** disconnect completion signals when closed mid-operation, synchronized the **View** menu when loading Story Builder projects, and fixed voice-profile speaker label lookup.

## v3.12.104-beta
- **Improved — Story Builder Editing, Waveform Reordering & Performance**:
  - Reordering clips via drag-and-drop or `Alt+Up`/`Alt+Down` now immediately reorders the displayed waveform peaks without waiting for re-rendering.
  - Fixed Story Builder clip-edge extension waveform previews so ghost extension peaks and adjacent-clip clamps display reliably.
  - Fixed `Alt+W` (**Correct Word(s)...**) so it only triggers when the script editor is focused (not while typing in title, search, or speaker fields) and automatically shifts subsequent formatting highlights and producer comment positions when replacement text changes length.
  - Fixed manual paragraph breaks (`Enter`) on inline pause badges and continuation clips, prevented duplicate producer comments when splitting audio clips, and resolved `Esc` shortcut ambiguity in Story Builder.
  - Reduced UI lag on long transcripts by caching display settings during script repaints, debouncing live waveform-to-text selection mirroring during drags, and debouncing speaker-label edits.
  - Included muted clip time slots in Story Builder's total broadcast runtime under **Word Count & Timing...** so it matches the timeline duration.
- **Improved — Core UI Menus, Shortcuts & Timeline Reliability**:
  - Fixed menu actions (**Preferences**, **Export Project Archive**, **Auto-Detect Stories**, **Regenerate Video Thumbnails**, and **User Guide**) so Qt's internal menu toggle state is never passed as a dialog argument.
  - Updated timeline focus-loss, hide, and `Esc` handling to cancel any active edge-trim, range-selection, fade, or pan drag cleanly, and throttled Story Builder edge-trim dragging to 60 FPS.
  - Updated Standard View Edit Mode typing to refresh the live status-bar word count, allowed `Shift++` zoom-in when the timeline is unfocused, preserved inline text `Ctrl+Z`/`Ctrl+Y` inside story title/time fields before falling through to project undo, and clamped story selection indices after undoing/redoing story edits.
- **Fixed — Export Dialog, Story Slicing, DOCX & Subtitle Hygiene**:
  - Ensured embedded export plugin tabs stay open until the Export dialog finishes reading export settings.
  - Clipped exported story transcripts and subtitles strictly to each story's start/end boundaries so out-of-range words no longer leak into individual story exports.
  - Prevented orphaned comments and stripped illegal XML control characters in `.docx` exports, and collapsed blank lines / escaped `-->` in `.srt`/`.vtt` subtitles.

## v3.12.103-beta
- **Fixed — Story Builder Mute & Fade Preservation During Script Editing**: Editing text in the Story Builder script editor no longer unmutes muted clips or clears per-clip fade-in/fade-out durations and curves.
- **Fixed — Muted Clips in Story Builder Exports**: Muted Story Builder clips now export as muted items in REAPER timelines and are excluded from audible EDL/FCPXML tracks and printable DOCX/PDF/plain-text broadcast scripts.
- **Fixed — Voice Profile Matching Crash**: Fixed an error that interrupted voice profile matching when *"add matched audio sample(s)"* was checked.
- **Fixed — Transcript & Story Undo Consistency**: Undoing a transcript text edit in Standard View no longer reverts story segment edits made in between.
- **Fixed — Project Loading, Pipeline Restart & Window Close Safeguards**: Validating a project file before opening no longer alters the currently open transcript if loading fails or is cancelled; malformed speaker override keys no longer interrupt loading; restarting transcription cleanly resets transcript state; and cancelling a window close while background tasks are stopping no longer leaves auto-save or single-instance window handoff disabled.
- **Fixed — WordPress Redirect Security & Embedded Dialog Cleanup**: Routed WordPress connection tests, category/author lookups, canonical URL discovery, and raw media uploads through safe redirect handling that prevents cross-domain credential leakage and POST-to-GET downgrades; ensured Story Metadata and Preferences dialogs cleanly shut down embedded WordPress background workers when closed.
- **Fixed — Frozen Installer Packaging Parity**: Added missing network and lazily loaded dialog modules (`Word Count & Timing`, `Story Metadata`, `Clear / Purge Project Data`) to the frozen installer packaging list.

## v3.12.102-beta
- **Added — Story Builder Direct Timeline Clip Drag-to-Reorder with Live Ghost & Transcript Preview**: Drag any clip's top label strip on the Story Builder waveform timeline (or hold `Alt` and drag anywhere on the clip) to reorder clips directly in the story sequence. While dragging, a semi-transparent ghost copy of the clip's waveform follows your cursor, a blue vertical insertion indicator snaps to the target drop point (with gentle edge auto-scroll when zoomed in), and the transcript panel mirrors the pending move with a dimmed source clip and horizontal insertion bar. Pressing `Esc` or switching focus cancels cleanly, edge-trim handles automatically adapt on narrow clips, and releasing commits the move in a single undoable step.
- **Fixed — "Edit Full Transcript in Story Builder" Launch Progress Indicator**: The progress bar and busy status message in the parent window now stay active until the new Story Builder window has actually loaded the transcript (with a 15-second safety timeout), rather than stopping early after a fixed 1.2-second timer.
- **Updated — English & Spanish User Guides**: Updated the built-in and Markdown English and Spanish User Guides (Story Builder workflow and Getting Started guides) to document all recent Story Builder editing ergonomics, customizable DAW navigation and playback shortcuts, automatic cut crossfades, Mute Clip, timeline drag-to-reorder, and Word Count & Timing.

## v3.12.101-beta
- **Added — Story Builder True Cut Clip (`Ctrl+X`)**: Pressing `Ctrl+X` (or choosing **Cut** / **Cut Clip** from the transcript or timeline right-click menu) now copies the full audio clip payload alongside formatted rich HTML and plain text to the clipboard while cleanly removing or soft-cutting the selection in a single undoable step—so cutting and pasting quotes or clips inside Story Builder preserves audio timing, speaker labels, and formatting, while pasting into Word or Google Docs retains clean light-mode text.
- **Added — Story Builder Move Clip Earlier / Later (`Alt+Up` / `Alt+Down`)**: Added customizable keyboard shortcuts and context-menu actions (**Move Clip Earlier** / **Move Clip Later**) in both the script editor and waveform timeline to reorder audio, narration, and silence clips across the story sequence (automatically skipping over hidden deleted cuts and keeping the moved clip selected for consecutive moves), with single-keystroke Undo/Redo and English/Spanish localization.

## v3.12.100-beta
- **Added — Word Count & Timing (Standard View & Story Builder)**:
  - Added a live, clickable word count indicator in the bottom status bar (enabled by default, toggleable anytime via **View → Show Word Count**). At rest it displays total active words (avoiding duplicating runtime already shown above); whenever you highlight text, it automatically expands to show the selected word count alongside its exact spoken audio duration (or estimated read time for written narration).
  - Added a **Tools → Word Count & Timing...** dialog (`Ctrl+Shift+M`, customizable in **Customize Keyboard Shortcuts**) showing selection details, full transcript or Story Builder script breakdowns (Audio Clips, Written Narration read time, Inserted Silence, excluded Muted Clips and Deleted Cuts), a per-speaker breakdown table with word share percentages, and a one-click **Copy Summary** button, with full English and Spanish localization.

## v3.12.99-beta
- **Fixed — Story Builder "Correct Word(s)" Default Shortcut (`Alt+W`)**: Changed the default shortcut for **Correct Word(s)...** from `Alt+E` to `Alt+W` so it no longer conflicts with Windows' native `Alt+E` mnemonic for the top **Edit** menu.

## v3.12.98-beta
- **Fixed — Story Builder Word Highlight Lagging One Word Behind Cursor**: Tightened active-word timestamp matching so clicking a word in the Story Builder transcript highlights that exact word rather than matching the previous word's trailing 50 ms tolerance window, and ensured right-clicking a word with **Correct Word(s)...** targets the clicked word directly even without a prior left-click.

## v3.12.97-beta
- **Improved — Reorganized Tools Menu Grouping**: Grouped the **Tools** menu into four clearer functional sections: (1) **Processing Pipeline** (including **Batch Processing...**), (2) **Workspace Handoff** (**Edit Full Transcript in Story Builder** / **Export to Standard Project...**), (3) **Speakers, Audio & Metadata** (**Voice Profile Tools**, **Normalize Audio Loudness...**, **ID3 Tag Editor...**), and (4) **Maintenance & Extensions** (**Media & Cache Maintenance**, **Manage Plugins & Add-ons...**).

## v3.12.96-beta
- **Added — Story Builder "Correct Word(s)" Text Fix (Preserves Audio Timing)**: Added a dedicated **Correct Word(s)...** action (`Alt+E` or right-click menu) in Story Builder so fixing misspelled names or punctuation updates displayed transcript text without splitting the clip or disturbing audio timing, with full single-keystroke Undo support.
- **Improved — Manual Paragraph Break (`Enter`) vs. Audio Split / Narration Break (`Ctrl+Enter`)**: Pressing `Enter` inside spoken text in Story Builder now inserts a visual paragraph break without splitting the speaker turn or creating an extra timeline seam (matching Standard View), while `Ctrl+Enter` explicitly splits the audio clip and inserts a blank Narration/Script line. Both actions are customizable in **Customize Keyboard Shortcuts**.

## v3.12.95-beta
- **Improved — Continuous Mirrored Highlight Spans in Story Builder**: Dragging a time range on the Story Builder waveform now merges contiguous matched words within each paragraph into a single continuous highlight bar (bridging the spaces between words) for visual parity with selecting text directly in the transcript.

## v3.12.94-beta
- **Added — Live Text-to-Waveform Selection Mirroring in Story Builder**: Highlighting words in the Story Builder transcript now shades the exact corresponding time span on the waveform timeline so breaths and syllable boundaries are immediately visible before cutting, and dragging a time selection on the waveform softly highlights and scrolls to the matching words in the transcript.

## v3.12.93-beta
- **Added — Story Builder DAW Navigation & Loop Playback Shortcuts**: Added customizable keyboard shortcuts for **Jump to Previous / Next Edit Point** (`Alt+Left` / `Alt+Right`), **Toggle Loop Playback** (`Ctrl+L`), **Jump to Story Start / End** (`Ctrl+Home` / `Ctrl+End`, plus `Home` / `End` when the timeline is focused), and **Zoom Timeline to Fit Story** (`Ctrl+Shift+0`, plus `0` on the focused timeline).
- **Improved — Automatic Equal-Power Short Crossfades at Cuts (Enabled by Default)**: Added an **Apply automatic short crossfades at cuts** toggle (enabled by default at 15 ms) in **Preferences → Story Builder** with Spanish localization and Reset support, upgraded boundary micro-fades to smooth equal-power curves to eliminate clicks and pops across cuts.
- **Added — Non-Destructive Mute Clip & Consistent Delete / Replace-with-Silence Shortcuts**: Added a **Mute Clip / Unmute Clip** toggle (`Alt+M`, `M` on the focused timeline, and right-click menu) that silences a clip in preview and export while keeping its timeline slot intact with dimmed `[Muted]` styling, and standardized **Shift+Delete** (`Ctrl+Shift+Delete` globally) to replace selected words or clips with matching-duration silence across both the script editor and timeline.

## v3.12.92-beta
- **Added — Independent Story Builder Windows on Windows**: Closing the parent Standard View window no longer closes open Story Builder or secondary application windows; spawned windows now break cleanly out of the parent's Windows Job Object (with automatic fallback in restricted environments).
- **Added — Story Builder Source File Name Indicators & `Display` Menu Toggle**: Added **Show Source File Names** to Story Builder's `Display` menu (automatically enabled when a story uses two or more source audio files under the default `Auto` preference), displaying middle-elided source filenames in transcript headers across Dark, Light, and High-Contrast themes as well as in copied text.
- **Added — Rich HTML Copy/Paste Parity in Story Builder**: Copying selected text in Story Builder now emits clean light-mode HTML alongside plain text and clip data—preserving bold/italic/underline/highlight formatting, speaker label colors, muted timestamps, and respecting your preferences for copied deleted text, timestamp basis, and source file names when pasting into Word or Google Docs.

## v3.12.91-beta
- **Improved — Story Builder Paragraph Timestamps Match Standard View**:
  - Same-speaker continuation paragraphs in Story Builder now display clickable paragraph-start timestamps above each paragraph (without repeating the speaker name), seeking playback directly to that paragraph's start position.
  - Paragraph timestamps now match Standard View's clean `MM:SS` / `HH:MM:SS` format without square brackets, use bold theme-aware styling, and automatically follow the *View → Transcript* and *Preferences* toggles for **Show Timestamps**, **Show Milliseconds in Timestamps**, **Show Speaker Labels**, and **Colorize Speaker Labels**.

## v3.12.90-beta
- **Improved — Story Builder Paragraph Breaks Match Standard View**:
  - Opening a full transcript in Story Builder now carries over your manual paragraph breaks, speaker assignments (including unassigned continuation segments), and segments without word-level timestamps so paragraphs break in the same places as in Standard View.
  - Story Builder now uses the project's live paragraph word-count threshold, silence threshold, and transcript language for automatic paragraph breaks, and looks ahead across consecutive same-speaker clips to avoid awkward short orphan lines.
- **Added — Story Builder Copy, Paste & Source Attribution Preferences**:
  - Added a new **Copy, Paste & Source Attribution** section in *Preferences → Story Builder* (in both English and Spanish, with full Reset support) so you can configure how deleted cuts are handled when copying text, whether copied timestamps follow the current view, assembled story time, original source time, or both, and when source file names should be shown on multi-file stories.

## v3.12.89-beta
- **Fixed — Story Builder Duplicate `clip.id` on Mid-Clip Soft-Cut Deletion Breaking Click-to-Seek & Word Highlighting (`assembly/script_editor.py`, `assembly/canvas_widget.py`)**:
  - Added `StoryScriptDocumentEdit.ensure_unique_clip_ids()` and applied it in `delete_selection_as_soft_cut()`, `reconcile_to_clips()`, and `set_project()`, eliminating duplicate `clip.id` collisions between the left and right halves of a clip split around struck-through/deleted words (which previously overwrote `_preview_offset_map` / `_clip_eff_start_map`, broke click-to-seek before and after the cut, and caused live word highlighting to jump back to earlier words).
  - Cleared any active timeline selection in `_on_word_clicked()` so `Ctrl+Space` plays from the newly clicked word, and kept `_clip_eff_start_map` synced immediately on `_on_document_reconciled()`.

## v3.12.88-beta
- **Fixed — Duplicate WordPress Settings Dialog Lifecycle Methods (`plugins/wordpress/client.py`, `plugins/wordpress/manifest.json`)**:
  - Removed duplicated `_cleanup_workers()` and `closeEvent()` method definitions in `WordPressSettingsDialog` and synchronized the WordPress plugin manifest version to `3.12.88-beta`.
- **Docs — Environment-Specific Audit Scope (`AGENTS.md`)**:
  - Updated Section 9 to clarify that the 4-stage deep audit playbook (`scripts/perf_reliability_audit_playbook.md`) is for local desktop Antigravity runs, while headless AI Studio sessions run the static pre-flight/AST audit subset.

## v3.12.87-beta
- **Added — Save Prompt for New Story Builder Projects & Story Builder Auto-Save Fix (`assembly/preferences.py`, `project_lifecycle.py`, `playback_preferences.py`, `diagnostics/audit_coverage_tests.py`)**:
  - Added `resolve_story_builder_default_save_path()` so Save dialogs for new or unsaved Story Builder projects default to the parent `.rtvs` project's folder (or parent media folder, then default save directory) with a suffixed filename (`<Parent>_edit.rtvs`, incrementing `_2`, `_3` if already taken).
  - Scheduled a Save dialog automatically when creating a new Story Builder project (*File → New Story Builder Project*, *Edit Full Transcript in Story Builder* same-window or new-window handoff, and side-by-side Story Builder windows), and synchronized `story_builder_workspace._project_base_dir` upon saving.
  - Fixed `trigger_auto_save()` in `playback_preferences.py` so saved Story Builder projects (`audio_file=None`) write periodic `.autosave` recovery snapshots when dirty.
  - Added regression checks for parent-folder/media-folder/blank path resolution, unique filename numbering, and Story Builder `.autosave` snapshots.

## v3.12.86-beta
- **Added — Inline Speaker & Clip Labels on Story Builder Timeline (`timeline_painter.py`, `diagnostics/audit_coverage_tests.py`)**:
  - Rendered compact, elided inline speaker/clip label badges (`Speaker 1`, `Audio / Music`, `Nat Sound`, `Silence (...)`) inside the top-left corner of single-lane Story Builder timeline blocks, respecting fade handles, theme tokens, and narrow-clip zoom thresholds without adding multi-track clutter.
  - Added `resolve_story_builder_clip_label()` and regression coverage in `diagnostics/audit_coverage_tests.py`.

## v3.12.85-beta
- **Improved — Unsaved Story Builder "Send to REAPER" Folder Fallback (`reaper_launcher.py`, `export_dialogs.py`, `reaper_send_dialog.py`, `diagnostics/editor_guides_and_daw_tests.py`)**:
  - Added `infer_assembly_fallback_dir()` so unsaved Story Builder projects resolve their default companion `.rpp` folder to the first clip's source `.rtvs` project directory or source audio/media directory (respecting `REAPER` subfolder and custom folder preferences) instead of jumping straight to `Temp/RTVS3_REAPER`.
  - Added regression coverage in `diagnostics/editor_guides_and_daw_tests.py` verifying source project directory precedence, source media directory fallback, and companion `.rpp` export paths for unsaved Story Builder sessions.

## v3.12.84-beta
- **Fixed — In-App Frozen Diagnostic Suite Guards & Subprocess Teardown (`RadioTVSegmenter.py`, `diagnostics/audit_coverage_tests.py`, `diagnostics/batch_export_tests.py`, `diagnostics/voice_and_media_tests.py`)**:
  - Guarded raw source-file `.read_text()` / `spec_from_file_location()` checks (`build_installer.py`, `gpu_acceleration.py`, `translation.py`) and GUI-thread `QComboBox` creation in `Worker Constructors and Dialog Launcher Contracts` so it runs cleanly inside frozen PyInstaller binaries.
  - Skipped re-importing `RadioTVSegmenter` (`__main__`) during frozen runs in `Batch Drag and Drop Ingestion and Event Handling`, and added `os._exit()` after flushing streams in `--run-diagnostics --stream-json` frozen subprocess mode to prevent Windows PySide6 offscreen `atexit` `0xC0000005` teardown crashes.
  - Added descriptive assertion messages across `Station Voice Profiles Store and Matching Engine`.

## v3.12.83-beta
- **Fixed — Deleted (Soft-Cut) Clips Still Playing in Story Builder Audio Preview (`assembly/canvas_widget.py`, `assembly/streaming_player.py`)**:
  - Updated `StoryBuilderWorkspace._audio_signature()` to skip soft-cut clips (`is_soft_cut=True`) and include per-clip fade fields (`fade_in`, `fade_out`, `fade_curve`). Previously, pressing Delete on a clip flipped `is_soft_cut=True` without changing `_audio_signature()`, so `commit_clips_edit()` skipped `schedule_preview_render()` and left `StoryBuilderStreamPlayer` playing the deleted silent clip while the visual timeline had already removed it.
  - Added leading `asetpts=PTS-STARTPTS` before `atrim` in `decode_window_slice_pcm16()` so files with non-zero container start timestamps trim accurately from `0.0`.

## v3.12.82-beta
- **Fixed — Story Builder Waveform Alignment on Long Recordings, Zoomed Delete Scroll Anchor & Exact Intro Seeking (`waveform_envelope.py`, `background_workers.py`, `assembly/peak_slicer.py`, `assembly/canvas_widget.py`, `assembly/streaming_player.py`)**:
  - Preserved `points_per_second` on `WaveformEnvelope` (from `.peaks` cache headers in `read_waveform_peak_cache()` and from actual `WAVEFORM_ANALYSIS_RATE / samples_per_peak` in `WaveformWorker.run()`), eliminating waveform-vs-audio time drift on recordings longer than 66 minutes.
  - Upgraded `slice_assembly_peaks_from_sources()` to scale resolution with duration (~50 bins/sec up to 120,000 bins, wrapped in a mipmapped `WaveformEnvelope`) and place each clip into its exact `[timeline_start, timeline_end]` bin range with zero cumulative rounding drift.
  - Shifted `c.scroll_offset` left by `removed_range` in `_apply_optimistic_timeline_update()` so deleting a clip while zoomed in keeps the cut point anchored in view instead of jumping forward.
  - Used exact post-`-i` seeking in `decode_window_slice_pcm16()` for near-start offsets (`< 15s`) and a 1.0s pre-seek margin further in so compressed VBR MP3/M4A playback aligns sample-for-sample with the waveform.

## v3.12.81-beta
- **Fixed — Story Builder Playhead Drift, Startup Audio Lag & Offset Splits (`assembly/streaming_player.py`, `assembly/canvas_widget.py`)**:
  - Tracked startup/underrun silence pad frames (`_pad_frames_emitted` / `padded_seconds()`) in `StreamingTimelineBuffer` and subtracted them from `QAudioSink.processedUSecs()` in `_update_position_from_sink()`, keeping the timeline playhead locked 1:1 to heard audio so splits and pauses land at the exact audible position.
  - Reduced the initial streaming FFmpeg decode chunk from 2.5s to 0.5s (`STREAM_INITIAL_CHUNK_DURATION_SEC`) for near-instant playback start after edits.
  - Applied per-clip fade envelopes (`apply_clip_fade_envelope_pcm16`) on the cached-PCM fast path as well as streamed chunks, and kept `self._preview_offsets` immediately synchronized during `_apply_optimistic_timeline_update()`.

## v3.12.80-beta
- **Improved — `Export to Standard Project...` Labeling & `Tools` Menu Swap (`ui_menus.py`, `assembly/canvas_widget.py`, `assembly/export_dialog.py`)**:
  - Renamed **Open as Standard Project...** to **Export to Standard Project...** across the Story Builder toolbar button, dialog title, and menu action to clearly reflect that it renders a new stitched audio file and creates a new Standard `.rtvs` project.
  - Moved **Export to Standard Project...** from the **File** menu into the **Tools** menu in the exact same slot as **Edit Full Transcript in Story Builder** — automatically swapping visibility between the two based on whether Standard View or Story Builder mode is active.

## v3.12.79-beta
- **Fixed — Missing `format_time` Import in `load_project_file()` (`project_lifecycle.py`)**: Imported `format_time` from `prs_shared` so restoring `time_label` on project load succeeds instead of silently swallowing a `NameError`.
- **Dev — Function-Scope `NameError` Static Guardrail (`scripts/static_wiring_audits.py`)**: Added `check_function_scope_undefined_names()` (Gate #13 in `check_static_reliability_invariants()`) using Python's stdlib `symtable` to automatically catch undefined variables inside functions/methods across all non-wildcard production modules before commit.

## v3.12.78-beta
- **Improved — `Open as Standard Project...` Menu Access & Distinct Default Filename (`ui_menus.py`, `assembly/export_dialog.py`)**:
  - Added **Open as Standard Project...** to the **File** menu (right below **Export & Publish...**) whenever Story Builder mode is active.
  - Updated **Story Builder Export** (`_suggest_standard_project_stem()`) so flattening to a Standard Project always suggests a distinct `<base>_standard.rtvs` filename (stripping trailing Story Builder suffixes like `_edit`/`_edited` and auto-incrementing `_standard_2`, etc. if a file already exists) instead of reusing the open Story Builder `.rtvs` filename.

## v3.12.77-beta
- **Fixed — Audible Live Fade Previews in Standard View & Story Builder (`playback_controller.py`, `RadioTVSegmenter.py`, `preferences_tabs_media.py`, `preferences_reset.py`, `preferences_reset_dialog.py`, `assembly/model.py`, `assembly/preview_renderer.py`, `assembly/streaming_player.py`, `assembly/canvas_widget.py`)**:
  - **Standard View**: Enabled `preview_audio_fades` by default (`True`), started the 25ms `fade_preview_timer` whenever any story has `fade_in > 0` or `fade_out > 0`, and allowed explicit per-story timeline fades to audition immediately during playback even if global default fades are turned off.
  - **Story Builder**: Added per-clip `fade_in`, `fade_out`, and `fade_curve` (`Linear`, `Exponential`, `Logarithmic`, `S-Curve`) fields to `AssemblyClip` and the Story Builder clip inspector, applied arbitrary-length fade envelopes smoothly across 2.5s streaming preview chunks (`apply_clip_fade_envelope_pcm16()`), and wired them into FFmpeg preview, rough-cut exports, and flattened Standard Projects (`afade`).

## v3.12.76-beta
- **Added — Preserve Intro, Outro & Non-Speech Audio When Sending to Story Builder (`assembly/clipboard.py`, `project_lifecycle.py`, `assembly/preferences.py`, `preferences_tab_story_builder.py`, `preferences_dialog.py`, `preferences_reset.py`)**:
  - **Edit Full Transcript in Story Builder** now displays a lightweight transfer dialog with a **"Preserve intro, outro, and non-speech audio (do not truncate)"** checkbox (checked by default) plus **"Don't ask again (remember this choice as my default)"** (both also configurable in **Preferences → Story Builder**).
  - When enabled, leading audio (`0:00` → first word), long non-speech/music breaks ($\ge 1.5\text{s}$), and trailing outro audio are preserved as playable `Nat Sound` clips (`[Intro / Non-Speech Audio]`, `[Non-Speech Audio]`, `[Outro / Non-Speech Audio]`) and short natural pauses ($< 1.5\text{s}$) are bridged seamlessly, ensuring zero unintended audio truncation.

## v3.12.75-beta
- **Fixed — Parakeet / FastConformer ONNX `NameError: name 'wav_path' is not defined` (`worker_asr_engines.py`)**: Fixed the variable reference in `transcribe_parakeet_onnx()`'s memory-mapped WAV reader (`str(norm_wav)` instead of `wav_path`), which caused ONNX transcription to fail immediately after audio normalization.

## v3.12.74-beta
- **Added — Story Builder → Standard Project Bridge ("Open as Standard Project...") (`assembly/standard_flatten.py`, `assembly/background_worker.py`, `assembly/export_dialog.py`, `assembly/canvas_widget.py`, `assembly/preview_renderer.py`, `assembly/exporter.py`)**:
  - Added a direct **Open as Standard Project...** toolbar button in Story Builder plus **Standard Project (.rtvs + Lossless WAV)** and **Standard Project (.rtvs + MP3)** targets inside **Story Builder Export** (with an **Open in Standard View after export** option enabled by default).
  - Renders the stitched master WAV/MP3 (excluding deleted/soft-cut sections, preserving optional loudness normalization, and inserting matching silence for any script-only Narration placeholder cards) and deterministically remaps every kept clip's word-level timestamps, speaker labels, inline formatting/highlights, comments, and narration text into a ready-to-segment Standard `.rtvs` project — **zero re-transcription required**.
- **Fixed — Story Builder Dropdown Menu Parentage (`assembly/canvas_widget.py`)**: Re-parented `reaper_sync_menu`, `script_display_menu`, and `fmt_highlight_menu` to the workspace widget instead of child `QToolButton`s.

## v3.12.73-beta
- **Performance — Milestone 3.2 Multi-Hour RAM & Streaming Optimizations**:
  - **Incremental Waveform Peak Streaming (`background_workers.py`, `media_batch.py`)**: Added `WaveformWorker.progress_chunk` to emit only newly computed peak deltas every 0.25s instead of copying the entire peak list ($O(N^2)$) on every tick.
  - **Zero-Copy Memory-Mapped ONNX Audio Slicing (`worker_asr_engines.py`)**: Replaced full-file `wf.readframes(nframes)` + float32 expansion in `transcribe_parakeet_onnx()` with a memory-mapped `_LazyFloat32AudioView` (with explicit handle cleanup in `finally`), reducing peak RAM on 5-hour recordings from ~1.7 GB to <5 MB.
  - **Bounded Multi-Hour Speaker Clustering (`worker_diarization_clustering.py`)**: Added two-stage `MiniBatchKMeans` centroid pre-clustering in `fast_cluster_ahc()` when window count exceeds 4,000 (~1.5+ hours of speech), capping the $O(N^2)$ cosine AHC distance matrix to $\le 2000 \times 2000$ (~32 MB) while preserving identical clustering for standard episodes.
- **Fixed — Deep Audit Wave 3 P2 Polish**:
  - **Export & Interchange (`export/audio.py`, `export/timeline.py`)**: Mapped `"exponential"` fade curve to FFmpeg `exp` instead of `log`, and stripped illegal XML 1.0 control characters in `_xml_escape()`.
  - **UI, Model & Translation Hygiene (`playback_controller.py`, `speaker_dialogs.py`, `assembly/model.py`, `translation.py`)**: Skipped DWM titlebar theming on tooltips/popups/subwindows; debounced `SpeakerManagerDialog` `WindowActivate` refreshes; preserved relative paths when `AssemblyClip.to_dict(base_dir=None)` / `AssemblySourceRef.to_dict(base_dir=None)` is called; and capped `proc._rtvs_output` to 256 KB.
- **CI — Parallel Release Installer Uploads (`.github/workflows/build.yml`)**: Removed duplicate `.zip` uploads in `publish-release` and switched large `RadioTVSegmenter-*` installer uploads to concurrent 3-way parallel uploads with per-file retry and non-zero failure propagation.

## v3.12.72-beta
- **Fixed — Deep Audit Wave 2 (All 22 P1 Reliability, Sync, Concurrency & Export Fidelity Fixes)**:
  - **Diagnostics, Benchmark & Plugin Manager (`diagnostic_dialog.py`, `benchmark_models.py`, `benchmark_engine.py`, `plugins/manager_dialog.py`)**: Disconnected `TestRunnerWorker` signals on dialog teardown and captured stderr/abnormal child exit codes; switched `decode_audio_file_pcm()` to `core_utils.ffmpeg_path()`, killed timed-out worker handshake subprocesses, and reported honest HuggingFace CDN reachability; added re-entrancy guards to `check_for_plugin_updates()` and `run_batch_plugin_updates()`.
  - **WordPress Frame Capture & Canonical Base (`plugins/wordpress/wp_tab_widget.py`, `plugins/wordpress/client.py`)**: Used per-generation temp filenames (`rtvs_wp_frame_{idx}_{pid}_{gen}.jpg`) to eliminate Windows file-lock races during rapid frame stepping, and ensured `get_categories()`, `get_authors()`, and `upload_media()` call `_ensure_canonical_base()`.
  - **Core UI, Formatting, Timeline & Project Lifecycle (`timeline_widgets.py`, `story_widgets.py`, `transcript_formatting_mixin.py`, `transcript_story.py`, `project_lifecycle.py`, `ui_layout.py`, `transcript_editor.py`, `project_export.py`)**: Preserved custom fade curves and marked project dirty in `StoryFadesChangeCommand`; flushed pending transcript undo, marked dirty, and re-rendered View mode across formatting toggles; handled Backspace/Delete paragraph merges in `on_transcript_text_changed()`; normalized default `translation_display_mode` and restored `processing_status`, `time_label`, and `selected_story_indices` on `load_project_file()`; parented `hdr_highlight_menu` to `MainWindow`; implemented `move_cursor_to_time()` for View-mode arrow navigation; and waited on `_retired_pref_threads` during `MainWindow.closeEvent()`.
  - **AI Pipelines, Export & REAPER/Story Builder (`transcription_processing.py`, `story_detection_processing.py`, `export_story_pipeline.py`, `export/audio.py`, `export_documents.py`, `export/rpp_writer.py`, `scripts/reaper/rtvs_reaper_companion.lua`, `id3_tags.py`, `assembly/reaper_sync.py`, `assembly/cut_pause_ops.py`)**: Deferred `register_active_ai_job("Transcription")` until after model confirmation and scoped lock release; guarded `start_auto_detect_stories()` against duplicate concurrent threads; preserved `is_exporting` across full+stories batches and suppressed completion dialog on cancel; waited/closed pipes before deleting partial FFmpeg outputs on cancel/timeout; passed resolved media paths to timeline interchange exporters and preserved consecutive spaces in `sanitize_rpp_path()`; skipped `P_EXT:RTVS3_USE_RENDERED_WAV` items in REAPER companion sync; skipped `is_soft_cut` clips in `build_chapters_from_assembly_project()`; subtracted anchored narration durations from REAPER editorial pull silence gaps; and remapped comments/formatting on `trim_single_pause_in_clips()`.

## v3.12.71-beta
- **Fixed — Contiguous Highlight Span Recolor & Removal (`transcript_formatting_mixin.py`)**: Clicking, right-clicking, or partially selecting any word inside an existing highlighted section now automatically expands **Change Highlight Color**, **Remove Highlight**, and highlight toggling to the entire contiguous same-color highlighted span (in both View and Edit modes), while leaving separate highlights elsewhere in the project and adjacent different-color highlights untouched.

## v3.12.70-beta
- **Fixed — Deep Audit Wave 1 (All 13 P0 Crash, Thread-Safety, Signal-Shadow & Data-Integrity Fixes)**:
  - **Frozen Diagnostic Subprocess Dispatch (`RadioTVSegmenter.py`)**: Wired `--stream-json` inside the `--run-diagnostics` frozen entrypoint so packaged builds stream live NDJSON updates to `Tools → Diagnostic Test Bench` instead of launching the legacy summary mode.
  - **Thread-Safe Activity Logging & WordPress Upload Engine (`playback_preferences.py`, `plugins/wordpress/client.py`, `plugins/wordpress/wp_workers.py`, `plugins/wordpress/export_destination.py`)**: Made `log_activity()` marshal off-thread calls onto the Qt GUI thread via `QTimer.singleShot(0, ...)`; guarded `transcript_view.toPlainText()` fallback against off-thread widget access; eliminated the `run_cancellable_wp_task()` fast-worker event-loop deadlock race; and skipped final TOC post updates when `export_cancelled` is set.
  - **WordPress Worker Teardown & Detached Retention (`plugins/wordpress/wp_tab_widget.py`, `plugins/wordpress/client.py`, `plugins/wordpress/episode_updater_ui.py`)**: Added `_retired_yt_thumb_workers` cleanup and `error_signal` disconnection on `WordPressExportTabWidget.cleanup()`, retained detached connection-test and episode-fetch workers in module-level sets until `finished`, and wired `closeEvent`/`accept()` cleanup on `WordPressPreferencesPage` and `LoadWordPressEpisodeDialog`.
  - **Eliminated `QThread.finished` Signal Shadowing (`plugins/youtube/yt_import_workers.py`, `plugins/youtube/yt_import_dialog.py`, `plugins/installer_workers.py`, `plugins/github_dialog.py`, `plugins/manager_dialog.py`, `updater_workers.py`, `updater_dialog.py`)**: Renamed all 7 custom `finished = Signal(...)` declarations on `QThread` subclasses to `completed = Signal(...)` so Qt's built-in thread-termination `QThread.finished` signal fires reliably for `deleteLater()` and detached-worker cleanup.
  - **Story Builder Relink Undo & Detached Worker Storage (`assembly/canvas_widget.py`)**: Updated `prompt_relink_missing_media()` to push a valid serialized `StoryBuilderClipsCommand` onto `story_builder_undo_stack`, and fixed `AssemblyWorkspaceWidget._detached_bg_workers` to `StoryBuilderWorkspace._detached_bg_workers`.
  - **Transcript Formatting, Speaker Quick-Add & Anchor Index (`transcript_formatting_mixin.py`, `transcript_context_menu_mixin.py`, `transcript_story.py`)**: Fixed strikethrough key mismatch (`"strike"` vs `"strikethrough"`), fixed speaker profile attribute lookup (`prof.id`) in the context menu, and moved `set_char_timestamp_map()` before `rebuild_anchor_index()` so exact document offsets are preserved.
- **Dev — New Static Regression-Prevention Guardrails (`scripts/static_wiring_audits.py`, `scripts/perf_reliability_audit_playbook.md`)**:
  - Added `check_qthread_signal_shadow_and_gui_gil()` to automatically flag `QThread.finished` signal shadows, `tracemalloc`/`ThreadPoolExecutor` inside GUI modules, and unretained `setParent(None)` detached workers, plus a frozen `--run-diagnostics --stream-json` parity check in `check_static_reliability_invariants()`.
  - Expanded `scripts/perf_reliability_audit_playbook.md` to explicitly cover `transcript_formatting_mixin.py`, `transcript_context_menu_mixin.py`, `benchmark_*.py`, and `diagnostic_dialog.py`.

## v3.12.69-beta
- **Fixed — In-App Diagnostic Test Bench Crash (`Qt6Core.dll` Access Violation)**: Isolated `Tools → Diagnostic Test Bench` (`diagnostic_dialog.py`) into a headless offscreen child subprocess (`test_runner.py --stream-json` with `QT_QPA_PLATFORM=offscreen`), streaming prefixed NDJSON item updates to the dialog. Eliminates in-process `QThread`/`BlockingQueuedConnection` crashes, prevents test monkey-patching or `RTVS_TEST_MODE` leakage into the live `MainWindow`, and makes **Stop** instant via `proc.terminate()`.
- **Fixed — Diagnostic Suite Import Shadowing**: Isolated `TranslationMixin` import in `diagnostics/audit_coverage_tests.py` against `plugins/translation` shadowing during full `--all` runs.

## v3.12.68-beta
- **Fixed — Benchmark GUI Freeze (Subprocess Isolation)**: Moved `BenchmarkEngine` execution out of the GUI process's `QThread` into an isolated headless child subprocess (`--benchmark-worker --stream-json` in `benchmark.py` / `RadioTVSegmenter.py`) streaming NDJSON updates to `BenchmarkDialog`, eliminating Python GIL / `tracemalloc` starvation, making **Stop** instant via `proc.terminate()`, and renaming shadowed `QThread.finished` signals in `benchmark_dialog.py`.
- **Fixed — Bilingual Transcript Language Dropdown Desync on Project Load**: `load_project_file()` in `project_lifecycle.py` now calls `update_translation_language_selector()` before `render_transcript()`, keeping the language dropdown (`English (Original)` / `Español` / `Bilingual (Split)`) synchronized with the loaded `.rtvs` project's `translation_display_mode`.
- **Fixed — Overlapping Down Arrows on `Highlight` Button**: Removed the duplicate literal `▾` glyph from `transcript_highlight_btn` in `ui_layout.py` and added clean right padding for Qt's native `MenuButtonPopup` dropdown arrow.
- **Fixed — Transcript Highlight Color Change & Removal**: Fixed 6-tuple `char_timestamp_map` unpacking (`item[4], item[5]` for `seg_idx, word_idx` instead of `item[2], item[3]` timestamps) and `word:` anchor lookup in `transcript_formatting_mixin.py`, made `toggle_highlight()` inspect targeted word highlight metadata for accurate toggling/recoloring, and re-rendered read-only View mode (`render_transcript()`) with scroll preservation on highlight apply/recolor/remove.
- **Dev — New Static Reliability Guardrails**: Added `check_menu_button_double_arrows()` and the benchmark subprocess-isolation guard to `scripts/static_wiring_audits.py`, added `benchmark_*.py` to `scripts/perf_reliability_audit_playbook.md`, and added a `load_project_file()` bilingual selector sync regression test.

## v3.12.67-beta
- **Performance & Responsiveness — Milestone 3.1 (WordPress Async UI & Cancellable Upload Refactor)**:
  - **Non-Blocking Video Frame Capture**: Routed `_capture_wp_frame()` in `plugins/wordpress/wp_tab_widget.py` (`-1s`, `-1f`, `+1f`, `+1s`, `Playhead`, story switches, and mode toggles) and `do_capture_frame()` in `plugins/wordpress/wp_publish_dialog.py` through `WPVideoFrameCaptureWorker` with full dialog teardown cleanup (`accept`/`reject`/`closeEvent`).
  - **Lazy Canonical Base Discovery & Async Connection Tests**: Removed synchronous `requests.get(timeout=5)` from `WordPressClient.__init__()` (now lazily invoked on first network call) and moved `WordPressSettingsDialog._test_connection()` and `WordPressPreferencesPage._test_connection()` onto `WordPressConnectionTestWorker`.
  - **Cancellable Background WordPress Exports**: Added `WordPressExportTaskWorker` and `run_cancellable_wp_task()` in `plugins/wordpress/wp_workers.py` and wired `WordPressExportDestination.execute_export()` (connection checks, post URL resolution, featured image materialization, FFmpeg MP3 encoding, multipart uploads, and TOC updates) off the Qt GUI thread with responsive progress updates and clean mid-flight cancellation.
  - **Automated Regression Tests**: Added offscreen Qt async execution, event-loop responsiveness, and mid-flight cancellation tests in `diagnostics/audit_coverage_tests.py`.

## v3.12.66-beta
- **Fixed — Post-Audit Regression Pass & Static Wiring Safeguards**:
  - **YouTube Import Dialog `QThread` Teardown**: Added `_ytdlp_ver_worker` to `_cancel_active_workers(detach=True)`, disconnected `version_ready` in `_detach_or_wait_yt_worker()`, and overrode `accept()` in `plugins/youtube/yt_import_dialog.py` so closing or accepting the dialog while `yt-dlp --version` is still running never aborts with `QThread: Destroyed while thread is still running`.
  - **Story Builder Streaming `Play Clip` Fix**: Fixed `_on_active_clip_changed()` in `assembly/canvas_widget.py` to check `self._use_streaming and self._stream_player.is_available()` instead of the nonexistent `_use_streaming_preview` attribute, keeping **Play Clip** enabled when selecting clips in streaming preview mode.
  - **Story Builder `.rpp` REAPER Preferences Forwarding**: Wired `StoryBuilderExportDialog._load_reaper_export_prefs()` (`assembly/export_dialog.py`) to read REAPER preferences (`reaper_include_notes`, `reaper_color_items`, `reaper_marker_style`, `reaper_track_layout`) from `QSettings` and forward `reaper_prefs` to `StoryBuilderExportWorker`.
  - **Unified `QDialog.accept()` Worker Cleanup**: Overrode `accept()` across worker-owning dialogs (`plugins/manager_dialog.py`, `plugins/github_dialog.py`, `plugins/wordpress/wp_publish_dialog.py`, `model_cleanup_dialog.py`, `updater_dialog.py`, and `assembly/export_dialog.py`) so clicking **Close** / accepting a dialog never bypasses worker detachment or temporary directory cleanup.
  - **Media Ingest Mode Consistency**: Introduced shared `MEDIA_INGEST_MODE_*` constants (`utils/constants.py`), ensured `media_ingest_mode == "reference"` / `"ask"` overrides stale legacy `copy_media_to_project_folder=true` settings in `project_lifecycle.py`, skipped `"ask"` prompts when media already resides in the project folder, and passed `prompt_ingest=False` from `flush_pending_project_save()`.
  - **Static Reliability Safeguards & Regression Tests**: Added `check_class_self_getattr_contracts()` and `check_dialog_qthread_teardown()` AST gates to `scripts/static_wiring_audits.py` (wired into `check_static_reliability_invariants()`), plus caller-to-callee regression tests in `diagnostics/audit_coverage_tests.py`.

## v3.12.65-beta
- **Fixed — Windows Automatic Updater Restricted Job Object Fallback**:
  - Added a `CREATE_BREAKAWAY_FROM_JOB` permission fallback helper (`_spawn_detached_windows_helper()`) in `updater_core.py` so launching the Python, PowerShell, or CMD update supervisor inside a restricted Windows Job Object (where `CREATE_BREAKAWAY_FROM_JOB` raises `WinError 5` / `PermissionError`) retries cleanly with `CREATE_NEW_PROCESS_GROUP` instead of failing all three detached helpers and falling through to an immediate `ShellExecuteW` launch before `app.quit()`.
  - Added a regression test in `diagnostics/audit_coverage_tests.py` covering `PermissionError` retry behavior and non-permission error propagation.

## v3.12.64-beta
- **Fixed — Quick-Wins Reliability Pass & Honest GPU Acceleration UI**:
  - **Honest GPU Acceleration UI**: Updated the Preferences GPU Acceleration tab (`preferences_tabs_core.py`) and fallback dialog (`gpu_acceleration.py`) to clearly indicate that NVIDIA CUDA acceleration currently applies to Whisper transcription, while Machine Translation (CTranslate2 INT8) and Speaker Detection (WeSpeaker ONNX) run on CPU.
  - **Media Ingest "Ask Every Time" Mode**: `save_project()` in `project_lifecycle.py` now honors `media_ingest_mode == "ask"` on explicit Save/Save As when source media lives outside the project folder, prompting once per project/media pair.
  - **Async `yt-dlp` Version Probe**: Moved `yt-dlp --version` off the Qt GUI thread into `YtDlpVersionWorker` (`plugins/youtube/yt_import_workers.py`), eliminating cold-start UI freezes when opening the YouTube Import dialog.
  - **Pure Disk ONNX Model Availability Check**: `is_whisper_model_available()` in `model_management.py` no longer triggers synchronous `pip install` (`ensure_sherpa_onnx_runtime()`) on the Qt GUI thread.
  - **Plugin Discovery Consistency**: `PluginManager.discover_plugins()` no longer registers unextracted `.rtvs-addon` archive files as installed/loadable plugins (matching `load_plugin()`).
  - **Story Builder Polish**: Enabled `ctx_play_clip_btn` in streaming preview mode, recorded undo snapshots on `prompt_relink_missing_media()`, and added `reaper_prefs` forwarding in `AssemblyExportWorker` for `.rpp` exports.

## v3.12.63-beta
- **Fixed — `Ctrl+W` Sub-Dialog Scoping**: Scoped `close_project` (`Ctrl+W`) to `WindowShortcut` in `shortcuts/manager.py` so pressing `Ctrl+W` inside a sub-dialog (Export, Preferences, etc.) no longer closes the main window's project behind it.
- **Fixed — `custom_speakers_glossary` Find & Replace / Spellcheck Sync**: Initialized `self.custom_speakers_glossary = []` on `MainWindow` and restored its synchronization in `transcript_editor_dialogs.py` and `spellcheck_helper.py`, resolving both the Find & Replace and Offline Spellcheck diagnostic failures while keeping `check_mainwindow_getattr_contracts()` at 0 violations.

## v3.12.62-beta
- **Fixed — Audit Wave 3 (MainWindow Contract Hygiene, Plugin Dialog Cancellation/Re-entrancy, Updater & Model Cleanup Hardening)**:
  - **Zero Dead `MainWindow` Attribute Contracts**: Cleaned up all remaining mismatched `getattr(main_win, ...)` references across `export/dialog.py`, `id3_tags.py`, `plugins/wordpress/wp_tab_widget.py`, `plugins/youtube/export_destination.py`, `spellcheck_helper.py`, `transcript_context_menu_mixin.py`, and `transcript_editor_dialogs.py`, and promoted `check_mainwindow_getattr_contracts()` into `scripts/dev_check.py` (step 14).
  - **Plugin Manager Cancellation & Re-entrancy**: Wired `QProgressDialog.canceled` in `PluginManagerDialog` update checks and batch updates to suppress stale popups and request worker cancellation; added active-worker re-entrancy guards in `GitHubPluginsDialog` across fetch, download, and batch update actions.
  - **Model Cleanup & Purge Dialog Safety**: Guarded `purge_all_data_action` completion callbacks against closed parent dialogs (`RuntimeError` prevention) and updated `ModelCleanupDialog` to validate translation runtime health via `RuntimeManager.is_env_up_to_date("translate")`.
  - **Accurate Updater Error Reporting**: `UpdaterDialog._on_download_error()` now distinguishes missing GitHub release assets (404) from SHA-256 verification failures and network errors instead of always reporting "Installer Binary Not Found" and opening a browser tab.

## v3.12.61-beta
- **Fixed — Audit Wave 2 (Persistence, Cache Locking, Backups, Runtimes & GPU Uninstall)**:
  - **Project Lifecycle Safety**: `load_project_file()` now verifies `close_project(prompt=False)` before tearing down active Story Builder state; `save_project_as()` rolls back `self.project_file` if the write fails.
  - **Backup Restore Shortcuts**: `apply_backup_payload()` now reloads and applies restored keyboard shortcuts immediately via `shortcuts_manager.load()` + `apply_to_window()` instead of waiting for a restart.
  - **Remote Media Cache Thread Safety**: Wrapped all remaining unlocked `self._entries` readers/mutators (`get_entry`, `find_entry_by_path`, `get_total_size_bytes`, `delete_entry`, `enforce_size_cap`, `clear_cache`) in `self._lock`.
  - **macOS/Linux Standalone Python Extraction**: `safe_extract_tar()` now permits safe intra-archive relative symlinks (such as `bin/python -> python3.11`) whose resolved target stays strictly inside `dest_dir`, while continuing to block escaping/absolute symlinks, hardlinks, devices, and FIFOs.
  - **GPU Environment Uninstall**: Uses `RuntimeManager.remove_environment("gpu_transcribe")` and keeps completion cleanup connected when the dialog is closed mid-removal so `_gpu_uninstall_thread` is never left permanently stuck.
  - **Diagnostics**: Updated `_Harness.extract_media` in `diagnostics/export_pipeline.py` to accept `apply_fades` and `fade_curve` kwargs.

## v3.12.60-beta
- **Fixed — Unexpected "Save Project As" Dialogs on Unsaved Projects (Whole-Class Fix)**:
  - Fixed background/automatic save hooks (`commit_story_change`, Story Settings save, Speaker Profile assignment, timeline fade drag fallback, and transcription/diarization/story-detection completion) so they schedule a debounced save (`schedule_project_save()`) instead of popping up **"Save Project As"** when working on an unsaved project. Batch mode continues to auto-save projects unattended.
- **Fixed — WordPress Plugin Manifest UTF-8 BOM**:
  - Stripped the stray UTF-8 BOM from `plugins/wordpress/manifest.json` and repackaged `plugins/wordpress.rtvs-addon` so `PluginManager` loads the manifest cleanly without JSON decode errors.

## v3.12.59-beta
- Fixed: Opening or closing the Export window on an unsaved project no longer pops up an unexpected "Save Project As" dialog. WordPress draft metadata now uses the background debounced save, which silently waits until the project has a file path.
- Fixed: Publishing a single story to WordPress no longer prompts "Save Project As" on unsaved projects.
- Dev: Added a static reliability invariants gate (`scripts/dev_check.py` step 14) and whole-class remediation rules to the audit playbook.

All notable user-facing changes to Radio & TV Story Segmenter are documented here.

## v3.12.58-beta
- **Fixed — Critical Crashes, Data-Loss & Packaged Build Reliability (Audit Wave 1)**:
  - Fixed a crash when clicking **Browse...** for a custom REAPER `.rpp` save folder in **Preferences → External Audio & Video Editors** while the field is empty, and fixed **Reset Settings → Audio Fades** crashing when resetting the default fade curve.
  - Preserved inline clip comments and rich-text formatting (bold, italic, underline, highlights) across all Story Builder clip trims, splits, cuts, edge adjustments, padding, and heals.
  - Fixed canceling the **Detect Speakers** prompt or runtime setup leaving a stuck concurrent-AI-job lock, and fixed canceling a previous export from silently blocking subsequent **Export Full Episode** runs.
  - Fixed YouTube full-episode export bounds reading the wrong duration attribute (which previously defaulted to a 0-second clip) and fixed Plugins Manager showing false "Update available" prompts for unchanged plugins by reading each plugin's real manifest/release version.
  - Fixed translation model status checks and post-download verification so missing or incomplete translation model downloads are accurately detected and reported instead of silently passing.
  - Bundled all required AI worker modules (`qt_compat.py`, `worker_ipc.py`, engine helpers) into packaged desktop installers and bundled `terminology.py` into the translation plugin archive with proper runtime module search paths so frozen builds run transcription, speaker detection, and glossary-protected translation cleanly.

## v3.12.57-beta
- **Improved — Updated English & Spanish User Guides**: Updated the REAPER/DAW Integration and Story Builder guides (in both English and Spanish, plus embedded fallbacks) to document the unified **Send to REAPER** dialog, multi-track layouts, companion `.rpp` save locations, versioned re-sends, the 7 bundled REAPER Lua ReaScripts (including dialogue Push/Pull and Live Playhead Sync), the **Open Scripts Folder** button, and snap-friendly side-by-side layout support.
- **Fixed — Shortcut Scope Collisions Across Dialogs & Story Builder**: Scoped main-window editing, formatting, Find/Replace, Comment, `F2`, and `Esc` shortcuts to `WindowShortcut` instead of `ApplicationShortcut` so they no longer hijack typing inside non-modal dialogs or collide ambiguously with Story Builder's `Esc` handler.

## v3.12.56-beta
- **Improved — Unified "Send to REAPER" Dialog & Story Builder Feature Parity**: Unified **Send to REAPER** across Standard View and Story Builder so **Track layout** (*Single track* / *Separate track per speaker*), **Color items by speaker**, **Take markers**, and **Include transcript text in item notes** (including the `RTVS3_INCLUDE_NOTES 0` auto-sync guard) work identically in both workspaces, while showing **Export scope** and **Non-story audio** only in Standard View.
- **Improved — Separate "Save as Defaults" & "Don't Ask Again" Controls**: Split **Save these choices as defaults** and **Don't ask again before sending to REAPER** into two independent checkboxes so you can save preferred export settings without hiding the prompt.
- **Added — Versioned REAPER Project Re-Send Prompt**: When sending a project whose companion `.rpp` file already exists (for example, when it is already open in REAPER and you want to resend with different options), RTVS now offers **Create New Version...** (with an editable suffix pre-filled with a smart modifier like `per_speaker`, `per_story`, `selected`, or `v2`) alongside **Overwrite Existing** so REAPER opens the new version cleanly in a fresh tab.
- **Added — Companion `.rpp` Save Location Bar & Preferences**: Added a **Save `.rpp` to:** path bar with **Browse...** directly in the **Send to REAPER** dialog plus **Default `.rpp` Save Location** (*Same folder as project / media*, *REAPER subfolder inside project folder*, or *Custom folder...*), **Include story region markers on REAPER ruler**, and **Apply story palette colors when speaker colors are off** toggles in **Preferences → External Audio & Video Editors**.
- **Improved — Open Scripts Folder Button on REAPER Script Install**: Added an **Open Scripts Folder** button to the REAPER ReaScript installation confirmation dialog so you can open the hidden `REAPER/Scripts/RTVS3` directory directly in your file manager.

## v3.12.55-beta
- **Added — REAPER Multi-Track Layout Options (Per Story / Per Speaker)**: Added a **Track layout** selector (**Single track**, **Separate track per story / segment**, or **Separate track per speaker**) to **Send to REAPER**, **File → Export & Publish → DAW & Timeline**, and **Preferences → External Audio & Video Editors** so each story or each speaker can be placed on its own named REAPER track for independent mixing.
- **Fixed — REAPER Item Notes Unchecked Override**: Embedded `RTVS3_INCLUDE_NOTES 0` in exported `.rpp` items and `include_notes` in `latest_transcript_index.json` (honored by `rtvs_reaper_companion.lua`) and forwarded REAPER options from **Export & Publish** so unchecking **Include transcript text in item notes** prevents REAPER auto-sync scripts from backfilling transcript notes.
- **Fixed — Send to REAPER Dialog Clipping & Permanent Layout Safeguards**: Fixed the cut-off checkbox text and missing `&` in **Data & Metadata** inside **Send to REAPER**, registered `SendToReaperDialog` in the live responsive layout audit at its real default width, and added static AST checks for overly long unwrapped checkboxes and unescaped `QGroupBox` ampersands.

## v3.12.54-beta
- **Fixed — Missing Take Markers on Stories 2+ in REAPER Exports**: Fixed `.rpp` take marker (`TKM`) timestamps to use source-media time (`SOFFS + offset`) instead of item-relative time so speaker and sentence take markers appear on every story, not just the first.
- **Fixed — Missing Post-Story Audio in Full Episode REAPER Exports**: Fixed `Send to REAPER` reading the loaded media duration (`duration`) so non-segment audio after the final story is preserved alongside pre-story and between-story audio.
- **Added — "Send to REAPER" Options Dialog & Preference Controls**: Clicking **Send to REAPER** (`Ctrl+Shift+R`) now opens a compact options dialog by default to choose timeline scope (**Full Episode with splits**, **All Stories Only**, or **Selected Stories Only**), non-story audio handling, take markers, item notes, and speaker colors — with a **Save as defaults and don't ask again** option and matching controls/reset under **Preferences → External Audio & Video Editors**.
- **Fixed — Flash-Free In-App Diagnostic Runs**: Added `WA_DontShowOnScreen` to desktop dialog smoke tests so running the diagnostic suite inside the live app no longer flashes test windows on screen.

## v3.12.53-beta
- **Fixed — Media Normalization, Cache Locking & Playback Polish (Audit Wave 3)**:
  - Terminated timed-out FFmpeg audio-normalization processes cleanly so failed normalizations never leave orphaned background processes or locked temporary `.wav` files on Windows.
  - Added full thread-lock protection around remote media cache reads and updates so concurrent downloads, project links, and cache lookups never overwrite each other.
  - Fixed media-key Pause (`Key_MediaPause`) leaving fade-audition timers running or output volume stuck mid-fade, prevented splitting a transcript segment from duplicating comments/notes onto the second half, fixed REAPER launch activity logging, cleared stuck thumbnail-generation indicators on decode failure, hardened Windows plugin updates against locked files, and ensured all transcript scroll/selection timers stop cleanly on exit.

## v3.12.52-beta
- **Improved — Faster Editing & Smoother Project Saves (Audit Wave 2)**:
  - Debounced undo snapshots while typing in the inline Story Excerpt box so long episodes no longer lag on every keystroke or burn through undo history one character at a time.
  - Switched timeline story-boundary drags and story-list undo/redo to scheduled autosaves instead of synchronous saves so unsaved projects don't pop up Save-As prompts mid-drag, and ensured failed Save-As writes roll back project paths cleanly without dropping queued autosaves.
  - Optimized Story Builder's live REAPER playhead polling with file-timestamp checks and in-memory timeline lookup (zero unnecessary disk reads per tick), and fixed REAPER pull reconciliation to preserve soft-cut clips, avoid copying metadata onto newly added clips, and keep split bounds on diverged clips.
- **Fixed — Export Formatting & Model Download Verification**:
  - Fixed PDF footer page numbers overlapping body text and long comment box lines overflowing borders.
  - Fixed translated Word (`.docx`) exports so paragraphs never revert to source-language words when words share prefixes or cognates.
  - Fixed SRT/VTT subtitle exports omitting speaker-only empty cues, and fixed duplicate `<file id="file-1">` definitions in Final Cut Pro 7 XML timelines.
  - Hardened post-download verification for Parakeet ONNX, FastConformer ONNX, and translation models so partial or zero-byte downloads are caught immediately.

## v3.12.51-beta
- **Fixed — Crash, Data-Loss & Thread-Teardown Reliability (Audit Wave 1)**:
  - Fixed a missing import crash during multi-segment voice profile synthesis and fixed project-level ID3 tag edits in Standard View and Story Builder not marking projects as having unsaved changes.
  - Hardened background worker shutdown in Story Builder loudness probing, WordPress export tabs, and YouTube thumbnail capture so closing windows mid-task never aborts active threads.
  - Prevented secondary windows (`New Window` / Story Builder handoff) from hijacking the primary window's single-instance file-open listener.
  - Fixed batch processing state cleanup for speaker detection and translation so completed or failed batch items no longer trigger spurious stop-processing prompts, modal popups, or skipped queue items.
  - Hardened backup restore so restoring preferences and keyboard shortcuts never wipes shortcuts on errors or overwrites saved window geometry with invalid text.
- **Fixed — Security & Packaged Build Integrity**:
  - Removed the insecure TLS fallback in the translation runtime, added path-traversal and cancellation guards for model and plugin downloads, and ensured glossary term protection (`terminology.py`) and AI worker dependencies are bundled cleanly in packaged builds.

## v3.12.50-beta
- **Added — Live REAPER Playhead & Script Companion Sync**: Added an optional **Live Playhead Sync (REAPER Companion)** toggle to the Story Builder **REAPER Sync** menu alongside a new bundled deferred ReaScript (`rtvs_reaper_live_playhead.lua`). When enabled, clicking any word in Story Builder jumps REAPER's edit cursor directly to that exact spoken word, and playing or scrubbing in REAPER highlights the matching word and moves the playhead in Story Builder in real time without modifying either project.

## v3.12.49-beta
- **Added — Scoped REAPER Dialogue Round-Trip Sync**: Added a **REAPER Sync** menu in the Story Builder header with **Push Dialogue Update to REAPER**, **Pull Editorial Cut from REAPER**, and **Install REAPER Lua Scripts...**, backed by two new bundled REAPER ReaScripts (`rtvs_reaper_sync_dialogue.lua` and `rtvs_reaper_pull_editorial.lua`). Push updates or appends only RTVS-managed dialogue clips without touching music beds, SFX tracks, FX chains, or envelopes; Pull imports dialogue trims, splits, reorders, deletions, and silence gaps back into Story Builder (undoable with `Ctrl+Z`), automatically re-syncing transcript text to source timestamps while flagging glued, time-stretched, pitch-shifted, or reversed items safely.

## v3.12.48-beta
- **Improved — Compact Multi-Column Dialogs for Smaller Screens**: Redesigned **ID3 Tag Editor** (540 px tall), **Story Builder Export** (320 px tall), and **Publish Story to WordPress** (580 px tall) into 2-column layouts and lowered default heights on **WordPress Post Metadata** (600 px) and **Segment Settings & Metadata** (620 px) so every major dialog fits comfortably on 1280×720, 1366×768, and 150% DPI laptop displays.

## v3.12.47-beta
- **Improved — Snap-Friendly Side-by-Side Window Support (Low-Res & High-DPI Displays)**: Replaced fixed horizontal toolbar rows in both Standard View and Story Builder with responsive wrapping toolbars, reducing the main window's minimum width from 1,556 px down to 444 px so two windows can snap cleanly side-by-side (`Win+Left` / `Win+Right`) on 1280×720, 1366×768, and 150% DPI screens without clipping controls.
- **Improved — Auto-Stacking & Auto-Collapsing Side Panels on Narrow Windows**: When the main window is narrowed below 900 px, Standard View automatically stacks the Stories/Activity panel beneath the transcript so the transcript keeps full readable width, and Story Builder automatically collapses the Source Bin (restoring both layouts when widened again).

## v3.12.46-beta
- **Fixed — WordPress Transcript Disclaimer Not Written to Posts**: Fixed a settings disconnect where the **Custom Header / Footer Notice** text and top/bottom placement entered in the WordPress export window were not passed to published posts or synced with **Preferences → WordPress**, and wrapped the notice in a clean WordPress HTML block to avoid Gutenberg block-recovery prompts.
- **Fixed — Video Frame Capture in WordPress Export Window**: Fixed a broken background frame-capture worker that caused scrubbing the **Grab frame from video** slider to fail on video projects, hardened JPEG frame extraction for 10-bit/VP9/AV1 YouTube downloads with automatic fallback retry, and fixed the background YouTube thumbnail fetcher when a preview isn't cached locally.
- **Fixed — Settings Reset & YouTube Fallback Reliability**: Fixed AI Models storage folder reset in **Restore System Defaults** and expanded the automated diagnostic suite with settings key-parity checks, worker/dialog call-signature checks, clean desktop-only skips in headless runs, and new tests for **Restore System Defaults**, **AI Performance Benchmark**, background worker threads, 8-bit/10-bit video frame capture, desktop dialogs, and live transcript-to-timeline playback sync.

## v3.12.45-beta
- **Improved — Streamlined File, Edit, Tools & Help Menus**: Renamed **File → Export...** to **File → Export & Publish...** and removed the redundant **Publish to WordPress...**, **Publish to YouTube...**, and duplicate **Load Existing WordPress Episode...** entries from **File → More Export & Share**; renamed **Edit → Find and Replace...** to **Edit → Find...** to pair cleanly with **Replace...**; grouped rebuild and cache cleanup utilities into **Tools → Media & Cache Maintenance**; and grouped diagnostic utilities into **Help → Diagnostics & Logs**.
- **Improved — Updated English & Spanish User Guides**: Audited all built-in English and Spanish guides to match the latest **File**, **Edit**, **View**, **Tools**, and **Help** menu paths and keyboard shortcuts.

## v3.12.44-beta
- **Improved — Streamlined File Menu**: Grouped media, project, document, and remote episode openers (YouTube, WordPress, and archived source re-download) into a single **File → Open** submenu and moved secondary archive, chapter-copy, and plugin export actions into **File → More Export & Share**, making the File menu shorter and easier to scan.
- **Improved — Clearer "Send to REAPER" Naming**: Renamed **Open in REAPER** to **Send to REAPER** in the File menu, Story Builder header, Keyboard Shortcuts, Preferences, and English/Spanish user guides so outbound handoffs to REAPER are distinct from actions that open files into the app.

## v3.12.43-beta
- **Added — One-Click "Send to REAPER" (`Ctrl+Shift+R`)**: Send any Standard View episode or Story Builder rough cut directly into Cockos REAPER from **File → Send to REAPER** or the **Send to REAPER** button in the Story Builder header. A companion `.rpp` project is created automatically with full media links, item notes, and clip identifiers, and opens cleanly in a new project tab if REAPER is already running.
- **Added — REAPER Auto-Detection & Custom Path Override**: Automatically finds REAPER on Windows, macOS, and Linux, with an optional **REAPER Executable Path** override under **Preferences → External Audio & Video Editors** (plus a one-click **Locate REAPER...** prompt for portable or custom installations) and updated English and Spanish user guides.

## v3.12.42-beta
- **Improved — Built-In Plugins Enabled Out of the Box**: Language Translation, WordPress Publisher, and YouTube Video Publisher now come pre-installed and enabled by default on fresh installations so new users can translate transcripts and publish to WordPress or YouTube right away. Heavy translation models still download only on demand, and any plugin can still be turned off at any time in **Manage Plugins**.

## v3.12.41-beta
- **Fixed — Consistent Batch Save Locations for Projects & Transcripts**: Fixed an issue where batch processing could save `.rtvs` project files one folder above the chosen transcripts folder or check the wrong directory when skipping existing outputs. Projects, transcripts, and skip-existing checks now always resolve from the same save location rules.
- **Improved — Compact 2-Column Batch Window with Live Save-Path Preview**: Redesigned the Batch Processing window into a shorter 2-column layout (File Queue and Target Save Location on the left; scrollable Processing & Export Options on the right; action buttons pinned at the bottom) so it fits comfortably on smaller laptop displays, added a live preview showing exact `.rtvs` and transcript save folders before you click Start, added inline clear buttons to both folder fields, and synchronized saving/resetting defaults across both fields.

## v3.12.40-beta
- **Improved — Cleaner System Diagnostics & Release Notes**: Rewrote System Bench test titles, descriptions, and pass summaries in plain language, hid internal source-tree checks from regular end-user runs, and refreshed this changelog so every release describes user-facing improvements clearly without internal development jargon.

## v3.12.39-beta
- **Fixed — Packaged Build Diagnostics & Plugin Reloading**: Fixed a plugin loading issue in installed builds that could cause WordPress publishing dialogs to mismatch after reloading plugins, and fixed two System Bench diagnostics that failed when raw source files were not present in packaged builds.

## v3.12.38-beta
- **Improved — Edit-Preserving REAPER Auto-Sync**: Updating, trimming, extending, or splitting clips in REAPER now respects your manual edits. Deleting take markers opts that clip out of automatic marker regeneration so deleted markers never reappear, and custom clip colors, take names, and edited Item Notes are preserved.
- **Added — Granular REAPER Preferences**: Added separate checkboxes under **Preferences → External Audio & Video Editors** to toggle verbatim transcripts in REAPER Item Notes and automatic transcript/marker syncing when trimming or splitting clips.
- **Fixed — Preferences Layout & Bilingual Labels**: Widened the Preferences sidebar so category names no longer clip, fixed missing `&` characters in External Audio & Video Editors labels, and updated English and Spanish guides and UI translations.

## v3.12.37-beta
- **Improved — Responsive Dialogs & High-DPI Layout**: Eliminated text clipping and cramped layouts across Standard View, Story Builder, ID3 Tag Editor, Manage Models, Unified Export, and the User Guide viewer at 1280×720, 1366×768, 150% DPI scaling, and in both English and Spanish.

## v3.12.36-beta
- **Fixed — Keyboard Shortcuts & Edit-Mode Paragraphs**: Resolved shortcut conflicts (`Ctrl+T`, `Ctrl+K`, `Shift+Enter`), ensured `Ctrl+\` clears all formatting in Story Builder, and fixed pressing `Enter` in Edit Mode so new paragraphs are preserved after re-rendering.
- **Improved — Background Responsiveness & Cleanup**: Moved room-tone decoding, data purging, GPU environment removal, and WordPress episode lookups/downloads off the UI thread so dialogs stay responsive, prevented duplicate error popups during speaker detection and translation, and ensured Speaker Manager releases audio handles cleanly on close.

## v3.12.35-beta
- **Fixed — Packaged Plugin Loading & Windows Auto-Updater**: Fixed bundled plugin imports in installed builds, fixed Windows elevated installer launching on 64-bit systems, skipped empty Microsoft Store Python stubs during updates, and prevented cancelled update downloads from showing stale errors.

## v3.12.34-beta
- **Added — Full Bilingual (English & Spanish) User Guides & UI Localization**: Translated all 7 built-in user guides into Spanish with offline fallbacks, added automatic language detection plus an in-reader English/Español switcher to the User Guide viewer, and expanded Spanish UI localization across menus, Standard View, Story Builder, and dialogs while keeping UI language independent of transcription and translation defaults.

## v3.12.33-beta
- **Fixed — Per-Story Exports, Subtitles & MP3 Tags**: Prevented comments from other stories from appearing in single-story `.docx` exports, applied ID3 tags and artwork to individual exported story MP3 clips, aligned `.srt`/`.vtt` subtitle timestamps to trimmed story/YouTube clip starts, fixed UTF-16 ID3 comment parsing, and hardened REAPER/CUE export escaping and backup settings handling.

## v3.12.32-beta
- **Fixed — Story Builder, Audio Export & Model Management Reliability**: Fixed producer-note dialog opening (`Ctrl+M`), relative preview seeking, and multi-speaker copy/paste into Story Builder; prevented audio export stalls on long exports; fixed voice profile matching crashes and solo speaker-detection batch advancement; and ensured model downloads verify installed files before reporting ready.

## v3.12.31-beta
- **Improved — Export & Formatting Reliability**: Added clean process cleanup on FFmpeg timeouts, improved DAW timeline URI encoding and label escaping, matched exported clip audio codecs to the chosen file extension, and persisted Standard View text formatting (Bold, Italic, Underline, Strikethrough, and Clear Formatting) across undo/redo and saves.

## v3.12.30-beta
- **Improved — Responsive Export Dialogs & Video Scrubbing**: Moved WordPress metadata loading, podcast feed refreshes, video thumbnail frame capture, and YouTube MP4 rendering to background threads so the Export dialog opens instantly and stays responsive.

## v3.12.29-beta
- **Improved — Faster Batch Skipping & Model Removal**: Batch Processing's **Skip Existing** option now skips already-exported files immediately before loading waveforms, model and GPU environment removal runs in the background without freezing the window, and update verification keeps the interface responsive.

## v3.12.28-beta
- **Fixed — Manage Models Buttons After Translation Download**: Fixed Manage Models controls remaining disabled after a translation model download finishes or is cancelled.

## v3.12.27-beta
- **Improved — Higher-Accuracy Default Translation Model**: Switched the default offline translation model to standard **OPUS-MT** for better broadcast and podcast accuracy while keeping the lightweight fast option available in Preferences and Manage Models.

## v3.12.26-beta
- **Improved — Smoother Timeline Playback & Story Builder Loading**: Reduced unnecessary waveform and comment redraws during zoomed playback and hover scrubbing, and added a loading progress indicator when opening large Story Builder projects or rendering previews.

## v3.12.25-beta
- **Fixed — Speaker Detection Model Installation**: Fixed downloading and detecting the WeSpeaker speaker-identification model in **Manage Models** on Windows, macOS, and Linux.

## v3.12.24-beta
- **Fixed — Opening Full Transcripts in a New Story Builder Window**: Fixed launching **Edit Full Transcript in Story Builder** in a new window so menus, Save, Undo, and foreground window focus initialize properly.

## v3.12.23-beta
- **Added — Configurable Story Builder Filename Suffix**: Added a default filename suffix setting (default `_edit`, customizable under **Preferences → Story Builder**) so saving a Story Builder project won't accidentally overwrite your original Standard View `.rtvs` file.
- **Improved — Faster Network-Drive Story Builder Loading**: Dramatically reduced redundant file checks when opening multi-clip Story Builder projects stored on shared or network drives.

## v3.12.22-beta
- **Fixed — Story Builder Typing Freezes & Shortcuts**: Eliminated keystroke freezes on network drives, made active preview cancellation non-blocking, sped up live spoken-word highlighting, and improved reliability of `Esc`, `Ctrl+=`, `Ctrl+F`, and `Ctrl+H`.

## v3.12.21-beta
- **Fixed — Shortcut Routing, Stability & Data Safety**: Eliminated ambiguous shortcut warnings, routed formatting and comment shortcuts (`Ctrl+B`, `Ctrl+I`, `Ctrl+U`, `Ctrl+Shift+H`, `Ctrl+\`, `Ctrl+M`) properly inside Story Builder, routed hardware media keys to Story Builder playback, ensured plugin draft settings save cleanly on close, and improved ID3 artwork handling and corrupt-file recovery.

## v3.12.20-beta
- **Fixed — Find & Replace Shortcuts**: Fixed `Ctrl+F` and `Ctrl+H` shortcut collisions so both open Find & Replace reliably in Standard View and Story Builder.
- **Improved — Story Builder Visual Guide**: Added live Story Builder screenshots to the README and built-in Story Builder user guide.

## v3.12.19-beta
- **Fixed — Story Builder Editor Stability**: Fixed `Ctrl+F` / `Ctrl+H` inside the Story Builder script editor, prevented unexpected viewport scroll jumps after deleting words or clicking while paused, and eliminated false unsaved-change indicators when opening a project.

## v3.12.18-beta
- **Improved — Updated User Guides & Comments Sidebar**: Updated the Story Builder and Export Formats user guides with full walkthroughs of recent editing, audio polish, and ID3 chapter features, and fixed occasional comment card overlap during rapid refreshes.

## v3.12.17-beta
- **Added — Broadcast Script Formatting & Producer Comments in Story Builder**: Added range-anchored Producer Comments (`Ctrl+M` / `Ctrl+Alt+C`, exported as native Word comments in `.docx` and styled callouts in `.pdf`), inline emphasis formatting and highlighting (`Ctrl+B`, `Ctrl+I`, `Ctrl+U`, `Ctrl+Shift+H`), cleaner right-click submenus, and customizable Story Builder shortcuts.

## v3.12.16-beta
- **Improved — Compact Story Builder Script Bar & Default Target Loudness**: Grouped script view toggles into a compact **Display** menu with a labeled **Font** selector, and added a configurable **Default target loudness (LUFS)** setting (`-30.0` to `-8.0 LUFS`) plus custom LUFS entry in **Audio Polish**.

## v3.12.15-beta
- **Improved — Story Builder Spellcheck, Unified Find & Replace, and Playback Highlight**: Fixed wavy spellcheck underlines in Story Builder scripts, unified Story Builder with Standard View's **Find & Replace** dialog (preserving word audio timing and undo), and switched active-word playback highlighting to a clean background tint without underlining.

## v3.12.14-beta
- **Added — Story Builder Script Ergonomics**: Added inline offline spellcheck with Glossary and speaker allowlisting, timing-preserving Find & Replace, a persisted **Follow Playhead** toggle (`Ctrl+F12`), and a **Font Size %** selector synced with zoom shortcuts.

## v3.12.13-beta
- **Fixed — Story Builder Export Dialog & Live Loudness Preview**: Fixed an error when opening the Story Builder Export dialog and ensured cached clips immediately reflect live Target LUFS preview leveling.

## v3.12.12-beta
- **Added — Room Tone Fill & Live Loudness Normalization in Story Builder**: Added **Capture Room Tone** and **Use Room Tone Fill for Pauses** to replace harsh digital silence with natural room tone, plus live EBU R128 loudness leveling presets (`-24`, `-16`, `-14 LUFS`) in preview and rough-cut audio exports.

## v3.12.11-beta
- **Added — Non-Destructive Deleted Cuts & Long-Pause Shortening**: Deleted words and clips in Story Builder can now be viewed as dimmed strikethrough cuts (**Show Deleted Cuts**) and individually restored at any time. Added clickable inline long-pause badges (`[1.8s]`) and one-click **Shorten All Long Pauses...** cleanup.
- **Improved — Story Builder Playback & Workflow**: Improved streaming playback stability, added automatic playhead snap to edit seams on delete, added an optional ruler-only seek setting, and defaulted **Edit Full Transcript in Story Builder** to open in a new window so your Standard View project stays open.

## v3.12.10-beta
- **Added — Instant Streaming Preview & "Play Around Edit" (`Shift+Space`)**: Story Builder now streams playback directly from source audio with smooth boundary micro-fades and variable speed (`0.5x–2.0x`) without waiting for full-file rendering, and adds **Play Around Edit** (`Shift+Space`) to audition right across your latest cut.

## v3.12.9-beta
- **Added — Full-Transcript Story Builder Editing, ID3 Show Presets & MP3 Chapters**: Added one-click **Edit Full Transcript in Story Builder**, multi-speaker copy/paste preservation, faster hour-long exports and waveform redraws, reusable **ID3 Show Presets** in the ID3 Tag Editor, and embedded **MP3 chapter markers** for Full Episode and Story Builder MP3 exports.

## v3.12.8-beta
- **Added — ID3 Tagging for WAV/Non-MP3 Projects & Automatic MP3 Export Tagging**: You can now edit project-level ID3 tags and cover artwork for WAV, video, and Story Builder projects, choose between Original or MP3 export formats, and automatically embed those tags into exported MP3 files.

## v3.12.7-beta
- **Added — Story Builder Silence & Pause Tools**: Added **Insert Silence** presets and custom durations, **Replace Deleted Words with Silence** (exact duration), toggleable inline `[0.5s silence]` script markers, resizable timeline silence blocks, and clean empty gaps in DAW/NLE exports.

## v3.12.6-beta
- **Improved — High-Contrast Text Cursor & Side-by-Side Window Placement**: Added a high-contrast I-beam text cursor for Dark and High Contrast themes and ensured **Story Builder (Side-by-Side)** keeps window title bars and resize edges cleanly on screen.

## v3.12.5-beta
- **Improved — Story Builder `View` Menu Controls**: Adapted the `View` menu for Story Builder with persisted toggles (`Alt+1`–`Alt+4`) for Timeline, Preview Transport, Clip Inspector, Source Bin, and Waveform visibility.

## v3.12.4-beta
- **Fixed — Story Builder Editing, Background Exports & Media Keys**: Fixed toolbar Paste/Split/Delete actions, multi-word speaker editing, and inline quote punctuation; moved Story Builder exports and trimming into background tasks so the app stays responsive; and routed hardware media keys to Story Builder playback.

## v3.12.3-beta
- **Improved — Story Builder Search Navigation**: Pressing `Enter` in Story Builder's script search returns focus to the timeline for immediate `Space` playback while keeping highlights visible, and `Esc` clears search cleanly.

## v3.12.2-beta
- **Fixed — Safer Drag-Cut Delete Protection**: Prevented plain `Delete` / `Backspace` from deleting a selected clip while a drag-highlight range is active in Safer delete mode.

## v3.12.1-beta
- **Improved — Story Builder Split Seams & Non-Destructive Heal Split**: Distinguished contiguous splits with dashed dividers, prevented outward edge drags from overlapping adjacent same-source audio, and added right-click **Heal Split** to merge split clips back together non-destructively.

## v3.12.0-beta
- **Added — Story Builder (Descript-Style Paper-Edit & Audio Assembly Workspace)**:
  - Assemble multi-source stories in a flowing word-processor script synced with a high-resolution waveform timeline, drag-and-drop clip ordering, inline Narration blocks, and a collapsible Source Bin.
  - Edit audio by deleting words in the script, splitting at the playhead (`S`), dragging clip edges on the timeline, or using the visual **Trim Audio...** dialog—all backed by full Undo/Redo and live audio preview.
  - Copy quotes directly from Standard View (`Ctrl+C`) and paste them into Story Builder (`Ctrl+V`) as audio clips, open **Story Builder (Side-by-Side)**, configure Story Builder behavior under **Preferences → Story Builder**, and export rough-cut WAV/MP3 audio, broadcast scripts (`.docx`/`.pdf`), or multi-track timelines for REAPER, EDL, and Final Cut Pro XML.

## v3.11.8
- **Fixed — Transcript Search Persistence**: Cleared previous search terms and highlights automatically when opening a new media file or project.

## v3.11.7
- **Added — Multi-Window AI Job Warning**: Warns you before starting transcription or speaker detection if another window is already running an AI job, and improved Find Prev / Next arrow visibility.

## v3.11.6
- **Fixed — Clean Blank Workspace in New Windows**: Opening a new window now starts with a blank workspace instead of reopening your last project.

## v3.11.5
- **Added — Multiple Application Windows**: Added **File → New Window** (`Ctrl+Shift+N`) to work on multiple projects side by side.

## v3.11.4
- **Improved — Saved Voice Profiles Workflow**: Made the Voice Profiles Manager a non-blocking floating window, added an **Auto-match saved voice profiles** option to **Process Audio...**, added two-tier Confident/Possible match review with profile blending, and added right-click voice profile assignment in the transcript.

## v3.11.3
- **Improved — Toolbar & Comments Polish**: Added a quick **Process Audio...** toolbar button, compact search chevrons, and a live comment count badge on the **Comments** toggle button.

## v3.11.2
- **Fixed — Project Close Cleanup**: Closing a project or loading new media now clears previous comments, translations, search queries, and timeline selections cleanly.

## v3.11.1
- **Improved — Streamlined README & Plain-Language User Guides**: Refreshed the GitHub README with a live application screenshot and simplified all built-in user guides into clear, plain-language walkthroughs.

## v3.11.0
- **Added — Remote Episode Import & Managed Media Cache**: Import episodes directly from YouTube (`File → Open Remote Episode → From YouTube Video...`, `Ctrl+Alt+Y`) or existing WordPress posts into an automatically managed media cache.
- **Improved — Selection Duration Readouts, Speech Defaults & Performance**: Added live selection duration readouts in the status bar and timeline tooltips, configurable video thumbnail density, fast **NVIDIA Parakeet ONNX** default English transcription with automatic Whisper fallback for other languages, offline spellcheck with Glossary allowlisting, media-only Batch Processing, and asynchronous temporary cache cleanup.
