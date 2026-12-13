"""Export the full daily_prices table to one Parquet file for Athena."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "equity_market.db"
OUT = ROOT / "local_data" / "daily_prices_full.parquet"

con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
df = pd.read_sql_query("SELECT * FROM daily_prices", con)
con.close()

df = df.rename(columns={"date": "trade_date"})
df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.date

OUT.parent.mkdir(exist_ok=True)
df.to_parquet(OUT, index=False)
print(f"Rows: {len(df)}")
print(df.dtypes)
print(f"Wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")