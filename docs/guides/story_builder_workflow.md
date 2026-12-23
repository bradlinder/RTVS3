# Story Builder & Multi-Window Paper-Edit Guide

**Story Builder** lets you assemble multi-source radio stories, podcast segments, and broadcast scripts—either by copying spoken quotes from one or more transcribed recordings or by sending an entire episode transcript directly into a Descript-style paper-edit workspace—with instant streaming playback, text-driven audio trimming, broadcast audio polish, producer comments, and multi-format DAW/script exports.

![Story Builder Workspace](../images/story_builder_workspace.png)

---

## 1. Starting a Story Builder Project

You can launch Story Builder in four ways:

- **Edit a full transcript in one click (Recommended for single-file cleanup)**: **Tools > Edit Full Transcript in Story Builder** (`Ctrl+Alt+E`). Sends the active Standard View transcript into a new independent Story Builder window pre-split by speaker turns—automatically inserting **Story / Section Divider** headings at every existing Standard View Story boundary and carrying over source links and ID3 tags—without closing your original window. *(Configurable in **Settings > Preferences... > Story Builder** to switch the current window in place instead.)*
- **Side-by-Side layout (Recommended for multi-source stories)**: **File > New Window > Story Builder (Side-by-Side)** (`Ctrl+Shift+Alt+S`). Snaps your current source transcript window to the left and opens a fresh Story Builder window on the right.
- **In a second independent window**: **File > New Window > Story Builder** (`Ctrl+Shift+Alt+N`).
- **In the current window**: **File > New Project > Story Builder** (`Ctrl+Alt+A`).

Story Builder projects save as standard `.rtvs` files (`"project_type": "assembly"`) using portable relative and absolute paths. If source audio files are ever moved, click **Relink Media...** in the top bar to reconnect them in one pass.

---

## 2. Copying Quotes, Smart Paste & Source Bin

1. In any Standard RTVS3 window, highlight a quote in the transcript (spanning one or multiple speakers) and press **Ctrl+C**.
   - RTVS3 copies both clean plain text and hidden timing/speaker metadata (`application/x-rtvs-clip+json`). Multi-speaker selections automatically split into separate clips per speaker turn.
2. Switch to your Story Builder window and press **Ctrl+V** (or click **Paste Clip**).
   - **Audio quotes** paste as synchronized audio clips with `[timestamp] Speaker` headers and cumulative story timestamps.
   - **Plain text** copied from outside RTVS3 (notes, wire copy, email) automatically pastes as an editable **Narration (Unrecorded)** block styled with a green-tinted card, left accent bar, and live estimated duration + word count (e.g., `~14s (35 words @ 150 WPM)`), which also carry over when copying to Google Docs/Word or exporting to `.docx`.
3. Optional **Source Bin**: Click **Source Bin** in the top bar to attach `.rtvs` source projects and batch-import either their marked segments (**Import Marked Segments**) or an entire source transcript (**Import Full Transcript**).

---

## 3. Single-Document Script Editing, Formatting & Producer Notes

The Story Builder script behaves like a continuous broadcast word processor—long same-speaker turns automatically break into readable paragraphs using Standard Window's sentence-boundary rules without slicing the underlying audio timeline:

![Story Builder Formatting, Soft-Cuts & Producer Comments](../images/story_builder_formatting_and_comments.png)

- **Correcting words vs. paragraph breaks vs. splitting audio**:
  - Highlight any word or phrase and press **`Alt+W`** (or right-click **Correct Word(s)...**) to fix transcript spelling or phrasing without splitting the clip or disturbing audio timing.
  - Press **`Enter`** (or **`Shift+Enter`**) to insert a **Manual Paragraph Break** without splitting the underlying audio clip.
  - Press **`Ctrl+Enter`** when you want to explicitly **Split Audio Clip / Insert Narration Break** so you can type a written narration bridge between two audio clips.
