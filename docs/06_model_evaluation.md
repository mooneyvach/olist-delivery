# Laporan Evaluasi dan Penyempurnaan Model

**Proyek:** Analisis Big Data untuk Identifikasi Faktor dan Prediksi Risiko Keterlambatan Pengiriman pada Marketplace Olist Menggunakan Apache Spark  
**Penulis:** Syak  
**Reviewer:** Shalwa dan Muni  
**Tanggal:** 2 Desember 2026  
**Status:** Final — hasil eksperimen, evaluasi, dan keterbatasan metodologis telah didokumentasikan. Model belum direkomendasikan untuk deployment operasional.

---

## 1. Setup Eksperimen

### 1.1 Data dan Pembagian Dataset

Dataset pemodelan berasal dari `data/fact_table_model/` dengan total **96.462 pesanan**. Label yang digunakan adalah `label`, hasil konversi dari `is_late`, dengan nilai `1` untuk pesanan terlambat dan `0` untuk pesanan tepat waktu.

Pemisahan data dilakukan berdasarkan `purchase_date` secara kronologis. Batas tanggal ditentukan agar satu tanggal pembelian tidak terbagi ke dua kelompok.

| Split | Metode | Jumlah baris | Rentang tanggal | Pesanan late | Late rate |
|---|---|---:|---|---:|---:|
| Sub-training | 80% awal dari data training, berdasarkan tanggal | 61.704 | 2016-09-15 s.d. 2018-03-19 | 4.809 | 7,79% |
| Validation | 20% berikutnya dari data training, berdasarkan tanggal | 15.494 | 2018-03-20 s.d. 2018-05-26 | 1.039 | 6,71% |
| Final test | Periode setelah training, berdasarkan tanggal | 19.264 | 2018-05-27 s.d. 2018-08-29 | 673 | 3,49% |

Data training luar (sebelum dibagi lagi untuk validation) berjumlah **77.198 baris**, dengan rentang tanggal 2016-09-15 sampai 2018-05-26. Data testing berjumlah **19.264 baris**. Dengan pembagian ini, tanggal terakhir pada training adalah 2018-05-26 dan tanggal pertama pada testing adalah 2018-05-27.

**Catatan:** Pembagian kronologis digunakan untuk mendekati skenario penerapan, yaitu model mempelajari data yang lebih lama dan dievaluasi pada pesanan dari periode sesudahnya. Proporsi late pada test (3,49%) lebih rendah dibandingkan sub-training (7,79%) dan validation (6,71%). Perbedaan distribusi ini perlu dipertimbangkan saat menginterpretasikan performa model.

### 1.2 Fitur dan Label

Model menggunakan fitur yang tersedia sebelum pesanan diserahkan kepada mitra logistik. Fitur yang masuk ke vektor `features` adalah:

| Kelompok | Fitur |
|---|---|
| Numerik | `estimated_days`, `total_items`, `total_price`, `total_freight`, `avg_weight_g`, `distinct_categories`, `distinct_sellers` |
| Waktu pembelian | `purchase_dow`, `purchase_hour`, `purchase_month` |
| Kategorikal yang di-encoding | `customer_state`, `dominant_seller_state`, `category_group` |
| Label | `label` (`is_late` yang dikonversi menjadi double) |

`category_group` berisi 20 kategori produk teratas berdasarkan data referensi training dan kelompok `other` untuk kategori lainnya. Fitur kategorikal diubah menggunakan `StringIndexer`, kemudian fitur numerik dan kategorikal digabungkan menggunakan `VectorAssembler`.

Kolom yang diketahui setelah proses pengiriman, seperti `delivered_date`, `delivery_days`, `order_delivered_customer_date`, dan `order_delivered_carrier_date`, tidak digunakan sebagai fitur model. Kolom `is_late` hanya digunakan sebagai label.

### 1.3 Environment Eksperimen

- Sistem operasi: Windows.
- Python: 3.13.17.
- Apache PySpark / Spark MLlib: 3.5.10.
- Java: Eclipse Temurin OpenJDK 11.0.33.1.
- Eksekusi: local mode.
- `spark.sql.shuffle.partitions`: 8.

