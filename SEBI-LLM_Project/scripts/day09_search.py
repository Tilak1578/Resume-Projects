import json
import numpy as np
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

with open("data/processed/chunks_final.jsonl", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]

embeddings = np.load("data/processed/embeddings.npy")

def search(query, top_k=5):
    query_vec = model.encode(query)
    # cosine similarity = dot product, since all vectors are already unit length
    scores = embeddings @ query_vec
    top_indices = np.argsort(scores)[::-1][:top_k]
    return [(chunks[i], scores[i]) for i in top_indices]


query = "What are the rules around ESG rating providers?"
results = search(query)

print(f"Query: {query!r}\n")
for chunk, score in results:
    print(f"[{score:.4f}] {chunk['document_id']} section {chunk['section_number']} "
          f"({chunk['section_title']}) pages {chunk['page_start']}-{chunk['page_end']}")
    print("   ", chunk["text"][:150].replace("\n", " "), "...")
    print()