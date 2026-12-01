
"""
Olist Delivery Analytics Dashboard

Dashboard:
1. Lateness Rate per Customer State
2. Lateness Rate per Product Category
3. Monthly Lateness Trend
4. Model Performance Comparison
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# 1. PAGE CONFIGURATION

st.set_page_config(
    page_title="Olist Delivery Analytics",
    page_icon="📦",
    layout="wide"
)

# Lokasi project utama
PROJECT_DIR = Path(__file__).resolve().parents[1]
AGG_DIR = PROJECT_DIR / "data" / "aggregated"


# 2. DASHBOARD STYLE

st.markdown(
    """
    <style>
    .main {
        background-color: #F8FAFC;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: #172B4D;
    }

    [data-testid="stMetric"] {
        background-color: white;
        border: 1px solid #E2E8F0;
        padding: 16px;
        border-radius: 12px;
    }

    .subtitle {
        color: #64748B;
        font-size: 15px;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# 3. DATA LOADING FUNCTIONS

def load_spark_csv(folder_name):
    
    folder_path = AGG_DIR / folder_name

    if not folder_path.exists():
        return None

    files = sorted(folder_path.glob("part-*.csv"))

    if not files:
        return None

    frames = []

    for file in files:
        frames.append(pd.read_csv(file))

    if not frames:
        return None

    return pd.concat(frames, ignore_index=True)


def load_local_csv(file_name):

    file_path = AGG_DIR / file_name

    if not file_path.exists():
        return None

    return pd.read_csv(file_path)


def convert_numeric(df, columns):

    if df is None:
        return None

    for column in columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


# 4. LOAD ALL DASHBOARD DATA

df_state = load_spark_csv("by_state")

df_category = load_spark_csv("by_category")

df_month = load_spark_csv("by_month")

df_review = load_spark_csv("by_late_review")

df_model = load_local_csv("model_comparison.csv")


# Validasi kolom data
df_state = convert_numeric(
    df_state,
    ["total_orders", "late_orders",
     "lateness_rate_pct", "avg_delivery_days"]
)

df_category = convert_numeric(
    df_category,
    ["total_orders", "late_orders", "lateness_rate_pct"]
)

df_month = convert_numeric(
    df_month,
    ["total_orders", "late_orders", "lateness_rate_pct"]
)

df_review = convert_numeric(
    df_review,
    ["is_late", "n_orders", "avg_review_score"]
)

df_model = convert_numeric(
    df_model,
    ["threshold", "precision", "recall",
     "f1", "accuracy", "pr_auc", "auc_roc"]
)


# 5. DASHBOARD HEADER

st.title("📦 Olist Delivery Analytics")

st.markdown(
    """
    <p class="subtitle">
    Analitik Keterlambatan Pengiriman & Prediksi Paket Terlambat
    pada Marketplace Olist
    </p>
    """,
    unsafe_allow_html=True
)

st.markdown("---")


# 6. DATA VALIDATION

required_data = {
    "Lateness by State": df_state,
    "Lateness by Category": df_category,
    "Lateness by Month": df_month,
    "Model Comparison": df_model
}

missing_data = [
    name
    for name, data in required_data.items()
    if data is None or data.empty
]

if missing_data:
    st.warning(
        "Beberapa sumber data dashboard belum tersedia: "
        + ", ".join(missing_data)
    )

    st.info(
        "Pastikan spark_jobs/03_analysis.py dan "
        "spark_jobs/06_evaluate.py sudah berhasil dijalankan."
    )


# 7. KPI SUMMARY

st.header("📊 Ringkasan Performa Pengiriman")

if df_month is not None and not df_month.empty:

    total_orders = int(df_month["total_orders"].sum())

    total_late = int(df_month["late_orders"].sum())

    overall_rate = (
        total_late / total_orders * 100
        if total_orders > 0 else 0
    )

    total_ontime = total_orders - total_late

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    kpi1.metric(
        "Total Pesanan",
        f"{total_orders:,}"
    )

    kpi2.metric(
        "Pesanan Terlambat",
        f"{total_late:,}"
    )

    kpi3.metric(
        "Pesanan Tepat Waktu",
        f"{total_ontime:,}"
    )

    kpi4.metric(
        "Lateness Rate",
        f"{overall_rate:.2f}%"
    )

else:
    st.info("Ringkasan data belum tersedia.")

st.markdown("---")


# 8. CHART 1: LATENESS BY CUSTOMER STATE

st.header("📍 Lateness Rate per Customer State")

if df_state is not None and not df_state.empty:

    # Mengecualikan wilayah dengan jumlah pesanan
    # terlalu sedikit agar perbandingan tidak menyesatkan.
    state_chart = (
        df_state[
            df_state["total_orders"] >= 100
        ]
        .sort_values(
            "lateness_rate_pct",
            ascending=False
        )
        .head(10)
        .sort_values(
            "lateness_rate_pct",
            ascending=True
        )
    )

    fig_state = px.bar(
        state_chart,
        x="lateness_rate_pct",
        y="customer_state",
        orientation="h",
        color="lateness_rate_pct",
        color_continuous_scale="Reds",
        text="lateness_rate_pct",
        hover_data=[
            "total_orders",
            "late_orders",
            "avg_delivery_days"
        ],
        labels={
            "customer_state": "Customer State",
            "lateness_rate_pct": "Lateness Rate (%)",
            "total_orders": "Total Orders",
            "late_orders": "Late Orders",
            "avg_delivery_days": "Average Delivery Days"
        },
        title="10 Wilayah dengan Lateness Rate Tertinggi"
    )

    fig_state.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        cliponaxis=False
    )

    fig_state.update_layout(
        height=450,
        coloraxis_showscale=False,
        xaxis_title="Lateness Rate (%)",
        yaxis_title="Customer State",
        margin=dict(l=30, r=40, t=60, b=40)
    )

    st.plotly_chart(
        fig_state,
        use_container_width=True
    )

    top_state = state_chart.sort_values(
        "lateness_rate_pct",
        ascending=False
    ).iloc[0]

    st.caption(
        f"Wilayah dengan lateness rate tertinggi adalah "
        f"{top_state['customer_state']} sebesar "
        f"{top_state['lateness_rate_pct']:.2f}%, "
        f"dari {int(top_state['total_orders']):,} pesanan. "
        "Perbandingan hanya mencakup wilayah dengan minimal "
        "100 pesanan."
    )

