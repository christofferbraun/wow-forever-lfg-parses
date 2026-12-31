"""Watch SavedVariables, look up new names, and rewrite the Lua data file."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from .cache import ParseCache
from .config import cache_path
from .luawriter import write_data_file
from .names import RULESET_SLUGS, name_key
from .parses import build_record
from .zones import is_ranking_zone
from .queue import LookupQueue
from .ratelimit import DEFAULT_CAP_PER_HOUR, RateLimiter
from .savedvars import find_saved_variable_files, load_seen_players
from .wcl import WCLClient, WCLError

log = logging.getLogger("forever_lfg_parses")

BATCH_SIZE = 1
ESTIMATED_COST_PER_LOOKUP = 5.5
POLL_SECONDS = 5.0


class CompanionWorker:
    def __init__(self, config: dict, cache: ParseCache | None = None, client: WCLClient | None = None):
        self.config = config
        self.queue = LookupQueue()
        cap = float(config.get("points_cap_per_hour") or DEFAULT_CAP_PER_HOUR)
        self.limiter = RateLimiter(cap_per_hour=cap)
        self.cache = cache or ParseCache(cache_path())
        self.client = client
        self.paused = bool(config.get("paused"))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.status = {
            "queue": 0,
            "points_spent": 0,
            "limit": 1000,
            "cap": cap,
            "last_cost": 0,
            "done": 0,
            "state": "starting",
        }
        self._seen_stamp: dict[str, float] = {}

    def start(self) -> None:
        self._thread = threading.Thread(target=self.run, name="forever-lfg-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        self.status["state"] = "paused" if paused else "running"

    def reload_client(self) -> None:
        client_id = self.config.get("client_id") or ""
        secret = self.config.get("client_secret") or ""
        self.client = WCLClient(client_id, secret) if client_id and secret else None
        cap = float(self.config.get("points_cap_per_hour") or DEFAULT_CAP_PER_HOUR)
        self.limiter.cap_per_hour = cap
        self.status["cap"] = cap

    def data_file(self) -> Path:
        wow = Path(self.config.get("wow_path") or "")
        return wow / "Interface" / "AddOns" / "ForeverLFGParses_Data" / "Data.lua"

    def run(self) -> None:
        if self.client is None:
            self.reload_client()
        self.status["state"] = "running"
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:
                log.exception("worker tick failed")
                self.status["state"] = "error"
            self._stop.wait(POLL_SECONDS)

    def tick(self) -> None:
        self._scan_saved_variables()
        self.status["queue"] = len(self.queue)
        if self.paused:
            self.status["state"] = "paused"
            return
        if self.client is None:
            self.status["state"] = "needs credentials"
            return
        self._drain_queue()
        self._write_lua()
        self.status["state"] = "running"
        self.status["queue"] = len(self.queue)

    def _scan_saved_variables(self) -> None:
        wow = Path(self.config.get("wow_path") or "")
        for path in find_saved_variable_files(wow):
            try:
                players = load_seen_players(path)
            except OSError:
                log.exception("could not read %s", path)
                continue
            for player in players:
                if not is_ranking_zone(player.get("zoneID")):
                    continue
                stamp = float(player.get("lastSeen") or 0)
                previous = self._seen_stamp.get(player["key"])
                if previous is not None and stamp <= previous:
                    continue
                self._seen_stamp[player["key"]] = stamp
                if self._cached(player) is None:
                    self.queue.push(player)

    def _cached(self, player: dict) -> dict | None:
        role = player.get("role") or player.get("class") or "best"
        key = self.cache.make_key(
            player.get("region") or "US",
            player.get("ruleset") or "normal",
            player.get("nameKey") or player["key"],
            role,
            player.get("zoneID"),
        )
        return self.cache.get(key)

    def _drain_queue(self) -> None:
        if len(self.queue) == 0 or self.client is None:
            return
        try:
            rate = self.client.rate_limit()
            self.limiter.update(rate)
            self.status["points_spent"] = rate.get("pointsSpentThisHour") or 0
            self.status["limit"] = rate.get("limitPerHour") or 1000
            cost = float((rate.get("currentRequest") or {}).get("total") or 0)
            self.status["last_cost"] = cost
            log.info(
                "rateLimitData spent=%s limit=%s cap=%s request_cost=%s",
                self.status["points_spent"],
                self.status["limit"],
                self.limiter.cap_per_hour,
                cost,
            )
        except WCLError as exc:
            delay = self.limiter.fail(exc.retry_after)
            log.warning("rate limit check failed: %s; backoff %.1fs", exc, delay)
            return

        estimated = ESTIMATED_COST_PER_LOOKUP * BATCH_SIZE
        if not self.limiter.allow(estimated):
            wait = self.limiter.seconds_until_allowed(estimated)
            log.info("holding lookups; budget wait %.1fs", wait)
            return

        batch = self.queue.pop_batch(BATCH_SIZE)
        if not batch:
            return
        self._lookup_batch(batch)

    def _lookup_batch(self, batch: list[dict]) -> None:
        assert self.client is not None
        before = float(self.limiter.snapshot.points_spent) if self.limiter.snapshot else 0.0
        self.limiter.mark_request()
        try:
            records, rate = self.client.lookup_batch(batch)
            cost = self.limiter.measure_cost(before, rate)
            per_lookup = (cost / len(batch)) if batch else cost
            self.status["last_cost"] = cost
            self.status["points_spent"] = rate.get("pointsSpentThisHour") or self.status["points_spent"]
            log.info(
                "single-zone batch size=%s cost=%s per_lookup=%s spent=%s",
                len(batch),
                cost,
                round(per_lookup, 2),
                self.status["points_spent"],
            )
            by_key = {player["key"]: player for player in batch}
            for record in records:
                source = by_key.get(record.get("key")) or by_key.get(
                    f"{record.get('nameKey') or name_key(record.get('name'))}|{record.get('zoneID')}"
                )
                if record.get("_miss"):
                    self._retry_other_rulesets(source or record)
                    continue
                self._store(record, source)
            self.limiter.succeed()
        except WCLError as exc:
            delay = self.limiter.fail(exc.retry_after)
            log.warning("batch lookup failed: %s; backoff %.1fs", exc, delay)
            for player in batch:
                self.queue.push(player)
            time.sleep(min(delay, 30))

    def _retry_other_rulesets(self, player: dict) -> None:
        assert self.client is not None
        tried = {player.get("ruleset") or "normal"}
        for slug in RULESET_SLUGS:
            if slug in tried:
                continue
            if not self.limiter.allow(ESTIMATED_COST_PER_LOOKUP):
                retry = dict(player)
                retry["ruleset"] = slug
                self.queue.push(retry)
                return
            attempt = dict(player)
            attempt["ruleset"] = slug
            before = float(self.limiter.snapshot.points_spent) if self.limiter.snapshot else 0.0
            self.limiter.mark_request()
            try:
                records, rate = self.client.lookup_batch([attempt])
                cost = self.limiter.measure_cost(before, rate)
                log.info(
                    "ruleset retry %s zone=%s slug=%s cost=%s",
                    player.get("name"),
                    player.get("zoneID"),
                    slug,
                    cost,
                )
            except WCLError as exc:
                delay = self.limiter.fail(exc.retry_after)
                log.warning("ruleset retry failed for %s: %s", player.get("name"), exc)
                self.queue.push(player)
                time.sleep(min(delay, 30))
                return
            if records and not records[0].get("_miss"):
                self._store(records[0], attempt)
                return
        missing = build_record(player, "dps", "dps", {}, status="nodata")
        self._store(missing, player)

    def _store(self, record: dict, source: dict | None) -> None:
        role = None
        zone_id = record.get("zoneID")
        name_part = name_key(record.get("name"))
        if source:
            role = source.get("role") or source.get("class") or "best"
            zone_id = source.get("zoneID") or zone_id
            name_part = source.get("nameKey") or name_part
        cache_key = self.cache.make_key(
            record.get("region") or "US",
            record.get("ruleset") or "normal",
            name_part,
            role or "best",
            zone_id,
        )
        self.cache.put(cache_key, record)
        self.status["done"] = int(self.status.get("done") or 0) + 1
        log.info(
            "stored %s zone=%s best=%s median=%s status=%s",
            record.get("name"),
            zone_id,
            record.get("best"),
            record.get("median"),
            record.get("status"),
        )

    def _write_lua(self) -> None:
        path = self.data_file()
        if not path.parent.is_dir():
            log.warning("data addon folder missing: %s", path.parent)
            return
        write_data_file(path, self.cache.fresh_payloads())
