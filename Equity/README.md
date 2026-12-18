# NIFTY 500 Equity Analytics Platform

An end-to-end data platform for 448 NIFTY 500 stocks (30 trading days, 2024-01-02 to 2024-02-14). It streams market data through Kafka into an Iceberg lakehouse on AWS, computes risk and trend metrics, and serves them to an LLM through a secured MCP server, plus a Streamlit dashboard.

IMAGE HERE: docs/dashboard.png

## Architecture

(Put the lines below inside a code block whose opening fence is three backticks followed by the word mermaid.)

flowchart LR
  A[Historical OHLCV] --> B[Kafka producer]
  B --> C[Kafka topic nifty500.ohlcv]
  C --> D[Consumer: dedupe and batch]
  D --> E[S3 Bronze parquet and manifest]
  E --> F[Airflow DAG: 7 steps]
  F --> G[Athena MERGE to Iceberg Silver]
  G --> H[Metrics parquet in S3]
  H --> I[MCP server on Lambda]
  I --> J[Gemini agent]
  H --> K[Streamlit dashboard]
  I --> L[CloudWatch and DynamoDB audit]

## The four layers

1. Ingestion: a producer replays one trading day at a time into Kafka. A consumer assembles the batch and writes Bronze.
2. Lakehouse: Bronze (raw parquet), Silver (validated Iceberg table, rejects in a separate table) built with Athena SQL, orchestrated by Airflow.
3. Semantic and serving: governed metrics, exposed through three MCP tools and a Streamlit dashboard.
4. Operations: Terraform, CI, CloudWatch dashboard and alarms, audit log, security tests.

## Kafka producer and consumer

- The producer publishes every row of one trading day, keyed by ticker, then a BATCH_END marker carrying the trade date and the expected record count.
- The consumer buffers records until BATCH_END, drops duplicate events (last record per ticker wins), writes one parquet file plus a manifest to a deterministic path (ohlcv/date=YYYY-MM-DD/), and only then commits the Kafka offset.
- Guarantee: at-least-once delivery with idempotent writes. A crash before the commit means the batch is re-read and overwrites the same file.
- Kafka is not strictly load-bearing here: it is a one-time historical replay, not a live feed, and a single partition is a deliberate simplification, not a scaling design.

## Iceberg pipeline

Airflow DAG nifty500_batch_lifecycle: detect, check_manifest, stage, validate, transform_merge, verify, record. The merge is an Athena MERGE INTO on (ticker, date) into the Silver Iceberg table, so replays are idempotent (verified with 3 replays, 0 duplicates). Rows that fail validation (for example high below low) go to the rejected table. Each finished batch writes a success marker used by the dashboard's pipeline-health tab.

## Metric definitions

| Metric | Definition |
|---|---|
| daily_return | percent change of close |
| volatility | rolling 30-day standard deviation of daily returns (minimum 5 observations) times sqrt(252) |
| sma_50 | rolling 50-day mean of close (minimum 5 observations) |
| ema_20 | exponential moving average of close, span 20 (minimum 5 observations) |
| drawdown / max_drawdown | distance from the running peak; worst value per ticker |
| risk_adjusted_ratio | ((mean daily return minus 0.07/252) divided by daily standard deviation) times sqrt(252) over the whole window |
| sector rollup | mean of each ticker's latest row, grouped by sector |

## MCP tools

| Tool | Parameters | Notes |
|---|---|---|
| get_equity_metric | ticker, metric, date (optional) | latest value when date is omitted |
| get_price_history | ticker, start_date, end_date | at most 90 rows |
| get_sector_summary | sector | sector-level rollup |

All inputs are validated against allow-lists (known tickers, metrics and sectors; dates must be YYYY-MM-DD and inside 2024-01-02 to 2024-02-14). There is no free-form SQL anywhere.

## Authentication and security

The server runs on AWS Lambda behind an API Gateway HTTP API with a Cognito JWT authorizer; calls without a valid token get 401. Every call is written to a DynamoDB audit table (90-day TTL). Security tests (injection, malformed params, date range, unauthorized calls) and a Kafka duplicate and crash test are documented in docs/security_report.md.

## Testing and CI

63-case golden set checked against independent pandas code (62 of 62 at the tool layer), plus Gemini routing checks. GitHub Actions runs lint, tests, eval, terraform validate, docker build and a report job.

IMAGE HERE: docs/ci.png

## Monitoring

CloudWatch dashboard nifty500-equity-ops and 3 alarms (MCP errors, pipeline failure, Gemini errors) with an email alert. Runbook: docs/failure_recovery.md.

## Cost notes

Everything runs on pay-per-use AWS services in ap-southeast-2: Athena (per data scanned), S3, Lambda, API Gateway, DynamoDB on-demand, a small ECR repo with a keep-3-images policy, and 8 custom CloudWatch metrics (the free tier allows 10). Local Kafka and MinIO cost nothing. At this data size the project should stay in the low-cost range, but check your own bill. Terraform state is local, so back it up.

## Known gaps

- AWS Glue job creation was blocked on this account, so transforms run as Athena SQL instead of Glue.
- Cube Core was skipped; the MCP tools read governed parquet files directly.
- Claude Desktop as an alternate MCP client was not tested; the Gemini agent is the client.
- The terraform plan check on pull requests is deferred.

## Run it

    docker compose up -d kafka minio
    python src/streaming/producer.py --date 2024-01-02
    python src/streaming/consumer.py
    streamlit run dashboard/app.py
    python -m pytest tests -q
