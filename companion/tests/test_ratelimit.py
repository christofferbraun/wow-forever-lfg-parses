from forever_lfg_parses.ratelimit import RateLimiter


def test_default_cap_is_half_of_live_free_limit():
    limiter = RateLimiter(cap_per_hour=500)
    limiter.update({"limitPerHour": 1000, "pointsSpentThisHour": 490, "pointsResetIn": 120}, now=1000)
    assert limiter.budget() == 500
    assert limiter.allow(8, now=1000) is True
    assert limiter.allow(16, now=1000) is False


def test_cap_is_configurable_and_never_exceeds_half_the_live_limit():
    limiter = RateLimiter(cap_per_hour=800)
    limiter.update({"limitPerHour": 1000, "pointsSpentThisHour": 0, "pointsResetIn": 10}, now=1)
    assert limiter.budget() == 500

    limiter.cap_per_hour = 200
    assert limiter.budget() == 200
    limiter.update({"limitPerHour": 1000, "pointsSpentThisHour": 200, "pointsResetIn": 30}, now=1)
    assert limiter.allow(1, now=1) is False
    assert limiter.seconds_until_allowed(1, now=1) >= 30


def test_measure_cost_uses_spend_delta():
    limiter = RateLimiter()
    limiter.update({"limitPerHour": 1000, "pointsSpentThisHour": 40, "pointsResetIn": 100}, now=1)
    cost = limiter.measure_cost(40, {"limitPerHour": 1000, "pointsSpentThisHour": 56, "pointsResetIn": 90, "currentRequest": {"total": 16}})
    assert cost == 16
    assert limiter.last_request_cost == 16


def test_backoff_doubles_and_blocks_until_elapsed():
    limiter = RateLimiter(min_spacing_s=0)
    assert limiter.fail() == 2
    assert limiter.fail() == 4
    limiter.mark_request(now=10)
    assert limiter.allow(1, now=12) is False
    assert limiter.allow(1, now=15) is True
    limiter.succeed()
    assert limiter.backoff_s == 0
