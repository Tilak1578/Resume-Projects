"""Compare Athena's silver table against a local pandas + DuckDB recomputation."""
import sys
import time
from pathlib import Path

import boto3
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "validation"))
from validate import validate  # noqa: E402

athena = boto3.client("athena", region_name="ap-southeast-2")


def athena_df(sql: str) -> pd.DataFrame:
    qid = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": "nifty500_equity_db"},
        WorkGroup="nifty500-equity-workgroup",
    )["QueryExecutionId"]
    while True:
        state = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if state != "SUCCEEDED":
        raise RuntimeError(f"Athena query {state}")
    rows = athena.get_query_results(QueryExecutionId=qid)["ResultSet"]["Rows"]
    header = [c["VarCharValue"] for c in rows[0]["Data"]]
    data = [[c.get("VarCharValue") for c in r["Data"]] for r in rows[1:]]
    return pd.DataFrame(data, columns=header)


# Local side: Day 6 pandas validation over the full table, then DuckDB aggregates
df = pd.read_parquet(ROOT / "local_data" / "daily_prices_full.parquet")
df = df.rename(columns={"trade_date": "date"})
clean_df, rejected_df, report = validate(df, "full-history")
clean_df = clean_df.rename(columns={"date": "trade_date"})
clean_df["trade_date"] = pd.to_datetime(clean_df["trade_date"])

con = duckdb.connect()
con.register("clean", clean_df)
local = con.execute(
    """
    SELECT year(trade_date) AS yr, count(*) AS n,
           CAST(sum(volume) AS BIGINT) AS vol, round(avg(close), 4) AS avg_close
    FROM clean GROUP BY 1 ORDER BY 1
    """
).df()

# Athena side: same aggregates over the Iceberg silver table
remote = athena_df(
    """
    SELECT year(trade_date) AS yr, count(*) AS n,
           sum(volume) AS vol, round(avg(close), 4) AS avg_close
    FROM silver_daily_prices GROUP BY 1 ORDER BY 1
    """
)
remote = remote.astype({"yr": "int64", "n": "int64", "vol": "int64", "avg_close": "float64"})

print(f"Local   clean={len(clean_df)}  rejected={len(rejected_df)}  checks={report.checks}")
print(f"Athena  clean={remote['n'].sum()}")

merged = local.merge(remote, on="yr", suffixes=("_local", "_athena"))
merged["match"] = (
    (merged["n_local"] == merged["n_athena"])
    & (merged["vol_local"] == merged["vol_athena"])
    & ((merged["avg_close_local"] - merged["avg_close_athena"]).abs() < 1e-3)
)
print(merged.to_string(index=False))
print("ALL MATCH" if merged["match"].all() and len(merged) == len(local) == len(remote) else "MISMATCH")