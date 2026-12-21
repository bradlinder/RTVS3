-- @description RTVS3: Render & Return Processed Audio to RTVS
-- @version 1.2.0
-- @author Radio & TV Story Segmenter
-- @about
--   Renders the active REAPER project using its pre-configured RTVS3 render
--   target (snapping and restoring render settings cleanly if needed) and writes
--   an atomic IPC handoff payload (reaper_processed_audio.json) containing the
--   rendered audio path, [RTVS_CLIP_ID:...] item remap table, REAPER Regions
--   (imported as Standard View Segments), and named REAPER Point Markers
--   (imported as timestamped Editorial Comments). Radio & TV Story Segmenter
--   automatically detects the completed render, raises to the foreground, and
--   offers direct Standard View handoff with zero re-transcription.
--   Requires zero third-party REAPER extensions (no ReaImGui or ReaPack needed).

local ReturnAudio = {}

local RENDER_EXTENSIONS = { ".wav", ".flac", ".mp3", ".m4a", ".aiff", ".aif", ".ogg", ".opus" }

local function json_escape(s)
    s = tostring(s or "")
    s = s:gsub("\\", "\\\\")
    s = s:gsub('"', '\\"')
    s = s:gsub("\r", "\\r")
    s = s:gsub("\n", "\\n")
    s = s:gsub("\t", "\\t")
    s = s:gsub("[%z\1-\31]", function(c) return string.format("\\u%04x", string.byte(c)) end)
    return s
end

local function file_exists(path)
    if not path or path == "" then return false end
    local f = io.open(path, "rb")
    if f then
        local sz = f:seek("end") or 0
        f:close()
        return sz > 0
    end
    return false
end

local function get_ipc_handoff_path()
    local local_appdata = os.getenv("LOCALAPPDATA")
    if local_appdata and local_appdata ~= "" then
        local dir = local_appdata .. "\\RadioTVStorySegmenter\\reaper_ipc"
        if reaper and reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(dir, 0)
        end
        return dir .. "\\reaper_processed_audio.json"
    end
    local home = os.getenv("HOME")
    if home and home ~= "" then
        local mac_dir = home .. "/Library/Application Support/RadioTVStorySegmenter/reaper_ipc"
        local lin_dir = home .. "/.local/share/RadioTVStorySegmenter/reaper_ipc"
        local sep = package.config:sub(1, 1)
        local target_dir = (sep == "/") and mac_dir or lin_dir
        if reaper and reaper.GetOS and string.find(string.lower(reaper.GetOS()), "linux") then
            target_dir = lin_dir
        end
        if reaper and reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(target_dir, 0)
        end
        return target_dir .. "/reaper_processed_audio.json"
    end
    local tmp = os.getenv("TEMP") or os.getenv("TMP") or "/tmp"
    local sep = package.config:sub(1, 1)
    return tmp .. sep .. "reaper_processed_audio.json"
end

local function find_first_audio_source()
    if not reaper then return "" end
    local n_items = reaper.CountMediaItems(0)
    for i = 0, n_items - 1 do
        local item = reaper.GetMediaItem(0, i)
        if item then
            local take = reaper.GetActiveTake(item)
            if take then
                local src = reaper.GetMediaItemTake_Source(take)
                if src then
                    local fname = reaper.GetMediaSourceFileName(src, "")
                    if fname and fname ~= "" then
                        return fname
                    end
                end
            end
        end
    end
    return ""
end

local function join_path(dir, name)
    if not dir or dir == "" then return name end
    local sep = package.config:sub(1, 1)
    local trimmed = dir:gsub("[/\\]+$", "")
    return trimmed .. sep .. name
end

local function stem_of(path)
    local base = tostring(path or ""):match("([^/\\]+)$") or "episode"
    return base:gsub("%.[^%.]+$", "")
end

local function dir_of(path)
    return tostring(path or ""):match("^(.*)[/\\][^/\\]+$") or ""
end

local function file_size(path)
    local f = io.open(path, "rb")
    if not f then return nil end
    local sz = f:seek("end") or 0
    f:close()
    return sz
end

local function snapshot_candidates(render_dir, render_pattern)
    local snap = {}
    local direct = join_path(render_dir, render_pattern)
    local sz0 = file_size(direct)
    if sz0 and sz0 > 0 then snap[direct] = sz0 end
    for _, ext in ipairs(RENDER_EXTENSIONS) do
        local cand = join_path(render_dir, render_pattern .. ext)
        local sz = file_size(cand)
        if sz and sz > 0 then snap[cand] = sz end
    end
    return snap
