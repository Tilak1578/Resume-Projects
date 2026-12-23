from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "sebi_mf_chunks"

client = QdrantClient(url="http://localhost:6333")
model = SentenceTransformer("all-MiniLM-L6-v2")

def search(query, top_k=5):
    query_vec = model.encode(query).tolist()
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        limit=top_k,
    )
    return results.points


query = "What are the rules around ESG rating providers?"
results = search(query)

print(f"Query: {query!r}\n")
for point in results:
    p = point.payload
    print(f"[{point.score:.4f}] {p['document_id']} section {p['section_number']} "
          f"({p['section_title']}) pages {p['page_start']}-{p['page_end']}")
    print("   ", p["text"][:150].replace("\n", " "), "...")
    print()