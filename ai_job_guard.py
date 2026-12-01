"""ai_job_guard.py — Cross-process active AI job registry and contention warning."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import List, Tuple

_LOCK_DIR = Path(tempfile.gettempdir()) / "rtvs_active_ai_jobs"


def _is_pid_alive(pid: int) -> bool:
    """Return True if a process with the given PID is currently running."""
    if pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong()
                if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return exit_code.value == 259  # STILL_ACTIVE
                return True
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except Exception:
        return False


def register_active_ai_job(stage: str, pid: int | None = None) -> None:
    """Record an active AI job for the current process."""
    cur_pid = os.getpid() if pid is None else int(pid)
    try:
        _LOCK_DIR.mkdir(parents=True, exist_ok=True)
        lock_file = _LOCK_DIR / f"{cur_pid}.json"
        payload = {"pid": cur_pid, "stage": str(stage or "AI Processing"), "started_at": time.time()}
        lock_file.write_text(json.dumps(payload), encoding="utf-8")
    except Exception:
        pass


def unregister_active_ai_job(pid: int | None = None) -> None:
    """Remove the active AI job marker for the current process."""
    cur_pid = os.getpid() if pid is None else int(pid)
    try:
        lock_file = _LOCK_DIR / f"{cur_pid}.json"
        if lock_file.exists():
            lock_file.unlink()
    except Exception:
        pass


def get_other_active_ai_jobs(current_pid: int | None = None) -> List[Tuple[int, str]]:
    """Return active (pid, stage) pairs for other running RTVS windows, pruning stale entries."""
    cur_pid = os.getpid() if current_pid is None else int(current_pid)
    if not _LOCK_DIR.is_dir():
        return []
    active: List[Tuple[int, str]] = []
    for entry in _LOCK_DIR.glob("*.json"):
        try:
            data = json.loads(entry.read_text(encoding="utf-8"))
            pid = int(data.get("pid", 0))
            stage = str(data.get("stage") or "AI Processing")
        except Exception:
            try:
                entry.unlink()
            except Exception:
                pass
            continue
        if pid == cur_pid:
            continue
        if not _is_pid_alive(pid):
            try:
                entry.unlink()
            except Exception:
                pass
            continue
        active.append((pid, stage))
    return active


def confirm_concurrent_ai_job(parent, requested_stage: str) -> bool:
    """Warn if another RTVS window is already running an AI job. Returns True to proceed."""
    others = get_other_active_ai_jobs()
    if not others:
        return True
    try:
        from PySide6.QtWidgets import QMessageBox
    except ImportError:
        from qt_compat import _ensure_pyside6_fallback
        _ensure_pyside6_fallback()
        from PySide6.QtWidgets import QMessageBox

    stages = ", ".join(stage for _, stage in others)
    res = QMessageBox.warning(
        parent,
        "Concurrent AI Processing",
        f"Another RTVS window is currently running an AI job ({stages}).\n\n"
        f"Starting {requested_stage} at the same time may cause heavy CPU/memory contention "
        f"and slow down both windows. For multiple files, Tools > Batch Process queues jobs sequentially.\n\n"
        f"Do you want to continue anyway?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel,
    )
    return res == QMessageBox.StandardButton.Yes
