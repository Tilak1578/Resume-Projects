import json
import hashlib
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = Path("data/processed/chunks_final.jsonl")
EMBEDDINGS_PATH = Path("data/processed/embeddings.npy")
MANIFEST_PATH = Path("data/processed/embeddings_manifest.json")
BATCH_SIZE = 64


def chunk_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_chunks():
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_existing_manifest():
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def main():
    chunks = load_chunks()
    old_manifest = load_existing_manifest()  # hash -> row index in old embeddings
    old_embeddings = np.load(EMBEDDINGS_PATH) if EMBEDDINGS_PATH.exists() else None

    hashes = [chunk_hash(c["text"]) for c in chunks]

    reused = 0
    to_embed_texts = []
    to_embed_positions = []
    final_embeddings = np.zeros((len(chunks), 384), dtype="float32")

    for i, h in enumerate(hashes):
        if old_embeddings is not None and h in old_manifest:
            final_embeddings[i] = old_embeddings[old_manifest[h]]
            reused += 1
        else:
            to_embed_texts.append(chunks[i]["text"])
            to_embed_positions.append(i)

    print(f"Total chunks: {len(chunks)}")
    print(f"Reused from cache (unchanged): {reused}")
    print(f"Newly embedding: {len(to_embed_texts)}")

    if to_embed_texts:
        model = SentenceTransformer("all-MiniLM-L6-v2")
        new_vecs = model.encode(
            to_embed_texts,
            batch_size=BATCH_SIZE,
            show_progress_bar=True,
        )
        for pos, vec in zip(to_embed_positions, new_vecs):
            final_embeddings[pos] = vec

    np.save(EMBEDDINGS_PATH, final_embeddings)

    new_manifest = {h: i for i, h in enumerate(hashes)}
    MANIFEST_PATH.write_text(json.dumps(new_manifest), encoding="utf-8")

    print(f"Saved embeddings -> {EMBEDDINGS_PATH} (shape {final_embeddings.shape})")


if __name__ == "__main__":
    main()