# Getting Started & Essential Workflow

This guide covers the core workflow of Radio & TV Segmenter: loading media, generating transcripts, detecting segments, editing speaker labels, and navigating the interactive timeline.

---

## 1. Opening Audio & Video Media

You can load media into RTVS3 in several ways:
- **Drag-and-Drop**: Drag any supported audio or video file directly onto the timeline canvas or into the transcript area.
- **File Menu**: Go to **File > Open > Media File...** (or press **Ctrl+O**).
- **Import Existing Document**: Go to **File > Open > Document...** (**Ctrl+Alt+O**) to bring `.txt`, `.docx`, `.pdf`, `.html`, or `.md` transcripts into the workspace for editing or segmenting.
- **Open Remote Episode (YouTube or WordPress)**: Go to **File > Open** to import already-published back-catalog episodes:
  - **From YouTube Video...** (**Ctrl+Alt+Y**): Paste any YouTube URL to auto-install/use `yt-dlp`, download at selectable quality (defaulting to 1080p MP4 for crisp screenshots), optionally pre-seed YouTube chapters as stories, and auto-bind the YouTube URL for WordPress full-episode and per-story embeds.
  - **From Existing WordPress Post...**: Paste an older WordPress episode URL to fetch its original publication date, title, and show-notes excerpt and download its MP3 into the Managed Remote Media Cache (or pair with a local audio file).
  - **Re-download Archived Source Media...**: If a previously cached remote download was cleared to free disk space, reopening its `.rtvs` project keeps all transcripts, stories, and metadata editable and offers 1-click re-download.
- **Recent Projects**: Go to **File > Recent Projects** to quickly reopen past `.rtvs` project files.

### Supported File Formats:
- **Audio**: MP3, WAV, FLAC, M4A, AAC, OGG, OPUS, AIFF, WMA.
- **Video**: MP4, MOV, MKV, WEBM, AVI, WMV, MPEG, TS, M4V.

When media is loaded:
- RTVS3 automatically generates a visual waveform on the timeline.
- For video files, a thumbnail filmstrip is generated along the timeline. Configure **Thumbnail Placement** (*Below* or *Above* waveform) and **Thumbnail Density** (**Standard (2 per min)**, **Detailed (4 per min)**, **High (8 per min)**, or **Extra High (16 per min)**) in **Settings > Preferences... > Playback & Timeline**, or right-click anywhere on the timeline (even over existing segments) to run **Regenerate Waveform** (**Ctrl+Shift+W**) or **Regenerate Video Thumbnails** (**Ctrl+Shift+T**).
- Press **Ctrl+Shift+V** (**View > Timeline > Video Preview Window**) to open a floating video player that synchronizes with timeline scrubbing.
- **Broadcast Loudness Normalization**: Press **Ctrl+Alt+N** (**Tools > Normalize Audio Loudness...**) to inspect EBU R128 / ITU BS.1770 metrics (Integrated LUFS, LRA, True Peak) with non-destructive boost preview, or configure automatic normalization in **Settings > Preferences... > Audio Settings**.

---

## 2. Playback & Timeline Navigation

- **Play / Pause**: Press **Spacebar**.
- **Scrubbing**: Click and drag anywhere along the timeline ruler or waveform.
- **Zooming**: Use **Ctrl + Mouse Wheel** over the timeline, or press the **+** and **-** zoom buttons. You can zoom from full-episode overview down to a fraction of a second (300x zoom) for precise edits.
- **Playback Speed**: Adjust the speed dropdown between **0.5x** and **3.0x** to listen at your preferred pace.
- **Volume & Fades**: Use the master volume slider. Configure per-segment **Audio Fades** (**Ctrl+Shift+F**), or set default fade durations, real-time preview, and the 2×2 **Default Fade Curve** selector (*Linear*, *S-Curve*, *Logarithmic*, *Exponential*) in **Settings > Preferences... > Playback & Timeline**.

---

## 3. Transcription & Speaker Diarization

RTVS3 uses state-of-the-art AI speech models running locally on your computer to convert spoken audio into aligned text.

1. Click **Transcribe Audio...** (**Ctrl+T**) or **Detect Speakers...** (**Ctrl+D**), or launch the full pipeline via **Tools > Multi-Stage Processing...** (**Ctrl+R**).
2. Choose your speech engine and language (English, Spanish, or Auto-Detect): **Parakeet ONNX** (the fast local English default, with automatic Whisper fallback for non-English speech) or **faster-whisper** models (Tiny, Base, Small, Medium, Large).
3. Tune **Minimum Segment Length** and diarization defaults under **Settings > Preferences... > Detection**.
4. The processing panel shows live progress through each stage:
   - **VAD (Voice Activity Detection)**: Isolates spoken speech from background silence or noise.
   - **Transcription**: Generates word-level aligned text with accurate timestamps, optionally seeded with your **Glossary & Custom Vocabulary...** (**Ctrl+Alt+V**).
   - **Diarization**: Distinguishes between speakers (*Speaker 1*, *Speaker 2*, etc.) and can auto-tag recurring hosts using saved **Station Voice Profiles**. Matching runs at the speaker-cluster level so short trailing phrases inside an unbroken turn stay cleanly attributed to the same speaker.

---

## 4. Editing Transcripts, Speakers & Editorial Comments

