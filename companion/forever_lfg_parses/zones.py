"""Map an LFG activity, category, or listing text onto one ranking zone.

Only Hyjal Summit and The Barrow Deeps are looked up.
Onyxia, dungeons, the Hyjal quest zone, and unknown listings return None.
"""

from __future__ import annotations

import re

ZONE_HYJAL = 3002
ZONE_BARROW = 3003

RANKING_ZONES = (ZONE_HYJAL, ZONE_BARROW)

# Forever Group Finder activity IDs from the English 1.60.1 client dump.
ACTIVITY_ZONES = {
    1987: ZONE_HYJAL,  # Hyjal Summit
    1988: ZONE_BARROW,  # The Barrow Deeps
}

# Onyxia and the Hyjal quest zone are not looked up.
NON_RAID_ACTIVITY_IDS = {1991, 838, 1612}

# Group Bulletin Board keys that mean a tracked raid. Classic HYJAL is Hyjal Past.
BOARD_KEYS = {
    "HS": ZONE_HYJAL,
    "BD": ZONE_BARROW,
}

_TOKEN = re.compile(r"[a-z0-9]+")


def zone_from_activity_id(activity_id) -> int | None:
    try:
        activity_id = int(activity_id)
    except (TypeError, ValueError):
        return None
    if activity_id in NON_RAID_ACTIVITY_IDS:
        return None
    return ACTIVITY_ZONES.get(activity_id)


def zone_from_text(text: str | None) -> int | None:
    if not text:
        return None
    lowered = str(text).lower().replace("'", "").replace("'", "")
    tokens = set(_TOKEN.findall(lowered))
    if "onyxia" in lowered or "ony" in tokens:
        return None
    hyjal_text = lowered
    if "mount hyjal" in lowered and "summit" not in lowered:
        hyjal_text = lowered.replace("mount hyjal", " ")
    hyjal_tokens = set(_TOKEN.findall(hyjal_text))
    hits = set()
    if "barrow" in lowered or "bd" in tokens:
        hits.add(ZONE_BARROW)
    if "hyjal summit" in hyjal_text or "hs" in hyjal_tokens or "hyjal" in hyjal_tokens:
        hits.add(ZONE_HYJAL)
    if len(hits) == 1:
        return hits.pop()
    return None


def zone_from_listing(activity_ids=None, texts=None, board_key: str | None = None) -> int | None:
    """Return one ranking zone, or None when the listing is not Hyjal or Barrow Deeps."""
    ids = []
    if isinstance(activity_ids, (list, tuple)):
        ids = list(activity_ids)
    elif activity_ids not in (None, ""):
        ids = [activity_ids]

    mapped = set()
    saw_activity = False
    for activity_id in ids:
        try:
            numeric = int(activity_id)
        except (TypeError, ValueError):
            continue
        saw_activity = True
        zone = zone_from_activity_id(numeric)
        if zone is None:
            return None
        mapped.add(zone)
    if len(mapped) == 1:
        return mapped.pop()
    if saw_activity:
        return None

    if board_key:
        key = str(board_key).strip().upper()
        if key in BOARD_KEYS:
            return BOARD_KEYS[key]
        if key in {"HYJAL", "ONY", "ONYXIA"}:
            return None

    chunks = [str(part) for part in (texts or []) if part]
    if board_key:
        chunks.append(str(board_key))
    return zone_from_text(" ".join(chunks))


def is_ranking_zone(zone_id) -> bool:
    try:
        return int(zone_id) in RANKING_ZONES
    except (TypeError, ValueError):
        return False
