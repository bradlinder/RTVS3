# AI Studio & Antigravity Project Instructions

## 1. App Purpose & Zero-Dependency Web Preview (CRITICAL)
- The real application is a native **Python / PySide6 (Qt) desktop suite**. The AI Studio Node container on port 3000 exists solely to serve the **zero-dependency version inspector** (`node server.js`, built-in `node:http`, synced with `prs_shared.py`).
- **STRICT PROHIBITION**: NEVER install `vite`, `react`, `react-dom`, `@vitejs/plugin-react`, or run `npm install`; NEVER scaffold `/src/App.tsx`, `vite.config.ts`, or replace `server.js` / `package.json` with a web app.
- **Recovery**: If `server.js` or `package.json` is missing/corrupted, run `python preview_manager.py --restore` (recovers in <0.1s).

## 2. Version Bumps, Local-Only Git, Snapshots & Roadmap Sync
- **Incremental Point Releases**: Bump the patch version (e.g. `3.12.89-beta` -> `3.12.90-beta`, single-dot semantic strings only) on every core app bug fix, update, or feature enhancement (skip for pure roadmap/doc notes).
- **Single-Command Version Sync**: Run `python bump_version.py <version>` (or `--patch`) to synchronously update `core_utils.py`, `prs_shared.py`, `RadioTVSegmenter.py`, `updater.py`, `build_installer.py`, `installer/Windows/RadioTVStorySegmenter.iss`, `transcript_story.py`, `package.json`, `metadata.json`, and `index.html` (version strings ONLY; never alter `"dev": "node server.js"`).
  - **Lazy Catch-Up Plugin Manifests (`plugins/*/manifest.json`)**: Do NOT bump untouched plugins. When a plugin *is* modified, sync its `manifest.json` `version` to the active `PROJECT_VERSION`.
- **Local Commits Only (No Auto Push)**: NEVER run `git push`, push release tags, or trigger remote GitHub Actions workflows unless explicitly instructed in that exact turn.
- **Real-Time N-1 Sliding Window (`roadmap.txt` & `CHANGELOG.md`)**:
  - Record every code/packaging change immediately in `roadmap.txt` and `CHANGELOG.md`.
  - Retain only the active release ($N$) and immediate predecessor ($N-1$) in `roadmap.txt`; archive older `CHANGELOG.md` entries to `CHANGELOG_ARCHIVE.md`.
  - Annotate roadmap items with `[x]` (completed), `[-]` (in-progress), and `[ ]` (planned).
- **Snapshots & Verified Stable**:
  - Revert via `python snapshot_manager.py --restore stable` (or `<name>`), then `python preview_manager.py --sync` + `lint_applet` & `compile_applet`. Create via `--create <name> --stable`.
  - Whenever asked to mark a build/release as stable, **explicitly ask**: *"Would you like to mark this as 'verified-stable' to set it apart from automatic designations?"* and record it in snapshot metadata.

## 3. Pre-Completion Verification & Three-Tier Testing
Before finishing code changes:
- Run `python scripts/dev_check.py` (or targeted `py_compile` on modified modules + `python preview_manager.py --sync` + `lint_applet` & `compile_applet`).
- **Three-Tier Diagnostic Discipline** (never run `--all` on routine turns):
  1. **Tier 1 (Targeted)**: `python test_runner.py --quiet --filter "<keyword>"` (~0.1–1s).
  2. **Tier 2 (Change-Aware)**: `python test_runner.py --quiet` (or `--changed`, ~1–3s) before commits.
  3. **Tier 3 (Full Suite)**: `python test_runner.py --quiet --all` — reserved for release audits, packaging, or explicit request.
- **Early Stop on Harness Limitations**: If a test fails solely due to headless environment limits or missing mock shims (`qt_compat.py`) rather than an app bug, STOP and report the limitation instead of burning turns patching test stubs.