### 1.4 Konfigurasi Model

| Model | Konfigurasi |
|---|---|
| Logistic Regression Baseline | `maxIter=20`, `regParam=0.0` |
| Logistic Regression Tuned | `maxIter=20`; pencarian `regParam` pada `{0.01, 0.1, 1.0}` menggunakan 3-fold `CrossValidator` dengan evaluator PR-AUC |
| Random Forest | `numTrees=100`, `maxDepth=10`, `seed=42` |

Threshold klasifikasi tidak ditetapkan berdasarkan data test. Kandidat threshold diuji menggunakan validation. Pemilihan threshold mengutamakan F1 kelas late; jika nilainya sama, urutan pemilihan berikutnya adalah Recall, Precision, lalu threshold yang lebih tinggi.

**Catatan metodologis yang perlu diperhatikan:** Pada implementasi saat ini, `StringIndexer` dan `VectorAssembler` di-fit pada `train_reference` yang berakhir pada 2018-05-26. Bagian validation (2018-03-20 sampai 2018-05-26) termasuk dalam rentang tersebut. Dengan demikian, validation tidak sepenuhnya terisolasi dari proses pembelajaran kamus kategori `StringIndexer`. Ini merupakan potensi kebocoran informasi preprocessing yang tidak menggunakan label, tetapi tetap perlu diperbaiki atau dinyatakan sebagai keterbatasan sebelum hasil disebut evaluasi final yang sepenuhnya bebas leakage. Untuk eksperimen yang lebih ketat, preprocessing perlu di-fit hanya pada sub-training, lalu diterapkan ke validation dan test.

Selain itu, 3-fold `CrossValidator` pada script menggunakan mekanisme fold default Spark, bukan pembagian fold kronologis khusus. Nilai CV PR-AUC per masing-masing `regParam` tidak dicetak atau disimpan pada output yang tersedia; yang tercatat hanya parameter terbaik.

---

## 2. Hasil Evaluasi

### 2.1 Hasil Pemilihan Threshold pada Validation

Threshold dipilih menggunakan 15.494 baris validation, dengan 1.039 pesanan late (6,71%). Hasil pemilihan threshold adalah:

| Model | Threshold terpilih | Precision (late) | Recall (late) | F1 (late) | Prediksi late |
|---|---:|---:|---:|---:|---:|
| Logistic Regression Baseline | 0,12 | 0,1696 | 0,2445 | 0,2002 | 1.498 |
| Random Forest | 0,12 | 0,1670 | 0,2531 | **0,2012** | 1.575 |
| Logistic Regression Tuned (`regParam=0.01`) | 0,11 | 0,1629 | **0,2589** | 0,2000 | 1.651 |

Berdasarkan aturan pemilihan pada validation, Random Forest memperoleh F1 tertinggi sebesar **0,2012** dengan threshold **0,12**. Selisihnya terhadap Logistic Regression Baseline hanya sekitar 0,0010, sehingga keunggulan pada validation tergolong tipis.

### 2.2 Tabel Metrik pada Final Test

Final test berisi 19.264 pesanan, dengan 673 pesanan late dan 18.591 pesanan on-time. Metrik akhir dihitung setelah threshold masing-masing model dipilih dari validation.

| Model | Threshold | Precision (late) | Recall (late) | F1 (late) | Accuracy | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Logistic Regression Baseline** | 0,12 | 0,0711 | **0,2095** | **0,1062** | 0,8768 | **0,0690** | **0,7103** |
| Random Forest | 0,12 | **0,0913** | 0,0282 | 0,0431 | **0,9562** | 0,0486 | 0,5553 |
| Logistic Regression Tuned (`regParam=0.01`) | 0,11 | 0,0562 | 0,1560 | 0,0827 | 0,8790 | 0,0650 | 0,6997 |

