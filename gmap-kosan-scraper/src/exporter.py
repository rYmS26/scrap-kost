"""
Data exporter – saves KosanData lists to JSON, Excel (xlsx), and CSV.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

from .config import RAW_DIR
from .models import KosanData
from .utils import slugify


# ── Helpers ────────────────────────────────────────────────────────────────────

def _build_stem(daerah: str) -> str:
    """Create a timestamped filename stem for *daerah*."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"kosan_{slugify(daerah)}_{ts}"


def to_dataframe(data: List[KosanData]) -> pd.DataFrame:
    """Convert a list of :class:`KosanData` objects to a :class:`pd.DataFrame`."""
    records = [k.to_dict() for k in data]
    df = pd.DataFrame(records)

    # Friendly column order
    preferred_cols = [
        "nama",
        "alamat",
        "telepon",
        "whatsapp",
        "rating",
        "jumlah_ulasan",
        "tipe_kos",
        "estimasi_harga",
        "gmaps_url",
        "daerah",
        "query_asal",
        "tanggal_scrape",
    ]
    existing = [c for c in preferred_cols if c in df.columns]
    extra = [c for c in df.columns if c not in existing]
    return df[existing + extra]


# ── Exporters ──────────────────────────────────────────────────────────────────

def save_json(
    data: List[KosanData],
    daerah: str,
    output_dir: Path = RAW_DIR,
) -> Path:
    """Serialize *data* to a JSON file and return the path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{_build_stem(daerah)}.json"
    records = [k.to_dict() for k in data]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)
    return path


def save_excel(
    data: List[KosanData],
    daerah: str,
    output_dir: Path = RAW_DIR,
) -> Path:
    """Export *data* to an xlsx file with light formatting and return the path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{_build_stem(daerah)}.xlsx"
    df = to_dataframe(data)

    # Friendly column headers (Indonesian)
    rename_map = {
        "nama": "Nama Kos",
        "alamat": "Alamat",
        "telepon": "Telepon",
        "whatsapp": "Link WhatsApp",
        "rating": "Rating",
        "jumlah_ulasan": "Jumlah Ulasan",
        "tipe_kos": "Tipe Kos",
        "estimasi_harga": "Estimasi Harga",
        "gmaps_url": "Google Maps URL",
        "daerah": "Daerah",
        "query_asal": "Query Pencarian",
        "tanggal_scrape": "Tanggal Scrape",
    }
    df = df.rename(columns=rename_map)

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Data Kosan")

        ws = writer.sheets["Data Kosan"]

        # Auto-fit column widths (approximate)
        for col_cells in ws.columns:
            max_len = max(
                (len(str(cell.value)) for cell in col_cells if cell.value), default=10
            )
            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 50)

        # Style header row
        header_fill = PatternFill(
            start_color="1A73E8", end_color="1A73E8", fill_type="solid"
        )
        header_font = Font(bold=True, color="FFFFFF")

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

    return path


def save_csv(
    data: List[KosanData],
    daerah: str,
    output_dir: Path = RAW_DIR,
) -> Path:
    """Export *data* to a CSV file and return the path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{_build_stem(daerah)}.csv"
    df = to_dataframe(data)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path
