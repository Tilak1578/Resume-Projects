import csv
from day19_step4_chain import rag_chain

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

targets = [r for r in rows if r["expects_answer"] == "True" and r["system_status"].startswith("abstained")]
print(f"Re-running {len(targets)} originally-abstained questions through the updated pipeline...\n")

now_answered = 0
still_abstained = 0

for i, row in enumerate(targets, 1):
    result = rag_chain.invoke({"question": row["question"]})
    if result["status"] == "answered":
        now_answered += 1
        marker = "FLIPPED -> ANSWERED"
    else:
        still_abstained += 1
        marker = "still abstained"
    print(f"[{i}/{len(targets)}] {row['id']}  {marker}")

print(f"\n--- Summary ---")
print(f"Originally abstained: {len(targets)}")
print(f"Now answered: {now_answered} ({now_answered/len(targets)*100:.0f}%)")
print(f"Still abstained: {still_abstained} ({still_abstained/len(targets)*100:.0f}%)")