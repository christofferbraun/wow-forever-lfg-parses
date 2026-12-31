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

local function Paint(row, rawName, anchor)
    if not row or not rawName then
        return
    end
    ns.RememberPlayer(rawName)
    local label = EnsureLabel(row, anchor)
    label:SetText(ns.ShortLabel(rawName))
    label:Show()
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

-- Base Forever group finder.
function ns.RefreshBlizzard()
    Safe(function()
        if not LFGBrowseFrame or not LFGBrowseFrame.IsShown or not LFGBrowseFrame:IsShown() then
            return
        end
        ScanChildren(LFGBrowseFrame, function(child)
            if child.resultID and child.Name and C_LFGList and C_LFGList.GetSearchResultInfo then
                local info = C_LFGList.GetSearchResultInfo(child.resultID)
                local leader = info and info.leaderName
                if leader then
                    local names = { leader }
                    local count = info.numMembers or 1
                    for index = 1, count do
                        local member = C_LFGList.GetSearchResultPlayerInfo(child.resultID, index)
                        if member and member.name then
                            names[#names + 1] = member.name
                            ns.RememberPlayer(member.name, {
                                classFilename = member.classFilename,
                                specName = member.specName,
                                role = member.assignedRole,
                            })
                        end
                    end
                    Paint(child, leader, child.Name)
                    child.ForeverLFGMembers = names
                end
            end
        end)
    end)
end

-- LFG - How It Should Be keeps row.entry and row.name.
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
                    Paint(child, raw, child.name)
                end
            end
        end)
    end)
end

-- Group Bulletin Board request rows.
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
                Paint(child, raw, child.Time or child.Name)
            end
        end)
    end)
end

-- LFG Forever rows expose row.Name.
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
                    Paint(child, raw, child.Name)
                end
            end
        end)
    end)
end

-- Dicebound rows keep the player on row.e.name. row.name is the activity title.
function ns.RefreshDicebound()
    Safe(function()
        local frame = DiceboundFinderFrame
        if not frame then
            return
        end
        ScanChildren(frame, function(child)
            local entry = child.e
            if type(entry) == "table" and entry.name then
                Paint(child, entry.name, child.meta or child.name)
                if entry.data and type(entry.data.members) == "table" then
                    for _, member in ipairs(entry.data.members) do
                        if member and member.name then
                            ns.RememberPlayer(member.name, { class = member.class, role = member.role })
                        end
                    end
                end
            end
        end)
    end)
end

function ns.RefreshAdapters()
    ns.RefreshBlizzard()
    if LFGEnhanced or (LFGBrowseFrame and not LFGForeverFrame) then
        ns.RefreshHowItShouldBe()
    else
        ns.RefreshHowItShouldBe()
    end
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
