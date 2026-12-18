import asyncio
import json
from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from src.monitoring.metrics import emit

MODEL_NAME = "models/gemini-3.5-flash-lite"

server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.mcp_server.server"],
)

SYSTEM_INSTRUCTION = """You are a financial data assistant for NIFTY 500 equities.
Rules:
1. Only use the exact metric names listed in each tool's enum (daily_return, rolling_volatility_30d,
   sma_50, ema_20, max_drawdown, risk_adjusted_ratio). If the user asks for something that does not map
   exactly to one of these (e.g. "momentum score"), tell them plainly that metric is not supported and
   list the available metrics instead of silently substituting a different one.
2. If a question involves multiple tickers or sectors (e.g. "compare X and Y"), call the appropriate
   tool once for each entity before composing your final answer.
3. Never calculate or estimate a numeric answer yourself -- always get it from a tool call.
4. If a tool call returns an error, explain the error to the user in plain language; do not retry with
   made-up values.
"""

FUNCTION_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_equity_metric",
        description="Get a specific computed financial metric for a stock ticker, optionally on a specific trade date (defaults to latest available date).",
        parameters={
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Stock ticker symbol, e.g. RELIANCE"},
                "metric": {
                    "type": "string",
                    "enum": ["daily_return", "rolling_volatility_30d", "sma_50", "ema_20",
                             "max_drawdown", "risk_adjusted_ratio"],
                },
                "date": {"type": "string", "description": "Optional YYYY-MM-DD date"},
            },
            "required": ["ticker", "metric"],
        },
    ),
    types.FunctionDeclaration(
        name="get_price_history",
        description="Get OHLC price history for a ticker between two dates (inclusive).",
        parameters={
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["ticker", "start_date", "end_date"],
        },
    ),
    types.FunctionDeclaration(
        name="get_sector_summary",
        description="Get aggregated metric summary (avg return, volatility, drawdown, Sharpe) for a sector.",
        parameters={
            "type": "object",
            "properties": {
                "sector": {"type": "string"},
            },
            "required": ["sector"],
        },
    ),
]

gemini_tool = types.Tool(function_declarations=FUNCTION_DECLARATIONS)
client = genai.Client()

MAX_TURNS = 5


async def ask(session: ClientSession, question: str) -> str:
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]
    config = types.GenerateContentConfig(
        tools=[gemini_tool],
        system_instruction=SYSTEM_INSTRUCTION,
    )

    for turn in range(MAX_TURNS):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=config,
            )
        except Exception:
            emit("Nifty500/Gemini", GeminiCalls=1, GeminiErrors=1)
            raise
        emit("Nifty500/Gemini", GeminiCalls=1, GeminiErrors=0)

        candidate = response.candidates[0]
        function_calls = [p.function_call for p in candidate.content.parts if p.function_call]

        if not function_calls:
            return response.text or "[No answer text returned]"

        contents.append(candidate.content)
        response_parts = []
        for fc in function_calls:
            tool_name = fc.name
            tool_args = dict(fc.args)
            print(f"   -> Gemini called: {tool_name}({tool_args})")

            tool_result = await session.call_tool(tool_name, tool_args)
            tool_output_text = tool_result.content[0].text
            print(f"   -> Tool returned: {tool_output_text.strip()[:200]}")

            response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response={"result": json.loads(tool_output_text)},
                )
            )
        contents.append(types.Content(role="user", parts=response_parts))

    return "[Exceeded max turns without a final answer]"


async def main():
    questions = [
        "What is the daily return for RELIANCE?",
        "What is the Sharpe ratio for TCS, called risk_adjusted_ratio?",
        "Give me a summary of the Information Technology sector.",
        "What was the max drawdown for INFY?",
        "Show me RELIANCE's price history from 2024-02-10 to 2024-02-14.",
    ]

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            for i, q in enumerate(questions, 1):
                print(f"\n===== Q{i}: {q} =====")
                answer = await ask(session, q)
                print(f"Gemini's answer: {answer}")


if __name__ == "__main__":
    asyncio.run(main())