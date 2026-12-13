import pandas as pd
import numpy as np

df = pd.read_parquet("local_data/metrics.parquet")
df = df.sort_values(["ticker", "trade_date"]).reset_index(drop=True)

# max_drawdown: largest peak-to-trough decline over the full window, per ticker
df["cummax"] = df.groupby("ticker")["close"].transform("cummax")
df["drawdown"] = (df["close"] - df["cummax"]) / df["cummax"]
df["max_drawdown"] = df.groupby("ticker")["drawdown"].transform("cummin")
df = df.drop(columns=["cummax"])

# risk_adjusted_ratio (Sharpe-like): (mean(daily_return) - risk_free_daily) / stdev(daily_return) * sqrt(252)
RISK_FREE_ANNUAL = 0.07  # proxy: approx. Indian 10Y G-Sec yield
risk_free_daily = RISK_FREE_ANNUAL / 252

sharpe_by_ticker = (
    df.groupby("ticker")["daily_return"]
    .agg(lambda s: ((s.mean() - risk_free_daily) / s.std()) * np.sqrt(252))
    .rename("risk_adjusted_ratio")
    .reset_index()
)
df = df.merge(sharpe_by_ticker, on="ticker", how="left")

df.to_parquet("local_data/metrics_full.parquet", index=False)
print(f"Computed max_drawdown + risk_adjusted_ratio for {df['ticker'].nunique()} tickers")
print(df[["ticker", "trade_date", "close", "drawdown", "max_drawdown", "risk_adjusted_ratio"]].tail(5))

# sector_rollup
meta = pd.read_parquet("local_data/stock_metadata.parquet")
latest = df.sort_values("trade_date").groupby("ticker").last().reset_index()
rollup = latest.merge(meta[["ticker", "sector"]], on="ticker", how="left")
sector_rollup = rollup.groupby("sector").agg(
    avg_daily_return=("daily_return", "mean"),
    avg_volatility=("rolling_volatility_30d", "mean"),
    avg_max_drawdown=("max_drawdown", "mean"),
    avg_sharpe=("risk_adjusted_ratio", "mean"),
    n_tickers=("ticker", "count"),
).reset_index().sort_values("avg_sharpe", ascending=False)

sector_rollup.to_parquet("local_data/sector_rollup.parquet", index=False)
print("\n--- sector_rollup ---")
print(sector_rollup)