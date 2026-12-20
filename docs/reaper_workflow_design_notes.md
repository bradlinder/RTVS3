# REAPER, Story Builder & Reporting Workflow — Exploratory Design Notes

> **Status:** Saved discussion notes for future review (not yet committed to active roadmap scope unless explicitly promoted into `roadmap.txt`).

This document captures the architectural ideas, trade-offs, and open workflow questions discussed for making **Radio & TV Segmenter (RTVS3)**, **Cockos REAPER**, and **WordPress / newsroom reporting** work together with fewer steps, fewer intermediate files, and less manual setup.

---

## 1. Committed Milestone 4 Scope (Already in `roadmap.txt`)

For context, the following items are already tracked under **Milestone 4 (Streamlined REAPER Round-Trip UX & Single-Folder Workflow)** in `roadmap.txt`:
- **4.1** Direct `Alt+Shift+R` handoff to Standard View from any open RTVS window (with IPC foreground raise and a unified confirmation sheet defaulting to **Open Master in Standard View**, with *Keep Editing in Story Builder* as a secondary option).
- **4.2** Single-folder zero-prompt handoff (`story.rtvs-story`, `REAPER/<Project>.rpp`, `Media/<Project>_reaper_processed.*`, `<Project>_Final.rtvs`) + one-click **Finish in REAPER** toolbar button in Story Builder.
- **4.3** Unified `Alt+Shift+R` ("Finish & Return to RTVS") as the primary finish action, moving standalone **Pull Editorial Cut (`Alt+Shift+B`)** into an advanced/optional sync submenu.
- **4.4** Direct-to-Story-Builder entry from raw media (plus a one-click **Start Rough Cut in Story Builder** action right after transcription).
- **4.5** Intermediate WAV cleanup & space reclaimer (in-place `_reaper_processed` overwrites, cleanup prompt on **Revert to Original Audio**, optional lossless **FLAC** default render format, and **Reclaim Project WAV Space...** tool).
- **4.6** Return **REAPER Regions** as Standard View Stories and **REAPER Point Markers (`M`)** as timestamped Editorial Comments in the Comments Sidebar.

---

## 2. Uncommitted Ideas to Revisit Later

### A. Single-Pass Direct MP3 Rendering from REAPER (Avoiding Giant WAVs Altogether)
- **Physical constraint:** REAPER must perform a render pass to apply VST/AU/JSFX plugins (EQ, compression, de-noising, fades, automation), because FFmpeg/RTVS cannot execute REAPER plugins.
- **Opportunity:** Instead of rendering a ~900 MB/hr 24-bit WAV, REAPER's built-in LAME encoder could render **directly to the user's configured MP3 CBR bitrate** (e.g. `128 kbps CBR`, ~1 MB/min):
  - **Full Episode / Single-Story publishing:** RTVS's WordPress uploader already supports zero-re-encode pass-through for unmodified Full Episode `.mp3` files with no extra RTVS fades. A REAPER-rendered MP3 could upload verbatim to WordPress alongside the aligned transcript with zero double-encoding.
  - **Multi-story publishing caveat:** If RTVS slices individual story posts out of a REAPER-rendered MP3, FFmpeg currently re-encodes when clipping. Two possible solutions if we pursue this later:
    1. **Lossless `-c:a copy` MP3 slicing in RTVS** whenever the source is already MP3 and RTVS fades are disabled (instant, zero quality loss, ~26 ms MP3 frame boundary granularity).
    2. **REAPER Region Render:** Have `Alt+Shift+R` render both the full episode MP3 and each REAPER Story Region MP3 directly (baking in exact REAPER per-story fades), or render lossless **FLAC** (~50% smaller than WAV) when sample-accurate RTVS slicing + fades are still desired.
- **Translation timing reminder:**
  - If REAPER is used *only* for FX, leveling, and fades (no words deleted or rearranged), translating in RTVS *before* sending to REAPER stays 100% aligned on return.
  - If words or sections are cut/deleted in REAPER, translation should run *after* returning to RTVS so deleted sentences do not linger in the translated text.

### B. Direct WordPress Export / Section Dividers in Story Builder
- **Current state:** Story Builder clips are speaker-turn / edit blocks rather than multi-speaker Stories, and publishing to WordPress happens in Standard View (which owns multi-story boundaries, excerpts, featured images, bilingual translation, and multi-post WordPress publishing).
- **Options to revisit:**
  1. **Single-story quick publish:** Treat a Story Builder sequence as one finished story (all speakers combined) for direct export/WordPress publishing without splitting per speaker.
  2. **Story / Section Divider headings in Story Builder:** Add lightweight heading dividers (e.g., `Story 1: City Council Vote`) that group multiple speakers/clips and carry through as REAPER regions, MP3 chapters, and Standard View story boundaries—without duplicating the full WordPress publisher inside Story Builder.

### C. Optional REAPER Track FX Chain (`.RfxChain`) or Project Template (`.RPP`)
- Allow choosing an optional default `.RfxChain` or REAPER project template under **Settings > Preferences... > External Audio & Video Editors**.
- When clicking **Send to REAPER**, vocal tracks and/or the master bus would open with the station's standard EQ, compression, de-esser, and loudness limiter already loaded.

### D. Automatic ID3 Cover-Art Optimization (Preserve Full-Res for WordPress)
- Text ID3 tags and `CHAP`/`CTOC` chapters add negligible file size, but embedding a raw multi-megabyte PNG/DSLR image can double or triple the size of a short 128 kbps news MP3.
- Opportunity: Automatically downscale/compress *only the embedded ID3 artwork copy* to podcast-friendly JPEG specs (e.g. max `1400x1400`, ~85% quality, ~150–250 KB) while keeping the untouched original image for WordPress featured images.

### E. Newsroom Source-Citation / Fact-Check Appendix on `.docx` Export
- Story Builder already tracks every clip's original recording filename, source start/end timestamp, and Producer Comments.
- Opportunity: Add an optional **Source Verification / Fact-Check Appendix** when exporting Story Builder scripts to `.docx`, listing each quote alongside its exact source filename and original timecode—even after clips have been cut, reordered, and mastered in REAPER.

### F. Unified "Show Profiles" (For Multi-Show Producers)
- Bundle per-show defaults under a single selectable profile:
  - Default MP3 export bitrate/channel preset (e.g., `96k Mono` daily brief vs. `128k`/`192k Stereo` feature show)
  - ID3 Show Preset & artwork
  - WordPress default categories, tags, and author
  - Optional REAPER template / FX chain

### G. Optional Lightweight "Broadcast Voice Polish" Preset (Deferred / Skipped for Now)
- Explicitly excluded from the roadmap for now: an optional FFmpeg voice dynamics chain (high-pass + gentle compression/de-ess + EBU R128 loudness) inside Story Builder for quick daily stories that do not need a REAPER round-trip.

---

## 3. Open Questions for When We Revisit This
1. For typical episodes, do you usually publish **one full episode** or **full episode + individual story posts**? (Determines whether Direct MP3 vs. FLAC + `-c:a copy` slicing is the higher payoff.)
2. Do you usually apply the **same REAPER vocal FX chain** on every show? (Determines value of a default `.RfxChain` / template preference.)
3. Would **REAPER Region → Story** import replace existing stories on a 1:1 Standard View return, or only prompt when REAPER regions were added/modified?
