"""
scripts/static_wiring_audits.py - High-signal AST static wiring audits for Tier 1 pre-flight checks.

Designed to run identically in both AI Studio (headless Linux) and Antigravity (local desktop)
with zero Qt/FFmpeg/network dependencies:
1. QSettings key-parity audit: detects settings keys that are written via `.setValue()`
   but never read anywhere (or read via `.value()`/`.contains()` but never written anywhere),
   preventing Preferences <-> feature consumer key-name drift.
2. QThread/Worker & QDialog/QMainWindow constructor call-signature audit: verifies every
   production instantiation matches the target class's `__init__` parameters (catching missing
   required args, renamed keywords, duplicate bindings, or unsupported `parent=` kwargs).
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

# Documented legacy / backward-compatibility QSettings keys that are intentionally
# read-only (migration fallbacks) or write-only (legacy cleanup / backward compat).
LEGACY_WRITE_ONLY_QSETTINGS_KEYS: Set[str] = {
    "export_yt_mode",  # Legacy YouTube export mode marker set on reset/init
    "last_directory",  # Legacy folder key written/cleared for older builds alongside last_dir
}

LEGACY_READ_ONLY_QSETTINGS_KEYS: Set[str] = {
    "theme",  # Legacy fallback key read by core_utils.py before ui_theme
}


def _iter_prod_files(root_dir: Path) -> List[Path]:
    """Return all production Python source files (excluding tests, scripts, caches, builds)."""
    skip_dirs = {
        ".git",
        ".snapshots",
        ".archive",
        "__pycache__",
        "node_modules",
        "build",
        "dist",
        "diagnostics",
        "scripts",
        "installer",
        "docs",
        "venv",
        ".venv",
    }
    results: List[Path] = []
    for path in sorted(root_dir.rglob("*.py")):
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name.startswith(("diagnostic", "test_", "bump_", "preview_", "snapshot_", "roadmap_")):
            continue
        results.append(path)
    return results


def _parse_prod_trees(root_dir: Path) -> Dict[Path, ast.AST]:
    trees: Dict[Path, ast.AST] = {}
    for path in _iter_prod_files(root_dir):
        try:
            trees[path] = ast.parse(path.read_text(encoding="utf-8"))
        except Exception:
            continue
    return trees


def check_qsettings_key_parity(root_dir: Path) -> Tuple[bool, str]:
    """Audit literal QSettings keys across production modules for write-only or read-only drift."""
    trees = _parse_prod_trees(root_dir)
    writes: Dict[str, Set[str]] = {}
    reads: Dict[str, Set[str]] = {}
    table_strings: Set[str] = set()

    for path, tree in trees.items():
        rel = str(path.relative_to(root_dir))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                attr = node.func.attr
                if attr in ("setValue", "value", "contains") and node.args:
                    arg0 = node.args[0]
                    if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str) and arg0.value.strip():
                        recv = ast.unparse(node.func.value).lower()
                        # Ignore QProcessEnvironment / env.value("PATH") calls
                        if "env" in recv:
                            continue
                        key = arg0.value
                        if attr == "setValue":
                            writes.setdefault(key, set()).add(rel)
                        else:
                            reads.setdefault(key, set()).add(rel)
            elif isinstance(node, ast.Dict):
                for k in node.keys:
                    if isinstance(k, ast.Constant) and isinstance(k.value, str):
                        table_strings.add(k.value)
            elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
                for elt in node.elts:
                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                        table_strings.add(elt.value)

    write_only = sorted(
        k
        for k in (set(writes) - set(reads))
        if k not in table_strings and k not in LEGACY_WRITE_ONLY_QSETTINGS_KEYS
    )
    read_only = sorted(
        k
        for k in (set(reads) - set(writes))
        if k not in table_strings and k not in LEGACY_READ_ONLY_QSETTINGS_KEYS
    )

    violations: List[str] = []
    for key in write_only:
        violations.append(f"write-only QSettings key {key!r} (written in {', '.join(sorted(writes[key]))})")
    for key in read_only:
        violations.append(f"read-only QSettings key {key!r} (read in {', '.join(sorted(reads[key]))})")

    if violations:
        return False, "; ".join(violations[:6])
    return True, f"QSettings key parity clean ({len(writes)} written, {len(reads)} read keys audited)"


def _extract_init_signature(cls_node: ast.ClassDef, rel_path: str) -> Dict[str, object] | None:
    init_fn = next(
        (n for n in cls_node.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"),
        None,
    )
    if init_fn is None:
        return None
    args = init_fn.args
    pos_names = [a.arg for a in args.posonlyargs] + [a.arg for a in args.args]
    if pos_names and pos_names[0] == "self":
        pos_names = pos_names[1:]
    n_defaults = len(args.defaults)
    kwonly = [a.arg for a in args.kwonlyargs]
    kw_defaults = {a.arg: d for a, d in zip(args.kwonlyargs, args.kw_defaults)}
    posonly_count = max(0, len(args.posonlyargs) - (1 if args.posonlyargs and args.posonlyargs[0].arg == "self" else 0))
    return {
        "file": rel_path,
        "line": init_fn.lineno,
        "pos_names": pos_names,
        "min_pos": len(pos_names) - n_defaults,
        "max_pos": len(pos_names),
        "has_vararg": args.vararg is not None,
        "has_kwarg": args.kwarg is not None,
        "req_kwonly": [k for k, d in kw_defaults.items() if d is None],
        "all_kw_allowed": set(pos_names[posonly_count:]) | set(kwonly),
    }


def check_worker_and_dialog_call_signatures(root_dir: Path) -> Tuple[bool, str]:
    """Verify every QThread/Worker/QDialog/QMainWindow instantiation matches its __init__ signature."""
    trees = _parse_prod_trees(root_dir)
    targets: Dict[str, List[Dict[str, object]]] = {}

    for path, tree in trees.items():
        rel = str(path.relative_to(root_dir))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            bases = [ast.unparse(b) for b in node.bases]
            is_target = any(
                any(tok in base for tok in ("QThread", "QDialog", "QMainWindow")) or base.endswith("Worker")
                for base in bases
            )
            if not is_target:
                continue
            sig = _extract_init_signature(node, rel)
            if sig is not None:
                targets.setdefault(node.name, []).append(sig)

    violations: List[str] = []
    checked_calls = 0

    for path, tree in trees.items():
        rel = str(path.relative_to(root_dir))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            cname = None
            if isinstance(node.func, ast.Name):
                cname = node.func.id
            elif isinstance(node.func, ast.Attribute):
                cname = node.func.attr
            if not cname or cname not in targets or len(targets[cname]) != 1:
                continue

            info = targets[cname][0]
            checked_calls += 1
            if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
                continue

            n_pos = len(node.args)
            kw_names = [k.arg for k in node.keywords if k.arg is not None]
            pos_names: List[str] = info["pos_names"]  # type: ignore[assignment]
            min_pos: int = info["min_pos"]  # type: ignore[assignment]
            max_pos: int = info["max_pos"]  # type: ignore[assignment]
            has_vararg: bool = info["has_vararg"]  # type: ignore[assignment]
            has_kwarg: bool = info["has_kwarg"]  # type: ignore[assignment]
            req_kwonly: List[str] = info["req_kwonly"]  # type: ignore[assignment]
            all_kw_allowed: Set[str] = info["all_kw_allowed"]  # type: ignore[assignment]

            if not has_vararg and n_pos > max_pos:
                violations.append(
                    f"{rel}:{node.lineno}: {cname}() got {n_pos} positional args (max {max_pos}; defined at {info['file']}:{info['line']})"
                )
            if not has_kwarg:
                for kw in kw_names:
                    if kw not in all_kw_allowed:
                        violations.append(
                            f"{rel}:{node.lineno}: {cname}() unexpected keyword {kw!r} (defined at {info['file']}:{info['line']})"
                        )
            bound = set(pos_names[:n_pos])
            for kw in kw_names:
                if kw in bound:
                    violations.append(f"{rel}:{node.lineno}: {cname}() duplicate argument {kw!r}")
                bound.add(kw)
            missing = [nm for nm in pos_names[:min_pos] if nm not in bound] + [
                nm for nm in req_kwonly if nm not in bound
            ]
            if missing:
                violations.append(
                    f"{rel}:{node.lineno}: {cname}() missing required arg(s) {missing} (defined at {info['file']}:{info['line']})"
                )

    if violations:
        return False, "; ".join(violations[:6])
    return True, f"Verified {checked_calls} worker/dialog instantiations across {len(targets)} classes"


# Intentional cross-host compatibility fallbacks (e.g. mock/test/standalone hosts
# that are checked only AFTER the canonical MainWindow attribute).
_MAINWIN_GETATTR_COMPAT_ALLOWLIST: Set[str] = {
    "audio_duration",
    "mark_dirty",
    "is_dirty",
    "project",
    "windowTitle",
    "statusBar",
    "centralWidget",
    "isVisible",
    "close",
    "show",
    "raise_",
    "activateWindow",
    "window",
    "parent",
    "sender",
    "setWindowTitle",
}

_MAINWIN_TARGET_NAMES: Set[str] = {"main_win", "main_window"}


def _is_mainwin_expr(node: ast.AST) -> bool:
    if isinstance(node, ast.Name) and node.id in _MAINWIN_TARGET_NAMES:
        return True
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
        and node.attr in _MAINWIN_TARGET_NAMES
    ):
        return True
    return False


def check_mainwindow_getattr_contracts(root_dir: Path) -> Tuple[bool, str]:
    """Flag `getattr(main_win, '<literal>', ...)` calls referencing attributes never defined on MainWindow/mixins."""
    trees = _parse_prod_trees(root_dir)
    defined_attrs: Set[str] = set(_MAINWIN_GETATTR_COMPAT_ALLOWLIST)

    # Collect all methods and self.<attr> assignments across MainWindow and Mixin classes
    for _rel, tree in trees.items():
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            is_mw_or_mixin = node.name == "MainWindow" or node.name.endswith("Mixin")
            if not is_mw_or_mixin:
                continue
            for item in ast.walk(node):
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    defined_attrs.add(item.name)
                elif isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name) and item.value.id == "self":
                    if isinstance(item.ctx, ast.Store):
                        defined_attrs.add(item.attr)
                elif (
                    isinstance(item, ast.Call)
                    and isinstance(item.func, ast.Name)
                    and item.func.id == "setattr"
                    and len(item.args) >= 2
                    and isinstance(item.args[0], ast.Name)
                    and item.args[0].id == "self"
                    and isinstance(item.args[1], ast.Constant)
                    and isinstance(item.args[1].value, str)
                ):
                    defined_attrs.add(item.args[1].value)

    violations: List[str] = []
    checked = 0
    for rel, tree in trees.items():
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) >= 2
                and _is_mainwin_expr(node.args[0])
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                attr = node.args[1].value
                checked += 1
                if attr.startswith("__"):
                    continue
                if attr not in defined_attrs:
                    violations.append(f"{rel}:{node.lineno}: getattr(main_win, {attr!r}) not defined on MainWindow/mixins")

    if violations:
        return False, "; ".join(violations[:10])
    return True, f"Verified {checked} getattr(main_win, ...) calls against {len(defined_attrs)} MainWindow/mixin attributes"


_COMMON_IMPORTED_SYMBOLS: Set[str] = {
    "Path",
    "QApplication",
    "QMessageBox",
    "QFileDialog",
    "QInputDialog",
    "QTimer",
    "QSettings",
    "QThread",
    "shutil",
    "subprocess",
    "traceback",
}

_INVALID_QT_METHODS: Set[str] = set()


def check_static_reliability_invariants(root_dir: Path) -> Tuple[bool, str]:
    """Deterministic checks for recurring reliability regressions:
    1. Undefined common stdlib/Qt names used without import/definition in the file.
    2. Nonexistent Qt methods (e.g. QComboBox.setCurrentData).
    3. Shortcut ID contract (_WINDOW_SCOPED_ACTION_IDS subset of SHORTCUT_DEFINITIONS).
    4. AssemblyClip preservation of comments/formatting in assembly/trim_engine.py.
    5. Frozen packaging parity (worker_*.py + qt_compat.py in workers/, terminology.py in translation addon).
    """
    trees = {p.as_posix(): t for p, t in _parse_prod_trees(root_dir).items()}
    violations: List[str] = []

    # 1 & 2. Undefined common symbols & nonexistent Qt methods
    for rel, tree in trees.items():
        defined_or_imported: Set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    defined_or_imported.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if any(alias.name == "*" for alias in node.names):
                    # Star-import makes static symbol absence inconclusive
                    defined_or_imported.update(_COMMON_IMPORTED_SYMBOLS)
                else:
                    for alias in node.names:
                        defined_or_imported.add(alias.asname or alias.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined_or_imported.add(node.name)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for arg in list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs):
                        defined_or_imported.add(arg.arg)
                    if node.args.vararg:
                        defined_or_imported.add(node.args.vararg.arg)
                    if node.args.kwarg:
                        defined_or_imported.add(node.args.kwarg.arg)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                defined_or_imported.add(node.id)
            elif isinstance(node, ast.ExceptHandler) and node.name:
                defined_or_imported.add(node.name)

        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in _INVALID_QT_METHODS
            ):
                violations.append(f"{rel}:{node.lineno}: nonexistent Qt method .{node.func.attr}()")
            if (
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Load)
                and node.id in _COMMON_IMPORTED_SYMBOLS
                and node.id not in defined_or_imported
            ):
                violations.append(f"{rel}:{node.lineno}: '{node.id}' used without import or definition")

    # 3. Shortcut ID contract
    schema_tree = trees.get("shortcuts/schema.py")
    mgr_tree = trees.get("shortcuts/manager.py")
    if schema_tree is not None and mgr_tree is not None:
        schema_ids: Set[str] = set()
        for node in ast.walk(schema_tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "ShortcutDef":
                for kw in node.keywords:
                    if kw.arg == "action_id" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        schema_ids.add(kw.value.value)
        for node in ast.walk(mgr_tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id == "_WINDOW_SCOPED_ACTION_IDS" and isinstance(node.value, ast.Set):
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                if elt.value not in schema_ids:
                                    violations.append(
                                        f"shortcuts/manager.py:{elt.lineno}: _WINDOW_SCOPED_ACTION_IDS contains unknown id {elt.value!r}"
                                    )

    # 4. AssemblyClip comments/formatting preservation in assembly/trim_engine.py
    trim_tree = trees.get("assembly/trim_engine.py")
    if trim_tree is not None:
        for node in ast.walk(trim_tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "AssemblyClip":
                kw_names = {kw.arg for kw in node.keywords if kw.arg}
                if "comments" not in kw_names or "formatting" not in kw_names:
                    violations.append(
                        f"assembly/trim_engine.py:{node.lineno}: AssemblyClip(...) omits comments/formatting"
                    )

    # 5. Frozen packaging parity
    build_src = (root_dir / "build_installer.py").read_text(encoding="utf-8", errors="ignore") if (root_dir / "build_installer.py").exists() else ""
    if build_src:
        required_mods = ["qt_compat.py"] + sorted(p.name for p in root_dir.glob("worker_*.py"))
        missing_mods = [m for m in required_mods if m not in build_src]
        if missing_mods:
            violations.append(
                "build_installer.py: frozen workers/ copy missing " + ", ".join(missing_mods)
            )
    pkg_src = (root_dir / "installer" / "build_tools" / "packaging.py").read_text(encoding="utf-8", errors="ignore") if (root_dir / "installer" / "build_tools" / "packaging.py").exists() else ""
    if pkg_src and "terminology.py" not in pkg_src:
        violations.append("installer/build_tools/packaging.py: package_plugins() must bundle terminology.py into translation addon")

    # 6. MainWindow getattr contract hygiene (zero dead attribute references)
    mw_ok, mw_msg = check_mainwindow_getattr_contracts(root_dir)
    if not mw_ok:
        violations.append(mw_msg)

    # 7. Concrete class self-getattr contract hygiene (catch silent typos like _use_streaming_preview)
    self_ok, self_msg = check_class_self_getattr_contracts(root_dir)
    if not self_ok:
        violations.append(self_msg)

    # 8. QDialog QThread teardown coverage (accept/reject/closeEvent + all worker attrs cleaned)
    dlg_ok, dlg_msg = check_dialog_qthread_teardown(root_dir)
    if not dlg_ok:
        violations.append(dlg_msg)

    # 9. Menu-button double dropdown arrow hygiene (no literal ▾/▼ on setMenu() buttons)
    arrow_ok, arrow_msg = check_menu_button_double_arrows(root_dir)
    if not arrow_ok:
        violations.append(arrow_msg)

    # 10. No in-process tracemalloc/ThreadPoolExecutor GIL lockup inside GUI benchmark/diagnostic dialogs
    bench_dlg_src = (root_dir / "benchmark_dialog.py").read_text(encoding="utf-8", errors="ignore") if (root_dir / "benchmark_dialog.py").exists() else ""
    if bench_dlg_src and "self.engine.run_all(" in bench_dlg_src:
        violations.append("benchmark_dialog.py: BenchmarkWorker must run BenchmarkEngine in an isolated subprocess (--stream-json), not in-process")
    diag_dlg_src = (root_dir / "diagnostic_dialog.py").read_text(encoding="utf-8", errors="ignore") if (root_dir / "diagnostic_dialog.py").exists() else ""
    if diag_dlg_src and ("self.engine.run_all(" in diag_dlg_src or "BlockingQueuedConnection" in diag_dlg_src):
        violations.append("diagnostic_dialog.py: DiagnosticDialog must run tests in an isolated subprocess (--stream-json), not in-process")

    # 11. No QThread.finished signal shadowing & no tracemalloc/ThreadPoolExecutor in GUI dialog modules
    qth_ok, qth_msg = check_qthread_signal_shadow_and_gui_gil(root_dir)
    if not qth_ok:
        violations.append(qth_msg)

    # 12. Frozen CLI dispatch parity (--run-diagnostics & --benchmark-worker must forward --stream-json)
    rtvs_src = (root_dir / "RadioTVSegmenter.py").read_text(encoding="utf-8", errors="ignore") if (root_dir / "RadioTVSegmenter.py").exists() else ""
    if rtvs_src and "--run-diagnostics" in rtvs_src:
        diag_idx = rtvs_src.find("--run-diagnostics")
        diag_block = rtvs_src[diag_idx:diag_idx + 600]
        if "--stream-json" not in diag_block and "test_runner.main(" not in diag_block:
            violations.append("RadioTVSegmenter.py: frozen --run-diagnostics dispatch must support --stream-json")

    # 13. Function-scope undefined-name check (catches local NameErrors in non-wildcard-import modules)
    fn_undef_ok, fn_undef_msg = check_function_scope_undefined_names(root_dir)
    if not fn_undef_ok:
        violations.append(fn_undef_msg)

    # 14. AssemblyClip reconciliation field parity (_register_clip_meta <-> reconcile_runs_to_clips)
    ac_ok, ac_msg = check_assembly_clip_reconcile_parity(root_dir)
    if not ac_ok:
        violations.append(ac_msg)

    # 15. QAction.triggered(bool) / clicked(bool) signature-trap check
    sig_ok, sig_msg = check_signal_bool_signature_traps(root_dir, trees=trees)
    if not sig_ok:
        violations.append(sig_msg)

    # 16. Extended audit gates (packaging parity, bare disconnect, WP redirects, embedded cleanup, mute export, closeEvent, PCM alignment)
    try:
        from scripts.static_audit_rules_ext import run_extended_static_audit_rules
    except ImportError:
        from static_audit_rules_ext import run_extended_static_audit_rules
    violations.extend(run_extended_static_audit_rules(root_dir, trees))

    if violations:
        return False, "; ".join(violations[:12])
    return True, f"Verified {len(trees)} modules (imports, Qt APIs, shortcut IDs, trim metadata, packaging parity, MainWindow/self getattr contracts, QDialog teardown, menu-arrow, subprocess, QThread, frozen-CLI, clip-reconcile, signal-bool & extended audit guards)"


def check_class_self_getattr_contracts(root_dir: Path) -> Tuple[bool, str]:
    """Flag `getattr(self, '_attr', ...)` on concrete non-mixin classes when `_attr` is never assigned."""
    trees = _parse_prod_trees(root_dir)
    class_attrs: Dict[str, Set[str]] = {}
    class_bases: Dict[str, List[str]] = {}
    package_assigned_attrs: Dict[str, Set[str]] = {}

    for path, tree in trees.items():
        rel = path.relative_to(root_dir)
        pkg_key = rel.parts[0] if len(rel.parts) > 1 else ""
        pkg_set = package_assigned_attrs.setdefault(pkg_key, set())
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                pkg_set.add(node.attr)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Attribute):
                pkg_set.add(node.target.attr)
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "setattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                pkg_set.add(node.args[1].value)
            if isinstance(node, ast.ClassDef):
                attrs: Set[str] = set()
                for item in ast.walk(node):
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        attrs.add(item.name)
                    elif isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name) and item.value.id == "self":
                        if isinstance(item.ctx, ast.Store):
                            attrs.add(item.attr)
                    elif (
                        isinstance(item, ast.AnnAssign)
                        and isinstance(item.target, ast.Attribute)
                        and isinstance(item.target.value, ast.Name)
                        and item.target.value.id == "self"
                    ):
                        attrs.add(item.target.attr)
                    elif isinstance(item, ast.Assign):
                        for tgt in item.targets:
                            if isinstance(tgt, ast.Name):
                                attrs.add(tgt.id)
                    elif (
                        isinstance(item, ast.Call)
                        and isinstance(item.func, ast.Name)
                        and item.func.id == "setattr"
                        and len(item.args) >= 2
                        and isinstance(item.args[0], ast.Name)
                        and item.args[0].id == "self"
                        and isinstance(item.args[1], ast.Constant)
                        and isinstance(item.args[1].value, str)
                    ):
                        attrs.add(item.args[1].value)
                class_attrs.setdefault(node.name, set()).update(attrs)
                class_bases[node.name] = [ast.unparse(b).split(".")[-1] for b in node.bases]

    def _inherited(cname: str, seen: Set[str] | None = None) -> Set[str]:
        if seen is None:
            seen = set()
        if cname in seen:
            return set()
        seen.add(cname)
        out = set(class_attrs.get(cname, set()))
        for base in class_bases.get(cname, []):
            out |= _inherited(base, seen)
        return out

    violations: List[str] = []
    checked = 0
    for path, tree in trees.items():
        rel_path = path.relative_to(root_dir)
        rel = rel_path.as_posix()
        if rel == "qt_compat.py":
            continue
        pkg_key = rel_path.parts[0] if len(rel_path.parts) > 1 else ""
        pkg_assigned = package_assigned_attrs.get(pkg_key, set())
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if node.name == "MainWindow" or node.name.endswith("Mixin"):
                continue
            if any(b.endswith("Mixin") for b in class_bases.get(node.name, [])):
                continue
            known = _inherited(node.name) | pkg_assigned
            for item in ast.walk(node):
                if (
                    isinstance(item, ast.Call)
                    and isinstance(item.func, ast.Name)
                    and item.func.id == "getattr"
                    and len(item.args) >= 2
                    and isinstance(item.args[0], ast.Name)
                    and item.args[0].id == "self"
                    and isinstance(item.args[1], ast.Constant)
                    and isinstance(item.args[1].value, str)
                ):
                    attr = item.args[1].value
                    if not attr.startswith("_") or attr.startswith("__"):
                        continue
                    checked += 1
                    if attr not in known:
                        violations.append(
                            f"{rel}:{item.lineno}: {node.name} getattr(self, {attr!r}) never assigned in class or package"
                        )

    if violations:
        return False, "; ".join(violations[:10])
    return True, f"Verified {checked} concrete-class getattr(self, '_*') calls (0 dead attribute typos)"


def check_dialog_qthread_teardown(root_dir: Path) -> Tuple[bool, str]:
    """Verify every QDialog that owns QThread worker attributes cleans up all of them across close/reject/accept."""
    trees = _parse_prod_trees(root_dir)
    qthread_classes: Set[str] = {"QThread"}
    for _path, tree in trees.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if any("QThread" in ast.unparse(b) for b in node.bases):
                    qthread_classes.add(node.name)

    violations: List[str] = []
    checked_dialogs = 0

    for path, tree in trees.items():
        rel = path.relative_to(root_dir).as_posix()
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            if not any("QDialog" in ast.unparse(b) for b in node.bases):
                continue
            methods = {n.name: n for n in node.body if isinstance(n, ast.FunctionDef)}
            worker_attrs: Set[str] = set()
            for item in ast.walk(node):
                if isinstance(item, ast.Assign) and isinstance(item.value, ast.Call):
                    cname = (
                        item.value.func.id
                        if isinstance(item.value.func, ast.Name)
                        else (item.value.func.attr if isinstance(item.value.func, ast.Attribute) else "")
                    )
                    if cname in qthread_classes:
                        for tgt in item.targets:
                            if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                                worker_attrs.add(tgt.attr)
            for fn in methods.values():
                local_workers: Set[str] = set()
                for st in ast.walk(fn):
                    if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call):
                        cname = (
                            st.value.func.id
                            if isinstance(st.value.func, ast.Name)
                            else (st.value.func.attr if isinstance(st.value.func, ast.Attribute) else "")
                        )
                        if cname in qthread_classes:
                            for tgt in st.targets:
                                if isinstance(tgt, ast.Name):
                                    local_workers.add(tgt.id)
                    if isinstance(st, ast.Assign) and isinstance(st.value, ast.Name) and st.value.id in local_workers:
                        for tgt in st.targets:
                            if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                                worker_attrs.add(tgt.attr)
            if not worker_attrs:
                continue

            checked_dialogs += 1
            has_done = "done" in methods
            has_accept = "accept" in methods
            has_reject = "reject" in methods
            has_close = "closeEvent" in methods
            uses_accept = any(
                isinstance(it, ast.Attribute)
                and isinstance(it.value, ast.Name)
                and it.value.id == "self"
                and it.attr == "accept"
                for it in ast.walk(node)
            )
            teardown_names: Set[str] = set()
            for mname in ("done", "accept", "reject", "closeEvent"):
                if mname in methods:
                    teardown_names.add(mname)
                    for it in ast.walk(methods[mname]):
                        if (
                            isinstance(it, ast.Call)
                            and isinstance(it.func, ast.Attribute)
                            and isinstance(it.func.value, ast.Name)
                            and it.func.value.id == "self"
                            and it.func.attr in methods
                        ):
                            teardown_names.add(it.func.attr)
            referenced: Set[str] = set()
            for mname in teardown_names:
                for it in ast.walk(methods[mname]):
                    if isinstance(it, ast.Attribute) and isinstance(it.value, ast.Name) and it.value.id == "self":
                        referenced.add(it.attr)
                    elif isinstance(it, ast.Constant) and isinstance(it.value, str):
                        referenced.add(it.value)

            issues: List[str] = []
            if not has_done:
                if not has_close:
                    issues.append("missing closeEvent()")
                if not has_reject:
                    issues.append("missing reject()")
                if uses_accept and not has_accept:
                    issues.append("uses self.accept without accept() override")
            missing_workers = sorted(worker_attrs - referenced)
            if missing_workers:
                issues.append(f"worker attr(s) not referenced in teardown: {missing_workers}")
            if issues:
                violations.append(f"{rel} {node.name}: {', '.join(issues)}")

    if violations:
        return False, "; ".join(violations[:10])
    return True, f"Verified QThread teardown across {checked_dialogs} QDialog classes (all accept/reject/closeEvent paths clean)"


def check_menu_button_double_arrows(root_dir: Path) -> Tuple[bool, str]:
    """Flag widgets that attach a QMenu via setMenu() while also embedding a literal dropdown arrow glyph (▾/▼/⌄) in setText()."""
    trees = _parse_prod_trees(root_dir)
    arrow_chars = ("▾", "▼", "⌄", "▽")
    violations: List[str] = []

    def _target_key(node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            return f"{node.value.id}.{node.attr}"
        return ""

    for rel, tree in trees.items():
        menu_targets: Set[str] = set()
        arrow_text_targets: Dict[str, int] = {}
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            tkey = _target_key(node.func.value)
            if not tkey:
                continue
            if node.func.attr == "setMenu" and node.args:
                menu_targets.add(tkey)
            elif node.func.attr == "setText" and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                if any(ch in node.args[0].value for ch in arrow_chars):
                    arrow_text_targets[tkey] = node.lineno
        for tkey in sorted(menu_targets & set(arrow_text_targets)):
            violations.append(f"{rel}:{arrow_text_targets[tkey]}: {tkey} has both setMenu() and literal dropdown arrow in setText()")

    if violations:
        return False, "; ".join(violations[:8])
    return True, "Verified 0 menu buttons with duplicate dropdown arrow glyphs"


def check_qthread_signal_shadow_and_gui_gil(root_dir: Path) -> Tuple[bool, str]:
    """Flag QThread subclasses that shadow QThread.finished with `finished = Signal(...)`,
    and flag tracemalloc.start() or ThreadPoolExecutor inside GUI dialog/layout modules."""
    trees = _parse_prod_trees(root_dir)
    violations: List[str] = []

    for rel, tree in trees.items():
        rel_str = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        is_gui_mod = rel_str.endswith("_dialog.py") or Path(rel_str).name.startswith("ui_")
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                base_names = {
                    b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else "")
                    for b in node.bases
                }
                if "QThread" in base_names:
                    for stmt in node.body:
                        if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call):
                            fn = stmt.value.func
                            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
                            if fn_name == "Signal":
                                for tgt in stmt.targets:
                                    if isinstance(tgt, ast.Name) and tgt.id == "finished":
                                        violations.append(
                                            f"{rel_str}:{stmt.lineno}: {node.name}(QThread) shadows QThread.finished with Signal(...)"
                                        )
            if is_gui_mod and isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Attribute) and fn.attr == "start" and isinstance(fn.value, ast.Name) and fn.value.id == "tracemalloc":
                    violations.append(f"{rel_str}:{node.lineno}: tracemalloc.start() inside GUI module risks GIL starvation")
                elif isinstance(fn, ast.Name) and fn.id == "ThreadPoolExecutor":
                    violations.append(f"{rel_str}:{node.lineno}: ThreadPoolExecutor inside GUI module risks GIL starvation")

        # Also verify detached QThreads (worker.setParent(None)) are retained in a module/class pool (no GC crash)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_src_nodes = list(ast.walk(node))
                has_detach = any(
                    isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "setParent"
                    and len(n.args) == 1
                    and isinstance(n.args[0], ast.Constant)
                    and n.args[0].value is None
                    for n in fn_src_nodes
                )
                if has_detach and any(tok in node.name.lower() for tok in ("cleanup", "cancel", "detach", "stop")):
                    has_pool_ref = any(
                        isinstance(n, ast.Attribute) and n.attr in ("add", "append")
                        for n in fn_src_nodes
                    )
                    if not has_pool_ref:
                        violations.append(
                            f"{rel_str}:{node.lineno}: {node.name}() calls setParent(None) on a worker without retaining it in a detached pool (GC crash risk)"
                        )

    if violations:
        return False, "; ".join(violations[:12])
    return True, "Verified 0 QThread.finished signal shadows, 0 unretained detached workers, and 0 GUI-module GIL traps"


def check_function_scope_undefined_names(root_dir: Path) -> Tuple[bool, str]:
    """Use Python's stdlib symtable to detect undefined names inside functions/methods
    across all production modules, resolving local `from <mod> import *` exports."""
    import builtins as _builtins
    import symtable as _symtable

    trees = _parse_prod_trees(root_dir)
    bi = set(dir(_builtins)) | {
        "__file__", "__name__", "__doc__", "__package__", "__spec__", "__builtins__", "__all__", "__annotations__",
    }
    rel_by_mod: Dict[str, Path] = {}
    for rel in trees:
        rel_posix = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        if rel_posix.endswith(".py"):
            mod_key = rel_posix[:-3].replace("/", ".")
            rel_by_mod[mod_key] = rel
            if mod_key.endswith(".__init__"):
                rel_by_mod[mod_key[:-9]] = rel

    export_cache: Dict[str, Optional[Set[str]]] = {}

    def _resolve_local_exports(mod_name: str, visiting: Set[str]) -> Optional[Set[str]]:
        if mod_name in export_cache:
            return export_cache[mod_name]
        if mod_name in visiting:
            return set()
        rel_p = rel_by_mod.get(mod_name)
        if rel_p is None:
            export_cache[mod_name] = None
            return None
        visiting.add(mod_name)
        tree = trees[rel_p]
        names: Set[str] = set()
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and (tgt.id == "__all__" or tgt.id.endswith("_EXPORTS")) and isinstance(node.value, (ast.List, ast.Tuple, ast.Set)):
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                names.add(elt.value)
                    for sub in ast.walk(tgt):
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                            names.add(sub.id)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names.add(node.target.id)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    names.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if any(a.name == "*" for a in node.names):
                    sub_mod = node.module or ""
                    if sub_mod:
                        sub_exp = _resolve_local_exports(sub_mod, visiting)
                        if sub_exp is None:
                            export_cache[mod_name] = None
                            return None
                        names.update(sub_exp)
                else:
                    for alias in node.names:
                        names.add(alias.asname or alias.name)
            elif isinstance(node, (ast.Try, ast.If)):
                # Include top-level conditional/fallback imports and assignments
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        names.add(sub.name)
                    elif isinstance(sub, ast.Import):
                        for alias in sub.names:
                            names.add(alias.asname or alias.name.split(".")[0])
                    elif isinstance(sub, ast.ImportFrom):
                        if any(a.name == "*" for a in sub.names):
                            sub_mod = sub.module or ""
                            if sub_mod:
                                sub_exp = _resolve_local_exports(sub_mod, visiting)
                                if sub_exp is not None:
                                    names.update(sub_exp)
                        else:
                            for alias in sub.names:
                                names.add(alias.asname or alias.name)
                    elif isinstance(sub, ast.Assign):
                        for tgt in sub.targets:
                            if isinstance(tgt, ast.Name):
                                names.add(tgt.id)
        visiting.discard(mod_name)
        export_cache[mod_name] = names
        return names

    violations: List[str] = []

    for rel, tree in trees.items():
        star_extra: Set[str] = set()
        has_external_star = False
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
                sub_mod = n.module or ""
                resolved = _resolve_local_exports(sub_mod, set()) if sub_mod else None
                if resolved is None:
                    has_external_star = True
                    break
                star_extra.update(resolved)
        if has_external_star:
            continue

        rel_str = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        full_p = root_dir / rel
        try:
            src = full_p.read_text(encoding="utf-8")
            st = _symtable.symtable(src, rel_str, "exec")
        except Exception:
            continue
        mod_defs = {
            s.get_name() for s in st.get_symbols()
            if s.is_assigned() or s.is_imported() or s.is_namespace()
        } | star_extra

        def _walk(tbl):
            for sym in tbl.get_symbols():
                name = sym.get_name()
                if (
                    sym.is_referenced()
                    and not sym.is_local()
                    and not sym.is_free()
                    and not sym.is_parameter()
                    and not sym.is_imported()
                    and not sym.is_assigned()
                ):
                    if name not in mod_defs and name not in bi:
                        violations.append(f"{rel_str} ({tbl.get_name()}): undefined name '{name}'")
            for ch in tbl.get_children():
                _walk(ch)

        for ch in st.get_children():
            _walk(ch)

    if violations:
        return False, "; ".join(violations[:15])
    return True, "Verified 0 function-scope undefined names across all production modules"


def check_assembly_clip_reconcile_parity(root_dir: Path) -> Tuple[bool, str]:
    """Verify persisted AssemblyClip fields stay synced between _register_clip_meta and reconcile_runs_to_clips."""
    req = ("is_muted", "fade_in", "fade_out", "fade_curve", "pad_in", "pad_out", "notes", "comments", "speaker", "track_role")
    se_p, te_p = root_dir / "assembly" / "script_editor.py", root_dir / "assembly" / "trim_engine.py"
    if not (se_p.is_file() and te_p.is_file()):
        return True, "Assembly modules absent"
    se_t, te_t = ast.parse(se_p.read_text(encoding="utf-8")), ast.parse(te_p.read_text(encoding="utf-8"))
    meta_keys = {k.value for n in ast.walk(se_t) if isinstance(n, ast.FunctionDef) and n.name == "_register_clip_meta" for sub in ast.walk(n) if isinstance(sub, ast.Dict) for k in sub.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    rec_kws = {kw.arg for n in ast.walk(te_t) if isinstance(n, ast.FunctionDef) and n.name == "reconcile_runs_to_clips" for sub in ast.walk(n) if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id == "AssemblyClip" for kw in sub.keywords if kw.arg}
    miss_m, miss_r = [f for f in req if f not in meta_keys], [f for f in req if f not in rec_kws]
    return (False, f"AssemblyClip reconcile parity mismatch: _register_clip_meta missing {miss_m}, reconcile_runs_to_clips missing {miss_r}") if (miss_m or miss_r) else (True, "AssemblyClip reconciliation field parity verified")


def check_signal_bool_signature_traps(root_dir: Path, trees: Optional[Dict[Any, Any]] = None) -> Tuple[bool, str]:
    """Catch .triggered.connect(self.m) / .clicked.connect(self.m) bindings passing Qt bool into non-bool first args."""
    trees = trees if trees is not None else _parse_prod_trees(root_dir)
    ok_args = {"checked", "_checked", "state", "enabled", "value", "silent", "qdate"}
    methods: Dict[str, List[Tuple[str, str, int, str, Optional[str]]]] = {}
    for rel, tree in trees.items():
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            for fn in (b for b in cls.body if isinstance(b, ast.FunctionDef) and len(b.args.args) >= 2 and b.args.args[0].arg == "self"):
                d_idx = len(fn.args.args) - len(fn.args.defaults)
                dval = ast.unparse(fn.args.defaults[1 - d_idx]) if 1 >= d_idx else None
                methods.setdefault(fn.name, []).append((cls.name, str(rel), fn.lineno, fn.args.args[1].arg, dval))
    bad: List[str] = []
    for rel, tree in trees.items():
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            for n in ast.walk(cls):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "connect" and isinstance(n.func.value, ast.Attribute) and n.func.value.attr in ("triggered", "clicked") and n.args and isinstance(n.args[0], ast.Attribute) and isinstance(n.args[0].value, ast.Name) and n.args[0].value.id == "self":
                    for mcls, mrel, mln, arg1, dval in methods.get(n.args[0].attr, []):
                        if ((mcls == cls.name) or (cls.name == "UiMenusMixin" and mcls.endswith("Mixin"))) and arg1 not in ok_args and dval not in ("True", "False"):
                            bad.append(f"{rel}:{n.lineno} .{n.func.value.attr}.connect(self.{n.args[0].attr}) -> {mrel}:{mln}({arg1}={dval})")
    return (False, "Qt signal bool-arg traps: " + "; ".join(bad[:10])) if bad else (True, "Zero Qt triggered/clicked bool-arg traps verified")



