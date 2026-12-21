# REAPER & Digital Audio Workstation (DAW) Live Bridge

This guide explains how to configure and use the real-time integration between **Radio & TV Segmenter (RTVS3)** and **Cockos REAPER DAW** (as well as other DAWs and video editors such as Adobe Audition, Premiere Pro, and DaVinci Resolve).

---

## 1. Overview & Quick Start: Which REAPER Workflow Should I Use?

RTVS3 handles transcription, speaker labeling, rough-cut script editing, translation, and publishing (MP3, DOCX/PDF, WordPress, YouTube), while **Cockos REAPER** handles multi-track mixing, EQ, compression, noise reduction, music ducking, surgical fade/silence tuning, and final mastering.

Before your first session, install the bundled REAPER companion scripts once (see **Section 2** below)—it takes about 30 seconds and requires no paid plugins or extensions.

### Choose the Workflow That Fits Your Project

#### Workflow A: Clean & Master a Full Episode in REAPER (Standard View <-> REAPER)
Best when you want to denoise, EQ, compress, or level an entire recording *without* rearranging clips or changing the overall duration:
1. Open your audio or video file in **Standard View**, transcribe it, identify speakers, and optionally mark stories.
2. Press **`Ctrl+Shift+R`** (**File > Send to REAPER**) to open the episode in REAPER with regions, speaker tracks (optional), and a pre-configured **24-bit FLAC (Lossless, ~50% smaller)** render destination (`Media/<stem>_reaper_processed.flac`).
3. Apply your noise reduction, EQ, compression, and loudness chain in REAPER (and optionally add or adjust REAPER **Regions** or named **Point Markers** with `M`).
4. Press **`Alt+Shift+R`** (**RTVS3: Render Processed Audio & Return to RTVS**) in REAPER.
5. RTVS3 automatically catches the render, brings itself to the foreground, and opens the **Returned from REAPER** dialog so you can swap in the processed audio in one click—preserving your transcript, word timestamps, speaker labels, and story boundaries (for video projects, RTVS3 automatically remuxes the processed audio with the original video stream).
   - *Bonus if you also use Story Builder:* If a Story Builder project references that source `.rtvs` file, switching to Story Builder automatically detects the updated source audio and offers a one-click, undoable relink so all clips immediately use the cleaned audio.

#### Workflow B: Direct-to-Story-Builder Rough Cut -> Fine-Tune & Master in REAPER -> Publish (3 Steps, Zero Re-Transcription)
Best when you are cutting, deleting, or rearranging dialogue in **Story Builder**, then polishing cuts, silences, fades, EQ, compression, or music beds in REAPER before segmenting, translating, or publishing to WordPress/YouTube:
1. **Transcribe & Rough Cut Directly in Story Builder**:
   - Choose **File > Open > Media in Story Builder...** to load a raw audio or video file directly into a rough-cut workflow—RTVS3 automatically switches to the waveform/processing view so live transcription and speaker-detection progress stay visible, then opens **Story Builder** automatically as soon as processing finishes.
   - *(Alternatively, when running **Run Processing** in Standard View, check **Start Rough Cut in Story Builder when done**, or press **`Ctrl+Alt+E`** after transcription—or **`Ctrl+Shift+Alt+S`** side-by-side to pull quotes from multiple interviews.)*
   - Delete unwanted words, trim pauses, and reorder clips in Story Builder.
2. **Send to REAPER & Master**:
   - Click **Send to REAPER** in the Story Builder header bar (or press **`Ctrl+Shift+R`**). RTVS3 keeps everything organized inside one project folder (`<Project>.rtvs-story`, `REAPER/<Project>.rpp`, `Media/<Project>_reaper_processed.flac`, and `<Project>_Final.rtvs`), tags each dialogue item with `[RTVS_CLIP_ID:...]`, and launches REAPER automatically.
   - In REAPER, fine-tune clip boundaries, fades, and silences, add music beds or SFX tracks, apply EQ/compression/noise reduction, and optionally add **Regions** or named **Point Markers (`M`)**.
3. **Render & Return to Standard View (`Alt+Shift+R`)**:
   - When your mix is finished, press **`Alt+Shift+R`** (**RTVS3: Render Processed Audio & Return to RTVS**) in REAPER. REAPER renders your lossless **24-bit FLAC** mixdown and records the final timeline position of every RTVS dialogue clip, region, and named point marker.
   - Either open RTVS3 window (Standard View or Story Builder) automatically catches the render, raises itself to the foreground, and shows **Returned from REAPER** defaulting to **Open Master in Standard View (Ready to Publish)** (with **Keep Editing in Story Builder** as a secondary option).
   - Every word's timestamp, speaker label, and transcript paragraph is remapped onto the finished audio with **zero re-transcription**, ready to divide into stories, translate, edit ID3 tags, and publish to MP3, DOCX/PDF, WordPress, or YouTube.

