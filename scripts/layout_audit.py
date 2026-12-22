#!/usr/bin/env python3
"""Responsive Layout, DPI Scaling & Text-Clipping Audit Engine for Radio & TV Story Segmenter.

Provides two complementary verification layers:
1. Static AST audit (`check_responsive_layout_static`):
   Runs anywhere (no PySide6 required) to flag brittle fixed-size calls on text-bearing
   widgets and non-resizable dialogs (`setFixedSize`/`setFixedWidth`/`setFixedHeight`).
2. Live offscreen Qt geometry audit (`check_live_responsive_layout_e2e`):
   Launches an isolated `QT_QPA_PLATFORM=offscreen` probe (when PySide6 is installed)
   across cramped desktop resolutions (1280x720, 1366x768) and optional DPI scale
   factors (`--scale 1.5`) to detect:
   - Top-level QMenuBar overflow or wrapping
   - Clipped button, label, checkbox, radio, combobox, and tab text via QFontMetrics
   - Visible widgets compressed below minimumSizeHint() or overflowing non-scroll parents
   - Tall dialogs (>680px height) lacking a QScrollArea

Usage:
    python scripts/layout_audit.py --static
    python scripts/layout_audit.py --live [--scale 1.5]
    python scripts/layout_audit.py --all [--strict] [--json]
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent

_SKIP_DIRS = {
    ".git", ".archive", ".snapshots", "__pycache__", "build", "dist",
    "node_modules", "diagnostics", "scripts", "tests", ".venv", ".codemaps",
}
_SKIP_PREFIXES = (
    "test_", "diagnostic", "bump_", "sync", "preview_",
    "snapshot_", "build_", "roadmap_",
)

_TEXT_WIDGET_CLASSES = {
    "QPushButton", "QLabel", "QCheckBox", "QRadioButton", "QComboBox", "QToolButton",
}
_DIALOG_FIXED_METHODS = {"setFixedSize", "setFixedWidth", "setFixedHeight"}
_WIDGET_FIXED_METHODS = {"setFixedWidth", "setFixedHeight", "setFixedSize"}


def _iter_prod_py_files(root_dir: Path) -> List[Path]:
    files: List[Path] = []
    for p in sorted(root_dir.rglob("*.py")):
        if any(part in _SKIP_DIRS for part in p.parts):
            continue
        if p.name.startswith(_SKIP_PREFIXES):
            continue
        files.append(p)
    return files


def _const_str(node: ast.AST | None) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def _const_num(node: ast.AST | None) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    return None


def _is_meaningful_label(text: str) -> bool:
    """Return True if text is a real word/label (not an icon-only glyph or 1-2 char symbol)."""
    stripped = text.replace("&", "").strip()
    if len(stripped) <= 2:
        return False
    return any(ch.isalpha() for ch in stripped)


def _target_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
        return f"self.{node.attr}"
    return ""


def _call_class_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ""


def _scan_file_static(path: Path, root_dir: Path) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return findings
    if not any(tok in src for tok in ("QWidget", "QDialog", "QMainWindow", "QPushButton", "QLabel", "QComboBox")):
        return findings
    try:
        tree = ast.parse(src, filename=str(path))
    except SyntaxError:
        return findings

    lines = src.splitlines()
    rel = path.relative_to(root_dir).as_posix()

    def _is_ignored(lineno: int) -> bool:
        if 1 <= lineno <= len(lines):
            return "layout-audit: ignore" in lines[lineno - 1]
        return False

    # Identify QDialog subclasses in this file
    dialog_classes: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = [ast.unparse(b) for b in node.bases]
            if any("QDialog" in b or b.endswith("Dialog") for b in bases):
                dialog_classes.add(node.name)

    # Walk functions/methods to correlate widget instantiations with setFixed* calls
    for cls_or_mod in [tree, *(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]:
        in_dialog_cls = isinstance(cls_or_mod, ast.ClassDef) and cls_or_mod.name in dialog_classes
        body_nodes = cls_or_mod.body if hasattr(cls_or_mod, "body") else []
        for fn in body_nodes:
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            widget_vars: Dict[str, Tuple[str, str]] = {}  # var -> (widget_cls, text_label)
            dialog_vars: set[str] = set()
            for sub in ast.walk(fn):
                if isinstance(sub, ast.Assign) and isinstance(sub.value, ast.Call):
                    cname = _call_class_name(sub.value)
                    if cname in _TEXT_WIDGET_CLASSES:
                        txt = _const_str(sub.value.args[0]) if sub.value.args else ""
                        for tgt in sub.targets:
                            tname = _target_name(tgt)
                            if tname:
                                widget_vars[tname] = (cname, txt)
                    elif cname == "QDialog" or cname.endswith("Dialog"):
                        for tgt in sub.targets:
                            tname = _target_name(tgt)
                            if tname:
                                dialog_vars.add(tname)
                elif isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                    attr = sub.func.attr
                    owner = _target_name(sub.func.value)
                    if attr == "setText" and owner in widget_vars and sub.args:
                        txt = _const_str(sub.args[0])
                        if txt:
                            widget_vars[owner] = (widget_vars[owner][0], txt)

            for sub in ast.walk(fn):
                if not isinstance(sub, ast.Call) or not isinstance(sub.func, ast.Attribute):
                    continue
                attr = sub.func.attr
                owner = _target_name(sub.func.value)
                lineno = getattr(sub, "lineno", 0)
                if _is_ignored(lineno):
                    continue

                # 1. Fixed size on QDialog (subclass or local instance) prevents expanding clipped dialogs
                if ((in_dialog_cls and owner == "self") or owner in dialog_vars) and attr in _DIALOG_FIXED_METHODS:
                    findings.append({
                        "file": rel,
                        "line": lineno,
                        "kind": "fixed_dialog_size",
                        "severity": "P2",
                        "detail": f"{owner}.{attr}(...) locks QDialog dimensions; prefer resize() + setMinimumSize()",
                    })
                    continue

                # 2. Fixed/narrow size on text-bearing controls can clip text under DPI scaling
                if owner in widget_vars:
                    w_cls, w_txt = widget_vars[owner]
                    first_num = _const_num(sub.args[0]) if sub.args else None
                    # Skip thumbnail/artwork image preview QLabel boxes
                    if w_cls == "QLabel" and any(k in owner.lower() for k in ("preview", "thumb", "art", "icon")) and (first_num is None or first_num >= 80):
                        continue
                    if attr in _WIDGET_FIXED_METHODS:
                        if w_cls == "QComboBox":
                            if attr in ("setFixedWidth", "setFixedSize") and (first_num is None or first_num < 110):
                                findings.append({
                                    "file": rel,
                                    "line": lineno,
                                    "kind": "fixed_text_widget",
                                    "severity": "P2",
                                    "detail": f"{owner}.{attr}({int(first_num) if first_num is not None else '...'}) on QComboBox may clip items at 125–150% DPI",
                                })
                        elif _is_meaningful_label(w_txt):
                            findings.append({
                                "file": rel,
                                "line": lineno,
                                "kind": "fixed_text_widget",
                                "severity": "P2",
                                "detail": f"{owner}.{attr}(...) on {w_cls}({w_txt!r}) may truncate text on small screens or high DPI",
                            })
                    elif attr == "setMaximumWidth" and first_num is not None and first_num < 85:
                        if w_cls in ("QPushButton", "QCheckBox", "QRadioButton", "QComboBox") and (w_cls == "QComboBox" or _is_meaningful_label(w_txt)):
                            findings.append({
                                "file": rel,
                                "line": lineno,
                                "kind": "narrow_max_width",
                                "severity": "P2",
                                "detail": f"{owner}.setMaximumWidth({int(first_num)}) on {w_cls}({w_txt!r}) may squash text at 125–150% DPI",
                            })

            # 3. Long unwrapped QCheckBox/QRadioButton labels & unescaped single '&' in mnemonic widgets
            for sub in ast.walk(fn):
                if not isinstance(sub, ast.Call):
                    continue
                lineno = getattr(sub, "lineno", 0)
                if _is_ignored(lineno):
                    continue
                call_cls = _call_class_name(sub)
                if call_cls in ("QCheckBox", "QRadioButton") and sub.args:
                    lbl_txt = _const_str(sub.args[0])
                    if lbl_txt and len(lbl_txt) > 88:
                        findings.append({
                            "file": rel,
                            "line": lineno,
                            "kind": "long_unwrapped_checkbox",
                            "severity": "P1",
                            "detail": f"{call_cls} label is {len(lbl_txt)} chars (Qt checkboxes do not wrap); shorten label and use a word-wrapped QLabel hint",
                        })
                if call_cls in ("QGroupBox", "QPushButton", "QCheckBox", "QRadioButton") and sub.args:
                    w_txt = _const_str(sub.args[0])
                    if w_txt and " & " in w_txt:
                        findings.append({
                            "file": rel,
                            "line": lineno,
                            "kind": "unescaped_widget_ampersand",
                            "severity": "P1",
                            "detail": f"{call_cls}({w_txt!r}) has unescaped ' & ' (renders as blank space in Qt; use ' && ')",
                        })

    return findings


def check_responsive_layout_static(
    root_dir: Path = ROOT_DIR,
    strict: bool = False,
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Run static AST scan for brittle fixed-size patterns and dialog probe registry integrity."""
    all_findings: List[Dict[str, Any]] = []
    for p in _iter_prod_py_files(root_dir):
        all_findings.extend(_scan_file_static(p, root_dir))

    # Also verify every dialog spec in scripts/layout_audit_dialogs.py resolves cleanly
    try:
        from scripts.layout_audit_dialogs import verify_dialog_probe_registry
    except ImportError:
        from layout_audit_dialogs import verify_dialog_probe_registry  # type: ignore

    _reg_ok, _reg_msg, reg_findings = verify_dialog_probe_registry(root_dir)
    all_findings.extend(reg_findings)

    if not all_findings:
        return True, f"No fixed-size dialog or text-widget clipping hazards found ({_reg_msg})", []

    summary = f"{len(all_findings)} layout-sizing hotspot(s): " + "; ".join(
        f"{f['file']}:{f['line']} ({f['kind']})" for f in all_findings[:4]
    )
    if strict:
        return False, summary, all_findings
    return True, f"Advisory: {summary}", all_findings


