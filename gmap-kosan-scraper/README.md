# 🏘 gmap-kosan-scraper

> Aplikasi scraping data kosan dari Google Maps — menghasilkan laporan PDF profesional, Excel, JSON, dan CSV secara otomatis.

---

## ✨ Fitur

| Fitur | Detail |
|-------|--------|
| 🔍 **Pencarian cerdas** | 8 variasi query otomatis (kosan, rumah kos, boarding house, …) |
| 🛡 **Anti-detection** | Random delay, user-agent rotation, navigator.webdriver spoofing |
| 📋 **Data lengkap** | Nama, alamat, telepon, WhatsApp, rating, ulasan, tipe, harga, URL |
| 📄 **PDF profesional** | Cover page, statistik, tabel responsif, footer otomatis |
| 📊 **Excel (.xlsx)** | Header berwarna, lebar kolom otomatis |
| 🗄 **JSON & CSV** | Format mentah untuk integrasi lebih lanjut |
| 🖥 **CLI interaktif** | Sambutan ramah, preview hasil, progress bar |

---

## 📁 Struktur Proyek

```
gmap-kosan-scraper/
├── app.py                  # Entry point CLI
├── requirements.txt        # Dependencies Python
├── README.md
├── data/
│   ├── raw/                # JSON, Excel, CSV hasil scraping
│   └── reports/            # Laporan PDF
└── src/
    ├── __init__.py
    ├── config.py           # Konstanta & konfigurasi global
    ├── models.py           # Dataclass KosanData
    ├── utils.py            # Helper: delay, telepon, harga, tipe kos
    ├── search_queries.py   # Generator query Google Maps
    ├── scraper_playwright.py  # Playwright scraper utama
    ├── parser.py           # DOM parser → KosanData
    ├── exporter.py         # Ekspor JSON / Excel / CSV
    └── report_pdf.py       # Generator laporan PDF
```

---

## 🚀 Instalasi

### Prasyarat

- Python ≥ 3.10
- pip (atau `uv` / `pipenv`)

### Langkah

```bash
# 1. Clone repositori
git clone https://github.com/rYmS26/scrap-kost.git
cd scrap-kost/gmap-kosan-scraper

# 2. Buat dan aktifkan virtual environment (opsional tapi dianjurkan)
python -m venv .venv
source .venv/bin/activate       # Linux / macOS
.venv\Scripts\activate          # Windows

# 3. Install dependencies Python
pip install -r requirements.txt

# 4. Install browser Chromium untuk Playwright
playwright install chromium
```

---

## 🎯 Penggunaan

### Mode Interaktif (Dianjurkan)

```bash
python app.py
```

Aplikasi akan menyambut Anda dan meminta nama daerah:

```
🏘  Daerah mana yang ingin Anda cari kosannya?
   (Contoh: Pawindan Ciamis, Kota Banjar, Bandung Utara)
   ❯ Pawindan Ciamis
```

### Mode CLI Penuh

```bash
# Cari kosan di Kota Banjar, maksimal 40 hasil
python app.py --daerah "Kota Banjar" --max 40

# Tampilkan jendela browser (debug mode)
python app.py --daerah "Bandung Utara" --no-headless

# Lihat semua opsi
python app.py --help
```

---

## 📤 Output

Setelah selesai, empat file dibuat secara otomatis:

```
data/
├── raw/
│   ├── kosan_pawindan_ciamis_20240610_143022.json
│   ├── kosan_pawindan_ciamis_20240610_143022.xlsx
│   └── kosan_pawindan_ciamis_20240610_143022.csv
└── reports/
    └── laporan_kosan_pawindan_ciamis_20240610_143022.pdf
```

### Kolom Data

| Kolom | Keterangan |
|-------|-----------|
| `nama` | Nama kosan / kos |
| `alamat` | Alamat lengkap |
| `telepon` | Nomor telepon (+62…) |
| `whatsapp` | Link `wa.me/…` siap klik |
| `rating` | Nilai rating (0–5) |
| `jumlah_ulasan` | Jumlah ulasan Google |
| `tipe_kos` | putra / putri / campur |
| `estimasi_harga` | Harga jika tertera di deskripsi |
| `gmaps_url` | URL Google Maps |
| `daerah` | Daerah yang dicari |
| `query_asal` | Query yang menemukan listing ini |
| `tanggal_scrape` | Timestamp scraping |

---

## ⚙️ Konfigurasi

Edit `src/config.py` untuk menyesuaikan:

```python
HEADLESS = True          # False → tampilkan browser
MAX_RESULTS = 60         # Cap total hasil per sesi
MIN_DELAY = 1.5          # Delay minimum antar aksi (detik)
MAX_DELAY = 4.0          # Delay maksimum
MAX_SCROLL_ATTEMPTS = 15 # Batas scroll halaman hasil
```

Untuk menambah variasi query, edit `QUERY_TEMPLATES` di `src/config.py`:

```python
QUERY_TEMPLATES = [
    "kosan {daerah}",
    "rumah kos {daerah}",
    ...
]
```

---

## 🛡 Anti-Detection

Teknik yang diterapkan:

- **User-agent rotation** – memilih secara acak dari 5 user-agent Chrome/Firefox/Edge terkini
- **Random delay** – jeda acak 1,5–4 detik antar aksi
- **navigator.webdriver override** – menyembunyikan flag otomasi Playwright
- **Locale & timezone spoofing** – `id-ID` / `Asia/Jakarta`
- **Resource blocking** – gambar, font, media diblokir untuk mempercepat
- **Headless Chromium** – argumen anti-fingerprint aktif

---

## 🔄 Fallback

Jika scraping diblokir:

1. Coba ulang dengan flag `--no-headless` untuk memverifikasi secara visual
2. Kurangi `MAX_RESULTS` dan tingkatkan nilai `MIN_DELAY` / `MAX_DELAY` di `config.py`
3. Gunakan VPN atau rotasi IP
4. Coba jalankan di waktu berbeda (Google Maps memiliki rate-limit berdasarkan IP)

---

## 📦 Dependencies

| Library | Kegunaan |
|---------|---------|
| `playwright` | Browser automation (scraping) |
| `pandas` | DataFrame & ekspor data |
| `openpyxl` | Format Excel (.xlsx) |
| `reportlab` | Pembuatan PDF |
| `rich` | Terminal UI yang cantik |
| `fake-useragent` | Pool user-agent (opsional) |
| `python-dotenv` | Variabel environment (opsional) |

---

## 📝 Lisensi

MIT © 2024 — bebas digunakan dan dimodifikasi.

---

> **Catatan**: Aplikasi ini hanya untuk keperluan riset dan edukasi. Perhatikan [Terms of Service Google Maps](https://maps.google.com/help/terms_maps/) sebelum penggunaan komersial.