Hasil test menunjukkan Logistic Regression Baseline menghasilkan F1 kelas late tertinggi (0,1062), Recall tertinggi (0,2095), PR-AUC tertinggi (0,0690), dan ROC-AUC tertinggi (0,7103). Random Forest menghasilkan Precision tertinggi (0,0913) dan Accuracy tertinggi (0,9562), tetapi Recall-nya hanya 0,0282. Accuracy Random Forest yang tinggi tidak berarti model berhasil menemukan banyak pesanan terlambat.

**Interpretasi:** Berdasarkan test, Logistic Regression Baseline menangkap 141 dari 673 pesanan late (20,95%). Namun, 532 pesanan late masih terlewat. Pada Random Forest, hanya 19 dari 673 pesanan late yang terdeteksi. Dengan demikian, belum ada model yang menunjukkan kemampuan deteksi keterlambatan yang memadai untuk penggunaan operasional.

### 2.3 Confusion Matrix – Logistic Regression Tuned (Final Test)

Sesuai rancangan evaluasi, confusion matrix berikut ditampilkan untuk Logistic Regression Tuned dengan threshold 0,11.

| Aktual | Prediksi: On-time (0) | Prediksi: Late (1) |
|---|---:|---:|
| **On-time (0)** | TN = 16.829 | FP = 1.762 |
| **Late (1)** | FN = 568 | TP = 105 |

Interpretasi:

- **TP (105):** 105 pesanan yang benar-benar terlambat berhasil diprediksi late.
- **FN (568):** 568 pesanan terlambat diprediksi on-time. Ini adalah keterlambatan yang tidak terdeteksi oleh model.
- **FP (1.762):** 1.762 pesanan yang sebenarnya on-time diprediksi late, sehingga berpotensi menghasilkan peringatan yang tidak diperlukan.
- **TN (16.829):** 16.829 pesanan on-time berhasil diprediksi on-time.

**Visualisasi Confusion Matrix:**

![Confusion Matrix Logistic Regression Tuned](confusion_matrix.svg)

*Gambar 2.1. Confusion Matrix Logistic Regression Tuned pada final test dengan threshold 0,11.*

### 2.4 Analisis Metrik per Kelas – Logistic Regression Tuned

Metrik per kelas dihitung dari confusion matrix Logistic Regression Tuned pada final test.

| Kelas | Precision | Recall | F1 |
|---|---:|---:|---:|
| On-time (0) | 0,9674 | 0,9052 | 0,9353 |
| **Late (1)** | **0,0562** | **0,1560** | **0,0827** |

Perbedaan metrik kedua kelas memperlihatkan bahwa model jauh lebih baik dalam mengenali pesanan on-time dibandingkan pesanan late. Karena tujuan bisnis utama adalah mendeteksi keterlambatan, metrik kelas late menjadi fokus interpretasi.

---

## 3. Diagnosis Overfitting dan Generalisasi

### 3.1 Perbandingan Train, Validation, dan Test

Berdasarkan perhitungan tambahan menggunakan script `07_check_overfitting.py` pada data sub-training, didapatkan nilai F1 untuk data latih. Gap antara Train dan Test yang sangat besar mengindikasikan model mengalami *overfitting* parah dan kesulitan menghadapi perubahan pola data.

| Model | Train F1 (late) | Validation F1 (late) | Test F1 (late) | Gap (Train - Test) | Diagnosis |
|---|---:|---:|---:|---:|---|
| Logistic Regression Baseline | 0,8878 | 0,2002 | 0,1062 | **0,7816** | Severe Overfitting |
| Random Forest | 0,8905 | 0,2012 | 0,0431 | **0,8474** | Severe Overfitting |

Selisih F1 Train dan Test yang mencapai lebih dari 70 poin persentase menunjukkan bahwa model terlalu menghafal data masa lalu (*training*) namun gagal melakukan generalisasi pada data baru (*test*). 

### 3.2 Perubahan Distribusi Label

Proporsi keterlambatan berbeda pada masing-masing periode:

| Dataset | Late | Total | Late rate |
|---|---:|---:|---:|
| Sub-training | 4.809 | 61.704 | 7,79% |
| Validation | 1.039 | 15.494 | 6,71% |
| Final test | 673 | 19.264 | 3,49% |