- **Inline word edits, Cut (`Ctrl+X`) & non-destructive Soft-Cuts**:
  - Selecting and deleting words trims the audio **inline without creating unwanted line breaks**.
  - Press **`Ctrl+X`** (or right-click **Cut / Cut Clip**) to copy both formatted text (for Word or Google Docs) and clip audio metadata while soft-cutting the audio clip or removing narration/silence in a single undo step.
  - Deleted words and timeline clips are stored as non-destructive **Strikethrough Soft-Cuts** (zero runtime, excluded from playback and exports). Toggle **View > Show Deleted Cuts (Strikethrough)** (`Ctrl+Alt+D`, or **Display > Show Deleted Cuts**) to reveal dimmed strikethrough text, then right-click any individual cut to **Restore Cut** (with automatic split healing) or **Permanently Remove Cut** without undoing later edits.
- **Reordering clips (keyboard & timeline drag-to-reorder)**:
  - Press **`Alt+Up`** / **`Alt+Down`** (or right-click **Move Clip Earlier / Later**) to shift the active clip earlier or later in the story sequence.
  - On the timeline, **drag a clip's top label header** (or hold **`Alt` and drag anywhere on the clip**) to reorder it directly; a blue vertical insertion indicator shows the exact drop point (press **`Esc`** to cancel).
- **Rich copy/paste & multi-source indicators**:
  - Copying from Story Builder (`Ctrl+C` / `Ctrl+X`) emits clean light-mode formatting for Word and Google Docs alongside clip audio metadata. Configure whether deleted cuts or source/story timestamps are included under **Settings > Preferences... > Story Builder**.
  - Toggle **Display > Show Source File Names** to display source filenames in clip headers (enabled automatically on multi-source stories under the default *Auto* setting).
- **Inline Long-Pause Indicators & Silence Pacing**:
  - Inter-word pauses longer than your configured threshold (default `1.0s`) appear as subtle clickable badges (e.g. `[1.8s]`). **Left-click** any badge to trim that pause down to a natural target breath (`0.35s` default), or run **Shorten All Long Pauses...** (`Ctrl+Alt+P` / **Display** menu) to tighten every long pause in one undoable pass.
  - Toggle badges with `Ctrl+Shift+P` or **Display > Show Long-Pause Indicators**. You can also insert exact silence blocks (`[0.5s silence]`) or replace deleted words with exact-duration silence via right-click **Silence & Pauses**.
- **Anchor Emphasis Formatting & Highlighting**:
  - Use the script bar **`B`**, **`I`**, **`U`**, and **`Highlight`** (`Yellow`, `Green`, `Blue / Cyan`, `Pink`) buttons—or shortcuts **`Ctrl+B`**, **`Ctrl+I`**, **`Ctrl+U`**, **`Ctrl+Shift+H`**—to mark anchor emphasis in Narration and quote blocks. All formatting persists in `.rtvs` and carries cleanly into `.docx` and `.pdf` script exports.
- **Story / Section Dividers**:
  - Click **Add Section...** in the Story Builder toolbar (or right-click **Insert Story / Section Divider...** in the script) to insert bold section headings that organize a long assembly into distinct stories or segments.
  - Each divider appears directly on the waveform timeline as a vertical dashed cyan marker line with a clickable top pill badge—and automatically carries forward into **REAPER Regions**, **MP3 Chapters**, and **Standard View Stories** when flattening or returning from REAPER (and stays intact across `Alt+Shift+B` clip-edit pulls).
- **Editorial Comments & Producer Notes**:
  - Highlight any phrase in a quote or Narration block and press **`Ctrl+M`** (or right-click **Add Comment / Producer Note...**) to attach a range-anchored producer note.
  - Toggle the docked **Comments Sidebar** with **`Ctrl+Alt+C`** (**View > Comments Sidebar Panel** or **Display > Comments Sidebar**). Clicking a comment card jumps the script cursor and timeline playhead directly to that quote.
- **Offline Spellcheck, Find & Replace, Follow Playhead & Font Scale**:
  - Misspelled words in both the script and title field receive wavy underlines (speaker names and station Glossary terms are automatically allowlisted); right-click for bold timing-preserving suggestions, **Add to Glossary**, or **Ignore (This Session)**.
  - Use the inline **Search script...** box for quick jumps (`▲` / `▼`, `Ctrl+G` / `Ctrl+Shift+G`), or press **`Ctrl+F`** / **`Ctrl+H`** to open the shared **Find & Replace** dialog (supporting Match Case, Whole Word, Include Speakers, Preserve Case, and atomic `Ctrl+Z` undo).
  - Toggle **Follow Playhead** (`Ctrl+F12` / **Display** menu) to auto-scroll during playback, and adjust script readability via the **`Font:`** dropdown (`80%`–`200%`) or **`Ctrl++`** / **`Ctrl+-`** / **`Ctrl+0`**.

