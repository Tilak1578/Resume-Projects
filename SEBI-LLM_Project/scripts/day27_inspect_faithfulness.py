import csv
import re
from day19_step4_chain import rag_chain

CITE_RE = re.compile(r"\[(S\d+)\]")


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 15]


INSPECT_IDS = {"Q005", "Q011", "Q013"}  # three of the 0.0-faithfulness cases

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = {r["id"]: r for r in csv.DictReader(f)}

for qid in INSPECT_IDS:
    row = rows[qid]
    print("=" * 80)
    print(f"{qid}: {row['question']}")
    print("-" * 80)
    print("ANSWER:")
    print(row["expected_answer"])
    print("-" * 80)

    result = rag_chain.invoke({"question": row["question"]})
    sources = result.get("sources", [])
    print(f"RETRIEVED {len(sources)} PASSAGES:")
    for src in sources:
        tag = src.get("citation_tag", "?")
        text = src.get("text", "")
        print(f"  [{tag}] {text[:300]}...")
    print("-" * 80)
    print("SENTENCES BEING JUDGED:")
    for s in split_sentences(CITE_RE.sub("", row["expected_answer"])):
        print(f"  - {s}")
    print()