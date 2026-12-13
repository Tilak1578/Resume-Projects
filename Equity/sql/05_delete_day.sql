DELETE FROM silver_daily_prices WHERE trade_date = DATE '2024-01-02';

SELECT count(*) AS silver_rows_left FROM silver_daily_prices WHERE trade_date = DATE '2024-01-02';