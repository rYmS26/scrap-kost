"""
gmap-kosan-scraper – Interactive CLI application
================================================

Scrapes kosan / boarding-house listings from Google Maps for a given region
and produces:
  • JSON  – raw data (data/raw/)
  • Excel – formatted spreadsheet (data/raw/)
  • CSV   – lightweight flat file (data/raw/)
  • PDF   – professional report with cover page (data/reports/)

Usage
─────
  python app.py
  python app.py --daerah "Pawindan Ciamis" --max 40
  python app.py --daerah "Kota Banjar" --no-headless   # show browser window
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from rich import print as rprint
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.rule import Rule
from rich.table import Table as RichTable

# Ensure the src package is importable even when running from the project root
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.config import MAX_RESULTS, REPORTS_DIR, RAW_DIR
from src.exporter import save_csv, save_excel, save_json, to_dataframe
from src.report_pdf import generate_pdf
from src.scraper_playwright import scrape_kosan
from src.search_queries import generate_queries

console = Console()


# ── Banner ─────────────────────────────────────────────────────────────────────

def _print_banner() -> None:
    banner = """
[bold blue] ██████╗ ███╗   ███╗ █████╗ ██████╗ [/bold blue][bold green]██╗  ██╗ ██████╗ ███████╗ █████╗ ███╗  ██╗[/bold green]
[bold blue]██╔════╝ ████╗ ████║██╔══██╗██╔══██╗[/bold blue][bold green]██║ ██╔╝██╔═══██╗██╔════╝██╔══██╗████╗ ██║[/bold green]
[bold blue]██║  ███╗██╔████╔██║███████║██████╔╝[/bold blue][bold green]█████╔╝ ██║   ██║███████╗███████║██╔██╗██║[/bold green]
[bold blue]██║   ██║██║╚██╔╝██║██╔══██║██╔═══╝ [/bold blue][bold green]██╔═██╗ ██║   ██║╚════██║██╔══██║██║╚████║[/bold green]
[bold blue]╚██████╔╝██║ ╚═╝ ██║██║  ██║██║     [/bold blue][bold green]██║  ██╗╚██████╔╝███████║██║  ██║██║ ╚███║[/bold green]
[bold blue] ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝     [/bold blue][bold green]╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝[/bold green]
"""
    console.print(banner)
    console.print(
        Panel(
            "[bold]Selamat datang di[/bold] [blue]gmap-kosan-scraper[/blue]!\n"
            "Aplikasi pengambilan data kosan dari Google Maps secara otomatis.\n\n"
            "[dim]Versi 1.0.0  |  Python ≥ 3.10  |  Powered by Playwright[/dim]",
            border_style="blue",
            padding=(1, 4),
        )
    )


# ── Interactive region prompt ──────────────────────────────────────────────────

def _ask_region() -> str:
    console.print()
    region = Prompt.ask(
        "[bold cyan]🏘  Daerah mana yang ingin Anda cari kosannya?[/bold cyan]\n"
        "   [dim](Contoh: Pawindan Ciamis, Kota Banjar, Bandung Utara)[/dim]\n"
        "   [green]❯[/green]"
    ).strip()
    if not region:
        console.print("[red]Input daerah tidak boleh kosong.[/red]")
        sys.exit(1)
    return region


# ── Preview table ──────────────────────────────────────────────────────────────

def _show_preview(data, limit: int = 10) -> None:
    tbl = RichTable(
        title=f"Preview {min(len(data), limit)} dari {len(data)} hasil",
        border_style="blue",
        show_lines=True,
        header_style="bold white on blue",
    )
    tbl.add_column("#", justify="right", style="dim", width=4)
    tbl.add_column("Nama Kos", min_width=20)
    tbl.add_column("Alamat", min_width=25)
    tbl.add_column("Telepon", min_width=14)
    tbl.add_column("Rating", justify="center", width=8)
    tbl.add_column("Tipe", justify="center", width=8)
    tbl.add_column("Est. Harga", min_width=14)

    for i, k in enumerate(data[:limit], start=1):
        rating_str = (
            f"[yellow]{k.rating}⭐[/yellow]" if k.rating else "[dim]-[/dim]"
        )
        tbl.add_row(
            str(i),
            k.nama or "-",
            (k.alamat or "-")[:40],
            k.telepon or "-",
            rating_str,
            (k.tipe_kos or "-").capitalize(),
            k.estimasi_harga or "-",
        )

    console.print(tbl)


# ── Main workflow ──────────────────────────────────────────────────────────────

async def _run(daerah: str, max_results: int, headless: bool) -> None:
    queries = generate_queries(daerah)

    console.print()
    console.print(Rule("[bold blue]Query Pencarian[/bold blue]"))
    for i, q in enumerate(queries, 1):
        console.print(f"  {i}. [cyan]{q}[/cyan]")

    console.print()
    console.print(Rule("[bold blue]Memulai Scraping[/bold blue]"))

    data = await scrape_kosan(
        daerah=daerah,
        queries=queries,
        max_results=max_results,
        headless=headless,
    )

    if not data:
        console.print(
            "\n[bold red]⚠ Tidak ada data yang berhasil di-scrape.[/bold red]\n"
            "Kemungkinan penyebab:\n"
            "  • Google Maps memblokir permintaan (coba ulang beberapa saat)\n"
            "  • Daerah tidak ditemukan di Google Maps\n"
            "  • Koneksi internet bermasalah\n"
        )
        sys.exit(0)

    console.print()
    _show_preview(data)

    # ── Save outputs ───────────────────────────────────────────────────────────
    console.print()
    console.print(Rule("[bold blue]Menyimpan Data[/bold blue]"))

    json_path = save_json(data, daerah)
    console.print(f"  [green]✓[/green] JSON   → {json_path}")

    xlsx_path = save_excel(data, daerah)
    console.print(f"  [green]✓[/green] Excel  → {xlsx_path}")

    csv_path = save_csv(data, daerah)
    console.print(f"  [green]✓[/green] CSV    → {csv_path}")

    pdf_path = generate_pdf(data, daerah)
    console.print(f"  [green]✓[/green] PDF    → {pdf_path}")

    # ── Summary ────────────────────────────────────────────────────────────────
    console.print()
    console.print(
        Panel(
            f"[bold green]✅ Selesai![/bold green]\n\n"
            f"  📦 Total kosan ditemukan : [bold]{len(data)}[/bold]\n"
            f"  📂 Raw data              : [dim]{RAW_DIR}[/dim]\n"
            f"  📄 PDF laporan           : [dim]{pdf_path}[/dim]",
            title="[bold]Ringkasan",
            border_style="green",
            padding=(1, 4),
        )
    )


# ── CLI entrypoint ─────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape data kosan dari Google Maps dan ekspor ke PDF/Excel/JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--daerah",
        type=str,
        default=None,
        help="Daerah yang ingin dicari (lewati prompt interaktif).",
    )
    parser.add_argument(
        "--max",
        type=int,
        default=MAX_RESULTS,
        dest="max_results",
        help=f"Maksimum jumlah hasil (default: {MAX_RESULTS}).",
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        default=False,
        dest="no_headless",
        help="Tampilkan jendela browser (berguna untuk debugging).",
    )

    args = parser.parse_args()

    _print_banner()

    daerah = args.daerah or _ask_region()
    headless = not args.no_headless

    console.print(
        f"\n[bold]Mencari kosan di:[/bold] [cyan]{daerah}[/cyan]  "
        f"[dim](max {args.max_results} hasil)[/dim]"
    )

    asyncio.run(_run(daerah=daerah, max_results=args.max_results, headless=headless))


if __name__ == "__main__":
    main()
