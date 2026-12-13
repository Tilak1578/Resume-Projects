CREATE TABLE silver_daily_prices
WITH (
  table_type = 'ICEBERG',
  location = 's3://nifty500-equity-datalake-190382576646/silver/daily_prices/',
  is_external = false,
  format = 'PARQUET',
  partitioning = ARRAY['year(trade_date)']
) AS
WITH checked AS (
  SELECT *,
    CASE
      WHEN ticker IS NULL OR trade_date IS NULL OR open IS NULL OR high IS NULL
        OR low IS NULL OR close IS NULL OR adj_close IS NULL OR volume IS NULL THEN 'null_or_malformed'
      WHEN open <= 0 OR high <= 0 OR low <= 0 OR close <= 0 OR adj_close <= 0 THEN 'non_positive_price'
      WHEN high < greatest(open, close) THEN 'high_too_low'
      WHEN low > least(open, close) THEN 'low_too_high'
      WHEN volume < 0 THEN 'negative_volume'
      ELSE NULL
    END AS reason,
    row_number() OVER (PARTITION BY ticker, trade_date ORDER BY volume DESC) AS rn
  FROM bronze_daily_prices
)
SELECT trade_date, open, high, low, close, adj_close, volume, ticker
FROM checked
WHERE reason IS NULL AND rn = 1;

CREATE TABLE rejected_daily_prices
WITH (
  format = 'PARQUET',
  external_location = 's3://nifty500-equity-datalake-190382576646/silver/rejected_daily_prices/'
) AS
WITH checked AS (
  SELECT *,
    CASE
      WHEN ticker IS NULL OR trade_date IS NULL OR open IS NULL OR high IS NULL
        OR low IS NULL OR close IS NULL OR adj_close IS NULL OR volume IS NULL THEN 'null_or_malformed'
      WHEN open <= 0 OR high <= 0 OR low <= 0 OR close <= 0 OR adj_close <= 0 THEN 'non_positive_price'
      WHEN high < greatest(open, close) THEN 'high_too_low'
      WHEN low > least(open, close) THEN 'low_too_high'
      WHEN volume < 0 THEN 'negative_volume'
      ELSE NULL
    END AS reason,
    row_number() OVER (PARTITION BY ticker, trade_date ORDER BY volume DESC) AS rn
  FROM bronze_daily_prices
)
SELECT trade_date, open, high, low, close, adj_close, volume, ticker,
       coalesce(reason, 'duplicate_ticker_date') AS reject_reason
FROM checked
WHERE reason IS NOT NULL OR rn > 1;

SELECT 'silver' AS tbl, count(*) AS n FROM silver_daily_prices
UNION ALL
SELECT 'rejected', count(*) FROM rejected_daily_prices
UNION ALL
SELECT 'bronze', count(*) FROM bronze_daily_prices;

SELECT reject_reason, count(*) AS n
FROM rejected_daily_prices
GROUP BY reject_reason
ORDER BY n DESC;