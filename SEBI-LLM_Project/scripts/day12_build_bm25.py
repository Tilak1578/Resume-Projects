import json
import pickle
import re
from pathlib import Path
from rank_bm25 import BM25Okapi

CHUNKS_PATH = Path("data/processed/chunks_final.jsonl")
CACHE_PATH = Path("data/processed/bm25_index.pkl")

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")  # keep letters+digits together, e.g. "9.1.2" -> "9", "1", "2"


def tokenize(text):
    return TOKEN_PATTERN.findall(text.lower())


def build_index():
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]

    print(f"Tokenizing {len(chunks)} chunks...")
    tokenized_corpus = [tokenize(c["text"]) for c in chunks]

    print("Building BM25 index...")
    bm25 = BM25Okapi(tokenized_corpus)

    with open(CACHE_PATH, "wb") as f:
        pickle.dump({"bm25": bm25, "chunks": chunks}, f)

    print(f"Saved BM25 index -> {CACHE_PATH}")
    return bm25, chunks


if __name__ == "__main__":
    bm25, chunks = build_index()
    print(f"Index built over {len(chunks)} chunks")

    # quick sanity check
    query_tokens = tokenize("NAV computation")
    scores = bm25.get_scores(query_tokens)
    top_idx = scores.argsort()[::-1][:3]
    print("\nTop 3 for 'NAV computation':")
    for i in top_idx:
        print(f"  [{scores[i]:.4f}] {chunks[i]['document_id']} {chunks[i]['section_number']}")