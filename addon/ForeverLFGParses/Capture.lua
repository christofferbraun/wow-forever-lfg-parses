local ADDON, ns = ...

local function DB()
    ForeverLFGParsesDB = ForeverLFGParsesDB or {}
    ForeverLFGParsesDB.players = ForeverLFGParsesDB.players or {}
    return ForeverLFGParsesDB
end

function ns.AutoScanEnabled()
    return ForeverLFGParsesDB and ForeverLFGParsesDB.autoScan and true or false
end

function ns.RememberPlayer(rawName, info)
    local zoneID = info and tonumber(info.zoneID)
    if not zoneID or not ns.RANKING_ZONES[zoneID] then
        return
    end
    if not (info and info.scan) and not ns.AutoScanEnabled() then
        return
    end
    local name, embedded = ns.NormalizeName(rawName)
    if not name or not ns.HasSurname(name) then
        return
    end
    local db = DB()
    local ruleset, realm = ns.LocalRuleset()
    local region = ns.RegionSlug()
    db.region = region
    db.ruleset = ruleset
    db.realm = realm
    local key = name:lower()
    local row = db.players[key] or {}
    row.name = name
    row.region = region
    row.ruleset = embedded or (info and info.ruleset) or row.ruleset or ruleset
    row.realm = realm
    row.listings = row.listings or {}
    local listing = row.listings[zoneID] or {}
    listing.zoneID = zoneID
    listing.activity = (info and info.activity) or listing.activity
    if info then
        listing.class = info.class or info.classFilename or listing.class
        listing.spec = info.spec or info.specName or listing.spec
        listing.role = info.role or info.assignedRole or listing.role
        row.class = listing.class or row.class
        row.spec = listing.spec or row.spec
        row.role = listing.role or row.role
    end
    listing.lastSeen = time()
    if info and info.scan then
        listing.scan = true
    end
    row.listings[zoneID] = listing
    row.zoneID = zoneID
    row.lastSeen = listing.lastSeen
    db.players[key] = row
end

local function RoleFromLFG(roles)
    if type(roles) ~= "table" then
        return nil
    end
    if roles.healer then
        return "HEALER"
    end
    if roles.tank then
        return "TANK"
    end
    if roles.damager then
        return "DAMAGER"
    end
    return nil
end

function ns.ApplicantMembers(zoneID)
    local members = {}
    zoneID = tonumber(zoneID)
    if not zoneID or ns.ActiveEntryZone() ~= zoneID then
        return members
    end
    if not C_LFGList or not C_LFGList.GetApplicants then
        return members
    end
    local ok, applicants = pcall(C_LFGList.GetApplicants)
    if not ok or type(applicants) ~= "table" then
        return members
    end
    for _, applicantID in ipairs(applicants) do
        local info = C_LFGList.GetApplicantInfo and C_LFGList.GetApplicantInfo(applicantID)
        local count = info and info.numMembers or 1
        for index = 1, count do
            local name, class, _localized, _level, _itemLevel, _honor, tank, healer, damage, assignedRole = C_LFGList.GetApplicantMemberInfo(applicantID, index)
            if name then
                local role = assignedRole
                if not role then
                    if healer then
                        role = "HEALER"
                    elseif tank then
                        role = "TANK"
                    elseif damage then
                        role = "DAMAGER"
                    end
                end
                members[#members + 1] = { name = name, class = class, role = role }
            end
        end
    end
    return members
end

function ns.ScanListing(members, zoneID)
    local all = {}
    for _, member in ipairs(members or {}) do
        all[#all + 1] = member
    end
    for _, member in ipairs(ns.ApplicantMembers(zoneID)) do
        all[#all + 1] = member
    end
    return ns.ScanMembers(all, zoneID)
end

function ns.ScanMembers(members, zoneID)
    zoneID = tonumber(zoneID)
    if not zoneID or not ns.RANKING_ZONES[zoneID] then
        return 0
    end
    local queued = 0
    local seen = {}
    for _, member in ipairs(members or {}) do
        local raw = type(member) == "table" and member.name or member
        local key = raw and ns.NameKey(raw)
        if key and not seen[key] and ns.HasSurname(raw) then
            seen[key] = true
            local info = type(member) == "table" and member or {}
            ns.RememberPlayer(raw, {
                scan = true,
                zoneID = zoneID,
                class = info.class or info.classFilename,
                spec = info.spec or info.specName,
                role = info.role or info.assignedRole,
            })
            queued = queued + 1
        end
    end
    return queued
end

function ns.CaptureSearchResults()
    if not ns.AutoScanEnabled() then
        return
    end
    if not C_LFGList or not C_LFGList.GetSearchResults then
        return
    end
    local ok, _total, results = pcall(C_LFGList.GetSearchResults)
    if not ok or type(results) ~= "table" then
        if ok and type(_total) == "table" then
            results = _total
        else
            return
        end
    end
    for _, resultID in ipairs(results) do
        local info = C_LFGList.GetSearchResultInfo and C_LFGList.GetSearchResultInfo(resultID)
        local zoneID = ns.SearchResultZone(info)
        if zoneID then
            local count = info and info.numMembers or 1
            for index = 1, count do
                local member = C_LFGList.GetSearchResultPlayerInfo and C_LFGList.GetSearchResultPlayerInfo(resultID, index)
                if member and member.name then
                    ns.RememberPlayer(member.name, {
                        zoneID = zoneID,
                        activity = info and (info.name or info.comment),
                        classFilename = member.classFilename,
                        specName = member.specName,
                        role = member.assignedRole or RoleFromLFG(member.lfgRoles),
                    })
                end
            end
            if info and info.leaderName then
                ns.RememberPlayer(info.leaderName, { zoneID = zoneID, activity = info.name or info.comment })
            end
        end
    end
end

function ns.CaptureApplicants()
    if not ns.AutoScanEnabled() then
        return
    end
    if not C_LFGList or not C_LFGList.GetApplicants then
        return
    end
    local zoneID = ns.ActiveEntryZone()
    if not zoneID then
        return
    end
    local ok, applicants = pcall(C_LFGList.GetApplicants)
    if not ok or type(applicants) ~= "table" then
        return
    end
    for _, applicantID in ipairs(applicants) do
        local info = C_LFGList.GetApplicantInfo and C_LFGList.GetApplicantInfo(applicantID)
        local members = info and info.numMembers or 1
        for index = 1, members do
            local name, class, _localized, _level, _itemLevel, _honor, tank, healer, damage, assignedRole = C_LFGList.GetApplicantMemberInfo(applicantID, index)
            if name then
                local role = assignedRole
                if not role then
                    if healer then
                        role = "HEALER"
                    elseif tank then
                        role = "TANK"
                    elseif damage then
                        role = "DAMAGER"
                    end
                end
                ns.RememberPlayer(name, { zoneID = zoneID, class = class, role = role })
            end
        end
    end
end
