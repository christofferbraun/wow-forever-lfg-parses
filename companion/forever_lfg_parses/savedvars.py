"""Read the addon's SavedVariables file.

WoW writes Lua assignments. This reader understands the subset the addon emits:
tables, strings, numbers, booleans, and nil.
"""

from __future__ import annotations

import re
from pathlib import Path

from .names import has_surname, name_key, region_slug, ruleset_from_realm, split_name_and_realm
from .zones import is_ranking_zone, zone_from_listing

_TOKEN = re.compile(
    r"""
    \s*(?:
        (?P<lbrace>\{) |
        (?P<rbrace>\}) |
        (?P<lbrack>\[) |
        (?P<rbrack>\]) |
        (?P<eq>=) |
        (?P<comma>,) |
        (?P<string>"(?:\\.|[^"\\])*") |
        (?P<number>-?\d+(?:\.\d+)?) |
        (?P<name>[A-Za-z_][A-Za-z0-9_]*)
    )
    """,
    re.VERBOSE,
)


class _Parser:
    def __init__(self, text: str):
        self.tokens = []
        pos = 0
        while pos < len(text):
            match = _TOKEN.match(text, pos)
            if not match:
                if text[pos].isspace():
                    pos += 1
                    continue
                # Skip comments and unknown punctuation rather than failing the watch loop.
                if text.startswith("--", pos):
                    nl = text.find("\n", pos)
                    pos = len(text) if nl < 0 else nl + 1
                    continue
                pos += 1
                continue
            pos = match.end()
            kind = match.lastgroup
            value = match.group(kind)
            self.tokens.append((kind, value))
        self.i = 0

    def peek(self):
        if self.i >= len(self.tokens):
            return None
        return self.tokens[self.i]

    def take(self, kind=None):
        tok = self.peek()
        if tok is None:
            return None
        if kind and tok[0] != kind:
            return None
        self.i += 1
        return tok

    def parse_value(self):
        tok = self.peek()
        if tok is None:
            return None
        if tok[0] == "lbrace":
            return self.parse_table()
        if tok[0] == "string":
            self.i += 1
            return _unquote(tok[1])
        if tok[0] == "number":
            self.i += 1
            raw = tok[1]
            return float(raw) if "." in raw else int(raw)
        if tok[0] == "name":
            self.i += 1
            if tok[1] == "true":
                return True
            if tok[1] == "false":
                return False
            if tok[1] == "nil":
                return None
            return tok[1]
        return None

    def parse_table(self):
        self.take("lbrace")
        array = []
        mapping = {}
        index = 1
        while self.peek() and self.peek()[0] != "rbrace":
            if self.peek()[0] == "comma":
                self.take("comma")
                continue
            if self.peek()[0] == "lbrack":
                self.take("lbrack")
                key = self.parse_value()
                self.take("rbrack")
                self.take("eq")
                mapping[key] = self.parse_value()
            elif self.peek()[0] == "name" and self._next_is_eq():
                key = self.take("name")[1]
                self.take("eq")
                mapping[key] = self.parse_value()
            else:
                array.append(self.parse_value())
                index += 1
            if self.peek() and self.peek()[0] == "comma":
                self.take("comma")
        self.take("rbrace")
        if mapping and not array:
            return mapping
        if array and not mapping:
            return array
        for i, value in enumerate(array, start=1):
            mapping[i] = value
        return mapping

    def _next_is_eq(self):
        return self.i + 1 < len(self.tokens) and self.tokens[self.i + 1][0] == "eq"


def _unquote(raw: str) -> str:
    body = raw[1:-1]
    return (
        body.replace(r"\\", "\\")
        .replace(r"\"", '"')
        .replace(r"\n", "\n")
    )


def parse_saved_variables(text: str) -> dict:
    parser = _Parser(text)
    found = {}
    while parser.peek():
        tok = parser.peek()
        if tok[0] == "name":
            name = parser.take("name")[1]
            if parser.take("eq"):
                found[name] = parser.parse_value()
            continue
        parser.i += 1
    return found


def load_seen_players(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="replace")
    parsed = parse_saved_variables(text)
    db = parsed.get("ForeverLFGParsesDB") or {}
    players = db.get("players") or {}
    region = region_slug(db.get("region") or "US")
    ruleset = db.get("ruleset") or ruleset_from_realm(db.get("realm")) or "normal"
    auto_scan = bool(db.get("autoScan"))
    rows = []
    if isinstance(players, dict):
        iterable = players.values()
    elif isinstance(players, list):
        iterable = players
    else:
        iterable = []
    for item in iterable:
        if not isinstance(item, dict):
            continue
        name, embedded_ruleset = split_name_and_realm(item.get("name"))
        if not name or not has_surname(name):
            continue
        item_ruleset = item.get("ruleset") or embedded_ruleset or ruleset_from_realm(item.get("realm")) or ruleset
        listings = item.get("listings")
        listing_rows = []
        if isinstance(listings, dict):
            listing_rows = list(listings.items())
        elif item.get("zoneID") is not None:
            listing_rows = [(item.get("zoneID"), item)]
        for zone_id, listing in listing_rows:
            if not isinstance(listing, dict):
                listing = item
            zone = zone_id if is_ranking_zone(zone_id) else zone_from_listing(
                listing.get("activityIDs") or item.get("activityIDs"),
                [listing.get("activity"), item.get("activity"), listing.get("comment")],
                listing.get("boardKey") or item.get("boardKey"),
            )
            if not is_ranking_zone(zone):
                continue
            zone = int(zone)
            requested = bool(listing.get("scan") or item.get("scan") or auto_scan)
            if not requested:
                continue
            rows.append(
                {
                    "key": f"{name_key(name)}|{zone}",
                    "nameKey": name_key(name),
                    "name": name,
                    "region": region_slug(item.get("region") or region),
                    "ruleset": item_ruleset,
                    "zoneID": zone,
                    "class": listing.get("class") or item.get("class"),
                    "spec": listing.get("spec") or item.get("spec"),
                    "role": listing.get("role") or item.get("role"),
                    "lastSeen": float(listing.get("lastSeen") or item.get("lastSeen") or 0),
                }
            )
    rows.sort(key=lambda row: row["lastSeen"], reverse=True)
    return rows


def find_saved_variable_files(wow_root: Path) -> list[Path]:
    wtf = wow_root / "WTF" / "Account"
    if not wtf.is_dir():
        return []
    return sorted(wtf.glob("*/SavedVariables/ForeverLFGParses.lua"))
