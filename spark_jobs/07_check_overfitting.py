from pyspark.sql import SparkSession
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.ml.evaluation import MulticlassClassificationEvaluator

spark = SparkSession.builder.appName("Check_Overfitting").getOrCreate()

# Load data training
train = spark.read.parquet("data/train/")
evaluator = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="f1")

print("=== CEK OVERFITTING (TRAIN F1) ===")

# 1. LR Baseline
lr = LogisticRegression(featuresCol="features", labelCol="label", maxIter=20, regParam=0.0)
lr_model = lr.fit(train)
lr_pred_train = lr_model.transform(train)
lr_f1_train = evaluator.evaluate(lr_pred_train)
print(f"LR Baseline - Train F1: {lr_f1_train:.4f}")

# 2. Random Forest
rf = RandomForestClassifier(featuresCol="features", labelCol="label", numTrees=100, maxDepth=10, seed=42)
rf_model = rf.fit(train)
rf_pred_train = rf_model.transform(train)
rf_f1_train = evaluator.evaluate(rf_pred_train)
print(f"Random Forest - Train F1: {rf_f1_train:.4f}")

spark.stop()
