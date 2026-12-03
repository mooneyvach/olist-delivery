# Dokumen Model Dasar

**Proyek:** Analisis Big Data untuk Identifikasi Faktor dan Prediksi Risiko Keterlambatan Pengiriman pada Marketplace Olist Menggunakan Apache Spark  
**Penulis:** Syak  
**Reviewer:** Shalwa dan Muni  
**Tanggal:** 1 Desember 2026  
**Status:** Draft — menunggu verifikasi struktur `fact_table` dan hasil eksplorasi data

---

## 1. Perumusan Persoalan Pemodelan

### 1.1 Tujuan Pemodelan

Pemodelan dilakukan untuk membangun model klasifikasi biner yang memprediksi apakah suatu pesanan akan terlambat (`late`) atau tepat waktu (`on-time`). Prediksi dirancang dilakukan **sebelum pesanan diserahkan kepada mitra logistik**, sehingga model hanya menggunakan informasi yang sudah tersedia pada waktu tersebut.

Target prediksi:

- `1` = pesanan diterima pelanggan setelah tanggal estimasi pengiriman (terlambat).
- `0` = pesanan diterima pelanggan pada atau sebelum tanggal estimasi pengiriman (tepat waktu).

### 1.2 Nilai Bisnis

Hasil prediksi diharapkan dapat menjadi informasi pendukung bagi tim operasional untuk:

1. Memprioritaskan pemantauan pesanan yang memiliki risiko keterlambatan lebih tinggi.
2. Mengidentifikasi karakteristik pesanan dan wilayah yang perlu dievaluasi.
3. Mendukung evaluasi estimasi waktu pengiriman.
4. Menjadi dasar rancangan notifikasi proaktif apabila model dikembangkan ke sistem operasional.

Model ini merupakan purwarupa analitik berdasarkan data historis Olist. Dampak nyata seperti penurunan komplain atau peningkatan rating belum dapat diklaim karena intervensi operasional tidak diuji dalam proyek ini.

### 1.3 Definisi Label

Label `is_late` dibentuk dengan membandingkan tanggal aktual pesanan diterima pelanggan dengan tanggal estimasi pengiriman.

| Kondisi | Label | Keterangan |
|---|---:|---|
| `order_delivered_customer_date > order_estimated_delivery_date` | `1` | Terlambat |
| `order_delivered_customer_date <= order_estimated_delivery_date` | `0` | Tepat waktu |
| Tanggal aktual atau tanggal estimasi tidak tersedia/tidak valid | Tidak diberi label | Dikeluarkan dari data pemodelan |

Pesanan yang dibatalkan atau tidak memiliki tanggal penerimaan aktual yang valid tidak boleh otomatis diberi label `0`, karena ketepatan waktunya tidak dapat diverifikasi. Jumlah pesanan yang dikeluarkan akan dicatat pada tahap praproses dan kualitas data.

---

## 2. Atribut dan Label

### 2.1 Prinsip Anti-Data Leakage

Model ditujukan untuk menghasilkan prediksi sebelum pesanan diserahkan kepada mitra logistik. Oleh karena itu, fitur hanya boleh berasal dari informasi yang tersedia pada atau sebelum waktu prediksi tersebut.

**Fitur yang direncanakan untuk digunakan:**

| Fitur | Sumber data | Keterangan |
|---|---|---|
| `estimated_days` | Orders | Selisih tanggal estimasi pengiriman dengan tanggal pembelian |
| `total_items` | Order Items | Jumlah item dalam satu pesanan |
| `total_price` | Order Items | Total harga seluruh item dalam satu pesanan |
| `total_freight` | Order Items | Total biaya pengiriman dalam satu pesanan |
| `avg_weight_g` | Order Items dan Products | Rata-rata berat produk dalam satu pesanan |
| `distinct_categories` | Order Items dan Products | Jumlah kategori produk berbeda dalam satu pesanan |
| `distinct_sellers` | Order Items | Jumlah seller berbeda dalam satu pesanan |
| `customer_state` | Customers | State tujuan pelanggan |
| `dominant_seller_state` | Order Items dan Sellers | State seller yang paling banyak menyumbang item pada pesanan |
| `dominant_category` | Order Items dan Products | Kategori dengan jumlah item terbanyak dalam pesanan |
| `purchase_dow` | Orders | Hari dalam minggu saat pesanan dibuat |
| `purchase_hour` | Orders | Jam saat pesanan dibuat |
| `purchase_month` | Orders | Bulan saat pesanan dibuat |

