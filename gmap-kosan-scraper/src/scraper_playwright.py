"""
Playwright-based Google Maps scraper for kosan listings.

Anti-detection measures used
────────────────────────────
* Random user-agent from a curated pool
* navigator.webdriver = undefined override
* Human-like random delays between interactions
* Randomised scroll offsets
* Locale + timezone spoofing (id-ID / Asia/Jakarta)
* Disable automation-related Chrome flags
"""

from __future__ import annotations

import asyncio
import random
from typing import List, Optional
from urllib.parse import quote

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)

from .config import (
    BROWSER_ARGS,
    HEADLESS,
    LOCALE,
    MAX_RESULTS,
    MAX_SCROLL_ATTEMPTS,
    MIN_DELAY,
    MAX_DELAY,
    SCROLL_PAUSE,
    SLOW_MO,
    TIMEZONE,
    USER_AGENTS,
    VIEWPORT,
)
from .models import KosanData
from .parser import parse_listing_page
from .utils import random_delay

console = Console()

# ── JavaScript snippet injected before every page load (stealth) ──────────────
_STEALTH_JS = """
() => {
    // Hide webdriver flag
    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

    // Fake plugin count
    Object.defineProperty(navigator, 'plugins', {
        get: () => [1, 2, 3, 4, 5],
    });

    // Fake language
    Object.defineProperty(navigator, 'languages', {
        get: () => ['id-ID', 'id', 'en-US', 'en'],
    });

    // Remove the Chrome automation indicator
    window.chrome = {runtime: {}};
}
"""


async def _scroll_results_panel(page) -> None:
    """Scroll the left-hand results panel until no new items appear."""
    # The results panel selector on Google Maps
    panel_selector = 'div[role="feed"]'

    try:
        await page.wait_for_selector(panel_selector, timeout=8_000)
    except Exception:
        return  # panel not found, nothing to scroll

    prev_count = 0
    attempts = 0

    while attempts < MAX_SCROLL_ATTEMPTS:
        items = await page.query_selector_all('a[data-value="Directions"]')
        current_count = len(items)

        if current_count == prev_count:
            attempts += 1
        else:
            attempts = 0
            prev_count = current_count

        # Scroll the panel by a randomised amount
        scroll_amount = random.randint(400, 800)
        await page.evaluate(
            f"""
            const el = document.querySelector('{panel_selector}');
            if (el) el.scrollBy(0, {scroll_amount});
            """
        )
        await asyncio.sleep(random.uniform(SCROLL_PAUSE * 0.7, SCROLL_PAUSE * 1.3))

        if current_count >= MAX_RESULTS:
            break

        # End-of-list indicator
        end_el = await page.query_selector('span.HlvSq')
        if end_el:
            break


async def _collect_listing_links(page) -> List[str]:
    """Return all unique place-detail URLs from the current results panel."""
    elements = await page.query_selector_all('a[href*="/maps/place/"]')
    seen: set[str] = set()
    links: List[str] = []

    for el in elements:
        href = await el.get_attribute("href")
        if href and href not in seen:
            # Keep only the canonical place URL without parameters after `?`
            base = href.split("?")[0]
            seen.add(base)
            links.append(href)

    return links


async def _extract_one_listing(
    page,
    url: str,
    daerah: str,
    query: str,
) -> Optional[KosanData]:
    """Navigate to a single place page and extract structured data."""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20_000)
        await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))
        return await parse_listing_page(page, daerah=daerah, query=query, url=url)
    except Exception as exc:
        console.print(f"  [yellow]⚠ Gagal scrape {url}: {exc}[/yellow]")
        return None


async def scrape_kosan(
    daerah: str,
    queries: List[str],
    max_results: int = MAX_RESULTS,
    headless: bool = HEADLESS,
) -> List[KosanData]:
    """
    Main entry point.

    Parameters
    ----------
    daerah:
        Region label to attach to each result.
    queries:
        List of search strings to execute sequentially.
    max_results:
        Hard cap on total unique results to return.
    headless:
        ``True`` to run Playwright headlessly (default).

    Returns
    -------
    List[KosanData]
        Deduplicated list of scraped kosan listings.
    """
    try:
        from playwright.async_api import async_playwright  # noqa: PLC0415
    except ImportError as exc:
        raise SystemExit(
            "Playwright tidak ditemukan. Jalankan:\n"
            "  pip install playwright\n"
            "  playwright install chromium"
        ) from exc

    results: List[KosanData] = []
    seen_names: set[str] = set()

    progress = Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    )

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=headless,
            slow_mo=SLOW_MO,
            args=BROWSER_ARGS,
        )

        context = await browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            viewport=VIEWPORT,
            locale=LOCALE,
            timezone_id=TIMEZONE,
            java_script_enabled=True,
            ignore_https_errors=True,
        )

        # Inject stealth script on every navigation
        await context.add_init_script(_STEALTH_JS)

        page = await context.new_page()

        # Block images, fonts, and media to speed up scraping
        await page.route(
            "**/*",
            lambda route: (
                route.abort()
                if route.request.resource_type in {"image", "font", "media"}
                else route.continue_()
            ),
        )

        with progress:
            query_task = progress.add_task(
                "Memproses query...", total=len(queries)
            )

            for query in queries:
                if len(results) >= max_results:
                    break

                progress.update(
                    query_task, description=f'Query: "{query}"', advance=0
                )
                console.print(f'\n[cyan]🔍 Mencari:[/cyan] [bold]{query}[/bold]')

                search_url = (
                    f"https://www.google.com/maps/search/{quote(query)}"
                )

                try:
                    await page.goto(
                        search_url, wait_until="domcontentloaded", timeout=30_000
                    )
                    await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))
                except Exception as exc:
                    console.print(f'  [red]✗ Tidak bisa membuka URL: {exc}[/red]')
                    progress.advance(query_task)
                    continue

                # Scroll to load all results for this query
                await _scroll_results_panel(page)

                links = await _collect_listing_links(page)
                console.print(
                    f'  [green]✓ Ditemukan {len(links)} listing[/green]'
                )

                detail_task = progress.add_task(
                    "  Mengambil detail...", total=len(links)
                )

                for link in links:
                    if len(results) >= max_results:
                        break

                    kosan = await _extract_one_listing(
                        page, url=link, daerah=daerah, query=query
                    )

                    if kosan:
                        # Deduplicate by name (case-insensitive)
                        key = kosan.nama.lower().strip()
                        if key not in seen_names:
                            seen_names.add(key)
                            results.append(kosan)
                            console.print(
                                f'    [bold green]+[/bold green] {kosan.nama}'
                                f'  [dim]({kosan.alamat or "-"})[/dim]'
                            )

                    progress.advance(detail_task)
                    await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY * 0.8))

                progress.advance(query_task)

        await browser.close()

    console.print(
        f'\n[bold green]✅ Total {len(results)} kosan unik berhasil di-scrape.[/bold green]'
    )
    return results