Late rate pada final test lebih rendah dibandingkan sub-training dan validation. Perubahan ini menunjukkan adanya perbedaan distribusi target antarperiode (*temporal distribution shift*). Kondisi ini mungkin ikut menjelaskan perbedaan performa validation dan test. Namun, hasil tersebut belum membuktikan penyebab perubahan pola keterlambatan.

### 3.3 Kesimpulan Generalisasi

Random Forest memperoleh F1 validation tertinggi, tetapi memiliki F1 test terendah di antara tiga model. Logistic Regression Baseline memiliki F1 dan PR-AUC test tertinggi. Perbedaan ini menunjukkan bahwa hasil pemilihan model pada validation belum terkonfirmasi pada periode test. Belum ada model yang dapat direkomendasikan untuk penerapan operasional tanpa perbaikan dan pengujian lanjutan.

---

## 4. Metrik Terpilih dan Alasan Bisnis

### 4.1 Metrik Utama: F1-Score Kelas Late

F1-score kelas late digunakan sebagai metrik utama karena menyeimbangkan Precision dan Recall pada kelas yang menjadi fokus penelitian.

- **Accuracy tidak cukup representatif.** Pada final test, 96,51% pesanan merupakan kelas on-time. Model yang terlalu sering memprediksi on-time dapat memperoleh Accuracy tinggi tetapi tetap gagal menemukan pesanan terlambat.
- **Recall penting untuk mengurangi pesanan terlambat yang terlewat.** False Negative adalah pesanan yang sebenarnya terlambat tetapi diprediksi on-time.
- **Precision tetap diperlukan.** False Positive dapat memicu peringatan keterlambatan yang tidak diperlukan.
- **F1-score menyeimbangkan Precision dan Recall**, sehingga sesuai sebagai metrik utama untuk menilai kemampuan deteksi kelas late.

### 4.2 Metrik Pendukung: PR-AUC

PR-AUC mengukur kualitas kurva Precision–Recall dan relevan untuk kelas positif yang jumlahnya lebih sedikit. Proporsi kelas late pada final test adalah sekitar **3,49%**, sehingga nilai tersebut dapat digunakan sebagai acuan sederhana (*no-skill reference*) untuk membaca PR-AUC.

- Logistic Regression Baseline: PR-AUC **0,0690**.
- Logistic Regression Tuned: PR-AUC **0,0650**.
- Random Forest: PR-AUC **0,0486**.

Ketiga nilai berada di atas proporsi late pada test (sekitar 0,0349), tetapi nilainya masih relatif rendah. Hasil ini menunjukkan kemampuan pemeringkatan risiko yang terbatas, terutama untuk Random Forest.

### 4.3 Metrik Pendukung: ROC-AUC

ROC-AUC melengkapi evaluasi kemampuan model membedakan kelas late dan on-time pada berbagai threshold. Nilai 0,5 menunjukkan kemampuan setara tebakan acak, sedangkan nilai yang mendekati 1 menunjukkan kemampuan pemisahan yang lebih baik.

Logistic Regression Baseline memperoleh ROC-AUC **0,7103**, Logistic Regression Tuned **0,6997**, dan Random Forest **0,5553**. Pada eksperimen ini, Logistic Regression Baseline memiliki kemampuan pemeringkatan paling baik berdasarkan ROC-AUC test.

---

## 5. Langkah Penyempurnaan

### 5.1 Iterasi 1 – Logistic Regression Baseline

**Konfigurasi:**

- `LogisticRegression(featuresCol="features", labelCol="label", maxIter=20, regParam=0.0)`.
- Threshold dipilih dari validation: **0,12**.

**Hasil final test:**

- Precision: **0,0711**.
- Recall: **0,2095**.
- F1: **0,1062**.
- PR-AUC: **0,0690**.
- ROC-AUC: **0,7103**.

**Catatan:** Model menghasilkan F1 tertinggi pada final test dibandingkan dua model lain dalam eksperimen ini. Namun, Precision masih rendah dan 532 dari 673 pesanan late tidak terdeteksi.

### 5.2 Iterasi 2 – Tuning Logistic Regression

**Konfigurasi:**

