"""Cross-window graceful Close All Windows IPC using Qt QLocalServer / QLocalSocket.

Each MainWindow registers a lightweight local IPC endpoint (`rtvs3_win_<pid>_<uid>`)
and a tiny JSON discovery marker under `<app_data_dir>/window_ipc/`.
When the user triggers **File -> Close All Windows**, RTVS3 broadcasts a graceful
`CLOSE` command to every sibling RTVS3 window so each runs its normal `closeEvent()`
(preserving unsaved-changes prompts and active-job guards), then closes the current window.
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from core_utils import get_app_data_dir

try:
    from PySide6.QtCore import QCoreApplication, QObject, QThread, QTimer
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
except ImportError:  # pragma: no cover - headless fallback
    QCoreApplication = None  # type: ignore
    QObject = object  # type: ignore
    QThread = None  # type: ignore
    QTimer = None  # type: ignore
    QLocalServer = None  # type: ignore
    QLocalSocket = None  # type: ignore


def get_window_registry_dir() -> Path:
    """Return the directory storing active RTVS3 window IPC endpoint markers."""
    return get_app_data_dir() / "window_ipc"


class WindowCloseListener(QObject):
    """Per-window QLocalServer listening for graceful cross-window close requests."""

    def __init__(
        self,
        on_close_requested: Callable[[], None],
        *,
        registry_dir: Optional[Path] = None,
        parent: Optional[Any] = None,
    ) -> None:
        super().__init__(parent)
        self._on_close_requested = on_close_requested
        self._registry_dir = Path(registry_dir) if registry_dir is not None else get_window_registry_dir()
        self.server_name = f"rtvs3_win_{os.getpid()}_{uuid.uuid4().hex[:8]}"
        self._marker_path = self._registry_dir / f"{self.server_name}.json"
        self._server: Optional[Any] = None
        self._closed = False

    def start(self) -> bool:
        """Start listening for peer close commands and write the discovery marker."""
        if QLocalServer is None or self._closed:
            return False
        try:
            self._registry_dir.mkdir(parents=True, exist_ok=True)
            QLocalServer.removeServer(self.server_name)
            srv = QLocalServer(self)
            if not srv.listen(self.server_name):
                return False
            srv.newConnection.connect(self._handle_connection)
            self._server = srv
            payload = {
                "server_name": self.server_name,
                "pid": os.getpid(),
                "started_at": time.time(),
            }
            self._marker_path.write_text(json.dumps(payload), encoding="utf-8")
            return True
        except Exception:
            return False

    def _handle_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            if sock is None:
                continue
            try:
                if sock.bytesAvailable() == 0:
                    sock.waitForReadyRead(250)
                raw = bytes(sock.readAll().data()).decode("utf-8", errors="ignore").strip().upper()
                if raw.startswith("CLOSE"):
                    sock.write(b"OK\n")
                    sock.flush()
                    sock.waitForBytesWritten(150)
            except Exception:
                raw = ""
            finally:
                try:
                    sock.disconnectFromServer()
                    sock.deleteLater()
                except Exception:
                    pass
            if raw.startswith("CLOSE") and callable(self._on_close_requested):
                app = QCoreApplication.instance() if QCoreApplication is not None else None
                on_gui_thread = (
                    app is not None
                    and QThread is not None
                    and QThread.currentThread() == app.thread()
                )
                if QTimer is not None and on_gui_thread:
                    QTimer.singleShot(0, self, self._on_close_requested)
                else:
                    self._on_close_requested()

    def cleanup(self) -> None:
        """Stop the local IPC server and remove its discovery marker."""
        self._closed = True
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            try:
                if QLocalServer is not None:
                    QLocalServer.removeServer(self.server_name)
            except Exception:
                pass
            self._server = None
        try:
            if self._marker_path.exists():
                self._marker_path.unlink()
        except OSError:
            pass


def _is_pid_running(pid: int) -> bool:
    """Return True if a process with `pid` is currently alive."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if sys.platform == "win32":
        try:
            import ctypes

            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not handle:
                return int(kernel32.GetLastError()) == 5  # ERROR_ACCESS_DENIED => alive
            try:
                exit_code = ctypes.c_ulong(0)
                if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return int(exit_code.value) == STILL_ACTIVE
                return True
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def has_other_open_windows(
    *,
    exclude_server_name: Optional[str] = None,
    registry_dir: Optional[Path] = None,
) -> bool:
    """Return True if at least one other live RTVS3 window is registered.

    Lazily prunes stale marker files whose owning process is no longer running.
    """
    reg_dir = Path(registry_dir) if registry_dir is not None else get_window_registry_dir()
    if not reg_dir.is_dir():
        return False

    found_sibling = False
    for marker in reg_dir.glob("rtvs3_win_*.json"):
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            srv_name = str((data or {}).get("server_name") or marker.stem).strip()
            pid = int((data or {}).get("pid") or 0)
        except Exception:
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass
            continue

        if not srv_name or srv_name == exclude_server_name:
            continue

        if pid > 0 and not _is_pid_running(pid):
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass
            continue

        found_sibling = True

    return found_sibling


def broadcast_graceful_close(
    *,
    exclude_server_name: Optional[str] = None,
    registry_dir: Optional[Path] = None,
    timeout_ms: int = 250,
) -> int:
    """Send a graceful `CLOSE` command to every sibling RTVS3 window and prune stale markers.

    Returns the number of sibling windows notified.
    """
    if QLocalSocket is None:
        return 0
    reg_dir = Path(registry_dir) if registry_dir is not None else get_window_registry_dir()
    if not reg_dir.is_dir():
        return 0

    notified = 0
    for marker in sorted(reg_dir.glob("rtvs3_win_*.json")):
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            srv_name = str((data or {}).get("server_name") or marker.stem).strip()
        except Exception:
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass
            continue

        if not srv_name or srv_name == exclude_server_name:
            continue

        sock = QLocalSocket()
        connected = False
        try:
            sock.connectToServer(srv_name)
            if sock.waitForConnected(timeout_ms):
                connected = True
                sock.write(b"CLOSE\n")
                sock.flush()
                sock.waitForBytesWritten(timeout_ms)
                sock.waitForReadyRead(timeout_ms)
                notified += 1
        except Exception:
            pass
        finally:
            try:
                sock.disconnectFromServer()
                sock.close()
            except Exception:
                pass

        if not connected:
            # Prune stale marker left behind by a previously crashed window
            try:
                marker.unlink(missing_ok=True)
            except OSError:
                pass

    return notified


def close_all_rtvs_windows(
    current_window: Any = None,
    *,
    registry_dir: Optional[Path] = None,
) -> int:
    """Gracefully close all sibling RTVS3 windows (each running its own closeEvent) and `current_window`."""
    listener = getattr(current_window, "_window_close_listener", None) if current_window is not None else None
    exclude_name = getattr(listener, "server_name", None)
    notified = broadcast_graceful_close(
        exclude_server_name=exclude_name,
        registry_dir=registry_dir,
    )
    if current_window is not None and hasattr(current_window, "close"):
        current_window.close()
    return notified


__all__ = [
    "WindowCloseListener",
    "broadcast_graceful_close",
    "close_all_rtvs_windows",
    "get_window_registry_dir",
]
