"""Utility helpers for gmap-kosan-scraper."""

from __future__ import annotations

import random
import re
import time
import unicodedata
from typing import Optional


# ── Timing helpers ─────────────────────────────────────────────────────────────

def random_delay(min_sec: float = 1.5, max_sec: float = 4.0) -> None:
    """Sleep for a random duration to mimic human behaviour."""
    time.sleep(random.uniform(min_sec, max_sec))


# ── Text helpers ───────────────────────────────────────────────────────────────

def clean_text(text: Optional[str]) -> Optional[str]:
    """Strip whitespace and normalise unicode."""
    if not text:
        return None
    text = unicodedata.normalize("NFKC", text).strip()
    return text or None


def slugify(text: str) -> str:
    """Convert *text* to a safe filename slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[\s_-]+", "_", text)


# ── Phone / WhatsApp helpers ───────────────────────────────────────────────────

# Matches Indonesian mobile / PSTN numbers in various formats
_PHONE_PATTERN = re.compile(
    r"(?:\+?62|0)[\s.\-]?(?:\d{3,4})[\s.\-]?(?:\d{3,4})[\s.\-]?(?:\d{0,4})"
)


def extract_phone(text: Optional[str]) -> Optional[str]:
    """Return the first Indonesian phone number found in *text*, or ``None``."""
    if not text:
        return None
    match = _PHONE_PATTERN.search(text)
    return match.group(0).strip() if match else None


def normalise_phone(phone: Optional[str]) -> Optional[str]:
    """Normalise a phone number to ``+62…`` format."""
    if not phone:
        return None
    digits = re.sub(r"[\s.\-]", "", phone)
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    elif digits.startswith("+"):
        digits = digits[1:]
    return "+" + digits


def build_whatsapp_link(phone: Optional[str]) -> Optional[str]:
    """Build a ``wa.me`` deep-link from a raw phone string."""
    normalised = normalise_phone(phone)
    if not normalised:
        return None
    digits = normalised.lstrip("+")
    return f"https://wa.me/{digits}"


# ── Price helpers ──────────────────────────────────────────────────────────────

_PRICE_PATTERN = re.compile(
    r"(?:Rp\.?\s*|IDR\s*)[\d.,]+(?:\s*(?:/|per)\s*(?:bulan|bln|month|malam|mlm))?",
    re.IGNORECASE,
)


def extract_price(text: Optional[str]) -> Optional[str]:
    """Return the first price-like substring found in *text*, or ``None``."""
    if not text:
        return None
    match = _PRICE_PATTERN.search(text)
    return match.group(0).strip() if match else None


# ── Kos-type detection ─────────────────────────────────────────────────────────

def detect_kos_type(text: Optional[str]) -> Optional[str]:
    """Detect kos type (putra / putri / campur) from free text."""
    if not text:
        return None
    lower = text.lower()
    if re.search(r"\bputri\b|\bwanita\b|\bperempuan\b|\bfemale\b", lower):
        return "putri"
    if re.search(r"\bputra\b|\bpria\b|\blaki\b|\bmale\b|\bmen\b", lower):
        return "putra"
    if re.search(r"\bcampur\b|\bmixed\b|\bsemua\b", lower):
        return "campur"
    return None


# ── Rating helpers ─────────────────────────────────────────────────────────────

def parse_rating(rating_text: Optional[str]) -> tuple[Optional[float], Optional[int]]:
    """
    Parse a Google Maps rating string such as ``"4,3 (128 ulasan)"`` or
    ``"4.3 (1.234)"`` into ``(rating_float, review_count_int)``.
    """
    if not rating_text:
        return None, None

    # Normalise Indonesian decimal comma → dot
    text = rating_text.replace(",", ".")

    # Rating value
    rating_match = re.search(r"\b(\d+\.\d+|\d)\b", text)
    rating: Optional[float] = None
    if rating_match:
        candidate = float(rating_match.group(1))
        if 0.0 <= candidate <= 5.0:
            rating = candidate

    # Review count – grab the first run of digits (possibly formatted with
    # thousands separators) that appears inside or after parentheses.
    review_count: Optional[int] = None
    # Try to find a parenthesised group that contains a number, e.g. "(128 ulasan)"
    review_match = re.search(r"\(([^)]+)\)", text)
    if review_match:
        inner = review_match.group(1)
        # Extract first number sequence (may have dots/commas as thousands sep)
        num_match = re.search(r"[\d][0-9.,]*", inner)
        if num_match:
            raw = re.sub(r"[.,\s]", "", num_match.group(0))
            if raw.isdigit():
                review_count = int(raw)

    return rating, review_count