---

## 4. Instant Streaming Playback, Timeline NLE Controls & Audio Polish

Story Builder uses an **on-demand streaming PCM playback engine** (with automatic stitched-WAV fallback) so you can hit play immediately—even on 30–60+ minute multi-source assemblies—without waiting for a full render:

- **Play / Pause & Loop**: Press **`Ctrl+Space`** anywhere in Story Builder, or click the timeline and press **`Space`** (if a range is highlighted, `Space` plays just that range). Press **`Ctrl+L`** to toggle **Loop Playback**.
- **Play Around Edit (`Shift+Space`)**: Click **Audition Edit** or press **`Shift+Space`** to automatically play ~1.75 s before through ~1.75 s after your latest cut, trim, split, or playhead position.
- **DAW Timeline Navigation & Zoom**: Jump between clip boundaries with **`Alt+Left`** / **`Alt+Right`** (**Previous / Next Edit Point**), jump to the start or end of the story with **`Ctrl+Home`** / **`Ctrl+End`** (or **`Home`** / **`End`** on the timeline), and fit the entire story in view with **`Ctrl+Shift+0`** (or **`0`** on the timeline).
- **Split (`S`), Ripple Delete (`Delete`), Replace with Silence (`Shift+Delete`) & Mute Clip (`Alt+M`)**:
  - Press **`S`** to split at the playhead.
  - Press **`Delete`** to ripple soft-cut a selected clip or range (the playhead snaps to the splice seam so `Shift+Space` auditions right across the cut).
  - Press **`Shift+Delete`** (or **`Ctrl+Shift+Delete`** globally) to replace the selected span with matching-duration silence instead of rippling.
  - Press **`Alt+M`** (or **`M`** on the timeline, or right-click **Mute Clip**) to non-destructively silence a clip in preview and export while keeping its timeline slot (`[Muted]`).
- **Live Text-to-Waveform Selection Mirroring & Bidirectional Click Navigation**: Highlighting words in the script automatically shades the matching range on the waveform timeline, and dragging a selection on the waveform highlights the corresponding words in the script. Clicking a **Story / Section Divider pill badge**, a **clip**, or any **waveform point** on the timeline immediately jumps and vertically centers the matching section or word in the Script Editor—and clicking a **Story / Section Divider heading** in the script seeks the timeline playhead to that section's start.
- **NLE Clip-Edge Dragging & Direct Reordering**: Drag any clip edge inward to trim or outward to recover surrounding audio (with green ghost waveform and automatic transcript recovery). Drag a clip's top label strip—or hold **`Alt`** and drag anywhere on the clip—to move it to a new slot on the timeline.
- **Word Count & Timing (`Ctrl+Shift+M`)**: Open **Tools > Word Count & Timing...** (or click the live status-bar word count readout toggled via **View > Show Word Count**) to inspect spoken audio words, written narration words, estimated read time, and exact selection duration.
- **Customizable Shortcuts**: Every Story Builder editing, navigation, and playback action can be customized in **Settings > Customize Keyboard Shortcuts...** (**`F8`**).
- **Audio Polish — Room Tone Fill & Target LUFS Leveling**:
  - Click **Audio Polish** on the transport bar (or right-click an audio clip on the timeline):
  - **Capture Room Tone Sample** (`Ctrl+Alt+R`): Captures a 0.2–10 s quiet room-tone sample from your timeline selection (or 2 s at the playhead) and seamlessly loops it with crossfaded seams to fill inserted silence pauses instead of digital-zero (`-∞ dBFS`) dropouts.
  - **Preview Target LUFS Leveling** (`Ctrl+Alt+L`): Measures integrated EBU R128 loudness across all source files in the background and matches clip levels live to your chosen target (**-24 LUFS Broadcast EBU R128**, **-16 LUFS Podcast / Web**, **-14 LUFS Streaming**, or **Custom...**).

---

## 5. Customizing Story Builder Preferences

Open **Settings > Preferences... > Story Builder** to configure:

