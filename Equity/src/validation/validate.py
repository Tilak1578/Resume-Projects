"""Day 6: reusable data-quality validation for one day's OHLCV batch.

validate() takes a DataFrame of daily_prices-shaped rows for ONE trade_date and
returns (clean_df, rejected_df, report) rather than silently dropping bad rows.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class ValidationReport:
    trade_date: str
    input_rows: int
    clean_rows: int
    rejected_rows: int
    checks: dict[str, int] = field(default_factory=dict)  # check name -> rows failing it
    missing_tickers: list[str] = field(default_factory=list)

    def passed(self) -> bool:
        return self.rejected_rows == 0 and not self.missing_tickers

    def to_markdown(self) -> str:
        lines = [
            f"# Data quality report: {self.trade_date}",
            "",
            f"- Input rows: {self.input_rows}",
            f"- Clean rows: {self.clean_rows}",
            f"- Rejected rows: {self.rejected_rows}",
            f"- Overall: {'PASS' if self.passed() else 'FAIL'}",
            "",
            "## Failing checks (row counts, a row can fail more than one)",
            "",
        ]
        for name, count in self.checks.items():
            lines.append(f"- {name}: {count}")
        lines += ["", "## Missing bars (expected ticker, no row this date)", ""]
        lines.append(", ".join(self.missing_tickers) if self.missing_tickers else "(none)")
        return "\n".join(lines)


def validate(
    df: pd.DataFrame,
    trade_date: str,
    expected_tickers: set[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, ValidationReport]:
    """Validate one day's OHLCV rows.

    expected_tickers: the set of tickers that should have a bar on this date
    (e.g. the full universe, or the day's prior-day tickers). Pass None to skip
    missing-bar detection.
    """
    reject_mask = pd.Series(False, index=df.index)
    checks: dict[str, int] = {}

    def record(name: str, mask: pd.Series) -> None:
        nonlocal reject_mask
        checks[name] = int(mask.sum())
        reject_mask = reject_mask | mask

    # Nulls / malformed
    required_cols = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume"]
    record("null_or_malformed", df[required_cols].isna().any(axis=1))

    # Duplicate ticker/date
    record("duplicate_ticker_date", df.duplicated(subset=["ticker", "date"], keep="first"))

    # OHLC ordering
    price_cols = ["open", "high", "low", "close"]
    safe = df[price_cols].notna().all(axis=1)
    high_ok = ~safe | (df["high"] >= df[["open", "close"]].max(axis=1))
    low_ok = ~safe | (df["low"] <= df[["open", "close"]].min(axis=1))
    record("high_too_low", ~high_ok)
    record("low_too_high", ~low_ok)

    # Zero or negative prices
    price_check_cols = ["open", "high", "low", "close", "adj_close"]
    record("non_positive_price", (df[price_check_cols] <= 0).any(axis=1))

    # Negative volume (zero volume is suspicious but not rejected outright)
    record("negative_volume", df["volume"] < 0)

    clean_df = df[~reject_mask].copy()
    rejected_df = df[reject_mask].copy()

    missing_tickers: list[str] = []
    if expected_tickers is not None:
        present = set(df["ticker"].unique())
        missing_tickers = sorted(expected_tickers - present)

    report = ValidationReport(
        trade_date=trade_date,
        input_rows=len(df),
        clean_rows=len(clean_df),
        rejected_rows=len(rejected_df),
        checks=checks,
        missing_tickers=missing_tickers,
    )
    return clean_df, rejected_df, report