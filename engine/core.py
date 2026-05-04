import asyncio
import aiohttp
import csv
import dns.resolver
import os
import time
from urllib.parse import urlparse

from engine.phases import dns as phase_dns
from engine.phases import headers as phase_headers
from engine.phases import json_probe as phase_json
from engine.phases import browser as phase_browser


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


async def _analyze(url: str, config: dict, semaphore: asyncio.Semaphore, timeout: int):
    async with semaphore:
        if not url.startswith("http"):
            url = "https://" + url

        domain = urlparse(url).netloc.replace("www.", "")
        http_headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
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
            if await phase_browser.check(url, rules["browser"], timeout):
                return url, True, PHASE_LABELS["browser"], STATUS_ACTIVE

        return url, False, None, STATUS_OTHER_TECH


async def run(config: dict, urls: list[str], output_path: str,
              concurrent: int = 20, timeout: int = 20):
    tech_name = config.get("name", "Unknown")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    semaphore = asyncio.Semaphore(concurrent)
    summary = {"detected": 0, "other_tech": 0, "dead": 0, "total": len(urls)}
    start = time.time()

    print(f"🚀 Analyzing {len(urls)} sites for {tech_name} ({concurrent} parallel)...")

    with open(output_path, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["URL", f"USES {tech_name.upper()}", "DETECTION METHOD", "SITE STATUS"])

        tasks = [_analyze(url, config, semaphore, timeout) for url in urls]
        for coro in asyncio.as_completed(tasks):
            url, detected, method, status = await coro
            writer.writerow([url, "YES" if detected else "NO", method or "None", status])
            f.flush()

            if detected:
                summary["detected"] += 1
            elif status == STATUS_OTHER_TECH:
                summary["other_tech"] += 1
            elif status in (STATUS_DEAD_DOMAIN, STATUS_CONN_ERROR, STATUS_TIMEOUT):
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