The center panel features an interactive transcript editor:
- **Karaoke Word Tracking**: Words light up in yellow as audio plays so you can follow along.
- **Click to Seek**: Click any timestamp `[00:00]` or word to instantly jump playback to that second.
- **Assign & Clean Up Speaker Names**: Double-click any speaker header to rename it across the project (check **Save to Station Voices** when assigning recurring hosts), or open **Tools > Voice Profile Tools**:
  - **Manage Speakers & Detection Clusters...**: Audit speaker durations, rename/merge duplicate clusters, toggle per-speaker **Station Voice** profiles, and run **Fix Speaker Names...** (with *Preserve Case*, whitespace **Trim**, **Add to Glossary**, and grouped Undo).
  - **Manage Voice Profiles...**, **Teach / Match Voice Across Project...**, and **Refine Rapid Dialog Turns (A/B Classifier)...**: Save, rename, or match persistent host voices across broadcasts.
- **Find & Replace**: Press **Ctrl+F** to search and replace words. Check **Include Speakers** (or launch **Fix Speaker Names...**) to clean up speaker labels too.
- **Edit Mode & Rich Formatting**: Press **F2** (**View > Transcript > Edit Transcript Mode**) to edit spoken text directly; press **Ctrl+M** to attach **Editorial Comments** (**View > Comments Sidebar Panel** / `Ctrl+Alt+C`, highlights in **View > Transcript > Show Comment Highlights** / `Ctrl+Alt+H`).
- **Offline Spellcheck & Glossary**: Segment titles and WordPress metadata fields highlight unrecognized words automatically. Right-click any underlined word for spelling suggestions, **Add '<word>' to Glossary**, or **Ignore (This Session)** (Glossary terms and confirmed speaker names are allowlisted automatically).

---

## 5. Segment Creation & Editing

RTVS3 organizes broadcasts into distinct, individual segments that can be exported separately or together.

### Automatic Segment Detection:
Press **Ctrl+Shift+A** (**Tools > Detect Segments...**). A lightweight confirmation dialog displays your active detection thresholds so you can run immediately, or click **Adjust Settings...** to override **Silence Gap Threshold**, **Minimum Segment Length**, **Detection Basis** (*Voice / Speech* vs. *Music / Track Breaks*), and **Lead-In Padding** for that single run without altering Preferences (or check **Save these values as my new defaults** to persist them).

### Manual Segment Creation:
1. Press `[` to mark a segment start and `]` to mark a segment end at the current playhead position.
2. Or highlight text in the transcript or **right-click and drag** across the timeline waveform (both show the selection's duration and start/end times in the status bar and when hovering over the selection on the timeline), then choose **Add Segment from Selection**.
3. A new segment appears in the right-hand **Segments** panel.

### Adjusting Segment Boundaries & Fades:
- **Move Boundaries**: Click and drag the left or right edge handle of any segment box on the timeline.
- **Audio Fades**: Drag the fade handle at the top corners of a segment to set fade-in and fade-out durations (e.g., 1.5 seconds) with *Linear*, *S-Curve*, *Logarithmic*, or *Exponential* shapes.
- **Segment Metadata & ID3 Tags**: Select a segment to edit its title, summary, author, and categories, or press **Ctrl+Shift+I** (**Tools > ID3 Tag Editor...**) to embed broadcast MP3 metadata and artwork.

---

## 6. Unified Export, Batch Processing & Maintenance

- **Unified Export Center & Show Profiles**: Press **Ctrl+E** (**File > Export & Publish...**) to export split audio cuts, Word/PDF cue sheets, WordPress draft posts, or DAW timelines. Choose **Export Scope > Custom Selection** to reveal the checkable **Items to Export:** sidebar (**Full Episode** plus individual segments, with **Select All** and **Clear** controls) across every export destination. If you produce multiple shows, configure **Settings > Preferences... > Show Profiles** (or use the inline **Show Profile:** dropdown in the Export Center) to apply optional per-show MP3, ID3, and WordPress defaults in one click without overwriting rotating-host or episode-specific fields.
- **Copy YouTube Chapters**: Press **Ctrl+Shift+Y** (**File > More Export & Share > Copy YouTube Chapters to Clipboard**) to copy formatted chapter markers instantly.
- **Batch Processing Center**: Go to **Tools > Batch Processing...** (**Ctrl+Shift+B**) to queue and process multiple episodes or media files sequentially in the background.
- **Word Count & Timing**: Press **Ctrl+Shift+M** (**Tools > Word Count & Timing...**) or click the live status-bar word counter (**View > Show Word Count**) to view active word counts, estimated read time, and exact audio duration for any transcript selection in both Standard View and Story Builder.
- **Backup Settings, Reset Defaults & Maintenance**:
  - **Backup Settings... (`Settings > Backup & Restore Settings...`)**: Export or restore a `.rtvs-settings` archive containing **Preferences**, **Keyboard Shortcuts**, **Glossary Rules**, **Plugin States**, **Station Voice Profiles**, **ID3 Show Presets** (including embedded cover art), and **Show Profiles**—ideal for migrating to a new computer (missing machine-specific folder paths are skipped automatically on restore).
  - **Restore System Defaults (`Settings > Preferences... > Restore Defaults...`)**: Selectively reset individual categories (including Theme & Startup Mode / UI language, WordPress cached feeds, or the default Show Profile selection) without deleting your saved Show Profiles or ID3 Presets.
  - **Shortcuts, Cache & Diagnostics**: Customize hotkeys under **Settings > Customize Keyboard Shortcuts...** (**F8**), free cached waveforms, normalized scratch audio, and temporary files via **Tools > Media & Cache Maintenance > Clear Temporary Cache...**, inspect/cap/clear downloaded YouTube & WordPress episodes via **Tools > Media & Cache Maintenance > Manage Cached Remote Media...** (or **Settings > Preferences... > Cleanup Data**), open logs or run diagnostics/benchmarks under **Help > Diagnostics & Logs**, or selectively reset open project data under **Edit > Clear / Purge Project Data...**.
