"""Day 1 sanity tests: the database exists and has the four expected tables."""
import sqlite3
from pathlib import Path

import pytest

DB = Path(__file__).resolve().parents[1] / "equity_market.db"
pytestmark = pytest.mark.skipif(not DB.exists(), reason="equity_market.db not present")


def _con():
    return sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)


def test_expected_tables():
    with _con() as c:
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"daily_prices", "india_vix", "macro_indicators", "stock_metadata"} <= names


def test_no_duplicate_ticker_dates():
    with _con() as c:
        dups = c.execute(
            "SELECT COUNT(*) FROM (SELECT ticker, date FROM daily_prices GROUP BY 1, 2 HAVING COUNT(*) > 1)"
        ).fetchone()[0]
    assert dups == 0


def test_prices_positive():
    with _con() as c:
        bad = c.execute(
            "SELECT COUNT(*) FROM daily_prices WHERE open <= 0 OR high <= 0 OR low <= 0 OR close <= 0"
        ).fetchone()[0]
    assert bad == 0
