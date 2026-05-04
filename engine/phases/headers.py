async def check(session, url: str, rules: dict, timeout: int) -> bool:
    """Return True if any response header name or value matches a configured string."""
    patterns = rules.get("contains", [])
    if not patterns:
        return False
    try:
        async with session.get(url, timeout=timeout, allow_redirects=True) as resp:
            for name, value in resp.headers.items():
                combined = (name + value).lower()
                if any(p.lower() in combined for p in patterns):
                    return True
    except Exception:
        pass
    return False
