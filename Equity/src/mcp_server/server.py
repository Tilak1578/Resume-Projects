import os
import re
import pandas as pd
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings


mcp = MCPServer("nifty500-equity-server")

# --- data loading: local folder by default, S3 when DATA_BUCKET is set (Lambda) ---
DATA_DIR = os.environ.get("MCP_DATA_DIR", "local_data")
_bucket = os.environ.get("DATA_BUCKET")
if _bucket:
    import boto3

    DATA_DIR = "/tmp/data"
    os.makedirs(DATA_DIR, exist_ok=True)
    _s3 = boto3.client("s3")
    for _name in ("metrics_full", "sector_rollup", "stock_metadata"):
        _s3.download_file(_bucket, f"mcp_data/{_name}.parquet", f"{DATA_DIR}/{_name}.parquet")

METRICS = pd.read_parquet(f"{DATA_DIR}/metrics_full.parquet")
SECTOR_ROLLUP = pd.read_parquet(f"{DATA_DIR}/sector_rollup.parquet")
METADATA = pd.read_parquet(f"{DATA_DIR}/stock_metadata.parquet")

VALID_METRICS = {
    "daily_return", "rolling_volatility_30d", "sma_50", "ema_20",
    "max_drawdown", "risk_adjusted_ratio",
}
VALID_TICKERS = set(METADATA["ticker"].unique())
VALID_SECTORS = set(SECTOR_ROLLUP["sector"].unique())
MIN_DATE = str(METRICS["trade_date"].min())
MAX_DATE = str(METRICS["trade_date"].max())
MAX_ROWS = 90  # generous cap for a 1-month dataset

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# basic screen: reject obvious SQL/command injection patterns, even though
# we never build raw SQL strings from input -- defense in depth
BAD_TOKENS = [";", "--", "/*", "*/", "DROP", "DELETE", "UNION", "EXEC", "xp_cmdshell"]


def screen_text(value: str, field_name: str) -> str | None:
    upper = value.upper()
    for token in BAD_TOKENS:
        if token.upper() in upper:
            return f"Rejected: '{field_name}' contains disallowed characters/patterns."
    return None


def validate_ticker(ticker: str) -> tuple[str | None, str | None]:
    if not ticker or not isinstance(ticker, str):
        return None, "Rejected: 'ticker' must be a non-empty string."
    err = screen_text(ticker, "ticker")
    if err:
        return None, err
    t = ticker.upper().strip()
    if t not in VALID_TICKERS:
        return None, f"Rejected: '{ticker}' is not in the known NIFTY 500 universe."
    return t, None


def validate_metric(metric: str) -> tuple[str | None, str | None]:
    if metric not in VALID_METRICS:
        return None, f"Rejected: '{metric}' is not a valid metric. Allowed: {sorted(VALID_METRICS)}."
    return metric, None


def validate_date(date: str, field_name: str = "date") -> tuple[str | None, str | None]:
    if not DATE_PATTERN.match(date or ""):
        return None, f"Rejected: '{field_name}' must be in YYYY-MM-DD format."
    if not (MIN_DATE <= date <= MAX_DATE):
        return None, f"Rejected: '{field_name}' must be between {MIN_DATE} and {MAX_DATE}."
    return date, None


def validate_sector(sector: str) -> tuple[str | None, str | None]:
    err = screen_text(sector or "", "sector")
    if err:
        return None, err
    if sector not in VALID_SECTORS:
        return None, f"Rejected: '{sector}' is not a known sector. Allowed: {sorted(VALID_SECTORS)}."
    return sector, None


@mcp.tool()
def get_equity_metric(ticker: str, metric: str, date: str | None = None) -> dict:
    """Get a specific computed metric for a ticker, optionally on a specific trade date (defaults to latest)."""
    t, err = validate_ticker(ticker)
    if err:
        return {"error": err}
    m, err = validate_metric(metric)
    if err:
        return {"error": err}
    if date:
        date, err = validate_date(date)
        if err:
            return {"error": err}

    rows = METRICS[METRICS["ticker"] == t]
    if date:
        row = rows[rows["trade_date"].astype(str) == date]
        if row.empty:
            return {"error": f"No data for {t} on {date}"}
    else:
        row = rows.sort_values("trade_date").tail(1)

    r = row.iloc[0]
    return {
        "ticker": t,
        "trade_date": str(r["trade_date"]),
        "metric": m,
        "value": None if pd.isna(r[m]) else float(r[m]),
    }


@mcp.tool()
def get_price_history(ticker: str, start_date: str, end_date: str) -> dict:
    """Get OHLC price history for a ticker between two dates (inclusive, YYYY-MM-DD). Capped at 90 rows."""
    t, err = validate_ticker(ticker)
    if err:
        return {"error": err}
    start_date, err = validate_date(start_date, "start_date")
    if err:
        return {"error": err}
    end_date, err = validate_date(end_date, "end_date")
    if err:
        return {"error": err}
    if start_date > end_date:
        return {"error": "Rejected: 'start_date' must be <= 'end_date'."}

    rows = METRICS[
        (METRICS["ticker"] == t)
        & (METRICS["trade_date"].astype(str) >= start_date)
        & (METRICS["trade_date"].astype(str) <= end_date)
    ].sort_values("trade_date")

    if rows.empty:
        return {"error": f"No data for {t} between {start_date} and {end_date}"}

    truncated = len(rows) > MAX_ROWS
    rows = rows.head(MAX_ROWS)

    return {
        "ticker": t,
        "row_count": len(rows),
        "truncated": truncated,
        "rows": [
            {
                "trade_date": str(r["trade_date"]),
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "volume": int(r["volume"]),
            }
            for _, r in rows.iterrows()
        ],
    }


@mcp.tool()
def get_sector_summary(sector: str) -> dict:
    """Get aggregated metric summary for a given sector."""
    s, err = validate_sector(sector)
    if err:
        return {"error": err}

    r = SECTOR_ROLLUP[SECTOR_ROLLUP["sector"] == s].iloc[0]
    return {
        "sector": s,
        "avg_daily_return": float(r["avg_daily_return"]),
        "avg_volatility": float(r["avg_volatility"]),
        "avg_max_drawdown": float(r["avg_max_drawdown"]),
        "avg_sharpe": float(r["avg_sharpe"]),
        "n_tickers": int(r["n_tickers"]),
    }


app = mcp.streamable_http_app(
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)

if __name__ == "__main__":
    mcp.run()