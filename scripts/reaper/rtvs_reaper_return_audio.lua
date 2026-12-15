-- @description RTVS3: Render & Return Processed Audio to RTVS
-- @version 1.0.0
-- @author Radio & TV Story Segmenter
-- @about
--   Renders the active REAPER project using its pre-configured RTVS3 render
--   target (snapping and restoring render settings cleanly if needed) and writes
--   an IPC handoff payload (reaper_processed_audio.json) so Radio & TV Story
--   Segmenter automatically detects and offers to swap in the processed audio.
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

function ReturnAudio.run(silent)
    if not reaper then
        return false, "REAPER API unavailable."
    end

    local _, rpp_path = reaper.EnumProjects(-1, "")
    local source_audio = find_first_audio_source()
    local _, orig_render_file = reaper.GetSetProjectInfo_String(0, "RENDER_FILE", "", false)
    local _, orig_render_pattern = reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", "", false)

    local eff_dir = orig_render_file or ""
    local eff_pat = orig_render_pattern or ""
    local snapped = false

    if eff_dir == "" or eff_pat == "" then
        local base_dir = dir_of(rpp_path)
        if base_dir == "" then base_dir = dir_of(source_audio) end
        if base_dir == "" then base_dir = reaper.GetProjectPath("") end
        local media_dir = join_path(base_dir, "Media")
        if reaper.RecursiveCreateDirectory then
            reaper.RecursiveCreateDirectory(media_dir, 0)
        end
        local stem = stem_of(source_audio ~= "" and source_audio or rpp_path)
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
    local ts_utc = os.date("!%Y-%m-%dT%H:%M:%SZ")
    local payload = string.format(
        '{\n  "rendered_audio": "%s",\n  "source_audio": "%s",\n  "rpp_path": "%s",\n  "timestamp_utc": "%s",\n  "epoch": %d\n}\n',
        json_escape(rendered),
        json_escape(source_audio),
        json_escape(rpp_path or ""),
        json_escape(ts_utc),
        os.time()
    )
    local f, err_open = io.open(ipc_path, "wb")
    if not f then
        local err_msg = "Rendered audio at:\n" .. rendered .. "\n\nCould not write RTVS3 IPC handoff (" .. tostring(err_open or "write error") .. ")."
        if not silent then
            reaper.ShowMessageBox(err_msg, "RTVS3 — Return Audio Warning", 0)
        end
        return false, err_msg
    end
    f:write(payload)
    f:close()

    local ok_msg = "Rendered and queued for RTVS3:\n" .. rendered .. "\n\nSwitch back to RTVS3 to apply the processed audio."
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
