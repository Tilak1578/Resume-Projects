import json
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue, SetPayload

COLLECTION_NAME = "sebi_mf_chunks"
client = QdrantClient(url="http://localhost:6333")


def mark_superseded_documents():
    """For every document that something else supersedes it, set is_current=False
    on all of its chunks in Qdrant. Everything else gets is_current=True."""
    registry = json.loads(Path("data/processed/document_registry.json").read_text(encoding="utf-8"))

    superseded_ids = {d["document_id"] for d in registry if d.get("superseded_by")}
    print(f"Documents marked superseded by the registry: {superseded_ids or '(none)'}")

    # default: everything is current
    client.set_payload(
        collection_name=COLLECTION_NAME,
        payload={"is_current": True},
        points=Filter(must=[]),  # matches all points
    )

    for doc_id in superseded_ids:
        client.set_payload(
            collection_name=COLLECTION_NAME,
            payload={"is_current": False},
            points=Filter(must=[FieldCondition(key="document_id", match=MatchValue(value=doc_id))]),
        )
        print(f"  Marked all chunks of {doc_id} as is_current=False")


def reindex_one_document(doc_id):
    """Re-run the full pipeline for a single changed document and upsert
    only its chunks. (Illustrative outline -- calls your existing Day 7-9
    functions on just this doc_id, instead of all 42.)"""
    print(f"To reindex {doc_id}: re-run cleaning -> section chunking -> "
          f"embedding for just this document_id, then upsert those points "
          f"(same IDs if unchanged structure, or delete+reinsert if the chunk "
          f"count changed). Skipped here since it needs no new content today.")


if __name__ == "__main__":
    mark_superseded_documents()