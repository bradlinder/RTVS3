-- @description RTVS3: Return Clip Edits Only to Story Builder (No Audio Render)
-- @version 1.0.1
-- @author Radio & TV Story Segmenter
-- @about
--   Exports ONLY RTVS-managed dialogue items (tagged with [RTVS_CLIP_ID:...])
--   from the active REAPER project into RTVS3's sidecar IPC folder
--   (`reaper_editorial_pull.json`) so Story Builder can import trims, splits,
--   reorders, deletions, and silence gaps while flagging glued, time-stretched,
--   or pitch-shifted items gracefully.

local function json_escape(str)
    local s = tostring(str or "")
    s = string.gsub(s, "\\", "\\\\")
    s = string.gsub(s, '"', '\\"')
    s = string.gsub(s, "\r", "\\r")
    s = string.gsub(s, "\n", "\\n")
    s = string.gsub(s, "\t", "\\t")
    s = string.gsub(s, "[%z\1-\31]", function(c) return string.format("\\u%04x", string.byte(c)) end)
    return '"' .. s .. '"'
end

local function json_bool(val)
    return val and "true" or "false"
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

local function get_output_pull_paths()
    local paths = {}
    local local_appdata = os.getenv("LOCALAPPDATA")
    if local_appdata and local_appdata ~= "" then
        local dir = local_appdata .. "\\RadioTVStorySegmenter\\reaper_ipc"
        if reaper and reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(dir, 0)
        end
        paths[#paths + 1] = dir .. "\\reaper_editorial_pull.json"
    end
    local home = os.getenv("HOME")
    if home and home ~= "" then
        local mac_dir = home .. "/Library/Application Support/RadioTVStorySegmenter/reaper_ipc"
        local linux_dir = home .. "/.local/share/RadioTVStorySegmenter/reaper_ipc"
        local sep = package.config:sub(1, 1)
        if sep == "/" then
            local os_str = (reaper and reaper.GetOS and reaper.GetOS()) or ""
            local is_mac = string.find(os_str, "OSX", 1, true) or string.find(os_str, "macOS", 1, true)
            local target_dir = is_mac and mac_dir or linux_dir
            if reaper and reaper.RecursiveCreateDirectory then
                reaper.RecursiveCreateDirectory(target_dir, 0)
            end
            paths[#paths + 1] = target_dir .. "/reaper_editorial_pull.json"
        end
    end
    local tmp = os.getenv("TEMP") or os.getenv("TMP") or os.getenv("TMPDIR") or "/tmp"
    local sep = package.config:sub(1, 1)
    paths[#paths + 1] = tmp .. sep .. "rtvs3_reaper_editorial_pull.json"
    return paths
end

local function write_atomic(path, content)
    local tmp_path = path .. ".tmp"
    local f = io.open(tmp_path, "wb")
    if not f then return false end
    f:write(content)
    f:close()
    os.remove(path)
    local ok = os.rename(tmp_path, path)
    if not ok then
        local direct = io.open(path, "wb")
        if direct then
            direct:write(content)
            direct:close()
            os.remove(tmp_path)
            return true
        end
        return false
    end
    return true
end

local function looks_glued_filename(path)
    local lower = string.lower(tostring(path or ""))
    return string.find(lower, "[-_ ]glued") ~= nil
        or string.find(lower, "[-_ ]render") ~= nil
        or string.find(lower, "[-_ ]stem") ~= nil
        or string.find(lower, "[-_ ]freeze") ~= nil
end

local function main()
    if not reaper then return end

    local items_json = {}
    local track_count = reaper.CountTracks(0)
    local exported_count = 0

    for t_idx = 0, track_count - 1 do
        local tr = reaper.GetTrack(0, t_idx)
        local _, track_name = reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", "", false)
        local item_count = reaper.CountTrackMediaItems(tr)

        for i_idx = 0, item_count - 1 do
            local item = reaper.GetTrackMediaItem(tr, i_idx)
            local _, notes = reaper.GetSetMediaItemInfo_String(item, "P_NOTES", "", false)
            local clip_id = extract_clip_id(notes)
            if clip_id ~= "" then
                local pos = reaper.GetMediaItemInfo_Value(item, "D_POSITION") or 0.0
                local len = reaper.GetMediaItemInfo_Value(item, "D_LENGTH") or 0.0
                local take = reaper.GetActiveTake(item)
                local soffs = 0.0
                local playrate = 1.0
                local pitch = 0.0
                local stretch_count = 0
                local is_reversed = false
                local src_file = ""
                local item_name = ""

                if take then
                    soffs = reaper.GetMediaItemTakeInfo_Value(take, "D_STARTOFFS") or 0.0
                    playrate = reaper.GetMediaItemTakeInfo_Value(take, "D_PLAYRATE") or 1.0
                    pitch = reaper.GetMediaItemTakeInfo_Value(take, "D_PITCH") or 0.0
                    if reaper.GetTakeNumStretchMarkers then
                        stretch_count = reaper.GetTakeNumStretchMarkers(take) or 0
                    end
                    local _, t_name = reaper.GetSetMediaItemTakeInfo_String(take, "P_NAME", "", false)
                    item_name = t_name or ""
                    local src = reaper.GetMediaItemTake_Source(take)
                    if src then
                        src_file = reaper.GetMediaSourceFileName(src, "") or ""
                        if reaper.PCM_Source_GetSectionInfo then
                            local ok_sec, _, _, _, rev = reaper.PCM_Source_GetSectionInfo(src)
                            if ok_sec and rev then
                                is_reversed = true
                            end
                        end
                    end
                end

                local source_out = soffs + (len * math.abs(playrate))
                local is_glued = looks_glued_filename(src_file)

                exported_count = exported_count + 1
                items_json[#items_json + 1] = table.concat({
                    "    {",
                    '      "rtvs_clip_id": ' .. json_escape(clip_id) .. ",",
                    '      "track_index": ' .. tostring(t_idx) .. ",",
                    '      "track_name": ' .. json_escape(track_name) .. ",",
                    '      "item_name": ' .. json_escape(item_name) .. ",",
                    '      "source_file": ' .. json_escape(src_file) .. ",",
                    '      "timeline_pos": ' .. json_num(pos) .. ",",
                    '      "duration": ' .. json_num(len) .. ",",
                    '      "source_in": ' .. json_num(soffs) .. ",",
                    '      "source_out": ' .. json_num(source_out) .. ",",
                    '      "playrate": ' .. json_num(playrate) .. ",",
                    '      "pitch_semitones": ' .. json_num(pitch) .. ",",
                    '      "stretch_marker_count": ' .. tostring(math.floor(stretch_count)) .. ",",
                    '      "is_reversed": ' .. json_bool(is_reversed) .. ",",
                    '      "is_glued": ' .. json_bool(is_glued),
                    "    }",
                }, "\n")
            end
        end
    end

    local _, proj_name = reaper.EnumProjects(-1, "")
    local payload = table.concat({
        "{",
        '  "schema_version": 1,',
        '  "direction": "reaper_to_rtvs",',
        '  "reaper_project": ' .. json_escape(proj_name or "") .. ",",
        '  "exported_at_epoch": ' .. tostring(os.time()) .. ",",
        '  "dialogue_items": [',
        table.concat(items_json, ",\n"),
        "  ]",
        "}",
        "",
    }, "\n")

    local written = 0
    for _, out_path in ipairs(get_output_pull_paths()) do
        if write_atomic(out_path, payload) then
            written = written + 1
        end
    end

    if written == 0 then
        reaper.ShowMessageBox(
            "Failed to write REAPER editorial pull file to the RTVS3 IPC folder.",
            "RTVS3: Return Clip Edits Only to Story Builder",
            0
        )
        return
    end

    if not _G.RTVS3_PULL_EDITORIAL_SILENT then
        reaper.MB(
            string.format(
                "Sent %d RTVS3 dialogue item(s) to Story Builder.\n\n"
                    .. "If Story Builder is open with the matching project, RTVS3 will raise and import your clip edits automatically (undoable with Ctrl+Z).\n\n"
                    .. "If it did not open automatically, switch to Story Builder and press Alt+Shift+B "
                    .. "(or Tools > REAPER Sync > Advanced REAPER Sync > Return Clip Edits Only from REAPER (No Audio Render)).",
                exported_count
            ),
            "RTVS3: Return Clip Edits Only to Story Builder",
            0
        )
    end
end

main()
