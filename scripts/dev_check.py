"""
scripts/dev_check.py - Ultra-Fast Pre-Flight Development & AI Safety Gate

Executes an 18-pillar verification sweep covering syntax, `.pyi` stubs, preview sync,
modular/SRP budgets, Qt orphan-window & signal hygiene, Windows/archive/pipe safety,
QSettings & constructor call-signature parity, static reliability invariants, embedded
EN/ES user guide parity, live offscreen Qt E2E/layout audits, and Tier 2 regression tests.

Use this script:
  - Before committing or merging any AI task branch into dev
  - As a local Git pre-commit hook
  - As the final validation gate in agent workflows
"""

from __future__ import annotations

import ast
import os
import py_compile
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def check_syntax() -> Tuple[bool, str]:
    """Compiles all tracked python files in root and scripts."""
    errors = []
    py_files = list(ROOT_DIR.glob("*.py")) + list((ROOT_DIR / "scripts").glob("*.py"))
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except Exception as e:
            errors.append(f"{pf.name}: {e}")
    if errors:
        return False, f"{len(errors)} syntax error(s): " + "; ".join(errors[:3])
    return True, f"Verified {len(py_files)} files"


def check_typing_stubs() -> Tuple[bool, str]:
    """Verifies interface stubs for modules exceeding 800 lines."""
    cmd = [sys.executable, str(ROOT_DIR / "scripts" / "generate_pyi_stubs.py"), "--check"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        return False, "Typing stubs out of sync. Run: python scripts/generate_pyi_stubs.py --all"
    return True, "All large module .pyi stubs synchronized"


def check_preview_sync() -> Tuple[bool, str]:
    """Ensures zero-dependency preview files match prs_shared.py."""
    cmd = [sys.executable, str(ROOT_DIR / "preview_manager.py"), "--sync"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        return False, f"Preview sync failed: {res.stderr.strip() or res.stdout.strip()}"
    return True, "Zero-dependency preview state verified"


def check_modular_budget() -> Tuple[bool, str]:
    """Guards against new monolithic files exceeding the 1,000 line ceiling."""
    # Known legacy modules grandfathered pending roadmap modularization (must have .pyi stubs)
    GRANDFATHERED = {
        "prs_shared.py", "processing.py",
        "media_batch.py", "voice_profile_dialog.py",
        "runtime_manager.py",
        "ui_layout.py",
        "plugins/wordpress/client.py", "export/dialog.py"
    }
    
    new_violations = []
    for py_file in ROOT_DIR.rglob("*.py"):
        rel = py_file.relative_to(ROOT_DIR).as_posix()
        if any(part in rel.split("/") for part in [".git", "node_modules", "dist", "build", ".archive", ".snapshots", "__pycache__"]):
            continue
        if rel in GRANDFATHERED or rel.replace("\\", "/") in GRANDFATHERED:
            continue
        try:
            line_count = len(py_file.read_text(encoding="utf-8", errors="ignore").splitlines())
            if line_count > 1000:
                new_violations.append(f"{rel} ({line_count} lines)")
        except Exception:
            pass

    if new_violations:
        return False, f"New modules exceed 1k line budget: {', '.join(new_violations[:3])}"

    # Verify Single Responsibility & Domain Separation
    srp_cmd = [sys.executable, str(ROOT_DIR / "scripts" / "modular_audit.py"), "--check-srp"]
    srp_res = subprocess.run(srp_cmd, capture_output=True, text=True, cwd=str(ROOT_DIR))
    if srp_res.returncode != 0:
        return False, "Single Responsibility violation detected. Run: python scripts/modular_audit.py --check-srp"

    return True, f"Budget & SRP compliant (0 new files >1,000 lines; 150+ single-purpose modules)"


_QT_WIDGET_CTORS = {
    "QWidget", "QLabel", "QPushButton", "QLineEdit", "QComboBox", "QCheckBox",
    "QRadioButton", "QSpinBox", "QDoubleSpinBox", "QGroupBox", "QFrame",
    "QTextEdit", "QPlainTextEdit", "QSlider", "QListWidget", "QTableWidget",
    "QTabWidget", "QScrollArea", "QSplitter", "QProgressBar",
}
_QT_LAYOUT_CTORS = {"QVBoxLayout", "QHBoxLayout", "QFormLayout", "QGridLayout"}
_WIDGET_TEXT_ARG_CTORS = {"QLabel", "QPushButton", "QCheckBox", "QRadioButton", "QGroupBox", "QLineEdit"}


def _ctor_has_explicit_parent(call_node: ast.Call, cname: str) -> bool:
    """Return True if a Qt widget constructor call passes an explicit parent argument."""
    for kw in call_node.keywords:
        if kw.arg == "parent":
            return not (isinstance(kw.value, ast.Constant) and kw.value.value is None)
    if cname in _WIDGET_TEXT_ARG_CTORS:
        # e.g. QPushButton("Text", self) has >=2 positional args; QLineEdit(self) has 1 non-str arg
        if len(call_node.args) >= 2:
            return True
        if len(call_node.args) == 1 and isinstance(call_node.args[0], ast.Name) and call_node.args[0].id in {"self", "parent", "dialog", "dlg"}:
            return True
        return False
    # QWidget(self), QComboBox(self), QSpinBox(self), etc.
    if len(call_node.args) >= 1:
        a0 = call_node.args[0]
        if not (isinstance(a0, ast.Constant) and a0.value is None):
            return True
    return False


def _is_literal_false_visibility(call_node: ast.Call, attr: str) -> bool:
    if attr == "setVisible" and call_node.args:
        return isinstance(call_node.args[0], ast.Constant) and call_node.args[0].value is False
    if attr == "setRowVisible" and len(call_node.args) >= 2:
        return isinstance(call_node.args[1], ast.Constant) and call_node.args[1].value is False
    return False


def _iter_direct_nodes(stmts: list[ast.stmt]):
    """Yield AST nodes inside *stmts* without descending into nested def/class definitions."""
    stack = [
        s for s in stmts
        if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    while stack:
        node = stack.pop(0)
        yield node
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            stack.append(child)


def check_qt_orphan_widget_flashes(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static AST guard: flag setVisible(non-False) / setRowVisible(..., non-False) on unparented
    widgets before their containing layout is attached to a parent widget or layout."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    skip_dirs = {".git", ".snapshots", ".archive", "build", "dist", "tests", "diagnostics", "scripts", "__pycache__", ".venv", "node_modules"}
    violations: List[str] = []
    scanned = 0

    for py_file in sorted(base.rglob("*.py")):
        rel = py_file.relative_to(base).as_posix()
        parts = rel.split("/")
        if any(part in skip_dirs for part in parts):
            continue
        if py_file.name.startswith("diagnostic") or py_file.name.startswith("test_"):
            continue
        try:
            src = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(src, filename=str(py_file))
        except Exception:
            continue
        scanned += 1

        # Map function/method names -> set of target expressions they call setVisible(non-False) / setRowVisible on
        helper_vis_targets: dict[str, set[str]] = {}
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            targets: set[str] = set()
            for node in ast.walk(fn):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    attr = node.func.attr
                    if attr in ("setVisible", "setRowVisible") and not _is_literal_false_visibility(node, attr):
                        try:
                            targets.add(ast.unparse(node.func.value))
                        except Exception:
                            pass
            if targets:
                helper_vis_targets[fn.name] = targets

        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            unparented_widgets: dict[str, int] = {}
            unparented_layouts: dict[str, int] = {}
            layout_widgets: dict[str, str] = {}
            layout_attached: dict[str, int] = {}
            parented_added: dict[str, int] = {}
            direct_vis_calls: list[tuple[int, str, str]] = []
            direct_helper_calls: list[tuple[int, str]] = []

            for node in _iter_direct_nodes(fn.body):
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                    cname = getattr(node.value.func, "id", None) or getattr(node.value.func, "attr", None)
                    if cname in _QT_LAYOUT_CTORS and len(node.value.args) == 0:
                        for t in node.targets:
                            if isinstance(t, ast.Name):
                                unparented_layouts[t.id] = node.lineno
                    elif cname in _QT_WIDGET_CTORS and not _ctor_has_explicit_parent(node.value, cname):
                        for t in node.targets:
                            try:
                                unparented_widgets[ast.unparse(t)] = node.lineno
                            except Exception:
                                pass
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute):
                        attr = node.func.attr
                        if attr in ("addWidget", "add_widget", "addRow", "setWidget", "addTab"):
                            owner = node.func.value.id if isinstance(node.func.value, ast.Name) else None
                            if owner in unparented_layouts:
                                for arg in node.args:
                                    try:
                                        expr = ast.unparse(arg)
                                        if expr in unparented_widgets:
                                            layout_widgets[expr] = owner
                                    except Exception:
                                        pass
                            else:
                                for arg in node.args:
                                    try:
                                        expr = ast.unparse(arg)
                                        if expr in unparented_widgets:
                                            parented_added[expr] = min(parented_added.get(expr, 10**9), node.lineno)
                                    except Exception:
                                        pass
                        elif attr in ("addLayout", "add_layout", "setLayout") and node.args:
                            arg0 = node.args[0]
                            if isinstance(arg0, ast.Name) and arg0.id in unparented_layouts:
                                layout_attached[arg0.id] = min(layout_attached.get(arg0.id, 10**9), node.lineno)
                        elif attr in ("setVisible", "setRowVisible") and not _is_literal_false_visibility(node, attr):
                            try:
                                direct_vis_calls.append((node.lineno, attr, ast.unparse(node.func.value)))
                            except Exception:
                                pass
                        elif attr in helper_vis_targets and attr != fn.name:
                            direct_helper_calls.append((node.lineno, attr))
                    elif isinstance(node.func, ast.Name) and node.func.id in helper_vis_targets and node.func.id != fn.name:
                        direct_helper_calls.append((node.lineno, node.func.id))

            for lineno, attr, target_expr in direct_vis_calls:
                if attr == "setRowVisible" and target_expr in unparented_layouts:
                    att = layout_attached.get(target_expr, 10**9)
                    if lineno < att:
                        violations.append(f"{rel}:{lineno} ({fn.name}) {target_expr}.setRowVisible before attach at L{att}")
                elif attr == "setVisible" and target_expr in unparented_widgets:
                    if target_expr in parented_added and parented_added[target_expr] < lineno:
                        continue
                    lname = layout_widgets.get(target_expr)
                    att = layout_attached.get(lname, 10**9) if lname else 10**9
                    if lineno < att:
                        violations.append(f"{rel}:{lineno} ({fn.name}) unparented {target_expr}.setVisible before attach")

            for lineno, hname in direct_helper_calls:
                for target_expr in helper_vis_targets.get(hname, set()):
                    if target_expr in unparented_layouts and lineno < layout_attached.get(target_expr, 10**9):
                        violations.append(f"{rel}:{lineno} ({fn.name}) {hname}() touches unattached layout {target_expr}")
                    elif target_expr in unparented_widgets:
                        if target_expr in parented_added and parented_added[target_expr] < lineno:
                            continue
                        lname = layout_widgets.get(target_expr)
                        att = layout_attached.get(lname, 10**9) if lname else 10**9
                        if lineno < att:
                            violations.append(f"{rel}:{lineno} ({fn.name}) {hname}() shows unparented {target_expr} before attach")

    if violations:
        return False, f"{len(violations)} orphan-window flash risk(s): " + "; ".join(violations[:3])
    return True, f"Scanned {scanned} modules (0 pre-attach orphan widget flashes)"


def _iter_prod_py_files(root_dir: Path) -> List[Path]:
    skip = {".git", ".snapshots", ".archive", "__pycache__", "node_modules", "build", "dist", ".venv", "diagnostics", "scripts", "tests", "installer"}
    out: List[Path] = []
    for p in sorted(root_dir.rglob("*.py")):
        if any(part in skip for part in p.parts):
            continue
        if p.name.startswith(("diagnostic", "test_", "bump_", "sync", "preview_", "snapshot_", "build_", "roadmap_")):
            continue
        out.append(p)
    return out


def check_mainwindow_contracts(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static contract guard: verify MainWindow mixin self.<method>() and main_window/app/owner calls exist."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))
    from RadioTVSegmenter import MainWindow

    mw_attrs = set(dir(MainWindow))
    mixin_files: List[Tuple[str, Path]] = []
    for cls in MainWindow.__mro__:
        mod = getattr(cls, "__module__", "")
        if mod and mod != "builtins":
            p = base / (mod.replace(".", "/") + ".py")
            if p.is_file():
                mixin_files.append((cls.__name__, p))
                try:
                    tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
                    for n in ast.walk(tree):
                        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self" and isinstance(n.ctx, ast.Store):
                            mw_attrs.add(n.attr)
                        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "setattr" and len(n.args) >= 2:
                            if isinstance(n.args[0], ast.Name) and n.args[0].id == "self" and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str):
                                mw_attrs.add(n.args[1].value)
                except Exception:
                    pass

    qapp_allow = {"exec", "processEvents", "instance", "quit", "topLevelWidgets", "primaryScreen", "clipboard", "setPalette", "setStyleSheet", "setFont"}
    legacy_allow: set[tuple[str, str]] = set()
    violations: List[str] = []

    for cname, p in mixin_files:
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        rel = p.relative_to(base).as_posix()
        for cls_node in tree.body:
            if isinstance(cls_node, ast.ClassDef) and cls_node.name == cname:
                for n in ast.walk(cls_node):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                        if isinstance(n.func.value, ast.Name) and n.func.value.id == "self":
                            attr = n.func.attr
                            if attr not in mw_attrs and (rel, attr) not in legacy_allow:
                                violations.append(f"{rel}:{n.lineno} ({cname}) self.{attr}()")

    for p in _iter_prod_py_files(base):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        rel = p.relative_to(base).as_posix()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                try:
                    target = ast.unparse(n.func.value)
                except Exception:
                    continue
                if target in ("main_window", "self.main_window", "self.app", "self.owner", "self.main_win"):
                    attr = n.func.attr
                    if attr not in mw_attrs and attr not in qapp_allow and (rel, attr) not in legacy_allow:
                        violations.append(f"{rel}:{n.lineno} {target}.{attr}()")

    if violations:
        return False, f"{len(violations)} missing MainWindow contract call(s): " + "; ".join(violations[:4])
    return True, f"Verified {len(mixin_files)} mixins & all cross-module MainWindow calls"


def check_qt_safety_hygiene(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static guard: QDialog QThread teardown, QPixmap.scaled, QWidget reject/done, and triggered(bool) traps."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    violations: List[str] = []
    files = _iter_prod_py_files(base)
    methods_by_name: dict[str, list[tuple[str, int, str, str | None, str]]] = {}
    connects: list[tuple[str, int, str, str]] = []

    for p in files:
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(base).as_posix()
        for idx, line in enumerate(text.splitlines(), 1):
            if "QPixmap(" in line and ".scaled(" in line:
                violations.append(f"{rel}:{idx} inline QPixmap(...).scaled() without isNull() check")
        try:
            tree = ast.parse(text)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                seg = ast.get_source_segment(text, node) or ""
                if any(b == "QDialog" or b.endswith(".QDialog") for b in bases):
                    if ".start()" in seg and ("Worker" in seg or "QThread" in seg):
                        methods = {n.name for n in node.body if isinstance(n, ast.FunctionDef)}
                        if not ("closeEvent" in methods and ("reject" in methods or "done" in methods)):
                            violations.append(f"{rel}:{node.lineno} {node.name} missing closeEvent+reject/done worker teardown")
                elif any(b == "QWidget" or b.endswith(".QWidget") for b in bases):
                    if "super().reject(" in seg or "super().done(" in seg:
                        violations.append(f"{rel}:{node.lineno} QWidget {node.name} illegally calls super().reject/done()")
            elif isinstance(node, ast.FunctionDef) and node.args.args and node.args.args[0].arg == "self":
                if len(node.args.args) >= 2:
                    num_pos = len(node.args.args)
                    first_def_idx = num_pos - len(node.args.defaults)
                    arg1 = node.args.args[1].arg
                    dval = ast.unparse(node.args.defaults[1 - first_def_idx]) if 1 >= first_def_idx else None
                    fseg = ast.get_source_segment(text, node) or ""
                    methods_by_name.setdefault(node.name, []).append((rel, node.lineno, arg1, dval, fseg))
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "connect":
                if isinstance(node.func.value, ast.Attribute) and node.func.value.attr in ("triggered", "clicked"):
                    if node.args and isinstance(node.args[0], ast.Attribute) and isinstance(node.args[0].value, ast.Name) and node.args[0].value.id == "self":
                        connects.append((rel, node.lineno, node.func.value.attr, node.args[0].attr))

    for rel, ln, sig, mname in connects:
        for _mrel, _mln, arg1, dval, fseg in methods_by_name.get(mname, []):
            if dval == "True" and arg1 not in ("checked", "_checked", "state", "enabled") and f"isinstance({arg1}, bool)" not in fseg:
                violations.append(f"{rel}:{ln} .{sig}.connect(self.{mname}) passes bool into {arg1}=True")

    if violations:
        return False, f"{len(violations)} Qt safety violation(s): " + "; ".join(violations[:4])
    return True, f"Scanned {len(files)} modules (0 Qt lifecycle, QPixmap.scaled, or triggered(bool) traps)"


def check_security_and_pipe_hygiene(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static guard: tarfile extraction link/filter safety and subprocess dual-pipe deadlock checks."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    violations: List[str] = []
    files = _iter_prod_py_files(base)
    for p in files:
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(base).as_posix()
        try:
            tree = ast.parse(text)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                seg = ast.get_source_segment(text, node) or ""
                if ".extractall(" in seg and "tar" in node.name.lower():
                    if "filter=" not in seg and ("issym()" not in seg or "islnk()" not in seg):
                        violations.append(f"{rel}:{node.lineno} {node.name} tar extractall missing filter/link guard")
                if "subprocess.Popen(" in seg and "stdout=subprocess.PIPE" in seg and "stderr=subprocess.PIPE" in seg:
                    if ".communicate(" not in seg and "Thread(" not in seg:
                        violations.append(f"{rel}:{node.lineno} {node.name} Popen(stdout=PIPE, stderr=PIPE) without concurrent stderr drain")

    if violations:
        return False, f"{len(violations)} security/pipe violation(s): " + "; ".join(violations[:4])
    return True, f"Verified {len(files)} modules for safe tar extraction & pipe draining"


def check_windows_and_frozen_hygiene(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static guard: Windows subprocess CREATE_NO_WINDOW flags and frozen-safe diagnostic tests."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    violations: List[str] = []
    for p in _iter_prod_py_files(base):
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(base).as_posix()
        try:
            tree = ast.parse(text)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in ("run", "Popen", "check_output", "check_call"):
                    func_str = ast.unparse(node.func)
                    if "subprocess" in func_str:
                        kw_names = {kw.arg for kw in node.keywords}
                        seg = ast.get_source_segment(text, node) or ""
                        if any(posix_cmd in seg for posix_cmd in ('["open"', '["xdg-open"', '["xattr"')):
                            continue
                        ctx_lines = "\n".join(text.splitlines()[max(0, node.lineno - 6):node.lineno])
                        if ".appimage" in ctx_lines.lower() or 'sys.platform == "darwin"' in ctx_lines or 'sys.platform.startswith("linux")' in ctx_lines:
                            continue
                        if "creationflags" not in kw_names and "**" not in seg and "subprocess_kwargs" not in seg and "kwargs" not in seg:
                            violations.append(f"{rel}:{node.lineno} subprocess.{node.func.attr} missing creationflags")

    diag_files = list((base / "diagnostics").glob("*.py")) + list(base.glob("diagnostic_*.py"))
    for dp in diag_files:
        dtext = dp.read_text(encoding="utf-8", errors="ignore")
        drel = dp.relative_to(base).as_posix()
        if "Path(\"README.md\").read_text" in dtext or "Path('README.md').read_text" in dtext:
            violations.append(f"{drel} unguarded Path('README.md').read_text()")
        for idx, line in enumerate(dtext.splitlines(), 1):
            s = line.strip()
            if s.startswith(("from scripts.", "import scripts.")):
                ctx = "\n".join(dtext.splitlines()[max(0, idx - 5):idx])
                if "frozen" not in ctx:
                    violations.append(f"{drel}:{idx} unguarded scripts.* import")

    if violations:
        return False, f"{len(violations)} Windows/frozen hygiene issue(s): " + "; ".join(violations[:4])
    return True, "Windows CREATE_NO_WINDOW & frozen-test hygiene verified"


def check_shortcut_and_class_hygiene(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Verify shortcut alias disjointness and zero duplicate method definitions in classes."""
    errors: list[str] = []
    try:
        if str(root_dir) not in sys.path:
            sys.path.insert(0, str(root_dir))
        from shortcuts.schema import ACTION_ALIASES, SHORTCUT_DEFINITIONS
        by_id = {d.action_id for d in SHORTCUT_DEFINITIONS}
        collisions = {k: v for k, v in ACTION_ALIASES.items() if k in by_id}
        if collisions:
            errors.append(f"ACTION_ALIASES shadows active SHORTCUT_DEFINITIONS IDs: {collisions}")
    except Exception as exc:
        errors.append(f"Failed importing shortcuts.schema: {exc}")

    for path in _iter_prod_py_files(root_dir):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        rel = path.relative_to(root_dir).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                seen: dict[str, int] = {}
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        decs = [ast.unparse(d) for d in item.decorator_list]
                        if any(d.endswith((".setter", ".deleter")) or d == "overload" for d in decs):
                            continue
                        if item.name in seen:
                            errors.append(f"{rel}:{seen[item.name]} & {item.lineno} duplicate {node.name}.{item.name}()")
                        else:
                            seen[item.name] = item.lineno
    if errors:
        return False, "; ".join(errors[:6])
    return True, "Zero shortcut alias collisions and zero duplicate class methods"


def check_async_and_import_hygiene(root_dir: Path | None = None) -> Tuple[bool, str]:
    """Static guard: missing stdlib imports (os/json/re/etc.) and callback-before-state-clear in finished handlers."""
    base = Path(root_dir) if root_dir is not None else ROOT_DIR
    stdlib_mods = {"os", "sys", "json", "shutil", "tempfile", "time", "re", "math"}
    violations: List[str] = []

    for p in _iter_prod_py_files(base):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        rel = p.relative_to(base).as_posix()

        # 1. Track imported/assigned top-level & local names for common stdlib modules
        bound: set[str] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for alias in n.names:
                    bound.add((alias.asname or alias.name.split(".")[0]))
            elif isinstance(n, ast.ImportFrom):
                if n.module == "prs_shared" and any(a.name == "*" for a in n.names):
                    bound.update(stdlib_mods)
                for alias in n.names:
                    bound.add(alias.asname or alias.name)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                bound.add(n.id)
            elif isinstance(n, ast.arg):
                bound.add(n.arg)

        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and isinstance(n.value.ctx, ast.Load):
                if n.value.id in stdlib_mods and n.value.id not in bound:
                    violations.append(f"{rel}:{n.lineno} uses '{n.value.id}.{n.attr}' without importing '{n.value.id}'")
            elif isinstance(n, ast.FunctionDef) and n.name in ("finished", "_model_install_thread_finished"):
                cb_ln = None
                clr_ln = None
                for sub in ast.walk(n):
                    if isinstance(sub, ast.Call):
                        try:
                            sfn = ast.unparse(sub.func)
                        except Exception:
                            continue
                        if any(k in sfn for k in ("_rtvs_callback", "refresh_models")):
                            cb_ln = sub.lineno if cb_ln is None else min(cb_ln, sub.lineno)
                    elif isinstance(sub, ast.Assign) and isinstance(sub.value, ast.Constant) and sub.value.value is None:
                        for tgt in sub.targets:
                            try:
                                st = ast.unparse(tgt)
                            except Exception:
                                continue
                            if any(k in st for k in ("self.translation_process", "self._model_install_process", "self._model_install_thread")):
                                clr_ln = sub.lineno if clr_ln is None else max(clr_ln, sub.lineno)
                if cb_ln is not None and clr_ln is not None and cb_ln < clr_ln:
                    violations.append(f"{rel}:{n.lineno} {n.name}() invokes callback@L{cb_ln} before clearing process/thread@L{clr_ln}")

    # 2. Verify internal 'from <local_mod> import <name>' (including lazy imports inside workers/functions)
    mod_exports: dict[str, set[str] | None] = {}
    parsed_files: list[tuple[str, ast.AST]] = []
    for p in _iter_prod_py_files(base):
        rel = p.relative_to(base).as_posix()
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        parsed_files.append((rel, tree))
        parts = list(p.relative_to(base).with_suffix("").parts)
        mod = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        if not mod:
            continue
        names: set[str] = set()
        has_dynamic = False
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
                if node.name == "__getattr__":
                    has_dynamic = True
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        names.add(t.id)
                        if t.id == "__all__" and isinstance(node.value, (ast.List, ast.Tuple)):
                            for el in node.value.elts:
                                if isinstance(el, ast.Constant) and isinstance(el.value, str):
                                    names.add(el.value)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names.add(node.target.id)
            elif isinstance(node, ast.ImportFrom):
                for a in node.names:
                    if a.name == "*":
                        has_dynamic = True
                    else:
                        names.add(a.asname or a.name)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    names.add(a.asname or a.name.split(".")[0])
            elif isinstance(node, (ast.If, ast.Try)):
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        names.add(sub.name)
                    elif isinstance(sub, ast.Assign):
                        for t in sub.targets:
                            if isinstance(t, ast.Name):
                                names.add(t.id)
                    elif isinstance(sub, ast.ImportFrom):
                        for a in sub.names:
                            if a.name == "*":
                                has_dynamic = True
                            else:
                                names.add(a.asname or a.name)
                    elif isinstance(sub, ast.Import):
                        for a in sub.names:
                            names.add(a.asname or a.name.split(".")[0])
        if p.name == "__init__.py":
            for child in p.parent.iterdir():
                if child.suffix == ".py" and child.stem != "__init__":
                    names.add(child.stem)
                elif child.is_dir() and (child / "__init__.py").is_file():
                    names.add(child.name)
        mod_exports[mod] = None if has_dynamic else names

    for rel, tree in parsed_files:
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module in mod_exports:
                exports = mod_exports[n.module]
                if exports is None:
                    continue
                for a in n.names:
                    if a.name != "*" and a.name not in exports:
                        violations.append(f"{rel}:{n.lineno} imports missing symbol '{a.name}' from '{n.module}'")

    if violations:
        return False, f"{len(violations)} async/import issue(s): " + "; ".join(violations[:4])
    return True, f"No missing stdlib/internal imports ({len(mod_exports)} modules) or callback-before-state-clear hazards"


def check_live_shortcut_and_handoff_e2e(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Run an isolated offscreen Qt E2E probe verifying live shortcut dispatch and Story Builder handoff."""
    probe = r"""
import json, os, tempfile
from pathlib import Path
from PySide6.QtCore import Qt, qInstallMessageHandler
from PySide6.QtGui import QAction, QShortcut, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from RadioTVSegmenter import MainWindow
from assembly.model import AssemblyClip

qt_ambig = []
qInstallMessageHandler(lambda _m, _c, s: qt_ambig.append(s) if "ambiguous shortcut" in str(s).lower() else None)
import sys as _sys
_sys.argv = ["RadioTVSegmenter.py", "--new-window"]
app = QApplication(_sys.argv)
app.setQuitOnLastWindowClosed(False)
win = MainWindow()
win.show()
app.processEvents()

# 1. Zero duplicate ApplicationShortcut sequences
app_seqs = {}
for act in win.findChildren(QAction):
    if act.shortcutContext() == Qt.ShortcutContext.ApplicationShortcut:
        for ks in act.shortcuts():
            s_txt = ks.toString()
            if s_txt:
                app_seqs.setdefault(s_txt, []).append(act.text())
for qsc in win.findChildren(QShortcut):
    if qsc.context() == Qt.ShortcutContext.ApplicationShortcut:
        s_txt = qsc.key().toString()
        if s_txt:
            app_seqs.setdefault(s_txt, []).append(qsc.objectName() or "QShortcut")
dups = {k: v for k, v in app_seqs.items() if len(v) > 1}
assert not dups, f"Duplicate ApplicationShortcut sequences: {dups}"

# 2. Standard View: Ctrl+F and Ctrl+H
win.transcript_view.setFocus()
app.processEvents()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
app.processEvents()
assert getattr(win, "find_dialog", None) is not None and win.find_dialog.isVisible(), "Std Ctrl+F failed"
win.find_dialog.hide()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier)
app.processEvents()
assert win.find_dialog.isVisible(), "Std Ctrl+H failed"
win.find_dialog.hide()

# 3. Story Builder handoff round-trip
clip = AssemblyClip(clip_type="audio", source_audio="a.wav", start=0.0, end=2.0, speaker="Host", text="Hello council today.")
handoff = Path(tempfile.gettempdir()) / "rtvs_devcheck_handoff.json"
handoff.write_text(json.dumps({"title": "Handoff", "clips": [clip.to_dict()], "sources": []}), encoding="utf-8")
assert win.load_story_builder_handoff(str(handoff)) is True, "load_story_builder_handoff returned False"
assert win.workspace_stack.currentIndex() == 1, "Did not switch to Story Builder workspace"
assert win.save_action.isEnabled() is True, "save_action not enabled after handoff"

# 4. Story Builder: Ctrl+F, Ctrl+H, Ctrl+B, Esc
sb = win.story_builder_workspace
sb.script_editor.setFocus()
app.processEvents()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
app.processEvents()
assert win.find_dialog.isVisible(), "SB Ctrl+F failed"
win.find_dialog.hide()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier)
app.processEvents()
assert win.find_dialog.isVisible(), "SB Ctrl+H failed"
win.find_dialog.hide()

txt = sb.script_editor.toPlainText()
idx = txt.find("council")
assert idx >= 0
cur = sb.script_editor.textCursor()
cur.setPosition(idx)
cur.setPosition(idx + 7, QTextCursor.MoveMode.KeepAnchor)
sb.script_editor.setTextCursor(cur)
app.processEvents()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
app.processEvents()
assert any(sp.get("bold") for sp in (sb._project.clips[0].formatting or [])), "SB Ctrl+B failed"

cur.setPosition(idx)
cur.setPosition(idx + 7, QTextCursor.MoveMode.KeepAnchor)
sb.script_editor.setTextCursor(cur)
assert sb.script_editor.textCursor().hasSelection()
QTest.keyClick(win.windowHandle(), Qt.Key.Key_Escape)
app.processEvents()
assert not sb.script_editor.textCursor().hasSelection(), "SB Esc failed"
assert not qt_ambig, f"Qt Ambiguous shortcut warnings: {qt_ambig}"
qInstallMessageHandler(None)

# 5. Model Manager translation download busy-state round-trip
import sys as _sys
from model_cleanup_dialog import ModelCleanupDialog
_tmp_py = Path(tempfile.gettempdir()) / "rtvs_devcheck_mm_noop.py"
_tmp_py.write_text('import json; print(json.dumps({"type":"finished","result":[],"key":""}))', encoding="utf-8")
try:
    _dlg = ModelCleanupDialog(win, translation_worker_cls_fn=lambda: None, translation_plugin_installed_fn=lambda _o: False)
    _seen = []
    def _mm_done(_code, _err, _out):
        _seen.append(win.translation_process)
        win._model_install_process = None
        _dlg.refresh_models()
    win._model_install_process = True
    assert win._launch_translation_process({"installation_only": True}, _mm_done, _sys.executable, _tmp_py), "MM proc launch failed"
    _proc = win.translation_process
    _dlg.refresh_models()
    assert all(not r["button"].isEnabled() for r in _dlg.rows), "MM buttons not disabled while busy"
    if _proc is not None:
        _proc.waitForFinished(5000)
    assert _seen == [None], f"translation_process not cleared before callback: {_seen}"
    assert all(r["button"].isEnabled() for r in _dlg.rows), "MM buttons stayed disabled after finish"
finally:
    _tmp_py.unlink(missing_ok=True)
print("E2E_OK", flush=True)
_sys.stdout.flush()
os._exit(0)
"""
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["RTVS_TEST_MODE"] = "1"
    res = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        cwd=str(root_dir),
        env=env,
        timeout=25,
    )
    if res.returncode != 0 or "E2E_OK" not in res.stdout:
        err_lines = [l for l in (res.stderr or "").splitlines() if l.strip()][-4:]
        out_lines = [l for l in (res.stdout or "").splitlines() if l.strip()][-3:]
        tail = err_lines or out_lines
        return False, " | ".join(tail) or f"Exited with code {res.returncode}"
    return True, "Live offscreen Qt E2E shortcuts (Ctrl+F/H/B/Esc) & Story Builder handoff verified"


def check_responsive_layout_audit(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Run static fixed-size AST check and (when PySide6 is available) live offscreen multi-resolution layout audit."""
    from scripts.layout_audit import check_live_responsive_layout_e2e, check_responsive_layout_static

    s_ok, s_msg, _ = check_responsive_layout_static(root_dir, strict=True)
    l_ok, l_msg, _ = check_live_responsive_layout_e2e(root_dir, strict=True)
    return (s_ok and l_ok), f"Static: {s_msg} | Live: {l_msg}"


def check_qsettings_parity(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Verify QSettings keys written in Preferences/UI match keys read across production code."""
    from scripts.static_wiring_audits import check_qsettings_key_parity

    return check_qsettings_key_parity(root_dir)


def check_worker_dialog_signatures(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Verify QThread/Worker/QDialog instantiations match their __init__ signatures."""
    from scripts.static_wiring_audits import check_worker_and_dialog_call_signatures

    return check_worker_and_dialog_call_signatures(root_dir)


def check_reliability_invariants(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Verify undefined common imports, invalid Qt APIs, shortcut IDs, trim metadata, and packaging parity."""
    from scripts.static_wiring_audits import check_static_reliability_invariants

    return check_static_reliability_invariants(root_dir)


def check_embedded_guides_sync(root_dir: Path = ROOT_DIR) -> Tuple[bool, str]:
    """Verify embedded_guides.py matches all EN and ES markdown guides in docs/guides/."""
    cmd = [sys.executable, str(root_dir / "scripts" / "sync_embedded_guides.py"), "--check"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(root_dir))
    if res.returncode != 0:
        msg = (res.stderr or res.stdout or "").strip()
        return False, msg or "embedded_guides.py out of sync. Run: python scripts/sync_embedded_guides.py"
    return True, (res.stdout or "All EN/ES embedded guides synchronized").strip()


def check_regression_tests() -> Tuple[bool, str]:
    """Executes change-aware Tier 2 diagnostic test suite."""
    cmd = [sys.executable, str(ROOT_DIR / "test_runner.py"), "--quiet"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        output = (res.stdout + "\n" + res.stderr).strip()
        last_lines = [l for l in output.splitlines() if l.strip()][-3:]
        return False, f"Tests failed: {' | '.join(last_lines)}"
    return True, "Change-aware diagnostic tests passed"


def main() -> None:
    print("\n" + "=" * 65)
    print(" PRE-FLIGHT DEV & AI VERIFICATION GATE (scripts/dev_check.py)")
    print("=" * 65)

    start_total = time.time()
    checks = [
        ("1. Python Syntax Integrity", check_syntax),
        ("2. Typing Stub (.pyi) Sync", check_typing_stubs),
        ("3. Zero-Dep Preview Sync", check_preview_sync),
        ("4. Modular Budget Guard (<1k lines)", check_modular_budget),
        ("5. Qt Orphan-Window Flash Guard", check_qt_orphan_widget_flashes),
        ("6. MainWindow & Mixin Contract Guard", check_mainwindow_contracts),
        ("7. Qt Safety & Signal Hygiene", check_qt_safety_hygiene),
        ("8. Windows & Frozen-Test Hygiene", check_windows_and_frozen_hygiene),
        ("9. Archive & Pipe Deadlock Hygiene", check_security_and_pipe_hygiene),
        ("10. Shortcut & Class Hygiene", check_shortcut_and_class_hygiene),
        ("11. Async Cleanup & Import Hygiene", check_async_and_import_hygiene),
        ("12. QSettings Key Parity Audit", check_qsettings_parity),
        ("13. Worker & Dialog Call-Signature Audit", check_worker_dialog_signatures),
        ("14. Static Reliability Invariants", check_reliability_invariants),
        ("15. Embedded User Guides (EN/ES) Sync", check_embedded_guides_sync),
        ("16. Live Qt E2E Shortcuts, Handoff & Models", check_live_shortcut_and_handoff_e2e),
        ("17. Responsive Layout & Clipping Audit", check_responsive_layout_audit),
        ("18. Change-Aware Regression Tests", check_regression_tests),
    ]

    all_passed = True

    for name, func in checks:
        t0 = time.time()
        try:
            ok, msg = func()
        except Exception as ex:
            ok, msg = False, str(ex)
        dt = time.time() - t0

        if ok:
            print(f" [PASS] {name} ({dt:.2f}s) - {msg}")
        else:
            print(f" [FAIL] {name} ({dt:.2f}s) - {msg}")
            all_passed = False

    total_time = time.time() - start_total
    print("-" * 65)

    if all_passed:
        print(f" ALL {len(checks)} CHECKS PASSED in {total_time:.2f}s. Clean to commit or merge!\n")
        sys.exit(0)
    else:
        print(f" PRE-FLIGHT FAILED in {total_time:.2f}s. Review failures above before committing.\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
