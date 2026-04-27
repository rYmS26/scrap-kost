"""
HTML/DOM parser that extracts structured KosanData from a Google Maps
place-detail page loaded by Playwright.

Google Maps selectors used here are based on the DOM as of mid-2024.
Selectors may change; fall-back logic is layered in wherever possible.
"""

from __future__ import annotations

import re
from typing import Optional

from .models import KosanData
from .utils import (
    clean_text,
    detect_kos_type,
    extract_phone,
    extract_price,
    build_whatsapp_link,
    parse_rating,
)


# ── Selector helpers ───────────────────────────────────────────────────────────

async def _text(page, selector: str) -> Optional[str]:
    """Return inner text of the first matching element, or ``None``."""
    try:
        el = await page.query_selector(selector)
        if el:
            return clean_text(await el.inner_text())
    except Exception:
        pass
    return None


async def _attr(page, selector: str, attr: str) -> Optional[str]:
    """Return an attribute value of the first matching element, or ``None``."""
    try:
        el = await page.query_selector(selector)
        if el:
            return clean_text(await el.get_attribute(attr))
    except Exception:
        pass
    return None


# ── Main parser ────────────────────────────────────────────────────────────────

async def parse_listing_page(
    page,
    daerah: str,
    query: str,
    url: str,
) -> Optional[KosanData]:
    """
    Extract all available data from the currently loaded Google Maps place page.

    Returns ``None`` if the page cannot be recognised as a valid listing.
    """
    # ── Name ──────────────────────────────────────────────────────────────────
    # Several possible selectors for the place title
    name: Optional[str] = None
    for sel in (
        "h1.DUwDvf",
        "h1[class*='fontHeadlineLarge']",
        "h1",
        ".qBF1Pd",
    ):
        name = await _text(page, sel)
        if name:
            break

    if not name:
        return None  # Not a recognisable place page

    # ── Address ───────────────────────────────────────────────────────────────
    address: Optional[str] = None

    # aria-label on the address button often contains the full address
    addr_el = await page.query_selector('button[data-item-id="address"]')
    if addr_el:
        address = clean_text(await addr_el.get_attribute("aria-label"))
        # Strip the "Alamat: " prefix added by Google
        if address:
            address = re.sub(r"^Alamat:\s*", "", address, flags=re.IGNORECASE)

    if not address:
        # Fallback: look for the address in the info panel
        for sel in (
            '[data-tooltip="Salin alamat"]',
            '.rogA2c',
            '.Io6YTe',
        ):
            address = await _text(page, sel)
            if address:
                break

    # ── Phone number ──────────────────────────────────────────────────────────
    phone_raw: Optional[str] = None

    phone_el = await page.query_selector('button[data-item-id^="phone:tel"]')
    if phone_el:
        phone_raw = clean_text(await phone_el.get_attribute("aria-label"))
        if phone_raw:
            phone_raw = re.sub(r"(?i)^telepon:\s*", "", phone_raw)

    if not phone_raw:
        phone_raw = extract_phone(await _text(page, '[data-tooltip="Salin nomor telepon"]'))

    # Normalise
    phone_normalised = extract_phone(phone_raw) if phone_raw else None
    whatsapp = build_whatsapp_link(phone_normalised)

    # ── Rating & reviews ──────────────────────────────────────────────────────
    rating_val: Optional[float] = None
    review_count: Optional[int] = None

    # Primary selectors for the rating widget
    for sel in (
        'div.F7nice span[aria-hidden="true"]',
        'div.F7nice',
        'span.ceNzKf',
    ):
        rating_text = await _text(page, sel)
        if rating_text:
            rating_val, review_count = parse_rating(rating_text)
            if rating_val is not None:
                break

    if rating_val is None:
        # Try the aria-label on the stars widget
        stars_label = await _attr(page, 'div.F7nice', "aria-label")
        if stars_label:
            rating_val, review_count = parse_rating(stars_label)

    # ── Reviews count (separate element) ─────────────────────────────────────
    if review_count is None:
        for sel in ('button[aria-label*="ulasan"]', 'span.RDApEe'):
            rc_text = await _attr(page, sel, "aria-label") or await _text(page, sel)
            if rc_text:
                m = re.search(r"([\d.,]+)", rc_text)
                if m:
                    raw = re.sub(r"[.,]", "", m.group(1))
                    if raw.isdigit():
                        review_count = int(raw)
                        break

    # ── Full page text for supplementary info ─────────────────────────────────
    page_text: str = ""
    try:
        body_el = await page.query_selector('div[role="main"]')
        if body_el:
            page_text = (await body_el.inner_text()) or ""
    except Exception:
        pass

    # ── Description / about section ───────────────────────────────────────────
    description: Optional[str] = None
    for sel in (
        'div.WeS02d .PYvSYb',
        'div.iP2t7d',
        'div.MKV4bb',
        'div[data-section-id="11"] span',
    ):
        description = await _text(page, sel)
        if description:
            break

    combined_text = " ".join(filter(None, [name, address, description, page_text]))

    # ── Kos type ──────────────────────────────────────────────────────────────
    tipe = detect_kos_type(combined_text)

    # ── Price ─────────────────────────────────────────────────────────────────
    price = extract_price(combined_text)

    # ── Google Maps URL ───────────────────────────────────────────────────────
    # Prefer the canonical short URL embedded in the page if available
    gmaps_url = url
    canonical_el = await page.query_selector('link[rel="canonical"]')
    if canonical_el:
        canonical = await canonical_el.get_attribute("href")
        if canonical and "google.com/maps" in canonical:
            gmaps_url = canonical

    return KosanData(
        nama=name,
        alamat=address,
        telepon=phone_normalised,
        whatsapp=whatsapp,
        rating=rating_val,
        jumlah_ulasan=review_count,
        gmaps_url=gmaps_url,
        tipe_kos=tipe,
        estimasi_harga=price,
        daerah=daerah,
        query_asal=query,
    )
