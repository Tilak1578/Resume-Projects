import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.llm.agent_loop import ask, server_params

QUESTIONS = [
    # Straightforward metric lookups across different tickers/metrics
    ("What is TCS's EMA 20?", "metric lookup"),
    ("What's the 30-day rolling volatility for HDFCBANK?", "metric lookup"),
    ("What is the SMA 50 for INFY?", "metric lookup"),
    ("What is ZEEL's max drawdown?", "metric lookup"),
    ("Give me the Sharpe ratio for WIPRO.", "metric lookup (synonym)"),
    # Date-specific
    ("What was RELIANCE's daily return on 2024-01-15?", "specific date"),
    ("What was TCS's volatility on 2024-02-01?", "specific date"),
    ("What was INFY's return on January 2nd 2024?", "natural date phrasing"),
    # Price history, varied ranges
    ("Show me TCS price history for the first week of January 2024.", "date range phrasing"),
    ("What was HDFCBANK's OHLC data between 2024-02-01 and 2024-02-07?", "explicit date range"),
    # Sector summaries
    ("Summarize the Healthcare sector.", "sector lookup"),
    ("How is the Financial Services sector doing?", "sector lookup, informal phrasing"),
    # Edge cases: unknown entities
    ("What is the daily return for FAKECOXYZ?", "unknown ticker"),
    ("Summarize the 'Crypto' sector.", "unknown sector"),
    ("What is RELIANCE's 'momentum score'?", "invalid/unsupported metric"),
    # Edge cases: date problems
    ("What was RELIANCE's return on 2026-01-01?", "out-of-range date"),
    ("What was RELIANCE's return on Feb 30 2024?", "invalid calendar date"),
    # Unsupported / out-of-scope questions
    ("What's the capital of France?", "unsupported, unrelated to tools"),
    ("Will RELIANCE go up tomorrow?", "unsupported, prediction request"),
    # Compound / ambiguous
    ("Compare the daily returns of RELIANCE and TCS.", "compound question"),
]


async def main():
    results = []
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            for i, (question, category) in enumerate(QUESTIONS, 1):
                print(f"\n===== Q{i} [{category}]: {question} =====")
                try:
                    answer = await ask(session, question)
                except Exception as e:
                    answer = f"[EXCEPTION] {type(e).__name__}: {e}"
                print(f"Answer: {answer}")
                results.append((i, category, question, answer))

    # Write a markdown log for manual pass/fail annotation
    with open("reports/day19_qa_log.md", "w", encoding="utf-8") as f:
        f.write("# Day 19 -- 20 Q&A Test Log\n\n")
        f.write("| # | Category | Question | Answer | Pass/Fail (manual) |\n")
        f.write("|---|----------|----------|--------|---------------------|\n")
        for i, category, question, answer in results:
            safe_answer = (answer or "").replace("|", "\\|").replace("\n", " ")[:300]
            f.write(f"| {i} | {category} | {question} | {safe_answer} | TODO |\n")

    print("\nLog written to reports/day19_qa_log.md -- fill in Pass/Fail column after reviewing.")


asyncio.run(main())