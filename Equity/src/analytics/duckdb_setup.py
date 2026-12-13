import duckdb

con = duckdb.connect("equity_analytics.duckdb")
con.execute("CREATE OR REPLACE VIEW ohlc_daily AS SELECT * FROM read_parquet('local_data/ohlc_daily.parquet');")
con.execute("CREATE OR REPLACE VIEW stock_metadata AS SELECT * FROM read_parquet('local_data/stock_metadata.parquet');")
con.execute("CREATE OR REPLACE VIEW index_membership AS SELECT * FROM read_parquet('local_data/index_membership.parquet');")

for view in ["ohlc_daily", "stock_metadata", "index_membership"]:
    print(f"\n--- {view} ---")
    print(con.execute(f"DESCRIBE {view}").fetchdf())
    print(con.execute(f"SELECT COUNT(*) FROM {view}").fetchone())