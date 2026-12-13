"""Day 6: unit tests for validate() using deliberately broken synthetic rows."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "validation"))
from validate import validate  # noqa: E402


def make_row(**overrides) -> dict:
    row = {
        "date": "2024-01-02 00:00:00",
        "open": 100.0,
        "high": 105.0,
        "low": 99.0,
        "close": 102.0,
        "adj_close": 102.0,
        "volume": 1000,
        "ticker": "TESTCO",
    }
    row.update(overrides)
    return row


def test_clean_row_passes():
    df = pd.DataFrame([make_row()])
    clean, rejected, report = validate(df, "2024-01-02")
    assert len(clean) == 1
    assert len(rejected) == 0
    assert report.passed()


def test_negative_price_rejected():
    df = pd.DataFrame([make_row(low=-1.0)])
    _, rejected, report = validate(df, "2024-01-02")
    assert len(rejected) == 1
    assert report.checks["non_positive_price"] == 1
    assert not report.passed()


def test_high_below_close_rejected():
    df = pd.DataFrame([make_row(high=90.0)])  # high < close=102, impossible bar
    _, rejected, report = validate(df, "2024-01-02")
    assert len(rejected) == 1
    assert report.checks["high_too_low"] == 1


def test_duplicate_ticker_date_rejected():
    df = pd.DataFrame([make_row(), make_row()])  # same ticker, same date, twice
    clean, rejected, report = validate(df, "2024-01-02")
    assert len(clean) == 1
    assert len(rejected) == 1
    assert report.checks["duplicate_ticker_date"] == 1


def test_null_value_rejected():
    df = pd.DataFrame([make_row(volume=None)])
    _, rejected, report = validate(df, "2024-01-02")
    assert len(rejected) == 1
    assert report.checks["null_or_malformed"] == 1


def test_missing_ticker_flagged_not_rejected():
    df = pd.DataFrame([make_row()])
    clean, rejected, report = validate(df, "2024-01-02", expected_tickers={"TESTCO", "OTHERCO"})
    assert len(clean) == 1  
    assert report.missing_tickers == ["OTHERCO"]  
    assert not report.passed()  