import json
import os
import pathlib
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
GOLDEN = json.loads((ROOT / "tests" / "golden_set.json").read_text(encoding="utf-8"))
ALL = [c for c in GOLDEN if c["routing"]]
N = int(os.environ.get("ROUTING_N", "20"))
STEP = max(1, len(ALL) // N)
CASES = ALL[::STEP][:N]  # evenly spread across kinds


def norm(tool, args):
    a = {k: (str(v).upper() if k == "ticker" else v) for k, v in args.items() if v is not None}
    return (tool, tuple(sorted(a.items())))


@pytest.mark.skipif(not os.environ.get("RUN_LLM_EVAL"), reason="set RUN_LLM_EVAL=1 to spend Gemini quota")
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_routing(case):
    from google.genai import types
    from src.llm.agent_loop import MODEL_NAME, SYSTEM_INSTRUCTION, client, gemini_tool
    time.sleep(4)  # stay inside the free-tier rate limit

    resp = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=MODEL_NAME, contents=case["question"],
                config=types.GenerateContentConfig(tools=[gemini_tool], system_instruction=SYSTEM_INSTRUCTION))
            break
        except Exception as e:  # outages and quota errors are not routing failures
            s = str(e)
            if any(x in s for x in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")):
                time.sleep(15 * (attempt + 1))
                continue
            raise
    if resp is None:
        pytest.skip("Gemini unavailable after retries (not a routing failure)")

    parts = resp.candidates[0].content.parts
    got = sorted(norm(p.function_call.name, dict(p.function_call.args)) for p in parts if p.function_call)
    want = sorted(norm(c["tool"], c["args"]) for c in case["calls"])
    assert got == want, f"{case['question']}\n got  {got}\n want {want}"