import json
import math
from collections import defaultdict
from pathlib import Path

GOLDEN = Path(__file__).resolve().parents[2] / "tests" / "golden_set.json"


def approx(a, b, rel=1e-6, abs_=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(a, b, rel_tol=rel, abs_tol=abs_)


def run_call(server, call):
    return getattr(server, call["tool"])(**call["args"])


def check(result, expect):
    kind = expect["type"]
    if kind == "error":
        err = result.get("error", "")
        return err.startswith(expect["prefix"]), f"expected '{expect['prefix']}' error, got {result}"
    if "error" in result:
        return False, f"unexpected error: {result['error']}"
    if kind == "value":
        meta_ok = (result["ticker"], result["metric"], result["trade_date"]) == (
            expect["ticker"], expect["metric"], expect["trade_date"])
        if not meta_ok:
            return False, f"wrong ticker/metric/date: {result}"
        return approx(result["value"], expect["value"]), f"got {result['value']}, expected {expect['value']}"
    if kind == "history":
        rows, exp = result["rows"], expect["rows"]
        if len(rows) != len(exp):
            return False, f"row count {len(rows)} != {len(exp)}"
        for r, e in zip(rows, exp):
            if r["trade_date"] != e["trade_date"] or r["volume"] != e["volume"]:
                return False, f"mismatch on {e['trade_date']}"
            for k in ("open", "high", "low", "close"):
                if not approx(r[k], e[k], rel=1e-9):
                    return False, f"{k} on {e['trade_date']}: {r[k]} != {e[k]}"
        return True, ""
    if kind == "sector":
        for k, v in expect["values"].items():
            if not approx(result[k], v):
                return False, f"{k}: got {result[k]}, expected {v}"
        return True, ""
    return False, f"unknown expectation {kind}"


def scorecard():
    from src.mcp_server import server  # needs local_data + run from repo root
    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))
    tally = defaultdict(lambda: [0, 0])
    for c in cases:
        for call in c["calls"]:
            ok, why = check(run_call(server, call), call["expect"])
            tally[c["kind"]][1] += 1
            tally[c["kind"]][0] += ok
            if not ok:
                print(f"FAIL {c['id']}: {c['question']}\n     {why}")
    total_ok = sum(v[0] for v in tally.values())
    total = sum(v[1] for v in tally.values())
    for k, (ok, n) in tally.items():
        print(f"{k:14s} {ok}/{n}")
    print(f"TOTAL          {total_ok}/{total} ({100 * total_ok / total:.1f}%)")


if __name__ == "__main__":
    scorecard()