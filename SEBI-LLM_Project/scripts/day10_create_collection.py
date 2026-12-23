from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(url="http://localhost:6333")

COLLECTION_NAME = "sebi_mf_chunks"
VECTOR_SIZE = 384  # matches all-MiniLM-L6-v2's output dimension

if client.collection_exists(COLLECTION_NAME):
    print(f"Collection '{COLLECTION_NAME}' already exists, leaving it as is.")
else:
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )
    print(f"Created collection '{COLLECTION_NAME}' (size={VECTOR_SIZE}, distance=cosine)")

info = client.get_collection(COLLECTION_NAME)
print("\nCollection info:")
print("  Vectors count:", info.points_count)
print("  Vector size:", info.config.params.vectors.size)
print("  Distance:", info.config.params.vectors.distance)