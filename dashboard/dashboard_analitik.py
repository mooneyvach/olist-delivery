"""
Olist Delivery Analytics Dashboard

Versi tanpa Pandas:
- Lateness Rate per Customer State
- Lateness Rate per Product Category
- Monthly Lateness Trend
- Model Performance Comparison
- Review Score Insight
- Business Recommendations

Data dibaca menggunakan modul csv bawaan Python.
Grafik dibuat menggunakan Plotly Graph Objects.
"""

import csv
import html
from datetime import datetime
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st


# =====================================================
# 1. PROJECT PATHS
# =====================================================

PROJECT_DIR = Path(__file__).resolve().parents[1]
AGG_DIR = PROJECT_DIR / "data" / "aggregated"


# =====================================================
# 2. DASHBOARD STYLE
# =====================================================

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
    unsafe_allow_html=True,
)


# =====================================================
# 3. CSV LOADING AND CONVERSION HELPERS
# =====================================================

def parse_number(value, integer=False):
    """Convert CSV text to int/float. Return None for invalid values."""
    if value is None:
        return None

    text = str(value).strip()
    if not text:
        return None

    try:
        number = float(text)
        if integer:
            return int(number)
        return number
    except (TypeError, ValueError):
        return None


def read_csv_rows(file_path):
    """Read one CSV file using Python's built-in csv module."""
    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def convert_numeric_rows(rows, columns, integer_columns=None):
    """Convert selected string columns to numeric values in-place."""
    if rows is None:
        return None

    integer_columns = set(integer_columns or [])

    for row in rows:
        for column in columns:
            if column in row:
                row[column] = parse_number(
                    row[column],
                    integer=column in integer_columns,
                )

    return rows


def load_spark_csv(folder_name, numeric_columns, integer_columns=None):
    """Load and combine Spark CSV part files from an aggregate folder."""
    folder_path = AGG_DIR / folder_name

    if not folder_path.exists():
        return None

    files = sorted(folder_path.glob("part-*.csv"))
    if not files:
        return None

    rows = []
    for file_path in files:
        rows.extend(read_csv_rows(file_path))

    if not rows:
        return None

    return convert_numeric_rows(rows, numeric_columns, integer_columns)


def load_local_csv(file_name, numeric_columns, integer_columns=None):
    """Load one ordinary CSV file from the aggregate folder."""
    file_path = AGG_DIR / file_name

    if not file_path.exists():
        return None

    rows = read_csv_rows(file_path)
    if not rows:
        return None

    return convert_numeric_rows(rows, numeric_columns, integer_columns)


def is_available(rows):
    return rows is not None and len(rows) > 0


def display_number(value, digits=2):
    if value is None:
        return "N/A"
    return f"{value:,.{digits}f}"


# =====================================================
# 4. LOAD ALL DASHBOARD DATA
# =====================================================

df_state = load_spark_csv(
    "by_state",
    ["total_orders", "late_orders", "lateness_rate_pct", "avg_delivery_days"],
    integer_columns=["total_orders", "late_orders"],
)

df_category = load_spark_csv(
    "by_category",
    ["total_orders", "late_orders", "lateness_rate_pct"],
    integer_columns=["total_orders", "late_orders"],
)

df_month = load_spark_csv(
    "by_month",
    ["total_orders", "late_orders", "lateness_rate_pct"],
    integer_columns=["total_orders", "late_orders"],
)

df_review = load_spark_csv(
    "by_late_review",
    ["is_late", "n_orders", "avg_review_score"],
    integer_columns=["is_late", "n_orders"],
)

df_model = load_local_csv(
    "model_comparison.csv",
    ["threshold", "precision", "recall", "f1", "accuracy", "pr_auc", "auc_roc"],
)


# =====================================================
# 5. DASHBOARD HEADER
# =====================================================

st.title("📦 Olist Delivery Analytics")

