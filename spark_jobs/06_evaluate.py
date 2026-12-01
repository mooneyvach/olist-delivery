
"""
A3.9 - Model Evaluation & Threshold Tuning
Olist Delivery Analytics

Metode:
1. Train-validation-test berbasis waktu.
2. Logistic Regression baseline.
3. Random Forest.
4. Logistic Regression dengan 3-fold CV.
5. Threshold tuning menggunakan VALIDATION saja.
6. Final evaluation menggunakan TEST saja.

Test set tidak digunakan untuk memilih threshold.
"""

import os
import pandas as pd

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, when, lit,
    sum as spark_sum
)

from pyspark.ml.classification import (
    LogisticRegression,
    RandomForestClassifier
)

from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.tuning import ParamGridBuilder, CrossValidator
from pyspark.ml.functions import vector_to_array


# 1. SPARK SESSION


spark = (
    SparkSession.builder
    .appName("Olist_Model_Evaluation")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


# 2. CONFIGURATION

TRAIN_PATH = "data/train/"
TEST_PATH = "data/test/"

MODEL_OUTPUT = "models/evaluation/"

AGGREGATED_OUTPUT = "data/aggregated/"

# Kandidat threshold yang diuji hanya pada validation.
THRESHOLDS = (
    [0.001, 0.002, 0.005]
    + [round(i / 100, 2) for i in range(1, 51)]
)


# 3. LOAD OUTER TRAIN AND TEST


print("\n=== LOAD TRAINING AND TEST DATA ===")

if not os.path.exists(TRAIN_PATH):
    raise FileNotFoundError(
        "Data training tidak ditemukan. Jalankan 05_train.py."
    )

if not os.path.exists(TEST_PATH):
    raise FileNotFoundError(
        "Data testing tidak ditemukan. Jalankan 05_train.py."
    )

train = spark.read.parquet(TRAIN_PATH)
test = spark.read.parquet(TEST_PATH)

train = train.filter(
    col("purchase_date").isNotNull()
    & col("features").isNotNull()
    & col("label").isNotNull()
)

test = test.filter(
    col("purchase_date").isNotNull()
    & col("features").isNotNull()
    & col("label").isNotNull()
)

train = train.cache()
test = test.cache()

print(f"Outer training : {train.count():,}")
print(f"Final testing  : {test.count():,}")



# 4. CHRONOLOGICAL TRAIN-VALIDATION SPLIT

print("\n=== SPLIT TRAIN INTO SUB-TRAIN AND VALIDATION ===")


def chronological_split(df, train_ratio=0.8):
    """
    Membagi data secara kronologis berdasarkan tanggal.
    Satu tanggal tidak boleh masuk ke dua kelompok.
    """

    daily_counts = (
        df.groupBy("purchase_date")
        .count()
        .orderBy("purchase_date")
        .collect()
    )

    if len(daily_counts) < 2:
        raise ValueError(
            "Jumlah tanggal tidak cukup untuk pembagian data."
        )

    total_rows = sum(
        int(row["count"]) for row in daily_counts
    )

    target_rows = total_rows * train_ratio

    cumulative = 0
    best_gap = float("inf")
    cutoff_date = None

    for row in daily_counts[:-1]:
        cumulative += int(row["count"])

        gap = abs(cumulative - target_rows)

        if gap < best_gap:
            best_gap = gap
            cutoff_date = row["purchase_date"]

    sub_train = df.filter(
        col("purchase_date") <= lit(cutoff_date)
    )

    validation = df.filter(
        col("purchase_date") > lit(cutoff_date)
    )

    return sub_train, validation, cutoff_date


model_train, validation, validation_cutoff = chronological_split(
    train,
    train_ratio=0.8
)

model_train = model_train.cache()
validation = validation.cache()

print(f"Validation cutoff date: {validation_cutoff}")

print(f"\nSub-training : {model_train.count():,}")
print(f"Validation   : {validation.count():,}")
print(f"Final testing: {test.count():,}")

print("\nSub-training date range:")
model_train.selectExpr(
    "min(purchase_date) AS start_date",
    "max(purchase_date) AS end_date"
).show()

print("Validation date range:")
validation.selectExpr(
    "min(purchase_date) AS start_date",
    "max(purchase_date) AS end_date"
).show()

print("Final testing date range:")
test.selectExpr(
    "min(purchase_date) AS start_date",
    "max(purchase_date) AS end_date"
).show()


def show_label_distribution(df, name):

    print(f"\n{name}")

    df.groupBy("label").count().orderBy("label").show()


show_label_distribution(model_train, "SUB-TRAIN LABEL")
show_label_distribution(validation, "VALIDATION LABEL")
show_label_distribution(test, "TEST LABEL")


def check_both_classes(df, name):

    labels = {
        row["label"]
        for row in df.select("label").distinct().collect()
    }

    if not {0.0, 1.0}.issubset(labels):
        raise ValueError(
            f"{name} tidak memiliki kedua kelas (0 dan 1). "
            "Evaluasi binary classification tidak dapat dilanjutkan."
        )


check_both_classes(model_train, "Sub-training")
check_both_classes(validation, "Validation")
check_both_classes(test, "Testing")


# 5. EVALUATION FUNCTIONS

pr_evaluator = BinaryClassificationEvaluator(
    labelCol="label",
    rawPredictionCol="rawPrediction",
    metricName="areaUnderPR"
)

roc_evaluator = BinaryClassificationEvaluator(
    labelCol="label",
    rawPredictionCol="rawPrediction",
    metricName="areaUnderROC"
)


def collect_probability_scores(model, dataset):

    predictions = model.transform(dataset)

    scores = predictions.select(
        col("label").cast("int").alias("label"),
        vector_to_array(
            col("probability")
        ).getItem(1).alias("prob_late")
    ).toPandas()

    scores = scores.dropna()

    if scores.empty:
        raise ValueError("Probability validation kosong.")

    return scores


def calculate_binary_metrics(y_true, y_pred):

    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall)
        else 0.0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "predicted_late": tp + fp
    }


