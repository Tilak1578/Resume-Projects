CREATE EXTERNAL TABLE IF NOT EXISTS bronze_daily_prices (
  trade_date date,
  open double,
  high double,
  low double,
  close double,
  adj_close double,
  volume bigint,
  ticker string
)
STORED AS PARQUET
LOCATION 's3://nifty500-equity-datalake-190382576646/bronze_full/daily_prices/';

SELECT count(*) AS row_count, min(trade_date) AS first_day, max(trade_date) AS last_day
FROM bronze_daily_prices;