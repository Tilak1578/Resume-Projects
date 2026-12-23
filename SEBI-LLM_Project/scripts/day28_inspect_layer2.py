import csv
from day19_step4_chain import rag_chain

with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
    rows = {r["id"]: r for r in csv.DictReader(f)}

INSPECT_IDS = ["Q021", "Q051", "Q006"]  # one investor_kyc, one fees_exit_load, one scheme_categorization

for qid in INSPECT_IDS:
    row = rows[qid]
    print("=" * 80)
    print(f"{qid} ({row['category']}): {row['question']}")
    print(f"Originally recorded status: {row['system_status'][:120]}")
    print("-" * 80)

    result = rag_chain.invoke({"question": row["question"]})
    print(f"New status: {result['status']} | reason: {result['reason']} | top_score: {result['top_score']}")
    print("-" * 80)
    print("RETRIEVED PASSAGES:")
    for d in result["docs"]:
        print(f"  [{d.metadata['source_id']}] score={d.metadata['rerank_score']:.2f}  {d.metadata['section_title']}")
        print(f"      {d.page_content[:250]}")
    print()