import asyncio
import aiohttp
import csv
import dns.resolver
import os
import random
import time
import urllib.robotparser
from urllib.parse import urlparse

from engine.phases import dns as phase_dns
from engine.phases import headers as phase_headers
from engine.phases import json_probe as phase_json
from engine.phases import browser as phase_browser
from engine.rate_limiter import DomainRateLimiter


PHASE_LABELS = {
    "dns":      "DNS",
    "headers":  "HTTP Headers",
    "json":     "JSON API",
    "browser":  "JavaScript/Browser",
}

STATUS_ACTIVE         = "Active"
STATUS_DEAD_DOMAIN    = "Dead Domain (NXDOMAIN)"
STATUS_CONN_ERROR     = "Connection Error (Site Down)"
STATUS_TIMEOUT        = "Timeout (Site Too Slow)"
STATUS_OTHER_TECH     = "Active (Other Technology)"
STATUS_ROBOTS_BLOCKED = "Blocked by robots.txt"

# Pool of realistic browser User-Agents (Chrome, Firefox, Safari — Windows & Mac)
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.4; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
]


def _build_headers() -> dict:
    """Return a realistic browser header set with a randomly chosen User-Agent."""
    return {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }


def _check_robots(url: str) -> bool:
    """Return True if crawling is allowed by robots.txt (best-effort, sync)."""
    try:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(url.rstrip("/") + "/robots.txt")
        rp.read()
        return rp.can_fetch("*", url)
    except Exception:
        return True  # if robots.txt is unreachable, proceed


async def _analyze(
    url: str,
    config: dict,
    semaphore: asyncio.Semaphore,
    timeout: int,
    delay_range: tuple[float, float],
    rate_limiter: DomainRateLimiter,
    respect_robots: bool,
):
    async with semaphore:
        if not url.startswith("http"):
            url = "https://" + url

        domain = urlparse(url).netloc.replace("www.", "")

        # Jitter — break the perfectly regular timing pattern
        jitter = random.uniform(*delay_range)
        if jitter > 0:
            await asyncio.sleep(jitter)

        # Per-domain rate limiting
        await rate_limiter.wait(domain)

        # robots.txt check (optional, sync — intentionally simple)
        if respect_robots and not _check_robots(url):
            return url, False, None, STATUS_ROBOTS_BLOCKED

        http_headers = _build_headers()
        rules = config.get("rules", {})

        # Phase 1 — DNS
        dns_rules = rules.get("dns", {})
        if dns_rules:
            try:
                if await phase_dns.check(domain, dns_rules):
                    return url, True, PHASE_LABELS["dns"], STATUS_ACTIVE
            except dns.resolver.NXDOMAIN:
                return url, False, None, STATUS_DEAD_DOMAIN
            except Exception:
                pass

        # Phases 2 & 3 — HTTP (headers + JSON probe share one session)
        try:
            async with aiohttp.ClientSession(headers=http_headers) as session:
                if await phase_headers.check(session, url, rules.get("headers", {}), timeout):
                    return url, True, PHASE_LABELS["headers"], STATUS_ACTIVE

                if await phase_json.check(session, url, rules.get("json_probe", {}), timeout):
                    return url, True, PHASE_LABELS["json"], STATUS_ACTIVE

        except aiohttp.ClientConnectorError:
            return url, False, None, STATUS_CONN_ERROR
        except asyncio.TimeoutError:
            return url, False, None, STATUS_TIMEOUT
        except Exception:
            pass

        # Phase 4 — Browser
        if rules.get("browser"):
            if await phase_browser.check(url, rules["browser"], timeout, http_headers.get("User-Agent")):
                return url, True, PHASE_LABELS["browser"], STATUS_ACTIVE

        return url, False, None, STATUS_OTHER_TECH


async def run(
    config: dict,
    urls: list[str],
    output_path: str,
    concurrent: int = 20,
    timeout: int = 20,
    delay_min: float = 0.0,
    delay_max: float = 0.0,
    domain_gap: float = 0.0,
    respect_robots: bool = False,
):
    tech_name = config.get("name", "Unknown")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    semaphore = asyncio.Semaphore(concurrent)
    rate_limiter = DomainRateLimiter(min_gap=domain_gap)
    summary = {"detected": 0, "other_tech": 0, "dead": 0, "total": len(urls)}
    start = time.time()

    print(f"🚀 Analyzing {len(urls)} sites for {tech_name} ({concurrent} parallel)...")
    if delay_min or delay_max:
        print(f"   ⏳ Jitter: {delay_min}–{delay_max}s per request")
    if domain_gap:
        print(f"   🛡️  Domain gap: {domain_gap}s between requests to same domain")
    if respect_robots:
        print(f"   🤖 robots.txt: respected")

    with open(output_path, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["URL", f"USES {tech_name.upper()}", "DETECTION METHOD", "SITE STATUS"])

        tasks = [
            _analyze(url, config, semaphore, timeout, (delay_min, delay_max), rate_limiter, respect_robots)
            for url in urls
        ]
        for coro in asyncio.as_completed(tasks):
            url, detected, method, status = await coro
            writer.writerow([url, "YES" if detected else "NO", method or "None", status])
            f.flush()

            if detected:
                summary["detected"] += 1
            elif status == STATUS_OTHER_TECH:
                summary["other_tech"] += 1
            elif status in (STATUS_DEAD_DOMAIN, STATUS_CONN_ERROR, STATUS_TIMEOUT, STATUS_ROBOTS_BLOCKED):
                summary["dead"] += 1

            icon = "✅" if detected else "❌"
            print(f"{icon} {url}  →  {status}")

    elapsed = round(time.time() - start, 2)
    print(f"""
{'='*45}
📊 ANALYSIS SUMMARY — {tech_name}
{'='*45}
✅ {tech_name} detected:    {summary['detected']}
🔍 Other technology:        {summary['other_tech']}
💀 Dead / unreachable:      {summary['dead']}
📈 Total analyzed:          {summary['total']}
⏱️  Time elapsed:            {elapsed}s
📂 Report saved to:         {output_path}
{'='*45}
""")
