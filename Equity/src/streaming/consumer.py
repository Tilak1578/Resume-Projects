"""Day 4: consume nifty500.ohlcv, assemble one day's batch, write Bronze Parquet to MinIO.

Buffers records until it sees the BATCH_END marker, then writes the whole batch as one
Parquet file plus a manifest, and only commits the Kafka offset after the write succeeds.
This gives at-least-once delivery with idempotent persistence (NOT exactly-once --
if the consumer crashes after writing but before committing, it will reprocess the
same batch on restart; the deterministic path + overwrite makes that safe, not silent).

Day 29 hardening: duplicate events inside a batch are dropped (last record per ticker
wins), so Bronze never holds duplicate rows even if the producer sends an event twice.

Usage:
    python src/streaming/consumer.py            # run once, exit after one BATCH_END
    python src/streaming/consumer.py --forever   # keep consuming batch after batch
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
from kafka import KafkaConsumer, TopicPartition

sys.path.insert(0, str(Path(__file__).resolve().parent))
from minio_client import BRONZE_BUCKET, CLOUD_MODE, ensure_bucket, get_s3_client  # noqa: E402

TOPIC = "nifty500.ohlcv"
BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092")
GROUP_ID = "bronze-writer"
PREFIX = "bronze/" if CLOUD_MODE else ""


def batch_paths(trade_date: str) -> tuple[str, str]:
    """Deterministic, idempotent paths: same date always lands at the same key."""
    data_key = f"{PREFIX}ohlcv/date={trade_date}/batch.parquet"
    manifest_key = f"{PREFIX}ohlcv/date={trade_date}/manifest.json"
    return data_key, manifest_key


def write_batch(s3, trade_date: str, records: list[dict]) -> None:
    df = pd.DataFrame(records)
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    buf.seek(0)

    data_key, manifest_key = batch_paths(trade_date)
    s3.put_object(Bucket=BRONZE_BUCKET, Key=data_key, Body=buf.getvalue())

    manifest = {
        "trade_date": trade_date,
        "record_count": len(records),
        "status": "success",
        "written_at": time.time(),
        "data_key": data_key,
    }
    s3.put_object(
        Bucket=BRONZE_BUCKET,
        Key=manifest_key,
        Body=json.dumps(manifest, indent=2).encode("utf-8"),
    )
    print(f"Wrote {len(records)} records to s3://{BRONZE_BUCKET}/{data_key}")
    print(f"Manifest: s3://{BRONZE_BUCKET}/{manifest_key}")


def consume_one_batch(consumer: KafkaConsumer, s3) -> bool:
    """Buffer records until BATCH_END, write the batch, then commit the offset.

    Returns False if the consumer was closed/timed out without completing a batch.
    """
    buffer: list[dict] = []
    last_message = None

    for message in consumer:
        value = message.value
        if value.get("type") == "BATCH_END":
            trade_date = value["trade_date"]
            expected = value["record_count"]
            received = len(buffer)
            # Drop duplicate events: keep the last record per ticker.
            buffer = list({r["ticker"]: r for r in buffer}.values())
            if received != len(buffer):
                print(f"Dropped {received - len(buffer)} duplicate event(s) in batch {trade_date}.")
            if len(buffer) != expected:
                print(
                    f"WARNING: expected {expected} records, buffered {len(buffer)}. "
                    "Writing what we have, but check for dropped messages.",
                    file=sys.stderr,
                )
            write_batch(s3, trade_date, buffer)
            # Commit only now, after the write has succeeded. If we crashed before
            # this line, restarting would re-read from the last committed offset
            # and reprocess the batch -- safe, because the path above is deterministic.
            consumer.commit()
            print(f"Committed offset after batch {trade_date}.")
            return True
        buffer.append(value)
        last_message = message

    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forever", action="store_true", help="Keep consuming batch after batch")
    args = ap.parse_args()

    s3 = get_s3_client()
    ensure_bucket(s3, BRONZE_BUCKET)

    consumer = KafkaConsumer(
        TOPIC,
        bootstrap_servers=BOOTSTRAP,
        group_id=GROUP_ID,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=False,  # we commit manually, only after a successful write
        consumer_timeout_ms=10_000,  # stop waiting if no new messages for 10s
    )

    try:
        if args.forever:
            while True:
                ok = consume_one_batch(consumer, s3)
                if not ok:
                    print("No batch within timeout, waiting again...")
        else:
            ok = consume_one_batch(consumer, s3)
            print("Done." if ok else "No complete batch seen before timeout.")
            return 0 if ok else 1
    finally:
        consumer.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())