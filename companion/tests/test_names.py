from pathlib import Path

from forever_lfg_parses.names import (
    character_url,
    has_surname,
    normalize_name,
    region_slug,
    split_name_and_realm,
)
from forever_lfg_parses.savedvars import load_seen_players


def test_full_name_keeps_space_and_strips_realm_suffix():
    name, ruleset = split_name_and_realm("Goballistic Prfrslifeafk-Normal")
    assert name == "Goballistic Prfrslifeafk"
    assert ruleset == "normal"
    assert normalize_name("Goballistic-Prfrslifeafk") == "Goballistic Prfrslifeafk"
    assert has_surname("Goballistic") is False


def test_region_ids_from_live_spike():
    assert region_slug("US") == "US"
    assert region_slug(16) == "US"
    assert region_slug(17) == "EU"
    assert region_slug(3) == "EU"
    assert character_url("US", "normal", "Goballistic Prfrslifeafk").endswith(
        "/character/us/normal/Goballistic%20Prfrslifeafk"
    )


def test_saved_variables_keep_only_hyjal_and_barrow_listings():
    path = Path(__file__).parent / "fixtures" / "ForeverLFGParses.lua"
    rows = load_seen_players(path)
    assert [(row["name"], row["zoneID"]) for row in rows] == [
        ("Ayo Xd", 3003),
        ("Goballistic Prfrslifeafk", 3002),
    ]
    assert rows[1]["ruleset"] == "normal"
    assert rows[0]["region"] == "EU"
    assert rows[0]["role"] == "HEALER"


def test_unscanned_listings_are_ignored_until_auto_scan(tmp_path):
    path = tmp_path / "ForeverLFGParses.lua"
    path.write_text(
        """
ForeverLFGParsesDB = {
  ["autoScan"] = false,
  ["players"] = {
    ["ayo xd"] = {
      ["name"] = "Ayo Xd",
      ["listings"] = {
        [3003] = { ["role"] = "HEALER", ["lastSeen"] = 10 },
      },
    },
  },
}
""",
        encoding="utf-8",
    )
    assert load_seen_players(path) == []
    path.write_text(path.read_text(encoding="utf-8").replace('["autoScan"] = false', '["autoScan"] = true'), encoding="utf-8")
    rows = load_seen_players(path)
    assert [(row["name"], row["zoneID"]) for row in rows] == [("Ayo Xd", 3003)]