- **Timeline Editing & Safety**: Split/Delete enablement, Drag-Highlight Cut mode (*Safer*, *Immediate*, or *Disabled*), clip-edge dragging, delete confirmation, **Move playhead only when clicking the top time ruler**, default silence duration, replace-with-silence default, and marker visibility (**Silence Markers**, **Deleted Cuts**, **Long-Pause Indicators** with custom threshold & trim target).
- **Audio Preview & Polish**: **Apply automatic short crossfades at cuts** (enabled by default at `15 ms` using smooth equal-power curves to prevent clicks at edit seams), seam crossfade duration (`0–100 ms`), **Default target loudness (LUFS)** (`-30.0` to `-8.0 LUFS`), automatic text recovery on clip extension, and waveform resolution (`160` or `80` peaks/sec).
- **Clipboard, Source Indicators & Script Defaults**: Copied deleted-cut handling (*Omit*, *Strikethrough*, or *Plain text*), copied timestamp basis (*Follow View*, *Story*, *Source*, or *Both*), **Source file indicators** (*Auto*, *Always*, or *Never*), **Narration reading pace (WPM)** (`60–300`, default `150`), **Show Source Times**, **Follow Playhead**, **Open 'Edit Full Transcript in Story Builder' in a new window**, and **Side-by-Side** split ratio.

---

## 6. Exporting Your Assembled Story

Press **`Ctrl+E`** (or click **Export...**) to open the Story Builder Export dialog:

- **Audio Mixdown (`.wav` / `.mp3`)**: Renders the assembled story with active **Room Tone Fill**, multi-source per-clip loudness matching, optional EBU R128 `loudnorm` mastering at your target LUFS, per-export **MP3 Quality** CBR preset picker (defaulting to **Preferences > Audio Settings**), **ID3v2 Tags & Show Presets** (**Edit ID3 Tags...**), and optional **Embedded MP3 Chapter Markers (`CHAP`/`CTOC`)** built from your Story / Section Dividers (or playable clips).
- **Multi-Track DAW / NLE Timelines**: Exports non-destructive **REAPER (`.rpp`)** (grouped per speaker or single track, with speaker colors, take markers, item notes, `[RTVS_CLIP_ID:...]` tags, and a pre-configured lossless **24-bit FLAC** render target), **CMX 3600 (`.edl`)**, or **FCPXML 1.9 (`.fcpxml`)** referencing your original master recordings.
- **Direct DAW / NLE Handoff & REAPER Processed Audio Round-Trip**: Click **Send to REAPER** (`Ctrl+Shift+R`) in the Story Builder header (or open the **`DAW / NLE`** dropdown for **Send to REAPER with Options...**, **Advanced REAPER Sync** — **Push Dialogue Update to REAPER**, **Return Clip Edits Only to Story Builder (No Audio Render)** (`Alt+Shift+B`, undoable with `Ctrl+Z`), and **Live Playhead Sync** — plus direct **Export FCPXML (DaVinci Resolve / Final Cut)...** and **Export EDL (Premiere / Audition / Pro Tools)...**). After mixing or applying EQ/compression/fades in REAPER, press **`Alt+Shift+R`** (**Render Processed Audio & Return to RTVS**); RTVS3 automatically raises to the foreground and opens **Returned from REAPER**, defaulting to **Open Master in Standard View (Ready to Publish)** with all words, timestamps, speaker labels, REAPER Regions, and named Point Markers aligned and zero re-transcription. See the full **[REAPER & DAW Live Bridge Guide](reaper_and_daw_integration.md)** for step-by-step instructions. If you do not use REAPER, uncheck **Show REAPER integration in menus and toolbars** under **Settings > Preferences... > External Audio & Video Editors**.
- **Snap-Friendly Side-by-Side Layout**: Toolbars wrap cleanly on narrow windows (`680×720` / 150% DPI), and the Source Bin automatically collapses below `900 px` width so the script canvas stays readable during side-by-side paper editing.
- **Printable Broadcast Script (`.docx` / `.pdf`)**: Exports a studio-ready script preserving **Bold**, *Italic*, Underline, and color **Highlight** formatting, with **Producer Notes** exported as **native Word comments** in `.docx` and styled amber callout boxes in `.pdf`.
