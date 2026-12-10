# Agent Reference: Modularity, Monolith Splits & Model-Tier Workflows (On-Demand)

Read this file when decomposing large modules, adding new submodules, troubleshooting repeated regressions, or running under local/small-context models.

## 1. Single Responsibility & Desktop Domain Separation
Every Python source file must have one primary domain. Incompatible domains must **not** be co-located:
1. **UI Presentation & Interaction** (`ui/`, `*_dialog.py`, `*_widgets.py`): Qt widgets, dialogs, paint events, layouts. Never run heavy compute, DSP/FFmpeg, AI inference, or background thread loops here.
2. **Background Worker Coordination** (`workers/`, `*_worker.py`): `QThread` lifecycle, progress signals, cancellation. Never directly touch GUI widgets (signals/slots only).
3. **Headless Processing & Engine Logic** (`processing/`, `audio/`, `engine/`): Decoding, DSP, VAD, ASR, diarization, translation, timeline math. 100% headless (zero PySide6 GUI dependencies).
4. **Data Models, State & Serialization** (`models/`, `export/formats/`, `project_lifecycle.py`): Dataclasses, schemas, undo snapshots, export format writers.

**Prohibited Domain Collisions**:
- UI widgets + headless audio/processing engines in one file.
- UI dialogs + background `QThread` worker classes in one file.
- UI dialogs + large data model entities (>400 lines) in one file.
- Worker coordination + heavy direct engine computation in one file.
- >2 distinct complex top-level dialogs in one file.

## 2. File Length Targets & Legacy Monolith Policy
- **Cohesion supersedes raw line count**, but Python files should target **<800 lines** and must not exceed **1,000 lines**.
- **Prefer new submodules** (`export/formats/`, `processing/engine/`, `ui/dialogs/`) over appending to large files.
- **Zero-Breakage Facade Re-exports**: When splitting a file, keep the original filename as a thin facade re-exporting public classes/functions so callers, plugins, and `test_runner.py` remain 100% compatible.
- **Opportunistic "Extract-the-Slice" Policy (for 1,500+ line grandfathered monoliths)**:
  - **When to shrink**: When implementing a meaningful feature inside a 1,500+ line legacy file (`assembly/canvas_widget.py`, `assembly/script_editor.py`, `plugins/wordpress/client.py`, `export/dialog.py`, `media_batch.py`, `project_lifecycle.py`), carve out **only the self-contained slice you are modifying** behind the original facade.
  - **When NOT to shrink**: Never turn a 5–20 line bug fix into a multi-file refactor; do not split cohesive 1,000–1,150 line single-purpose files with no domain collision; do not touch stable plumbing (`prs_shared.py`, `processing.py`, `timeline_widgets.py`) unless the task requires it.
- **Opportunistic Dead-Code Pruning**: Prune confirmed dead paths and duplicate helpers in-place rather than relocating them. Do not rewrite the `QMainWindow` mixin architecture, `qt_compat.py`, or build a generic declarative Qt form wrapper.
- **Tooling**:
  - `python scripts/modular_audit.py --check-srp [file]`
  - `python scripts/modular_audit.py --suggest <file>` (AST decomposition blueprint for files >=850 lines)
  - `python scripts/modular_audit.py --audit` / `--budget-guard`

## 3. Model-Tier Routing, Stubs & Two-Strike Escalation
- **Local / Small-Context Models (Qwen, DeepSeek, Ollama/LM Studio)**: Run `python scripts/task_router.py "<query>"` first, consult `.codemaps/INDEX.md` or `python scripts/generate_symbol_index.py --outline <file>`, inspect `.pyi` stubs for >800-line modules, and read targeted line ranges.
- **Frontier Cloud Models**: May read whole modules directly for macro call-graph/Qt event-loop comprehension, while keeping edits surgical (`replace_file_content` / `multi_replace_file_content`) rather than full-file rewrites.
- **Research Subagents**: For 3+ module explorations or cross-subsystem traces (where subagents are supported), delegate to a `research` subagent so only a concise findings summary enters main context.
- **Two-Strike Escalation for Bug Fixes**:
  - Strikes 1–2: targeted slice inspection and minimal diffs.
  - Strike 3 (if tests fail or regress twice): immediately broaden scope — grep all call sites, inspect parent classes/signal wiring/lifecycle handlers, and trace cross-cutting state.
- **`.pyi` Stub & Symbol Index Sync**:
  - After changing public interfaces on >800-line modules: `python scripts/generate_pyi_stubs.py --file <path>`.
  - During release bumps/audits: `python scripts/generate_pyi_stubs.py --all` and `python scripts/generate_symbol_index.py` (check with `--check`).
- **Log Noise & Compaction**:
  - Pipe massive raw tracebacks through `scripts/log_summary.py` for concise root-cause summaries.
  - Recommend `/compact` after major milestones, around 15–20 turns, or before large refactors/audits.
