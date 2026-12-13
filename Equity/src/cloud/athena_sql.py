"""Run each statement in a .sql file on Athena, wait, and print results + data scanned.

Usage:
    python src/cloud/athena_sql.py sql/01_bronze_table.sql
"""
import sys
import time
from pathlib import Path

import boto3

WORKGROUP = "nifty500-equity-workgroup"
DATABASE = "nifty500_equity_db"

athena = boto3.client("athena", region_name="ap-southeast-2")


def run(sql: str) -> None:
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

    scanned_mb = ex["Statistics"].get("DataScannedInBytes", 0) / 1e6
    print(f"[{state}] scanned {scanned_mb:.2f} MB")
    if state != "SUCCEEDED":
        print(ex["Status"].get("StateChangeReason", ""))
        raise SystemExit(1)

    if sql.lstrip().upper().startswith(("SELECT", "WITH")):
        rows = athena.get_query_results(QueryExecutionId=qid)["ResultSet"]["Rows"]
        for r in rows[:21]:
            print(" | ".join(c.get("VarCharValue", "") for c in r["Data"]))


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    for stmt in (s.strip() for s in text.split(";")):
        if stmt:
            print(f"\n> {stmt[:80]}...")
            run(stmt)