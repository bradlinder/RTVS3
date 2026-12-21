-- @description RTVS3: Live Playhead & Script Companion Sync (Background Toggle)
-- @version 1.0.0
-- @author Radio & TV Story Segmenter
-- @about
--   Optional lightweight deferred ReaScript for Radio & TV Story Segmenter (RTVS3).
--   Mirrors REAPER's playhead/edit cursor and active RTVS dialogue item to RTVS3
--   over the sidecar IPC folder (`reaper_live_playhead.json`), and listens for
--   word-click seek commands from RTVS3 (`rtvs_reaper_seek_cmd.json`) without
--   ever mutating REAPER items, tracks, FX chains, envelopes, or undo history.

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

local function json_num(val)
    local n = tonumber(val) or 0.0
    if n ~= n or n == math.huge or n == -math.huge then
        return "0.0"
    end
    return string.format("%.4f", n)
end

local function extract_clip_id(notes)
    if type(notes) ~= "string" or notes == "" then return "" end
    local cid = string.match(notes, "%[RTVS_CLIP_ID:([^%]]+)%]")
    return cid or ""
end

local function get_ipc_dirs()
    local dirs = {}
    local local_appdata = os.getenv("LOCALAPPDATA")
    if local_appdata and local_appdata ~= "" then
        local dir = local_appdata .. "\\RadioTVStorySegmenter\\reaper_ipc"
        if reaper and reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(dir, 0)
        end
        dirs[#dirs + 1] = { dir = dir, sep = "\\" }
    end
    local home = os.getenv("HOME")
    if home and home ~= "" and package.config:sub(1, 1) == "/" then
        local os_str = (reaper and reaper.GetOS and reaper.GetOS()) or ""
        local is_mac = string.find(os_str, "OSX", 1, true) or string.find(os_str, "macOS", 1, true)
        local dir = is_mac
            and (home .. "/Library/Application Support/RadioTVStorySegmenter/reaper_ipc")
            or (home .. "/.local/share/RadioTVStorySegmenter/reaper_ipc")
        if reaper and reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(dir, 0)
        end
        dirs[#dirs + 1] = { dir = dir, sep = "/" }
    end
    local tmp = os.getenv("TEMP") or os.getenv("TMP") or os.getenv("TMPDIR") or "/tmp"
    local sep = package.config:sub(1, 1)
    dirs[#dirs + 1] = { dir = tmp, sep = sep, is_tmp = true }
    return dirs
end

local function write_atomic(path, content)
    local tmp_path = path .. ".tmp"
    local f = io.open(tmp_path, "wb")
    if not f then return false end
    f:write(content)
    f:close()
    os.remove(path)
    if not os.rename(tmp_path, path) then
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

local function read_text(path)
    local f = io.open(path, "rb")
    if not f then return nil end
    local content = f:read("*a")
    f:close()
    return content
end

local function parse_seek_command(raw)
    if type(raw) ~= "string" or #raw < 4 then return nil end
    local seq = tonumber(string.match(raw, '"seq"%s*:%s*(%d+)'))
    if not seq then return nil end
    local tl_pos = tonumber(string.match(raw, '"timeline_pos"%s*:%s*(-?%d+%.?%d*)'))
    local src_sec = tonumber(string.match(raw, '"source_sec"%s*:%s*(-?%d+%.?%d*)'))
    local clip_id = string.match(raw, '"rtvs_clip_id"%s*:%s*"([^"]*)"') or ""
    return {
        seq = seq,
        timeline_pos = tl_pos or 0.0,
        source_sec = src_sec,
        rtvs_clip_id = clip_id,
    }
end

local function find_active_and_selected_rtvs_item(active_pos)
    local active_cid = ""
    local active_src_sec = nil
    local selected_cid = ""

    local item_count = reaper.CountMediaItems(0)
    for i = 0, item_count - 1 do
        local item = reaper.GetMediaItem(0, i)
        local _, notes = reaper.GetSetMediaItemInfo_String(item, "P_NOTES", "", false)
        local cid = extract_clip_id(notes)
        if cid ~= "" then
            if selected_cid == "" and reaper.IsMediaItemSelected(item) then
                selected_cid = cid
            end
            if active_cid == "" then
                local pos = reaper.GetMediaItemInfo_Value(item, "D_POSITION") or 0.0
                local len = reaper.GetMediaItemInfo_Value(item, "D_LENGTH") or 0.0
                if active_pos >= pos - 0.02 and active_pos <= (pos + len + 0.02) then
                    active_cid = cid
                    local take = reaper.GetActiveTake(item)
                    if take then
                        local soffs = reaper.GetMediaItemTakeInfo_Value(take, "D_STARTOFFS") or 0.0
                        local playrate = math.abs(reaper.GetMediaItemTakeInfo_Value(take, "D_PLAYRATE") or 1.0)
                        active_src_sec = soffs + math.max(0.0, active_pos - pos) * playrate
                    end
                end
            end
        end
    end
    return active_cid, active_src_sec, selected_cid
end

local function resolve_seek_position_in_reaper(cmd)
    if cmd.rtvs_clip_id ~= "" and cmd.source_sec ~= nil then
        local item_count = reaper.CountMediaItems(0)
        for i = 0, item_count - 1 do
            local item = reaper.GetMediaItem(0, i)
            local _, notes = reaper.GetSetMediaItemInfo_String(item, "P_NOTES", "", false)
            if extract_clip_id(notes) == cmd.rtvs_clip_id then
                local pos = reaper.GetMediaItemInfo_Value(item, "D_POSITION") or 0.0
                local len = reaper.GetMediaItemInfo_Value(item, "D_LENGTH") or 0.0
                local take = reaper.GetActiveTake(item)
                if take then
                    local soffs = reaper.GetMediaItemTakeInfo_Value(take, "D_STARTOFFS") or 0.0
                    local playrate = math.abs(reaper.GetMediaItemTakeInfo_Value(take, "D_PLAYRATE") or 1.0)
                    if playrate < 0.01 then playrate = 1.0 end
                    local src_end = soffs + len * playrate
                    if cmd.source_sec >= soffs - 0.05 and cmd.source_sec <= src_end + 0.05 then
                        return pos + math.max(0.0, (cmd.source_sec - soffs) / playrate)
                    end
                end
            end
        end
    end
    return math.max(0.0, cmd.timeline_pos or 0.0)
end

local script_dir = ""
local toggle_section_id = 0
local toggle_cmd_id = 0
if reaper and reaper.get_action_context then
    local _, action_file, sec_id, cmd_id = reaper.get_action_context()
    toggle_section_id = tonumber(sec_id) or 0
    toggle_cmd_id = tonumber(cmd_id) or 0
    if type(action_file) == "string" and action_file ~= "" then
        script_dir = string.match(action_file, "^(.*[\\/])") or ""
    end
end
if script_dir == "" and reaper and reaper.GetResourcePath then
    local sep = package.config:sub(1, 1)
    script_dir = reaper.GetResourcePath() .. sep .. "Scripts" .. sep .. "RTVS3" .. sep
end

local ipc_dirs = get_ipc_dirs()
local last_tick = 0.0
local last_state_key = ""
local last_seen_seek_seq = 0

-- Seed last_seen_seek_seq so stale commands from a prior session do not trigger on startup
for _, entry in ipairs(ipc_dirs) do
    local seek_path = entry.is_tmp
        and (entry.dir .. entry.sep .. "rtvs3_reaper_seek_cmd.json")
        or (entry.dir .. entry.sep .. "rtvs_reaper_seek_cmd.json")
    local cmd = parse_seek_command(read_text(seek_path))
    if cmd and cmd.seq > last_seen_seek_seq then
        last_seen_seek_seq = cmd.seq
    end
end

local function poll_loop()
    if not reaper then return end
    local now = reaper.time_precise()
    if (now - last_tick) >= 0.10 then
        last_tick = now

        -- 1. Handle inbound RTVS -> REAPER cursor seek commands (read-only navigation)
        local newest_cmd = nil
        for _, entry in ipairs(ipc_dirs) do
            local seek_path = entry.is_tmp
                and (entry.dir .. entry.sep .. "rtvs3_reaper_seek_cmd.json")
                or (entry.dir .. entry.sep .. "rtvs_reaper_seek_cmd.json")
            local cmd = parse_seek_command(read_text(seek_path))
            if cmd and cmd.seq > last_seen_seek_seq then
                if not newest_cmd or cmd.seq > newest_cmd.seq then
                    newest_cmd = cmd
                end
            end
        end
        if newest_cmd then
            last_seen_seek_seq = newest_cmd.seq
            local target_pos = resolve_seek_position_in_reaper(newest_cmd)
            reaper.SetEditCurPos(target_pos, true, false)
        end

        -- 2. Emit outbound REAPER -> RTVS live playhead state when changed
        local play_state = reaper.GetPlayState() or 0
        local is_playing = (play_state & 1) == 1
        local play_pos = is_playing and (reaper.GetPlayPosition() or 0.0) or (reaper.GetCursorPosition() or 0.0)
        local edit_pos = reaper.GetCursorPosition() or 0.0
        local active_pos = is_playing and play_pos or edit_pos
        local active_cid, active_src_sec, selected_cid = find_active_and_selected_rtvs_item(active_pos)

        local state_key = string.format(
            "%s|%.2f|%.2f|%s|%s",
            is_playing and "1" or "0",
            play_pos,
            edit_pos,
            active_cid,
            selected_cid
        )
        if state_key ~= last_state_key then
            last_state_key = state_key
            local src_field = active_src_sec ~= nil and json_num(active_src_sec) or "null"
            local payload = table.concat({
                "{",
                '  "schema_version": 1,',
                '  "updated_at_epoch": ' .. json_num(os.time()) .. ",",
                '  "is_playing": ' .. (is_playing and "true" or "false") .. ",",
                '  "play_position": ' .. json_num(play_pos) .. ",",
                '  "edit_cursor": ' .. json_num(edit_pos) .. ",",
                '  "active_clip_id": ' .. json_escape(active_cid) .. ",",
                '  "active_source_sec": ' .. src_field .. ",",
                '  "selected_clip_id": ' .. json_escape(selected_cid),
                "}",
            }, "\n")
            for _, entry in ipairs(ipc_dirs) do
                local out_path = entry.is_tmp
                    and (entry.dir .. entry.sep .. "rtvs3_reaper_live_playhead.json")
                    or (entry.dir .. entry.sep .. "reaper_live_playhead.json")
                write_atomic(out_path, payload)
            end
        end
    end

    reaper.defer(poll_loop)
end

if reaper and reaper.set_action_options then
    reaper.set_action_options(1)
end
if reaper and toggle_cmd_id ~= 0 and reaper.SetToggleCommandState then
    reaper.SetToggleCommandState(toggle_section_id, toggle_cmd_id, 1)
    if reaper.RefreshToolbar2 then
        reaper.RefreshToolbar2(toggle_section_id, toggle_cmd_id)
    end
end
if reaper and reaper.TrackCtl_SetToolTip and reaper.GetMousePosition then
    local mx, my = reaper.GetMousePosition()
    reaper.TrackCtl_SetToolTip("RTVS3 Live Playhead Sync: ON", mx + 12, my + 12, true)
end
if reaper and reaper.atexit then
    reaper.atexit(function()
        if toggle_cmd_id ~= 0 and reaper.SetToggleCommandState then
            reaper.SetToggleCommandState(toggle_section_id, toggle_cmd_id, 0)
            if reaper.RefreshToolbar2 then
                reaper.RefreshToolbar2(toggle_section_id, toggle_cmd_id)
            end
        end
        if reaper.TrackCtl_SetToolTip and reaper.GetMousePosition then
            local mx, my = reaper.GetMousePosition()
            reaper.TrackCtl_SetToolTip("RTVS3 Live Playhead Sync: OFF", mx + 12, my + 12, true)
        end
    end)
end

poll_loop()
