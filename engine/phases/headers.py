import asyncio


_RETRYABLE = {429, 503, 502, 504}
_MAX_RETRIES = 3


async def check(session, url: str, rules: dict, timeout: int) -> bool:
    """Return True if any response header name or value matches a configured string."""
    patterns = rules.get("contains", [])
    if not patterns:
        return False

    for attempt in range(_MAX_RETRIES):
        try:
            async with session.get(url, timeout=timeout, allow_redirects=True) as resp:
                if resp.status in _RETRYABLE:
                    wait = int(resp.headers.get("Retry-After", 2 ** attempt * 2))
                    await asyncio.sleep(wait)
                    continue

                for name, value in resp.headers.items():
                    combined = (name + value).lower()
                    if any(p.lower() in combined for p in patterns):
                        return True
                return False

        except asyncio.TimeoutError:
            break
        except Exception:
            break

    return False