**Kolom yang tidak digunakan sebagai fitur karena berpotensi menyebabkan data leakage:**

| Kolom | Alasan tidak digunakan |
|---|---|
| `order_delivered_customer_date` | Baru diketahui setelah pesanan diterima pelanggan; hanya digunakan untuk membentuk label |
| `delivery_days` | Durasi aktual pengiriman baru diketahui setelah pesanan diterima |
| `order_delivered_carrier_date` | Menunjukkan waktu serah-terima kepada mitra logistik, yaitu setelah titik prediksi yang ditetapkan |
| `review_score` | Diberikan setelah pelanggan menerima pesanan |
| `review_comment_message` | Berisi ulasan setelah pesanan diterima dan tidak diperlukan untuk prediksi ini |
| `is_late` | Merupakan label/target, bukan fitur input |

`estimated_days` hanya digunakan apabila tanggal estimasi memang tersedia pada waktu prediksi yang ditetapkan. Asumsi ketersediaan ini perlu dijelaskan dalam laporan.

### 2.2 Pengolahan Fitur Kategorikal

Fitur kategorikal yang direncanakan untuk diproses adalah:

- `customer_state`
- `dominant_seller_state`
- `category_group`

Untuk mengurangi jumlah kategori yang jarang muncul, kategori produk akan dikelompokkan menjadi 20 kategori dengan frekuensi tertinggi dan satu kelompok `other`. Penentuan kategori teratas dilakukan berdasarkan data training saja agar informasi dari data testing tidak ikut memengaruhi proses pembentukan fitur.

Fitur kategorikal akan diubah menjadi bentuk numerik menggunakan `StringIndexer` dengan `handleInvalid="keep"`. Fitur numerik dan hasil encoding kategorikal kemudian digabungkan menggunakan `VectorAssembler` ke dalam kolom `features`.

**Catatan implementasi:** proses `StringIndexer` harus di-fit menggunakan data training, kemudian model indexer yang sama diterapkan pada data validation/testing. Jangan melakukan fitting preprocessing pada seluruh data sebelum pemisahan train-test.

### 2.3 Label

Kolom target yang digunakan adalah:

- Nama kolom: `label`
- Sumber: hasil pembentukan `is_late`
- Nilai: `0.0` untuk tepat waktu dan `1.0` untuk terlambat
- Tipe data: `double` agar kompatibel dengan Spark MLlib

---

## 3. Skema Pemisahan Data

### 3.1 Metode: Time-Based Split

Data akan dipisahkan berdasarkan urutan waktu pembelian (`purchase_date`) untuk meniru kondisi penggunaan model: model dilatih menggunakan pesanan yang lebih lama, kemudian diuji pada pesanan dari periode yang lebih baru.

Rencana pembagian:

| Split | Urutan waktu | Proporsi rencana | Rentang tanggal | Jumlah baris |
|---|---|---:|---|---:|
| Training | 80% data paling awal | 80% | [diisi setelah data tersedia] | [diisi setelah data tersedia] |
| Testing | 20% data paling akhir | 20% | [diisi setelah data tersedia] | [diisi setelah data tersedia] |

Batas tanggal dan jumlah baris aktual akan ditentukan setelah `fact_table_model` selesai dibuat. Pengurutan perlu dibuat konsisten menggunakan `purchase_date` dan penentu urutan tambahan seperti `order_id` apabila terdapat banyak pesanan pada tanggal yang sama.

### 3.2 Justifikasi Time-Based Split

Time-based split dipilih karena:

1. Lebih mendekati skenario penerapan, yaitu menggunakan data historis untuk memprediksi pesanan pada periode berikutnya.
2. Mengurangi risiko evaluasi yang terlalu optimistis akibat pencampuran pesanan lama dan baru secara acak.
3. Membantu menilai kemampuan model dalam melakukan generalisasi terhadap periode yang lebih baru.

Data testing tidak digunakan untuk memilih fitur, melakukan fitting preprocessing, atau tuning parameter. Jika dilakukan validasi untuk tuning, proses tersebut dilakukan hanya pada bagian training. Untuk evaluasi yang lebih ketat terhadap urutan waktu, pembagian validasi di dalam training sebaiknya juga mempertahankan urutan waktu.