else:
    st.warning("Data lateness per state belum tersedia.")

st.markdown("---")


# 9. CHART 2: LATENESS BY PRODUCT CATEGORY

st.header("📦 Lateness Rate per Product Category")

if df_category is not None and not df_category.empty:

    category_chart = (
        df_category
        .sort_values(
            "lateness_rate_pct",
            ascending=False
        )
        .head(10)
        .sort_values(
            "lateness_rate_pct",
            ascending=True
        )
    )

    fig_category = px.bar(
        category_chart,
        x="lateness_rate_pct",
        y="dominant_category",
        orientation="h",
        color="lateness_rate_pct",
        color_continuous_scale="Oranges",
        text="lateness_rate_pct",
        hover_data=[
            "total_orders",
            "late_orders"
        ],
        labels={
            "dominant_category": "Product Category",
            "lateness_rate_pct": "Lateness Rate (%)",
            "total_orders": "Total Orders",
            "late_orders": "Late Orders"
        },
        title="10 Kategori Produk dengan Lateness Rate Tertinggi"
    )

    fig_category.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        cliponaxis=False
    )

    fig_category.update_layout(
        height=480,
        coloraxis_showscale=False,
        xaxis_title="Lateness Rate (%)",
        yaxis_title="Product Category",
        margin=dict(l=30, r=40, t=60, b=40)
    )

    st.plotly_chart(
        fig_category,
        use_container_width=True
    )

    top_category = category_chart.sort_values(
        "lateness_rate_pct",
        ascending=False
    ).iloc[0]

    st.caption(
        f"Kategori {top_category['dominant_category']} "
        f"memiliki lateness rate tertinggi sebesar "
        f"{top_category['lateness_rate_pct']:.2f}%, "
        f"dari {int(top_category['total_orders']):,} pesanan. "
        "Kategori ditampilkan dengan minimal 100 pesanan."
    )

else:
    st.warning("Data lateness per kategori belum tersedia.")

st.markdown("---")


# 10. CHART 3: MONTHLY LATENESS TREND

st.header("📈 Tren Lateness Rate per Bulan")

if df_month is not None and not df_month.empty:

    monthly_chart = df_month.copy()

    monthly_chart["month_date"] = pd.to_datetime(
        monthly_chart["month"],
        format="%Y-%m",
        errors="coerce"
    )

    monthly_chart = (
        monthly_chart[
            monthly_chart["total_orders"] >= 100
        ]
        .sort_values("month_date")
    )

    fig_month = px.line(
        monthly_chart,
        x="month_date",
        y="lateness_rate_pct",
        markers=True,
        hover_data=[
            "total_orders",
            "late_orders"
        ],
        labels={
            "month_date": "Month",
            "lateness_rate_pct": "Lateness Rate (%)",
            "total_orders": "Total Orders",
            "late_orders": "Late Orders"
        },
        title="Perubahan Lateness Rate selama Periode 2016–2018"
    )

    fig_month.update_traces(
        line=dict(width=3),
        marker=dict(size=8)
    )

    fig_month.update_layout(
        height=430,
        xaxis_title="Month",
        yaxis_title="Lateness Rate (%)",
        margin=dict(l=30, r=30, t=60, b=40)
    )

    st.plotly_chart(
        fig_month,
        use_container_width=True
    )

    peak_month = monthly_chart.loc[
        monthly_chart["lateness_rate_pct"].idxmax()
    ]

    st.caption(
        f"Lateness rate tertinggi pada bulan "
        f"{peak_month['month']} sebesar "
        f"{peak_month['lateness_rate_pct']:.2f}%, "
        f"dengan {int(peak_month['total_orders']):,} pesanan. "
        "Bulan dengan kurang dari 100 pesanan tidak ditampilkan."
    )

else:
    st.warning("Data tren bulanan belum tersedia.")

st.markdown("---")


