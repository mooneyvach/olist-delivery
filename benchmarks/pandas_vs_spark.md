# Benchmark: pandas vs Spark pada Olist Dataset

## Skenario
Join 5 tabel (orders, order_items, customers, reviews, products) 
untuk membentuk fact table (112.372 baris).

## Hasil pandas
- Waktu: 1,63 detik
- Memory peak: 243 MB
- Status: SUKSES

## Hasil Spark
- Waktu: 6,17 detik
- Setup: SparkSession (local mode)
- Status: SUKSES

## Kesimpulan
Pada 5-way join dengan skala data ~112 ribu baris, pandas tercatat 3,8x lebih cepat 
dibandingkan Spark karena seluruh data masih muat di RAM (243 MB), sedangkan Spark 
memiliki overhead inisialisasi JVM, scheduling, dan shuffle. Namun, untuk skenario 
yang lebih besar—seperti 9-way join penuh dengan tabel geolocation (1 juta+ baris) 
atau pertumbuhan data skala produksi—pandas berisiko mengalami bottleneck hingga OOM 
pada mesin 8GB RAM. Oleh karena itu, penggunaan distributed processing dengan Spark 
tetap dibutuhkan demi skalabilitas dan kestabilan pipeline jangka panjang.
