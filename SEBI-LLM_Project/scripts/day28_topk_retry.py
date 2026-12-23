import csv
from day14_rerank import search_with_rerank

with open("data/processed/day28_abstention_review.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

real_gaps = [r for r in rows if r["verdict"] == "real_gap"]
print(f"Re-checking {len(real_gaps)} real-gap questions with top-15 instead of top-5...\n")

for row in real_gaps:
    results = search_with_rerank(row["question"], candidate_k=40, final_k=15)
    print("=" * 80)
    print(f"{row['id']}: {row['question']}")
    for i, r in enumerate(results, 1):
        marker = " <-- beyond old top-5" if i > 5 else ""
        print(f"  {i}. [{r['section_title'][:60]}] score={r['rerank_score']:.2f}{marker}")
        print(f"     {r['text'][:150].strip()}")
    print()