- Kandidat `regParam`: `{0.01, 0.1, 1.0}`.
- `CrossValidator` dengan 3 folds.
- Evaluator: `BinaryClassificationEvaluator(metricName="areaUnderPR")`.
- Parameter terbaik yang dilaporkan Spark: **`regParam=0.01`**.
- Threshold yang dipilih dari validation: **0,11**.

**Hasil final test:**

| Parameter | Nilai |
|---|---:|
| Precision | 0,0562 |
| Recall | 0,1560 |
| F1 | 0,0827 |
| Accuracy | 0,8790 |
| PR-AUC | 0,0650 |
| ROC-AUC | 0,6997 |

Nilai CV PR-AUC untuk masing-masing kandidat `regParam` tidak tercantum pada output yang tersedia. Karena itu, laporan ini hanya mencatat parameter terbaik yang dilaporkan, bukan mengisi skor CV per parameter dengan angka perkiraan.

**Kesimpulan:** Pada final test, Logistic Regression Tuned tidak meningkatkan F1, Recall, PR-AUC, maupun ROC-AUC dibandingkan Baseline LR. Regularisasi dengan `regParam=0.01` tidak menghasilkan peningkatan metrik utama pada eksperimen ini.

### 5.3 Iterasi 3 – Random Forest dan Threshold Tuning (Opsional)

**Konfigurasi Random Forest:**

- `numTrees=100`.
- `maxDepth=10`.
- `seed=42`.
- Threshold dipilih dari validation: **0,12**.

**Hasil final test:**

- Precision: **0,0913**.
- Recall: **0,0282**.
- F1: **0,0431**.
- Accuracy: **0,9562**.
- PR-AUC: **0,0486**.
- ROC-AUC: **0,5553**.

**Kesimpulan:** Random Forest memiliki Precision tertinggi, tetapi Recall sangat rendah. Model hanya mendeteksi 19 dari 673 pesanan late. Dengan demikian, Random Forest belum sesuai untuk tujuan utama mendeteksi sebanyak mungkin pesanan terlambat.

**Status:** Dijalankan.

### 5.4 Iterasi 4 – Logistic Regression dengan Class Weighting

**Tujuan:**

Eksperimen ini dilakukan untuk meningkatkan kemampuan Logistic Regression dalam mendeteksi pesanan terlambat (*late*) dengan memberikan bobot yang lebih besar pada kelas minoritas.

**Konfigurasi:**

- Algoritma: `LogisticRegression`.
- `featuresCol="features"`.
- `labelCol="label"`.
- `weightCol="weight"`.
- `maxIter=20`.
- Class weight dihitung berdasarkan distribusi kelas pada data training menggunakan pendekatan balanced class weighting.
- Model dilatih menggunakan seluruh data `data/train/` sebanyak 77.198 baris.
- Evaluasi dilakukan menggunakan `data/test/` sebanyak 19.264 baris.
- Threshold yang digunakan: **0,50** (threshold default Logistic Regression).

**Hasil final test:**

| Parameter | Nilai |
|---|---:|
| Total data test | 19.264 |
| True Positive (TP) | 566 |
| False Positive (FP) | 10.192 |
| True Negative (TN) | 8.399 |
| False Negative (FN) | 107 |
| Precision | 0,0526 |
| Recall | 0,8410 |
| F1-Score | 0,0990 |
| Accuracy | 0,4654 |

PR-AUC dan ROC-AUC belum dihitung dalam script evaluasi Iterasi 4, sehingga tidak dicantumkan pada tabel ini.

**Analisis hasil:**

Penerapan class weighting meningkatkan Recall menjadi 84,10%. Model berhasil mendeteksi 566 dari 673 pesanan yang benar-benar terlambat, sehingga jumlah pesanan terlambat yang tidak terdeteksi (False Negative) berkurang menjadi 107.

Namun, peningkatan Recall diikuti oleh kenaikan False Positive menjadi 10.192 pesanan. Precision hanya sebesar 5,26%, yang berarti sebagian besar pesanan yang diprediksi terlambat sebenarnya merupakan pesanan tepat waktu.