### 3.3 Distribusi Kelas

Distribusi label perlu diperiksa setelah data pemodelan terbentuk karena kelas terlambat diperkirakan lebih sedikit dibandingkan kelas tepat waktu.

| Split | Total data | Late (1) | On-time (0) | Late (%) |
|---|---:|---:|---:|---:|
| Training | 77.198 | 5.848 | 71.350 | 7,58% |
| Testing | 19.264 | 673 | 18.591 | 3,49% |

Berdasarkan distribusi tersebut, kelas late merupakan kelas
minoritas pada kedua split. Proporsi keterlambatan pada data
training sebesar 7,58%, sedangkan pada data testing sebesar
3,49%. Perbedaan proporsi ini menunjukkan adanya perubahan
distribusi label antarperiode, sehingga hasil evaluasi pada
testing perlu diinterpretasikan dengan mempertimbangkan
karakteristik data yang lebih baru.

Hasil distribusi kelas akan digunakan untuk menentukan strategi evaluasi dan menilai apakah diperlukan penyesuaian bobot kelas atau threshold. Keputusan tersebut dibuat berdasarkan hasil pemeriksaan data, bukan asumsi awal.

---

## 4. Algoritma Terpilih dan Justifikasi

### 4.1 Model Utama: Logistic Regression

Logistic Regression dipilih sebagai model utama/baseline untuk klasifikasi biner karena:

1. Relatif mudah diinterpretasikan melalui koefisien model.
2. Sesuai sebagai model dasar untuk data tabular dengan fitur numerik dan kategorikal yang telah di-encode.
3. Waktu pelatihan relatif efisien untuk ukuran data proyek.
4. Memiliki parameter regularisasi `regParam` yang dapat disesuaikan untuk membantu mengendalikan overfitting.

Konfigurasi baseline yang direncanakan:

| Parameter | Nilai |
|---|---|
| `featuresCol` | `features` |
| `labelCol` | `label` |
| `maxIter` | `20` |
| `regParam` | `0.0` |

### 4.2 Model Pembanding: Random Forest (Opsional)

Random Forest direncanakan sebagai model pembanding apabila waktu pengerjaan dan sumber daya komputasi memungkinkan. Model ini dapat menangkap hubungan nonlinier dan interaksi antarf fitur yang mungkin tidak tertangkap oleh Logistic Regression.

Konfigurasi awal yang dapat diuji:

| Parameter | Nilai awal |
|---|---:|
| `numTrees` | `100` |
| `maxDepth` | `10` |
| `seed` | `42` |

Random Forest bukan syarat untuk menggantikan Logistic Regression sebagai model utama. Hasil pengujian akan menentukan apakah model pembanding memberikan peningkatan yang relevan.

### 4.3 Model yang Tidak Diprioritaskan

| Algoritma | Alasan tidak diprioritaskan |
|---|---|
| SVM | Menambah kompleksitas eksperimen dan tuning; tidak menjadi kebutuhan utama proyek |
| Gradient Boosting | Tuning dan implementasinya berpotensi menambah beban pengerjaan |
| Neural Network / Deep Learning | Tidak menjadi prioritas untuk data tabular proyek ini dan lebih sulit dijelaskan kepada pemangku kepentingan nonteknis |

---

## 5. Rancangan Pipeline Pemodelan

Rancangan alur pemodelan adalah sebagai berikut:

```text
data/fact_table/
       |
       v
Pemeriksaan data dan filter label valid
       |
       v
Pemisahan data berdasarkan waktu
       |
       +------------------------------+
       |                              |
       v                              v
Training data                    Testing data
       |
       v
Fitting preprocessing pada training data
(StringIndexer + VectorAssembler)
       |
       v
Transformasi training data
       |
       v
Training Logistic Regression baseline
       |
       v
Tuning parameter pada training data
(regParam: 0.01, 0.1, 1.0)
       |
       v
Model Logistic Regression terbaik
       |
       v
Transformasi dan prediksi pada testing data
       |
       v
Evaluasi: Precision, Recall, F1, PR-AUC,
ROC-AUC, dan Confusion Matrix
       |
       v
Simpan model, prediksi, dan hasil evaluasi
```

Tahapan implementasi direncanakan menggunakan file berikut:

