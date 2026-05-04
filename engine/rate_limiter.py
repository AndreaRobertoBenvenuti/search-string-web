import asyncio
import time


class DomainRateLimiter:
    """Enforces a minimum gap between consecutive requests to the same domain."""

    def __init__(self, min_gap: float = 1.0):
        self.min_gap = min_gap
        self._last: dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def wait(self, domain: str) -> None:
        if self.min_gap <= 0:
            return
        async with self._lock:
            now = time.monotonic()
            wait_for = self.min_gap - (now - self._last.get(domain, 0))
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self._last[domain] = time.monotonic()
