import csv
from day19_step4_chain import rag_chain

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print(f"Re-running all {len(rows)} eval questions through the updated pipeline...\n")

results = []
for i, row in enumerate(rows, 1):
    result = rag_chain.invoke({"question": row["question"]})
    results.append({
        "id": row["id"],
        "category": row["category"],
        "expects_answer": row["expects_answer"],
        "old_status": row["system_status"].split(" (")[0],
        "new_status": result["status"],
        "new_reason": result["reason"][:80],
    })
    print(f"[{i}/{len(rows)}] {row['id']}  old={results[-1]['old_status']}  new={result['status']}")

with open("data/processed/day28_full_rerun_results.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

answered_before = sum(1 for r in results if r["old_status"] == "answered")
answered_after = sum(1 for r in results if r["new_status"] == "answered")
flipped_to_answered = sum(1 for r in results if r["old_status"] == "abstained" and r["new_status"] == "answered")
flipped_to_abstained = sum(1 for r in results if r["old_status"] == "answered" and r["new_status"] == "abstained")

print("\n--- Summary ---")
print(f"Answered before: {answered_before}/{len(rows)} ({answered_before/len(rows)*100:.0f}%)")
print(f"Answered after:  {answered_after}/{len(rows)} ({answered_after/len(rows)*100:.0f}%)")
print(f"Flipped abstained->answered: {flipped_to_answered}")
print(f"Flipped answered->abstained (possible regression): {flipped_to_abstained}")