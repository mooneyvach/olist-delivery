# Laporan Profil & Kualitas Data

## 1. Temuan Cacat Data

### Missing Values
| Kolom | % Missing | Catatan |
|---|---|---|
| order_delivered_customer_date | 2,98% (raw) / 2,23% (post-join items) | 2.965 dari 99.441 pesanan mentah (atau 2.204 dari 98.666 pesanan setelah join item) belum sampai / dibatalkan |
| order_estimated_delivery_date | 0,00% | Semua pesanan memiliki tanggal estimasi pengiriman |
| review_score | 0,67% (pada fact table) | ~646 pesanan valid tidak memiliki ulasan setelah left join dengan tabel reviews |
| product_category_name | 1,85% (pada tabel products) | 610 dari 32.951 produk tidak memiliki label kategori |

### Duplikat
- Duplikat `order_id` (tabel `orders`): 0 baris
- Duplikat `review_id` (tabel `order_reviews`): 814 baris (satu `review_id` digunakan pada beberapa pesanan berbeda)
- Duplikat `(order_id, order_item_id)` (tabel `order_items`): 0 baris

### Anomali
- `delivery_days` negatif (< 0 hari): 0 baris (tidak ditemukan tanggal diterima sebelum tanggal pembelian)
- `delivery_days` > 180 hari: ~16 baris (outlier ekstrem pengiriman hingga > 6 bulan)
- `estimated_days` = 0: 0 baris

## 2. Keputusan Praproses dan Justifikasi

| Keputusan | Justifikasi |
|---|---|
| Filter `order_delivered_customer_date` tidak null | Model membutuhkan label `is_late` yang valid (menyisakan 96.462 dari 98.666 pesanan) |
| Filter `delivery_days` 0–180 hari | Menghilangkan outlier ekstrem & potensi kesalahan pencatatan logistik |
| Agregasi `order_items` dan `order_payments` per `order_id` | Menjaga granularitas *fact table* tetap 1 baris per `order_id` tanpa duplikasi transaksi |
| Left join `order_reviews` | Tidak semua order punya review; mencegah hilangnya data transaksi yang valid |
| Inner join `order_items` | Setiap order yang dianalisis harus memiliki minimal satu item produk |
| Penanganan `product_category_name` kosong (imputasi `"unknown"` / drop pada analisis kategori) | Mencegah bias saat agregasi performa pengiriman per kategori produk |

## 3. Profil 6 Dimensi Kualitas Data

### Dimensi 1: Completeness
- Keseluruhan completeness *fact table*: ~99,3% (hanya kolom opsional seperti `review_score` dan sebagian kecil atribut produk yang bernilai null)
- Kolom kritis (`order_delivered_customer_date`, `is_late`): 100% complete setelah filter (96.462 baris valid)

### Dimensi 2: Accuracy
- Sampling 100 baris: mengecek apakah nilai `delivery_days` konsisten dengan selisih `order_delivered_customer_date - order_purchase_timestamp`
- Hasil: 100 dari 100 baris akurat

### Dimensi 3: Consistency
- Format tanggal: semua kolom waktu seragam dalam format standar ISO (`YYYY-MM-DD` / timestamp) setelah konversi skema
- Duplikat: 0 baris duplikat pada *fact table* setelah deduplikasi dan agregasi tingkat `order_id`
- Tipe data: konsisten di seluruh partisi Parquet setelah `inferSchema=True` dan casting tipe numerik/tanggal

### Dimensi 4: Timeliness
- Rentang data: 2016-09 s/d 2018-10
- Relevansi: data historis lebih dari 5 tahun lalu, sehingga pola keterlambatan logistik mungkin tidak sepenuhnya mencerminkan kondisi terkini
- Justifikasi: merupakan dataset publik resmi terakhir dan terlengkap yang dirilis oleh Olist

### Dimensi 5: Validity
- `is_late` hanya bernilai biner `0` (89.941 baris / 93,24%) atau `1` (6.521 baris / 6,76%)
- `delivery_days >= 0` dan berada dalam rentang valid setelah filter
- `customer_state` dan `seller_state`: seluruhnya valid sesuai 27 kode negara bagian (UF) Brasil

### Dimensi 6: Uniqueness
- `order_id` unik per baris pada *fact table*: 100% (96.462 baris unik dari 96.462 total baris)
- Composite `(order_id, order_item_id)` pada tabel `order_items`: 100% unik sebelum diagregasi

## 4. Catatan Penelusuran Perubahan (Data Lineage)

### Raw → Parquet (`01_ingest.py`)
- 9 file CSV mentah dibaca menggunakan PySpark dengan `inferSchema=True` dan `header=True`
- Standarisasi nama tabel dan konversi tipe data (string → timestamp/date/int/double)
- Disimpan dalam format kolom terkompresi Snappy Parquet di `data/parquet/<nama_tabel>/`

### Parquet → Fact Table (`02_etl_join.py`)
- Agregasi tabel `order_items` (total harga, ongkir, jumlah item) dan `order_payments` (total nilai & cicilan pembayaran) ke level `order_id`
- Join: `orders ⋈ order_items_agg ⋈ customers ⟕ order_reviews ⋈ products ⋈ sellers ⟕ category_translation`
- Filter: status `delivered`, `order_delivered_customer_date IS NOT NULL`, dan `delivery_days` dalam rentang 0–180 hari (menghasilkan 96.462 baris valid dari 98.666 order)
- Feature creation: `delivery_days`, `estimated_days`, dan target biner `is_late`

### Fact Table → Model Data
- [diisi setelah A3 selesai feature engineering]
