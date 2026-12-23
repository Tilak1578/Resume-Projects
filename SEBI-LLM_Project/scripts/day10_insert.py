import json
from pathlib import Path
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

COLLECTION_NAME = "sebi_mf_chunks"
BATCH_SIZE = 256

client = QdrantClient(url="http://localhost:6333")

with open("data/processed/chunks_final.jsonl", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]

embeddings = np.load("data/processed/embeddings.npy")

assert len(chunks) == len(embeddings), "chunk count and embedding count must match!"

points = []
for i, (chunk, vec) in enumerate(zip(chunks, embeddings)):
    payload = {
        "document_id": chunk["document_id"],
        "section_number": chunk.get("section_number"),
        "section_title": chunk.get("section_title"),
        "page_start": chunk.get("page_start"),
        "page_end": chunk.get("page_end"),
        "publication_date": chunk.get("publication_date"),
        "effective_date": chunk.get("effective_date"),
        "regulatory_category": chunk.get("regulatory_category"),
        "parent_section_number": chunk.get("parent_section_number"),
        "text": chunk["text"],
    }
    points.append(PointStruct(id=i, vector=vec.tolist(), payload=payload))

total = 0
for start in range(0, len(points), BATCH_SIZE):
    batch = points[start:start + BATCH_SIZE]
    client.upsert(collection_name=COLLECTION_NAME, points=batch)
    total += len(batch)
    print(f"Inserted {total}/{len(points)}")

info = client.get_collection(COLLECTION_NAME)
print("\nFinal point count in collection:", info.points_count)