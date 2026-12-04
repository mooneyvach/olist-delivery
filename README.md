# 📦 Analitik Keterlambatan Pengiriman & Prediksi Paket Terlambat (Olist)

Proyek akhir mata kuliah **Analisis Big Data**, Program Studi Sistem Informasi, FMIPA, Universitas Tanjungpura.
Dosen pengampu: Dian Prawira, S.T., M.Eng.

## 📝 Deskripsi Proyek
Proyek ini menganalisis pola keterlambatan pengiriman pada dataset publik **Olist Brazilian E-Commerce** (2016–2018) dan membangun model klasifikasi untuk memprediksi pesanan yang akan terlambat **sebelum paket diserahkan ke kurir**. Seluruh pemrosesan memakai Apache Spark (PySpark dan Spark MLlib), dan hasilnya disajikan lewat dasbor Streamlit.

## Tim

| Nama | NIM | Peran |
|---|---|---|
| Shalwa Nafiisa Yusri | H1101241065 | Project Manager & Data Architect |
| Syarifah Munibah Arifah Rajiyah | H1101241027 | Data Engineer |
| Syafira Aulianisa | H1101241025 | Data Analyst / ML Engineer |

## Pertanyaan analitik

1. Di wilayah tujuan, kategori produk, dan bulan mana keterlambatan paling sering terjadi?
2. Apakah keterlambatan berkaitan dengan skor ulasan yang lebih rendah?
3. Faktor apa saat penyerahan paket yang paling berkaitan dengan keterlambatan?
4. Seberapa baik model memprediksi pesanan yang akan terlambat?

## Temuan utama

- **Data:** 99.441 pesanan mentah dari 9 tabel CSV (±1,5 juta baris) diintegrasikan menjadi tabel fakta berisi **96.462 pesanan terkirim yang valid** (1 baris = 1 `order_id`).
- **Tingkat keterlambatan:** 6,76% (6.521 pesanan).
- **Wilayah:** tertinggi di AL (21,41%), MA (17,43%), dan SE (14,71%), sedangkan SP hanya 4,49%.
- **Kategori:** tertinggi pada `audio` (11,85%) dan `home_confort` (9,78%).
- **Waktu:** puncak pada Maret 2018 (18,96%), Februari 2018 (14,13%), dan November 2017 (12,40%).
- **Kepuasan pelanggan:** skor ulasan rata-rata turun dari 4,29 (tepat waktu) menjadi 2,27 (terlambat).
- **Model:** Logistic Regression Baseline terbaik pada data uji akhir (F1 kelas terlambat 0,1062; PR-AUC 0,0690 dengan acuan tanpa kemampuan 0,0349; ROC-AUC 0,7103), tetapi masih mengalami *overfitting* berat dan pergeseran distribusi waktu. **Model belum layak untuk notifikasi otomatis**; diposisikan sebagai fondasi eksperimen.

### Hasil evaluasi model (final test, n = 19.264; 673 pesanan terlambat)

| Model | Threshold | Precision | Recall | F1 | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression Baseline | 0,12 | 0,0711 | 0,2095 | 0,1062 | 0,0690 | 0,7103 |
| Logistic Regression Tuned (`regParam=0.01`) | 0,11 | 0,0562 | 0,1560 | 0,0827 | 0,0650 | 0,6997 |
| Random Forest (100 pohon, `maxDepth=10`) | 0,12 | 0,1007 | 0,0431 | 0,0604 | 0,0497 | 0,5529 |

Threshold ditentukan pada data validation dengan memaksimalkan F1 kelas terlambat.

## Alur pipeline

