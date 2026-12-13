import pandas as pd
import numpy as np

metrics = pd.read_parquet("local_data/metrics.parquet")

for ticker in ["360ONE", "RELIANCE", "ZYDUSWELL"]:
    sub = metrics[metrics["ticker"] == ticker].sort_values("trade_date").reset_index(drop=True)
    if sub.empty:
        print(f"{ticker}: not found, skipping")
        continue

    print(f"\n===== {ticker} =====")

    # Manual daily_return check (last 3 rows)
    for i in range(max(1, len(sub) - 3), len(sub)):
        manual_return = (sub.loc[i, "close"] / sub.loc[i - 1, "close"]) - 1
        reported = sub.loc[i, "daily_return"]
        print(f"{sub.loc[i, 'trade_date']}: manual={manual_return:.6f} reported={reported:.6f} "
              f"match={np.isclose(manual_return, reported)}")

    # Manual rolling_volatility_30d check on the last row
    last_idx = len(sub) - 1
    window = sub["daily_return"].iloc[max(0, last_idx - 29):last_idx + 1].dropna()
    manual_vol = window.std() * np.sqrt(252)
    reported_vol = sub.loc[last_idx, "rolling_volatility_30d"]
    print(f"rolling_volatility_30d (last day): manual={manual_vol:.6f} reported={reported_vol:.6f} "
          f"match={np.isclose(manual_vol, reported_vol)}")

    # Manual EMA_20 check via explicit loop (independent of pandas .ewm)
    closes = sub["close"].tolist()
    alpha = 2 / (20 + 1)
    manual_ema = closes[0]
    for c in closes[1:]:
        manual_ema = alpha * c + (1 - alpha) * manual_ema
    reported_ema = sub.loc[last_idx, "ema_20"]
    print(f"ema_20 (last day): manual={manual_ema:.6f} reported={reported_ema:.6f} "
          f"match={np.isclose(manual_ema, reported_ema)}")

    # Manual SMA_50 check on the last row
    sma_window = sub["close"].iloc[max(0, last_idx - 49):last_idx + 1]
    manual_sma = sma_window.mean()
    reported_sma = sub.loc[last_idx, "sma_50"]
    print(f"sma_50 (last day): manual={manual_sma:.6f} reported={reported_sma:.6f} "
          f"match={np.isclose(manual_sma, reported_sma)}")