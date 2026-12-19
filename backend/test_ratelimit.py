# test_ratelimit.py
from ratelimit import RateLimiter


def test_blocks_after_limit_and_recovers():
    r = RateLimiter(limit=2, window=60)
    assert r.allow("a", now=0) and r.allow("a", now=1)
    assert not r.allow("a", now=2)
    assert r.allow("a", now=61)


def test_keys_are_separate():
    r = RateLimiter(limit=1)
    assert r.allow("a", now=0) and r.allow("b", now=0)