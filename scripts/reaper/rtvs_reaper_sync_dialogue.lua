-- @description RTVS3: Sync Dialogue from RTVS (Non-Destructive)
-- @version 1.0.0
-- @author Radio & TV Story Segmenter
-- @about
--   Scoped editorial sync from RTVS Story Builder into the active REAPER project.
--   Reads `rtvs_dialogue_push.json` from RTVS's sidecar IPC folder and updates
--   or appends ONLY RTVS-managed dialogue items (tagged with [RTVS_CLIP_ID:...]).
--   Music beds, SFX tracks, FX chains, sends, volume/pan envelopes, and custom
--   crossfades in REAPER are never disturbed.

local function resolve_companion_path()
    if reaper and reaper.get_action_context then
        local _, action_file = reaper.get_action_context()
        if action_file and action_file ~= "" then
            local dir = string.match(action_file, "^(.*[\\/])") or ""
            local cand = dir .. "rtvs_reaper_companion.lua"
            local f = io.open(cand, "r")
            if f then f:close(); return cand end
        end
    end
    if reaper and reaper.GetResourcePath then
        local cand = reaper.GetResourcePath() .. "/Scripts/RTVS3/rtvs_reaper_companion.lua"
        local f = io.open(cand, "r")
        if f then f:close(); return cand end
    end
    return "rtvs_reaper_companion.lua"
end

local comp_file = resolve_companion_path()
_G.RTVS3_COMPANION_LIBRARY_MODE = true
local ok_comp, Companion_or_err = pcall(dofile, comp_file)
_G.RTVS3_COMPANION_LIBRARY_MODE = nil
local Companion = (ok_comp and type(Companion_or_err) == "table") and Companion_or_err or (_G.RTVS3_Companion or {})

