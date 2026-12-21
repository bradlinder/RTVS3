"""Safe REAPER action registration and non-overwriting shortcut sync (`reaper-kb.ini`).

100% pure-Python (zero PySide6/Qt GUI dependencies):
- Registers installed RTVS3 Lua scripts in REAPER's `reaper-kb.ini` Action List (`SCR` entries).
- Optionally assigns intuitive 3-key `Alt+Shift+<Letter>` shortcuts (`KEY 21 <vk> _<cmd_id> 0`)
  strictly without overwriting any existing REAPER shortcut or user binding.
- Backs up `reaper-kb.ini` to `reaper-kb.ini.rtvs3.bak` before any edit and skips modifying
  `reaper-kb.ini` while REAPER is running (since REAPER overwrites `reaper-kb.ini` on exit).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from core_utils import safe_replace

# REAPER KEY flags: 1 (virtkey) | 4 (Shift) | 16 (Alt/Option) = 21
REAPER_FLAGS_ALT_SHIFT = 21


@dataclass(frozen=True)
class ReaperScriptSpec:
    """Metadata and optional default shortcut for a bundled RTVS3 ReaScript."""

    filename: str
    cmd_id: str
    description: str
    short_label: str
    default_key_letter: Optional[str] = None
    default_flags: int = REAPER_FLAGS_ALT_SHIFT

    @property
    def default_shortcut_label(self) -> Optional[str]:
        if not self.default_key_letter:
            return None
        return f"Alt+Shift+{self.default_key_letter.upper()}"

    @property
    def default_vk_code(self) -> Optional[int]:
        if not self.default_key_letter:
            return None
        return ord(self.default_key_letter.upper())


RTVS3_REAPER_SCRIPT_SPECS: Tuple[ReaperScriptSpec, ...] = (
    ReaperScriptSpec(
        filename="rtvs_reaper_return_audio.lua",
        cmd_id="RS_RTVS3_RETURN_AUDIO",
        description="Custom: RTVS3: Render Processed Audio & Return to RTVS",
        short_label="Render Processed Audio & Return to RTVS",
        default_key_letter="R",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_dock.lua",
        cmd_id="RS_RTVS3_DOCK",
        description="Custom: RTVS3: Open Transcript Dock",
        short_label="Open Transcript Dock",
        default_key_letter="D",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_companion.lua",
        cmd_id="RS_RTVS3_COMPANION",
        description="Custom: RTVS3: Paste Latest Clip",
        short_label="Paste Latest Clip",
        default_key_letter="V",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_pull_editorial.lua",
        cmd_id="RS_RTVS3_PULL_EDITORIAL",
        description="Custom: RTVS3: Return Clip Edits Only to Story Builder (No Audio Render)",
        short_label="Return Clip Edits Only to Story Builder (No Audio Render)",
        default_key_letter="B",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_sync_dialogue.lua",
        cmd_id="RS_RTVS3_SYNC_DIALOGUE",
        description="Custom: RTVS3: Sync Dialogue Update",
        short_label="Sync Dialogue Update",
        default_key_letter="U",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_live_playhead.lua",
        cmd_id="RS_RTVS3_LIVE_PLAYHEAD",
        description="Custom: RTVS3: Toggle Live Playhead Sync",
        short_label="Toggle Live Playhead Sync",
        default_key_letter="L",
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_sync.lua",
        cmd_id="RS_RTVS3_SYNC",
        description="Custom: RTVS3: Sync Session",
        short_label="Sync Session",
        default_key_letter=None,
    ),
    ReaperScriptSpec(
        filename="rtvs_reaper_auto_sync.lua",
        cmd_id="RS_RTVS3_AUTO_SYNC",
        description="Custom: RTVS3: Auto-Sync Watcher",
        short_label="Auto-Sync Watcher",
        default_key_letter=None,
    ),
)

_SPEC_BY_FILENAME: Dict[str, ReaperScriptSpec] = {
    spec.filename: spec for spec in RTVS3_REAPER_SCRIPT_SPECS
}

# Known REAPER factory Main-section Alt+Shift shortcuts that do not appear in reaper-kb.ini
# unless overridden; never claim these automatically.
REAPER_FACTORY_RESERVED_MAIN_COMBOS: Set[Tuple[int, int]] = {
    (REAPER_FLAGS_ALT_SHIFT, ord("C")),  # Create measure from time selection (detect tempo)
    (REAPER_FLAGS_ALT_SHIFT, ord("E")),  # Toggle inline MIDI editor
    (REAPER_FLAGS_ALT_SHIFT, ord("G")),  # Grouping variants
    (REAPER_FLAGS_ALT_SHIFT, ord("M")),  # Toggle master track visibility / MIDI
    (REAPER_FLAGS_ALT_SHIFT, ord("P")),  # Options: Toggle ripple editing
    (REAPER_FLAGS_ALT_SHIFT, ord("S")),  # Stretch marker / snapping variants
    (REAPER_FLAGS_ALT_SHIFT, ord("T")),  # Toggle take lanes / timebase default
}

_SCR_LINE_RE = re.compile(
    r'^SCR\s+\d+\s+(\d+)\s+(\S+)\s+"([^"]*)"\s+(?:"([^"]*)"|(\S+))\s*$'
)
_KEY_LINE_RE = re.compile(
    r"^KEY\s+(\d+)\s+(\d+)\s+(\S+)\s+(\d+)(?:\s+#.*)?$"
)


@dataclass
class ReaperKbRegistrationResult:
    """Summary of registering RTVS3 Lua scripts and shortcuts in `reaper-kb.ini`."""

    ok: bool = True
    skipped_reaper_running: bool = False
    kb_ini_path: Optional[Path] = None
    backup_path: Optional[Path] = None
    registered_scripts: List[str] = field(default_factory=list)
    already_registered: List[str] = field(default_factory=list)
    assigned_shortcuts: List[Tuple[str, str]] = field(default_factory=list)
    skipped_conflicts: List[Tuple[str, str]] = field(default_factory=list)
    already_bound_scripts: List[Tuple[str, str]] = field(default_factory=list)
    message: str = ""


def is_reaper_running() -> bool:
    """Return True if a REAPER desktop process is currently running."""
    try:
        if sys.platform == "win32":
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            res = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq reaper.exe", "/NH"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                creationflags=flags,
                shell=False,
            )
            return res.returncode == 0 and "reaper.exe" in (res.stdout or "").lower()
        posix_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        res = subprocess.run(
            ["pgrep", "-ix", "reaper"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5,
            creationflags=posix_flags,
            shell=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def resolve_reaper_kb_ini_path(scripts_dest_dir: Path) -> Optional[Path]:
    """Derive the REAPER resource root `reaper-kb.ini` path from a Scripts destination folder."""
    dest = Path(scripts_dest_dir)
    name_l = dest.name.strip().lower()
    parent_l = dest.parent.name.strip().lower() if dest.parent else ""
    if name_l == "rtvs3" and parent_l == "scripts":
        resource_dir = dest.parent.parent
    elif name_l == "scripts":
        resource_dir = dest.parent
    elif parent_l == "scripts":
        resource_dir = dest.parent.parent
    else:
        return None
    if not resource_dir.is_dir():
        return None
    return resource_dir / "reaper-kb.ini"


def _normalize_script_rel_path(raw_path: str) -> str:
    return raw_path.strip().replace("\\", "/").lstrip("/").lower()


def register_reaper_scripts_in_kb_ini(
    scripts_dest_dir: Path,
    installed_filenames: Sequence[str],
    *,
    assign_default_shortcuts: bool = True,
    check_running_reaper: bool = True,
    kb_ini_path: Optional[Path] = None,
) -> ReaperKbRegistrationResult:
    """Register installed RTVS3 Lua scripts in `reaper-kb.ini` without overwriting existing shortcuts."""
    result = ReaperKbRegistrationResult()
    ini_path = Path(kb_ini_path) if kb_ini_path is not None else resolve_reaper_kb_ini_path(scripts_dest_dir)
    if ini_path is None:
        result.ok = False
        result.message = "Could not locate REAPER resource folder for reaper-kb.ini."
        return result
    result.kb_ini_path = ini_path

    if check_running_reaper and is_reaper_running():
        result.ok = True
        result.skipped_reaper_running = True
        result.message = (
            "REAPER is currently open, so Action List registration and default shortcuts were skipped "
            "(REAPER overwrites reaper-kb.ini when it closes). Close REAPER and run Install REAPER Scripts again "
            "to auto-register actions and shortcuts."
        )
        return result

    existing_text = ""
    newline = "\r\n" if os.name == "nt" else "\n"
    if ini_path.is_file():
        try:
            existing_text = ini_path.read_text(encoding="utf-8", errors="replace")
            if "\r\n" in existing_text:
                newline = "\r\n"
            elif "\n" in existing_text:
                newline = "\n"
        except Exception as exc:
            result.ok = False
            result.message = f"Could not read {ini_path}: {exc}"
            return result

    existing_lines = existing_text.splitlines()

    # Map normalized script path -> existing cmd_id (in Main section 0)
    script_path_to_cmd_id: Dict[str, str] = {}
    existing_cmd_ids: Set[str] = set()
    bound_combos_main: Set[Tuple[int, int]] = set(REAPER_FACTORY_RESERVED_MAIN_COMBOS)
    bound_actions_main: Set[str] = set()

    for line in existing_lines:
        stripped = line.strip()
        if not stripped:
            continue
        m_scr = _SCR_LINE_RE.match(stripped)
        if m_scr:
            section, cmd_id, _desc, quoted_path, unquoted_path = m_scr.groups()
            rel_path = quoted_path if quoted_path is not None else (unquoted_path or "")
            existing_cmd_ids.add(cmd_id)
            if section == "0":
                script_path_to_cmd_id[_normalize_script_rel_path(rel_path)] = cmd_id
            continue
        m_key = _KEY_LINE_RE.match(stripped)
        if m_key:
            flags_s, vk_s, action_id, section = m_key.groups()
            if section == "0":
                try:
                    bound_combos_main.add((int(flags_s), int(vk_s)))
                except ValueError:
                    pass
                bound_actions_main.add(action_id)

    rel_prefix = "RTVS3/" if Path(scripts_dest_dir).name.strip().lower() == "rtvs3" else ""
    new_lines: List[str] = []

    for fname in installed_filenames:
        spec = _SPEC_BY_FILENAME.get(fname)
        if spec is None:
            continue
        rel_path = f"{rel_prefix}{spec.filename}"
        norm_rel = _normalize_script_rel_path(rel_path)

        active_cmd_id = script_path_to_cmd_id.get(norm_rel)
        if active_cmd_id:
            result.already_registered.append(spec.short_label)
        else:
            active_cmd_id = spec.cmd_id
            if active_cmd_id in existing_cmd_ids:
                result.already_registered.append(spec.short_label)
            else:
                new_lines.append(
                    f'SCR 4 0 {active_cmd_id} "{spec.description}" "{rel_path}"'
                )
                existing_cmd_ids.add(active_cmd_id)
                script_path_to_cmd_id[norm_rel] = active_cmd_id
                result.registered_scripts.append(spec.short_label)

        if assign_default_shortcuts and spec.default_vk_code is not None and spec.default_shortcut_label:
            action_token = f"_{active_cmd_id}"
            combo = (spec.default_flags, spec.default_vk_code)
            if action_token in bound_actions_main:
                result.already_bound_scripts.append((spec.short_label, spec.default_shortcut_label))
            elif combo in bound_combos_main:
                result.skipped_conflicts.append((spec.short_label, spec.default_shortcut_label))
            else:
                new_lines.append(
                    f"KEY {spec.default_flags} {spec.default_vk_code} {action_token} 0"
                )
                bound_combos_main.add(combo)
                bound_actions_main.add(action_token)
                result.assigned_shortcuts.append((spec.short_label, spec.default_shortcut_label))

    if new_lines:
        if ini_path.is_file():
            backup_path = ini_path.with_name(ini_path.name + ".rtvs3.bak")
            try:
                if not backup_path.exists():
                    shutil.copy2(ini_path, backup_path)
                result.backup_path = backup_path
            except Exception:
                pass

        combined = existing_lines + new_lines
        out_text = newline.join(combined) + newline
        tmp_path = ini_path.with_name(f".{ini_path.name}.rtvs3.tmp")
        try:
            ini_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(out_text, encoding="utf-8")
            safe_replace(tmp_path, ini_path)
        except Exception as exc:
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass
            result.ok = False
            result.message = f"Failed to update {ini_path}: {exc}"
            return result

    result.ok = True
    return result


def format_kb_registration_summary(res: ReaperKbRegistrationResult) -> str:
    """Format a plain-language summary of `reaper-kb.ini` registration and shortcut results."""
    if res.skipped_reaper_running:
        return res.message
    if not res.ok:
        return res.message or "Action List registration was skipped."

    lines: List[str] = []
    total_reg = len(res.registered_scripts) + len(res.already_registered)
    if total_reg:
        if len(res.registered_scripts) == 0:
            lines.append(
                f"REAPER Action List: All {len(res.already_registered)} action(s) are already registered and up to date."
            )
        else:
            lines.append(
                f"REAPER Action List: {len(res.registered_scripts)} new action(s) registered "
                f"({len(res.already_registered)} already registered)."
            )
    if res.assigned_shortcuts:
        lines.append("Default shortcuts assigned (non-overwriting):")
        for label, shortcut in res.assigned_shortcuts:
            lines.append(f"  - {shortcut}: {label}")
    if res.already_bound_scripts:
        lines.append(
            f"{len(res.already_bound_scripts)} RTVS3 action(s) kept your existing shortcut."
        )
    if res.skipped_conflicts:
        lines.append("Shortcuts skipped to avoid overwriting existing REAPER bindings (left unassigned):")
        for label, shortcut in res.skipped_conflicts:
            lines.append(f"  - {shortcut} ({label}) — assign manually in REAPER Actions ('?') if desired")
    if res.backup_path:
        lines.append(f"Backup saved to: {res.backup_path.name}")
    return "\n".join(lines)
