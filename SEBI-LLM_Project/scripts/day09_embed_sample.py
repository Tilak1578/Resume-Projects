import json
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

with open("data/processed/chunks_final.jsonl", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f][:5]  # just the first 5 for now

texts = [c["text"] for c in chunks]
embeddings = model.encode(texts)

print("Type:", type(embeddings))
print("Shape:", embeddings.shape)     # (5, 384) expected
print("Dtype:", embeddings.dtype)
print("\nFirst embedding, first 10 values:")
print(embeddings[0][:10])

import numpy as np
print("\nVector length (should be ~1.0, since the model normalizes):")
print(np.linalg.norm(embeddings[0]))