#### Workflow C: Live Copy & Paste Quotes into an Existing REAPER Session
Best when you already have a REAPER template open and want to grab quotes or stories one by one:
1. Highlight any dialogue in RTVS3's transcript (or drag a range on the timeline) and press **`Ctrl+C`**.
2. Switch to REAPER, place the edit cursor on the desired track, and press **`Alt+Shift+V`** (**Paste Latest Clip**).
   - Respects REAPER's active **Ripple Editing** mode (**Off**, **Per-Track**, or **All-Tracks**), automatically splitting items under the cursor and shifting downstream items/markers when Ripple Editing is enabled.
3. Alternatively, press **`Alt+Shift+D`** in REAPER (if ReaImGui is installed) to browse, search, audition, and insert stories directly from the dockable Transcript Browser.

### Quick-Reference Shortcut Cheat Sheet

| Where | Default Shortcut | Action | When to Use It |
| :--- | :--- | :--- | :--- |
| **RTVS3** | `Ctrl+Shift+R` | **Send to REAPER** | Export Standard View or Story Builder to `.rpp` and open in REAPER |
| **RTVS3** | `Ctrl+Alt+E` | **Edit Full Transcript in Story Builder** | Start a Story Builder rough cut from the active transcript |
| **RTVS3** | `Ctrl+C` | **Copy Selection** | Copy clean text + lossless REAPER clip cue simultaneously |
| **RTVS3** | `Ctrl+Shift+C` | **Copy as WAV Clip** | Paste lossless WAV slice into Audition, Premiere, Resolve, or Pro Tools |
| **RTVS3** | `Alt+Shift+A` / `Alt+Shift+O` | **Replace / Revert Audio** | Manually swap in processed audio from any DAW or revert to original |
| **REAPER** | `Alt+Shift+R` | **Render Processed Audio & Return to RTVS** | Render final processed mix (lossless 24-bit FLAC by default) & return to RTVS3 |
| **REAPER** | `Alt+Shift+V` | **Paste Latest Clip** | Insert latest `Ctrl+C` quote from RTVS3 at the edit cursor (Ripple-aware) |
| **REAPER** | `Alt+Shift+D` | **Open Transcript Dock** | Dockable word-highlighted transcript browser & search inside REAPER (ReaImGui) |
| **REAPER** | `Alt+Shift+B` | **Return Clip Edits Only to Story Builder (No Audio Render)** | Send REAPER dialogue trims/splits/reorders back into Story Builder without rendering audio |
| **REAPER** | `Alt+Shift+U` | **Sync Dialogue Update** | Push Story Builder dialogue edits into an open REAPER project without touching music/FX |
| **REAPER** | `Alt+Shift+L` | **Toggle Live Playhead Sync** | Mirror playhead & word-clicks live between Story Builder and REAPER |

### Key Benefits:
1. **Non-Destructive & Lossless in REAPER**: Pasting or sending clips into REAPER references your original master audio file directly at the exact start and end timecodes, with zero intermediate re-encoding.
2. **Lossless 24-bit FLAC Default Renders**: Returned REAPER masters default to **24-bit FLAC (Lossless, ~50% smaller)**—bit-for-bit identical to 24-bit WAV for future re-editing while cutting disk usage roughly in half.
3. **Verbatim Transcript in Item Notes & Take Markers**: Full speaker-attributed dialogue is placed in REAPER's **Item Notes**, with optional color-coded **Take Markers** on each speaker turn or sentence cue.
4. **Live Trim, Extend & Split Auto-Sync**: Dragging a clip's left or right edge in REAPER—or splitting a clip with `S`—automatically updates Item Notes, Take Name timecodes, and Take Markers.
5. **Zero Re-Transcription Round-Trips (With Regions & Comments)**: Both full-episode mastering and rearranged Story Builder mixes return with all words, timestamps, speaker labels, REAPER Regions, and named Point Markers intact.
6. **Universal Audio Clipboard (`Ctrl+Shift+C`)**: For Adobe Audition, DaVinci Resolve, Premiere Pro, and Pro Tools, enable **Enable WAV audio clip rendering (Ctrl+Shift+C) for non-REAPER DAWs** under **Settings > Preferences... > External Audio & Video Editors**, then press **Ctrl+Shift+C** to paste lossless WAV slices directly with **Ctrl+V**.

---

## 1a. Single-Folder Bundle & Unified "Send to REAPER" (Standard View & Story Builder)

RTVS3 keeps every round-trip asset neatly organized inside your active project folder—eliminating repeated Save-As prompts:

