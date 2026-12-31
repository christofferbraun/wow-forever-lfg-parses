import json
from pathlib import Path

from forever_lfg_parses.luawriter import render_lua, write_data_file
from forever_lfg_parses.parses import summarize_zone


SAMPLE = json.loads(
    (Path(__file__).parent / "fixtures" / "sample_rankings.json").read_text(encoding="utf-8")
)["zones"]


def test_sample_zone_averages_are_per_raid():
    hyjal = summarize_zone(3002, SAMPLE["3002"])
    barrow = summarize_zone(3003, SAMPLE["3003"])
    assert hyjal["best"] == 80.2
    assert hyjal["median"] == 73.3
    assert barrow["best"] == 54.5
    assert barrow["median"] == 54.5
    assert 3001 not in hyjal["zones"]


def test_lua_writer_escapes_and_writes_atomically(tmp_path):
    path = tmp_path / "Data.lua"
    player = {
        "name": 'Goballistic "Prfrslifeafk"',
        "region": "US",
        "ruleset": "normal",
        "role": "dps",
        "metric": "dps",
        "zoneID": 3002,
        "best": 80.2,
        "median": 73.3,
        "url": "https://forever.warcraftlogs.com/character/us/normal/Goballistic%20Prfrslifeafk",
        "status": "ok",
        "updatedAt": 10,
        "zones": {3002: {"best": 80.2, "median": 73.3}},
    }
    write_data_file(path, [player], generated_at=99)
    text = path.read_text(encoding="utf-8")
    assert "ForeverLFGParsesData" in text
    assert "generatedAt = 99" in text
    assert 'name = "Goballistic \\"Prfrslifeafk\\""' in text
    assert "[3002]" in text
    assert "[3003]" not in text
    assert "best = 80.2" in text
    assert "median = 73.3" in text
    assert not list(tmp_path.glob("*.tmp"))
    rendered = render_lua([player], generated_at=99)
    assert rendered == text
