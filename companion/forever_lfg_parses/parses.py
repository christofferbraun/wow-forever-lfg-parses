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
    3001: "Onyxia's Lair",
    3002: "Hyjal Summit",
    3003: "The Barrow Deeps",
}


def _avg(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 1)


def summarize_role(zone_payloads: dict[int, dict]) -> dict:
    bests = []
    medians = []
    zones = {}
    for zone_id, payload in zone_payloads.items():
        if not isinstance(payload, dict):
            continue
        best = payload.get("bestPerformanceAverage")
        median = payload.get("medianPerformanceAverage")
        zone = {}
        if isinstance(best, (int, float)):
            zone["best"] = float(best)
            bests.append(float(best))
        if isinstance(median, (int, float)):
            zone["median"] = float(median)
            medians.append(float(median))
        if zone:
            zones[int(zone_id)] = zone
    return {
        "best": _avg(bests),
        "median": _avg(medians),
        "zones": zones,
    }


def metric_for_listing(listing_role: str | None, spec: str | None) -> str | None:
    """Return hps, dps, or None when the listing does not say."""
    role = (listing_role or "").strip().upper()
    if role in {"HEALER", "HEAL"}:
        return "hps"
    if role in {"TANK", "DAMAGER", "DPS"}:
        return "dps"
    spec_key = (spec or "").strip().lower()
    if spec_key in HEALER_SPECS:
        return "hps"
    if spec_key:
        return "dps"
    return None


def choose_role(listing_role: str | None, dps: dict, hps: dict, spec: str | None = None) -> tuple[str, str, dict]:
    metric = metric_for_listing(listing_role, spec)
    if metric == "hps":
        return "healer", "hps", hps
    if metric == "dps":
        role = "tank" if (listing_role or "").strip().upper() == "TANK" else "dps"
        return role, "dps", dps
    dps_best = dps.get("best")
    hps_best = hps.get("best")
    if hps_best is not None and (dps_best is None or hps_best > dps_best):
        return "healer", "hps", hps
    return "dps", "dps", dps


def build_record(player: dict, role: str, metric: str, summary: dict, status: str = "ok") -> dict:
    name = normalize_name(player.get("name"))
    region = region_slug(player.get("region") or "US")
    ruleset = player.get("ruleset") or "normal"
    return {
        "key": name_key(name),
        "name": name,
        "region": region,
        "ruleset": ruleset,
        "role": role,
        "metric": metric,
        "best": summary.get("best"),
        "median": summary.get("median"),
        "zones": summary.get("zones") or {},
        "url": character_url(region, ruleset, name),
        "status": status if summary.get("best") is not None or status != "ok" else "nodata",
        "updatedAt": int(time.time()),
    }
