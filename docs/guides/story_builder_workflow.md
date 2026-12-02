# Story Builder & Multi-Window Paper-Edit Guide

**Story Builder** lets you assemble multi-source radio stories, podcast segments, and broadcast scripts by copying spoken quotes from one or more transcribed recordings, writing narration bridges, trimming audio directly from text or the timeline, and exporting either a rough-cut audio mix, a multi-track DAW/NLE timeline, or a printable broadcast script.

---

## 1. Starting a Story Builder Project

You can open Story Builder in three ways from the **File** menu:

- **In the current window**: **File > New Project > Story Builder** (`Ctrl+Alt+A`).
- **In a second independent window**: **File > New Window > Story Builder** (`Ctrl+Shift+Alt+N`).
- **Side-by-Side layout (Recommended)**: **File > New Window > Story Builder (Side-by-Side)** (`Ctrl+Shift+Alt+S`). This snaps your current source transcript window to the left side of the screen and opens a fresh Story Builder window on the right side (the split ratio is configurable under **Settings > Preferences... > Story Builder**).

Story Builder projects save as standard `.rtvs` files (`"project_type": "assembly"`) using portable relative and absolute paths. If source audio files are ever moved to a new drive or folder, click **Relink Media...** in the top bar to reconnect them in one pass.

---

## 2. Copying Quotes & Smart Paste

1. In any Standard RTVS3 window, highlight a quote in the transcript (or select a segment) and press **Ctrl+C**.
   - RTVS3 copies both clean plain text and hidden timing/speaker metadata (`application/x-rtvs-clip+json`).
2. Switch to your Story Builder window and press **Ctrl+V** (or click **Paste Clip**).
   - **Audio quotes** paste as synchronized audio clips with speaker headers and cumulative story timestamps.
   - **Plain text** copied from outside RTVS3 (notes, wire copy, email) automatically pastes as an editable **Narration (Script — unrecorded)** block whose runtime is estimated from your configured WPM speaking rate.
3. Optional **Source Bin**: Click **Source Bin** in the top bar to attach `.rtvs` source projects and batch-import their marked segments with **Import Marked Segments**.

---

## 3. Single-Document Script Editing

The Story Builder script behaves like a continuous word processor:

- **Edit typos in-place**: Typing inside an audio clip fixes transcript spelling without breaking audio timing.
- **Delete words to trim audio**: Selecting and deleting words from the beginning, middle, or end of an audio clip automatically trims or splits the underlying audio.
- **Insert Narration between quotes**: Press **Enter** inside an audio clip to split it and start a new unrecorded Narration paragraph between the two halves.
- **Speaker labels & voice profiles**: Click inside any audio clip to edit its **Role** (`Interview`, `Nat Sound`, `Narration`), **Speaker** name, or click **Rename...** to rename that speaker across the entire story. Right-click any clip to assign a saved **Station Voice Profile** or add selected text to your **Glossary**.
- **Always-visible Script Search**: Type in the top **Search script...** box (or press **Ctrl+F**) to highlight matches and jump the timeline playhead automatically; press **Enter** to move focus out of the search box onto the timeline (so **Space** immediately plays/pauses), step matches with **Ctrl+G** / **Ctrl+Shift+G** (or `▲` / `▼`), and press **Esc** to clear the search and return focus to the timeline.
- **Full Undo / Redo**: Press **Ctrl+Z** / **Ctrl+Y** (`Ctrl+Shift+Z`) to undo or redo any text edit, trim, split, cut, or clip deletion.

---

## 4. Interactive Audio Timeline & NLE Controls

The top waveform timeline stitches all playable audio clips into a live preview (with cached per-clip decoding for fast edits) and marks unrecorded Narration blocks with dashed green indicators:

- **Play / Pause**: Press **Ctrl+Space** from anywhere in Story Builder, or click the timeline and press **Space** (if a range is highlighted, **Space** auditions just that range).
- **Zoom & Pan**: Use **Ctrl + Mouse Wheel** (or `+` / `-` when focused) to zoom down to word-level resolution (~160 peaks/sec mipmap waveform). Drag the overview bar or middle-mouse pan to scroll.
- **Split at Playhead (`S`)**: Click where you want to cut and press **S** (or click **Split** / right-click → **Split at Playhead**).
- **Select & Delete Clip**: Click a clip on the timeline to select it and press **Delete** (or click **Delete Clip** / right-click → **Delete Clip**).
- **NLE Clip-Edge Dragging**: Hover near the left or right boundary of a clip until the horizontal resize cursor appears, then drag inward to trim (red preview) or outward to recover surrounding audio from the original source file (green ghost waveform + live recovered-text tooltip). When linked to a source `.rtvs` project, newly revealed words are automatically added back into your script.
- **Drag-Highlight Range Cut**: Drag across silence or an unwanted pause on the waveform and click **Cut Selection** (or press **Shift+Delete**). By default, plain `Delete` does not cut drag highlights so you cannot accidentally delete audio; you can customize this behavior in Preferences.
- **Fine Trimming (`Trim Audio...`)**: Double-click any clip on the timeline (or click **Trim Audio...**) to open the dedicated mini-waveform trimmer with live text preview.

---

## 5. Customizing Story Builder Preferences

Open **Settings > Preferences... > Story Builder** (or right-click the Story Builder timeline → **Story Builder Preferences...**) to configure:

- **Timeline Editing & Deletion Safety**: Toggle Split & Clip Delete, choose Drag-Highlight Cut mode (*Safer: Cut Selection / Shift+Delete only*, *Immediate: Delete key*, or *Disabled*), toggle direct clip-edge drag trimming, and optionally require confirmation before deleting a clip.
- **Audio Preview & Clip Seams**: Adjust seam micro-fade duration (`0–100 ms`, default `15 ms`), toggle automatic transcript text recovery on clip extension, and choose waveform resolution (`160 peaks/sec` High or `80 peaks/sec` Standard).
- **Script, Timing & Window Defaults**: Set default Narration speaking rate (`80–260 WPM`, default `150 WPM`), default **Show Source Times** state, and the **Side-by-Side** window split ratio (`50/50`, `60/40`, or `40/60`).

---

## 6. Exporting Your Assembled Story

Press **Ctrl+E** (or click **Export...**) to open the Story Builder Export dialog:

- **Rough-Cut Stitched Audio (`.wav` / `.mp3`)**: Exports the assembled story as a single audio file with optional EBU R128 loudness normalization.
- **Multi-Track DAW / NLE Timelines**: Exports non-destructive **REAPER (`.rpp`)** (grouped cleanly per speaker with full audio/video source mapping), **CMX 3600 (`.edl`)**, or **FCPXML 1.9 (`.fcpxml`)** pointing directly to your original master recordings.
- **Printable Broadcast Script (`.docx` / `.pdf`)**: Exports a clean script with speaker headers, cumulative timecodes, and Narration blocks formatted for studio reading.
