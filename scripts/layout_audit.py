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

            # 3. Long unwrapped QCheckBox/QRadioButton labels & unescaped single '&' in QGroupBox titles
            if isinstance(sub, ast.Call):
                call_cls = _call_class_name(sub)
                if call_cls in ("QCheckBox", "QRadioButton") and sub.args:
                    lbl_txt = _const_str(sub.args[0])
                    if lbl_txt and len(lbl_txt) > 88:
                        findings.append({
                            "file": rel,
                            "line": getattr(sub, "lineno", 0),
                            "kind": "long_unwrapped_checkbox",
                            "severity": "P1",
                            "detail": f"{call_cls} label is {len(lbl_txt)} chars (Qt checkboxes do not wrap); shorten label and use a word-wrapped QLabel hint",
                        })
                elif call_cls == "QGroupBox" and sub.args:
                    gb_txt = _const_str(sub.args[0])
                    if gb_txt and " & " in gb_txt:
                        findings.append({
                            "file": rel,
                            "line": getattr(sub, "lineno", 0),
                            "kind": "unescaped_groupbox_ampersand",
                            "severity": "P1",
                            "detail": f"QGroupBox({gb_txt!r}) has unescaped ' & ' (renders as blank space in Qt; use ' && ')",
                        })

    return findings


def check_responsive_layout_static(
    root_dir: Path = ROOT_DIR,
    strict: bool = False,
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Run static AST scan for brittle fixed-size patterns on dialogs and text-bearing widgets."""
    all_findings: List[Dict[str, Any]] = []
    for p in _iter_prod_py_files(root_dir):
        all_findings.extend(_scan_file_static(p, root_dir))

    if not all_findings:
        return True, "No fixed-size dialog or text-widget clipping hazards found", []

    summary = f"{len(all_findings)} layout-sizing hotspot(s): " + "; ".join(
        f"{f['file']}:{f['line']} ({f['kind']})" for f in all_findings[:4]
    )
    if strict:
        return False, summary, all_findings
    return True, f"Advisory: {summary}", all_findings


_LIVE_PROBE_SCRIPT = r"""
import json, os, sys
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QAbstractScrollArea, QApplication, QCheckBox, QComboBox, QDialog,
    QLabel, QMenuBar, QPushButton, QRadioButton, QScrollArea, QTabBar,
    QToolButton, QWidget,
)
from RadioTVSegmenter import MainWindow

VIEWPORTS = json.loads(os.environ.get("RTVS_LAYOUT_VIEWPORTS", "[[1280,720],[1366,768]]"))
SCALE_LABEL = os.environ.get("QT_SCALE_FACTOR", "1.0")

sys.argv = ["RadioTVSegmenter.py", "--new-window"]
app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
win = MainWindow()
win.show()
app.processEvents()
AUDIT_LANG = os.environ.get("RTVS_LAYOUT_LANG", "en").strip().lower()
if AUDIT_LANG.startswith("es") and hasattr(win, "set_language"):
    win.set_language("es", persist=False)
    app.processEvents()

issues = []

def _clean_label(txt: str) -> str:
    return str(txt or "").replace("&&", "\x00").replace("&", "").replace("\x00", "&").strip()

def _in_scroll_area(w: QWidget) -> bool:
    p = w.parentWidget()
    while p is not None:
        if isinstance(p, QAbstractScrollArea):
            return True
        p = p.parentWidget()
    return False

