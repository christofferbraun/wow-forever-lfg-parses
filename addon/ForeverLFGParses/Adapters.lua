local ADDON, ns = ...

ns.SeenListings = ns.SeenListings or {}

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

local function EnsureScanButton(row, anchor)
    if row.ForeverLFGScanButton then
        return row.ForeverLFGScanButton
    end
    local button = CreateFrame("Button", nil, row, "UIPanelButtonTemplate")
    button:SetSize(44, 18)
    button:SetText("Scan")
    button:SetPoint("RIGHT", row.ForeverLFGParseLabel or anchor or row, "LEFT", -4, 0)
    button:SetScript("OnClick", function(self)
        local listing = self.listing
        if not listing then
            return
        end
        ns.ScanListing(listing.members, listing.zoneID)
        ReloadUI()
    end)
    row.ForeverLFGScanButton = button
    return button
end

local function RememberSeen(members, zoneID)
    for _, member in ipairs(members or {}) do
        local raw = type(member) == "table" and member.name or member
        local key = raw and ns.NameKey(raw)
        if key then
            ns.SeenListings[key] = { zoneID = zoneID, members = members }
        end
    end
end

local function HookShiftScan(row)
    if row.ForeverLFGShiftHooked or not row.HookScript then
        return
    end
    row.ForeverLFGShiftHooked = true
    row:HookScript("OnClick", function(self)
        if not IsShiftKeyDown or not IsShiftKeyDown() then
            return
        end
        local listing = self.ForeverLFGScan
        if listing and listing.zoneID then
            ns.ScanListing(listing.members, listing.zoneID)
            ReloadUI()
        end
    end)
end

local function Paint(row, rawName, anchor, zoneID, members)
    if not row or not rawName then
        return
    end
    local label = EnsureLabel(row, anchor)
    local button = EnsureScanButton(row, anchor)
    if not zoneID or not ns.RANKING_ZONES[zoneID] then
        label:SetText("")
        label:Hide()
        button:Hide()
        row.ForeverLFGScan = nil
        return
    end
    members = members or { rawName }
    RememberSeen(members, zoneID)
    row.ForeverLFGScan = { zoneID = zoneID, members = members }
    button.listing = row.ForeverLFGScan
    button:Show()
    HookShiftScan(row)
    if ns.AutoScanEnabled() then
        ns.ScanMembers(members, zoneID)
    end
    local text = ns.ShortLabel(rawName, zoneID)
    if text then
        label:SetText(text)
        label:Show()
    else
        label:SetText("")
        label:Hide()
    end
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

local function SearchMembers(resultID, leader)
    local members = {}
    if leader then
        members[#members + 1] = leader
    end
    if not resultID or not C_LFGList or not C_LFGList.GetSearchResultInfo then
        return members
    end
    local info = C_LFGList.GetSearchResultInfo(resultID)
    local count = info and info.numMembers or 0
    for index = 1, count do
        local member = C_LFGList.GetSearchResultPlayerInfo and C_LFGList.GetSearchResultPlayerInfo(resultID, index)
        if member and member.name then
            members[#members + 1] = {
                name = member.name,
                classFilename = member.classFilename,
                specName = member.specName,
                assignedRole = member.assignedRole,
            }
        end
    end
    return members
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
                    Paint(child, leader, child.Name, zoneID, SearchMembers(child.resultID, leader))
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
                    local members = { raw }
                    if type(entry.members) == "table" then
                        for _, member in ipairs(entry.members) do
                            members[#members + 1] = member
                        end
                    end
                    Paint(child, raw, child.name, zoneID, members)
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
                    { name = raw, class = request and request.class },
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
                    Paint(child, raw, child.Name, zoneID, SearchMembers(child.resultID, raw))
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
                local members = { { name = entry.name, class = entry.class, role = entry.role } }
                local extra = (entry.data and entry.data.members) or listing.members
                if type(extra) == "table" then
                    for _, member in ipairs(extra) do
                        members[#members + 1] = member
                    end
                end
                Paint(child, entry.name, child.meta or child.name, zoneID, members)
            end
        end)
    end)
end

function ns.EnsureRefreshButton()
    if ns.refreshButton then
        return ns.refreshButton
    end
    local button = CreateFrame("Button", "ForeverLFGParsesRefreshButton", UIParent, "UIPanelButtonTemplate")
    button:SetSize(72, 22)
    button:SetPoint("TOP", UIParent, "TOP", 0, -40)
    button:SetText("Refresh")
    button:SetScript("OnClick", function()
        ReloadUI()
    end)
    button:Hide()
    ns.refreshButton = button
    return button
end

local function AnyFinderShown()
    local frames = { LFGBrowseFrame, GroupBulletinBoardFrame, LFGForeverFrame, DiceboundFinderFrame }
    for _, frame in ipairs(frames) do
        if frame and frame.IsShown and frame:IsShown() then
            return true
        end
    end
    return false
end

function ns.RefreshAdapters()
    ns.RefreshBlizzard()
    ns.RefreshHowItShouldBe()
    ns.RefreshBulletinBoard()
    ns.RefreshLFGForever()
    ns.RefreshDicebound()
    local button = ns.EnsureRefreshButton()
    if AnyFinderShown() then
        button:Show()
    else
        button:Hide()
    end
end

function ns.StartAdapterTicker()
    if ns.adapterTicker then
        return
    end
    ns.EnsureRefreshButton()
    ns.adapterTicker = C_Timer.NewTicker(1.0, function()
        ns.RefreshAdapters()
    end)
end