```text
Episode_42/
├── Episode_42.rtvs                         (Original Standard View project)
├── Episode_42.rtvs-story                   (Story Builder rough-cut sequence)
├── Episode_42_Final.rtvs                   (Finished Standard View master after Alt+Shift+R)
├── REAPER/
│   └── Episode_42.rpp                      (REAPER session referencing original source media)
└── Media/
    └── Episode_42_reaper_processed.flac    (Lossless 24-bit FLAC render returned from REAPER)
```

### Sending to REAPER (One-Click or With Options)
Both Standard View (**File > Send to REAPER**, `Ctrl+Shift+R`) and Story Builder (the **Send to REAPER** toolbar button or **DAW / NLE** menu) use the same unified behavior controlled by your preference:

- **Ask what to send before launching REAPER (Ctrl+Shift+R)** *(under **Settings > Preferences... > External Audio & Video Editors**)*:
  - When **checked**, **Send to REAPER** opens the compact options dialog below so you can adjust scope, track layout, notes, colors, take markers, or the `.rpp` destination path.
  - When **unchecked** (or after checking **Don't ask again before sending to REAPER** in the dialog), **Send to REAPER** launches REAPER immediately in one click using your saved defaults and single-folder path.
- **Send to REAPER with Options...**: Always available in **Tools > REAPER Sync** and Story Builder's **DAW / NLE** menu whenever you want to override your defaults for a specific send.

![Send to REAPER options dialog](../images/reaper_send_dialog.png)

In the **Send to REAPER** options dialog, you can configure:
- **Export scope** *(Standard View)*: **Full Episode (with splits)**, **All Stories Only**, or **Selected Stories Only**.
- **Non-story audio** *(Standard View)*: **Keep active (split)** or **Mute non-story items**.
- **Track layout**: **Single track**, **Separate track per story / segment** *(Standard View)*, or **Separate track per speaker** (ideal for independent vocal EQ/compression).
- **Data & Metadata**: **Include transcript text in item notes**, **Color items by speaker**, and **Take markers** (*Speaker changes only*, *Every sentence*, or *None*).
- **Save `.rpp` to**: Shows the exact destination path with a **Browse...** button so you can change the folder or filename on the fly.
- **Save these choices as defaults** and **Don't ask again before sending to REAPER** are separate checkboxes.
- If the target `.rpp` file already exists, RTVS3 offers **Create New Version...** (with an editable suffix like `_per_speaker` or `_v2`) so REAPER opens the new version in a fresh tab alongside your existing one, or **Overwrite Existing**.

### Custom REAPER Installation Path (Portable or Non-Standard Installs)
RTVS3 automatically detects standard REAPER installations on Windows, macOS, and Linux. If you use a portable or custom REAPER folder:
- Open **Settings > Preferences... > External Audio & Video Editors** and set **REAPER Executable Path (Optional)** using **Browse...**, or click **Locate REAPER...** if prompted on first launch. Leave the field blank (or click **Auto-Detect**) to return to automatic detection.

---

## 1b. Advanced REAPER Sync & Live Playhead Companion (Story Builder)

For most projects, **`Send to REAPER`** (`Ctrl+Shift+R`) followed by **`Render Processed Audio & Return to RTVS`** (`Alt+Shift+R`) is all you need.

When you want non-destructive clip-only editorial syncing without rendering audio, open **Tools > REAPER Sync > Advanced REAPER Sync** (or Story Builder's **`DAW / NLE`** menu, which also offers direct **FCPXML** and **EDL** exports for DaVinci Resolve, Final Cut Pro, Premiere Pro, Audition, and Pro Tools):
- **Push Dialogue Update to REAPER (`Alt+Shift+U`)** (run `rtvs_reaper_sync_dialogue.lua` / `Alt+Shift+U` in REAPER): Updates or appends only RTVS-managed dialogue items (`[RTVS_CLIP_ID:...]`) without disturbing music beds, SFX tracks, FX chains, sends, or envelopes.
- **Return Clip Edits Only to Story Builder (No Audio Render) (`Alt+Shift+B`)** (run `rtvs_reaper_pull_editorial.lua` / `Alt+Shift+B` in REAPER first): Imports dialogue trims, splits, reorders, deletions, and silence gaps back into Story Builder (undoable with `Ctrl+Z`) **without** rendering audio—automatically re-syncing transcript text to source timestamps while preserving clip fades/mutes and flagging glued, time-stretched, pitch-shifted, or reversed items safely. *(Use **`Alt+Shift+R`** in Section 1c instead whenever you want to bring back your processed audio + final cuts together.)*
- **Live Playhead Sync (`Alt+Shift+L`)**: Toggle **Live Playhead Sync** in Story Builder (or **Tools > REAPER Sync**) and press `Alt+Shift+L` in REAPER for fast, read-only cursor & word-click mirroring (REAPER displays a brief ON/OFF cursor tooltip and toolbar toggle state).

---

## 1c. Processed Audio Round-Trip, Regions & Point Markers (`Alt+Shift+R`)

RTVS3 supports lossless processed-audio round-trips from REAPER for both **Standard View** and **Story Builder**—requiring zero third-party REAPER extensions.

### Default Lossless 24-bit FLAC Render Target (Or Switch to 24-bit WAV)
When you send a project to REAPER, RTVS3 pre-configures the `.rpp` render settings to output **24-bit FLAC (Lossless, ~50% smaller)** into your project's `Media/` folder (`Media/<stem>_reaper_processed.flac`). Because FLAC is bit-for-bit lossless (and uses mid-side stereo compression that keeps speech compact while preserving full stereo width for music), you can re-edit returned files as many times as needed with zero quality loss.
- If you prefer uncompressed WAV for a downstream tool that does not accept FLAC, switch **Default REAPER Render Target** to **24-bit WAV (Uncompressed)** under **Settings > Preferences... > External Audio & Video Editors**.
- Re-running `Alt+Shift+R` overwrites `<stem>_reaper_processed.flac` in place rather than piling up duplicate `_v2`/`_v3` copies.

### Direct `Alt+Shift+R` Return, Auto-Raise & "Returned from REAPER" Dialog
1. In REAPER, finish your edits and FX chain and press **`Alt+Shift+R`** (**RTVS3: Render Processed Audio & Return to RTVS**), or click **Render Processed Audio & Return to RTVS** in the Transcript Dock.
2. Whichever RTVS3 window is open (**Standard View** or **Story Builder**) automatically detects the handoff, brings RTVS3 to the foreground, and opens the unified **Returned from REAPER** dialog:

![Returned from REAPER confirmation dialog](../images/reaper_return_dialog.png)

3. Choose how to proceed:
   - **From Story Builder**: Defaults to **Open Master in Standard View (Ready to Publish)**, creating `<Project>_Final.rtvs` backed by your processed FLAC mix with every word, timestamp, and speaker label aligned—ready to segment, translate, tag, and publish. Choose **Keep Editing in Story Builder** if you want to stay in your rough-cut sequence instead.
   - **From Standard View**: Click **Apply in Standard View** to swap in the processed audio while preserving your transcript, word timestamps, speaker labels, and story boundaries.
     - **Duration Safeguards**: Matches within `0.15s` swap seamlessly; small reverb/limiter tails (`0.15s–2.0s`) show a gentle note; large timing shifts (`> 2.0s`) block automatic swapping so transcript timestamps never drift out of sync.
     - **Video Project Protection**: If your original media is a video file (`.mp4`, `.mov`, `.mkv`, etc.), RTVS3 automatically remuxes the processed audio with the original video stream (`-c:v copy`) into a new sibling video file so video preview, thumbnails, and video exports keep working.
     - **Manual Replace & Non-Destructive Revert**: Swap in processed audio from *any* external editor via **Tools > Replace Audio File (Keep Transcript & Stories)... (`Alt+Shift+A`)**, or restore the untouched original media via **Tools > Revert to Original Audio (`Alt+Shift+O`)** (which also optionally offers to delete the unused `_reaper_processed` file, defaulting to **No** for safety).

### Importing REAPER Regions & Named Point Markers (`M`)
While mixing in REAPER, you can mark broadcast segments and editorial notes right on REAPER's ruler:
- **REAPER Regions -> Standard View Stories / Segments**: Any REAPER **Regions** in your session appear as an **Import REAPER region(s) as Segments** checkbox in the **Returned from REAPER** dialog. When returning to Standard View, if REAPER's regions still match your existing stories, the checkbox defaults to unchecked so your existing story titles and metadata remain untouched; if you added or adjusted regions in REAPER, it defaults to checked.
- **Named Point Markers (`M`) -> Editorial Comments**: Any named REAPER **Point Markers** (press `M` in REAPER and give the marker a name like *"Check name spelling"* or *"Audio pop here"*) appear as an **Import named REAPER point marker(s) as Editorial Comments** checkbox. When imported, each marker is anchored to the nearest word in your transcript and RTVS3 **automatically opens the Comments Sidebar** so your notes are immediately visible.

### Story Builder: Automatic Source Audio Sync
If you clean a raw source recording in REAPER through **Standard View** after you have already pulled clips from it into Story Builder:
- Switching back to Story Builder automatically detects that the underlying source project's audio changed and prompts you to **Relink to Updated Audio** (fully undoable with `Ctrl+Z`).
- You can also trigger this anytime by opening the **Source Bin**, right-clicking a source project, and choosing **Sync Updated Audio from Source Project**.

---

## 2. Setting Up the REAPER Companion Scripts

RTVS3 bundles eight native ReaScript Lua scripts:
- **`rtvs_reaper_return_audio.lua`**: One-click action (`Alt+Shift+R`) — **Render Processed Audio & Return to RTVS** — renders processed audio back into your project's `Media/` folder, exports clip positions, REAPER Regions, and named Point Markers, and notifies RTVS3 (requires no REAPER extensions).
- **`rtvs_reaper_companion.lua`**: One-key action (`Alt+Shift+V`) to paste the latest copied RTVS3 selection at the REAPER edit cursor (respecting REAPER's active Ripple Editing mode and keeping auto-sync active in the background).
- **`rtvs_reaper_auto_sync.lua`**: Optional toggle action to start or stop background auto-sync on demand (can be placed on a REAPER toolbar).
- **`rtvs_reaper_sync.lua`**: Manual one-shot action to immediately refresh all trimmed or split clips on the timeline.
- **`rtvs_reaper_dock.lua`**: Optional dockable ReaImGui browser panel (`Alt+Shift+D`) inside REAPER to search, browse, insert segments, follow playhead word-by-word, and return processed audio.
- **`rtvs_reaper_sync_dialogue.lua`**: Non-destructive Story Builder -> REAPER dialogue push sync (`Alt+Shift+U`).
- **`rtvs_reaper_pull_editorial.lua`**: Scoped REAPER -> Story Builder clip-only editorial export (`Alt+Shift+B`) — **Return Clip Edits Only to Story Builder (No Audio Render)**.
- **`rtvs_reaper_live_playhead.lua`**: Optional background toggle (`Alt+Shift+L`) for live playhead & word-click companion mirroring.

### Step 1: Install Scripts & Safe Default Shortcuts from RTVS3
1. **Close REAPER first** (so RTVS3 can safely register the actions and default shortcuts in `reaper-kb.ini`).
2. In RTVS3, go to **Settings > Preferences...** (or press **Ctrl+P** / **Cmd+P** on macOS), or choose **Tools > REAPER Sync > Install REAPER Lua Scripts...**.
3. Click **External Audio & Video Editors** on the left sidebar and click **Install REAPER Companion Scripts...**.
4. RTVS3 copies the scripts to your REAPER resource directory (`%APPDATA%\REAPER\Scripts\RTVS3` on Windows, `~/Library/Application Support/REAPER/Scripts/RTVS3` on macOS, `~/.config/REAPER/Scripts/RTVS3` on Linux), saves a backup (`reaper-kb.ini.rtvs3.bak`), registers the scripts in REAPER's Action List, and assigns these non-conflicting default shortcuts:
   - **`Alt+Shift+R`**: Render Processed Audio & Return to RTVS (`rtvs_reaper_return_audio.lua`)
   - **`Alt+Shift+D`**: Open Transcript Dock (`rtvs_reaper_dock.lua`)
   - **`Alt+Shift+V`**: Paste Latest Clip (`rtvs_reaper_companion.lua`)
   - **`Alt+Shift+B`**: Return Clip Edits Only to Story Builder (No Audio Render) (`rtvs_reaper_pull_editorial.lua`)
   - **`Alt+Shift+U`**: Sync Dialogue Update (`rtvs_reaper_sync_dialogue.lua`)
   - **`Alt+Shift+L`**: Toggle Live Playhead Sync (`rtvs_reaper_live_playhead.lua`)
   *(RTVS3 never overwrites any existing REAPER shortcut or custom binding. Any conflicting shortcut is left unassigned and listed in the installation summary so you can assign your preferred key in REAPER.)*

### Step 2: Customize Shortcuts or Load Scripts Manually (Optional)
If REAPER was open during installation, or if you want to customize any shortcut:
1. Open **Cockos REAPER** and press `?` (**Actions > Show action list...**).
2. Search for `RTVS3` in the filter box (or click **New action... > Load ReaScript...** to load scripts manually from `Scripts/RTVS3`).
3. Select an action, click **Add...** under **Shortcuts for selected action**, press your preferred key combination, and click **OK**.

---

## 3. How to Copy from RTVS3 & Paste into REAPER

### Copying in RTVS3:
You can copy selections from either the **Transcript** or **Timeline** view:
- **From the Transcript**:
  - Drag to highlight any passage of spoken dialogue, or click any story header tag.
  - Press **Ctrl+C** (or right-click and choose **Copy (Ctrl+C)**).
- **From the Timeline**:
  - Right-click and drag across the waveform to select a range, or click an existing segment block.
  - Press **Ctrl+C** (or right-click and choose **Copy Selection (Ctrl+C)**).

> **Clean Text Pasting:** Standard `Ctrl+C` copies both clean transcript text (for pasting into docs, chat, or email) and the REAPER clip cue at the same time—it never attaches audio files to your text clipboard.

### Pasting into REAPER (Ripple-Editing Aware):
1. Switch to REAPER.
2. Click the track where you want the clip placed and position your edit cursor.
   *(If no track is selected, the companion script automatically creates or routes to a track named `"RTVS3 Assemble"`).*
3. Press **`Alt+Shift+V`** (or your custom shortcut for `rtvs_reaper_companion.lua`).
4. The media item appears immediately on the timeline:
   - Aligned to the exact range copied from RTVS3.
   - Respects REAPER's active **Ripple Editing** mode (**Off** places at cursor; **Per-Track** splits any item under the cursor and shifts downstream items on that track; **All-Tracks** shifts downstream items and project markers across all tracks).
   - Color-coded with the speaker's assigned color (if enabled).
   - Non-destructive fade handles applied if configured in RTVS3.
   - The edit cursor advances to the end of the pasted clip, ready for sequential assembly.

---

## 4. Viewing the Transcript in REAPER (Item Notes & Take Names)

### Item Notes:
The full verbatim transcript is stored in REAPER's **Media Item Notes** with the same speaker headers and paragraph breaks shown in RTVS3:

```text
[00:10.0] Mayor Bradley:
Mayor announced the new budget transit proposal today.

[00:40.0] Council Member:
The funding expands light rail operations across the county.
```

- **How to view in REAPER**:
  - Right-click the media item on the timeline and choose **Item notes** (or click the small note icon in the upper-left corner of the media item).

### Take Name:
Each clip's Take Name shows the segment title (or the first 45 characters of dialogue) followed by its exact timecode range:
```text
Mayor Bradley: Transit funding announcement [00:10.0 - 01:10.0]
```

---

## 5. Granular REAPER Preferences (Render Target, Item Notes, Colors, Auto-Sync & Take Markers)

Under **Settings > Preferences... > External Audio & Video Editors > REAPER DAW Companion Bridge**, you can independently control every REAPER workflow default and metadata layer:

![External Audio & Video Editors Preferences tab](../images/reaper_preferences_tab.png)

- **Show REAPER integration in menus and toolbars**: Controls whether REAPER-specific commands (**File > Send to REAPER**, **Tools > REAPER Sync**, and the REAPER items inside Story Builder's **DAW / NLE** menu) are visible. Uncheck if you use another DAW/NLE and prefer a cleaner menu while keeping `.fcpxml` and `.edl` exports available.
- **Automatically emit REAPER DAW clip cues when copying transcript text or stories**: Master toggle for the REAPER sidecar bridge.
- **Include verbatim transcript in REAPER Item Notes**: Populates REAPER **Item Notes** (`P_NOTES`) with speaker-attributed dialogue on paste and sync. Uncheck this if you prefer blank Item Notes.
- **Apply speaker color coding to pasted DAW clips**: Applies the primary speaker's assigned RTVS3 color to media items, takes, and take markers. Uncheck to keep your default REAPER track and theme colors.
- **Auto-sync transcript and markers when trimming or splitting clips in REAPER**: Keeps a lightweight background watcher running after pasting so trimming or splitting a clip updates its metadata automatically. Uncheck for one-shot pasting (you can still sync manually anytime with `rtvs_reaper_sync.lua`).
- **Ask what to send before launching REAPER (Ctrl+Shift+R)**: Toggle between showing the **Send to REAPER** options dialog and instant one-click launching with your saved defaults.
- **Default REAPER Render Target**: Choose between **24-bit FLAC (Lossless, ~50% smaller)** *(default)* and **24-bit WAV (Uncompressed)**.
- **Default `.rpp` Save Location**: Store `.rpp` files in the same folder as the project/media, inside a `REAPER/` subfolder, or in a custom folder.

### Customizing Take Marker Styles:
Take markers appear directly on media items in REAPER as visual landmarks. Configure them under **REAPER Take Marker Style**:

1. **Speaker Changes Only (Default)**:
   - Places a single color-coded take marker at the start of each speaker turn (e.g., `[Mayor Bradley]`), keeping the timeline clean while showing speaker hand-offs.
2. **Speaker Changes + True Sentence Cues**:
   - Places short 6-word preview markers at grammatical sentence breaks (periods, question marks, exclamation points, or pauses ≥ 1.5 seconds) as well as speaker turns, working cleanly with both Parakeet and Whisper transcripts.
3. **None (No Take Markers)**:
   - Omits take markers completely while still letting you keep or hide **Item Notes** independently.

---

## 6. Live Trim, Extend & Split Auto-Sync (With Manual Edit Preservation)

Because pasted REAPER clips reference your original master audio file rather than a cropped copy, you can freely adjust edits inside REAPER:
1. Drag the **left edge** earlier to pull in preceding context or intro dialogue.
2. Drag the **right edge** later to extend the quote or reaction.
3. Position the edit cursor and press `S` to **split** one clip into two separate clips.

Whenever a clip's boundaries change (and auto-sync is enabled), RTVS3's companion script updates its **Item Notes** transcript, **Take Name** timecode range, and **Take Markers** to match.

### Smart Preservation of Manual REAPER Edits:
The companion script tracks what RTVS3 itself wrote to each clip so your own edits inside REAPER are respected on future trims, extensions, or splits:
- **Deleted or edited Take Markers**: If you delete all take markers from a clip in REAPER, RTVS3 remembers that choice for that clip so markers do **not** reappear when you lengthen or shorten it. If you manually add, rename, or remove individual take markers, your custom markers are preserved intact.
- **Custom Item Colors**: If you recolor a clip in REAPER, auto-sync leaves your custom color untouched.
- **Custom Take Names**: If you rename a clip in REAPER, auto-sync preserves your custom title (updating only the trailing `[start - end]` timecode suffix if you kept it).
- **Edited Item Notes**: If you manually edit a clip's Item Notes in REAPER, auto-sync will not overwrite your changes.

> **Updating Existing REAPER Installs:** After upgrading RTVS3, open **Settings > Preferences... > External Audio & Video Editors** and click **Install REAPER Companion Scripts...** once so REAPER uses the latest `.lua` companion scripts and updated action labels.

### Ways to Run Auto-Sync:
1. **Automatic on Paste (`rtvs_reaper_companion.lua`)**:
   - When **Auto-sync transcript and markers when trimming or splitting clips in REAPER** is enabled, pasting a clip automatically starts a lightweight background watcher in REAPER that refreshes trimmed or split clips within ~0.35 seconds—no separate script needed.
2. **Dedicated Background Toggle (`rtvs_reaper_auto_sync.lua`)**:
   - Run **`Script: rtvs_reaper_auto_sync.lua`** (or assign it to a toolbar button) to turn live syncing on or off anytime.
3. **One-Shot Manual Sync (`rtvs_reaper_sync.lua`)**:
   - Assign a shortcut (such as `F5` or `Alt+S`) to **`Script: rtvs_reaper_sync.lua`** to refresh all RTVS3 clips on demand.
4. **ReaImGui Dock (`rtvs_reaper_dock.lua`)**:
   - Automatically syncs clips every 0.5 seconds while the dock window is open, or click **Sync Trimmed Clips** in its header bar.

---

## 7. Using the Dockable ReaImGui Transcript Browser (`rtvs_reaper_dock.lua`)

If you have the free **ReaImGui** extension installed in REAPER (available via ReaPack):

1. In REAPER, press **`Alt+Shift+D`** (or run **`Script: RTVS3: Open Transcript Dock`**).
2. Dock the floating panel anywhere in your REAPER workspace (for example, beside the Mixer or below the Track Control Panel).
3. **Features of the Dock**:
   - **Real-Time Word-Level Highlighting & Follow Playhead**: As REAPER plays or scrubs, the active spoken segment highlights in sky blue with the exact current word highlighted in amber. Keep **Follow Playhead** checked to automatically scroll the active line into view during playback.
   - **Jump & Active Playback Seeking**: Click **Jump** next to any story or transcript segment to move REAPER's edit cursor straight to that moment (working on both full episodes and rearranged Story Builder cuts). If REAPER is already playing, playback immediately seeks to the new section.
   - **Spacebar Play/Pause**: Press **Space** anytime the Dock is focused (outside the search filter box) to play or pause REAPER.
   - **Real-Time Segment Browser & Search**: Filter stories and spoken lines via **Filter Stories & Transcript**, then click **Insert** to place any story or quote at the REAPER edit cursor.
   - **Paste Copied Clip at Edit Cursor**: One-click button to paste your latest `Ctrl+C` selection from RTVS3.
   - **Sync Trimmed Clips**: Manually refreshes Item Notes, Take Names, and Take Markers across all RTVS3 clips on the timeline (already runs automatically every 0.5 seconds while the Dock is open).
   - **Refresh Sidecar**: Immediately reloads RTVS3's latest transcript index and copied clip cue from disk.
   - **Render Processed Audio & Return to RTVS**: One-click button to render processed audio back into your RTVS3 project's `Media/` folder and notify RTVS3.

---

## 8. Disk Space Maintenance & Episode Archiving

Multi-round broadcast workflows can accumulate large uncompressed `.wav` files and REAPER sidecars. RTVS3 includes built-in, project-safe cleanup under **Tools > Media & Cache Maintenance > Reclaim Project WAV Space...**:

![Reclaim Project WAV Space and Episode Archive dialog](../images/reaper_wav_space_reclaimer.png)

- **Unreferenced & Superseded WAVs (Safe to Delete)**: Automatically detects stray intermediate `.wav` files as well as superseded `*_reaper_processed.wav` files when a newer lossless `.flac` render is already in place.
- **REAPER Sidecars & Backups (`.reapeaks`, `.rpp-bak`, `.rpp-undo`)**: Opt-in, previewed list of regenerable REAPER waveform peaks and session backups (REAPER rebuilds `.reapeaks` automatically if you reopen the session later).
- **Referenced Master WAVs (Convert to Lossless FLAC & Relink)**: Converts large referenced `.wav` masters to lossless stereo `.flac` (~50% smaller), verifies the FLAC output on disk, atomically relinks all referencing `.rtvs`, `.rtvs-story`, and REAPER `.rpp` files, and only then removes the original `.wav`.
- **Archive Finished Episode... (One-Click Post-Publish Cleanup)**: Runs all three steps in one confirmed pass—converting remaining WAV masters to lossless stereo FLAC, pruning unreferenced/superseded WAVs and REAPER sidecars, and preserving your `.rtvs`, `.rpp`, lossless `.flac`, and final `.mp3` files.
- **Revert to Original Audio Cleanup Prompt**: If you revert from a processed REAPER render back to your original recording (**Tools > Revert to Original Audio**, `Alt+Shift+O`), RTVS3 also offers an optional prompt to remove the unused `_reaper_processed` file (defaulting to **No** for safety).

---

## 9. Universal Audio Clipboard for Other DAWs (Audition, Premiere, Resolve)

If you edit in a DAW or video editor other than REAPER:

1. **Standard `Ctrl+C`**: Copies clean transcript text (plus the background REAPER cue) without attaching files, so pasting into browsers, Google Docs, or email always behaves normally.
2. **Copy Selection as Audio Clip (`Ctrl+Shift+C`)**:
   - Enable **Enable WAV audio clip rendering (Ctrl+Shift+C) for non-REAPER DAWs** under **Settings > Preferences... > External Audio & Video Editors**.
   - Press **Ctrl+Shift+C** (or right-click and choose **Copy as Audio Clip** / **Copy Segment as Audio Clip**) to render a temporary lossless 16-bit WAV slice of the selection (including any configured segment fades) directly onto your OS file clipboard.
3. Switch to **Adobe Audition**, **Adobe Premiere Pro**, **DaVinci Resolve**, or **Pro Tools** and press **Ctrl+V** on any audio track to drop the clip straight onto your timeline.

---

## 10. Troubleshooting & Common Questions

### Q: REAPER shows "No RTVS3 clip cue sidecar file found" when running the companion script.
- **Cause**: No text or segment has been copied yet in RTVS3, or REAPER clip cue output is disabled.
- **Fix**: Open RTVS3, highlight dialogue or select a segment, and press **Ctrl+C**. Under **Settings > Preferences... > External Audio & Video Editors**, verify that REAPER DAW clip cue emission is enabled.

### Q: How do I view Item Notes in REAPER?
- Right-click any media item in REAPER and select **Item notes**, or enable **Media item buttons: Notes** under REAPER's **Options > Preferences > Appearance > Media**.

### Q: Why does the dock say "ReaImGui extension is not installed" (or why don't I see an Extensions menu in REAPER)?
- REAPER only displays the top-level **Extensions** menu once a native extension (such as **ReaPack** or **ReaImGui**) is installed. To use the dockable browser (`rtvs_reaper_dock.lua`), install ReaPack, restart REAPER, go to **Extensions > ReaPack > Browse packages**, install `ReaImGui`, and restart REAPER.
- Note: Every other RTVS3 REAPER script — including **Render Processed Audio & Return to RTVS (`Alt+Shift+R`)**, **Paste Latest Clip (`Alt+Shift+V`)**, **Return Clip Edits Only to Story Builder (No Audio Render) (`Alt+Shift+B`)**, **Sync Dialogue Update (`Alt+Shift+U`)**, and **Live Playhead Sync (`Alt+Shift+L`)** — requires **no** extra extensions and works on stock REAPER out of the box.

### Q: Can I use both REAPER integration and the universal WAV clipboard?
- Yes. Use **Ctrl+C** for REAPER (and normal text copying) and **Ctrl+Shift+C** whenever you want a standalone WAV file clip for Audition, Premiere, Resolve, or File Explorer.
