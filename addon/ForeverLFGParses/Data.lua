local ADDON, ns = ...

-- Companion-written table. Missing until the data addon loads or the player reloads.
ForeverLFGParsesData = ForeverLFGParsesData or { players = {} }

local function Players()
    local data = ForeverLFGParsesData
    if type(data) ~= "table" or type(data.players) ~= "table" then
        return {}
    end
    return data.players
end

function ns.Lookup(rawName)
    local key = ns.NameKey(rawName)
    if not key then
        return nil, "pending"
    end
    local row = Players()[key]
    if not row then
        if ForeverLFGParsesDB and ForeverLFGParsesDB.players and ForeverLFGParsesDB.players[key] then
            return nil, "pending"
        end
        return nil, "nodata"
    end
    if row.status == "nodata" or row.best == nil then
        return row, "nodata"
    end
    return row, "ok"
end

function ns.GroupAverage(names)
    local bestSum, medSum, count = 0, 0, 0
    for _, raw in ipairs(names or {}) do
        local row, status = ns.Lookup(raw)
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
