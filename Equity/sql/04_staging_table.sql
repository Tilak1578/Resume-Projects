CREATE EXTERNAL TABLE IF NOT EXISTS bronze_ohlcv_batches (
  ticker string,
  `date` string,
  open double,
  high double,
  low double,
  close double,
  adj_close double,
  volume bigint
)
STORED AS PARQUET
LOCATION 's3://nifty500-equity-datalake-190382576646/staging/ohlcv/';