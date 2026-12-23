import json
from pathlib import Path
from day07_chunk_fixed import fixed_size_chunks
from day07_chunk_recursive import recursive_split

with open("data/processed/all_pages_clean.jsonl", encoding="utf-8") as f:
    pages = [json.loads(line) for line in f]

configs = [
    ("fixed", 100, 20),
    ("fixed", 150, 30),
    ("fixed", 300, 50),
    ("recursive", 500, 50),
    ("recursive", 800, 100),
    ("recursive", 1200, 150),
]

print(f"{'Method':<12} {'Size':<6} {'Overlap':<8} {'#Chunks':<10} {'AvgChars':<10}")
for method, size, overlap in configs:
    all_chunks = []
    for p in pages:
        text = p["text_clean"]
        if not text:
            continue
        if method == "fixed":
            all_chunks.extend(fixed_size_chunks(text, chunk_size=size, overlap=overlap))
        else:
            all_chunks.extend(recursive_split(text, chunk_size=size, overlap=overlap))
    avg_len = sum(len(c) for c in all_chunks) / len(all_chunks)
    print(f"{method:<12} {size:<6} {overlap:<8} {len(all_chunks):<10} {avg_len:<10.0f}")

def ends_cleanly(chunk_text):
    """True if the chunk ends at a real sentence/clause boundary."""
    stripped = chunk_text.rstrip()
    return stripped.endswith((".", ":", ";", "?", "!", ")"))

for method, size, overlap in [("fixed", 150, 30), ("recursive", 800, 100)]:
    broken = 0
    total = 0
    for p in pages:
        text = p["text_clean"]
        if not text:
            continue
        if method == "fixed":
            page_chunks = fixed_size_chunks(text, chunk_size=size, overlap=overlap)
        else:
            page_chunks = recursive_split(text, chunk_size=size, overlap=overlap)
        for c in page_chunks:
            total += 1
            if not ends_cleanly(c):
                broken += 1
    print(f"{method} (size={size}): {broken}/{total} chunks end mid-sentence ({broken/total:.1%})")