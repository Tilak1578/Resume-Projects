from sentence_transformers import CrossEncoder
from day13_hybrid_retrieve import hybrid_retrieve

_cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


def rerank(query, candidates, top_k=5):
    """Score each (query, candidate text) pair with the cross-encoder,
    and return the top_k candidates re-sorted by that score."""
    pairs = [(query, c["text"]) for c in candidates]
    scores = _cross_encoder.predict(pairs)

    for c, score in zip(candidates, scores):
        c["rerank_score"] = float(score)

    reranked = sorted(candidates, key=lambda c: c["rerank_score"], reverse=True)
    return reranked[:top_k]


def search_with_rerank(query, candidate_k=20, final_k=5):
    candidates = hybrid_retrieve(query, top_k=candidate_k)
    return rerank(query, candidates, top_k=final_k)


from day13_hybrid_retrieve import hybrid_retrieve

def compare_before_after(query, candidate_k=20, final_k=5):
    print(f"Query: {query!r}\n")

    print("-- Hybrid (before reranking), top 5 of its own ranking --")
    hybrid_top5 = hybrid_retrieve(query, top_k=final_k)
    for c in hybrid_top5:
        print(f"  [{c['rrf_score']:.4f}] {c['document_id']} {c['section_number']} ({c['section_title'][:40]})")

    print("\n-- After cross-encoder reranking (same 20 candidates, re-sorted) --")
    candidates = hybrid_retrieve(query, top_k=candidate_k)
    reranked = rerank(query, candidates, top_k=final_k)
    for c in reranked:
        print(f"  [{c['rerank_score']:.4f}] {c['document_id']} {c['section_number']} ({c['section_title'][:40]})")


if __name__ == "__main__":
    compare_before_after("What are the NAV computation norms for mutual funds?")
    print()
    compare_before_after("Regulation 18(25A) scheme categorization")
    print()
    compare_before_after("NAV rules")