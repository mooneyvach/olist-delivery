from pyspark.sql import SparkSession
from pyspark.sql.functions import when, col
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator

import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

spark = SparkSession.builder.appName("Improve_Model").getOrCreate()

# 1. Load data train (yang sudah ada di data/train/)
train = spark.read.parquet("data/train/")
test = spark.read.parquet("data/test/")

# 2. BUAT CLASS WEIGHTS (Kunci utama!)
# Kita hitung jumlah kelas 0 dan 1 di train
count_0 = train.filter(col("label") == 0.0).count()
count_1 = train.filter(col("label") == 1.0).count()
total = count_0 + count_1

# Beri bobot lebih berat ke kelas 1 (late)
weight_0 = total / (2.0 * count_0)
weight_1 = total / (2.0 * count_1)

print(f"Bobot kelas 0 (On-time): {weight_0:.4f}")
print(f"Bobot kelas 1 (Late): {weight_1:.4f}")

# Tambahkan kolom weight ke dataframe
train_weighted = train.withColumn("weight",
    when(col("label") == 0.0, weight_0).otherwise(weight_1)
)

# 3. TRAIN ULANG LOGISTIC REGRESSION DENGAN WEIGHTS
print("Melatih ulang LR dengan Class Weights...")
lr = LogisticRegression(featuresCol="features", labelCol="label", weightCol="weight", maxIter=20)
model_weighted = lr.fit(train_weighted)

# 4. EVALUASI DI TEST SET
pred = model_weighted.transform(test)

# Hitung manual F1, Recall, Precision
tp = pred.filter((col("label") == 1.0) & (col("prediction") == 1.0)).count()
fp = pred.filter((col("label") == 0.0) & (col("prediction") == 1.0)).count()
fn = pred.filter((col("label") == 1.0) & (col("prediction") == 0.0)).count()
tn = pred.filter((col("label") == 0.0) & (col("prediction") == 0.0)).count()

precision = tp / (tp + fp) if (tp + fp) > 0 else 0
recall = tp / (tp + fn) if (tp + fn) > 0 else 0
f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

print("\n=== HASIL TEST DENGAN CLASS WEIGHTS ===")
print(f"TP (Late terdeteksi): {tp}")
print(f"FN (Late terlewat): {fn}")
print(f"Precision: {precision:.4f}")
print(f"Recall: {recall:.4f}")
print(f"F1-Score: {f1:.4f}")

# Simpan model ke folder models/
model_weighted.write().overwrite().save("models/lr_weighted/")

# Simpan hasil prediksi ke CSV agar bisa dipakai di dashboard
# Konversi probabilitas jadi format yang mudah dibaca
from pyspark.sql.functions import udf
from pyspark.sql.types import DoubleType

extract_prob = udf(lambda v: float(v[1]), DoubleType())
pred_with_prob = pred.select("order_id", "label", "prediction", extract_prob("probability").alias("prob_late"))
pred_with_prob.write.mode("overwrite").csv("data/aggregated/pred_weighted/", header=True)

spark.stop()
