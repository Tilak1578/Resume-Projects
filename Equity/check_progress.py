from src.lakehouse.catalog_setup import CATALOG_CONFIG
from pyiceberg.catalog import load_catalog

catalog = load_catalog("nifty500", **CATALOG_CONFIG)
table = catalog.load_table("nifty500.ohlc_daily")
df = table.scan().to_pandas()
dates = sorted(df["trade_date"].unique())
print(f"Rows: {len(df)}")
print(f"Distinct dates: {len(dates)}")
print(f"Last 5 dates: {dates[-5:]}")