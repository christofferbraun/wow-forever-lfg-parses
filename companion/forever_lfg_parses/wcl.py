"""Warcraft Logs Forever GraphQL client.

Forever data lives only on forever.warcraftlogs.com. The www host has no Forever zones.
"""

from __future__ import annotations

import logging
import time

import requests

from .names import has_surname, normalize_name, region_slug
from .parses import ZONES, build_record, choose_role, metric_for_listing, summarize_role

log = logging.getLogger("forever_lfg_parses")

TOKEN_URL = "https://forever.warcraftlogs.com/oauth/token"
API_URL = "https://forever.warcraftlogs.com/api/v2/client"

RATE_FIELDS = """
    limitPerHour
    pointsSpentThisHour
    pointsResetIn
    databaseLimitPerHour
    databasePointsSpentThisHour
    currentRequest
"""

RATE_QUERY = f"query {{ rateLimitData {{ {RATE_FIELDS} }} }}"


class WCLError(RuntimeError):
    def __init__(self, message: str, status: int | None = None, retry_after: float | None = None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


class WCLClient:
    def __init__(self, client_id: str, client_secret: str, session: requests.Session | None = None):
        self.client_id = client_id
        self.client_secret = client_secret
        self.session = session or requests.Session()
        self._token = None
        self._token_expires_at = 0.0

    def _ensure_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token
        response = self.session.post(
            TOKEN_URL,
            data={"grant_type": "client_credentials"},
            auth=(self.client_id, self.client_secret),
            timeout=30,
        )
        if response.status_code >= 400:
            raise WCLError(f"token request failed: HTTP {response.status_code}", response.status_code)
        payload = response.json()
        self._token = payload["access_token"]
        self._token_expires_at = time.time() + int(payload.get("expires_in") or 3600)
        return self._token

    def graphql(self, query: str) -> dict:
        token = self._ensure_token()
        try:
            response = self.session.post(
                API_URL,
                json={"query": query},
                headers={"Authorization": f"Bearer {token}"},
                timeout=45,
            )
        except requests.RequestException as exc:
            raise WCLError(str(exc)) from exc
        if response.status_code == 429:
            retry = response.headers.get("Retry-After")
            raise WCLError(
                "rate limited",
                429,
                float(retry) if retry and retry.replace(".", "", 1).isdigit() else None,
            )
        if response.status_code >= 400:
            raise WCLError(f"HTTP {response.status_code}: {response.text[:200]}", response.status_code)
        payload = response.json()
        data = payload.get("data")
        if payload.get("errors") and not data:
            raise WCLError(str(payload["errors"])[:400])
        if payload.get("errors"):
            log.info("GraphQL partial errors: %s", str(payload["errors"])[:300])
        return data or {}

    def rate_limit(self) -> dict:
        data = self.graphql(RATE_QUERY)
        return data.get("rateLimitData") or {}

    def lookup_batch(self, players: list[dict]) -> tuple[list[dict], dict]:
        """Look up several characters in one aliased request.

        Characters whose ruleset is unknown are queried on normal first. Misses
        are retried on the other Forever server slugs in later calls by the worker
        only when the first slug returns null. This method queries the slug already
        stored on each player.
        """
        usable = []
        for player in players:
            name = normalize_name(player.get("name"))
            if has_surname(name):
                row = dict(player)
                row["name"] = name
                usable.append(row)
        if not usable:
            return [], self.rate_limit()

        parts = [f"rateLimitData {{ {RATE_FIELDS} }}"]
        for index, player in enumerate(usable):
            metric = metric_for_listing(player.get("role"), player.get("spec"))
            metrics = ["dps", "hps"] if metric is None else [metric]
            aliases = []
            for metric_name in metrics:
                for zone_id in ZONES:
                    aliases.append(
                        f"{metric_name}_{zone_id}: zoneRankings(zoneID: {zone_id}, metric: {metric_name})"
                    )
            region = region_slug(player.get("region") or "US")
            ruleset = player.get("ruleset") or "normal"
            parts.append(
                "c{index}: characterData {{ character(name: \"{name}\", serverSlug: \"{slug}\", serverRegion: \"{region}\") {{ id name classID {aliases} }} }}".format(
                    index=index,
                    name=_escape(player["name"]),
                    slug=_escape(ruleset),
                    region=_escape(region),
                    aliases=" ".join(aliases),
                )
            )
        data = self.graphql("query { " + " ".join(parts) + " }")
        rate = data.get("rateLimitData") or {}
        records = []
        for index, player in enumerate(usable):
            block = data.get(f"c{index}") or {}
            character = block.get("character")
            if not character:
                missing = dict(player)
                missing["_miss"] = True
                records.append(missing)
                continue
            metric = metric_for_listing(player.get("role"), player.get("spec"))
            metrics = ["dps", "hps"] if metric is None else [metric]
            by_metric = {}
            for metric_name in metrics:
                zones = {}
                for zone_id in ZONES:
                    payload = character.get(f"{metric_name}_{zone_id}")
                    zones[zone_id] = payload if isinstance(payload, dict) else {}
                by_metric[metric_name] = summarize_role(zones)
            dps = by_metric.get("dps") or {"best": None, "median": None, "zones": {}}
            hps = by_metric.get("hps") or {"best": None, "median": None, "zones": {}}
            role, chosen, summary = choose_role(player.get("role"), dps, hps, player.get("spec"))
            status = "ok" if summary.get("best") is not None else "nodata"
            records.append(build_record(player, role, chosen, summary, status=status))
        return records, rate

    def lookup_character(self, player: dict) -> tuple[dict, dict]:
        records, rate = self.lookup_batch([player])
        if not records:
            return build_record(player, "dps", "dps", {}, status="nodata"), rate
        record = records[0]
        if record.get("_miss"):
            return build_record(player, "dps", "dps", {}, status="nodata"), rate
        return record, rate
