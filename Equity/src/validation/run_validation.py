"""Day 6 deliverable: run validate() against a real sample trading day and
produce a data-quality report plus a CSV of rejected rows.

Usage:
    python src/validation/run_validation.py --date 2024-01-02
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import validate  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "equity_market.db"
OUT_DIR = ROOT / "reports" / "data_quality"


def load_day(trade_date: str) -> pd.DataFrame:
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(
            "SELECT * FROM daily_prices WHERE date = ?",
            con,
            params=(f"{trade_date} 00:00:00",),
        )
    finally:
        con.close()


def load_universe() -> set[str]:
    """Tickers that were trading anywhere near this date — a rough stand-in for
    a point-in-time membership list, until Day 2's real index_membership table exists."""
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT DISTINCT ticker FROM daily_prices").fetchall()
        return {r[0] for r in rows} - {"NIFTY_50"}
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    args = ap.parse_args()

    df = load_day(args.date)
    if df.empty:
        print(f"No rows for {args.date}.", file=sys.stderr)
        return 1

    # NOTE: the full dataset's ticker universe over-counts expected tickers for
    # early dates (many weren't listed yet) — this will show a lot of "missing"
    # tickers for 2014-2024 dates. That's exactly the survivorship-bias problem
    # Day 2's real index_membership table is meant to fix; treat this as a stand-in.
    universe = load_universe()

    clean_df, rejected_df, report = validate(df, args.date, expected_tickers=universe)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = OUT_DIR / f"{args.date}.md"
    rejected_path = OUT_DIR / f"{args.date}_rejected.csv"
    report_path.write_text(report.to_markdown(), encoding="utf-8")
    rejected_df.to_csv(rejected_path, index=False)

    print(report.to_markdown())
    print(f"\nReport: {report_path}")
    print(f"Rejected rows CSV: {rejected_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())