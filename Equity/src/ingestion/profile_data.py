"""Day 1: load the four tables from equity_market.db into pandas and profile them.

Run from the project root (the Equity folder):
    python src/ingestion/profile_data.py
Writes a Markdown report to reports/day1_data_profile.md and prints it.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "equity_market.db"
DEFAULT_TICKERS = ROOT / "data" / "reference" / "valid_tickers.csv"
DEFAULT_OUT = ROOT / "reports" / "day1_data_profile.md"

TABLES = {
    "daily_prices": ["date"],
    "india_vix": ["date"],
    "macro_indicators": ["date"],
    "stock_metadata": [],
}
KEYS = {
    "daily_prices": ["ticker", "date"],
    "india_vix": ["date"],
    "macro_indicators": ["date"],
    "stock_metadata": ["ticker"],
}


def load_tables(db_path: Path) -> dict[str, pd.DataFrame]:
    con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        return {
            name: pd.read_sql_query(f'SELECT * FROM "{name}"', con, parse_dates=dates)
            for name, dates in TABLES.items()
        }
    finally:
        con.close()


def md(df: pd.DataFrame | pd.Series) -> str:
    return df.to_markdown() if hasattr(df, "to_markdown") else str(df)


def profile_table(name: str, df: pd.DataFrame) -> list[str]:
    out = [f"## {name}", ""]
    out.append(f"- Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    out.append(f"- Memory: {df.memory_usage(deep=True).sum() / 1e6:.1f} MB")
    full_dups = int(df.duplicated().sum())
    key_dups = int(df.duplicated(subset=KEYS[name]).sum())
    out.append(f"- Exact duplicate rows: {full_dups:,}")
    out.append(f"- Duplicate keys on {KEYS[name]}: {key_dups:,}")
    if "date" in df:
        out.append(f"- Date range: {df['date'].min().date()} to {df['date'].max().date()}")
        out.append(f"- Distinct dates: {df['date'].nunique():,}")
    if "ticker" in df:
        out.append(f"- Distinct tickers: {df['ticker'].nunique():,}")
    out += ["", "**dtypes and missing values**", ""]
    info = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "missing_pct": (df.isna().mean() * 100).round(3),
    })
    out += [md(info), ""]
    num = df.select_dtypes("number")
    if not num.empty:
        out += ["**describe()**", "", md(num.describe().T.round(4)), ""]
    return out


def price_checks(px: pd.DataFrame) -> list[str]:
    out = ["## daily_prices: extra checks (preview of Day 6 validation)", ""]
    checks = {
        "high < max(open, close)": px["high"] < px[["open", "close"]].max(axis=1),
        "low > min(open, close)": px["low"] > px[["open", "close"]].min(axis=1),
        "any price <= 0": (px[["open", "high", "low", "close", "adj_close"]] <= 0).any(axis=1),
        "volume == 0": px["volume"] == 0,
        "volume < 0": px["volume"] < 0,
        "open == high == low == close": (px["open"] == px["high"]) & (px["high"] == px["low"]) & (px["low"] == px["close"]),
        "date on a weekend": px["date"].dt.dayofweek >= 5,
    }
    rows = [(k, int(v.sum())) for k, v in checks.items()]
    out += [md(pd.DataFrame(rows, columns=["check", "rows"]).set_index("check")), ""]

    per = px.groupby("ticker").agg(rows=("date", "size"), first=("date", "min"), last=("date", "max"))
    all_dates = px["date"].nunique()
    out.append(f"- Trading dates in the whole table: {all_dates:,}")
    out.append(f"- Tickers with full history (first date = table start): {(per['first'] == px['date'].min()).sum():,}")
    out.append(f"- Tickers that start later (listed / added after 2014): {(per['first'] > px['date'].min()).sum():,}")
    out.append(f"- Tickers that end before the last date: {(per['last'] < px['date'].max()).sum():,}")
    out += ["", "**Rows per ticker**", "", md(per["rows"].describe().round(1).to_frame()), ""]
    out += ["**10 tickers with the fewest rows**", "", md(per.sort_values("rows").head(10)), ""]
    yearly = px.groupby(px["date"].dt.year).agg(rows=("ticker", "size"), tickers=("ticker", "nunique"), dates=("date", "nunique"))
    out += ["**Coverage by year**", "", md(yearly), ""]
    return out


def cross_checks(t: dict[str, pd.DataFrame], tickers_csv: Path) -> list[str]:
    out = ["## Cross-table checks", ""]
    px_t = set(t["daily_prices"]["ticker"].unique())
    meta_t = set(t["stock_metadata"]["ticker"].unique())
    out.append(f"- Tickers in prices but not metadata: {len(px_t - meta_t)} {sorted(px_t - meta_t)[:20]}")
    out.append(f"- Tickers in metadata but not prices: {len(meta_t - px_t)} {sorted(meta_t - px_t)[:20]}")
    if tickers_csv.exists():
        valid = set(pd.read_csv(tickers_csv)["ticker"].str.replace(r"\.NS$", "", regex=True))
        out.append(f"- valid_tickers.csv entries: {len(valid)}")
        out.append(f"- In valid_tickers.csv but no price data: {len(valid - px_t)} {sorted(valid - px_t)[:30]}")
        out.append(f"- In price data but not in valid_tickers.csv: {len(px_t - valid)} {sorted(px_t - valid)[:20]}")
    else:
        out.append(f"- valid_tickers.csv not found at {tickers_csv}, skipped")
    px_dates = set(t["daily_prices"]["date"].unique())
    vix_dates = set(t["india_vix"]["date"].unique())
    out.append(f"- Price dates with no VIX value: {len(px_dates - vix_dates)}")
    out.append(f"- VIX dates with no price data: {len(vix_dates - px_dates)}")
    out += ["", "**Sector counts (stock_metadata)**", "", md(t["stock_metadata"]["sector"].value_counts().to_frame()), ""]
    out += ["**Market-cap band counts**", "", md(t["stock_metadata"]["market_cap_band"].value_counts(dropna=False).to_frame()), ""]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--tickers", type=Path, default=DEFAULT_TICKERS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if not a.db.exists():
        print(f"Database not found: {a.db}", file=sys.stderr)
        return 1
    t = load_tables(a.db)
    lines = ["# Day 1 data profile", "", f"Source: `{a.db.name}`", ""]
    for name, df in t.items():
        lines += profile_table(name, df)
    lines += price_checks(t["daily_prices"])
    lines += cross_checks(t, a.tickers)
    report = "\n".join(lines)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nReport written to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
