import pytest
from fastapi import HTTPException

from app.rate_limit import RateLimiter


class Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def limiter(clock):
    return RateLimiter(limit=3, window_seconds=600, clock=clock)


def is_blocked(limiter, key="a") -> bool:
    try:
        limiter.hit(key)
    except HTTPException as error:
        assert error.status_code == 429
        return True
    return False


def test_blocks_only_after_the_limit(limiter):
    assert [is_blocked(limiter) for _ in range(5)] == [False] * 3 + [True] * 2


def test_each_key_is_counted_separately(limiter):
    for _ in range(3):
        limiter.hit("a")

    assert is_blocked(limiter, "a")
    assert not is_blocked(limiter, "b")


def test_attempts_stop_counting_after_the_window(limiter, clock):
    for _ in range(3):
        limiter.hit("a")

    clock.now += 599
    assert is_blocked(limiter)
    clock.now += 1
    assert not is_blocked(limiter)


@pytest.mark.parametrize(
    ("seconds_passed", "message", "retry_after"),
    [(0, "10 minutes", "600"), (530, "2 minutes", "70"), (590, "1 minute.", "10")],
)
def test_says_how_long_to_wait(limiter, clock, seconds_passed, message, retry_after):
    for _ in range(3):
        limiter.hit("a")
    clock.now += seconds_passed

    with pytest.raises(HTTPException) as error:
        limiter.hit("a")

    assert message in error.value.detail
    assert error.value.headers == {"Retry-After": retry_after}


def test_undo_and_reset(limiter):
    for _ in range(3):
        limiter.hit("a")

    limiter.undo("a")
    assert not is_blocked(limiter)
    assert is_blocked(limiter)
    limiter.reset("a")
    assert not is_blocked(limiter)


def test_old_keys_are_forgotten(limiter, clock):
    for i in range(100):
        limiter.hit(f"user{i}")
    clock.now += 600
    limiter.hit("new")

    assert list(limiter.attempts) == ["new"]
