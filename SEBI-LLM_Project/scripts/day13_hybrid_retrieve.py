from day11_dense_retrieve import dense_retrieve
from day12_bm25_retrieve import bm25_retrieve
from day13_rrf import reciprocal_rank_fusion


def hybrid_retrieve(query, top_k=5, candidate_k=10):
    """Run dense + BM25 independently, fuse with RRF, return top_k."""
    dense_results = dense_retrieve(query, top_k=candidate_k)
    bm25_results = bm25_retrieve(query, top_k=candidate_k)
    merged = reciprocal_rank_fusion([dense_results, bm25_results])
    return merged[:top_k]


if __name__ == "__main__":
    query = "Regulation 18(25A) scheme categorization"
    results = hybrid_retrieve(query, top_k=5)
    print(f"Query: {query!r}\n")
    for c in results:
        print(f"[rrf={c['rrf_score']:.4f}] {c['document_id']} {c['section_number']} ({c['section_title'][:40]})")