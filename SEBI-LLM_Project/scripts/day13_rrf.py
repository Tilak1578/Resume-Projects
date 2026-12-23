from day11_dense_retrieve import dense_retrieve
from day12_bm25_retrieve import bm25_retrieve

K = 60  # standard RRF constant


def chunk_key(chunk):
    """A chunk's unique identity for merging lists from different sources."""
    return (chunk["document_id"], chunk["section_number"], chunk.get("sub_chunk_index", 0))


def reciprocal_rank_fusion(ranked_lists, k=K):
    """ranked_lists: a list of ranked chunk lists (best first), e.g.
    [dense_results, bm25_results]. Returns one merged, deduplicated,
    re-ranked list with an 'rrf_score' on each chunk."""
    scores = {}
    chunks_by_key = {}

    for ranked_list in ranked_lists:
        for rank, chunk in enumerate(ranked_list, start=1):
            key = chunk_key(chunk)
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            chunks_by_key[key] = chunk  # last write wins; text/metadata identical either way

    merged = sorted(chunks_by_key.values(), key=lambda c: scores[chunk_key(c)], reverse=True)
    for c in merged:
        c["rrf_score"] = scores[chunk_key(c)]
    return merged


if __name__ == "__main__":
    query = "What are the NAV computation norms for mutual funds?"
    dense_results = dense_retrieve(query, top_k=10)
    bm25_results = bm25_retrieve(query, top_k=10)

    merged = reciprocal_rank_fusion([dense_results, bm25_results])

    print(f"Query: {query!r}\n")
    for c in merged[:10]:
        print(f"[rrf={c['rrf_score']:.4f}] {c['document_id']} {c['section_number']} ({c['section_title'][:40]})")