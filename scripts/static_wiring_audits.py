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
