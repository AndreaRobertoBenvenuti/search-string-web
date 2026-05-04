import dns.asyncresolver


async def check(domain: str, rules: dict) -> bool:
    """Return True if any CNAME record matches a configured target."""
    targets = rules.get("cname_contains", [])
    if not targets:
        return False
    try:
        resolver = dns.asyncresolver.Resolver()
        answers = await resolver.resolve(domain, "CNAME")
        for rdata in answers:
            cname = str(rdata.target).lower()
            if any(t in cname for t in targets):
                return True
    except dns.resolver.NXDOMAIN:
        raise
    except Exception:
        pass
    return False
