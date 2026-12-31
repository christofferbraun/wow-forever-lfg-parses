local ADDON, ns = ...

local function TooltipText(tooltip)
    local name = tooltip and tooltip.GetName and tooltip:GetName()
    if not name then
        return nil
    end
    local left = _G[name .. "TextLeft1"]
    if left and left.GetText then
        return left:GetText()
    end
    return nil
end

local function FindKnownName(text)
    if type(text) ~= "string" or text == "" then
        return nil
    end
    local cleaned = ns.NormalizeName(text)
    if cleaned and ns.HasSurname(cleaned) then
        local key = cleaned:lower()
        local db = ForeverLFGParsesDB and ForeverLFGParsesDB.players
        local data = ForeverLFGParsesData and ForeverLFGParsesData.players
        if (db and db[key]) or (data and data[key]) or (ns.SeenListings and ns.SeenListings[key]) then
            return cleaned
        end
    end
    local db = ForeverLFGParsesDB and ForeverLFGParsesDB.players
    if type(db) ~= "table" then
        return nil
    end
    local lower = text:lower()
    for key, player in pairs(db) do
        if type(player) == "table" and player.name and lower:find(player.name:lower(), 1, true) then
            return player.name
        end
        if lower:find(key, 1, true) then
            return player.name or key
        end
    end
    return nil
end

local function ZoneForName(name)
    local key = ns.NameKey(name)
    local player = key and ForeverLFGParsesDB and ForeverLFGParsesDB.players and ForeverLFGParsesDB.players[key]
    local zoneID = player and tonumber(player.zoneID)
    if zoneID and ns.RANKING_ZONES[zoneID] then
        return zoneID
    end
    local seen = key and ns.SeenListings and ns.SeenListings[key]
    zoneID = seen and tonumber(seen.zoneID)
    if zoneID and ns.RANKING_ZONES[zoneID] then
        return zoneID
    end
    return nil
end

function ns.HookTooltip()
    if ns.tooltipHooked or not GameTooltip then
        return
    end
    ns.tooltipHooked = true
    GameTooltip:HookScript("OnShow", function(tooltip)
        local ok = pcall(function()
            if tooltip.ForeverLFGParsesBusy then
                return
            end
            local found = FindKnownName(TooltipText(tooltip))
            if not found then
                return
            end
            local zoneID = ZoneForName(found)
            if not zoneID then
                return
            end
            tooltip.ForeverLFGParsesBusy = true
            local names = nil
            local seen = ns.SeenListings and ns.SeenListings[found:lower()]
            if seen and seen.members then
                names = {}
                for _, member in ipairs(seen.members) do
                    names[#names + 1] = type(member) == "table" and member.name or member
                end
            end
            ns.AddTooltipLines(tooltip, found, names, zoneID)
            tooltip.ForeverLFGParsesBusy = false
        end)
        if not ok then
            tooltip.ForeverLFGParsesBusy = false
        end
    end)
end