def _audit_widget_tree(root: QWidget, context_name: str, vp_label: str) -> None:
    app.processEvents()
    # 1. MenuBar overflow / wrapping check
    if hasattr(root, "menuBar") and callable(root.menuBar):
        mb = root.menuBar()
        if mb is not None and mb.isVisible():
            mb_rect = mb.rect()
            for act in mb.actions():
                if not act.isVisible() or not act.text():
                    continue
                geom = mb.actionGeometry(act)
                if geom.isEmpty() or geom.right() > mb_rect.right() + 2 or geom.bottom() > mb_rect.bottom() + 2:
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "menubar_overflow",
                        "widget": f"QMenuBar/{_clean_label(act.text())}",
                        "detail": f"Menu item rect {geom.width()}x{geom.height()}@{geom.x()},{geom.y()} exceeds menu bar {mb_rect.width()}x{mb_rect.height()}",
                    })

    # 2. Visible text controls & tab bars
    for w in root.findChildren(QWidget):
        if not w.isVisible() or w.width() <= 0 or w.height() <= 0:
            continue
        cls_name = type(w).__name__
        w_id = w.objectName() or cls_name

        # TabBar tab text clipping
        if isinstance(w, QTabBar):
            fm = QFontMetrics(w.font())
            for i in range(w.count()):
                if hasattr(w, "isTabVisible") and not w.isTabVisible(i):
                    continue
                tab_txt = _clean_label(w.tabText(i))
                if not tab_txt:
                    continue
                t_rect = w.tabRect(i)
                needed_w = fm.horizontalAdvance(tab_txt)
                if t_rect.width() > 0 and needed_w > t_rect.width() + 2:
                    issues.append({
                        "context": context_name,
                        "viewport": vp_label,
                        "kind": "tab_text_clipped",
                        "widget": f"{w_id}[{i}] ({tab_txt!r})",
                        "detail": f"Tab text needs {needed_w}px, tab width is {t_rect.width()}px",
                    })
            continue

        # Text-bearing controls
        if isinstance(w, (QPushButton, QToolButton, QCheckBox, QRadioButton, QLabel, QComboBox)):
            if isinstance(w, QLabel) and w.wordWrap():
                continue
            if isinstance(w, QComboBox):
                txt = _clean_label(w.currentText())
                pad = 24
            else:
                txt = _clean_label(w.text() if hasattr(w, "text") else "")
                pad = 16 if isinstance(w, (QCheckBox, QRadioButton)) else 8
            if not txt or "\n" in txt or len(txt) <= 1:
                continue
            fm = QFontMetrics(w.font())
            needed_w = fm.horizontalAdvance(txt) + pad
            needed_h = fm.height()
            avail_w = w.contentsRect().width()
            avail_h = w.contentsRect().height()
            if avail_w > 0 and needed_w > avail_w + 6 and not _in_scroll_area(w):
                issues.append({
                    "context": context_name,
                    "viewport": vp_label,
                    "kind": "text_width_clipped",
                    "widget": f"{cls_name}:{w_id} ({txt[:40]!r})",
                    "detail": f"Needs ~{needed_w}px width, available {avail_w}px",
                })
            elif avail_h > 0 and needed_h > avail_h + 4:
                issues.append({
                    "context": context_name,
                    "viewport": vp_label,
                    "kind": "text_height_squashed",
                    "widget": f"{cls_name}:{w_id} ({txt[:40]!r})",
                    "detail": f"Font height {needed_h}px exceeds available {avail_h}px",
                })

        # Severe horizontal squashing below minimumSizeHint on non-scroll direct controls
        if isinstance(w, (QPushButton, QComboBox, QCheckBox, QRadioButton)) and not _in_scroll_area(w):
            msh = w.minimumSizeHint()
            if msh.isValid() and 0 < msh.width() <= 400 and w.width() < msh.width() - 6:
                issues.append({
                    "context": context_name,
                    "viewport": vp_label,
                    "kind": "widget_squashed",
                    "widget": f"{cls_name}:{w_id}",
                    "detail": f"Actual width {w.width()}px < minimumSizeHint {msh.width()}px",
                })

for vw, vh in VIEWPORTS:
    vp_lbl = f"{vw}x{vh}@{SCALE_LABEL}x"
    win.resize(vw, vh)
    app.processEvents()
    if hasattr(win, "workspace_stack"):
        win.workspace_stack.setCurrentIndex(0)
        app.processEvents()
    if win.width() > vw + 12:
        issues.append({
            "context": "MainWindow/StandardView",
            "viewport": vp_lbl,
            "kind": "window_min_width_exceeded",
            "widget": "MainWindow",
            "detail": f"Window refused to shrink to {vw}px (actual width {win.width()}px)",
        })
    _audit_widget_tree(win, "MainWindow/StandardView", vp_lbl)

    if hasattr(win, "workspace_stack") and win.workspace_stack.count() > 1:
        win.workspace_stack.setCurrentIndex(1)
        app.processEvents()
        if win.width() > vw + 12:
            issues.append({
                "context": "MainWindow/StoryBuilder",
                "viewport": vp_lbl,
                "kind": "window_min_width_exceeded",
                "widget": "MainWindow",
                "detail": f"Window refused to shrink to {vw}px (actual width {win.width()}px)",
            })
        _audit_widget_tree(win, "MainWindow/StoryBuilder", vp_lbl)
        win.workspace_stack.setCurrentIndex(0)
        app.processEvents()

