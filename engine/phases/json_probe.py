import asyncio


_RETRYABLE = {429, 503, 502, 504}
_MAX_RETRIES = 3


async def check(session, url: str, rules: dict, timeout: int) -> bool:
    """Return True if a probe endpoint returns JSON containing an expected key."""
    endpoint = rules.get("endpoint")
    key = rules.get("key_exists")
    if not endpoint or not key:
        return False

    probe_url = url.rstrip("/") + endpoint

    for attempt in range(_MAX_RETRIES):
        try:
            async with session.get(probe_url, timeout=timeout) as resp:
                if resp.status in _RETRYABLE:
                    wait = int(resp.headers.get("Retry-After", 2 ** attempt * 2))
                    await asyncio.sleep(wait)
                    continue

                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if key in data:
                        return True
                return False

        except asyncio.TimeoutError:
            break
        except Exception:
            break

    return False
