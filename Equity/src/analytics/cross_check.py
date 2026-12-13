import sqlite3
import pandas as pd

con = sqlite3.connect("equity_market.db")
df = pd.read_sql("SELECT ticker, date AS trade_date, close FROM daily_prices", con, parse_dates=["trade_date"])
df["trade_date"] = df["trade_date"].dt.date

# Cross-check 1: row count summary (query 8)
print("=== Cross-check 1: row counts ===")
print("Total rows:", len(df[(df["trade_date"] >= pd.to_datetime("2024-01-02").date()) &
                            (df["trade_date"] <= pd.to_datetime("2024-02-14").date())]))
sub = df[(df["trade_date"] >= pd.to_datetime("2024-01-02").date()) &
         (df["trade_date"] <= pd.to_datetime("2024-02-14").date())]
print("Distinct tickers:", sub["ticker"].nunique())
print("Distinct dates:", sub["trade_date"].nunique())

# Cross-check 2: top gainer on 2024-02-14 (query 9)
print("\n=== Cross-check 2: top gainer on 2024-02-14 ===")
sub = sub.sort_values(["ticker", "trade_date"])
sub["prev_close"] = sub.groupby("ticker")["close"].shift(1)
sub["pct_return"] = (sub["close"] - sub["prev_close"]) / sub["prev_close"] * 100
last_day = sub[sub["trade_date"] == pd.to_datetime("2024-02-14").date()]
print(last_day.sort_values("pct_return", ascending=False)[["ticker", "pct_return"]].head(5))

# Cross-check 3: advancers/decliners on 2024-01-23 (query 1, a volatile down day)
print("\n=== Cross-check 3: advancers/decliners on 2024-01-23 ===")
day = sub[sub["trade_date"] == pd.to_datetime("2024-01-23").date()]
print("Advancers:", (day["pct_return"] > 0).sum())
print("Decliners:", (day["pct_return"] < 0).sum())
print("Avg pct change:", round(day["pct_return"].mean(), 3))