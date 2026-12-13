"""Day 3: replay one historical trading day of NIFTY 500 OHLCV data as Kafka events.

Usage:
    python src/streaming/producer.py --date 2024-01-02
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

from kafka import KafkaProducer
from kafka.errors import KafkaError

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "equity_market.db"
TOPIC = "nifty500.ohlcv"
BOOTSTRAP = "localhost:9092"


def fetch_day(trade_date: str) -> list[dict]:
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        cur = con.execute(
            "SELECT ticker, date, open, high, low, close, adj_close, volume "
            "FROM daily_prices WHERE date = ? ORDER BY ticker",
            (f"{trade_date} 00:00:00",),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="Trading date, e.g. 2024-01-02")
    args = ap.parse_args()

    rows = fetch_day(args.date)
    if not rows:
        print(f"No rows found for {args.date}. Pick a date that's a trading day.", file=sys.stderr)
        return 1

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP,
        key_serializer=lambda k: k.encode("utf-8"),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    failures = 0

    def on_error(exc):
        nonlocal failures
        failures += 1
        print(f"  delivery FAILED: {exc}", file=sys.stderr)

    for row in rows:
        row["date"] = row["date"].split(" ")[0]  # keep it plain YYYY-MM-DD on the wire
        producer.send(TOPIC, key=row["ticker"], value=row).add_errback(on_error)

    # Batch-completion marker: a sentinel record the consumer watches for.
    marker = {
        "type": "BATCH_END",
        "trade_date": args.date,
        "record_count": len(rows),
        "produced_at": time.time(),
    }
    producer.send(TOPIC, key="__batch_end__", value=marker).add_errback(on_error)

    producer.flush(timeout=10)  # block until every message is acknowledged or times out
    producer.close()

    if failures:
        print(f"{failures} message(s) failed to deliver.", file=sys.stderr)
        return 1
    print(f"Published {len(rows)} records for {args.date}, plus 1 batch-end marker.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())