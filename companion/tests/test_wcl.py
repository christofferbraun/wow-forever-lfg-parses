from forever_lfg_parses.wcl import API_URL, TOKEN_URL, WCLClient


def test_forever_host_only():
    assert TOKEN_URL == "https://forever.warcraftlogs.com/oauth/token"
    assert API_URL == "https://forever.warcraftlogs.com/api/v2/client"


def test_batch_query_uses_one_zone_and_matching_metric():
    client = WCLClient("id", "secret")
    captured = {}

    def fake_graphql(query):
        captured["query"] = query
        return {
            "rateLimitData": {
                "limitPerHour": 1000,
                "pointsSpentThisHour": 8,
                "pointsResetIn": 100,
                "currentRequest": {"total": 8},
            },
            "c0": {"character": None},
            "c1": {"character": None},
        }

    client.graphql = fake_graphql
    records, rate = client.lookup_batch(
        [
            {
                "key": "goballistic prfrslifeafk|3002",
                "name": "Goballistic Prfrslifeafk",
                "region": "US",
                "ruleset": "normal",
                "role": "DAMAGER",
                "zoneID": 3002,
            },
            {
                "key": "ayo xd|3003",
                "name": "Ayo Xd",
                "region": "EU",
                "ruleset": "pvp",
                "role": "HEALER",
                "zoneID": 3003,
            },
            {
                "key": "ony player|3001",
                "name": "Ony Player",
                "region": "US",
                "ruleset": "normal",
                "role": "DAMAGER",
                "zoneID": 3001,
            },
        ]
    )
    query = captured["query"]
    assert 'name: "Goballistic Prfrslifeafk"' in query
    assert "zoneID: 3002, metric: dps" in query
    assert 'name: "Ayo Xd"' in query
    assert "zoneID: 3003, metric: hps" in query
    assert "zoneID: 3001" not in query
    assert "Ony Player" not in query
    assert query.count("zoneRankings") == 2
    assert rate["limitPerHour"] == 1000
    assert all(row.get("_miss") for row in records)
