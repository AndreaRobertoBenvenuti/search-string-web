from playwright.async_api import async_playwright

try:
    from playwright_stealth import stealth_async
    _STEALTH_AVAILABLE = True
except ImportError:
    _STEALTH_AVAILABLE = False


async def check(url: str, rules: dict, timeout: int, user_agent: str | None = None) -> bool:
    """Return True if JS global exists or HTML contains any configured pattern."""
    js_global = rules.get("js_global")
    html_patterns = rules.get("html_contains", [])
    if not js_global and not html_patterns:
        return False
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=user_agent,
                locale="en-US",
                viewport={"width": 1280, "height": 800},
            )
            page = await context.new_page()

            # Patch headless-detection fingerprints when playwright-stealth is installed
            if _STEALTH_AVAILABLE:
                await stealth_async(page)

            await page.goto(url, timeout=timeout * 1000)

            if js_global:
                found = await page.evaluate(f"typeof {js_global} !== 'undefined'")
                if found:
                    await browser.close()
                    return True

            if html_patterns:
                content = (await page.content()).lower()
                if any(pat.lower() in content for pat in html_patterns):
                    await browser.close()
                    return True

            await browser.close()
    except Exception:
        pass
    return False
