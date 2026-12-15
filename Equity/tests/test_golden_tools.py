import json
import os
import pathlib

import pytest

from src.evaluation.scoring import check, run_call

ROOT = pathlib.Path(__file__).resolve().parents[1]
GOLDEN = json.loads((ROOT / "tests" / "golden_set.json").read_text(encoding="utf-8"))
HAS_DATA = (ROOT / os.environ.get("MCP_DATA_DIR", "local_data") / "metrics_full.parquet").exists()
CASES = [c for c in GOLDEN if c["calls"]]


def test_golden_set_shape():
    assert 50 <= len(GOLDEN) <= 100
    tools = {call["tool"] for c in GOLDEN for call in c["calls"]}
    assert tools == {"get_equity_metric", "get_price_history", "get_sector_summary"}


@pytest.fixture(scope="module")
def server():
    from src.mcp_server import server as s
    return s


@pytest.mark.skipif(not HAS_DATA, reason="local_data parquet is git-ignored; runs locally, skipped in CI")
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_tool_layer(case, server):
    for call in case["calls"]:
        ok, why = check(run_call(server, call), call["expect"])
        assert ok, f"{case['question']} -> {why}"