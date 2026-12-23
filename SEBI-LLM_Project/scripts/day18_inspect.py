import csv, glob
from day14_rerank import search_with_rerank

# 1. Find and load the registry you built on Day 3
paths = [p for p in glob.glob("**/document_registry.csv", recursive=True) if ".venv" not in p]
print("Registry found at:", paths)
with open(paths[0], encoding="utf-8-sig") as f:
    registry = {row["document_id"]: row for row in csv.DictReader(f)}
print("Documents in registry:", len(registry))
for doc_id in ["MC-01", "MC-02", "MC-06"]:
    r = registry.get(doc_id, {})
    print(f"{doc_id} | {r.get('title')} | circular: {r.get('circular_number')} | status: {r.get('status')} | superseded_by: {r.get('superseded_by')}")

# 2. See which fields a retrieved chunk carries
chunks = search_with_rerank("What are the NAV computation norms for mutual funds?", candidate_k=20, final_k=1)
print("\nFields on a retrieved chunk:")
for k, v in chunks[0].items():
    print(f"  {k}: {str(v)[:80]}")