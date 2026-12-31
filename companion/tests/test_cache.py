import time

from forever_lfg_parses.cache import ParseCache


def test_cache_round_trip_and_ttl(tmp_path):
    cache = ParseCache(tmp_path / "cache.sqlite", ttl_seconds=60)
    key = cache.make_key("US", "normal", "goballistic prfrslifeafk", "DAMAGER", 3002)
    other = cache.make_key("US", "normal", "goballistic prfrslifeafk", "DAMAGER", 3003)
    cache.put(key, {"name": "Goballistic Prfrslifeafk", "best": 80.2, "zoneID": 3002}, now=1000)
    assert cache.get(key, now=1030)["best"] == 80.2
    assert cache.get(other, now=1030) is None
    assert cache.get(key, now=1061) is None
    cache.close()


def test_fresh_payloads_skip_expired_rows(tmp_path):
    cache = ParseCache(tmp_path / "cache.sqlite", ttl_seconds=10)
    cache.put("a", {"name": "A Player"}, now=100)
    cache.put("b", {"name": "B Player"}, now=50)
    fresh = cache.fresh_payloads(now=105)
    assert [row["name"] for row in fresh] == ["A Player"]
    assert cache.purge_expired(now=105) == 1
    cache.close()


def test_default_ttl_is_seven_days(tmp_path):
    cache = ParseCache(tmp_path / "cache.sqlite")
    assert cache.ttl_seconds == 7 * 24 * 60 * 60
    cache.close()
