local ADDON, ns = ...

local function Safe(fn)
    local ok = pcall(fn)
    return ok
end

local function EnsureLabel(row, anchor)
    if row.ForeverLFGParseLabel then
        return row.ForeverLFGParseLabel
    end
    local label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    label:SetPoint("RIGHT", anchor or row, "RIGHT", -4, 0)
    label:SetJustifyH("RIGHT")
    row.ForeverLFGParseLabel = label
    return label
end

local function Paint(row, rawName, anchor, zoneID, info)
    if not row or not rawName then
        return
    end
    local label = EnsureLabel(row, anchor)
    if not zoneID or not ns.RANKING_ZONES[zoneID] then
        label:SetText("")
        label:Hide()
        return
    end
    info = info or {}
    info.zoneID = zoneID
    ns.RememberPlayer(rawName, info)
    local text = ns.ShortLabel(rawName, zoneID)
    if not text then
        label:SetText("")
        label:Hide()
        return
    end
    label:SetText(text)
    label:Show()
    row.ForeverLFGZone = zoneID
end

local function ScanChildren(frame, visitor, depth)
    if not frame or (depth or 0) > 8 or not frame.GetChildren then
        return
    end
    local children = { frame:GetChildren() }
    for _, child in ipairs(children) do
        visitor(child)
        ScanChildren(child, visitor, (depth or 0) + 1)
    end
end

local function FontText(font)
    if font and font.GetText then
        return font:GetText()
    end
    return nil
end

function ns.RefreshBlizzard()
    Safe(function()
        if not LFGBrowseFrame or not LFGBrowseFrame.IsShown or not LFGBrowseFrame:IsShown() then
            return
        end
        ScanChildren(LFGBrowseFrame, function(child)
            if child.resultID and child.Name and C_LFGList and C_LFGList.GetSearchResultInfo then
                local info = C_LFGList.GetSearchResultInfo(child.resultID)
                local zoneID = ns.SearchResultZone(info)
                local leader = info and info.leaderName
                if leader then
                    local names = { leader }
                    local count = info.numMembers or 1
                    for index = 1, count do
                        local member = C_LFGList.GetSearchResultPlayerInfo(child.resultID, index)
                        if member and member.name then
                            names[#names + 1] = member.name
                            if zoneID then
                                ns.RememberPlayer(member.name, {
                                    zoneID = zoneID,
                                    classFilename = member.classFilename,
                                    specName = member.specName,
                                    role = member.assignedRole,
                                })
                            end
                        end
                    end
                    Paint(child, leader, child.Name, zoneID)
                    child.ForeverLFGMembers = names
                end
            end
        end)
    end)
end

function ns.RefreshHowItShouldBe()
    Safe(function()
        if not LFGBrowseFrame then
            return
        end
        ScanChildren(LFGBrowseFrame, function(child)
            local entry = child.entry
            if type(entry) == "table" and child.name and child.name.SetText then
                local raw = entry.name or (entry.leader and entry.leader.name)
                if raw then
                    local zoneID = ns.ZoneFromListing(entry.activityIDs, {
                        entry.activity,
                        entry.activities and entry.activities[1],
                        entry.comment,
                        entry.title,
                    })
                    Paint(child, raw, child.name, zoneID, {
                        class = entry.class or (entry.leader and entry.leader.class),
                        role = entry.role or (entry.leader and entry.leader.role),
                    })
                end
            end
        end)
    end)
end

function ns.RefreshBulletinBoard()
    Safe(function()
        local board = GroupBulletinBoardFrame
        if not board then
            return
        end
        ScanChildren(board, function(child)
            local request = child.requestData or child.request
            local raw = request and request.name
            if not raw and child.Name and child.Name.GetText then
                raw = child.Name:GetText()
            end
            if raw and child.Name then
                local zoneID = ns.ZoneFromListing(nil, {
                    request and request.message,
                    request and request.dungeon,
                    FontText(child.Dungeon),
                }, request and request.dungeon)
                Paint(child, raw, child.Time or child.Name, zoneID, {
                    class = request and request.class,
                })
            end
        end)
    end)
end

function ns.RefreshLFGForever()
    Safe(function()
        local frame = LFGForeverFrame
        if not frame then
            return
        end
        ScanChildren(frame, function(child)
            if child.Name and child.Name.GetText then
                local raw = child.Name:GetText()
                if raw and raw ~= "" then
                    local info = child.resultID and C_LFGList and C_LFGList.GetSearchResultInfo and C_LFGList.GetSearchResultInfo(child.resultID)
                    local zoneID = ns.SearchResultZone(info) or ns.ZoneFromText(FontText(child.ActivityName))
                    Paint(child, raw, child.Name, zoneID)
                end
            end
        end)
    end)
end

function ns.RefreshDicebound()
    Safe(function()
        local frame = DiceboundFinderFrame
        if not frame then
            return
        end
        ScanChildren(frame, function(child)
            local entry = child.e
            if type(entry) == "table" and entry.name then
                local listing = entry.listing or entry.l or entry
                local zoneID = ns.ZoneFromListing(listing.activityIDs or entry.activityIDs, {
                    listing.activity,
                    entry.activity,
                    entry.d and entry.d[1],
                    FontText(child.name),
                })
                Paint(child, entry.name, child.meta or child.name, zoneID, {
                    class = entry.class,
                    role = entry.role,
                })
                if zoneID and entry.data and type(entry.data.members) == "table" then
                    for _, member in ipairs(entry.data.members) do
                        if member and member.name then
                            ns.RememberPlayer(member.name, {
                                zoneID = zoneID,
                                class = member.class,
                                role = member.role,
                            })
                        end
                    end
                end
            end
        end)
    end)
end

function ns.RefreshAdapters()
    ns.RefreshBlizzard()
    ns.RefreshHowItShouldBe()
    ns.RefreshBulletinBoard()
    ns.RefreshLFGForever()
    ns.RefreshDicebound()
end

function ns.StartAdapterTicker()
    if ns.adapterTicker then
        return
    end
    ns.adapterTicker = C_Timer.NewTicker(1.0, function()
        ns.RefreshAdapters()
    end)
end
