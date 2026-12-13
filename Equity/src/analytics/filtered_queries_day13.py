import duckdb

con = duckdb.connect("equity_analytics.duckdb")
con.execute("CREATE OR REPLACE VIEW metrics_full AS SELECT * FROM read_parquet('local_data/metrics_full.parquet');")
con.execute("CREATE OR REPLACE VIEW stock_metadata AS SELECT * FROM read_parquet('local_data/stock_metadata.parquet');")
con.execute("CREATE OR REPLACE VIEW index_membership AS SELECT * FROM read_parquet('local_data/index_membership.parquet');")

def run(title, sql):
    print(f"\n===== {title} =====")
    print(con.execute(sql).fetchdf())

# Filter 1: by symbol
run("Filter by symbol = RELIANCE", """
    SELECT trade_date, close, daily_return, max_drawdown, risk_adjusted_ratio
    FROM metrics_full
    WHERE ticker = 'RELIANCE'
    ORDER BY trade_date DESC
    LIMIT 5
""")

# Filter 2: by sector
run("Filter by sector = Information Technology", """
    SELECT m.ticker, md.sector, m.risk_adjusted_ratio, m.max_drawdown
    FROM metrics_full m
    JOIN stock_metadata md ON m.ticker = md.ticker
    WHERE md.sector = 'Information Technology'
    AND m.trade_date = (SELECT MAX(trade_date) FROM metrics_full)
    ORDER BY m.risk_adjusted_ratio DESC
""")

# Filter 3: by date range
run("Filter by date range 2024-02-01 to 2024-02-14", """
    SELECT trade_date, COUNT(*) AS n_tickers, ROUND(AVG(daily_return), 4) AS avg_return
    FROM metrics_full
    WHERE trade_date BETWEEN '2024-02-01' AND '2024-02-14'
    GROUP BY trade_date
    ORDER BY trade_date
""")

# Filter 4: by index membership (active constituents only, excluding the index itself)
run("Filter by active index membership (top 10 by Sharpe among active constituents)", """
    SELECT m.ticker, m.risk_adjusted_ratio, m.max_drawdown
    FROM metrics_full m
    JOIN index_membership im ON m.ticker = im.ticker
    WHERE im.valid_to IS NULL
    AND m.ticker != 'NIFTY_50'
    AND m.trade_date = (SELECT MAX(trade_date) FROM metrics_full)
    ORDER BY m.risk_adjusted_ratio DESC
    LIMIT 10
""")

# Filter 5: combined — sector + date range + top drawdown risk
run("Combined: Healthcare sector, worst max_drawdown, latest date", """
    SELECT m.ticker, md.sector, m.max_drawdown, m.risk_adjusted_ratio
    FROM metrics_full m
    JOIN stock_metadata md ON m.ticker = md.ticker
    WHERE md.sector = 'Healthcare'
    AND m.trade_date = (SELECT MAX(trade_date) FROM metrics_full)
    ORDER BY m.max_drawdown ASC
    LIMIT 5
""")