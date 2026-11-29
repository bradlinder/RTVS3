# Radio & TV Segmenter v3

![Radio & TV Segmenter v3](docs/images/hero_screenshot.jpg)

Radio & TV Segmenter is a cross-platform desktop application built with Python and PySide6. Designed for broadcast journalists, audio producers, podcasters, and researchers, it transcribes long-form audio and video recordings, labels distinct speakers, translates text across languages, and segments programs into independent, publishable segments.

---

## Features

* Automated Speech Transcription: Defaults to fast **NVIDIA Parakeet ONNX (`parakeet-onnx`)** via `sherpa-onnx` for English broadcasts (with automatic non-English fallback to **faster-whisper**), alongside local CTranslate2 Whisper models (`tiny` through `large-v3`) and FastConformer ONNX models.
* Speaker Diarization & Station Voice Profiles: Uses Silero VAD + WeSpeaker ONNX (`wespeakerruntime`) to attribute speakers without heavy PyTorch dependencies in core, with persistent **Station Voice Profiles**, opt-in **Save to Station Voices**, and **Fix Speaker Names...** cleanup.
* Bilingual Translation: Direct in-app Spanish/English translation using local Helsinki-NLP MarianMT / CTranslate2 models via an isolated plugin runtime.
* Interactive Transcript Editor & Offline Spellcheck: Click-to-seek playback navigation, live selection duration readouts in the status bar and timeline hover, inline text correction, editorial comments (`Ctrl+M`), inline red-underline offline spellcheck with **Glossary & Custom Vocabulary** (`Ctrl+Alt+V`) allowlisting, and customizable font scaling.
* Broadcast Loudness Probing & Normalization: Non-destructive EBU R128 / ITU BS.1770 loudness analysis (`Tools > Normalize Audio Loudness...`, `Ctrl+Alt+N`) and optional auto-boost.
* Visual Waveform Timeline: Synchronized timeline with zoom up to 300x, scrub markers, region selection with live duration tooltips, configurable **Thumbnail Density** presets (`Standard (2 per min)` through `Extra High (16 per min)`) accessible in Preferences or by right-clicking anywhere on the timeline, and real-time audio fade curve previews.
* Remote Episode Import & Media Cache Management: Import back-catalog episodes directly from YouTube (`File > Open Remote Episode > From YouTube Video...`, `Ctrl+Alt+Y`, via auto-managed `yt-dlp`) or published WordPress posts into a managed media cache, run media-only **Batch Processing** (`Ctrl+Shift+B`), and reclaim temporary workspace disk space asynchronously via **Tools > Clear Temporary Cache...**.
* Hardware Acceleration: Optional NVIDIA CUDA acceleration (Windows) for faster-whisper transcription via an on-demand download, keeping the default application CPU-first and lightweight across platforms.
* Multi-Format Publishing & Exports (with **Custom Selection** checkable sidebar for mixing **Full Episode** and any subset of segments):
  * Standard Subtitles (`SRT`, `VTT`) and Red Book CUE (`CUE`)
  * Documents & transcripts (`TXT`, `DOCX`, `PDF`, YouTube Chapter `.txt`)
  * Broadcast timelines (`REAPER .rpp`, `FCP 7 .xml`, `FCP X .fcpxml`, Universal `.aaf`, `Magix Samplitude .edl`, `Hindenburg .nhx`, `Audacity .txt`, `DAW .csv`)
  * WordPress REST API & PublishPress Authors direct draft/update publishing + Zero-Auth YouTube Studio export packages
  * Audio segment extractions sliced directly through FFmpeg with fades and ID3v2 tagging (`Ctrl+Shift+I`)



---

## Installation & Setup

### 1. Prerequisites

* Python: 3.10 to 3.12+ (64-bit recommended)
* FFmpeg: Must be installed and accessible in your system PATH (or placed in the project root directory).
* Node.js 18+: (Optional) Only required if running the zero-dependency `node server.js` status preview container.

### 2. Environment Configuration

Clone the repository and set up a virtual environment:

Windows:
python -m venv venv
venv\Scripts\activate

Linux / macOS:
python3 -m venv venv
source venv/bin/activate

Install standard application requirements (using the CPU PyTorch wheel index on Windows/Linux to avoid pulling a >1 GB CUDA build unnecessarily; macOS ignores this flag):
pip install -r installer/requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu

### 3. GPU Hardware Acceleration (Optional - Windows NVIDIA)

