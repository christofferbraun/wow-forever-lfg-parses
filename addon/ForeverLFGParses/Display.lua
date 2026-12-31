local ADDON, ns = ...

ns.ZONE_LABELS = {
    [3002] = "Hyjal Summit",
    [3003] = "Barrow Deeps",
}

function ns.ParseColor(value)
    local n = tonumber(value)
    if not n then
        return 0.62, 0.62, 0.62
    end
    if n >= 100 then
        return 0.90, 0.80, 0.50
    elseif n >= 99 then
        return 0.89, 0.41, 0.66
    elseif n >= 95 then
        return 1.00, 0.50, 0.00
    elseif n >= 75 then
        return 0.64, 0.21, 0.93
    elseif n >= 50 then
        return 0.00, 0.44, 0.87
    elseif n >= 25 then
        return 0.12, 1.00, 0.00
    end
    return 0.40, 0.40, 0.40
end

function ns.ColorCode(value)
    local r, g, b = ns.ParseColor(value)
    return string.format("|cff%02x%02x%02x", r * 255, g * 255, b * 255)
end

function ns.FormatPair(best, median)
    if best == nil then
        return "|cff9d9d9d--|r"
    end
    local bestText = string.format("%s%.1f|r", ns.ColorCode(best), best)
    if median == nil then
        return bestText
    end
    return bestText .. "|cff9d9d9d/|r" .. string.format("%s%.1f|r", ns.ColorCode(median), median)
end

function ns.ShortLabel(rawName, zoneID)
    local row, status = ns.Lookup(rawName, zoneID)
    if status == "skip" then
        return nil
    end
    if status == "ok" and row then
        return ns.FormatPair(row.best, row.median)
    end
    if status == "scanning" then
        return "|cff9d9d9dscanning…|r"
    end
    if status == "unscanned" then
        return nil
    end
    return "|cff9d9d9dno data|r"
end

function ns.AddTooltipLines(tooltip, rawName, memberNames, zoneID)
    if not tooltip or not rawName then
        return
    end
    local row, status = ns.Lookup(rawName, zoneID)
    if status == "skip" then
        return
    end
    tooltip:AddLine(" ")
    tooltip:AddLine("Warcraft Logs", 0.79, 0.64, 0.29)
    if ns.ZONE_LABELS[zoneID] then
        tooltip:AddLine(ns.ZONE_LABELS[zoneID], 0.8, 0.8, 0.8)
    end
    if status == "unscanned" then
        tooltip:AddLine("Not scanned. Click Scan, or /lfgparses scan First Surname.", 0.7, 0.7, 0.7, true)
    elseif status == "scanning" then
        tooltip:AddLine("Scanning. Leave the companion running, then click Refresh.", 0.7, 0.7, 0.7, true)
    elseif status ~= "ok" or not row then
        tooltip:AddLine("No parse data.", 0.7, 0.7, 0.7)
    else
        tooltip:AddDoubleLine("Best / median", ns.FormatPair(row.best, row.median), 1, 1, 1, 1, 1, 1)
        if row.role or row.metric then
            tooltip:AddDoubleLine("Role", (row.role or "") .. " (" .. (row.metric or "") .. ")", 0.8, 0.8, 0.8, 0.8, 0.8, 0.8)
        end
        if row.url and row.url ~= "" then
            tooltip:AddLine(row.url, 0.4, 0.7, 1, true)
            tooltip:AddLine("Copy the link with /flp link", 0.6, 0.6, 0.6)
        end
    end
    if memberNames and #memberNames > 1 then
        local best, median, count = ns.GroupAverage(memberNames, zoneID)
        if best then
            tooltip:AddDoubleLine("Group average (" .. count .. ")", ns.FormatPair(best, median), 1, 0.82, 0, 1, 1, 1)
        end
    end
    tooltip:Show()
end
