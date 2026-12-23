from rank_bm25 import BM25Okapi

corpus = [
    "The NAV of mutual fund units shall be computed as prescribed.",
    "Trustees shall obtain consent of unit holders by postal ballot.",
    "Credit default swaps are permitted subject to conditions.",
]
tokenized_corpus = [doc.lower().split() for doc in corpus]

bm25 = BM25Okapi(tokenized_corpus)

query = "NAV computation"
tokenized_query = query.lower().split()
scores = bm25.get_scores(tokenized_query)

print("Query:", query)
for doc, score in zip(corpus, scores):
    print(f"  [{score:.4f}] {doc}")