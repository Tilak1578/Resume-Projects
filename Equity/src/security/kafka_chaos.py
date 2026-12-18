"""Day 29: duplicate events + consumer crash mid-batch.

  python -m src.security.kafka_chaos publish --date 2024-01-02   (every event sent twice)
  python -m src.security.kafka_chaos crash                       (read 300 msgs, die, no commit)
  python src/streaming/consumer.py                               (the real consumer)
  python -m src.security.kafka_chaos verify --date 2024-01-02
"""
import argparse
import io
import json
import os
import sys
from pathlib import Path

import pandas as pd
from kafka import KafkaConsumer, KafkaProducer

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "streaming"))
sys.path.insert(0, str(ROOT / "src" / "streaming" / ".."))
from minio_client import BRONZE_BUCKET, get_s3_client  # noqa: E402
from producer import fetch_day  # noqa: E402

TOPIC = "nifty500.ohlcv"
BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092")


def publish(date):
    rows = fetch_day(date)
    p = KafkaProducer(bootstrap_servers=BOOTSTRAP,
                      key_serializer=lambda k: k.encode(),
                      value_serializer=lambda v: json.dumps(v).encode())
    for row in rows:
        row["date"] = row["date"].split(" ")[0]
        p.send(TOPIC, key=row["ticker"], value=row)
        p.send(TOPIC, key=row["ticker"], value=row)  # duplicate event
    p.send(TOPIC, key="__batch_end__", value={
        "type": "BATCH_END", "trade_date": date, "record_count": len(rows)})
    p.flush(timeout=20)
    print("published %d unique rows as %d events + 1 marker" % (len(rows), 2 * len(rows)))


def crash():
    c = KafkaConsumer(TOPIC, bootstrap_servers=BOOTSTRAP, group_id="bronze-writer",
                      value_deserializer=lambda v: json.loads(v.decode()),
                      auto_offset_reset="earliest", enable_auto_commit=False,
                      consumer_timeout_ms=10000)
    n = 0
    for _ in c:
        n += 1
        if n == 300:
            print("read 300 messages, simulating a kill before any commit")
            os._exit(1)
    print("topic had fewer than 300 new messages; publish first")


def verify(date):
    s3 = get_s3_client()
    prefix = os.environ.get("BRONZE_PREFIX", "")
    key = "%sohlcv/date=%s/batch.parquet" % (prefix, date)
    df = pd.read_parquet(io.BytesIO(
        s3.get_object(Bucket=BRONZE_BUCKET, Key=key)["Body"].read()))
    dups = int(df.duplicated("ticker").sum())
    print("rows=%d unique_tickers=%d duplicate_rows=%d"
          % (len(df), df["ticker"].nunique(), dups))
    print("PASS" if dups == 0 else "FAIL: Bronze contains duplicate rows")
    sys.exit(0 if dups == 0 else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["publish", "crash", "verify"])
    ap.add_argument("--date", default="2024-01-02")
    a = ap.parse_args()
    {"publish": lambda: publish(a.date), "crash": crash,
     "verify": lambda: verify(a.date)}[a.cmd]()