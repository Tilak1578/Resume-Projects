"""Batch lifecycle steps for one trade date, run by Airflow (one step per task).

Usage:
    python src/cloud/batch_lifecycle.py <step> --date 2024-01-02
Steps: detect, check_manifest, stage, validate, transform_merge, verify, record
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError


import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from src.monitoring.metrics import emit

REGION = "ap-southeast-2"
BUCKET = "nifty500-equity-datalake-190382576646"
WORKGROUP = "nifty500-equity-workgroup"
DATABASE = "nifty500_equity_db"

s3 = boto3.client("s3", region_name=REGION)
athena = boto3.client("athena", region_name=REGION)


def keys(d):
    base = f"bronze/ohlcv/date={d}"
    return {
        "manifest": f"{base}/manifest.json",
        "batch": f"{base}/batch.parquet",
        "staged": f"staging/ohlcv/date={d}/batch.parquet",
        "marker": f"processed/date={d}/_SUCCESS.json",
    }


def query(sql):
    qid = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": DATABASE},
        WorkGroup=WORKGROUP,
    )["QueryExecutionId"]
    while True:
        ex = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        state = ex["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if state != "SUCCEEDED":
        raise RuntimeError(f"Athena {state}: {ex['Status'].get('StateChangeReason', '')}")
    print(f"  athena ok, scanned {ex['Statistics'].get('DataScannedInBytes', 0) / 1e6:.2f} MB")
    if not sql.lstrip().upper().startswith(("SELECT", "WITH")):
        return []
    rows = athena.get_query_results(QueryExecutionId=qid)["ResultSet"]["Rows"]
    return [[c.get("VarCharValue") for c in r["Data"]] for r in rows[1:]]


def checked_cte(d):
    return f"""checked AS (
      SELECT ticker, "date" AS d, open, high, low, close, adj_close, volume,
        CASE
          WHEN ticker IS NULL OR "date" IS NULL OR open IS NULL OR high IS NULL OR low IS NULL
            OR close IS NULL OR adj_close IS NULL OR volume IS NULL THEN 'null_or_malformed'
          WHEN open <= 0 OR high <= 0 OR low <= 0 OR close <= 0 OR adj_close <= 0 THEN 'non_positive_price'
          WHEN high < greatest(open, close) THEN 'high_too_low'
          WHEN low > least(open, close) THEN 'low_too_high'
          WHEN volume < 0 THEN 'negative_volume'
          ELSE NULL
        END AS reason,
        row_number() OVER (PARTITION BY ticker, "date" ORDER BY volume DESC) AS rn
      FROM bronze_ohlcv_batches
      WHERE "$path" LIKE '%/staging/ohlcv/date={d}/%'
    )"""


def read_manifest(d):
    body = s3.get_object(Bucket=BUCKET, Key=keys(d)["manifest"])["Body"].read()
    return json.loads(body)


def detect(d):
    k = keys(d)
    try:
        s3.head_object(Bucket=BUCKET, Key=k["manifest"])
    except ClientError as e:
        if e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            sys.exit(f"No manifest yet for {d}")
        raise
    try:
        marker = json.loads(s3.get_object(Bucket=BUCKET, Key=k["marker"])["Body"].read())
        print(f"REPLAY: {d} was already processed at {marker['recorded_at']}")
    except ClientError:
        print(f"{d}: new batch")


def check_manifest(d):
    m = read_manifest(d)
    if m["status"] != "success" or m["record_count"] <= 0:
        sys.exit(f"Bad manifest for {d}: {m}")
    s3.head_object(Bucket=BUCKET, Key=m["data_key"])
    print(f"Manifest ok: {m['record_count']} records")


def stage(d):
    k = keys(d)
    s3.copy_object(
        Bucket=BUCKET,
        Key=k["staged"],
        CopySource={"Bucket": BUCKET, "Key": k["batch"]},
    )
    print(f"Staged to s3://{BUCKET}/{k['staged']}")


def validate(d):
    expected = read_manifest(d)["record_count"]
    rows = query(
        f"""WITH {checked_cte(d)}
        SELECT CASE WHEN reason IS NOT NULL THEN reason
                    WHEN rn > 1 THEN 'duplicate_ticker_date' ELSE 'ok' END AS outcome,
               count(*) AS n
        FROM checked GROUP BY 1 ORDER BY 2 DESC"""
    )
    total = sum(int(n) for _, n in rows)
    for outcome, n in rows:
        print(f"  {outcome}: {n}")
    if total != expected:
        sys.exit(f"Row count mismatch: manifest says {expected}, staged data has {total}")
    print(f"Validated {total} rows (matches manifest)")


def transform_merge(d):
    query(f"DELETE FROM rejected_daily_prices WHERE trade_date = DATE '{d}'")
    query(
        f"""INSERT INTO rejected_daily_prices
        WITH {checked_cte(d)}
        SELECT CAST(d AS date), open, high, low, close, adj_close, volume, ticker,
               coalesce(reason, 'duplicate_ticker_date')
        FROM checked WHERE reason IS NOT NULL OR rn > 1"""
    )
    query(
        f"""MERGE INTO silver_daily_prices t
        USING (
          WITH {checked_cte(d)}
          SELECT CAST(d AS date) AS trade_date, open, high, low, close, adj_close, volume, ticker
          FROM checked WHERE reason IS NULL AND rn = 1
        ) s
        ON t.ticker = s.ticker AND t.trade_date = s.trade_date
        WHEN MATCHED THEN UPDATE SET open = s.open, high = s.high, low = s.low,
          close = s.close, adj_close = s.adj_close, volume = s.volume
        WHEN NOT MATCHED THEN INSERT (trade_date, open, high, low, close, adj_close, volume, ticker)
          VALUES (s.trade_date, s.open, s.high, s.low, s.close, s.adj_close, s.volume, s.ticker)"""
    )
    print("Merged into silver_daily_prices")


def counts(d):
    clean_expected = int(query(
        f"WITH {checked_cte(d)} SELECT count(*) FROM checked WHERE reason IS NULL AND rn = 1"
    )[0][0])
    silver = int(query(
        f"SELECT count(*) FROM silver_daily_prices WHERE trade_date = DATE '{d}'"
    )[0][0])
    rejected = int(query(
        f"SELECT count(*) FROM rejected_daily_prices WHERE trade_date = DATE '{d}'"
    )[0][0])
    dupes = int(query(
        f"""SELECT count(*) - count(DISTINCT ticker) FROM silver_daily_prices
        WHERE trade_date = DATE '{d}'"""
    )[0][0])
    return clean_expected, silver, rejected, dupes


def verify(d):
    clean_expected, silver, rejected, dupes = counts(d)
    print(f"expected clean={clean_expected} silver={silver} rejected={rejected} duplicates={dupes}")
    if silver != clean_expected or dupes != 0:
        sys.exit("Data quality check FAILED")
    print("Data quality check passed")


def record(d):
    _, silver, rejected, _ = counts(d)
    marker = {
        "trade_date": d,
        "silver_rows": silver,
        "rejected_rows": rejected,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    s3.put_object(Bucket=BUCKET, Key=keys(d)["marker"], Body=json.dumps(marker, indent=2).encode())
    emit("Nifty500/Pipeline", PipelineSuccess=1, RowsIngested=silver + rejected)
    print(f"Recorded success: {marker}")


STEPS = {
    "detect": detect,
    "check_manifest": check_manifest,
    "stage": stage,
    "validate": validate,
    "transform_merge": transform_merge,
    "verify": verify,
    "record": record,
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=STEPS)
    ap.add_argument("--date", required=True)
    args = ap.parse_args()
    try:
        STEPS[args.step](args.date)
    except (Exception, SystemExit):
        emit("Nifty500/Pipeline", PipelineFailure=1)
        raise