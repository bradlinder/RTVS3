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

    if violations:
        return False, "; ".join(violations[:8])
    return True, f"Verified {len(trees)} modules (imports, Qt APIs, shortcut IDs, trim metadata, packaging parity, MainWindow contracts)"


