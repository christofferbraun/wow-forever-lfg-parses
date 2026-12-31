"""SQLite cache of parse lookups with a 7-day TTL."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

TTL_SECONDS = 7 * 24 * 60 * 60


class ParseCache:
    def __init__(self, path: Path, ttl_seconds: int = TTL_SECONDS):
        self.path = Path(path)
        self.ttl_seconds = ttl_seconds
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS parses (
                cache_key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                stored_at REAL NOT NULL
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    @staticmethod
    def make_key(region: str, ruleset: str, name_key: str, role: str | None, zone_id: int | None = None) -> str:
        zone = int(zone_id) if zone_id is not None else 0
        return f"{region}|{ruleset}|{name_key}|{zone}|{role or 'best'}"

    def get(self, cache_key: str, now: float | None = None) -> dict | None:
        now = time.time() if now is None else now
        row = self._conn.execute(
            "SELECT payload, stored_at FROM parses WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if not row:
            return None
        payload, stored_at = row
        if now - float(stored_at) > self.ttl_seconds:
            self._conn.execute("DELETE FROM parses WHERE cache_key = ?", (cache_key,))
            self._conn.commit()
            return None
        return json.loads(payload)

    def put(self, cache_key: str, payload: dict, now: float | None = None) -> None:
        now = time.time() if now is None else now
        self._conn.execute(
            """
            INSERT INTO parses(cache_key, payload, stored_at)
            VALUES(?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET payload = excluded.payload, stored_at = excluded.stored_at
            """,
            (cache_key, json.dumps(payload), now),
        )
        self._conn.commit()

    def fresh_payloads(self, now: float | None = None) -> list[dict]:
        now = time.time() if now is None else now
        cutoff = now - self.ttl_seconds
        rows = self._conn.execute(
            "SELECT payload FROM parses WHERE stored_at >= ?",
            (cutoff,),
        ).fetchall()
        return [json.loads(row[0]) for row in rows]

    def purge_expired(self, now: float | None = None) -> int:
        now = time.time() if now is None else now
        cutoff = now - self.ttl_seconds
        cur = self._conn.execute("DELETE FROM parses WHERE stored_at < ?", (cutoff,))
        self._conn.commit()
        return cur.rowcount
