import csv
from collections import Counter

with open("data/processed/rag_eval_draft.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    row["reviewed"] = "accepted-as-is (not individually PDF-verified)"

with open("data/processed/rag_eval_final.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

answered = [r for r in rows if r["system_status"].startswith("answered")]
abstained = [r for r in rows if r["system_status"].startswith("abstained")]
expected_but_abstained = [r for r in rows if r["expects_answer"] == "True" and r in abstained]
unexpected_answer = [r for r in rows if r["expects_answer"] == "False" and r in answered]

print(f"Total questions: {len(rows)}")
print(f"Answered: {len(answered)}")
print(f"Abstained: {len(abstained)}")
print(f"Expected answer but abstained (gap/limitation): {len(expected_but_abstained)}")
print(f"Expected abstain but answered (false positive - review these!): {len(unexpected_answer)}")
for r in unexpected_answer:
    print(f"  {r['id']}: {r['question']}")

print("\nBy category:")
cat_counts = Counter((r["category"], r["system_status"].split(" ")[0]) for r in rows)
for (cat, status), count in sorted(cat_counts.items()):
    print(f"  {cat:25s} {status:10s} {count}")

print("\nSaved final dataset to data/processed/rag_eval_final.csv")