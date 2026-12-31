local ADDON, ns = ...

local frame = CreateFrame("Frame")
frame:RegisterEvent("ADDON_LOADED")
frame:RegisterEvent("PLAYER_LOGIN")
frame:RegisterEvent("LFG_LIST_SEARCH_RESULTS_RECEIVED")
frame:RegisterEvent("LFG_LIST_APPLICANT_LIST_UPDATED")
frame:RegisterEvent("LFG_LIST_SEARCH_RESULT_UPDATED")

local copyBox

local function EnsureCopyBox()
    if copyBox then
        return copyBox
    end
    copyBox = CreateFrame("EditBox", "ForeverLFGParsesCopyBox", UIParent, "InputBoxTemplate")
    copyBox:SetSize(420, 24)
    copyBox:SetPoint("CENTER")
    copyBox:SetAutoFocus(true)
    copyBox:Hide()
    copyBox:SetScript("OnEscapePressed", function(self)
        self:Hide()
    end)
    copyBox:SetScript("OnEnterPressed", function(self)
        self:Hide()
    end)
    return copyBox
end

local function ShowLink(raw)
    local name = ns.NormalizeName(raw or "")
    local zoneID = name and ForeverLFGParsesDB and ForeverLFGParsesDB.players and ForeverLFGParsesDB.players[name:lower()] and ForeverLFGParsesDB.players[name:lower()].zoneID
    local row = name and ns.Lookup(name, zoneID)
    local ruleset = ns.LocalRuleset()
    local region = ns.RegionSlug():lower()
    local url = row and row.url
    if (not url or url == "") and name then
        url = "https://forever.warcraftlogs.com/character/" .. region .. "/" .. ruleset .. "/" .. name:gsub(" ", "%%20")
    end
    if not url then
        print("|cffc8a24aForever LFG Parses:|r use /flp link First Surname")
        return
    end
    local box = EnsureCopyBox()
    box:SetText(url)
    box:Show()
    box:HighlightText()
    box:SetFocus()
end

local function ScanByName(raw)
    local name = ns.NormalizeName(raw or "")
    local key = name and ns.NameKey(name)
    local listing = key and ns.SeenListings and ns.SeenListings[key]
    if not listing then
        print("|cffc8a24aForever LFG Parses:|r open the listing, then /lfgparses scan First Surname")
        return
    end
    local queued = ns.ScanListing(listing.members, listing.zoneID)
    if queued == 0 then
        print("|cffc8a24aForever LFG Parses:|r that listing is not Hyjal Summit or Barrow Deeps.")
        return
    end
    ReloadUI()
end

local function HandleSlash(msg)
    msg = (msg or ""):match("^%s*(.-)%s*$")
    local command, rest = msg:match("^(%S+)%s*(.-)$")
    command = command and command:lower() or ""
    if command == "link" then
        ShowLink(rest)
        return
    end
    if command == "scan" then
        ScanByName(rest)
        return
    end
    if command == "refresh" then
        ReloadUI()
        return
    end
    if command == "auto" then
        rest = (rest or ""):lower()
        ForeverLFGParsesDB = ForeverLFGParsesDB or { players = {} }
        if rest == "on" then
            ForeverLFGParsesDB.autoScan = true
        elseif rest == "off" then
            ForeverLFGParsesDB.autoScan = false
        end
        print("|cffc8a24aForever LFG Parses:|r auto scan is " .. (ForeverLFGParsesDB.autoScan and "on." or "off."))
        if rest == "on" or rest == "off" then
            ReloadUI()
        end
        return
    end
    local count = 0
    if ForeverLFGParsesDB and ForeverLFGParsesDB.players then
        for _ in pairs(ForeverLFGParsesDB.players) do
            count = count + 1
        end
    end
    local loaded = ForeverLFGParsesData and ForeverLFGParsesData.generatedAt
    print("|cffc8a24aForever LFG Parses:|r " .. count .. " names recorded. Data file " .. (loaded and "loaded." or "not loaded yet."))
    print(" /lfgparses scan First Surname")
    print(" /lfgparses refresh")
    print(" /lfgparses auto on|off")
    print(" /flp link First Surname")
end

SLASH_FOREVERLFGPARSES1 = "/flp"
SLASH_FOREVERLFGPARSES2 = "/lfgparses"
SlashCmdList.FOREVERLFGPARSES = HandleSlash

frame:SetScript("OnEvent", function(_, event, arg1)
    if event == "ADDON_LOADED" and arg1 == ADDON then
        ForeverLFGParsesDB = ForeverLFGParsesDB or { players = {} }
        ForeverLFGParsesDB.players = ForeverLFGParsesDB.players or {}
        if ForeverLFGParsesDB.autoScan == nil then
            ForeverLFGParsesDB.autoScan = false
        end
        local ruleset, realm = ns.LocalRuleset()
        ForeverLFGParsesDB.region = ns.RegionSlug()
        ForeverLFGParsesDB.ruleset = ruleset
        ForeverLFGParsesDB.realm = realm
    elseif event == "PLAYER_LOGIN" then
        ns.HookTooltip()
        ns.StartAdapterTicker()
        ns.CaptureSearchResults()
    elseif event == "LFG_LIST_SEARCH_RESULTS_RECEIVED" or event == "LFG_LIST_SEARCH_RESULT_UPDATED" then
        ns.CaptureSearchResults()
        ns.RefreshAdapters()
    elseif event == "LFG_LIST_APPLICANT_LIST_UPDATED" then
        ns.CaptureApplicants()
    end
end)
