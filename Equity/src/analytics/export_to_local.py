import os
from src.lakehouse.catalog_setup import CATALOG_CONFIG
from pyiceberg.catalog import load_catalog

catalog = load_catalog("nifty500", **CATALOG_CONFIG)
table = catalog.load_table("nifty500.ohlc_daily")
df = table.scan().to_pandas()

os.makedirs("local_data", exist_ok=True)
df.to_parquet("local_data/ohlc_daily.parquet", index=False)
print(f"Exported {len(df)} rows to local_data/ohlc_daily.parquet")


import sqlite3
import pandas as pd

sqlite_con = sqlite3.connect("equity_market.db")
meta_df = pd.read_sql("SELECT * FROM stock_metadata", sqlite_con)
meta_df.to_parquet("local_data/stock_metadata.parquet", index=False)
print(f"Exported {len(meta_df)} rows to local_data/stock_metadata.parquet")

membership_table = catalog.load_table("nifty500.index_membership")
membership_df = membership_table.scan().to_pandas()
membership_df.to_parquet("local_data/index_membership.parquet", index=False)
print(f"Exported {len(membership_df)} rows to local_data/index_membership.parquet")