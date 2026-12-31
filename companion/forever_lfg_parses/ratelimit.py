"""Stay under the hourly point cap and leave a small headroom below the live limit."""

from __future__ import annotations

import time
from dataclasses import dataclass

DEFAULT_LIMIT_PER_HOUR = 1000
DEFAULT_CAP_PER_HOUR = 1000
HEADROOM_POINTS = 10


@dataclass
class RateLimitSnapshot:
    limit_per_hour: int
    points_spent: float
    reset_in: int
    fetched_at: float


class RateLimiter:
    def __init__(
        self,
        cap_per_hour: float = DEFAULT_CAP_PER_HOUR,
        headroom: float = HEADROOM_POINTS,
        min_spacing_s: float = 1.5,
    ):
        self.cap_per_hour = float(cap_per_hour)
        self.headroom = float(headroom)
        self.min_spacing_s = min_spacing_s
        self.snapshot: RateLimitSnapshot | None = None
        self._last_request_at = 0.0
        self.backoff_s = 0.0
        self.last_request_cost = 0.0

    def budget(self, limit_per_hour: int | None = None) -> float:
        limit = limit_per_hour
        if limit is None and self.snapshot is not None:
            limit = self.snapshot.limit_per_hour
        if limit is None:
            limit = DEFAULT_LIMIT_PER_HOUR
        return min(self.cap_per_hour, max(0.0, float(limit) - self.headroom))

    def update(self, data: dict, now: float | None = None) -> RateLimitSnapshot:
        now = time.time() if now is None else now
        limit = int(data.get("limitPerHour") or DEFAULT_LIMIT_PER_HOUR)
        spent = float(data.get("pointsSpentThisHour") or 0)
        reset_in = int(data.get("pointsResetIn") or 0)
        self.snapshot = RateLimitSnapshot(limit, spent, reset_in, now)
        current = data.get("currentRequest") or {}
        if isinstance(current, dict) and current.get("total") is not None:
            self.last_request_cost = float(current["total"])
        return self.snapshot

    def measure_cost(self, before_spent: float, after: dict) -> float:
        """Prefer the observed spend delta; fall back to currentRequest.total."""
        self.update(after)
        delta = float(after.get("pointsSpentThisHour") or 0) - float(before_spent)
        current = after.get("currentRequest") or {}
        reported = None
        if isinstance(current, dict) and current.get("total") is not None:
            reported = float(current["total"])
        if delta > 0:
            cost = delta
        elif reported is not None:
            cost = reported
        else:
            cost = 0.0
        self.last_request_cost = cost
        return cost

    def allow(self, estimated_cost: float, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        if self.backoff_s and now < self._last_request_at + self.backoff_s:
            return False
        if self.snapshot is None:
            return True
        return (self.snapshot.points_spent + estimated_cost) <= self.budget()

    def seconds_until_allowed(self, estimated_cost: float, now: float | None = None) -> float:
        now = time.time() if now is None else now
        wait = 0.0
        spacing_left = self.min_spacing_s - (now - self._last_request_at)
        if spacing_left > 0:
            wait = max(wait, spacing_left)
        if self.backoff_s:
            backoff_left = (self._last_request_at + self.backoff_s) - now
            if backoff_left > 0:
                wait = max(wait, backoff_left)
        if self.snapshot is not None:
            if self.snapshot.points_spent + estimated_cost > self.budget():
                wait = max(wait, float(self.snapshot.reset_in or 60))
        return wait

    def mark_request(self, now: float | None = None) -> None:
        self._last_request_at = time.time() if now is None else now

    def succeed(self) -> None:
        self.backoff_s = 0.0

    def fail(self, retry_after: float | None = None) -> float:
        if retry_after and retry_after > 0:
            self.backoff_s = float(retry_after)
        elif self.backoff_s <= 0:
            self.backoff_s = 2.0
        else:
            self.backoff_s = min(self.backoff_s * 2.0, 300.0)
        return self.backoff_s
