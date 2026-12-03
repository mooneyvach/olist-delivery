
"""
Feature Engineering Olist Delivery Analytics

Tujuan:
- Mengolah fact table menjadi fitur model.
- Menghindari data leakage.
- Menyimpan hasil ke data/fact_table_model/.
"""
import json
from pathlib import Path
from pyspark.sql import SparkSession, Window
from pyspark.sql.functions import (
    col, when, lit, coalesce,
    dayofweek, hour, month, to_timestamp,
    row_number, desc, asc
)
from pyspark.ml.feature import StringIndexer, VectorAssembler
from pyspark.ml import Pipeline

# 1. SPARK SESSION

spark = (
    SparkSession.builder
    .appName("Olist_Feature_Engineering")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

# 2. LOAD FACT TABLE

print("\n=== LOAD FACT TABLE ===")

fact = spark.read.parquet("data/fact_table/")

print(f"Total data awal: {fact.count():,}")

# 3. FILTER DATA VALID

print("\n=== FILTER DATA ===")

df = fact.filter(
    col("is_late").isNotNull()
    & col("estimated_days").isNotNull()
    & (col("estimated_days") > 0)
    & col("total_items").isNotNull()
    & col("total_price").isNotNull()
    & col("purchase_date").isNotNull()
    & col("order_purchase_timestamp").isNotNull()
)

print(f"Data setelah filtering: {df.count():,}")

# 4. HANDLE MISSING VALUES

print("\n=== HANDLE MISSING VALUES ===")

df = (
    df
    .withColumn(
        "total_freight",
        coalesce(col("total_freight"), lit(0.0))
    )
    .withColumn(
        "avg_weight_g",
        coalesce(col("avg_weight_g"), lit(0.0))
    )
    .withColumn(
        "distinct_categories",
        coalesce(col("distinct_categories"), lit(0))
    )
    .withColumn(
        "distinct_sellers",
        coalesce(col("distinct_sellers"), lit(0))
    )
    .withColumn(
        "customer_state",
        coalesce(col("customer_state"), lit("unknown"))
    )
    .withColumn(
        "dominant_seller_state",
        coalesce(col("dominant_seller_state"), lit("unknown"))
    )
)

# 5. TIME FEATURES

print("\n=== TIME FEATURES ===")

df = (
    df
    .withColumn(
        "purchase_ts",
        to_timestamp("order_purchase_timestamp")
    )
    .withColumn(
        "purchase_dow",
        dayofweek("purchase_ts")
    )
    .withColumn(
        "purchase_hour",
        hour("purchase_ts")
    )
    .withColumn(
        "purchase_month",
        month("purchase_ts")
    )
)


def split_by_date(df, ratio=0.8):
    """
    Membagi data berdasarkan tanggal.
    Satu tanggal tidak boleh masuk ke dua kelompok.
    """

    daily_counts = (
        df.groupBy("purchase_date")
        .count()
        .orderBy("purchase_date")
        .collect()
    )

    if len(daily_counts) < 2:
        raise ValueError("Tanggal data tidak cukup untuk split.")

    total_rows = sum(int(row["count"]) for row in daily_counts)
    target_rows = total_rows * ratio

    cumulative = 0
    best_gap = float("inf")
    cutoff_date = None

    for row in daily_counts[:-1]:
        cumulative += int(row["count"])
        gap = abs(cumulative - target_rows)

        if gap < best_gap:
            best_gap = gap
            cutoff_date = row["purchase_date"]

    earlier = df.filter(
        col("purchase_date") <= lit(cutoff_date)
    )

    later = df.filter(
        col("purchase_date") > lit(cutoff_date)
    )

    return earlier, later, cutoff_date


# 6. TIME-BASED TRAINING REFERENCE

print("\n=== PREPARE TRAINING REFERENCE ===")

train_reference, remaining_data, feature_cutoff = split_by_date(
    df,
    ratio=0.8
)

total_rows = df.count()

print(f"Total data: {total_rows:,}")
print(f"Training reference: {train_reference.count():,}")
print(f"Remaining data: {remaining_data.count():,}")
print(f"Cutoff date: {feature_cutoff}")

# 7. CATEGORY GROUPING

print("\n=== CATEGORY GROUPING ===")

top_categories = [
    row["dominant_category"]
    for row in (
        train_reference
        .filter(col("dominant_category").isNotNull())
        .groupBy("dominant_category")
        .count()
        .orderBy(desc("count"), asc("dominant_category"))
        .limit(20)
        .collect()
    )
]

df = df.withColumn(
    "category_group",
    when(
        col("dominant_category").isin(top_categories),
        col("dominant_category")
    ).otherwise(lit("other"))
)

print(f"Jumlah kategori utama: {len(top_categories)}")

# 8. FIT STRING INDEXER PADA DATA TRAINING

print("\n=== CATEGORICAL ENCODING ===")

# Tambahkan category_group ke data referensi training
train_reference = train_reference.withColumn(
    "category_group",
    when(
        col("dominant_category").isin(top_categories),
        col("dominant_category")
    ).otherwise(lit("other"))
)

cat_cols = [
    "customer_state",
    "dominant_seller_state",
    "category_group"
]

indexers = [
    StringIndexer(
        inputCol=c,
        outputCol=f"{c}_idx",
        handleInvalid="keep"
    )
    for c in cat_cols
]

# 9. NUMERICAL FEATURES

num_cols = [
    "estimated_days",
    "total_items",
    "total_price",
    "total_freight",
    "avg_weight_g",
    "distinct_categories",
    "distinct_sellers",
    "purchase_dow",
    "purchase_hour",
    "purchase_month"
]

feature_cols = num_cols + [
    f"{c}_idx" for c in cat_cols
]

# 10. VECTOR ASSEMBLER & PIPELINE

assembler = VectorAssembler(
    inputCols=feature_cols,
    outputCol="features",
    handleInvalid="skip"
)

pipeline = Pipeline(
    stages=indexers + [assembler]
)

# Fit hanya dengan training reference
pipeline_model = pipeline.fit(train_reference)

# SAVE PREPROCESSING PIPELINE

print("\n=== SAVE PREPROCESSING PIPELINE ===")

Path("models").mkdir(parents=True, exist_ok=True)

# Simpan fitted StringIndexer dan VectorAssembler
pipeline_model.write().overwrite().save(
    "models/feature_pipeline/"
)

# Simpan metadata kategori dan urutan fitur
pipeline_metadata = {
    "top_categories": top_categories,
    "categorical_columns": cat_cols,
    "numerical_columns": num_cols,
    "feature_columns": feature_cols
}

with open(
    "models/feature_pipeline_metadata.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        pipeline_metadata,
        f,
        ensure_ascii=False,
        indent=4
    )

print("Pipeline tersimpan di models/feature_pipeline/")
print("Metadata tersimpan di models/feature_pipeline_metadata.json")

# Transform seluruh data menggunakan pipeline hasil training
df_model = pipeline_model.transform(df)

# 11. FINAL DATASET

print("\n=== FINAL DATASET ===")

df_final = df_model.select(
    "order_id",
    "purchase_date",
    "features",
    col("is_late").cast("double").alias("label")
)

print(f"Total data model: {df_final.count():,}")

print("\nDistribusi label:")
df_final.groupBy("label").count().orderBy("label").show()

# 12. SAVE MODEL DATA

output_path = "data/fact_table_model/"

df_final.write.mode("overwrite").parquet(output_path)

print(f"\nData berhasil disimpan ke: {output_path}")
print("=== FEATURE ENGINEERING COMPLETE ===")

spark.stop()