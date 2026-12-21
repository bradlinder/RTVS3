# RTVS3 Deep Performance & Reliability Audit Playbook

- **Workspace:** `d:\rtvs3`
- **Purpose:** Reusable, version-agnostic 4-stage deep audit workflow for catching cross-subsystem reliability, data-loss, security, deadlock, packaging, and performance bugs without saturating the main context window.

---

## Operating Rules (Token Efficiency & Safety)

1. **Read-only audit first:** Do **not** modify any workspace source files until findings are verified and the user approves fixes.
2. **Stubs & symbol index first:** Consult [`.codemaps/INDEX.md`](file:///d:/rtvs3/.codemaps/INDEX.md) and module `.pyi` stubs before targeted `read_file(StartLine, EndLine)` reads. Never ingest whole large files.
3. **Do not duplicate existing static gates:** [`scripts/dev_check.py`](file:///d:/rtvs3/scripts/dev_check.py) already enforces syntax, `.pyi` sync, orphan-window flashes, `MainWindow`/mixin contracts, `QDialog` `QThread` teardown (`closeEvent` + `reject`/`done`), `QPixmap.scaled` null guards, Windows `CREATE_NO_WINDOW`, and responsive layout/clipping checks (`scripts/layout_audit.py`). Focus on **gaps** beyond those checks.
4. **Follow [`AGENTS.md`](AGENTS.md) §7 & [`scripts/agent_rules/audit_rubric.md`](agent_rules/audit_rubric.md)** throughout.

---

## Stage 1 — Zero-Token Deterministic Python AST & Static Probes

Run a single in-memory `python -c` AST scan via PowerShell here-string (do **not** write scratch scripts to the workspace) across all production `.py` files (excluding `.git`, `.archive`, `.snapshots`, `__pycache__`, `build`, `dist`, `node_modules`, `diagnostics`, `scripts`, `tests`, `.venv`, and dev/test helper scripts) to surface candidate hotspots before launching subagents:

```powershell
@'
import ast, pathlib

skip = {'.git','.archive','.snapshots','__pycache__','build','dist','node_modules','diagnostics','scripts','tests','.venv'}
hits = {k: [] for k in (
    'ui_blocking_io','timers','qthread_defs','subprocess_sync','silent_except',
    'worker_silent_except','relpath_unguarded','raw_div','qsettings_geom',
    'unbounded_read','archive_extract','signal_bool_traps',
    'callback_before_clear','start_detached','destructive_file_ops'
)}
methods = {}
connects = []

for p in sorted(pathlib.Path('.').rglob('*.py')):
    if any(part in skip for part in p.parts) or p.name.startswith(('test_','diagnostic','bump_','sync','preview_','snapshot_','build_','roadmap_')):
        continue
    rel = p.as_posix()
    src = p.read_text(encoding='utf-8', errors='ignore')
    try:
        t = ast.parse(src)
    except Exception:
        continue
    has_qt_ui = any(x in src for x in ('QWidget','QDialog','QMainWindow'))

    valerr_guarded = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Try):
            catches_ve = any(
                h.type is None or
                (isinstance(h.type, ast.Name) and h.type.id in ('ValueError','Exception','BaseException')) or
                (isinstance(h.type, ast.Tuple) and any(isinstance(e, ast.Name) and e.id in ('ValueError','Exception','BaseException') for e in h.type.elts))
                for h in n.handlers
            )
            if catches_ve:
                for sub in ast.walk(n):
                    valerr_guarded.add(id(sub))

    for n in ast.walk(t):
        if isinstance(n, ast.ClassDef):
            bases = [ast.unparse(b) for b in n.bases]
            if any('QThread' in b for b in bases):
                hits['qthread_defs'].append(f'{rel}:{n.lineno} class {n.name}({",".join(bases)})')
        elif isinstance(n, ast.FunctionDef) and n.args.args and n.args.args[0].arg == 'self':
            if len(n.args.args) >= 2:
                num_pos = len(n.args.args)
                num_def = len(n.args.defaults)
                first_def_idx = num_pos - num_def
                arg1 = n.args.args[1].arg
                default_val = None
                if 1 >= first_def_idx:
                    default_val = ast.unparse(n.args.defaults[1 - first_def_idx])
                methods.setdefault(n.name, []).append((rel, n.lineno, arg1, default_val))
        elif isinstance(n, ast.ExceptHandler):
            if len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                if n.type is None or (isinstance(n.type, ast.Name) and n.type.id in ('Exception','BaseException')):
                    hits['silent_except'].append(f'{rel}:{n.lineno}')
                    if 'worker' in p.name.lower():
                        hits['worker_silent_except'].append(f'{rel}:{n.lineno}')
        elif isinstance(n, ast.FunctionDef) and any(tok in n.name.lower() for tok in ('finished', 'complete', 'done')):
            cb_ln = None
            clr_ln = None
            for sub in ast.walk(n):
                if isinstance(sub, ast.Call):
                    sfn = ast.unparse(sub.func)
                    if any(k in sfn for k in ('_callback', 'on_finished', 'refresh_models', '_thread_finished')):
                        cb_ln = sub.lineno if cb_ln is None else min(cb_ln, sub.lineno)
                elif isinstance(sub, ast.Assign) and isinstance(sub.value, ast.Constant) and sub.value.value is None:
                    for tgt in sub.targets:
                        st = ast.unparse(tgt)
                        if any(k in st for k in ('_process', '_thread', '_worker', 'translation_process')):
                            clr_ln = sub.lineno if clr_ln is None else max(clr_ln, sub.lineno)
            if cb_ln is not None and clr_ln is not None and cb_ln < clr_ln:
                hits['callback_before_clear'].append(f'{rel}:{n.lineno} {n.name}() callback@L{cb_ln} before clear@L{clr_ln}')
        elif isinstance(n, ast.Call):
            fn = ast.unparse(n.func)
            if isinstance(n.func, ast.Attribute) and n.func.attr == 'connect':
                if isinstance(n.func.value, ast.Attribute) and n.func.value.attr in ('triggered', 'clicked'):
                    if n.args and isinstance(n.args[0], ast.Attribute) and isinstance(n.args[0].value, ast.Name) and n.args[0].value.id == 'self':
                        connects.append((rel, n.lineno, n.func.value.attr, n.args[0].attr))
            if has_qt_ui and any(x in fn for x in ('urllib.request.urlopen','requests.get','requests.post','time.sleep','shutil.rmtree','.rglob','subprocess.run','subprocess.check_output','os.walk')):
                hits['ui_blocking_io'].append(f'{rel}:{n.lineno} {fn}')
            if any(x in fn for x in ('subprocess.run','subprocess.check_output','subprocess.call')):
                hits['subprocess_sync'].append(f'{rel}:{n.lineno} {fn}')
            if 'relpath' in fn:
                tag = 'guarded' if id(n) in valerr_guarded else 'UNGUARDED'
                hits['relpath_unguarded'].append(f'{rel}:{n.lineno} [{tag}] {fn}')
            if fn.endswith(('.restoreGeometry','.restoreState')):
                hits['qsettings_geom'].append(f'{rel}:{n.lineno} {fn}')
            if 'QTimer' in fn and ('start' in fn or fn.endswith('QTimer')):
                hits['timers'].append(f'{rel}:{n.lineno} {fn}')
            if fn.endswith(('.read_bytes','.readlines')) or (fn.endswith('.read') and not n.args):
                hits['unbounded_read'].append(f'{rel}:{n.lineno} {fn}')
            if fn.endswith(('.extractall','.extract')):
                hits['archive_extract'].append(f'{rel}:{n.lineno} {fn}')
            if 'startDetached' in fn:
                hits['start_detached'].append(f'{rel}:{n.lineno} {fn}')
            if fn.endswith(('.unlink','os.remove','shutil.rmtree')):
                hits['destructive_file_ops'].append(f'{rel}:{n.lineno} {fn}')
        elif isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Div, ast.FloorDiv)):
            r = ast.unparse(n.right)
            if any(k in r.lower() for k in ('duration','width','height','total','count','fps','rate')) and 'max(' not in r:
                hits['raw_div'].append(f'{rel}:{n.lineno} / {r}')

for rel, ln, sig, mname in connects:
    for mrel, mln, arg1, dval in methods.get(mname, []):
        if dval is None or (arg1 not in ('checked', '_checked', 'state', 'enabled')):
            hits['signal_bool_traps'].append(f'{rel}:{ln} .{sig}.connect(self.{mname}) -> {mrel}:{mln} def {mname}(self, {arg1}={dval})')

for k, v in hits.items():
    print(f'=== {k} ({len(v)}) ===')
    for x in v[:50]:
        print(' ', x)
'@ | python -
```

Also run the **Multi-Dialog Responsive Layout & Text-Clipping Matrix Audit** (`scripts/layout_audit.py`) across English & Spanish at 100% and 150% DPI scaling (plus static dialog registry & pre-autofit `resize()` verification) and check offline user-guide parity:

```powershell
python scripts/layout_audit.py --static --strict
python scripts/layout_audit.py --matrix
python scripts/sync_embedded_guides.py --check
```

---

## Stage 2 — 6 Parallel `research` Subagents (`Model="flash"`)

Launch all 6 `research` subagents **in parallel in a single turn** (`invoke_subagent(TypeName="research", Model="flash", ...)`). Pass each subagent:
- Its assigned subsystem & file list below
- Relevant Stage 1 AST hits
- A strict output budget: **max 15–20 concise bullet lines**, reporting **only** verified bugs/bottlenecks with `file:Lstart-Lend`, root cause, and concrete user impact (zero style nits or speculative padding).

1. **Agent 1 — Core Qt UI, Timeline, Playback, Dialog Auto-Fit & Undo/Redo**
   - Scope: `RadioTVSegmenter.py`, `ui_layout.py`, `ui_menus.py`, `ui_window_helpers.py`, `ui_responsive.py`, `ui_i18n.py`, `timeline_widgets.py`, `timeline_painter.py`, `timeline_overview_widget.py`, `transcript_editor.py`, `transcript_story.py`, `transcript_formatting_mixin.py`, `transcript_context_menu_mixin.py`, `story_crud_mixin.py`, `comment_widgets.py`, `playback_controller.py`, `playback_preferences.py`, `preferences_dialog.py`, `preferences_tabs_core.py`, `preferences_tabs_media.py`, `preferences_tab_daw.py`, `preferences_tab_story_builder.py`, `preferences_reset.py`, `preferences_reset_dialog.py`, `speaker_dialogs.py`, `voice_profile_dialog.py`, `voice_profile_ops_mixin.py`, `project_state_mixin.py`, `speaker_editing_mixin.py`, `shortcuts/*`.
   - Focus: Event-loop stalls, unthrottled `paintEvent`/`update()` during playback/scrubbing, quadratic loops, `QTimer` leaks on close, undo/redo state-mutation gaps (`_commit_project_state_change` / `undo_stack` / `mark_project_dirty`), off-screen `QSettings` geometry restoration without `QGuiApplication.screens()` bounds check, global `QDialog` auto-fit / `QScrollArea` wrapping regressions in `ui_window_helpers.py`, audio output hot-swap device-change races in `playback_controller.py`, shortcut scope collisions, `QAction.triggered(bool)` / `clicked(bool)` parameter traps, tuple/dict producer-consumer shape parity (e.g. 6-tuple `char_timestamp_map`), read-only View-mode formatting re-renders, and child-widget `QMenu` parentage (`self.window() or self`).

2. **Agent 2 — Media, Audio/Video, Thumbnails & AI Pipelines**
   - Scope: `media_batch.py`, `batch_dialog.py`, `processing.py`, `background_workers.py`, `thumbnail_workers.py`, `worker_asr_engines.py`, `worker_diarization_engine.py`, `worker_diarization_clustering.py`, `worker_clustering.py`, `worker_story_engine.py`, `diarization_processing.py`, `radio_tv_story_segmenter_worker.py`, `audio_normalization.py`, `audio_normalization_worker.py`, `translation.py`.
   - Focus: Multi-hour media memory growth, synchronous FFmpeg/probe/`rglob`/`rmtree` calls on the GUI thread, stale worker signal completion after project/media switch (`self.audio_file` mismatch), async completion callbacks running before `*_process`/`*_thread` handles are cleared to `None`, double-click re-entrancy races, orphaned subprocesses on cancel/close, dual-pipe `stdout`/`stderr` deadlocks, and zero-duration / VBR MP3 `ZeroDivisionError` traps.

3. **Agent 3 — Persistence, Storage Cleanup, IPC, Caches, Backup, Updater & Utility Dialogs**
   - Scope: `core_utils.py`, `project_lifecycle.py`, `project_serialization.py`, `wav_space_reclaimer.py`, `wav_space_reclaimer_dialog.py`, `audio_replacement.py`, `window_ipc.py`, `process_lifecycle.py`, `project_data_purge_dialog.py`, `cache_manager.py`, `cache_workers.py`, `remote_media_cache.py`, `backup_manager.py`, `runtime_manager.py`, `bootstrap.py`, `updater_core.py`, `updater_workers.py`, `updater_dialog.py`, `model_management.py`, `model_cleanup_dialog.py`, `model_install_workers.py`, `gpu_acceleration.py`, `benchmark.py`, `benchmark_dialog.py`, `benchmark_engine.py`, `benchmark_models.py`, `diagnostic_dialog.py`.
   - Focus: Non-atomic disk writes (writing directly without temp+fsync+replace), **destructive cleanup & relink safety** (`wav_space_reclaimer.py` / `audio_replacement.py` verifying converted FLAC integrity and atomically relinking `.rtvs`, `.rtvs-story`, and `.rpp` before unlinking any WAV, plus safe sidecar/superseded detection and revert cleanup prompts), cross-window IPC handoff claim races & stale lock cleanup (`window_ipc.py`), cross-drive `os.path.relpath`/`Path.relative_to` `ValueError` crashes on Windows, path-traversal guards on `.zip`/`.tar.gz`/`.rtvs` loads, slow network/UNC share probes, `QProcess.startDetached` tuple-unpacking / missing `cwd`, model-install workers reporting success without post-download file verification, Qt thread-affinity violations, `load_project_file()` UI-control synchronization (toolbar combos/menus matching restored `.rtvs` state), subprocess isolation for benchmark/diagnostic dialogs, and `except Exception:` blocks silently hiding save/restore/update/download failures.

4. **Agent 4 — Export Engines, REAPER Round-Trip & Lua Companion Parity**
   - Scope: `project_export.py`, `export/dialog.py`, `export/audio.py`, `export/mp3_quality.py`, `export/docx.py`, `export/pdf.py`, `export/daw.py`, `export/rpp_writer.py`, `export/subtitles.py`, `export/timeline.py`, `export/story_selector.py`, `export/reorder_dialog.py`, `export_dialogs.py`, `export_media_clipper.py`, `export_story_pipeline.py`, `reaper_bridge.py`, `reaper_bundle_paths.py`, `reaper_launcher.py`, `reaper_kb_sync.py`, `reaper_send_dialog.py`, `reaper_return_dialog.py`, `reaper_return_mapper.py`, `scripts/reaper/*.lua`, `id3_editor.py`, `id3_tags.py`.
   - Focus: Synchronous FFmpeg/clipping/PDF/DOCX/DAW export on the GUI thread, non-ASCII/space/quote/XML-special-char escaping bugs in DAW/subtitle/metadata outputs (`.rpp`, `.edl`, FCPXML, Audacity labels, SRT/VTT, DOCX/PDF), **single-folder `REAPER/` → sibling `Media/` render target & 24-bit FLAC/WAV `.rpp` config parity**, **Python ↔ Lua `schema_version: 2` contract parity** (`rtvs_reaper_return_audio.lua` regions, point markers, clip timings, and fallback `Media/` paths vs `reaper_return_mapper.py` & `reaper_return_dialog.py`), **non-zero-origin multi-story coordinate checks** (verify Story 2+ starting well past `0.0s` emits valid source-media vs item-relative timestamps and `total_duration > last_story.end` preserves trailing audio), ID3 temp-copy hygiene (never mutating source `.mp3` files in place), story-slice boundary/empty-transcript edge cases, and unclosed temp files or silent export failures.

5. **Agent 5 — Plugins & Frozen Build Packaging**
   - Scope: `plugins/manager.py`, `plugins/manager_dialog.py`, `plugins/github_dialog.py`, `plugins/installer_workers.py`, `plugins/version_utils.py`, `plugins/base.py`, `plugins/wordpress/*`, `plugins/youtube/*`, `plugins/translation/*`, `installer/build_tools/*`, `installer/pyinstaller/torch_dll_hook.py`.
   - Focus: Synchronous HTTP requests/FFmpeg/`rmtree` in Qt UI/tab initialization, missing `QThread`/`QTimer` teardown on non-`QDialog` `QWidget` tabs, plugin error swallowing, WordPress pre-flight checklist (`wp_preflight.py`) & ID3/custom-filename temp-file cleanup, `manifest.id` path traversal, PyInstaller `HIDDEN_IMPORTS`/`COLLECT_ALL_PACKAGES` gaps (including new core modules like `wav_space_reclaimer*` / `reaper_*`), and `yt_dlp_runner.py` pipe deadlocks.

6. **Agent 6 — Story Builder (`assembly/*`) & Multi-Window Handoff**
   - Scope: `assembly/model.py`, `assembly/canvas_widget.py`, `assembly/script_editor.py`, `assembly/script_ergonomics.py`, `assembly/script_formatting.py`, `assembly/streaming_player.py`, `assembly/preview_renderer.py`, `assembly/peak_slicer.py`, `assembly/exporter.py`, `assembly/reaper_sync.py`, `assembly/standard_flatten.py`, `assembly/background_worker.py`, `assembly/source_bin.py`, `assembly/trim_engine.py`, `assembly/trim_dialog.py`, `assembly/cut_pause_ops.py`, `assembly/silence_ops.py`, `assembly/speaker_relabel.py`, `assembly/audio_polish.py`, `assembly/clipboard.py`, `assembly/undo_stack.py`, `assembly/export_dialog.py`, `assembly/preferences.py`.
   - Focus: Per-keystroke or per-tick SMB/network-drive I/O (`find_missing_media`, uncached `resolve_audio_path`), blocking `wait()` on preview render cancel, direct-to-Story-Builder raw media entry & progress-view transitions, strict word-midpoint clip slicing (guarding against boundary echo words / duplicate lines across REAPER round-trips), missing imports or nonexistent `MainWindow` method calls during handoff, shortcut/focus collisions with Standard View (`Esc`, `Ctrl+F`, `Ctrl+H`, `Ctrl+B`), streaming audio buffer/hot-swap/teardown leaks in `assembly/streaming_player.py`, and undo/redo snapshot integrity.

---

## Stage 3 — Main-Model Adversarial Verification & Triage

1. For every candidate finding returned by Stages 1–2, read **only the cited `StartLine`–`EndLine` range** via `read_file` to verify it directly in the current code.
2. Discard false positives and distinguish intentional workarounds (e.g., Windows SMB/UNC fallback in `safe_replace`) from genuine defects.
3. When uncertain about subtle Qt signal/timer behavior, run a fast read-only `QT_QPA_PLATFORM=offscreen` reproduction snippet via `python -`.
4. Deduplicate and rank confirmed findings by severity, explicitly noting any conditional triggers or caveats:
   - **P0 (Crash / UI Freeze / Data Loss / Security)**
   - **P1 (Significant Performance Bottleneck or Major Reliability Bug)**
   - **P2 (Secondary Reliability / Edge-Case Trap)**
5. Identify any recurring bug class that should become a permanent static check in [`scripts/dev_check.py`](file:///d:/rtvs3/scripts/dev_check.py).

---

## Stage 4 — Report & Approval Gate

1. Present a concise, prioritized report (or save a full audit report artifact if >15 findings) with clickable `file:///d:/rtvs3/...#L...` links, concrete user impact, and a proposed remediation plan.
2. **One bug per row:** Never bundle multiple distinct defects into a single table row so no sub-item can be silently dropped during remediation.
3. **Stop and wait for user approval** before editing any files.

---

## Stage 5 — Whole-Class Remediation & Closure Gate (After Approval)

When implementing approved fixes, enforce these rules so fixes are complete rather than partial:

1. **Whole-Class Sibling Sweep:** Before closing any finding, grep/inspect the entire file and sibling entrypoints for every occurrence of the same bug class (e.g., *every* `self._entries` access in `remote_media_cache.py`, *every* `AssemblyClip(...)` constructor in `assembly/trim_engine.py`, *both* `build_installer.py` and `installer/build_tools/packaging.py` for bundled files) and fix all of them together.
2. **No Silent `except Exception: pass` on New Guards:** Never wrap newly added post-download, contract, or rollback verification logic in a silent `except Exception: pass` that can mask typos or signature mismatches.
3. **Targeted Regression Test Per Fix:** Every P0/P1 fix must include a focused unit/offscreen test exercising the exact failing code path (not just compiling the file).
4. **Promote Recurring Bug Classes to `scripts/static_wiring_audits.py`:** If a defect class can be caught deterministically via AST (missing imports, nonexistent Qt methods, shortcut ID mismatches, packaging parity, `getattr(main_win, ...)` contracts), add it to `check_static_reliability_invariants()` in `scripts/static_wiring_audits.py` so `scripts/dev_check.py` blocks regressions in <1s.
5. **Post-Audit Closure Recommendation (Diff-Scoped Check, Not a Full Re-Audit):** Once all approved remediation waves from a full audit are complete, proactively recommend (and ask before running):
   - A **diff-scoped regression review** inspecting *only* the files/hunks changed during remediation for secondary regressions (e.g., overly tight guards skipping saves/refreshes, altered return shapes, or changed signal/slot teardown ordering).
   - Running the full automated gates (`python scripts/dev_check.py` and `python test_runner.py --quiet --all`) plus a brief live desktop smoke test of core workflows.
   - Deferring any full cold-start second audit until after a major new subsystem lands or right before promoting a release to `verified-stable`.

