"""Extended static reliability & security AST gates for scripts/static_wiring_audits.py.

Keeps scripts/static_wiring_audits.py under the 1,000-line ceiling while enforcing
permanent regression gates promoted from deep codebase audits:
1. PySide6 submodule & lazy-import packaging parity (installer/build_tools/config.py)
2. Bare worker.finished.disconnect() trap (severs worker.finished -> thread.quit)
3. WordPressClient direct requests.get/post bypass guard (safe redirect / auth hygiene)
4. Embedded widget .cleanup() propagation on host QDialogs
5. Story Builder is_muted exporter parity (assembly/exporter.py)
6. closeEvent() _is_closing reset before event.ignore()
7. Unaligned np.frombuffer(raw, dtype=np.int16|float32) on subprocess pipe reads
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple


def check_packaging_pyside6_and_lazy_imports(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Verify every PySide6.Qt* import and lazily imported local UI module is registered for frozen builds."""
    cfg_p = root_dir / "installer" / "build_tools" / "config.py"
    if not cfg_p.is_file():
        return True, "installer config absent"
    cfg_t = ast.parse(cfg_p.read_text(encoding="utf-8"))
    used_subs: Set[str] = set()
    hidden_imports: Set[str] = set()
    for n in ast.walk(cfg_t):
        if isinstance(n, ast.Assign):
            for tgt in n.targets:
                if isinstance(tgt, ast.Name) and isinstance(n.value, (ast.List, ast.Tuple, ast.Set)):
                    vals = {e.value for e in n.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
                    if tgt.id == "PYSIDE6_USED_SUBMODULES":
                        used_subs.update(vals)
                    elif tgt.id == "HIDDEN_IMPORTS":
                        hidden_imports.update(vals)

    violations: List[str] = []
    # 1. Every PySide6.Qt* submodule imported in production code must be in PYSIDE6_USED_SUBMODULES
    found_qt_subs: Set[str] = set()
    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        if rel_s.startswith(("plugins/", "installer/")):
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("PySide6.Qt"):
                found_qt_subs.add(n.module.split(".", 1)[1])
    missing_qt = sorted(s for s in found_qt_subs if s not in used_subs)
    if missing_qt:
        violations.append(f"installer/build_tools/config.py PYSIDE6_USED_SUBMODULES missing: {missing_qt}")

    # 2. Function-level lazy imports of local top-level dialog/feature modules in key entrypoints
    local_py_stems = {p.stem for p in root_dir.glob("*.py")}
    top_level_imported: Set[str] = set()
    for rel, tree in trees.items():
        for n in getattr(tree, "body", []):
            if isinstance(n, ast.Import):
                for a in n.names:
                    top_level_imported.add(a.name.split(".")[0])
            elif isinstance(n, ast.ImportFrom) and n.module:
                top_level_imported.add(n.module.split(".")[0])

    lazy_entrypoints = ("ui_dialog_launchers.py", "ui_menus.py", "RadioTVSegmenter.py")
    dev_only_excluded = {"test_runner"}
    missing_lazy: Set[str] = set()
    for ep in lazy_entrypoints:
        ep_p = root_dir / ep
        if not ep_p.is_file():
            continue
        ep_t = ast.parse(ep_p.read_text(encoding="utf-8"))
        for fn in (n for n in ast.walk(ep_t) if isinstance(n, ast.FunctionDef)):
            for sub in ast.walk(fn):
                if isinstance(sub, ast.ImportFrom) and sub.module and sub.level == 0:
                    mod = sub.module.split(".")[0]
                    if mod in local_py_stems and mod not in top_level_imported and mod not in hidden_imports and mod not in dev_only_excluded:
                        missing_lazy.add(mod)
    if missing_lazy:
        violations.append(f"installer/build_tools/config.py HIDDEN_IMPORTS missing lazy local modules: {sorted(missing_lazy)}")

    return (False, "; ".join(violations)) if violations else (True, "Packaging PySide6 & lazy-import parity verified")


def check_bare_worker_finished_disconnect(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Catch bare worker.finished.disconnect() in files that also wire worker.finished -> thread.quit."""
    violations: List[str] = []
    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        has_quit_wire = False
        bare_disconnects: List[int] = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                if (
                    n.func.attr == "connect"
                    and isinstance(n.func.value, ast.Attribute)
                    and n.func.value.attr == "finished"
                    and n.args
                    and isinstance(n.args[0], ast.Attribute)
                    and n.args[0].attr == "quit"
                ):
                    has_quit_wire = True
                elif (
                    n.func.attr == "disconnect"
                    and not n.args
                    and not n.keywords
                    and isinstance(n.func.value, ast.Attribute)
                    and n.func.value.attr == "finished"
                    and isinstance(n.func.value.value, ast.Name)
                    and "worker" in n.func.value.value.id.lower()
                ):
                    bare_disconnects.append(n.lineno)
        if has_quit_wire and bare_disconnects:
            violations.append(
                f"{rel_s}:L{bare_disconnects[0]} bare worker.finished.disconnect() severs worker.finished->thread.quit"
            )
    return (False, "; ".join(violations[:10])) if violations else (True, "Zero bare worker.finished.disconnect() traps")


def check_wordpress_safe_redirect_requests(root_dir: Path) -> Tuple[bool, str]:
    """Ensure WordPressClient uses _get_request/_post_request/_post_multipart instead of bare requests.get/post."""
    wp_p = root_dir / "plugins" / "wordpress" / "client.py"
    if not wp_p.is_file():
        return True, "WordPress client absent"
    tree = ast.parse(wp_p.read_text(encoding="utf-8"))
    allowed_methods = {"_discover_canonical_base", "_get_request", "_post_request", "_post_multipart", "upload_media"}
    violations: List[str] = []
    for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "WordPressClient"):
        for fn in (b for b in cls.body if isinstance(b, ast.FunctionDef) and b.name not in allowed_methods):
            for sub in ast.walk(fn):
                if (
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr in ("get", "post")
                    and isinstance(sub.func.value, ast.Name)
                    and sub.func.value.id == "requests"
                ):
                    violations.append(
                        f"plugins/wordpress/client.py:{sub.lineno} WordPressClient.{fn.name}() uses raw requests.{sub.func.attr}()"
                    )
    return (False, "; ".join(violations[:10])) if violations else (True, "WordPressClient redirect-safe request routing verified")


def check_embedded_cleanup_propagation(root_dir: Path) -> Tuple[bool, str]:
    """Verify known dialogs hosting embedded WordPress tabs/pages propagate .cleanup() on close/done."""
    checks = [
        ("story_metadata_dialog.py", "cleanup"),
        ("preferences_dialog.py", "cleanup"),
        ("export/dialog.py", "_cleanup_embedded_plugin_tabs"),
    ]
    violations: List[str] = []
    for rel, token in checks:
        p = root_dir / rel
        if not p.is_file():
            continue
        src = p.read_text(encoding="utf-8", errors="ignore")
        if token not in src:
            violations.append(f"{rel}: missing embedded widget cleanup call ('{token}')")
    return (False, "; ".join(violations)) if violations else (True, "Embedded plugin widget cleanup propagation verified")


def check_story_builder_muted_exporter_parity(root_dir: Path) -> Tuple[bool, str]:
    """Verify every Story Builder exporter in assembly/exporter.py handles clip.is_muted."""
    exp_p = root_dir / "assembly" / "exporter.py"
    if not exp_p.is_file():
        return True, "assembly/exporter.py absent"
    src = exp_p.read_text(encoding="utf-8")
    tree = ast.parse(src)
    targets = {
        "export_assembly_reaper_rpp",
        "export_assembly_edl",
        "export_assembly_fcpxml",
        "format_broadcast_script_lines",
        "export_assembly_script_docx",
        "export_assembly_script_pdf",
    }
    violations: List[str] = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in targets:
            seg = ast.get_source_segment(src, n) or ""
            if "is_muted" not in seg:
                violations.append(f"assembly/exporter.py:{n.lineno} {n.name}() does not check clip.is_muted")
    return (False, "; ".join(violations)) if violations else (True, "Story Builder muted-clip exporter parity verified")


def check_close_event_is_closing_reset(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Verify closeEvent() resets self._is_closing = False before any event.ignore() after setting it True."""
    violations: List[str] = []
    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef) and n.name == "closeEvent":
                src_p = root_dir / rel
                src = src_p.read_text(encoding="utf-8", errors="ignore")
                fn_src = ast.get_source_segment(src, n) or ""
                if "self._is_closing = True" not in fn_src or "event.ignore()" not in fn_src:
                    continue
                first_true = fn_src.find("self._is_closing = True")
                for m in re.finditer(r"event\.ignore\(\)", fn_src):
                    if m.start() > first_true:
                        preceding = fn_src[max(first_true, m.start() - 160):m.start()]
                        if "self._is_closing = False" not in preceding:
                            violations.append(f"{rel_s}:{n.lineno} closeEvent() calls event.ignore() without resetting self._is_closing = False")
                            break
    return (False, "; ".join(violations)) if violations else (True, "closeEvent() _is_closing reset guards verified")


def check_aligned_pcm_frombuffer(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Verify np.frombuffer(raw, dtype=np.int16|float32) in worker pipe loops has sample-width alignment."""
    violations: List[str] = []
    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        if "worker" not in rel_s.lower():
            continue
        src = (root_dir / rel).read_text(encoding="utf-8", errors="ignore")
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef) and n.name == "run":
                fn_src = ast.get_source_segment(src, n) or ""
                if "stdout.read(" in fn_src and "np.frombuffer(" in fn_src and ("int16" in fn_src or "float32" in fn_src):
                    if not any(tok in fn_src for tok in ("leftover_byte", "& 1", "% 2", "// 2", "// 4")):
                        violations.append(f"{rel_s}:{n.lineno} run() calls np.frombuffer on stdout.read() without byte-alignment guard")
    return (False, "; ".join(violations)) if violations else (True, "Worker PCM pipe np.frombuffer alignment verified")


def check_app_data_store_registry(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Ensure every *.json file under get_app_data_dir() is registered in backup_manager."""
    try:
        from backup_manager import EPHEMERAL_APP_DATA_JSON_FILES, USER_DATA_STORES
    except Exception as exc:
        return False, f"Failed to import backup_manager registry: {exc}"

    known: Set[str] = {spec["filename"] for spec in USER_DATA_STORES} | set(EPHEMERAL_APP_DATA_JSON_FILES)
    unregistered: List[str] = []

    def _flatten_div_chain(node: ast.AST) -> List[str]:
        parts: List[str] = []
        cur = node
        while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
            if isinstance(cur.right, ast.Constant) and isinstance(cur.right.value, str):
                parts.append(cur.right.value)
            else:
                parts.append("<dyn>")
            cur = cur.left
        parts.reverse()
        root_src = ast.unparse(cur) if hasattr(ast, "unparse") else ""
        if "get_app_data_dir" in root_src or "storage_dir" in root_src:
            return parts
        return []

    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        if rel_s.startswith(("diagnostics/", "scripts/")):
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
                if isinstance(n.right, ast.Constant) and isinstance(n.right.value, str) and n.right.value.endswith(".json"):
                    chain = _flatten_div_chain(n)
                    if not chain:
                        continue
                    rel_json = "/".join(chain)
                    base_json = chain[-1]
                    if rel_json not in known and base_json not in known:
                        unregistered.append(f"{rel_s}:{n.lineno} ({rel_json})")

    if unregistered:
        return (
            False,
            "Unregistered get_app_data_dir() JSON store(s) not in backup_manager.USER_DATA_STORES or "
            f"EPHEMERAL_APP_DATA_JSON_FILES: {', '.join(sorted(set(unregistered)))}",
        )
    return True, f"All get_app_data_dir() JSON stores registered ({len(USER_DATA_STORES)} backed up)"


def check_show_profile_wp_field_consumption(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Verify every WordPress post dict key written by wp_show_profile.py is consumed during export."""
    wp_prof_rel = Path("plugins/wordpress/wp_show_profile.py")
    export_dest_rel = Path("plugins/wordpress/export_destination.py")
    client_rel = Path("plugins/wordpress/client.py")

    def _get_tree(rel: Path) -> ast.AST | None:
        for k, v in trees.items():
            k_norm = k.as_posix() if hasattr(k, "as_posix") else str(k).replace("\\", "/")
            if k_norm == rel.as_posix():
                return v
        p = root_dir / rel
        if p.is_file():
            try:
                return ast.parse(p.read_text(encoding="utf-8", errors="ignore"), filename=str(p))
            except SyntaxError:
                return None
        return None

    prof_tree = _get_tree(wp_prof_rel)
    dest_tree = _get_tree(export_dest_rel)
    client_tree = _get_tree(client_rel)
    if not prof_tree or not dest_tree or not client_tree:
        return True, "Show Profile WordPress boundary check skipped (WordPress plugin files not present)"

    # 1. Collect every literal string key assigned to `post["<key>"] = ...` in apply_wp_show_profile_to_posts()
    written_keys: Set[str] = set()
    for node in ast.walk(prof_tree):
        if isinstance(node, ast.FunctionDef) and node.name == "apply_wp_show_profile_to_posts":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign):
                    for target in sub.targets:
                        if (
                            isinstance(target, ast.Subscript)
                            and isinstance(target.value, ast.Name)
                            and target.value.id == "post"
                            and isinstance(target.slice, ast.Constant)
                            and isinstance(target.slice.value, str)
                        ):
                            written_keys.add(target.slice.value)

    if not written_keys:
        return True, "No WordPress post keys written by wp_show_profile.py"

    # 2. Verify each written key is read from `post` inside export_destination.py
    dest_read_keys: Set[str] = set()
    for sub in ast.walk(dest_tree):
        if (
            isinstance(sub, ast.Call)
            and isinstance(sub.func, ast.Attribute)
            and sub.func.attr == "get"
            and isinstance(sub.func.value, ast.Name)
            and sub.func.value.id == "post"
            and sub.args
            and isinstance(sub.args[0], ast.Constant)
            and isinstance(sub.args[0].value, str)
        ):
            dest_read_keys.add(sub.args[0].value)
        elif (
            isinstance(sub, ast.Subscript)
            and isinstance(sub.value, ast.Name)
            and sub.value.id == "post"
            and isinstance(sub.slice, ast.Constant)
            and isinstance(sub.slice.value, str)
        ):
            dest_read_keys.add(sub.slice.value)

    # 3. Verify execute_wordpress_upload() in client.py accepts every parameter name matching those keys
    upload_params: Set[str] = set()
    for node in ast.walk(client_tree):
        if isinstance(node, ast.FunctionDef) and node.name == "execute_wordpress_upload":
            upload_params.update(a.arg for a in node.args.args)
            upload_params.update(a.arg for a in node.args.kwonlyargs)
            break

    missing_in_dest = sorted(written_keys - dest_read_keys)
    missing_in_upload = sorted(written_keys - upload_params)
    problems: List[str] = []
    if missing_in_dest:
        problems.append(
            f"wp_show_profile.py writes post key(s) never read in export_destination.py: {', '.join(missing_in_dest)}"
        )
    if missing_in_upload:
        problems.append(
            f"wp_show_profile.py writes post key(s) missing from execute_wordpress_upload() parameters: {', '.join(missing_in_upload)}"
        )
    if problems:
        return False, "; ".join(problems)
    return True, f"All {len(written_keys)} WordPress Show Profile post keys consumed end-to-end"


def check_preferences_terminal_consumption(root_dir: Path, trees: Dict[Any, ast.AST]) -> Tuple[bool, str]:
    """Flag QSettings keys written in Preferences tabs that are never read by any runtime module."""
    pref_files = {
        "preferences_dialog.py",
        "preferences_tabs_core.py",
        "preferences_tabs_media.py",
        "preferences_tab_daw.py",
        "preferences_tab_story_builder.py",
        "preferences_tab_show_profiles.py",
        "plugins/wordpress/client.py",
        "plugins/youtube/plugin.py",
    }
    reset_prefixes = ("preferences_reset",)
    allowlisted = frozenset({
        "reaper_include_word_markers",  # Backward-compat mirror kept for older REAPER companion scripts
        "gpu_acceleration_enabled",  # Read indirectly via helper in gpu_acceleration.py
    })
    written: Dict[str, List[str]] = {}
    external_reads: Set[str] = set()

    for rel, tree in trees.items():
        rel_s = rel.as_posix() if hasattr(rel, "as_posix") else str(rel)
        is_pref = rel_s in pref_files
        is_reset = any(rel_s.startswith(p) for p in reset_prefixes)
        for n in ast.walk(tree):
            if (
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.args
                and isinstance(n.args[0], ast.Constant)
                and isinstance(n.args[0].value, str)
            ):
                key = n.args[0].value
                if is_pref and n.func.attr == "setValue":
                    written.setdefault(key, []).append(rel_s)
                elif not is_pref and not is_reset and n.func.attr == "value":
                    external_reads.add(key)

    dead = sorted(k for k in written if k not in external_reads and k not in allowlisted)
    if dead:
        return (
            False,
            f"Preferences QSettings key(s) never read outside Preferences/Reset: {', '.join(dead)}",
        )
    return True, f"All {len(written)} Preferences QSettings keys consumed at runtime"


def run_extended_static_audit_rules(root_dir: Path, trees: Dict[Any, ast.AST]) -> List[str]:
    """Run all 10 extended static audit rules and return a list of violation strings (empty = all pass)."""
    checks = (
        check_packaging_pyside6_and_lazy_imports(root_dir, trees),
        check_bare_worker_finished_disconnect(root_dir, trees),
        check_wordpress_safe_redirect_requests(root_dir),
        check_embedded_cleanup_propagation(root_dir),
        check_story_builder_muted_exporter_parity(root_dir),
        check_close_event_is_closing_reset(root_dir, trees),
        check_aligned_pcm_frombuffer(root_dir, trees),
        check_app_data_store_registry(root_dir, trees),
        check_show_profile_wp_field_consumption(root_dir, trees),
        check_preferences_terminal_consumption(root_dir, trees),
    )
    return [msg for ok, msg in checks if not ok]
