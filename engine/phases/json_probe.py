async def check(session, url: str, rules: dict, timeout: int) -> bool:
    """Return True if a probe endpoint returns JSON containing an expected key."""
    endpoint = rules.get("endpoint")
    key = rules.get("key_exists")
    if not endpoint or not key:
        return False
    try:
        probe_url = url.rstrip("/") + endpoint
        async with session.get(probe_url, timeout=timeout) as resp:
            if resp.status == 200:
                data = await resp.json(content_type=None)
                if key in data:
                    return True
    except Exception:
        pass
    return False
