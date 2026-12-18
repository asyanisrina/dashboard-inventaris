# 🛒 Dashboard Inventaris Toko Anugrah

Dashboard Streamlit untuk memantau inventaris ATK dan seragam sekolah Toko Anugrah. Dashboard ini bagian dari proyek **Retail Copilot** (Capstone ASAH 2026, jalur Data Science).

## Fitur

Dashboard punya 5 tab. Filter di sidebar berlaku ke tab 1-4.

| Tab | Isi |
|---|---|
| **Ringkasan** | KPI (produk, varian, varian kosong di toko, median harga), status stok per sumber, varian per kategori, distribusi harga, daftar varian kosong |
| **Stok** | Persentase varian kosong dan total unit per kategori, varian kosong di semua lokasi, seragam yang kosong di toko tapi ada di rumah |
| **Harga** | Boxplot per kategori, ringkasan harga, 10 varian termahal dan termurah |
| **Katalog Produk** | Tabel produk, detail varian per produk, unduh CSV |
| **Kualitas Data** | Pemeriksaan ID, duplikasi, missing value, dan nilai stok atau harga tidak valid |

**Filter sidebar:** jenis produk, kategori, rentang harga, sumber stok, status stok, dan pencarian (mendukung sinonim ATK, mis. "eraser" menemukan Penghapus).

## Struktur Repo

```
├── app.py
├── requirements.txt
├── README.md
└── data/
    ├── seragam_cleaned.csv
    └── atk_cleaned.csv
```

## Data

Data berasal dari hasil cleaning notebook *Retail Copilot – Inventory Data Analysis & Preprocessing*.

| Dataset | Baris (varian) | Produk | Kolom stok |
|---|---|---|---|
| SERAGAM | 672 | 44 | `stock_home` (rumah), `stock_store` (toko) |
| ATK | 128 | 47 | `stock_inv` (etalase), `stock_store` (toko) |

**Aturan perhitungan stok:**
- Stok toko seragam = `stock_store`.
- Stok toko ATK = `stock_inv` (etalase) + `stock_store`, karena keduanya berada di toko. Asumsinya, keduanya hitungan terpisah dan tidak saling tumpang tindih.
- Stok rumah (`stock_home`) hanya ada untuk seragam dan tidak dijumlahkan dengan stok toko.
- Status stok hanya **Tersedia** (jumlah > 0) dan **Kosong** (jumlah = 0). Belum ada status *low stock* karena batas minimum belum ditetapkan pemilik toko.
- Dashboard tidak menyimpulkan produk terlaris atau kebutuhan restock, karena data hanya berupa snapshot stok.

## Menjalankan Secara Lokal

Butuh Python 3.9 atau lebih baru.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Dashboard terbuka di `http://localhost:8501`.

## Deploy ke Streamlit Cloud

1. Push repo ini ke GitHub.
2. Buka [share.streamlit.io](https://share.streamlit.io) dan login dengan GitHub.
3. Klik **Create app**, lalu pilih repo dan branch `main`.
4. Isi **Main file path** dengan lokasi `app.py` (mis. `app.py`, atau `retail_dashboards/app.py` jika berada di subfolder).
5. Klik **Deploy**.

## Memperbarui Data

Ganti file CSV di folder `data/` dengan versi terbaru (nama dan kolom harus sama), lalu commit. Streamlit Cloud akan memperbarui dashboard otomatis. Jika belum berubah, pilih **Manage app → Reboot app**.

## Teknologi

Python, Streamlit, Pandas, Plotly.
