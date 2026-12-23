from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "sebi_mf_chunks"
client = QdrantClient(url="http://localhost:6333")
model = SentenceTransformer("all-MiniLM-L6-v2")


def search(query, top_k=5, category=None):
    query_vec = model.encode(query).tolist()
    qdrant_filter = None
    if category:
        qdrant_filter = Filter(
            must=[FieldCondition(key="regulatory_category", match=MatchValue(value=category))]
        )
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        query_filter=qdrant_filter,
        limit=top_k,
    )
    return results.points


query = "What disclosures are required for mutual fund schemes?"

print("--- No filter ---")
for p in search(query, category=None):
    print(f"[{p.score:.4f}] {p.payload['document_id']} ({p.payload['regulatory_category']})")

print("\n--- Filtered: regulatory_category = 'ESG / Thematic' ---")
for p in search(query, category="ESG / Thematic"):
    print(f"[{p.score:.4f}] {p.payload['document_id']} ({p.payload['regulatory_category']})")