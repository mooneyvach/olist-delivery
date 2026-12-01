# benchmarks/spark_test.py
import time

from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("Benchmark").getOrCreate()  # pyright: ignore[reportAttributeAccessIssue]

t0 = time.time()
orders = spark.read.parquet("data/parquet/orders/")
items = spark.read.parquet("data/parquet/order_items/")
customers = spark.read.parquet("data/parquet/customers/")
reviews = spark.read.parquet("data/parquet/order_reviews/")
products = spark.read.parquet("data/parquet/products/")

merged = orders.join(items, "order_id") \
              .join(customers, "customer_id") \
              .join(reviews, "order_id") \
              .join(products, "product_id")

count = merged.count()
t1 = time.time()
print(f"Spark join 5 tabel: {t1-t0:.2f} detik, {count:,} rows")
spark.stop()