# 6. THRESHOLD SELECTION ON VALIDATION ONLY

print("\n=== THRESHOLD TUNING ON VALIDATION ===")

threshold_curves = []
selected_thresholds = []


def select_best_threshold(model, model_name):

    print(f"\nMenguji threshold: {model_name}")

    # Hanya membaca probabilitas dari VALIDATION.
    scores = collect_probability_scores(
        model,
        validation
    )

    y_true = scores["label"].to_numpy()
    y_prob = scores["prob_late"].to_numpy()

    print(f"Validation rows: {len(scores):,}")
    print(f"Actual late: {(y_true == 1).sum():,}")

    model_curve = []

    for threshold in THRESHOLDS:

        y_pred = (y_prob >= threshold).astype(int)

        metrics = calculate_binary_metrics(
            y_true,
            y_pred
        )

        record = {
            "model": model_name,
            "threshold": threshold,
            **metrics
        }

        model_curve.append(record)
        threshold_curves.append(record)

    # F1 tertinggi menjadi prioritas.
    # Jika F1 sama, pilih Recall lebih tinggi.
    # Jika masih sama, pilih Precision lebih tinggi.
    # Jika masih sama, pilih threshold lebih tinggi.

    best = max(
        model_curve,
        key=lambda x: (
            x["f1"],
            x["recall"],
            x["precision"],
            x["threshold"]
        )
    )

    print(f"Best threshold : {best['threshold']}")
    print(f"Validation F1  : {best['f1']:.4f}")
    print(f"Validation Precision: {best['precision']:.4f}")
    print(f"Validation Recall   : {best['recall']:.4f}")
    print(f"Predicted late      : {best['predicted_late']}")

    if best["f1"] == 0:
        print(
            "WARNING: Tidak ada threshold kandidat "
            "yang berhasil mendeteksi kelas late."
        )

    selected_thresholds.append(best)

    return best["threshold"]


# 7. TRAIN BASELINE LOGISTIC REGRESSION

print("\n=== TRAIN BASELINE LOGISTIC REGRESSION ===")

lr_baseline = LogisticRegression(
    featuresCol="features",
    labelCol="label",
    maxIter=20,
    regParam=0.0
)

