"""Priority queue of character lookups.

DPS first, then healers, then tanks, then unknown roles. Within a role,
recently seen listings come first. A listing already queued is refreshed in place.
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field

from .parses import role_rank


@dataclass(order=True)
class _Item:
    role_rank: int
    sort_seen: float
    seq: int
    key: str = field(compare=False)
    payload: dict = field(compare=False)


class LookupQueue:
    def __init__(self):
        self._heap: list[_Item] = []
        self._pending: dict[str, _Item] = {}
        self._seq = 0

    def __len__(self) -> int:
        return len(self._pending)

    def push(self, player: dict) -> None:
        key = player["key"]
        raw_seen = player.get("lastSeen")
        last_seen = time.time() if raw_seen is None else float(raw_seen)
        self._seq += 1
        item = _Item(
            role_rank=role_rank(player.get("role"), player.get("class"), player.get("spec")),
            sort_seen=-last_seen,
            seq=self._seq,
            key=key,
            payload=dict(player),
        )
        self._pending[key] = item
        heapq.heappush(self._heap, item)

    def push_many(self, players: list[dict]) -> int:
        added = 0
        for player in players:
            before = player["key"] in self._pending
            self.push(player)
            if not before:
                added += 1
        return added

    def pop(self) -> dict | None:
        while self._heap:
            item = heapq.heappop(self._heap)
            current = self._pending.get(item.key)
            if current is item:
                del self._pending[item.key]
                return item.payload
        return None

    def pop_batch(self, size: int) -> list[dict]:
        batch = []
        while len(batch) < size:
            item = self.pop()
            if item is None:
                break
            batch.append(item)
        return batch

    def keys(self) -> set[str]:
        return set(self._pending)
