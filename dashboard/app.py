
"""
Olist Delivery Analytics Dashboard

Dashboard:
1. Lateness Rate per Customer State
2. Lateness Rate per Product Category
3. Monthly Lateness Trend
4. Model Performance Comparison
"""


from pathlib import Path
import streamlit as st

# Lokasi folder dashboard
DASHBOARD_DIR = Path(__file__).resolve().parent

# Konfigurasi utama aplikasi
st.set_page_config(
    page_title="Olist Delivery Analytics",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Daftar halaman
dashboard_analitik = st.Page(
    str(DASHBOARD_DIR / "dashboard_analitik.py"),
    title="Dashboard Analitik",
    icon="📊",
    default=True
)

simulasi_prediksi = st.Page(
    str(DASHBOARD_DIR / "simulasi_prediksi.py"),
    title="Simulasi Prediksi",
    icon="🔍"
)

# Navigasi aplikasi
navigation = st.navigation(
    [dashboard_analitik, simulasi_prediksi],
    position="top"
)

# Jalankan halaman terpilih
navigation.run()