The base application is CPU-first by design to keep download and install footprints minimal and universally compatible across platforms. Diarization (WeSpeaker ONNX) and Translation (CTranslate2 INT8) run exclusively on optimized CPU backends with zero CUDA bloat. On Windows systems equipped with a supported NVIDIA GPU, you can optionally download and enable a dedicated CUDA-accelerated Whisper transcription environment:
1. Open the application.
2. Go to **Settings > GPU Acceleration Settings...** (`Ctrl+Alt+G`)
3. Click **Download and Install** to provision the isolated CUDA runtime.
4. Check **Use GPU acceleration when available**.

---

## Running the Application

Launch the desktop client via:
python RadioTVSegmenter.py

Or on Windows:
Run_RadioTVSegmenter.bat

---

## Workflows & Export Integrations

### Segmenting Broadcasts

1. Load Media: Drag and drop an audio or video file onto the timeline canvas, select **File > Open Media...** (`Ctrl+O`) or **File > Open Document...** (`Ctrl+Alt+O`), or import back-catalog episodes via **File > Open Remote Episode** (**From YouTube Video...** `Ctrl+Alt+Y` or **From Existing WordPress Post...**).
2. Process Pipeline: Use **Tools > Multi-Stage Processing...** (`Ctrl+R` / `Cmd+R`) to run transcription, speaker detection, and automated segment detection in sequence, or run **Tools > Detect Segments...** (`Ctrl+Shift+A`) standalone with optional one-time threshold overrides via **Adjust Settings...**.
3. Refine Segments: Highlight text in the transcript or drag region handles on the timeline (both display live selection duration and start/end times in the status bar and when hovering over the selection on the timeline), mark in/out points with `[` and `]`, or click **Add Segment**.

### REAPER DAW & Digital Audio Workstation Live Bridge

RTVS3 features a real-time, two-way bridge connecting speech intelligence directly to **Cockos REAPER DAW** and other NLEs:

* **Instant Copy/Paste with Verbatim Transcripts**:
  1. Highlight dialogue in the transcript or drag a selection on the timeline, then press standard **Ctrl+C**.
  2. Switch to REAPER and trigger the companion ReaScript (`rtvs_reaper_companion.lua`) via your assigned shortcut (e.g. `Alt+V`).
  3. The clip is placed at your edit cursor with zero generation loss (non-destructively referencing the master audio), color-coded by speaker, with take markers applied and the full verbatim transcript injected into REAPER's native **Item Notes (`P_NOTES`)**.
* **Dynamic Trim, Extend & Split Auto-Sync**:
  - Dragging the left or right edges of a clip in REAPER to expand or tighten context, or splitting a clip (`S`), automatically updates the Item Notes transcript, Take Name timecodes, and Take Markers in real time!
* **Dockable ReaImGui Browser (`rtvs_reaper_dock.lua`)**:
  - Search speech segments, browse segments, and insert clips directly onto the timeline from within REAPER.
* **Universal WAV Audio Clipboard for Other DAWs (`Ctrl+Shift+C`)**:
  - Enable **Enable WAV audio clip rendering (Ctrl+Shift+C) for non-REAPER DAWs** under **Settings > Preferences... > External Audio & Video Editors**, then press **Ctrl+Shift+C** to paste lossless WAV slices directly into Adobe Audition, Premiere Pro, DaVinci Resolve, and Pro Tools via **Ctrl+V**.
* **Timeline Project Exports**:
  - In addition to live copy/paste, RTVS3 exports native REAPER project files (`.rpp`), Final Cut Pro 7/X XML (`.xml` / `.fcpxml`), Universal AAF (`.aaf`), Magix Samplitude EDL v1.5 (`.edl`), Hindenburg (`.nhx`), Audacity labels, Red Book CUE, and CSV tables via the Unified Export Center (`Ctrl+E`).

### WordPress & PublishPress Direct Publishing

* Pushes **Custom Selection** subsets, individual segments, and full episodes directly to WordPress sites via the REST API, supporting both **WordPress Users** (`author`) and **PublishPress Guest Authors** (`ppma_author`, with overwrite-on-checked and preserve-on-empty semantics on updates), YouTube-source Featured Image defaults (**YouTube default thumbnail** for Full Episode, in-bounds video frames for segments), automatic timestamped YouTube embed inheritance across segments, Featured Image **Caption & Alt Text**, and inline **Offline Spellcheck**.
* Setup & Authentication:
1. In WordPress Admin, navigate to **Users -> Profile**.
2. Scroll down to **Application Passwords**, enter a descriptive name (e.g., `RTVS3 Desktop`), and click **Add New Application Password**.
3. Copy the 24-character generated password into **Settings > Preferences... > WordPress** (`Ctrl+P` / `Cmd+P`) along with your Site URL and Username. Note: Your regular login password is not accepted by the REST API.



