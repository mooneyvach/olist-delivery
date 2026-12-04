# Lembar Kepatuhan dan Etika

## 1. Data Pribadi yang Digunakan
| Data | Catatan |
|---|---|
| `customer_id`, `order_id`, `seller_id` | Kode pseudonim |
| `customer_zip_code_prefix`, `customer_city`, `customer_state` | Ikut tersimpan di fact table; model hanya memakai state |
| Koordinat geolocation per prefiks kode pos | Di-ingest, belum dipakai |
| Teks ulasan | Ikut di-ingest, tidak dipakai sebagai fitur |

Dataset tidak memuat nama, surel, nomor telepon, atau alamat lengkap. Karena kombinasi lokasi dan waktu pesanan tetap berisiko untuk identifikasi ulang, data diperlakukan hati-hati dan tim tidak berusaha mengidentifikasi individu.

## 2. Dasar Pemrosesan dan Lisensi
- Dataset publik di Kaggle, lisensi CC BY-NC-SA 4.0: wajib atribusi, non-komersial, turunan dibagikan dengan lisensi sama.
- Dipakai untuk keperluan akademik. Pemakaian komersial memerlukan izin terpisah.
- Rujukan prinsip: UU No. 27 Tahun 2022 (PDP) dan LGPD Brasil (Lei nº 13.709/2018).

## 3. Pengendalian Akses
- Berkas CSV mentah tidak dimaksudkan untuk diunggah ke repositori.
- **Kondisi saat ini:** repositori dapat diakses publik dan memuat data turunan (Parquet) di folder `data/`.
- Tindakan yang disarankan: jadikan repositori privat (anggota tim dan dosen), atau hapus data turunan berisi kolom lokasi rinci.
- Dashboard hanya perlu menampilkan agregasi, tanpa kode pos atau koordinat.

## 4. Risiko Ketidakadilan Hasil
- Model dapat memberi skor risiko lebih tinggi pada wilayah tertentu (misalnya AL 21,41% dan MA 17,43% keterlambatan).
- Temuan dibingkai sebagai persoalan logistik wilayah yang perlu ditinjau, bukan kualitas pelanggan atau penjual.
- Skor risiko tidak boleh dipakai untuk membatasi layanan atau menaikkan biaya bagi wilayah tertentu.
- Peringatan palsu masih banyak, sehingga keputusan harus tetap ditinjau manusia.

## 5. Rekomendasi Tata Kelola
- **Minimisasi:** buang kota dan prefiks kode pos dari data yang dibagikan.
- **Retensi:** simpan salinan data hanya selama proyek dan penilaian berlangsung.
- **Audit:** skrip transformasi disimpan di repositori agar dapat ditelusuri.
- **Jika masuk produksi:** perlu perjanjian pemrosesan data, kontrol akses berbasis peran, dan pemantauan bias per wilayah.
