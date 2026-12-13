"""Day 10: replay ~30 consecutive trading days end-to-end:
Kafka producer -> consumer (Bronze) -> Spark pipeline (Silver MERGE).

Usage:
    python src/lakehouse/replay_month.py --start 2024-01-02 --days 30
"""
from __future__ import annotations

import argparse
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "equity_market.db"
PYTHON = sys.executable


def trading_dates(start: str, count: int) -> list[str]:
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT DISTINCT date FROM daily_prices WHERE date >= ? ORDER BY date LIMIT ?",
            (f"{start} 00:00:00", count),
        ).fetchall()
    finally:
        con.close()
    return [r[0].split(" ")[0] for r in rows]


def run(cmd: list[str], retries: int = 1) -> None:
    for attempt in range(retries + 1):
        result = subprocess.run(cmd, cwd=ROOT)
        if result.returncode == 0:
            return
        if attempt < retries:
            print(f"  Command failed (attempt {attempt + 1}), retrying in 5s: {' '.join(cmd)}")
            time.sleep(5)
    raise RuntimeError(f"Command failed after {retries + 1} attempts: {' '.join(cmd)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-01-02")
    ap.add_argument("--days", type=int, default=30)
    args = ap.parse_args()

    dates = trading_dates(args.start, args.days)
    print(f"Replaying {len(dates)} trading days: {dates[0]} to {dates[-1]}\n")

    for i, trade_date in enumerate(dates, 1):
        print(f"[{i}/{len(dates)}] {trade_date}")
        run([PYTHON, "src/streaming/producer.py", "--date", trade_date])
        run([PYTHON, "src/streaming/consumer.py"])
        run([PYTHON, "src/lakehouse/pipeline.py", trade_date])
        time.sleep(3)  # let the previous Spark JVM fully shut down before the next starts
        print()

    print("Replay complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())