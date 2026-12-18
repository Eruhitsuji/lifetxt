"""Bounded process-local admission limits for browser login attempts."""
from collections import Counter, deque
import threading
import time

from .remote_access import RemoteAccessError


class BrowserLoginLimiter:
    """Share a sliding window across login routes, including failed attempts."""

    def __init__(self, clock=None, total_limit=120, window=60):
        self._clock = clock or time.monotonic
        self._total_limit = int(total_limit)
        self._window = float(window)
        if self._total_limit < 1 or self._window <= 0:
            raise ValueError("Invalid login limiter bounds")
        self._events = deque()
        self._counts = Counter()
        self._lock = threading.Lock()

    def check(self, peer, limit=10):
        peer = str(peer or "unknown")[:255]
        limit = max(1, int(limit))
        with self._lock:
            now = float(self._clock())
            while self._events and self._events[0][0] <= now - self._window:
                _, old_peer = self._events.popleft()
                self._counts[old_peer] -= 1
                if not self._counts[old_peer]:
                    del self._counts[old_peer]
            if len(self._events) >= self._total_limit or self._counts[peer] >= limit:
                # Do not retain rejected peers or credentials.
                raise RemoteAccessError(
                    "RATE_LIMITED", "Browser login rate limit exceeded.", 429
                )
            self._events.append((now, peer))
            self._counts[peer] += 1