## 4. Architecture, Modularity & Shared-Plumbing Safety
- **Core Invariants (`ARCHITECTURE.md`)**: Core modules must NEVER import from `plugins/`; heavy translation runtimes stay isolated inside `plugins/translation/`; speaker diarization uses `wespeakerruntime` as primary ONNX embedding engine.
- **Modularity & SRP**: Keep Python files single-domain (<800 lines target, <=1,000 lines max); never co-locate UI widgets/dialogs with DSP/AI engines or `QThread` worker loops. Prefer creating submodules behind zero-breakage facade re-exports. When modifying 1,500+ line legacy monoliths for real features, extract only the slice you touch (never turn 5–20 line bug fixes into refactors). See `scripts/agent_rules/modularity_and_workflows.md` for full rules.
- **Blast-Radius & Prove-Before-Deleting**:
  - Before editing shared plumbing (shortcuts, `eventFilter`, focus/mode switching, multi-window handoffs, `QProcess`/`QThread` lifecycle, `QUndoStack`, `.rtvs` serialization), briefly call out shared code paths, regression risks, and live verification plan.
  - Never delete an existing shortcut, event filter, or lifecycle handler as "redundant" by static inspection alone — prove the replacement fires across every workspace context first.
  - **Async Cleanup & Post-Conditions**: Clear active process/thread handles (`self.translation_process = None`, etc.) *before* invoking completion callbacks/UI refreshes. Download/setup/export workers must verify target output exists on disk before emitting success (no silent `except Exception: pass`).
  - **Zero-Flash Parenting**: Never call `.setVisible(True)`, `.show()`, or `QFormLayout.setRowVisible(..., True)` on `parent=None` widgets before attaching their layout.
  - **Qt Signal & Embedded-Widget Lifecycle**: Wrap `QAction.triggered` / `QPushButton.clicked` connections in `lambda _checked=False:` whenever the slot's first parameter is an optional non-boolean; never call bare `worker.finished.disconnect()` (disconnect only the specific UI slot so `thread.quit` stays connected); propagate `.cleanup()` / `.close()` from host `QDialog`s (`done()`/`closeEvent()`) to embedded `QWidget` tabs/pages owning `QThread`s/`QTimer`s; and reset `self._is_closing = False` before any `event.ignore()` in `closeEvent()`.
  - **Packaging & `AssemblyClip` Field Parity**: Register any new lazily imported local module or `PySide6.Qt*` submodule in `installer/build_tools/config.py` (`HIDDEN_IMPORTS` / `PYSIDE6_USED_SUBMODULES`); keep persisted `AssemblyClip` fields synced across `StoryScriptDocumentEdit._register_clip_meta()`, `reconcile_runs_to_clips()`, and `assembly/exporter.py`.
  - **HTTP Redirect & Subprocess Pipe Safety**: In `WordPressClient`, route HTTP calls through `_get_request()` / `_post_request()` / `_post_multipart()` (never bare `requests.get`/`post` with `allow_redirects=True`); align raw subprocess PCM pipe reads to sample width (`int16` = 2 bytes, `float32` = 4 bytes) before `np.frombuffer()`.
  - **Terminal-Sink Verification**: Whenever adding a UI input, Show Profile option, preference, or export metadata field, trace it all the way to its terminal sink (outgoing HTTP payload, FFmpeg args, or written file) and assert that terminal output in a unit test—not just an intermediate in-memory dict. When retiring or consolidating a feature or layout, delete its obsolete Preferences controls, dead `QSettings` keys, and legacy UI branches in the same commit.

## 5. Interaction Protocol, One-Time Scope & Scratch Scripts
- **Consultation Before Action**: When the user asks an exploratory question, asks for an opinion, or compares options/UI placement (e.g. *"Should we..."*, *"Which option..."*, *"Would it make more sense..."*), provide your analysis and recommendation, then **STOP** — do not edit code until explicitly instructed to proceed.
- **One-Time Command Scope**: Turn-specific commands (`git push`, build scripts, `--all` tests, snapshot restores) apply strictly to that single turn; never carry them forward automatically.
- **Ephemeral Scripts**: After creating/using any one-off scratch script, explicitly ask the user whether to **delete** it or **archive** it into `.archive/` (git-ignored and excluded from installers).

## 6. UI, Copy, Bilingual i18n & Documentation Discipline
- **No Unrequested Icons or Emojis**: Do not add decorative icons/emojis to tabs, buttons, titles, menus, headers, group boxes, or cards unless explicitly requested.
- **Real Screenshots Only**: NEVER put AI-generated images, mockups, or synthetic visuals in `README.md`, `docs/guides/`, or any documentation. Capture live PySide6 screenshots in Antigravity (`docs/images/`); in headless AI Studio, ask the user if they want to provide a real screenshot.
- **Three-Tier Docs**: Tier 1 (minor bug fixes/refactors) -> `CHANGELOG.md` + `roadmap.txt` only; Tier 2 (new user-facing features or renamed dialogs/menus) -> update both EN & ES guides in `docs/guides/` & `docs/guides/es/`, index any new guide in `docs/README.md` + `UserGuideDialog.GUIDE_CATALOG` (`title_es`), and run `python scripts/sync_embedded_guides.py`; Tier 3 (major releases) -> full manual audit.
- **Bilingual EN/ES UI**: Every new/modified user-visible string needs a collision-free `EN -> ES` entry in `ui_i18n.py`, and new dialogs must call `ui_i18n.localize_widget_tree(dialog, ui_i18n.get_ui_language(parent))`. Keep UI language strictly decoupled from transcription/translation defaults. Verify both `--lang en` and `--lang es` in Antigravity `scripts/layout_audit.py`.
- **Plain-Language User Copy**: Keep `CHANGELOG.md`, release notes, UI tooltips/labels, User Guides, and System Bench `DiagnosticItem` titles/messages strictly user-facing — NO audit wave/phase/milestone/option labels (`Wave 4A`, `P0`, `Option A`), `.py` filenames, Qt class names, or raw method names. Mark purely developer/structural checks `dev_only=True` and preserve `DiagnosticEngine._TEST_METHOD_ALIASES` when renaming visible diagnostic titles. (Keep technical traceability in `roadmap.txt`, `docs/audit/`, `ARCHITECTURE.md`, and git commits.)

## 7. On-Demand Reference Guides (Read Only When Triggered)
- **Codebase Audits / Bug & Stability Sweeps**: Read [`scripts/agent_rules/audit_rubric.md`](scripts/agent_rules/audit_rubric.md).
  - **Antigravity**: Always **ask first** whether to run the 4-stage deep audit playbook (`scripts/perf_reliability_audit_playbook.md`) or a quick targeted check.
  - **AI Studio (Headless)**: Never offer or run the 4-stage playbook; run only the headless static audit subset (`scripts/dev_check.py` static checks, `scripts/modular_audit.py --check-srp`, Stage 1 AST probes, and pure-Python logic/security inspection).
- **Large Refactors, Monolith Splits, `.pyi` Stubs, Local-Model Routing & Compaction**: Read [`scripts/agent_rules/modularity_and_workflows.md`](scripts/agent_rules/modularity_and_workflows.md).
