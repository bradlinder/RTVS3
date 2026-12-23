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

    def allKeys(self) -> list[str]:
        if getattr(self, "_in_group", None):
            prefix = f"{self._in_group}/"
            return [k[len(prefix):] for k in self._data if k.startswith(prefix)]
        return list(self._data.keys())

    def remove(self, key: str) -> None:
        self._data.pop(key, None)

    def beginGroup(self, prefix: str) -> None:
        self._in_group = prefix

    def endGroup(self) -> None:
        self._in_group = None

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

            # 9. Case-insensitive save/delete & dirty-state propagation
            save_show_profile(
                {"name": "Morning Brief", "mp3_quality": "128k"},
                profiles_path=profiles_path,
            )
            save_show_profile(
                {"name": "morning brief", "mp3_quality": "192k"},
                profiles_path=profiles_path,
            )
            all_after_case = load_show_profiles(profiles_path)
            assert sum(1 for k in all_after_case if k.casefold() == "morning brief") == 1
            assert all_after_case["morning brief"]["mp3_quality"] == "192k"
            assert delete_show_profile("MORNING BRIEF", profiles_path=profiles_path) is True
            assert get_show_profile("morning brief", profiles_path=profiles_path) is None

            dirty_calls: list[str] = []
            mw_dirty = SimpleNamespace(
                settings_store=store,
                project_metadata={"id3_tags": {}},
                mark_project_dirty=lambda reason="": dirty_calls.append(reason),
            )
            apply_show_profile_core(
                saved,
                main_window=mw_dirty,
                settings_store=store,
                id3_presets_path=id3_path,
                only_if_empty=False,
            )
            assert len(dirty_calls) == 1
            dirty_calls.clear()
            apply_show_profile_core(
                saved,
                main_window=mw_dirty,
                settings_store=store,
                id3_presets_path=id3_path,
                only_if_empty=True,
            )
            assert dirty_calls == []

            # 10. ShowProfileEditorDialog preserves uncached WP IDs when fallback text unchanged
            try:
                from PySide6.QtWidgets import QApplication
                from show_profile_dialog import ShowProfileEditorDialog

                if QApplication.instance() is not None:
                    empty_store = _DictSettingsStore()
                    dlg = ShowProfileEditorDialog(
                        profile={
                            "name": "Uncached WP Show",
                            "wordpress": {
                                "category_ids": [12, 34],
                                "category_names": ["News", "Local"],
                                "author_ids": [5],
                                "author_term_ids": [55],
                                "author_names": ["Alex Host"],
                            },
                        },
                        settings_store=empty_store,
                    )
                    collected = dlg.collect_profile()
                    assert collected["wordpress"]["category_ids"] == [12, 34]
                    assert collected["wordpress"]["author_ids"] == [5]
                    assert collected["wordpress"]["author_term_ids"] == [55]
                    dlg.deleteLater()
            except ImportError:
                pass

            # 11. Backup & Restore round-trips user data stores (incl. base64 cover art),
            # skips missing machine-specific paths, and stays backward-compatible with 3.8.0.
            import json as _json
            from backup_manager import (
                BACKUP_FORMAT_IDENTIFIER,
                apply_backup_payload,
                compute_data_checksum,
                create_backup_payload,
                export_local_backup,
                verify_backup_payload,
            )

            src_appdata = tmp / "src_appdata"
            dst_appdata = tmp / "dst_appdata"
            src_appdata.mkdir(parents=True, exist_ok=True)
            dst_appdata.mkdir(parents=True, exist_ok=True)

            (src_appdata / "voice_profiles.json").write_text(
                _json.dumps({"profiles": [{"id": "vp1", "name": "Host A", "vector": [0.1, 0.2]}]}),
                encoding="utf-8",
            )
            (src_appdata / "id3_presets.json").write_text(
                _json.dumps(
                    {
                        "Morning Brief ID3": {
                            "album": "Morning News Brief",
                            "cover_b64": "YWJj",
                            "cover_mime": "image/jpeg",
                        }
                    }
                ),
                encoding="utf-8",
            )
            (src_appdata / "show_profiles.json").write_text(
                _json.dumps({"version": 1, "profiles": {"Morning Brief": {"name": "Morning Brief", "mp3_quality": "96k_mono"}}}),
                encoding="utf-8",
            )

            bkp_store = _DictSettingsStore(
                {
                    "language": "es",
                    "default_projects_dir": str(tmp / "nonexistent_dir_on_target"),
                    "wp_site_url": "https://station.example.org",
                    "wp_username": "producer_alice",
                    "wp_pass_producer_alice": "super-secret-app-password",
                    "wp_pass_producer_alice_enc": False,
                }
            )
            payload = create_backup_payload(settings_store=bkp_store, app_data_dir=src_appdata)
            assert payload["schema_version"] == "3.9.0"
            assert "voice_profiles" in payload["data"]
            assert "id3_presets" in payload["data"]
            assert "show_profiles" in payload["data"]
            assert payload["data"]["preferences"].get("wp_site_url") == "https://station.example.org"
            assert "wp_username" not in payload["data"]["preferences"]
            assert "wp_pass_producer_alice" not in payload["data"]["preferences"]
            assert "wp_pass_producer_alice_enc" not in payload["data"]["preferences"]
            ok_v, msg_v, _ = verify_backup_payload(payload)
            assert ok_v, msg_v

            # Terminal-sink check: exported .rtvs-settings file on disk omits WP login credentials
            backup_file = tmp / "exported.rtvs-settings"
            ok_exp, exp_res = export_local_backup(backup_file, settings_store=bkp_store)
            assert ok_exp, exp_res
            raw_exported = backup_file.read_text(encoding="utf-8")
            assert "https://station.example.org" in raw_exported
            assert "producer_alice" not in raw_exported
            assert "super-secret-app-password" not in raw_exported
            assert "wp_username" not in raw_exported
            assert "wp_pass_" not in raw_exported

            restore_store = _DictSettingsStore()
            ok_r, items_r = apply_backup_payload(payload, settings_store=restore_store, app_data_dir=dst_appdata)
            assert ok_r, items_r
            assert (dst_appdata / "voice_profiles.json").is_file()
            assert (dst_appdata / "id3_presets.json").is_file()
            assert (dst_appdata / "show_profiles.json").is_file()
            restored_id3 = _json.loads((dst_appdata / "id3_presets.json").read_text(encoding="utf-8"))
            assert restored_id3["Morning Brief ID3"]["cover_b64"] == "YWJj"
            assert restore_store.value("language") == "es"
            assert restore_store.value("wp_site_url") == "https://station.example.org"
            assert restore_store.value("wp_username") is None
            assert restore_store.value("default_projects_dir") is None  # Missing path skipped

            # Backward-compatible 3.8.0 backup without user data stores; legacy WP credentials must be ignored
            legacy_data = {
                "preferences": {
                    "theme_mode": "light",
                    "wp_site_url": "https://legacy.example.org",
                    "wp_username": "leaked_user",
                    "wp_pass_leaked_user": "leaked-secret",
                    "wp_pass_leaked_user_enc": False,
                },
                "keyboard_shortcuts": {},
                "glossary": [],
                "plugins": {},
            }
            legacy_payload = {
                "format": BACKUP_FORMAT_IDENTIFIER,
                "schema_version": "3.8.0",
                "archive_checksum": compute_data_checksum(legacy_data),
                "data": legacy_data,
            }
            legacy_store = _DictSettingsStore({"wp_username": "existing_local_user"})
            ok_l, _ = apply_backup_payload(legacy_payload, settings_store=legacy_store, app_data_dir=dst_appdata)
            assert ok_l and legacy_store.value("theme_mode") == "light"
            assert legacy_store.value("wp_site_url") == "https://legacy.example.org"
            assert legacy_store.value("wp_username") == "existing_local_user"
            assert legacy_store.value("wp_pass_leaked_user") is None
            assert legacy_store.value("wp_pass_leaked_user_enc") is None

            # 12. cache_manager includes cache/normalized in scan_caches and purge_caches
            from unittest.mock import patch as _patch
            import cache_manager as _cm

            fake_appdata = tmp / "cache_appdata"
            norm_dir = fake_appdata / "cache" / "normalized"
            norm_dir.mkdir(parents=True, exist_ok=True)
            norm_file = norm_dir / "ep_norm16k.wav"
            norm_file.write_bytes(b"RIFF12345678")
            with _patch.object(_cm, "get_app_data_dir", return_value=fake_appdata):
                stats = _cm.get_cache_disk_usage(project_dirs=[], include_global_caches=True)
                assert stats["audio_extracts"]["count"] >= 1
                freed_files, _ = _cm.purge_caches(
                    clear_thumbnails=False,
                    clear_waveforms=False,
                    clear_audio_extracts=True,
                    project_dirs=[],
                    include_global_caches=True,
                )
                assert freed_files >= 1
                assert not norm_file.exists()

            # 13. WordPress tag resolution, creation, term_exists handling, caching, and publish/update payloads
            from plugins.wordpress.client import WordPressClient, execute_wordpress_upload

            class _FakeResp:
                def __init__(self, status_code: int, body: Any):
                    self.status_code = status_code
                    self._body = body
                    self.text = _json.dumps(body)

                def json(self):
                    return self._body

            wp_client = WordPressClient("https://radio.example.org", "editor", "app-pass")
            wp_client._canonical_discovered = True
            get_calls: list[tuple[str, dict]] = []
            post_calls: list[tuple[str, dict]] = []

            def _fake_get(url: str, params=None, headers=None, timeout=15):
                get_calls.append((url, dict(params or {})))
                q = str((params or {}).get("search") or "").casefold()
                if q == "arts & culture":
                    return _FakeResp(200, [{"id": 101, "name": "Arts &amp; Culture", "slug": "arts-culture"}])
                return _FakeResp(200, [])

            def _fake_post(url: str, json_data=None, headers=None, timeout=15):
                payload_in = dict(json_data or {})
                post_calls.append((url, payload_in))
                if "/tags" in url:
                    tname = str(payload_in.get("name") or "")
                    if tname == "New Show Tag":
                        return _FakeResp(201, {"id": 202, "name": tname, "slug": "new-show-tag"})
                    if tname == "Existing Slug":
                        return _FakeResp(400, {"code": "term_exists", "data": {"term_id": 303}})
                    if tname == "Forbidden Tag":
                        return _FakeResp(403, {"code": "rest_cannot_create"})
                if "/posts" in url:
                    return _FakeResp(201, {"id": 555, "link": "https://radio.example.org/?p=555", "status": payload_in.get("status", "draft")})
                return _FakeResp(404, {})

            wp_client._get_request = _fake_get
            wp_client._post_request = _fake_post

            tids = wp_client.resolve_or_create_tag_ids(
                ["Arts & Culture", "New Show Tag", "Existing Slug", "Forbidden Tag", 404, "arts & culture"]
            )
            assert tids == [101, 202, 303, 404], f"Unexpected resolved tag IDs: {tids}"
            prev_get_count = len(get_calls)
            tids_cached = wp_client.resolve_or_create_tag_ids(["Arts & Culture", "New Show Tag"])
            assert tids_cached == [101, 202]
            assert len(get_calls) == prev_get_count  # Served from client cache

            post_calls.clear()
            wp_client.create_post("Tagged Post", "<p>Body</p>", tag_ids=[101, 202])
            assert post_calls[-1][1].get("tags") == [101, 202]

            post_calls.clear()
            wp_client.update_post(555, content="<p>Updated</p>")
            assert "tags" not in post_calls[-1][1]  # None preserves existing WP tags

            post_calls.clear()
            wp_client.update_post(555, content="<p>Updated</p>", tag_ids=[202])
            assert post_calls[-1][1].get("tags") == [202]

            # execute_wordpress_upload resolves string tags and forwards tag_ids on create & full update
            mw_wp = SimpleNamespace(
                audio_file=None,
                transcript={"segments": [{"start": 0.0, "end": 5.0, "text": "Hello world.", "speaker": "Host"}]},
                translations={},
                source_language_code=lambda: "en",
            )
            post_calls.clear()
            execute_wordpress_upload(
                main_window=mw_wp,
                client=wp_client,
                post_title="Morning Brief Ep 1",
                include_audio=False,
                tags=["Arts & Culture", "New Show Tag"],
            )
            create_payloads = [p for u, p in post_calls if "/posts" in u]
            assert create_payloads and create_payloads[-1].get("tags") == [101, 202]

            post_calls.clear()
            execute_wordpress_upload(
                main_window=mw_wp,
                client=wp_client,
                post_title="Morning Brief Ep 1",
                include_audio=False,
                existing_post_id=555,
                tags=["Existing Slug"],
            )
            update_payloads = [p for u, p in post_calls if "/posts/555" in u]
            assert update_payloads and update_payloads[-1].get("tags") == [303]

            # 14. Milestone 3.4 & 3.2: export_dir / filename_prefix terminal-sink parity + ID3 preview
            from show_profiles import apply_filename_prefix

            assert apply_filename_prefix("episode_12", "MorningBrief") == "MorningBrief_episode_12"
            assert apply_filename_prefix("MorningBrief_episode_12", "MorningBrief") == "MorningBrief_episode_12"
            assert apply_filename_prefix("MorningBrief_episode_12", "Weekend-", previous_prefix="MorningBrief") == "Weekend-episode_12"
            assert apply_filename_prefix("Weekend-episode_12", "", previous_prefix="Weekend-") == "episode_12"

            loc_profile = save_show_profile(
                {
                    "name": "Morning Drive",
                    "mp3_quality": "96k_mono",
                    "export_dir": str(tmp / "morning_exports"),
                    "filename_prefix": "MD_",
                    "id3_preset_name": "Morning Brief ID3",
                },
                profiles_path=profiles_path,
            )
            loc_summary = format_profile_summary(loc_profile)
            assert "Prefix: MD_" in loc_summary
            assert "Folder: morning_exports" in loc_summary

            applied_loc = apply_show_profile_core(
                loc_profile,
                main_window=mw,
                settings_store=store,
                id3_presets_path=id3_path,
            )
            assert applied_loc["export_dir_applied"] == str(tmp / "morning_exports")
            assert applied_loc["filename_prefix_applied"] == "MD_"

            try:
                from unittest.mock import patch as _patch_sp
                from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QRadioButton
                from export.show_profile_bar import apply_selected_show_profile
                from show_profile_dialog import ShowProfileEditorDialog

                if QApplication.instance() is not None:
                    fake_dlg = SimpleNamespace(
                        main_window=mw,
                        show_profile_combo=QComboBox(),
                        loc_radio_custom=QRadioButton(),
                        loc_custom_path_edit=QLineEdit(),
                        tl_loc_radio_custom=QRadioButton(),
                        tl_custom_path_edit=QLineEdit(),
                        filename_edit=QLineEdit("ep05"),
                        tl_filename_edit=QLineEdit("ep05_tl"),
                        _plugin_destinations=[],
                        _applied_show_profile_prefix="",
                    )
                    with (
                        _patch_sp("export.show_profile_bar.get_show_profile", return_value=loc_profile),
                        _patch_sp("export.show_profile_bar.load_show_profiles", return_value={"Morning Drive": loc_profile}),
                    ):
                        apply_selected_show_profile(fake_dlg, "Morning Drive")
                    assert fake_dlg.loc_radio_custom.isChecked() is True
                    assert fake_dlg.loc_custom_path_edit.text() == str(tmp / "morning_exports")
                    assert fake_dlg.filename_edit.text() == "MD_ep05"
                    assert fake_dlg.tl_filename_edit.text() == "MD_ep05_tl"

                    sparse_only = {"name": "Sparse Only", "mp3_quality": "128k"}
                    with (
                        _patch_sp("export.show_profile_bar.get_show_profile", return_value=sparse_only),
                        _patch_sp("export.show_profile_bar.load_show_profiles", return_value={"Sparse Only": sparse_only}),
                    ):
                        apply_selected_show_profile(fake_dlg, "Sparse Only")
                    assert fake_dlg.loc_custom_path_edit.text() == str(tmp / "morning_exports")
                    assert fake_dlg.filename_edit.text() == "MD_ep05"

                    ed = ShowProfileEditorDialog(profile=loc_profile, settings_store=store)
                    rec = ed.collect_profile()
                    assert rec["export_dir"] == str(tmp / "morning_exports")
                    assert rec["filename_prefix"] == "MD_"
                    assert ed.id3_preview_lbl.text().strip() != ""
                    ed.deleteLater()

                    # 15. Wave 2: StoryBuilderExportDialog, BatchDialog Show Profile parity & optional WP Tags field
                    from assembly.export_dialog import StoryBuilderExportDialog
                    from assembly.model import AssemblyProject
                    from batch_dialog import BatchProcessingDialog

                    sb_proj = AssemblyProject(title="Episode 7")
                    with (
                        _patch_sp("show_profiles.load_show_profiles", return_value={"Morning Drive": loc_profile}),
                        _patch_sp("show_profiles.get_show_profile", return_value=loc_profile),
                        _patch_sp("id3_tags.load_id3_presets", return_value={"Morning Brief ID3": {"album": "Morning News Brief"}}),
                    ):
                        sb_dlg = StoryBuilderExportDialog(sb_proj, base_dir=tmp)
                        sb_idx = sb_dlg.show_profile_combo.findData("Morning Drive")
                        assert sb_idx > 0
                        sb_dlg.show_profile_combo.setCurrentIndex(0)
                        sb_dlg.show_profile_combo.setCurrentIndex(sb_idx)
                        assert sb_dlg.mp3_quality_combo.currentData() == "96k_mono"
                        assert sb_dlg._profile_export_dir == str(tmp / "morning_exports")
                        assert sb_dlg._profile_filename_prefix == "MD_"
                        assert sb_proj.id3_tags.get("album") == "Morning News Brief"
                        sb_dlg.deleteLater()

                        b_dlg = BatchProcessingDialog(parent=None)
                        b_idx = b_dlg.show_profile_combo.findData("Morning Drive")
                        assert b_idx > 0
                        b_dlg.show_profile_combo.setCurrentIndex(0)
                        b_dlg.show_profile_combo.setCurrentIndex(b_idx)
                        assert b_dlg.output.text() == str(tmp / "morning_exports")
                        assert b_dlg.selected_show_profile_name == "Morning Drive"
                        b_dlg.deleteLater()

                    # WordPress optional per-post Tags field (off by default, visible when enabled)
                    from plugins.wordpress.wp_show_profile import apply_wp_show_profile_to_tab
                    from plugins.wordpress.wp_tab_widget import WordPressExportTabWidget

                    wp_store_off = _DictSettingsStore({"wp_show_tags_field": "false"})
                    wp_tab_off = WordPressExportTabWidget(None, SimpleNamespace(settings_store=wp_store_off, stories=[]))
                    assert hasattr(wp_tab_off, "wp_tags_row_widget")
                    assert wp_tab_off.wp_tags_row_widget.isHidden() is True
                    wp_tab_off.cleanup()
                    wp_tab_off.deleteLater()

                    wp_store_on = _DictSettingsStore({"wp_show_tags_field": "true"})
                    wp_tab_on = WordPressExportTabWidget(None, SimpleNamespace(settings_store=wp_store_on, stories=[]))
                    assert wp_tab_on.wp_tags_row_widget.isHidden() is False
                    wp_tab_on.wp_post_items = [{"task_label": "Full Episode", "is_parent_episode": True, "start": None, "tags": []}]
                    wp_tab_on._current_post_index = 0
                    wp_tab_on._syncing_post_editor = False
                    wp_tab_on.wp_tags_edit.setText("daily, city-budget, Daily")
                    assert wp_tab_on.wp_post_items[0]["tags"] == ["daily", "city-budget"]
                    apply_wp_show_profile_to_tab(wp_tab_on, {"name": "T", "wordpress": {"tags": ["morning", "news"]}})
                    assert wp_tab_on.wp_tags_edit.text() == "morning, news"
                    wp_tab_on.cleanup()
                    wp_tab_on.deleteLater()

                    # ID3TagEditorDialog dedicated preset_mode (launched from ShowProfileEditorDialog)
                    from PySide6.QtWidgets import QComboBox, QDialog
                    import id3_tags
                    from id3_editor import ID3TagEditorDialog

                    orig_presets_path_fn = id3_tags.get_id3_presets_path
                    preset_tmp_path = tmp / "id3_preset_mode.json"
                    id3_tags.get_id3_presets_path = lambda: preset_tmp_path
                    try:
                        preset_dlg = ID3TagEditorDialog(
                            parent=None,
                            suggested_preset_name="Block by Block",
                            preset_mode=True,
                        )
                        assert preset_dlg.save_btn.text() == "Save Show Preset"
                        assert preset_dlg._file_box.isHidden() is True
                        assert preset_dlg.save_preset_btn.isHidden() is True
                        assert preset_dlg.title_edit.isHidden() is True
                        assert preset_dlg.year_edit.isHidden() is True
                        assert preset_dlg._preset_episode_note.isHidden() is False
                        assert preset_dlg.preset_name_edit is not None
                        assert preset_dlg.preset_name_edit.text() == "Block by Block"
                        preset_dlg.album_edit.setText("Block by Block")
                        preset_dlg.pub_edit.setText("WXYZ")
                        preset_dlg.cover_bytes = b"\xff\xd8\xff\xe0testjpeg"
                        preset_dlg.save_tags()
                        assert preset_dlg.last_saved_preset_name == "Block by Block"
                        assert preset_dlg.result() == QDialog.DialogCode.Accepted
                        saved_presets = id3_tags.load_id3_presets(preset_tmp_path)
                        assert "Block by Block" in saved_presets
                        assert saved_presets["Block by Block"]["album"] == "Block by Block"
                        assert saved_presets["Block by Block"]["publisher"] == "WXYZ"
                        assert saved_presets["Block by Block"]["cover_bytes"] == b"\xff\xd8\xff\xe0testjpeg"
                        preset_dlg.deleteLater()

                        # Normal mode: selecting a preset in dropdown auto-applies its fields
                        norm_id3_dlg = ID3TagEditorDialog(parent=None, preset_mode=False)
                        p_idx = norm_id3_dlg.preset_combo.findData("Block by Block")
                        assert p_idx > 0
                        norm_id3_dlg.preset_combo.setCurrentIndex(p_idx)
                        assert norm_id3_dlg.album_edit.text() == "Block by Block"
                        assert norm_id3_dlg.pub_edit.text() == "WXYZ"
                        norm_id3_dlg.deleteLater()

                        # ShowProfileEditorDialog: dynamic ID3 button label & podcast feed enable/disable
                        ed_ux = ShowProfileEditorDialog(profile=None, settings_store=store)
                        assert ed_ux.edit_id3_presets_btn.text() == "New ID3 Preset..."
                        ed_idx = ed_ux.id3_preset_combo.findData("Block by Block")
                        assert ed_idx > 0
                        ed_ux.id3_preset_combo.setCurrentIndex(ed_idx)
                        assert ed_ux.edit_id3_presets_btn.text() == "Edit ID3 Preset..."
                        not_pod_idx = ed_ux.wp_podcast_mode_combo.findData(False)
                        ed_ux.wp_podcast_mode_combo.setCurrentIndex(not_pod_idx)
                        assert ed_ux.wp_podcast_feed_combo.isEnabled() is False
                        pod_idx = ed_ux.wp_podcast_mode_combo.findData(True)
                        ed_ux.wp_podcast_mode_combo.setCurrentIndex(pod_idx)
                        assert ed_ux.wp_podcast_feed_combo.isEnabled() is True
                        ed_ux.deleteLater()
                    finally:
                        id3_tags.get_id3_presets_path = orig_presets_path_fn

                    # StoryBuilderExportDialog & BatchProcessingDialog expose Manage... buttons
                    sb_mgr_dlg = StoryBuilderExportDialog(sb_proj, base_dir=tmp)
                    assert hasattr(sb_mgr_dlg, "manage_show_profiles_btn")
                    sb_mgr_dlg.deleteLater()
                    b_mgr_dlg = BatchProcessingDialog(parent=None)
                    assert hasattr(b_mgr_dlg, "manage_show_profiles_btn")
                    b_mgr_dlg.deleteLater()

                    # apply_selected_show_profile syncs mp3_quality_combo in UnifiedExportDialog
                    fake_q_combo = QComboBox()
                    fake_q_combo.addItem("128k", "128k")
                    fake_q_combo.addItem("96k Mono", "96k_mono")
                    fake_q_dlg = SimpleNamespace(
                        main_window=None,
                        show_profile_combo=QComboBox(),
                        mp3_quality_combo=fake_q_combo,
                        _plugin_destinations=[],
                        _applied_show_profile_prefix="",
                    )
                    with (
                        _patch_sp("export.show_profile_bar.get_show_profile", return_value={"name": "Q", "mp3_quality": "96k_mono"}),
                        _patch_sp("export.show_profile_bar.load_show_profiles", return_value={"Q": {"name": "Q", "mp3_quality": "96k_mono"}}),
                    ):
                        apply_selected_show_profile(fake_q_dlg, "Q")
                    assert fake_q_combo.currentData() == "96k_mono"
            except ImportError:
                pass

        item.status = "PASS"
        item.message = "Unified Show Profiles CRUD, sparse rotating-host defaults, WordPress tag publishing, and decoupling verified."
