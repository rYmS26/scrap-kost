"""Configuration constants for gmap-kosan-scraper."""

import os
from pathlib import Path

# ── Directory layout ──────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
REPORTS_DIR = DATA_DIR / "reports"

for _dir in (RAW_DIR, REPORTS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ── Browser settings ──────────────────────────────────────────────────────────
HEADLESS: bool = True
SLOW_MO: int = 80          # milliseconds between actions

VIEWPORT = {"width": 1366, "height": 768}

# Locale that Google Maps serves Indonesian content in
LOCALE = "id-ID"
TIMEZONE = "Asia/Jakarta"

# ── Scraping throttle ─────────────────────────────────────────────────────────
MIN_DELAY: float = 1.5     # seconds between actions
MAX_DELAY: float = 4.0
SCROLL_PAUSE: float = 1.8  # seconds after each scroll
MAX_SCROLL_ATTEMPTS: int = 15
MAX_RESULTS: int = 60      # cap per query before deduplication

# ── Playwright browser args (anti-detection) ──────────────────────────────────
BROWSER_ARGS = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--disable-blink-features=AutomationControlled",
    "--disable-infobars",
    "--window-size=1366,768",
    "--lang=id-ID",
]

# ── User-Agent pool ───────────────────────────────────────────────────────────
USER_AGENTS = [
    # Chrome – Windows
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    ),
    # Chrome – macOS
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    # Firefox – Windows
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) "
        "Gecko/20100101 Firefox/125.0"
    ),
    # Edge – Windows
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0"
    ),
]

# ── Search query templates ────────────────────────────────────────────────────
QUERY_TEMPLATES = [
    "kosan {daerah}",
    "rumah kos {daerah}",
    "kost {daerah}",
    "kos-kosan {daerah}",
    "sewa kos {daerah}",
    "boarding house {daerah}",
    "kos putra {daerah}",
    "kos putri {daerah}",
]

# ── Google Maps base URL ──────────────────────────────────────────────────────
GMAPS_SEARCH_URL = "https://www.google.com/maps/search/{query}"

# ── PDF / report settings ─────────────────────────────────────────────────────
PDF_FONT = "Helvetica"
PDF_TITLE = "Laporan Data Kosan"
PDF_AUTHOR = "gmap-kosan-scraper"
PDF_PAGE_SIZE = "A4"

# primary brand colour used in the PDF
BRAND_COLOR_HEX = "#1a73e8"   # Google-blue
ACCENT_COLOR_HEX = "#34a853"  # Google-green