F1-Score yang diperoleh sebesar 0,0990, lebih rendah dibandingkan Logistic Regression Baseline yang menghasilkan F1-Score 0,1062. Accuracy juga turun menjadi 0,4654.

**Kesimpulan:**

Class weighting meningkatkan sensitivitas model dalam mendeteksi kelas late, tetapi menghasilkan terlalu banyak prediksi keterlambatan yang keliru. Dengan demikian, eksperimen ini menunjukkan bahwa pembobotan kelas dapat mengubah kecenderungan prediksi model terhadap kelas minoritas, tetapi belum menghasilkan keseimbangan Precision dan Recall yang lebih baik.

**Catatan metodologis:**

Hasil Iterasi 4 belum dapat dibandingkan secara sepenuhnya setara dengan eksperimen sebelumnya. Model weighted dilatih menggunakan seluruh 77.198 baris data training dan menggunakan threshold default 0,50. Sementara itu, evaluasi baseline menggunakan sub-training sebanyak 61.704 baris dan threshold yang dipilih melalui validation.

Oleh karena itu, perbedaan performa tidak dapat diatribusikan hanya kepada penerapan class weighting. Eksperimen lanjutan perlu menyamakan jumlah data training, prosedur validation, dan metode pemilihan threshold.

**Artefak model:** `models/lr_weighted/`.

**Status:** Dijalankan dan berhasil diuji melalui simulasi prediksi pada dashboard.

---

## 6. Perbandingan Capaian dan Model Terpilih

### 6.1 Baseline vs Tuned Logistic Regression

| Iterasi | Threshold | F1 (late) | PR-AUC | Recall (late) | Δ F1 dari Baseline |
|---|---:|---:|---:|---:|---:|
| Baseline (`regParam=0.0`) | 0,12 | 0,1062 | 0,0690 | 0,2095 | – |
| Tuned (`regParam=0.01`) | 0,11 | 0,0827 | 0,0650 | 0,1560 | -0,0235 |

**Kesimpulan:** Tuning `regParam` tidak meningkatkan hasil final test. F1 turun sebesar **0,0235** (sekitar 2,35 poin persentase), sementara PR-AUC turun dari 0,0690 menjadi 0,0650.

### 6.2 Model Terpilih Berdasarkan Validation

Berdasarkan aturan pemilihan yang dijalankan pada validation, model yang terpilih adalah **Random Forest dengan threshold 0,12**, karena memiliki F1 validation tertinggi sebesar **0,2012**.

Namun, hasil final test Random Forest hanya menghasilkan F1 **0,0431** dan Recall **0,0282**. Sebaliknya, Logistic Regression Baseline menghasilkan F1 test **0,1062**. Hasil test tidak digunakan untuk mengganti keputusan pemilihan model secara retrospektif, tetapi menjadi bukti bahwa keunggulan Random Forest pada validation tidak bertahan pada periode test.

Oleh karena itu, kesimpulan yang tepat adalah:

- **Model terpilih menurut validation:** Random Forest.
- **Model dengan hasil F1 tertinggi pada final test:** Logistic Regression Baseline.
- **Kesiapan penerapan:** Belum ada model yang memadai untuk digunakan secara operasional karena Recall dan F1 kelas late masih rendah.

### 6.3 Keterbatasan dan Rencana Perbaikan