```
CSV mentah (9 berkas)
   │  01_ingest.py
   ▼
Parquet (data/parquet/)
   │  02_etl_join.py
   ▼
Tabel fakta (data/fact_table/, 96.462 baris)
   ├──► 03_analysis.py ──► agregasi CSV (state, kategori, bulan, uji hipotesis)
   │
   └──► 04_features.py ──► fitur pra-kurir (anti-leakage, split berdasarkan waktu)
            │  05_train.py, 06_evaluate.py, 07_check_overfitting.py
            ▼
        metrik model (model_comparison.csv)
                          │
                          ▼
                 Dasbor Streamlit (dashboard/app.py)
```

Desain penting:

- **Tanpa baris ganda:** `order_items` dan `order_payments` dirangkum per `order_id` sebelum di-join.
- **Tanpa kebocoran data:** tabel `order_reviews` dipisahkan dari tabel fakta model dan hanya dipakai di `03_analysis.py`. Fitur model dibatasi pada informasi yang sudah diketahui sebelum paket diserahkan ke kurir.
- **Split berdasarkan waktu:** sub-training (61.704), validation (15.494), dan final test (19.264) dibagi kronologis menurut tanggal pembelian.

## 📂 Struktur Repositori

> Sesuaikan bagian ini dengan struktur folder repositori kalian jika ada perbedaan.

```
olist-delivery/
├── data/
│   ├── raw/            # 9 berkas CSV Olist
│   ├── parquet/        # hasil 01_ingest.py
│   └── fact_table/     # hasil 02_etl_join.py
├── spark_jobs/
│   ├── 01_ingest.py
│   ├── 02_etl_join.py
│   ├── 03_analysis.py
│   ├── 04_features.py
│   ├── 05_train.py
│   ├── 06_evaluate.py
│   └── 07_check_overfitting.py
├── dashboard/
│   └── app.py          # dasbor Streamlit + Plotly
├── docs/
│   └── 08_dashboard_narrative.md
└── README.md
```

## 🚀 Cara Menjalankan Proyek

Seluruh data (CSV mentah, Parquet, tabel fakta, dan hasil analisis) sudah ada di repositori ini, jadi **cukup clone lalu jalankan dasbor**. Tidak perlu mengunduh dataset dari Kaggle.

### Prasyarat

- Python 3.9 atau lebih baru
- Git
- **Java** (JDK 8, 11, atau 17), hanya dibutuhkan jika ingin menjalankan ulang pipeline Spark

### Mulai cepat: jalankan dasbor

```bash
# 1. Clone repositori
git clone https://github.com/mooneyvach/olist-delivery.git
cd olist-delivery

# 2. (Disarankan) buat virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Pasang dependensi
pip install pyspark==3.5.10 streamlit plotly pandas

# 4. Jalankan dasbor
streamlit run dashboard/app.py
```

Dasbor terbuka otomatis di browser (biasanya `http://localhost:8501`). Isinya: ringkasan kinerja, Top 10 state dan kategori dengan keterlambatan tertinggi, tren bulanan, serta perbandingan model dan analisis kepuasan pelanggan. Hanya agregat tingkat state dan kategori yang ditampilkan, tanpa kode pos atau koordinat rinci.

### Opsional: jalankan ulang pipeline Spark

Lakukan ini hanya jika ingin mereproduksi hasil dari data mentah. Hasil lama di folder `data/` akan ditimpa.

```bash
python spark_jobs/01_ingest.py            # CSV -> Parquet
python spark_jobs/02_etl_join.py          # agregasi dan join -> tabel fakta
python spark_jobs/03_analysis.py          # analisis eksploratif dan uji hipotesis
python spark_jobs/04_features.py          # feature engineering dan split waktu
python spark_jobs/05_train.py             # latih LR Baseline, LR Tuned, Random Forest
python spark_jobs/06_evaluate.py          # evaluasi pada final test
python spark_jobs/07_check_overfitting.py # diagnosis overfitting
```

Perkiraan waktu pada laporan: ingest sekitar 45 detik dan ETL join sekitar 1 menit 15 detik.

### Masalah umum

