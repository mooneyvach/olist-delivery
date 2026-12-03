
"""
A3.4 - Olist Delivery Analysis
Analisis agregasi untuk dashboard dan pengujian H3.
"""
import shutil
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    count,
    sum as spark_sum,
    avg,
    round as spark_round,
    date_format
)


# 1. SPARK SESSION

spark = (
    SparkSession.builder
    .appName("Olist_Delivery_Analysis")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

# CLEAN OUTPUT DIRECTORY

def write_aggregate_csv(dataframe, output_path):
    """
    Membersihkan folder output lama sebelum menyimpan
    hasil agregasi terbaru agar tidak ada CSV duplikat.
    """

    output_dir = Path(output_path)

    if output_dir.exists():
        shutil.rmtree(output_dir)

    dataframe.write.mode("overwrite").option(
        "header", True
    ).csv(str(output_dir))

    print(f"Output berhasil diperbarui: {output_path}")

# 2. LOAD DATA

print("\n=== LOAD DATA ===")

fact = spark.read.parquet("data/fact_table/")
reviews = spark.read.parquet(
    "data/parquet/order_reviews/"
)

print(f"Fact table: {fact.count():,} rows")


# 3. LATENESS PER CUSTOMER STATE

print("\n=== LATENESS BY CUSTOMER STATE ===")

by_state = (
    fact.groupBy("customer_state")
    .agg(
        count("*").alias("total_orders"),
        spark_sum("is_late").alias("late_orders"),
        spark_round(
            spark_sum("is_late") / count("*") * 100,
            2
        ).alias("lateness_rate_pct"),
        spark_round(
            avg("delivery_days"),
            2
        ).alias("avg_delivery_days")
    )
    .orderBy(col("lateness_rate_pct").desc())
)

write_aggregate_csv(by_state, "data/aggregated/by_state/")

by_state.show(10, truncate=False)


# 4. LATENESS PER PRODUCT CATEGORY

print("\n=== LATENESS BY CATEGORY ===")

by_category = (
    fact.filter(col("dominant_category").isNotNull())
    .groupBy("dominant_category")
    .agg(
        count("*").alias("total_orders"),
        spark_sum("is_late").alias("late_orders"),
        spark_round(
            spark_sum("is_late") / count("*") * 100,
            2
        ).alias("lateness_rate_pct")
    )
    .filter(col("total_orders") >= 100)
    .orderBy(col("lateness_rate_pct").desc())
)

write_aggregate_csv(by_category, "data/aggregated/by_category/")

by_category.show(10, truncate=False)


# 5. LATENESS PER MONTH

print("\n=== LATENESS BY MONTH ===")

by_month = (
    fact.withColumn(
        "month",
        date_format("purchase_date", "yyyy-MM")
    )
    .groupBy("month")
    .agg(
        count("*").alias("total_orders"),
        spark_sum("is_late").alias("late_orders"),
        spark_round(
            spark_sum("is_late") / count("*") * 100,
            2
        ).alias("lateness_rate_pct")
    )
    .orderBy("month")
)

write_aggregate_csv(by_month, "data/aggregated/by_month/")

by_month.show(100, truncate=False)


# 6. H3: REVIEW SCORE VS IS_LATE

print("\n=== H3: REVIEW SCORE VS IS_LATE ===")

by_late_review = (
    fact.select("order_id", "is_late")
    .join(
        reviews.select("order_id", "review_score"),
        "order_id",
        "inner"
    )
    .groupBy("is_late")
    .agg(
        count("*").alias("n_orders"),
        spark_round(
            avg("review_score"),
            3
        ).alias("avg_review_score")
    )
    .orderBy("is_late")
)

write_aggregate_csv(by_late_review, "data/aggregated/by_late_review/")

by_late_review.show()


# 7. LATENESS PER SELLER STATE

print("\n=== LATENESS BY SELLER STATE ===")

by_seller_state = (
    fact.filter(
        col("dominant_seller_state").isNotNull()
    )
    .groupBy("dominant_seller_state")
    .agg(
        count("*").alias("total_orders"),
        spark_sum("is_late").alias("late_orders"),
        spark_round(
            spark_sum("is_late") / count("*") * 100,
            2
        ).alias("lateness_rate_pct")
    )
    .orderBy(col("lateness_rate_pct").desc())
)

write_aggregate_csv(by_seller_state, "data/aggregated/by_seller_state/")

by_seller_state.show(10, truncate=False)


# 8. FINISH

print("\n=== ANALYSIS COMPLETE ===")

print("Output berhasil disimpan:")
print("- data/aggregated/by_state/")
print("- data/aggregated/by_category/")
print("- data/aggregated/by_month/")
print("- data/aggregated/by_late_review/")
print("- data/aggregated/by_seller_state/")

spark.stop()