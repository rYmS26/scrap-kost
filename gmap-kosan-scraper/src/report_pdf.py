"""
Professional PDF report generator using ReportLab.

Layout
──────
Page 1  : Cover – title, region, date, summary stats
Page 2+ : Data table (one row per kosan)
Last    : Footer note on every page
"""

from __future__ import annotations

import math
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from .config import REPORTS_DIR
from .models import KosanData
from .utils import slugify

# ── Colour palette ─────────────────────────────────────────────────────────────
BRAND_BLUE = colors.HexColor("#1a73e8")
BRAND_GREEN = colors.HexColor("#34a853")
BRAND_YELLOW = colors.HexColor("#fbbc04")
BRAND_RED = colors.HexColor("#ea4335")
LIGHT_BLUE = colors.HexColor("#e8f0fe")
LIGHT_GREY = colors.HexColor("#f8f9fa")
DARK_GREY = colors.HexColor("#3c4043")
MID_GREY = colors.HexColor("#9aa0a6")

PAGE_W, PAGE_H = A4
MARGIN = 1.8 * cm

# ── Style helpers ──────────────────────────────────────────────────────────────

def _styles():
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "CoverTitle",
            fontName="Helvetica-Bold",
            fontSize=32,
            textColor=BRAND_BLUE,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            fontName="Helvetica",
            fontSize=16,
            textColor=DARK_GREY,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "cover_meta": ParagraphStyle(
            "CoverMeta",
            fontName="Helvetica",
            fontSize=11,
            textColor=MID_GREY,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "section_title": ParagraphStyle(
            "SectionTitle",
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=BRAND_BLUE,
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            fontName="Helvetica",
            fontSize=9,
            textColor=DARK_GREY,
            leading=13,
        ),
        "footer": ParagraphStyle(
            "Footer",
            fontName="Helvetica",
            fontSize=8,
            textColor=MID_GREY,
            alignment=TA_CENTER,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            fontName="Helvetica",
            fontSize=7.5,
            textColor=DARK_GREY,
            leading=11,
        ),
        "table_cell_center": ParagraphStyle(
            "TableCellCenter",
            fontName="Helvetica",
            fontSize=7.5,
            textColor=DARK_GREY,
            alignment=TA_CENTER,
            leading=11,
        ),
        "stat_number": ParagraphStyle(
            "StatNumber",
            fontName="Helvetica-Bold",
            fontSize=28,
            textColor=BRAND_BLUE,
            alignment=TA_CENTER,
        ),
        "stat_label": ParagraphStyle(
            "StatLabel",
            fontName="Helvetica",
            fontSize=10,
            textColor=MID_GREY,
            alignment=TA_CENTER,
        ),
    }
    return styles


# ── Document template with header/footer ──────────────────────────────────────

class _KosanDoc(BaseDocTemplate):
    """Custom doc template that renders page number and footer on every page."""

    def __init__(self, path: str, daerah: str, tanggal: str, **kw):
        super().__init__(path, **kw)
        self.daerah = daerah
        self.tanggal = tanggal

    def handle_pageEnd(self):  # noqa: N802
        """Draw footer and page number after each page."""
        canvas = self.canv
        styles = _styles()

        # Thin separator line
        canvas.setStrokeColor(LIGHT_GREY)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, 1.4 * cm, PAGE_W - MARGIN, 1.4 * cm)

        # Footer text
        footer_text = (
            f"Data diambil dari Google Maps pada {self.tanggal}  |  "
            f"Daerah: {self.daerah}  |  "
            f"Halaman {canvas.getPageNumber()}"
        )
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MID_GREY)
        canvas.drawCentredString(PAGE_W / 2, 0.8 * cm, footer_text)

        super().handle_pageEnd()


# ── Cover page builder ─────────────────────────────────────────────────────────

