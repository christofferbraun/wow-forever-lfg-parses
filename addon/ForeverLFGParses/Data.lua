local ADDON, ns = ...

ForeverLFGParsesData = ForeverLFGParsesData or { players = {} }

local function Players()
    local data = ForeverLFGParsesData
    if type(data) ~= "table" or type(data.players) ~= "table" then
        return {}
    end
    return data.players
end

function ns.Lookup(rawName, zoneID)
    zoneID = tonumber(zoneID)
    if not zoneID or not ns.RANKING_ZONES[zoneID] then
        return nil, "skip"
    end
    local key = ns.NameKey(rawName)
    if not key then
        return nil, "skip"
    end
    local player = Players()[key]
    local row = player and player.zones and (player.zones[zoneID] or player.zones[tostring(zoneID)])
    if row then
        row.name = player.name
        row.url = player.url
        row.zoneID = zoneID
        if row.status == "nodata" or row.best == nil then
            return row, "nodata"
        end
        return row, "ok"
    end
    local seen = ForeverLFGParsesDB and ForeverLFGParsesDB.players and ForeverLFGParsesDB.players[key]
    local listing = seen and seen.listings and (seen.listings[zoneID] or seen.listings[tostring(zoneID)])
    if listing and (listing.scan or ns.AutoScanEnabled()) then
        return nil, "scanning"
    end
    return nil, "unscanned"
end

function ns.GroupAverage(names, zoneID)
    local bestSum, medSum, count = 0, 0, 0
    for _, raw in ipairs(names or {}) do
        local row, status = ns.Lookup(raw, zoneID)
        if status == "ok" and row and row.best then
            bestSum = bestSum + row.best
            medSum = medSum + (row.median or row.best)
            count = count + 1
        end
    end
    if count == 0 then
        return nil
    end
    return bestSum / count, medSum / count, count
end
