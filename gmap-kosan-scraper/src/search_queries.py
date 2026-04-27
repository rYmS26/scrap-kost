"""Search-query generator for gmap-kosan-scraper."""

from __future__ import annotations

from typing import List
from urllib.parse import quote

from .config import QUERY_TEMPLATES, GMAPS_SEARCH_URL


def generate_queries(daerah: str) -> List[str]:
    """
    Return a list of natural-language search queries for *daerah*.

    >>> generate_queries("Pawindan Ciamis")[:2]
    ['kosan Pawindan Ciamis', 'rumah kos Pawindan Ciamis']
    """
    daerah = daerah.strip()
    return [tpl.format(daerah=daerah) for tpl in QUERY_TEMPLATES]


def query_to_url(query: str) -> str:
    """Convert a plain-text query to a Google Maps search URL."""
    return GMAPS_SEARCH_URL.format(query=quote(query))
