# Dokumentasi Teknis

## Setup Environment

### 1. Install Python 3.10+
### 2. Install Java JDK 11
### 3. Install dependencies
pip install -r requirements.txt

### 4. Set JAVA_HOME (Windows)
setx JAVA_HOME "C:\Program Files\Eclipse Adoptium\jdk-11.0.XX"
### Mac/Linux
export JAVA_HOME=$(/usr/libexec/java_home -v 11)

## Menjalankan Pipeline

### Step 1: Download data
[kaggle CLI atau manual]

### Step 2: Ingest
python spark_jobs/01_ingest.py

### Step 3: ETL join
python spark_jobs/02_etl_join.py

### Step 4: Analysis
python spark_jobs/03_analysis.py

### Step 5: Feature engineering
python spark_jobs/04_features.py

### Step 6: Train model
python spark_jobs/05_train.py

### Step 7: Evaluate
python spark_jobs/06_evaluate.py

### Step 8: Run dashboard
streamlit run dashboard/app.py

## Troubleshooting

### Error: "JAVA_HOME is not set"
→ Install JDK 11, set JAVA_HOME.

### Error: "OutOfMemoryError"
→ Tambah `.config("spark.driver.memory", "4g")` di SparkSession.

### Error: "AnalysisException: cannot resolve column"
→ Cek nama kolom di CSV, case-sensitive.

### Spark job lambat
→ Kurangi `spark.sql.shuffle.partitions` ke 8 untuk dataset 100K rows.

### Dashboard error "FileNotFoundError: data/aggregated/..."
→ Jalankan dulu `python spark_jobs/03_analysis.py`.
