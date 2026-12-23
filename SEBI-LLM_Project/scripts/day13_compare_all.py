from day11_dense_retrieve import dense_retrieve
from day12_bm25_retrieve import bm25_retrieve
from day13_hybrid_retrieve import hybrid_retrieve

queries = [
    "What are the NAV computation norms for mutual funds?",
    "Regulation 18(25A) scheme categorization",
    "NAV rules",  # the query both methods individually struggled with
]

for q in queries:
    print(f"\n{'='*70}\nQuery: {q!r}\n{'='*70}")

    print("\n-- Dense only --")
    for r in dense_retrieve(q, top_k=5):
        print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")

    print("\n-- BM25 only --")
    for r in bm25_retrieve(q, top_k=5):
        print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")

    print("\n-- Hybrid (RRF) --")
    for c in hybrid_retrieve(q, top_k=5):
        print(f"  [{c['rrf_score']:.4f}] {c['document_id']} {c['section_number']} ({c['section_title'][:40]})")