---

## Keyboard Shortcuts

All keyboard shortcuts can be viewed at any time by pressing <kbd>F1</kbd> (or <kbd>Cmd+?</kbd> on macOS) to open the interactive, searchable **Keyboard Shortcuts Reference** dialog, and can be fully customized in **Preferences -> Keyboard Shortcuts** (<kbd>Ctrl+P</kbd> / <kbd>Cmd+P</kbd>).

| Category | Action | Windows / Linux | macOS | Description |
| --- | --- | --- | --- | --- |
| **File & Project** | Open Media... | `Ctrl+O` | `Cmd+O` | Select an audio or video file to open and process |
| **File & Project** | Open Document... | `Ctrl+Alt+O` | `Cmd+Alt+O` | Import an external text document into transcript workspace |
| **File & Project** | Open Remote Episode: From YouTube Video... | `Ctrl+Alt+Y` | `Cmd+Alt+Y` | Download and open an existing YouTube video via yt-dlp into the Managed Media Cache |
| **File & Project** | Open Remote Episode: From Existing WordPress Post... | *Unassigned* | *Unassigned* | Fetch an existing published WordPress episode and download its audio for backfill |
| **File & Project** | Manage Cached Remote Media... | *Unassigned* | *Unassigned* | Inspect, cap, and clear cached YouTube and WordPress remote downloads |
| **File & Project** | New Project | `Ctrl+N` | `Cmd+N` | Create a new project session |
| **File & Project** | Open Project... | `Ctrl+Shift+O` | `Cmd+Shift+O` | Open an existing .rtvs project session |
| **File & Project** | Close Project | `Ctrl+W` | `Cmd+W` | Close current project session |
| **File & Project** | Save Project | `Ctrl+S` | `Cmd+S` | Save current project, audio offsets, stories, and edits |
| **File & Project** | Save Project As... | `Ctrl+Shift+S` | `Cmd+Shift+S` | Save current project to a new file location |
| **File & Project** | Export Project Archive (.zip)... | `Ctrl+Shift+E` | `Cmd+Shift+E` | Export complete project archive with audio and transcript to a .zip file |
| **File & Project** | Unified Export Center... | `Ctrl+E` | `Cmd+E` | Open the Unified Export Center for audio, text, transcripts, and plugins |
| **File & Project** | Copy YouTube Chapters to Clipboard | `Ctrl+Shift+Y` | `Cmd+Shift+Y` | Copy zero-based timestamps and story headlines formatted for YouTube descriptions |
| **File & Project** | Batch Processing... | `Ctrl+Shift+B` | `Cmd+Shift+B` | Open Batch Audio / Video Transcription and Diarization Manager |
| **File & Project** | Backup & Restore Settings... | *Unassigned* | *Unassigned* | Backup or restore application settings, keyboard shortcuts, glossary, and plugins |
| **File & Project** | Manage AI Models... | `Ctrl+Alt+M` | `Cmd+Alt+M` | Download, delete, verify, and monitor Whisper and ASR neural weights |
| **File & Project** | Preferences... | `Ctrl+P` | `Cmd+P` | Open application settings, audio playback, theming, and shortcuts |
| **File & Project** | Customize Keyboard Shortcuts... | `F8` | `F8` | Open Preferences directly on the Keyboard Shortcuts page |
| **File & Project** | Manage Plugins & Add-ons... | `Ctrl+Shift+X` | `Cmd+Shift+X` | Enable, disable, or inspect external plugins and integrations |
| **File & Project** | GPU Acceleration Settings... | `Ctrl+Alt+G` | `Cmd+Alt+G` | Configure optional NVIDIA CUDA GPU hardware acceleration (Windows) |
| **File & Project** | Exit Application | `Ctrl+Q` | `Cmd+Q` | Close the application |
| **AI Pipeline & Tools** | Transcribe Audio... | `Ctrl+T` | `Cmd+T` | Run automated speech-to-text transcription on loaded media |
| **AI Pipeline & Tools** | Detect Speakers (Diarization)... | `Ctrl+D` | `Cmd+D` | Perform speaker diarization and voice cluster detection |
| **AI Pipeline & Tools** | Detect Segments... | `Ctrl+Shift+A` | `Cmd+Shift+A` | Automatically divide recording into segments or songs (with optional one-time threshold overrides via Adjust Settings...) |
| **AI Pipeline & Tools** | Translate Transcript... | `Ctrl+Shift+L` | `Cmd+Shift+L` | Translate transcript text into Spanish or target language |
| **AI Pipeline & Tools** | Multi-Stage Processing Pipeline... | `Ctrl+R` | `Cmd+R` | Execute automated multi-model transcription, diarization, and segment detection |
| **AI Pipeline & Tools** | Regenerate Waveform | `Ctrl+Shift+W` | `Cmd+Shift+W` | Rebuild audio peak envelope cache for the timeline |
| **AI Pipeline & Tools** | Regenerate Video Thumbnails | `Ctrl+Shift+T` | `Cmd+Shift+T` | Extract new video timeline thumbnails using the active Thumbnail Density preset |
| **AI Pipeline & Tools** | Normalize Audio Loudness... | `Ctrl+Alt+N` | `Cmd+Alt+N` | Analyze and normalize broadcast loudness according to EBU R128 / ITU BS.1770 |
| **Panels & Views** | Toggle Timeline Panel | `Alt+1` | `Ctrl+Alt+1` | Show or hide the audio/video timeline and waveform panel |
| **Panels & Views** | Toggle Transcript Panel | `Alt+2` | `Ctrl+Alt+2` | Show or hide the interactive text transcript panel |
| **Panels & Views** | Toggle Segments Panel | `Alt+3` | `Ctrl+Alt+3` | Show or hide the segment list panel |
| **Panels & Views** | Toggle Activity History Panel | `Alt+4` | `Ctrl+Alt+4` | Show or hide the background job and activity log panel |
| **Panels & Views** | Toggle Comments Sidebar | `Ctrl+Alt+C` | `Cmd+Alt+C` | Show or hide the editorial comments and annotations sidebar |
| **Panels & Views** | Show Comment Highlights | `Ctrl+Alt+H` | `Cmd+Alt+H` | Toggle yellow editorial comment highlight overlays in transcript |
| **Panels & Views** | Show Waveform | `Ctrl+Alt+W` | `Cmd+Alt+W` | Toggle visual audio waveform display in the timeline |
| **Panels & Views** | Show Video Thumbnails | `Ctrl+Alt+T` | `Cmd+Alt+T` | Toggle thumbnail preview strip along the video timeline |
| **Panels & Views** | Video Preview Window | `Ctrl+Shift+V` | `Cmd+Shift+V` | Open or toggle the floating video preview monitor window |
| **Panels & Views** | Show Speaker Labels | `Ctrl+Alt+S` | `Cmd+Alt+S` | Show or hide speaker names before each transcript turn |
| **Panels & Views** | Show Timestamps | `Ctrl+Alt+I` | `Cmd+Alt+I` | Show or hide timecode markers in the transcript |
| **Playback & Transport** | Play / Pause Audio | `Space` | `Space` | Toggle audio playback on/off from current playhead position |
| **Playback & Transport** | Skip Backward (5s) | `Left` | `Left` | Rewind audio playhead by configured short jump distance (default 5s) |
| **Playback & Transport** | Skip Forward (5s) | `Right` | `Right` | Advance audio playhead by configured short jump distance (default 5s) |
| **Playback & Transport** | Jump Back (15s) | `Shift+Left` | `Shift+Left` | Rewind audio playhead by medium jump distance (default 15s) |
| **Playback & Transport** | Jump Forward (15s) | `Shift+Right` | `Shift+Right` | Advance audio playhead by medium jump distance (default 15s) |
| **Playback & Transport** | Jump Back (30s) | `Ctrl+Left` | `Cmd+Left` | Rewind audio playhead by long jump distance (default 30s) |
| **Playback & Transport** | Jump Forward (30s) | `Ctrl+Right` | `Cmd+Right` | Advance audio playhead by long jump distance (default 30s) |
| **Playback & Transport** | Seek to Start | `Home` | `Home` | Seek playhead to 00:00:00 |
| **Playback & Transport** | Seek to End | `End` | `End` | Seek playhead to the end of the loaded media |
| **Playback & Transport** | Play Current Segment Only | `Ctrl+Alt+Space` | `Cmd+Alt+Space` | Play selected segment from in-point to out-point then stop |
| **Playback & Transport** | Toggle Auto-Follow Playhead | `Ctrl+F12` | `Cmd+F12` | Enable or disable automatic timeline scrolling following the playhead |
| **Story & Segment Editing** | Mark Segment In-Point ([) | `[` | `[` | Set the beginning timestamp of a new segment at current playhead |
| **Story & Segment Editing** | Mark Segment Out-Point (]) | `]` | `]` | Set the ending timestamp of the current segment at playhead and save segment |
| **Story & Segment Editing** | Audio Fades & Crossfades... | `Ctrl+Shift+F` | `Cmd+Shift+F` | Configure audio fade-in, fade-out, crossfade curves, and ducking parameters |
| **Story & Segment Editing** | ID3 Tag Editor (MP3)... | `Ctrl+Shift+I` | `Cmd+Shift+I` | Open ID3v2 metadata tag editor for broadcast episode and podcast tagging |
| **Story & Segment Editing** | Copy Selection as Audio Clip | `Ctrl+Shift+C` | `Cmd+Shift+C` | Render a temporary WAV audio clip of the active selection and copy it to the OS clipboard (CF_HDROP) for non-REAPER DAWs |
| **Story & Segment Editing** | Copy | `Ctrl+C` | `Cmd+C` | Copy selected transcript text or active segment transcript (with REAPER DAW IPC cues) |
| **Story & Segment Editing** | Deselect All / Clear Selection | `Esc` | `Esc` | Clear active segment selections, timeline selection range, or transcript selection |
| **Story & Segment Editing** | Delete Selected Segment | `Delete` | `Backspace` | Remove currently highlighted segment from project |
| **Story & Segment Editing** | Toggle Proofreading / Edit Mode | `F2` | `F2` | Toggle between viewing and proofreading edit mode |
| **Story & Segment Editing** | Split Speaker Block | `Shift+Return` | `Shift+Return` | Split current block at cursor position and insert a new speaker turn |
| **Story & Segment Editing** | Split Block at Playhead | `Ctrl+K` | `Cmd+K` | Split the highlighted transcript block into two pieces at playhead timestamp |
| **Story & Segment Editing** | Merge with Next Block | `Ctrl+J` | `Cmd+J` | Combine selected transcript block with following block |
| **Story & Segment Editing** | Undo | `Ctrl+Z` | `Cmd+Z` | Undo previous transcript or segment edit |
| **Story & Segment Editing** | Redo | `Ctrl+Shift+Z` | `Cmd+Shift+Z` | Redo previously undone edit |
| **Search & Transcript Tools** | Find in Transcript... | `Ctrl+F` | `Cmd+F` | Open Find and Replace dialog pre-filled with search term |
| **Search & Transcript Tools** | Find Next Occurrence | `Ctrl+G` | `Cmd+G` | Jump to next occurrence of search term in transcript |
| **Search & Transcript Tools** | Find Previous Occurrence | `Ctrl+Shift+G` | `Cmd+Shift+G` | Jump to previous occurrence of search term in transcript |
| **Search & Transcript Tools** | Add / Edit Comment... | `Ctrl+M` | `Cmd+M` | Attach an editorial comment or production marker to current playhead / text selection |
| **Search & Transcript Tools** | Glossary & Custom Vocabulary... | `Ctrl+Alt+V` | `Cmd+Alt+V` | Open custom vocabulary, acronyms, station glossary, and ASR phonetic hints |
| **Search & Transcript Tools** | Bold Text | `Ctrl+B` | `Cmd+B` | Toggle bold formatting on selected transcript text |
| **Search & Transcript Tools** | Italic Text | `Ctrl+I` | `Cmd+I` | Toggle italic formatting on selected transcript text |
| **Search & Transcript Tools** | Underline Text | `Ctrl+U` | `Cmd+U` | Toggle underline formatting on selected transcript text |
| **Search & Transcript Tools** | Strikethrough Text | `Alt+Shift+5` | `Alt+Shift+5` | Toggle strikethrough formatting on selected transcript text |
| **Search & Transcript Tools** | Highlight Text | `Ctrl+Shift+H` | `Cmd+Shift+H` | Highlight selected transcript text with the active marker color |
| **Search & Transcript Tools** | Clear Text Formatting | `Ctrl+\` | `Cmd+\` | Remove rich formatting and color styles from selected transcript text |
| **Search & Transcript Tools** | Increase Transcript Text Size | `Ctrl++` | `Cmd++` | Increase transcript display font size by 1 point |
| **Search & Transcript Tools** | Decrease Transcript Text Size | `Ctrl+-` | `Cmd+-` | Decrease transcript display font size by 1 point |
| **Search & Transcript Tools** | Reset Transcript Text Size | `Ctrl+0` | `Cmd+0` | Reset transcript display font size to default |
| **Timeline & Navigation** | Zoom In Timeline | `+` | `+` | Increase timeline horizontal zoom resolution (or Mouse Wheel) |
| **Timeline & Navigation** | Zoom Out Timeline | `-` | `-` | Decrease timeline horizontal zoom resolution (or Mouse Wheel) |
| **Help & Diagnostics** | Run Performance Benchmark... | `Ctrl+Alt+B` | `Cmd+Alt+B` | Execute CPU, GPU, memory, and ASR model transcription speed benchmark |
| **Help & Diagnostics** | Run Diagnostic Test Bench... | `Ctrl+Shift+D` | `Cmd+Shift+D` | Execute automated self-tests across all application engines and plugins |
| **Help & Diagnostics** | Check for Updates... | `Ctrl+Alt+U` | `Cmd+Alt+U` | Check GitHub releases for new versions and patches |
| **Help & Diagnostics** | Keyboard Shortcuts Reference | `F1` | `Cmd+?` | Open interactive keyboard shortcuts reference table |
| **Help & Diagnostics** | User Guides & Documentation... | `Shift+F2` | `Shift+F2` | Open built-in user guides, workflow walkthroughs, and shortcut documentation |
| **Help & Diagnostics** | About Application | `Shift+F1` | `Shift+F1` | Display version, build, and system diagnostic overview |
| **Help & Diagnostics** | Open Diagnostic Log Folder | `Ctrl+Shift+K` | `Cmd+Shift+K` | Open the application diagnostic logs directory in file explorer |
| **Help & Diagnostics** | Third-Party Licenses | `Ctrl+Shift+F1` | `Cmd+Shift+F1` | View open-source licenses and attribution disclosures |

---

## AI Studio Web Preview

The web preview in Google AI Studio runs via the zero-dependency `node server.js` inspector on port 3000 (synchronized with `prs_shared.py` via `python preview_manager.py --sync`), displaying the live application status and version card without npm packages or Vite builds.

---

## Third-Party Notices & License

Radio & TV Segmenter is released under the MIT License.

This application incorporates or interfaces with several open source libraries, external tools, and pre-trained models:

* PySide6 / Qt 6: LGPL v3 / Commercial
* faster-whisper & CTranslate2: MIT License
* NVIDIA NeMo Parakeet TDT & FastConformer ONNX Models: CC BY 4.0 (downloaded on demand via `sherpa-onnx` / Hugging Face)
* Silero VAD: MIT License
* diarize: Apache 2.0 License (FoxNoseTech)
* WeSpeaker, wespeakerruntime & sherpa-onnx: Apache 2.0 License
* onnxruntime: MIT License
* PyTorch & torchaudio: BSD 3-Clause License
* Hugging Face Transformers, huggingface-hub, SentencePiece & MarianMT (Translation Plugin): Apache 2.0 License (Sacremoses: MIT)
* NumPy, SciPy & scikit-learn: BSD 3-Clause License
* python-docx, pyspellchecker & pywinstyles: MIT License
* pypdf, soundfile (libsndfile: LGPL v2.1+), psutil & pywin32-ctypes: BSD 3-Clause License
* requests (Apache 2.0) & certifi (MPL-2.0)
* cryptography (Apache 2.0 / BSD 3-Clause) & keyring (MIT)
* uv (Isolated Python & Dependency Packaging): MIT / Apache 2.0 License (Astral Software)
* FFmpeg: LGPL v2.1+ / GPL v2+ (executed externally)
* yt-dlp: The Unlicense (downloaded on demand and executed externally by the YouTube plugin)

For full license texts and copyright acknowledgments, see NOTICES.txt or open Help -> Third-Party Licenses within the application.

## Acknowledgments

This project was developed with the aid of AI collaboration tools, including Gemini, Claude, and ChatGPT.
