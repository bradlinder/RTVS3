"""Diagnostic unit tests for Unified Show Profiles (Milestone 3.1)."""
from __future__ import annotations

import ast
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict

from diagnostic_helpers import DiagnosticItem


class _DictSettingsStore:
    """In-memory QSettings stand-in for headless Show Profile tests."""

    def __init__(self, initial: Dict[str, Any] | None = None):
        self._data: Dict[str, Any] = dict(initial or {})

    def value(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def setValue(self, key: str, value: Any) -> None:
        self._data[key] = value

    def contains(self, key: str) -> bool:
        return key in self._data

    def sync(self) -> None:
        pass


class DiagnosticShowProfilesTestsMixin:
    """Tests headless CRUD, sparse/rotating-host invariants, WordPress resolution, and decoupling."""

    def _test_unified_show_profiles_and_sparse_defaults(self, item: DiagnosticItem):
        from id3_tags import save_id3_preset
        from plugins.wordpress.wp_show_profile import apply_wp_show_profile_to_posts
        from show_profiles import (
            apply_show_profile_core,
            delete_show_profile,
            duplicate_show_profile,
            format_profile_summary,
            get_default_show_profile_name,
            get_show_profile,
            load_show_profiles,
            save_show_profile,
            set_default_show_profile_name,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            profiles_path = tmp / "show_profiles.json"
            id3_path = tmp / "id3_presets.json"

            # 1. Save an ID3 Show Preset with rotating-host blank Artist
            save_id3_preset(
                "Morning Brief ID3",
                {
                    "album": "Morning News Brief",
                    "genre": "News",
                    "publisher": "WXYZ Public Radio",
                    "artist": "",  # Rotating host: intentionally blank
                },
                presets_path=id3_path,
            )

            # 2. CRUD: create, load, duplicate, rename, delete
            saved = save_show_profile(
                {
                    "name": "Morning Brief",
                    "mp3_quality": "96k_mono",
                    "embed_mp3_chapters": True,
                    "id3_preset_name": "Morning Brief ID3",
                    "wordpress": {
                        "category_ids": [12],
                        "category_names": ["Morning Brief"],
                        "tags": ["daily", "news"],
                        "author_ids": [],  # Rotating hosts: leave blank!
                        "is_podcast": True,
                        "podcast_feed_ids": [42],
                        "podcast_feeds": ["morning-brief-feed"],
                        "podcast_feed_names": ["Morning Brief Podcast"],
                    },
                },
                profiles_path=profiles_path,
            )
            assert saved["mp3_quality"] == "96k_mono"
            assert saved["embed_mp3_chapters"] is True
            assert saved["wordpress"]["author_ids"] == []

            loaded = load_show_profiles(profiles_path)
            assert "Morning Brief" in loaded
            assert "96k Mono" in format_profile_summary(saved)
            assert "ID3: Morning Brief ID3" in format_profile_summary(saved)

            dup = duplicate_show_profile("Morning Brief", "Weekend Edition", profiles_path=profiles_path)
            assert dup["name"] == "Weekend Edition"
            assert dup["mp3_quality"] == "96k_mono"

            # Rename Weekend Edition -> Weekly Feature
            save_show_profile(
                {"name": "Weekly Feature", "mp3_quality": "192k"},
                profiles_path=profiles_path,
                previous_name="Weekend Edition",
            )
            assert get_show_profile("Weekend Edition", profiles_path=profiles_path) is None
            wf = get_show_profile("Weekly Feature", profiles_path=profiles_path)
            assert wf is not None and wf["mp3_quality"] == "192k"
            assert delete_show_profile("Weekly Feature", profiles_path=profiles_path) is True
            assert delete_show_profile("Nonexistent", profiles_path=profiles_path) is False

            # 3. Sparse core application preserves rotating host / episode ID3 fields
            store = _DictSettingsStore({"mp3_export_quality": "128k"})
            mw = SimpleNamespace(
                settings_store=store,
                project_metadata={
                    "id3_tags": {
                        "title": "Episode 104 - City Budget",
                        "artist": "Guest Host Maria",
                        "year": "2026",
                        "track": "104",
                    }
                },
            )
            summary = apply_show_profile_core(
                saved,
                main_window=mw,
                settings_store=store,
                id3_presets_path=id3_path,
            )
            assert summary["mp3_quality_applied"] == "96k_mono"
            assert summary["embed_mp3_chapters_applied"] is True
            assert summary["id3_preset_applied"] == "Morning Brief ID3"
            assert store.value("mp3_export_quality") == "96k_mono"
            assert mw.project_metadata["show_profile"] == "Morning Brief"
            id3_after = mw.project_metadata["id3_tags"]
            assert id3_after["album"] == "Morning News Brief"
            assert id3_after["genre"] == "News"
            assert id3_after["title"] == "Episode 104 - City Budget"
            assert id3_after["artist"] == "Guest Host Maria"  # Untouched rotating host!
            assert id3_after["track"] == "104"

            # 4. Sparse profile with blank MP3/chapters does NOT overwrite existing QSettings
            minimal = save_show_profile({"name": "Minimal Profile"}, profiles_path=profiles_path)
            assert "No defaults set" in format_profile_summary(minimal)
            res_min = apply_show_profile_core(minimal, main_window=mw, settings_store=store, id3_presets_path=id3_path)
            assert res_min["mp3_quality_applied"] == ""
            assert store.value("mp3_export_quality") == "96k_mono"

            # 5. Default Show Profile persistence
            set_default_show_profile_name("Morning Brief", settings_store=store)
            assert get_default_show_profile_name(settings_store=store) == "Morning Brief"

            # 6. only_if_empty=True preserves existing non-empty ID3 album/genre
            mw_existing = SimpleNamespace(
                settings_store=store,
                project_metadata={"id3_tags": {"album": "Custom Special", "artist": "Host A"}},
            )
            apply_show_profile_core(
                saved,
                main_window=mw_existing,
                settings_store=store,
                id3_presets_path=id3_path,
                only_if_empty=True,
            )
            assert mw_existing.project_metadata["id3_tags"]["album"] == "Custom Special"
            assert mw_existing.project_metadata["id3_tags"]["genre"] == "News"

            # 7. WordPress sparse application: blank authors never clobber rotating hosts
            posts = [
                {
                    "task_label": "Full Episode",
                    "is_parent_episode": True,
                    "start": None,
                    "category_ids": [],
                    "tags": [],
                    "author_ids": [7],
                    "author_term_ids": [70],
                    "is_podcast": False,
                    "podcast_feed": "default",
                    "podcast_feed_ids": [],
                    "podcast_feeds": [],
                },
                {
                    "task_label": "Story 1",
                    "is_parent_episode": False,
                    "start": 10.0,
                    "category_ids": [],
                    "tags": [],
                    "author_ids": [9],
                    "author_term_ids": [90],
                    "is_podcast": False,
                    "podcast_feed": "default",
                    "podcast_feed_ids": [],
                    "podcast_feeds": [],
                },
            ]
            wp_res = apply_wp_show_profile_to_posts(posts, saved)
            assert wp_res["categories_applied"] is True
            assert wp_res["tags_applied"] is True
            assert wp_res["authors_applied"] is False  # Blank in profile -> untouched!
            assert wp_res["podcast_applied"] is True
            assert posts[0]["category_ids"] == [12]
            assert posts[1]["category_ids"] == [12]
            assert posts[0]["tags"] == ["daily", "news"]
            assert posts[0]["author_ids"] == [7]  # Preserved!
            assert posts[1]["author_ids"] == [9]  # Preserved!
            assert posts[0]["is_podcast"] is True
            assert posts[0]["podcast_feed"] == "morning-brief-feed"
            assert posts[0]["podcast_feed_ids"] == [42]
            assert posts[1]["is_podcast"] is False  # Only parent episode got podcast default

            # Name-based fallback resolution + only_if_empty preservation
            name_only_profile = {
                "name": "Name Fallback",
                "wordpress": {
                    "category_names": ["Arts & Culture"],
                    "author_names": ["Jane Reporter"],
                    "tags": ["culture"],
                },
            }
            posts_fallback = [
                {
                    "task_label": "Full Episode",
                    "is_parent_episode": True,
                    "start": None,
                    "category_ids": [99],  # Existing manual category
                    "tags": [],
                    "author_ids": [],
                    "author_term_ids": [],
                }
            ]
            apply_wp_show_profile_to_posts(
                posts_fallback,
                name_only_profile,
                cached_categories=[{"id": 55, "name": "Arts & Culture", "slug": "arts"}],
                cached_authors=[{"id": 3, "term_id": 33, "name": "Jane Reporter"}],
                only_if_empty=True,
            )
            assert posts_fallback[0]["category_ids"] == [99]  # Preserved under only_if_empty
            assert posts_fallback[0]["author_ids"] == [3]
            assert posts_fallback[0]["author_term_ids"] == [33]
            assert posts_fallback[0]["tags"] == ["culture"]

            # 8. Core / plugin decoupling invariant: zero imports from plugins/
            root = Path(__file__).resolve().parent.parent
            for rel in (
                "show_profiles.py",
                "show_profile_dialog.py",
                "preferences_tab_show_profiles.py",
                "export/show_profile_bar.py",
            ):
                tree = ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            assert not alias.name.startswith("plugins"), f"{rel} illegally imports {alias.name}"
                    elif isinstance(node, ast.ImportFrom):
                        mod = node.module or ""
                        assert not mod.startswith("plugins"), f"{rel} illegally imports from {mod}"

        item.status = "PASS"
        item.message = "Unified Show Profiles CRUD, sparse rotating-host defaults, WordPress resolution, and decoupling verified."
