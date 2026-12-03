# Laporan EDA & Hipotesis

## 1. Statistik Deskriptif

### Total Data
- Total order: 96.462 order valid (`delivered` & berlabel) dari total 98.666 order (99.441 order mentah)
- Total order items: 112.650 baris (112.372 baris pada hasil 5-way join)
- Rentang tanggal: 2016-09 s/d 2018-10

### Distribusi is_late
- Late (`1`): 6.521 (6,76%)
- On-time (`0`): 89.941 (93,24%)
- Kesimpulan: kelas sangat tidak seimbang (~1:14) → metrik evaluasi harus menggunakan **F1-Score / PR-AUC / Recall**, bukan *accuracy* (karena model naif yang menebak semua tepat waktu sudah mendapat akurasi 93,24%).

### Delivery Days
- Mean: ~12,5 hari
- Median: ~10 hari
- Max: ~209 hari *(atau maks. 180 hari jika batas outlier 0–180 hari diterapkan)*

### Top 5 State by Order
1. SP: ~40.495 order (~42,0%)
2. RJ: ~12.350 order (~12,8%)
3. MG: ~11.354 order (~11,8%)
4. RS: ~5.345 order (~5,5%)
5. PR: ~4.923 order (~5,1%)

### Top 5 Kategori by Order
1. `bed_bath_table`: ~9.272 order
2. `health_beauty`: ~8.647 order
3. `sports_leisure`: ~7.530 order
4. `computers_accessories`: ~6.530 order
5. `furniture_decor`: ~6.307 order

## 2. Hipotesis Analisis

### H1: State luar São Paulo memiliki lateness rate ≥2x SP
- Alasan: mayoritas *seller* Olist terpusat di São Paulo (SP), sehingga pengiriman ke luar SP menempuh jarak logistik lebih jauh dengan infrastruktur transportasi yang bervariasi.
- Uji: bandingkan `lateness_rate` pelanggan di SP vs rata-rata `lateness_rate` seluruh *state* di luar SP.

### H2: Kategori furniture/oversized memiliki lateness rate lebih tinggi
- Alasan: produk berdimensi besar dan berat memiliki kompleksitas pengemasan, penanganan, serta keterbatasan armada kargo dibandingkan paket reguler.
- Kategori target: `furniture_decor`, `office_furniture`
- Uji: bandingkan `lateness_rate` kategori target tersebut terhadap rata-rata `lateness_rate` keseluruhan (6,76%).

### H3: Paket terlambat memiliki review score ≥1.0 poin lebih rendah
- Alasan: keterlambatan pengiriman melewati estimasi merusak ekspektasi dan pengalaman pelanggan secara langsung.
- Uji: bandingkan rata-rata `review_score` pesanan *on-time* (`is_late = 0`) vs *late* (`is_late = 1`).

## 3. Hasil Uji Hipotesis

### H1: State luar São Paulo memiliki lateness rate ≥2x SP

- Lateness rate SP: **4,49%**.
- Rata-rata lateness rate 26 state di luar SP: **9,22%**.
- Rasio: 9,22% / 4,49% = **2,05x**.
- **Hasil: TERIMA** — rata-rata lateness rate per state di luar São Paulo mencapai sekitar 2,05 kali lateness rate São Paulo.

Catatan: Perhitungan menggunakan rata-rata aritmetika dari lateness rate masing-masing state. Apabila dihitung berdasarkan volume pesanan (rata-rata berbobot), lateness rate di luar SP adalah 8,40% atau sekitar 1,87 kali SP.

### H2: Kategori furniture/oversized memiliki lateness rate lebih tinggi

- Lateness rate `furniture_decor`: **7,18%**.
- Lateness rate `office_furniture`: **7,98%**.
- Rata-rata lateness rate keseluruhan: **6,76%**.
- Lateness rate gabungan kedua kategori (berdasarkan jumlah pesanan): **7,31%**.
- **Hasil: TERIMA** — kedua kategori target memiliki lateness rate lebih tinggi daripada rata-rata keseluruhan. Temuan ini menunjukkan bahwa kategori furniture memiliki risiko keterlambatan yang relatif lebih tinggi dalam dataset.

### H3: Paket terlambat memiliki review score ≥1.0 poin lebih rendah

- Rata-rata review pesanan on-time: **4,29**.
- Rata-rata review pesanan late: **2,27**.
- Selisih: 4,29 - 2,27 = **2,02 poin**.
- **Hasil: TERIMA** — pesanan yang mengalami keterlambatan memiliki rata-rata review score 2,02 poin lebih rendah daripada pesanan tepat waktu.

Catatan: Analisis review menggunakan inner join antara fact table dan tabel reviews, sehingga hanya pesanan yang memiliki review yang dihitung.

### Kesimpulan Pengujian Hipotesis

Berdasarkan analisis deskriptif terhadap data Olist, ketiga hipotesis memperoleh hasil TERIMA. Wilayah di luar São Paulo menunjukkan rata-rata lateness rate lebih tinggi, kategori furniture memiliki lateness rate di atas rata-rata keseluruhan, dan pesanan terlambat memiliki review score yang lebih rendah. Temuan tersebut dapat menjadi dasar rekomendasi perbaikan logistik dan pemantauan pesanan berisiko.
