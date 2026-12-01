
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("Check_Fact_Table")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

# Membaca fact table hasil ETL
fact = spark.read.parquet("data/fact_table/")

# 1. Jumlah baris
print("\n=== TOTAL DATA ===")
print(f"Total rows: {fact.count():,}")

# 2. Struktur kolom
print("\n=== STRUKTUR KOLOM ===")
fact.printSchema()

# 3. Distribusi label
print("\n=== DISTRIBUSI IS_LATE ===")
fact.groupBy("is_late").count().show()

# 4. Keunikan order_id
print("\n=== CEK ORDER ID ===")
print(f"Unique order_id: {fact.select('order_id').distinct().count():,}")

# 5. Cek beberapa contoh data
print("\n=== CONTOH DATA ===")
fact.show(5, truncate=False)

spark.stop()