"""
ETL Join 9 tabel Olist → FACT TABLE (1 baris per order_id).

PENTING (revisi):
- order_items & payments di-AGGREGATE dulu untuk menghindari fan-out.
- reviews TIDAK di-join ke fact table (untuk analisis terpisah, hindari leakage).
- Cancelled/undelivered orders dikeluarkan (is_late = null), BUKAN label 0.
"""
from pyspark.sql import SparkSession, Window
from pyspark.sql.functions import (
    avg,
    col,
    count,
    countDistinct,
    datediff,
    desc,
    first,
    lit,
    row_number,
    to_date,
    when,
)
from pyspark.sql.functions import sum as _sum

spark = (
    SparkSession.builder
    .appName("Olist_ETL_Join")  # pyright: ignore[reportAttributeAccessIssue]
    .config("spark.sql.shuffle.partitions", "16")
    .getOrCreate()
)

print("Loading parquet...")
orders    = spark.read.parquet("data/parquet/orders/")
items     = spark.read.parquet("data/parquet/order_items/")
customers = spark.read.parquet("data/parquet/customers/")
products  = spark.read.parquet("data/parquet/products/")
sellers   = spark.read.parquet("data/parquet/sellers/")
payments  = spark.read.parquet("data/parquet/order_payments/")
category  = spark.read.parquet("data/parquet/category_translation/")

# =========================================================
# 1. AGGREGATE ORDER_ITEMS (hindari fan-out)
# =========================================================
print("Aggregating order_items...")
items_enriched = items \
    .join(products.select("product_id", "product_category_name", "product_weight_g"),
          "product_id", "left") \
    .join(sellers.select("seller_id", "seller_state"), "seller_id", "left") \
    .join(category, "product_category_name", "left")

# Dominant category per order (kategori dengan item terbanyak)
w_cat = Window.partitionBy("order_id").orderBy(desc("cat_item_count"))
dominant_cat = items_enriched \
    .groupBy("order_id", "product_category_name_english") \
    .agg(count("*").alias("cat_item_count")) \
    .withColumn("rn", row_number().over(w_cat)) \
    .filter(col("rn") == 1) \
    .select("order_id", col("product_category_name_english").alias("dominant_category"))

# Dominant seller state per order
w_state = Window.partitionBy("order_id").orderBy(desc("state_item_count"))
dominant_seller_state = items_enriched \
    .groupBy("order_id", "seller_state") \
    .agg(count("*").alias("state_item_count")) \
    .withColumn("rn", row_number().over(w_state)) \
    .filter(col("rn") == 1) \
    .select("order_id", col("seller_state").alias("dominant_seller_state"))

# Numeric aggregates per order
items_agg = items_enriched.groupBy("order_id").agg(
    count("*").alias("total_items"),
    _sum("price").alias("total_price"),
    _sum("freight_value").alias("total_freight"),
    avg("product_weight_g").alias("avg_weight_g"),
    countDistinct("product_id").alias("distinct_products"),
    countDistinct("seller_id").alias("distinct_sellers"),
    countDistinct("product_category_name_english").alias("distinct_categories"),
)

items_final = items_agg \
    .join(dominant_cat, "order_id", "left") \
    .join(dominant_seller_state, "order_id", "left")

# =========================================================
# 2. AGGREGATE PAYMENTS
# =========================================================
print("Aggregating payments...")
payments_agg = payments.groupBy("order_id").agg(
    _sum("payment_value").alias("total_payment"),
    count("*").alias("payment_count"),
    first("payment_type").alias("primary_payment_type"),
)

# =========================================================
# 3. BUILD FACT TABLE (1 baris per order_id)
# =========================================================
print("Building fact table (1 row per order)...")
fact = orders \
    .join(customers.select("customer_id", "customer_state", "customer_city",
                           "customer_zip_code_prefix"),
          "customer_id", "inner") \
    .join(items_final, "order_id", "inner") \
    .join(payments_agg, "order_id", "left")

# =========================================================
# 4. DELIVERY FEATURES & LABEL
# =========================================================
fact = fact \
    .withColumn("purchase_date",    to_date("order_purchase_timestamp")) \
    .withColumn("delivered_date",   to_date("order_delivered_customer_date")) \
    .withColumn("estimated_date",   to_date("order_estimated_delivery_date")) \
    .withColumn("estimated_days",   datediff("estimated_date", "purchase_date")) \
    .withColumn("delivery_days",    datediff("delivered_date", "purchase_date")) \
    .withColumn("is_late",
        when(col("delivered_date").isNull(), lit(None).cast("int"))
        .when(col("delivered_date") > col("estimated_date"), lit(1))
        .otherwise(lit(0))
    )

# =========================================================
# 5. FILTER: hanya order dengan label valid
#    Cancelled/undelivered/outlier DIKELUARKAN (bukan label 0)
# =========================================================
total_orders = fact.count()
fact_valid = fact.filter(
    col("delivered_date").isNotNull() &
    col("estimated_date").isNotNull() &
    (col("delivery_days") >= 0) &
    (col("delivery_days") <= 180)
)

valid_count = fact_valid.count()
print(f"\nTotal orders            : {total_orders:,}")
print(f"Valid (delivered+label) : {valid_count:,} ({valid_count/total_orders*100:.1f}%)")
print(f"Excluded (cancelled/etc): {total_orders - valid_count:,}")
print("\nClass balance (valid):")
fact_valid.groupBy("is_late").count().show()

fact_valid.write.mode("overwrite").parquet("data/fact_table/")
print("=== ETL COMPLETE (fact table = 1 row per order_id) ===")
spark.stop()
