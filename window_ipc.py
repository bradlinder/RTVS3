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
    """Per-window QLocalServer listening for graceful cross-window close and raise requests."""

    def __init__(
        self,
        on_close_requested: Callable[[], None],
        *,
        on_raise_requested: Optional[Callable[[], None]] = None,
        project_type: str = "standard",
        project_file: str = "",
        registry_dir: Optional[Path] = None,
        parent: Optional[Any] = None,
    ) -> None:
        super().__init__(parent)
        self._on_close_requested = on_close_requested
        self._on_raise_requested = on_raise_requested
        self._project_type = str(project_type or "standard")
        self._project_file = str(project_file or "")
        self._registry_dir = Path(registry_dir) if registry_dir is not None else get_window_registry_dir()
        self.server_name = f"rtvs3_win_{os.getpid()}_{uuid.uuid4().hex[:8]}"
        self._marker_path = self._registry_dir / f"{self.server_name}.json"
        self._started_at: float = 0.0
        self._server: Optional[Any] = None
        self._closed = False

    def _write_marker(self) -> None:
        payload = {
            "server_name": self.server_name,
            "pid": os.getpid(),
            "started_at": self._started_at or time.time(),
            "project_type": self._project_type,
            "project_file": self._project_file,
        }
        try:
            from core_utils import safe_replace

            self._registry_dir.mkdir(parents=True, exist_ok=True)
            tmp_marker = self._marker_path.with_suffix(".json.tmp")
            tmp_marker.write_text(json.dumps(payload), encoding="utf-8")
            safe_replace(tmp_marker, self._marker_path)
        except OSError:
            pass

    def update_metadata(
        self,
        *,
        project_type: Optional[str] = None,
        project_file: Optional[str] = None,
    ) -> None:
        """Update the window's registered workspace mode and open project file path."""
        if project_type is not None:
            self._project_type = str(project_type or "standard")
        if project_file is not None:
            self._project_file = str(project_file or "")
        if self._server is not None and not self._closed:
            self._write_marker()

    def start(self) -> bool:
        """Start listening for peer close/raise commands and write the discovery marker."""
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
            self._started_at = time.time()
            self._write_marker()
            return True
        except Exception:
            return False

    def _invoke_gui_callback(self, callback: Optional[Callable[[], None]]) -> None:
        if not callable(callback):
            return
        app = QCoreApplication.instance() if QCoreApplication is not None else None
        on_gui_thread = (
            app is not None
            and QThread is not None
            and QThread.currentThread() == app.thread()
        )
        if QTimer is not None and on_gui_thread:
            QTimer.singleShot(0, self, callback)
        else:
            callback()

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
                if raw.startswith("CLOSE") or raw.startswith("RAISE") or raw.startswith("ACTIVATE"):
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
            if raw.startswith("CLOSE"):
                self._invoke_gui_callback(self._on_close_requested)
            elif raw.startswith("RAISE") or raw.startswith("ACTIVATE"):
                self._invoke_gui_callback(self._on_raise_requested)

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


def list_sibling_rtvs_windows(
    *,
    exclude_server_name: Optional[str] = None,
    registry_dir: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Return live sibling RTVS3 window metadata dicts, pruning stale markers."""
    reg_dir = Path(registry_dir) if registry_dir is not None else get_window_registry_dir()
    if not reg_dir.is_dir():
        return []

    siblings: list[dict[str, Any]] = []
    for marker in sorted(reg_dir.glob("rtvs3_win_*.json")):
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Invalid marker payload")
            srv_name = str(data.get("server_name") or marker.stem).strip()
            pid = int(data.get("pid") or 0)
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

        siblings.append(
            {
                "server_name": srv_name,
                "pid": pid,
                "project_type": str(data.get("project_type") or "standard"),
                "project_file": str(data.get("project_file") or ""),
                "started_at": float(data.get("started_at") or 0.0),
            }
        )

    return siblings


def has_other_open_windows(
    *,
    exclude_server_name: Optional[str] = None,
    registry_dir: Optional[Path] = None,
) -> bool:
    """Return True if at least one other live RTVS3 window is registered."""
    return bool(
        list_sibling_rtvs_windows(
            exclude_server_name=exclude_server_name,
            registry_dir=registry_dir,
        )
    )


def raise_sibling_rtvs_window(
    server_name: str,
    *,
    timeout_ms: int = 250,
) -> bool:
    """Send a `RAISE` command to a specific sibling RTVS3 window."""
    if QLocalSocket is None or not server_name:
        return False
    sock = QLocalSocket()
    try:
        sock.connectToServer(server_name)
        if not sock.waitForConnected(timeout_ms):
            return False
        sock.write(b"RAISE\n")
        sock.flush()
        sock.waitForBytesWritten(timeout_ms)
        sock.waitForReadyRead(timeout_ms)
        return True
    except Exception:
        return False
    finally:
        try:
            sock.disconnectFromServer()
            sock.close()
        except Exception:
            pass


def bring_window_to_front(window: Any) -> None:
    """Safely unminimize, raise, and activate an RTVS3 MainWindow."""
    if window is None or os.environ.get("RTVS_TEST_MODE"):
        return
    try:
        if hasattr(window, "isMinimized") and window.isMinimized():
            if hasattr(window, "showNormal"):
                window.showNormal()
        if hasattr(window, "raise_"):
            window.raise_()
        if hasattr(window, "activateWindow"):
            window.activateWindow()
    except Exception:
        pass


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
    "bring_window_to_front",
    "broadcast_graceful_close",
    "close_all_rtvs_windows",
    "get_window_registry_dir",
    "has_other_open_windows",
    "list_sibling_rtvs_windows",
    "raise_sibling_rtvs_window",
]
