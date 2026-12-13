import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.mcp_server.server"],
)


async def call(session, tool, args):
    result = await session.call_tool(tool, args)
    return result.content[0].text


async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            cases = [
                ("Unknown ticker", "get_equity_metric",
                 {"ticker": "FAKECO", "metric": "daily_return"}),
                ("Invalid metric enum", "get_equity_metric",
                 {"ticker": "RELIANCE", "metric": "not_a_real_metric"}),
                ("Malformed date", "get_equity_metric",
                 {"ticker": "RELIANCE", "metric": "daily_return", "date": "14-02-2024"}),
                ("Out-of-range date", "get_equity_metric",
                 {"ticker": "RELIANCE", "metric": "daily_return", "date": "2030-01-01"}),
                ("SQL injection attempt in ticker", "get_equity_metric",
                 {"ticker": "RELIANCE'; DROP TABLE daily_prices; --", "metric": "daily_return"}),
                ("Invalid sector", "get_sector_summary",
                 {"sector": "Not A Real Sector"}),
                ("start_date after end_date", "get_price_history",
                 {"ticker": "RELIANCE", "start_date": "2024-02-14", "end_date": "2024-01-02"}),
                ("Empty ticker", "get_equity_metric",
                 {"ticker": "", "metric": "daily_return"}),
                ("Valid request (sanity check, should succeed)", "get_equity_metric",
                 {"ticker": "RELIANCE", "metric": "daily_return"}),
            ]

            passed = 0
            for name, tool, args in cases:
                output = await call(session, tool, args)
                is_rejected = '"error"' in output
                should_reject = name != "Valid request (sanity check, should succeed)"
                ok = is_rejected == should_reject
                passed += ok
                print(f"[{'PASS' if ok else 'FAIL'}] {name}")
                print(f"   -> {output[:150]}")

            print(f"\n{passed}/{len(cases)} test cases behaved correctly")


asyncio.run(main())