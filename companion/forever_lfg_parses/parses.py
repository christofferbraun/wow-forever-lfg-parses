"""Turn Warcraft Logs zoneRankings JSON into the addon record."""

from __future__ import annotations

import time

from .names import character_url, name_key, normalize_name, region_slug

HEALER_SPECS = {
    "holy",
    "discipline",
    "restoration",
    "resto",
}

ZONES = {
    3002: "Hyjal Summit",
    3003: "The Barrow Deeps",
}

PURE_DPS_CLASSES = {"HUNTER", "MAGE", "ROGUE", "WARLOCK"}

ROLE_RANK = {
    "DPS": 0,
    "HEALER": 1,
    "TANK": 2,
    "UNKNOWN": 3,
}


def normalize_class(class_name: str | None) -> str:
    return (class_name or "").strip().upper().replace(" ", "")


def resolve_role(listing_role: str | None, class_name: str | None = None, spec: str | None = None) -> str:
    """Listing role wins. Pure DPS classes count as DPS. Anything else stays unknown."""
    role = (listing_role or "").strip().upper()
    if role in {"DAMAGER", "DPS"}:
        return "DPS"
    if role in {"HEALER", "HEAL"}:
        return "HEALER"
    if role == "TANK":
        return "TANK"
    if normalize_class(class_name) in PURE_DPS_CLASSES:
        return "DPS"
    return "UNKNOWN"


def role_rank(listing_role: str | None, class_name: str | None = None, spec: str | None = None) -> int:
    return ROLE_RANK[resolve_role(listing_role, class_name, spec)]


def metric_for_role(role: str) -> str:
    return "hps" if role == "HEALER" else "dps"


def _avg(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 1)


def summarize_zone(zone_id: int, payload: dict | None) -> dict:
    """Best and median for the one raid the player is listed for."""
    zone = {}
    if isinstance(payload, dict):
        best = payload.get("bestPerformanceAverage")
        median = payload.get("medianPerformanceAverage")
        if isinstance(best, (int, float)):
            zone["best"] = float(best)
        if isinstance(median, (int, float)):
            zone["median"] = float(median)
    zones = {int(zone_id): zone} if zone else {}
    return {
        "best": zone.get("best"),
        "median": zone.get("median"),
        "zones": zones,
    }


def summarize_role(zone_payloads: dict[int, dict]) -> dict:
    """Kept for fixtures that still carry more than one zone payload."""
    if len(zone_payloads) == 1:
        zone_id, payload = next(iter(zone_payloads.items()))
        return summarize_zone(int(zone_id), payload if isinstance(payload, dict) else None)
    bests = []
    medians = []
    zones = {}
    for zone_id, payload in zone_payloads.items():
        summary = summarize_zone(int(zone_id), payload if isinstance(payload, dict) else None)
        zone = (summary.get("zones") or {}).get(int(zone_id))
        if not zone:
            continue
        zones[int(zone_id)] = zone
        if "best" in zone:
            bests.append(zone["best"])
        if "median" in zone:
            medians.append(zone["median"])
    return {
        "best": _avg(bests),
        "median": _avg(medians),
        "zones": zones,
    }


def metric_for_listing(listing_role: str | None, spec: str | None = None, class_name: str | None = None) -> str:
    """Healers use hps. DPS, tanks, and unknown roles use dps."""
    return metric_for_role(resolve_role(listing_role, class_name, spec))


def choose_role(listing_role: str | None, summary: dict, class_name: str | None = None, spec: str | None = None) -> tuple[str, str, dict]:
    role = resolve_role(listing_role, class_name, spec)
    metric = metric_for_role(role)
    label = {"DPS": "dps", "HEALER": "healer", "TANK": "tank"}.get(role, "dps")
    return label, metric, summary


def build_record(player: dict, role: str, metric: str, summary: dict, status: str = "ok") -> dict:
    name = normalize_name(player.get("name"))
    region = region_slug(player.get("region") or "US")
    ruleset = player.get("ruleset") or "normal"
    zone_id = player.get("zoneID")
    return {
        "key": name_key(name),
        "name": name,
        "region": region,
        "ruleset": ruleset,
        "zoneID": int(zone_id) if zone_id is not None else None,
        "role": role,
        "metric": metric,
        "best": summary.get("best"),
        "median": summary.get("median"),
        "zones": summary.get("zones") or {},
        "url": character_url(region, ruleset, name),
        "status": status if summary.get("best") is not None or status != "ok" else "nodata",
        "updatedAt": int(time.time()),
    }
