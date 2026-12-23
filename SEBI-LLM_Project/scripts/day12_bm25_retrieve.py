import pickle
import re
from pathlib import Path

CACHE_PATH = Path("data/processed/bm25_index.pkl")
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text):
    return TOKEN_PATTERN.findall(text.lower())


with open(CACHE_PATH, "rb") as f:
    _cache = pickle.load(f)
_bm25 = _cache["bm25"]
_chunks = _cache["chunks"]


def bm25_retrieve(query, top_k=5, current_only=True):
    """Return the top_k chunks by BM25 score for `query`."""
    query_tokens = tokenize(query)
    scores = _bm25.get_scores(query_tokens)

    # pair scores with chunk index, sort descending
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

    results = []
    for i in ranked:
        chunk = _chunks[i]
        if current_only and chunk.get("is_current") is False:
            continue
        results.append({
            "score": float(scores[i]),
            "document_id": chunk["document_id"],
            "section_number": chunk.get("section_number"),
            "section_title": chunk.get("section_title"),
            "page_start": chunk.get("page_start"),
            "page_end": chunk.get("page_end"),
            "text": chunk["text"],
        })
        if len(results) >= top_k:
            break
    return results

if __name__ == "__main__":
    test_queries = [
        "What are the NAV computation norms for mutual funds?",  # Query A
        "Regulation 18(25A) scheme categorization",               # Query B
        "NAV rules",                                               # the short query dense struggled with
        "AMFI",                                                    # an abbreviation
    ]
    for q in test_queries:
        print(f"\n=== {q!r} ===")
        for r in bm25_retrieve(q, top_k=5):
            print(f"  [{r['score']:.4f}] {r['document_id']} {r['section_number']} ({r['section_title'][:40]})")