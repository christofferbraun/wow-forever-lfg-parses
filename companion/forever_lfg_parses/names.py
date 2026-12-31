"""Forever character-name helpers.

Warcraft Logs wants "First Surname" with a space. Hyphenated and first-name-only
forms return null. In-game strings may append "-Realm".
"""

from __future__ import annotations

import re
from urllib.parse import quote

RULESET_SLUGS = ("normal", "pvp", "roleplay", "roleplay-pvp")

# WCL Forever region ids from the live spike, plus Blizzard GetCurrentRegion ids.
REGION_SLUGS = {
    "US": "US",
    "EU": "EU",
    "KR": "KR",
    "TW": "TW",
    "CN": "CN",
    "1": "US",
    "2": "KR",
    "3": "EU",
    "4": "TW",
    "5": "CN",
    "16": "US",
    "17": "EU",
    "18": "KR",
    "19": "TW",
    "20": "CN",
}

_SPACE = re.compile(r"\s+")
_REALM_SUFFIX = re.compile(
    r"-(?:roleplay[\s-]*pvp|rp[\s-]*pvp|roleplay|normal|pvp|pve)$",
    re.IGNORECASE,
)


def ruleset_from_realm(realm: str | None) -> str | None:
    if not realm:
        return None
    text = str(realm).strip().lower().replace("_", " ")
    compact = text.replace(" ", "").replace("-", "")
    if "roleplay" in compact and "pvp" in compact:
        return "roleplay-pvp"
    if compact in {"rppvp", "rppvp"} or compact.endswith("rppvp"):
        return "roleplay-pvp"
    if "roleplay" in compact or compact == "rp":
        return "roleplay"
    if "pvp" in compact:
        return "pvp"
    if "normal" in compact or "pve" in compact:
        return "normal"
    slug = text.replace(" ", "-")
    if slug in RULESET_SLUGS:
        return slug
    return None


def split_name_and_realm(raw: str | None) -> tuple[str, str | None]:
    """Return (full name, ruleset slug or None) from an in-game name string."""
    if not raw:
        return "", None
    text = _SPACE.sub(" ", str(raw).strip())
    ruleset = None
    match = _REALM_SUFFIX.search(text)
    if match:
        ruleset = ruleset_from_realm(match.group(0)[1:])
        text = text[: match.start()].strip()
    elif "-" in text:
        head, tail = text.rsplit("-", 1)
        mapped = ruleset_from_realm(tail)
        if mapped and " " in head:
            ruleset = mapped
            text = head.strip()
    # WCL rejects a hyphen between first name and surname.
    if " " not in text and text.count("-") == 1:
        text = text.replace("-", " ")
    text = _SPACE.sub(" ", text).strip()
    return text, ruleset


def normalize_name(name: str | None) -> str:
    full, _ruleset = split_name_and_realm(name)
    return full


def name_key(name: str | None) -> str:
    return normalize_name(name).lower()


def has_surname(name: str | None) -> bool:
    return " " in normalize_name(name)


def region_slug(region: str | int | None, default: str = "US") -> str:
    if region is None or region == "":
        return default
    key = str(region).strip().upper()
    return REGION_SLUGS.get(key, key if key in REGION_SLUGS.values() else default)


def character_url(region: str, ruleset: str, name: str) -> str:
    region_path = region_slug(region).lower()
    ruleset = ruleset or "normal"
    return (
        "https://forever.warcraftlogs.com/character/"
        f"{region_path}/{ruleset}/{quote(normalize_name(name))}"
    )
