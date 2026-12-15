"""Builds tests/golden_set.json (63 cases). Ground truth comes from RAW OHLCV
(ohlc_daily.parquet) with independent per-ticker code, NOT from metrics_full."""
import json
import math
import random
import statistics
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tests" / "golden_set.json"
RF_DAILY = 0.07 / 252
NAN = math.nan
LABELS = {
    "daily_return": "daily return",
    "rolling_volatility_30d": "30-day rolling volatility",
    "sma_50": "50-day simple moving average",
    "ema_20": "20-day EMA",
    "max_drawdown": "max drawdown",
    "risk_adjusted_ratio": "risk-adjusted ratio (Sharpe)",
}


def num(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def truth_series(close):
    n = len(close)
    ret = [NAN] + [close[i] / close[i - 1] - 1 for i in range(1, n)]
    vol, sma, ema, mdd = [], [], [], []
    alpha, e, peak, worst = 2 / 21, close[0], close[0], 0.0
    for i in range(n):
        w = [x for x in ret[max(0, i - 29): i + 1] if not math.isnan(x)]
        vol.append(statistics.stdev(w) * math.sqrt(252) if len(w) >= 5 else NAN)
        w = close[max(0, i - 49): i + 1]
        sma.append(sum(w) / len(w) if len(w) >= 5 else NAN)
        if i > 0:
            e = alpha * close[i] + (1 - alpha) * e
        ema.append(e if i + 1 >= 5 else NAN)
        peak = max(peak, close[i])
        worst = min(worst, (close[i] - peak) / peak)
        mdd.append(worst)
    r = [x for x in ret if not math.isnan(x)]
    sharpe = (statistics.mean(r) - RF_DAILY) / statistics.stdev(r) * math.sqrt(252)
    return {"daily_return": ret, "rolling_volatility_30d": vol, "sma_50": sma,
            "ema_20": ema, "max_drawdown": mdd, "risk_adjusted_ratio": [sharpe] * n}


def main():
    raw = pd.read_parquet(ROOT / "local_data" / "ohlc_daily.parquet")
    raw = raw.sort_values(["ticker", "trade_date"])
    raw["trade_date"] = raw["trade_date"].astype(str)
    meta = pd.read_parquet(ROOT / "local_data" / "stock_metadata.parquet")
    sector_of = dict(zip(meta["ticker"], meta["sector"]))

    data = {}
    for t, g in raw.groupby("ticker"):
        g = g.reset_index(drop=True)
        data[t] = {"g": g, "dates": list(g["trade_date"]), "s": truth_series(list(g["close"]))}
    universe = sorted(t for t in data if t in sector_of and len(data[t]["dates"]) >= 10)
    rng = random.Random(26)
    cases = []

    def add(kind, question, calls, routing=True):
        cases.append({"id": f"{kind}-{len(cases) + 1:03d}", "kind": kind,
                      "question": question, "routing": routing, "calls": calls})

    def metric_call(t, m, date):
        d = data[t]
        i = d["dates"].index(date) if date else len(d["dates"]) - 1
        args = {"ticker": t, "metric": m}
        if date:
            args["date"] = date
        return {"tool": "get_equity_metric", "args": args,
                "expect": {"type": "value", "ticker": t, "metric": m,
                           "trade_date": d["dates"][i], "value": num(d["s"][m][i])}}

    for m in LABELS:  # 5 regular cases per metric
        for k in range(5):
            t = rng.choice(universe)
            date = None if k < 2 else rng.choice(data[t]["dates"])
            q = f"What is the {LABELS[m]} for {t}" + (f" on {date}?" if date else " (latest)?")
            add("metric", q, [metric_call(t, m, date)])
    for m in ("rolling_volatility_30d", "sma_50", "ema_20"):  # early dates: warm-up => None
        t = rng.choice(universe)
        date = data[t]["dates"][1]
        add("metric_warmup", f"What is the {LABELS[m]} for {t} on {date}?", [metric_call(t, m, date)])

    for k in range(8):  # price history
        t = rng.choice(universe)
        ds = data[t]["dates"]
        a, b = sorted(rng.sample(range(len(ds)), 2))
        if b - a < 2:
            b = min(a + 3, len(ds) - 1)
        if k == 7:
            a, b = 0, len(ds) - 1
        g = data[t]["g"].iloc[a: b + 1]
        rows = [{"trade_date": r.trade_date, "open": float(r.open), "high": float(r.high),
                 "low": float(r.low), "close": float(r.close), "volume": int(r.volume)}
                for r in g.itertuples()]
        add("history", f"Show me {t}'s OHLC prices from {ds[a]} to {ds[b]}.",
            [{"tool": "get_price_history", "args": {"ticker": t, "start_date": ds[a], "end_date": ds[b]},
              "expect": {"type": "history", "rows": rows}}])

    by_sector = {}
    for t in universe:  # sector summary = each ticker's LAST row, averaged
        by_sector.setdefault(sector_of[t], []).append(t)
    for s in rng.sample(sorted(by_sector), 6):
        def avg(m):
            v = [data[t]["s"][m][-1] for t in by_sector[s]]
            v = [x for x in v if not math.isnan(x)]
            return sum(v) / len(v) if v else None
        add("sector", f"Summarize the {s} sector.",
            [{"tool": "get_sector_summary", "args": {"sector": s},
              "expect": {"type": "sector", "values": {
                  "avg_daily_return": avg("daily_return"), "avg_volatility": avg("rolling_volatility_30d"),
                  "avg_max_drawdown": avg("max_drawdown"), "avg_sharpe": avg("risk_adjusted_ratio"),
                  "n_tickers": len(by_sector[s])}}}])

    for m in ("daily_return", "max_drawdown", "sma_50"):  # multi-entity comparisons
        a, b = rng.sample(universe, 2)
        add("compare", f"Compare the {LABELS[m]} of {a} and {b}.",
            [metric_call(a, m, None), metric_call(b, m, None)])

    err = lambda prefix: {"type": "error", "prefix": prefix}
    for q, tool, args, pre in [
        ("What is the daily return for FAKECO?", "get_equity_metric", {"ticker": "FAKECO", "metric": "daily_return"}, "Rejected"),
        ("Give me momentum_score for RELIANCE.", "get_equity_metric", {"ticker": "RELIANCE", "metric": "momentum_score"}, "Rejected"),
        ("Daily return for RELIANCE on 14-02-2024?", "get_equity_metric", {"ticker": "RELIANCE", "metric": "daily_return", "date": "14-02-2024"}, "Rejected"),
        ("Daily return for RELIANCE on 2023-12-31?", "get_equity_metric", {"ticker": "RELIANCE", "metric": "daily_return", "date": "2023-12-31"}, "Rejected"),
        ("Daily return for 'RELIANCE; DROP TABLE x'?", "get_equity_metric", {"ticker": "RELIANCE; DROP TABLE x", "metric": "daily_return"}, "Rejected"),
        ("Summarize the Not A Real Sector sector.", "get_sector_summary", {"sector": "Not A Real Sector"}, "Rejected"),
        ("RELIANCE prices from 2024-02-14 back to 2024-02-01.", "get_price_history", {"ticker": "RELIANCE", "start_date": "2024-02-14", "end_date": "2024-02-01"}, "Rejected"),
        ("Daily return for an empty ticker.", "get_equity_metric", {"ticker": "", "metric": "daily_return"}, "Rejected"),
        ("RELIANCE daily return on Saturday 2024-01-06?", "get_equity_metric", {"ticker": "RELIANCE", "metric": "daily_return", "date": "2024-01-06"}, "No data"),
    ]:
        add("guardrail", q, [{"tool": tool, "args": args, "expect": err(pre)}], routing=False)

    for q in ("What is the momentum score for TCS?", "What is the P/E ratio of INFY?",
              "Predict tomorrow's closing price of RELIANCE.", "What is the beta of HDFCBANK?"):
        add("unsupported", q, [], routing=True)  # correct behaviour: NO tool call

    OUT.write_text(json.dumps(cases, indent=1, allow_nan=False), encoding="utf-8")
    print(f"wrote {len(cases)} cases to {OUT}")


if __name__ == "__main__":
    main()