| File | Fungsi | Output utama |
|---|---|---|
| `spark_jobs/04_features.py` | Membentuk fitur dan label pemodelan | `data/fact_table_model/` |
| `spark_jobs/05_train.py` | Membagi data berdasarkan waktu dan melatih model baseline | Model baseline dan data train/test |
| `spark_jobs/06_evaluate.py` | Melakukan tuning, evaluasi, dan perbandingan model | `data/aggregated/model_comparison.csv` dan hasil prediksi |

Tuning Logistic Regression direncanakan menggunakan pencarian nilai `regParam` `{0.01, 0.1, 1.0}` dengan evaluasi PR-AUC. Validasi dilakukan hanya pada data training; data testing disimpan untuk evaluasi akhir.

---

## 6. Metrik Evaluasi yang Dipilih

### 6.1 Metrik Utama: F1-Score Kelas `Late`

F1-score kelas `late` dipilih sebagai metrik utama karena menggabungkan precision dan recall. Metrik ini membantu menilai kemampuan model menemukan pesanan terlambat tanpa mengabaikan jumlah prediksi terlambat yang keliru.

### 6.2 Metrik Pendukung

| Metrik | Kegunaan dalam proyek |
|---|---|
| Precision (late) | Mengukur ketepatan pesanan yang diprediksi terlambat; membantu memahami jumlah false alarm |
| Recall (late) | Mengukur proporsi pesanan yang benar-benar terlambat dan berhasil ditemukan model |
| PR-AUC | Menilai trade-off precision dan recall pada kelas terlambat, terutama ketika distribusi kelas tidak seimbang |
| ROC-AUC | Mengukur kemampuan pemisahan kelas secara keseluruhan sebagai metrik pelengkap |
| Confusion Matrix | Menampilkan jumlah True Positive, False Positive, True Negative, dan False Negative |
| Accuracy | Dilaporkan sebagai informasi tambahan, bukan satu-satunya dasar pemilihan model |

### 6.3 Pertimbangan Bisnis

False Negative (pesanan yang sebenarnya terlambat tetapi diprediksi tepat waktu) perlu diperhatikan karena pesanan berisiko dapat terlewat dari pemantauan. Namun, False Positive juga perlu dikendalikan karena dapat menghasilkan peringatan yang tidak diperlukan.

Oleh sebab itu, pemilihan model mempertimbangkan F1-score kelas `late`, Recall, Precision, dan PR-AUC secara bersama-sama. Nilai threshold prediksi juga dapat ditinjau apabila hasil awal menunjukkan trade-off precision dan recall yang belum sesuai dengan kebutuhan analisis.

### 6.4 Kriteria Keberhasilan

Keberhasilan model tidak ditetapkan dengan menjanjikan angka F1 tertentu sebelum eksperimen dilakukan. Kriteria yang akan digunakan adalah:

1. Hasil model tuned dibandingkan dengan baseline pada data testing yang sama.
2. F1-score dan Recall kelas `late` diperiksa untuk menilai kemampuan menemukan pesanan terlambat.
3. PR-AUC dibandingkan dengan baseline sederhana berdasarkan proporsi kelas positif (`late rate`).
4. Selisih performa training dan testing diperiksa sebagai indikasi overfitting.
5. Seluruh hasil, termasuk apabila performa belum memadai, dilaporkan sesuai hasil eksperimen.

---

## Catatan yang Masih Harus Dilengkapi

Bagian berikut belum dapat diisi sebelum hasil ETL dan pemeriksaan data tersedia:

- Jumlah baris `fact_table` dan `fact_table_model`.
- Rentang tanggal training dan testing.
- Distribusi kelas `late` dan `on-time` pada masing-masing split.
- Daftar fitur final setelah memeriksa kolom yang benar-benar tersedia.
- Hasil baseline, tuning, dan evaluasi model.
- Keputusan apakah Random Forest dijalankan sebagai model pembanding.

**Catatan:** Dokumen ini merupakan rancangan model awal. Nilai dan keputusan yang masih bergantung pada hasil pengolahan data harus diperbarui setelah `data/fact_table/` tersedia dan eksperimen dijalankan.

## Referensi

1. Brazilian E-Commerce Public Dataset by Olist. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
2. Panduan Proyek Akhir Mata Kuliah Analisis Big Data, bagian Manual A3 dan Artefak 5.
3. Apache Spark Documentation — MLlib Classification. https://spark.apache.org/docs/latest/ml-classification-regression.html