# 11. CHART 4: MODEL PERFORMANCE COMPARISON

st.header("🤖 Perbandingan Performa Model")

if df_model is not None and not df_model.empty:

    model_chart = df_model.copy()

    model_chart["f1_label"] = model_chart["f1"].map(
        lambda x: f"{x:.4f}"
    )

    fig_model = px.bar(
        model_chart,
        x="model",
        y="f1",
        color="model",
        text="f1_label",
        labels={
            "model": "Model",
            "f1": "F1-Score (Late)"
        },
        title="F1-Score Model pada Final Test Set"
    )

    fig_model.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig_model.update_layout(
        height=400,
        showlegend=False,
        yaxis_title="F1-Score",
        xaxis_title="Model",
        yaxis=dict(
            range=[
                0,
                max(0.12, model_chart["f1"].max() * 1.25)
            ]
        ),
        margin=dict(l=30, r=30, t=60, b=80)
    )

    st.plotly_chart(
        fig_model,
        use_container_width=True
    )

    st.subheader("Metrik Evaluasi Lengkap")

    metric_columns = [
        "model",
        "threshold",
        "precision",
        "recall",
        "f1",
        "accuracy",
        "pr_auc",
        "auc_roc"
    ]

    st.dataframe(
        model_chart[metric_columns].style.format(
            {
                "threshold": "{:.2f}",
                "precision": "{:.4f}",
                "recall": "{:.4f}",
                "f1": "{:.4f}",
                "accuracy": "{:.4f}",
                "pr_auc": "{:.4f}",
                "auc_roc": "{:.4f}"
            }
        ),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Threshold dipilih berdasarkan validation. "
        "Metrik di atas merupakan hasil evaluasi final pada test set."
    )

else:
    st.warning("Hasil perbandingan model belum tersedia.")

st.markdown("---")


# 12. REVIEW SCORE INSIGHT (H3)

st.header("⭐ Keterkaitan Keterlambatan dengan Review Score")

if df_review is not None and not df_review.empty:

    ontime_review = df_review[
        df_review["is_late"] == 0
    ]

    late_review = df_review[
        df_review["is_late"] == 1
    ]

    if not ontime_review.empty and not late_review.empty:

        ontime_score = float(
            ontime_review.iloc[0]["avg_review_score"]
        )

        late_score = float(
            late_review.iloc[0]["avg_review_score"]
        )

        score_gap = ontime_score - late_score

        review_col1, review_col2, review_col3 = st.columns(3)

        review_col1.metric(
            "Review Tepat Waktu",
            f"{ontime_score:.2f} / 5"
        )

        review_col2.metric(
            "Review Terlambat",
            f"{late_score:.2f} / 5"
        )

        review_col3.metric(
            "Selisih Skor",
            f"{score_gap:.2f} poin"
        )

        st.info(
            "Pesanan yang terlambat memiliki rata-rata review "
            "score lebih rendah dibandingkan pesanan tepat waktu. "
            "Temuan ini menunjukkan hubungan antara keterlambatan "
            "pengiriman dan penilaian pelanggan, bukan hubungan "
            "sebab-akibat."
        )

st.markdown("---")


# 13. BUSINESS RECOMMENDATIONS

st.header("💡 Rekomendasi Bisnis")

recommendations = []

if df_state is not None and not df_state.empty:

    valid_states = df_state[
        df_state["total_orders"] >= 100
    ]

    if not valid_states.empty:

        top = valid_states.sort_values(
            "lateness_rate_pct",
            ascending=False
        ).iloc[0]

        recommendations.append(
            f"**Evaluasi wilayah prioritas:** "
            f"Periksa lebih lanjut proses pengiriman menuju "
            f"state {top['customer_state']}, yang mencatat "
            f"lateness rate {top['lateness_rate_pct']:.2f}%."
        )


if df_category is not None and not df_category.empty:

    top = df_category.sort_values(
        "lateness_rate_pct",
        ascending=False
    ).iloc[0]

    recommendations.append(
        f"**Evaluasi kategori produk:** "
        f"Perhatikan proses penanganan dan estimasi pengiriman "
        f"kategori {top['dominant_category']}, dengan lateness "
        f"rate {top['lateness_rate_pct']:.2f}%."
    )


recommendations.append(
    "**Pemantauan pesanan berisiko:** "
    "Model prediksi masih perlu ditingkatkan sebelum digunakan "
    "untuk notifikasi otomatis kepada pelanggan."
)

for number, recommendation in enumerate(
    recommendations,
    start=1
):
    st.markdown(f"{number}. {recommendation}")


# 14. MODEL LIMITATION NOTICE

st.warning(
    "**Catatan penggunaan model:** "
    "Performa model pada data testing masih terbatas. "
    "Hasil prediksi saat ini digunakan sebagai bahan analisis "
    "akademik dan belum direkomendasikan untuk deployment "
    "operasional secara langsung."
)


# 15. FOOTER

st.markdown("---")

st.caption(
    "Proyek Akhir Analisis Big Data | "
    "Olist Delivery Analytics | "
    "Dataset historis Brazilian E-Commerce 2016–2018"
)