def _cover_elements(
    daerah: str,
    tanggal: str,
    total: int,
    dengan_rating: int,
    dengan_telepon: int,
    styles: dict,
) -> list:
    elems = []

    elems.append(Spacer(1, 3.5 * cm))

    # Decorative top bar (simulated with a colored rectangle paragraph)
    elems.append(
        HRFlowable(
            width="100%",
            thickness=6,
            color=BRAND_BLUE,
            spaceAfter=0.3 * cm,
        )
    )

    elems.append(Paragraph("📍 Laporan Data Kosan", styles["cover_title"]))
    elems.append(
        HRFlowable(
            width="60%",
            thickness=2,
            color=BRAND_GREEN,
            spaceAfter=0.5 * cm,
        )
    )

    elems.append(Paragraph(f"Daerah: <b>{daerah}</b>", styles["cover_subtitle"]))
    elems.append(Paragraph(f"Tanggal Pencarian: {tanggal}", styles["cover_meta"]))
    elems.append(Spacer(1, 1.5 * cm))

    # Stats row
    stats_data = [
        [
            Paragraph(str(total), styles["stat_number"]),
            Paragraph(str(dengan_rating), styles["stat_number"]),
            Paragraph(str(dengan_telepon), styles["stat_number"]),
        ],
        [
            Paragraph("Total Kosan", styles["stat_label"]),
            Paragraph("Memiliki Rating", styles["stat_label"]),
            Paragraph("Memiliki Telepon", styles["stat_label"]),
        ],
    ]
    stats_table = Table(
        stats_data,
        colWidths=[(PAGE_W - 2 * MARGIN) / 3] * 3,
    )
    stats_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
                ("ROUNDEDCORNERS", [8]),
                ("BOX", (0, 0), (-1, -1), 1, BRAND_BLUE),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
                ("TOPPADDING", (0, 0), (-1, -1), 14),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    elems.append(stats_table)
    elems.append(Spacer(1, 1.5 * cm))

    elems.append(
        Paragraph(
            "Laporan ini dibuat secara otomatis oleh <b>gmap-kosan-scraper</b>.",
            styles["cover_meta"],
        )
    )
    elems.append(
        Paragraph(
            "Sumber data: Google Maps. Untuk informasi lebih lanjut hubungi pemilik kos langsung.",
            styles["cover_meta"],
        )
    )

    elems.append(
        HRFlowable(
            width="100%",
            thickness=4,
            color=BRAND_GREEN,
            spaceBefore=2 * cm,
        )
    )

    return elems


# ── Data table builder ─────────────────────────────────────────────────────────

# Column widths (must sum ≤ usable page width)
_USABLE_W = PAGE_W - 2 * MARGIN
_COL_WIDTHS = [
    _USABLE_W * 0.18,  # Nama
    _USABLE_W * 0.22,  # Alamat
    _USABLE_W * 0.12,  # Telepon
    _USABLE_W * 0.07,  # Rating
    _USABLE_W * 0.07,  # Ulasan
    _USABLE_W * 0.07,  # Tipe
    _USABLE_W * 0.13,  # Harga
    _USABLE_W * 0.14,  # URL
]

_HEADERS = [
    "Nama Kos",
    "Alamat",
    "Telepon",
    "Rating",
    "Ulasan",
    "Tipe",
    "Est. Harga",
    "Google Maps",
]


