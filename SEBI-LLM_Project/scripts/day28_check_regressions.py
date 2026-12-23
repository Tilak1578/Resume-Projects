# scripts/day28_check_regressions.py
import csv
from day19_step4_chain import rag_chain

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = {r["id"]: r for r in csv.DictReader(f)}

for qid in ["Q005", "Q022"]:
    row = rows[qid]
    print("=" * 80)
    print(f"{qid}: {row['question']}")
    print(f"Old recorded answer: {row['expected_answer']}")
    print("-" * 80)
    result = rag_chain.invoke({"question": row["question"]})
    print(f"New status: {result['status']} | reason: {result['reason']}")
    if "raw_answer" in result:
        print("New raw (blocked) answer:", result["raw_answer"])
    print()