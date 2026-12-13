import pandas as pd
import numpy as np

df = pd.read_parquet("local_data/ohlc_daily.parquet")
df = df.sort_values(["ticker", "trade_date"]).reset_index(drop=True)

df["daily_return"] = df.groupby("ticker")["close"].pct_change()

df["rolling_volatility_30d"] = (
    df.groupby("ticker")["daily_return"]
    .transform(lambda s: s.rolling(window=30, min_periods=5).std() * np.sqrt(252))
)

df["sma_50"] = (
    df.groupby("ticker")["close"]
    .transform(lambda s: s.rolling(window=50, min_periods=5).mean())
)

df["ema_20"] = (
    df.groupby("ticker")["close"]
    .transform(lambda s: s.ewm(span=20, adjust=False, min_periods=5).mean())
)

df.to_parquet("local_data/metrics.parquet", index=False)
print(f"Computed metrics for {df['ticker'].nunique()} tickers, {len(df)} rows")
print(df[["ticker", "trade_date", "close", "daily_return", "rolling_volatility_30d", "sma_50", "ema_20"]].tail(10))