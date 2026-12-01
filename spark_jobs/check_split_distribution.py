
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    count,
    sum as spark_sum,
    avg,
    round as spark_round,
    date_format,
    min as spark_min,
    max as spark_max
)

spark = (
    SparkSession.builder
    .appName("Check_Split_Distribution")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")


datasets = {
    "TRAINING": "data/train/",
    "TESTING": "data/test/"
}

for name, path in datasets.items():

    print(f"\n{'=' * 50}")
    print(f"DATASET: {name}")
    print("=" * 50)

    df = spark.read.parquet(path)

    print(f"Total orders: {df.count():,}")

    print("\nRentang tanggal:")

    df.select(
        spark_min("purchase_date").alias("tanggal_awal"),
        spark_max("purchase_date").alias("tanggal_akhir")
    ).show(truncate=False)

    print("\nLateness per bulan:")

    monthly = (
        df.withColumn(
            "month",
            date_format("purchase_date", "yyyy-MM")
        )
        .groupBy("month")
        .agg(
            count("*").alias("total_orders"),
            spark_sum("label").alias("late_orders"),
            spark_round(
                avg("label") * 100, 2
            ).alias("lateness_rate_pct")
        )
        .orderBy("month")
    )

    monthly.show(100, truncate=False)


spark.stop()