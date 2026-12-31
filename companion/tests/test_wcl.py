from forever_lfg_parses.wcl import API_URL, TOKEN_URL, WCLClient


def test_forever_host_only():
    assert TOKEN_URL == "https://forever.warcraftlogs.com/oauth/token"
    assert API_URL == "https://forever.warcraftlogs.com/api/v2/client"


def test_batch_query_uses_live_lookup_shape():
    client = WCLClient("id", "secret")
    captured = {}

    def fake_graphql(query):
        captured["query"] = query
        return {
            "rateLimitData": {
                "limitPerHour": 1000,
                "pointsSpentThisHour": 16,
                "pointsResetIn": 100,
                "currentRequest": {"total": 16},
            },
            "c0": {"character": None},
            "c1": {"character": None},
        }

    client.graphql = fake_graphql
    records, rate = client.lookup_batch(
        [
            {
                "key": "goballistic prfrslifeafk",
                "name": "Goballistic Prfrslifeafk",
                "region": "US",
                "ruleset": "normal",
                "role": "DAMAGER",
            },
            {
                "key": "ayo xd",
                "name": "Ayo Xd",
                "region": "EU",
                "ruleset": "pvp",
                "role": "HEALER",
            },
        ]
    )
    query = captured["query"]
    assert 'name: "Goballistic Prfrslifeafk"' in query
    assert 'serverSlug: "normal"' in query
    assert 'serverRegion: "US"' in query
    assert 'name: "Ayo Xd"' in query
    assert 'serverSlug: "pvp"' in query
    assert 'serverRegion: "EU"' in query
    assert "zoneID: 3002" in query
    assert "zoneID: 3003" in query
    assert "zoneID: 3001" in query
    assert "metric: dps" in query
    assert "metric: hps" in query
    assert "zoneID: 3004" not in query
    assert "zoneID: 3005" not in query
    assert "zoneID: 3006" not in query
    assert rate["limitPerHour"] == 1000
    assert all(row.get("_miss") for row in records)
