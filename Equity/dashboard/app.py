"""NIFTY 500 analytics dashboard (Streamlit).

Reads the same governed parquet outputs the MCP tools serve (metrics_full,
sector_rollup, stock_metadata), plus the per-batch success markers in S3 for
pipeline health. Run from the Equity folder:  streamlit run dashboard/app.py
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / os.environ.get("MCP_DATA_DIR", "local_data")
BUCKET = "nifty500-equity-datalake-190382576646"
REGION = "ap-southeast-2"
DATA_SOURCE = "NIFTY 500 daily OHLCV (edit DATA_SOURCE in dashboard/app.py to name your source)"

st.set_page_config(page_title="NIFTY 500 Analytics", layout="wide")
st.title("NIFTY 500 Equity Analytics")


@st.cache_data
def load_data():
    metrics = pd.read_parquet(DATA_DIR / "metrics_full.parquet")
    metrics["trade_date"] = pd.to_datetime(metrics["trade_date"])
    sectors = pd.read_parquet(DATA_DIR / "sector_rollup.parquet")
    meta = pd.read_parquet(DATA_DIR / "stock_metadata.parquet")
    return metrics, sectors, meta


@st.cache_data(ttl=60)
def load_batches():
    """One row per processed batch, from the _SUCCESS.json markers the pipeline writes to S3."""
    import boto3
    s3 = boto3.client("s3", region_name=REGION)
    rows = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix="processed/"):
        for obj in page.get("Contents", []):
            if obj["Key"].endswith("_SUCCESS.json"):
                body = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read()
                rows.append(json.loads(body))
    df = pd.DataFrame(rows)
    if not df.empty:
        df["recorded_at"] = pd.to_datetime(df["recorded_at"], utc=True)
        df = df.sort_values("trade_date").reset_index(drop=True)
    return df


METRICS, SECTORS, META = load_data()
TICKERS = sorted(METRICS["ticker"].unique())
DMIN, DMAX = METRICS["trade_date"].min().date(), METRICS["trade_date"].max().date()

tab_overview, tab_stock, tab_sector, tab_health = st.tabs(
    ["Market overview", "Stock view", "Sectors and risk", "Pipeline health"]
)

# ---------------------------------------------------------------- overview
with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Constituents", int(META["ticker"].nunique()))
    c2.metric("Tickers with price data", int(METRICS["ticker"].nunique()))
    c3.metric("Trading days", int(METRICS["trade_date"].nunique()))
    c4.metric("Latest trade date", DMAX.isoformat())
    st.markdown("**Update frequency:** one batch per trading day (Kafka, then S3, then Iceberg, orchestrated by Airflow)")
    st.markdown(f"**Data source:** {DATA_SOURCE}")
    st.markdown(f"**Coverage:** {DMIN.isoformat()} to {DMAX.isoformat()}")

# ---------------------------------------------------------------- stock view
with tab_stock:
    left, right = st.columns([1, 2])
    default = TICKERS.index("RELIANCE") if "RELIANCE" in TICKERS else 0
    symbol = left.selectbox("Symbol", TICKERS, index=default)
    picked = right.date_input("Date range", value=(DMIN, DMAX), min_value=DMIN, max_value=DMAX)
    if not (isinstance(picked, (tuple, list)) and len(picked) == 2):
        st.info("Pick both a start and an end date.")
    else:
        start, end = picked
        d = METRICS[
            (METRICS["ticker"] == symbol)
            & (METRICS["trade_date"] >= pd.Timestamp(start))
            & (METRICS["trade_date"] <= pd.Timestamp(end))
        ].sort_values("trade_date")
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
        fig.add_trace(go.Candlestick(x=d["trade_date"], open=d["open"], high=d["high"], low=d["low"],
                                     close=d["close"], name="Price"), row=1, col=1)
        fig.add_trace(go.Scatter(x=d["trade_date"], y=d["sma_50"], name="SMA 50"), row=1, col=1)
        fig.add_trace(go.Scatter(x=d["trade_date"], y=d["ema_20"], name="EMA 20"), row=1, col=1)
        fig.add_trace(go.Bar(x=d["trade_date"], y=d["volume"], name="Volume"), row=2, col=1)
        fig.update_layout(height=620, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig)
        st.caption("SMA and EMA start after 5 trading days (the pipeline's min_periods=5), so the first days show no line.")
        if not d.empty:
            last = d.iloc[-1]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Close", f"{last['close']:,.2f}")
            m2.metric("Daily return", f"{last['daily_return'] * 100:.2f}%" if pd.notna(last["daily_return"]) else "n/a")
            m3.metric("30d volatility", f"{last['rolling_volatility_30d']:.2f}" if pd.notna(last["rolling_volatility_30d"]) else "n/a")
            m4.metric("Max drawdown", f"{last['max_drawdown'] * 100:.2f}%")

# ---------------------------------------------------------------- sectors and risk
with tab_sector:
    st.subheader("Sector performance (latest trading day, equal-weighted)")
    s = SECTORS.sort_values("avg_daily_return")
    bar = go.Figure(go.Bar(x=s["avg_daily_return"] * 100, y=s["sector"], orientation="h"))
    bar.update_layout(height=520, xaxis_title="Average daily return (%)", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(bar)
    st.dataframe(SECTORS.sort_values("avg_sharpe", ascending=False), hide_index=True)

    st.subheader("Rolling volatility and drawdown")
    chosen = st.multiselect("Symbols to compare (up to 5)", TICKERS,
                            default=[t for t in ("RELIANCE", "TCS") if t in TICKERS], max_selections=5)
    if chosen:
        sel = METRICS[METRICS["ticker"].isin(chosen)].sort_values("trade_date")
        v = go.Figure()
        dd = go.Figure()
        for t, g in sel.groupby("ticker"):
            v.add_trace(go.Scatter(x=g["trade_date"], y=g["rolling_volatility_30d"], name=t))
            dd.add_trace(go.Scatter(x=g["trade_date"], y=g["drawdown"] * 100, name=t))
        v.update_layout(title="Rolling 30-day volatility (annualised)", height=360, margin=dict(l=10, r=10, t=40, b=10))
        dd.update_layout(title="Drawdown from running peak (%)", height=360, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(v)
        st.plotly_chart(dd)

# ---------------------------------------------------------------- pipeline health
with tab_health:
    st.subheader("Pipeline health")
    try:
        batches = load_batches()
    except Exception as e:  # no AWS access, offline, etc.
        batches = None
        st.warning(f"Could not read batch markers from S3: {e}")
    if batches is not None:
        if batches.empty:
            st.info("No processed batches recorded yet.")
        else:
            latest = batches.iloc[-1]
            age = datetime.now(timezone.utc) - latest["recorded_at"].to_pydatetime()
            hours = age.total_seconds() / 3600
            h1, h2, h3, h4 = st.columns(4)
            h1.metric("Latest processed batch", str(latest["trade_date"]))
            h2.metric("Records (silver)", int(latest["silver_rows"]))
            h3.metric("Failed records (rejected)", int(latest["rejected_rows"]))
            h4.metric("Data freshness", f"{hours:.1f} h ago" if hours < 48 else f"{hours / 24:.1f} days ago")
            st.dataframe(batches.sort_values("trade_date", ascending=False), hide_index=True)
    if st.button("Refresh pipeline health"):
        load_batches.clear()
        st.rerun()