local function get_candidate_push_paths()
    local paths = {}
    local local_appdata = os.getenv("LOCALAPPDATA")
    if local_appdata and local_appdata ~= "" then
        paths[#paths + 1] = local_appdata .. "\\RadioTVStorySegmenter\\reaper_ipc\\rtvs_dialogue_push.json"
    end
    local home = os.getenv("HOME")
    if home and home ~= "" then
        paths[#paths + 1] = home .. "/Library/Application Support/RadioTVStorySegmenter/reaper_ipc/rtvs_dialogue_push.json"
        paths[#paths + 1] = home .. "/.local/share/RadioTVStorySegmenter/reaper_ipc/rtvs_dialogue_push.json"
    end
    local tmp = os.getenv("TEMP") or os.getenv("TMP") or os.getenv("TMPDIR") or "/tmp"
    local sep = package.config:sub(1, 1)
    paths[#paths + 1] = tmp .. sep .. "rtvs3_dialogue_push.json"
    return paths
end

local function load_push_payload()
    if not Companion.read_file_text or not Companion.decode_json then
        return nil, "RTVS3 companion library could not be loaded (" .. tostring(comp_file) .. ")."
    end
    for _, path in ipairs(get_candidate_push_paths()) do
        local raw = Companion.read_file_text(path)
        if raw and #raw > 2 then
            local data, err = Companion.decode_json(raw)
            if data and type(data) == "table" and type(data.dialogue_items) == "table" then
                return data, path
            end
        end
    end
    return nil, "No RTVS dialogue push file found. In RTVS Story Builder, click 'REAPER Sync > Push Dialogue Update to REAPER' first."
end

local function extract_clip_id(notes)
    if type(notes) ~= "string" or notes == "" then return nil end
    local cid = string.match(notes, "%[RTVS_CLIP_ID:([^%]]+)%]")
    if cid and cid ~= "" then
        return cid
    end
    return nil
end

local function find_or_create_track(track_name)
    local wanted = tostring(track_name or "Dialogue")
    local count = reaper.CountTracks(0)
    for i = 0, count - 1 do
        local tr = reaper.GetTrack(0, i)
        local ok, name = reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", "", false)
        if ok and name == wanted then
            return tr
        end
    end
    reaper.InsertTrackAtIndex(count, true)
    local new_tr = reaper.GetTrack(0, count)
    reaper.GetSetMediaTrackInfo_String(new_tr, "P_NAME", wanted, true)
    return new_tr
end

local function build_item_notes(entry, include_notes)
    local tag = entry.notes_tag or ("[RTVS_CLIP_ID:" .. tostring(entry.rtvs_clip_id or "") .. "]")
    if include_notes == false then
        return tag
    end
    local text = tostring(entry.text or "")
    if text ~= "" then
        local prefix = (entry.speaker and entry.speaker ~= "") and (tostring(entry.speaker) .. ": ") or ""
        return tag .. "\n" .. prefix .. text
    end
    return tag
end

local function main()
    if not reaper then return end
    local payload, path_or_err = load_push_payload()
    if not payload then
        reaper.ShowMessageBox(tostring(path_or_err), "RTVS3: Sync Dialogue from RTVS", 0)
        return
    end

    -- Index existing RTVS-managed items by clip ID (only first occurrence updated in place)
    local existing_by_id = {}
    local item_count = reaper.CountMediaItems(0)
    for i = 0, item_count - 1 do
        local item = reaper.GetMediaItem(0, i)
        local _, notes = reaper.GetSetMediaItemInfo_String(item, "P_NOTES", "", false)
        local cid = extract_clip_id(notes)
        if cid and not existing_by_id[cid] then
            existing_by_id[cid] = item
        end
    end

    reaper.Undo_BeginBlock()
    reaper.PreventUIRefresh(1)

    local updated = 0
    local added = 0
    local skipped = 0
    local payload_include_notes = (payload.include_notes ~= false)

    for _, entry in ipairs(payload.dialogue_items or {}) do
        local cid = tostring(entry.rtvs_clip_id or "")
        local pos = tonumber(entry.timeline_pos) or 0.0
        local len = math.max(0.05, tonumber(entry.duration) or 0.05)
        local soffs = math.max(0.0, tonumber(entry.source_in) or 0.0)
        local src_file = tostring(entry.source_file or "")

        local existing = (cid ~= "") and existing_by_id[cid] or nil
        if existing then
            -- Non-destructive update: boundaries and offset only; preserve FX, envelopes, fades
            reaper.SetMediaItemInfo_Value(existing, "D_POSITION", pos)
            reaper.SetMediaItemInfo_Value(existing, "D_LENGTH", len)
            local take = reaper.GetActiveTake(existing)
            if take then
                reaper.SetMediaItemTakeInfo_Value(take, "D_STARTOFFS", soffs)
                if entry.item_name and entry.item_name ~= "" then
                    reaper.GetSetMediaItemTakeInfo_String(take, "P_NAME", tostring(entry.item_name), true)
                end
            end
            local _, include_notes_str = reaper.GetSetMediaItemInfo_String(existing, "P_EXT:RTVS3_INCLUDE_NOTES", "", false)
            local allow_notes = payload_include_notes
            if include_notes_str == "0" then
                allow_notes = false
            elseif include_notes_str == "1" then
                allow_notes = true
            end
            if allow_notes then
                reaper.GetSetMediaItemInfo_String(existing, "P_NOTES", build_item_notes(entry, true), true)
            end
            updated = updated + 1
        elseif src_file ~= "" then
            local tr = find_or_create_track(entry.track_name or entry.speaker or "Dialogue")
            local new_item = reaper.AddMediaItemToTrack(tr)
            if new_item then
                reaper.SetMediaItemInfo_Value(new_item, "D_POSITION", pos)
                reaper.SetMediaItemInfo_Value(new_item, "D_LENGTH", len)
                local take = reaper.AddTakeToMediaItem(new_item)
                if take then
                    local pcm_src = reaper.PCM_Source_CreateFromFile(src_file)
                    if pcm_src then
                        reaper.SetMediaItemTake_Source(take, pcm_src)
                    end
                    reaper.SetMediaItemTakeInfo_Value(take, "D_STARTOFFS", soffs)
                    if entry.item_name and entry.item_name ~= "" then
                        reaper.GetSetMediaItemTakeInfo_String(take, "P_NAME", tostring(entry.item_name), true)
                    end
                end
                reaper.GetSetMediaItemInfo_String(new_item, "P_NOTES", build_item_notes(entry, payload_include_notes), true)
                if not payload_include_notes then
                    reaper.GetSetMediaItemInfo_String(new_item, "P_EXT:RTVS3_INCLUDE_NOTES", "0", true)
                end
                added = added + 1
            else
                skipped = skipped + 1
            end
        else
            skipped = skipped + 1
        end
    end

    reaper.PreventUIRefresh(-1)
    reaper.UpdateArrange()
    reaper.Undo_EndBlock("RTVS3: Sync Dialogue from RTVS", -1)

    reaper.MB(
        string.format(
            "RTVS3 Dialogue Sync complete.\n\nUpdated: %d item(s)\nAdded: %d item(s)\nSkipped: %d item(s)\n\n"
                .. "All non-dialogue tracks, FX chains, envelopes, and routing were preserved.",
            updated,
            added,
            skipped
        ),
        "RTVS3: Sync Dialogue from RTVS",
        0
    )
end

main()
