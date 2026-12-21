"""wav_space_reclaimer_dialog.py — Reclaim Project WAV Space dialog."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core_utils import make_dialog_maximizable
from wav_space_reclaimer import (
    convert_wav_to_flac_and_relink,
    delete_unreferenced_wavs,
    scan_project_wav_candidates,
)


def _fmt_mb(num_bytes: int) -> str:
    return f"{max(0, int(num_bytes)) / (1024.0 * 1024.0):.1f} MB"


class ReclaimWavSpaceDialog(QDialog):
    """Dialog to safely delete unreferenced intermediate WAVs or convert master WAVs to lossless FLAC."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        initial_dir: Optional[Path] = None,
        active_audio_paths: Optional[List[Path]] = None,
    ):
        super().__init__(parent)
        self._main_win: Any = parent
        self._active_audio_paths = list(active_audio_paths or [])
        self._project_dir: Path = (
            Path(initial_dir).expanduser().resolve()
            if initial_dir is not None and Path(initial_dir).is_dir()
            else Path.home()
        )
        self._scan_result: dict = {}
        self.relinked_audio_map: dict[str, Path] = {}

        self.setWindowTitle("Reclaim Project WAV Space")
        self.setMinimumSize(640, 480)
        self.resize(740, 560)
        make_dialog_maximizable(self)
        self._build_ui()
        self._refresh_scan()

        try:
            import ui_i18n

            ui_i18n.localize_widget_tree(self, ui_i18n.get_ui_language(parent))
        except Exception:
            pass

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        desc = QLabel(
            "Free disk space by removing unreferenced intermediate WAV files or converting referenced "
            "master WAV files to lossless FLAC (~50% smaller) while keeping your saved projects playable.",
            self,
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        dir_row = QHBoxLayout()
        self.dir_label = QLabel(str(self._project_dir), self)
        self.dir_label.setWordWrap(True)
        self.browse_btn = QPushButton("Choose Folder...", self)
        self.browse_btn.clicked.connect(self._choose_folder)
        dir_row.addWidget(QLabel("Folder:", self))
        dir_row.addWidget(self.dir_label, 1)
        dir_row.addWidget(self.browse_btn)
        layout.addLayout(dir_row)

        # 1. Unreferenced Intermediate WAVs
        unref_box = QGroupBox("Unreferenced Intermediate WAVs (Safe to Delete)", self)
        unref_layout = QVBoxLayout(unref_box)
        self.unref_list = QListWidget(unref_box)
        unref_layout.addWidget(self.unref_list, 1)
        unref_btn_row = QHBoxLayout()
        self.unref_summary_label = QLabel("", unref_box)
        self.delete_unref_btn = QPushButton("Delete Selected Intermediates", unref_box)
        self.delete_unref_btn.clicked.connect(self._on_delete_unreferenced)
        unref_btn_row.addWidget(self.unref_summary_label, 1)
        unref_btn_row.addWidget(self.delete_unref_btn)
        unref_layout.addLayout(unref_btn_row)
        layout.addWidget(unref_box, 1)

        # 2. Referenced Master WAVs -> Lossless FLAC
        ref_box = QGroupBox("Referenced Master WAVs (Convert to Lossless FLAC & Relink)", self)
        ref_layout = QVBoxLayout(ref_box)
        self.ref_list = QListWidget(ref_box)
        ref_layout.addWidget(self.ref_list, 1)
        ref_btn_row = QHBoxLayout()
        self.ref_summary_label = QLabel("", ref_box)
        self.convert_flac_btn = QPushButton("Convert Selected to FLAC & Relink", ref_box)
        self.convert_flac_btn.clicked.connect(self._on_convert_to_flac)
        ref_btn_row.addWidget(self.ref_summary_label, 1)
        ref_btn_row.addWidget(self.convert_flac_btn)
        ref_layout.addLayout(ref_btn_row)
        layout.addWidget(ref_box, 1)

        bottom_row = QHBoxLayout()
        self.status_label = QLabel("", self)
        self.status_label.setWordWrap(True)
        self.close_btn = QPushButton("Close", self)
        self.close_btn.clicked.connect(self.accept)
        bottom_row.addWidget(self.status_label, 1)
        bottom_row.addWidget(self.close_btn)
        layout.addLayout(bottom_row)

    def _choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Select Project Folder to Scan", str(self._project_dir))
        if chosen:
            self._project_dir = Path(chosen).expanduser().resolve()
            self.dir_label.setText(str(self._project_dir))
            self._refresh_scan()

    def _refresh_scan(self) -> None:
        self._scan_result = scan_project_wav_candidates(
            self._project_dir,
            active_audio_paths=self._active_audio_paths,
        )
        self.unref_list.clear()
        unrefs = self._scan_result.get("unreferenced_intermediates") or []
        for entry in unrefs:
            p: Path = entry["path"]
            sz = int(entry["size_bytes"])
            item = QListWidgetItem(f"{p.relative_to(self._project_dir)}  ({_fmt_mb(sz)})")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.unref_list.addItem(item)
        total_u = int(self._scan_result.get("total_unreferenced_bytes", 0))
        self.unref_summary_label.setText(
            f"{len(unrefs)} file(s) ({_fmt_mb(total_u)})" if unrefs else "No unreferenced WAVs found."
        )
        self.delete_unref_btn.setEnabled(bool(unrefs))

        self.ref_list.clear()
        refs = self._scan_result.get("referenced_masters") or []
        for entry in refs:
            p = entry["path"]
            sz = int(entry["size_bytes"])
            proj_names = ", ".join(rp.name for rp in entry.get("referencing_rtvs") or [])
            item = QListWidgetItem(f"{p.relative_to(self._project_dir)}  ({_fmt_mb(sz)})  — used by: {proj_names}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.ref_list.addItem(item)
        total_r = int(self._scan_result.get("total_referenced_bytes", 0))
        self.ref_summary_label.setText(
            f"{len(refs)} file(s) ({_fmt_mb(total_r)})" if refs else "No referenced master WAVs found."
        )
        self.convert_flac_btn.setEnabled(bool(refs))

    def _on_delete_unreferenced(self) -> None:
        selected: List[Path] = []
        total_bytes = 0
        for i in range(self.unref_list.count()):
            it = self.unref_list.item(i)
            if it and it.checkState() == Qt.CheckState.Checked:
                entry = it.data(Qt.ItemDataRole.UserRole)
                if isinstance(entry, dict) and entry.get("path"):
                    selected.append(entry["path"])
                    total_bytes += int(entry.get("size_bytes", 0))
        if not selected:
            return
        reply = QMessageBox.question(
            self,
            "Delete Unreferenced WAV Files",
            f"Permanently delete {len(selected)} unreferenced intermediate WAV file(s) ({_fmt_mb(total_bytes)})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        deleted, reclaimed, errors = delete_unreferenced_wavs(selected)
        msg = f"Deleted {deleted} file(s), reclaimed {_fmt_mb(reclaimed)}."
        if errors:
            msg += f" ({len(errors)} error(s))"
        self.status_label.setText(msg)
        self._refresh_scan()

    def _on_convert_to_flac(self) -> None:
        selected: List[dict] = []
        for i in range(self.ref_list.count()):
            it = self.ref_list.item(i)
            if it and it.checkState() == Qt.CheckState.Checked:
                entry = it.data(Qt.ItemDataRole.UserRole)
                if isinstance(entry, dict) and entry.get("path"):
                    selected.append(entry)
        if not selected:
            return
        reply = QMessageBox.question(
            self,
            "Convert WAV to Lossless FLAC",
            f"Convert {len(selected)} master WAV file(s) to lossless FLAC (~50% smaller), "
            "relink the referencing .rtvs project(s), and delete the original WAV after verification?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        total_saved = 0
        converted = 0
        errors: List[str] = []
        try:
            for entry in selected:
                src_wav: Path = entry["path"]
                rtvs_list = entry.get("referencing_rtvs") or []
                self.status_label.setText(f"Converting {src_wav.name} to FLAC...")
                QApplication.processEvents()
                try:
                    flac_p, saved = convert_wav_to_flac_and_relink(src_wav, rtvs_list)
                    self.relinked_audio_map[str(src_wav.resolve()).lower()] = flac_p
                    total_saved += saved
                    converted += 1
                except Exception as exc:
                    errors.append(f"{src_wav.name}: {exc}")
        finally:
            QApplication.restoreOverrideCursor()

        msg = f"Converted {converted} file(s) to lossless FLAC, saved {_fmt_mb(total_saved)}."
        if errors:
            QMessageBox.warning(self, "FLAC Conversion Warnings", "\n".join(errors))
        self.status_label.setText(msg)
        self._refresh_scan()


__all__ = ["ReclaimWavSpaceDialog"]