st.markdown(
    """
    <p class="subtitle">
    Analitik Keterlambatan Pengiriman & Prediksi Paket Terlambat
    pada Marketplace Olist
    </p>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")


# =====================================================
# 6. DATA VALIDATION
# =====================================================

required_data = {
    "Lateness by State": df_state,
    "Lateness by Category": df_category,
    "Lateness by Month": df_month,
    "Model Comparison": df_model,
}

missing_data = [
    name for name, data in required_data.items()
    if not is_available(data)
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


# =====================================================
# 7. KPI SUMMARY
# =====================================================

st.header("📊 Ringkasan Performa Pengiriman")

if is_available(df_month):
    total_orders = sum(
        row["total_orders"] or 0 for row in df_month
    )
    total_late = sum(
        row["late_orders"] or 0 for row in df_month
    )

    overall_rate = (
        total_late / total_orders * 100
        if total_orders > 0 else 0
    )
    total_ontime = total_orders - total_late

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Total Pesanan", f"{total_orders:,}")
    kpi2.metric("Pesanan Terlambat", f"{total_late:,}")
    kpi3.metric("Pesanan Tepat Waktu", f"{total_ontime:,}")
    kpi4.metric("Lateness Rate", f"{overall_rate:.2f}%")
else:
    st.info("Ringkasan data belum tersedia.")

st.markdown("---")


# =====================================================
# 8. CHART 1: LATENESS BY CUSTOMER STATE
# =====================================================

st.header("📍 Lateness Rate per Customer State")

if is_available(df_state):
    valid_states = [
        row for row in df_state
        if (row.get("total_orders") or 0) >= 100
        and row.get("lateness_rate_pct") is not None
    ]

    state_chart = sorted(
        valid_states,
        key=lambda row: row["lateness_rate_pct"],
        reverse=True,
    )[:10]
    state_chart = sorted(
        state_chart,
        key=lambda row: row["lateness_rate_pct"],
    )

    if state_chart:
        state_rates = [row["lateness_rate_pct"] for row in state_chart]
        state_names = [row.get("customer_state", "") for row in state_chart]
        state_custom = [
            [
                row.get("total_orders") or 0,
                row.get("late_orders") or 0,
                row.get("avg_delivery_days"),
            ]
            for row in state_chart
        ]

        fig_state = go.Figure(
            go.Bar(
                x=state_rates,
                y=state_names,
                orientation="h",
                marker=dict(
                    color=state_rates,
                    colorscale="Reds",
                    showscale=False,
                ),
                text=[f"{value:.2f}%" for value in state_rates],
                textposition="outside",
                cliponaxis=False,
                customdata=state_custom,
                hovertemplate=(
                    "State: %{y}<br>"
                    "Lateness Rate: %{x:.2f}%<br>"
                    "Total Orders: %{customdata[0]:,}<br>"
                    "Late Orders: %{customdata[1]:,}<br>"
                    "Avg Delivery Days: %{customdata[2]:.2f}"
                    "<extra></extra>"
                ),
            )
        )
        fig_state.update_layout(
            title="10 Wilayah dengan Lateness Rate Tertinggi",
            height=450,
            xaxis_title="Lateness Rate (%)",
            yaxis_title="Customer State",
            margin=dict(l=30, r=40, t=60, b=40),
        )
        st.plotly_chart(fig_state, use_container_width=True)

        top_state = max(
            state_chart,
            key=lambda row: row["lateness_rate_pct"],
        )
        st.caption(
            f"Wilayah dengan lateness rate tertinggi adalah "
            f"{top_state['customer_state']} sebesar "
            f"{top_state['lateness_rate_pct']:.2f}%, "
            f"dari {int(top_state['total_orders']):,} pesanan. "
            "Perbandingan hanya mencakup wilayah dengan minimal 100 pesanan."
        )
    else:
        st.info("Tidak ada data state yang memenuhi batas minimal 100 pesanan.")
else:
    st.warning("Data lateness per state belum tersedia.")

st.markdown("---")


# =====================================================
# 9. CHART 2: LATENESS BY PRODUCT CATEGORY
# =====================================================

st.header("📦 Lateness Rate per Product Category")

if is_available(df_category):
    category_chart = [
        row for row in df_category
        if row.get("lateness_rate_pct") is not None
    ]
    category_chart = sorted(
        category_chart,
        key=lambda row: row["lateness_rate_pct"],
        reverse=True,
    )[:10]
    category_chart = sorted(
        category_chart,
        key=lambda row: row["lateness_rate_pct"],
    )

    if category_chart:
        category_rates = [
            row["lateness_rate_pct"] for row in category_chart
        ]
        category_names = [
            row.get("dominant_category", "") for row in category_chart
        ]
        category_custom = [
            [row.get("total_orders") or 0, row.get("late_orders") or 0]
            for row in category_chart
        ]

        fig_category = go.Figure(
            go.Bar(
                x=category_rates,
                y=category_names,
                orientation="h",
                marker=dict(
                    color=category_rates,
                    colorscale="Oranges",
                    showscale=False,
                ),
                text=[f"{value:.2f}%" for value in category_rates],
                textposition="outside",
                cliponaxis=False,
                customdata=category_custom,
                hovertemplate=(
                    "Category: %{y}<br>"
                    "Lateness Rate: %{x:.2f}%<br>"
                    "Total Orders: %{customdata[0]:,}<br>"
                    "Late Orders: %{customdata[1]:,}"
                    "<extra></extra>"
                ),
            )
        )
        fig_category.update_layout(
            title="10 Kategori Produk dengan Lateness Rate Tertinggi",
            height=480,
            xaxis_title="Lateness Rate (%)",
            yaxis_title="Product Category",
            margin=dict(l=30, r=40, t=60, b=40),
        )
        st.plotly_chart(fig_category, use_container_width=True)

        top_category = max(
            category_chart,
            key=lambda row: row["lateness_rate_pct"],
        )
        st.caption(
            f"Kategori {top_category['dominant_category']} "
            f"memiliki lateness rate tertinggi sebesar "
            f"{top_category['lateness_rate_pct']:.2f}%, "
            f"dari {int(top_category['total_orders']):,} pesanan. "
            "Kategori ditampilkan dengan minimal 100 pesanan."
        )
    else:
        st.info("Data kategori belum dapat ditampilkan.")
else:
    st.warning("Data lateness per kategori belum tersedia.")

st.markdown("---")


# =====================================================
# 10. CHART 3: MONTHLY LATENESS TREND
# =====================================================

st.header("📈 Tren Lateness Rate per Bulan")

if is_available(df_month):
    monthly_chart = [
        row for row in df_month
        if (row.get("total_orders") or 0) >= 100
        and row.get("lateness_rate_pct") is not None
    ]

    def month_sort_key(row):
        try:
            return datetime.strptime(row.get("month", ""), "%Y-%m")
        except (TypeError, ValueError):
            return datetime.min

    monthly_chart = sorted(monthly_chart, key=month_sort_key)

    if monthly_chart:
        month_labels = [row.get("month", "") for row in monthly_chart]
        month_rates = [
            row["lateness_rate_pct"] for row in monthly_chart
        ]
        month_custom = [
            [row.get("total_orders") or 0, row.get("late_orders") or 0]
            for row in monthly_chart
        ]

        fig_month = go.Figure(
            go.Scatter(
                x=month_labels,
                y=month_rates,
                mode="lines+markers",
                line=dict(width=3),
                marker=dict(size=8),
                customdata=month_custom,
                hovertemplate=(
                    "Month: %{x}<br>"
                    "Lateness Rate: %{y:.2f}%<br>"
                    "Total Orders: %{customdata[0]:,}<br>"
                    "Late Orders: %{customdata[1]:,}"
                    "<extra></extra>"
                ),
            )
        )
        fig_month.update_layout(
            title="Perubahan Lateness Rate selama Periode 2016–2018",
            height=430,
            xaxis_title="Month",
            yaxis_title="Lateness Rate (%)",
            margin=dict(l=30, r=30, t=60, b=40),
        )
        st.plotly_chart(fig_month, use_container_width=True)

        peak_month = max(
            monthly_chart,
            key=lambda row: row["lateness_rate_pct"],
        )
        st.caption(
            f"Lateness rate tertinggi pada bulan "
            f"{peak_month['month']} sebesar "
            f"{peak_month['lateness_rate_pct']:.2f}%, "
            f"dengan {int(peak_month['total_orders']):,} pesanan. "
            "Bulan dengan kurang dari 100 pesanan tidak ditampilkan."
        )
    else:
        st.info("Tidak ada bulan yang memenuhi batas minimal 100 pesanan.")
else:
    st.warning("Data tren bulanan belum tersedia.")

st.markdown("---")


# =====================================================
# 11. CHART 4: MODEL PERFORMANCE COMPARISON
# =====================================================

st.header("🤖 Perbandingan Performa Model")

if is_available(df_model):
    model_chart = [
        row for row in df_model
        if row.get("f1") is not None
    ]

    if model_chart:
        model_names = [row.get("model", "") for row in model_chart]
        f1_values = [row["f1"] for row in model_chart]

        fig_model = go.Figure(
            go.Bar(
                x=model_names,
                y=f1_values,
                text=[f"{value:.4f}" for value in f1_values],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="Model: %{x}<br>F1-Score: %{y:.4f}<extra></extra>",
            )
        )
        max_f1 = max(f1_values) if f1_values else 0
        fig_model.update_layout(
            title="F1-Score Model pada Final Test Set",
            height=400,
            showlegend=False,
            yaxis_title="F1-Score (Late)",
            xaxis_title="Model",
            yaxis=dict(range=[0, max(0.12, max_f1 * 1.25)]),
            margin=dict(l=30, r=30, t=60, b=80),
        )
        st.plotly_chart(fig_model, use_container_width=True)

        st.subheader("Metrik Evaluasi Lengkap")

        metric_columns = [
            "model",
            "threshold",
            "precision",
            "recall",
            "f1",
            "accuracy",
            "pr_auc",
            "auc_roc",
        ]

        header_labels = {
            "model": "Model",
            "threshold": "Threshold",
            "precision": "Precision",
            "recall": "Recall",
            "f1": "F1-Score",
            "accuracy": "Accuracy",
            "pr_auc": "PR-AUC",
            "auc_roc": "ROC-AUC",
        }

        table_header = "".join(
            f"<th>{html.escape(header_labels[column])}</th>"
            for column in metric_columns
        )

        table_rows = []
        for row in model_chart:
            cells = []
            for column in metric_columns:
                value = row.get(column)
                if column == "model":
                    rendered = html.escape(str(value or ""))
                elif value is None:
                    rendered = "N/A"
                elif column == "threshold":
                    rendered = f"{value:.2f}"
                else:
                    rendered = f"{value:.4f}"
                cells.append(f"<td>{rendered}</td>")
            table_rows.append("<tr>" + "".join(cells) + "</tr>")

        table_html = f"""
        <div style="overflow-x:auto;">
          <table style="width:100%; border-collapse:collapse; background:white;">
            <thead><tr>{table_header}</tr></thead>
            <tbody>{''.join(table_rows)}</tbody>
          </table>
        </div>
        <style>
          table th, table td {{
            padding: 10px 12px;
            border-bottom: 1px solid #E2E8F0;
            text-align: left;
            white-space: nowrap;
          }}
          table th {{
            background: #F1F5F9;
            color: #172B4D;
          }}
        </style>
        """
        st.markdown(table_html, unsafe_allow_html=True)

        st.caption(
            "Threshold dipilih berdasarkan validation. "
            "Metrik di atas merupakan hasil evaluasi final pada test set."
        )
    else:
        st.info("Kolom F1-Score tidak tersedia pada data evaluasi.")
else:
    st.warning("Hasil perbandingan model belum tersedia.")

st.markdown("---")


# =====================================================
# 12. REVIEW SCORE INSIGHT (H3)
# =====================================================

st.header("⭐ Keterkaitan Keterlambatan dengan Review Score")

if is_available(df_review):
    ontime_review = [
        row for row in df_review
        if row.get("is_late") == 0
    ]
    late_review = [
        row for row in df_review
        if row.get("is_late") == 1
    ]

    if ontime_review and late_review:
        ontime_score = ontime_review[0].get("avg_review_score")
        late_score = late_review[0].get("avg_review_score")

        if ontime_score is not None and late_score is not None:
            score_gap = ontime_score - late_score

            review_col1, review_col2, review_col3 = st.columns(3)
            review_col1.metric(
                "Review Tepat Waktu",
                f"{ontime_score:.2f} / 5",
            )
            review_col2.metric(
                "Review Terlambat",
                f"{late_score:.2f} / 5",
            )
            review_col3.metric(
                "Selisih Skor",
                f"{score_gap:.2f} poin",
            )

            st.info(
                "Pesanan yang terlambat memiliki rata-rata review "
                "score lebih rendah dibandingkan pesanan tepat waktu. "
                "Temuan ini menunjukkan hubungan antara keterlambatan "
                "pengiriman dan penilaian pelanggan, bukan hubungan "
                "sebab-akibat."
            )
        else:
            st.info("Nilai rata-rata review belum tersedia.")
    else:
        st.info("Data review tepat waktu atau terlambat belum lengkap.")
else:
    st.info("Data keterkaitan review score belum tersedia.")

st.markdown("---")


# =====================================================
# 13. BUSINESS RECOMMENDATIONS
# =====================================================

st.header("💡 Rekomendasi Bisnis")

recommendations = []

if is_available(df_state):
    valid_states = [
        row for row in df_state
        if (row.get("total_orders") or 0) >= 100
        and row.get("lateness_rate_pct") is not None
    ]

    if valid_states:
        top = max(
            valid_states,
            key=lambda row: row["lateness_rate_pct"],
        )
        recommendations.append(
            f"**Evaluasi wilayah prioritas:** "
            f"Periksa lebih lanjut proses pengiriman menuju "
            f"state {top['customer_state']}, yang mencatat "
            f"lateness rate {top['lateness_rate_pct']:.2f}%."
        )

if is_available(df_category):
    valid_categories = [
        row for row in df_category
        if row.get("lateness_rate_pct") is not None
    ]

    if valid_categories:
        top = max(
            valid_categories,
            key=lambda row: row["lateness_rate_pct"],
        )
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

for number, recommendation in enumerate(recommendations, start=1):
    st.markdown(f"{number}. {recommendation}")


# =====================================================
# 14. MODEL LIMITATION NOTICE
# =====================================================

st.warning(
    "**Catatan penggunaan model:** "
    "Performa model pada data testing masih terbatas. "
    "Hasil prediksi saat ini digunakan sebagai bahan analisis "
    "akademik dan belum direkomendasikan untuk deployment "
    "operasional secara langsung."
)


# =====================================================
# 15. FOOTER
# =====================================================

st.markdown("---")

st.caption(
    "Proyek Akhir Analisis Big Data | "
    "Olist Delivery Analytics | "
    "Dataset historis Brazilian E-Commerce 2016–2018"
)
