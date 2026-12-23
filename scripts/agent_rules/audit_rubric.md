# Agent Reference: Codebase Audit Rubric (On-Demand)

Read this file when asked to audit the codebase, hunt for bugs/regressions, or check security/performance/stability.

## 1. Environment-Specific Audit Scope
- **Local Desktop (Antigravity)**: When the user asks to audit the app or check for bugs/performance/stability without naming a specific file or playbook, **ask first** whether they want the structured 4-stage deep audit playbook (`scripts/perf_reliability_audit_playbook.md`: deterministic AST probe -> 6 parallel `flash` subsystem subagents -> main-model line-by-line verification & P0/P1/P2 triage -> report + approval gate) or a quick targeted check. Never auto-launch the full playbook without asking.
- **Cloud / Headless (AI Studio)**: Do **not** offer or attempt the 4-stage playbook (it requires Antigravity's parallel subagents and live PySide6 layout/E2E checks). Run the headless static subset instead: `scripts/dev_check.py` static checks (Checks 1–5 and 7–15), `scripts/modular_audit.py --check-srp`, Stage 1 deterministic AST hotspot probes, and targeted pure-Python logic/security inspection, noting clearly that live PySide6/DPI/full-playbook checks belong in Antigravity.
- **Post-Remediation Closure**: After completing all approved fix waves from a full audit, proactively recommend a **diff-scoped regression check** over only the modified code plus the full automated gates (`scripts/dev_check.py` + `test_runner.py --quiet --all`) and a short live smoke test, rather than immediately running a second cold-start full audit (save full re-audits for after major new subsystems or before promoting a release to `verified-stable`).

## 2. Adversarial Code-Level Audit Pillars
Do **not** rely solely on `test_runner.py` (unit tests often test isolated models rather than full UI wiring). Actively trace real execution paths, UI plumbing, data contracts, and lifecycle handlers across all 7 pillars:

1. **Functional Operability Verification**:
   - **Feature-by-Feature Execution Tracing**: Walk call stacks across transcription, diarization, translation, story segmentation, timeline scrub/zoom, audio playback/speed & audio-output hot-swap, ID3 tagging, batch processing, direct-to-Story-Builder entry, REAPER round-trip (`Alt+Shift+R` FLAC/WAV render, regions/point markers, single-folder bundle, Python ↔ Lua schema parity), WAV space reclaimer & episode archiving (verify FLAC conversion + atomic `.rtvs`/`.rtvs-story`/`.rpp` relinking before unlinking WAVs), and exports (TXT, DOCX, PDF, REAPER RPP, EDL, XML, AAF, Google Docs, Sheets, YouTube, WordPress + pre-flight checklist). Confirm no broken imports, missing target methods, unhandled `None`, or disconnected callbacks.
   - **Data Shape & Contract Verification**: Verify caller/callee boundaries (dict keys, tuple vs. dict return shapes, argument names, Lua↔Python JSON `schema_version`) between UI dialogs, background workers, and business logic.
   - **Silent Exception Swallowing**: Audit `try: ... except Exception:` blocks in new/modified code so they never silently mask `AttributeError`, `TypeError`, or critical save/export/relink failures.
   - **Undo/Redo State Mutation Integrity**: Verify every project state mutation (segments, words, speakers, overrides, stories, markers, imported REAPER comments/regions) calls `_commit_project_state_change()` or `undo_stack.push()` before mutating, and refreshes `render_transcript()`, `save_project()`, and `update_window_title()`.
   - **UI Action & Callback Tracing**: Confirm every dialog button, checkbox, and context-menu action connects to a live handler with matching signatures and valid `self.main_win` / `self.parent()` methods.

2. **Edge-Case Robustness & Desktop Traps**:
   - **Cross-Platform Paths**: Case-insensitive extension checks (`.lower().endswith(...)`), `os.path.relpath()` wrapped in `try/except ValueError` for Windows cross-drive paths, and Unicode/spaces/apostrophe-safe subprocess arg vectors.
   - **Media Duration & Asynchrony**: Guard zero/VBR durations (`max(0.001, float(duration))`), check stale worker completion (`if self.audio_file != worker.source_audio: return`), guard cross-window IPC handoff claims against duplicate delivery, and disable long-running action buttons against double-click re-entrancy.
   - **Display & High-DPI**: Validate saved `QSettings` window/dialog geometry against `QGuiApplication.screens()` so windows never restore off-screen, and verify global dialog auto-fit (`ui_window_helpers.py`) & `scripts/layout_audit.py --matrix` coverage.

3. **Security & Data Safety**:
   - Path traversal guards (`Path.resolve()`, `os.path.commonpath`) on imports, project loads, and archive extractions (`.zip`, `.tar.gz`).
   - Safe `subprocess.run` / `Popen` list args (`shell=False`, `CREATE_NO_WINDOW` on Windows).
   - Client-side OAuth/token hygiene (no hardcoded secrets or leaked keys).
   - Atomic disk writes (`safe_replace` / `.tmp` + `flush()` + `os.fsync()`) for projects, caches, and settings.

4. **Performance & Resource Usage**:
   - Bounded peak envelopes, chunked decoding, and streaming FFmpeg pipes on multi-hour media.
   - Viewport-scaled LOD mipmapped waveform pyramids and bounded dirty redraws.
   - Heavy compute and file I/O kept off the Qt GUI thread in background QThreads/subprocesses.

5. **Qt / PySide6 Stability & Reliability**:
   - Thread affinity: workers communicate via signals/slots only (never touch GUI widgets directly).
   - Object parentage & lifecycle: prevent leaks and `Internal C++ object already deleted` crashes.
   - Zero-flash parenting discipline: never call `.setVisible(True)`, `.show()`, or `QFormLayout.setRowVisible(..., True)` on `parent=None` widgets before their layout is attached (enforced by `scripts/dev_check.py`).
   - Process-global environment hygiene: never mutate `os.environ["RTVS_TEST_MODE"]` or `os.environ["QT_QPA_PLATFORM"]` at module import time (or without `try/finally` restoration in in-process helpers), or opening a diagnostic/helper dialog can silently force `WA_DontShowOnScreen` / suppress `raise_()` in the live desktop app.
   - Clean `QTimer.stop()` and worker `.cancel()` / `.kill()` teardown on close events.

6. **Code Bloat, Dead Code & Asset Hygiene**:
   - Prune unused imports, orphaned functions/classes, and duplicated helpers.
   - Audit Preferences tabs for controls whose `QSettings` keys are only read by Preferences itself, and for superseded multi-layout UI branches.
   - Ensure unreferenced icons, test media, or scratch scripts are excluded from distribution builds (`build_installer.py`, `.iss`).

7. **Architectural Invariants & Packaging**:
   - Core modules (`RadioTVSegmenter.py`, `processing.py`, `ui_layout.py`) never import from `plugins/`.
   - Heavy AI/translation runtimes stay isolated to background workers/subprocesses.
   - `.archive/`, `.snapshots/`, `.git/`, and dev tests excluded from PyInstaller and Inno Setup bundles.
   - Synchronous version coherence across all version locations and N-1 `roadmap.txt` tracking.
