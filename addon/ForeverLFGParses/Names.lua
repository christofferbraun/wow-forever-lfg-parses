local ADDON, ns = ...

local REALM_SUFFIX = {
    ["roleplay pvp"] = "roleplay-pvp",
    ["roleplay-pvp"] = "roleplay-pvp",
    ["rppvp"] = "roleplay-pvp",
    ["roleplay"] = "roleplay",
    ["normal"] = "normal",
    ["pvp"] = "pvp",
    ["pve"] = "normal",
}

function ns.RulesetFromRealm(realm)
    if type(realm) ~= "string" or realm == "" then
        return nil
    end
    local compact = realm:lower():gsub("[%s_%-]", "")
    if compact:find("roleplay", 1, true) and compact:find("pvp", 1, true) then
        return "roleplay-pvp"
    end
    if compact:find("roleplay", 1, true) or compact == "rp" then
        return "roleplay"
    end
    if compact:find("pvp", 1, true) then
        return "pvp"
    end
    if compact:find("normal", 1, true) or compact:find("pve", 1, true) then
        return "normal"
    end
    return REALM_SUFFIX[realm:lower()]
end

function ns.NormalizeName(raw)
    if type(raw) ~= "string" then
        return nil
    end
    local text = raw:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    text = text:match("^%s*(.-)%s*$") or ""
    text = text:gsub("%s+", " ")
    local ruleset
    local head, tail = text:match("^(.-)%-(.+)$")
    if head and tail and ns.RulesetFromRealm(tail) and head:find(" ", 1, true) then
        ruleset = ns.RulesetFromRealm(tail)
        text = head:match("^%s*(.-)%s*$")
    elseif not text:find(" ", 1, true) and select(2, text:gsub("%-", "")) == 1 then
        -- WCL wants a space. A single hyphen between first name and surname is not a realm.
        text = text:gsub("%-", " ")
    end
    if text == "" then
        return nil
    end
    return text, ruleset
end

function ns.NameKey(raw)
    local name = ns.NormalizeName(raw)
    if not name then
        return nil
    end
    return name:lower()
end

function ns.HasSurname(raw)
    local name = ns.NormalizeName(raw)
    return name ~= nil and name:find(" ", 1, true) ~= nil
end

function ns.RegionSlug()
    local id = GetCurrentRegion and GetCurrentRegion() or nil
    local map = { [1] = "US", [2] = "KR", [3] = "EU", [4] = "TW", [5] = "CN" }
    if id and map[id] then
        return map[id]
    end
    local named = GetCurrentRegionName and GetCurrentRegionName() or nil
    if type(named) == "string" and named ~= "" then
        return named:upper()
    end
    return "US"
end

function ns.LocalRuleset()
    local realm = GetRealmName and GetRealmName() or nil
    return ns.RulesetFromRealm(realm) or "normal", realm
end