def _data_table_elements(data: List[KosanData], styles: dict) -> list:
    elems: list = []

    elems.append(Paragraph("Data Kosan", styles["section_title"]))
    elems.append(
        HRFlowable(width="100%", thickness=1, color=BRAND_BLUE, spaceAfter=0.3 * cm)
    )

    rows: list = []

    # Header row
    rows.append([Paragraph(h, styles["table_header"]) for h in _HEADERS])

    for idx, k in enumerate(data):
        # URL shortened for display
        url_display = (k.gmaps_url or "")
        if len(url_display) > 30:
            url_display = url_display[:28] + "…"

        row = [
            Paragraph(k.nama or "-", styles["table_cell"]),
            Paragraph(k.alamat or "-", styles["table_cell"]),
            Paragraph(k.telepon or "-", styles["table_cell_center"]),
            Paragraph(
                str(k.rating) if k.rating is not None else "-",
                styles["table_cell_center"],
            ),
            Paragraph(
                f"{k.jumlah_ulasan:,}" if k.jumlah_ulasan else "-",
                styles["table_cell_center"],
            ),
            Paragraph(
                (k.tipe_kos or "-").capitalize(),
                styles["table_cell_center"],
            ),
            Paragraph(k.estimasi_harga or "-", styles["table_cell"]),
            Paragraph(url_display, styles["table_cell"]),
        ]
        rows.append(row)

    tbl = Table(rows, colWidths=_COL_WIDTHS, repeatRows=1)

    row_count = len(rows)
    tbl_style = TableStyle(
        [
            # Header
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, 0), 7),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
            # Body
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 7.5),
            ("VALIGN", (0, 1), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 1), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            # Grid
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#dadce0")),
            ("BOX", (0, 0), (-1, -1), 1, BRAND_BLUE),
        ]
    )

    # Alternating row background
    for i in range(1, row_count):
        bg = LIGHT_BLUE if i % 2 == 0 else colors.white
        tbl_style.add("BACKGROUND", (0, i), (-1, i), bg)

    tbl.setStyle(tbl_style)
    elems.append(tbl)
    return elems


# ── Public API ─────────────────────────────────────────────────────────────────

def generate_pdf(
    data: List[KosanData],
    daerah: str,
    output_dir: Path = REPORTS_DIR,
) -> Path:
    """
    Generate a professional PDF report for *data* and save it to *output_dir*.

    Parameters
    ----------
    data:
        Scraped kosan records.
    daerah:
        Region label shown on the cover page.
    output_dir:
        Directory where the PDF will be written.

    Returns
    -------
    Path
        Absolute path to the generated PDF file.
    """
    from .utils import slugify  # noqa: PLC0415

    output_dir.mkdir(parents=True, exist_ok=True)
    tanggal = datetime.now().strftime("%d %B %Y %H:%M")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = output_dir / f"laporan_kosan_{slugify(daerah)}_{ts}.pdf"

    styles = _styles()

    # Stats for the cover
    dengan_rating = sum(1 for k in data if k.rating is not None)
    dengan_telepon = sum(1 for k in data if k.telepon)

    doc = _KosanDoc(
        str(filename),
        daerah=daerah,
        tanggal=tanggal,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=2 * cm,
        title=f"Laporan Kosan – {daerah}",
        author="gmap-kosan-scraper",
        subject="Data kosan dari Google Maps",
    )

    # Two page templates: cover (no header) and body (with page number)
    cover_frame = Frame(
        MARGIN, 2 * cm, PAGE_W - 2 * MARGIN, PAGE_H - 4 * cm, id="cover"
    )
    body_frame = Frame(
        MARGIN, 2 * cm, PAGE_W - 2 * MARGIN, PAGE_H - 3.5 * cm, id="body"
    )

    doc.addPageTemplates(
        [
            PageTemplate(id="Cover", frames=[cover_frame]),
            PageTemplate(id="Body", frames=[body_frame]),
        ]
    )

    story: list = []

    # ── Cover page ─────────────────────────────────────────────────────────────
    story.extend(
        _cover_elements(
            daerah=daerah,
            tanggal=tanggal,
            total=len(data),
            dengan_rating=dengan_rating,
            dengan_telepon=dengan_telepon,
            styles=styles,
        )
    )

    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # ── Data table (may span multiple pages) ──────────────────────────────────
    if data:
        story.extend(_data_table_elements(data, styles))
    else:
        story.append(
            Paragraph(
                "Tidak ada data kosan yang berhasil di-scrape.",
                styles["body"],
            )
        )

    doc.build(story)
    return filename
