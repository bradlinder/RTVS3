"""diagnostics/reaper_sync_tests.py — Scoped REAPER Editorial Round-Trip Sync Tests."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any


class DiagnosticReaperSyncTestsMixin:
    """Tests for Story Builder <-> REAPER scoped dialogue-only round-trip sync."""

    def _test_reaper_scoped_editorial_round_trip_sync(self, item: Any) -> None:
        from assembly.model import (
            CLIP_TYPE_AUDIO,
            CLIP_TYPE_NARRATION,
            CLIP_TYPE_SILENCE,
            AssemblyClip,
            AssemblyProject,
        )
        from assembly.reaper_sync import (
            EDITORIAL_SYNC_SCHEMA_VERSION,
            load_editorial_pull_payload,
            load_reaper_live_playhead,
            reconcile_reaper_editorial_pull,
            resolve_live_playhead_target,
            write_dialogue_push_payload,
            write_reaper_seek_command,
        )
        from reaper_bridge import (
            get_bundled_lua_scripts,
            install_reaper_scripts_to_resource_path,
        )

        # 1. Bundled Lua ReaScripts discovery & temp installation
        bundled = get_bundled_lua_scripts()
        for required_lua in (
            "rtvs_reaper_sync_dialogue.lua",
            "rtvs_reaper_pull_editorial.lua",
            "rtvs_reaper_live_playhead.lua",
        ):
            if required_lua not in bundled:
                raise AssertionError(f"Missing bundled Lua ReaScript: {required_lua}")
            lua_src = bundled[required_lua].read_text(encoding="utf-8")
            if "RTVS_CLIP_ID" not in lua_src:
                raise AssertionError(f"{required_lua} does not reference RTVS_CLIP_ID")
            if required_lua == "rtvs_reaper_live_playhead.lua":
                for tok in ("reaper.defer", "SetEditCurPos", "reaper_live_playhead.json"):
                    if tok not in lua_src:
                        raise AssertionError(f"rtvs_reaper_live_playhead.lua missing '{tok}'")

        with tempfile.TemporaryDirectory(prefix="rtvs_reaper_sync_") as tmp_str:
            tmp_dir = Path(tmp_str)
            scripts_dest = tmp_dir / "reaper_scripts"
            ok_inst, _msg, installed = install_reaper_scripts_to_resource_path(
                parent_widget=None,
                target_dir=scripts_dest,
            )
            if not ok_inst or len(installed) < 6:
                raise AssertionError(f"Expected >= 6 installed Lua scripts, got {len(installed)} (ok={ok_inst})")

            audio_path = tmp_dir / "interview_a.wav"
            audio_path.write_bytes(b"RIFF")

            narration = AssemblyClip(
                id="narr_intro",
                clip_type=CLIP_TYPE_NARRATION,
                speaker="Narrator",
                text="Coming up next on the program.",
            )
            clip_a = AssemblyClip(
                id="clip_a",
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=str(audio_path),
                source_audio_abs=str(audio_path),
                start=10.0,
                end=14.0,
                speaker="Host",
                text="one two three four",
                words=[
                    {"word": "one", "start": 10.0, "end": 10.9},
                    {"word": "two", "start": 11.0, "end": 11.9},
                    {"word": "three", "start": 12.0, "end": 12.9},
                    {"word": "four", "start": 13.0, "end": 13.9},
                ],
            )
            clip_b = AssemblyClip(
                id="clip_b",
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=str(audio_path),
                source_audio_abs=str(audio_path),
                start=20.0,
                end=23.0,
                speaker="Guest",
                text="alpha beta gamma",
                words=[
                    {"word": "alpha", "start": 20.0, "end": 20.9},
                    {"word": "beta", "start": 21.0, "end": 21.9},
                    {"word": "gamma", "start": 22.0, "end": 22.9},
                ],
            )
            clip_c = AssemblyClip(
                id="clip_c",
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=str(audio_path),
                source_audio_abs=str(audio_path),
                start=30.0,
                end=32.0,
                speaker="Host",
                text="cut this clip",
                words=[
                    {"word": "cut", "start": 30.0, "end": 30.6},
                    {"word": "this", "start": 30.7, "end": 31.3},
                    {"word": "clip", "start": 31.4, "end": 31.9},
                ],
            )
            clip_d = AssemblyClip(
                id="clip_d",
                clip_type=CLIP_TYPE_AUDIO,
                source_audio=str(audio_path),
                source_audio_abs=str(audio_path),
                start=40.0,
                end=42.0,
                speaker="Guest",
                text="stretched glued line",
                words=[
                    {"word": "stretched", "start": 40.0, "end": 40.6},
                    {"word": "glued", "start": 40.7, "end": 41.3},
                    {"word": "line", "start": 41.4, "end": 41.9},
                ],
            )

            project = AssemblyProject(
                title="REAPER Sync Test Story",
                clips=[narration, clip_a, clip_b, clip_c, clip_d],
            )

            # 2. Push payload emission
            push_file = tmp_dir / "rtvs_dialogue_push.json"
            payload, written = write_dialogue_push_payload(
                project,
                base_dir=tmp_dir,
                custom_paths=[push_file],
            )
            if not written or not push_file.is_file():
                raise AssertionError("Failed to write dialogue push payload")
            if payload.get("schema_version") != EDITORIAL_SYNC_SCHEMA_VERSION:
                raise AssertionError(f"Unexpected schema_version: {payload.get('schema_version')}")
            if len(payload.get("dialogue_items") or []) != 4:
                raise AssertionError(f"Expected 4 dialogue items, got {len(payload.get('dialogue_items') or [])}")
            if len(payload.get("narration_markers") or []) != 1:
                raise AssertionError("Expected 1 narration marker in push payload")

            # 3. Simulated REAPER pull:
            # - Music bed item (untagged, unrelated file) -> MUST be ignored
            # - clip_b moved BEFORE clip_a (reorder) and trimmed to [20.0, 22.0] ("alpha beta")
            # - 0.75s silence gap between clip_b and clip_a
            # - clip_a split into two pieces: [10.0, 12.0] ("one two") and [12.0, 14.0] ("three four")
            # - clip_c deleted
            # - clip_d time-stretched (playrate 1.25), pitch-shifted (+2.0), and glued -> flagged cleanly
            pull_file = tmp_dir / "reaper_editorial_pull.json"
            pull_data = {
                "schema_version": 1,
                "direction": "reaper_to_rtvs",
                "dialogue_items": [
                    {
                        "rtvs_clip_id": "",
                        "track_index": 0,
                        "track_name": "Music Bed",
                        "item_name": "intro_music.wav",
                        "source_file": str(tmp_dir / "intro_music.wav"),
                        "timeline_pos": 0.0,
                        "duration": 30.0,
                        "source_in": 0.0,
                        "source_out": 30.0,
                        "playrate": 1.0,
                        "pitch_semitones": 0.0,
                    },
                    {
                        "rtvs_clip_id": "clip_b",
                        "track_index": 2,
                        "track_name": "Guest",
                        "item_name": "Guest: alpha beta",
                        "source_file": str(audio_path),
                        "timeline_pos": 0.0,
                        "duration": 2.0,
                        "source_in": 20.0,
                        "source_out": 22.0,
                        "playrate": 1.0,
                        "pitch_semitones": 0.0,
                    },
                    {
                        "rtvs_clip_id": "clip_a",
                        "track_index": 1,
                        "track_name": "Host",
                        "item_name": "Host: one two",
                        "source_file": str(audio_path),
                        "timeline_pos": 2.75,
                        "duration": 2.0,
                        "source_in": 10.0,
                        "source_out": 12.0,
                        "playrate": 1.0,
                        "pitch_semitones": 0.0,
                    },
                    {
                        "rtvs_clip_id": "clip_a",
                        "track_index": 1,
                        "track_name": "Host",
                        "item_name": "Host: three four",
                        "source_file": str(audio_path),
                        "timeline_pos": 4.75,
                        "duration": 2.0,
                        "source_in": 12.0,
                        "source_out": 14.0,
                        "playrate": 1.0,
                        "pitch_semitones": 0.0,
                    },
                    {
                        "rtvs_clip_id": "clip_d",
                        "track_index": 2,
                        "track_name": "Guest",
                        "item_name": "Guest: stretched glued",
                        "source_file": str(tmp_dir / "interview_a-glued.wav"),
                        "timeline_pos": 6.75,
                        "duration": 1.6,
                        "source_in": 0.0,
                        "source_out": 1.6,
                        "playrate": 1.25,
                        "pitch_semitones": 2.0,
                        "stretch_marker_count": 2,
                        "is_reversed": False,
                        "is_glued": True,
                    },
                ],
            }
            pull_file.write_text(json.dumps(pull_data), encoding="utf-8")

            loaded_pull, loaded_path, load_err = load_editorial_pull_payload(custom_paths=[pull_file])
            if loaded_pull is None or loaded_path != pull_file:
                raise AssertionError(f"load_editorial_pull_payload failed: {load_err}")

            res = reconcile_reaper_editorial_pull(project, loaded_pull, base_dir=tmp_dir)

            if res.matched_count != 3:
                raise AssertionError(f"Expected matched_count=3, got {res.matched_count}")
            if res.split_count != 1:
                raise AssertionError(f"Expected split_count=1, got {res.split_count}")
            if res.deleted_count != 1:
                raise AssertionError(f"Expected deleted_count=1, got {res.deleted_count}")
            if res.reordered_count < 2:
                raise AssertionError(f"Expected reordered_count>=2, got {res.reordered_count}")
            if res.silence_gaps_added != 1:
                raise AssertionError(f"Expected silence_gaps_added=1, got {res.silence_gaps_added}")
            if len(res.divergences) != 1:
                raise AssertionError(f"Expected 1 divergence warning, got {len(res.divergences)}")

            div_reasons = set(res.divergences[0].reasons)
            for expected_reason in ("time_stretched", "pitch_shifted", "glued_or_rendered"):
                if expected_reason not in div_reasons:
                    raise AssertionError(f"Missing expected divergence reason '{expected_reason}': {div_reasons}")

            # Verify narration card preserved, music bed excluded, and text re-synced
            narration_clips = [c for c in res.clips if c.clip_type == CLIP_TYPE_NARRATION]
            silence_clips = [c for c in res.clips if c.clip_type == CLIP_TYPE_SILENCE]
            audio_clips = [c for c in res.clips if c.clip_type == CLIP_TYPE_AUDIO]
            if len(narration_clips) != 1 or narration_clips[0].id != "narr_intro":
                raise AssertionError("Narration placeholder card was not preserved")
            if len(silence_clips) != 1 or abs(silence_clips[0].duration() - 0.75) > 0.05:
                raise AssertionError(f"Expected one 0.75s silence gap, got {silence_clips}")
            if len(audio_clips) != 4:
                raise AssertionError(f"Expected 4 audio clips (music bed ignored), got {len(audio_clips)}")

            if audio_clips[0].id != "clip_b" or audio_clips[0].text != "alpha beta":
                raise AssertionError(f"Trimmed/reordered clip_b mismatch: {audio_clips[0].id} / {audio_clips[0].text!r}")
            if audio_clips[1].text != "one two" or audio_clips[2].text != "three four":
                raise AssertionError(f"Split clip_a text mismatch: {audio_clips[1].text!r} / {audio_clips[2].text!r}")
            if audio_clips[1].id == audio_clips[2].id:
                raise AssertionError("Split child clip must receive a distinct clip ID")
            if audio_clips[3].id != "clip_d" or audio_clips[3].text != "stretched glued line":
                raise AssertionError("Diverged clip_d should preserve original word-level text alignment")
            if "REAPER sync note:" not in audio_clips[3].notes:
                raise AssertionError("Diverged clip_d should record a REAPER sync note")

            # 4. Live Playhead & Script Companion Sync (read-only cursor mirroring)
            seek_file = tmp_dir / "rtvs_reaper_seek_cmd.json"
            seek_payload, seek_written = write_reaper_seek_command(
                2.5,
                clip_id="clip_a",
                source_sec=12.5,
                seq=9991,
                custom_paths=[seek_file],
            )
            if not seek_written or not seek_file.is_file():
                raise AssertionError("Failed to write REAPER seek command")
            if seek_payload.get("seq") != 9991 or seek_payload.get("rtvs_clip_id") != "clip_a":
                raise AssertionError(f"Unexpected seek payload: {seek_payload}")

            live_file = tmp_dir / "reaper_live_playhead.json"
            live_file.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "is_playing": True,
                        "play_position": 5.5,
                        "edit_cursor": 0.0,
                        "active_clip_id": "clip_b",
                        "active_source_sec": 21.4,
                        "selected_clip_id": "clip_b",
                    }
                ),
                encoding="utf-8",
            )
            loaded_live = load_reaper_live_playhead(custom_paths=[live_file], max_age_sec=60.0)
            if loaded_live is None or loaded_live.get("active_clip_id") != "clip_b":
                raise AssertionError(f"Failed to load live playhead snapshot: {loaded_live}")

            before_ids = [c.id for c in project.clips]
            preview_offsets = [
                {"clip_id": "clip_a", "timeline_start": 0.0, "timeline_end": 4.0},
                {"clip_id": "clip_b", "timeline_start": 4.0, "timeline_end": 7.0},
            ]
            mapped_exact = resolve_live_playhead_target(project, loaded_live, preview_offsets=preview_offsets)
            if mapped_exact is None or mapped_exact[0] != "clip_b" or abs(mapped_exact[1] - 21.4) > 0.01:
                raise AssertionError(f"Exact live playhead mapping failed: {mapped_exact}")

            mapped_fallback = resolve_live_playhead_target(
                project,
                {"is_playing": False, "edit_cursor": 1.5, "play_position": 0.0},
                preview_offsets=preview_offsets,
            )
            if mapped_fallback is None or mapped_fallback[0] != "clip_a" or abs(mapped_fallback[1] - 11.5) > 0.01:
                raise AssertionError(f"Timeline fallback live playhead mapping failed: {mapped_fallback}")
            if [c.id for c in project.clips] != before_ids:
                raise AssertionError("Live playhead resolution must never mutate project clips")

            # 5. Regression: TKM take markers use source-media time (SOFFS + rel_offset) on Story 2+,
            #    and Full Episode Send to REAPER preserves post-story trailing audio using main_win.duration
            import re as _re
            from reaper_launcher import export_companion_rpp_for_window
            from transcript_story import Story

            class _MockReaperWin:
                project_type = "standard"
                audio_file = str(audio_path)
                project_file = None
                duration = 240.0
                settings_store = None
                stories = [
                    Story(title="Story 1", start=10.0, end=40.0),
                    Story(title="Story 2", start=120.0, end=150.0),
                ]
                current_selected_story_indices = [1]
                transcript = {
                    "segments": [
                        {"start": 12.0, "end": 20.0, "speaker": "Host", "text": "Opening segment."},
                        {"start": 25.0, "end": 35.0, "speaker": "Guest", "text": "Reply in story one."},
                        {"start": 122.0, "end": 132.0, "speaker": "Host", "text": "Second story intro."},
                        {"start": 135.0, "end": 148.0, "speaker": "Guest", "text": "Second story guest."},
                    ]
                }

            rpp_full_out = tmp_dir / "full_with_tail.rpp"
            ok_rpp, msg_rpp, written_rpp = export_companion_rpp_for_window(_MockReaperWin(), output_path=rpp_full_out)
            if not ok_rpp or not written_rpp or not written_rpp.is_file():
                raise AssertionError(f"export_companion_rpp_for_window failed: {msg_rpp}")
            rpp_txt = written_rpp.read_text(encoding="utf-8")

            # Verify trailing post-story audio (150.0 -> 240.0, length 90.0s) is present!
            if "POSITION 150.000000" not in rpp_txt or "LENGTH 90.000000" not in rpp_txt:
                raise AssertionError("Post-story trailing audio (150s..240s) missing from Full Episode .rpp")

            # Verify Story 2 (SOFFS 120.0) has TKM markers in source-media time (>= 120.0)
            tkm_times = [float(m) for m in _re.findall(r"TKM\s+([0-9]+(?:\.[0-9]+)?)", rpp_txt)]
            story2_tkms = [t for t in tkm_times if 120.0 <= t <= 150.0]
            if len(story2_tkms) < 2:
                raise AssertionError(
                    f"Expected >= 2 source-time TKM take markers on Story 2 (120..150s), got {tkm_times}"
                )

            # Verify Selected Stories Only scope override exports only Story 2
            rpp_sel_out = tmp_dir / "selected_only.rpp"
            ok_sel, _m, _p = export_companion_rpp_for_window(
                _MockReaperWin(),
                output_path=rpp_sel_out,
                export_options={"scope": "selected_stories"},
            )
            if not ok_sel:
                raise AssertionError("selected_stories export_options failed")
            sel_txt = rpp_sel_out.read_text(encoding="utf-8")
            if "Story 2" not in sel_txt or "Story 1" in sel_txt:
                raise AssertionError("selected_stories scope should include only Story 2")

            # Verify include_notes=False omits transcript text and writes RTVS3_INCLUDE_NOTES 0
            rpp_nonotes = tmp_dir / "no_notes.rpp"
            ok_nn, _m, _p = export_companion_rpp_for_window(
                _MockReaperWin(),
                output_path=rpp_nonotes,
                export_options={"include_notes": False, "scope": "all_stories"},
            )
            if not ok_nn:
                raise AssertionError("include_notes=False export failed")
            nn_txt = rpp_nonotes.read_text(encoding="utf-8")
            if "Opening segment." in nn_txt or "Second story intro." in nn_txt:
                raise AssertionError("Transcript text leaked into .rpp when include_notes=False")
            if "RTVS3_INCLUDE_NOTES 0" not in nn_txt:
                raise AssertionError("Missing RTVS3_INCLUDE_NOTES 0 marker when include_notes=False")

            # Verify per_story and per_speaker track layouts emit separate named tracks
            rpp_per_story = tmp_dir / "per_story.rpp"
            ok_ps, _m, _p = export_companion_rpp_for_window(
                _MockReaperWin(),
                output_path=rpp_per_story,
                export_options={"scope": "all_stories", "track_layout": "per_story"},
            )
            if not ok_ps:
                raise AssertionError("per_story track_layout export failed")
            ps_txt = rpp_per_story.read_text(encoding="utf-8")
            if 'NAME "Story 1"' not in ps_txt or 'NAME "Story 2"' not in ps_txt:
                raise AssertionError("per_story track_layout did not create separate Story 1 / Story 2 tracks")

            rpp_per_spk = tmp_dir / "per_speaker.rpp"
            ok_pk, _m, _p = export_companion_rpp_for_window(
                _MockReaperWin(),
                output_path=rpp_per_spk,
                export_options={"scope": "all_stories", "track_layout": "per_speaker"},
            )
            if not ok_pk:
                raise AssertionError("per_speaker track_layout export failed")
            pk_txt = rpp_per_spk.read_text(encoding="utf-8")
            if 'NAME "Host"' not in pk_txt or 'NAME "Guest"' not in pk_txt:
                raise AssertionError("per_speaker track_layout did not create separate Host / Guest tracks")

            # Verify build_versioned_rpp_path handles modifiers and auto-incrementing cleanly
            from reaper_launcher import build_versioned_rpp_path

            base_rpp = tmp_dir / "ep_reaper.rpp"
            base_rpp.write_text("<REAPER_PROJECT>\n", encoding="utf-8")
            v2_p = build_versioned_rpp_path(base_rpp)
            if v2_p.name != "ep_reaper_v2.rpp":
                raise AssertionError(f"Expected ep_reaper_v2.rpp, got {v2_p.name}")
            v2_p.write_text("<REAPER_PROJECT>\n", encoding="utf-8")
            v3_p = build_versioned_rpp_path(base_rpp)
            if v3_p.name != "ep_reaper_v3.rpp":
                raise AssertionError(f"Expected ep_reaper_v3.rpp, got {v3_p.name}")
            mod_p = build_versioned_rpp_path(base_rpp, "per_speaker")
            if mod_p.name != "ep_reaper_per_speaker.rpp":
                raise AssertionError(f"Expected ep_reaper_per_speaker.rpp, got {mod_p.name}")
            mod_p.write_text("<REAPER_PROJECT>\n", encoding="utf-8")
            mod2_p = build_versioned_rpp_path(base_rpp, "per_speaker")
            if mod2_p.name != "ep_reaper_per_speaker_2.rpp":
                raise AssertionError(f"Expected ep_reaper_per_speaker_2.rpp, got {mod2_p.name}")

            # Verify Story Builder REAPER export parity (colors, TKM source offsets, single/per_speaker, include_notes=False)
            from assembly.exporter import export_assembly_reaper_rpp

            sb_rpp_out = tmp_dir / "sb_parity.rpp"
            export_assembly_reaper_rpp(
                project,
                sb_rpp_out,
                base_dir=tmp_dir,
                embed_clip_ids=True,
                include_notes=False,
                color_items=True,
                include_markers=True,
                marker_style="speakers",
                track_layout="single",
            )
            sb_txt = sb_rpp_out.read_text(encoding="utf-8")
            if "COLOR " not in sb_txt:
                raise AssertionError("Story Builder .rpp missing speaker COLOR when color_items=True")
            if "TKM 20.000000" not in sb_txt:
                raise AssertionError("Story Builder .rpp missing source-time TKM marker for clip_b (start=20.0s)")
            if "RTVS3_INCLUDE_NOTES 0" not in sb_txt:
                raise AssertionError("Story Builder .rpp missing RTVS3_INCLUDE_NOTES 0 when include_notes=False")
            if sb_txt.count("<TRACK ") != 1:
                raise AssertionError(f"Expected 1 track for track_layout='single', got {sb_txt.count('<TRACK ')}")

            # Verify resolve_companion_rpp_path supports reaper_subfolder and custom_dir modes
            from reaper_launcher import resolve_companion_rpp_path

            sub_p = resolve_companion_rpp_path(
                project_file=tmp_dir / "ep.rtvs",
                location_mode="reaper_subfolder",
            )
            if sub_p.parent.name != "REAPER" or sub_p.name != "ep_reaper.rpp":
                raise AssertionError(f"Unexpected reaper_subfolder path: {sub_p}")
            custom_dir = tmp_dir / "custom_reaper"
            cust_p = resolve_companion_rpp_path(
                project_file=tmp_dir / "ep.rtvs",
                location_mode="custom_dir",
                custom_dir=custom_dir,
            )
            if cust_p.parent != custom_dir or cust_p.name != "ep_reaper.rpp":
                raise AssertionError(f"Unexpected custom_dir path: {cust_p}")

            # Verify include_regions=False and apply_story_colors=False suppress regions and item COLOR
            rpp_min = tmp_dir / "minimal.rpp"
            ok_min, _m, _p = export_companion_rpp_for_window(
                _MockReaperWin(),
                output_path=rpp_min,
                export_options={
                    "scope": "all_stories",
                    "color_items": False,
                    "include_regions": False,
                    "apply_story_colors": False,
                },
            )
            if not ok_min:
                raise AssertionError("minimal REAPER export failed")
            min_txt = rpp_min.read_text(encoding="utf-8")
            if "MARKER " in min_txt:
                raise AssertionError("Ruler region markers leaked when include_regions=False")
            if "COLOR " in min_txt:
                raise AssertionError("Item COLOR leaked when color_items=False and apply_story_colors=False")

            # 6. Milestone 5: REAPER sidecar pruning, superseded WAV detection, .rpp FLAC relink, and Archive Finished Episode
            import wave as _wave
            from wav_space_reclaimer import archive_finished_episode, scan_project_wav_candidates

            ep_dir = tmp_dir / "ep_archive_test"
            media_dir = ep_dir / "Media"
            reaper_dir = ep_dir / "REAPER"
            exports_dir = ep_dir / "Exports"
            for d in (media_dir, reaper_dir, exports_dir):
                d.mkdir(parents=True, exist_ok=True)

            master_wav = media_dir / "ep_master.wav"
            with _wave.open(str(master_wav), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00\x01\x00" * 16000)

            sup_wav = media_dir / "ep_reaper_processed.wav"
            sup_wav.write_bytes(b"RIFF" + b"\x00" * 128)
            sup_flac = media_dir / "ep_reaper_processed.flac"
            sup_flac.write_bytes(b"fLaC" + b"\x00" * 128)
            scratch_wav = media_dir / "ep_scratch.wav"
            scratch_wav.write_bytes(b"RIFF" + b"\x00" * 128)
            peak_file = media_dir / "ep_master.wav.reapeaks"
            peak_file.write_bytes(b"PEAK" * 16)
            bak_file = reaper_dir / "ep.rpp-bak"
            bak_file.write_text("<REAPER_PROJECT 0.1\n>\n", encoding="utf-8")
            undo_file = reaper_dir / "ep.rpp-undo"
            undo_file.write_bytes(b"UNDO" * 8)
            final_mp3 = exports_dir / "ep_final.mp3"
            final_mp3.write_bytes(b"ID3" + b"\x00" * 64)

            rtvs_file = ep_dir / "ep.rtvs"
            rtvs_file.write_text(
                json.dumps({"audio_file": "Media/ep_master.wav", "audio_file_abs": str(master_wav)}),
                encoding="utf-8",
            )
            rpp_file = reaper_dir / "ep.rpp"
            rpp_file.write_text(
                '<REAPER_PROJECT 0.1\n  <TRACK\n    <ITEM\n      <SOURCE WAVE\n        FILE "../Media/ep_master.wav"\n      >\n    >\n  >\n>\n',
                encoding="utf-8",
            )

            scan_res = scan_project_wav_candidates(ep_dir)
            if len(scan_res["referenced_masters"]) != 1:
                raise AssertionError(f"Expected 1 referenced master WAV, got {scan_res['referenced_masters']}")
            if len(scan_res["superseded_reaper_wavs"]) != 1:
                raise AssertionError(f"Expected 1 superseded REAPER WAV, got {scan_res['superseded_reaper_wavs']}")
            if len(scan_res["unreferenced_intermediates"]) != 1:
                raise AssertionError(f"Expected 1 unreferenced WAV, got {scan_res['unreferenced_intermediates']}")
            if len(scan_res["reaper_sidecars"]) != 3:
                raise AssertionError(f"Expected 3 REAPER sidecars, got {scan_res['reaper_sidecars']}")

            arch_res = archive_finished_episode(ep_dir)
            if arch_res["errors"]:
                raise AssertionError(f"archive_finished_episode errors: {arch_res['errors']}")
            if arch_res["converted_count"] != 1 or arch_res["deleted_wavs_count"] != 2 or arch_res["deleted_sidecars_count"] != 3:
                raise AssertionError(f"Unexpected archive summary: {arch_res}")
            if master_wav.exists() or not (media_dir / "ep_master.flac").is_file():
                raise AssertionError("Master WAV should be replaced by verified lossless FLAC")
            if sup_wav.exists() or scratch_wav.exists() or peak_file.exists() or bak_file.exists() or undo_file.exists():
                raise AssertionError("Superseded WAVs and REAPER sidecars should be deleted")
            if not final_mp3.is_file() or not sup_flac.is_file() or not rtvs_file.is_file() or not rpp_file.is_file():
                raise AssertionError("Archive must preserve .rtvs, .rpp, .flac, and .mp3 files")

            rtvs_after = json.loads(rtvs_file.read_text(encoding="utf-8"))
            if not str(rtvs_after.get("audio_file", "")).lower().endswith("ep_master.flac"):
                raise AssertionError(f".rtvs was not relinked to FLAC: {rtvs_after}")
            rpp_after = rpp_file.read_text(encoding="utf-8")
            if "<SOURCE FLAC" not in rpp_after or "ep_master.flac" not in rpp_after:
                raise AssertionError(f".rpp was not relinked to <SOURCE FLAC / ep_master.flac: {rpp_after}")

            # 7. Wave 2 P1 regressions: double-space media paths preserved in RPP/EDL & StoryBuilderExportWorker.cancel()
            from export.timeline import generate_reaper_project, generate_samplitude_edl
            from assembly.background_worker import StoryBuilderExportWorker

            dbl_name = "My  Double  Space.wav"
            rpp_dbl = generate_reaper_project([Story(title="S1", start=0.0, end=5.0)], dbl_name, "Test")
            edl_dbl = generate_samplitude_edl([Story(title="S1", start=0.0, end=5.0)], dbl_name, "Test")
            if dbl_name not in rpp_dbl:
                raise AssertionError("generate_reaper_project collapsed double spaces in media filename")
            if dbl_name not in edl_dbl:
                raise AssertionError("generate_samplitude_edl collapsed double spaces in media filename")
            sb_w = StoryBuilderExportWorker(project, tmp_dir / "out.mp3", "mp3")
            sb_w.cancel()
            if not sb_w._cancelled:
                raise AssertionError("StoryBuilderExportWorker.cancel() did not set _cancelled=True")

        item.status = "PASS"
        item.message = "REAPER scoped editorial round-trip sync, TKM source offsets, tail audio, live playhead mirroring & episode archive verified"
