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
        local row = ns.Lookup(cleaned)
        if row or (ForeverLFGParsesDB and ForeverLFGParsesDB.players and ForeverLFGParsesDB.players[cleaned:lower()]) then
            return cleaned
        end
    end
    -- Tooltip titles sometimes include level or class after the name.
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

function ns.HookTooltip()
    if ns.tooltipHooked or not GameTooltip then
        return
    end
    ns.tooltipHooked = true
    GameTooltip:HookScript("OnShow", function(tooltip)
        local ok, err = pcall(function()
            if tooltip.ForeverLFGParsesBusy then
                return
            end
            local found = FindKnownName(TooltipText(tooltip))
            if not found then
                return
            end
            tooltip.ForeverLFGParsesBusy = true
            ns.AddTooltipLines(tooltip, found)
            tooltip.ForeverLFGParsesBusy = false
        end)
        if not ok then
            tooltip.ForeverLFGParsesBusy = false
        end
    end)
end
