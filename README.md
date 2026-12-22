# Radio & TV Segmenter v3

![Radio & TV Segmenter v3](docs/images/hero_screenshot.jpg)

Radio & TV Segmenter is a free, cross-platform desktop application for broadcast journalists, audio producers, podcasters, and researchers. It runs locally on your computer to transcribe long-form audio and video recordings, identify speakers, translate transcripts, divide shows into publishable segments, and export directly to DAWs, documents, WordPress, and YouTube.

---

## Download & Install

Download the latest precompiled installer for **Windows**, **macOS**, or **Linux** from the **[GitHub Releases](https://github.com/bradlinder/RTVS3/releases/latest)** page.

* **Ready out of the box:** Core dependencies and FFmpeg are bundled with the installer—no Python setup or cloud API keys required.
* **Optional Add-ons & GPU Acceleration:** Install optional plugins (WordPress Publisher, YouTube Video Publisher, Bilingual Translation) under **File > Manage Plugins & Add-ons**, and on Windows systems with an NVIDIA GPU, optionally enable CUDA transcription acceleration under **Settings > GPU Acceleration Settings**.

<details>
<summary><strong>Running from Source (Developers)</strong></summary>

Prerequisites: Python 3.10–3.12+ (64-bit) and `ffmpeg` / `ffprobe` on your system `PATH`.

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate

# Install dependencies (CPU PyTorch index avoids downloading a >1 GB CUDA wheel on Windows/Linux)
pip install -r installer/requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu

# Launch the desktop application
python RadioTVSegmenter.py
```

For architecture notes, see [`ARCHITECTURE.md`](ARCHITECTURE.md).

</details>

---

## Key Features

* **Offline AI Transcription:** Runs locally using fast **NVIDIA Parakeet ONNX** (default for English, with automatic non-English fallback) and **faster-whisper** models (`tiny` through `large-v3`), with no per-minute cloud fees.
* **Speaker Identification & Voice Profiles:** Automatically labels distinct speakers using Silero VAD and WeSpeaker ONNX, with persistent **Station Voice Profiles** to recognize recurring hosts and guests across episodes.
* **Visual Timeline & Interactive Transcript:** Synchronized waveform and video-thumbnail timeline with click-to-seek transcripts, live selection duration readouts, inline proofreading, editorial comments, and offline spellcheck with a custom station glossary.
* **Multi-Window Story Builder & Paper-Edit Mode:** Assemble multi-source stories side-by-side (`Ctrl+Shift+Alt+S`), send a full episode transcript into a new Story Builder window in one click (`Ctrl+Alt+E`), or transcribe straight into Story Builder (**File > Open > Media in Story Builder...**). Organize scripts with **Story / Section Dividers** (with clickable timeline flags that carry into REAPER Regions, MP3 Chapters, and Standard View stories), edit audio like a word processor with instant streaming PCM playback, `Shift+Space` Play Around Edit auditioning, non-destructive strikethrough soft-cuts, clickable long-pause badges (`[1.8s]`), Room Tone Fill, live EBU R128 Target LUFS leveling, offline spellcheck, shared Find & Replace, Bold/Italic/Underline/Highlight emphasis, docked Producer Comments (exported as native Word `.docx` comments), and multi-track REAPER/EDL/FCPXML or MP3-with-chapters exports.
* **Broadcast Audio Tools & Show Profiles:** Non-destructive EBU R128 / ITU BS.1770 loudness analysis and normalization, automatic audio-output hot-swap, configurable fade curves with real-time preview, **Unified Show Profiles** (one-click switching of per-show MP3 quality, MP3 chapters, reusable **ID3 Show Presets** with auto-optimized cover art, and optional WordPress defaults without overwriting rotating hosts), embedded **MP3 Chapter Markers (`CHAP`/`CTOC`)**, and **Clean Up & Archive Project Media** (safe lossless 24-bit FLAC master conversion and `.rtvs`/`.rpp` relinking).
* **Remote Episode Import & Batching:** Open local audio, video, or text documents, pull back-catalog episodes directly from YouTube (`yt-dlp`) or existing WordPress posts, or batch-process folders of recordings unattended.
* **Bilingual Desktop UI & Guides (English / Español):** Switch the entire desktop interface between English and Spanish (**Settings > UI Language**), paired with bilingual English/Spanish built-in User Guides.
* **Bilingual Translation (Plugin):** Local Spanish/English transcript translation powered by Helsinki-NLP MarianMT / CTranslate2.
* **Multi-Format Exports, DAW Bridge & Publishing:** Compact **Unified Export Center** with split audio cuts, `TXT`/`DOCX`/`PDF` transcripts, `SRT`/`VTT`/`CUE` files, YouTube chapters and upload packages, direct WordPress drafts and **Update & Schedule** workflows for existing posts (**Full Post**, **Update Transcript Only**, or **Update Audio Only**, including PublishPress Guest Authors), and full DAW/NLE round-trip interchange (REAPER `.rpp` with default lossless **24-bit FLAC** renders, `Alt+Shift+R` processed audio return with Regions & Point Markers, `Alt+Shift+B` clip-edit-only sync, FCP 7/X XML, AAF, Samplitude EDL, Hindenburg, Audacity, and universal WAV clipboard).

---

## Typical Workflow

1. **Load Media:** Drag and drop an audio or video file onto the window, open a local document, or import an existing YouTube video or WordPress episode.
2. **Transcribe & Segment:** Run the multi-stage pipeline (transcription, speaker detection, and automatic segment detection), then refine boundaries by highlighting text in the transcript or dragging handles on the timeline.
3. **Export or Publish:** Open the **Unified Export Center** (`Ctrl+E` / `Cmd+E`) to export the full episode, individual segments, or a custom selection to audio files, documents, DAW timelines, WordPress, or YouTube.

---

## Story Builder: Visual Walkthrough

**Story Builder** turns any transcribed recording—or quotes pulled from multiple interviews—into a synchronized broadcast script and non-destructive audio timeline.

![Story Builder Workspace](docs/images/story_builder_workspace.png)

1. **Open a Story Builder Window:** Press **`Ctrl+Alt+E`** (**Tools > Edit Full Transcript in Story Builder**) to send the current transcript into a new Story Builder window split by speaker turns, or press **`Ctrl+Shift+Alt+S`** to tile a source transcript and Story Builder **Side-by-Side** and copy/paste quotes (`Ctrl+C` / `Ctrl+V`).
2. **Edit Audio from Text & Timeline:** Delete words in the script to trim audio inline without breaking paragraphs, click **`[1.7s]`** long-pause badges to tighten pauses in one click, split clips on the waveform with **`S`**, drag clip edges outward to recover surrounding audio, and press **`Shift+Space`** (**Audition Edit**) to hear ~1.75 s before and after any splice using the instant streaming PCM engine.
3. **Polish Audio Levels & Pauses:** Open **Audio Polish** on the transport bar to capture a **Room Tone** sample (`Ctrl+Alt+R`) that seamlessly fills inserted pauses, and toggle **Preview Target LUFS Leveling** (`Ctrl+Alt+L`) to match loudness across multi-source clips (`-24`, `-16`, `-14`, or custom LUFS).

![Story Builder Formatting, Soft-Cuts & Producer Comments](docs/images/story_builder_formatting_and_comments.png)

4. **Review Soft-Cuts, Format Scripts & Add Producer Notes:** Use the **`B` / `I` / `U` / `Highlight`** buttons (`Ctrl+B` / `I` / `U` / `Ctrl+Shift+H`) to mark anchor emphasis, press **`Ctrl+M`** to attach range-anchored Producer Notes in the collapsible **Comments Sidebar** (`Ctrl+Alt+C`), and toggle **Display > Show Deleted Cuts** (`Ctrl+Alt+D`) anytime to reveal strikethrough soft-cuts and right-click to **Restore Cut**.
5. **Export Ready for Air or DAW:** Press **`Ctrl+E`** to export rough-cut **WAV / MP3** (with Room Tone Fill, EBU R128 loudness leveling, reusable ID3 Show Presets, and embedded MP3 chapters), **REAPER / EDL / FCPXML** timelines, or studio-ready **DOCX / PDF** scripts preserving all emphasis formatting and native Word comments.

See the complete **[Story Builder & Multi-Window Paper-Edit Guide](docs/guides/story_builder_workflow.md)** for all shortcuts and preferences.

---

## Documentation & User Guides

All 7 guides are available in both **English and Spanish** (see the **[Full Documentation Index](docs/README.md)**), are built into the app under **Help > User Guides & Documentation** (`Shift+F2`), and you can press **F1** (`Cmd+?` on macOS) at any time to view or customize all keyboard shortcuts.

* [Getting Started & Essential Workflow](docs/guides/getting_started_and_workflow.md)
* [Story Builder & Multi-Window Paper-Edit](docs/guides/story_builder_workflow.md)
* [Export Formats & DAW Integration](docs/guides/export_formats.md)
* [REAPER & DAW Live Bridge](docs/guides/reaper_and_daw_integration.md)
* [WordPress Exporting & Setup](docs/guides/wordpress_exporting.md)
* [YouTube Features & Chapter Generation](docs/guides/youtube_features.md)
* [Video Shows & YouTube Publishing](docs/guides/video_shows_and_youtube_publishing.md)
* [Full Documentation Index](docs/README.md)

---

## License & Acknowledgments

Radio & TV Segmenter is released under the **MIT License**—see [`LICENSE`](LICENSE). Third-party open-source libraries, external tools, and pre-trained model attributions (including PySide6, FFmpeg, NVIDIA Parakeet TDT, faster-whisper, WeSpeaker, and yt-dlp) are documented in [`NOTICES.txt`](NOTICES.txt) and under **Help > Third-Party Licenses** inside the application.

This project was developed with the aid of AI collaboration tools, including Gemini, Claude, and ChatGPT.
