"""wav_space_reclaimer_dialog.py — Reclaim Project WAV Space & Episode Archive dialog."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core_utils import make_dialog_maximizable
from wav_space_reclaimer import (
    archive_finished_episode,
    convert_wav_to_flac_and_relink,
    delete_reaper_sidecars,
    delete_unreferenced_wavs,
    scan_project_wav_candidates,
)


def _fmt_mb(num_bytes: int) -> str:
    mb = max(0, int(num_bytes)) / (1024.0 * 1024.0)
    if mb < 0.1 and num_bytes > 0:
        return f"{max(1, int(num_bytes) // 1024)} KB"
    return f"{mb:.1f} MB"


class ReclaimWavSpaceDialog(QDialog):
    """Dialog to delete unreferenced/superseded WAVs, prune REAPER sidecars, convert masters to FLAC, or archive an episode."""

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

        self.setWindowTitle("Clean Up & Archive Project Media")
        self.setMinimumSize(680, 540)
        self.resize(780, 660)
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
            "Free disk space by removing unreferenced or superseded WAV files, pruning regenerable "
            "REAPER sidecars (.reapeaks, .rpp-bak, .rpp-undo), converting referenced master WAV files "
            "to lossless stereo FLAC (~50% smaller), or archiving a finished episode in one step.",
            self,
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        dir_row = QHBoxLayout()
        self.dir_label = QLabel(str(self._project_dir), self)
        self.dir_label.setWordWrap(True)
        self.browse_btn = QPushButton("Choose Folder...", self)
        self.browse_btn.clicked.connect(lambda _checked=False: self._choose_folder())
        dir_row.addWidget(QLabel("Folder:", self))
        dir_row.addWidget(self.dir_label, 1)
        dir_row.addWidget(self.browse_btn)
        layout.addLayout(dir_row)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll_content = QWidget(scroll)
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(10)

        # 1. Unreferenced & Superseded WAVs
        unref_box = QGroupBox("Unreferenced && Superseded WAVs (Safe to Delete)", scroll_content)
        unref_layout = QVBoxLayout(unref_box)
        self.unref_list = QListWidget(unref_box)
        self.unref_list.setMinimumHeight(96)
        unref_layout.addWidget(self.unref_list, 1)
        unref_btn_row = QHBoxLayout()
        self.unref_summary_label = QLabel("", unref_box)
        self.delete_unref_btn = QPushButton("Delete Selected WAVs", unref_box)
        self.delete_unref_btn.clicked.connect(lambda _checked=False: self._on_delete_unreferenced())
        unref_btn_row.addWidget(self.unref_summary_label, 1)
        unref_btn_row.addWidget(self.delete_unref_btn)
        unref_layout.addLayout(unref_btn_row)
        scroll_layout.addWidget(unref_box, 1)

        # 2. REAPER Sidecars & Backups (.reapeaks, .rpp-bak, .rpp-undo)
        sidecar_box = QGroupBox("REAPER Sidecars && Backups (.reapeaks, .rpp-bak, .rpp-undo)", scroll_content)
        sidecar_layout = QVBoxLayout(sidecar_box)
        self.sidecar_list = QListWidget(sidecar_box)
        self.sidecar_list.setMinimumHeight(88)
        sidecar_layout.addWidget(self.sidecar_list, 1)
        sidecar_btn_row = QHBoxLayout()
        self.sidecar_summary_label = QLabel("", sidecar_box)
        self.select_all_sidecars_btn = QPushButton("Select All Sidecars", sidecar_box)
        self.select_all_sidecars_btn.clicked.connect(lambda _checked=False: self._on_select_all_sidecars())
        self.delete_sidecars_btn = QPushButton("Delete Selected Sidecars", sidecar_box)
        self.delete_sidecars_btn.clicked.connect(lambda _checked=False: self._on_delete_sidecars())
        sidecar_btn_row.addWidget(self.sidecar_summary_label, 1)
        sidecar_btn_row.addWidget(self.select_all_sidecars_btn)
        sidecar_btn_row.addWidget(self.delete_sidecars_btn)
        sidecar_layout.addLayout(sidecar_btn_row)
        scroll_layout.addWidget(sidecar_box, 1)

        # 3. Referenced Master WAVs -> Lossless FLAC
        ref_box = QGroupBox("Referenced Master WAVs (Convert to Lossless FLAC && Relink)", scroll_content)
        ref_layout = QVBoxLayout(ref_box)
        self.ref_list = QListWidget(ref_box)
        self.ref_list.setMinimumHeight(96)
        ref_layout.addWidget(self.ref_list, 1)
        ref_btn_row = QHBoxLayout()
        self.ref_summary_label = QLabel("", ref_box)
        self.convert_flac_btn = QPushButton("Convert Selected to FLAC && Relink", ref_box)
        self.convert_flac_btn.clicked.connect(lambda _checked=False: self._on_convert_to_flac())
        ref_btn_row.addWidget(self.ref_summary_label, 1)
        ref_btn_row.addWidget(self.convert_flac_btn)
        ref_layout.addLayout(ref_btn_row)
        scroll_layout.addWidget(ref_box, 1)

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        bottom_row = QHBoxLayout()
        self.status_label = QLabel("", self)
        self.status_label.setWordWrap(True)
        self.archive_episode_btn = QPushButton("Archive Finished Episode...", self)
        self.archive_episode_btn.setToolTip(
            "Convert all referenced WAV masters to lossless stereo FLAC (relinking .rtvs and .rpp files) "
            "and remove unreferenced WAVs, superseded renders, and REAPER sidecars in one step."
        )
        self.archive_episode_btn.clicked.connect(lambda _checked=False: self._on_archive_finished_episode())
        self.close_btn = QPushButton("Close", self)
        self.close_btn.clicked.connect(lambda _checked=False: self.accept())
        bottom_row.addWidget(self.status_label, 1)
        bottom_row.addWidget(self.archive_episode_btn)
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

        def _rel_label(path_obj: Path) -> str:
            try:
                return str(path_obj.relative_to(self._project_dir))
            except ValueError:
                return str(path_obj)

        # 1. Unreferenced + Superseded WAVs
        self.unref_list.clear()
        unrefs = list(self._scan_result.get("unreferenced_intermediates") or [])
        superseded = list(self._scan_result.get("superseded_reaper_wavs") or [])
        for entry in superseded:
            p: Path = entry["path"]
            sz = int(entry["size_bytes"])
            sup_by: Path = entry["superseded_by"]
            item = QListWidgetItem(
                f"{_rel_label(p)}  ({_fmt_mb(sz)})  — superseded by {sup_by.name}"
            )
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.unref_list.addItem(item)
        for entry in unrefs:
            p = entry["path"]
            sz = int(entry["size_bytes"])
            item = QListWidgetItem(f"{_rel_label(p)}  ({_fmt_mb(sz)})")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.unref_list.addItem(item)
        total_u = int(self._scan_result.get("total_unreferenced_bytes", 0)) + int(
            self._scan_result.get("total_superseded_bytes", 0)
        )
        total_u_count = len(unrefs) + len(superseded)
        self.unref_summary_label.setText(
            f"{total_u_count} file(s) ({_fmt_mb(total_u)})"
            if total_u_count
            else "No unreferenced or superseded WAVs found."
        )
        self.delete_unref_btn.setEnabled(bool(total_u_count))

        # 2. REAPER Sidecars & Backups
        self.sidecar_list.clear()
        sidecars = list(self._scan_result.get("reaper_sidecars") or [])
        kind_labels = {
            "reapeaks": "regenerable waveform peak",
            "rpp_bak": "REAPER backup",
            "rpp_undo": "REAPER undo history",
        }
        for entry in sidecars:
            p = entry["path"]
            sz = int(entry["size_bytes"])
            kind_lbl = kind_labels.get(str(entry.get("kind", "")), "REAPER sidecar")
            item = QListWidgetItem(f"{_rel_label(p)}  ({_fmt_mb(sz)})  — {kind_lbl}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.sidecar_list.addItem(item)
        total_sc = int(self._scan_result.get("total_reaper_sidecars_bytes", 0))
        self.sidecar_summary_label.setText(
            f"{len(sidecars)} file(s) ({_fmt_mb(total_sc)})" if sidecars else "No REAPER sidecar files found."
        )
        self.select_all_sidecars_btn.setEnabled(bool(sidecars))
        self.delete_sidecars_btn.setEnabled(bool(sidecars))

        # 3. Referenced Master WAVs
        self.ref_list.clear()
        refs = list(self._scan_result.get("referenced_masters") or [])
        for entry in refs:
            p = entry["path"]
            sz = int(entry["size_bytes"])
            ref_names = [rp.name for rp in (entry.get("referencing_rtvs") or [])] + [
                rp.name for rp in (entry.get("referencing_rpp") or [])
            ]
            proj_names = ", ".join(ref_names)
            item = QListWidgetItem(f"{_rel_label(p)}  ({_fmt_mb(sz)})  — used by: {proj_names}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.ref_list.addItem(item)
        total_r = int(self._scan_result.get("total_referenced_bytes", 0))
        compressed_count = int(self._scan_result.get("referenced_compressed_count", 0))
        if refs:
            ref_summary = f"{len(refs)} file(s) ({_fmt_mb(total_r)})"
        elif compressed_count > 0:
            ref_summary = "All linked project audio is already compressed (FLAC/MP3) — nothing left to convert."
        else:
            ref_summary = "No uncompressed master WAVs left to convert."
        self.ref_summary_label.setText(ref_summary)
        self.convert_flac_btn.setEnabled(bool(refs))

        has_any_work = bool(total_u_count or sidecars or refs)
        self.archive_episode_btn.setEnabled(has_any_work)

    def _on_select_all_sidecars(self) -> None:
        all_checked = True
        for i in range(self.sidecar_list.count()):
            it = self.sidecar_list.item(i)
            if it and it.checkState() != Qt.CheckState.Checked:
                all_checked = False
                break
        target_state = Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked
        for i in range(self.sidecar_list.count()):
            it = self.sidecar_list.item(i)
            if it:
                it.setCheckState(target_state)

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
            f"Permanently delete {len(selected)} unreferenced/superseded WAV file(s) ({_fmt_mb(total_bytes)})?",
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

    def _on_delete_sidecars(self) -> None:
        selected: List[Path] = []
        total_bytes = 0
        for i in range(self.sidecar_list.count()):
            it = self.sidecar_list.item(i)
            if it and it.checkState() == Qt.CheckState.Checked:
                entry = it.data(Qt.ItemDataRole.UserRole)
                if isinstance(entry, dict) and entry.get("path"):
                    selected.append(entry["path"])
                    total_bytes += int(entry.get("size_bytes", 0))
        if not selected:
            self.status_label.setText("Check one or more REAPER sidecar files to delete.")
            return
        reply = QMessageBox.question(
            self,
            "Delete REAPER Sidecar Files",
            f"Delete {len(selected)} REAPER sidecar/backup file(s) ({_fmt_mb(total_bytes)})?\n\n"
            "Note: .reapeaks files are automatically rebuilt by REAPER if you reopen the project.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        deleted, reclaimed, errors = delete_reaper_sidecars(selected)
        msg = f"Deleted {deleted} sidecar file(s), reclaimed {_fmt_mb(reclaimed)}."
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
            f"Convert {len(selected)} master WAV file(s) to lossless stereo FLAC (~50% smaller), "
            "relink the referencing .rtvs and .rpp project(s), and delete the original WAV after verification?",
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
                rpp_list = entry.get("referencing_rpp") or []
                self.status_label.setText(f"Converting {src_wav.name} to FLAC...")
                QApplication.processEvents()
                try:
                    flac_p, saved = convert_wav_to_flac_and_relink(src_wav, rtvs_list, rpp_files=rpp_list)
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

    def _on_archive_finished_episode(self) -> None:
        refs = self._scan_result.get("referenced_masters") or []
        unrefs = self._scan_result.get("unreferenced_intermediates") or []
        superseded = self._scan_result.get("superseded_reaper_wavs") or []
        sidecars = self._scan_result.get("reaper_sidecars") or []
        if not (refs or unrefs or superseded or sidecars):
            return

        lines = [
            f"Archive finished episode folder:\n{self._project_dir}\n",
            "This will:",
        ]
        if refs:
            lines.append(
                f"• Convert {len(refs)} referenced WAV master(s) ({_fmt_mb(self._scan_result.get('total_referenced_bytes', 0))}) "
                "to lossless stereo FLAC and relink .rtvs / .rpp files"
            )
        if unrefs or superseded:
            u_bytes = int(self._scan_result.get("total_unreferenced_bytes", 0)) + int(
                self._scan_result.get("total_superseded_bytes", 0)
            )
            lines.append(f"• Delete {len(unrefs) + len(superseded)} unreferenced/superseded WAV file(s) ({_fmt_mb(u_bytes)})")
        if sidecars:
            lines.append(
                f"• Delete {len(sidecars)} REAPER sidecar/backup file(s) ({_fmt_mb(self._scan_result.get('total_reaper_sidecars_bytes', 0))})"
            )
        lines.append("\nYour .rtvs, .rpp, lossless .flac, and final .mp3 files will be preserved. Continue?")

        reply = QMessageBox.question(
            self,
            "Archive Finished Episode",
            "\n".join(lines),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            def _progress(msg: str) -> None:
                self.status_label.setText(msg)
                QApplication.processEvents()

            summary = archive_finished_episode(
                self._project_dir,
                active_audio_paths=self._active_audio_paths,
                progress_callback=_progress,
            )
            self.relinked_audio_map.update(summary.get("relinked_audio_map") or {})
        finally:
            QApplication.restoreOverrideCursor()

        errs = summary.get("errors") or []
        if errs:
            QMessageBox.warning(self, "Episode Archive Warnings", "\n".join(errs))

        self.status_label.setText(
            f"Archived episode: {summary['converted_count']} WAV(s) converted to FLAC, "
            f"{summary['deleted_wavs_count']} WAV(s) & {summary['deleted_sidecars_count']} sidecar(s) removed "
            f"(reclaimed {_fmt_mb(summary['bytes_reclaimed'])})."
        )
        self._refresh_scan()


__all__ = ["ReclaimWavSpaceDialog"]
