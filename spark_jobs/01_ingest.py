"""
Ingest 9 CSV Olist → Parquet untuk efisiensi downstream.
"""
import os

from pyspark.sql import SparkSession

os.environ['JAVA_HOME'] = r"C:\Program Files\Eclipse Adoptium\jdk-17.0.21.10002-hotspot"
os.environ['HADOOP_HOME'] = r'C:\hadoop'
os.environ['hadoop.home.dir'] = r'C:\hadoop'

spark = (
    SparkSession.builder
    .appName("Olist_Ingest")  # pyright: ignore[reportAttributeAccessIssue]
    .config("spark.hadoop.io.nativeio.native.lib.available", "false")
    .config("spark.hadoop.hadoop.native.lib", "false")
    .config("spark.hadoop.fs.file.impl", "org.apache.hadoop.fs.RawLocalFileSystem")
    .getOrCreate()
)

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

for table_name, filename in TABLES.items():
    path = f"data/raw/{filename}"
    if not os.path.exists(path):
        print(f"[SKIP] {filename} not found")
        continue

    df = spark.read.csv(path, header=True, inferSchema=True)
    row_count = df.count()
    print(f"[OK] {table_name}: {row_count:,} rows, {len(df.columns)} cols")

    df.write.mode("overwrite").parquet(f"data/parquet/{table_name}/")
    print(f"     → saved to data/parquet/{table_name}/")

print("\n=== INGEST COMPLETE ===")
spark.stop()
