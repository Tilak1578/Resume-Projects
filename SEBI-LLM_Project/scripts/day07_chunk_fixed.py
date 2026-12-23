import json
from pathlib import Path

def fixed_size_chunks(text, chunk_size=150, overlap=30):
    """Split text into chunks of `chunk_size` words, overlapping by `overlap` words."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))
        if end >= len(words):
            break
        start = end - overlap   # step back so chunks overlap
    return chunks


def main():
    in_path = Path("data/processed/all_pages_clean.jsonl")
    out_path = Path("data/processed/chunks_fixed.jsonl")

    chunk_count = 0
    with open(in_path, encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in fin:
            p = json.loads(line)
            text = p["text_clean"]
            if not text:
                continue
            page_chunks = fixed_size_chunks(text)
            for i, chunk_text in enumerate(page_chunks):
                record = {
                    "document_id": p["document_id"],
                    "page_number": p["page_number"],
                    "chunk_index": i,
                    "method": "fixed",
                    "text": chunk_text,
                }
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                chunk_count += 1

    print(f"Wrote {chunk_count} chunks -> {out_path}")


if __name__ == "__main__":
    main()