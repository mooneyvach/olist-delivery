# Rancangan Perluasan Real-Time (Konseptual)

Rancangan ini belum diimplementasikan atau diuji. Seluruh proyek saat ini berjalan batch.

## 1. Bagian yang Bernilai Lebih Tinggi Bila Real-Time
1. **Skor risiko pesanan baru**, dihitung sebelum paket diserahkan ke kurir agar bisa diprioritaskan.
2. **Pemantauan lonjakan keterlambatan per state**, tanpa menunggu laporan batch.
3. **Peringatan untuk penjual atau rute** yang tingkat keterlambatannya naik tidak wajar.

## 2. Arsitektur
```text
[Sistem pesanan] -> [Kafka: topik orders] -> [Spark Structured Streaming + pipeline fitur + model]
                 -> [Delta Lake / Parquet] -> [Dashboard + peringatan tim operasional]
```
| Komponen | Pilihan | Alasan |
|---|---|---|
| Antrean kejadian | Kafka | Menampung lonjakan dan dapat diputar ulang |
| Pemrosesan | Spark Structured Streaming | Memakai pipeline fitur dan model MLlib yang sama |
| Penyimpanan | Delta Lake / Parquet | Kolumnar, mendukung audit |
| Peringatan | Ambang dari data validasi | Mengatur peringatan palsu dan pesanan terlewat |
| Dashboard | Streamlit, segar tiap 1 menit | Melanjutkan dashboard yang ada |

Label `is_late` baru diketahui setelah paket tiba atau estimasi terlewat, sehingga evaluasi model berjalan tertunda.

**Tahap awal:** peringatan hanya untuk tim internal. Notifikasi ke pelanggan tidak diaktifkan sebelum performa model memadai.

## 3. Perkiraan Perubahan Nilai Bisnis
| Aspek | Batch | Real-time (diharapkan) |
|---|---|---|
| Waktu skor risiko | Menunggu jadwal batch | Saat pesanan masuk |
| Intervensi | Reaktif | Sebelum serah terima ke kurir |
| Pemantauan wilayah | Berkala | Mendekati langsung |

Rumus manfaat: jumlah pesanan terlambat × recall × proporsi yang berhasil diselamatkan lewat intervensi.

Gambaran dari final test (27 Mei – 29 Agustus 2018), Logistic Regression Baseline: dari 673 pesanan terlambat, 141 terdeteksi dan 532 terlewat, dengan 1.841 peringatan palsu (precision 7,11%). Proporsi yang dapat diselamatkan belum diketahui, sehingga penurunan komplain atau kenaikan review score tidak diklaim.

## 4. Tantangan
- Performa model masih rendah dan menurun pada periode yang lebih baru.
- Fitur saat produksi harus dihitung identik dengan saat pelatihan.
- Peringatan palsu yang banyak membuat tim mengabaikan peringatan.
- Perlu pemantauan drift, pelatihan ulang, biaya infrastruktur, dan perlindungan data.
