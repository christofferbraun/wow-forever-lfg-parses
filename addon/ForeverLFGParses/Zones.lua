local ADDON, ns = ...

-- Forever Group Finder activity IDs. Onyxia and quest-zone Hyjal are not looked up.
local ACTIVITY_ZONES = {
    [1987] = 3002, -- Hyjal Summit
    [1988] = 3003, -- The Barrow Deeps
}

local SKIP_ACTIVITY = {
    [1991] = true, -- Hyjal quest zone
    [838] = true, -- Onyxia's Lair
    [1612] = true,
}

local BOARD_KEYS = {
    HS = 3002,
    BD = 3003,
}

ns.RANKING_ZONES = {
    [3002] = true,
    [3003] = true,
}

local function Tokens(text)
    local tokens = {}
    for token in string.gmatch(text, "[%a%d]+") do
        tokens[token] = true
    end
    return tokens
end

function ns.ZoneFromText(text)
    if type(text) ~= "string" or text == "" then
        return nil
    end
    local lowered = string.lower(text)
    lowered = lowered:gsub("'", ""):gsub("'", "")
    local tokens = Tokens(lowered)
    if lowered:find("onyxia", 1, true) or tokens.ony then
        return nil
    end
    local hyjalText = lowered
    if lowered:find("mount hyjal", 1, true) and not lowered:find("summit", 1, true) then
        hyjalText = lowered:gsub("mount hyjal", " ")
    end
    local hyjalTokens = Tokens(hyjalText)
    local hits = {}
    local count = 0
    local function Hit(zone)
        if not hits[zone] then
            hits[zone] = true
            count = count + 1
        end
    end
    if lowered:find("barrow", 1, true) or tokens.bd then
        Hit(3003)
    end
    if hyjalText:find("hyjal summit", 1, true) or hyjalTokens.hs or hyjalTokens.hyjal then
        Hit(3002)
    end
    if count ~= 1 then
        return nil
    end
    for zone in pairs(hits) do
        return zone
    end
    return nil
end

local function ActivityName(activityID)
    if not C_LFGList or not C_LFGList.GetActivityInfoTable then
        return nil
    end
    local ok, info = pcall(C_LFGList.GetActivityInfoTable, activityID)
    if not ok or type(info) ~= "table" then
        return nil
    end
    return info.fullName or info.shortName or info.name
end

function ns.ZoneFromListing(activityIDs, texts, boardKey)
    local mapped = {}
    local mappedCount = 0
    local sawActivity = false
    if type(activityIDs) == "table" then
        for _, activityID in ipairs(activityIDs) do
            local numeric = tonumber(activityID)
            if numeric then
                sawActivity = true
                if SKIP_ACTIVITY[numeric] then
                    return nil
                end
                local zone = ACTIVITY_ZONES[numeric]
                if not zone then
                    local named = ActivityName(numeric)
                    zone = named and ns.ZoneFromText(named) or nil
                end
                if not zone then
                    return nil
                end
                if not mapped[zone] then
                    mapped[zone] = true
                    mappedCount = mappedCount + 1
                end
            end
        end
    elseif activityIDs ~= nil then
        return ns.ZoneFromListing({ activityIDs }, texts, boardKey)
    end
    if mappedCount == 1 then
        for zone in pairs(mapped) do
            return zone
        end
    end
    if mappedCount > 1 or sawActivity then
        return nil
    end

    if type(boardKey) == "string" and boardKey ~= "" then
        local key = string.upper(boardKey)
        if BOARD_KEYS[key] then
            return BOARD_KEYS[key]
        end
        if key == "HYJAL" or key == "ONY" or key == "ONYXIA" then
            return nil
        end
    end

    local chunks = {}
    if type(texts) == "table" then
        for _, part in ipairs(texts) do
            if type(part) == "string" and part ~= "" then
                chunks[#chunks + 1] = part
            end
        end
    elseif type(texts) == "string" then
        chunks[1] = texts
    end
    if type(boardKey) == "string" then
        chunks[#chunks + 1] = boardKey
    end
    return ns.ZoneFromText(table.concat(chunks, " "))
end

function ns.SearchResultZone(info)
    if type(info) ~= "table" then
        return nil
    end
    return ns.ZoneFromListing(info.activityIDs, { info.name, info.comment, info.activityName })
end

function ns.ActiveEntryZone()
    if not C_LFGList or not C_LFGList.GetActiveEntryInfo then
        return nil
    end
    local ok, info = pcall(C_LFGList.GetActiveEntryInfo)
    if not ok or type(info) ~= "table" then
        return nil
    end
    return ns.SearchResultZone(info)
end
