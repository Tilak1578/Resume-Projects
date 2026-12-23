import csv
from day19_step4_chain import rag_chain
from day18_citations import format_citation

with open("data/processed/rag_eval_questions.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print(f"Running {len(rows)} questions through the live RAG pipeline...")

for i, row in enumerate(rows, 1):
    result = rag_chain.invoke({"question": row["question"]})
    row["system_status"] = f"{result['status']} ({result['reason']})"

    if result["status"] == "answered":
        row["expected_answer"] = result["answer"]
        top_doc = result["docs"][0].metadata
        row["source_document"] = top_doc.get("doc_title", "")
        row["circular_number"] = top_doc.get("circular_number") or ""
        row["section"] = str(top_doc.get("section_number", ""))
        row["page"] = f"{top_doc.get('page_start')}-{top_doc.get('page_end')}"
        row["supporting_passage"] = top_doc.get("text", "")[:400] if "text" in top_doc else ""
    print(f"[{i}/{len(rows)}] {row['system_status'][:60]:<60} Q: {row['question'][:50]}")

with open("data/processed/rag_eval_draft.csv", "w", newline="", encoding="utf-8") as f:
    fieldnames = list(rows[0].keys())
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("\nSaved drafts to data/processed/rag_eval_draft.csv")

# Quick summary: where does expectation mismatch reality?
mismatches = [r for r in rows if r["expects_answer"] == "True" and "abstained" in r["system_status"]]
print(f"\n{len(mismatches)} questions EXPECTED an answer but the system ABSTAINED - review these first:")
for r in mismatches:
    print(f"  {r['id']}: {r['question'][:70]}")