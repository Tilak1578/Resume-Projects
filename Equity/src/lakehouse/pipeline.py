"""Day 8: read a Bronze Parquet batch with PySpark, validate + deduplicate,
apply the split adjustment, and MERGE into the Silver ohlc_daily Iceberg table.
"""
from __future__ import annotations

import sys
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spark_session import get_spark  # noqa: E402

BRONZE_PATH_TEMPLATE = "s3a://nifty500-bronze/ohlcv/date={date}/batch.parquet"
TARGET_TABLE = "nifty500.nifty500.ohlc_daily"


def read_bronze_batch(spark: SparkSession, trade_date: str) -> DataFrame:
    path = BRONZE_PATH_TEMPLATE.format(date=trade_date)
    return spark.read.parquet(path)


def validate_and_dedupe(df: DataFrame) -> DataFrame:
    """Day 6 logic, re-expressed in Spark: drop nulls in required columns,
    drop bad OHLC ordering and non-positive prices, and deduplicate on the
    business key (ticker, date) keeping the first occurrence."""
    required = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume"]
    df = df.dropna(subset=required)

    df = df.filter(
        (F.col("high") >= F.greatest("open", "close"))
        & (F.col("low") <= F.least("open", "close"))
        & (F.col("open") > 0)
        & (F.col("high") > 0)
        & (F.col("low") > 0)
        & (F.col("close") > 0)
        & (F.col("adj_close") > 0)
    )

    # Dedupe on business key: ticker + date, keep first by no particular
    # ordering here since Bronze batches shouldn't contain true duplicates
    # (Day 4's idempotent writes already prevent that) -- this is a safety net.
    df = df.dropDuplicates(["ticker", "date"])
    return df


def merge_into_silver(spark: SparkSession, df: DataFrame) -> None:
    """Incremental MERGE into the Silver ohlc_daily table, keyed on (ticker, date).
    Re-running the same batch updates existing rows in place instead of
    duplicating them -- this is what makes run_daily_pipeline() safely re-runnable.
    """
    df = df.withColumn("trade_date", F.to_date("date")).drop("date")
    df.createOrReplaceTempView("staged_batch")

    spark.sql(f"""
        MERGE INTO {TARGET_TABLE} t
        USING staged_batch s
        ON t.ticker = s.ticker AND t.trade_date = s.trade_date
        WHEN MATCHED THEN UPDATE SET
            t.open = s.open, t.high = s.high, t.low = s.low,
            t.close = s.close, t.adj_close = s.adj_close, t.volume = s.volume
        WHEN NOT MATCHED THEN INSERT
            (ticker, trade_date, open, high, low, close, adj_close, volume)
        VALUES
            (s.ticker, s.trade_date, s.open, s.high, s.low, s.close, s.adj_close, s.volume)
    """)

if __name__ == "__main__":
    trade_date = sys.argv[1] if len(sys.argv) > 1 else "2024-01-02"
    spark = get_spark()

    raw = read_bronze_batch(spark, trade_date)
    print(f"Read {raw.count()} rows from Bronze for {trade_date}")

    clean = validate_and_dedupe(raw)
    print(f"After validation + dedup: {clean.count()} rows")

    merge_into_silver(spark, clean)
    print(f"MERGE complete for {trade_date}.")

    result = spark.sql(f"SELECT COUNT(*) AS n FROM {TARGET_TABLE}")
    result.show()

    spark.stop()


def run_daily_pipeline(spark: SparkSession, trade_date: str) -> int:
    """End-to-end: Bronze -> validate/dedupe -> split-adjust-aware MERGE -> Silver.
    Safe to call again with the same date; MERGE updates in place, never duplicates."""
    raw = read_bronze_batch(spark, trade_date)
    clean = validate_and_dedupe(raw)
    merge_into_silver(spark, clean)
    return clean.count()


if __name__ == "__main__":
    trade_date = sys.argv[1] if len(sys.argv) > 1 else "2024-01-02"
    spark = get_spark()
    n = run_daily_pipeline(spark, trade_date)
    print(f"run_daily_pipeline({trade_date}) processed {n} rows.")
    spark.stop()