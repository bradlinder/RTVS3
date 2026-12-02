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
* **Multi-Window Story Builder & Paper-Edit Mode:** Assemble multi-source stories side-by-side (`Ctrl+Shift+Alt+S`) by copying quotes from transcripts into a single-document script editor with live stitched audio preview, word-level trimming, NLE clip-edge recovery, Split/Delete timeline controls, and multi-track REAPER/EDL/FCPXML or printable DOCX/PDF script exports.
* **Broadcast Audio Tools:** Non-destructive EBU R128 / ITU BS.1770 loudness analysis and normalization, configurable fade curves with real-time preview, and MP3 ID3v2 tagging.
* **Remote Episode Import & Batching:** Open local audio, video, or text documents, pull back-catalog episodes directly from YouTube (`yt-dlp`) or existing WordPress posts, or batch-process folders of recordings unattended.
* **Bilingual Translation (Plugin):** Local Spanish/English transcript translation powered by Helsinki-NLP MarianMT / CTranslate2.
* **Multi-Format Exports, DAW Bridge & Publishing:** Export split audio cuts, `TXT`/`DOCX`/`PDF` transcripts, `SRT`/`VTT`/`CUE` files, YouTube chapters and upload packages, direct WordPress drafts (including PublishPress Guest Authors), and DAW/NLE timelines (REAPER `.rpp` + live two-way ReaScript bridge, FCP 7/X XML, AAF, Samplitude EDL, Hindenburg, Audacity, and universal WAV clipboard).

---

## Typical Workflow

1. **Load Media:** Drag and drop an audio or video file onto the window, open a local document, or import an existing YouTube video or WordPress episode.
2. **Transcribe & Segment:** Run the multi-stage pipeline (transcription, speaker detection, and automatic segment detection), then refine boundaries by highlighting text in the transcript or dragging handles on the timeline.
3. **Export or Publish:** Open the **Unified Export Center** (`Ctrl+E` / `Cmd+E`) to export the full episode, individual segments, or a custom selection to audio files, documents, DAW timelines, WordPress, or YouTube.

---

## Documentation & User Guides

All guides are also built into the app under **Help > User Guides & Documentation** (`Shift+F2`), and you can press **F1** (`Cmd+?` on macOS) at any time to view or customize all keyboard shortcuts.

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
