from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "sebi_mf_chunks"

_client = QdrantClient(url="http://localhost:6333")
_model = SentenceTransformer("all-MiniLM-L6-v2")


def dense_retrieve(query, top_k=5, category=None, current_only=True):
    """Embed `query` and return the top_k most similar chunks from Qdrant.

    Returns a list of dicts: {score, document_id, section_number,
    section_title, page_start, page_end, text}.
    """
    from qdrant_client.models import Filter, FieldCondition, MatchValue

    must = []
    if category:
        must.append(FieldCondition(key="regulatory_category", match=MatchValue(value=category)))
    if current_only:
        must.append(FieldCondition(key="is_current", match=MatchValue(value=True)))
    qdrant_filter = Filter(must=must) if must else None

    query_vec = _model.encode(query).tolist()
    results = _client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        query_filter=qdrant_filter,
        limit=top_k,
    )

    return [
        {
            "score": p.score,
            "document_id": p.payload["document_id"],
            "section_number": p.payload["section_number"],
            "section_title": p.payload["section_title"],
            "page_start": p.payload["page_start"],
            "page_end": p.payload["page_end"],
            "text": p.payload["text"],
        }
        for p in results.points
    ]

def inspect_score_dropoff(query, top_k=10):
    results = dense_retrieve(query, top_k=top_k)
    print(f"Query: {query!r}\n")
    prev_score = None
    for i, r in enumerate(results, 1):
        gap = f" (drop: {prev_score - r['score']:.4f})" if prev_score is not None else ""
        print(f"{i:2}. [{r['score']:.4f}]{gap} {r['document_id']} {r['section_number']} "
              f"({r['section_title'][:40]})")
        prev_score = r["score"]


def compare_phrasings(phrasings, top_k=5):
    for q in phrasings:
        print(f"\n=== {q!r} ===")
        for r in dense_retrieve(q, top_k=top_k):
            print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")


if __name__ == "__main__":
    for r in dense_retrieve("What is the capital of France?", top_k=5):
        print(f"[{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")