# Naskah Narasi Data — Olist Delivery Analytics

**Proyek:** Analisis Big Data untuk Identifikasi Faktor dan Prediksi Risiko Keterlambatan Pengiriman pada Marketplace Olist Menggunakan Apache Spark  
**Penulis:** Syak  
**Tanggal:** 2 Desember 2026  
**Status:** Draft berdasarkan hasil analisis dan evaluasi yang tersedia

---

## 1. Pembaca Sasaran

1. **Tim operasional logistik Olist** — menggunakan informasi wilayah, kategori produk, dan periode untuk menentukan area yang perlu ditinjau lebih lanjut.
2. **Manajemen Olist** — memperoleh gambaran ringkas mengenai performa pengiriman dan pola keterlambatan.
3. **Tim Data Science** — meninjau hasil eksperimen model prediksi dan menentukan perbaikan berikutnya.

## 2. Pertanyaan yang Dijawab Dashboard

1. Berapa jumlah pesanan dan berapa proporsi pesanan yang terlambat?
2. Customer state mana yang mencatat lateness rate tertinggi?
3. Kategori produk apa yang memiliki lateness rate tertinggi?
4. Bagaimana perubahan lateness rate dari bulan ke bulan selama periode data?
5. Bagaimana performa Logistic Regression Baseline, Logistic Regression Tuned, dan Random Forest dalam memprediksi keterlambatan?
6. Bagaimana perbedaan rata-rata review score antara pesanan tepat waktu dan pesanan terlambat?

## 3. Narasi Konteks–Temuan–Implikasi

### 3.1 Konteks

Dashboard Olist Delivery Analytics menyajikan analisis keterlambatan pengiriman berdasarkan data historis Brazilian E-Commerce Public Dataset by Olist periode 2016–2018. Data dari beberapa tabel telah diintegrasikan menjadi fact table dengan satu baris untuk setiap `order_id`. Analisis berfokus pada performa pengiriman menurut wilayah tujuan, kategori produk, dan waktu pembelian. Selain itu, dashboard menampilkan hasil perbandingan model klasifikasi untuk memperkirakan risiko keterlambatan.

Dari 96.462 pesanan pada fact table, terdapat 6.521 pesanan terlambat dan 89.941 pesanan tepat waktu. Lateness rate keseluruhan adalah 6,76%.

### 3.2 Temuan Utama

**1. Wilayah tujuan dengan lateness rate tertinggi**

Customer state AL mencatat lateness rate tertinggi sebesar **21,41%**, dari **397 pesanan**. Berikutnya adalah MA sebesar 17,43% dari 717 pesanan dan SE sebesar 14,71% dari 333 pesanan. Perbandingan pada grafik state hanya menampilkan wilayah dengan sedikitnya 100 pesanan agar persentase dari jumlah observasi yang sangat kecil tidak mendominasi visualisasi.

Temuan ini menunjukkan bahwa wilayah-wilayah tersebut layak ditinjau lebih lanjut. Namun, tingkat keterlambatan tidak dapat langsung diartikan sebagai kinerja pelanggan atau satu pihak tertentu; kondisi jalur, jarak, dan infrastruktur logistik regional juga perlu dipertimbangkan.

**2. Kategori produk dengan lateness rate tertinggi**

Kategori `audio` mencatat lateness rate tertinggi sebesar **11,85%**, dari **346 pesanan**. Selanjutnya adalah `home_confort` sebesar 9,78% dari 368 pesanan dan `fashion_underwear_beach` sebesar 9,40% dari 117 pesanan. Grafik kategori menampilkan kategori dengan sedikitnya 100 pesanan.

Kategori dengan persentase keterlambatan lebih tinggi dapat menjadi bahan pemeriksaan lebih lanjut terhadap karakteristik produk, proses penanganan, dan estimasi pengiriman. Hasil ini belum membuktikan bahwa karakteristik kategori menjadi penyebab keterlambatan.

**3. Tren keterlambatan per bulan**

Lateness rate tertinggi pada bulan dengan setidaknya 100 pesanan terjadi pada **Maret 2018**, yaitu **18,96%** dari **7.003 pesanan**. Angka tinggi lainnya terlihat pada Februari 2018 sebesar 14,13% dari 6.555 pesanan dan November 2017 sebesar 12,40% dari 7.288 pesanan.

Grafik tren tidak menampilkan bulan dengan jumlah pesanan kurang dari 100. Contohnya September 2016 hanya memiliki satu pesanan, sehingga persentase 100% pada bulan tersebut tidak digunakan untuk membentuk interpretasi tren utama.

Perubahan bulanan menunjukkan bahwa tingkat keterlambatan tidak konstan sepanjang periode pengamatan. Perbedaan distribusi antarperiode perlu dipertimbangkan dalam pengembangan dan evaluasi model prediksi.

**4. Performa model prediksi**

Pada proses validasi, threshold dipilih menggunakan data validation. Threshold terpilih adalah 0,12 untuk Logistic Regression Baseline, 0,12 untuk Random Forest, dan 0,11 untuk Logistic Regression Tuned. Berdasarkan F1 validation, Random Forest memperoleh nilai tertinggi sebesar 0,2012, sedikit di atas Logistic Regression Baseline sebesar 0,2002 dan Logistic Regression Tuned sebesar 0,2000.

Pada final test set, hasilnya berbeda. Logistic Regression Baseline memperoleh F1 kelas terlambat tertinggi sebesar **0,1062**, diikuti Logistic Regression Tuned sebesar **0,0827** dan Random Forest sebesar **0,0431**. Logistic Regression Baseline juga memperoleh PR-AUC 0,0690 dan ROC-AUC 0,7103.

