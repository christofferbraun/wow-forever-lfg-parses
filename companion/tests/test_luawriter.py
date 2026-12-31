import json
from pathlib import Path

from forever_lfg_parses.luawriter import render_lua, write_data_file
from forever_lfg_parses.parses import summarize_role


SAMPLE = {
    int(zone_id): payload
    for zone_id, payload in json.loads(
        (Path(__file__).parent / "fixtures" / "sample_rankings.json").read_text(encoding="utf-8")
    )["zones"].items()
}


def test_sample_zone_averages():
    summary = summarize_role(SAMPLE)
    assert summary["zones"][3002]["best"] == 80.2
    assert summary["zones"][3002]["median"] == 73.3
    assert summary["zones"][3003] == {"best": 54.5, "median": 54.5}
    assert summary["zones"][3001]["best"] == 56.7
    assert summary["zones"][3001]["median"] == 51.1
    assert summary["best"] == 63.8
    assert summary["median"] == 59.6


def test_lua_writer_escapes_and_writes_atomically(tmp_path):
    path = tmp_path / "Data.lua"
    player = {
        "name": 'Goballistic "Prfrslifeafk"',
        "region": "US",
        "ruleset": "normal",
        "role": "dps",
        "metric": "dps",
        "best": 63.8,
        "median": 59.6,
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
    assert "best = 80.2" in text
    assert not list(tmp_path.glob("*.tmp"))
    rendered = render_lua([player], generated_at=99)
    assert rendered == text
