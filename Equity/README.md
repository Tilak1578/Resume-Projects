# NIFTY 500 Equity Conversational Analytics

End-to-end data platform over NIFTY 500 daily prices (2014 to 2024):

Historical data -> Kafka -> consumer -> S3/MinIO -> PySpark -> Iceberg -> Airflow -> Cube -> Streamlit / MCP -> Gemini

Work is built day by day following the 30-day plan. Status: **Day 1 done** (environment + data profiling).

## Data

`equity_market.db` (SQLite, kept out of git) holds four tables:

| Table | Contents | Rows |
|---|---|---|
| daily_prices | date, open, high, low, close, adj_close, volume, ticker | 1,011,944 |
| india_vix | daily India VIX close | 2,692 |
| macro_indicators | monthly US fed funds rate | 149 |
| stock_metadata | ticker, company_name, sector, market_cap_band | 455 |

Ticker universe: `data/reference/valid_tickers.csv`. Full profile: `reports/day1_data_profile.md`.

## Setup (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\Activate.ps1
python src\ingestion\profile_data.py
pytest -q
```

## Layout

```
data/raw, data/reference   reference CSVs (corporate actions, membership, holidays from Day 2)
src/ingestion              loading and profiling
src/streaming              Kafka producer and consumer
src/validation             data-quality checks
src/lakehouse              PySpark + Iceberg
src/analytics              Cube model
src/mcp                    MCP server and guardrails
src/llm                    Gemini adapter
dags/ cube/ dashboard/ tests/ infra/terraform/ .github/workflows/
```
## Design note: Kafka

Kafka is not strictly load-bearing in this project. It is used for a one-time replay of historical trading days, not a live feed, and I use a single partition as a deliberate simplification, not a scaling design.

## Dashboard

Run from the Equity folder:

    streamlit run dashboard/app.py
