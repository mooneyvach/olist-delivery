
"""
Training Model Olist Delivery Analytics

Model:
1. Logistic Regression (baseline)
2. Random Forest (comparison)

Data split:
80% data paling awal  = Training
20% data paling baru  = Testing
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit

from pyspark.ml.classification import (
    LogisticRegression,
    RandomForestClassifier
)


def split_by_date(df, ratio=0.8):
    """
    Membagi data berdasarkan tanggal pembelian.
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

# 1. SPARK SESSION

spark = (
    SparkSession.builder
    .appName("Olist_Model_Training")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

# 2. LOAD FEATURE DATA

print("\n=== LOAD FEATURE DATA ===")

df = spark.read.parquet("data/fact_table_model/")

df = df.filter(
    col("purchase_date").isNotNull()
    & col("features").isNotNull()
    & col("label").isNotNull()
)

total = df.count()

print(f"Total data: {total:,}")


# 3. TIME-BASED SPLIT (80:20) BERDASARKAN TANGGAL

print("\n=== TIME-BASED SPLIT ===")

train, test, cutoff_date = split_by_date(
    df,
    ratio=0.8
)

print(f"Cutoff date : {cutoff_date}")
print(f"Training rows: {train.count():,}")
print(f"Testing rows : {test.count():,}")

print("\nTraining date range:")
train.selectExpr(
    "min(purchase_date) AS start_date",
    "max(purchase_date) AS end_date"
).show()

print("Testing date range:")
test.selectExpr(
    "min(purchase_date) AS start_date",
    "max(purchase_date) AS end_date"
).show()

print("\nTraining label distribution:")
train.groupBy("label").count().orderBy("label").show()

print("Testing label distribution:")
test.groupBy("label").count().orderBy("label").show()

# 4. SAVE TRAINING AND TESTING DATA

print("\n=== SAVE TRAIN AND TEST DATA ===")

train.write.mode("overwrite").parquet("data/train/")
test.write.mode("overwrite").parquet("data/test/")

print("Training dan testing data berhasil disimpan.")

# 5. TRAIN LOGISTIC REGRESSION

print("\n=== TRAIN LOGISTIC REGRESSION ===")

lr = LogisticRegression(
    featuresCol="features",
    labelCol="label",
    maxIter=20,
    regParam=0.0
)

lr_model = lr.fit(train)

lr_model.write().overwrite().save("models/lr_baseline/")

pred_lr = lr_model.transform(test)

pred_lr.write.mode("overwrite").parquet(
    "data/aggregated/pred_baseline/"
)

print("Logistic Regression berhasil dilatih.")
print("Model tersimpan di models/lr_baseline/")

# 6. TRAIN RANDOM FOREST

print("\n=== TRAIN RANDOM FOREST ===")

rf = RandomForestClassifier(
    featuresCol="features",
    labelCol="label",
    numTrees=100,
    maxDepth=10,
    seed=42
)

rf_model = rf.fit(train)

rf_model.write().overwrite().save("models/rf_baseline/")

pred_rf = rf_model.transform(test)

pred_rf.write.mode("overwrite").parquet(
    "data/aggregated/pred_rf/"
)

print("Random Forest berhasil dilatih.")
print("Model tersimpan di models/rf_baseline/")

# 7. TRAINING COMPLETE

print("\n=== TRAINING COMPLETE ===")

print("Hasil training:")
print("- data/train/")
print("- data/test/")
print("- models/lr_baseline/")
print("- models/rf_baseline/")
print("- data/aggregated/pred_baseline/")
print("- data/aggregated/pred_rf/")

spark.stop()