model_lr_baseline = lr_baseline.fit(model_train)

threshold_lr_baseline = select_best_threshold(
    model_lr_baseline,
    "Logistic Regression Baseline"
)


# 8. TRAIN RANDOM FOREST

print("\n=== TRAIN RANDOM FOREST ===")

rf = RandomForestClassifier(
    featuresCol="features",
    labelCol="label",
    numTrees=100,
    maxDepth=10,
    seed=42
)

model_rf = rf.fit(model_train)

threshold_rf = select_best_threshold(
    model_rf,
    "Random Forest"
)


# 9. TUNE LOGISTIC REGRESSION USING CROSS VALIDATION

print("\n=== LOGISTIC REGRESSION GRID SEARCH ===")

lr_tuning = LogisticRegression(
    featuresCol="features",
    labelCol="label",
    maxIter=20
)

param_grid = (
    ParamGridBuilder()
    .addGrid(
        lr_tuning.regParam,
        [0.01, 0.1, 1.0]
    )
    .build()
)

cv_evaluator = BinaryClassificationEvaluator(
    labelCol="label",
    rawPredictionCol="rawPrediction",
    metricName="areaUnderPR"
)

cross_validator = CrossValidator(
    estimator=lr_tuning,
    estimatorParamMaps=param_grid,
    evaluator=cv_evaluator,
    numFolds=3,
    parallelism=1,
    seed=42
)

print("Mulai 3-fold Cross Validation...")
print("Grid regParam: 0.01, 0.1, 1.0")
print("Evaluator: PR-AUC")

cv_model = cross_validator.fit(model_train)

model_lr_tuned = cv_model.bestModel

best_reg = model_lr_tuned.getRegParam()

print(f"\nBest regParam: {best_reg}")


# 10. TUNE THRESHOLD FOR TUNED LR

print("\n=== TUNED LR THRESHOLD SELECTION ===")

threshold_lr_tuned = select_best_threshold(
    model_lr_tuned,
    "Logistic Regression Tuned"
)


# 11. SAVE VALIDATED MODELS

print("\n=== SAVE VALIDATED MODELS ===")

os.makedirs(MODEL_OUTPUT, exist_ok=True)
os.makedirs(AGGREGATED_OUTPUT, exist_ok=True)

model_lr_baseline.write().overwrite().save(
    MODEL_OUTPUT + "lr_baseline/"
)

model_rf.write().overwrite().save(
    MODEL_OUTPUT + "random_forest/"
)

model_lr_tuned.write().overwrite().save(
    MODEL_OUTPUT + "lr_tuned/"
)

print("Validated models berhasil disimpan.")


# 12. SAVE THRESHOLD SELECTION RESULTS

print("\n=== SAVE VALIDATION THRESHOLDS ===")

threshold_curve_df = pd.DataFrame(threshold_curves)

threshold_curve_df.to_csv(
    AGGREGATED_OUTPUT + "threshold_search.csv",
    index=False
)

threshold_selection_df = pd.DataFrame(selected_thresholds)

threshold_selection_df.to_csv(
    AGGREGATED_OUTPUT + "threshold_selection.csv",
    index=False
)

print("\nSelected thresholds:")

print(
    threshold_selection_df[
        [
            "model",
            "threshold",
            "precision",
            "recall",
            "f1"
        ]
    ].to_string(index=False)
)


# 13. APPLY SELECTED THRESHOLDS TO FINAL TEST

print("\n=== FINAL EVALUATION ON UNTOUCHED TEST DATA ===")

def apply_threshold(model, dataset, threshold):

    predictions = model.transform(dataset)

    late_probability = vector_to_array(
        col("probability")
    ).getItem(1)

    return predictions.withColumn(
        "prediction",
        when(
            late_probability >= lit(float(threshold)),
            lit(1.0)
        ).otherwise(lit(0.0))
    )


