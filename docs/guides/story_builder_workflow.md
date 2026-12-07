# Story Builder & Multi-Window Paper-Edit Guide

**Story Builder** lets you assemble multi-source radio stories, podcast segments, and broadcast scripts—either by copying spoken quotes from one or more transcribed recordings or by sending an entire episode transcript directly into a Descript-style paper-edit workspace—with instant streaming playback, text-driven audio trimming, broadcast audio polish, producer comments, and multi-format DAW/script exports.

![Story Builder Workspace](../images/story_builder_workspace.png)

---

## 1. Starting a Story Builder Project

You can launch Story Builder in four ways:

- **Edit a full transcript in one click (Recommended for single-file cleanup)**: **Tools > Edit Full Transcript in Story Builder** (`Ctrl+Alt+E`). Sends the active Standard View transcript into a new independent Story Builder window pre-split by speaker turns (carrying over source links and ID3 tags) without closing your original window. *(Configurable in **Settings > Preferences... > Story Builder** to switch the current window in place instead.)*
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
   - **Plain text** copied from outside RTVS3 (notes, wire copy, email) automatically pastes as an editable **Narration (Script — unrecorded)** block whose runtime is estimated from your configured WPM speaking rate.
3. Optional **Source Bin**: Click **Source Bin** in the top bar to attach `.rtvs` source projects and batch-import either their marked segments (**Import Marked Segments**) or an entire source transcript (**Import Full Transcript**).

---

## 3. Single-Document Script Editing, Formatting & Producer Notes

The Story Builder script behaves like a continuous broadcast word processor—long same-speaker turns automatically break into readable paragraphs using Standard Window's sentence-boundary rules without slicing the underlying audio timeline:

![Story Builder Formatting, Soft-Cuts & Producer Comments](../images/story_builder_formatting_and_comments.png)

- **Inline word edits & non-destructive Soft-Cuts**:
  - Typing inside an audio clip fixes transcript typos without breaking audio timing.
  - Selecting and deleting words trims the audio **inline without creating unwanted line breaks** (press **Enter** explicitly when you want a new paragraph or Narration bridge).
  - Deleted words and timeline clips are stored as non-destructive **Strikethrough Soft-Cuts** (zero runtime, excluded from playback, copy/paste, and exports). Toggle **View > Show Deleted Cuts (Strikethrough)** (`Ctrl+Alt+D`, or **Display > Show Deleted Cuts**) to reveal dimmed strikethrough text, then right-click any individual cut to **Restore Cut** (with automatic split healing) or **Permanently Remove Cut** without undoing later edits.
- **Inline Long-Pause Indicators & Silence Pacing**:
  - Inter-word pauses longer than your configured threshold (default `1.0s`) appear as subtle clickable badges (e.g. `[1.8s]`). **Left-click** any badge to trim that pause down to a natural target breath (`0.35s` default), or run **Shorten All Long Pauses...** (`Ctrl+Alt+P` / **Display** menu) to tighten every long pause in one undoable pass.
  - Toggle badges with `Ctrl+Shift+P` or **Display > Show Long-Pause Indicators**. You can also insert exact silence blocks (`[0.5s silence]`) or replace deleted words with exact-duration silence via right-click **Silence & Pauses**.
- **Anchor Emphasis Formatting & Highlighting**:
  - Use the script bar **`B`**, **`I`**, **`U`**, and **`Highlight`** (`Yellow`, `Green`, `Blue / Cyan`, `Pink`) buttons—or shortcuts **`Ctrl+B`**, **`Ctrl+I`**, **`Ctrl+U`**, **`Ctrl+Shift+H`**—to mark anchor emphasis in Narration and quote blocks. All formatting persists in `.rtvs` and carries cleanly into `.docx` and `.pdf` script exports.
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