def check_live_responsive_layout_e2e(
    root_dir: Path = ROOT_DIR,
    viewports: List[Tuple[int, int]] | None = None,
    scale_factor: float = 1.0,
    lang: str = "en",
    strict: bool = False,
    dialog_filter: str = "",
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Run an offscreen Qt multi-resolution, multi-dialog responsive layout & clipping probe."""
    if importlib.util.find_spec("PySide6") is None:
        return True, "Skipped live Qt layout probe (PySide6 not installed in this environment)", []

    probe_script = root_dir / "scripts" / "layout_audit_dialogs.py"
    if not probe_script.is_file():
        return False, f"Missing live dialog probe script: {probe_script}", []

    vp = viewports or [(680, 720), (1280, 720), (1366, 768)]
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = os.environ.get("RTVS_LAYOUT_AUDIT_PLATFORM", "offscreen")
    env["RTVS_TEST_MODE"] = "1"
    env["RTVS_LAYOUT_VIEWPORTS"] = json.dumps([[int(w), int(h)] for w, h in vp])
    env["RTVS_LAYOUT_LANG"] = "es" if str(lang or "en").strip().lower().startswith("es") else "en"
    if dialog_filter:
        env["RTVS_LAYOUT_DIALOG_FILTER"] = str(dialog_filter).strip()
    else:
        env.pop("RTVS_LAYOUT_DIALOG_FILTER", None)
    if scale_factor and abs(float(scale_factor) - 1.0) > 0.01:
        env["QT_SCALE_FACTOR"] = str(scale_factor)
    else:
        env.pop("QT_SCALE_FACTOR", None)

    res = subprocess.run(
        [sys.executable, str(probe_script)],
        capture_output=True,
        text=True,
        cwd=str(root_dir),
        env=env,
        timeout=120,
    )

    payload_line = next(
        (line for line in (res.stdout or "").splitlines() if line.startswith("LAYOUT_AUDIT_JSON:")),
        None,
    )
    if res.returncode != 0 or not payload_line:
        err_tail = [l for l in (res.stderr or "").splitlines() if l.strip()][-4:]
        return False, " | ".join(err_tail) or f"Layout probe exited with code {res.returncode}", []

    data = json.loads(payload_line.split("LAYOUT_AUDIT_JSON:", 1)[1])
    issues = data.get("issues", [])
    probed_count = len(data.get("probed_dialogs", []))
    total_specs = int(data.get("total_specs", probed_count))
    if not issues:
        vp_str = ", ".join(f"{w}x{h}" for w, h in vp)
        return (
            True,
            f"Zero layout/clipping issues across {vp_str} and {probed_count}/{total_specs} dialogs (@{scale_factor}x, lang={env['RTVS_LAYOUT_LANG']})",
            [],
        )

    summary = f"{len(issues)} live layout/clipping issue(s) across {probed_count}/{total_specs} dialogs: " + "; ".join(
        f"{i['context']} [{i['viewport']}] {i['widget']} ({i['kind']})" for i in issues[:4]
    )
    if strict:
        return False, summary, issues
    return True, f"Advisory: {summary}", issues


def check_live_responsive_layout_matrix(
    root_dir: Path = ROOT_DIR,
    scales: Tuple[float, ...] = (1.0, 1.5),
    langs: Tuple[str, ...] = ("en", "es"),
    strict: bool = False,
    dialog_filter: str = "",
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Sweep all languages x DPI scale factors (default EN/ES at 100% and 150% DPI)."""
    if importlib.util.find_spec("PySide6") is None:
        return True, "Skipped live Qt layout matrix (PySide6 not installed in this environment)", []

    all_issues: List[Dict[str, Any]] = []
    all_ok = True
    run_summaries: List[str] = []
    for lang in langs:
        for scale in scales:
            ok, msg, issues = check_live_responsive_layout_e2e(
                root_dir,
                scale_factor=scale,
                lang=lang,
                strict=strict,
                dialog_filter=dialog_filter,
            )
            all_issues.extend(issues)
            if not ok:
                all_ok = False
            run_summaries.append(f"{lang}@{scale}x: {len(issues)} issue(s)")

    if not all_issues and all_ok:
        return True, f"Matrix clean ({', '.join(run_summaries)})", []
    summary = f"{len(all_issues)} total matrix issue(s) ({', '.join(run_summaries)})"
    if strict:
        return False, summary, all_issues
    return all_ok, f"Advisory: {summary}", all_issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit responsive Qt layouts, menus, dialogs, and text clipping.")
    parser.add_argument("--static", action="store_true", help="Run static AST & dialog registry scan (no PySide6 required).")
    parser.add_argument("--live", action="store_true", help="Run live offscreen PySide6 multi-resolution & multi-dialog probe.")
    parser.add_argument("--matrix", action="store_true", help="Run live PySide6 sweep across EN + ES at 100%% and 150%% DPI.")
    parser.add_argument("--all", action="store_true", help="Run both static and live probes (default if no flag given).")
    parser.add_argument("--scale", type=float, default=1.0, help="Simulated QT_SCALE_FACTOR for live probe (e.g. 1.25 or 1.5).")
    parser.add_argument("--lang", choices=["en", "es"], default="en", help="UI language to test during live probe (en or es).")
    parser.add_argument("--dialog", default="", help="Optional substring filter to probe specific dialog(s) only.")
    parser.add_argument("--strict", action="store_true", help="Exit with non-zero status if any layout issues are found.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    args = parser.parse_args()

    run_static = args.static or args.all or (not args.static and not args.live and not args.matrix)
    run_live = args.live or args.all or (not args.static and not args.live and not args.matrix)
    run_matrix = bool(args.matrix)

    report: Dict[str, Any] = {}
    exit_code = 0

    if run_static:
        ok, msg, findings = check_responsive_layout_static(ROOT_DIR, strict=args.strict)
        report["static"] = {"ok": ok, "message": msg, "count": len(findings), "findings": findings}
        if not ok:
            exit_code = 1

    if run_matrix:
        ok, msg, issues = check_live_responsive_layout_matrix(
            ROOT_DIR, strict=args.strict, dialog_filter=args.dialog
        )
        report["matrix"] = {"ok": ok, "message": msg, "count": len(issues), "issues": issues}
        if not ok:
            exit_code = 1
    elif run_live:
        ok, msg, issues = check_live_responsive_layout_e2e(
            ROOT_DIR,
            scale_factor=args.scale,
            lang=args.lang,
            strict=args.strict,
            dialog_filter=args.dialog,
        )
        report["live"] = {"ok": ok, "message": msg, "count": len(issues), "issues": issues}
        if not ok:
            exit_code = 1

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        for section, res in report.items():
            tag = "PASS" if res["ok"] else "FAIL"
            print(f"[{tag}] {section.upper()}: {res['message']}")
            for item in res.get("findings", res.get("issues", []))[:40]:
                if "file" in item:
                    print(f"  - {item['file']}:{item['line']} [{item['kind']}] {item['detail']}")
                else:
                    print(f"  - {item['context']} [{item['viewport']}] {item['widget']}: {item['detail']}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