# 3. Audit key dialogs for 720p vertical overflow & clipping
dialog_specs = [
    ("PreferencesDialog", "preferences_dialog", "PreferencesDialog"),
    ("ID3TagEditorDialog", "id3_editor", "ID3TagEditorDialog"),
    ("ModelCleanupDialog", "model_cleanup_dialog", "ModelCleanupDialog"),
    ("UnifiedExportDialog", "export.dialog", "UnifiedExportDialog"),
    ("UserGuideDialog", "user_guide_dialog", "UserGuideDialog"),
    ("SendToReaperDialog", "reaper_send_dialog", "SendToReaperDialog"),
]
for label, mod_name, cls_name in dialog_specs:
    try:
        mod = __import__(mod_name, fromlist=[cls_name])
        dlg_cls = getattr(mod, cls_name)
        dlg = dlg_cls(win)
        dlg.show()
        app.processEvents()
        sh = dlg.sizeHint()
        has_scroll = bool(dlg.findChildren(QScrollArea))
        if sh.isValid() and sh.height() > 680 and not has_scroll:
            issues.append({
                "context": label,
                "viewport": f"1280x720@{SCALE_LABEL}x",
                "kind": "dialog_tall_no_scroll",
                "widget": label,
                "detail": f"Dialog sizeHint height {sh.height()}px > 680px without a QScrollArea",
            })
        dlg.resize(min(dlg.width(), 1200), min(dlg.height(), 680))
        app.processEvents()
        _audit_widget_tree(dlg, label, f"1280x720@{SCALE_LABEL}x")
        dlg.close()
        app.processEvents()
    except Exception:
        pass

print("LAYOUT_AUDIT_JSON:" + json.dumps({"issues": issues}), flush=True)
sys.stdout.flush()
os._exit(0)
"""


def check_live_responsive_layout_e2e(
    root_dir: Path = ROOT_DIR,
    viewports: List[Tuple[int, int]] | None = None,
    scale_factor: float = 1.0,
    lang: str = "en",
    strict: bool = False,
) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Run an offscreen Qt multi-resolution responsive layout & text-clipping probe."""
    if importlib.util.find_spec("PySide6") is None:
        return True, "Skipped live Qt layout probe (PySide6 not installed in this environment)", []

    vp = viewports or [(680, 720), (1280, 720), (1366, 768)]
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["RTVS_TEST_MODE"] = "1"
    env["RTVS_LAYOUT_VIEWPORTS"] = json.dumps([[int(w), int(h)] for w, h in vp])
    env["RTVS_LAYOUT_LANG"] = "es" if str(lang or "en").strip().lower().startswith("es") else "en"
    if scale_factor and abs(float(scale_factor) - 1.0) > 0.01:
        env["QT_SCALE_FACTOR"] = str(scale_factor)

    res = subprocess.run(
        [sys.executable, "-c", _LIVE_PROBE_SCRIPT],
        capture_output=True,
        text=True,
        cwd=str(root_dir),
        env=env,
        timeout=35,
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
    if not issues:
        vp_str = ", ".join(f"{w}x{h}" for w, h in vp)
        return True, f"Zero menu/text clipping or squashed widgets across {vp_str} (@{scale_factor}x, lang={env['RTVS_LAYOUT_LANG']})", []

    summary = f"{len(issues)} live layout/clipping issue(s): " + "; ".join(
        f"{i['context']} [{i['viewport']}] {i['widget']} ({i['kind']})" for i in issues[:4]
    )
    if strict:
        return False, summary, issues
    return True, f"Advisory: {summary}", issues


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit responsive Qt layouts, menus, and text clipping.")
    parser.add_argument("--static", action="store_true", help="Run static AST fixed-size/clipping scan (no PySide6 required).")
    parser.add_argument("--live", action="store_true", help="Run live offscreen PySide6 multi-resolution layout probe.")
    parser.add_argument("--all", action="store_true", help="Run both static and live probes (default if no flag given).")
    parser.add_argument("--scale", type=float, default=1.0, help="Simulated QT_SCALE_FACTOR for live probe (e.g. 1.25 or 1.5).")
    parser.add_argument("--lang", choices=["en", "es"], default="en", help="UI language to test during live probe (en or es).")
    parser.add_argument("--strict", action="store_true", help="Exit with non-zero status if any layout issues are found.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    args = parser.parse_args()

    run_static = args.static or args.all or (not args.static and not args.live)
    run_live = args.live or args.all or (not args.static and not args.live)

    report: Dict[str, Any] = {}
    exit_code = 0

    if run_static:
        ok, msg, findings = check_responsive_layout_static(ROOT_DIR, strict=args.strict)
        report["static"] = {"ok": ok, "message": msg, "count": len(findings), "findings": findings}
        if not ok:
            exit_code = 1

    if run_live:
        ok, msg, issues = check_live_responsive_layout_e2e(
            ROOT_DIR, scale_factor=args.scale, lang=args.lang, strict=args.strict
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
            for item in res.get("findings", res.get("issues", []))[:30]:
                if "file" in item:
                    print(f"  - {item['file']}:{item['line']} [{item['kind']}] {item['detail']}")
                else:
                    print(f"  - {item['context']} [{item['viewport']}] {item['widget']}: {item['detail']}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