def evaluate_test(model, model_name, threshold, output_path):

    predictions = apply_threshold(
        model,
        test,
        threshold
    )

    # Confusion matrix
    counts = predictions.agg(

        spark_sum(
            when(
                (col("label") == 1)
                & (col("prediction") == 1),
                1
            ).otherwise(0)
        ).alias("tp"),

        spark_sum(
            when(
                (col("label") == 0)
                & (col("prediction") == 1),
                1
            ).otherwise(0)
        ).alias("fp"),

        spark_sum(
            when(
                (col("label") == 0)
                & (col("prediction") == 0),
                1
            ).otherwise(0)
        ).alias("tn"),

        spark_sum(
            when(
                (col("label") == 1)
                & (col("prediction") == 0),
                1
            ).otherwise(0)
        ).alias("fn")

    ).first()

    tp = int(counts["tp"] or 0)
    fp = int(counts["fp"] or 0)
    tn = int(counts["tn"] or 0)
    fn = int(counts["fn"] or 0)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0

    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )

    # PR-AUC dan ROC-AUC tidak bergantung pada threshold.
    pr_auc = pr_evaluator.evaluate(predictions)
    roc_auc = roc_evaluator.evaluate(predictions)

    print(f"\n=== {model_name} ===")
    print(f"Threshold  : {threshold}")
    print(f"TP         : {tp}")
    print(f"FP         : {fp}")
    print(f"TN         : {tn}")
    print(f"FN         : {fn}")
    print(f"Precision  : {precision:.4f}")
    print(f"Recall     : {recall:.4f}")
    print(f"F1-score   : {f1:.4f}")
    print(f"Accuracy   : {(tp + tn) / (tp + tn + fp + fn):.4f}")
    print(f"PR-AUC     : {pr_auc:.4f}")
    print(f"ROC-AUC    : {roc_auc:.4f}")

    # Simpan prediksi untuk dashboard.
    predictions.write.mode("overwrite").parquet(
        output_path
    )

    return {
        "model": model_name,
        "threshold": threshold,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(
            (tp + tn) / (tp + tn + fp + fn), 4
        ),
        "pr_auc": round(pr_auc, 4),
        "auc_roc": round(roc_auc, 4),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn
    }


# 14. EVALUATE ALL MODELS ON TEST

final_results = []

final_results.append(
    evaluate_test(
        model_lr_baseline,
        "Logistic Regression Baseline",
        threshold_lr_baseline,
        AGGREGATED_OUTPUT + "pred_baseline/"
    )
)

final_results.append(
    evaluate_test(
        model_rf,
        "Random Forest",
        threshold_rf,
        AGGREGATED_OUTPUT + "pred_rf/"
    )
)

final_results.append(
    evaluate_test(
        model_lr_tuned,
        "Logistic Regression Tuned",
        threshold_lr_tuned,
        AGGREGATED_OUTPUT + "pred_tuned/"
    )
)


# 15. SAVE FINAL MODEL COMPARISON

print("\n=== FINAL MODEL COMPARISON ===")

comparison_df = pd.DataFrame(final_results)

comparison_df.to_csv(
    AGGREGATED_OUTPUT + "model_comparison.csv",
    index=False
)

print(
    comparison_df[
        [
            "model",
            "threshold",
            "precision",
            "recall",
            "f1",
            "accuracy",
            "pr_auc",
            "auc_roc"
        ]
    ].to_string(index=False)
)


# 16. MODEL SELECTION BASED ON VALIDATION

print("\n=== MODEL SELECTION BASED ON VALIDATION ===")

selected_model = max(
    selected_thresholds,
    key=lambda x: (
        x["f1"],
        x["recall"],
        x["precision"]
    )
)

print(f"Selected model : {selected_model['model']}")
print(f"Threshold      : {selected_model['threshold']}")
print(f"Validation F1  : {selected_model['f1']:.4f}")

print("\nTEST SET WAS USED ONLY FOR FINAL EVALUATION.")
print("Threshold selection did not use test labels.")


# 17. COMPLETE

print("\n=== EVALUATION COMPLETE ===")

print("Output utama:")
print("- data/aggregated/threshold_search.csv")
print("- data/aggregated/threshold_selection.csv")
print("- data/aggregated/model_comparison.csv")

print("\nValidated models:")
print("- models/evaluation/lr_baseline/")
print("- models/evaluation/random_forest/")
print("- models/evaluation/lr_tuned/")

spark.stop()