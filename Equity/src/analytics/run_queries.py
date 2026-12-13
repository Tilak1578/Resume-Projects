import duckdb

con = duckdb.connect("equity_analytics.duckdb")
con.execute("CREATE OR REPLACE VIEW ohlc_daily AS SELECT * FROM read_parquet('local_data/ohlc_daily.parquet');")
con.execute("CREATE OR REPLACE VIEW stock_metadata AS SELECT * FROM read_parquet('local_data/stock_metadata.parquet');")
con.execute("CREATE OR REPLACE VIEW index_membership AS SELECT * FROM read_parquet('local_data/index_membership.parquet');")

def run(title, sql):
    print(f"\n===== {title} =====")
    print(con.execute(sql).fetchdf())

# 1. Daily market-wide movement summary
run("1. Daily advancers/decliners", """
    WITH returns AS (
        SELECT ticker, trade_date, close,
               LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date) AS prev_close
        FROM ohlc_daily
    )
    SELECT trade_date,
           COUNT(*) FILTER (WHERE close > prev_close) AS advancers,
           COUNT(*) FILTER (WHERE close < prev_close) AS decliners,
           COUNT(*) FILTER (WHERE close = prev_close) AS unchanged,
           ROUND(AVG((close - prev_close) / prev_close * 100), 3) AS avg_pct_change
    FROM returns
    WHERE prev_close IS NOT NULL
    GROUP BY trade_date
    ORDER BY trade_date
""")

# 2. Per-ticker daily returns (sample)
run("2. Per-ticker daily returns (first 20 rows)", """
    SELECT ticker, trade_date, close,
           ROUND((close - LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date)) /
                 LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date) * 100, 3) AS pct_return
    FROM ohlc_daily
    ORDER BY ticker, trade_date
    LIMIT 20
""")

# 3. Sector performance
run("3. Average return by sector", """
    WITH returns AS (
        SELECT ticker, trade_date,
               (close - LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date)) /
               LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date) * 100 AS pct_return
        FROM ohlc_daily
    )
    SELECT m.sector, ROUND(AVG(r.pct_return), 3) AS avg_pct_return, COUNT(*) AS n
    FROM returns r
    JOIN stock_metadata m ON r.ticker = m.ticker
    WHERE r.pct_return IS NOT NULL
    GROUP BY m.sector
    ORDER BY avg_pct_return DESC
""")

# 4. Top volume tickers over the month
run("4. Top 10 tickers by total volume", """
    SELECT ticker, SUM(volume) AS total_volume
    FROM ohlc_daily
    GROUP BY ticker
    ORDER BY total_volume DESC
    LIMIT 10
""")

# 5. Missing dates / completeness check
run("5. Row counts per trading date", """
    SELECT trade_date, COUNT(*) AS n_tickers
    FROM ohlc_daily
    GROUP BY trade_date
    ORDER BY trade_date
""")

# 6. Index membership consistency
run("6. Tickers with data but not currently active in membership", """
    SELECT o.ticker
    FROM (SELECT DISTINCT ticker FROM ohlc_daily) o
    LEFT JOIN index_membership im ON o.ticker = im.ticker
    WHERE im.ticker IS NULL
""")

# 7. Corporate-action adjustment check (close vs adj_close divergence)
run("7. Rows where close != adj_close (corporate action adjusted)", """
    SELECT ticker, trade_date, close, adj_close,
           ROUND(close - adj_close, 2) AS diff
    FROM ohlc_daily
    WHERE ROUND(close, 4) != ROUND(adj_close, 4)
    ORDER BY ticker, trade_date
""")

# 8. Row counts sanity (total + per-table)
run("8. Row count summary", """
    SELECT
        (SELECT COUNT(*) FROM ohlc_daily) AS ohlc_daily_rows,
        (SELECT COUNT(DISTINCT ticker) FROM ohlc_daily) AS distinct_tickers,
        (SELECT COUNT(DISTINCT trade_date) FROM ohlc_daily) AS distinct_dates,
        (SELECT COUNT(*) FROM stock_metadata) AS stock_metadata_rows,
        (SELECT COUNT(*) FROM index_membership) AS index_membership_rows
""")

# 9. Top gainers / losers on the last trading day
run("9. Top 5 gainers and losers (last date)", """
    WITH returns AS (
        SELECT ticker, trade_date, close,
               (close - LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date)) /
               LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date) * 100 AS pct_return
        FROM ohlc_daily
    ),
    last_date AS (SELECT MAX(trade_date) AS d FROM ohlc_daily)
    SELECT ticker, trade_date, ROUND(pct_return, 2) AS pct_return
    FROM returns, last_date
    WHERE trade_date = last_date.d AND pct_return IS NOT NULL
    ORDER BY pct_return DESC
    LIMIT 5
""")

# 10. Volatility (stddev of returns) leaders
run("10. Top 10 most volatile tickers (stddev of daily return)", """
    WITH returns AS (
        SELECT ticker, trade_date,
               (close - LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date)) /
               LAG(close) OVER (PARTITION BY ticker ORDER BY trade_date) * 100 AS pct_return
        FROM ohlc_daily
    )
    SELECT ticker, ROUND(STDDEV(pct_return), 3) AS volatility, COUNT(*) AS n
    FROM returns
    WHERE pct_return IS NOT NULL
    GROUP BY ticker
    HAVING COUNT(*) >= 10
    ORDER BY volatility DESC
    LIMIT 10
""")