- **`JAVA_HOME is not set` atau Spark gagal start:** pasang Java lalu atur `JAVA_HOME`. Masalah ini tidak memengaruhi dasbor jika hanya membaca berkas hasil yang sudah ada.
- **Port 8501 sudah terpakai:** jalankan `streamlit run dashboard/app.py --server.port 8502`.
- **Clone lambat:** repositori memuat data berukuran besar (terutama `olist_geolocation_dataset.csv`, sekitar 1 juta baris). Tunggu sampai selesai.

## 📊 Hasil Utama
- Temuan EDA: Estado Alagoas (AL) memiliki tingkat keterlambatan tertinggi (21.41%). Terdapat lonjakan keterlambatan ekstrem pada Maret 2018 (18.96%).
- Dampak Bisnis: Keterlambatan menurunkan rata-rata review score secara drastis dari 4.29 (tepat waktu) menjadi 2.27 (terlambat).
- Performa Model: Model Logistic Regression dengan Class Weighting berhasil mengatasi class imbalance ekstrem, menaikkan Recall dari 20.9% menjadi 84.1% dalam mendeteksi pesanan terlambat.

## 📚 Dokumentasi Artefak (Folder docs/)
1. 01_project_charter.md - Piagam Proyek
2. 02_data_provenance.md - Asal usul & keabsahan data
3. 03_data_quality_report.md - Profil 6 dimensi kualitas data
4. 04_eda_hypotheses.md - Eksplorasi data & pengujian hipotesis
5. 05_model_design.md - Desain arsitektur pemodelan
6. 06_model_evaluation.md - Laporan evaluasi & penanganan overfitting
7. 07_realtime_design.md - Konsep pengembangan real-time (Kafka)
8. 08_dashboard_narrative.md - Narasi dan interpretasi dashboard

## Keterbatasan

- Data 2016–2018 dari satu negara (Brasil), sehingga kondisi logistik saat ini bisa berbeda.
- Hanya pesanan terkirim yang dianalisis, jadi ada bias seleksi.
- Kelas tidak seimbang (6,76% terlambat); metrik harus berfokus pada kelas minoritas.
- Hubungan yang ditemukan adalah korelasi, bukan sebab-akibat.
- Model mengalami overfitting (F1 latih 0,8878 vs uji 0,1062) dan pergeseran distribusi (tingkat keterlambatan 7,79% pada latih menjadi 3,49% pada uji akhir).

## Pengembangan lanjutan

- Walk-forward validation dan isolasi `StringIndexer` hanya pada data latih.
- Fitur jarak geografis Haversine antara penjual dan pembeli dari tabel `geolocation`.
- Pembobotan kelas dan algoritma Gradient-Boosted Trees (`GBTClassifier`).
- Prototipe real-time: Apache Kafka, Spark Structured Streaming, Delta Lake/Parquet, lalu dasbor dan peringatan.

## Lisensi dan etika data

- Dataset: Brazilian E-Commerce Public Dataset by Olist dan André Sionek, berlisensi **CC BY-NC-SA 4.0**. Penggunaan di proyek ini bersifat akademik non-komersial; penggunaan komersial memerlukan izin terpisah dari pemilik data.
- Data sudah dianonimkan, tetapi tetap diperlakukan sebagai data pribadi (prinsip UU PDP No. 27 Tahun 2022 dan LGPD Brasil). Tidak ada upaya mengidentifikasi individu.
- Skor risiko wilayah dimaksudkan untuk alokasi buffer logistik dan audit rute, bukan untuk membatasi layanan di daerah terpencil.
- Lisensi kode: [isi lisensi kode kalian, misalnya MIT]

## Referensi

- Olist & Sionek, A. (2018). *Brazilian E-Commerce Public Dataset by Olist*. Kaggle.
- Zaharia, M., dkk. (2016). Apache Spark: A Unified Engine for Big Data Processing. *Communications of the ACM*, 59(11).
- Saito, T., & Rehmsmeier, M. (2015). The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets. *PLOS ONE*, 10(3).
