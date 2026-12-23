import csv
from day19_step4_chain import rag_chain

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

targets = [r for r in rows if r["expects_answer"] == "True" and r["system_status"].startswith("abstained")]
print(f"Processing {len(targets)} questions...")

out_rows = []
for i, row in enumerate(targets, 1):
    result = rag_chain.invoke({"question": row["question"]})
    top3 = result["docs"][:3]
    passages_summary = " || ".join(
        f"[{d.metadata['source_id']}] {d.metadata['section_title'][:60]}: {d.page_content[:150].replace(chr(10), ' ')}"
        for d in top3
    )
    out_rows.append({
        "id": row["id"],
        "category": row["category"],
        "question": row["question"],
        "status": result["status"],
        "reason": result["reason"],
        "top3_passages": passages_summary,
        "verdict": "",  # you fill this in: "real_gap" or "flawed_question" or "unsure"
    })
    print(f"[{i}/{len(targets)}] {row['id']} done")

with open("data/processed/day28_abstention_review.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=out_rows[0].keys())
    writer.writeheader()
    writer.writerows(out_rows)

print("\nSaved to data/processed/day28_abstention_review.csv")