- **Play / Pause**: Press **`Ctrl+Space`** anywhere in Story Builder, or click the timeline and press **`Space`** (if a range is highlighted, `Space` plays just that range).
- **Play Around Edit (`Shift+Space`)**: Click **Audition Edit** or press **`Shift+Space`** to automatically play ~1.75 s before through ~1.75 s after your latest cut, trim, split, or playhead position.
- **Split (`S`) & Ripple-Snap Delete (`Delete`)**: Press **`S`** to split at the playhead; select a clip and press **`Delete`** to soft-cut it (the playhead automatically ripple-snaps to the splice seam so `Shift+Space` auditions right across the cut).
- **NLE Clip-Edge Dragging & Range Cuts**: Drag any clip edge inward to trim or outward to recover surrounding audio (with green ghost waveform and automatic transcript recovery). Drag-highlight across silence and press **`Shift+Delete`** (or click **Cut Selection**) to remove the span.
- **Audio Polish — Room Tone Fill & Target LUFS Leveling**:
  - Click **Audio Polish** on the transport bar (or right-click an audio clip on the timeline):
  - **Capture Room Tone Sample** (`Ctrl+Alt+R`): Captures a 0.2–10 s quiet room-tone sample from your timeline selection (or 2 s at the playhead) and seamlessly loops it with crossfaded seams to fill inserted silence pauses instead of digital-zero (`-∞ dBFS`) dropouts.
  - **Preview Target LUFS Leveling** (`Ctrl+Alt+L`): Measures integrated EBU R128 loudness across all source files in the background and matches clip levels live to your chosen target (**-24 LUFS Broadcast EBU R128**, **-16 LUFS Podcast / Web**, **-14 LUFS Streaming**, or **Custom...**).

---

## 5. Customizing Story Builder Preferences

Open **Settings > Preferences... > Story Builder** to configure:

- **Timeline Editing & Safety**: Split/Delete enablement, Drag-Highlight Cut mode (*Safer*, *Immediate*, or *Disabled*), clip-edge dragging, delete confirmation, **Move playhead only when clicking the top time ruler**, default silence duration, replace-with-silence default, and marker visibility (**Silence Markers**, **Deleted Cuts**, **Long-Pause Indicators** with custom threshold & trim target).
- **Audio Preview & Polish**: Seam micro-fade duration (`0–100 ms`), **Default target loudness (LUFS)** (`-30.0` to `-8.0 LUFS`), automatic text recovery on clip extension, and waveform resolution (`160` or `80` peaks/sec).
- **Script & Window Defaults**: Default Narration WPM (`80–260`), **Show Source Times**, **Follow Playhead**, **Open 'Edit Full Transcript in Story Builder' in a new window**, and **Side-by-Side** split ratio.

---

## 6. Exporting Your Assembled Story

Press **`Ctrl+E`** (or click **Export...**) to open the Story Builder Export dialog:

- **Rough-Cut Stitched Audio (`.wav` / `.mp3`)**: Renders the assembled story with active **Room Tone Fill**, multi-source per-clip loudness matching, optional EBU R128 `loudnorm` mastering at your target LUFS, **ID3v2 Tags & Show Presets** (**Edit ID3 Tags...**), and optional **Embedded MP3 Chapter Markers (`CHAP`/`CTOC`)** aligned to playable clips.
- **Multi-Track DAW / NLE Timelines**: Exports non-destructive **REAPER (`.rpp`)** (grouped per speaker or single track, with speaker colors, take markers, item notes, and `[RTVS_CLIP_ID:...]` tags), **CMX 3600 (`.edl`)**, or **FCPXML 1.9 (`.fcpxml`)** referencing your original master recordings.
- **Direct REAPER Handoff & Round-Trip Sync**: Click **Send to REAPER** (`Ctrl+Shift+R`) in the Story Builder header to configure track layout, speaker colors, take markers, item notes, and `.rpp` save location—or use the **REAPER Sync** menu to **Push Dialogue Update to REAPER**, **Pull Editorial Cut from REAPER** (undoable with `Ctrl+Z`, with divergence warnings for glued/stretched/pitch-shifted items), or enable **Live Playhead Sync (REAPER Companion)**.
- **Snap-Friendly Side-by-Side Layout**: Toolbars wrap cleanly on narrow windows (`680×720` / 150% DPI), and the Source Bin automatically collapses below `900 px` width so the script canvas stays readable during side-by-side paper editing.
- **Printable Broadcast Script (`.docx` / `.pdf`)**: Exports a studio-ready script preserving **Bold**, *Italic*, Underline, and color **Highlight** formatting, with **Producer Notes** exported as **native Word comments** in `.docx` and styled amber callout boxes in `.pdf`.
