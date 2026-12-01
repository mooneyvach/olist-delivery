# benchmarks/pandas_test.py (jalankan sekali saja)
import os
import time

import pandas as pd
import psutil

process = psutil.Process(os.getpid())

t0 = time.time()
orders = pd.read_csv("data/raw/olist_orders_dataset.csv")
items = pd.read_csv("data/raw/olist_order_items_dataset.csv")
customers = pd.read_csv("data/raw/olist_customers_dataset.csv")
reviews = pd.read_csv("data/raw/olist_order_reviews_dataset.csv")
products = pd.read_csv("data/raw/olist_products_dataset.csv")

merged = orders.merge(items, on="order_id") \
              .merge(customers, on="customer_id") \
              .merge(reviews, on="order_id") \
              .merge(products, on="product_id")

t1 = time.time()
print(f"Pandas join 5 tabel: {t1-t0:.2f} detik, {len(merged):,} rows")
print(f"Memory: {process.memory_info().rss / 1024**2:.0f} MB")
