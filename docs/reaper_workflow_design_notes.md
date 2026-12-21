# REAPER, Story Builder & Reporting Workflow — Design Notes

> **Status:** All committed Milestone 3 & 5 items are implemented, Story Builder Section Dividers and automatic ID3 cover-art optimization are implemented in `v3.13.29-beta`, and **Unified Show Profiles** has been promoted to `roadmap.txt`. Unselected exploratory items (direct REAPER MP3 rendering, REAPER `.RfxChain` templates, `.docx` fact-check appendices, and built-in FFmpeg voice polish) have been retired.

---

## 1. Completed Scope
- Direct `Alt+Shift+R` handoff to Standard View from any open RTVS window (with IPC foreground raise, unified **Returned from REAPER** dialog, and timestamp drift guard).
- Single-folder zero-prompt handoff (`<Project>.rtvs-story`, `REAPER/<Project>.rpp`, `Media/<Project>_reaper_processed.flac`, `<Project>_Final.rtvs`) + automatic startup REAPER Lua script refresh + automatic `Alt+Shift+B` Story Builder pull.
- 24-bit lossless FLAC default render target, **Clean Up & Archive Project Media...** (WAV cleanup, REAPER sidecar pruning, FLAC conversion/relink, one-click Episode Archive).
- REAPER Regions → Standard View Stories and REAPER Point Markers (`M`) → Editorial Comments.
- **Story / Section Divider headings in Story Builder** carrying into REAPER Regions, MP3 `CHAP`/`CTOC` chapters, and Standard View Stories (`v3.13.29-beta`).
- **Automatic ID3 Cover-Art Optimization** (`<= 1400×1400` JPEG for embedded MP3 `APIC` frames while preserving untouched full-resolution originals for WordPress featured images, `v3.13.29-beta`).

---

## 2. Promoted to Active Roadmap (`roadmap.txt`)

### Unified "Show Profiles" (For Multi-Show Producers)
- Bundle per-show defaults under a single selectable profile:
  - Default MP3 export bitrate/channel preset (e.g., `96k Mono` daily brief vs. `128k`/`192k Stereo` feature show)
  - ID3 Show Preset & artwork
  - WordPress default categories, tags, and author