1. **Perubahan distribusi waktu:** late rate test (3,49%) lebih rendah daripada sub-training (7,79%) dan validation (6,71%). Eksperimen lanjutan perlu memeriksa pola perubahan distribusi fitur dan label menurut periode.
2. **Preprocessing validation:** encoder saat ini di-fit menggunakan data referensi sampai 2018-05-26, yang juga mencakup rentang tanggal validation. Untuk eksperimen yang lebih ketat, fit encoder hanya pada sub-training.
3. **Cross-validation:** 3-fold `CrossValidator` menggunakan fold default, bukan fold berbasis waktu. Evaluasi lanjutan dapat menggunakan validasi silang kronologis.
4. **Metrik kelas minoritas:** Recall dan F1 late masih rendah. Penanganan class imbalance, class weights, kalibrasi probabilitas, serta threshold selection dapat dieksplorasi pada eksperimen berikutnya. Seluruh keputusan threshold tetap harus dibuat pada validation, bukan test.
5. **Diagnosis overfitting:** Meskipun gap F1 Train-Test sudah dihitung dan menunjukkan angka yang sangat besar (0,78 dan 0,84), analisis lebih lanjut mengenai fitur mana yang menyebabkan overfitting belum dilakukan. Penggunaan `maxDepth` yang lebih dangkal atau regularisasi yang lebih kuat dapat dipertimbangkan.
6. **Keterbatasan fitur:** Model hanya menggunakan informasi pra-handover yang tersedia pada fact table. Penambahan fitur historis seller atau karakteristik rute dapat dipertimbangkan jika data dan waktu memungkinkan.

### 6.4 Perbandingan Tambahan: Logistic Regression Class Weighting

Hasil Iterasi 4 memberikan gambaran tambahan mengenai pengaruh class weighting terhadap kemampuan model mendeteksi kelas late.

| Model | Threshold | Precision | Recall | F1-Score | Accuracy |
|---|---:|---:|---:|---:|---:|
| Logistic Regression Baseline | 0,12 | 0,0711 | 0,2095 | 0,1062 | 0,8768 |
| Logistic Regression Tuned | 0,11 | 0,0562 | 0,1560 | 0,0827 | 0,8790 |
| Logistic Regression Weighted | 0,50 | 0,0526 | 0,8410 | 0,0990 | 0,4654 |

**Interpretasi:**

- Class Weighting menghasilkan Recall tertinggi, yaitu 0,8410, dibandingkan Baseline dan Tuned Logistic Regression.
- Precision turun menjadi 0,0526 karena jumlah False Positive meningkat.
- F1-Score Weighted sebesar 0,0990 masih lebih rendah daripada Baseline sebesar 0,1062.
- Accuracy Weighted sebesar 0,4654 menunjukkan bahwa peningkatan Recall tidak disertai peningkatan ketepatan klasifikasi secara keseluruhan.

**Catatan perbandingan:** Tabel ini merupakan perbandingan deskriptif, bukan eksperimen terkontrol. Iterasi 4 menggunakan seluruh data training sebanyak 77.198 baris dan threshold default 0,50, sedangkan Baseline dan Tuned menggunakan sub-training serta threshold hasil validation. Oleh karena itu, hasil ini belum cukup untuk menyimpulkan bahwa perubahan metrik sepenuhnya disebabkan oleh class weighting.

---


## 7. Kesimpulan

Eksperimen dilakukan untuk membandingkan kemampuan beberapa konfigurasi model dalam memprediksi keterlambatan pengiriman pada dataset Olist. Model yang diuji meliputi Logistic Regression Baseline, Logistic Regression Tuned, Random Forest, serta Logistic Regression dengan Class Weighting.

Berdasarkan hasil evaluasi final test:

1. **Logistic Regression Baseline** menghasilkan F1-Score sebesar 0,1062, Recall 0,2095, Precision 0,0711, PR-AUC 0,0690, dan ROC-AUC 0,7103. Model ini memperoleh F1-Score tertinggi pada final test di antara hasil eksperimen yang tersedia.
2. **Logistic Regression Tuned** menghasilkan F1-Score sebesar 0,0827. Tuning regularisasi belum memberikan peningkatan performa dibandingkan baseline.
3. **Random Forest** memperoleh F1-Score sebesar 0,0431 dan Recall 0,0282. Walaupun memiliki Precision 0,0913, kemampuannya mendeteksi pesanan terlambat masih sangat terbatas.
4. **Logistic Regression Class Weighting** menghasilkan Recall tertinggi sebesar 0,8410. Model berhasil mendeteksi 566 dari 673 pesanan terlambat, tetapi Precision hanya sebesar 0,0526 dan F1-Score sebesar 0,0990. Peningkatan Recall disertai kenaikan False Positive menjadi 10.192 pesanan.

