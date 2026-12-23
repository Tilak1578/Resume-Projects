from day11_dense_retrieve import dense_retrieve
from day12_bm25_retrieve import bm25_retrieve

queries = [
    "What are the NAV computation norms for mutual funds?",
    "Regulation 18(25A) scheme categorization",
]

for q in queries:
    print(f"\n{'='*70}\nQuery: {q!r}\n{'='*70}")

    print("\n-- Dense (semantic) --")
    for r in dense_retrieve(q, top_k=5):
        print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")

    print("\n-- BM25 (keyword) --")
    for r in bm25_retrieve(q, top_k=5):
        print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")

    dense_ids = {(r["document_id"], r["section_number"]) for r in dense_retrieve(q, top_k=5)}
    bm25_ids = {(r["document_id"], r["section_number"]) for r in bm25_retrieve(q, top_k=5)}
    overlap = dense_ids & bm25_ids
    print(f"\nOverlap between the two result sets: {len(overlap)}/5")