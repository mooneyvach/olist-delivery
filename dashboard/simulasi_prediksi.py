
import os
import sys
import json
from pathlib import Path
from datetime import date

import streamlit as st

# 1. PROJECT CONFIGURATION

PROJECT_DIR = Path(__file__).resolve().parents[1]

os.environ["HADOOP_HOME"] = r"C:\hadoop"
hadoop_bin = str(Path(os.environ["HADOOP_HOME"]) / "bin")

if hadoop_bin not in os.environ.get("PATH", "").split(os.pathsep):
    os.environ["PATH"] = hadoop_bin + os.pathsep + os.environ.get("PATH", "")

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

MODEL_PATH = PROJECT_DIR / "models" / "lr_weighted"
PIPELINE_PATH = PROJECT_DIR / "models" / "feature_pipeline"
METADATA_PATH = PROJECT_DIR / "models" / "feature_pipeline_metadata.json"

# 2. PAGE HEADER

st.title("Simulasi Prediksi Keterlambatan")
st.caption(
    "Simulasi risiko keterlambatan pesanan menggunakan "
    "Logistic Regression dengan Class Weighting."
)

st.markdown("---")

st.info(
    "Masukkan karakteristik pesanan untuk memperkirakan "
    "probabilitas keterlambatan pengiriman."
)

# 3. LOAD MODEL AND PREPROCESSING

@st.cache_resource
def load_prediction_resources():

    from pyspark.sql import SparkSession
    from pyspark.ml import PipelineModel
    from pyspark.ml.classification import LogisticRegressionModel

    spark = (
        SparkSession.builder
        .appName("Olist_Prediction_Dashboard")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    pipeline = PipelineModel.load(str(PIPELINE_PATH))
    model = LogisticRegressionModel.load(str(MODEL_PATH))

    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    return spark, pipeline, model, metadata


# 4. INPUT FORM

st.subheader("Informasi Pesanan")

states = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF",
    "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO",
    "RR", "RS", "SC", "SE", "SP", "TO", "unknown"
]

if not METADATA_PATH.exists():
    st.error("Metadata preprocessing tidak ditemukan.")
    st.stop()

with open(METADATA_PATH, "r", encoding="utf-8") as file:
    metadata = json.load(file)

categories = metadata["top_categories"] + ["other"]

with st.form("prediction_form"):

    col1, col2 = st.columns(2)

    with col1:
        estimated_days = st.number_input(
            "Estimasi pengiriman (hari)",
            min_value=1.0,
            value=15.0,
            step=1.0
        )

        total_items = st.number_input(
            "Jumlah produk",
            min_value=1,
            value=2,
            step=1
        )

        total_price = st.number_input(
            "Total harga produk (R$)",
            min_value=0.0,
            value=100.0,
            step=10.0
        )

        total_freight = st.number_input(
            "Total ongkos kirim (R$)",
            min_value=0.0,
            value=20.0,
            step=5.0
        )

        avg_weight_g = st.number_input(
            "Rata-rata berat produk (gram)",
            min_value=0.0,
            value=500.0,
            step=100.0
        )

    with col2:
        distinct_categories = st.number_input(
            "Jumlah kategori berbeda",
            min_value=1,
            value=1,
            step=1
        )

        distinct_sellers = st.number_input(
            "Jumlah seller berbeda",
            min_value=1,
            value=1,
            step=1
        )

        customer_state = st.selectbox(
            "State pelanggan",
            states,
            index=states.index("SP")
        )

        seller_state = st.selectbox(
            "State seller dominan",
            states,
            index=states.index("MG")
        )

        category_group = st.selectbox(
            "Kategori produk",
            categories
        )

    st.markdown("### Waktu Pembelian")

    date_col, hour_col = st.columns(2)

    with date_col:
        purchase_date = st.date_input(
            "Tanggal pembelian",
            value=date(2017, 6, 1)
        )

    with hour_col:
        purchase_hour = st.number_input(
            "Jam pembelian",
            min_value=0,
            max_value=23,
            value=10,
            step=1
        )

    submitted = st.form_submit_button(
        "Prediksi Risiko Keterlambatan",
        use_container_width=True
    )

# 5. PREDICTION PROCESS

if submitted:

    if not MODEL_PATH.exists() or not PIPELINE_PATH.exists():
        st.error("Folder model atau preprocessing tidak ditemukan.")
        st.stop()

    try:
        with st.spinner("Model sedang menganalisis pesanan..."):

            spark, pipeline, model, metadata = (
                load_prediction_resources()
            )

            # Spark dayofweek:
            # Sunday = 1, Monday = 2, ..., Saturday = 7
            purchase_dow = (purchase_date.weekday() + 1) % 7 + 1

            input_data = [{
                "estimated_days": float(estimated_days),
                "total_items": int(total_items),
                "total_price": float(total_price),
                "total_freight": float(total_freight),
                "avg_weight_g": float(avg_weight_g),
                "distinct_categories": int(distinct_categories),
                "distinct_sellers": int(distinct_sellers),
                "purchase_dow": int(purchase_dow),
                "purchase_hour": int(purchase_hour),
                "purchase_month": int(purchase_date.month),
                "customer_state": customer_state,
                "dominant_seller_state": seller_state,
                "category_group": category_group
            }]

            input_df = spark.createDataFrame(input_data)

            # Gunakan preprocessing yang sama dengan training
            featured_df = pipeline.transform(input_df)

            # Prediksi menggunakan LR Class Weighted
            prediction_df = model.transform(featured_df)

            result = prediction_df.select(
                "probability",
                "prediction"
            ).first()

            probability_late = float(result["probability"][1])
            prediction = int(result["prediction"])

            threshold = float(model.getThreshold())

        st.markdown("---")
        st.subheader("Hasil Simulasi Prediksi")

        metric1, metric2 = st.columns(2)

        metric1.metric(
            "Probabilitas Terlambat",
            f"{probability_late:.2%}"
        )

        metric2.metric(
            "Threshold Model",
            f"{threshold:.2f}"
        )

        st.progress(probability_late)

        if prediction == 1:
            st.error(
                "Prediksi: Pesanan Berisiko Terlambat"
            )
            st.write(
                "Model mengklasifikasikan pesanan ini "
                "sebagai pesanan yang berisiko terlambat."
            )
        else:
            st.success(
                "Prediksi: Tidak Terindikasi Terlambat"
            )
            st.write(
                "Model tidak mengklasifikasikan pesanan ini "
                "sebagai pesanan terlambat."
            )

        st.caption(
            f"Klasifikasi menggunakan threshold {threshold:.2f}. "
            "Probabilitas menunjukkan estimasi model, bukan kepastian."
        )

    except Exception as error:
        st.error("Terjadi kesalahan saat menjalankan simulasi.")
        st.exception(error)

# 6. MODEL LIMITATION

st.markdown("---")

st.subheader("Catatan Evaluasi Model")

st.warning(
    """
    Model ini digunakan untuk simulasi akademik, bukan
    sebagai sistem keputusan operasional.

    Pada evaluasi final yang tersedia, model weighted
    menghasilkan Recall 84,10%, tetapi Precision hanya
    5,26%. Artinya, model berhasil menangkap banyak pesanan
    terlambat, tetapi juga menghasilkan banyak prediksi
    terlambat yang keliru.

    Hasil simulasi perlu diinterpretasikan dengan
    mempertimbangkan keterbatasan tersebut.
    """
)