Perbedaan hasil validation dan test mengindikasikan bahwa performa model belum stabil pada periode yang lebih baru. Oleh karena itu, hasil model saat ini masih merupakan eksperimen akademik dan **belum direkomendasikan untuk deployment operasional atau pengiriman notifikasi otomatis**.

**Ringkasan metrik final test set:**

| Model | Threshold | Precision (late) | Recall (late) | F1 (late) | Accuracy | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression Baseline | 0,12 | 0,0711 | 0,2095 | 0,1062 | 0,8768 | 0,0690 | 0,7103 |
| Random Forest | 0,12 | 0,0913 | 0,0282 | 0,0431 | 0,9562 | 0,0486 | 0,5553 |
| Logistic Regression Tuned | 0,11 | 0,0562 | 0,1560 | 0,0827 | 0,8790 | 0,0650 | 0,6997 |

**5. Keterkaitan keterlambatan dan review score**

Pada pesanan yang memiliki review score, rata-rata review untuk pesanan tepat waktu adalah **4,29 dari 5**, sedangkan pesanan terlambat memiliki rata-rata **2,27 dari 5**. Selisih rata-ratanya adalah **2,02 poin**.

Temuan ini menunjukkan adanya hubungan antara status keterlambatan dan penilaian pelanggan pada data yang dianalisis. Hasil tersebut tidak membuktikan bahwa keterlambatan merupakan satu-satunya penyebab rendahnya review score.

### 3.3 Implikasi

Dashboard membantu memusatkan perhatian pada wilayah, kategori, dan periode yang menunjukkan tingkat keterlambatan relatif tinggi. Informasi ini dapat digunakan sebagai dasar pemeriksaan lebih lanjut, bukan sebagai bukti tunggal untuk menentukan penyebab atau pihak yang bertanggung jawab.

Perbedaan hasil validation dan testing juga menunjukkan perlunya evaluasi temporal lanjutan sebelum model dapat dipertimbangkan untuk penggunaan operasional. Hasil analisis review score dapat menjadi konteks tambahan mengenai pengalaman pelanggan, tetapi tidak boleh ditafsirkan sebagai hubungan sebab-akibat.

## 4. Rekomendasi Tindakan

### Rekomendasi 1: Evaluasi Wilayah Prioritas

**Aksi:** Tinjau proses dan jalur pengiriman menuju customer state yang memiliki lateness rate relatif tinggi, dimulai dari AL (21,41%; 397 pesanan), kemudian bandingkan dengan wilayah lain yang memiliki volume pesanan memadai.

**Justifikasi:** AL mencatat persentase keterlambatan tertinggi pada analisis state. Pemeriksaan lanjutan perlu mempertimbangkan jumlah pesanan, jarak, jalur distribusi, dan kondisi logistik regional.

**Indikator pemantauan:** Lateness rate dan jumlah pesanan terlambat per state pada periode pemantauan berikutnya.

### Rekomendasi 2: Evaluasi Kategori Produk Berisiko

**Aksi:** Tinjau karakteristik produk dan proses penanganan pada kategori dengan lateness rate tinggi, dimulai dari kategori `audio` (11,85%; 346 pesanan).

**Justifikasi:** Kategori tersebut mencatat lateness rate tertinggi di antara kategori yang memenuhi batas minimal 100 pesanan. Pemeriksaan dibutuhkan untuk mengetahui apakah ada aspek penanganan atau pengiriman yang relevan.

**Indikator pemantauan:** Lateness rate, jumlah pesanan, dan rata-rata durasi pengiriman per kategori.

### Rekomendasi 3: Tingkatkan Evaluasi Model Sebelum Deployment

**Aksi:** Lakukan analisis kesalahan prediksi, pengujian berbasis beberapa periode waktu (*walk-forward validation*), dan evaluasi ulang threshold pada data validasi sebelum model digunakan dalam proses operasional.

**Justifikasi:** F1 tertinggi pada final test set baru mencapai 0,1062 untuk Logistic Regression Baseline. Random Forest yang unggul tipis pada validation justru memperoleh F1 0,0431 pada test. Hasil tersebut belum cukup kuat untuk mendukung notifikasi otomatis.

**Indikator pemantauan:** F1 kelas late, recall kelas late, precision kelas late, PR-AUC, dan jumlah false negative pada periode pengujian berikutnya.

## 5. Batasan Interpretasi Dashboard

1. Dataset merupakan data historis periode 2016–2018 dan belum tentu mencerminkan kondisi operasional saat ini.
2. Lateness rate merupakan ukuran deskriptif; nilai tinggi tidak dengan sendirinya menjelaskan penyebab keterlambatan.
3. Grafik state dan kategori menggunakan batas minimal 100 pesanan. Grafik bulanan juga mengecualikan bulan dengan kurang dari 100 pesanan.
4. Perbandingan review score hanya dilakukan pada pesanan yang memiliki review score dan tidak membuktikan hubungan sebab-akibat.
5. Performa model pada final test set masih rendah, sehingga hasil prediksi belum layak digunakan sebagai dasar notifikasi otomatis atau deployment.
6. Hasil evaluasi menggunakan satu pembagian waktu; pengujian pada beberapa cutoff waktu masih diperlukan untuk menilai kestabilan performa.

---

**Kesimpulan:** Dashboard Olist Delivery Analytics menunjukkan variasi keterlambatan menurut wilayah, kategori produk, dan periode. Analisis review score memperlihatkan rata-rata penilaian yang lebih rendah pada pesanan terlambat. Eksperimen model telah menghasilkan baseline perbandingan, tetapi performa final test masih terbatas. Karena itu, dashboard saat ini paling tepat digunakan sebagai alat analisis historis dan bahan evaluasi lanjutan, bukan sebagai sistem prediksi operasional siap pakai.