end

local function find_rendered_output(render_dir, render_pattern, before_snap)
    local all_cands = { join_path(render_dir, render_pattern) }
    for _, ext in ipairs(RENDER_EXTENSIONS) do
        all_cands[#all_cands + 1] = join_path(render_dir, render_pattern .. ext)
    end
    -- Prefer a file that was newly created or changed size during this render
    if type(before_snap) == "table" then
        for _, cand in ipairs(all_cands) do
            local sz = file_size(cand)
            if sz and sz > 0 and before_snap[cand] ~= sz then
                return cand
            end
        end
    end
    -- Fallback: first existing non-empty candidate
    for _, cand in ipairs(all_cands) do
        local sz = file_size(cand)
        if sz and sz > 0 then
            return cand
        end
    end
    return nil
end

local function json_num(val)
    local n = tonumber(val) or 0.0
    if n ~= n or n == math.huge or n == -math.huge then
        return "0.0"
    end
    return string.format("%.6f", n)
end

local function extract_clip_id(notes)
    if type(notes) ~= "string" or notes == "" then return "" end
    local cid = string.match(notes, "%[RTVS_CLIP_ID:([^%]]+)%]")
    return cid or ""
end

local function collect_rtvs_story_builder_items()
    local items_json = {}
    if not reaper then return items_json end
    local track_count = reaper.CountTracks(0)
    for t_idx = 0, track_count - 1 do
        local tr = reaper.GetTrack(0, t_idx)
        local _, track_name = reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", "", false)
        local track_muted = (reaper.GetMediaTrackInfo_Value(tr, "B_MUTE") or 0) >= 0.5
        local item_count = reaper.CountTrackMediaItems(tr)
        for i_idx = 0, item_count - 1 do
            local item = reaper.GetTrackMediaItem(tr, i_idx)
            local _, notes = reaper.GetSetMediaItemInfo_String(item, "P_NOTES", "", false)
            local clip_id = extract_clip_id(notes)
            if clip_id ~= "" then
                local pos = reaper.GetMediaItemInfo_Value(item, "D_POSITION") or 0.0
                local len = reaper.GetMediaItemInfo_Value(item, "D_LENGTH") or 0.0
                local item_muted = ((reaper.GetMediaItemInfo_Value(item, "B_MUTE") or 0) >= 0.5) or track_muted
                local take = reaper.GetActiveTake(item)
                local soffs = 0.0
                local playrate = 1.0
                local src_file = ""
                local item_name = ""
                if take then
                    soffs = reaper.GetMediaItemTakeInfo_Value(take, "D_STARTOFFS") or 0.0
                    playrate = reaper.GetMediaItemTakeInfo_Value(take, "D_PLAYRATE") or 1.0
                    if playrate <= 0.0 then playrate = 1.0 end
                    local _, tname = reaper.GetSetMediaItemTakeInfo_String(take, "P_NAME", "", false)
                    item_name = tname or ""
                    local src = reaper.GetMediaItemTake_Source(take)
                    if src then
                        src_file = reaper.GetMediaSourceFileName(src, "") or ""
                    end
                end
                local src_in = soffs
                local src_out = soffs + (len * playrate)
                items_json[#items_json + 1] = string.format(
                    '    {\n' ..
                    '      "rtvs_clip_id": "%s",\n' ..
                    '      "timeline_pos": %s,\n' ..
                    '      "timeline_len": %s,\n' ..
                    '      "source_file": "%s",\n' ..
                    '      "source_in": %s,\n' ..
                    '      "source_out": %s,\n' ..
                    '      "playrate": %s,\n' ..
                    '      "muted": %s,\n' ..
                    '      "track_name": "%s",\n' ..
                    '      "item_name": "%s"\n' ..
                    '    }',
                    json_escape(clip_id),
                    json_num(pos),
                    json_num(len),
                    json_escape(src_file),
                    json_num(src_in),
                    json_num(src_out),
                    json_num(playrate),
                    item_muted and "true" or "false",
                    json_escape(track_name or ""),
                    json_escape(item_name)
                )
            end
        end
    end
    return items_json
end

local function color_to_hex(native_color)
    local c = tonumber(native_color) or 0
    if c == 0 or not reaper or not reaper.ColorFromNative then
        return ""
    end
    local r, g, b = reaper.ColorFromNative(c)
    if r == nil or g == nil or b == nil then
        return ""
    end
    r = math.max(0, math.min(255, math.floor(r)))
    g = math.max(0, math.min(255, math.floor(g)))
    b = math.max(0, math.min(255, math.floor(b)))
    return string.format("#%02x%02x%02x", r, g, b)
end

local function collect_reaper_regions_and_markers()
    local regions_json = {}
    local markers_json = {}
    if not reaper or not reaper.CountProjectMarkers or not reaper.EnumProjectMarkers3 then
        return regions_json, markers_json
    end
    local retval_total, num_markers, num_regions = reaper.CountProjectMarkers(0)
    local total = tonumber(retval_total) or ((tonumber(num_markers) or 0) + (tonumber(num_regions) or 0))
    for i = 0, total - 1 do
        local rv, isrgn, pos, rgnend, name, markrgnindexnumber, color = reaper.EnumProjectMarkers3(0, i)
        if rv and rv > 0 then
            local hex_col = color_to_hex(color)
            local idx_num = math.floor(tonumber(markrgnindexnumber) or (i + 1))
            if isrgn then
                local s_pos = tonumber(pos) or 0.0
                local e_pos = tonumber(rgnend) or 0.0
                if e_pos > s_pos then
                    regions_json[#regions_json + 1] = string.format(
                        '    {\n' ..
                        '      "index": %d,\n' ..
                        '      "name": "%s",\n' ..
                        '      "start": %s,\n' ..
                        '      "end": %s,\n' ..
                        '      "color": "%s"\n' ..
                        '    }',
                        idx_num,
                        json_escape(name or ""),
                        json_num(s_pos),
                        json_num(e_pos),
                        json_escape(hex_col)
                    )
                end
            else
                markers_json[#markers_json + 1] = string.format(
                    '    {\n' ..
                    '      "index": %d,\n' ..
                    '      "name": "%s",\n' ..
                    '      "pos": %s,\n' ..
                    '      "color": "%s"\n' ..
                    '    }',
                    idx_num,
                    json_escape(name or ""),
                    json_num(pos or 0.0),
                    json_escape(hex_col)
                )
            end
        end
    end
    return regions_json, markers_json
end

local function write_file_atomic(target_path, content)
    local tmp_path = target_path .. ".tmp"
    local f, err_open = io.open(tmp_path, "wb")
    if f then
        f:write(content)
        f:flush()
        f:close()
        os.remove(target_path)
        local ok_ren = os.rename(tmp_path, target_path)
        if ok_ren then
            return true, nil
        end
        os.remove(tmp_path)
    end
    local f2, err2 = io.open(target_path, "wb")
    if not f2 then
        return false, err2 or err_open
    end
    f2:write(content)
    f2:flush()
    f2:close()
    return true, nil
end

local function strip_reaper_suffix(stem)
    local s = tostring(stem or "")
    local stripped = s:gsub("_[Rr][Ee][Aa][Pp][Ee][Rr]$", "")
    if stripped ~= "" then return stripped end
    return s
end

function ReturnAudio.run(silent)
    if not reaper then
        return false, "REAPER API unavailable."
    end

    local _, rpp_path = reaper.EnumProjects(-1, "")
    local source_audio = find_first_audio_source()
    local rtvs_items_json = collect_rtvs_story_builder_items()
    local regions_json, markers_json = collect_reaper_regions_and_markers()
    local project_mode = (#rtvs_items_json > 0) and "story_builder" or "standard"
    local proj_len = (reaper.GetProjectLength and reaper.GetProjectLength(0)) or 0.0

    local _, orig_render_file = reaper.GetSetProjectInfo_String(0, "RENDER_FILE", "", false)
    local _, orig_render_pattern = reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", "", false)

    local eff_dir = orig_render_file or ""
    local eff_pat = orig_render_pattern or ""
    local snapped = false

    if eff_dir == "" or eff_pat == "" then
        local base_dir = dir_of(rpp_path)
        if base_dir ~= "" and base_dir:match("[/\\][Rr][Ee][Aa][Pp][Ee][Rr]$") then
            local bundle_parent = dir_of(base_dir)
            if bundle_parent ~= "" then
                base_dir = bundle_parent
            end
        end
        if base_dir == "" then base_dir = dir_of(source_audio) end
        if base_dir == "" then base_dir = reaper.GetProjectPath("") end
        local media_dir = join_path(base_dir, "Media")
        if reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(media_dir, 0)
        end
        local stem
        if project_mode == "story_builder" and rpp_path and rpp_path ~= "" then
            stem = strip_reaper_suffix(stem_of(rpp_path))
        else
            stem = stem_of(source_audio ~= "" and source_audio or rpp_path)
        end
        if eff_dir == "" then eff_dir = media_dir end
        if eff_pat == "" then eff_pat = stem .. "_reaper_processed" end
        reaper.GetSetProjectInfo_String(0, "RENDER_FILE", eff_dir, true)
        reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", eff_pat, true)
        snapped = true
    end

    local before_snap = snapshot_candidates(eff_dir, eff_pat)

    -- 41824: File: Render project, using the most recent render settings
    reaper.Main_OnCommand(41824, 0)

    if snapped then
        reaper.GetSetProjectInfo_String(0, "RENDER_FILE", orig_render_file or "", true)
        reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", orig_render_pattern or "", true)
    end

    local rendered = find_rendered_output(eff_dir, eff_pat, before_snap)
    if not rendered then
        local msg = "Render finished, but no output file was found at:\n" .. join_path(eff_dir, eff_pat .. ".*")
        if not silent then
            reaper.ShowMessageBox(msg, "RTVS3 — Return Audio", 0)
        end
        return false, msg
    end

    local ipc_path = get_ipc_handoff_path()
    local epoch_now = os.time()
    math.randomseed(epoch_now + math.floor((os.clock() or 0) * 100000))
    local handoff_id = string.format("%d_%06d", epoch_now, math.random(0, 999999))
    local ts_utc = os.date("!%Y-%m-%dT%H:%M:%SZ")
    local items_block = "[]"
    if #rtvs_items_json > 0 then
        items_block = "[\n" .. table.concat(rtvs_items_json, ",\n") .. "\n  ]"
    end
    local regions_block = "[]"
    if #regions_json > 0 then
        regions_block = "[\n" .. table.concat(regions_json, ",\n") .. "\n  ]"
    end
    local markers_block = "[]"
    if #markers_json > 0 then
        markers_block = "[\n" .. table.concat(markers_json, ",\n") .. "\n  ]"
    end
    local payload = string.format(
        '{\n' ..
        '  "schema_version": 2,\n' ..
        '  "handoff_id": "%s",\n' ..
        '  "rendered_audio": "%s",\n' ..
        '  "source_audio": "%s",\n' ..
        '  "rpp_path": "%s",\n' ..
        '  "project_mode": "%s",\n' ..
        '  "project_length": %s,\n' ..
        '  "items": %s,\n' ..
        '  "regions": %s,\n' ..
        '  "markers": %s,\n' ..
        '  "timestamp_utc": "%s",\n' ..
        '  "epoch": %d\n' ..
        '}\n',
        json_escape(handoff_id),
        json_escape(rendered),
        json_escape(source_audio),
        json_escape(rpp_path or ""),
        json_escape(project_mode),
        json_num(proj_len),
        items_block,
        regions_block,
        markers_block,
        json_escape(ts_utc),
        epoch_now
    )
    local ok_write, err_open = write_file_atomic(ipc_path, payload)
    if not ok_write then
        local err_msg = "Rendered audio at:\n" .. rendered .. "\n\nCould not write RTVS3 IPC handoff (" .. tostring(err_open or "write error") .. ")."
        if not silent then
            reaper.ShowMessageBox(err_msg, "RTVS3 — Return Audio Warning", 0)
        end
        return false, err_msg
    end

    local extras = {}
    if #regions_json > 0 then
        extras[#extras + 1] = string.format("%d region(s)", #regions_json)
    end
    if #markers_json > 0 then
        extras[#extras + 1] = string.format("%d marker(s)", #markers_json)
    end
    local extra_summary = (#extras > 0) and (" (" .. table.concat(extras, ", ") .. ")") or ""
    local ok_msg = "Rendered and queued for RTVS3" .. extra_summary .. ":\n" .. rendered .. "\n\nRTVS3 will detect this render automatically (or switch back to RTVS3 to confirm)."
    if not silent then
        reaper.ShowMessageBox(ok_msg, "RTVS3 — Return Audio Ready", 0)
    end
    return true, ok_msg
end

_G.RTVS3_ReturnAudio = ReturnAudio

if not _G.RTVS3_RETURN_AUDIO_LIBRARY_MODE then
    ReturnAudio.run(false)
end

return ReturnAudio
