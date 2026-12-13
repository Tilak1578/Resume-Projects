import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.mcp_server.server"],
)


async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Available tools:", [t.name for t in tools.tools])

            result = await session.call_tool(
                "get_equity_metric",
                {"ticker": "RELIANCE", "metric": "risk_adjusted_ratio"},
            )
            print("\nget_equity_metric(RELIANCE, risk_adjusted_ratio):")
            print(result.content[0].text)

            result = await session.call_tool(
                "get_sector_summary",
                {"sector": "Information Technology"},
            )
            print("\nget_sector_summary(Information Technology):")
            print(result.content[0].text)

            result = await session.call_tool(
                "get_price_history",
                {"ticker": "RELIANCE", "start_date": "2024-02-10", "end_date": "2024-02-14"},
            )
            print("\nget_price_history(RELIANCE, 2024-02-10 to 2024-02-14):")
            print(result.content[0].text)


asyncio.run(main())