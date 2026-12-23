import math
import time
from collections.abc import Callable
from threading import Lock

from fastapi import HTTPException, status


class RateLimiter:
    """Allow a number of attempts per key within a sliding window of time.

    The counts live in this process's memory. They reset on a restart, and
    would have to move to the database if the API ever ran on several servers.
    """

    def __init__(
        self,
        limit: int,
        window_seconds: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.limit = limit
        self.window = window_seconds
        self.clock = clock
        self.attempts: dict[str, list[float]] = {}
        self.next_cleanup = 0.0
        self.lock = Lock()  # requests run in several threads at once

    def hit(self, key: str) -> None:
        """Count one attempt, or reply 429 if there have been too many.

        Counting before the work is done, in one locked step, means that many
        requests sent at the same moment cannot slip past the limit.
        """
        with self.lock:
            now = self.clock()
            self._forget_old_keys(now)
            recent = [t for t in self.attempts.get(key, []) if t > now - self.window]
            if len(recent) >= self.limit:
                raise too_many_attempts(recent[0] + self.window - now)
            self.attempts[key] = [*recent, now]

    def undo(self, key: str) -> None:
        """Take back the latest attempt, because it should not count."""
        with self.lock:
            if self.attempts.get(key):
                self.attempts[key].pop()

    def reset(self, key: str) -> None:
        with self.lock:
            self.attempts.pop(key, None)

    def clear(self) -> None:
        with self.lock:
            self.attempts.clear()

    def _forget_old_keys(self, now: float) -> None:
        """Once a minute, drop keys that no longer matter, to free memory."""
        if now < self.next_cleanup:
            return
        self.next_cleanup = now + 60
        self.attempts = {
            key: times
            for key, times in self.attempts.items()
            if times and times[-1] > now - self.window
        }


def too_many_attempts(wait_seconds: float) -> HTTPException:
    minutes = math.ceil(wait_seconds / 60)
    unit = "minute" if minutes == 1 else "minutes"
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        detail=f"Too many attempts. Try again in {minutes} {unit}.",
        headers={"Retry-After": str(math.ceil(wait_seconds))},
    )


# Wrong passwords, counted for each email.
login_limiter = RateLimiter(limit=10, window_seconds=15 * 60)

# New accounts, counted for the whole site under one key.
signup_limiter = RateLimiter(limit=30, window_seconds=60 * 60)