Hasil Iterasi 4 menunjukkan bahwa class weighting dapat meningkatkan sensitivitas model terhadap kelas minoritas. Namun, peningkatan tersebut belum menghasilkan keseimbangan Precision dan Recall yang lebih baik. Model masih menghasilkan banyak prediksi keterlambatan yang keliru.

Perlu diperhatikan bahwa perbandingan Iterasi 4 dengan eksperimen sebelumnya belum sepenuhnya setara. Model weighted dilatih menggunakan seluruh 77.198 baris data training dan threshold default 0,50, sedangkan evaluasi baseline dan tuned menggunakan sub-training sebanyak 61.704 baris dengan threshold yang dipilih melalui validation. Oleh karena itu, perbedaan performa tidak dapat diatribusikan hanya kepada penerapan class weighting.

Berdasarkan keseluruhan eksperimen, belum ada model yang dapat dinyatakan siap digunakan untuk kebutuhan operasional. Logistic Regression Baseline memiliki F1-Score tertinggi pada final test dalam eksperimen yang tersedia, sedangkan Logistic Regression Class Weighting memiliki Recall tertinggi. Keduanya menunjukkan karakteristik performa yang berbeda dan masih memiliki keterbatasan dalam mendeteksi keterlambatan secara akurat.

Dengan demikian, hasil eksperimen ini dapat digunakan sebagai dasar analisis dan pengembangan model selanjutnya. Perbaikan yang dapat dilakukan mencakup penyamaan prosedur eksperimen, validasi berbasis waktu, penyesuaian threshold berdasarkan validation, evaluasi trade-off Precision dan Recall, serta penambahan fitur historis seller dan karakteristik rute apabila data tersedia.

## Lampiran Hasil Eksperimen

File pendukung yang dihasilkan:

- `data/aggregated/model_comparison.csv` – perbandingan metrik final pada test.
- `data/aggregated/threshold_selection.csv` – threshold yang dipilih dari validation.
- `data/aggregated/threshold_search.csv` – hasil pencarian threshold pada validation.
- `data/train/` – data training luar.
- `data/test/` – data final test.
- `models/evaluation/lr_baseline/` – Logistic Regression Baseline yang dilatih ulang pada sub-training.
- `models/evaluation/random_forest/` – Random Forest yang dilatih ulang pada sub-training.
- `models/evaluation/lr_tuned/` – Logistic Regression hasil tuning.

---

## Appendix: Performa Pipeline Komputasi
*(Ditambahkan oleh: Muni - Data Engineer)*

Sebagai bagian dari evaluasi arsitektur Big Data, berikut adalah ringkasan performa eksekusi pipeline menggunakan Apache Spark (Local Mode, 8GB RAM, 8 Partitions).

| Job | Waktu Eksekusi (Estimasi) | Rows In | Rows Out |
|---|---|---|---|
| `01_ingest.py` | ~45 detik | 1.500.000+ (9 CSV) | ~1.500.000 (Parquet) |
| `02_etl_join.py` | ~1 menit 15 detik | ~1.100.000 (Join Result) | 96.462 (Fact Table) |
| `03_analysis.py` | ~30 detik | 96.462 | ~200 (Aggregated CSV) |
| `04_features.py` | ~25 detik | 96.462 | 96.462 (Features) |
| `05_train.py` | ~1 menit | 77.198 (Train) | 2 Models |
| `06_evaluate.py` | ~2 menit | 19.264 (Test) | 3 Model Results |

**Catatan Skalabilitas (Scalability Claim):**
Meskipun dataset Olist ini berukuran medium (~100K baris), desain pipeline ini dibuat untuk skalabilitas. Jika volume data bertambah 10x lipat (1 juta pesanan), pipeline PySpark ini dapat dijalankan di klaster terdistribusi (misal: AWS EMR atau Databricks) hanya dengan menambah *worker node*, tanpa perlu mengubah kode logika ETL. Sebaliknya, pendekatan konvensional menggunakan `pandas` diprediksi akan mengalami *Out of Memory* (OOM) pada mesin standar karena keterbatasan RAM saat melakukan join 9 tabel secara in-memory.
