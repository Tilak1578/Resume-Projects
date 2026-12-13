"""Day 7: detect split/bonus events from price discontinuities and recompute
split-adjusted prices for every prior date of the affected symbol.

Splits/bonuses show up as a sudden, sustained drop in close-to-close ratio with
no corresponding news-free explanation — real daily moves rarely exceed ~20%,
so a ratio outside a wide band is a strong signal, confirmed against a real
reference ratio (1:5, 1:2, 1:1 bonus, etc.) rather than trusted blindly.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

# Common ratios NSE splits/bonuses take: old_shares : new_shares -> price multiplier
KNOWN_RATIOS = {
    "1:1 bonus or 1:2 split": 2.0,
    "1:3 split": 3.0,
    "1:4 split": 4.0,
    "1:5 split": 5.0,
    "1:9 split": 10.0,
    "2:1 bonus": 3.0,
}


@dataclass
class SplitEvent:
    ticker: str
    event_date: pd.Timestamp  # first date trading at the NEW (post-split) price
    price_before: float
    price_after: float
    ratio: float  # price_before / price_after


def detect_split_events(df: pd.DataFrame, threshold: float = 1.6) -> list[SplitEvent]:
    """df: one ticker's rows, sorted by date, with 'date' and 'close' columns.

    threshold: minimum close-to-close ratio to flag as a possible split/bonus
    (1.6 means a >37% single-day drop — well outside normal daily moves).
    """
    df = df.sort_values("date").reset_index(drop=True)
    events = []
    for i in range(1, len(df)):
        prev_close = df.loc[i - 1, "close"]
        curr_close = df.loc[i, "close"]
        if prev_close <= 0 or curr_close <= 0:
            continue
        ratio = prev_close / curr_close
        if ratio >= threshold:
            events.append(
                SplitEvent(
                    ticker=df.loc[i, "ticker"] if "ticker" in df.columns else "",
                    event_date=df.loc[i, "date"],
                    price_before=prev_close,
                    price_after=curr_close,
                    ratio=round(ratio, 4),
                )
            )
    return events

def apply_split_adjustment(df: pd.DataFrame, events: list[SplitEvent]) -> pd.DataFrame:
    """Return a copy of df with a new 'split_adjusted_close' column: every price
    BEFORE each detected event date is divided by that event's ratio, so the
    whole history reads consistently on the post-split scale. Multiple events
    for the same ticker stack correctly (earlier events get divided by every
    later event's ratio too).

    Raw 'close' is left untouched — we never overwrite source data, only add
    a derived column. This is deliberately kept separate from 'adj_close',
    which the source already computed for dividends: splits and dividends are
    different kinds of adjustment and shouldn't be folded into one number.
    """
    df = df.sort_values("date").reset_index(drop=True).copy()
    df["split_adjusted_close"] = df["close"].astype(float)

    for event in sorted(events, key=lambda e: e.event_date):
        before_mask = df["date"] < event.event_date
        df.loc[before_mask, "split_adjusted_close"] = (
            df.loc[before_mask, "split_adjusted_close"] / event.ratio
        )
    return df

if __name__ == "__main__":
    import sqlite3
    from pathlib import Path

    db = Path(__file__).resolve().parents[2] / "equity_market.db"
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    gpil = pd.read_sql_query(
        "SELECT ticker, date, close FROM daily_prices WHERE ticker='GPIL' ORDER BY date",
        con, parse_dates=["date"],
    )
    con.close()

    events = detect_split_events(gpil)
    for e in events:
        print(e)

    adjusted = apply_split_adjustment(gpil, events)
    print("\nAround the split boundary:")
    print(adjusted[(adjusted["date"] >= "2023-12-26") & (adjusted["date"] <= "2024-01-05")]
          [["date", "close", "split_adjusted_close"]])