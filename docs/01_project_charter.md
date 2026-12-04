# Piagam Proyek Akhir — Olist Delivery Analytics

**Judul:** Analisis Big Data untuk Identifikasi Faktor dan Prediksi Risiko Keterlambatan Pengiriman pada Marketplace Olist Menggunakan Apache Spark
**Penulis:** Shalwa Nafiisa Yusri (Project Manager & Data Architect)

## 1. Masalah Bisnis
Data historis pengiriman Olist tersebar di sembilan tabel relasional, sehingga perlu diintegrasikan untuk melihat di mana, kapan, dan pada pesanan seperti apa keterlambatan terjadi. Keterlambatan juga baru terlihat setelah melewati tanggal estimasi, sehingga diperlukan perkiraan risiko sebelum paket diserahkan ke mitra logistik.

## 2. Domain Organisasi
Retail / e-commerce: marketplace multi-penjual.

## 3. Sumber Data dan Cara Perolehan
- Brazilian E-Commerce Public Dataset by Olist, 9 berkas CSV, sekitar 100 ribu pesanan, 2016–2018.
- https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (lisensi CC BY-NC-SA 4.0).
- Akuisisi batch: unduh ZIP dari Kaggle, ekstrak ke `data/raw/`.

## 4. Rancangan Alur Data
9 CSV → ingest PySpark → Parquet → agregasi item dan pembayaran per `order_id` → fact table (1 baris per pesanan) → analisis agregat dan model Spark MLlib → dashboard Streamlit.

Ulasan dipisahkan dari fact table untuk mencegah kebocoran data. Tabel geolocation di-ingest tetapi belum dipakai pada join. Diagram: `docs/architecture.png`.

## 5. Luaran
- Pipeline PySpark dari CSV mentah sampai dashboard.
- Model Logistic Regression untuk prediksi `is_late`, dengan Random Forest sebagai pembanding.
- Dashboard Streamlit dan simulasi prediksi.
- Laporan akhir beserta artefaknya.

**Ukuran keberhasilan:** F1, precision, recall, dan PR-AUC kelas terlambat dibandingkan terhadap baseline. Tidak ditetapkan target angka di muka.

## 6. Jadwal
| Fase | Fokus |
|---|---|
| 1 | Fondasi data |
| 2 | Pipeline dan analisis |
| 3 | Model dan rancangan real-time |
| 4 | Evaluasi, dashboard, etika |
| 5 | Laporan dan presentasi |

## 7. Pembagian Peran
| Anggota | Peran | Artefak |
|---|---|---|
| Shalwa Nafiisa Yusri | Project Manager & Data Architect | 1, 7, 9, 10 |
| Syarifah Munibah Arifah Rajiyah | Data Engineer | 2, 3, 4, benchmark |
| Syafira Aulianisa | Data Analyst / ML Engineer | 5, 6, 8 |

## 8. Justifikasi Big Data
Aspek utama proyek adalah *variety*: sembilan tabel relasional dengan total sekitar 1,5 juta baris, diolah dengan Spark dan MLlib.

**Bukti benchmark** (`benchmarks/pandas_vs_spark.md`), join 5 tabel menghasilkan 112.372 baris:

| Alat | Waktu | Hasil |
|---|---:|---|
| pandas | 1,63 detik (memori 243 MB) | Sukses |
| Spark (local) | 6,17 detik | Sukses |

Pada skala ini pandas lebih cepat sekitar 3,8 kali. Spark dipilih untuk kesiapan skala yang lebih besar; manfaat tersebut belum dibuktikan oleh benchmark ini.
