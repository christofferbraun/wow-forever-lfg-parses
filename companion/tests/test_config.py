import json

from forever_lfg_parses import config


def test_previous_default_cap_is_raised_to_1000(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    path = config.config_path()
    path.write_text(json.dumps({"points_cap_per_hour": 500, "client_id": "id"}), encoding="utf-8")
    loaded = config.load_config()
    assert loaded["points_cap_per_hour"] == 1000
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["points_cap_per_hour"] == 1000


def test_custom_cap_is_kept(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    path = config.config_path()
    path.write_text(json.dumps({"points_cap_per_hour": 200}), encoding="utf-8")
    loaded = config.load_config()
    assert loaded["points_cap_per_hour"] == 200
