"""
Glue PySpark job: read bronze OHLCV batch from S3, validate it (same rules as
src/validation/validate.py, ported to Spark), and merge clean rows into an
Iceberg table registered in the Glue Data Catalog (nifty500_equity_db.silver_ohlcv).

Run via AWS Glue console with job parameters:
    --trade_date   e.g. 2024-01-02
    --bucket       nifty500-equity-datalake-190382576646
"""
import sys
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from pyspark.context import SparkContext
from pyspark.sql import functions as F

args = getResolvedOptions(sys.argv, ["trade_date", "bucket"])
TRADE_DATE = args["trade_date"]
BUCKET = args["bucket"]

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

input_path = f"s3://{BUCKET}/bronze/ohlcv/date={TRADE_DATE}/batch.parquet"
df = spark.read.parquet(input_path)

required_cols = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume"]

null_mask = F.lit(False)
for c in required_cols:
    null_mask = null_mask | F.col(c).isNull()

high_ok = (F.col("high") >= F.greatest(F.col("open"), F.col("close")))
low_ok = (F.col("low") <= F.least(F.col("open"), F.col("close")))

non_positive = F.lit(False)
for c in ["open", "high", "low", "close", "adj_close"]:
    non_positive = non_positive | (F.col(c) <= 0)

reject_mask = null_mask | (~high_ok) | (~low_ok) | non_positive | (F.col("volume") < 0)

clean_df = df.filter(~reject_mask).dropDuplicates(["ticker", "date"])
rejected_df = df.filter(reject_mask)

print(f"Input rows: {df.count()}, clean: {clean_df.count()}, rejected: {rejected_df.count()}")

# Write rejected rows to S3 for inspection (CSV, easy to open)
rejected_df.coalesce(1).write.mode("overwrite").option("header", True).csv(
    f"s3://{BUCKET}/silver/rejected/date={TRADE_DATE}/"
)

# Register/merge into an Iceberg table via the Glue Catalog
clean_df.createOrReplaceTempView("clean_batch")

spark.sql(f"""
    CREATE TABLE IF NOT EXISTS glue_catalog.nifty500_equity_db.silver_ohlcv
    USING iceberg
    LOCATION 's3://{BUCKET}/silver/ohlcv/'
    AS SELECT * FROM clean_batch WHERE 1=0
""")

spark.sql("""
    INSERT INTO glue_catalog.nifty500_equity_db.silver_ohlcv
    SELECT * FROM clean_batch
""")

print("Done.")