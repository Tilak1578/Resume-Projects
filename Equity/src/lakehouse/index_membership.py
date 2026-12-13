"""Day 9: build point-in-time index membership intervals from observed trading
dates, and load them into the (currently empty) index_membership Iceberg table.

valid_from = ticker's first trade date in daily_prices
valid_to   = ticker's last trade date, or NULL if it was still trading on the
             dataset's final date (2024-12-30) -- meaning "still a member"
"""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

import pyarrow as pa
from pyiceberg.catalog import load_catalog

CATALOG_NAME = "nifty500"
NAMESPACE = "nifty500"
TABLE = f"{NAMESPACE}.index_membership"

CATALOG_CONFIG = {
    "uri": "http://localhost:8181",
    "s3.endpoint": "http://localhost:9000",
    "s3.access-key-id": "minioadmin",
    "s3.secret-access-key": "minioadmin123",
    "s3.path-style-access": "true",
}

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "equity_market.db"

ARROW_SCHEMA = pa.schema([
    pa.field("ticker", pa.string(), nullable=False),
    pa.field("valid_from", pa.date32(), nullable=False),
    pa.field("valid_to", pa.date32(), nullable=True),
    pa.field("source", pa.string(), nullable=True),
])


def build_membership_intervals() -> pa.Table:
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute(
            """
            SELECT ticker, MIN(date) AS first_date, MAX(date) AS last_date,
                   (SELECT MAX(date) FROM daily_prices) AS dataset_end
            FROM daily_prices
            WHERE ticker != 'NIFTY_50'
            GROUP BY ticker
            """
        ).fetchall()
    finally:
        con.close()

    tickers, valid_froms, valid_tos, sources = [], [], [], []
    for ticker, first_date, last_date, dataset_end in rows:
        tickers.append(ticker)
        valid_froms.append(date.fromisoformat(first_date.split(" ")[0]))
        still_trading = last_date == dataset_end
        valid_tos.append(None if still_trading else date.fromisoformat(last_date.split(" ")[0]))
        sources.append("derived:first/last trade date in daily_prices (stand-in, not official NSE membership)")

    return pa.table(
        {"ticker": tickers, "valid_from": valid_froms, "valid_to": valid_tos, "source": sources},
        schema=ARROW_SCHEMA,
    )


def get_membership_as_of(catalog, as_of: str) -> list[str]:
    """Return the tickers that were 'members' on the given date: their
    valid_from <= as_of, and (valid_to is NULL or valid_to >= as_of)."""
    table = catalog.load_table(TABLE)
    df = table.scan().to_pandas()
    as_of_date = date.fromisoformat(as_of)
    mask = (df["valid_from"] <= as_of_date) & (df["valid_to"].isna() | (df["valid_to"] >= as_of_date))
    return sorted(df.loc[mask, "ticker"].tolist())


if __name__ == "__main__":
    catalog = load_catalog(CATALOG_NAME, **CATALOG_CONFIG)
    table = catalog.load_table(TABLE)

    arrow_table = build_membership_intervals()
    print(f"Built {arrow_table.num_rows} membership intervals.")

    table.overwrite(arrow_table)
    print(f"Loaded into {TABLE}.\n")

    print("=== Constituent counts by year (Day 9 Step 3) ===")
    snapshots = {}
    for year in [2014, 2018, 2020, 2024]:
        members = get_membership_as_of(catalog, f"{year}-06-01")
        snapshots[year] = set(members)
        print(f"{year}-06-01: {len(members)} constituents")

    print("\n=== Spot-check: did membership windows actually get respected? ===")
    # AADHARHFC first traded 2024-05-15 -- should NOT appear in 2014, 2018, or 2020
    for year in [2014, 2018, 2020, 2024]:
        present = "AADHARHFC" in snapshots[year]
        print(f"AADHARHFC a member as of {year}-06-01? {present}")

    print("\n=== Historical (2014) vs current (2024) constituents (Day 9 Step 4) ===")
    only_2014 = snapshots[2014] - snapshots[2024]
    only_2024 = snapshots[2024] - snapshots[2014]
    both = snapshots[2014] & snapshots[2024]
    print(f"In 2014 but gone by 2024 (delisted/dropped): {len(only_2014)}")
    print(f"In 2024 but not in 2014 (added since): {len(only_2024)}")
    print(f"In both (survived the whole period): {len(both)}")
    print(
        f"\nSurvivorship-bias note: a backtest using only today's {len(snapshots[2024])} "
        f"constituents and running it back to 2014 would silently exclude the "
        f"{len(only_2024)} names added since then (they'd show as 'always there' "
        f"when they shouldn't), and would never have known about the "
        f"{len(only_2014)} names that existed in 2014 but are gone now -- making "
        f"historical performance look better than it really was, since the "
        f"survivors are overrepresented."
    )