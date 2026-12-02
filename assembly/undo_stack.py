"""assembly/undo_stack.py — Dedicated Snapshot-Based Undo/Redo Stack for Story Builder.

Provides deterministic, 1-keystroke `Ctrl+Z` / `Ctrl+Y` / `Ctrl+Shift+Z` undo/redo
across ALL Story Builder edits: text typing/deletion, clip pasting, Split, Delete Clip,
Cut Selection, clip-edge trimming/extending, Trim Audio dialog, In/Out padding,
speaker relabeling, and Track Role changes.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Sequence

from PySide6.QtGui import QUndoCommand

from .model import AssemblyClip


def serialize_clips_snapshot(clips: Sequence[AssemblyClip]) -> List[Dict[str, Any]]:
    """Deep-serialize an ordered sequence of AssemblyClips into plain JSON-safe dicts."""
    return [c.to_dict() for c in (clips or [])]


def deserialize_clips_snapshot(snapshot: Sequence[Dict[str, Any]]) -> List[AssemblyClip]:
    """Reconstruct a fresh list of AssemblyClips from a serialized snapshot."""
    return [AssemblyClip.from_dict(dict(item)) for item in (snapshot or []) if isinstance(item, dict)]


class StoryBuilderClipsCommand(QUndoCommand):
    """Atomic snapshot command that restores exact Story Builder clips on undo/redo."""

    def __init__(
        self,
        before_snapshot: Sequence[Dict[str, Any]],
        after_snapshot: Sequence[Dict[str, Any]],
        apply_callback: Callable[[List[AssemblyClip]], None],
        description: str = "Edit Story",
        *,
        already_applied: bool = True,
    ):
        super().__init__(description)
        self._before = [dict(d) for d in before_snapshot]
        self._after = [dict(d) for d in after_snapshot]
        self._apply_callback = apply_callback
        self._skip_first_redo = bool(already_applied)

    def undo(self) -> None:
        self._apply_callback(deserialize_clips_snapshot(self._before))

    def redo(self) -> None:
        if self._skip_first_redo:
            self._skip_first_redo = False
            return
        self._apply_callback(deserialize_clips_snapshot(self._after))


__all__ = [
    "StoryBuilderClipsCommand",
    "serialize_clips_snapshot",
    "deserialize_clips_snapshot",
]
