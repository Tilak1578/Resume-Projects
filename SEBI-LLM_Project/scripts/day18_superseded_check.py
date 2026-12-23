from day14_rerank import search_with_rerank
from day18_citations import attach_metadata, format_citation, prefer_current

queries = [
    "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
    "What are the limits on total expense ratio for mutual fund schemes?",
    "What is the cut-off time for NAV applicability for liquid fund subscriptions?",
]

for q in queries:
    chunks = prefer_current(attach_metadata(search_with_rerank(q, candidate_k=20, final_k=10)), 5)
    print("\nQ:", q)
    for c in chunks:
        print(f"  [{c['source_id']}] {c['status']:<11} {c['document_id']} | {format_citation(c)} (rerank={c['rerank_score']:.2f})")