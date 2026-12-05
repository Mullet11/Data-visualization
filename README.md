# Siapa yang Masuk Kamar Operasi?

Dashboard interaktif register pasien Kamar Operasi RS Ansari Saleh Banjarmasin, Januari–Oktober 2026 (3.077 operasi).
Proyek UAS Visualisasi Data, Muhammad Rakha' Athallah (2410817310002), Universitas Lambung Mangkurat.

![Dashboard](screenshots/dashboard_main.png)

## Lima insight utama

| No | Insight | Angka kunci |
|---|---|---|
| 1 | Ginjal, "pelanggan tetap" kamar operasi | Batu saluran kemih 26% operasi, 7,7× rata-rata jenis lain; 1 dari 10 operasi hanya untuk melepas selang |
| 2 | Batu ginjal bukan cuma urusan pria | Operasi nomor 1 pada pria (32%) dan wanita (24%), gap hanya 8 poin |
| 3 | Hernia milik pria, batu empedu dan benjolan milik wanita | Hernia 96% pria (43 poin di atas rata-rata 53%); benjolan 68% wanita |
| 4 | Katarak tidak pilih kasih, tetapi bisa ditunda | Pria 218 vs wanita 230; 49% dikerjakan hari Selasa; Maret turun 58% |
| 5 | Dua dari tiga pasien tetap sadar | 66,5% tanpa bius total; lansia 80% vs anak 10% |

Setiap insight ditulis dengan pola WHAT → WHY → SO WHAT → NOW WHAT dan ditampilkan langsung di dashboard
(kotak Key insight dan Attention, callout di bawah grafik, anotasi, kartu insight dengan rekomendasi, dan tab Insight lengkap).

## Menjalankan dashboard

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Struktur repository

```
app.py                     dashboard Streamlit
assets/style.css           tampilan dashboard
src/categories.py          aturan pengelompokan jenis operasi dan jenis kelamin
src/cleaning.py            pembersihan dan anonimisasi data mentah
src/dataset.py             lokasi data dan konstanta
src/insights.py            perhitungan angka dan teks 5 insight
src/charts.py              grafik Plotly
src/formatting.py          format angka Indonesia
src/export_charts.py       ekspor grafik insight ke PNG
data/                      data bersih teranonimkan dan log pembersihan
output/charts/             grafik insight (PNG) untuk laporan dan poster
screenshots/               tangkapan layar dashboard
```

## Data

`data/surgery_register_2026_clean.csv` adalah hasil `src/cleaning.py` dari register asli. Nama pasien, nomor rekam medis,
diagnosis, dan nama tenaga medis sudah dibuang. File Excel mentah tidak disertakan di repository ini.

Membuat ulang data bersih (membutuhkan file register asli):

```bash
python src/cleaning.py "path/ke/REGISTER 2026 PASIEN.xlsx"
```

Mencetak semua angka insight:

```bash
python src/insights.py
```

Mengekspor grafik insight ke PNG (membutuhkan `pip install kaleido`):

```bash
python src/export_charts.py
```

## Catatan

- Jenis kelamin diambil dari sapaan: TN = pria, NY = wanita. Pasien anak (AN) tidak dicatat jenis kelaminnya.
- Jenis penyakit dikelompokkan dari teks tindakan dengan aturan di `src/categories.py`.
- Bagian WHY pada insight adalah dugaan; register tidak mencatat penyebab secara langsung.
