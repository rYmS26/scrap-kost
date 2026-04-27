"""Data models for gmap-kosan-scraper."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class KosanData:
    """Represents a single kosan / boarding-house listing scraped from Google Maps."""

    nama: str
    alamat: Optional[str] = None
    telepon: Optional[str] = None
    whatsapp: Optional[str] = None          # wa.me deep-link
    rating: Optional[float] = None
    jumlah_ulasan: Optional[int] = None
    gmaps_url: Optional[str] = None
    tipe_kos: Optional[str] = None          # putra / putri / campur
    estimasi_harga: Optional[str] = None
    daerah: Optional[str] = None
    query_asal: Optional[str] = None        # search query that found this listing
    tanggal_scrape: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    # ── helpers ───────────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def rating_display(self) -> str:
        if self.rating is None:
            return "-"
        stars = "★" * round(self.rating) + "☆" * (5 - round(self.rating))
        reviews = f" ({self.jumlah_ulasan:,} ulasan)" if self.jumlah_ulasan else ""
        return f"{self.rating}{stars}{reviews}"

    @property
    def harga_display(self) -> str:
        return self.estimasi_harga or "-"

    @property
    def tipe_display(self) -> str:
        mapping = {
            "putra": "🚹 Putra",
            "putri": "🚺 Putri",
            "campur": "🔀 Campur",
        }
        return mapping.get((self.tipe_kos or "").lower(), self.tipe_kos or "-")

    def __str__(self) -> str:
        return (
            f"[{self.nama}] {self.alamat or '-'} | "
            f"☎ {self.telepon or '-'} | ⭐ {self.rating or '-'}"
        )
