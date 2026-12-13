"""Day 7: regression test against GPIL's real 1:5 split (2023-12-29 -> 2024-01-01)."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "lakehouse"))
from corporate_actions import apply_split_adjustment, detect_split_events  # noqa: E402

DB = Path(__file__).resolve().parents[1] / "equity_market.db"
pytestmark = pytest.mark.skipif(not DB.exists(), reason="equity_market.db not present")


def load_gpil() -> pd.DataFrame:
    import sqlite3

    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(
            "SELECT ticker, date, close FROM daily_prices WHERE ticker='GPIL' ORDER BY date",
            con, parse_dates=["date"],
        )
    finally:
        con.close()


def test_detects_the_known_gpil_split():
    events = detect_split_events(load_gpil())
    assert len(events) == 1
    event = events[0]
    assert event.event_date == pd.Timestamp("2024-01-01")
    assert 4.5 < event.ratio < 5.2  # real ratio is ~4.88, close to a 1:5 split


def test_adjustment_removes_the_discontinuity():
    gpil = load_gpil()
    events = detect_split_events(gpil)
    adjusted = apply_split_adjustment(gpil, events)

    before = adjusted[adjusted["date"] == "2023-12-29"]["split_adjusted_close"].iloc[0]
    after = adjusted[adjusted["date"] == "2024-01-01"]["split_adjusted_close"].iloc[0]
    # Post-adjustment, the two sides of the split should be close in price
    # (within normal daily movement, not the ~5x raw jump)
    assert abs(before - after) / after < 0.05


def test_raw_close_is_never_modified():
    gpil = load_gpil()
    events = detect_split_events(gpil)
    adjusted = apply_split_adjustment(gpil, events)
    pd.testing.assert_series_equal(adjusted["close"], gpil["close"], check_names=False)